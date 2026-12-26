"""Places to fight in, built from numbers: a forest at night, a railway carriage; a corridor, a dojo and a rooftop are in sites.py. `f.place("forest")` puts one round a fight.

A place is two things. Props (`f.box`, `f.post`, ...) are what somebody can stand on, hit or be thrown against. Pieces are what it looks like: meshes
of bark, leaves, grass, cloth and glass that nobody can touch. A piece is (mesh, frame, size, colour, what it is made of, own light, tag), a mesh
is (points, normals, triangles, picture coordinates).
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import numpy as np

from flame.core import FlameError
from flame.xform import CF, axis_angle, euler_yxz, unit

UP = np.array([0.0, 1.0, 0.0])


def spot(p) -> tuple:
    """(right, up, forward) as a point of the scene."""
    return float(p[0]), float(p[1]), -float(p[2])


# --- meshes ---------------------------------------------------------------------------------------------------------------------


def smooth(V, T, uv=None) -> tuple:
    V, T = np.asarray(V, float), np.asarray(T, int)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    M = np.zeros_like(V)
    for c in range(3):
        np.add.at(M, T[:, c], f)
    return V, M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12), T, np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float)


def facets(V, T) -> tuple:
    V, T = np.asarray(V, float), np.asarray(T, int)
    P = V[T].reshape(-1, 3)
    n = np.cross(P[1::3] - P[::3], P[2::3] - P[::3])
    return P, np.repeat(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), 3, 0), np.arange(len(P)).reshape(-1, 3), np.zeros((len(P), 2))


def join(*ms) -> tuple:
    n, out = 0, [[], [], [], []]
    for m in ms:
        for k, x in enumerate(m):
            out[k].append(x + n if k == 2 else x)
        n += len(m[0])
    return tuple(np.concatenate(x) for x in out)


def moved(m, f: CF, size=1.0) -> tuple:
    s = np.broadcast_to(np.asarray(size, float), (3,))
    n = m[1] / s
    return m[0] * s @ f.r.T + f.p, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12) @ f.r.T, m[2], m[3]


def tube(points, radii, n=12, lobes=None, open_=True) -> tuple:
    """A skin round a line of points. lobes(i, angle) swells it, for roots and knots."""
    P, R = np.asarray(points, float), np.asarray(radii, float)
    D = np.gradient(P, axis=0)
    D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
    side = np.cross(D[0], UP if abs(D[0][1]) < 0.9 else np.array([1.0, 0, 0]))
    A, V, uv = np.arange(n) * 2 * math.pi / n, [], []
    for i, (p, d, r) in enumerate(zip(P, D, R)):
        side = unit(side - d * (side @ d))
        other = np.cross(d, side)
        k = np.array([lobes(i, a) for a in A]) if lobes else np.ones(n)
        V.append(p + (np.cos(A) * r * k)[:, None] * side + (np.sin(A) * r * k)[:, None] * other)
        uv.append(np.stack([A / (2 * math.pi), np.full(n, i / (len(P) - 1))], 1))
    i, j = (x.ravel() for x in np.meshgrid(np.arange(len(P) - 1), np.arange(n), indexing="ij"))
    a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
    return smooth(np.concatenate(V), np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]), np.concatenate(uv))


@lru_cache(None)
def _ball(n=2) -> tuple:
    g = (1 + 5**0.5) / 2
    V = [unit(np.array(p, float)) for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    T = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(n):
        mid, out = {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                mid[k] = len(V)
                V.append(unit(V[a] + V[b]))
            return mid[k]
        for a, b, c in T:
            x, y, z = m(a, b), m(b, c), m(c, a)
            out += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        T = out
    return np.array(V), np.array(T)


@lru_cache(None)
def rock(seed: int = 0) -> tuple:
    """A broken stone, one stud in every direction from its middle."""
    r = np.random.default_rng(seed)
    V, T = _ball(2)
    V = V.copy()
    for _ in range(13):  # planes split pieces off
        n = unit(r.normal(size=3) * (1, 0.8, 1))
        d = r.uniform(0.62, 0.92)
        over = np.maximum(V @ n - d, 0)
        V -= over[:, None] * n
    return facets(V, T)


@lru_cache(None)
def trunk(seed: int = 0) -> tuple:
    """A tall trunk, 50 studs high and one stud thick at the middle, with roots that grip the ground and broken stubs."""
    r = random.Random(seed)
    k, ph = r.choice((5, 6, 7)), r.uniform(0, 6)
    hs = [-0.6, 0.0, 0.35, 0.8, 1.5, 2.6, 4.5, 7, 11, 16, 22, 29, 37, 50]
    bend = [(r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35)) for _ in hs]
    P, x, z = [], 0.0, 0.0
    for h, (a, b) in zip(hs, bend):
        x, z = x + a * min(1, h / 8), z + b * min(1, h / 8)
        P.append((x if h > 1 else 0, h, z if h > 1 else 0))
    flare = [1.75 if h <= 0 else 1 + 0.75 * math.exp(-h / 0.9) for h in hs]
    body = tube(P, [f * (1 - 0.42 * h / 50) for f, h in zip(flare, hs)], 18, lambda i, a: 1 + (0.34 * math.exp(-max(hs[i], 0) / 1.0) + 0.05) * math.cos(k * a + ph + 0.3 * hs[i]) + 0.05 * math.cos(3 * a + hs[i]))
    parts = [body]
    for j in range(k):  # roots that run out over the ground
        a = -(2 * math.pi * j + ph) / k + r.uniform(-0.2, 0.2)
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        L, w = r.uniform(1.6, 3.4), r.uniform(-0.8, 0.8)
        pts = [d * (0.9 + L * u) + s * w * u * u + UP * (0.72 * (1 - u) ** 2.2 - 0.10 - 0.18 * u) for u in np.linspace(0, 1, 6)]
        parts.append(tube(pts, [0.44 * (1 - 0.8 * u) for u in np.linspace(0, 1, 6)], 7))
    for _ in range(r.randint(3, 6)):  # stubs of dead branches
        h, a = r.uniform(5, 19), r.uniform(0, 6.28)
        d = np.array([math.cos(a), r.uniform(-0.1, 0.35), math.sin(a)])
        L = r.uniform(0.9, 3.0)
        q = np.array([np.interp(h, hs, [p[0] for p in P]), h, np.interp(h, hs, [p[2] for p in P])])
        parts.append(tube([q + d * 0.5, q + d * (0.8 + L * 0.5) + UP * 0.1, q + d * (0.9 + L)], [0.20, 0.12, 0.03], 6))
    return join(*parts)


@lru_cache(None)
def boughs(seed: int = 0) -> tuple:
    """The branches of a tall tree, from 17 studs up."""
    r, parts = random.Random(seed), []
    for i in range(15):
        h, a = 17 + 30 * (i + r.random()) / 15, i * 2.4 + r.uniform(-0.4, 0.4)
        L = (11.0 - (h - 17) * 0.22) * r.uniform(0.7, 1.1)
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        u = np.linspace(0, 1, 6)
        w = r.uniform(-1.5, 1.5)
        parts.append(tube([d * L * x + s * w * x * x + UP * (h + 1.6 * x - 3.4 * x * x) for x in u], [0.34 * (1 - 0.85 * x) for x in u], 5))
    return join(*parts)


def _leaf(at, d, n, long, wide) -> tuple:
    """A folded leaf: tip, two sides and a stem, seen from both sides."""
    s = np.cross(d, n)
    return np.array([at, at + d * long * 0.45 + s * wide, at + d * long, at + d * long * 0.45 - s * wide])


@lru_cache(None)
def crown(seed: int = 0) -> tuple:
    """The leaves of a tall tree: loose sprays along its boughs, so that the sky shows through."""
    r, g = random.Random(seed), np.random.default_rng(seed)
    V, N, T, U = [], [], [], []
    for i in range(15):
        h, a = 17 + 30 * (i + r.random()) / 15, i * 2.4 + r.uniform(-0.4, 0.4)
        L = (11.0 - (h - 17) * 0.22) * r.uniform(0.7, 1.1)
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        r.uniform(-1.5, 1.5)
        for _ in range(4):
            x = r.uniform(0.35, 1.05)
            mid = d * L * x + s * r.uniform(-1.8, 1.8) + UP * (h + 1.6 * x - 3.4 * x * x + r.uniform(-0.5, 0.7))
            R = np.array([r.uniform(1.6, 3.0), r.uniform(0.5, 1.0), r.uniform(1.6, 3.0)])
            for q in g.normal(size=(20, 3)):
                q = q / max(1e-6, np.linalg.norm(q)) * g.uniform(0.45, 1.0)
                way = unit(q * (1, 0.3, 1) + (0, -0.45, 0) + g.normal(size=3) * 0.35)
                face = unit(np.cross(way, g.normal(size=3)))
                n = len(V) * 4
                V.append(_leaf(mid + q * R, way, face, r.uniform(0.9, 1.7), r.uniform(0.22, 0.40)))
                N.append(np.tile(unit(q + (0, 0.5, 0)), (4, 1)))
                U.append([(0, 0), (0.5, 0.5), (0, 1), (0.5, 0.5)])
                T += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return np.concatenate(V), np.concatenate(N), np.array(T), np.concatenate([np.array(u, float) for u in U])


@lru_cache(None)
def tuft(seed: int = 0, blades: int = 11, wide: float = 0.05) -> tuple:
    """Grass: blades one stud high that bend outwards."""
    r = random.Random(seed)
    V, T, U = [], [], []
    for _ in range(blades):
        a, h = r.uniform(0, 6.283), r.uniform(0.45, 1.0)
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        o, lean, n = d * r.uniform(0, 0.22) + s * r.uniform(-0.15, 0.15), r.uniform(0.15, 0.62), len(V)
        for u in (0.0, 0.4, 0.75):
            p = o + d * lean * u * u + UP * h * (u - 0.18 * lean * u * u)
            V += [p - s * wide * (1 - u * 0.75), p + s * wide * (1 - u * 0.75)]
            U += [(0, u), (1, u)]
        V.append(o + d * lean + UP * h * (1 - 0.18 * lean))
        U.append((0.5, 1))
        T += [(n, n + 1, n + 3), (n, n + 3, n + 2), (n + 2, n + 3, n + 5), (n + 2, n + 5, n + 4), (n + 4, n + 5, n + 6)]
    V = np.array(V)
    return V, np.tile(UP, (len(V), 1)) * 0.8 + unit_rows(V * (1, 0, 1) + 1e-6) * 0.45, np.array(T), np.array(U)


@lru_cache(None)
def fern(seed: int = 0) -> tuple:
    """A fern: fronds that arch out from the middle, one stud long."""
    r = random.Random(seed)
    V, T, U = [], [], []
    for i in range(8):
        a, L, up = i * 0.785 + r.uniform(-0.25, 0.25), r.uniform(0.8, 1.15), r.uniform(0.55, 0.9)
        d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        line = lambda u: d * L * u + UP * (up * 1.5 * u - 1.25 * up * u * u)
        for k in range(1, 9):
            u = k / 8.5
            w = 0.24 * math.sin(math.pi * min(1, u * 0.86 + 0.12)) * L
            for side in (-1, 1):
                n, p, q = len(V), line(u), line(min(1, u + 0.07))
                tip = p + s * side * w + d * w * 0.55 - UP * w * 0.25
                V += [p - d * 0.018, q, tip]
                U += [(0, u * 0.6), (0, u * 0.6), (1, 0.4 + 0.6 * u)]
                T.append((n, n + 1, n + 2))
    V = np.array(V)
    return V, unit_rows(np.tile(UP, (len(V), 1)) + V * (0.6, 0, 0.6)), np.array(T), np.array(U)


def unit_rows(M: np.ndarray) -> np.ndarray:
    return M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)


@lru_cache(None)
def land(seed: int, w: float, d: float, step: float, high: float, flat: float) -> tuple:
    """Ground that rises and falls outside a flat way in the middle, `flat` studs to each side."""
    r = np.random.default_rng(seed)
    x, z = np.arange(-w / 2, w / 2 + step, step), np.arange(-d / 2, d / 2 + step, step)
    X, Z = np.meshgrid(x, z, indexing="ij")
    Y = np.zeros_like(X)
    for k in range(7):
        a, f, p = r.uniform(0, 6.283), r.uniform(0.025, 0.16) * (1 + k * 0.25), r.uniform(0, 6.283)
        Y += np.sin((X * math.cos(a) + Z * math.sin(a)) * f + p) / (1 + k * 0.45)
    away = np.clip((np.abs(X) - flat) / 16, 0, 1) ** 1.3
    Y = (Y * 0.42 + 0.35) * high * away - 0.02
    n, m = X.shape
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
    a, b, c, e = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
    return smooth(np.stack([X, Y, Z], -1).reshape(-1, 3), np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, e], 1)]))

# --- rooms ----------------------------------------------------------------------------------------------------------------------


@lru_cache(None)
def frame(w: float, h: float, wide: float = 0.3, deep: float = 0.16) -> tuple:
    """A moulded frame, w studs wide and h high outside, that stands out of a wall in the direction of +z."""
    prof = [(0, 0), (0.06, 0.62), (0.22, 1.0), (0.45, 0.78), (0.62, 0.86), (0.86, 0.34), (1.0, 0.30), (1.0, 0.0)]  # (across the bar, out of the wall)
    ring = lambda u, z: [(sx * (w / 2 - u * wide), sy * (h / 2 - u * wide), z * deep) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    V, T = [q for u, z in prof for q in ring(u, z)], []
    for i in range(len(prof) - 1):
        for j in range(4):
            a, b, c, d = i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j
            T += [(a, b, c), (a, c, d)]
    return facets(V, T)


@lru_cache(None)
def turned(*profile, n: int = 18) -> tuple:
    """Something made on a lathe, upright: profile = (radius, height), from bottom to top."""
    V = [(r * math.cos(a), y, r * math.sin(a)) for r, y in profile for a in np.arange(n) * 2 * math.pi / n]
    T = []
    for i in range(len(profile) - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j
            T += [(a, c, b), (a, d, c)]
    return smooth(V, T)


@lru_cache(None)
def curtain(h: float = 5.0, w: float = 1.5, tied: float = 0.42, folds: int = 6, side: int = 1, seed: int = 0) -> tuple:
    """A heavy curtain that hangs from a rail and is held back by a cord: its top middle is at the origin, it hangs down, its folds stand out in +z."""
    u, v = np.linspace(0, 1, folds * 8 + 1), np.linspace(0, 1, 27)
    U, W = np.meshgrid(u, v, indexing="ij")
    pull = np.exp(-(((W - (1 - tied)) / 0.17) ** 2)) + 0.45 * np.clip((W - (1 - tied)) / tied, 0, 1)
    wide = w * (1 - 0.62 * pull)
    X = side * (wide * U - w / 2) * 1.0
    ph = folds * 2 * math.pi * U + 0.5 * np.sin(W * 3 + seed)
    Z = 0.10 + (0.13 + 0.10 * W) * (np.sin(ph) + 0.30 * np.sin(2.3 * ph + seed)) * (1 - 0.35 * np.exp(-(((W - (1 - tied)) / 0.06) ** 2)))
    n, m = X.shape
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"))
    a, b, c, d = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return smooth(np.stack([X, -h * W, Z], -1).reshape(-1, 3), T if side < 0 else T[:, ::-1])


@lru_cache(None)
def vault(w: float, high: float, long: float, thick: float = 0.0, n: int = 22) -> tuple:
    """A round ceiling over a room, w wide, that rises by `high` to its middle. thick = a rib of that depth instead of a skin."""
    a = np.linspace(-1, 1, n)
    X, Y = a * w / 2, high * np.sqrt(np.maximum(0, 1 - (a * 0.985) ** 2))
    if not thick:
        V = [(x, y, z) for x, y in zip(X, Y) for z in (-long / 2, long / 2)]
        T = [t for i in range(n - 1) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
        return smooth(V, T)
    V, T = [], []
    for x, y in zip(X, Y):
        d = unit(np.array([x / (w / 2) ** 2, max(y, 0.02) / high**2, 0]))
        V += [(x, y, -long / 2), (x - d[0] * thick, y - d[1] * thick, -long / 2), (x - d[0] * thick, y - d[1] * thick, long / 2), (x, y, long / 2)]
    for i in range(n - 1):
        for j in range(3):
            q, r = i * 4 + j, i * 4 + j + 4
            T += [(q, q + 1, r + 1), (q, r + 1, r)]
    return facets(V, T)


def _put(f, mesh, at, size, color, made=None, turn=(0, 0, 0), glow=0.0, tag=None) -> None:
    f.pieces.append((mesh, CF(spot(at), euler_yxz(turn)), size, color, made, glow, tag))


# --- places ---------------------------------------------------------------------------------------------------------------------


def forest(f, way=(-20.0, 140.0), wide=(-24.0, 20.0), seed: int = 7, trees: int = 120, moon=None) -> None:
    """Tall trees at night with a clear way along forward, `wide` studs to its left and right: roots, ferns, grass, stones, fallen trunks."""
    r = random.Random(seed)
    a, b = way
    mid, long = (a + b) / 2, b - a + 220
    f.box((0, -1, mid), (420, 2, long + 120), "#46552F", made="grass", drawn=False)
    f.pieces.append((land(seed, 300.0, float(round(long)), 3.0, 2.6, 13.0), CF(spot((0, 0, mid))), 1.0, "#4B5A34", "grass", 0.0, None))
    spots: list = []
    tries = 0
    while len(spots) < trees and tries < 9000:
        tries += 1
        x, z = r.uniform(-100, 100), r.uniform(a - 70, b + 80)
        if wide[0] < x < wide[1] and a - 40 < z < b + 10 or any((x - p) ** 2 + (z - q) ** 2 < 40 for p, q in spots):
            continue
        spots.append((x, z))
    spots += [(wide[1] - 8.5, b - 29), (wide[0] + 11, b - 23), (3, b - 13), (wide[1] + 2, 50), (wide[1] + 3, 88), (wide[0] + 2, -14), (wide[1], -4)]
    for n, (x, z) in enumerate(spots):
        w, k, turn = r.uniform(1.0, 2.1), n % 5, r.uniform(0, 360)
        f.post((x, 26, z), (w * 2, 56, w * 2), "#4A3B30", tag=f"t{n}", made="wood", drawn=False)
        at = CF(spot((x, -0.1, z)), euler_yxz((r.uniform(-3, 3), turn, r.uniform(-3, 3))))
        f.pieces.append((trunk(k), at, (w, r.uniform(0.95, 1.2), w), r.choice(("#6B5646", "#5D4A3C", "#75604E", "#54463C")), "bark", 0.0, f"t{n}"))
        f.pieces.append((boughs(k), at, (1, 1, 1), "#4A3B30", "bark", 0.0, f"t{n}"))
        f.pieces.append((crown(k), at, (1, 1, 1), r.choice(("#2F4A33", "#274234", "#36502E")), "leaves", 0.0, f"t{n}"))
    for n in range(2600):  # what grows on the ground: thick beside the way, short on it
        x, z = r.gauss(0, 34), r.uniform(a - 45, b + 60)
        lane = abs(x + 2) < 9
        if lane and r.random() < 0.55:
            continue
        s = r.uniform(0.35, 0.7) if lane else r.uniform(0.8, 1.9)
        at = CF(spot((x, -0.06 + (0 if abs(x) < 13 else 0.02), z)), euler_yxz((0, r.uniform(0, 360), 0)))
        if not lane and n % 5 == 0:
            f.pieces.append((fern(n % 3), at, (s * 1.7, s * 1.5, s * 1.7), r.choice(("#3E6A3A", "#4C7A3C", "#335C3E")), "blades", 0.0, None))
        else:
            f.pieces.append((tuft(n % 4), at, (s * 1.3, s, s * 1.3), r.choice(("#5B7A3A", "#6E8A44", "#46683A", "#7B8450")), "blades", 0.0, None))
    for n in range(70):  # stones, most of them small
        x, z = r.uniform(-44, 44), r.uniform(a - 30, b + 40)
        s = r.uniform(0.25, 0.7) if abs(x + 1) < 8 else r.uniform(0.6, 2.6)
        if abs(x + 1) < 3.2:
            continue
        if s > 0.6:  # what the camera could end up in goes out of its way by its tag, like a trunk
            f.ball((x, s * 0.25, z), (s * 2, s * 1.44, s * 1.8), "#6F7478", tag=f"r{n}", made="stone", drawn=False)
        f.pieces.append((rock(n % 6), CF(spot((x, s * 0.25, z)), euler_yxz((r.uniform(-15, 15), r.uniform(0, 360), r.uniform(-15, 15)))), (s, s * 0.72, s * 0.9), r.choice(("#6A746F", "#59635F", "#7A7F78")), "stone", 0.0, f"r{n}" if s > 0.6 else None))
    for x, z, turn in ((-15, a + 34, 62), (14.5, a + 96, 118), (-17, a + 128, 80)):  # fallen trunks
        f.pieces.append((trunk(3), CF(spot((x, 0.9, z)), euler_yxz((0, turn, 0)) @ axis_angle((0, 0, 1), math.radians(88))), (1.05, 0.36, 1.05), "#54463C", "bark", 0.0, None))
    f.sky = {"moon": spot(moon) if moon else None}
    if not f.staged:  # it is a place of the night, unless the script says otherwise
        f.stage = "moon"
    f.middle, f.length = (-1.0, (a + b) / 2), b - a


def train(f, way=(-34.0, 78.0), seed: int = 3, wall="#27594E", wood="#6A3522", cloth="#9C2430", rug="#5A1A2C", lamp="#FFC98A", doors=((-1, 22.5), (-1, 58.5))) -> None:
    """A carriage of an old luxury train at sunset: panelled walls with tall windows behind which the land rushes by, curtains, a long rug, brass lamps, a
    round ceiling, a door at each end. It runs along forward, 16 studs wide and 11 high inside; the camera stays in it. doors = compartments beside
    it: (-1 left or 1 right, how far along); somebody can break out of one, see `shot.breach`."""
    a, b = way
    mid, long, brass = (a + b) / 2, b - a, "#C9922F"
    trim, dark = _shade(wood, 1.25), _shade(wood, 0.55)
    f.box((0, -0.5, mid), (17, 1, long), _shade(wood, 0.95), made="wood")
    f.box((0, 0.02, mid), (6.4, 0.06, long), rug, made="carpet")
    doors = [(int(math.copysign(1, x)), round((z - 4.5) / 9) * 9 + 4.5) for x, z in doors if a + 6 < z < b - 6]
    f.doors = [{"tag": f"door-{i + 1}", "at": (x * 8.3, z), "side": x, "size": (4.7, 7.9), "color": _shade(wood, 1.1)} for i, (x, z) in enumerate(doors)]
    for i, (x, z) in enumerate(doors):
        _compartment(f, x, z, wall, wood, brass, lamp, f"door-{i + 1}")
    for x in (-1, 1):  # what somebody can be thrown against
        f.box((x * 8.4, 9.85, mid), (0.8, 2.7, long), wall, made="wood")
        _put(f, "Block", (x * 3.32, 0.03, mid), (0.16, 0.075, long), brass, "metal")
        cuts = [a, *(z + q * 2.45 for z in sorted(z for s, z in doors if s == x) for q in (-1, 1)), b]
        for p, q in zip(cuts[::2], cuts[1::2]):  # between the doors
            m, n = (p + q) / 2, q - p
            f.box((x * 8.4, 1.75, m), (0.8, 3.5, n), wall, made="wood")
            _put(f, "Bevel", (x * 7.86, 0.32, m), (0.3, 0.64, n), wood, "wood")
            _put(f, "Bevel", (x * 7.80, 0.68, m), (0.22, 0.12, n), trim, "wood")
            _put(f, "Bevel", (x * 7.72, 3.46, m), (0.62, 0.16, n), trim, "wood")  # the sill
            _put(f, "Bevel", (x * 7.86, 3.26, m), (0.32, 0.22, n), wood, "wood")
            _put(f, "Cylinder", (x * 7.42, 2.55, m), (0.16, n - 0.6, 0.16), brass, "metal", turn=(90, 0, 0))
        _put(f, "Bevel", (x * 7.84, 8.72, mid), (0.36, 0.34, long), wood, "wood")
        _put(f, "Bevel", (x * 7.74, 8.94, mid), (0.5, 0.14, long), trim, "wood")
        _put(f, "Bevel", (x * 7.70, 10.0, mid), (0.6, 0.5, long), wood, "wood")
        _put(f, "Bevel", (x * 7.44, 10.28, mid), (0.36, 0.16, long), brass, "metal")
        _put(f, "Cylinder", (x * 7.30, 8.30, mid), (0.12, long, 0.12), brass, "metal", turn=(90, 0, 0))
        n0 = math.ceil((a - 5) / 9)
        for n in range(n0, int((b + 5) // 9) + 1):
            z, face = n * 9.0, -90.0 * x  # +z of a mesh points into the room
            if a - 1 < z < b + 1:
                f.box((x * 8.4, 6.0, z), (0.8, 5.2, 2.2), wall, made="wood")
                _put(f, "Bevel", (x * 7.84, 5.95, z), (0.4, 5.4, 0.56), wood, "wood")
                _put(f, "Bevel", (x * 7.62, 5.95, z), (0.12, 5.2, 0.24), trim, "wood")
                _put(f, turned((0.0, -0.05), (0.34, 0.0), (0.38, 0.12), (0.20, 0.22), (0.10, 0.5), (0.13, 0.9), (0.06, 1.1), (0.0, 1.12)), (x * 7.55, 6.0, z), (0.8, 0.8, 0.8), brass, "metal")
                _put(f, turned((0.16, 0.0), (0.42, 0.18), (0.50, 0.5), (0.40, 0.9), (0.26, 1.12), (0.30, 1.2)), (x * 7.36, 6.55, z), (0.72, 0.85, 0.72), lamp, glow=2.0)
                _put(f, "Bevel", (x * 7.58, 2.55, z), (0.42, 0.12, 0.12), brass, "metal")
                _put(f, "Bevel", (x * 7.56, 8.30, z), (0.5, 0.12, 0.12), brass, "metal")
            z += 4.5
            if not a < z < b or (x, z) in doors:
                continue
            f.box((x * 8.62, 6.0, z), (0.12, 5.2, 7.0), "#26304A", made="glass", drawn=False)
            _put(f, "Block", (x * 8.70, 6.0, z), (0.06, 5.4, 7.2), "#33485C", "view", glow=1.0)
            _put(f, frame(7.3, 5.6, 0.42, 0.34), (x * 7.98, 6.0, z), 1.0, wood, "wood", turn=(0, face, 0))
            _put(f, frame(6.5, 4.8, 0.16, 0.2), (x * 8.12, 6.0, z), 1.0, brass, "metal", turn=(0, face, 0))
            _put(f, "Bevel", (x * 8.45, 6.95, z), (0.18, 0.16, 6.4), wood, "wood")
            _put(f, "Bevel", (x * 8.45, 7.7, z), (0.18, 1.5, 0.14), wood, "wood")
            for q in (-1, 1):
                _put(f, curtain(5.1, 1.75, 0.42, 6, q * int(x), n % 4), (x * 7.52, 8.26, z + q * 2.62), 1.0, cloth, "cloth", turn=(0, face, 0))
                _put(f, turned((0.0, 0.0), (0.10, 0.02), (0.12, 0.3), (0.05, 0.42), (0.09, 0.5), (0.0, 0.6)), (x * 7.2, 4.6, z + q * 2.95), 1.0, brass, "metal")
                _put(f, "Bevel", (x * 7.44, 5.35, z + q * 2.92), (0.5, 0.16, 0.86), brass, "cloth")
                _put(f, frame(3.0, 1.95, 0.2, 0.14), (x * 8.0, 1.92, z + q * 1.66), 1.0, trim, "wood", turn=(0, face, 0))
            _put(f, frame(1.6, 1.95, 0.2, 0.14), (x * 8.0, 1.92, z + 4.5), 1.0, trim, "wood", turn=(0, face, 0))
    f.box((0, 11.9, mid), (17, 0.4, long), "#E4D3B4", made="plaster", drawn=False)
    _put(f, vault(15.6, 1.5, long), (0, 10.2, mid), 1.0, "#D8C29A", "plaster")
    for z in np.arange(math.ceil(a / 9) * 9.0, b, 9.0):
        _put(f, vault(15.5, 1.48, 0.5, 0.22), (0, 10.2, z), 1.0, wood, "wood")
    for z in np.arange(math.ceil(a / 18) * 18.0 + 4.5, b, 18.0):  # lamps down the middle
        _put(f, turned((0.5, 0.0), (0.55, 0.05), (0.16, 0.18), (0.08, 0.4), (0.08, 1.0), (0.3, 1.1), (0.42, 1.25)), (0, 10.35, z), (1, 1, 1), brass, "metal")
        _put(f, turned((0.0, -0.75), (0.30, -0.70), (0.62, -0.45), (0.70, -0.15), (0.52, 0.02)), (0, 10.35, z), 1.0, lamp, glow=2.2)
    for z, q in ((a, 1), (b, -1)):  # a door at each end
        f.box((0, 6.2, z), (17, 13, 0.8), wall, made="wood")
        f.box((0, 4.3, z + q * 0.42), (4.4, 8.6, 0.24), _shade(wood, 1.05), made="wood")
        turn = 180.0 if q > 0 else 0.0
        _put(f, frame(5.4, 9.2, 0.5, 0.5), (0, 4.5, z + q * 0.4), 1.0, wood, "wood", turn=(0, turn, 0))
        _put(f, frame(3.3, 3.5, 0.24, 0.2), (0, 6.2, z + q * 0.54), 1.0, brass, "metal", turn=(0, turn, 0))
        _put(f, "Block", (0, 6.2, z + q * 0.55), (2.9, 3.1, 0.05), "#33485C", "view", glow=1.0)
        _put(f, frame(3.3, 2.7, 0.24, 0.2), (0, 2.3, z + q * 0.54), 1.0, trim, "wood", turn=(0, turn, 0))
        _put(f, turned((0.0, 0.0), (0.16, 0.05), (0.2, 0.2), (0.1, 0.34), (0.0, 0.36)), (1.75, 4.1, z + q * 0.74), 1.0, brass, "metal", turn=(90 * q, 0, 0))
        for x in (-1, 1):
            for y, h in ((2.2, 3.0), (6.6, 5.0)):
                _put(f, frame(4.0, h, 0.24, 0.18), (x * 5.2, y, z + q * 0.4), 1.0, trim, "wood", turn=(0, turn, 0))
            _put(f, "Bevel", (x * 3.4, 3.9, z + q * 0.46), (0.5, 7.8, 0.16), dark, "wood")
    f.inside((-7.0, 0.3, a + 0.9), (7.0, 10.2, b - 0.9))
    f.middle, f.length = (0.0, mid), long - 4
    lamps = [((x * 12.5, 6.6, z), 13.0, 1.5) for x, z in doors] + [((0, 9.4, float(z)), 24.0, 1.1) for z in np.arange(math.ceil(a / 18) * 18.0 + 4.5, b, 18.0)] + [((x * 6.6, 7.0, n * 9.0), 9.0, 0.9) for x in (-1, 1) for n in range(math.ceil(a / 9), int(b // 9) + 1)]
    f.light = {"lamps": [{"at": spot(p), "range": r, "color": lamp, "strength": k} for p, r, k in lamps], **f.light}


def _compartment(f, x: int, z: float, wall: str, wood: str, brass: str, lamp: str, tag: str) -> None:
    """A door in the side of the carriage and the small lit room behind it."""
    face, trim, dark = -90.0 * x, _shade(wood, 1.25), _shade(wood, 0.5)
    for q in (-1, 1):
        f.box((x * 8.4, 6.0, z + q * 2.95), (0.8, 5.4, 1.0), wall, made="wood")
        f.box((x * 11.9, 4.5, z + q * 3.4), (6.4, 9.0, 0.4), _shade(wall, 0.8), made="wood")
    f.box((x * 8.4, 8.4, z), (0.8, 0.9, 5.2), wall, made="wood")
    f.box((x * 11.9, -0.25, z), (6.4, 0.5, 6.6), _shade(wood, 0.8), made="wood")
    f.box((x * 15.2, 4.5, z), (0.4, 9.0, 6.8), _shade(wall, 0.9), made="wood")
    f.box((x * 11.9, 9.1, z), (6.4, 0.3, 6.6), dark, made="wood")
    _put(f, "Bevel", (x * 14.4, 1.5, z), (1.6, 0.9, 6.0), "#7A2030", "cloth")  # a seat
    _put(f, "Bevel", (x * 14.9, 3.4, z), (0.6, 3.2, 6.0), "#7A2030", "cloth")
    _put(f, "Ball", (x * 14.6, 7.0, z), (0.9, 0.9, 0.9), lamp, glow=2.4)
    _put(f, frame(5.7, 8.7, 0.5, 0.42), (x * 7.98, 4.25, z), 1.0, wood, "wood", turn=(0, face, 0))
    w, h = 4.7, 7.9
    f.box((x * 8.3, h / 2, z), (0.3, h, w), _shade(wood, 1.1), made="wood", tag=tag)
    _put(f, frame(3.4, 3.4, 0.26, 0.2), (x * 8.14, 5.5, z), 1.0, brass, "metal", turn=(0, face, 0), tag=tag)
    _put(f, "Block", (x * 8.16, 5.5, z), (0.05, 3.0, 3.0), "#5A3A22", "glass", glow=0.25, tag=tag)  # dull glass, a drawn curtain behind it, two bars
    _put(f, curtain(3.0, 4.2, -1.0, 7, 1, 2), (x * 8.13, 7.0, z), 1.0, "#8A4A34", "cloth", turn=(0, face, 0), tag=tag)
    for size in ((0.12, 3.1, 0.12), (0.12, 0.12, 3.1)):
        _put(f, "Bevel", (x * 8.06, 5.5, z), size, brass, "metal", tag=tag)
    _put(f, frame(3.4, 2.5, 0.26, 0.2), (x * 8.14, 2.0, z), 1.0, trim, "wood", turn=(0, face, 0), tag=tag)
    _put(f, "Ball", (x * 7.9, 3.7, z - 1.95), (0.34, 0.34, 0.34), brass, "metal", tag=tag)


def _shade(color: str, k: float) -> str:
    return "#" + "".join(f"{max(0, min(255, round(int(color[i:i + 2], 16) * k))):02X}" for i in (1, 3, 5))


def _more(name: str):
    def make(f, **k):
        from . import sites
        getattr(sites, name)(f, **k)
    return make


PLACES = {"forest": forest, "train": train, "corridor": _more("corridor"), "dojo": _more("dojo"), "rooftop": _more("rooftop"), "street": _more("street")}


def about(name: str) -> str:
    """What a place looks like, in a line or two."""
    from . import sites
    text = (PLACES[name] if name in ("forest", "train") else getattr(sites, name)).__doc__
    return " ".join(text.split()).split(". Somebody")[0].split(". It runs")[0]


def build(f, name: str, **k) -> None:
    if name not in PLACES:
        raise FlameError(f"There is no place called '{name}'.", "unknown-name", fix="There are: " + ", ".join(PLACES) + ". Or build one from f.box, f.ball and f.post.")
    PLACES[name](f, **k)
