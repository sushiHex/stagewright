"""Conservative geometric opening measurements from frozen solver recordings.

Project the transformed bounds of each individual geometric prim, clip them to
Court C01, and compute their rectangle-union area. The result is a lower bound
on open area because a projected bound can overestimate geometry obstruction.
The empty space between the yoke arms is never replaced by an aggregate box.

    python models/courtyard/source/measure.py RESULT_DIR NEW_OUT_DIR

RESULT_DIR is an engine result (input.usdz and recording/). No native physics or renderer.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from file_digest import file_sha256
from model_measure import body_bounds, corner_array, joint_body_indices, load_recording, rectangle_union, rotations, world_anchors

CONDITION = json.loads((Path(__file__).resolve().parent / "parameters.json").read_text())["opening_condition"]


def geometry_bounds(stage, body_paths):
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"])

    def extent(prim):
        bounds = cache.ComputeUntransformedBound(prim).ComputeAlignedRange()
        if not bounds.IsEmpty():
            return bounds.GetMin(), bounds.GetMax()

    groups = {path: [] for path in body_paths}
    groups["static"] = []
    labels = {path: [] for path in groups}
    for path, body, points in body_bounds(stage, body_paths, UsdGeom.Gprim, extent):
        owner = body or "static"
        if not np.isfinite(points).all():
            raise ValueError("Non-finite geometry: "+path)
        groups[owner].append(points)
        labels[owner].append(path)
    return {key: corner_array(value) for key,value in groups.items()}, labels


def rectangles(corners):
    lo, hi = corners.min(axis=0), corners.max(axis=0)
    xmin,xmax = CONDITION["x_bounds_m"]
    ymin,ymax = CONDITION["y_bounds_m"]
    zmin,zmax = CONDITION["z_bounds_m"]
    keep=(hi[:,2]>zmin)&(lo[:,2]<zmax)&(hi[:,0]>xmin)&(lo[:,0]<xmax)&(hi[:,1]>ymin)&(lo[:,1]<ymax)
    lo,hi=lo[keep],hi[keep]
    return np.maximum(lo[:, :2], [xmin, ymin]), np.minimum(hi[:, :2], [xmax, ymax])


def hinge_errors(stage, paths, positions, matrices):
    indices={path:i for i,path in enumerate(paths)}
    results={}
    for prim in stage.Traverse():
        if not prim.IsA(UsdPhysics.RevoluteJoint):
            continue
        joint=UsdPhysics.RevoluteJoint(prim)
        first, second = world_anchors(joint, joint_body_indices(joint, indices), positions, matrices)
        distance = np.linalg.norm(first - second, axis=1)
        results[str(prim.GetPath())]={"max_anchor_separation_m":float(distance.max()),"final_anchor_separation_m":float(distance[-1])}
    return results


def measure(directory, output):
    stage, record, paths, poses, seconds = load_recording(directory)
    fps = record["fps"]
    if fps <= 0 or not np.allclose(seconds * fps, np.arange(1, len(seconds) + 1), rtol=0, atol=1e-6):
        raise ValueError("Recording timestamps do not match its tick rate")
    if seconds[-1]-seconds[0] < CONDITION["final_hold_seconds"]:
        raise ValueError("Recording is shorter than the final hold window")
    groups,labels=geometry_bounds(stage,paths)
    fixed=rectangles(groups["static"])
    area=(CONDITION["x_bounds_m"][1]-CONDITION["x_bounds_m"][0])*(CONDITION["y_bounds_m"][1]-CONDITION["y_bounds_m"][0])
    rows=[]
    matrices = rotations(poses[..., 3:])
    for second, sample, frame in zip(seconds, poses, matrices):
        parts=[fixed]
        angles={}
        for path, pose, r in zip(paths, sample, frame):
            corners=groups[path]@r.T+pose[:3]
            parts.append(rectangles(corners))
            angles[path.rsplit("/",1)[-1]]=float(np.degrees(np.arctan2(r[2,1],r[1,1])))
        lower, upper = zip(*parts)
        covered = rectangle_union(np.concatenate(lower), np.concatenate(upper))
        rows.append({"seconds":float(second),"open_area_lower_bound_m2":max(0.0,area-covered),"open_fraction_lower_bound":max(0.0,1-covered/area),**{name+"_angle_deg":value for name,value in angles.items()}})
    fraction=np.array([row["open_fraction_lower_bound"] for row in rows])
    final_mask=seconds>=seconds[-1]-CONDITION["final_hold_seconds"]-1e-8
    passing=fraction>=CONDITION["minimum_open_fraction"]
    settled=np.logical_and.accumulate(passing[::-1])[::-1]
    first=np.flatnonzero(settled)
    final_poses={}
    for j, path in enumerate(paths):
        p=poses[-1,j]
        verts=groups[path]@matrices[-1,j].T+p[:3]
        final_poses[path]={"position_m":p[:3].tolist(),"quaternion_xyzw":p[3:].tolist(),"geometry_world_min_m":verts.min(axis=(0,1)).tolist(),"geometry_world_max_m":verts.max(axis=(0,1)).tolist()}
    summary={
        "result_directory":str(directory),
        "condition":CONDITION,
        "method":"Union of clipped per-geometry projected bounds transformed by actual recorded body poses. Conservative lower bound on open area, with static scene geometry included.",
        "sampling":"Every recorded sample. The final window is every sample within final_hold_seconds of the last. No unrecorded pose is substituted or animated.",
        "input_sha256":record["source_sha256"],
        "poses_sha256":file_sha256(directory/"recording/poses.npz"),
        "feedback_sha256":file_sha256(directory/"feedback.json"),
        "recorded_samples":len(rows),
        "recorded_time_range_s":[float(seconds[0]),float(seconds[-1])],
        "initial_recorded_open_fraction_lower_bound":float(fraction[0]),
        "final_open_fraction_lower_bound":float(fraction[-1]),
        "minimum_open_fraction_in_final_window":float(fraction[final_mask].min()),
        "final_window_samples":int(final_mask.sum()),
        "useful_opening_condition_met":bool(passing[final_mask].all()),
        "first_pass_and_hold_to_end_s":float(seconds[first[0]]) if len(first) else None,
        "final_body_geometry":final_poses,
        "joint_anchor_errors":hinge_errors(stage,paths,poses[..., :3],matrices),
        "geometry_counts":{key:len(names) for key,names in labels.items()},
        "limitations":"Projected bounds can count empty space within individual shapes as blocked. This makes area conservative. Pose and geometric clearance records do not establish structural adequacy, contact safety or actuator sizing. Continuous physical behavior between solver samples is not independently observed.",
    }
    output.mkdir(parents=True,exist_ok=False)
    with (output/"clearance.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    (output/"geometry_inventory.json").write_text(json.dumps(labels,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({key:summary[key] for key in ["result_directory","useful_opening_condition_met","final_open_fraction_lower_bound","minimum_open_fraction_in_final_window","first_pass_and_hold_to_end_s","joint_anchor_errors"]},indent=2))
    return summary


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("result",type=Path,help="engine result directory")
    parser.add_argument("out",type=Path,help="new directory for the measurement")
    args=parser.parse_args()
    measure(args.result.resolve(),args.out.resolve())
