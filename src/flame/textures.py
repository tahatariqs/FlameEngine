"""Original procedural art. Recipes return float arrays: rgb (display-referred 0..1) and straight alpha 0..1.

Neutral recipes keep rgb white so Roblox can tint them; there is then no dark fringe under soft edges.
Everything is drawn at twice the target size and reduced in premultiplied space.
"""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from .rng import stream

SS = 2


_THREADS = ThreadPoolExecutor(4)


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
    gx, gy = np.cos(ang).ravel(), np.sin(ang).ravel()
    shape, u, v = u.shape, u.ravel(), v.ravel()
    out = np.empty(u.shape)

    def block(k):  # small pieces stay in the processor's cache, which is several times faster; the values are the same
        U, V = u[k], v[k]
        iu, iv = np.floor(U).astype(np.int64), np.floor(V).astype(np.int64)
        fu, fv = U - iu, V - iv
        su, sv = fu**3 * (fu * (fu * 6 - 15) + 10), fv**3 * (fv * (fv * 6 - 15) + 10)

        def corner(du, dv):
            j = (iv + dv) % pv * pu + (iu + du) % pu
            return gx[j] * (fu - du) + gy[j] * (fv - dv)

        top = corner(0, 0) * (1 - su) + corner(1, 0) * su
        bot = corner(0, 1) * (1 - su) + corner(1, 1) * su
        out[k] = (top * (1 - sv) + bot * sv) * 1.5

    ks = [slice(i, i + 32768) for i in range(0, len(u), 32768)]
    if len(ks) > 4:
        list(_THREADS.map(block, ks))
    else:
        for k in ks:
            block(k)
    return out.reshape(shape)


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
    """Bright pinpoint with a long quiet falloff. `spread` turns it into a broad even glow for lit air behind a subject."""
    x, y = grid(n)
    r = np.hypot(x, y)
    if p["spread"]:
        return white(np.exp(-((r / p["spread"]) ** 2.2)) * smoothstep(1.0, 0.6, r))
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


# --- painted surfaces, stone, creature and seal art -------------------------------------------------------------------
def _uv(n):
    a = (np.arange(n) + 0.5) / n
    return np.meshgrid(a, a)


def _warp(u, v, rng, k=(2, 3), amount=0.09):
    """Flow-like displacement that never tiles visibly: the silk is one picture, not a repeat."""
    a, b = fbm(u, v, k, rng, 4), fbm(u, v, (k[0] + 1, k[1] + 2), rng, 4)
    return u + amount * 0.6 * a, v + amount * b


def _strokes(u, v, rng, count, width, along=(0.10, 0.55), wander=0.05, edge=0.5):
    """Brush strokes that run mostly along U: tapered, bristled and broken. Returns coverage and a per-stroke tone."""
    cov, tone = np.zeros_like(u), np.zeros_like(u)
    U, V, C, T, lo, hi = u, v, cov, tone, v.min(1), v.max(1)
    slope = 0.12 * max(abs(u.min()), u.max()) + 0.13
    for _ in range(count):
        c0, half, cv = rng.uniform(-0.05, 1.05), rng.uniform(*along), rng.uniform(0.02, 0.98)
        w = width * rng.uniform(0.35, 1.6)
        f, ph, sl = rng.uniform(1, 3.5), rng.uniform(0, 6.28), rng.uniform(-0.12, 0.12)
        rows = np.nonzero((lo < cv + wander + slope + w) & (hi > cv - wander - slope - w))[0]  # only the rows it can touch
        if not len(rows):
            continue
        k = slice(rows[0], rows[-1] + 1)
        u, v, cov, tone = U[k], V[k], C[k], T[k]
        x = (u - c0) / half
        d = (v - (cv + wander * np.sin(6.283 * f * u + ph) + sl * (u - c0))) / (w * np.sqrt(np.clip(1 - x * x, 0.0, 1)) + 1e-5)
        m = np.abs(d) < 1
        if not m.any():
            continue
        br = 0.5 + 0.5 * np.sin(d[m] * rng.uniform(9, 26) + ph) * np.sin(x[m] * rng.uniform(5, 14))
        a = np.clip((1 - np.abs(d[m]) ** 3) * (0.35 + 0.9 * br), 0, 1) * smoothstep(1.0, edge, np.abs(x[m]))
        cov[m] = cov[m] + a * (1 - cov[m])
        tone[m] = tone[m] * (1 - a) + rng.random() * a
    return C, T


