"""Sculpting for living things: volumes that melt into each other like clay, cut and pressed, then skinned as one mesh.

c = Clay((x0, y0, z0), (x1, y1, z1), voxel)       the block of space to work in
c.ball / c.limb / c.fold                          add; cut=True takes away; pair=True does the other side (x) too; k = how softly it melts in
c.at = Matrix                                     moves what is added after it
p.clay("Stone", c, faces)                         into the piece
"""
import math

import numpy as np
import openvdb
from mathutils import Euler, Matrix, Vector


def spline(points, steps=6):
    """Smooth line through points of any number of coordinates."""
    P = np.array([tuple(q) for q in points], float)
    if len(P) < 3:
        return P
    E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = [P[0]]
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        for s in range(1, steps + 1):
            t = s / steps
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


class Clay:
    def __init__(self, lo, hi, voxel, base=None):
        """base: a Matrix that stands the whole block somewhere else; everything else is told in the block's own space."""
        self.base = base or Matrix.Identity(4)
        W = np.array([self.base @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        lo, hi = W.min(0), W.max(0)
        self.both = False                               # everything twice, left and right of the block's own x = 0
        self.lo, self.v = np.array(lo, float), voxel
        n = np.ceil((np.array(hi, float) - self.lo) / voxel).astype(int) + 1
        self.d = np.full(n, 9., np.float32)
        self.at = Matrix.Identity(4)

    def _near(self, points, reach, pair):
        """The part of the block near these local points: index slices and the local coordinates there."""
        P = [tuple(q) for q in points]
        if pair:
            P += [(-x, y, z) for x, y, z in P]
        W = [self.at @ Vector(q) for q in P]
        if self.both:
            W += [Vector((-q.x, q.y, q.z)) for q in W]
        W = np.array([self.base @ q for q in W])
        reach *= self.size()
        a = np.clip(np.floor((W.min(0) - reach - self.lo) / self.v).astype(int), 0, None)
        b = np.minimum(np.ceil((W.max(0) + reach - self.lo) / self.v).astype(int) + 1, self.d.shape)
        if (a >= b).any():
            return None, None
        ax = [self.lo[i] + self.v * np.arange(a[i], b[i], dtype=np.float32) for i in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij", sparse=True)
        for M in (self.base, self.at):
            m = np.array(M.inverted(), np.float32)
            X, Y, Z = (m[i, 0] * X + m[i, 1] * Y + m[i, 2] * Z + m[i, 3] for i in range(3))
            if self.both and M is self.base:
                X = np.abs(X)
        L = [X, Y, Z]
        if pair:
            L[0] = np.abs(L[0])
        return tuple(slice(i, j) for i, j in zip(a, b)), L

    def size(self):
        return abs((self.base @ self.at).to_3x3().determinant()) ** (1 / 3)

    def _join(self, where, d, k, cut):
        d = d * self.size()
        k *= self.size()
        old = self.d[where]
        if cut:
            d, old = -d, old
            h = np.maximum(k - np.abs(old - d), 0) / k if k else 0
            self.d[where] = np.maximum(old, d) + h * h * k / 4
        else:
            h = np.maximum(k - np.abs(old - d), 0) / k if k else 0
            self.d[where] = np.minimum(old, d) - h * h * k / 4

    def ball(self, at, size, rot=(0, 0, 0), k=.05, cut=False, pair=False):
        r = np.array(size, float) / 2
        w, L = self._near([at], r.max() + k + 3 * self.v, pair)
        if w is None:
            return
        R = np.array(Euler([math.radians(a) for a in rot]).to_matrix().transposed())
        q = [L[i] - at[i] for i in range(3)]
        q = [R[i, 0] * q[0] + R[i, 1] * q[1] + R[i, 2] * q[2] for i in range(3)]
        k0 = np.sqrt(sum((a / b) ** 2 for a, b in zip(q, r)))
        k1 = np.sqrt(sum((a / (b * b)) ** 2 for a, b in zip(q, r))) + 1e-6
        self._join(w, np.where(k0 < .2, (k0 - 1) * r.min(), k0 * (k0 - 1) / k1), k, cut)

    def limb(self, points, radii, k=.05, cut=False, pair=False, smooth=5, flat=None):
        """Bar along points with its own radius at each. flat = (direction, factor): thinner that way, a ribbon or a lock of hair."""
        if not hasattr(radii, "__len__"):
            radii = [radii] * len(points)
        S = spline([(*q, r) for q, r in zip(points, radii)], smooth)
        S[:, 3] = np.maximum(S[:, 3], 1e-3)
        w, L = self._near(S[:, :3], S[:, 3].max() + k + 3 * self.v, pair)
        if w is None:
            return
        S = S.copy()
        if flat:
            f = np.array(Vector(flat[0]).normalized())
            g = 1 / flat[1] - 1
            s = sum(f[i] * L[i] for i in range(3))
            L = [L[i] + g * f[i] * s for i in range(3)]
            S[:, :3] += g * (S[:, :3] @ f)[:, None] * f
        best = None
        for a, b in zip(S, S[1:]):
            e = b[:3] - a[:3]
            q = [L[i] - a[i] for i in range(3)]
            t = np.clip(sum(q[i] * e[i] for i in range(3)) / max(float(e @ e), 1e-9), 0, 1)
            d = np.sqrt(sum((q[i] - e[i] * t) ** 2 for i in range(3))) - (a[3] + (b[3] - a[3]) * t)
            best = d if best is None else np.minimum(best, d)
        self._join(w, best * (flat[1] if flat else 1), k, cut)

    def fold(self, rows, folds=11, k=.05, turn=0., seed=1, cut=False, sharp=.6):
        """Hanging cloth round the local z axis. rows = (z, rx, ry, y, depth of the folds), from the hem up."""
        rows = sorted(rows)
        Zs, V = np.array([r[0] for r in rows], float), np.array([r[1:] for r in rows], float)
        big = V[:, :2].max() + V[:, 3].max() + abs(V[:, 2]).max()
        w, (X, Y, Z) = self._near([(0, 0, Zs[0]), (0, 0, Zs[-1])], big + k, False)
        S = spline(np.column_stack([Zs, V]), 8)
        f = [np.interp(Z, S[:, 0], S[:, i]) for i in range(1, 5)]
        y = Y - f[2]
        a = np.arctan2(y / f[1], X / f[0])
        rng = np.random.default_rng(seed)
        wave = a * folds + turn * Z
        for h in range(1, 4):                           # no two folds alike
            wave = wave + rng.uniform(.5, .9) / h * np.sin(h * a + rng.uniform(0, 6.3) + rng.uniform(-.25, .25) * Z)
        crest = np.abs(np.sin(wave / 2)) ** sharp        # broad rounds, sharp valleys
        rad = np.sqrt((X / f[0]) ** 2 + (y / f[1]) ** 2)
        d = (rad - 1) * np.minimum(f[0], f[1]) + f[3] * (1 - crest)
        d = np.maximum(d * .75, np.maximum(Zs[0] - Z, Z - Zs[-1]))
        self._join(w, d, k, cut)

    def score(self, points, width, depth, along=(0, 1, 0), reach=.15, pair=False, smooth=5):
        """A line drawn on the skin, equally deep everywhere, seen from the direction along. depth < 0 raises it."""
        P, f = spline(points, smooth), np.array(Vector(along).normalized())
        w, L = self._near([*(P + f * reach), *(P - f * reach)], width, pair)
        if w is None:
            return
        s = sum(f[i] * L[i] for i in range(3))
        best = None
        for a, b in zip(P, P[1:]):
            e = b - a - f * ((b - a) @ f)
            q = [L[i] - a[i] - f[i] * (s - a @ f) for i in range(3)]
            t = np.clip(sum(q[i] * e[i] for i in range(3)) / max(float(e @ e), 1e-9), 0, 1)
            d = np.sqrt(sum((q[i] - e[i] * t) ** 2 for i in range(3)))
            d = np.where(np.abs(s - (a + (b - a) * .5) @ f) < reach + abs((b - a) @ f), d, 9.)
            best = d if best is None else np.minimum(best, d)
        self.d[w] += depth * self.size() * np.clip(1 - best / width, 0, 1) ** 1.5

    def mark(self):
        """Remembers the skin as it is now, for drop and lock."""
        self.base_d = self.d.copy()

    def drop(self, point, toward):
        """Where a line from point first meets the marked skin; None if it misses."""
        M = self.base @ self.at
        a, f = np.array(M @ Vector(point)), np.array((M.to_3x3() @ Vector(toward)).normalized())
        for i in range(1200):
            q = np.round((a - self.lo) / self.v).astype(int)
            d = self.base_d[tuple(q)] if (q >= 0).all() and (q < self.base_d.shape).all() else 9.
            if d < 0:
                return M.inverted() @ Vector(a)
            a = a + f * max(self.v * .5, min(d, 9.) * .5 if d < 1 else self.v)
        return None

    def lock(self, guide, w, k=.012, strands=3, lift=.5, tip=.18):
        """Lock of hair or mane lying on the marked skin. guide = (point outside, direction inwards), from root to tip."""
        G = spline([(*a, *b) for a, b in guide], 3)
        P = [(self.drop(g[:3], g[3:]), Vector(g[3:]).normalized()) for g in G]
        P = [q for q in P if q[0]]
        if len(P) < 4:
            return
        n = len(P) - 1
        for j in range(strands):
            o = (j - (strands - 1) / 2) / max(1, strands / 2)
            pts, rad = [], []
            for i, (q, inn) in enumerate(P):
                t = i / n
                side = (P[min(n, i + 1)][0] - P[max(0, i - 1)][0]).cross(inn).normalized()
                pts.append(q + side * o * w * (1 - t ** 2.2) * (.55 + .45 * math.sin(math.pi * min(1, t + .25))) - inn * w * (lift * (.35 + t * .65) - .2 + (.12 if j % 2 else 0)))
                rad.append(w * .5 * (tip + (1 - tip) * math.sin(math.pi * min(1, .3 + t * .68)) ** .8))
            self.limb(pts, rad, k=k, smooth=1)

    def press(self, fn, points, reach, pair=False):
        """Moves the skin outwards by fn(x, y, z), in local coordinates, near points."""
        w, L = self._near(points, reach, pair)
        self.d[w] -= fn(*L) * self.size()

    def melt(self, other, k=.05):
        """Another block of the same size and place joins this one."""
        self._join(tuple(slice(None) for _ in range(3)), other.d, k, False)

    def skin(self):
        """Corners and quads, looking outwards."""
        g = openvdb.FloatGrid(9.)
        band = 4 * self.v
        g.copyFromArray(np.clip(self.d, -band, band))
        P, T, Q = g.convertToPolygons(isovalue=0., adaptivity=0.)
        return P * self.v + self.lo, T, Q
