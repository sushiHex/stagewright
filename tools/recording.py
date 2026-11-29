"""Read recorded world poses in their original precision and xyzw order."""
import numpy as np


def read_samples(directory, count=None):
    with np.load(directory / "poses.npz", allow_pickle=False) as data:
        paths, poses, seconds = data["paths"], data["poses"], data["seconds"]
    if paths.ndim != 1 or not paths.size or len(set(paths)) != paths.size:
        raise ValueError("Expected distinct recorded body paths")
    if (seconds.ndim != 1 or not seconds.size or poses.shape != (seconds.size, paths.size, 7)
            or (count is not None and count != seconds.size)):
        raise ValueError("Pose dimensions do not match the sample times and body paths")
    if not np.isfinite(poses).all() or not np.any(poses[..., 3:], axis=-1).all():
        raise ValueError("Expected finite poses and nonzero quaternions")
    return list(map(str, paths)), poses, seconds


def unit_quaternions(q):
    lengths = np.linalg.norm(q, axis=-1, keepdims=True)
    if not np.isfinite(lengths).all() or (lengths == 0).any():
        raise ValueError("Expected finite, nonzero quaternion lengths")
    return q / lengths
