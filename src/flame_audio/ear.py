"""A machine ear: says what a sound resembles, second by second.

It is YAMNet (Google, Apache-2.0), a small network trained on two million labelled clips, run here with nothing but numpy. It can tell a
roar from an engine and a splash from static. It has no taste: a high score means "this is recognisable", never "this sounds good"."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

RATE, WIN, HOP, FFT, MELS = 16000, 400, 160, 512, 64
STRIDES = {1: 2, 3: 2, 5: 2, 7: 2, 13: 2}


@lru_cache(1)
def _net() -> dict:
    with np.load(Path(__file__).parent / "data" / "ear.npz") as z:
        return {k: z[k] if k == "names" else z[k].astype(np.float32) for k in z.files}


def names() -> list[str]:
    return [str(x) for x in _net()["names"]]


@lru_cache(1)
def _mel() -> np.ndarray:
    def mel(hz):
        return 1127.0 * np.log1p(np.asarray(hz) / 700.0)
    freqs = mel(np.linspace(0, RATE / 2, FFT // 2 + 1))
    edges = np.linspace(mel(125.0), mel(7500.0), MELS + 2)
    up = (freqs[:, None] - edges[:-2]) / (edges[1:-1] - edges[:-2])
    down = (edges[2:] - freqs[:, None]) / (edges[2:] - edges[1:-1])
    m = np.maximum(0, np.minimum(up, down))
    m[0] = 0
    return m.astype(np.float32)


def _patches(x: np.ndarray) -> np.ndarray:
    first = int((0.96 + 0.025 - 0.010) * RATE)
    n = max(len(x), first)
    hop = int(0.48 * RATE)
    n = first + int(np.ceil((n - first) / hop)) * hop
    x = np.pad(x, (0, n - len(x)))
    frames = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP]
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(WIN) / WIN)
    logmel = np.log(np.abs(np.fft.rfft(frames * window, FFT)).astype(np.float32) @ _mel() + 0.001)
    return np.stack([logmel[i:i + 96] for i in range(0, len(logmel) - 95, 48)])


def _pad(x, stride):
    """TensorFlow's "same" padding for a 3x3 filter: with stride 2 on an even size it pads after, not before."""
    def p(n):
        total = max((int(np.ceil(n / stride)) - 1) * stride + 3 - n, 0)
        return total // 2, total - total // 2
    return np.pad(x, ((0, 0), p(x.shape[1]), p(x.shape[2]), (0, 0)))


def _mix(x, k):
    return (x.reshape(-1, x.shape[-1]) @ k).reshape(*x.shape[:-1], -1)


def _run(x: np.ndarray) -> np.ndarray:
    w = _net()
    x = _pad(x[..., None], 2)
    h, v = (x.shape[1] - 1) // 2, (x.shape[2] - 1) // 2
    nine = np.concatenate([x[:, i:i + 2 * h:2, j:j + 2 * v:2] for i in range(3) for j in range(3)], -1)
    x = np.maximum(_mix(nine, w["c1"].reshape(9, 32)) + w["c1b"], 0)
    for n in range(2, 15):
        s, k = STRIDES.get(n, 1), w[f"d{n}"]
        x = _pad(x, s)
        h, v = (x.shape[1] - 3) // s + 1, (x.shape[2] - 3) // s + 1
        y = sum(x[:, i:i + (h - 1) * s + 1:s, j:j + (v - 1) * s + 1:s] * k[i, j] for i in range(3) for j in range(3))
        x = np.maximum(_mix(np.maximum(y + w[f"d{n}b"], 0), w[f"p{n}"]) + w[f"p{n}b"], 0)
    z = x.mean((1, 2)) @ w["out"] + w["outb"]
    return 1 / (1 + np.exp(-np.clip(z, -60, 60)))


def scores(x: np.ndarray, rate: int) -> tuple[np.ndarray, np.ndarray]:
    """(middle of each window in seconds, score of every class in every window). Loudness is evened out first: the network was
    trained on ordinary clips, and how loud a layer sits in your mix says nothing about what it is."""
    from math import gcd

    from scipy.signal import resample_poly
    x = np.asarray(x, dtype=np.float32)
    x = x.mean(1) if x.ndim == 2 else x
    g = gcd(rate, RATE)
    x = resample_poly(x, RATE // g, rate // g).astype(np.float32) if rate != RATE else x
    peak = np.abs(x).max() if len(x) else 0
    if peak < 1e-5:
        return np.zeros(1), np.zeros((1, len(names())), np.float32)
    p = _patches(x / peak * 0.7)
    out = np.concatenate([_run(p[i:i + 8]) for i in range(0, len(p), 8)])
    return np.arange(len(p)) * 0.48 + 0.4875, out


def hears(x: np.ndarray, rate: int, top: int = 5) -> list[tuple[str, float]]:
    """The names this sound resembles most: its best moment for each class."""
    _, s = scores(x, rate)
    best = s.max(0)
    return [(names()[i], round(float(best[i]), 3)) for i in np.argsort(-best)[:top]]


def score(x: np.ndarray, rate: int, *want: str) -> float:
    """How strongly it resembles any of these class names, 0 to 1."""
    _, s = scores(x, rate)
    n = names()
    if bad := [w for w in want if w not in n]:
        raise KeyError(bad[0])
    return round(float(max(s[:, n.index(w)].max() for w in want)), 3)
