"""Publish completed files on the destination filesystem."""
from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import uuid


@contextmanager
def new_output(destination):
    temporary = destination.with_name(f"_{uuid.uuid4().hex}{destination.suffix}")
    try:
        yield temporary
        if os.name == "nt":
            temporary.rename(destination)
        else:
            os.link(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def replacement(destination, *, suffix=None):
    """Replace a file only after its writer closes successfully."""
    with NamedTemporaryFile(dir=destination.parent, suffix=suffix or destination.suffix,
                            delete=False) as stream:
        temporary = Path(stream.name)
    try:
        yield temporary
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
