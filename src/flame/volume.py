"""Volumes: smoke, dust, fog and light that stands in it. Twin of runtime/roblox/Flame/VFX/Volume.luau; shared fixtures hold both equal.

A cloud is up to a few hundred pieces, each a picture of real simulated smoke (`gas3d.puffs`) that always faces the eye. What makes them one body:

    where    `mode` "trail": every piece leaves the place where its source stood at that moment (a tyre, a hand, a rocket) and is slowed,
             lifted, blown and curled from there. "flow": it goes the way a simulated explosion, plume or ring took it. "fog": it drifts in a box.
             "beam": it drifts inside the first lamp's beam, so dust shows the light.
    light    how much smoke lies between a piece and the sun is counted in a coarse grid of the cloud itself, so a cloud has a bright side, a
             dark belly and a glowing edge against the light. The pictures are lit from one side, and that side is turned to the light.
    lamps    beams with a place, a direction and a width (headlights, a spell, sun through a window): the pieces inside one light up.
    heat     pieces that are fresh from a fire glow by themselves and cool.
"""
from __future__ import annotations

import functools
import math

import numpy as np

from .choreo import unpack
from .curves import sample, value

BITS = 8  # what each piece was dealt: three for its place, one for its size, three for the way it is thrown, one for its turn
GRID = 10  # cells along the longest side of the cloud when its shadow is counted
CELLS = 4
TAU = 2 * math.pi


