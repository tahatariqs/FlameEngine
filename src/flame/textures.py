"""Original procedural art. Recipes return float arrays: rgb (display-referred 0..1) and straight alpha 0..1.

Neutral recipes keep rgb white so Roblox can tint them; there is then no dark fringe under soft edges.
Everything is drawn at twice the target size and reduced in premultiplied space.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .rng import stream

SS = 2


# --- operations -------------------------------------------------------------------------------
def grid(n: int):
    """Pixel centres in [-1, 1], y up."""
    a = (np.arange(n) + 0.5) / n * 2 - 1
    x, y = np.meshgrid(a, -a)
    return x, y


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def gradient_noise(u, v, period: tuple[int, int], rng) -> np.ndarray:
    """Perlin noise that repeats every `period` lattice cells on each axis. Range about -1..1."""
    pu, pv = period
    ang = rng.uniform(0, 2 * np.pi, (pv, pu))
    gx, gy = np.cos(ang), np.sin(ang)
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    su, sv = fu**3 * (fu * (fu * 6 - 15) + 10), fv**3 * (fv * (fv * 6 - 15) + 10)

    def corner(du, dv):
        a, b = (iv + dv) % pv, (iu + du) % pu
        return gx[a, b] * (fu - du) + gy[a, b] * (fv - dv)

    top = corner(0, 0) * (1 - su) + corner(1, 0) * su
    bot = corner(0, 1) * (1 - su) + corner(1, 1) * su
    return (top * (1 - sv) + bot * sv) * 1.5


def fbm(u, v, period, rng, octaves=5, gain=0.5, ridged=False) -> np.ndarray:
    """u, v in 0..1 over one tile."""
    total, amp, norm = np.zeros_like(u), 1.0, 0.0
    for o in range(octaves):
        pu, pv = period[0] << o, period[1] << o
        n = gradient_noise(u * pu, v * pv, (pu, pv), rng)
        total += amp * ((1 - np.abs(n)) * 2 - 1 if ridged else n)
        norm += amp
        amp *= gain
    return total / norm


def polar(x, y):
    return np.hypot(x, y), (np.arctan2(y, x) / (2 * np.pi)) % 1.0


def segment_distance(x, y, a, b):
    """Distance to a segment and the 0..1 position along it."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / max(1e-9, dx * dx + dy * dy), 0, 1)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def window(n, xs, ys, m):
    """Rows and columns of a grid() image that can be within m of these points."""
    cols = slice(max(0, int((min(xs) - m + 1) * n / 2) - 1), max(0, int((max(xs) + m + 1) * n / 2) + 2))
    rows = slice(max(0, int((1 - max(ys) - m) * n / 2) - 1), max(0, int((1 - min(ys) + m) * n / 2) + 2))
    return rows, cols


def white(a):
    return np.ones((*a.shape, 3)), np.clip(a, 0, 1)


def ramp(x, stops):
    xs = [s[0] for s in stops]
    return np.stack([np.interp(x, xs, [s[1][c] for s in stops]) for c in range(3)], -1)


def edge_window(x, y, soft=0.08):
    """Falls to zero before the image border so nothing is cut off square."""
    return smoothstep(1.0, 1.0 - soft, np.maximum(np.abs(x), np.abs(y)))


# --- recipes ------------------------------------------------------------------------------------
def tapered_streak(n, rng, p):
    """A hot head and a thin wavering tail, pointing up. Two broken filaments keep it from looking like a capsule."""
    x, y = grid(n)
    s = (y + 0.94) / 1.88  # 0 tail .. 1 head
    inside = smoothstep(0, 0.10, s) * smoothstep(1.0, 0.93, s)
    wob = 0.035 * np.sin(s * 9 + rng.uniform(0, 6)) * (1 - s)
    w = p["width"] * (0.12 + 0.88 * np.clip(s, 0, 1) ** 1.7)
    core = np.exp(-((x - wob) / (w * 0.42)) ** 2)
    halo = np.exp(-(np.abs(x - wob) / (w * 1.25)) ** 1.5) * 0.42
    grain = 0.72 + 0.28 * fbm((x + 1) / 2, (y + 1) / 2, (9, 3), rng, 3)
    fil = np.zeros_like(x)
    for sgn in (-1, 1):
        c = wob + sgn * w * (0.9 + 0.5 * (1 - s))
        fil += 0.35 * np.exp(-((x - c) / 0.018) ** 2) * smoothstep(0.1, 0.4, s) * smoothstep(0.85, 0.5, s)
    return white((core + halo + fil) * inside * grain * (0.35 + 0.65 * np.clip(s, 0, 1)) * edge_window(x, y))


