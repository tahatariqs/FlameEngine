"""What the people of a preview wear, as shapes: hair, robes, capes, crowns, horns, sheaths. All of it is made here from curves; nothing is somebody's model.

A piece of clothing is one of
  {"on": "Waist", "low", "high", "color", "grow", "start", "end", "flare"}   cloth that lies on a part ("Elbow" alone means both sides)
  {"mesh": "cape", "joint": "Waist", "color", ...}                            one of MESHES, with its own numbers
  {"joint", "size", "offset", "rotation", "color", "shape"}                   a plain block, ball or wedge
and every one may have `glow` and `material`. They never ship: in a game it is the player's own avatar."""
from __future__ import annotations

import json
import math
from functools import lru_cache

import numpy as np

from . import avatar, classic
from .motion import SIZES

PARTS = tuple(SIZES)


class Loose(tuple):
    """A mesh that is good for one picture only, because it has moved: cloth over legs that run. `uv` and `picture`: real cloth with a picture on it (flame.worn),
    `tint`: what the picture is multiplied with."""
    uv = picture = None
    tint = (1.0, 1.0, 1.0)


def _soft(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def skirt(mesh: tuple, P: dict, at=(0, 0, 0), wind=(0, 0, 0)) -> Loose:
    """A robe, a skirt or the lower half of a coat over legs that move: each leg pushes the cloth ahead of it and the rest hangs. P = the parts of the body, `at` = the piece's
    place on the Root, `wind` = how the hem is blown, in studs, seen from the body."""
    V, R = mesh[0] + np.asarray(at, float), P["Root"]
    if len(V) > 200 and (len(V) % 2 == 0):  # both faces of the cloth move as one
        outer = V[: len(V) // 2]
    else:
        outer = V
    x, y, z = outer.T
    own = lambda p: (p - R.p) @ R.r
    legs, ahead = [], []
    for side in ("Left", "Right"):
        hip, shin = P[side + "Hip"], P[side + "Knee"]
        top, knee, foot = own(hip.at((0, 0.61, 0))), own((hip.at((0, -0.40, 0)) + shin.at((0, 0.38, 0))) / 2), own(shin.at((0, -0.62, 0)))
        turn = [R.r.T @ hip.r, R.r.T @ shin.r]
        lines = [(q - p) / max(1e-6, np.linalg.norm(q - p)) for p, q in ((top, knee), (knee, foot))]
        d, long = np.maximum(0.0, top[1] - y), float(np.linalg.norm(knee - top))
        rest = -0.5 if side == "Left" else 0.5
        off = np.stack([x - rest, np.minimum(0.0, y * 0) + np.maximum(0.0, y - top[1]), z], 1)
        upper, lower = top + lines[0] * d[:, None] + off @ turn[0].T, knee + lines[1] * (d - long)[:, None] + off @ turn[1].T
        k = _soft((d - long + 0.35) / 0.7)[:, None]
        legs.append(upper * (1 - k) + lower * k)
        ahead.append(-(knee[2] - 0.0))
    front = np.clip(-z / 0.45, -1, 1)
    lead = np.clip(ahead[1] - ahead[0], -1.2, 1.2)
    right = _soft(0.5 + (x + 0.42 * lead * front) / 1.1)[:, None]
    leg = legs[0] * (1 - right) + legs[1] * right
    push = (z - leg[:, 2]) * front + (leg[:, 0] - x) * np.sign(x) * (1 - np.abs(front))
    deep = _soft(-y / 0.5)
    k = (_soft(push / 0.30 + 0.12) * deep)[:, None]
    down = np.clip(-y / 2.2, 0, 1.2)[:, None] ** 1.5
    moved = outer * (1 - k) + leg * k + np.asarray(wind, float) * down
    if outer is not V:
        moved = np.concatenate([moved, moved + (V[len(V) // 2:] - outer)])
    return Loose(avatar.smooth(moved - np.asarray(at, float), mesh[2]))


def blown(mesh: tuple, wind, top: float = 0.6, long: float = 3.0) -> Loose:
    """A cape, a scarf or long hair that trails behind whoever moves: `wind` in studs at its lower end."""
    k = np.clip((top - mesh[0][:, 1]) / long, 0, 1.2)[:, None] ** 1.5
    return Loose((mesh[0] + np.asarray(wind, float) * k, mesh[1], mesh[2]))


def _skin(rows, closed=True, thick=0.05) -> tuple:
    """Cloth through rows of points (top to bottom), seen from both sides, its inside a little further in."""
    R = np.asarray(rows, float)
    k, n = R.shape[:2]
    V, T = R.reshape(-1, 3), []
    for i in range(k - 1):
        for j in range(n if closed else n - 1):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            T += [(a, b, c), (a, c, d)]
    T = np.array(T)
    f, mid = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), V[T].mean(1)
    axis = R.mean(1).repeat(2 * (n if closed else n - 1), 0)[: len(T)] if closed else np.array([[0, 0, -0.6]])
    if float((f * (mid - axis) * (1, 0, 1)).sum()) < 0:
        T = T[:, ::-1]
    V, M, T = avatar.smooth(V, T)
    return avatar.join((V, M, T), (V - M * thick, -M, T[:, ::-1]))


def _oval(w, d, e, turn, x=0.0, z=0.0):
    c, s = np.sin(turn), -np.cos(turn)  # counted from the front to the right
    return x + w * np.sign(c) * np.abs(c) ** (2 / e), z + d * np.sign(s) * np.abs(s) ** (2 / e)


def robe(top=0.2, bottom=-1.8, size=(1.06, 0.58), hem=(1.45, 0.95), folds=9, deep=0.05, open=0.0, back=0.0, torn=0.0, seed=1) -> tuple:
    """A skirt, the lower half of a coat, a cloak: from `top` to `bottom` studs on its joint, `size` and `hem` = half width and half depth above and below, `folds` run down it.
    `open` = degrees left open in front, `back` = how far it is blown to the back at the hem, `torn` = how ragged the hem is."""
    n = 72
    turn = np.radians(np.linspace(open / 2, 360 - open / 2, n, endpoint=not open)) if open else np.arange(n) * 2 * math.pi / n
    r, rows = np.random.default_rng(seed), []
    ragged = r.uniform(0, 1, n) * torn
    for q in np.linspace(0, 1, 12):
        w, d = (a + (b - a) * q ** 0.85 for a, b in zip(size, hem))
        x, z = _oval(w, d, 4.2 - 1.6 * q, turn)
        wave = 1 + deep * q * (np.sin(folds * turn + 0.7 * seed) + 0.4 * np.sin(folds * 2.3 * turn + 2.0))
        y = top + (bottom - top) * q + ragged * max(0.0, q - 0.75) * 4 * 0.6
        rows.append(np.stack([x * wave, np.broadcast_to(y, n) + 0.03 * q * np.sin(folds * turn), z * wave + back * q * q], 1))
    return _skin(rows, not open)


def cape(length=3.6, wide=(1.05, 1.7), away=0.9, folds=5, torn=0.0, seed=2) -> tuple:
    """Cloth from both shoulders down the back, bent round them, its hem blown away from the body."""
    n, rows = 40, []
    u = np.linspace(-1, 1, n)
    ragged = np.random.default_rng(seed).uniform(0, 1, n) * torn
    for q in np.linspace(0, 1, 16):
        w = wide[0] + (wide[1] - wide[0]) * q ** 0.8
        z = 0.62 - 0.55 * (1 - q) ** 2 * np.abs(u) ** 3 + away * q ** 1.5 + (0.03 + 0.16 * q) * np.sin(folds * math.pi * u + 0.6 + 1.2 * q) + 0.12 * math.sin(4 * q)
        y = 0.86 - 0.10 * np.abs(u) ** 2 * (1 - q) - length * q + ragged * max(0.0, q - 0.8) * 5 * 0.5
        rows.append(np.stack([u * w, np.broadcast_to(y, n), z], 1))
    return _skin(rows, False)


def hood(depth=0.2) -> tuple:
    """Round the head, open at the face, with a soft point behind, and folds that lie on the shoulders."""
    n, rows = 40, []
    for y, r, back, gap in ((-0.95, 1.02, 0.10, 66), (-0.72, 0.84, 0.10, 70), (-0.45, 0.75, 0.10, 84), (-0.1, 0.76, 0.12, 92), (0.25, 0.77, 0.15, 90), (0.5, 0.74, 0.22, 76), (0.70, 0.62, 0.32, 50), (0.82, 0.40, 0.44, 24), (0.86, 0.12, 0.56, 6)):
        t = np.radians(np.linspace(gap / 2, 360 - gap / 2, n))
        x, z = _oval(r, r, 2.3, t)
        front = np.clip(-z / r, 0, 1) ** 2
        rows.append(np.stack([x, np.full(n, y) + 0.08 * front, z * (1 + depth * front) + back * (1 - front)], 1))
    return _skin(rows, False, 0.07)


def collar(high=0.42, out=0.28, open=70.0, low=0.62, size=(0.62, 0.44), puff=0.0) -> tuple:
    """A standing collar round the neck. `puff` makes it a roll of fur."""
    n = 48
    t = np.radians(np.linspace(open / 2, 360 - open / 2, n))
    if puff:
        rings, r = [], np.random.default_rng(4)
        for i, a in enumerate(t):
            x, z = _oval(size[0] + out, size[1] + out, 3, np.array([a]))
            b = np.arange(10) * 2 * math.pi / 10
            k = puff * (1 + 0.22 * r.uniform(-1, 1)) * (0.6 + 0.4 * min(1.0, 6 * min(i, n - 1 - i) / n))
            way = np.array([math.sin(a), 0, -math.cos(a)])
            rings.append(np.array([x[0], low + high / 2, z[0]]) + way * k * np.cos(b)[:, None] * 1.25 + np.array([0, 1, 0]) * k * np.sin(b)[:, None])
        return avatar.loft(rings)
    rows = []
    for q in np.linspace(0, 1, 5):
        x, z = _oval(size[0] + out * q ** 1.4, size[1] + out * q ** 1.4, 3, t)
        rows.append(np.stack([x, low + high * q * (0.75 + 0.25 * np.cos(t - math.pi)), z], 1))
    return _skin(rows, False)


def crown(points=8, high=0.42, low=0.18, r=0.70, y=0.42) -> tuple:
    n, rows = points * 8, []
    a = np.arange(n) * 2 * math.pi / n
    tooth = np.abs(((np.arange(n) / 8) % 1) - 0.5) * 2  # 1 between two points
    top = y + low + high * (1 - tooth) ** 1.3
    for q, k in ((0.0, 0.0), (0.08, 0.035), (0.30, 0.02), (0.38, 0.0), (1.0, 0.09)):
        R = r + k
        rows.append(np.stack([np.sin(a) * R, y + (top - y) * q if q > 0.4 else np.full(n, y + q * low * 2), -np.cos(a) * R], 1))
    return _skin(rows, True, 0.07)


def horn(side=1, long=1.0, bend=1.0, thick=0.20, up=1.0, at=(0.34, 0.46, -0.16)) -> tuple:
    """A ringed horn that leaves the head sideways and bends up and back to a point."""
    rings, p, n = [], np.array([side * at[0], at[1], at[2]]), 12
    d, m = np.array([side * 0.75, 0.62 * up, -0.22]), 18
    for i in range(m):
        q = i / (m - 1)
        d = d + np.array([-side * 0.085, 0.10 * up, 0.035]) * bend
        d /= np.linalg.norm(d)
        s = np.cross(d, (0, 0, 1.0))
        s /= np.linalg.norm(s)
        o, b = np.cross(d, s), np.arange(n) * 2 * math.pi / n
        r = thick * (1 - q) ** 0.75 * (1 + 0.10 * math.sin(q * 34) * (1 - q)) + 0.006
        rings.append(p + r * (np.cos(b)[:, None] * s + np.sin(b)[:, None] * o))
        p = p + d * long / m
    V, M, T = avatar.loft(rings)
    if float((M[: m * n] * (V[: m * n] - np.repeat(np.array(rings).mean(1), n, 0))).sum()) < 0:
        V, M, T = avatar.smooth(V, T[:, ::-1])
    return V, M, T


def scarf(tails=(1.9, 1.5), side=1, blown=0.8) -> tuple:
    """Wound round the neck, two ends that fly behind."""
    rings = []
    for a in np.linspace(0, 2 * math.pi, 40):
        b = np.arange(10) * 2 * math.pi / 10
        way = np.array([math.sin(a), 0, -math.cos(a)])
        rings.append(way * (0.56 + 0.05 * math.sin(3 * a)) * (1.05, 1, 0.9) + np.array([0, 0.90 + 0.05 * math.sin(2 * a + 1), 0]) + way * 0.17 * np.cos(b)[:, None] + np.array([0, 1, 0]) * 0.15 * np.sin(b)[:, None])
    out = [avatar.loft(rings, closed=False)]
    for i, L in enumerate(tails):
        rows, u = [], np.linspace(-1, 1, 8)
        for q in np.linspace(0, 1, 14):
            w = 0.20 + 0.10 * q
            rows.append(np.stack([side * (0.30 + 0.30 * i) + u * w + 0.16 * math.sin(5 * q + i), 0.86 - L * q * (1 - 0.45 * blown) + 0.14 * math.sin(6 * q + 2 * i) + 0 * u, 0.52 + L * blown * q + 0.06 * np.sin(3 * u + 5 * q)], 1))
        out.append(_skin(rows, False, 0.04))
    return avatar.join(*out)


def lapels(wide=0.30, low=-0.72) -> tuple:
    """The two edges of a robe that cross on the chest."""
    out = []
    for s, z in ((1, -0.555), (-1, -0.575)):
        a, b = np.array([s * 0.46, 0.84]), np.array([-s * 0.26, low])
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]]) * wide / 2
        P = [np.array([*(p + k * n), z]) for p, k in ((a, 1), (a, -1), (b, -1), (b, 1))]
        V = np.array([*P, *[p + (0, 0, 0.07) for p in P]])
        T = np.array([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)])
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        out.append(avatar.flat(V, T if float((f * (V[T].mean(1) - V.mean(0))).sum()) > 0 else T[:, ::-1]))
    return avatar.join(*out)


def sash(angle=38.0, wide=0.42, grow=0.06) -> tuple:
    """A band across the chest and the back."""
    t, rows = np.arange(48) * 2 * math.pi / 48, []
    x, z = _oval(1.0 + grow, 0.5 + grow, 14, t)
    for k in (0.5, -0.5):
        rows.append(np.stack([x, np.clip(x * math.tan(math.radians(angle)) * 0.95 + k * wide, -0.82, 0.86), z], 1))
    return _skin(rows, True, 0.05)


def beads(count=22, r=0.11, size=(0.62, 0.62), drop=0.55, y=0.80) -> tuple:
    out = []
    for i in range(count):
        a = 2 * math.pi * i / count
        front = max(0.0, math.cos(a)) ** 2
        c = np.array([math.sin(a) * size[0], y - drop * front, -math.cos(a) * size[1]])
        out.append(avatar.loft([c + p for p in (avatar._ring(r * math.sin(q), max(1e-3, r * math.cos(q)), max(1e-3, r * math.cos(q)), 2, n=8) for q in np.linspace(-1.5, 1.5, 6))]))
    return avatar.join(*out)


def plate(side=1, size=(0.68, 0.52, 0.66), at=(0.10, 0.30), rims=3) -> tuple:
    """A shoulder guard: plates that lie over each other."""
    out = []
    for i in range(rims):
        k, rows = 1 - 0.07 * i, []
        for q in np.linspace(0.04, 1, 7):
            a = q * math.pi / 2
            t = np.arange(28) * 2 * math.pi / 28
            x, z = _oval(size[0] * k * math.sin(a) + 1e-3, size[2] * k * math.sin(a) + 1e-3, 3, t)
            rows.append(np.stack([side * at[0] + x, np.full(28, at[1] - 0.20 * i + size[1] * math.cos(a) * (1 - 0.15 * i)), z], 1))
        out.append(_skin(rows, True, 0.05))
    return avatar.join(*out)


def bow(wide=1.3, high=0.9, tails=1.5) -> tuple:
    """The knot of a wide belt, on the back."""
    out = []
    for s in (-1, 1):
        rings = []
        for q in np.linspace(0, 1, 9):
            r = 0.10 + 0.5 * high * math.sin(math.pi * (0.10 + 0.72 * q)) ** 0.9
            b = np.arange(12) * 2 * math.pi / 12
            c = np.array([s * (0.08 + q * wide * 0.5), -0.05 + 0.12 * q, 0.80 + 0.05 * math.sin(3 * q)])
            rings.append(c + np.stack([0 * b, r * np.cos(b), 0.16 * np.sin(b) + 0.03 * np.sin(4 * b)], 1))
        out.append(avatar.loft(rings if s > 0 else rings[::-1]))
        rows, u = [], np.linspace(-1, 1, 6)
        for q in np.linspace(0, 1, 9):
            rows.append(np.stack([s * (0.16 + 0.34 * q) + u * (0.16 + 0.12 * q), -0.1 - tails * q + 0 * u, 0.80 + 0.30 * q + 0.04 * np.sin(3 * u + 6 * q)], 1))
        out.append(_skin(rows, False, 0.04))
    out.append(avatar.loft([avatar._ring(y, 0.18, 0.20, 3, z=0.82) for y in (-0.24, -0.18, 0.18, 0.24)]))
    return avatar.join(*out)


def hair(style="wild") -> tuple:
    """`avatar.hair` and three more: wild = big pointed locks that stand up and back, long = to the hips, tail = tied high."""
    R, L = avatar._round, []
    if style in avatar.HAIR:
        return avatar.hair(style)
    bangs = [avatar.lock([R(yaw * 0.6, 0.64, -0.04), R(yaw, 0.54, 0.12), R(yaw * 1.12, 0.42, 0.13), R(yaw * 1.2 + 4, 0.34 - drop, 0.09)], w, 0.13, 0.05) for yaw, w, drop in ((-50, 0.30, 0.50), (-31, 0.27, 0.06), (-12, 0.28, 0.0), (7, 0.24, 0.07), (26, 0.28, 0.02), (47, 0.30, 0.46))]  # the locks in the middle end above the eyes: a face nobody can read is no face
    if style == "wild":
        L = [avatar._cap(0.38, -0.35, 0.06)]
        for yaw, y, up, out, w in ((0, 0.52, 0.60, 0.10, 0.46), (40, 0.50, 0.52, 0.26, 0.44), (-40, 0.50, 0.56, 0.24, 0.44), (80, 0.40, 0.40, 0.44, 0.46), (-80, 0.40, 0.40, 0.44, 0.46), (118, 0.40, 0.42, 0.52, 0.50), (-118, 0.40, 0.42, 0.52, 0.50), (155, 0.42, 0.52, 0.50, 0.52), (-155, 0.42, 0.50, 0.52, 0.52), (180, 0.20, 0.10, 0.62, 0.54), (140, 0.0, -0.10, 0.52, 0.46), (-140, 0.0, -0.10, 0.52, 0.46), (100, 0.05, -0.06, 0.40, 0.42), (-100, 0.05, -0.06, 0.40, 0.42), (165, -0.25, -0.30, 0.34, 0.40), (-165, -0.25, -0.30, 0.34, 0.40)):
            a = R(yaw, y, 0.0)
            L.append(avatar.lock([(a[0] * 0.5, y + 0.10, a[2] * 0.5), R(yaw, y + up * 0.25, out * 0.4), R(yaw + 5, y + up * 0.65, out * 0.8), R(yaw + 14, y + up, out * 1.1)], w, 0.26, 0.04))
    else:
        L = [avatar._cap(0.40, -0.40, 0.06)]
        for s in (-1, 1):  # framing the face
            L.append(avatar.lock([R(40 * s, 0.6, -0.02), R(58 * s, 0.35, 0.12), R(66 * s, -0.15, 0.14), R(62 * s, -0.55, 0.16), (-0.60 * s, -1.25, -0.42)], 0.32, 0.13, 0.06))
        if style == "long":
            for yaw in range(76, 290, 21):
                a = math.radians(yaw)
                x, z = -math.sin(a), -math.cos(a)
                sway = 0.10 * math.sin(yaw * 0.13)
                L.append(avatar.lock([R(yaw, 0.60, -0.10), R(yaw, 0.25, 0.10), R(yaw, -0.35, 0.13), (x * 0.86, -1.10, z * 0.62 + 0.24), (x * 0.90 + sway, -1.90, z * 0.55 + 0.44), (x * 0.80 + 2 * sway, -2.70 - 0.3 * abs(math.sin(yaw)), z * 0.45 + 0.62)], 0.44, 0.16, 0.08))
        else:  # tail
            L.append(avatar.loft([avatar._ring(y, 0.17, 0.17, 2, z=0.60) + (0, 0, 0) for y in (0.42, 0.50, 0.60)]))
            for k in range(7):
                q = (k - 3) / 3
                L.append(avatar.lock([(0.05 * q, 0.52, 0.50), (0.16 * q, 0.86, 0.90), (0.30 * q, 0.55, 1.25), (0.36 * q, -0.30, 1.35 + 0.1 * abs(q)), (0.30 * q, -1.20 + 0.3 * abs(q), 1.25)], 0.34, 0.20, 0.05))
    return avatar.join(*L, *bangs)


def marks(kind="chest") -> tuple:
    """Painted lines on skin or cloth: "chest" = jagged strokes like claws, "cheek" = strokes under the eyes."""
    if kind == "cheek":
        return avatar.join(*[avatar._lift(avatar._blob(np.array([(s * 0.30, -0.06), (s * 0.40, -0.10), (s * 0.24, -0.40 + 0.1 * i)]) - (s * 0.12 * i, 0.02 * i), "#000"))[0] for s in (-1, 1) for i in range(2)])
    out = []
    for s in (-1, 1):
        for y, w in ((0.42, 0.62), (0.12, 0.52), (-0.18, 0.40)):
            P = np.array([(0.10, y), (0.16 + w * 0.45, y + 0.20), (0.16 + w * 0.40, y + 0.08), (0.16 + w, y + 0.26), (0.16 + w * 0.42, y - 0.02), (0.18 + w * 0.36, y + 0.08), (0.10, y - 0.09)]) * (s, 1)
            V = np.column_stack([P, np.full(len(P), -0.515)])
            T = np.array([(0, i, i + 1) for i in range(1, len(P) - 1)])
            f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
            out.append(avatar.flat(V, np.where((f[:, 2] > 0)[:, None], T[:, ::-1], T)))
    return avatar.join(*out)


def sword(long=3.3, curve=0.24) -> tuple:
    """A sheathed blade, lying along Z."""
    return avatar.blade((0.13, 0.26, long), curve, 0.06, True)


def sickle(long=3.4, wide=0.62, thick=0.12, sweep=95) -> tuple:
    """The blade of a scythe: it leaves its shaft along Y and bends round to a point toward +Z, the edge on the inside."""
    rings, R, m = [], long / math.radians(sweep), 14
    for i in range(m + 1):
        q = i / m
        a = math.radians(sweep) * q
        way = np.array([0, -math.sin(a), math.cos(a)])  # toward the middle of the bend, where the edge is
        at, w = np.array([0, R * math.sin(a), R * (1 - math.cos(a))]), wide * max(0.02, (1 - q) ** 0.62)
        d = thick * max(0.05, 1 - q)
        rings.append([at + way * w * 0.6, at + way * w * 0.2 + (d / 2, 0, 0), at - way * w * 0.4 + (d / 2, 0, 0), at - way * w * 0.4 - (d / 2, 0, 0), at + way * w * 0.2 - (d / 2, 0, 0)])
    V, n, T = np.array(rings).reshape(-1, 3), 5, []
    for i in range(m):
        for q in range(n):
            a, b = i * n + q, i * n + (q + 1) % n
            T += [(a, b, b + n), (a, b + n, a + n)]
    T = np.array(T + [(0, q + 1, q) for q in range(1, n - 1)])
    f, mid = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), np.repeat(np.array(rings).mean(1), 2 * n, 0)
    if float((f[:2 * n * m] * (V[T[:2 * n * m]].mean(1) - mid[:2 * n * m])).sum()) < 0:
        T = T[:, ::-1]
    return avatar.flat(V, T)


