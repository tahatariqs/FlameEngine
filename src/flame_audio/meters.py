"""Numbers an ear would agree with: loudness as broadcasters measure it (ITU-R BS.1770-4), peaks, balance and movement."""
from __future__ import annotations

import math

import numpy as np
from scipy.signal import sosfilt

from .synth import RATE, awake, biquad, cut, samples

SILENT = -70.0
BANDS = {"sub": (20, 60), "bass": (60, 160), "low mids": (160, 500), "mids": (500, 2000), "presence": (2000, 6000), "air": (6000, 18000)}
_K = np.concatenate([biquad("highshelf", 1681.97, 0.7072, 3.99984), biquad("high", 38.135, 0.5003)])


def power(x: np.ndarray, window: float, hop: float) -> np.ndarray:
    """K-weighted energy per window, both channels added."""
    x = x if x.ndim == 2 else np.stack([x, x], 1) * math.sqrt(0.5)
    y = sosfilt(_K, x, axis=0) ** 2
    c = np.concatenate([[0], np.cumsum(y.sum(1))])
    w, h = samples(window), samples(hop)
    if len(x) < w:
        return np.array([c[-1] / w])
    i = np.arange(0, len(x) - w + 1, h)
    return (c[i + w] - c[i]) / w


def lufs(p) -> np.ndarray:
    return -0.691 + 10 * np.log10(np.maximum(p, 1e-10))


def loudness(x: np.ndarray) -> float:
    """Integrated loudness: silence and quiet passages do not drag the number down."""
    p = power(x, 0.4, 0.1)
    p = p[lufs(p) > SILENT]
    if not len(p):
        return SILENT
    q = p[lufs(p) > lufs(p.mean()) - 10]
    return float(lufs((q if len(q) else p).mean()))


def loudest(x: np.ndarray) -> float:
    """The loudest 0.4 seconds."""
    a, b = awake(x)
    if not b:
        return SILENT
    x = x[max(0, a - samples(0.4)):b + samples(0.4)]
    return float(lufs(power(x, 0.4, 0.05)).max())


def moments(x: np.ndarray, hop: float = 0.02, window: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    p = power(x, window, hop)
    return np.arange(len(p)) * hop + window / 2, lufs(p)


def bands(x: np.ndarray) -> dict:
    """How the energy is shared, in dB under the whole."""
    m = x.mean(1) if x.ndim == 2 else x
    n = min(len(m), 2 ** 19)
    m = m if len(m) <= n else m[:n]
    p = np.abs(np.fft.rfft(m * np.hanning(len(m)) if len(m) > 4096 else m, max(len(m), 8192))) ** 2
    f = np.fft.rfftfreq(max(len(m), 8192), 1 / RATE)
    total = max(p.sum(), 1e-20)
    return {k: round(10 * math.log10(max(p[(f >= a) & (f < b)].sum() / total, 1e-9)), 1) for k, (a, b) in BANDS.items()}


def centroid(x: np.ndarray) -> float:
    m = x.mean(1) if x.ndim == 2 else x
    p = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / RATE)
    return float((p * f).sum() / max(p.sum(), 1e-20))


def hits(x: np.ndarray, least: float = 5.0, apart: float = 0.09) -> list[tuple[float, float]]:
    """Moments where a sound starts or jumps: (time, how far it jumped in dB)."""
    m = x if x.ndim == 1 else x.mean(1)
    k = samples(0.005)
    e = np.add.reduceat(m * m, np.arange(0, len(m), k)) / k
    d = 10 * np.log10(e + 1e-9 + e.max() * 1e-6)
    was = np.array([np.median(d[max(0, i - 8):i]) if i else -120 for i in range(len(d))])
    now = np.array([d[i:i + 2].max() for i in range(len(d))])
    rise, out = now - was, []
    for i in np.argsort(-rise):
        if rise[i] < least:
            break
        t = float(i * k / RATE)
        if d[i:i + 3].max() > d.max() - 34 and all(abs(t - o) > apart for o, _ in out):
            out.append((round(t, 3), round(float(rise[i]), 1)))
    return sorted(out)


def report(x: np.ndarray) -> dict:
    from .dsp import true_peak
    st = x if x.ndim == 2 else np.stack([x, x], 1)
    peak = float(np.abs(st).max()) if len(st) else 0.0
    rms = float(np.sqrt((st ** 2).mean())) if len(st) else 0.0
    short = lufs(power(st, min(3.0, max(0.4, len(st) / RATE)), 0.1))
    quick = lufs(power(st, 0.4, 0.1))
    alive = quick[quick > SILENT]
    l, r = st[:, 0], st[:, 1]
    den = math.sqrt(float((l * l).sum() * (r * r).sum()))
    up = np.stack([cut(st[:, c], "high", 250) for c in (0, 1)], 1) if len(st) else st  # the deep end is in the middle on purpose and would hide how wide the rest is
    side = float(((up[:, 0] - up[:, 1]) ** 2).sum() / max(((up[:, 0] + up[:, 1]) ** 2).sum(), 1e-12))
    return {"seconds": round(len(st) / RATE, 3), "loudness": round(loudness(st), 1), "loudest": round(float(quick.max()), 1), "shortTerm": round(float(short.max()), 1),
            "range": round(float(np.percentile(alive, 95) - np.percentile(alive, 10)), 1) if len(alive) > 3 else 0.0, "peak": round(20 * math.log10(max(peak, 1e-7)), 2),
            "truePeak": round(20 * math.log10(max(true_peak(st), 1e-7)), 2), "crest": round(20 * math.log10(max(peak, 1e-7) / max(rms, 1e-9)), 1), "bands": bands(st), "centre": round(centroid(st)),
            "leftRight": round(10 * math.log10(max((l * l).sum(), 1e-12) / max((r * r).sum(), 1e-12)), 1), "together": round(float((l * r).sum() / den), 2) if den > 1e-9 else 1.0, "width": round(side, 2),
            "offset": round(float(np.abs(st.mean(0)).max()), 5)}
