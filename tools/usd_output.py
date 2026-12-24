"""Write USD layers and portable local asset identifiers."""
import os
from pathlib import Path

from output_files import new_output


def asset_identifier(source, directory):
    """Anchor a filesystem asset to its layer, including files in child folders."""
    try:
        relative = Path(os.path.relpath(source, directory)).as_posix()
    except ValueError:  # Windows paths on different drives.
        return Path(source).absolute().as_posix()
    return relative if relative.startswith("../") else "./" + relative


def export_new_layer(layer, destination):
    with new_output(destination) as temporary:
        if not layer.Export(str(temporary)):
            raise RuntimeError("USD layer export failed")


def export_over(stage, sources, destination):
    """Write the stage's root layer over `sources`, naming each one relative to the new file."""
    from pxr import Sdf  # here because render.py imports this module and must never load pxr

    layer = Sdf.Layer.CreateAnonymous()
    layer.TransferContent(stage.GetRootLayer())
    layer.subLayerPaths = [asset_identifier(source, destination.parent) for source in sources]
    export_new_layer(layer, destination)
