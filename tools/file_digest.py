"""Compute a SHA-256 checksum without loading the entire file into memory."""
import hashlib
from pathlib import Path


def file_sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
