"""Pictures of sound, so that something which cannot hear can still look: loudness over time, and every pitch over time."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .synth import RATE, curve  # noqa: F401

INK, PAPER, DIM, HOT = (232, 234, 240), (17, 18, 24), (96, 100, 116), (255, 196, 92)
RAMP = np.array([(8, 8, 20), (40, 18, 78), (112, 31, 110), (190, 54, 84), (243, 120, 50), (252, 200, 80), (255, 255, 220)], float)
MARKS = [(100, "100"), (250, "250"), (1000, "1k"), (4000, "4k"), (12000, "12k")]


def font(size: int):
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def spectrogram(x: np.ndarray, width: int, height: int, low: float = 30, high: float = 20000, span: float = 78, top: float | None = None):
    """(picture array height x width x 3, loudest value in dB). Pitch runs upward in octaves; brightness is loudness."""
    m = x.mean(1) if x.ndim == 2 else x
    n = 4096
    m = np.pad(m, n // 2)
    at = np.linspace(0, max(len(m) - n - 1, 0), width).astype(int)
    f = np.fft.rfftfreq(n, 1 / RATE)
    rows = np.geomspace(high, low, height + 1)
    win = np.hanning(n)
    short = np.zeros(n)
    short[n // 2 - 512:n // 2 + 512] = np.hanning(1024) * 2  # high pitches use a short window, so hits stay sharp in time
    lo = np.abs(np.fft.rfft(np.stack([m[i:i + n] for i in at]) * win, axis=1)) ** 2
    hi = np.abs(np.fft.rfft(np.stack([m[i:i + n] for i in at]) * short, axis=1)) ** 2
    cl, ch = (np.concatenate([np.zeros((len(at), 1)), np.cumsum(p, 1)], 1) for p in (lo, hi))
    out = np.empty((height, len(at)))
    for r in range(height):
        a, b = rows[r + 1], rows[r]
        i, j = np.searchsorted(f, [a, b])
        c = ch if a > 700 else cl
        if j - i < 1:
            k = min(max(i, 1), len(f) - 1)
            out[r] = lo[:, k] * (b - a) / f[1]
        else:
            out[r] = c[:, j] - c[:, i]
    d = 10 * np.log10(out + 1e-9)
    top = d.max() if top is None else top
    u = np.clip((d - top + span) / span, 0, 1) * (len(RAMP) - 1)
    i = np.minimum(u.astype(int), len(RAMP) - 2)
    return (RAMP[i] + (RAMP[i + 1] - RAMP[i]) * (u - i)[..., None]).astype(np.uint8), top


def draw(x: np.ndarray, title: str = "", width: int = 1200, wave: int = 110, spec: int = 260, marks: dict | None = None, rows: list | None = None, peak: float | None = None, start: float = 0.0) -> Image.Image:
    """One sound: its name, waveform and spectrogram, with labelled moments. `rows` adds text under it."""
    left, top, gap = 46, 30, 6
    text = rows or []
    img = Image.new("RGB", (width, top + wave + gap + spec + 26 + 18 * len(text)), PAPER)
    d, w = ImageDraw.Draw(img), width - left - 10
    secs = len(x) / RATE
    d.text((left, 7), title, INK, font(15))
    st = x if x.ndim == 2 else np.stack([x, x], 1)
    p = peak or max(float(np.abs(st).max()), 1e-6)
    edges = np.linspace(0, len(st), w + 1).astype(int)
    half = wave // 4
    for c in range(2):
        mid = top + half + c * wave // 2
        for i in range(w):
            seg = st[edges[i]:max(edges[i + 1], edges[i] + 1), c]
            if len(seg):
                a, b = float(seg.max()) / p, float(seg.min()) / p
                r = float(np.sqrt((seg ** 2).mean())) / p
                d.line([(left + i, mid - a * half), (left + i, mid - b * half)], (70, 120, 190))
                d.line([(left + i, mid - r * half), (left + i, mid + r * half)], (140, 200, 255))
        d.text((8, mid - 7), "LR"[c], DIM, font(12))
    y0 = top + wave + gap
    s, _ = spectrogram(x, w, spec)
    img.paste(Image.fromarray(s), (left, y0))
    for hz, name in MARKS:
        y = y0 + int(spec * (np.log(20000 / hz) / np.log(20000 / 30)))
        d.line([(left - 5, y), (left, y)], DIM)
        d.text((4, y - 7), name, DIM, font(11))
    step = next(s for s in (0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60) if secs / s <= 16)
    for k in range(int(secs / step) + 1):
        xx = left + int(k * step / max(secs, 1e-6) * w)
        d.line([(xx, y0 + spec), (xx, y0 + spec + 4)], DIM)
        d.text((xx + 2, y0 + spec + 5), f"{start + k * step:.2f}".rstrip("0").rstrip("."), DIM, font(11))
    last = -100
    for name, at in sorted((marks or {}).items(), key=lambda m: m[1]):
        if start <= at <= start + secs:
            xx = left + int((at - start) / max(secs, 1e-6) * w)
            for yy in range(top, y0 + spec, 6):
                d.line([(xx, yy), (xx, yy + 2)], HOT)
            if xx - last > 40:
                d.text((xx + 3, top - 1), str(name)[:18], HOT, font(11))
                last = xx
    for i, t in enumerate(text):
        d.text((left, y0 + spec + 22 + 18 * i), t, INK, font(13))
    return img


def stack(images: list[Image.Image], gap: int = 8) -> Image.Image:
    out = Image.new("RGB", (max(i.width for i in images), sum(i.height + gap for i in images)), (0, 0, 0))
    y = 0
    for i in images:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def save(img: Image.Image, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, quality=88)
    return path
