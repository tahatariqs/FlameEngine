"""Bodies for creatures whose heads come from the `leviathan` recipe. Part names decide what a part is: `body-back` is hide, `body-plate`
armour, `body-belly` bone, `body-fin` fins, `glow-*` light. z = 0 is the top of the body and it runs down along +Z; +Y is its back."""
from __future__ import annotations

import math

import numpy as np

from .sculpt import Model

NAVY, INDIGO, IVORY, CYAN, LIGHT = (0.045, 0.060, 0.20), (0.16, 0.19, 0.46), (0.74, 0.90, 1.0), (0.12, 0.72, 0.95), (0.12, 0.85, 1.0)


def chest(roots, k: float, long: float = 60.0, crest: bool = True, seed: int = 4) -> Model:
    """The chest several necks grow out of: overlapping belly plates in front, rows of armour leaves behind and at the sides, a mane of
    blades round every neck, a crest down the back. `roots` are the places of the necks from side to side, `k` the size of the heads."""
    m, r = Model(seed), np.random.default_rng(seed)
    half = max(abs(x) for x in roots) + 3.4 * k
    prof = np.array([(-1.2, 0.30, 1.2, 1.4), (0.5, 0.74, 2.8, 3.0), (3, 0.96, 3.9, 4.4), (8, 1.06, 4.7, 5.6), (18, 1.0, 4.9, 5.9), (32, 0.78, 4.2, 5.0), (long, 0.55, 3.2, 3.8)])  # depth, half width, back, belly

    def on(z, deg, out=1.0):
        w, up, low = (float(np.interp(z, prof[:, 0], prof[:, i])) for i in (1, 2, 3))
        w, a, mid, h = w * half, math.radians(deg), (up - low) / 2 * k, (up + low) / 2 * k
        n = np.array([math.sin(a) / w, math.cos(a) / h, 0])
        return np.array([math.sin(a) * w * out, mid + math.cos(a) * h * out, z * k]), n / np.linalg.norm(n)
    zs = np.concatenate([np.linspace(-1.2, 8, 12), np.linspace(10, long, 24)])
    m.part("body-back", NAVY).sheet([[on(z, d, 0.97)[0] for d in np.linspace(-150, 150, 41)] for z in zs])
    m.part("body-belly", IVORY)
    z, i, step = -0.6, 0, 2.5
    while z < long - step:
        rows = [(z, 0.95), (z + step * 0.35, 1.0), (z + step * 0.98, 1.06), (z + step * 1.04, 0.95)]
        m.sheet([[on(q, d, v)[0] for d in np.linspace(118, 242, 25)] for q, v in rows], np.stack(np.meshgrid(i + np.array([0, 0.35, 0.96, 1.0]), np.linspace(0, 1, 25), indexing="ij"), 2))
        z, i = z + step, i + 1
    m.part("body-plate", INDIGO)
    d, odd = 0.6, 0
    while d < min(long, 34):
        for deg in np.arange(8 + 7 * odd, 128, 14):
            for sx in (-1, 1):
                p, n = on(d, sx * (deg + 3 * (r.random() - 0.5)), 0.985)
                m.feather(p, n * 0.20 + (0, 0, 1), n, 5.6 * k * (0.9 + 0.2 * r.random()), 2.5 * k, 0.03 * (r.random() - 0.5))
        d, odd = d + 2.3, 1 - odd
    for x in roots:  # the mane
        for j in range(18):
            a = 2 * math.pi * (j + 0.4 * r.random()) / 18
            n = np.array([math.sin(a), math.cos(a), 0])
            short = 0.52 + 0.24 * (1 + math.cos(a))  # long down the back, short over the throat, so the chest shows
            for lift, ln, z, out in ((0.55, 5.0 * short, -1.4, 2.7), (0.95, 3.8 * short, -2.6, 2.3)):
                m.feather(np.array([x, 0, z * k]) + n * out * k, n * lift + (0, 0, 1), n, ln * k * (0.85 + 0.3 * r.random()), 1.7 * k, 0.05 * (r.random() - 0.5))
    m.part("glow-body-line", LIGHT)
    for sx in (-1, 1):
        for deg in (34, 70, 112):
            d = 1.5
            while d < 24:
                ln = 1.2 + 2.0 * r.random()
                a, b = on(d, sx * (deg + 4 * r.random()), 1.10)[0], on(d + ln, sx * (deg + 4 * r.random()), 1.10)[0]
                m.tube([a, (a + b) / 2, b], [0.05 * k, 0.15 * k, 0.03 * k], 5)
                d += ln * (1.1 + 0.8 * r.random())
    if crest:
        m.part("body-fin", CYAN)
        for i in range(8):
            z = 0.5 + 2.8 * i
            h = (6.5 * math.sin(math.pi * min(1, 0.28 + 0.11 * i)) ** 0.8 + 1.5) * k
            m.fin((0, on(z, 0)[0][1] * 0.86, z * k), (0, 1, 0.5), (0, 0.15, 1), h * 1.3, h * 0.5)
    return m


def wing(k: float, seed: int = 3, side: int = 1) -> Model:
    """A sail of long fins on one bending arm. z = 0 is the tip, the far end sits in the shoulder; the fins hang to -Y."""
    m, r, long = Model(seed), np.random.default_rng(seed), 26.0
    thick = lambda z: float(np.interp(z, [0, 6, 17, long], [0.10, 0.45, 0.95, 1.5])) * k
    zs = np.linspace(0, long, 30)
    m.part("body-back", NAVY).tube([(0, 0, z * k) for z in zs], [thick(z) for z in zs], 12)
    m.part("body-plate", INDIGO)
    for z in np.arange(1.2, long - 1, 1.3):
        for a in (-70, -25, 25, 70):
            n = np.array([math.sin(math.radians(a)), math.cos(math.radians(a)), 0])
            m.feather(n * thick(z) * 0.95 + (0, 0, z * k), n * 0.18 + (0, 0, 1), n, 1.9 * k + thick(z) * 1.6, 0.4 * k + thick(z) * 1.05, 0)
    m.part("body-fin", CYAN)
    for i, z in enumerate(np.linspace(0.8, long - 3.5, 12)):
        ln = float(np.interp(z, [0, 4, 11, long], [8, 13.5, 16, 9])) * k * (0.92 + 0.16 * r.random())
        m.fin((0.07 * k * (i % 2), 0, z * k), (0, -1, 0.35), (0, -0.75, -0.75), ln, 4.3 * k)
    m.part("glow-body-line", LIGHT)
    for z in np.arange(1.7, long - 2, 2.1):
        for sx in (-1, 1):
            m.tube([(sx * thick(z) * 1.05, 0, z * k), (sx * thick(z) * 1.12, 0.1 * k, (z + 0.7) * k), (sx * thick(z) * 1.05, 0, (z + 1.4) * k)], [0.03 * k, 0.10 * k, 0.03 * k], 5)
    return m
