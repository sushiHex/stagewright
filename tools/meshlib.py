# Small Warp mesh kit shared by the build scripts. Pure geometry: no pxr import here.
#
# Every builder returns (points, faces): points is an (N, 3) float array, faces is a list of
# vertex-index lists wound counter-clockwise seen from outside (USD rightHanded orientation).
# Mesh merges parts and computes creased face-varying normals, so flat faces stay flat
# and curved strips stay smooth without hand-authored smoothing groups.
import itertools

import numpy as np

import mesh_compute as compute


def newell(p):
    """Unnormalised polygon normal (length = 2 x area) of an ordered (k, 3) point array."""
    q = np.roll(p, -1, axis=0)
    return np.array([
        np.sum((p[:, 1] - q[:, 1]) * (p[:, 2] + q[:, 2])),
        np.sum((p[:, 2] - q[:, 2]) * (p[:, 0] + q[:, 0])),
        np.sum((p[:, 0] - q[:, 0]) * (p[:, 1] + q[:, 1])),
    ])


def _indexed(rows, decimals):
    """Rounded float32 rows as (unique rows, index of each input row)."""
    values, index = np.unique(np.round(rows, decimals).astype(np.float32), axis=0, return_inverse=True)
    return values, index.reshape(-1).astype(np.int32)


class Mesh:
    """Separate (points, faces) parts as one mesh, with creased face-varying normals and, given a
    texture tile or explicit uv, face-varying UVs."""

    def __init__(self, *parts, crease=35.0, tile=None, uv=None, origin=(0.0, 0.0, 0.0)):
        counts, indices, start = [], [], 0
        for points, faces in parts:
            counts += map(len, faces)
            indices += [i + start for face in faces for i in face]
            start += len(points)
        self.points = np.vstack([points for points, _ in parts])
        self.counts, self.indices = np.array(counts, np.int32), np.array(indices, np.int32)
        self.normals, projected = compute.corners(self.points, self.counts, self.indices, crease, tile, origin)
        self.uv = projected if uv is None else uv

    def st(self):
        """Face-varying UVs as (values, indices), or None without UVs."""
        return None if self.uv is None else _indexed(self.uv, 6)

    def arrays(self):
        """counts, indices, points, normal values, normal indices (face-varying, indexed)."""
        return self.counts, self.indices, self.points.astype(np.float32), *_indexed(self.normals, 5)