def claws(long=0.42) -> tuple:
    out = []
    for x in (-0.33, -0.11, 0.11, 0.33):
        out.append(avatar.loft([avatar._ring(-0.12 - long * q, 0.085 * (1 - q) + 0.004, 0.10 * (1 - q) + 0.004, 2, x=x, z=-0.34 - 0.14 * q * q, n=8) for q in (1, 0.7, 0.4, 0.15, 0)]))
    return avatar.join(*out)


MESHES = {f.__name__: f for f in (robe, cape, hood, collar, crown, horn, scarf, lapels, sash, beads, plate, bow, hair, marks, sword, sickle, claws)} | {"rod": avatar.rod, "blade": avatar.blade}
KEEP = {"mesh", "joint", "offset", "rotation", "color", "glow", "material", "scale", "keep", "tag"}


@lru_cache(None)
def shape(key: tuple) -> tuple:
    """(points, normals, triangles) of a piece, by its key."""
    kind, name, args = key
    kw = {k: tuple(v) if isinstance(v, list) else v for k, v in json.loads(args).items()}
    if kind in ("body", "classic"):
        return avatar.part(name, kw["body"])
    if kind == "face":
        return avatar.face(name, kw["eyes"])[kw["i"]][0]
    if kind == "cloth":
        return avatar.shell(name, **kw)
    return MESHES[name](**kw)


