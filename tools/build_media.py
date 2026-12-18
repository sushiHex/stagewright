"""Refresh public media from the presentation scene's fixed output paths."""
from pathlib import Path
import shutil
import tempfile

from gpu_work import GpuPacer

from project_paths import MODEL, MOVIES, PUBLIC_STILLS, MOTION_SETTINGS, STILLS


def main():
    gpu = GpuPacer()
    from image_io import ImageCodec

    # A fixed allowlist keeps blueprint-car renders in build/private out of media.
    media = MODEL / "media"
    media.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=media) as temporary, ImageCodec() as codec:
        staged = Path(temporary)
        for name in PUBLIC_STILLS:
            with gpu.batch():
                codec.write_rgb(staged / f"{name}.jpg",
                                codec.read_rgb(STILLS / f"final_{name}.png"))
        for product in MOTION_SETTINGS:
            name = product.lower() + ".mp4"
            shutil.copyfile(MOVIES / name, staged / name)
        for path in staged.iterdir():
            path.replace(media / path.name)


if __name__ == "__main__":
    main()