def soft_dust(n, rng, p):
    """A lumpy puff: several offset lobes eroded by warped noise, denser low and to one side."""
    x, y = grid(n)
    d = np.zeros_like(x)
    for _ in range(int(p["lobes"])):
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(0.05, 0.42)
        s = rng.uniform(0.22, 0.42)
        d = np.maximum(d, np.exp(-(((x - r * np.cos(a)) ** 2 + (y - r * np.sin(a) * 0.85) ** 2) / s**2)))
    u, v = (x + 1) / 2, (y + 1) / 2
    wx, wy = fbm(u, v, (3, 3), rng, 3), fbm(u, v, (3, 3), rng, 3)
    q = fbm((u + 0.09 * wx) % 1, (v + 0.09 * wy) % 1, (4, 4), rng, 5)
    a = smoothstep(0.16, 0.95, d + q * p["erosion"]) * (0.80 + 0.32 * q)
    rgb, a = white(a * smoothstep(0.98, 0.6, np.hypot(x, y)) * 0.92)
    shade = np.clip(0.82 + 0.20 * (y * 0.6 - x * 0.35) + 0.16 * q, 0.55, 1)
    return rgb * shade[..., None], a


def radial_glow(n, rng, p):
    """Bright pinpoint with a long quiet falloff."""
    x, y = grid(n)
    r = np.hypot(x, y)
    a = 0.75 * np.exp(-(r / 0.10) ** 2) + 0.5 * np.exp(-(r / 0.27) ** 1.6) + 0.12 * np.clip(1 - r, 0, 1) ** 2
    return white(a * smoothstep(1.0, 0.7, r))


def star_flare(n, rng, p):
    """Uneven light spikes, thin at the tips."""
    x, y = grid(n)
    r, th = polar(x, y)
    a = 0.9 * np.exp(-(r / 0.07) ** 2) + 0.35 * np.exp(-(r / 0.2) ** 1.4)
    for i in range(int(p["spikes"])):
        c = (i + rng.uniform(-0.18, 0.18)) / p["spikes"]
        length = rng.uniform(0.45, 0.95)
        d = np.abs((th - c + 0.5) % 1 - 0.5) * 2 * np.pi * r
        a += np.exp(-(d / (0.016 * np.clip(1 - r / length, 0.05, 1))) ** 2) * np.clip(1 - r / length, 0, 1) ** 1.3 * (d < 0.4)
    return white(a * smoothstep(1.0, 0.8, r))


def accretion_disk(n, rng, p):
    """Broad and narrow orbital bands with real gaps, shredded by a shear that grows toward the rim."""
    x, y = grid(n)
    r, th = polar(x, y)
    inner, outer = p["inner"], 0.97
    q = np.clip((r - inner) / (outer - inner), 0, 1)
    shear = (th + 0.55 * q + 0.03 * fbm(th, np.clip(q, 0, 0.999), (6, 2), rng, 3)) % 1
    streak = fbm(shear, np.clip(q, 0, 0.9999), (5, 24), rng, 4)
    fine = fbm(shear, np.clip(q, 0, 0.9999), (9, 64), rng, 2)
    clump = fbm(shear, np.clip(q, 0, 0.9999), (3, 3), rng, 3)
    bands = np.zeros_like(r)
    for c, w, g in ((0.05, 0.05, 1.0), (0.21, 0.075, 0.85), (0.45, 0.10, 0.62), (0.70, 0.07, 0.42), (0.88, 0.05, 0.2)):
        bands += g * np.exp(-(((q - c - 0.018 * clump) / w) ** 2))
    a = bands * np.clip(0.60 + 1.1 * streak + 0.45 * fine, 0, 1.5) * np.clip(0.75 + 0.9 * clump, 0.05, 1.4)
    a *= smoothstep(inner - 0.01, inner + 0.035, r) * smoothstep(outer, outer - 0.16, r)
    rgb = ramp(q, [(0, (1, 1, 1)), (0.18, (0.72, 0.94, 1)), (0.55, (0.32, 0.66, 1)), (1, (0.30, 0.28, 0.85))])
    return rgb, np.clip(a * 1.6, 0, 1)


