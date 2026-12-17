"""Build COURTYARD, or compose a recorded replay with its static display scene."""
import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]


def _composition(destination, layers):
    """Open an in-memory root over layers, carrying the first layer's stage metadata."""
    from pxr import Usd

    if destination.exists():
        raise FileExistsError(destination)
    original = Usd.Stage.Open(str(layers[0]))
    stage = Usd.Stage.CreateInMemory()
    for key in ("defaultPrim", "upAxis", "metersPerUnit", "kilogramsPerUnit",
                "timeCodesPerSecond", "framesPerSecond", "startTimeCode", "endTimeCode"):
        if original.HasAuthoredMetadata(key):
            stage.SetMetadata(key, original.GetMetadata(key))
    stage.GetRootLayer().subLayerPaths = [path.as_posix() for path in layers]
    return stage


def _export(stage, output, destination, layers):
    from pxr import Sdf
    from usd_output import asset_identifier, export_new_layer

    layer = Sdf.Layer.CreateAnonymous()
    layer.TransferContent(stage.GetRootLayer())
    layer.subLayerPaths = [asset_identifier(path, output) for path in layers]
    export_new_layer(layer, destination)
    return destination


def view(output):
    """Compose the final save with a fixed display camera and render product."""
    from pxr import Gf, Sdf, UsdGeom
    from render_product import color_product

    destination = output / "scene.usda"
    layers = [output / "saves/08_logistics.usda"]
    stage = _composition(destination, layers)
    stage.SetTimeCodesPerSecond(24)
    stage.SetFramesPerSecond(24)
    camera = UsdGeom.Camera.Define(stage, "/World/Cameras/Comparison")
    camera.CreateClippingRangeAttr(Gf.Vec2f(.1, 1000))
    camera.CreateFocalLengthAttr(43)
    camera.CreateHorizontalApertureAttr(36)
    camera.CreateVerticalApertureAttr(20.25)
    camera.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
        Gf.Vec3d(88, -110, 65), Gf.Vec3d(0, 2, -1), Gf.Vec3d(0, 0, 1)).GetInverse())
    UsdGeom.Scope.Define(stage, "/Render")
    product, color = color_product(stage, "/Render/Review", camera.GetPath(), (1920, 1080), 128)
    prim = product.GetPrim()
    prim.CreateAttribute("deviceIds", Sdf.ValueTypeNames.UIntArray).Set([0])
    prim.CreateAttribute("omni:rtx:pt:samplesPerIteration", Sdf.ValueTypeNames.Int).Set(4)
    color.GetPrim().CreateAttribute("omni:rtx:aov", Sdf.ValueTypeNames.Opaque)
    stage.GetRootLayer().documentation = "COURTYARD. Rebuilt scene with a fixed display camera."
    return _export(stage, output, destination, layers)


def motion(output, replay):
    """Compose a recorded replay over the static display scene."""
    destination = output / "motion.usda"
    layers = [replay.resolve(strict=True), (output / "scene.usda").resolve(strict=True)]
    stage = _composition(destination, layers)
    stage.GetRootLayer().documentation = "Recorded mechanism motion with static additions. No new physical evaluation of the additions."
    return _export(stage, output, destination, layers)


def build(output):
    from models.courtyard.source import build_kit, fabrication, geometry, metrology, control_gallery, logistics
    from models.courtyard.source.author import STEPS
    from models.courtyard.source.site_assets import SiteAssets

    output.mkdir(parents=True, exist_ok=False)
    assets = SiteAssets(output.resolve(), geometry)
    for step in STEPS.values():
        step(assets)
    for step in (build_kit.build, fabrication.build, metrology.build, control_gallery.build, logistics.build):
        step(output)
    return view(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new build directory, or an existing build with --replay")
    parser.add_argument("--replay", type=Path, help="recorded replay to compose as motion.usda; does not rebuild or simulate")
    args = parser.parse_args()
    output = args.out.resolve()
    print(build(output) if args.replay is None else motion(output, args.replay))


if __name__ == "__main__":
    main()
