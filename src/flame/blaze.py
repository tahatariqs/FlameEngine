"""Real fire, without Blender and without a photo: burning gas simulated in three dimensions with `gas3d.Gas`, then marched through ray by ray. It glows as hot soot glows (white, yellow, orange, deep red, out),
its own smoke swallows it from outside and is lit by it from inside. Everything realistic in Flame that burns or bangs is made of these sheets: `s.blast`, `s.burning`, `s.gunfire`.

    sheet(kind, seed, size)      one picture with 4 x 4 or 8 x 8 cells: an event over time, a loop, or sixteen different ones
"""
from __future__ import annotations

import math
import shutil
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import fft, ndimage

from .gas3d import Gas, _smooth
from .rng import stream

VERSION = 1
MADE = Path(__file__).parent / "data/fire"  # sheets that come with Flame (`python scripts/fire.py` makes them)
# cells along one side, does it repeat, does every cell show another one, and what it is
KINDS = {
    "fireball": (4, False, False, "burning fuel: swells, boils, goes from white over orange to black smoke"),
    "blast": (4, False, False, "high explosive: a flash that is grey and black smoke a moment later"),
    "flame": (4, True, False, "a fire that stands and licks upward"),
    "muzzle": (4, False, True, "the flash before a barrel, seen from the side: the barrel is at the left edge, it shoots to the right"),
    "muzzle-star": (4, False, True, "the flash of a muzzle brake: jets forward and to both sides"),
    "muzzle-front": (4, False, True, "the flash seen from the front"),
    "jet": (4, True, False, "a flame under pressure: a torch, an exhaust, a rocket; from the left edge to the right"),
    "dirt": (4, False, False, "earth or dust that is thrown up from one spot"),
}
COMES = {"fireball": (3, 4), "blast": (3,), "flame": (3, 4), "muzzle": (3,), "muzzle-star": (3,), "muzzle-front": (3,), "jet": (3,), "dirt": (3, 4)}  # the seeds that are ready
BIG = {"fuel": (3, 4), "tnt": (3,)}  # the large fire of an explosion, four sheets each: `big`
LOOPS = {k for k, v in KINDS.items() if v[1]}


def glow(T: np.ndarray) -> np.ndarray:
    """The light of soot at a heat of 0 (cold) to 1 (white-hot): linear red, green, blue. The hot parts are far brighter, not only whiter."""
    T = np.clip(T, 0, 1.25)[..., None]
    c = np.array([1.0, 0.27, 0.035]) * T**2.4 * 1.8 + np.array([1.0, 0.52, 0.09]) * np.clip(T - 0.45, 0, None) ** 1.8 * 5.0 + np.array([0.8, 0.85, 0.62]) * np.clip(T - 0.80, 0, None) ** 1.6 * 9.0
    return c.astype(np.float32)


@lru_cache(3)
def _folds(px: int, depth: int, seed: int) -> np.ndarray:
    """Folds finer than the simulation could carry."""
    r, k = np.random.default_rng(seed), fft.rfftn
    kx, ky, kz = np.meshgrid(np.fft.fftfreq(px) * px, np.fft.fftfreq(px) * px, np.fft.rfftfreq(depth) * depth, indexing="ij")
    f = np.sqrt(kx * kx + ky * ky + kz * kz).astype(np.float32)
    band = (_smooth(2, 5, f) * np.clip(f, 1, None) ** -2.35 * np.exp(-((f / (px * 0.36)) ** 2))).astype(np.float32)
    q = fft.irfftn(k(r.standard_normal((px, px, depth)).astype(np.float32), workers=4) * band, (px, px, depth), workers=4)
    return (q / (q.std() * 2.2)).astype(np.float32)


