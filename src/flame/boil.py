"""The large fires and clouds of the realistic side, SIMULATED: burning petrol, the smoke of a shot, the dust of a hit. `scripts/fire.py` bakes them into the sheets that come with Flame; nobody waits for them later.

A painting of noise can look like fire for a moment, but it does not age like fire: it stays a pattern on a ball. Here hot gas swells, rises, rolls over and cools from its skin inward, and what is too fine for the grid (folds inside
the folds) is noise that is carried along by the same flow, so it stretches and curls with it instead of standing still.
"""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import fft, ndimage

from .gas3d import Gas, _smooth
from .rng import stream

TURN = 0.34  # seconds after which carried noise is laid anew, or it would be drawn out into threads


class Boil(Gas):
    """`Gas` that also carries the places its fine folds are read from: two sets, laid anew in turn and blended."""

    def __init__(self, n, rng, turn=TURN):
        super().__init__(n, rng)
        self.m, self.turn, self.t = n // 2, turn, 0.0
        self.grid = np.indices((self.m,) * 3, dtype=np.float32)
        self.lay = [self.grid.copy(), self.grid.copy()]
        self.round = [0, -1]

    def step(self, dt, *a, **k):
        super().step(dt, *a, **k)
        U = np.stack([f[::2, ::2, ::2] for f in (self.u, self.v, self.w)]) * (dt / (2 * self.h))
        back = self.grid - U
        for p in range(2):
            now = math.floor((self.t + dt) / self.turn + 0.5 * p)
            if now != self.round[p] and self.t > 0:
                self.lay[p] = self.grid.copy()
            self.round[p] = now
            self.lay[p] = np.stack(list(self.pool.map(lambda f: ndimage.map_coordinates(f, back, order=1, mode="nearest"), self.lay[p])))
        self.t += dt

    def folds(self):
        """What `march` needs to draw them: the two sets of places, how much each counts, and which laying it is."""
        w = [1 - abs(2 * ((self.t / self.turn + 0.5 * p) % 1.0) - 1) for p in range(2)]
        return [(q.astype(np.float16), a, k) for q, a, k in zip(self.lay, w, self.round)]


def grain(px: int, seed: int, slope=-1.9, low=3.0) -> np.ndarray:
    """A cube of noise that repeats, in every size from `low` waves on."""
    r = np.random.default_rng(seed)
    kx, ky, kz = np.meshgrid(np.fft.fftfreq(px) * px, np.fft.fftfreq(px) * px, np.fft.rfftfreq(px) * px, indexing="ij")
    f = np.sqrt(kx * kx + ky * ky + kz * kz)
    band = _smooth(low * 0.5, low, f) * np.clip(f, 1, None) ** (slope - 0.5) * np.exp(-((f / (px * 0.40)) ** 2))
    q = fft.irfftn(fft.rfftn(r.standard_normal((px, px, px)).astype(np.float32), workers=4) * band.astype(np.float32), (px, px, px), workers=4)
    return (q / q.std()).astype(np.float32)


def heat_light(T) -> np.ndarray:
    """The light of glowing soot at a heat of 0 to 1.3, linear: a dull red that is nearly black, orange, yellow, blinding."""
    T = np.clip(T, 0, 1.4)[..., None]
    return (np.array([1.0, 0.165, 0.010]) * T**3.4 * 1.5 + np.array([1.0, 0.27, 0.016]) * np.clip(T - 0.55, 0, None) ** 2 * 6.0 + np.array([0.9, 0.62, 0.20]) * np.clip(T - 0.92, 0, None) ** 1.7 * 14.0).astype(np.float32)


