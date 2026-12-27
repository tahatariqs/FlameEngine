"""Dark matter: something black, thick and alive that comes up out of the floor in any shape: the head of a dragon, three of them, a giant hand, a snake, a person, spikes, a pool, or lines
of your own. It is a real body, not a picture: necks with thickness, open jaws, horns, drips that fall off, and inside it is as deep as the night. What comes out is what `flame.liquid`
reads: a run of meshes of size 1, first the coming up, then a loop, so one run serves every length, size and colour, in a preview, over a film and in the game."""
from __future__ import annotations

import json
import math

import numpy as np

from .flow3d import _net

VERSION = 2
SHAPES = {"dragon": "one neck with a horned head and open jaws", "hydra": "three of them", "hand": "a giant hand that reaches up and closes", "snake": "a long body in coils with a raised head",
          "man": "a dark twin of a person", "spikes": "a crown of crooked spires", "pool": "a boiling pool that throws up arms", "strokes": "your own lines"}
RISE, LOOP, FPS = 1.0, 2.5, 24
TAU = 2 * math.pi


class Body:
    """What one moment is made of: capsules that are thick at one end and thin at the other, run together where they meet."""

    def __init__(self):
        self.soft, self.fine, self.cut = [], [], []

    def cap(self, a, b, ra, rb, mark=0.0, fine=False):
        (self.fine if fine else self.soft).append((np.asarray(a, float), np.asarray(b, float), float(ra), float(rb), mark))

    def hole(self, a, b, ra, rb):
        self.cut.append((np.asarray(a, float), np.asarray(b, float), float(ra), float(rb), 0.0))

    def tube(self, P, R, mark=0.0, fine=False):
        for i in range(len(P) - 1):
            self.cap(P[i], P[i + 1], R[i], R[i + 1], mark, fine)


def _curve(points, n=18) -> np.ndarray:
    """A soft line through points, with even steps."""
    from scipy.interpolate import make_interp_spline
    P = np.asarray(points, float)
    if len(P) < 3:
        return P[0] + (P[-1] - P[0]) * np.linspace(0, 1, n)[:, None]
    u = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-4))]
    f = make_interp_spline(u, P, k=min(3, len(P) - 1))
    q = f(np.linspace(0, u[-1], 200))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, q[:, i]) for i in range(3)], 1)


def _part(P, R, g):
    """The first `g` of a line; what is drawn is thinner while it still grows."""
    s = np.linspace(0, 1, len(P)) * max(g, 0.02)
    u = np.linspace(0, 1, len(P))
    return np.stack([np.interp(s, u, P[:, i]) for i in range(3)], 1), np.asarray(R, float) * (0.35 + 0.65 * min(1, g * 1.3))