def painted_silk(n, rng, p):
    """One unrepeated painting for a whole sheet. A gold fork with a dot beside it marks a place you can follow."""
    u, v = _uv(n)
    uw, vw = _warp(u, v, rng, amount=p["swirl"])
    violet = p["palette"] == "violet"
    base = 0.5 + 0.5 * np.sin(2 * np.pi * (vw * p["bands"] + 0.8 * fbm(uw % 1, vw % 1, (2, 5), rng, 4)))
    if violet:
        rgb = ramp(base, [(0, (0.012, 0.008, 0.09)), (0.45, (0.06, 0.03, 0.36)), (0.8, (0.17, 0.09, 0.70)), (1, (0.34, 0.18, 0.88))])
        cols = [((0.46, 0.24, 0.98), 30, 0.009), ((0.10, 0.07, 0.58), 44, 0.013), ((0.02, 0.01, 0.07), 70, 0.0045)]
    else:
        rgb = ramp(base, [(0, (0.012, 0.018, 0.15)), (0.4, (0.045, 0.07, 0.42)), (0.75, (0.10, 0.17, 0.72)), (1, (0.16, 0.32, 0.88))])
        cols = [((0.10, 0.52, 0.92), 34, 0.022), ((0.38, 0.86, 1.0), 26, 0.012), ((0.24, 0.16, 0.78), 24, 0.024), ((0.008, 0.012, 0.10), 60, 0.006), ((0.80, 0.94, 1.0), 24, 0.0038)]
    for c, k, w in cols:
        cov, tone = _strokes(uw, vw, rng, k, w)
        cov = (cov * (0.55 + 0.45 * tone))[..., None]
        rgb = rgb * (1 - cov) + np.array(c) * cov
    if violet:  # broad warm bands that follow the length, each made of separate threads
        gold = np.zeros_like(u)
        for c, w in ((0.32, 0.105), (0.66, 0.048), (0.86, 0.022), (0.09, 0.016)):
            c = c + 0.05 * np.sin(6.283 * (1.3 * u + rng.random())) + 0.02 * np.sin(6.283 * (3.1 * u + rng.random()))
            d = (vw - c) / (w * (0.55 + 0.55 * np.sin(6.283 * (1.1 * u + rng.random())) ** 2))
            thread = 0.72 + 0.28 * np.sin(d * 13 + 3 * fbm(uw % 1, vw % 1, (4, 3), rng, 3))
            gold = np.maximum(gold, np.exp(-d * d) * np.clip(thread, 0.12, 1))
        tint = ramp(gold, [(0, (0.72, 0.22, 0.16)), (0.45, (0.95, 0.52, 0.10)), (1, (1.0, 0.86, 0.42))])
        k = smoothstep(0.12, 0.55, gold)[..., None]
        rgb = rgb * (1 - k) + tint * k
        thin, _ = _strokes(uw, vw, rng, 30, 0.0022, (0.2, 0.7), 0.03)
        rgb = rgb * (1 - thin[..., None]) + np.array((1.0, 0.50, 0.42)) * thin[..., None]
    else:  # gold leaf: veins with flakes shed around them
        vein = np.zeros_like(u)
        for _ in range(7):
            c, f, ph = rng.uniform(0.08, 0.92), rng.uniform(0.8, 2.2), rng.uniform(0, 6.28)
            d = np.abs(vw - (c + 0.09 * np.sin(6.283 * f * uw + ph)))
            gate = smoothstep(0.1, 0.7, 0.5 + 0.5 * np.sin(6.283 * (rng.uniform(1, 2.6) * u) + ph * 2))
            vein = np.maximum(vein, gate * np.exp(-(d / rng.uniform(0.0016, 0.0042)) ** 2))
            flakes = (fbm(u, v, (40, 40), rng, 2) > 0.30) * np.exp(-(d / 0.03) ** 2) * gate
            vein = np.maximum(vein, flakes * 0.9)
        rgb = rgb * (1 - vein[..., None]) + np.array((1.0, 0.80, 0.42)) * vein[..., None]
    for k in range(int(p["stars"])):
        cx, cy, r = rng.random(), rng.random(), rng.uniform(0.0009, 0.0026)
        j, i = int(cx * n), int(cy * n)
        b = int(r * 5 * n) + 2
        w = (slice(max(0, i - b), i + b), slice(max(0, j - b), j + b))
        s = np.exp(-(((u[w] - cx) ** 2 + (v[w] - cy) ** 2) / (r * r)))[..., None] * rng.uniform(0.5, 1)
        rgb[w] = rgb[w] * (1 - s) + np.array((1.0, 0.95, 0.86)) * s
    # the landmark: one gold stroke that forks in two, and a dot beside it, fixed in rest coordinates
    fx, fy, k = p["forkU"], p["forkV"], p["forkSize"]
    asp = p["aspect"]
    mark = np.full_like(u, 9.0)
    X, Y = (u - fx) * asp, v - fy
    for pts, w0, w1 in ((((-1.05, 0.62), (-0.55, 0.42), (0.0, 0.0)), 0.05, 0.14), (((0.0, 0.0), (0.45, -0.42), (1.15, -0.58)), 0.13, 0.015), (((0.0, 0.0), (0.55, 0.10), (1.05, 0.42)), 0.12, 0.015)):
        for i in range(24):
            q = lambda t: tuple((1 - t) ** 2 * pts[0][j] + 2 * t * (1 - t) * pts[1][j] + t * t * pts[2][j] for j in (0, 1))
            m = q(i / 24), q((i + 1) / 24)
            d, _ = segment_distance(X, Y, tuple(c * k for c in m[0]), tuple(c * k for c in m[1]))
            mark = np.minimum(mark, d - k * (w0 + (w1 - w0) * i / 24))
    mark = np.minimum(mark, np.hypot(X - 0.95 * k, Y + 0.10 * k) - 0.15 * k)
    halo = smoothstep(0.16 * k, 0.02 * k, mark)[..., None] * 0.8
    ink = smoothstep(0.012 * k, -0.012 * k, mark)[..., None]
    rgb = rgb * (1 - halo)
    rgb = rgb * (1 - ink) + np.array((1.0, 0.82, 0.36)) * ink
    # a ragged, never straight border
    e = np.minimum(np.minimum(u, 1 - u) * asp * 0.5, np.minimum(v, 1 - v)) - 0.012 - 0.018 * (0.5 + 0.5 * fbm(u, v, (24, 14), rng, 3)) - 0.02 * p["ragged"] * np.clip(fbm(u, v, (9, 5), rng, 4), 0, 1)
    return np.clip(rgb, 0, 1), smoothstep(-0.002, 0.004, e)


def flow_light(n, rng, p):
    """The moving part: separate fine streaks of light with sparks between them. Tiles along U only."""
    u, v = _uv(n)
    w = 0.04 * np.sin(2 * np.pi * (u + 0.3)) + 0.02 * np.sin(2 * np.pi * (3 * u + 0.1)) + 0.03 * fbm(u, v, (3, 4), rng, 3)
    a = np.zeros_like(u)
    for i in range(int(p["lines"])):
        c, k, ph, w0 = rng.uniform(0.04, 0.96), int(rng.integers(1, 4)), rng.random(), rng.uniform(0.0011, 0.0036)
        d = np.abs(v + w - (c + 0.03 * np.sin(2 * np.pi * (k * u + ph))))
        x = (u * int(rng.integers(1, 3)) + ph) % 1.0  # a comet: sharp head, long fading tail
        gate = np.where(x < 0.62, (x / 0.62) ** 2.4, np.clip(1 - (x - 0.62) / 0.02, 0, 1))
        a = np.maximum(a, gate * (np.exp(-(d / w0) ** 2) + 0.20 * np.exp(-(d / (w0 * 5)) ** 2)))
    for _ in range(int(p["sparks"])):
        cx, cy, r = rng.random(), rng.uniform(0.05, 0.95), rng.uniform(0.0014, 0.0035)
        d2 = (np.minimum(np.abs(u - cx), 1 - np.abs(u - cx))) ** 2 + (v - cy) ** 2
        a = np.maximum(a, np.exp(-d2 / (r * r)))
    return white(np.clip(a, 0, 1) * smoothstep(0, 0.02, v) * smoothstep(1, 0.98, v))


