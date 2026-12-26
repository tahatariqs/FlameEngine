"""Real fluid for flipbooks, without Blender: a small solver that lets fire, smoke, ink and magic move the way they really do.

Noise that is slid over a picture always gives itself away. Here heat rises because it is hot, billows roll because the flow turns, and
wisps are thin because something stretched them. The flow is worked out in two dimensions on a square that repeats at its borders, once,
and kept as a flipbook: in the game it is an ordinary picture that costs nothing extra.

    s.fluid("burst")   a detonation that swells, rolls over and cools into smoke
    s.fluid("flame")   a fire that keeps burning (repeats without a seam)
    s.fluid("smoke")   a puff that opens and thins out
    s.fluid("ink")     ink or blood shot into water: threads, mushrooms, curls
    s.fluid("swirl")   a whirl of glowing threads for portals, orbs and charges (repeats)
    s.fluid("jet")     a blast to the right: breath, muzzle, dash, thruster
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image
from scipy import fft, ndimage

from .rng import stream

FLUID_VERSION = 1
#            seconds of flow, cooling, thinning, lift, curl, repeats
KINDS = {"burst": (1.0, 1.6, 0.35, 3.0, 4.0, False), "flame": (0.8, 2.9, 1.6, 6.5, 4.0, True), "smoke": (1.6, 1.2, 0.45, 1.3, 3.0, False),
         "ink": (1.7, 0.25, 0.35, -0.15, 3.0, False), "swirl": (1.0, 0.85, 0.9, 0.0, 2.0, True), "jet": (0.8, 1.9, 0.9, 0.8, 5.0, False)}


class Flow:
    """Velocity, heat and dye on an n x n square of width 2. Rows run downward, `v` too, so up is negative."""

    def __init__(self, n: int, seed: int, kind: str):
        self.n, self.h, self.rng = n, 2.0 / n, stream(seed, "fluid", kind)
        self.u, self.v, self.heat, self.dye = (np.zeros((n, n), np.float32) for _ in range(4))
        g = (np.arange(n, dtype=np.float32) + 0.5) * self.h - 1
        self.x, self.y = np.meshgrid(g, -g)  # y points up here, for the people who write sources
        self.rows, self.cols = np.meshgrid(np.arange(n, dtype=np.float32), np.arange(n, dtype=np.float32), indexing="ij")
        k = 2 * np.pi * np.fft.fftfreq(n, self.h).astype(np.float32)
        kx = 2 * np.pi * np.fft.rfftfreq(n, self.h).astype(np.float32)
        self.kx, self.ky = kx[None, :], k[:, None]
        self.k2 = self.kx**2 + self.ky**2
        self.k2[0, 0] = 1.0
        q = np.hypot(self.x, self.y) if kind not in ("flame", "jet") else np.maximum(np.abs(self.x), np.abs(self.y))
        self.calm = np.clip((1.0 - q) / 0.16, 0, 1).astype(np.float32)  # nothing crosses the border

    def blob(self, x, y, r):
        return np.exp(-((self.x - x) ** 2 + (self.y - y) ** 2) / (r * r)).astype(np.float32)

    def noise(self, scale: float, sharp=1.0):
        """Smooth random field, about -1..1, with lumps of roughly `scale` studs of the square."""
        w = fft.rfft2(self.rng.standard_normal((self.n, self.n)).astype(np.float32)) * np.exp(-self.k2 * (scale / 3.2) ** 2 / sharp)
        f = fft.irfft2(w, (self.n, self.n))
        return (f / (np.abs(f).max() + 1e-9)).astype(np.float32)

    def _back(self, dt):
        """Where each place was a moment ago (second order)."""
        k = dt / self.h
        r, c = self.rows - 0.5 * k * self.v, self.cols - 0.5 * k * self.u
        v, u = (ndimage.map_coordinates(f, (r, c), order=1, mode="grid-wrap") for f in (self.v, self.u))
        return self.rows - k * v, self.cols - k * u, self.rows + k * v, self.cols + k * u

    @staticmethod
    def _carry(f, back, sharp):
        a = ndimage.map_coordinates(f, back[:2], order=1, mode="grid-wrap")
        if not sharp:
            return a
        b = ndimage.map_coordinates(a, back[2:], order=1, mode="grid-wrap")
        lo, hi = ndimage.minimum_filter(f, 3, mode="wrap"), ndimage.maximum_filter(f, 3, mode="wrap")
        at = (np.round(back[0]).astype(int) % len(f), np.round(back[1]).astype(int) % len(f))
        return np.clip(a + 0.5 * (f - b), lo[at], hi[at])  # keeps thin threads thin without ringing

    def step(self, dt, lift=0.0, curl=0.0, swell=None, push=None):
        back = self._back(dt)
        self.u, self.v = self._carry(self.u, back, True), self._carry(self.v, back, True)
        self.heat, self.dye = self._carry(self.heat, back, True), self._carry(self.dye, back, True)
        self.v -= dt * lift * self.heat
        if push is not None:
            self.u += dt * push[0]
            self.v -= dt * push[1]
        U, V = fft.rfft2(self.u), fft.rfft2(self.v)
        if curl:  # what the grid smooths away is put back where the flow turns
            w = fft.irfft2(1j * self.kx * V - 1j * self.ky * U, self.u.shape)
            gy, gx = np.gradient(np.abs(w), self.h)
            m = np.hypot(gx, gy) + 1e-4
            f = curl * self.h * w
            U += dt * fft.rfft2(gy / m * f)
            V -= dt * fft.rfft2(gx / m * f)
        d = (self.kx * U + self.ky * V) / self.k2  # leave only what neither swells nor shrinks ...
        U, V = U - self.kx * d, V - self.ky * d
        if swell is not None:  # ... except where something is exploding
            s = -1j * fft.rfft2(swell - swell.mean()) / self.k2
            U, V = U + self.kx * s, V + self.ky * s
        self.u, self.v = fft.irfft2(U, self.u.shape).astype(np.float32) * self.calm, fft.irfft2(V, self.v.shape).astype(np.float32) * self.calm

    def fade(self, dt, cooling, thinning):
        self.heat = np.maximum(self.heat * math.exp(-cooling * dt) - 0.10 * cooling * dt * (self.heat > 0), 0) * (0.2 + 0.8 * self.calm)
        self.dye *= math.exp(-thinning * dt) * (0.4 + 0.6 * self.calm)


def simulate(kind: str, count: int, seed: int, n: int = 192, wild: float = 1.0, power: float = 1.0) -> list[tuple[np.ndarray, np.ndarray]]:
    """`count` moments of a flow as (heat, dye), each n x n."""
    seconds, cooling, thinning, lift, curl, repeats = KINDS[kind]
    f, r = Flow(n, seed, kind), None
    r = f.rng
    dt = 1 / 110
    curl *= wild
    stir = [f.noise(0.45), f.noise(0.45)]
    fine, grain = [f.noise(0.13), f.noise(0.13)], [f.noise(0.12), f.noise(0.08), f.noise(0.05)]
    f.angle = np.arctan2(f.y, f.x)
    jets = np.clip(0.55 + 0.75 * sum(math.cos(p) * np.cos(m * f.angle + p) for m, p in ((2, r.uniform(0, 6)), (3, r.uniform(0, 6)), (5, r.uniform(0, 6)), (7, r.uniform(0, 6)), (12, r.uniform(0, 6)))), 0, 1.9)
    lumps = [(math.cos(a) * d, math.sin(a) * d, r.uniform(0.07, 0.20)) for a, d in ((2 * math.pi * (i + r.uniform(-.3, .3)) / 9, r.uniform(0.04, 0.32)) for i in range(9))]
    if kind == "ink":
        shots = [(math.cos(a), math.sin(a), r.uniform(0.7, 1.25)) for a in (2 * math.pi * (i + r.uniform(-.3, .3)) / 5 + 0.7 for i in range(5))]
    warm = 1.1 if kind == "flame" else 1.4 if kind == "swirl" else 0.0
    total = warm + seconds * (2 if repeats else 1)
    times = [warm + seconds * (i / count if repeats else (0.03 + 0.97 * i / max(1, count - 1))) for i in range(count)]
    times += [t + seconds for t in times] if repeats else []
    out, t = [], 0.0
    while len(out) < len(times):
        swell, push = None, None
        rough = 1 + 0.5 * f.noise(0.10) if kind != "swirl" else 1.0
        if kind in ("burst", "smoke"):
            fire = kind == "burst"
            k = max(0.0, 1 - t / (0.20 if fire else 0.24))
            if k:  # many jets of different strength: each one rolls up into a billow of its own
                src = sum(f.blob(x, y - 0.06, q) for x, y, q in lumps)
                body = np.clip(src * (0.55 + 0.75 * grain[0]), 0, 1.3)
                swell = (46 if fire else 34) * power * k * np.clip(src, 0, 1) * (0.6 + 0.8 * grain[1])
                f.heat = np.maximum(f.heat, (1.25 if fire else 0.6) * k**0.5 * np.clip(body + 0.35 * grain[2], 0, 1.1))
                f.dye = np.maximum(f.dye, np.clip(1.2 * body + 0.2 * grain[1], 0, 1.15) * _smooth(0.05, 0.3, src))
                force = (34 if fire else 15) * power * k * np.clip(src, 0, 1) * _smooth(0.0, 0.2, np.hypot(f.x, f.y))
                push = (force * jets * np.cos(f.angle), force * jets * np.sin(f.angle))
            q = (6.0 if fire else 4.5) * wild * math.exp(-4 * t) + 0.8 * wild
            push = tuple((0 if push is None else push[i]) + q * (stir[i] + 0.8 * fine[i]) * _smooth(0.02, 0.3, f.dye) for i in (0, 1))
        elif kind == "flame":
            wob = 0.10 * math.sin(9 * t) + 0.06 * math.sin(23 * t + 1)
            src = sum(f.blob(x + wob * q, -0.74 + 0.03 * math.sin(17 * t + 3 * x), 0.12) * (0.75 + 0.45 * math.sin(t * w + p)) for x, q, w, p in ((-0.26, 1, 13, 0), (-0.09, .6, 19, 2), (0.10, .8, 15, 4), (0.27, 1.1, 21, 1))) * rough
            f.heat, f.dye = np.maximum(f.heat, np.clip(1.25 * src, 0, 1.2)), np.maximum(f.dye, np.clip(1.3 * src, 0, 1.1))
            swell = 5 * power * np.clip(src, 0, 1)
            push = (-2.2 * f.x * np.clip(f.y + 0.7, 0, 1) * np.exp(-((f.y - 0.1) / 0.8) ** 2), 1.2 * power * np.exp(-(f.x / 0.4) ** 2))
        elif kind == "ink":
            k = max(0.0, 1 - t / 0.30)
            if k:
                px = sum(f.blob(cx * 0.16, cy * 0.16, 0.085) * cx * m for cx, cy, m in shots)
                py = sum(f.blob(cx * 0.16, cy * 0.16, 0.085) * cy * m for cx, cy, m in shots)
                push = (46 * power * k * px, 46 * power * k * py)
                src = f.blob(0, 0, 0.17) + sum(0.8 * f.blob(cx * 0.16, cy * 0.16, 0.07) for cx, cy, _ in shots)
                f.dye, f.heat = np.maximum(f.dye, np.clip(1.3 * src * rough, 0, 1.15)), np.maximum(f.heat, np.clip(src * k, 0, 1))
            else:
                push = (stir[0] * 0.8 * wild, stir[1] * 0.8 * wild)
        elif kind == "swirl":
            d = np.hypot(f.x, f.y) + 1e-4
            want = 2.6 * power * np.exp(-((d - 0.42) / 0.30) ** 2)
            tx, ty = -f.y / d, f.x / d
            push = (6 * (want * tx - f.u) - 3.4 * f.x * want + (stir[0] + fine[0]) * 3 * wild, 6 * (want * ty + f.v) - 3.4 * f.y * want + (stir[1] + fine[1]) * 3 * wild)
            swell = -42 * power * f.blob(0, 0, 0.16)  # it all drains away in the middle, so the threads wind inward
            arms = sum(f.blob(0.72 * math.cos(q), 0.72 * math.sin(q), 0.028 + 0.012 * (i % 3)) * (0.7 + 0.3 * math.sin(9 * t + i)) for i in range(9) for q in [2 * math.pi * i / 9 + 0.25 * math.sin(3 * i) + 1.1 * t])
            f.heat, f.dye = np.maximum(f.heat, np.clip(arms * 1.25, 0, 1.2)), np.maximum(f.dye, np.clip(arms, 0, 1))
        elif kind == "jet":
            k = 1.0 if t < 0.34 else max(0.0, 1 - (t - 0.34) / 0.12)
            if k:
                src = f.blob(-0.70, 0.02 * math.sin(40 * t), 0.115) * rough
                push = (150 * power * k * src, 16 * k * src * math.sin(31 * t))
                f.heat, f.dye = np.maximum(f.heat, np.clip(1.4 * src * k, 0, 1.2)), np.maximum(f.dye, np.clip(1.5 * src, 0, 1.15))
        f.step(dt, lift * (power if kind == "flame" else 1), curl, swell, push)
        late = 1 + (2.2 * max(0.0, (t - warm) / seconds - 0.55) if not repeats else 0)
        f.fade(dt, cooling, thinning * late)
        t += dt
        while len(out) < len(times) and t >= times[len(out)] - 1e-9:
            out.append((f.heat.copy(), f.dye.copy()))
        if t > total + 1:
            break
    if repeats:  # the second round flows into the first, so that the end is the beginning
        mixed = []
        for i in range(count):
            k = i / count
            k = k * k * (3 - 2 * k)
            mixed.append(tuple(np.sqrt(k * a * a + (1 - k) * b * b) for a, b in zip(out[i], out[i + count])))
        out = mixed
    return out


def _smooth(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def colour(heat, dye, ramp, size: int, look: str = "fire", steps: int = 0, light=(-0.45, 0.8)) -> Image.Image:
    """One finished picture. `look`: "fire" (hot inside, smoke outside), "flame" (only what burns), "smoke" (lit from one side), "glow" (only light, for additive layers)
    "ink" (flat, with a wet rim) or "liquid" (thick and glossy, folded like blood or slime). `steps` cuts the tones into that many flat areas, as a painter would."""
    big = size * 2
    up = lambda f: np.clip(ndimage.zoom(f, big / len(f), order=3, mode="nearest", grid_mode=True), 0, None)
    h, d = up(heat), up(dye)
    body = _smooth(0.05, 0.42, d)
    gy, gx = np.gradient(ndimage.gaussian_filter(d, big / 170))
    s = big / 60
    shade = 0.5 + 0.5 * np.tanh(s * (-gx * light[0] + gy * light[1]) * 1.9)  # the slope of the cloud stands in for its shape
    if look == "fire":
        v = 0.05 + 0.20 * body * shade + 0.95 * _smooth(0.03, 1.05, h * (0.62 + 0.62 * shade)) ** 0.85
        a = np.clip(np.maximum(body, _smooth(0.08, 0.26, h)), 0, 1)
    elif look == "smoke":
        v = 0.10 + 0.62 * shade * (0.55 + 0.45 * body) + 0.5 * _smooth(0.25, 0.9, h)
        a = body * np.clip(0.35 + 0.8 * d, 0, 1)
    elif look == "ink":
        rim = np.clip(1 - np.abs(d - 0.26) / 0.13, 0, 1)
        v = 0.16 + 0.42 * _smooth(0.2, 1.0, d) + 0.30 * rim * shade + 0.30 * _smooth(0.55, 0.9, shade) * body
        a = _smooth(0.10, 0.24, d)
    elif look == "liquid":  # thick and wet: folds with dark creases, and a hard gloss where they face the light
        r = 0.55 * d + h
        fine, wide = ndimage.gaussian_filter(r, big / 190), ndimage.gaussian_filter(r, big / 34)
        gy, gx = np.gradient(fine)
        slope = 0.5 + 0.5 * np.tanh(s * (-gx * light[0] + gy * light[1]) * 1.5)
        fold = np.tanh((fine - wide) * 5.5)
        v = 0.10 + 0.46 * slope * (0.6 + 0.4 * body) + 0.20 * fold + 0.55 * _smooth(0.80, 0.97, slope) * _smooth(-0.2, 0.5, fold)
        a = _smooth(0.12, 0.24, d)
    elif look == "flame":
        v = 0.10 + 0.95 * _smooth(0.05, 1.0, h * (0.75 + 0.4 * shade)) ** 0.8
        a = _smooth(0.10, 0.34, h)
    else:
        v = np.clip(1.15 * _smooth(0.02, 0.95, np.maximum(h, 0.55 * d)), 0, 1)
        a = _smooth(0.0, 0.5, v)
    if steps:
        q = v * steps
        i = np.floor(q)
        v = (i + _smooth(0.40, 0.60, q - i)) / steps
    a = a * _smooth(0.0, 0.10, 1 - np.maximum(np.abs(np.linspace(-1, 1, big))[None], np.abs(np.linspace(-1, 1, big))[:, None]))
    C = np.array([[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] for c in ramp])
    x = np.clip(v, 0, 1) * (len(C) - 1)
    rgb = np.stack([np.interp(x, np.arange(len(C)), C[:, j]) for j in range(3)], -1)
    pre = np.concatenate([rgb * a[..., None], a[..., None]], -1).reshape(size, 2, size, 2, 4).mean((1, 3))
    al = pre[..., 3:]
    return Image.fromarray((np.concatenate([np.clip(pre[..., :3] / np.maximum(al, 1e-5), 0, 1), al.clip(0, 1)], -1) * 255 + 0.5).astype(np.uint8), "RGBA")


def frames(kind: str, ramp, seed: int, count: int, size: int = 256, look: str | None = None, steps: int = 0, wild: float = 1.0, power: float = 1.0, grid: int = 192) -> list[Image.Image]:
    look = look or {"smoke": "smoke", "ink": "ink", "swirl": "glow", "flame": "flame"}.get(kind, "fire")
    return [colour(h, d, ramp, size, look, steps) for h, d in simulate(kind, count, seed, grid, wild, power)]