def march(vol, noise, px, box, rough=0.5, thick=26.0, ash=(0.045, 0.040, 0.037), sky=1.0, light=(-0.55, 0.75, 0.35), glow=1.0, edge=0.16, finer=1.0, crust=0.0, lobes=0.0, end=False):
    """A picture of one moment: (linear colour that is already weighed with its cover, how much it hides), px on a side, seen along Z. `vol` = (heat, soot, folds), `box` = (left, bottom, side) of what is shown, in the units of `Gas`."""
    H0, D0, lay = vol
    n, m = H0.shape[0], lay[0][0].shape[1]
    x0, y0, side = box
    deep = max(48, int(px * 0.5))
    ax = (x0 + (np.arange(px, dtype=np.float32) + 0.5) / px * side + 1) * n / 2 - 0.5
    ay = (y0 + (np.arange(px, dtype=np.float32) + 0.5) / px * side) * n / 2 - 0.5
    half = 1.0 if end else min(1.0, side / 2 * 1.05)
    az = ((np.arange(deep, dtype=np.float32) + 0.5) / deep * 2 * half - half + 1) * n / 2 - 0.5
    Q = np.stack(np.meshgrid(ax, ay, az, indexing="ij"))
    if end:  # seen along X
        Q, light = Q[::-1].copy(), (light[2], light[1], light[0])
    look = lambda f, at, o=1, mode="constant": ndimage.map_coordinates(f.astype(np.float32), at, order=o, mode=mode)
    even = lambda f, k: ndimage.gaussian_filter(f.astype(np.float32), k)  # or the weave of the grid shows
    W = look(even(D0, 2.2), Q)  # how far inside one stands
    full, there = W.shape, W > 0.02  # the rest is empty air, most of the box: nothing below is worked out for it
    W, Q = W[there], Q[:, there]
    H, D = look(even(H0, 0.75), Q), look(even(D0, 0.6), Q)
    q, w = np.zeros_like(D), 0.0
    half_at = (Q - 0.5) / 2
    g = noise.shape[0]
    for C, a, k in lay:
        if a < 1e-3:
            continue
        P = [look(C[i], half_at, 1, "nearest") * (g / m * 1.6 * finer) + 37.0 * (k % 7) * (i + 1) for i in range(3)]
        q += a * ndimage.map_coordinates(noise, P, order=1, mode="grid-wrap")
        w += a * a
    q /= max(1e-3, math.sqrt(w))
    # the skin is pushed in and out by the folds, a few cells deep
    d = W + rough * 0.17 * q
    D = _smooth(0.22, 0.22 + edge, d) * np.clip(0.35 + D, 0, 1) * _smooth(0.02, 0.10, W)
    # no wall of the box may show as a straight cut: near it the cloud thins out in rags
    wall = np.minimum(np.minimum(Q[0], n - 1 - Q[0]), np.minimum(np.minimum(Q[1] * 2.5 + 0.04 * n, n - 1 - Q[1]), np.minimum(Q[2], n - 1 - Q[2]))) / n
    D *= _smooth(0.0, 0.10, wall + 0.022 * q - 0.012)
    if lobes < 0:  # one that hangs in the air ends in lobes on every side, above and below too
        X, Z, Y = Q[0] / (n / 2) - 1, Q[2] / (n / 2) - 1, Q[1] / (n / 2) - 1
        a = np.arctan2(Y, X)
        lump = (np.sin(3 * a + 4.0 * Z - lobes) + 0.8 * np.sin(5 * a - 6.0 * Z - 2.1 * lobes) + 0.6 * np.sin(8 * a + 9.0 * Z - 4.0 * lobes)) / 2.4
        D *= _smooth(0.0, 0.14, 0.94 - 0.15 * (1 - lump) + 0.06 * q - np.sqrt(X * X + Y * Y + Z * Z))
    elif lobes:  # and a ball that grew to all four walls would be a box: it ends in lobes round its axis, and tucks in where it stands on the road
        X, Z, Y = Q[0] / (n / 2) - 1, Q[2] / (n / 2) - 1, Q[1] / (n / 2)
        a = np.arctan2(Z, X)
        lump = (np.sin(3 * a + 6.5 * Y + lobes) + 0.8 * np.sin(5 * a - 10.0 * Y + 2.1 * lobes) + 0.6 * np.sin(2 * a + 17.0 * Y + 4.0 * lobes)) / 2.4
        D *= _smooth(0.0, 0.14, 0.93 - 0.15 * (1 - lump) - 0.22 * np.exp(-Y / 0.07) * (0.6 + 0.4 * lump) + 0.05 * q - np.hypot(X, Z))
    H = np.clip(H * (1 + 0.34 * rough * q) - crust * _smooth(0.75, 0.25, d) * 0.5, 0, None)  # deep in the creases it still glows, the heads go dark first
    del Q, half_at
    known, (H, D) = (H, D), np.zeros((2, *full), np.float32)
    H[there], D[there] = known
    ds = 2 * half / deep
    k = thick * D
    s = 4
    e = (heat_light(H[::s, ::s, ::s]) * D[::s, ::s, ::s, None])
    inner = np.stack([ndimage.gaussian_filter(e[..., i], (px / 90,) * 2 + (deep / 90,), mode="constant") + 0.8 * ndimage.gaussian_filter(e[..., i], (px / 34,) * 2 + (deep / 34,), mode="constant") for i in range(3)], -1)
    d = D[::s, ::s, ::s]
    L = np.array(light) / np.linalg.norm(light)
    go = np.stack(np.meshgrid(*[np.arange(c) for c in d.shape], indexing="ij")).astype(np.float32)
    shade = np.zeros_like(d)
    cell = side / d.shape[0]
    for j in range(1, 13):
        long = 0.012 * j ** 1.35
        shade += ndimage.map_coordinates(d, go + np.array([L[0] / cell, L[1] / cell, L[2] / (2 * half / d.shape[2])])[:, None, None, None] * long, order=1, mode="constant") * 0.012 * (j ** 1.35 - (j - 1) ** 1.35)
    lit = 0.80 * np.exp(-shade * thick * 0.55) + 0.30 * np.exp(-0.12 * thick * shade)
    big = lambda a: ndimage.zoom(a, [H.shape[i] / a.shape[i] for i in range(3)] + [1] * (a.ndim - 3), order=1, mode="nearest", grid_mode=True)[:px, :px, :deep]
    skin = 0.62 + 0.38 * np.clip(-np.gradient(D, axis=1) * 5 + 0.5, 0, 1)  # small heads catch the light on top
    body = np.array(ash, np.float32) * ((sky * big(lit) * skin)[..., None] + big(inner).astype(np.float32) * 2.6)
    E = heat_light(H) * glow
    a = 1 - np.exp(-k * ds)
    a, c = a[:, :, ::-1], (E + body)[:, :, ::-1]  # the viewer stands on +Z
    T = np.cumprod(np.concatenate([np.ones_like(a[..., :1]), 1 - a[..., :-1]], -1), -1)
    out = ((T * a)[..., None] * c).sum(2)
    return out.transpose(1, 0, 2)[::-1], 1 - (T[..., -1] * (1 - a[..., -1])).T[::-1]


