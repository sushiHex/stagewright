# Render stills from a presentation scene with ovrtx (headless RTX path tracing).
#   python tools/render.py                                   all products, 960x540, 64 spp
#   python tools/render.py --products Hero,Main --spp 256 --res 1920x1080
#   python tools/render.py --scene models/wind_tunnel/scenes/present_payload.usda --products Hero
#
# Runs in its own process: it never imports pxr, since ovrtx bundles its own USD runtime.
# Resolution, sample count and the flow-domain ghost's visibility are overridden through a small
# generated USDA layer that sublayers the scene, so the authored scene stays untouched.
# By default the ghost shows only in the blueprint camera's view (Main), and the lighting QC spheres
# are hidden (--qc shows them). --prefix names the outputs, e.g. --prefix final_ for the finals.
# Exit status is nonzero if a requested product has no frame or fails to converge.
import argparse
import contextlib
from math import gcd
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from usd_output import asset_identifier
from project_paths import PUBLIC_STILLS, SCENE, STILLS as OUT_DIR

ALL_PRODUCTS = ("Hero", "Detail", "Main", "Wake")
GHOST_DEFAULT = {"Main"}
DEFAULT_SAMPLE_BATCH = 4


def resolution(value):
    """Parse a positive width and height for still or motion capture."""
    try:
        width, height = map(int, value.lower().split("x"))
        if width > 0 and height > 0:
            return width, height
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected WxH with positive dimensions")


def iteration_samples(spp, sample_batch):
    """Batch only a divisor of the explicit sample budget; retain authored settings at zero."""
    if spp < 0 or sample_batch < 1:
        raise ValueError("Sample budget must be nonnegative and sample batch must be positive")
    return gcd(spp, sample_batch) if spp > 0 else None


def step_cap(max_steps, spp):
    """The requested step cap, or 4 x spp + 64 with spp counted as at least 64."""
    return max_steps or 4 * max(spp, 64) + 64


def write_override(scene, products, res, spp, ghost=False, qc=False, out_dir=OUT_DIR,
                   sample_batch=DEFAULT_SAMPLE_BATCH):
    batch = iteration_samples(spp, sample_batch)
    out_dir.mkdir(parents=True, exist_ok=True)
    rel = asset_identifier(scene, out_dir)
    asset = "@" + rel + "@"
    if "@" in rel:
        asset = "@@@" + rel.replace("@@@", "\\@@@") + "@@@"
    vis = "inherited" if ghost else "invisible"
    qc_vis = "inherited" if qc else "invisible"
    lines = f'''#usda 1.0
(
    subLayers = [{asset}]
)

over "World"
{{
    over "Guides"
    {{
        over "FlowDomain"
        {{
            token visibility = "{vis}"
        }}
    }}
    over "Props"
    {{
        over "QcSpheres"
        {{
            token visibility = "{qc_vis}"
        }}
    }}
}}

over "Render"
{{'''.splitlines()
    for p in products:
        lines += [f'    over "{p}"', "    {"]
        if res:
            lines.append(f"        uniform int2 resolution = ({res[0]}, {res[1]})")
        if batch is not None:
            lines += [f"        custom uint omni:rtx:pt:samplesPerPixel = {spp}",
                      f"        custom int omni:rtx:pt:samplesPerIteration = {batch}"]
        lines.append("    }")
    lines.append("}")
    with tempfile.NamedTemporaryFile(mode="w", prefix="_override_", suffix=".usda",
                                     dir=out_dir, encoding="utf-8", newline="\n", delete=False) as layer:
        layer.write("\n".join(lines) + "\n")
    return Path(layer.name)


@contextlib.contextmanager
def override_layer(*args, **kwargs):
    layer = write_override(*args, **kwargs)
    try:
        yield layer
    finally:
        layer.unlink(missing_ok=True)


