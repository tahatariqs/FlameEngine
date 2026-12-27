"""Real smoke in three dimensions, without Blender: what `s.smoke`, `s.fog` and everything else that is volumetric is made of.

A small solver for hot gas in a box (it swells, rises because it is hot, rolls because the flow turns, spreads along a floor) is used twice:

    puffs(...)   pictures of single pieces of cloud, marched through ray by ray and lit from ONE side, sixteen on a sheet. The game turns
                 every piece so that its bright side looks at the light, so the light on the smoke is right wherever the sun or a lamp stands.
    flow(...)    the ways a hundred and more pieces take through the simulated flow, with how hot each one is. The game carries pieces of
                 cloud along those ways, so a simulated explosion costs no simulation there.

Smoke that follows something (a tyre, a hand, a rocket) is not simulated beforehand: `flame.volume` moves its pieces live.
"""
from __future__ import annotations

import json
import math
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import fft, ndimage

from .choreo import pack, unpack
from .rng import stream

VERSION = 2
CELLS = 4  # pieces of cloud along one side of a sheet
#        seconds, cooling, lift, curl, and what it is
FLOWS = {"burst": (3.4, 1.3, 3.4, 5.0, "an explosion: swells, rolls over into a mushroom, drags dust in at its foot"),
         "column": (4.0, 0.5, 5.5, 4.0, "a plume that climbs from one place: a fire, a chimney, a wreck"),
         "ring": (2.6, 1.2, 1.2, 5.0, "dust that runs outward along the floor from a landing and curls up at its rim"),
         "gust": (3.0, 1.0, 1.6, 5.0, "a blast along the floor toward -Z that piles up in billows: exhaust, a dash, a wall giving way"),
         "vortex": (4.0, 0.3, 1.2, 3.0, "smoke wound round a middle: a portal, a charge, a summoning")}

MADE, PIECES = Path(__file__).parent / "data/gas", 150  # runs and sheets that come with Flame (`python scripts/gas.py` makes them), so that nobody waits for them
SHEETS = {"thick": (0.8, 0.2, 1024), "loose": (0.35, 0.75, 1024), "thin": (0.2, 1.0, 1024), "haze": (0.0, 0.0, 512)}