def _ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _head(B: Body, at, way, h, open_=0.55, roll=0.0) -> None:
    """A dragon's head of length `h`: long jaws that stand open, heavy brows over burning eyes, swept horns, teeth."""
    f = np.asarray(way, float)
    f = f / max(np.linalg.norm(f), 1e-6)
    s = np.cross(f, (0, 1, 0))
    s = s / max(np.linalg.norm(s), 1e-6)
    u = np.cross(s, f)
    if roll:
        s, u = s * math.cos(roll) + u * math.sin(roll), u * math.cos(roll) - s * math.sin(roll)
    p = lambda x, y, z=0.0: np.asarray(at) + (f * x + u * y + s * z) * h
    B.cap(p(-0.12, 0), p(0.26, 0.05), 0.22 * h, 0.20 * h)
    B.cap(p(0.26, 0.06), p(0.92, 0.02), 0.155 * h, 0.085 * h)
    B.cap(p(0.86, 0.08), p(0.97, 0.05), 0.065 * h, 0.06 * h, fine=True)
    c, d = math.cos(open_), math.sin(open_)
    j = lambda x, y, z=0.0: p(0.06 + x * c + y * d, -0.13 - x * d + y * c, z)
    B.cap(j(0, 0), j(0.40, -0.02), 0.13 * h, 0.085 * h)
    B.cap(j(0.40, -0.02), j(0.80, 0.03), 0.085 * h, 0.05 * h)
    for q in (-1, 1):
        B.cap(p(0.10, 0.17, 0.15 * q), p(0.46, 0.17, 0.10 * q), 0.075 * h, 0.035 * h, fine=True)  # the brow
        B.cap(p(0.28, 0.115, 0.165 * q), p(0.37, 0.105, 0.135 * q), 0.040 * h, 0.026 * h, 1.0, True)  # the eye under it
        H = np.array([p(0.02, 0.15, 0.13 * q), p(-0.30, 0.33, 0.22 * q), p(-0.66, 0.42, 0.29 * q), p(-1.02, 0.62, 0.27 * q)])
        B.tube(_curve(H, 7), np.linspace(0.085, 0.008, 7) * h, fine=True)
        H = np.array([p(-0.02, -0.02, 0.19 * q), p(-0.28, 0.0, 0.34 * q), p(-0.58, 0.08, 0.40 * q)])
        B.tube(_curve(H, 5), np.linspace(0.07, 0.008, 5) * h, fine=True)
        H = np.array([j(0.05, -0.05, 0.10 * q), j(-0.15, -0.20, 0.20 * q), j(-0.38, -0.28, 0.24 * q)])
        B.tube(_curve(H, 4), np.linspace(0.05, 0.006, 4) * h, fine=True)
        for i, (x, k) in enumerate(((0.88, 0.17), (0.74, 0.11), (0.60, 0.13), (0.46, 0.10))):
            w = (0.055 + 0.055 * (0.92 - x) / 0.5) * q
            B.cap(p(x, -0.03, w), p(x + 0.015, -0.07 - k, w * 1.05), 0.034 * h, 0.006 * h, 0.75, True)
            if i < 3:
                B.cap(j(x - 0.12, 0.05, w * 0.9), j(x - 0.11, 0.06 + k * 0.85, w), 0.030 * h, 0.006 * h, 0.75, True)
    B.cap(p(0.05, 0.22), p(-0.20, 0.42), 0.06 * h, 0.008 * h, fine=True)


