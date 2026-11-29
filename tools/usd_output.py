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
