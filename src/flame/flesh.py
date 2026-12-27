"""What is inside somebody: the faces of a cut, ropes of gut, torn lumps. Every shape and every picture here is made out of numbers by Flame, drawn the way the rest is: ink-dark
hollows, red muscle in strands, a pale edge of fat under the skin, a backbone that is built of its parts. Drawn, not photographed: that keeps it inside what a game may show."""
from __future__ import annotations

import json
import math
from functools import lru_cache

import numpy as np

from .people import Loose

SKIN, FAT, MEAT, DEEP, HOLE, BONE, GUT = "#3A060A", "#8A4438", "#7C1216", "#3E060A", "#120103", "#B8A184", "#8A3034"
SIZE = 320  # pixels of a picture of a cut face


def _rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def _soft(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _cloud(rng, shape, cells: float, rounds: int = 3) -> np.ndarray:
    """Soft uneven spots, 0 to 1."""
    from scipy.ndimage import zoom
    out, k = np.zeros(shape), 1.0
    for i in range(rounds):
        n = max(2, round(cells * 2**i))
        out += k * zoom(rng.random((n + 3, n + 3)), (shape[0] / n, shape[1] / n), order=1 if n > 60 else 3)[:shape[0], :shape[1]]
        k *= 0.5
    return (out - out.min()) / max(1e-9, np.ptp(out))


def _edge(P: np.ndarray, O: np.ndarray) -> np.ndarray:
    """How far places are from the outline of a cut (a ring of points)."""
    out = np.full(P.shape[:-1], 1e9)
    for a, b in zip(O, np.roll(O, -1, 0)):
        d = b - a
        x = np.clip(((P - a) @ d) / max(1e-9, d @ d), 0, 1)
        out = np.minimum(out, np.linalg.norm(P - a - x[..., None] * d, axis=-1))
    return out


def _spots(O: np.ndarray, kind: str) -> tuple[np.ndarray, float]:
    """(where the bone is, how thick it is): at the back of a body, in the middle of a limb."""
    mid, half = (O.max(0) + O.min(0)) / 2, (O.max(0) - O.min(0)) / 2
    if kind == "limb":
        return mid + half * [0.05, 0.08], 0.25 * float(half.min())
    return mid + np.array([0.0, half[1] * 0.60]), 0.20 * float(half.min()) + 0.04


def _levels(P, O, kind: str, rng):
    """At places on a cut: (from the edge inwards, how much of a hollow there is, how much bone)."""
    d = _edge(P, O)
    half = float(((O.max(0) - O.min(0)) / 2).min())
    bone, r = _spots(O, kind)
    b = np.linalg.norm(P - bone, axis=-1)
    hollow = 0.0 * d if kind == "limb" else _soft(0.40 * half, 0.56 * half, d) * _soft(r * 1.5, r * 2.1, b)
    return d, half, hollow, b / r


@lru_cache(maxsize=64)
def picture(name: str) -> np.ndarray:
    """flesh:{"o": outline, "k": "body" or "limb", "s": seed}, or flesh:gut, flesh:lump, as (height, width, 4), 0 to 1."""
    what = name.split(":", 1)[1]
    if not what.startswith("{"):
        rng = np.random.default_rng(len(what) + 3)
        n = _cloud(rng, (128, 256), 7)
        y = np.linspace(0, 1, 128)[:, None]
        if what == "gut":  # rings and veins, light on one side
            rings = 0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi * 5, 256)[None] + 3.0 * n)
            k = np.clip(0.30 + 0.55 * rings + 0.35 * (n - 0.5), 0, 1)[..., None]
            c = _rgb("#430C11") * (1 - k) + _rgb("#8E3A3C") * k
            veins = _soft(0.03, 0.0, np.abs(_cloud(rng, (128, 256), 5) - 0.5))[..., None]
            c = c * (1 - 0.55 * veins) + _rgb("#5A0A16") * 0.55 * veins
        else:
            k = _soft(0.2, 0.8, n + 0.2 * np.sin(y * 40 + 6 * n))[..., None]
            c = _rgb(DEEP) * (1 - k) + _rgb("#7E1519") * k
        return np.dstack([c, np.ones(n.shape)]).astype(np.float32)
    q = json.loads(what)
    O, rng = np.array(q["o"], float), np.random.default_rng(q["s"])
    lo, wide = O.min(0), np.ptp(O, axis=0)
    u = (np.arange(SIZE) + 0.5) / SIZE
    P = lo + np.stack(np.meshgrid(u, u), -1) * wide
    d, half, hollow, b = _levels(P, O, q["k"], rng)
    n, m, fine = _cloud(rng, (SIZE, SIZE), 5), _cloud(rng, (SIZE, SIZE), 13), _cloud(rng, (SIZE, SIZE), 44, 2)
    d = d + (n - 0.5) * 0.10 * half
    # muscle: bundles that run inwards from the edge, each its own red, with pale skins between them
    mid = (O.max(0) + O.min(0)) / 2
    ang = np.arctan2(*((P - mid) / wide)[..., ::-1].transpose(2, 0, 1)) + (n - 0.5) * 0.7
    many = 15 if q["k"] == "body" else 9
    cell = np.floor(ang * many / (2 * np.pi) + 40)
    f = np.abs((ang * many / (2 * np.pi)) % 1 - 0.5) * 2
    tone = np.random.default_rng(q["s"] + 1).random(400)[cell.astype(int) % 400]
    fibre = 0.5 + 0.5 * np.sin(ang * many * 7 + d * 30 / max(half, 0.2) + fine * 5)
    k = np.clip(0.20 + 0.35 * tone + 0.35 * fibre + 0.35 * (m - 0.5), 0, 1)[..., None]
    c = _rgb(DEEP) * (1 - k) + _rgb("#86161A") * k
    seam = (_soft(0.86, 0.97, f) * _soft(0.12, 0.2, d / half))[..., None]
    c = c * (1 - 0.6 * seam) + _rgb("#9A4A42") * 0.6 * seam
    fat = (_soft(0.05, 0.09, d / half) * _soft(0.24, 0.17, d / half + 0.10 * (m - 0.5)))[..., None]
    c = c * (1 - 0.85 * fat) + (_rgb(FAT) * (0.72 + 0.45 * fine[..., None])) * 0.85 * fat
    skin = _soft(0.075, 0.045, d / half)[..., None]
    c = c * (1 - skin) + _rgb(SKIN) * skin
    h = np.asarray(hollow)[..., None]
    c = c * (1 - h) + (_rgb(HOLE) + _rgb(DEEP) * 0.5 * m[..., None]) * h
    rim = (_soft(0.0, 0.5, hollow) * _soft(1.0, 0.5, hollow))[..., None] if q["k"] == "body" else 0.0
    c = c * (1 - rim * 0.7) + _rgb("#8E2A28") * rim * 0.7  # the skin that lines the hollow
    shell, core = _soft(1.12, 0.98, b + 0.12 * (fine - 0.5))[..., None], _soft(0.62, 0.50, b + 0.15 * (m - 0.5))[..., None]
    c = c * (1 - shell) + _rgb(BONE) * (0.55 + 0.5 * m[..., None]) * shell
    c = c * (1 - core) + (_rgb("#6B1216") + 0.35 * fine[..., None] * _rgb("#C05048")) * core
    blood = _soft(0.62, 0.78, _cloud(rng, (SIZE, SIZE), 6))[..., None] * (1 - 0.5 * shell)
    c = c * (1 - 0.75 * blood) + _rgb("#4E060B") * 0.75 * blood
    return np.dstack([np.clip(c, 0, 1), np.ones((SIZE, SIZE))]).astype(np.float32)


