"""Energy let go: blasts, sparks, thunder, and power that gathers.

A spark is not a buzz. It is a crooked thread of air heated in a millionth of a second, and every short stretch of it sends out its own
small shock; because the stretches are at different distances they arrive one after another, and that is the crackle and the roll
(after Ribner and Roy's thunder). A blast is one big shock, then a ball of burning air that churns slower and deeper as it grows.
Power gathering is a crowd of voices that disagree and are pulled, one after another, into one chord."""
from __future__ import annotations

import math

import numpy as np

from .air import far, gusts, living, n_wave, steepen
from .synth import NYQUIST, RATE, TAU, cut, even, place, samples, times, wander


def crooked(rng, start, end, bends: int = 7, wild: float = 0.22, forks: float = 0.5) -> list[tuple[np.ndarray, float]]:
    """A lightning path in three dimensions: [(points, strength)], the trunk first, then its branches."""
    p = np.array([start, end], float)
    for b in range(bends):
        mid = (p[:-1] + p[1:]) / 2
        step = np.linalg.norm(p[1:] - p[:-1], axis=1, keepdims=True)
        mid += rng.normal(0, 1, mid.shape) * step * wild
        q = np.empty((len(p) + len(mid), 3))
        q[::2], q[1::2] = p, mid
        p = q
    out = [(p, 1.0)]
    n = rng.poisson(4 * forks)
    for _ in range(n):
        i = int(rng.integers(len(p) // 6, len(p) - 2))
        way = p[min(i + 3, len(p) - 1)] - p[i] + rng.normal(0, 0.6, 3) * np.linalg.norm(p[-1] - p[0]) * 0.12
        out += [(q, 0.45 * s) for q, s in crooked(rng, p[i], p[i] + way / max(np.linalg.norm(way), 1e-9) * np.linalg.norm(p[-1] - p[0]) * rng.uniform(0.1, 0.35), max(3, bends - 2), wild * 1.2, 0)]
    return out


def spark(n: int, path: list, heat: float = 0.0002, ears: float = 0.17, air: bool = True) -> tuple[np.ndarray, float]:
    """What a crooked spark sounds like from the origin: every stretch sends an N-shaped shock, strongest straight out from its side.
    Returns the sound and the second the first of it arrives (taken away, so it starts at once)."""
    parts = []
    for p, strong in path:
        a, b = p[:-1], p[1:]
        mid, d = (a + b) / 2, b - a
        long = np.linalg.norm(d, axis=1)
        parts.append((mid, d / np.maximum(long, 1e-9)[:, None], long, np.full(len(mid), strong)))
    mid, way, long, strong = (np.concatenate(x) for x in zip(*parts))
    out = np.zeros((n, 2))
    first = None
    bank = {}
    for e, x in enumerate((-ears / 2, ears / 2)):
        r = mid - np.array([x, 0, 0])
        dist = np.linalg.norm(r, axis=1)
        first = dist.min() if first is None else min(first, dist.min())
        slant = np.abs((r * way).sum(1) / np.maximum(dist, 1e-9))  # end-on it is long and weak, side-on short and hard
        width = heat + long * slant / 343
        amp = strong * long * (1 - 0.8 * slant) / np.maximum(dist, 0.3)
        at = ((dist - first) / 343 * RATE).astype(int)
        for i, w, g in zip(at, width, amp):
            k = int(np.clip(round(math.log2(w / 0.00002) * 4), 0, 60))
            if k not in bank:
                bank[k] = n_wave(0.00002 * 2 ** (k / 4))
            s = bank[k]
            m = min(len(s), n - i)
            if m > 0:
                out[i:i + m, e] += s[:m] * g
    if air:
        out = far(out, float(first))
    return out, float(first) / 343


def arcs(n: int, rng, at: np.ndarray, power: np.ndarray, metres: float = 0.6, near: float = 1.2) -> np.ndarray:
    """Sparks jumping again and again: every jump takes its own crooked way, and one jump is often three or four strokes down the same way."""
    out, bank = np.zeros((n, 2)), []
    for _ in range(18):
        a = rng.normal(0, metres * 0.6, 3) + np.array([0, near, 0])
        b = a + rng.normal(0, 1, 3) * metres * rng.uniform(0.3, 1.2)
        x, _ = spark(samples(0.03 + metres / 60), crooked(rng, a, b, 6, 0.2, 0.7), 0.00005, air=False)
        bank.append(even(np.stack([cut(cut(x[:, c], "low", 11000), "low", 14000) for c in (0, 1)], 1)))  # a metre of air already rounds its edge; left raw it is one sample long, and ticks
    for t, g in zip(at, power):
        x, u = bank[int(rng.integers(len(bank)))], t
        for s in range(1 + rng.poisson(1.4)):
            place(out, x, u, g * 0.75 ** s * rng.uniform(0.6, 1), rng.uniform(-0.3, 0.3))
            u += rng.uniform(0.002, 0.014)
    return out


def buzz(n: int, rng, hz, rough: float = 0.6, load=1.0) -> np.ndarray:
    """A steady arc: the air lights and goes out twice in every cycle of the current, never quite at the same moment or as strongly."""
    h = np.broadcast_to(np.asarray(hz, float), (n,)) * 2 ** (0.05 * rough * gusts(n, rng, 2, 60))
    p = np.cumsum(2 * h) / RATE + 0.06 * rough * gusts(n, rng, 20, 700)
    u = p % 1.0
    lit = np.clip((u - 0.18 - 0.12 * rough * np.abs(gusts(n, rng, 5, 200))) * 26, 0, 1) * np.clip((0.93 - u) * 30, 0, 1)
    snap = np.maximum(0, np.diff(lit, prepend=0)) * 10
    level = np.exp(np.clip(1.0 * rough * gusts(n, rng, 3, 120), -3, 1.3))
    hiss = rng.standard_normal(n) * lit * (0.35 + 0.65 * np.sin(math.pi * np.clip(u, 0, 1)))
    x = cut(snap * rng.uniform(0.5, 1.5, n), "low", 12000) * 1.4 + 0.5 * cut(hiss, "band", 5200, 0.5) + 0.25 * np.sin(TAU * p) * lit
    return x * level * load


def relight(n: int, rng, hz, late: float = 0.02, deep: float = 500.0) -> np.ndarray:
    """The buzz of an arc that burns on alternating current: twice a cycle it goes out and the air has to break down again, a hair
    late and never quite as hard as last time. Only its edges are heard, and it has to be steady: low or wavering it is a rude noise. Stereo, loudness 1 (rms)."""
    p = np.cumsum(2 * np.broadcast_to(np.asarray(hz, float), (n,)) * (1 + 0.0006 * wander(n, rng, 3))) / RATE
    turn, u = np.floor(p).astype(int), p % 1.0
    wait, hard = np.abs(rng.normal(0, late, turn[-1] + 2))[turn], np.exp(rng.normal(0, 0.14, turn[-1] + 2))[turn]
    lit = np.exp(-6 * np.maximum(u - wait, 0)) * (u >= wait) * hard
    edge = cut(cut(np.maximum(np.diff(lit, prepend=0), 0), "low", 10000), "high", deep)
    out = []
    for _ in (0, 1):
        fizz = cut(rng.standard_normal(n) * lit, "band", 5200, 0.5)
        out.append(edge / max(edge.std(), 1e-9) + 0.9 * fizz / max(fizz.std(), 1e-9))
    x = np.stack(out, 1)
    return x / max(x.std(), 1e-9)


def tension(n: int, rng, low: float = 400.0, reach: float = 0.12, bounces: int = 5, top: float = 15000.0, keep: float = 0.62) -> np.ndarray:
    """One hard touch running down a long steel cable and back. In a stiff wire the high notes travel faster than the low ones, so a click
    arrives as a falling cry: this is what film blasters have been made of since the first one, and no falling oscillator has its
    grain. `low` arrives after `reach` seconds; every further trip is longer, duller and weaker. Stereo, peak 1."""
    m = 1 << (n + samples(0.5) - 1).bit_length()
    f = np.fft.rfftfreq(m, 1 / RATE)
    w = np.maximum(f, 20.0)
    out = []
    for side in (0, 1):
        z, g = np.zeros(len(f), complex), 1.0
        for b in range(bounces):
            k = (2 * b + 1) * reach * low ** 0.5 * (1 + 0.03 * side * (b + 1) + 0.02 * rng.standard_normal())
            z += g * np.exp(-1j * TAU * 2 * k * np.sqrt(w)) * np.exp(-(w / top) * (0.8 + 0.7 * b)) * np.exp(-((low * 0.55 / w) ** 3))
            g *= -keep
        out.append(np.fft.irfft(z * (w / 1000) ** 0.25, m)[:n])
    x = np.stack(out, 1)
    return x / max(np.abs(x).max(), 1e-9)


def fireball(n: int, rng, size: float = 3.0, bright: float = 0.5, wild: float = 0.95, hold: float = 1.0, near: float = 1.0) -> np.ndarray:
    """The burning ball after the shock. As it swells it slows, so its roar slides from a hard tear to a deep churn: the pitch of a
    turbulent jet is its speed over its width, and here both change by the laws of a real blast. Stereo."""
    s = (size / 3) ** 0.6

    def shape(c, t):
        t = np.asarray(t) + 0.006 * s
        wide = 0.9 * s * (t / 0.1) ** 0.4
        fast = 60 * (0.6 + 0.8 * bright) * (t / 0.1) ** -0.6
        f0 = np.maximum(7.5 * (fast / wide) ** 0.75 / s ** 0.25, 85 / s ** 0.4)
        push = (t / 0.02) ** 0.5 * (t < 0.02) + (t >= 0.02) * ((t + 0.05) / 0.07) ** -0.45 * np.exp(-t / (0.62 * s * hold))
        r = c / f0
        return push * r ** 0.55 / (1 + r ** (2.1 - 0.5 * bright)) * (1 + 0.5 * (c < 90 / s ** 0.3))
    x = living(n, rng, shape, wild, 0.72, 140, 1.5, True, 0.85)
    return steepen(even(x), 0.55 * near)


def blast(n: int, rng, size: float = 3.0, hard: float = 0.8, metres: float = 8.0, place_: str = "open") -> np.ndarray:
    """The shock itself, and the same shock again off the ground, walls and everything standing around, each a little later and duller."""
    s = (size / 3) ** 0.45
    out = np.zeros((n, 2))
    long = 0.0032 * s
    k = samples(long * 9)
    u = np.arange(k) / RATE / long
    front = (1 - u) * np.exp(-0.9 * u) * np.minimum(1, u * long / 0.00003)
    place(out, front, 0, 1.0)
    g = 1.0
    for i in range(int(7 + 9 * hard)):
        t = (0.0011 if i == 0 else rng.uniform(0.004, 0.11)) * s
        g = 0.8 if i == 0 else rng.uniform(0.12, 0.55) * math.exp(-t / (0.06 * s))
        place(out, cut(front, "low", rng.uniform(1800, 9000)) * rng.choice((1, 1, -1)), t, g, rng.uniform(-0.9, 0.9))
    return steepen(even(out), 0.9 * hard)


def swarm(n: int, rng, pull, base=110.0, voices: int = 46, spread: float = 2.2, chord=(1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12), bite: float = 0.5, shimmer: float = 0.5, wide: float = 1.0) -> np.ndarray:
    """A crowd of voices that wander apart or are drawn together. `pull` (0 to 1, may move) is how strongly the chord has them: at 0
    everyone drifts on their own pitch, at 1 they lock. A gathering spell is a pull that rises; a dying one lets go. Stereo."""
    root = np.broadcast_to(np.asarray(base, float), (n,))
    pl = np.clip(np.interp(np.arange(n), np.linspace(0, n - 1, len(pull)), pull) if np.ndim(pull) else np.full(n, float(pull)), 0, 1)
    out, step = np.zeros((n, 2)), 32
    m = n // step + 2
    g = np.linspace(0, n - 1, m)
    pk = np.interp(g, np.arange(n), pl)
    for v in range(voices):
        r = chord[v % len(chord)]
        own = rng.uniform(-spread, spread) * 1.0 + 0.5 * wander(m, rng, 0.8 * RATE / step / 40)
        slow = wander(m, rng, 60.0 * RATE / step / 500)
        fine = rng.normal(0, 0.0045)
        lag = np.clip(pk * 1.35 - rng.uniform(0, 0.35), 0, 1) ** 1.6  # not everybody gives in at the same moment
        octv = own * (1 - lag) + (0.03 * slow * (1 - 0.7 * lag)) + fine
        f = np.minimum(root * r * 2 ** np.interp(np.arange(n), g, octv), NYQUIST * 0.8)
        p = np.cumsum(f) / RATE + rng.random()
        idx = bite * (0.4 + 1.8 * np.interp(np.arange(n), g, np.abs(wander(m, rng, 200))))
        x = np.sin(TAU * p + idx * np.sin(TAU * p * (1 if v % 3 else 2.01)))
        amp = r ** -0.62 * np.exp(0.7 * shimmer * np.interp(np.arange(n), g, gusts(m, rng, 1.0 * RATE / step / 200, 4000)))
        a = (rng.uniform(-0.9, 0.9) * wide + 1) * math.pi / 4
        out += (x * amp)[:, None] * np.array([math.cos(a), math.sin(a)])
    return out / math.sqrt(voices)


def implode(n: int, rng, size: float = 3.0, end: float = 0.96) -> np.ndarray:
    """Air rushing in toward one point, faster the nearer it gets, and gone the instant it arrives. Stereo."""
    t = times(n)
    left = np.maximum(end * t[-1] - t, 0)

    def shape(c, tt):
        r = np.maximum(end * t[-1] - tt, 0.0) + 0.02
        f0 = 130 / size ** 0.3 * (r / 0.6) ** -0.75
        e = np.where(tt < end * t[-1], (0.05 / r) ** 0.55, 0)
        return e * (c / f0) ** 1.0 / (1 + (c / f0) ** 2.8)
    x = living(n, rng, shape, 0.6, 0.8, 200, 3)
    return x * np.minimum(1, left / 0.003)[:, None]