def _march(heat, soot, px: int, fire=9.0, thick=11.0, rough=0.35, seed=0, light=(0.55, 0.62, 0.55), ash=(0.10, 0.09, 0.085), depth=88, sky=0.55):
    """A picture (premultiplied linear colour, how much it hides) of a burning volume [x, y, z] seen along Z; px pixels on a side."""
    f = (px / heat.shape[0], px / heat.shape[1], depth / heat.shape[2])
    up = lambda a: ndimage.zoom(a, f, order=1, mode="nearest", grid_mode=True)[:px, :px, :depth]
    H, D = up(heat), up(soot)
    n = _folds(px, depth, seed)
    D = np.clip(D + rough * n * _smooth(0.02, 0.35, D) * (1.15 - np.clip(D, 0, 1)), 0, None)
    H = np.clip(H * (1 + 0.55 * rough * n), 0, None)
    ds = 2.0 / depth
    E = glow(H) * (_smooth(0.03, 0.2, H) * _smooth(0.02, 0.22, np.maximum(D, H)))[..., None]
    k = thick * D * (1 - 0.72 * _smooth(0.35, 0.9, H)) + 2.0 * H  # what burns is clear, what has burnt is not
    small = 4
    e = E[::small, ::small, ::small]
    inner = np.stack([ndimage.gaussian_filter(e[..., i], 2.2, mode="nearest") * 0.7 + ndimage.gaussian_filter(e[..., i], 5.5, mode="nearest") * 0.7 for i in range(3)], -1)
    d = D[::small, ::small, ::small]
    L = np.array(light) / np.linalg.norm(light)
    go = np.stack(np.meshgrid(*[np.arange(q) for q in d.shape], indexing="ij")).astype(np.float32)
    shade = np.zeros_like(d)
    for j in range(1, 11):  # how much smoke lies between it and the light
        step = L[:, None, None, None] * j * 1.6 * np.array([1, 1, depth / px])[:, None, None, None]
        shade += ndimage.map_coordinates(d, go + step, order=1, mode="constant")
    lit = 0.85 * np.exp(-shade * 0.42) + 0.25 * np.exp(-0.10 * shade)
    big = lambda a: ndimage.zoom(a, [H.shape[i] / a.shape[i] for i in range(3)] + [1] * (a.ndim - 3), order=1, mode="nearest", grid_mode=True)[:px, :px, :depth]
    body = np.array(ash, np.float32) * (sky * big(lit)[..., None] + 0.10) + np.array(ash, np.float32) * big(inner) * 5.5
    a = 1 - np.exp(-k * ds)
    a, E, body = a[:, :, ::-1], E[:, :, ::-1], body[:, :, ::-1]  # the viewer stands on +Z
    T = np.cumprod(np.concatenate([np.ones_like(a[..., :1]), 1 - a[..., :-1]], -1), -1)
    c = (T[..., None] * (E * fire * ds + body * a[..., None])).sum(2)
    return c.transpose(1, 0, 2)[::-1], 1 - (T[..., -1] * (1 - a[..., -1])).T[::-1]


def _paint(c, a, most=1.0) -> np.ndarray:
    """Colour and alpha as a picture that is laid over (not added): what shines hides a little too, so that it stays bright on a light sky."""
    a = np.clip(np.maximum(a, 1 - np.exp(-1.15 * c.max(-1))), 0, 1)
    c = c / np.maximum(a, 1e-3)[..., None]
    peak = c.max(-1, keepdims=True)
    c = c * (1 - np.exp(-peak * 1.15)) / np.maximum(peak, 1e-4)  # film rolls the hot parts off, colour first
    grey = c @ np.array([0.3, 0.55, 0.15], np.float32)
    c = np.clip(grey[..., None] + (c - grey[..., None]) * 1.3, 0, None)
    c = np.clip(c + np.clip(peak - 2.2, 0, 3) * 0.10, 0, 1)
    s = np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - 0.055)
    return np.dstack([np.clip(s, 0, 1), np.clip(a * most, 0, 1)])


def _rim(px, soft=0.12) -> np.ndarray:
    g = (np.arange(px, dtype=np.float32) + 0.5) / px * 2 - 1
    X, Y = np.meshgrid(g, g)
    return _smooth(1.0, 1 - soft, np.maximum(np.abs(X), np.abs(Y)))