def crater_map(n, rng, p):
    """A world seen whole: broad seas of tone, chains of pits with lit lips, and long dry scars. U wraps."""
    u, v = _uv(n)
    lon, lat = u * 2 * np.pi, (v - 0.5) * np.pi
    D = np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], -1)
    broad, mid = fbm(u, v, (3, 3), rng, 5), fbm(u, v, (9, 6), rng, 5, ridged=True)
    streak = fbm((u * 1.0 + 0.35 * v) % 1, v, (2, 11), rng, 5)
    pock = fbm(u, v, (34, 20), rng, 4, ridged=True)
    h = 0.54 + 0.42 * broad + 0.26 * streak + 0.16 * mid - 0.10 * smoothstep(0.62, 0.95, pock)
    k = int(p["craters"])
    for i in range(k):
        c = rng.normal(size=3)
        c /= np.linalg.norm(c)
        r = 0.022 + 0.13 * rng.random() ** 4
        at = np.arcsin(np.clip(c[1], -1, 1)) / np.pi + 0.5  # only the rows it can reach
        rows = slice(max(0, int((at - 0.6 * r) * n) - 2), int((at + 0.6 * r) * n) + 3)
        d = np.sqrt(np.maximum(0, 2 - 2 * (D[rows] @ c))) / r
        m = np.zeros(h.shape, bool)
        m[rows] = near = d < 1.7
        if not near.any():
            continue
        side = ((D[m] - c) @ np.array((0.45, 0.72, 0.52))) / r
        q = d[near]
        h[m] += np.where(q < 1, -0.24 + 0.10 * q**2 - 0.30 * side * smoothstep(0.45, 1.0, q), 0) + 0.34 * np.exp(-(((q - 1.03) / 0.09) ** 2)) * (0.55 + 0.6 * np.clip(side, -0.6, 1)) - 0.05 * np.exp(-(((q - 1.3) / 0.2) ** 2))
    scar = np.zeros_like(u)
    for _ in range(26):  # long thin cracks
        a, b = rng.normal(size=3), rng.normal(size=3)
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        nn = np.cross(a, b)
        nn /= np.linalg.norm(nn)
        d = np.abs(D @ nn + 0.05 * fbm(u, v, (12, 8), rng, 4))
        scar = np.maximum(scar, np.exp(-(d / 0.004) ** 2) * smoothstep(0.3, 0.75, D @ ((a + b) / np.linalg.norm(a + b))))
    rgb = ramp(np.clip(h, 0, 1), [(0, (0.035, 0.0, 0.008)), (0.32, (0.22, 0.005, 0.015)), (0.6, (0.62, 0.02, 0.04)), (0.84, (0.93, 0.09, 0.09)), (1, (1.0, 0.36, 0.30))])
    rgb = rgb * (1 - 0.75 * scar[..., None]) + np.array((1.0, 0.25, 0.35)) * 0.55 * scar[..., None]
    return np.clip(rgb, 0, 1), np.ones_like(u)


def cut_marble(n, rng, p):
    """The inside of a cut world: pale layered crystal with darker drag marks and a bright irregular rind."""
    x, y = grid(n)
    u, v = _uv(n)
    r = np.hypot(x, y)
    w = fbm(u, v, (4, 4), rng, 5)
    grain = fbm((u + 0.2 * v) % 1, v, (9, 3), rng, 6)
    vein = fbm(u, v, (5, 5), rng, 5, ridged=True)
    fine = fbm(u, v, (17, 17), rng, 4, ridged=True)
    drag = fbm((0.5 + 0.5 * x * 0.8 + 0.3 * y) % 1, (0.5 - 0.15 * x + 0.4 * y) % 1, (14, 3), rng, 5)  # the direction the cut was pulled
    edge = p["rind"]
    val = 0.40 + 0.36 * grain + 0.30 * w + 0.42 * (drag - 0.4) + edge * 0.30 * smoothstep(0.62, 1.0, r + 0.30 * (w - 0.5)) + (1 - edge) * 0.62
    rgb = ramp(np.clip(val, 0, 1), [(0, (0.26, 0.0, 0.05)), (0.35, (0.66, 0.02, 0.13)), (0.62, (0.95, 0.16, 0.34)), (0.85, (1.0, 0.52, 0.70)), (1, (1.0, 0.86, 0.92))])
    crack = np.clip(smoothstep(0.62, 0.86, vein) + 0.45 * smoothstep(0.60, 0.85, fine), 0, 1)[..., None]
    rgb = rgb * (1 - 0.72 * crack) + np.array((0.42, 0.0, 0.12)) * 0.72 * crack
    pit = smoothstep(0.34, 0.5, fbm(u, v, (26, 26), rng, 3))[..., None]
    rgb = rgb + (1 - rgb) * 0.16 * pit
    rim = edge * smoothstep(0.93 + 0.07 * (fine - 0.5) + 0.07 * (w - 0.5), 0.975, r)[..., None]
    rgb = rgb * (1 - rim) + np.array((1.0, 0.74, 0.88)) * rim
    return np.clip(rgb, 0, 1), np.ones_like(u)