def petrol(seed, n, when, progress=None) -> list:
    """Burning petrol thrown out of a tank: several bursts that catch one after another, tongues, a ball that rolls over, rises and cools to soot. (heat, soot, folds) at every second of `when`."""
    r = stream(seed, "boil", "petrol")
    g, dt = Boil(n, r), 1 / 60
    y0 = 1.0 if seed == 5 else 0.40  # low over the ground: it reaches it, spreads along it a little, then lets go and rolls up; seed 5 hangs in the air
    # bursts of very different size, each with its own moment
    spots = [(0.0, y0, 0.0, 0.150, 0.0)]
    for i in range(22):
        a, d = i * 2.4 + float(r.uniform(-0.4, 0.4)), 0.29 * math.sqrt((i + 0.6) / 22)
        spots.append((math.cos(a) * d, y0 + float(r.uniform(-0.24, 0.24)), math.sin(a) * d * 0.8, float(r.choice([0.04, 0.05, 0.07, 0.10])), float(r.uniform(0.0, 0.12))))
    small, large = g.noise(0.12), g.noise(0.36)
    blobs = [(g.blob(x, y, z, q) * np.clip(1 + 0.8 * small, 0.1, 2), x, y, z, late) for x, y, z, q, late in spots]
    stir = [[a * g.noise(k) for _ in range(3)] for k, a in ((0.40, 1.0), (0.20, 1.3), (0.11, 1.5), (0.06, 1.3))]
    ways = [np.array([r.normal(), abs(r.normal()) * 0.9 + 0.05, r.normal()]) for _ in range(11)]
    X, Y, Z = g.x, g.y - y0, g.z
    R = np.sqrt(X * X + Y * Y + Z * Z) + 1e-3
    spikes = sum(float(r.uniform(0.4, 1.0)) * np.clip((X * w[0] + Y * w[1] + Z * w[2]) / (R * np.linalg.norm(w)), 0, 1) ** 16 for w in ways)
    out, i = [], 0
    while len(out) < len(when):
        t = g.t
        push, swell = [np.zeros_like(X) for _ in range(3)], np.zeros_like(X)
        for s, x, y, z, late in blobs:
            k = 1 - (t - late) / 0.15 if t >= late else 0
            if k > 0:
                s = np.clip(s, 0, 1)
                g.dye = np.maximum(g.dye, np.clip(1.4 * s, 0, 1)).astype(np.float32)
                g.heat = np.maximum(g.heat, np.clip(1.6 * s, 0, 1.30)).astype(np.float32)
                f = (36 if seed == 5 else 42) * k * s * (0.55 + 0.35 * large + 1.0 * spikes)
                push = [p + f * q for p, q in zip(push, (X / R, Y / R, Z / R))]
                swell += 44 * k * s
        churn = _smooth(0.05, 0.4, g.dye) * (30 + 70 * math.exp(-t / 0.14)) * math.exp(-t / 0.8)
        j = int(t * 11)
        push = [p + churn * sum(np.roll(o[(a + j) % 3], 7 * j, a) for o in stir) for a, p in enumerate(push)]
        g.step(dt, 2.2 if seed == 5 else 4.6, 13.0, push, swell if t < 0.28 else None)
        thin = 1 - _smooth(0.30, 0.98, ndimage.uniform_filter(g.dye, 5))  # what is thick burns on, the skin cools
        g.heat *= np.exp(-dt * (0.30 + 2.6 * thin * _smooth(0.02, 0.30, t) + 1.4 * _smooth(0.22, 0.9, t)))
        g.dye *= math.exp(-0.10 * dt) * (0.5 + 0.5 * g.calm)
        while len(out) < len(when) and g.t >= when[len(out)] - 1e-6:
            out.append((g.heat.astype(np.float16), g.dye.astype(np.float16), g.folds()))
        i += 1
        if progress and i % 20 == 0:
            progress(i, g.t)
    return out