def _loose(V, UV, T, name: str) -> Loose:
    """Corners, places on the picture and triangles as a mesh a renderer can draw, with soft light over it."""
    V, UV, T = np.asarray(V, float), np.asarray(UV, float), np.asarray(T, int).reshape(-1, 3)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.stack([np.bincount(T.ravel(), np.repeat(f[:, i], 3), len(V)) for i in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    i = T.ravel()
    out = Loose((V[i], N[i], np.arange(len(i)).reshape(-1, 3)))
    out.uv, out.picture = UV[i], "flesh:" + name
    return out


def face(outline, kind: str = "body", up: bool = True, seed: int = 1, around: int = 72, rings: int = 18) -> Loose:
    """The face of a cut. outline = points (right, back) round it, seen from above; the mesh lies at height 0 and looks up, or down with up=False. kind = body: a wall of
    muscle round a hollow, the backbone at the back; limb: solid, with one bone."""
    O = np.asarray(outline, float)
    if np.sum(np.cross(np.column_stack([O, np.zeros(len(O))]), np.column_stack([np.roll(O, -1, 0), np.zeros(len(O))]))[:, 2]) < 0:
        O = O[::-1]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(O, -1, 0) - O, axis=1))])
    L = np.linspace(0, far[-1], around, endpoint=False)
    ring = np.stack([np.interp(L, far, np.append(O[:, i], O[0, i])) for i in (0, 1)], 1)
    mid = O.mean(0)
    s = 1 - np.linspace(0, 1, rings + 1)[:, None, None] ** 0.9
    P = (mid + (ring - mid) * s).reshape(-1, 2)
    rng = np.random.default_rng(seed)
    d, half, hollow, b = _levels(P, O, kind, rng)
    a = np.arctan2(P[:, 1] - mid[1], P[:, 0] - mid[0])
    bumps = sum(np.sin(a * w + rng.random() * 6 + d * v) for w, v in ((5, 9), (9, 14), (14, 5))) / 3
    y = _soft(0, 0.14 * half, d) * (0.10 + 0.05 * bumps) * min(1.0, half * 1.4) - 0.42 * half * np.asarray(hollow)  # the flesh swells out of the cut
    bone = _soft(1.15, 0.95, b)
    y = y * (1 - bone) + (0.15 * half + 0.06) * bone - 0.10 * half * _soft(0.62, 0.45, b)
    V = np.stack([P[:, 0], y if up else -y, P[:, 1]], 1)
    T = []
    for i in range(rings):
        for j in range(around):
            p, q, r, t = i * around + j, i * around + (j + 1) % around, (i + 1) * around + j, (i + 1) * around + (j + 1) % around
            T += [(p, r, q), (q, r, t)] if up else [(p, q, r), (q, t, r)]
    lo, wide = O.min(0), np.maximum(np.ptp(O, axis=0), 1e-6)
    return _loose(V, (P - lo) / wide, T, json.dumps({"o": np.round(O, 3).tolist(), "k": kind, "s": seed}))


