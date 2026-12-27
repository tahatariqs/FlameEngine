"""Ground that is torn open along a line: the steps of a chasm and the plates that stand up along its edge, and the ice that closes round a
body. Everything is modelled in studs; a tear runs along +Z from z = 0, with the floor at y = 0."""
from __future__ import annotations

import math

import numpy as np

from .sculpt import Model


def lens(u):
    """How wide a tear is along its length: a point at both ends."""
    return np.sqrt(np.clip(4 * u * (1 - u), 0, 1))


def crack(long: float, width: float, seed: int, step: float = 0.0):
    """The run of a tear: places along it, the middle line, the left and the right edge. Same seed, same tear, so its steps nest."""
    n = int(np.clip(long / max(2.2, width * 0.22), 14, 44))
    r = np.random.default_rng(seed)
    u = np.linspace(0, 1, n + 1)
    u[1:-1] += r.uniform(-0.3, 0.3, n - 1) / n
    k = np.arange(n + 1)
    mid = width * 0.16 * (np.where(k % 2, 1.0, -1.0) * r.uniform(0.2, 1, n + 1) + 0.9 * np.sin(k * 0.55 + r.uniform(0, 6)))
    left, right = r.uniform(0.70, 1.05, n + 1), r.uniform(0.70, 1.05, n + 1)
    return u, mid * lens(u), left * lens(u), right * lens(u)


def reach(width: float) -> float:
    """Half the width of the hole that has to be cut in the floor for a tear of this width: its edge lies under the first ledge."""
    return width * 0.5 * 1.05 + width * 0.31


def tear(long: float, width: float, drop: float, narrow: float = 1.0, ledge: float = 0.0, seed: int = 1, color=(0.4, 0.39, 0.42)) -> Model:
    """One step of the chasm: a ledge of broken stone on both sides and the ragged wall under it. `narrow` is this step's share of the
    full width, `ledge` how far (studs) its floor reaches outward from the edge."""
    m, r = Model(seed), np.random.default_rng(seed * 31 + int(narrow * 100))
    u, mid, left, right = crack(long, width, seed)
    z, n, h = u * long, len(u), width * 0.5 * narrow
    m.part("tear", color)
    for s, e in ((-1, left), (1, right)):
        rim = mid * (0.55 + 0.45 * narrow) + s * h * e
        far = mid * 0 + s * (h * lens(u) * 1.05 + ledge)
        jag = lambda k: r.uniform(-k, k, n)
        rows = [(far, jag(0.02) * width - 0.02 * width), ((far + rim) / 2, jag(0.02) * width), (rim, jag(0.022) * width), (rim - s * h * 0.10 * e, -drop * (0.36 + jag(0.13))), (rim - s * h * 0.20 * e, -drop * (0.70 + jag(0.12))), (rim - s * h * 0.34 * e, np.full(n, -drop * 1.15))]
        P = np.array([np.stack([x, np.broadcast_to(y, (n,)), z + (jag(0.18) * long / n if 0 < i < 5 else 0)], 1) for i, (x, y) in enumerate(rows)])
        m.sheet(P if s > 0 else P[:, ::-1], both=False, smooth=False)
    for _ in range(int(long / width * 3)):  # loose stones on the ledge
        t, s = r.uniform(0.06, 0.94), r.choice((-1, 1))
        w = width * r.uniform(0.03, 0.11)
        m.rock((w, w * r.uniform(0.5, 1), w * 0.9), (float(np.interp(t, u, mid)) + s * (h * float(lens(t)) + r.uniform(0.0, 0.7) * ledge), w * 0.2, t * long), 8)
    return m


def plates(long: float, width: float, seed: int = 1, color=(0.4, 0.39, 0.42), out: float = 0.0, big: float = 1.0) -> Model:
    """Slabs of floor pushed up and outward along both edges of the tear."""
    m, r = Model(seed + 5), np.random.default_rng(seed * 17 + int(out * 10))
    m.part("plates", color)
    u, mid, left, right = crack(long, width, seed)
    for s in (-1, 1):
        t = 0.03
        while t < 0.97:
            k = float(lens(t)) ** 0.7
            w = width * r.choice((0.22, 0.34, 0.62), p=(0.35, 0.35, 0.3)) * r.uniform(0.85, 1.2) * big * (0.4 + 0.6 * k)
            h = width * r.uniform(0.18, 0.50) * big * (0.3 + 0.7 * k)
            thick = min(w, h) * r.uniform(0.34, 0.55)
            x = s * (width * 0.5 * float(lens(t)) + width * (0.16 + out * r.uniform(0.6, 1.3)))
            lean = -s * (28 + 34 * r.random() + 16 * out)
            with m.place((x, 0, t * long), (r.uniform(-14, 14), r.uniform(-24, 24), lean)):
                m.rock((thick, h, w), (0, h * 0.26, 0), 18)
            t += (w * r.uniform(0.85, 1.5) + width * 0.04) / long
    return m


def glow_line(long: float, width: float, seed: int = 1) -> Model:
    """The burning line at the bottom of the tear: a ribbon that follows its bends."""
    m = Model(seed)
    u, mid, left, right = crack(long, width, seed)
    e = lens(u) * width * 0.5
    m.part("line", (1, 1, 1))
    m.sheet(np.array([np.stack([mid * 0.7 - e, 0 * u, u * long], 1), np.stack([mid * 0.7 + e, 0 * u, u * long], 1)]), smooth=False)
    return m


def ice_block(size=(5.0, 7.6, 4.4), seed: int = 1, spikes: int = 11) -> tuple[Model, Model]:
    """Ice round a body that stands at the middle: the clear block, and the spikes that burst out of its foot and shoulders. The tall ones stand
    behind and beside; toward +Z, where a camera usually is, they stay low, so that the one inside can be seen."""
    w, h, d = size
    block, burst, r = Model(seed), Model(seed + 40), np.random.default_rng(seed * 13)
    block.part("block", (1, 1, 1))
    with block.place((0, 0, 0), (r.uniform(-5, 5), r.uniform(0, 60), r.uniform(-5, 5))):
        block.gem(h * 1.02, max(w, d) * 0.56, 7, (0, -h * 0.5, 0), 0.55)
    burst.part("spikes", (1, 1, 1))
    for i in range(spikes):
        a = 2 * math.pi * (i + r.uniform(-0.25, 0.25)) / spikes
        low = i % 3 != 2 or i % 4 == 0
        long, lean = (h * r.uniform(0.98, 1.38), r.uniform(5, 15)) if i in (4, 8) else (h * r.uniform(0.30, 0.44), r.uniform(20, 34)) if i in (0, 1, 10) else (h * r.uniform(0.45, 0.82), r.uniform(18, 44)) if low else (h * r.uniform(0.30, 0.46), r.uniform(48, 74))
        at = (math.sin(a) * w * 0.26, -h * 0.47 if low else h * r.uniform(-0.12, 0.16), math.cos(a) * d * 0.26)
        with burst.place(at if i % 4 else (at[0] * 1.7, at[1], at[2] * 1.7), (lean, math.degrees(a), 0)):
            burst.gem(long, w * r.uniform(0.09, 0.17), int(r.integers(5, 8)), (0, 0, 0), 0.0)
    return block, burst