def gem_facet(n, rng, p):
    """One cut face: a fan of inner planes that each run from dark to bright, hairline joins and a thin broken bevel."""
    u, v = _uv(n)
    y = 0.98 - v
    d = np.minimum(np.minimum(y / 0.96, ((u - 0.02) * 2 - y) / 2.24), ((0.98 - u) * 2 - y) / 2.24)
    w = fbm(u, v, (5, 5), rng, 4)
    cell, line = np.zeros_like(u), np.zeros_like(u)
    for k in range(int(p["planes"])):  # planes meet near a few inner points, so the pieces read as triangles and not stripes
        cx, cy = 0.5 + 0.20 * math.cos(2.4 * (k % 3)), 0.6 + 0.20 * math.sin(2.4 * (k % 3))
        a = math.pi * (k * 0.381966 + rng.uniform(-0.04, 0.04))
        s = (u - cx) * math.cos(a) + (v - cy) * math.sin(a) - rng.uniform(-0.05, 0.05)
        cell = cell * 2.13 + (s > 0)
        line = np.maximum(line, np.exp(-(s / 0.0028) ** 2) * rng.uniform(0.15, 0.8) * smoothstep(-0.25, 0.2, fbm(u, v, (5, 5), rng, 2)))
    h1 = np.modf(np.abs(np.sin(cell * 12.9898 + 4.1) * 43758.5453))[0]
    h2 = np.modf(np.abs(np.sin(cell * 78.233 + 1.7) * 24634.6345))[0]
    ramp_ = 0.5 + 0.9 * ((u - 0.5) * np.cos(6.283 * h2) + (v - 0.6) * np.sin(6.283 * h2))
    val = 0.04 + (0.16 + 0.74 * h1 ** 1.5) * np.clip(ramp_, 0, 1) ** 1.6 + 0.07 * (w - 0.5)
    val = np.maximum(val, 0.72 * line)
    bevel = smoothstep(0.013 + 0.007 * w, 0.004, d) * smoothstep(-0.012, 0.0, d + 0.012) * (0.45 + 0.6 * smoothstep(-0.4, 0.4, fbm(u, v, (9, 9), rng, 3)))
    x = np.clip(val, 0, 1) * (1 - bevel) + bevel
    return ramp(x, [(0, (0.015, 0.04, 0.025)), (0.28, (0.13, 0.26, 0.18)), (0.55, (0.42, 0.62, 0.48)), (0.8, (0.80, 0.96, 0.84)), (1, (1, 1, 1))]), np.ones_like(u)


def hide_scales(n, rng, p):
    """Overlapping plates in rows with worn edges. U runs along the body and tiles."""
    u, v = _uv(n)
    rows, cols = int(p["rows"]), int(p["columns"])
    q = v * rows
    r = np.floor(q)
    x = (u * cols + 0.25 + 0.5 * (r % 2)) % cols
    i, f, g = np.floor(x), x % 1, q % 1
    edge = np.hypot((f - 0.95) * 0.9, (g - 0.5) * 1.25)
    tone = np.sin(i * 12.99 + r * 78.2) * 0.5 + 0.5
    lip = smoothstep(0.66, 0.78, edge) * smoothstep(1.02, 0.84, edge)
    w = fbm(u, v, (6, 6), rng, 4)
    under = smoothstep(0.45, 0.0, f)  # the shadow each plate takes from the one in front of it
    ridge = smoothstep(0.10, 0.0, np.abs(g - 0.5)) * smoothstep(0.15, 0.8, f)
    val = 0.34 + 0.12 * tone + 0.14 * w - 0.30 * under + 0.62 * lip + 0.16 * ridge
    val = val * (1 - 0.6 * smoothstep(0.42, 0.5, np.abs(g - 0.5)))
    return ramp(np.clip(val, 0, 1), [(0, (0.05, 0.06, 0.10)), (0.4, (0.30, 0.34, 0.46)), (0.75, (0.66, 0.78, 0.92)), (1, (0.90, 1, 1))]), np.ones_like(u)


def splash_sheet(n, rng, p):
    """Torn water standing up from its base (bottom): a few heavy pointed crests, bright at the lip, with holes and thrown drops."""
    u, v = _uv(n)
    h = 1 - v
    lean = (u + 0.07 * h * h) % 1
    lip = np.zeros_like(u)
    for _ in range(int(p["crests"])):  # each crest is a leaning triangle, so the outline is jagged and never a row of grass
        c, w, tall, tilt = rng.random(), rng.uniform(0.05, 0.17), rng.uniform(0.30, 0.95) ** 1.35, rng.uniform(-0.16, 0.16)
        d = (lean - c - tilt * h + 0.5) % 1 - 0.5
        lip = np.maximum(lip, tall * np.sin(np.pi / 2 * np.clip(1 - np.abs(d) / w, 0, 1)) ** 0.8)
    base = 0.30 + 0.12 * fbm(lean, v * 0 + 0.5, (6, 1), rng, 3)
    tear = fbm(lean, v, (13, 5), rng, 5)
    fingers = fbm(lean, v * 0.4, (26, 3), rng, 4)
    lip = np.maximum(lip, base) + 0.10 * tear + 0.16 * fingers * smoothstep(0.2, 0.5, lip)
    a = smoothstep(0.0, 0.018, lip - h)
    holes = fbm(lean, v, (9, 5), rng, 5)
    a *= 1 - smoothstep(0.22, 0.70, h) * smoothstep(0.10, 0.16, holes) * smoothstep(0.03, 0.10, lip - h)
    froth = smoothstep(0.24, 0.0, h + 0.18 * tear)
    edge = smoothstep(0.17, 0.02, lip - h)
    facet = 0.5 + 0.5 * fbm(lean + 0.03 * tear, v, (22, 3), rng, 5)  # long soft streaks: falling water, not cut ice
    vein = smoothstep(0.70, 0.90, fbm(lean, v, (15, 6), rng, 4, ridged=True))
    drops = np.zeros_like(u)
    for _ in range(260):
        cx, cy, r = rng.random(), rng.uniform(0.03, 0.70), rng.uniform(0.0015, 0.0065)
        dx = np.minimum(np.abs(u[0] - cx), 1 - np.abs(u[0] - cx))
        rows, cols = np.nonzero(np.abs(v[:, 0] - cy) < 1.7 * r)[0], np.nonzero(dx < 1.2 * r)[0]  # a drop only touches its own patch
        if len(rows) and len(cols):
            at = np.ix_(rows, cols)
            drops[at] = np.maximum(drops[at], smoothstep(1.1, 0.6, np.hypot(dx[cols] / r, (v[at] - cy) / (r * 1.5))))
    rag = fbm(u, v, (30, 16), rng, 4)
    edge = smoothstep(0.15 + 0.16 * rag, 0.01, lip - h)
    streak = smoothstep(0.58, 0.80, fbm(lean + 0.02 * tear, v, (34, 4), rng, 5))
    val = np.clip(0.10 + 0.30 * facet + 0.10 * h + 0.80 * edge + 0.42 * streak + 0.40 * vein + 0.75 * froth, 0, 1)
    rgb = ramp(np.maximum(val, drops), [(0, (0.01, 0.10, 0.20)), (0.30, (0.02, 0.26, 0.40)), (0.52, (0.08, 0.52, 0.64)), (0.70, (0.52, 0.88, 0.92)), (0.84, (0.92, 1.0, 1.0)), (1, (1.0, 1.0, 1.0))])
    return rgb, np.clip(np.maximum(a, drops), 0, 1) * smoothstep(1.0, 0.95, v)