FOLDED = ("robe", "cape", "hood", "collar", "scarf", "lapels", "sash", "bow")  # what hangs in folds


def folded(key: tuple) -> bool:
    return key[0] == "cloth" or key[0] == "mesh" and key[1] in FOLDED


def corners(key: tuple) -> np.ndarray:
    """The same, as rows of place, normal and a place on a picture, for the renderer. On cloth the picture goes round the body and hangs down."""
    if key[0] == "classic":
        return classic.corners(key[1], json.loads(key[2])["body"])
    V, M, T = shape(key)
    i = np.asarray(T).reshape(-1)
    if not folded(key):
        return np.hstack([V[i], M[i], V[i, :2]]).astype(np.float32)
    P = V[i]
    if key[1] in ("scarf", "lapels", "sash", "bow"):
        u = P[:, 0] * 0.42 + P[:, 2] * 0.23
    else:
        q = (np.arctan2(P[:, 2], P[:, 0]) / (2 * np.pi)).reshape(-1, 3)
        q = np.where((np.ptp(q, axis=1) > 0.5)[:, None] & (q < 0), q + 1, q)  # a triangle across the seam
        u = q.reshape(-1) * max(1, round(float(np.ptp(V[:, [0, 2]], axis=0).mean()) * 1.1))
    return np.hstack([P, M[i], np.stack([u, P[:, 1] * 0.30 + 0.13], axis=1)]).astype(np.float32)