def frames_of(vols, fill=0.93) -> list[tuple]:
    """What to show of every moment: (left, bottom, side), so that the cloud fills its picture and its frame only grows and glides."""
    side, mid = [], []
    n = vols[0][0].shape[0]
    for H, D, _ in vols:
        s = np.maximum(H, D) > 0.10
        x, y = (np.flatnonzero(s.any(a)) for a in ((1, 2), (0, 2)))
        lo, hi = y[0] / n * 2, (y[-1] + 1) / n * 2
        wide = 2 * max(1 - x[0] / n * 2, (x[-1] + 1) / n * 2 - 1)
        side.append(max(wide, hi - lo) / fill)
        mid.append((lo + hi) / 2)
    side = np.maximum.accumulate(side)
    side = np.maximum(ndimage.gaussian_filter1d(side, 1.2, mode="nearest"), side)
    mid = ndimage.gaussian_filter1d(np.array(mid), 1.5, mode="nearest")
    return [(-s / 2, m - s / 2, float(s)) for s, m in zip(np.minimum(side, 2.4), mid)]


def picture(c, a, much=0.85) -> np.ndarray:
    """Colour and alpha for a card that is laid over what stands behind it; bright parts roll off without losing their hue, the brightness of the card gives the range back."""
    c = c / np.maximum(a, 1e-3)[..., None]
    peak = c.max(-1, keepdims=True)
    hot = 1 - np.exp(-np.clip(peak - 0.9, 0, None) * 0.30)  # a card holds no more than 1: what is far above it is told by its hue, yellow and then white
    hue = (c / np.maximum(peak, 1e-5)) ** (1 / (1 + hot * np.array([1.0, 1.35, 0.35])))
    c = np.clip((hue + (1 - hue) * 0.75 * hot**5) * (1 - np.exp(-peak * much)), 0, 1) ** (1 / 2.2)
    px = a.shape[0]
    g = (np.arange(px, dtype=np.float32) + 0.5) / px * 2 - 1
    rim = _smooth(1.0, 0.95, np.maximum(*np.abs(np.meshgrid(g, g))))
    return (np.dstack([c, np.clip(a * rim, 0, 1)]) * 255 + 0.5).astype(np.uint8)