def fin_membrane(n, rng, p):
    """A swept fin: U root to tip, V across. Pale ribs fan out over a skin that goes from deep blue at the root to cyan at the torn edge."""
    u, v = _uv(n)
    w = 0.03 * fbm(u, v, (3, 3), rng, 4)
    rib = np.abs(((v + w + 0.10 * u * (v - 0.5)) * p["ribs"]) % 1 - 0.5) * 2
    line = smoothstep(0.80, 0.97, rib)
    stria = 0.5 + 0.5 * fbm(u, v, (3, 40), rng, 3)
    val = np.clip(0.10 + 0.62 * u + 0.22 * stria + 0.25 * v * u, 0, 1)
    rgb = ramp(val, [(0, (0.02, 0.12, 0.42)), (0.35, (0.03, 0.32, 0.74)), (0.68, (0.10, 0.68, 0.92)), (1, (0.62, 0.97, 1.0))])
    rgb = rgb + (np.array((0.72, 0.96, 1.0)) - rgb) * (line * 0.55)[..., None]
    rgb = rgb * (1 - 0.45 * smoothstep(0.12, 0.0, np.minimum(v, 1 - v)))[..., None]
    return rgb, np.ones_like(u)


def belly_plates(n, rng, p):
    """Overlapping ivory plates. U runs along the body and tiles, V goes round it; each plate is lit at its front and dark where the next one covers it."""
    u, v = _uv(n)
    q = u * p["plates"] + 0.55 * (2 * v - 1) ** 2 + 0.05 * fbm(u, v, (6, 3), rng, 3)
    f = q % 1
    shade = 0.62 + 0.38 * smoothstep(0.0, 0.55, f) - 0.10 * smoothstep(0.7, 1.0, f)
    seam = smoothstep(0.07, 0.015, np.minimum(f, 1 - f))
    grain = fbm(u, v, (10, 12), rng, 4)
    rgb = np.array((0.95, 0.93, 0.86)) * (shade + 0.07 * grain)[..., None]
    side = smoothstep(0.30, 0.5, np.abs(v - 0.5))[..., None]
    rgb = rgb * (1 - 0.28 * side) + np.array((0.30, 0.42, 0.62)) * 0.28 * side
    return rgb * (1 - 0.72 * seam)[..., None] + np.array((0.05, 0.08, 0.20)) * (0.72 * seam)[..., None], np.ones_like(u)


def armor_leaf(n, rng, p):
    """One armour leaf, painted in flat steps. U runs base to tip, V from the shaded edge (0) to the edge that faces up (1)."""
    u, v = _uv(n)
    f = fbm(u, v, (5, 34), rng, 3)
    w = v + 0.030 * fbm(u, v, (6, 3), rng, 3)
    up = smoothstep(0.497, 0.503, w)
    lit = np.clip(0.30 + 0.9 * (w - 0.5) + 0.30 * f + 0.25 * u, 0, 1)
    step = smoothstep(0.38, 0.41, lit) * 0.5 + smoothstep(0.62, 0.65, lit) * 0.5
    low = smoothstep(0.10, 0.14, 0.24 - w + 0.20 * f)
    a, b, c, d = (np.array(x) for x in ((0.105, 0.125, 0.33), (0.20, 0.24, 0.55), (0.040, 0.050, 0.165), (0.065, 0.080, 0.25)))
    rgb = (a + (b - a) * step[..., None]) * up[..., None] + (c + (d - c) * low[..., None]) * (1 - up)[..., None]
    edge = smoothstep(0.86, 0.885, w) * smoothstep(0.975, 0.955, v) * smoothstep(-0.25, 0.15, f + 0.3 * u)
    rgb = rgb + (np.array((0.46, 0.54, 0.92)) - rgb) * (0.75 * edge)[..., None]
    rgb = rgb * (0.42 + 0.58 * smoothstep(0.02, 0.24, u + 0.05 * f))[..., None]
    ink = np.maximum(smoothstep(0.050, 0.030, np.minimum(v, 1 - v)), 0.8 * smoothstep(0.012, 0.004, np.abs(w - 0.5)))
    return rgb * (1 - 0.90 * ink)[..., None], np.ones_like(u)


def feather_fin(n, rng, p):
    """A banded fin. U runs root to tip, V from the leading edge (0) to the trailing edge (1); each band has a torn, painted border."""
    u, v = _uv(n)
    k = int(p["bands"])
    x = v * k * 0.93 + 0.35 * fbm(u, v, (9, 3), rng, 4) + 0.10 * fbm(u, v, (30, 6), rng, 2) - 0.35 * u
    i = np.clip(np.floor(x), 0, k - 1)
    f = x - i
    q = (i + 0.40 * smoothstep(0.55, 0.62, f)) / max(1, k - 1)
    rgb = ramp(np.clip(q, 0, 1), [(0, (0.34, 0.90, 0.95)), (0.22, (0.13, 0.62, 0.88)), (0.48, (0.05, 0.33, 0.74)), (0.74, (0.025, 0.16, 0.50)), (1, (0.012, 0.06, 0.26))])
    rgb = rgb * (0.88 + 0.16 * smoothstep(-0.1, 0.1, fbm(u, v, (4, 46), rng, 3)))[..., None]
    rgb = rgb + (np.array((0.80, 1.0, 1.0)) - rgb) * (0.55 * smoothstep(0.10, 0.02, np.abs(f - 0.06)) * (x > 0.5))[..., None]
    rgb = rgb * (0.45 + 0.55 * smoothstep(0.0, 0.18, u))[..., None]
    ink = np.maximum(smoothstep(0.035, 0.018, v), smoothstep(0.965, 0.985, v))
    return rgb * (1 - 0.92 * ink)[..., None], np.ones_like(u)


