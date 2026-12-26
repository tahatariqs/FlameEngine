"""What a place does to a sound, worked out from the place: how big it is, what its walls are made of, what stands around in it.

Fading noise with a filter on it is the reverb every script has, and it glues nothing to anywhere. Here the first echoes come from real
mirrored walls at real distances, from the sides they really come from, each a little duller for what it bounced off; behind them the
echoes grow too many to count and fade at the speed the room's size and walls dictate, highs first. Outside there are no walls:
trees, houses and hills answer one by one."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from .synth import RATE, samples

BANDS = np.array([110.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 6500.0, 10000.0, 16000.0])
AIR = np.array([0.00005, 0.0001, 0.0003, 0.0006, 0.0012, 0.0034, 0.0075, 0.0145, 0.028])  # what a metre of air keeps for itself
SOAKS = {  # how much of each band a surface swallows
    "stone": (0.02, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.1), "rock": (0.05, 0.05, 0.06, 0.08, 0.10, 0.13, 0.15, 0.18, 0.22), "concrete": (0.02, 0.02, 0.03, 0.03, 0.04, 0.05, 0.06, 0.08, 0.1),
    "plaster": (0.16, 0.11, 0.07, 0.06, 0.07, 0.08, 0.09, 0.10, 0.12), "wood": (0.28, 0.20, 0.11, 0.08, 0.07, 0.07, 0.08, 0.09, 0.11), "cloth": (0.12, 0.30, 0.50, 0.62, 0.66, 0.68, 0.70, 0.72, 0.75),
    "carpet": (0.04, 0.10, 0.25, 0.42, 0.55, 0.62, 0.65, 0.68, 0.7), "grass": (0.08, 0.18, 0.32, 0.45, 0.55, 0.62, 0.66, 0.7, 0.75), "open": (1.0,) * 9}
ROOMS = {  # length, width, height in metres; sides, ends, floor, ceiling; how rough the walls are; seconds it may ring once people, things and doors are in it
    "room": ((6.2, 4.6, 2.7), ("plaster", "plaster", "wood", "plaster"), 0.35, 0.42), "tight": ((2.6, 2.1, 2.3), ("cloth", "wood", "carpet", "plaster"), 0.5, 0.18),
    "hall": ((29, 18, 11), ("plaster", "wood", "wood", "plaster"), 0.45, 1.7), "cathedral": ((58, 24, 22), ("stone", "stone", "stone", "stone"), 0.6, 5.2),
    "cave": ((24, 16, 9), ("rock", "rock", "rock", "rock"), 1.3, 2.4), "arena": ((62, 55, 19), ("concrete", "concrete", "concrete", "open"), 0.5, 2.1),
    "corridor": ((26, 2.3, 2.7), ("concrete", "plaster", "concrete", "concrete"), 0.25, 1.0), "tunnel": ((110, 6, 5.2), ("concrete", "open", "concrete", "concrete"), 0.3, 2.5)}
FIELDS = {  # how many things stand around, how near and how far (metres), how big, their skin, seconds the far hills go on, how loud those are
    "outdoor": (60, 9, 170, 3.0, "wood", 1.7, 0.9), "canyon": (70, 45, 330, 16.0, "rock", 3.6, 1.2), "forest": (340, 3.5, 75, 0.5, "wood", 0.8, 0.45)}


def _good(n: int) -> int:
    """The next length a computer can take apart quickly."""
    best = 1 << int(np.ceil(np.log2(n)))
    for a in (3, 5, 9, 15, 25, 27, 45, 75):
        best = min(best, a << max(int(np.ceil(np.log2(n / a))), 0))
    return best


def _arrivals(late, gain, side, rng, n):
    """Puts echoes at their moment: `late` in seconds, `gain` per band, `side` from -1 to 1. Two ears, band by band."""
    keep = (late > 0) & (late * RATE < n - 40)
    late, gain, side = late[keep], gain[keep], side[keep]
    sign = rng.choice((1.0, -1.0), len(late), p=(0.72, 0.28))
    freq = np.fft.rfftfreq(n, 1 / RATE)
    pos = np.interp(np.log(np.maximum(freq, 1)), np.log(BANDS), np.arange(len(BANDS)))
    out = np.zeros((n, 2))
    for e, s in enumerate((-1, 1)):
        t = (late * RATE - s * side * 0.00033 * RATE)
        i = t.astype(int)
        f = t - i
        total = np.zeros(len(freq), complex)
        for b in range(len(BANDS)):
            shade = 1 - (0.08 + 0.1 * b) * np.clip(-s * side, 0, 1)  # the head is in the way of high pitches, not of low ones
            g = gain[:, b] * sign * shade
            x = np.bincount(i, g * (1 - f), n)[:n] + np.bincount(i + 1, g * f, n)[:n]
            w = np.cos(np.clip(np.abs(pos - b), 0, 1) * math.pi / 2) ** 2
            total += np.fft.rfft(x) * w
        out[:, e] = np.fft.irfft(total, n)
    return out


def _tail(n, rng, level, fade, start, steps: float = 0.0):
    """The part with too many echoes to count: each band fades at its own speed. `level` and `fade` are per band."""
    t = np.arange(n) / RATE
    freq = np.fft.rfftfreq(n, 1 / RATE)
    pos = np.interp(np.log(np.maximum(freq, 1)), np.log(BANDS), np.arange(len(BANDS)))
    out = np.zeros((n, 2))
    for e in (0, 1):
        # arrivals thicken with the square of time: first single echoes, then a wash
        dense = np.clip((t / 0.09) ** 2 * 6000, 300, RATE) / RATE
        raw = rng.standard_normal(n) * (rng.random(n) < dense) / np.sqrt(dense)
        spec = np.fft.rfft(raw)
        for b in range(len(BANDS)):
            w = np.cos(np.clip(np.abs(pos - b), 0, 1) * math.pi / 2)
            env = level[b] * np.exp(-fade[b] * t)
            if steps:
                env = env * (1 + steps * np.interp(t, np.arange(0, t[-1] + 0.2, 0.07), rng.uniform(-1, 1, int(t[-1] / 0.07) + 4)[:len(np.arange(0, t[-1] + 0.2, 0.07))]))
            out[:, e] += np.fft.irfft(spec * w, n) * env
    return out * (np.clip((t - start * 0.5) / max(start, 1e-3), 0, 1) ** 1.5)[:, None]


@lru_cache(48)
def answer(kind: str, size: float = 1.0, seed: int = 0) -> np.ndarray:
    """The echo of one clap in a place, without the clap itself. Stereo."""
    rng = np.random.default_rng(4100 + seed + sum(map(ord, kind)))
    if kind in FIELDS:
        return _field(kind, size, rng)
    dims, (sides, ends, floor, top), rough, rings = ROOMS[kind]
    L = np.array(dims, float) * size
    soak = [np.array(SOAKS[k]) for k in (ends, sides, floor, top)]
    V, S = L.prod(), np.array([L[1] * L[2] * 2, L[0] * L[2] * 2, L[0] * L[1], L[0] * L[1]])
    mean = (S[:, None] * np.array(soak)).sum(0) / S.sum()
    lose = -343 * S.sum() / (8 * V) * np.log(np.maximum(1 - mean, 1e-3)) * (0.85 if kind != "tunnel" else 0.6) + 343 * AIR
    more = max(6.9 / (rings * size ** 0.5) - lose[3], 0) * np.linspace(0.75, 1.3, len(BANDS))  # what stands around in there
    lose = lose + more
    n = _good(max(samples(min(6.9 / lose.min() * 1.05, 9.0)), 4096))
    me, it = L * np.array([0.42, 0.46, 0]) + [0, 0, min(1.6, L[2] * 0.6)], L * np.array([0.42, 0.55, 0]) + [min(3.0, L[0] * 0.25), 0, min(1.3, L[2] * 0.5)]
    mix = float(np.clip(0.012 * V ** 0.33 + 0.02, 0.03, 0.16))
    far = mix * 1.6 * 343
    reach = np.ceil(far / L).astype(int) + 1
    g = np.stack(np.meshgrid(*(np.arange(-r, r + 1) for r in reach), indexing="ij"), -1).reshape(-1, 3)
    pos = np.where(g % 2 == 0, g * L + it, g * L + (L - it))
    d = pos - me
    r = np.linalg.norm(d, axis=1)
    order = np.abs(g).sum(1)
    ok = (order > 0) & (r < far)
    g, d, r, order = g[ok], d[ok], r[ok], order[ok]
    keep = np.ones((len(g), len(BANDS)))
    keep *= (1 - soak[0]) ** (np.abs(g[:, :1]) / 2) * (1 - soak[1]) ** (np.abs(g[:, 1:2]) / 2)
    down, up = np.where(g[:, 2] < 0, (np.abs(g[:, 2]) + 1) // 2, np.abs(g[:, 2]) // 2), np.where(g[:, 2] > 0, (g[:, 2] + 1) // 2, np.abs(g[:, 2]) // 2)
    keep *= (1 - soak[2]) ** (down[:, None] / 2) * np.maximum(1 - soak[3], 1e-4) ** (up[:, None] / 2)
    gain = keep * np.exp(-(AIR + more / 343) * r[:, None]) / r[:, None]
    gain[(order == 1) & (d[:, 2] < 0)] *= 0.3  # the floor right under it is heard as part of the sound itself
    late, side = (r - np.linalg.norm(it - me)) / 343, d[:, 1] / r
    many = 4  # a rough wall hands back a small spray, not one clean copy, and more so after every bounce
    blur = rough * 0.0011 * np.sqrt(order)
    late = np.concatenate([late] + [late + np.abs(rng.normal(0, 1, len(late))) * blur * (1 + k) for k in range(many - 1)])
    share = np.concatenate([np.full((len(r), 1), 0.75)] + [np.full((len(r), 1), 0.66 / math.sqrt(many - 1))] * (many - 1))
    gain, side = np.tile(gain, (many, 1)) * share, np.concatenate([side] + [np.clip(side + rng.normal(0, 0.25 * rough, len(r)), -1, 1) for _ in range(many - 1)])
    early = _arrivals(late, gain, side, rng, n)
    t = np.arange(n) / RATE
    early *= np.clip((mix * 1.5 - t) / (mix * 0.7), 0, 1)[:, None] ** 0.5
    level = np.full(len(BANDS), math.sqrt(4 * math.pi * 343 / V / RATE))
    return early + _tail(n, rng, level, lose, mix)


def _field(kind, size, rng):
    many, near, wide, big, skin, long, loud = FIELDS[kind]
    n = _good(samples(long * 1.1 * size + 0.5))
    many = int(many)
    dist = near * size * (wide / near) ** rng.random(many)
    ang = rng.uniform(-math.pi, math.pi, many)
    it = np.array([0.0, 4.0])
    p = np.stack([np.sin(ang) * dist, np.cos(ang) * dist], 1)
    if kind == "canyon":  # two cliffs, broken into faces
        p = np.stack([np.sign(np.sin(ang)) * (near * size * (1 + 0.5 * rng.random(many))), np.cos(ang) * dist], 1)
    a, b = np.linalg.norm(p, axis=1), np.linalg.norm(p - it, axis=1)
    path = a + b
    wide_ = big * size ** 0.5 * rng.lognormal(0, 0.5, many)
    gain = (wide_ / (a * b) * 1.4)[:, None] * np.exp(-AIR * path[:, None]) * (1 - np.array(SOAKS[skin])) ** 0.5
    gain *= np.minimum(1, BANDS[None, :] * wide_[:, None] / 343) ** 0.7  # small things only send back what is smaller than they are
    late, side = (path - 4) / 343, p[:, 0] / a
    spray = 7
    late = np.concatenate([late + (np.abs(rng.normal(0, 1, many)) * wide_ / 343 * (k > 0)) for k in range(spray)])
    gain, side = np.tile(gain / math.sqrt(spray), (spray, 1)), np.tile(side, spray)
    x = _arrivals(late, gain, side, rng, n)
    fade = 6.9 / (long * size) * np.array([0.8, 0.85, 1.0, 1.2, 1.6, 2.4, 3.6, 5.5, 8.5])
    level = np.sqrt((x ** 2).sum() / 2) * loud * np.array([1.0, 1.0, 0.85, 0.65, 0.45, 0.26, 0.14, 0.07, 0.03])
    hills = _tail(n, rng, level * np.sqrt(2 * fade / RATE), fade, 0.12 if kind != "canyon" else 0.35, 0.8)
    return x + hills


def places() -> tuple:
    return (*ROOMS, *FIELDS)