def render_batch(rtx, scene, products, res, spp, ghost, max_steps, tag, qc, out_dir,
                 sample_batch=DEFAULT_SAMPLE_BATCH):
    """Render one group of products that share a ghost setting. Returns the products with no frame."""
    from image_io import write_rgb

    import rtx as rt

    names = {f"/Render/{p}": p for p in products}
    with override_layer(scene, products, res, spp, ghost, qc, out_dir, sample_batch) as layer, \
            rt.loaded_scene(rtx, "stills", layer):
        images, status = rt.converge(rtx, names, ordinal=1, delta_time=1 / 30, max_steps=max_steps)
    missing = []
    for path, name in names.items():
        if path not in images:
            print(f"{name}: no frame captured (last status {status.get(path)})")
            missing.append(name)
            continue
        dst = out_dir / f"{tag}{name.lower()}.png"
        write_rgb(dst, images[path])
        print(f"{name} -> {dst}")
    return missing


def render(scene, products, res, spp, max_steps, ghost_for, qc=False, prefix="", out_dir=OUT_DIR,
           sample_batch=DEFAULT_SAMPLE_BATCH):
    """Render every product; returns the products that produced no frame."""
    if "/" in prefix or "\\" in prefix or ":" in prefix:
        raise ValueError("Use --out for the directory and --prefix for the file name")
    custom = scene.resolve() != SCENE.resolve()
    tag = prefix + (f"{scene.stem}_" if custom else "")
    if custom and out_dir.resolve() == OUT_DIR.resolve():
        protected = {f"final_{name}" for name in PUBLIC_STILLS}
        if any(f"{tag}{product}".lower() in protected for product in products):
            raise ValueError("Custom scene collides with a public still. Choose another --out or --prefix.")
    import rtx as rt

    out_dir.mkdir(parents=True, exist_ok=True)
    missing = []
    with rt.open_renderer() as rtx:
        for ghost in (True, False):
            prods = [p for p in products if (p in ghost_for) == ghost]
            if prods:
                missing += render_batch(rtx, scene, prods, res, spp, ghost, max_steps, tag, qc, out_dir, sample_batch)
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scene", type=Path, default=SCENE)
    ap.add_argument("--products", default=",".join(ALL_PRODUCTS))
    ap.add_argument("--res", type=lambda value: None if value == "scene" else resolution(value),
                    default="960x540", help="WxH, or 'scene' to keep the authored resolution")
    ap.add_argument("--spp", type=int, default=64, help="0 keeps the authored sample count")
    ap.add_argument("--sample-batch", type=int, default=DEFAULT_SAMPLE_BATCH,
                    help="sample batch limit; uses a divisor of --spp, with 1 as reference; --spp 0 retains authored settings")
    ap.add_argument("--max-steps", type=int, default=0, help="step cap; default 4 x spp + 64")
    ap.add_argument("--ghost", default="auto", choices=("auto", "on", "off"),
                    help="flow-domain ghost: auto shows it for Main only")
    ap.add_argument("--qc", action="store_true", help="show the lighting QC spheres")
    ap.add_argument("--prefix", default="", help="output file name prefix, e.g. final_")
    ap.add_argument("--out", type=Path, default=OUT_DIR, help="output directory (default build/stills)")
    a = ap.parse_args()
    if a.spp < 0 or a.sample_batch < 1:
        ap.error("--spp must be nonnegative and --sample-batch must be positive")
    if a.max_steps < 0:
        ap.error("--max-steps must be nonnegative")
    products = [p.strip() for p in a.products.split(",") if p.strip()]
    if not products or any(not p.isidentifier() for p in products):
        ap.error("--products requires comma-separated prim names")
    if not a.scene.is_file():
        ap.error(f"scene does not exist: {a.scene}")
    ghost_for = {"auto": GHOST_DEFAULT, "on": set(products), "off": set()}[a.ghost]
    missing = render(a.scene.resolve(), products, a.res, a.spp, step_cap(a.max_steps, a.spp), ghost_for,
                     a.qc, a.prefix, a.out.resolve(), a.sample_batch)
    if missing:
        print(f"FAILED: no frame captured for {', '.join(missing)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