def rim_ring(n, rng, p):
    """One thin continuous rim with a soft outer lip. Doubles as a shock front."""
    x, y = grid(n)
    r, th = polar(x, y)
    w = p["width"]
    wob = 0.012 * p["roughness"] * fbm(th, np.zeros_like(th), (8, 1), rng, 3)
    d = r - (0.82 + wob)
    a = np.exp(-(d / w) ** 2) + 0.38 * np.exp(-np.clip(d, 0, None) / (w * 2.2)) * (d > 0) + 0.30 * np.exp(-np.clip(-d, 0, None) / (w * 4)) * (d <= 0)
    a *= 1 - p["roughness"] * 0.5 * np.clip(fbm(th, np.clip(r, 0, 0.999), (12, 2), rng, 3) + 0.2, 0, 1)
    return white(a * smoothstep(1.0, 0.93, r))


def crack_web(n, rng, p):
    """Forking ground cracks that thin with distance and never meet the image edge."""
    x, y = grid(n)
    a = np.zeros_like(x)
    glow = np.zeros_like(x)

    def grow(px, py, ang, length, width, depth):
        steps = max(3, int(length / 0.07))
        for i in range(steps):
            ang += rng.normal(0, 0.33)
            nx, ny = px + math.cos(ang) * length / steps, py + math.sin(ang) * length / steps
            w = width * (1 - i / steps) + 0.003
            m = w * 22  # past this the glow rounds to nothing, so only the pixels around the segment are touched
            q = window(n, (px, nx), (py, ny), m)
            d, _ = segment_distance(x[q], y[q], (px, py), (nx, ny))
            a[q] = np.maximum(a[q], smoothstep(w * 1.6, w * 0.5, d))
            glow[q] = np.maximum(glow[q], np.exp(-d / (w * 3.2)) * 0.5)
            px, py = nx, ny
            if depth and rng.random() < 0.34:
                grow(px, py, ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1), length * (1 - i / steps) * 0.55, w * 0.65, depth - 1)

    k = int(p["arms"])
    for i in range(k):
        grow(0, 0, (i + rng.uniform(-0.25, 0.25)) / k * 2 * math.pi, rng.uniform(0.6, 0.86), 0.020, 2)
    return white(np.maximum(a, glow) * smoothstep(0.98, 0.7, np.hypot(x, y)))


