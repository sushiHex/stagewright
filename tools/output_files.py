"""Publish completed files on the destination filesystem, and lock a frame directory."""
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
    """Replace a file only after its writer closes successfully and has written something."""
    with NamedTemporaryFile(dir=destination.parent, suffix=suffix or destination.suffix,
                            delete=False) as stream:
        temporary = Path(stream.name)
    try:
        yield temporary
        if not temporary.stat().st_size:
            raise RuntimeError(f"Nothing was written for {destination}")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def frame_access(directory):
    """Hold a frame directory while its frames or their video are written or checked."""
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / "_sequence.lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise RuntimeError(f"Frame directory is busy: {directory}. If a worker was killed, remove {lock} only after it stops.") from None
    try:
        yield
    finally:
        lock.unlink()
