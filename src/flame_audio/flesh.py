"""Bodies that are not hard: skin, meat, ribs, leather and cloth.

A blow on a person is a chain of soft things that stiffen the more they are squeezed: skin over fat over muscle over a rib cage with
air in it. `blow` lets a fist run into that chain and listens to what moves. The deep part falls in pitch because springs that
stiffen are higher while they are squeezed hard, not because somebody drew a falling line."""
from __future__ import annotations

import math

import numpy as np
from scipy.signal import fftconvolve

from . import bodies as B
from .air import gusts, living
from .synth import RATE, TAU, cut, even, place, samples


def blow(n: int, rng, mass: float = 3.0, speed: float = 9.0, tight: float = 1.0, size: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(skin, meat, chest): how the surface, the muscle under it and the rib cage move when `mass` kg arrives at `speed` m/s.
    `tight` is how tensed the body is; a tensed one snaps, a slack one thuds."""
    over = 2
    k, dt = min(n, samples(0.42 * size ** 0.4)), 1 / (RATE * over)
    s = size
    m1, m2, m3, m4 = 0.10 * s ** 2, 0.7 * s ** 2.6, 2.2 * s ** 2.8, 38.0 * s ** 3
    k1, k2, k3, k4 = 9.5e4 * tight * s, 6.0e4 * tight * s, 2.6e5 * s, 3.4e5 * s
    c1, c2, c3, c4 = 26 * s ** 1.5, 70 * s ** 1.6, 210 * s ** 1.8, 700 * s ** 2
    g1, g2 = 900.0 / s, 320.0 / s  # how fast they stiffen
    xf, vf, x1, v1, x2, v2, x3, v3, x4, v4 = 0.0, float(speed), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    skin, meat, chest = [], [], []
    rag = (1 + 0.35 * np.clip(cut(rng.standard_normal(k), "band", 1600, 0.5) * 4, -2, 2)).tolist()  # knuckles, folds, sweat: the contact is never one flat face
    for i in range(k):
        r = rag[i]
        for _ in range(over):
            d = xf - x1
            f0 = (4.0e5 * r * d * math.sqrt(d) * 22 + 30 * (vf - v1)) if d > 0 else 0.0
            f0 = f0 if f0 > 0 else 0.0
            d1, d2, d3 = x1 - x2, x2 - x3, x3 - x4
            f1 = k1 * d1 * (1 + g1 * d1 * d1 * 40) + c1 * (v1 - v2)
            f2 = k2 * d2 * (1 + g2 * d2 * d2 * 40) + c2 * (v2 - v3)
            f3 = k3 * d3 + c3 * (v3 - v4)
            f4 = k4 * x4 * 0.02 + c4 * v4 * 0.2
            vf -= f0 / mass * dt
            a1, a2, a3 = (f0 - f1) / m1, (f1 - f2) / m2, (f2 - f3) / m3
            v1 += a1 * dt
            v2 += a2 * dt
            v3 += a3 * dt
            v4 += (f3 - f4) / m4 * dt
            xf += vf * dt
            x1 += v1 * dt
            x2 += v2 * dt
            x3 += v3 * dt
            x4 += v4 * dt
        skin.append(a1)
        meat.append(a2)
        chest.append(a3)
    out = []
    for q in (skin, meat, chest):
        y = np.nan_to_num(np.array(q))
        y *= np.concatenate([np.ones(k - k // 4), 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, k // 4))])
        out.append(np.concatenate([y, np.zeros(n - k)]))
    return tuple(out)


def slap(n: int, rng, spread: float = 0.004, bright: float = 0.6, patches: int = 26, pocket: float = 900.0) -> np.ndarray:
    """Skin or leather meeting skin. The faces close patch by patch over a few milliseconds, each patch squeezing its air out through a
    shrinking gap, and the pocket caught in the middle pops. Stereo."""
    out = np.zeros((n, 2))
    at = np.sort(rng.beta(1.2, 3.0, patches)) * spread
    for i, t in enumerate(at):
        w = 0.00006 * 2 ** rng.uniform(0, 3.6 - 2 * bright)
        k = samples(w * 14)
        u = np.arange(k) / RATE / w
        jet = u * np.exp(1 - u) * (1 - 0.55 * u)  # out it goes, and the gap sucks a little back
        jet = np.diff(jet, prepend=0)
        place(out, jet / max(np.abs(jet).max(), 1e-9), t, rng.lognormal(-0.3, 0.7) * (1 if i else 1.5), rng.uniform(-0.5, 0.5))
    m = samples(0.03)
    tt = np.arange(m) / RATE
    ir = np.zeros((m, 2))
    for c in range(2):
        for f, q, a in ((pocket, 2.4, 1.0), (pocket * 1.9, 3.0, 0.6), (pocket * 3.3, 3.0, 0.45), (pocket * 0.52, 2.0, 0.7)):
            f *= rng.uniform(0.9, 1.1)
            ir[:, c] += a * np.sin(TAU * f * tt) * np.exp(-math.pi * f / q * tt)
    wet = np.stack([fftconvolve(out[:, c], ir[:, c])[:n] for c in (0, 1)], 1)
    return even(out, 0.45) + even(wet)


def crunch(n: int, rng, seconds: float = 0.12, wet: float = 0.4, size: float = 1.0, density: float = 900.0) -> np.ndarray:
    """What gives way under the blow: gristle and small bones, or the celery a foley artist would snap for them. Fibres let go in
    avalanches: a burst, a gasp, another burst. `wet` adds the squelch between them. Stereo."""
    out = np.zeros((n, 2))
    k = min(n, samples(seconds * 1.6))
    t = np.arange(k) / RATE
    rate = density * np.exp(-t / (seconds * 0.42)) * np.exp(np.clip(1.3 * gusts(k, rng, 18, 260), -3, 1.8)) * np.minimum(1, t / 0.002)
    at = np.flatnonzero(rng.random(k) < rate / RATE)
    bone = B.solid((1.0, 0.34, 0.26), 0.3, 5, 0.9, 7, 30)
    kinds = [B.scaled(bone, m, "bone") for m in np.array([0.035, 0.05, 0.075, 0.11]) * size]
    bank = []
    for b in kinds:
        for _ in range(4):
            f = B.push(rng, rng.uniform(0.00006, 0.0005), 0.8)
            x = B.ring(b, "bone", samples(0.02), [(0, int(rng.integers(len(b.spots))), f, 1)], 3.0, floor=260, cut_at=3e-3)
            c = B.click(b.mass, 0.05, "bone", f, len(x))
            x = x / max(np.abs(x).max(), 1e-12) + 0.7 * c[:, None] / max(np.abs(c).max(), 1e-12)
            bank.append(x / max(np.abs(x).max(), 1e-12))
    for i in at:
        g = min((1 - rng.random()) ** (-1 / 1.7), 9)
        place(out, bank[int(rng.integers(len(bank)))], i / RATE, g ** 0.8, rng.uniform(-0.5, 0.5))
    out = even(out)
    if wet:  # wet flesh parting: small cavities that open and slam shut, each a bubble that chirps upward
        sq = np.zeros((n, 2))
        for i in np.flatnonzero(rng.random(k) < 0.32 * rate / RATE):
            f0, m = rng.uniform(260, 1500) / size ** 0.4, samples(rng.uniform(0.006, 0.022))
            u = np.arange(m) / m
            x = np.sin(TAU * np.cumsum(f0 * (1 + 1.6 * u ** 2)) / RATE) * np.sin(math.pi * u ** 0.45) ** 2 * np.exp(0.8 * gusts(m, rng, 200, 1500))
            place(sq, x, i / RATE, rng.lognormal(0, 0.6), rng.uniform(-0.4, 0.4))
        out = out + wet * even(sq) if np.abs(sq).max() > 0 else out
    return out


def flutter(n: int, rng, peak: float = 0.4, speed: float = 1.0, size: float = 1.0, crisp: float = 0.6, snap: bool = False) -> np.ndarray:
    """Cloth in fast air. It does not hiss: it flaps, and each fold that turns over cracks like a tiny whip. `snap` ends in one, the way a
    fighter's sleeve does when the arm stops. Stereo."""
    t = np.arange(n) / RATE
    u = t / max(t[-1], 1e-9)
    e = np.where(u < peak, np.sin(np.clip(u / peak, 0, 1) * math.pi / 2) ** 2, np.exp(-(u - peak) / max(1 - peak, 0.05) * 5))
    beat = 24 * speed ** 0.8 / size ** 0.6 * (0.35 + 0.65 * e) * 2 ** (0.5 * gusts(n, rng, 3, 24))
    ph = np.cumsum(beat) / RATE
    fold = np.flatnonzero(np.diff(np.floor(ph), prepend=0) > 0)
    out = np.zeros((n, 2))

    def weave(c, tt):  # threads brushing threads
        s = np.interp(tt, t, e)
        return s ** 1.4 * (c / 3000) ** 0.8 / (1 + (c / (2200 + 3800 * crisp)) ** 2.4)
    brush = living(n, rng, weave, 1.25, 0.75, 420, 8)
    for i in fold:
        k = min(n - i, samples(0.02 / speed ** 0.3))
        if k < 32 or e[i] < 0.02:
            continue
        w = np.concatenate([np.linspace(0, 1, 5), np.exp(-np.arange(k - 5) / (0.0011 * RATE))]) * rng.standard_normal(k)
        w = cut(w, "band", rng.uniform(900, 2600) * (0.6 + 0.8 * crisp) / size ** 0.3, 0.9)
        puff = cut(rng.standard_normal(k), "low", 260 / size ** 0.3) * np.hanning(k)
        place(out, w / max(np.abs(w).max(), 1e-9) + 0.8 * puff / max(np.abs(puff).max(), 1e-9), i / RATE, float(e[i]) * rng.uniform(0.4, 1), rng.uniform(-0.6, 0.6))
    out = even(brush) * 0.8 + even(out)
    if snap:
        at = int(peak * n)
        k = min(n - at, samples(0.05))
        if k > 64:
            s = slap(k, rng, 0.0016, 0.9, 9, 1900)
            out[at:at + k] += 1.6 * s
    return out
