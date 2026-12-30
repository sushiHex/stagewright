"""Read frozen model assessments and express geometric bounds in recorded body frames."""
import csv
import itertools
import json

import numpy as np
from pxr import Gf, Usd, UsdGeom, Work

from file_digest import file_sha256
from recording import read_samples, unit_quaternions

Work.SetConcurrencyLimit(1)   # each small bound query would wake every USD worker thread


def load_recording(directory):
    """Read the solver samples and verify the stage against the recorded digest."""
    source = directory / "input.usdz"
    recording = directory / "recording"
    record = json.loads((recording / "result.json").read_text())
    if file_sha256(source) != record["source_sha256"]:
        raise ValueError("Frozen geometry does not match recording hash")
    stage = Usd.Stage.Open(str(source))
    if UsdGeom.GetStageMetersPerUnit(stage) != 1.0:
        raise ValueError("Model clearance measurements require metres")
    paths, poses, seconds = read_samples(recording, record["samples"])
    if record["quaternion_order"] != "xyzw":
        raise ValueError("Expected xyzw quaternions")
    return stage, record, paths, poses, seconds


def rotations(q):
    """Rotation matrices for an xyzw quaternion or an array of quaternions."""
    unit = unit_quaternions(q)
    x, y, z, w = np.moveaxis(unit, -1, 0)
    return np.stack((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w),
                     2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w),
                     2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)), axis=-1).reshape(q.shape[:-1]+(3, 3))


def body_bounds(stage, paths, prim_type, extent):
    """Yield each visible prim's path, nearest recorded ancestor, and eight corners."""
    cache = UsdGeom.XformCache()
    inverse = {p: cache.GetLocalToWorldTransform(stage.GetPrimAtPath(p)).GetInverse() for p in paths}
    for prim in Usd.PrimRange.Stage(stage, Usd.TraverseInstanceProxies()):
        if not prim.IsA(prim_type) or UsdGeom.Imageable(prim).ComputeVisibility() == "invisible":
            continue
        bounds = extent(prim)
        if bounds is None:
            continue
        owner = next((str(p) for p in reversed(prim.GetPath().GetPrefixes()) if str(p) in inverse), None)
        matrix = cache.GetLocalToWorldTransform(prim)
        if owner is not None:
            matrix = matrix * inverse[owner]
        corners = [matrix.Transform(Gf.Vec3d(*xyz)) for xyz in itertools.product(*zip(*bounds))]
        yield str(prim.GetPath()), owner, np.asarray(corners)


def corner_array(boxes):
    """Store eight vertex planes contiguously for repeated per-prim min/max reductions."""
    boxes = np.asarray(boxes).reshape(-1, 8, 3)
    return np.ascontiguousarray(boxes.swapaxes(0, 1))


def rectangle_union(lo, hi):
    """Exact area covered by axis-aligned rectangles."""
    if not len(lo):
        return 0.0
    order = np.argsort(lo[:, 1])
    lo, hi = lo[order], hi[order]
    xs = np.unique(np.concatenate((lo[:, 0], hi[:, 0])))
    # Sweep every x strip at once: a rectangle sorted by bottom contributes only its part
    # above the tops of earlier rectangles active in the same strip.
    active = (lo[:, 0] <= xs[:-1, None]) & (hi[:, 0] >= xs[1:, None])
    tops = np.where(active, hi[:, 1], -np.inf)
    covered = np.full_like(tops, -np.inf)
    covered[:, 1:] = np.maximum.accumulate(tops[:, :-1], axis=1)
    above = np.where(active, np.maximum(hi[:, 1] - np.maximum(lo[:, 1], covered), 0), 0)
    return float(above.sum(axis=1) @ np.diff(xs))


def joint_body_indices(joint, indices):
    for side in (0, 1):
        targets = getattr(joint, f"GetBody{side}Rel")().GetTargets()
        yield indices[str(targets[0])] if targets else None


def world_anchors(joint, bodies, positions, matrices):
    """World positions of the two local anchors across the recording."""
    for side, body in enumerate(bodies):
        local = np.asarray(getattr(joint, f"GetLocalPos{side}Attr")().Get(), dtype=float)
        if body is None:
            yield np.broadcast_to(local, (len(positions), 3))
        else:
            yield np.einsum("tij,j->ti", matrices[:, body], local) + positions[:, body]


def write_rows(path, rows):
    """Write per-sample dictionaries as CSV; the first row names the columns."""
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
