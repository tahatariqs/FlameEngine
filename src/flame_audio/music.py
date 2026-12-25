"""Looks after music you bring: how loud it is, its pulse, where it can loop, and what happens in it. It never writes any."""
from __future__ import annotations

import math

import numpy as np

from . import dsp, meters
from .synth import RATE, cut, samples

HOP = 480


def _spectra(m: np.ndarray, size: int = 2048) -> np.ndarray:
    """Loudness in 40 bands, every 10 ms."""
    n = max(1, (len(m) - size) // HOP + 1)
    f = np.fft.rfftfreq(size, 1 / RATE)
    edges = np.geomspace(40, 14000, 42)
    w = np.stack([np.clip(np.minimum((f - a) / (b - a), (c - f) / (c - b)), 0, 1) for a, b, c in zip(edges, edges[1:], edges[2:])], 1)
    win, out = np.hanning(size), np.zeros((n, 40), np.float32)
    for i in range(0, n, 2048):  # in pieces: a five-minute song should not need gigabytes
        k = np.arange(i, min(n, i + 2048))[:, None] * HOP + np.arange(size)
        out[i:i + 2048] = np.log1p(np.abs(np.fft.rfft(m[k] * win)) @ w)
    return out


def _onsets(s: np.ndarray) -> np.ndarray:
    d = np.maximum(0, np.diff(s, axis=0, prepend=s[:1])).sum(1)
    k = np.ones(40) / 40
    return np.maximum(0, d - np.convolve(d, k, "same"))


def pulse(on: np.ndarray) -> tuple[float, float, float]:
    """(beats a minute, second of the first beat, how sure 0 to 1)."""
    x = on - on.mean()
    n = 1 << int(math.ceil(math.log2(2 * len(x))))
    a = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2)[:len(x)]
    if a[0] <= 0 or len(x) < 400:
        return 0.0, 0.0, 0.0
    a = a / a[0] * len(x) / np.maximum(len(x) - np.arange(len(x)), len(x) * 0.25)
    lag = np.arange(28, 101)  # 60 to 214 a minute
    lag = lag[lag * 4 < len(a)]
    if not len(lag):
        return 0.0, 0.0, 0.0
    at = lambda q: np.interp(q, np.arange(len(a)), a)  # noqa: E731
    score = (at(lag) + 0.5 * at(2 * lag) + 0.25 * at(4 * lag)) * np.exp(-0.5 * (np.log2(lag / 50) / 0.9) ** 2)
    best = lag[int(np.argmax(score))]
    fine = np.linspace(best - 1, best + 1, 201)
    best = fine[int(np.argmax(sum(at(k * fine) for k in (1, 2, 4, 8) if k * best < len(a) - 9)))]
    phases = np.arange(int(best))
    comb = [on[np.round(np.arange(p, len(on) - 1, best)).astype(int)].mean() for p in phases]
    first = float(phases[int(np.argmax(comb))])
    sure = float(np.clip((max(comb) / (on.mean() + 1e-9) - 1) / 4, 0, 1))
    return round(6000 / float(best), 2), round(first / 100, 3), round(sure, 2)


def loops(m: np.ndarray, s: np.ndarray, bpm: float, first: float) -> list[dict]:
    """Places where the music could jump back unnoticed: the two seconds after both ends sound the same."""
    beat = 60 / bpm if bpm else 0.5
    span, look = len(m) / RATE, 200
    if span < 12:
        return []
    grid = np.arange(first, span - 2.2, beat * 4 if bpm else 1.0)
    z = s - s.mean(0)
    v = {}
    for t in grid:
        i = int(t * 100)
        p = z[i:i + look]
        if len(p) == look:
            v[float(t)] = p[::4].ravel() / (np.linalg.norm(p[::4]) + 1e-9)
    ts, out = sorted(v), []
    for i, a in enumerate(ts):
        if a > span * 0.45:
            break
        for b in ts[i + 1:]:
            if b - a >= max(8, span * 0.35):
                out.append((float(v[a] @ v[b]), a, b))
    out.sort(key=lambda q: (-round(q[0], 2), -(q[2] - q[1])))
    good = []
    for like, a, b in out[:40]:  # line the two ends up to the sample, so the join has no tick
        i, k, r = samples(a) if a else 0, samples(0.12), samples(0.006 if bpm else 0.03)
        lo = cut(m, "low", 3000)
        ref = lo[i:i + k]
        j = samples(b)
        if j + k + r >= len(m) or len(ref) < k or not ref.any():
            continue
        near = lo[j - r:j + k + r]
        c = np.correlate(near, ref, "valid") / np.sqrt(np.maximum(np.convolve(near ** 2, np.ones(k), "valid") * (ref ** 2).sum(), 1e-12))
        end = (j - r + int(np.argmax(c))) / RATE if c.max() > 0.6 else b
        if all(abs(end - g["end"]) > 1 or abs(a - g["start"]) > 1 for g in good):
            good.append({"start": round(a, 4), "end": round(end, 4), "seconds": round(end - a, 2), "likeness": round(like, 2)})
        if len(good) == 4:
            break
    return good


def study(x: np.ndarray) -> dict:
    m = dsp.mono(x)
    s = _spectra(np.concatenate([np.zeros(1024), m]))  # shifted, because a window hears a hit when the hit reaches its middle
    on = _onsets(_spectra(np.concatenate([np.zeros(256), m]), 512))
    bpm, first, sure = pulse(on)
    top = float(np.percentile(on, 99.5)) + 1e-9
    hits = [round(i / 100, 2) for i in range(1, len(on) - 1) if on[i] > 0.45 * top and on[i] >= on[i - 1] and on[i] > on[i + 1]]
    apart: list[float] = []
    for h in hits:
        if not apart or h - apart[-1] > 0.12:
            apart.append(h)
    out = {"report": meters.report(x), "bpm": bpm if sure > 0.15 else 0.0, "firstBeat": first if sure > 0.15 else 0.0, "sure": sure, "bar": round(240 / bpm, 4) if bpm and sure > 0.15 else None, "onsets": apart, "loops": loops(m, s, bpm if sure > 0.15 else 0.0, first)}
    lu = meters.lufs(meters.power(x if x.ndim == 2 else np.stack([x, x], 1), 3.0, 1.0))
    out["energy"] = [round(float(v), 1) for v in lu]  # one number a second: where it is calm, where it is big
    return out