def plate_band(n, rng, p):
    """One pale belly plate. U tiles from the front of a plate to the back edge that laps over the next, V goes round the body."""
    u, v = _uv(n)
    f = fbm(u, v, (3, 20), rng, 4)
    t = np.clip(0.30 + 0.75 * smoothstep(0.02, 0.85, u) + 0.22 * f - 1.2 * np.maximum(np.abs(v - 0.5) - 0.28, 0), 0, 1)
    q = smoothstep(0.30, 0.33, t) * 0.34 + smoothstep(0.52, 0.55, t) * 0.33 + smoothstep(0.78, 0.81, t) * 0.33
    rgb = ramp(q, [(0, (0.44, 0.44, 0.58)), (0.34, (0.68, 0.66, 0.72)), (0.67, (0.86, 0.83, 0.82)), (1, (0.98, 0.95, 0.91))])
    seam = np.maximum(smoothstep(0.982, 0.992, u), smoothstep(0.03, 0.0, u) * 0.8)
    return rgb * (1 - 0.88 * seam)[..., None], np.ones_like(u)


def brush_swoosh(n, rng, p):
    """A hand-painted wake: solid leading edge, splitting bristles, a torn tail. U is newest (1) to oldest (0)."""
    u, v = _uv(n)
    w = 0.10 * fbm(u, v, (2, 2), rng, 4)
    vv = v + w * (1 - u)
    a = np.zeros_like(u)
    reach = 0.07 + float(np.abs(w).max())
    for _ in range(int(p["bristles"])):
        c, ln = rng.uniform(0.05, 0.95), rng.uniform(0.35, 1.0)
        k = rng.uniform(0.004, 0.030)
        bend, level = rng.uniform(-1, 1), rng.uniform(0.35, 1)
        rows, cols = np.nonzero(np.abs(v[:, 0] - c) < reach + 6.5 * k)[0], np.nonzero(1 - u[0] < ln)[0]  # past this a bristle is invisible
        if len(rows) and len(cols):
            at = np.s_[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
            x = (1 - u[at]) / ln
            d = np.abs(vv[at] - (c + 0.07 * bend * (1 - u[at]) ** 2)) / (k * np.clip(1.05 - x, 0.02, 1) ** 0.6)
            a[at] = np.maximum(a[at], np.exp(-d * d) * smoothstep(1.0, 0.7, x) * level)
    body = smoothstep(0.35, 0.0, np.abs(vv - 0.52)) * smoothstep(0.35, 1.0, u) * (0.45 + 0.6 * fbm(u, v, (2, 14), rng, 4))
    a = np.clip(np.maximum(a, body), 0, 1)
    hot = np.clip(a * 1.1 - 0.35, 0, 1)
    rgb = np.dstack([0.55 + 0.45 * hot, 0.80 + 0.20 * hot, np.ones_like(u)]) if p["cool"] else np.dstack([np.ones_like(u)] * 3)
    # The front fade is at least a few pixels wide, so small sizes have no cut edge.
    return rgb, a * smoothstep(0, 0.10, u) * smoothstep(1, 1 - max(0.015, 5 * SS / n), u) * smoothstep(0, 0.05, v) * smoothstep(1, 0.95, v)


def arcane_seal(n, rng, p):
    """Drawn metalwork for a great seal: rings with gaps, spoked stars, diamonds and small glyph strokes. Lines glow, the rest is clear."""
    x, y = grid(n)
    r = np.hypot(x, y)
    th = np.arctan2(y, x)
    a, px = np.zeros_like(x), 2.2 / n
    hot = np.zeros_like(x)

    def ring(rad, w, gaps=0, duty=1.0, ph=0.0, level=1.0):
        nonlocal a
        s = smoothstep(w / 2 + px, w / 2 - px, np.abs(r - rad))
        if gaps:
            f = ((th / (2 * np.pi) * gaps + ph) % 1)
            s = s * smoothstep(0, 0.012, f) * smoothstep(duty, duty - 0.012, f)
        a = np.maximum(a, s * level)

    def poly(sides, step, rad, w, rot=0.0, level=1.0):
        nonlocal a
        P = [(rad * math.cos(2 * math.pi * i / sides + rot), rad * math.sin(2 * math.pi * i / sides + rot)) for i in range(sides)]
        for i in range(sides):
            d, _ = segment_distance(x, y, P[i], P[(i + step) % sides])
            a = np.maximum(a, smoothstep(w / 2 + px, w / 2 - px, d) * level)

    def spin(k, ph=0.0):  # fold the plane into one of k sectors
        t = (th + ph) % (2 * math.pi / k) - math.pi / k
        return r * np.cos(t), r * np.sin(t)
    lo, hi = p["inner"], p["outer"]
    m = int(p["motifs"])
    L = lambda f: lo + (hi - lo) * f
    if p["style"] == "band":
        ring(hi, 0.012)
        ring(hi - 0.022, 0.004)
        ring(L(0.72), 0.008, m, 0.86)
        ring(L(0.10), 0.010)
        ring(L(0.04), 0.004, m * 2, 0.7)
        cx, cy = spin(m)
        mid = L(0.42)
        dia = np.abs(cx - mid) / 1.25 + np.abs(cy)
        k = (hi - lo) * 0.30
        for q, w in ((k, 0.010), (k * 0.62, 0.006)):
            a = np.maximum(a, smoothstep(w / 2 + px, w / 2 - px, np.abs(dia - q)))
        a = np.maximum(a, smoothstep(k * 0.26 + px, k * 0.26 - px, dia))
        hot = np.maximum(hot, smoothstep(k * 0.26 + px, k * 0.26 - px, dia))
        cx, cy = spin(m, math.pi / m)
        tri = np.maximum(np.abs(cy) * 1.9 + (cx - L(0.86)), L(0.18) - cx)
        a = np.maximum(a, smoothstep(0.005 + px, 0.005 - px, np.abs(tri)))
        tri2 = np.maximum(np.abs(cy) * 2.2 + (cx - L(0.62)), L(0.26) - cx)
        a = np.maximum(a, smoothstep(0.003 + px, 0.003 - px, np.abs(tri2)))
        # small strokes that read as writing between the outer rings
        g = m * 6
        f = th / (2 * np.pi) * g
        i, f = np.floor(f), f % 1
        z = (r - L(0.76)) / max(1e-6, (hi - 0.03 - L(0.76)))
        code = lambda s: np.modf(np.abs(np.sin(i * 12.9898 + s) * 43758.5))[0]
        gl = np.zeros_like(x)
        for s in range(3):
            c, t0, t1 = 0.22 + 0.27 * s, code(s) * 0.45, 0.55 + 0.45 * code(s + 5)
            gl = np.maximum(gl, (np.abs(f - c) < 0.055) * (z > t0) * (z < t1) * (code(s + 9) > 0.2))
        gl = np.maximum(gl, (np.abs(z - 0.2 - 0.6 * code(20)) < 0.07) * (f > 0.16) * (f < 0.84) * (code(21) > 0.35))
        a = np.maximum(a, gl * 0.85)
    elif p["style"] == "dial":  # a thin hoop with long unequal needles
        ring(hi * 0.76, 0.010)
        ring(hi * 0.70, 0.003, m, 0.8)
        for i in range(m):
            t = 2 * math.pi * i / m + rng.uniform(-0.05, 0.05)
            big = 1.0 if i % 3 == 0 else rng.uniform(0.35, 0.7)
            q0, q1 = hi * (0.76 - 0.13 * big), hi * (0.76 + 0.23 * big)
            c, s = r * np.cos(th - t), np.abs(r * np.sin(th - t))
            half = 0.013 * big * np.clip(np.minimum((c - q0) / (hi * 0.10), (q1 - c) / (hi * 0.18)), 0, 1)
            a = np.maximum(a, smoothstep(half + px, half - px, s) * (c > q0) * (c < q1) * np.clip(np.cos(th - t) * 99, 0, 1))
    else:  # "star": the spoked inner figure
        ring(hi, 0.014)
        ring(hi - 0.03, 0.005, 24, 0.8)
        poly(m, max(2, m // 3), hi * 0.965, 0.011, 0.2)
        poly(m, max(2, m // 2 - 1), hi * 0.80, 0.007, 0.2 + math.pi / m, 0.9)
        poly(4, 1, hi * 0.52, 0.010, 0.3)
        poly(4, 1, hi * 0.52, 0.010, 0.3 + math.pi / 4)
        ring(hi * 0.56, 0.008, m, 0.84)
        ring(hi * 0.30, 0.012)
        ring(hi * 0.25, 0.004)
        cx, cy = spin(m, 0.2)
        a = np.maximum(a, smoothstep(0.0035 + px, 0.0035 - px, np.abs(cy)) * (cx > hi * 0.30) * (cx < hi * 0.56))
        dia = np.abs(cx - hi * 0.68) / 1.4 + np.abs(cy)
        a = np.maximum(a, smoothstep(0.034 + px, 0.034 - px, dia) * (dia > 0.016))
        hot = np.maximum(hot, smoothstep(0.012 + px, 0.012 - px, dia))
        a = np.maximum(a, hot)
    wear = 0.72 + 0.28 * smoothstep(-0.3, 0.2, fbm((x + 1) / 2, (y + 1) / 2, (9, 9), rng, 4))
    a = a * wear * smoothstep(0.995, 0.98, r)
    haze = np.exp(-((r - (lo + hi) / 2) / max(0.05, (hi - lo) * 0.6)) ** 2) * p["haze"] * (r < 0.985)
    rgb = np.stack([np.ones_like(x), 0.72 + 0.28 * hot, 0.34 + 0.6 * hot], -1)
    return rgb, np.clip(np.maximum(a, haze * smoothstep(0.98, 0.9, r)), 0, 1)


def crescent_slash(n, rng, p):
    """One great stroke: a hot thick belly, needle ends, a sharp leading edge and torn bristles behind it."""
    u, v = _uv(n)
    x = (u - 0.5) * 2 / 0.96
    k = np.clip(1 - np.abs(x) ** 2.2, 0, 1)
    lead = 0.20 + 0.42 * x**2
    d = v - lead  # positive is behind the edge
    w = 0.02 + 0.17 * k**1.1
    core = smoothstep(-0.006, 0.004, d) * smoothstep(1.0, 0.5, d / w)
    tail = np.zeros_like(u)
    for _ in range(42):
        c, h, ln = rng.uniform(-0.8, 0.8), rng.uniform(0.10, 0.45), rng.uniform(1.2, 3.0)
        g = d / w / ln
        tail = np.maximum(tail, np.exp(-(((x - c - 0.25 * (g - 0.3)) / h) ** 2) * 6) * np.clip(1 - g, 0, 1) ** 1.5 * (d > 0) * (0.35 + 0.65 * (np.sin(x * rng.uniform(40, 120) + g * 7) > -0.1)))
    a = np.clip(np.maximum(core, tail * 0.75) * smoothstep(0.0, 0.02, k), 0, 1)
    hot = np.clip(core * smoothstep(1.0, 0.25, d / w), 0, 1)[..., None]
    rgb = np.array((1.0, 0.16, 0.42)) * (1 - hot) + np.array((1.0, 0.98, 0.98)) * hot
    return rgb, a * smoothstep(1.0, 0.97, np.abs((u - 0.5) * 2)) * smoothstep(0.98, 0.9, v)


def ember_fleck(n, rng, p):
    """A four-point glint: tight core, thin unequal rays."""
    x, y = grid(n)
    r = np.hypot(x, y)
    a = np.exp(-(r / 0.09) ** 2) + 0.30 * np.exp(-(r / 0.22) ** 2)
    a += np.exp(-(np.abs(y) / 0.018) ** 1.3) * np.clip(1 - np.abs(x) / 0.92, 0, 1) ** 2.2 + np.exp(-(np.abs(x) / 0.014) ** 1.3) * np.clip(1 - np.abs(y) / 0.70, 0, 1) ** 2.2
    return white(np.clip(a, 0, 1) * smoothstep(1.0, 0.8, r))


def light_shaft(n, rng, p):
    """A tall column of energy: V runs up it. Bright ragged threads inside a soft sleeve."""
    u, v = _uv(n)
    x = (u - 0.5) * 2
    w = 0.10 * fbm(u, v, (2, 5), rng, 4)
    a = 0.9 * np.exp(-((x + w * 0.4) / p["core"]) ** 2) + 0.38 * np.exp(-(x / (p["core"] * 2.6)) ** 2)
    for _ in range(16):
        c, k, ph = rng.normal(0, 0.28), int(rng.integers(1, 4)), rng.random()
        a += 0.5 * np.exp(-(((x - c - 0.10 * np.sin(2 * np.pi * (k * v + ph))) / 0.014) ** 2)) * np.clip(np.sin(2 * np.pi * (v * int(rng.integers(1, 4)) + ph)), 0, 1)
    return white(np.clip(a, 0, 1) * smoothstep(1.0, 0.72, np.abs(x)))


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
    "radial-glow": (radial_glow, {"spread": (0, 0, 1)}, "", SPARK),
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
    "painted-silk": (painted_silk, {"palette": ("violet", ["violet", "ultramarine"]), "bands": (3.2, 0.5, 12), "swirl": (0.10, 0, 0.5), "stars": (70, 0, 400), "forkU": (0.55, 0, 1), "forkV": (0.42, 0, 1), "forkSize": (0.085, 0.01, 0.4),
                                    "aspect": (2.4, 0.3, 8), "ragged": (1.0, 0, 3)}, "solid", ""),
    "flow-light": (flow_light, {"lines": (26, 0, 120), "sparks": (40, 0, 200)}, "u", ""),
    "crater-map": (crater_map, {"craters": (150, 0, 400)}, "solid", ""),
    "cut-marble": (cut_marble, {"rind": (1.0, 0, 1)}, "solid", ""),
    "gem-facet": (gem_facet, {"planes": (9, 0, 30)}, "solid", ""),
    "hide-scales": (hide_scales, {"rows": (18, 2, 60), "columns": (16, 2, 60)}, "solid-u", ""),
    "splash-sheet": (splash_sheet, {"crests": (19, 2, 60)}, "u", ""),
    "fin-membrane": (fin_membrane, {"ribs": (7, 2, 24)}, "solid", ""),
    "armor-leaf": (armor_leaf, {}, "solid", ""),
    "feather-fin": (feather_fin, {"bands": (6, 2, 12)}, "solid", ""),
    "plate-band": (plate_band, {}, "solid", ""),
    "belly-plates": (belly_plates, {"plates": (10, 1, 40)}, "solid-u", ""),
    "brush-swoosh": (brush_swoosh, {"bristles": (60, 4, 200), "cool": (1, 0, 1)}, "", ""),
    "arcane-seal": (arcane_seal, {"style": ("band", ["band", "star", "dial"]), "motifs": (12, 3, 36), "inner": (0.62, 0.05, 0.95), "outer": (0.97, 0.1, 0.98), "haze": (0.10, 0, 1)}, "", ""),
    "crescent-slash": (crescent_slash, {}, "", ""),
    "ember-fleck": (ember_fleck, {}, "", SPARK),
    "light-shaft": (light_shaft, {"core": (0.16, 0.02, 0.6)}, "v", ""),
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


REVISIONS = {"brush-swoosh": (2,), "gem-facet": (2,), "painted-silk": (3,), "cut-marble": (6,), "crater-map": (4,), "splash-sheet": (5,), "hide-scales": (2,)}  # one recipe's output changed: bump it here and only that art is made again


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


def fade_border(im: Image.Image, part: float = 0.07) -> Image.Image:
    w, h = im.size
    x, y = np.minimum(np.arange(w), np.arange(w)[::-1]) / (part * w), np.minimum(np.arange(h), np.arange(h)[::-1]) / (part * h)
    k = np.clip(np.minimum(x[None, :], y[:, None]), 0, 1)
    a = np.asarray(im.convert("RGBA")).copy()
    a[..., 3] = np.round(a[..., 3] * (k * k * (3 - 2 * k)))
    return Image.fromarray(a, "RGBA")


def hollow(im: Image.Image, place, seed: int = 1) -> Image.Image:
    """The picture with a torn hole in it: `place` = middle (share of the width, share of the height) and radius. For a mark on the floor round an open crater."""
    w, h = im.size
    x, y = (np.arange(w) + 0.5) / w - place[0], ((np.arange(h) + 0.5) / h - place[1])[:, None]
    a, r = np.arctan2(y, x), np.hypot(x, y)
    rng = np.random.default_rng(int(seed) % 2**32)
    torn = sum(rng.uniform(0.4, 1.0) / k**0.6 * np.sin(k * a + rng.uniform(0, 6.283)) for k in (3, 5, 8, 13, 21))
    rim = place[2] * (1 + 0.035 * torn)
    q = np.clip((r - rim) / max(0.05 * place[2], 1.5 / w), 0, 1)
    out = np.asarray(im.convert("RGBA")).copy()
    out[..., 3] = np.round(out[..., 3] * (q * q * (3 - 2 * q)))
    return Image.fromarray(out, "RGBA")


def problems(m: dict, tiles: str = "") -> list[str]:
    out = []
    if m["peakAlpha"] < 0.05 or m["coverage"] < 0.001:
        out.append("The image is effectively empty.")
    if not tiles and m["borderAlpha"] > 0.04:  # "solid" art covers its whole surface on purpose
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