def tube(points, thick, name: str = "gut", around: int = 9, repeat: float = 1.6) -> Loose:
    """A wet rope through some places: `thick` = its radius, one for all or one for each place. It ends round."""
    P = np.asarray(points, float)
    r = np.broadcast_to(np.asarray(thick, float), (len(P),)).copy()
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    way = np.gradient(P, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    side = np.cross(way[0], (0.3, 1.0, 0.2) if abs(way[0][1]) < 0.9 else (1.0, 0.1, 0.3))
    a = np.arange(around + 1) * 2 * math.pi / around
    V, UV = [], []
    swell = 1 + 0.09 * np.sin(far * 4.0 + 1.0) + 0.04 * np.sin(far * 9.0)
    for i in range(len(P)):
        side = side - way[i] * float(side @ way[i])
        side /= max(1e-9, float(np.linalg.norm(side)))
        up = np.cross(way[i], side)
        k = r[i] * swell[i] * (0.25 if i in (0, len(P) - 1) else 0.85 if i in (1, len(P) - 2) else 1.0)
        V.append(P[i] + k * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up))
        UV.append(np.stack([np.full(around + 1, far[i] / repeat), a / (2 * math.pi)], 1))
    m, T = around + 1, []
    for i in range(len(P) - 1):
        for j in range(around):
            p, q = i * m + j, (i + 1) * m + j
            T += [(p, p + 1, q), (p + 1, q + 1, q)]
    return _loose(np.concatenate(V), np.concatenate(UV), T, name)


def coils(outline, up: bool = True, seed: int = 1, thick: float = 0.12, along: int = 60, around: int = 9) -> list[Loose]:
    """The gut in the hollow of a body: loops that lie over each other and swell a little out of it."""
    O, rng = np.asarray(outline, float), np.random.default_rng(seed)
    mid, half = (O.max(0) + O.min(0)) / 2, (O.max(0) - O.min(0)) / 2
    w, z = half[0] * 0.60, half[1] * 0.34
    out = []
    for layer, (high, turns, off) in enumerate(((-0.16, 3.5, 0.0), (0.02, 2.5, 0.9))):
        t = np.linspace(0, 1, along)
        x = np.cos(t * math.pi * 2 * turns + off) * w * (0.86 - 0.10 * layer) * (0.8 + 0.2 * np.sin(t * 9 + seed))
        y = high + 0.055 * np.sin(t * 31 + layer * 2 + seed) + 0.04 * rng.random()
        v = mid[1] - half[1] * 0.18 + (t - 0.5) * 2 * z + 0.05 * np.sin(t * 17 + off)
        out.append(tube(np.stack([mid[0] + x, y if up else -y, v], 1), thick * (1 - 0.1 * layer), around=around))
    return out