def order_faces(points, ids, centre):
    """Order the vertices of planar convex faces, ids (faces, k), CCW seen from outside a solid
    around centre."""
    corners = points[ids]
    middle = corners.mean(axis=1)
    n = middle - centre
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    u = np.cross(n, np.where(np.abs(n[:, :1]) < 0.9, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(n, u)
    d = corners - middle[:, None]
    angle = np.arctan2((d * v[:, None]).sum(axis=2), (d * u[:, None]).sum(axis=2))
    return np.take_along_axis(ids, np.argsort(angle, axis=1), axis=1).tolist()


# A chamfered box has three vertices per corner: vertex 3 * s + k reaches full size along axis k.
_SIGNS = np.array(list(itertools.product((-1, 1), repeat=3)))
_BOX_SIDES = [[3 * s + k for s in range(8) if _SIGNS[s, k] == sign] for k in range(3) for sign in (-1, 1)]
_BOX_EDGES = [[3 * s + axis for s in range(8) if (_SIGNS[s, k], _SIGNS[s, j]) == signs for axis in (k, j)]
              for k, j in ((0, 1), (0, 2), (1, 2)) for signs in itertools.product((-1, 1), repeat=2)]
_BOX_FACES = np.array(_BOX_SIDES + _BOX_EDGES), np.arange(24).reshape(8, 3)


def chamfered_box(lo, hi, c):
    """Axis-aligned box from lo to hi with every edge chamfered by c (26 faces, 24 points)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    m, h = (lo + hi) / 2, (hi - lo) / 2
    c = min(c, 0.45 * float(h.min()))
    pts = (m + _SIGNS[:, None] * (h - c * (1 - np.eye(3)))).reshape(-1, 3)
    return pts, [face for ids in _BOX_FACES for face in order_faces(pts, ids, m)]


def u_profile(half_w, height, radius, n_arc):
    """Open 'U' cross-section in (x, z): up the left side, across the top through two rounded
    corners, down the right side. The floor closes the fourth side (three-quarter open jet)."""
    return compute.profile(half_w, 0.0, height, radius, n_arc, False)


def rounded_rect(half_w, z_lo, z_hi, radius, n_arc=6):
    """Closed rounded rectangle in (x, z), counter-clockwise in the (x, z) plane."""
    return compute.profile(half_w, z_lo, z_hi, radius, n_arc, True)


def at_station(profile, y):
    """An (x, z) cross-section as 3D points in the plane at y."""
    return np.stack([profile[:, 0], np.full(len(profile), y), profile[:, 1]], 1)


def loft(rings, closed):
    """Skin consecutive rings. rings: (k, 3) arrays with equal k."""
    return np.vstack(rings), compute.loft_faces(len(rings), len(rings[0]), closed)


def disc(cx, cy, z_top, z_bot, radius, n=128):
    """Closed cylinder slab (top n-gon, side band, bottom n-gon)."""
    pts = compute.rings((cx, cy, 0.), (0., 0., 1.), [radius, radius],
                        [z_top, z_bot], n, xy=True).reshape(-1, 3)
    return pts, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + compute.loft_faces(2, n, True, flip=True)


def annulus(cx, cy, z_top, z_bot, r_in, r_out, n=128):
    """Flat ring with inner and outer side bands."""
    pts = compute.rings((cx, cy, 0.), (0., 0., 1.), [r_in, r_in, r_out, r_out],
                        [z_bot, z_top, z_top, z_bot], n, xy=True).reshape(-1, 3)
    return pts, compute.loft_faces(4, n, True, flip=True)


def signed_volume(points, faces):
    """Positive for a closed mesh wound outward."""
    triangles = np.asarray(points, float)[[(f[0], b, c) for f in faces for b, c in zip(f[1:], f[2:])]]
    return float(np.sum(triangles[:, 0] * np.cross(triangles[:, 1], triangles[:, 2]))) / 6.0


def orient_outward(points, faces, probe_face, outward):
    """Flip every face if probe_face's normal disagrees with the given outward direction."""
    if newell(np.asarray(points)[faces[probe_face]]) @ np.asarray(outward, float) < 0:
        return [f[::-1] for f in faces]
    return faces


def orient_closed(points, faces):
    """Flip every face of a closed mesh that is wound inward."""
    return [f[::-1] for f in faces] if signed_volume(points, faces) < 0 else faces


def tube(rings):
    """Skin rings (each a closed loop of k points) into a tube wound outward, with end caps
    facing away from it."""
    pts, faces = loft(rings, closed=True)
    centres = [np.asarray(r, float).mean(axis=0) for r in (rings[0], rings[1], rings[-2], rings[-1])]
    # Side faces: outward means away from their own ring's centroid.
    f0 = faces[0]
    if newell(pts[f0]) @ (pts[f0].mean(axis=0) - centres[0]) < 0:
        faces = [f[::-1] for f in faces]
    # Each cap faces away along the path's own direction at that end (not the overall
    # first-to-last direction, which is perpendicular to both ends of a U-shaped path).
    k = len(rings[0])
    first, last = list(range(k)), list(range(len(pts) - k, len(pts)))
    if newell(pts[first]) @ (centres[1] - centres[0]) > 0:
        first.reverse()
    if newell(pts[last]) @ (centres[3] - centres[2]) < 0:
        last.reverse()
    return pts, faces + [first, last]


def sweep(path, section, binormal):
    """Sweep a closed 2D section along an open polyline. A section point (n, b) lands at
    P + n * N + b * B, where B is the fixed binormal and N = T x B. For a u_profile path in an
    XZ plane with B = +Y, N points away from the profile centre, so n is an outward offset and
    b runs upstream. Returns a closed, outward-wound mesh with capped ends."""
    return tube(compute.sweep_rings(path, section, binormal))


def rect_section(n0, n1, b0, b1):
    return np.array([(n0, b0), (n1, b0), (n1, b1), (n0, b1)])


def circle_section(r, n):
    return compute.rings((0., 0., 0.), (0., 0., 1.), [r], [0.], n, xy=True)[0, :, :2]


def resample(path, spacing, margin):
    """Points every `spacing` along a polyline (arc length), keeping `margin` clear of each end."""
    return compute.resample(path, spacing, margin)


def ngon_prism(centre, axis, radius, height, n=6, spin=0.0, chamfer=0.0):
    """Closed n-gon prism from centre along axis (a hex bolt head when n = 6). With chamfer > 0
    the far cap is inset by that much, giving the head a bevelled top."""
    radii, heights = [radius], [0.]
    if chamfer > 0:
        radii.append(radius)
        heights.append(height - chamfer)
    radii.append(radius - chamfer)
    heights.append(height)
    return tube(compute.rings(centre, axis, radii, heights, n, spin))