def bake(kind, seed, px=341, count=36, n=132, progress=None) -> tuple[list, list[dict]]:
    """The pictures of `blaze.big` and how large and where each is: `at` = its moment as a share of the life of the fire, `wide` = its side and `high` = its middle, both as shares of the box, the floor is 0."""
    noise = grain(160, seed)
    if kind in ("shot", "puff", "hit"):  # a picture that stays where it is: the barrel or the hole in the middle of its left edge
        at = [round(0.006 + 0.984 * (i / (count - 1)) ** 1.6, 4) for i in range(count)]
        born = 0.10 if kind == "hit" else 0.20  # before that it is a small smooth plug: the card shows the torn cloud from the start and blows it up instead
        vols, box = shot(seed, 116, [born + 1.5 * q for q in at], float(kind == "hit"), progress), (-0.82, 0.25, 1.5) if kind == "hit" else (-0.9, 0.10, 1.8) if kind == "puff" else (-0.82, 0.10, 1.8)
        thick, rough, finer = (13.0, 1.4, 1.7) if kind == "hit" else (8.5, 1.6, 2.0)  # thin gas shows its folds, a dense one is a ball of cotton

        def one(q):
            v, t = q
            old = float(_smooth(0.35, 1.0, t))  # old smoke is wide and soft, it does not fall into crumbs
            c, a = march(v, noise, px, box, rough=rough * (1 - 0.45 * old), finer=finer * (1 - 0.4 * old), thick=thick * math.exp(-1.2 * t), ash=(0.5, 0.5, 0.5), light=(-0.2, 0.95, 0.25), edge=0.3 + 0.2 * t + 0.3 * old, end=kind == "puff")
            fade = 1 - _smooth(0.55, 1.0, t)
            if kind == "hit":  # along the wall it thins out away from the hole, or its edge is a straight line
                y, x = np.mgrid[0:px, 0:px] / px
                fade = fade * (1 - _smooth(0.16, 0.02, x) * _smooth(0.05, 0.24, abs(y - 0.5)))
            return picture(c * 1.5, a * fade, 1.0)
        with ThreadPoolExecutor(3) as pool:
            return list(pool.map(one, zip(vols, at))), [{"at": q, "wide": 1.0, "high": 0.0} for q in at]
    at = [round(0.68 * ((i + 0.35) / count) ** 1.25, 4) for i in range(count)]
    when = [1.85 * q for q in at]
    vols = petrol(seed, n, when, progress)
    boxes = frames_of(vols)
    with ThreadPoolExecutor(3) as pool:
        pics = list(pool.map(lambda q: picture(*march(q[0], noise, px, q[1], rough=1.5, finer=2.3, crust=min(1.5, 0.35 + 2.6 * q[2] + 0.8 * float(_smooth(0.05, 0.2, q[2]))), lobes=-2.3 if seed == 5 else 1.0 + 0.7 * seed)), zip(vols, boxes, when)))
    return pics, [{"at": q, "wide": round(s / 2, 4), "high": round((b + s / 2) / 2, 4)} for q, (_, b, s) in zip(at, boxes)]