def _smooth(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


@functools.lru_cache(32)
def _way(text: str, moments: int, count: int) -> np.ndarray:
    return unpack(text).reshape(moments, count, 4)


def _through(w: np.ndarray, x: float) -> np.ndarray:
    """A smooth line through the moments of a flow at place x (0 .. moments - 1)."""
    n = len(w)
    i = int(min(max(math.floor(x), 0), n - 2))
    f = min(max(x - i, 0.0), 1.0)
    a, b, c, d = w[max(i - 1, 0)], w[i], w[i + 1], w[min(i + 2, n - 1)]
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def curls(P: np.ndarray, t: float, grain: float, phase: np.ndarray) -> np.ndarray:
    x, y, z = (P[:, i] * grain for i in range(3))
    s, c = np.sin, np.cos
    return np.stack([s(y + 0.9 * t + phase) + 0.5 * s(2.3 * z - 1.1 * t + 1), 0.6 * (s(z + 0.7 * t + 2 + phase) + 0.5 * s(2.3 * x - 1.0 * t)), c(x + 0.8 * t + 4 - phase) + 0.5 * s(2.3 * y - 1.2 * t + 3)], 1)


def pieces(l: dict, t: float, frame, eye, places=()) -> dict | None:
    """The cloud at time t: places, sizes, how thick, how hot, which picture, how far turned. `frame(b)` is where the source stood at time b."""
    n, tr, bits = l["count"], l["tracks"], unpack(l["bits"], BITS)
    big, floor = value(tr["size"], t), l.get("floor")
    s0, s1 = l["sizes"]
    if l["mode"] == "fog":
        A, age = np.array(l["area"], float), t - l["start"]
        mid = frame(t).p
        P = (bits[:, :3] - (0.5, 0, 0.5)) * A + np.array(l["wind"]) * (1, 0, 1) * age
        P = P + curls(P, t, l["grain"], TAU * 0.15 * bits[:, 7]) * l["swirl"]
        c = np.array(eye, float) if l["follow"] else mid
        off = P - (c - mid if l["follow"] else 0) * np.array([1, 0, 1])
        for i in (0, 2):
            off[:, i] = (off[:, i] + A[i] / 2) % A[i] - A[i] / 2
        W = np.stack([off[:, 0] + (c[0] if l["follow"] else mid[0]), mid[1] + P[:, 1], off[:, 2] + (c[2] if l["follow"] else mid[2])], 1)
        op = value(tr["opacity"], t) * (1 - _smooth(0.55, 1, 2 * np.abs(off[:, 0]) / A[0])) * (1 - _smooth(0.55, 1, 2 * np.abs(off[:, 2]) / A[2])) * (1 - 0.65 * np.clip(bits[:, 1], 0, 1))
        size, heat, a, cell = (s0 + (s1 - s0) * bits[:, 3]) * big, np.zeros(n), np.full(n, age), np.arange(n)
        B = bits
    elif l["mode"] == "beam":
        (at, D), q, age = places[0], l["lamps"][0], t - l["start"]
        u = (bits[:, 0] + 0.03 * age) % 1
        far = q["range"] * u ** 0.8
        wide = far * math.tan(math.radians(min(q["cone"], 150) / 2))
        X, Y = across(D)
        r, a = 0.8 * wide * np.sqrt(bits[:, 1]), TAU * bits[:, 2] + 0.15 * age
        W = at + D * far[:, None] + X * (r * np.cos(a))[:, None] + Y * (r * np.sin(a))[:, None]
        W = W + curls(W, t, l["grain"], TAU * 0.15 * bits[:, 7]) * l["swirl"]
        size = (s0 + wide * s1) * (0.75 + 0.5 * bits[:, 3]) * big
        op = value(tr["opacity"], t) * _smooth(0, 0.08, u) * (1 - _smooth(0.8, 1, u))
        a, heat, cell, B = np.full(n, age), np.zeros(n), np.arange(n), bits
    else:
        if l["mode"] == "trail":
            gap = (min(l["life"], l["stop"] - l["start"]) if l["burst"] else l["life"]) / n  # a burst throws all its pieces out while it lasts
            j = np.arange(max(0, math.floor((t - l["life"] - l["start"]) / gap)), max(0, math.floor((t - l["start"]) / gap)) + 1)
            born = l["start"] + j * gap
            m = (born <= t + 1e-9) & (t - born < l["life"]) & (born < l["stop"])
            j, born = j[m], born[m]
            if not len(j):
                return None
            B = bits[j % n]
            force = np.array([value(tr["rate"], b) for b in born])
            keep = force > 0.004
            j, born, B, force = j[keep], born[keep], B[keep], force[keep]
            if not len(j):
                return None
            a, life = t - born, np.full(len(j), l["life"])
            F = [frame(b) for b in born]
            S, R = np.array([f.p for f in F]), np.array([f.r for f in F])
            d, w = 2 * B[:, :3] - 1, 2 * B[:, 4:7] - 1
            launch = np.array(l["launch"], float)
            v = launch * (0.1 + 1.3 * B[:, 3:4] if l["burst"] else 0.6 + 0.8 * B[:, 3:4]) + float(np.linalg.norm(launch)) * l["scatter"] * w * (0.15 + 1.1 * B[:, 3:4] if l["burst"] else 1.0)  # a burst opens like a cone
            o = d * l["spread"]
            S, v = S + np.einsum("nij,nj->ni", R, o), np.einsum("nij,nj->ni", R, v)
            k = max(l["drag"], 1e-3)
            g = ((1 - np.exp(-k * a)) / k)[:, None]
            late = a[:, None] - g
            W = S + v * g + (np.array([0, l["rise"], 0]) + np.array(l["wind"])) * late
            force, j = force * np.minimum(1, (a + 1 / 120) / 0.02 if l["burst"] else a / (0.05 * l["life"] + 0.02)), j % n
        else:
            f, x = l["flow"], (t - l["start"]) / max(l["stop"] - l["start"], 1e-6)
            way = _through(_way(f["way"], f["moments"], f["count"])[:, :n], x * (f["moments"] - 1))
            home, T = frame(l["start"]), l["stop"] - l["start"]
            local = (way[:, :3] * f["span"] + f["low"]) * l["reach"]
            born, j, B = np.array(f["born"][:n]) / f["seconds"] * T, np.arange(n), bits
            a = x * T - born
            m = (a >= 0) & (x < 1)
            if not m.any():
                return None
            local, a, j, B, way, born = local[m], a[m], j[m], B[m], way[m], born[m]
            life = np.maximum(T - born, 1e-3)
            W = local @ home.r.T + home.p + np.array(l["wind"]) * a[:, None]
            force = np.minimum(1, a / 0.06)
        q = np.clip(a / life, 0, 1)
        W = W + curls(W, t, l["grain"], TAU * 0.15 * B[:, 7]) * (l["swirl"] * (1 - np.exp(-0.9 * a)))[:, None]
        size = (s0 + (s1 - s0) * (1 - np.exp(-l["swell"] * q)) / (1 - math.exp(-l["swell"]))) * (0.75 + 0.5 * B[:, 3]) * big
        op = value(tr["opacity"], t) * force * (1 - _smooth(l["thins"], 1, q))
        heat = (np.exp(-a / l["heatSeconds"]) if l["mode"] == "trail" else np.clip(way[:, 3], 0, 1) ** 1.3) if l["heatSeconds"] > 0 else np.zeros(len(a))
        cell = j
    if floor is not None:
        W[:, 1] = np.maximum(W[:, 1], floor + 0.34 * size)
    far = np.linalg.norm(W - np.asarray(eye, float), axis=1)
    op = np.clip(op * np.clip((far - 0.30 * size) / np.maximum(0.7 * size, 1e-6), 0, 1), 0, 1)  # a piece right at the lens would be a wall
    turn = (B[:, 7] - 0.5) * (1.0 + 0.3 * np.asarray(a))
    return {"P": W, "size": size, "op": op, "heat": heat, "slot": cell, "cell": cell % (CELLS * CELLS), "turn": turn}


class Shade:
    """How much of the cloud lies along a line, counted in a coarse grid of the cloud itself."""

    def __init__(self, P, size, op):
        lo, hi = (P - size[:, None] / 2).min(0), (P + size[:, None] / 2).max(0)
        self.c = c = max(float((hi - lo).max()) / GRID, 0.25)
        self.lo, self.n = lo, np.ceil((hi - lo) / c).astype(int) + 2
        self.g = np.zeros(self.n)
        mass = op * size * size / (c * c)
        x = (P - lo) / c
        i = np.floor(x).astype(int)
        f = x - i
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                    np.add.at(self.g, (i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz), w * mass)

    def at(self, P):
        x = (P - self.lo) / self.c
        i = np.floor(x).astype(int)
        f = x - i
        out = np.zeros(len(P))
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    q = i + (dx, dy, dz)
                    ok = ((q >= 0) & (q < self.n)).all(1)
                    w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                    q = np.clip(q, 0, self.n - 1)
                    out += np.where(ok, w * self.g[q[:, 0], q[:, 1], q[:, 2]], 0)
        return out

    def along(self, P, D, steps):
        return sum(self.at(P + D * (self.c * (s + 0.8))) for s in range(steps))


def bars(a: np.ndarray, b: np.ndarray, count: float, t: float) -> np.ndarray:
    """The pattern of a beam that comes through leaves or broken boards: bright stripes of uneven width that slowly shift."""
    x = np.sin(a * count + 0.21 * t) + 0.6 * np.sin(a * count * 2.3 + b * count * 0.7 - 0.13 * t + 1.7) + 0.4 * np.sin(b * count * 1.9 + 0.17 * t + 4.1)
    return _smooth(-0.15, 0.75, x)


def across(D: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two directions square to D and to each other."""
    x = np.cross(D, (0, 1, 0) if abs(D[1]) < 0.9 else (1, 0, 0))
    x = x / np.linalg.norm(x)
    return x, np.cross(x, D)


def lamp(q: dict, place, t: float, P: np.ndarray, eye: np.ndarray, shade: Shade | None) -> np.ndarray:
    """How strongly one lamp lights smoke at the places P, 0 and up."""
    at, D = place
    d = P - at
    r = np.maximum(np.linalg.norm(d, axis=1), 1e-3)
    u = d / r[:, None]
    out = np.clip(1 - r / q["range"], 0, 1) ** 1.5
    along = u @ D
    if q["cone"] < 180:
        half = math.radians(q["cone"] / 2)
        out = out * _smooth(math.cos(half), math.cos(half * 0.55), along)
    if q["bars"]:
        x, y = across(D)
        k = np.maximum(along, 0.05)
        out = out * bars((u @ x) / k, (u @ y) / k, q["bars"], t)
    if shade is not None:
        out = out * np.exp(-0.5 * q["dims"] * shade.along(P, -u, 2))
    see = (P - eye) / np.maximum(np.linalg.norm(P - eye, axis=1, keepdims=True), 1e-3)
    return out * (0.7 + 0.9 * np.clip(-(see * u).sum(1), 0, 1) ** 3)  # brightest when it shines toward the eye


def lit(l: dict, t: float, c: dict, eye, look, sun, places) -> dict:
    """The light on the cloud. `look` = (right, up) of the camera, `sun` = the way to it, `places` = where each lamp stands and looks: [(at, dir)].
    Gives the axis of every piece (its bright end) and, for its dark and its bright end, how light it is (0 .. 1.3) and what glows in it."""
    P, size, eye = c["P"], c["size"], np.asarray(eye, float)
    right, up = look
    shade = Shade(P, size, c["op"])
    s = np.asarray(sun, float) + (0, 0.35, 0)
    a, b = float(s @ right), float(s @ up)
    k = math.hypot(a, b)
    a, b = (a / k, b / k) if k > 1e-3 else (0.0, 1.0)
    ca, sa = np.cos(c["turn"]), np.sin(c["turn"])
    axis = right * (a * ca - b * sa)[:, None] + up * (a * sa + b * ca)[:, None]
    see = (P - eye) / np.maximum(np.linalg.norm(P - eye, axis=1, keepdims=True), 1e-3)
    ahead = np.clip(see @ np.asarray(sun, float), 0, 1) ** 3
    ends, sig = [], l["shadow"]
    warm = value(l["tracks"]["glow"], t) * c["heat"] ** 1.5
    fire = np.array(sample(l["tracks"]["glowColor"], t))
    for side in (-1, 1):
        E = P + axis * (side * 0.28 * size)[:, None]
        T = np.exp(-sig * shade.along(E, np.asarray(sun, float), 5))
        sky = np.exp(-0.6 * sig * shade.along(E, np.array([0.0, 1.0, 0.0]), 3))
        L = np.clip(0.40 * sky + (0.72 + 0.55 * ahead) * T, 0, 1.3)
        G = warm[:, None] * (fire + (fire.max() - fire) * (0.62 * c["heat"] ** 4)[:, None])  # the hottest is nearly white
        for q, place in zip(l["lamps"], places):
            power = value(q["power"], t)
            if power > 1e-3:
                G = G + (power * lamp(q, place, t, E, eye, shade))[:, None] * np.array(q["color"])
        ends.append((L, G))
    return {"axis": axis, "ends": ends}
