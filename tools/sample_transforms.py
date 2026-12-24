"""Sample transform-only USD animation into static override layers.

Run in the author process, separately from the renderer. Geometry, materials,
instances and transform-stack order remain composed from the original scene.
Without a destination, read [destination, seconds] pairs as JSON from stdin and
write every pose from one opened source.
"""
import argparse
import json
import math
import sys
from pathlib import Path

from pxr import Usd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from usd_output import export_new_layer


def sample(source, poses, render_layer=None):
    """Write one override layer for each (destination, seconds) pose."""
    source = source.resolve(strict=True)
    poses = [(Path(destination).resolve(), seconds) for destination, seconds in poses]
    if len({destination for destination, _ in poses}) != len(poses):
        raise ValueError("Each pose needs its own output path")
    for destination, seconds in poses:
        if destination.exists():
            raise FileExistsError(destination)
        if not math.isfinite(seconds):
            raise ValueError("Use a finite source time")
    original = Usd.Stage.Open(str(source))
    base = source if render_layer is None else render_layer.resolve(strict=True)
    # One stage serves every pose: each pose rewrites the same attributes before its export.
    result = Usd.Stage.CreateInMemory()
    result.GetRootLayer().subLayerPaths = [base.as_posix()]
    for key in ("upAxis", "metersPerUnit", "kilogramsPerUnit", "timeCodesPerSecond", "framesPerSecond", "defaultPrim"):
        value = original.GetMetadata(key)
        if value is not None:
            result.SetMetadata(key, value)
    animated = []
    for prim in original.Traverse(Usd.TraverseInstanceProxies()):
        for attr in prim.GetAttributes():
            if not attr.GetNumTimeSamples():
                continue
            if not str(attr.GetName()).startswith("xformOp:"):
                raise ValueError(f"Only transform animation is supported: {attr.GetPath()}")
            if prim.IsInstanceProxy():
                raise ValueError(f"Animated instance-proxy transforms are unsupported: {attr.GetPath()}")
            target = result.OverridePrim(prim.GetPath()).CreateAttribute(attr.GetName(), attr.GetTypeName())
            animated.append((attr, target))
    for destination, seconds in poses:
        time = Usd.TimeCode(seconds * original.GetTimeCodesPerSecond())
        for attr, target in animated:
            value = attr.Get(time)
            if value is None:
                target.Block()
            else:
                target.Set(value)
        destination.parent.mkdir(parents=True, exist_ok=True)
        export_new_layer(result.GetRootLayer(), destination)
    return [destination for destination, _ in poses]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--render-layer", type=Path,
                        help="compose an existing render override below the sampled transforms")
    args = parser.parse_args()
    if (args.destination is None) != (args.seconds is None):
        parser.error("give a destination with --seconds, or neither to read poses from stdin")
    poses = json.load(sys.stdin) if args.destination is None else [(args.destination, args.seconds)]
    sample(args.source, poses, args.render_layer)