def shot(seed, n, when, dirt=0.0, progress=None) -> list:
    """What leaves a barrel (`dirt` 0): a thin fast jet that the air stops, rolls up, lifts and pulls apart. Or what a bullet throws out of a wall (`dirt` 1): a wider jet with a skirt along the wall, that sinks. It begins at x = -0.8, y = 1 and goes toward +X."""
    r = stream(seed, "boil", "hit" if dirt else "shot")
    g, dt = Boil(n, r, 0.20), 1 / 60
    X, Y, Z = g.x + 0.80, g.y - 1.0, g.z
    small, large = g.noise(0.09), g.noise(0.30)
    stir = [[a * g.noise(k) for _ in range(3)] for k, a in ((0.50, 1.0), (0.24, 1.3), (0.12, 1.5), (0.07, 1.2))]
    wind = (0.10, 0.02, 0.05)
    out = []
    far = np.sqrt(Y * Y + Z * Z)
    away = 1 + 0.8 * large
    fingers = [(2 * math.pi * (i * 0.618 + float(r.uniform(-0.1, 0.1))), float(r.uniform(0.05, 0.60 if dirt else 0.42)), float(r.uniform(0.45, 1.0)), float(r.uniform(0.0, 0.5)), float(r.uniform(0.035, 0.07))) for i in range(11)]  # round the axis in even turns, or all of it would lean to one side
    while len(out) < len(when):
        t = g.t
        push = [np.zeros_like(X) for _ in range(3)]
        swell = None
        k = max(0.0, 1 - t / 0.17)
        if k:
            s = np.zeros_like(X)
            for a, w, f, late, thin in fingers:  # it never leaves as one even plug, that would curl up into a smooth egg: many thin jets, one after another, each another way
                f = f * max(0.0, 1 - abs(t / 0.17 - late) / 0.5)
                if f <= 0:
                    continue
                v = np.array([1.0, math.cos(a) * w, math.sin(a) * w])
                v /= np.linalg.norm(v)
                along = X * v[0] + Y * v[1] + Z * v[2]
                off = np.sqrt(np.clip(X * X + Y * Y + Z * Z - along * along, 0, None))
                q = np.exp(-((off / (thin + 0.10 * along.clip(0))) ** 2)) * _smooth(0.0, 0.03, along) * _smooth(0.50, 0.10, along) * f * np.clip(1 + 0.9 * small, 0.1, 2)
                s = np.maximum(s, q)
                push = [p + 170 * (0.46 if dirt else 1.0) * q * c for p, c in zip(push, v)]
            g.dye = np.maximum(g.dye, np.clip(1.5 * s, 0, 1)).astype(np.float32)
            g.heat = np.maximum(g.heat, np.clip(s, 0, 1)).astype(np.float32)
            swell = (60 if dirt else 40) * k * np.clip(s, 0, 1)
            if dirt:  # along the wall
                skirt = 0.7 * np.exp(-((X / 0.05) ** 2) - (((far - 0.08) / 0.07) ** 2)) * np.clip(1 + 0.9 * large, 0, 2)
                g.dye = np.maximum(g.dye, np.clip(0.8 * skirt, 0, 1)).astype(np.float32)
                push[1] += 60 * k * skirt * Y / (far + 1e-3)
                push[2] += 60 * k * skirt * Z / (far + 1e-3)
        if dirt and t < 0.8:  # the hole goes on crumbling: it stays the thickest place
            s = (1 - t / 0.8) * np.exp(-(((X - 0.05) / 0.07) ** 2) - (far / 0.10) ** 2) * np.clip(1 + 1.2 * small, 0, 2)
            g.dye = np.maximum(g.dye, np.clip(1.1 * s, 0, 1)).astype(np.float32)
            push[0] += 26 * s
        m = _smooth(0.02, 0.3, g.dye) * (7 + 95 * math.exp(-t / 0.22)) * away
        j = int(t * 7)
        push = [p + m * sum(np.roll(o[(a + j) % 3], 7 * j, a) for o in stir) for a, p in enumerate(push)]
        air = 2.4 * _smooth(0.05, 0.25, t)  # one wind for all of it, and the air holds it back
        push = [p + air * (w - f) for p, w, f in zip(push, wind, (g.u, g.v, g.w))]
        g.step(dt, -0.30 if dirt else 1.1, 13.0, push, swell)
        g.heat *= math.exp(-0.8 * dt)
        g.dye *= np.exp(-dt * (0.10 + 0.7 * (1 - _smooth(0.05, 0.5, g.dye)))) * (0.6 + 0.4 * g.calm)
        if dirt:
            wall = _smooth(-0.03, 0.02, X)
            g.u = np.where(X < 0.03, np.maximum(g.u, 0), g.u).astype(np.float32)
            g.dye *= wall
        while len(out) < len(when) and g.t >= when[len(out)] - 1e-6:
            out.append((np.zeros((n, n, n), np.float16), g.dye.astype(np.float16), g.folds()))
        if progress:
            progress(0, g.t)
    return out