def plain(mesh) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The same mesh for a game that has no pictures: (corners, triangles, the colour of each corner, 0 to 1). Every corner is there once."""
    X, uv = np.asarray(mesh[0], float), np.asarray(mesh.uv, float)
    im = picture(mesh.picture)
    h, w = im.shape[:2]
    y, x = np.floor(uv[:, 1] * (h - 1)).astype(int) % h, np.floor(uv[:, 0] * (w - 1)).astype(int) % w
    _, first, back = np.unique(np.round(X, 4), axis=0, return_index=True, return_inverse=True)
    T = np.asarray(back).ravel()[np.asarray(mesh[2], int)].reshape(-1, 3)
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    return X[first], T, np.clip(im[y[first], x[first], :3], 0, 1)


def lump(seed: int, size: float) -> Loose:
    """A torn piece of flesh."""
    rng = np.random.default_rng(seed)
    n, m = 7, 10
    V, UV, T = [], [], []
    k = 0.7 + 0.7 * rng.random(3)
    ph = rng.random(4) * 6
    for i in range(n + 1):
        for j in range(m + 1):
            a, b = math.pi * i / n, 2 * math.pi * j / m
            p = np.array([math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b)])
            r = 1 + 0.28 * math.sin(3 * p[0] + ph[0]) * math.cos(4 * p[1] + ph[1]) + 0.18 * math.sin(7 * p[2] + ph[2])
            V.append(p * r * k * size / 2)
            UV.append((j / m, i / n))
    for i in range(n):
        for j in range(m):
            p, q = i * (m + 1) + j, (i + 1) * (m + 1) + j
            T += [(p, p + 1, q), (p + 1, q + 1, q)]
    return _loose(V, UV, T, "lump")


# --- a mesh and a cut --------------------------------------------------------------------------------------------------------------------
def clip(X: np.ndarray, side: np.ndarray) -> np.ndarray:
    """What is left of triangles on one side of a plane. X = (triangles, 3 corners, numbers of a corner), side = how far each corner is on the side that stays."""
    inside = side >= 0
    n = inside.sum(1)
    out = [X[n == 3]]
    for k in (1, 2):
        Y, s, i = X[n == k], side[n == k], inside[n == k]
        if not len(Y):
            continue
        first = (i if k == 1 else ~i).argmax(1)  # the corner that is alone on its side
        at = np.arange(len(Y))
        a, b, c = (Y[at, (first + j) % 3] for j in range(3))
        sa, sb, sc = (s[at, (first + j) % 3] for j in range(3))
        ab, ac = a + (b - a) * (sa / (sa - sb))[:, None], a + (c - a) * (sa / (sa - sc))[:, None]
        out += [np.stack([a, ab, ac], 1)] if k == 1 else [np.stack([ab, b, c], 1), np.stack([ab, c, ac], 1)]
    return np.concatenate(out)


def section(X: np.ndarray, side: np.ndarray) -> np.ndarray:
    """Where a plane goes through triangles: the points on it."""
    out = []
    for k in range(3):
        a, b, da, db = X[:, k, :3], X[:, (k + 1) % 3, :3], side[:, k], side[:, (k + 1) % 3]
        cross = (da >= 0) != (db >= 0)
        x = (da[cross] / (da[cross] - db[cross]))[:, None]
        out.append(a[cross] + (b[cross] - a[cross]) * x)
    return np.concatenate(out) if out else np.zeros((0, 3))


def hull(Q: np.ndarray) -> np.ndarray:
    """The outline round points on a plane."""
    Q = np.unique(np.round(Q, 3), axis=0)
    if len(Q) < 3:
        return Q

    def half(P):
        out: list = []
        for p in P:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(list(Q)) + half(list(Q[::-1])))


# --- a rope that falls ---------------------------------------------------------------------------------------------------------------------
def rope(ends, times, long: float, n: int = 16, seed: int = 1, floor: float = 0.0, thick: float = 0.1, tears: float = 1.25) -> list[np.ndarray]:
    """The way of something soft between two moving ends: ends(t) = (place, place). It hangs, drags over the ground, and once the ends are further apart than `tears`
    times its length it lets go of the second one. One row of places for every time."""
    a, b = (np.asarray(x, float) for x in ends(times[0]))
    u = np.linspace(0, 1, n)[:, None]
    rng = np.random.default_rng(seed)
    X = a + (b - a) * u + (rng.random((n, 3)) - 0.5) * 0.06
    was, each, free, out, t = X.copy(), long / (n - 1), False, [], times[0]
    h = 1 / 120
    for now in times:
        while t < now - 1e-9:
            t += h
            a, b = (np.asarray(x, float) for x in ends(t))
            v = (X - was) * 0.985
            on = X[:, 1] <= floor + thick * 1.05
            v[on] *= [0.80, 1, 0.80]
            was, X = X, X + v + np.array([0, -60.0 * h * h, 0])
            free = free or np.linalg.norm(b - a) > long * tears
            for _ in range(10):
                d = X[1:] - X[:-1]
                L = np.linalg.norm(d, axis=1, keepdims=True)
                k = d * np.maximum(0.0, 1 - each / np.maximum(L, 1e-9)) * 0.5
                X[:-1] += k
                X[1:] -= k
                X[0] = a
                if not free:
                    X[-1] = b
                X[:, 1] = np.maximum(X[:, 1], floor + thick)
        out.append(X.copy())
    return out
