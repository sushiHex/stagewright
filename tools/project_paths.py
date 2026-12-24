"""Repository paths and the default procedural model."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "models" / "wind_tunnel"
SCENE = MODEL / "scenes" / "present.usda"
PUBLIC_STILLS = ("hero", "detail", "main", "wake", "qc_main")
# Canonical render outputs, written by render.py and render_motion.py and read by the checks and build_media.py.
STILLS = ROOT / "build" / "stills"
MOVIES = ROOT / "build" / "out"
# Receipt for the accepted loop, written by check_loop.py and required by build_share.py.
LOOP_RECORD = ROOT / "build" / "checks" / "orbit360_verified.json"


def frame_directory(product):
    return ROOT / "build" / "frames" / product.lower()


# Output cadence belongs to each authored motion, shared by builder and renderer.
MOTION_SETTINGS = {
    "Dolly": {"fps": 24, "frames": 216, "loop": False},
    "Orbit360": {"fps": 24, "frames": 360, "loop": True},
}