def _event(kind, seed, n, frames):
    """(heat, soot) of an explosion at `frames` moments, early ones close together."""
    r = stream(seed, "blaze", kind)
    g, dt = Gas(n, r), 1 / 60
    fuel = kind == "fireball"
    seconds = 1.5 if fuel else 1.15
    when = [seconds * ((i + 0.6) / frames) ** 1.45 for i in range(frames)]
    grain, big = g.noise(0.16), g.noise(0.4)
    stir = [[a * g.noise(k) for _ in range(3)] for k, a in ((0.34, 1.0), (0.17, 1.0), (0.09, 0.8))]
    y0 = 0.62 if fuel else 0.8
    puffs = [(0.0, y0, 0.0, 0.17)] + [(*(np.array([0, y0, 0]) + r.normal(0, 1, 3) * (0.10, 0.08, 0.10)), float(r.uniform(0.07, 0.12))) for _ in range(9)]
    ways = [np.array([r.normal(), abs(r.normal()) * 0.8 + 0.1, r.normal()]) for _ in range(9 if fuel else 15)]
    out, t = [], 0.0
    s0 = np.clip(sum(g.blob(*q) for q in puffs), 0, 1.2) * np.clip(1 + 0.8 * grain, 0.1, 2)
    X, Y, Z = g.x, g.y - y0, g.z
    R = np.sqrt(X * X + Y * Y + Z * Z) + 1e-3
    spikes = sum(np.clip((X * w[0] + Y * w[1] + Z * w[2]) / (R * np.linalg.norm(w)), 0, 1) ** 14 for w in ways)
    while len(out) < frames:
        push = swell = None
        k = max(0.0, 1 - t / (0.20 if fuel else 0.10))
        if k:
            s = np.clip(s0, 0, 1)
            g.dye = np.maximum(g.dye, np.clip(1.3 * s, 0, 1)).astype(np.float32)
            g.heat = np.maximum(g.heat, np.clip(1.35 * s, 0, 1.25)).astype(np.float32)
            f = (44 if fuel else 80) * k * s * (0.75 + 0.3 * big + (0.9 if fuel else 1.5) * spikes)
            push, swell = [f * X / R, f * Y / R, f * Z / R], (30 if fuel else 46) * k * s
        m = _smooth(0.05, 0.4, g.dye) * (30 if fuel else 34) * math.exp(-t / 0.35)  # the fire churns: billows on billows
        j = int(t * 9)
        q = [sum(np.roll(o[(a + j) % 3], 7 * j, a) for o in stir) * m for a in range(3)]
        push = [u + v for u, v in zip(push, q)] if push else q
        g.step(dt, 3.4 if fuel else 1.6, 11.0 if fuel else 9.0, push, swell)
        # what is thick burns longer: it cools from its skin inward
        thin = 1 - 0.75 * _smooth(0.25, 0.95, ndimage.uniform_filter(g.dye, 5))
        g.heat *= np.exp(-(1.0 if fuel else 7.0) * dt * (0.35 + 3.2 * thin))
        g.dye *= math.exp(-0.25 * dt) * (0.5 + 0.5 * g.calm)
        t += dt
        while len(out) < frames and t >= when[len(out)] - 1e-6:
            out.append((g.heat.copy(), g.dye.copy()))
    return out