@lru_cache(1)
def cloth() -> np.ndarray:
    """Flame's own cloth as a picture that repeats: folds that hang down with their light and shade, a crease here and there, and the weave."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    g, t = np.random.default_rng(11), 2 * np.pi
    high = np.zeros((n, n))
    bent = 0.016 * np.sin(t * (y + 0.2)) + 0.012 * np.sin(t * (2 * y + x + 0.6)) + 0.005 * np.sin(t * (5 * y - x))
    for k, a in ((3, 1.0), (5, 0.8), (8, 0.55), (13, 0.32), (21, 0.16)):
        soft = 0.62 + 0.38 * np.sin(t * (y * g.integers(1, 3) + g.random()) + 2 * np.sin(t * (x + g.random())))
        high += a / k * (1 - np.abs(np.sin(np.pi * (k * (x + bent * (1 + 4 / k))) + t * g.random()))) ** 1.6 * soft
    for _ in range(9):  # creases that run across
        cx, cy, w, h, s = g.random(), g.random(), g.uniform(0.10, 0.24), g.uniform(0.008, 0.016), g.uniform(-0.5, 0.5)
        dx, dy = (x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5
        high += 0.030 * np.exp(-(dx / w) ** 2 - ((dy - s * dx) / h) ** 2)
    slope = (np.roll(high, -2, 1) - np.roll(high, 2, 1)) * n / 4 + 0.6 * (np.roll(high, -2, 0) - np.roll(high, 2, 0)) * n / 4
    deep = high - sum(np.roll(high, s, 1) for s in (-26, -13, 13, 26)) / 4
    out = 0.86 + 0.11 * np.tanh(slope * 0.55) + 1.3 * np.clip(deep, -0.16, 0.10) + 0.022 * (np.sin(t * 128 * x) * np.sin(t * 128 * y))
    out = np.clip(out, 0.45, 1.0)
    return np.dstack([out, out, out, np.ones_like(out)]).astype(np.float32)


def _key(kind, name, /, **kw) -> tuple:
    return ("people", (kind, name, json.dumps(kw, sort_keys=True)))


@lru_cache(None)
def _pieces(wears: str, mood: str, eyes: str, body: str) -> tuple:
    out = []
    if mood:
        for i, (_, c) in enumerate(avatar.face(mood, eyes)):
            out.append({"joint": "Neck", "key": _key("face", mood, eyes=eyes, i=i), "color": c, "paint": True, "eye": c == eyes and eyes != avatar.INK})
    for x in json.loads(wears):
        if "worn" in x:  # real clothes: `flame.worn` draws them
            continue
        if "on" in x:
            for j in ([x["on"]] if x["on"] in PARTS else ["Left" + x["on"], "Right" + x["on"]]):
                out.append({**x, "joint": j, "key": _key("cloth", j, **{k: x[k] for k in ("low", "high", "grow", "start", "end", "flare") if k in x}, body=body), "material": x.get("material", "Fabric")})
        elif "mesh" in x:
            out.append({**x, "joint": x.get("joint", "Neck" if x["mesh"] in ("hair", "hood", "crown", "horn") else "Waist"), "key": _key("mesh", x["mesh"], **{k: v for k, v in x.items() if k not in KEEP}), "material": x.get("material", "Hair" if x["mesh"] == "hair" else "Fabric" if x["mesh"] in ("robe", "cape", "hood", "collar", "scarf", "lapels", "sash", "bow") else "SmoothPlastic")})
        else:
            out.append(x)
    return tuple(out)


def pieces(actor: dict, mood: str | None, body: str) -> tuple:
    """Everything somebody has on, face first: each with its joint, a key for `shape` (or a size, for a block), its colour, light and material."""
    return _pieces(json.dumps(actor.get("wears", [])), mood or "", actor.get("eyes", avatar.INK), body)


def problem(x) -> str | None:
    """What is wrong with one piece of clothing, or None."""
    if isinstance(x, dict) and "worn" in x:
        return None
    if not isinstance(x, dict) or "color" not in x:
        return "It needs a color"
    if "on" in x:
        if x["on"] not in PARTS and "Left" + str(x["on"]) not in PARTS:
            return f"There is no part '{x['on']}'"
        return None if {"low", "high"} <= set(x) else "Cloth needs low and high"
    if "mesh" in x:
        if x["mesh"] not in MESHES:
            return f"There is no piece '{x['mesh']}'. There is: " + ", ".join(MESHES)
        try:
            shape(_key("mesh", x["mesh"], **{k: v for k, v in x.items() if k not in KEEP})[1])
        except (TypeError, KeyError, ValueError) as e:
            return f"{x['mesh']}: {e}"
        return None if x.get("joint", "Neck") in PARTS else f"There is no joint '{x['joint']}'"
    return None if {"joint", "size"} <= set(x) and x["joint"] in PARTS else "A block needs a joint and a size"


def mix(a: str, b: str, k: float) -> str:
    """A colour between two: mix("#FF0000", "#FFFFFF", 0.25) is a quarter of the way to white."""
    p = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * k):02X}" for x, y in zip(p(a), p(b)))


MOODS = {"ready": "focus", "gather": "focus", "reach-up": "angry", "both-up": "angry", "spread": "focus", "push": "shout", "point": "angry", "call": "angry", "wind-up": "angry", "slam": "shout", "thrust": "shout", "slash": "shout", "slash-down": "shout", "slash-up": "shout", "slash-back": "shout", "raise": "angry", "low": "angry", "backhand": "angry", "brace": "wide", "lean-back": "wide", "stand-tall": "calm",
         "recover": "weary", "limp": "closed", "struggle": "pain", "bound": "pain", "crushed": "hurt", "wedged": "strain", "wedged-low": "shout", "draped": "closed", "hung": "pain", "struck": "pain", "flung": "pain", "sprawled": "closed", "clench": "calm", "guard": "shout", "flinch": "shout", "heave": "strain", "kneel": "weary", "turn-away": "calm", "run": "angry", "chamber": "angry", "kick": "shout", "kick-up": "shout", "reel-left": "pain", "reel-right": "pain", "doubled": "hurt", "reel-back": "pain"}

__all__ = ["MESHES", "MOODS", "cloth", "corners", "folded", "mix", "pieces", "problem", "shape"]