def _drips(B: Body, P, R, x, rng, much=5) -> None:
    """What it is made of does not hold: it hangs off in threads, a drop comes loose and falls. Whole turns only, so the loop closes."""
    for _ in range(much):
        i = int(rng.integers(len(P) // 6, max(len(P) // 6 + 1, len(P) - 3)))
        late, long = rng.random(), rng.uniform(0.5, 1.0)
        q = (x + late) % 1.0
        a = P[i] - (0, R[i] * 0.6, 0)
        if a[1] < 0.06:
            continue
        L = 0.10 * long * min(1.0, q / 0.55) if q < 0.55 else 0.10 * long * max(0.0, 1 - (q - 0.55) / 0.15)
        B.cap(a, a - (0, L + 0.004, 0), 0.016, 0.005, fine=True)
        if q > 0.52:
            y = a[1] - 0.10 * long - 1.6 * ((q - 0.52) * LOOP) ** 2 * 0.5
            if y > 0:
                B.cap((a[0], y, a[2]), (a[0], y + 0.018, a[2]), 0.010, 0.004, fine=True)


def _neck(B, base, tip, way, g, x, rng, thick, head, drips=5, fins=True, deep=0.05) -> None:
    """A neck in an S from `base` to `tip`, with a head that looks along `way`."""
    base, tip, way = (np.asarray(q, float) for q in (base, tip, way))
    side = np.cross(way, (0, 1, 0))
    side = side / max(np.linalg.norm(side), 1e-6)
    late = rng.random() * TAU
    sway = side * 0.030 * math.sin(TAU * x + late) + np.array([0, 0.018, 0]) * math.sin(TAU * x * 2 + late) + way * 0.030 * math.sin(TAU * x + late + 1.2)
    back, up = -way * np.array([1, 0, 1]), np.array([0, 1.0, 0])
    high = tip[1] - base[1]
    P = _curve([base - up * deep, base + up * high * 0.45 + back * 0.05 + sway * 0.3, base * 0.55 + tip * 0.45 + up * high * 0.62 + back * 0.12 + sway * 0.7, tip + sway], 20)
    R = np.interp(np.linspace(0, 1, 20), [0, 0.12, 0.5, 1], [1.7, 1.15, 0.92, 0.72]) * thick
    P, R = _part(P, R, g)
    B.tube(P, R)
    if fins:
        for i in range(2, 18, 2):  # a comb of spines down its back
            d = P[i + 1] - P[i - 1]
            n = np.cross(side, d)
            n = n / max(np.linalg.norm(n), 1e-6)
            n = n if np.dot(n, back + up * 0.4) > 0 else -n
            B.cap(P[i] + n * R[i] * 0.8, P[i] + n * R[i] * 2.1 - d * 0.9, R[i] * 0.34, 0.003, fine=True)
    look = (P[-1] - P[-3]) * (1 - g) + way * max(g, 0.01)
    k = head * min(1.0, 0.25 + 0.75 * max(0.0, (g - 0.25) / 0.6))
    _head(B, P[-1], look + side * 0.12 * math.sin(TAU * x + late), k, 0.62 + 0.14 * math.sin(TAU * x * 2 + late) + 0.35 * math.sin(math.pi * min(1, max(0, (g - 0.5) / 0.5))), 0.10 * math.sin(TAU * x + late + 2))
    if g > 0.9:
        _drips(B, P, R, x, rng, drips)


def _hand(B, g, x, rng, deep=0.08) -> None:
    rise = _ease(g * 1.2)
    y = 0.62 * rise - 0.10
    lean = np.array([0.04 * math.sin(TAU * x), 0, -0.10 * rise + 0.03 * math.cos(TAU * x)])
    wrist = np.array([0, y - 0.17, 0]) + lean * 0.7
    P = _curve([(0, -deep, 0.04), (0.02, wrist[1] * 0.5, 0.07), wrist], 9)
    B.tube(P, np.linspace(0.13, 0.062, 9))
    palm = np.array([0, y, 0]) + lean
    for q in (-0.075, -0.025, 0.025, 0.075):
        B.cap(wrist + (q * 0.5, 0.01, 0), palm + (q * 1.05, 0.03, 0), 0.044, 0.042)
    shut = 0.35 + 0.95 * (1 - min(1, max(0, (g - 0.45) / 0.35))) + 0.28 * (0.5 + 0.5 * math.sin(TAU * x))
    for i, (q, L) in enumerate(((-0.092, 0.25), (-0.032, 0.30), (0.030, 0.285), (0.090, 0.22), (0.10, 0.19))):
        thumb = i == 4
        a, own = palm + ((q * 1.1, 0.04, 0) if not thumb else (0.08, -0.085, -0.01)), shut + 0.10 * math.sin(TAU * x + i * 0.9)
        out, bend, r = np.array([math.sin(q * 4.2) if not thumb else 0.85, 0.0, 0.0]), (0.15 if not thumb else 0.3), 0.034 if not thumb else 0.038
        for j, k in enumerate((0.44, 0.32, 0.24)):
            bend += own * (0.42, 0.75, 0.62)[j]
            d = np.array([out[0] * math.cos(bend * 0.5), math.cos(bend), -math.sin(bend)])
            b = a + d / np.linalg.norm(d) * L * k
            B.cap(a, b, r * (1 - 0.14 * j), r * (0.90 - 0.16 * j))
            B.cap(a, a + (0, 0, 0.004), r * (1.14 - 0.14 * j), r * (1.1 - 0.14 * j))
            a = b
        B.cap(a, a + d / np.linalg.norm(d) * 0.085 - (0, 0.012, 0), 0.020, 0.002, 0.6, True)
    if g > 0.9:
        _drips(B, np.vstack([P, palm[None], palm[None] + (0.05, 0, 0), palm[None] - (0.06, 0, 0)]), np.full(12, 0.05), x, rng, 7)


def _man(B, g, x, rng) -> None:
    rise = _ease(g * 1.15)
    y, w = 0.80 * rise - 0.80, 0.012 * math.sin(TAU * x)
    p = lambda a, b, c=0.0: np.array([a + w * b, b + y, c])
    for q in (-1, 1):
        B.tube(np.array([p(0.075 * q, 0.40), p(0.105 * q, 0.21, -0.02), p(0.12 * q, -0.05, 0.02)]), (0.070, 0.056, 0.060))
        A = np.array([p(0.145 * q, 0.68), p(0.22 * q, 0.55, 0.03), p(0.225 * q + w, 0.41, -0.05)])
        B.tube(A, (0.058, 0.046, 0.036))
        for k in range(3):
            B.cap(A[2], A[2] + (0.02 * (k - 1) + 0.01 * q, -0.10, -0.03), 0.017, 0.002, 0.4, True)
        B.cap(p(0.040 * q, 0.868, -0.082), p(0.016 * q, 0.858, -0.092), 0.013, 0.009, 1.0, True)
    B.cap(p(0, 0.44), p(0, 0.66), 0.095, 0.125)
    B.cap(p(0, 0.70), p(0, 0.86), 0.05, 0.088)
    for k in range(9):  # it burns upward in ragged points: hair, shoulders
        a, z = TAU * k / 9, 0.5 + 0.5 * math.sin(TAU * (x * 2 + k * 0.37))
        B.cap(p(0.05 * math.cos(a), 0.90, 0.05 * math.sin(a)), p(0.10 * math.cos(a), 1.0 + 0.05 * z, 0.09 * math.sin(a) + 0.04), 0.034, 0.003, fine=True)
    if g > 0.9:
        P = np.array([p(0.2 * math.cos(i), 0.3 + 0.05 * i, 0.03) for i in range(9)])
        _drips(B, P, np.full(9, 0.02), x, rng, 5)


def _spires(B, g, x, rng, much=17, ring=(0.12, 0.42), tall=0.42, live=0.10) -> None:
    for i in range(much):
        a, r = TAU * (i + rng.uniform(-0.3, 0.3)) / much * 3, rng.uniform(*ring)
        h, late, thick = tall * rng.uniform(0.45, 1.0), rng.random(), rng.uniform(0.7, 1.3)
        k = _ease((g * 1.7 - r * 1.4)) * (1 - live + live * math.sin(TAU * (x + late)))
        if k < 0.04:
            continue
        o = np.array([math.cos(a), 0, math.sin(a)])
        s = np.array([-o[2], 0, o[0]]) * rng.uniform(-0.12, 0.12)
        P = _curve([o * r - (0, 0.04, 0), o * (r + 0.03) + s * 0.5 + (0, h * 0.5 * k, 0), o * (r + 0.13) + s + (0, h * k, 0)], 9)
        B.tube(P, np.linspace(0.052 * thick, 0.003, 9) * (0.5 + 0.5 * k))


def _snake(B, g, x, rng) -> None:
    n = 60
    u = np.linspace(0, 1, n)
    a = TAU * (0.15 + 1.9 * u)
    r = 0.40 - 0.24 * u
    y = 0.035 + 0.19 * np.maximum(0, u - 0.32) + 0.018 * np.sin(a * 3 + TAU * x)
    P = np.stack([r * np.cos(a), y, r * np.sin(a)], 1)
    P = np.vstack([P, _curve([P[-1], P[-1] + (0.02, 0.14, 0.10), (0.02 * math.sin(TAU * x), 0.44, 0.06), (0.03 * math.sin(TAU * x), 0.56 + 0.012 * math.sin(2 * TAU * x), -0.10)], 16)[1:]])
    R = np.interp(np.linspace(0, 1, len(P)), [0, 0.15, 0.6, 1], [0.012, 0.050, 0.068, 0.050])
    P, R = _part(P, R, g)
    B.tube(P, R)
    for i in range(6, len(P) - 2, 3):
        B.cap(P[i] + (0, R[i] * 0.8, 0), P[i] + (P[i - 1] - P[i]) * 0.8 + (0, R[i] * 1.9, 0), R[i] * 0.3, 0.003, fine=True)
    _head(B, P[-1], (P[-1] - P[-3]) * (1 - g) + np.array([0.10 * math.sin(TAU * x), -0.10, -1.0]) * max(g, 0.01), 0.21 * (0.3 + 0.7 * g), 0.62 + 0.15 * math.sin(2 * TAU * x))
    if g > 0.9:
        _drips(B, P[-18:], R[-18:], x, rng, 6)


def _strokes(B, lines, g, x, rng, deep=0.0) -> None:
    for line in lines:
        L = np.asarray(line, float)
        late = rng.random() * TAU
        if deep > 0.05 and L[0, 1] <= 0.02:  # one that stands on the floor comes from below it
            L = np.vstack([[L[0, 0], -deep, L[0, 2], L[0, 3]], L])
        P = _curve(L[:, :3], max(8, 4 * len(L)))
        u = np.linspace(0, 1, len(P))
        P = P + np.stack([np.sin(TAU * x + late + u * 3), 0.6 * np.sin(2 * TAU * x + late + u * 2), np.cos(TAU * x + late + u * 3)], 1) * 0.014 * u[:, None]
        P, R = _part(P, np.interp(u, np.linspace(0, 1, len(L)), L[:, 3]), _ease(g))
        B.tube(P, R)
        if g > 0.9:
            _drips(B, P, R, x, rng, 3)


def body(shape: str, g: float, x: float, seed: int, lines=None, lift: float = 1.0, deep: float = 0.05) -> Body:
    """One moment: `g` = how far it has come up (0 to 1), `x` = where it is in its loop (0 to 1)."""
    B, rng = Body(), np.random.default_rng(seed + 17)
    low = min(1.0, max(0.0, 1 - lift * 1.6))  # creeping: stretched out ahead over the floor
    if shape == "dragon":
        _neck(B, (0, 0, 0.16), (0, 0.10 + 0.50 * lift, -0.04 - 0.16 * low), (0, -0.28 * (1 - low), -1), _ease(g), x, rng, 0.070, 0.33, 7, deep=deep)
        if deep < 0.1 and not low:
            _spires(B, g, x, rng, 9, (0.12, 0.30), 0.16)
    elif shape == "hydra":
        for i, (bx, tx, tz, hi, turn, late) in enumerate(((0, 0, -0.02, 0.56, 0.0, 0.0), (-0.09, -0.27, -0.10, 0.38, -0.42, 0.12), (0.09, 0.28, -0.08, 0.42, 0.42, 0.2))):
            _neck(B, (bx, 0, 0.14), (tx, 0.085 + hi * lift, tz - 0.20 * low), (math.sin(turn), -0.24 * (1 - low), -math.cos(turn)), _ease((g - late) / (1 - late)), x, rng, 0.050, 0.235, 5, deep=deep)
        if deep < 0.1 and not low:
            _spires(B, g, x, rng, 11, (0.14, 0.34), 0.13)
    elif shape == "hand":
        _hand(B, g, x, rng, max(deep, 0.08))
        if deep < 0.1 and not low:
            _spires(B, g, x, rng, 8, (0.14, 0.28), 0.12)
    elif shape == "man":
        _man(B, g, x, rng)
    elif shape == "snake":
        _snake(B, g, x, rng)
    elif shape == "spikes":
        _spires(B, g, x, rng, 23, (0.10, 0.40), 0.55, 0.06)
    elif shape == "pool":
        _spires(B, g, x, rng, 13, (0.03, 0.36), 0.26, 0.55)
    else:
        _strokes(B, lines or [], g, x, rng, deep)
    return B


def _pour(E, M, rows, low, cell, k) -> None:
    """Add capsules to a field. exp(-distance / k) adds up, so they run into each other whatever their order."""
    n = np.array(E.shape)
    for a, b, ra, rb, mark in rows:
        pad = max(ra, rb) + 5 * k
        lo = np.maximum(np.floor((np.minimum(a, b) - pad - low) / cell).astype(int), 0)
        hi = np.minimum(np.ceil((np.maximum(a, b) + pad - low) / cell).astype(int) + 1, n)
        if (hi <= lo).any():
            continue
        X, Y, Z = (low[i] + cell * np.arange(lo[i], hi[i], dtype=np.float32) - np.float32(a[i]) for i in range(3))
        d = (b - a).astype(np.float32)
        dd = max(float(d @ d), 1e-12)
        X, Y, Z = X[:, None, None], Y[None, :, None], Z[None, None, :]
        t = np.clip((X * d[0] + Y * d[1] + Z * d[2]) / np.float32(dd), 0, 1)
        q = np.sqrt((X - t * d[0]) ** 2 + (Y - t * d[1]) ** 2 + (Z - t * d[2]) ** 2) - np.float32(ra) - t * np.float32(rb - ra)
        e = np.exp(np.clip(-q / np.float32(k), -12, 40))
        w = tuple(slice(i, j) for i, j in zip(lo, hi))
        E[w] += e
        if mark:
            M[w] += e * np.float32(mark)


def _cloud(seed: int, n=48, cells=8) -> np.ndarray:
    """Soft noise in a cube that repeats on all sides."""
    from scipy.ndimage import zoom
    a = np.random.default_rng(seed).random((cells,) * 3)
    a = np.pad(a, 3, mode="wrap")
    q = zoom(a, n / cells, order=3, grid_mode=True, mode="grid-wrap")
    c = 3 * n // cells
    q = q[c:c + n, c:c + n, c:c + n]
    return ((q - q.mean()) / q.std()).astype(np.float32)


def _sample(C, P, wide, shift) -> np.ndarray:
    from scipy.ndimage import map_coordinates
    n = C.shape[0]
    Q = (P / wide + (0, -shift, 0)) * n
    return map_coordinates(C, Q.T % n, order=1, mode="grid-wrap")


def moment(shape, g, x, seed, cell, lines=None, lift=1.0, skirt=0.40, clouds=None):
    """(points, triangles, light): one closed mesh; light is 1 in the eyes, less on teeth, points and glowing veins."""
    deep = 0.05 if skirt > 0 else 0.42  # without a pool it comes out of a hole, and its end must never be seen
    B = body(shape, g, x, seed, lines, lift, deep)
    rows = B.soft + B.fine
    A = np.array([q for a, b, *_ in rows for q in (a, b)] or [(0.0, 0, 0)])
    R = max([max(r[2], r[3]) for r in rows] or [0.02])
    k1, k2 = 0.014, 0.0045
    foot = skirt * _ease(g * 1.6)
    lo = np.minimum(A.min(0) - R - 0.05, (-foot - 0.10, -0.06, -foot - 0.10))
    hi = np.maximum(A.max(0) + R + 0.05, (foot + 0.10, 0.06, foot + 0.10))
    lo[1] = -0.06 if skirt > 0 else -deep - 0.02
    low = np.floor(lo / cell) * cell
    n = tuple(int(q) for q in np.ceil((hi - low) / cell) + 1)
    E, F, M = np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)
    _pour(E, M, B.soft, low, cell, k1)
    _pour(F, M, B.fine, low, cell, k2)
    if foot > 0.02:  # the pool it stands in: a torn, lobed edge, thick like tar, that breathes
        X, Y, Z = (low[i] + cell * np.arange(n[i]) for i in range(3))
        r, a = np.hypot(X[:, None], Z[None, :]), np.arctan2(Z[None, :], X[:, None])
        rng = np.random.default_rng(seed + 5)
        edge = foot * (0.80 + sum(rng.uniform(0.02, 0.07) * np.sin(q * a + rng.uniform(0, TAU) + TAU * x * rng.choice((-1, 1))) for q in (2, 3, 5, 7, 9, 13)))
        in_ = np.clip((edge - r) / 0.05, -1, 1)
        wave = sum(np.sin(26 * (X[:, None] * math.cos(q) + Z[None, :] * math.sin(q)) + TAU * x * (1 + i % 2) + i) for i, q in enumerate((0.3, 1.7, 2.9))) * 0.0028
        h = np.where(in_ > 0, 0.020 * np.sqrt(np.clip(in_, 0, 1)), in_ * 0.06) + wave * np.clip(in_, 0, 1)
        d = np.maximum(Y[None, :, None] - h[:, None, :], -0.04 - Y[None, :, None])
        E += np.exp(np.clip(-d / k1, -12, 40)).astype(np.float32)
    D = np.maximum(k1 * np.log(E + 1e-9), k2 * np.log(F + 1e-9))
    for i in (0, 1, 2):
        for j in (0, -1):
            w = [slice(None)] * 3
            w[i] = j
            D[tuple(w)] = -1
    P, T = _net(D, 0.0)
    if len(T) < 4:
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0)
    i = np.clip(np.round(P).astype(int), 0, np.array(n) - 1)
    lit = M[tuple(i.T)] / np.maximum(E[tuple(i.T)] + F[tuple(i.T)], 1e-6)
    P = P * cell + low
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    N = np.stack([np.bincount(T.ravel(), np.repeat(f[:, q], 3), len(P)) for q in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    if clouds is not None:  # its skin creeps: folds travel up it, and thin veins of light with them
        a, b = _sample(clouds[0], P, 0.5, x), _sample(clouds[1], P, 0.5, x)
        calm = 1 - np.clip(lit * 3, 0, 1)
        P = P + N * ((0.0055 * a + 0.0030 * np.abs(b)) * calm * np.clip((P[:, 1] + 0.05) / 0.05, 0, 1))[:, None]
        vein = np.clip((0.10 - np.abs(b + 0.4 * a)) / 0.10, 0, 1) * np.clip(a * 0.8 + 0.25, 0, 1)
        lit = np.maximum(lit, 0.55 * vein)
    return P, T, np.clip(lit, 0, 1)


def write(path, shape="dragon", detail=120, seed=1, lines=None, lift=1.0, skirt=0.40, say=None) -> dict:
    """Simulate it and save it the way `flame.liquid` reads it."""
    lines = json.loads(lines) if isinstance(lines, str) and lines else lines
    up, loop = round(RISE * FPS), round(LOOP * FPS)
    clouds = _cloud(seed), _cloud(seed + 1)
    pts, foam, tri, a, b = [], [], [], [0], [0]
    for i in range(up + loop):
        g, x = min(1.0, (i + 1) / up), ((i - up) / loop) % 1.0
        P, T, L = moment(shape, g, x, seed, 1.0 / detail, lines, lift, skirt, clouds)
        pts.append(P), foam.append(L), tri.append(T)
        a.append(a[-1] + len(P)), b.append(b[-1] + len(T))
        if say and i % 6 == 0:
            say((i, up + loop))
    A = np.concatenate(pts)
    half = np.maximum(np.abs(A[:, [0, 2]]).max(0), 0.1) + 0.01
    low = np.array([-half[0], min(A[:, 1].min(), -0.06) - 0.01, -half[1]])
    size = np.array([2 * half[0], A[:, 1].max() + 0.01 - low[1], 2 * half[1]])
    np.savez_compressed(path, points=np.round(np.clip((A - low) / size, 0, 1) * 65535).astype(np.uint16), speeds=np.zeros((len(A), 3), np.int16), foam=np.round(np.concatenate(foam) * 255).astype(np.uint8), triangles=np.concatenate(tri).astype(np.uint32),
                        pointStart=np.array(a), triangleStart=np.array(b), drops=np.zeros((0, 9)), low=low, size=size, level=np.array(0.0), fps=np.array(float(FPS)), gravity=np.array(0.0), fine=np.array(1), void=np.array(1))
    d = np.diff(b)
    return {"solver": "flame dark matter", "frames": len(d), "fps": FPS, "mostTriangles": int(d.max()), "triangles": int(d.sum()), "rise": RISE, "loop": LOOP}