def _framed(vols, fill=0.90):
    """Cut the empty air away: one cube for all moments, so that nothing jumps, and the largest fills the picture."""
    most = np.maximum.reduce([np.maximum(h, d) for h, d in vols[: max(1, len(vols) * 3 // 4)]])
    at = [np.flatnonzero(most.max(tuple(b for b in range(3) if b != a)) > 0.12) for a in range(3)]
    mid, half = [(q[0] + q[-1]) / 2 for q in at], max(q[-1] - q[0] + 1 for q in at) / 2 / fill
    lo = [int(math.floor(m - half)) for m in mid]
    k = int(math.ceil(2 * half))
    pad = [(max(0, -a), max(0, a + k - s)) for a, s in zip(lo, most.shape)]
    cut = tuple(slice(a + p[0], a + p[0] + k) for a, p in zip(lo, pad))
    return [tuple(np.pad(v, pad)[cut] for v in q) for q in vols]


def _cut(v, x, y, side):
    """The cube of a box of gas that begins at (x, y) and is `side` wide; deep it stays in the middle."""
    n = v.shape[0]
    k = int(round(side * n / 2))
    a, b, c = int(round((x + 1) * n / 2)), int(round(y * n / 2)), (n - k) // 2
    return v[a:a + k, b:b + k, c:c + k]


def fireball(seed, px, frames, n=96, kind="fireball") -> list[np.ndarray]:
    fuel, pics = kind == "fireball", []
    for i, (h, d) in enumerate(_framed(_event(kind, seed, n, frames))):
        x = i / max(1, frames - 1)
        c, a = _march(h, d, px, fire=7.5 if fuel else 14, thick=(9 + 10 * x) if fuel else (7 + 7 * x), rough=0.5, seed=seed, ash=(0.085, 0.075, 0.07) if fuel else (0.20, 0.18, 0.165))
        q = _paint(c, a)
        q[..., 3] *= _rim(px) * _smooth(1.0, 0.80, x) ** 0.8
        pics.append(q)
    return pics


def _jet(seed, n, kind):
    """What stands before a barrel for one picture: gas that burns in torn tongues. The barrel ends at x = -0.8 and points to +x, the middle is at y = 0. A shot is over before a flow could be followed, so its shape is given and only its tearing is noise."""
    r = stream(seed, "blaze", "muzzle" if kind == "muzzle-front" and seed % 2 else kind)
    star = kind == "muzzle-star" or kind == "muzzle-front" and seed % 2 == 0
    g = (np.arange(n, dtype=np.float32) + 0.5) / n * 2 - 1
    x, y, z = np.meshgrid(g, g, g, indexing="ij")
    x0, lean = -0.80, r.normal(0, 0.05, 2)
    r.uniform(0, 360)  # drawn all the same, so that the finished sheets stay what they are
    ways = [(1.0, float(lean[0]), float(lean[1]), float(r.uniform(0.95, 1.6)), 1.0)]
    for _ in range(int(r.integers(2, 5))):  # tongues beside the main one
        a, w = float(r.uniform(0, 2 * math.pi)), float(r.uniform(0.2, 0.55))
        ways.append((1.0, w * math.sin(a), w * math.cos(a), float(r.uniform(0.35, 0.8)), 0.7))
    if star:
        for q in (90, -90, 90 + 180, *r.uniform(0, 360, 3)):
            b = math.radians(q + float(r.uniform(-14, 14)))
            ways.append((float(r.uniform(0.15, 0.55)), math.sin(b), math.cos(b), float(r.uniform(0.45, 0.80)), 0.8))
    heat = np.zeros((n, n, n), np.float32)
    dots = r.standard_normal((n, n, n)).astype(np.float32)
    f = [ndimage.gaussian_filter(dots, s, mode="wrap") for s in ((n / 12, n / 26, n / 26), (n / 26, n / 60, n / 60))]
    torn = sum(k * q / q.std() for k, q in zip((0.6, 0.5), f))
    round_ = ndimage.gaussian_filter(np.roll(dots, 9, 1), n / 30, mode="wrap")
    round_ /= round_.std()
    for i, (wx, wy, wz, far, k) in enumerate(ways):
        L = math.sqrt(wx * wx + wy * wy + wz * wz)
        along = ((x - x0) * wx + y * wy + z * wz) / L
        off = np.sqrt(np.clip((x - x0) ** 2 + y * y + z * z - along * along, 0, None))
        u = np.clip(along / far, 0, 1)
        wide = (0.035 + 0.24 * far * k * np.clip(np.sin(np.pi * u**0.62), 0, 1) ** 0.9 * (1 - 0.35 * u)) * (1 + 0.42 * (torn if wx > 0.8 else round_) * _smooth(0.05, 0.4, u))
        q = np.clip(1 - off / np.maximum(wide, 0.012), 0, 1) * _smooth(-0.03, 0.01, along) * _smooth(1.0, 0.55, u + 0.12 * round_)
        heat = np.maximum(heat, (1.45 - 0.75 * u) * (0.25 + 0.75 * q) * _smooth(0.0, 0.30, q) * (0.72 + 0.28 * k) * np.clip(1 + 0.30 * torn * _smooth(0.1, 0.5, u), 0.2, 1.5))
    core = np.exp(-(((x - x0 - 0.05) / 0.12) ** 2) - (y * y + z * z) / 0.055**2)
    return np.maximum(heat, 1.4 * core).astype(np.float32), heat


def muzzle(seed, px, frames, n=96, kind="muzzle") -> list[np.ndarray]:
    pics = []
    for i in range(frames):
        h, d = _jet(seed * 100 + i, n, kind)
        if kind == "muzzle-front":
            h, d = (v.transpose(2, 1, 0) for v in (h, d))
        c, a = _march(h, d, px, fire=3.0, thick=1.0, rough=0.9, seed=seed + i, depth=64)
        q = _paint(c, a * 0.4)
        q[..., 3] *= _rim(px, 0.08) if kind != "muzzle-front" else _rim(px)
        pics.append(q)
    return pics


def fire(seed, px, frames, n=80, kind="flame") -> list[np.ndarray]:
    """A fire that never ends: its last picture turns into its first."""
    r = stream(seed, "blaze", kind)
    g, dt, jet = Gas(n, r), 1 / 60, kind == "jet"
    grain = [g.noise(0.12) for _ in range(3)]
    stir = [[g.noise(k) for _ in range(3)] for k in (0.3, 0.14)]
    each, warm = 3, 60
    out, more = [], frames // 2
    for i in range(warm + each * (frames + more)):
        t = i * dt
        n1 = np.roll(grain[0], (i // 2, i), (0, 1)) + np.roll(grain[1], (-i, i // 2), (2, 1))
        if jet:
            s = np.exp(-((np.hypot(g.y - 1, g.z) / 0.10) ** 2)) * np.exp(-(((g.x + 0.88) / 0.10) ** 2)) * np.clip(1 + 0.7 * n1, 0.2, 2)
            push = [np.clip(s, 0, 1) * 210, 0, 0]
        else:
            s = np.exp(-((np.hypot(g.x + 0.05 * math.sin(3 * t), g.z + 0.05 * math.cos(4 * t)) / 0.40) ** 2)) * np.exp(-(((g.y - 0.07) / 0.07) ** 2)) * np.clip(0.8 + 1.3 * n1, 0, 2)
            push = [0, np.clip(s, 0, 1) * 6, 0]
        s = np.clip(s, 0, 1)
        g.dye, g.heat = np.maximum(g.dye, s).astype(np.float32), np.maximum(g.heat, 1.15 * s).astype(np.float32)
        m = _smooth(0.05, 0.4, g.heat) * (26 if jet else 13)
        push = [p + m * sum(np.roll(o[a], (3 * i, -2 * i, i), (0, 1, 2)) for o in stir) for a, p in enumerate(push)]
        g.step(dt, 2.0 if jet else 11.0, 7.0, push, 3.0 * s)
        g.heat = (g.heat * np.exp(-dt * ((1.0 if jet else 1.1) + 4.0 * (1 - _smooth(0.25, 0.9, ndimage.uniform_filter(g.heat, 5)))))).astype(np.float32)
        g.dye *= math.exp(-1.2 * dt) * (0.5 + 0.5 * g.calm)
        if i >= warm and (i - warm) % each == 0:
            at = (-0.98, 0.32, 1.36) if jet else (-0.70, 0.0, 1.40)
            out.append((_cut(g.heat, *at).copy(), _cut(g.dye, *at).copy()))
    pics = []
    for i in range(frames):
        h, d = out[i]
        c, a = _march(h, d * _smooth(0.02, 0.25, h), px, fire=8.5 if jet else 7.5, thick=4.0, rough=0.55, seed=seed)
        pics.append((c, a))
    late = []
    for i in range(more):
        h, d = out[frames + i]
        late.append(_march(h, d * _smooth(0.02, 0.25, h), px, fire=8.5 if jet else 7.5, thick=4.0, rough=0.55, seed=seed))
    for i in range(more):  # pictures 0..more come in while those after the last go out
        k = _smooth(0, 1, (i + 0.5) / more)
        pics[i] = tuple(k * p + (1 - k) * q for p, q in zip(pics[i], late[i]))
    return [np.dstack([q[..., :3], q[..., 3] * _rim(px, 0.10)]) for q in (_paint(c, a * 0.75) for c, a in pics)]


def dirt(seed, px, frames, n=96, kind="dirt") -> list[np.ndarray]:
    """What a bullet throws out of the ground or a wall: fingers of dust that shoot out, slow down at once, hang, widen and thin out. The spot is at the middle of the lower edge."""
    r = stream(seed, "blaze", kind)
    g = (np.arange(n, dtype=np.float32) + 0.5) / n * 2 - 1
    x, y, z = np.meshgrid(g, g + 1, g, indexing="ij")
    dots = r.standard_normal((n, n, n)).astype(np.float32)
    field = [ndimage.gaussian_filter(np.roll(dots, 7 * i, i), n / k, mode="wrap") for i, k in enumerate((11, 24, 48))]
    field = [q / q.std() for q in field]
    ways = [(a, w, f) for a, w, f in zip(r.uniform(0, 2 * math.pi, 15), r.uniform(0.0, 1.0, 15) ** 0.8 * 0.95, r.uniform(0.55, 1.0, 15))]
    pics = []
    for i in range(frames):
        t = ((i + 0.6) / frames) ** 1.3
        go = 1 - math.exp(-5.5 * t)
        rise = np.roll(field[0], int(6 * t * n / 40), 1) * 0.5 + np.roll(field[1], int(9 * t * n / 40), 1) * 0.35 + field[2] * 0.25
        D = np.zeros((n, n, n), np.float32)
        for a, w, f in ways:
            v = np.array([math.cos(a) * w, 1.0, math.sin(a) * w])
            v /= np.linalg.norm(v)
            along = x * v[0] + (y + 0.10 * t * t) * v[1] + z * v[2]
            off = np.sqrt(np.clip(x * x + (y + 0.10 * t * t) ** 2 + z * z - along * along, 0, None))
            tip = 1.72 * f * go * (1 - 0.35 * w)
            u = np.clip(along / tip, 0, 1.2)
            wide = (0.03 + (0.10 + 0.13 * t) * u * (0.45 + 0.55 * go)) * np.clip(1 + 0.40 * rise, 0.2, 2)
            D = np.maximum(D, np.clip(1 - (off / wide) ** 2, 0, 1) * _smooth(1.05, 0.75, u + 0.10 * rise) * _smooth(-0.01, 0.03, along))
        foot = np.exp(-((np.hypot(x, z) / (0.14 + 0.34 * go)) ** 2) - ((y / (0.07 + 0.12 * go)) ** 2)) * np.clip(1 + 0.6 * rise, 0, 2)
        D = np.maximum(D, 0.9 * foot)
        D = np.clip(D * (1 + 0.5 * rise) - 0.55 * t, 0, 1) * (1 - 0.55 * t)
        c, a = _march(np.zeros_like(D), D, px, thick=17, rough=0.8, seed=seed, ash=(0.62, 0.62, 0.62), sky=0.75)  # nearly white: the colour of the ground is given where it is used
        q = _paint(c * 1.25, a)
        q[..., 3] *= _rim(px, 0.08) * _smooth(1.0, 0.65, i / (frames - 1))
        pics.append(q)
    return pics


@lru_cache(1)
def _grain():
    r = np.random.default_rng(5)
    return [r.standard_normal((144,) * 3).astype(np.float32) for _ in range(3)]


def _tear(m, t):
    """How far every point of a cube of `m` cells is pushed, in cubes: the rags that a simulation of this size has no room for."""
    out = []
    for b in _grain():
        b = np.roll(b, int(t * 20), 1)
        b = b[:m, :m, :m] if m <= b.shape[0] else np.resize(b, (m, m, m))
        a = 0
        for s, k in ((0.045, 0.018), (0.02, 0.011), (0.010, 0.006)):
            f = ndimage.gaussian_filter(b, s * m, mode="wrap")
            a = a + k * f / f.std()
        out.append(a)
    return np.stack(out)


def big(kind, seed, px=341, frames=36, n=112) -> tuple[list[np.ndarray], list[dict]]:
    """The one large fire of an explosion: 36 moments, every one of them fills its own picture. With them comes how wide each really is and how high its middle hangs, in halves of the box, the floor is 0; `real_explosion` gives the card that size at that moment."""
    fuel = kind == "fuel"
    r = stream(seed, "hero", kind)
    g, dt = Gas(n, r), 1 / 60
    seconds = 2.1 if fuel else 1.5
    when = [seconds * ((i + 0.6) / frames) ** 1.5 for i in range(frames)]
    grain, lumps = g.noise(0.12), g.noise(0.35)
    stir = [[a * g.noise(k) for _ in range(3)] for k, a in ((0.30, 1.0), (0.14, 1.1), (0.07, 0.9))]
    y0 = 0.30
    puffs = [(0, y0, 0, 0.13)] + [(*(np.array([0, y0, 0]) + r.normal(0, 1, 3) * (0.19, 0.06, 0.19)), float(r.uniform(0.05, 0.10))) for _ in range(14)]
    ways = [np.array([r.normal(), abs(r.normal()) * 0.9 + 0.15, r.normal()]) for _ in range(11 if fuel else 18)]
    s0 = np.clip(sum(g.blob(*q) for q in puffs), 0, 1.2) * np.clip(1 + grain, 0.05, 2)
    X, Y, Z = g.x, g.y - y0 + 0.08, g.z
    R = np.sqrt(X * X + Y * Y + Z * Z) + 1e-3
    spikes = sum((0.5 + float(r.random())) * np.clip((X * w[0] + Y * w[1] + Z * w[2]) / (R * np.linalg.norm(w)), 0, 1) ** 22 for w in ways)
    pics, info, t = [], [], 0.0
    while len(pics) < frames:
        push = swell = None
        k = max(0.0, 1 - t / (0.16 if fuel else 0.08))
        if k:
            s = np.clip(s0, 0, 1)
            g.dye = np.maximum(g.dye, np.clip(1.4 * s, 0, 1)).astype(np.float32)
            g.heat = np.maximum(g.heat, np.clip(1.4 * s, 0, 1.25)).astype(np.float32)
            f = (60 if fuel else 90) * k * s * (0.5 + 0.3 * lumps + (1.7 if fuel else 2.4) * spikes)
            push, swell = [f * X / R, f * Y / R, f * Z / R], (40 if fuel else 56) * k * s
        m = _smooth(0.05, 0.4, g.dye) * 40 * math.exp(-t / 0.45)
        j = int(t * 10)
        q = [sum(np.roll(o[(a + j) % 3], 7 * j, a) for o in stir) * m for a in range(3)]
        push = [u + v for u, v in zip(push, q)] if push else q
        g.step(dt, 2.7 if fuel else 0.9, 13.0 if fuel else 11.0, push, swell)
        core = _smooth(0.35, 1.0, ndimage.uniform_filter(g.dye, max(3, n // 19)))
        g.heat *= np.exp(-dt * ((0.10 + 1.7 * (1 - core)) * (0.35 + min(1.0, t / 0.5)) if fuel else 6.0 * (0.4 + 1.6 * (1 - core)))).astype(np.float32)
        g.dye *= math.exp(-0.3 * dt) * (0.5 + 0.5 * g.calm)
        t += dt
        while len(pics) < frames and t >= when[len(pics)] - 1e-6:
            x = len(pics) / (frames - 1)
            h, d = g.heat, _smooth(0.10, 0.55, g.dye) * g.dye
            most = np.maximum(h, d)
            lo, hi = ([f_(np.flatnonzero(most.max(tuple(b for b in range(3) if b != a)) > 0.10)) for a in range(3)] for f_ in (np.min, np.max))
            half = max(n / 2 - min(lo[0], lo[2]), max(hi[0], hi[2]) + 1 - n / 2, (hi[1] + 1 - lo[1]) / 2) / 0.86  # it stays in the middle, only up and down does it wander
            c, m = [n / 2, (lo[1] + hi[1] + 1) / 2, n / 2], max(24, int(round(2 * half)))
            at = np.stack(np.meshgrid(*[np.arange(m, dtype=np.float32)] * 3, indexing="ij")) + _tear(m, t) * m + np.array([q - m / 2 for q in c], np.float32)[:, None, None, None]
            v = [ndimage.map_coordinates(ndimage.gaussian_filter(q, 0.45), at, order=1, mode="constant") for q in (h, d)]
            col, a = _march(*v, px, fire=7.0 if fuel else 13, thick=12 + 12 * x if fuel else 9 + 9 * x, rough=0.6, seed=seed, ash=(0.05, 0.045, 0.042) if fuel else (0.20, 0.18, 0.165))
            q = _paint(col * np.array([1, 0.86, 0.80], np.float32) if fuel else col, a)
            q[..., 3] *= _rim(px) * _smooth(1.0, 0.72, x) ** 0.8
            pics.append(q)
            info.append({"at": round(when[len(info)] / when[-1], 4), "wide": round(2 * m / n, 4), "high": round(2 * c[1] / n, 4)})
    return pics, info


def big_sheet(kind: str, seed: int, part: int) -> Image.Image:
    """Nine of the 36 moments of `big`, 3 x 3."""
    f = MADE / f"{kind}-{seed}-{part}.png"
    if not f.exists():
        from .core import FlameError
        raise FlameError(f"The large fire '{kind}' comes with seed {', '.join(map(str, BIG[kind]))} only.", "unknown-kind", "params.seed")
    with Image.open(f) as im:
        return im.convert("RGBA")


@lru_cache(8)
def big_info(kind: str, seed: int) -> list[dict]:
    import json
    return json.loads((MADE / f"{kind}-{seed}.json").read_text())


def sheet(kind: str, seed: int = 3, size: int = 1024, n: int = 0) -> Image.Image:
    cells = KINDS[kind][0]
    px = size // cells
    make = {"fireball": fireball, "blast": fireball, "flame": fire, "jet": fire, "dirt": dirt}.get(kind, muzzle)
    pics = make(seed, px, cells * cells, **({"n": n} if n else {}), **({"kind": kind}))
    out = np.zeros((size, size, 4), np.uint8)
    for i, q in enumerate(pics):
        y, x = i // cells * px, i % cells * px
        out[y:y + px, x:x + px] = (np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def inside(im, kind: str, i: int = 0):
    """A cloud that grew past the edge of its picture ends in ragged wisps before it, or one sees the square."""
    if kind not in ("fireball", "blast"):
        return im
    from PIL import Image
    a = np.asarray(im, np.float32).copy()
    n = a.shape[0]
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    w, q = np.arctan2(y, x), i * 0.21
    r = (np.abs(x) ** 2.2 + np.abs(y) ** 2.2) ** (1 / 2.2) + 0.05 * np.sin(5 * w + q) + 0.035 * np.sin(11 * w + 1.7 - q) + 0.02 * np.sin(23 * w + 0.6)
    k = np.clip(((0.90 if kind == "blast" else 0.98) - np.maximum(r, np.maximum(np.abs(x), np.abs(y)) + 0.06)) / 0.34, 0, 1)
    k = k * k * (3 - 2 * k)
    body = a[..., 3] / 255  # the thick parts hold out longer than the thin ones
    a[..., 3] = 255 * np.clip(body * k * (1 + 0.8 * body * (1 - k)), 0, 1)
    return Image.fromarray(a.round().astype(np.uint8), "RGBA")


def finished(kind: str, seed: int, size: int, to: Path) -> bool:
    """Puts a sheet that came with Flame at `to`; False when it has to be made."""
    f = MADE / f"{kind}-{seed}.png"
    if not f.exists():
        return False
    with Image.open(f) as im:
        if im.info.get("blaze") != str(VERSION) or size > im.width:
            return False
        if size == im.width:
            shutil.copyfile(f, to)
        else:
            im.convert("RGBA").reduce(im.width // size).save(to)
    return True