def _smooth(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


class Gas:
    """Velocity (u, v, w), heat and smoke in a box: x and z from -1 to 1, y from 0 (the floor) to 2. Arrays are [x, y, z]."""

    def __init__(self, n: int, rng):
        self.n, self.h, self.rng = n, 2.0 / n, rng
        self.u, self.v, self.w, self.heat, self.dye = (np.zeros((n, n, n), np.float32) for _ in range(5))
        g = (np.arange(n, dtype=np.float32) + 0.5) * self.h
        self.x, self.y, self.z = np.meshgrid(g - 1, g, g - 1, indexing="ij")
        self.index = np.indices((n, n, n), dtype=np.float32)
        k, kr = (2 * np.pi * f(n, self.h).astype(np.float32) for f in (np.fft.fftfreq, np.fft.rfftfreq))
        self.kx, self.kz = k[:, None, None], kr[None, None, :]
        self.ky = (np.pi * np.arange(n + 1, dtype=np.float32) / 2.0)[None, :, None]  # one more: what goes up and down starts at the first wave
        edge = np.maximum(np.maximum(np.abs(self.x), np.abs(self.z)), self.y - 1)
        self.calm = np.clip((1.0 - edge) / 0.14, 0, 1)
        self.pool = ThreadPoolExecutor(4)

    def blob(self, x, y, z, r):
        return np.exp(-((self.x - x) ** 2 + (self.y - y) ** 2 + (self.z - z) ** 2) / (r * r))

    def noise(self, scale: float):
        """A smooth random field, -1 to 1, with lumps of about `scale`."""
        f = ndimage.gaussian_filter(self.rng.standard_normal((self.n,) * 3).astype(np.float32), scale / self.h / 3, mode="wrap")
        return f / (np.abs(f).max() + 1e-9)

    def _carry(self, f, back, forth=None):
        a = ndimage.map_coordinates(f, back, order=1, mode="nearest")
        if forth is None:
            return a
        b = ndimage.map_coordinates(a, forth, order=1, mode="nearest")
        lo, hi = ndimage.minimum_filter(f, 3), ndimage.maximum_filter(f, 3)
        at = tuple(np.clip(np.rint(q), 0, self.n - 1).astype(np.intp) for q in back)
        return np.clip(a + 0.5 * (f - b), lo[at], hi[at])  # keeps thin wisps thin without ringing

    def step(self, dt, lift, curl, push=None, swell=None):
        k = dt / self.h
        U = np.stack([self.u, self.v, self.w])
        mid = self.index - 0.5 * k * U
        M = np.stack(list(self.pool.map(lambda f: ndimage.map_coordinates(f, mid, order=1, mode="nearest"), U)))
        back, forth = self.index - k * M, self.index + k * M
        jobs = [(self.u, None), (self.v, None), (self.w, None), (self.heat, forth), (self.dye, forth)]
        self.u, self.v, self.w, self.heat, self.dye = self.pool.map(lambda j: self._carry(j[0], back, j[1]), jobs)
        self.v += dt * lift * self.heat
        if push is not None:
            self.u, self.v, self.w = self.u + dt * push[0], self.v + dt * push[1], self.w + dt * push[2]
        if curl:  # what the grid smooths away is put back where the flow turns
            d = lambda f, a: np.gradient(f, self.h, axis=a)
            ox, oy, oz = d(self.w, 1) - d(self.v, 2), d(self.u, 2) - d(self.w, 0), d(self.v, 0) - d(self.u, 1)
            m = np.sqrt(ox * ox + oy * oy + oz * oz)
            gx, gy, gz = np.gradient(m, self.h)
            q = curl * self.h * dt / (np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-3)
            self.u += q * (gy * oz - gz * oy)
            self.v += q * (gz * ox - gx * oz)
            self.w += q * (gx * oy - gy * ox)
        self._press(swell)

    def _press(self, swell):
        """Leave only what neither swells nor shrinks, except where something is exploding. Nothing goes through the floor."""
        up = lambda f: fft.rfft2(fft.dct(f, type=2, axis=1, workers=4), axes=(0, 2), workers=4)
        U, W = up(self.u), up(self.w)
        V = fft.rfft2(fft.dst(self.v, type=2, axis=1, workers=4), axes=(0, 2), workers=4)
        n, ky = self.n, self.ky
        div = 1j * self.kx * U + 1j * self.kz * W
        div[:, 1:] += ky[:, 1:n] * V[:, :-1]
        if swell is not None:
            div -= up(swell)
        k2 = self.kx**2 + self.kz**2 + ky[:, :n] ** 2
        k2[0, 0, 0] = 1
        f = -div / k2
        f[0, 0, 0] = 0
        U, W = U - 1j * self.kx * f, W - 1j * self.kz * f
        V[:, :-1] += ky[:, 1:n] * f[:, 1:]
        down = lambda F, inv: inv(fft.irfft2(F, (n, n), axes=(0, 2), workers=4), type=2, axis=1, workers=4).astype(np.float32) * self.calm
        self.u, self.w, self.v = down(U, fft.idct), down(W, fft.idct), down(V, fft.idst)

    def fade(self, dt, cooling, thinning):
        self.heat *= math.exp(-cooling * dt)
        self.dye *= math.exp(-thinning * dt) * (0.5 + 0.5 * self.calm)


def _start(kind: str, t: float, g: Gas, power: float):
    """What is fed into the box at this moment: (smoke, heat, push, swell), and where new pieces are born."""
    if not hasattr(g, "stir"):
        g.stir, g.grain = [g.noise(0.5) for _ in range(3)], [g.noise(0.14), g.noise(0.3)]
    rough = np.clip(1 + 0.9 * g.grain[0], 0, 2)
    if kind in ("burst", "puff"):
        y, r = (0.16, 0.19) if kind == "burst" else (1.0, 0.20)
        k = max(0.0, 1 - t / 0.16)
        if not k:
            return None
        s = g.blob(0, y, 0, r) * rough
        if kind == "burst":  # dust of the floor, thrown outward and dragged in again
            s = np.maximum(s, 0.8 * rough * np.exp(-((g.y / 0.09) ** 2) - (np.hypot(g.x, g.z) / 0.36) ** 2))
        out = np.sqrt(g.x**2 + (g.y - y) ** 2 + g.z**2) + 1e-3
        f = 70 * power * k * np.clip(s, 0, 1) * (1 + 0.9 * g.grain[1])
        return np.clip(1.5 * s, 0, 1), 1.2 * np.clip(s, 0, 1.2) if kind == "burst" else 0.15 * s, (f * g.x / out, f * (g.y - y) / out, f * g.z / out), 34 * power * k * np.clip(s, 0, 1)
    if kind == "column":
        s = g.blob(0.03 * math.sin(7 * t), 0.08, 0.03 * math.cos(5 * t), 0.13) * rough
        return np.clip(1.4 * s, 0, 1), 0.9 * power * np.clip(s, 0, 1), (4 * g.stir[0] * s, 3 * s, 4 * g.stir[2] * s), None
    r = np.sqrt(g.x**2 + g.z**2) + 1e-3
    if kind == "ring":
        k = max(0.0, 1 - t / 0.22)
        if not k:
            return None
        s = np.exp(-(((r - 0.14) / 0.09) ** 2) - (g.y / 0.10) ** 2) * rough
        f = 95 * power * k * np.clip(s, 0, 1) * (1 + 0.7 * g.grain[1])
        return np.clip(1.4 * s, 0, 1), 0.3 * s, (f * g.x / r, 0.10 * f, f * g.z / r), None
    if kind == "gust":
        k = 1.0 if t < 0.9 else max(0.0, 1 - (t - 0.9) / 0.4)
        if not k:
            return None
        s = np.exp(-((g.x / 0.13) ** 2) - ((g.y - 0.09) / 0.10) ** 2 - ((g.z - 0.72) / 0.10) ** 2) * rough
        return np.clip(1.4 * s * k, 0, 1), 0.35 * s, (14 * g.stir[0] * s, 5 * s, -46 * power * k * np.clip(s, 0, 1)), None
    s = np.exp(-(((r - 0.52) / 0.10) ** 2) - ((g.y - 0.25 - 0.1 * g.stir[1]) / 0.16) ** 2) * np.clip(rough * (0.6 + 0.6 * np.sin(3 * np.arctan2(g.z, g.x) - 5 * t)), 0, 2)
    want = 1.5 * power * np.exp(-(((r - 0.4) / 0.34) ** 2) - (g.y / 0.7) ** 2)
    return np.clip(0.8 * s, 0, 1), 0.3 * s, (5 * (-want * g.z / r - g.u) - 1.6 * want * g.x / r, 0.8 * np.exp(-((r / 0.25) ** 2)), 5 * (want * g.x / r - g.w) - 1.6 * want * g.z / r), None


def _feed(g: Gas, kind: str, t: float, dt: float, cooling: float, lift: float, curl: float, power: float):
    q = _start(kind, t, g, power)
    push, swell = None, None
    if q:
        s, heat, push, swell = q
        g.dye, g.heat = np.maximum(g.dye, s).astype(np.float32), np.maximum(g.heat, heat).astype(np.float32)
    g.step(dt, lift, curl, push, swell)
    g.fade(dt, cooling, 0.12)
    return q[0] if q else None


def flow(kind: str, seed: int, count: int = 120, moments: int = 28, seconds: float = 0.0, power: float = 1.0, n: int = 64, progress=None) -> dict:
    """The ways `count` pieces of cloud take: {"count", "moments", "seconds", "way", "born", "low", "span"} in the box of `Gas`, packed as text.
    Four numbers for every piece at every moment: its place and how hot it is."""
    natural, cooling, lift, curl, _ = FLOWS[kind]
    T, r = seconds or natural, stream(seed, "gas-flow", kind)
    g, dt = Gas(n, r), 1 / 60
    steps = round(T / dt)
    last = {"burst": 0.10, "ring": 0.16, "gust": 1.1, "column": T * 0.86, "vortex": T * 0.72}[kind]
    born = np.sort(r.random(count)) * last
    P, alive = np.zeros((count, 3)), np.zeros(count, bool)
    way, when = np.zeros((moments, count, 4)), np.linspace(0, T, moments)
    j = 0
    at = lambda f, Q: ndimage.map_coordinates(f, ((Q + (1, 0, 1)) / g.h - 0.5).T, order=1, mode="nearest")
    for i in range(steps + 1):
        t = i * dt
        s = _feed(g, kind, t, dt, cooling, lift, curl, power)
        new = np.flatnonzero(~alive & (born <= t + dt))
        if len(new):
            if s is not None:
                w = np.clip(s - 0.35, 0, None).reshape(-1).astype(float)
                pick = r.choice(w.size, len(new), p=w / w.sum())
                ix = np.stack(np.unravel_index(pick, s.shape), 1)
                P[new] = (ix + r.random((len(new), 3))) * g.h - (1, 0, 1)
            first = new
            alive[new] = True
            way[: j + 1, first, :3] = P[first]  # it waits where it will be born
        k1 = np.stack([at(f, P) for f in (g.u, g.v, g.w)], 1)
        k2 = np.stack([at(f, P + 0.5 * dt * k1) for f in (g.u, g.v, g.w)], 1)
        P = np.where(alive[:, None], P + dt * k2, P)
        P[:, 1] = np.maximum(P[:, 1], 0.02)
        while j < moments and t + dt >= when[j]:
            way[j, :, :3], way[j, :, 3] = P, np.where(alive, np.clip(at(g.heat, P), 0, 1), 1)
            j += 1
        if progress and i % 10 == 0:
            progress(i, steps)
    way[j:] = way[max(0, j - 1)]
    mid = np.median(way[-1, :, [0, 2]], 1) if kind == "gust" else np.zeros(2)  # sized by what one sees of it: nine tenths of the pieces lie within 1 of the middle at its widest
    wide = np.percentile(np.hypot(way[..., 0] - mid[0], way[..., 2] - mid[1]), 90, axis=1).max()
    way[..., :3] *= (0.86 if kind != "column" else 0.6) / max(wide, 1e-3)
    low, high = way[..., :3].reshape(-1, 3).min(0), way[..., :3].reshape(-1, 3).max(0)
    span = np.maximum(high - low, 1e-3)
    out = way.copy()
    out[..., :3] = (way[..., :3] - low) / span
    return {"kind": kind, "count": count, "moments": moments, "seconds": round(T, 4), "way": pack(out), "born": [round(float(x), 4) for x in born], "low": [round(float(x), 5) for x in low], "span": [round(float(x), 5) for x in span]}


def _volumes(seed: int, n: int, torn: float) -> list[np.ndarray]:
    """Pieces of cloud of different ages from one run in the air."""
    r = stream(seed, "gas-puffs")
    g, out, dt = Gas(n, r), [], 1 / 60
    marks = [0.38, 0.62, 0.9, 1.25] if torn < 0.5 else [0.55, 0.9, 1.3, 1.8]
    for i in range(round(marks[-1] / dt) + 1):
        _feed(g, "puff", i * dt, dt, 0.8, 1.5, 6.0 + 1.5 * torn, 1.0 + 0.4 * torn)
        if len(out) < len(marks) and (i + 1) * dt >= marks[len(out)]:
            d = g.dye
            keep = [slice(*(lambda q: (max(0, q[0] - 1), min(n, q[-1] + 2)))(np.flatnonzero(d.max(tuple(a for a in range(3) if a != ax)) > 0.06))) for ax in range(3)]
            out.append(d[tuple(keep)].copy())
    return out


def haze(seed: int, size: int = 1024) -> Image.Image:
    """The same sheet for light that stands in the air: pieces without any outline, only a little uneven, so that many of them melt into one beam."""
    cell, r = size // CELLS, stream(seed, "gas-haze")
    g = (np.arange(cell, dtype=np.float32) + 0.5) / cell * 2 - 1
    far = np.hypot(*np.meshgrid(g, g))
    out = np.full((size, size, 4), 255, np.uint8)
    for i in range(CELLS * CELLS):
        n = sum(a * (lambda f: f / np.abs(f).max())(ndimage.gaussian_filter(r.standard_normal((cell, cell)), cell * k, mode="wrap")) for a, k in ((0.5, 0.11), (0.3, 0.05), (0.15, 0.02)))
        a = np.exp(-3.4 * far**2) * _smooth(1.0, 0.7, far) * np.clip(0.62 + 0.75 * n, 0.05, 1.3)
        y, x = i // CELLS * cell, i % CELLS * cell
        out[y:y + cell, x:x + cell, 3] = np.clip(a * 255 + 0.5, 0, 255)
    return Image.fromarray(out, "RGBA")


def puffs(seed: int, size: int = 1024, thick: float = 0.6, torn: float = 0.3, n: int = 72) -> Image.Image:
    """A sheet of CELLS x CELLS pieces of cloud, each lit from its right. `thick`: from thin fog to heavy billows; `torn`: how ragged and stringy."""
    cell = size // CELLS
    big = max(cell, 128)
    r = stream(seed, "gas-sheet")
    vols = _volumes(seed, n, torn)
    def grain(scales):
        out = np.zeros((big, big, 64), np.float32)
        for part, amount in scales:
            f = ndimage.gaussian_filter(r.standard_normal(out.shape).astype(np.float32), (big * part, big * part, 64 * part), mode="wrap", truncate=2.5)
            out += amount * f / (np.abs(f).max() + 1e-9)
        return out * 1.4
    fine = [grain(((0.045, 0.5), (0.018, 0.36), (0.007, 0.24))) for _ in range(2)]
    g = (np.arange(big, dtype=np.float32) + 0.5) / big * 2 - 1
    X, Y = np.meshgrid(g, -g, indexing="ij")
    sheet = np.zeros((size, size, 4), np.uint8)

    def one(i):
        q = np.random.default_rng([seed, i])
        d = vols[i % len(vols)]
        d = np.transpose(d, q.permutation(3))
        for a in range(3):
            d = np.flip(d, a) if q.random() < 0.5 else d
        d = ndimage.gaussian_filter(d, 0.6)
        d = ndimage.zoom(d, (big / d.shape[0], big / d.shape[1], 64 / d.shape[2]), order=1)[:big, :big, :64]
        z = np.linspace(-1, 1, d.shape[2], dtype=np.float32)
        noise = np.roll(fine[i % 2], tuple(int(x) for x in q.integers(0, big, 2)), (0, 1))
        far = np.sqrt((X[..., None] * 0.98) ** 2 + (Y[..., None] * 0.98) ** 2 + z**2)
        d = d * _smooth(1.0, 0.55, far + 0.16 * noise)
        d = _smooth(0.10 + 0.10 * torn, 0.62, d + (0.10 + 0.22 * torn) * noise * _smooth(0.02, 0.2, d))
        ds = 2 / 64 * (3 + 11 * thick)
        inward = np.cumsum(d[::-1], 0)[::-1] * (2 / big) * (2 + 6 * thick)  # how much smoke the light from the right went through
        lamp = 0.72 * np.exp(-inward) + 0.28 * np.exp(-0.25 * inward)  # the second part is light that was scattered many times
        soft = ndimage.gaussian_filter(d, (big / 26, big / 26, 2.5))
        shell = np.exp(-(0.8 + 1.4 * thick) * soft)
        a = 1 - np.exp(-d * ds)
        T = np.cumprod(np.concatenate([np.ones_like(a[..., :1]), 1 - a[..., :-1]], -1), -1)
        glow = (T * a * (0.30 * shell + 0.86 * lamp)).sum(-1)
        A = (T * a).sum(-1)
        v = np.clip(glow / np.maximum(A, 1e-4), 0, 1)
        rim = _smooth(1.0, 0.80, np.maximum(np.abs(X), np.abs(Y)))
        A = A * rim * (0.55 + 0.45 * thick)
        v, A = (np.asarray(Image.fromarray(np.ascontiguousarray(f.T.astype(np.float32))).resize((cell, cell), Image.BOX if big > cell else Image.BICUBIC)) for f in (v, A))
        v = 0.20 + 0.80 * _smooth(0.10, 0.92, v)
        c = np.repeat((v[..., None] * 255 + 0.5).astype(np.uint8), 3, -1)
        return np.dstack([c, (np.clip(A, 0, 1) * 255 + 0.5).astype(np.uint8)])
    with ThreadPoolExecutor(4) as pool:
        for i, im in enumerate(pool.map(one, range(CELLS * CELLS))):
            y, x = i // CELLS * cell, i % CELLS * cell
            sheet[y:y + cell, x:x + cell] = im
    return Image.fromarray(sheet, "RGBA")



def herd(q: dict) -> dict:
    """No piece of a cloud flies alone: one that strays far from all others would hang in the air as a ball. It goes along with another piece instead."""
    way = unpack(q["way"], 4).reshape(q["moments"], q["count"], 4).copy()
    low, span, n = np.array(q["low"]), np.array(q["span"]), q["count"]
    if n < 12:
        return q
    P, gap = way[..., :3] * span + low, np.zeros(n)
    for m in range(q["moments"] // 3, q["moments"], 3):
        gap = np.maximum(gap, np.sort(np.linalg.norm(P[m][:, None] - P[m][None], axis=2), 1)[:, min(4, n - 1)])
    lone = gap > max(0.10, 1.7 * float(np.median(gap)))
    if q["kind"] == "burst":  # nor do arms of it creep out over the ground, where they would stand before the lens
        lone |= ((np.hypot(P[..., 0], P[..., 2]) > 0.50) & (P[..., 1] < 0.55))[q["moments"] // 4:].any(0)
    if lone.all():
        return q
    r, stay, born = np.random.default_rng(n), np.flatnonzero(~lone), list(q["born"])
    for i in np.flatnonzero(lone):
        j = int(r.choice(stay))
        way[:, i, :3] = np.clip((P[:, j] + r.normal(0, 0.05, 3) - low) / span, 0, 1)
        way[:, i, 3], born[i] = way[:, j, 3], born[j]
    if q["kind"] == "burst":  # it stands over the place it came from
        P = way[..., :3] * span + low
        off = np.median(P[..., [0, 2]], 1)
        P[..., 0] -= off[:, :1]
        P[..., 2] -= off[:, 1:]
        low, high = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
        span = np.maximum(high - low, 1e-3)
        way[..., :3] = (P - low) / span
    return {**q, "way": pack(way), "born": born, "low": [round(float(x), 5) for x in low], "span": [round(float(x), 5) for x in span]}


def finished_flow(kind: str, variant: int, count: int, seconds: float = 0.0, power: float = 1.0) -> dict | None:
    """A run that came with Flame, thinned out evenly to `count` pieces, or None when this one has to be simulated."""
    f = MADE / f"{kind}-{variant}.json"
    if seconds or power != 1.0 or count > PIECES or not f.exists():
        return None
    q = json.loads(f.read_text("utf-8"))
    if q["version"] != VERSION:
        return None
    del q["version"]
    keep = np.unique(np.linspace(0, q["count"] - 1, count).round().astype(int))
    way = unpack(q["way"], 4).reshape(q["moments"], q["count"], 4)[:, keep]
    return {**q, "count": len(keep), "way": pack(way), "born": [q["born"][i] for i in keep]}


def finished_sheet(seed: int, size: int, thick: float, torn: float, soft: float, to: Path) -> bool:
    """Puts a sheet that came with Flame at `to`; False when it has to be made."""
    for name, (k, t, most) in SHEETS.items():
        f = MADE / f"{name}.png"
        if seed == 3 and f.exists() and (soft and name == "haze" or not soft and (k, t) == (thick, torn) and name != "haze"):
            with Image.open(f) as im:
                if im.info.get("gas") != str(VERSION) or size > most:
                    return False
                if size == most:
                    shutil.copyfile(f, to)
                else:
                    im.convert("RGBA").reduce(most // size).save(to)
            return True
    return False