def energy_strands(n, rng, p):
    """Fine lines flowing along U. Tiles exactly in U; fades to nothing at both V edges."""
    u, v = (np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n
    u, v = np.meshgrid(u, v)
    a = np.zeros_like(u)
    for _ in range(int(p["lines"])):
        c, k, ph = rng.uniform(0.1, 0.9), int(rng.integers(1, 4)), rng.uniform(0, 6.28)
        amp, w, g = rng.uniform(0.01, 0.06), rng.uniform(0.004, 0.013), rng.uniform(0.35, 1)
        path = c + amp * np.sin(2 * np.pi * k * u + ph)
        gate = np.clip(0.55 + 0.75 * np.sin(2 * np.pi * u * int(rng.integers(1, 3)) + rng.uniform(0, 6.28)), 0, 1)
        d = np.abs(v - path)
        a += g * gate * (np.exp(-(d / w) ** 2) + 0.22 * np.exp(-d / (w * 4)))
    haze = np.clip(0.18 + 0.4 * fbm(u, v, (3, 5), rng, 4), 0, 1) * p["haze"]
    return white((a + haze) * smoothstep(0, 0.12, v) * smoothstep(1, 0.88, v))


def silk_sheet(n, rng, p):
    """A painted sheet: broad pigment folds under gold hairlines. Tiles in U, opaque enough to read as cloth."""
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    warp = fbm(u, v, (2, 3), rng, 4)
    fold = 0.5 + 0.5 * np.sin(2 * np.pi * (3 * v + 0.55 * warp + u))
    deep = ramp(fold, [(0, (0.03, 0.03, 0.13)), (0.55, (0.10, 0.10, 0.36)), (1, (0.33, 0.27, 0.74))])
    gold = np.zeros_like(u)
    for _ in range(int(p["lines"])):
        c, k, ph = rng.uniform(0.06, 0.94), int(rng.integers(1, 4)), rng.uniform(0, 6.28)
        d = np.abs(v - (c + rng.uniform(0.015, 0.05) * np.sin(2 * np.pi * k * u + ph) + 0.02 * warp))
        gate = np.clip(0.35 + np.sin(2 * np.pi * u * int(rng.integers(1, 3)) + rng.uniform(0, 6.28)), 0, 1)
        gold += gate * np.exp(-(d / rng.uniform(0.003, 0.008)) ** 2)
    gold = np.clip(gold, 0, 1)[..., None]
    rgb = deep * (1 - gold) + np.array([1.0, 0.80, 0.42]) * gold
    a = (0.62 + 0.30 * fold + 0.6 * gold[..., 0]) * smoothstep(0, 0.05, v) * smoothstep(1, 0.95, v)
    return rgb, np.clip(a, 0, 1)


def nebula_wisp(n, rng, p):
    """Torn curl of vapour with a clear direction."""
    x, y = grid(n)
    r, th = polar(x, y)
    u, v = (x + 1) / 2, (y + 1) / 2
    w = fbm(u, v, (3, 3), rng, 4)
    arm = np.exp(-(((r - 0.42 - 0.22 * np.sin(2 * np.pi * th * 1 + 2.2 * w)) / 0.17) ** 2))
    tear = fbm((u + 0.12 * w) % 1, (v - 0.12 * w) % 1, (5, 5), rng, 5, ridged=True)
    gate = smoothstep(0.02, 0.45, th) * smoothstep(1.0, 0.62, th)
    return white(arm * gate * np.clip(0.35 + 1.1 * tear, 0, 1) * smoothstep(1.0, 0.75, r) * p["density"])


def broken_dial(n, rng, p):
    """Concentric instrument rings with missing arcs, ticks and wedge glyphs."""
    x, y = grid(n)
    r, th = polar(x, y)
    px = 2.0 / n
    a = np.zeros_like(r)
    for rad, w, gaps in ((0.93, 0.010, 3), (0.80, 0.026, 2), (0.74, 0.006, 5), (0.52, 0.012, 3), (0.30, 0.007, 2)):
        arc = np.ones_like(r)
        for _ in range(gaps):
            c, h = rng.uniform(), rng.uniform(0.015, 0.06)
            arc *= smoothstep(h - px, h + px, np.abs((th - c + 0.5) % 1 - 0.5))
        a = np.maximum(a, smoothstep(w + px, w - px, np.abs(r - rad)) * arc)
    k = int(p["ticks"])
    phase = np.abs((th * k + 0.5) % 1 - 0.5) / k * 2 * np.pi * r
    long = (np.floor(th * k + 0.5) % 5) == 0
    a = np.maximum(a, smoothstep(0.007 + px, 0.007 - px, phase) * (r < 0.915) * (r > np.where(long, 0.845, 0.88)))
    g = int(p["glyphs"])
    for i in range(g):
        c = (i + 0.5) / g * 2 * math.pi
        cx, cy = 0.635 * math.cos(c), 0.635 * math.sin(c)
        q = window(n, (cx,), (cy,), 0.12)
        qx, qy = x[q] - cx, y[q] - cy
        lx, ly = qx * math.cos(c) + qy * math.sin(c), -qx * math.sin(c) + qy * math.cos(c)
        for _ in range(3):
            s, e = rng.uniform(-0.07, 0.07, 2), rng.uniform(-0.07, 0.07, 2)
            d, _t = segment_distance(lx, ly, s, e)
            a[q] = np.maximum(a[q], smoothstep(0.009 + px, 0.009 - px, d))
    halo = np.asarray(_blur(a, n * 0.012)) * 0.45
    return white(np.maximum(a, halo) * smoothstep(1.0, 0.96, r))


def frost_bloom(n, rng, p):
    """Feathered ice needles growing in from a ring."""
    x, y = grid(n)
    a = np.zeros_like(x)
    k = int(p["needles"])

    def line(P, Q, w, strength):
        q = window(n, (P[0], Q[0]), (P[1], Q[1]), w * 1.05)
        d, s = segment_distance(x[q], y[q], P, Q)
        a[q] = np.maximum(a[q], smoothstep(w * (1.05 - s), 0.0, d) * strength)
    for i in range(k):
        t = (i + rng.uniform(-0.4, 0.4)) / k * 2 * math.pi
        r0, r1 = rng.uniform(0.45, 0.58), rng.uniform(0.68, 0.95)
        t1 = t + rng.normal(0, 0.10)
        A, B = (r0 * math.cos(t), r0 * math.sin(t)), (r1 * math.cos(t1), r1 * math.sin(t1))
        line(A, B, 0.014, 0.9)
        for f in (0.35, 0.55, 0.75):
            P = (A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f)
            for sg in (-1, 1):
                L = 0.09 * (1.1 - f)
                line(P, (P[0] + L * math.cos(t1 + sg * 0.95), P[1] + L * math.sin(t1 + sg * 0.95)), 0.008, 0.75)
    r = np.hypot(x, y)
    mist = np.exp(-(((r - 0.55) / 0.16) ** 2)) * (0.22 + 0.25 * fbm((x + 1) / 2, (y + 1) / 2, (5, 5), rng, 4))
    return white(np.maximum(a, mist) * smoothstep(1.0, 0.9, r))


def foam_web(n, rng, p):
    """Cellular foam edges. Tiles on both axes."""
    k = int(p["cells"])
    u, v = np.meshgrid((np.arange(n) + 0.5) / n * k, (np.arange(n) + 0.5) / n * k)
    jit = rng.uniform(0.1, 0.9, (k, k, 2))
    d1, d2 = np.full_like(u, 9.0), np.full_like(u, 9.0)
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    for dv in (-1, 0, 1):
        for du in (-1, 0, 1):
            j = jit[(iv + dv) % k, (iu + du) % k]
            d = np.hypot(iu + du + j[..., 0] - u, iv + dv + j[..., 1] - v)
            d2 = np.where(d < d1, d1, np.minimum(d2, d))
            d1 = np.minimum(d1, d)
    a = smoothstep(0.20, 0.02, d2 - d1) * np.clip(0.75 + 0.6 * fbm(u / k, v / k, (3, 3), rng, 4), 0, 1)
    return white(a)


def cross_glow(n, rng, p):
    """Cross-section for beams: bright spine along U, soft shoulders in V. Constant in U, so it tiles."""
    v = np.abs((np.arange(n) + 0.5) / n * 2 - 1)
    a = p["core"] * np.exp(-(v / 0.10) ** 2) + 0.55 * np.exp(-(v / 0.34) ** 1.5)
    a = a * smoothstep(1.0, 0.7, v)
    return white(np.repeat(a[:, None], n, 1))


def _blur(a, sigma):
    r = max(1, int(sigma * 3))
    k = np.exp(-(np.arange(-r, r + 1) ** 2) / (2 * sigma * sigma))
    k /= k.sum()
    a = np.apply_along_axis(lambda m: np.convolve(m, k, "same"), 0, a)
    return np.apply_along_axis(lambda m: np.convolve(m, k, "same"), 1, a)


# name: (function, defaults with allowed ranges, tiles, asset-free Roblox stand-in)
SPARK, SMOKE = "rbxasset://textures/particles/sparkles_main.dds", "rbxasset://textures/particles/smoke_main.dds"
RECIPES = {
    "tapered-streak": (tapered_streak, {"width": (0.2, 0.05, 0.6)}, "", SPARK),
    "soft-dust": (soft_dust, {"lobes": (7, 1, 24), "erosion": (0.55, 0, 1.5)}, "", SMOKE),
    "radial-glow": (radial_glow, {}, "", SPARK),
    "star-flare": (star_flare, {"spikes": (9, 2, 40)}, "", SPARK),
    "accretion-disk": (accretion_disk, {"inner": (0.34, 0.05, 0.8)}, "", ""),
    "rim-ring": (rim_ring, {"width": (0.022, 0.004, 0.2), "roughness": (0.35, 0, 1)}, "", ""),
    "crack-web": (crack_web, {"arms": (7, 2, 16)}, "", ""),
    "energy-strands": (energy_strands, {"lines": (22, 1, 80), "haze": (0.5, 0, 1)}, "u", ""),
    "silk-sheet": (silk_sheet, {"lines": (16, 0, 60)}, "u", ""),
    "nebula-wisp": (nebula_wisp, {"density": (0.9, 0.1, 1.5)}, "", SMOKE),
    "broken-dial": (broken_dial, {"ticks": (60, 4, 180), "glyphs": (12, 0, 40)}, "", ""),
    "frost-bloom": (frost_bloom, {"needles": (54, 4, 160)}, "", ""),
    "foam-web": (foam_web, {"cells": (7, 2, 24)}, "uv", ""),
    "cross-glow": (cross_glow, {"core": (1.0, 0, 1)}, "u", ""),
}


def reduce(rgb, a, factor: int):
    """Box-filter in premultiplied linear light, then return straight alpha display values."""
    if factor == 1:
        return rgb, a
    n = a.shape[0] // factor
    lin = np.clip(rgb, 0, 1) ** 2.2
    pm = (lin * a[..., None]).reshape(n, factor, n, factor, 3).mean((1, 3))
    aa = a.reshape(n, factor, n, factor).mean((1, 3))
    plain = lin.reshape(n, factor, n, factor, 3).mean((1, 3))
    out = np.where(aa[..., None] > 1e-4, pm / np.maximum(aa, 1e-4)[..., None], plain)  # keep colour under clear pixels
    return np.clip(out, 0, 1) ** (1 / 2.2), aa


def render(recipe: str, resolution: int, params: dict, seed: int, asset_id: str) -> Image.Image:
    fn, defaults, *_ = RECIPES[recipe]
    p = {k: v[0] for k, v in defaults.items()} | params
    rgb, a = fn(resolution * SS, stream(seed, asset_id, recipe), p)
    rgb, a = reduce(rgb, a, SS)
    return Image.fromarray((np.dstack([rgb, a]).clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def inspect(img: Image.Image, tiles: str = "") -> dict:
    """Measurements that catch broken exports. None of these is a judgement of quality."""
    px = np.asarray(img.convert("RGBA")).astype(float) / 255
    a = px[..., 3]
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    out = {"width": img.width, "height": img.height, "coverage": round(float((a > 0.02).mean()), 4),
           "peakAlpha": round(float(a.max()), 4), "meanAlpha": round(float(a.mean()), 4),
           "borderAlpha": round(float(border.max()), 4), "decodedBytesEstimate": img.width * img.height * 4}
    pm = px[..., :3] * a[..., None]
    if "u" in tiles:
        inner = np.abs(np.diff(pm, axis=1)).mean() + 1e-6
        out["seamRatioU"] = round(float(np.abs(pm[:, 0] - pm[:, -1]).mean() / inner), 3)
    if "v" in tiles:
        inner = np.abs(np.diff(pm, axis=0)).mean() + 1e-6
        out["seamRatioV"] = round(float(np.abs(pm[0] - pm[-1]).mean() / inner), 3)
    return out


def problems(m: dict, tiles: str = "") -> list[str]:
    out = []
    if m["peakAlpha"] < 0.05 or m["coverage"] < 0.001:
        out.append("The image is effectively empty.")
    if not tiles and m["borderAlpha"] > 0.04:
        out.append(f"Alpha reaches {m['borderAlpha']} at the border, so the sprite will show a cut edge.")
    for k in ("seamRatioU", "seamRatioV"):
        if m.get(k, 0) > 3:
            out.append(f"{k} is {m[k]}: the tile boundary is visibly harsher than the texture's own detail.")
    return out


def proof(img: Image.Image, label: str) -> Image.Image:
    """The texture over black, white, mid grey, and a checkerboard."""
    from PIL import ImageDraw
    n = 192
    im = img.convert("RGBA").resize((n, n), Image.LANCZOS)
    sheet = Image.new("RGB", (n * 4 + 40, n + 40), (32, 34, 40))
    chk = (np.indices((n, n)) // 16).sum(0) % 2 * 60 + 90
    backs = [Image.new("RGBA", (n, n), c) for c in ((0, 0, 0, 255), (255, 255, 255, 255), (119, 119, 119, 255))]
    backs.append(Image.fromarray(chk.astype(np.uint8)).convert("RGBA"))
    for i, b in enumerate(backs):
        b.alpha_composite(im)
        sheet.paste(b.convert("RGB"), (8 + i * (n + 8), 32))
    ImageDraw.Draw(sheet).text((10, 10), label, fill=(220, 224, 232))
    return sheet
