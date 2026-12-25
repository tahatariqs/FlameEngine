"""Pictures of sound, so that something which cannot hear can still look: loudness over time, and every pitch over time."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .meters import moments
from .synth import RATE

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
    def band(c, power, a, b, i, j):
        if j - i < 1:
            return power[:, min(max(i, 1), len(f) - 1)] * (b - a) / f[1]
        return c[:, j] - c[:, i]
    for r in range(height):
        a, b = rows[r + 1], rows[r]
        i, j = np.searchsorted(f, [a, b])
        short_ = np.clip(np.log2(a / 450) / 1.6, 0, 1)  # from the long window to the short one between 450 and 1400 Hz, without a seam
        out[r] = (0 if short_ == 1 else (1 - short_) * band(cl, lo, a, b, i, j)) + (0 if short_ == 0 else short_ * band(ch, hi, a, b, i, j))
    d = 10 * np.log10(out + 1e-9)
    top = d.max() if top is None else top
    u = np.clip((d - top + span) / span, 0, 1) * (len(RAMP) - 1)
    i = np.minimum(u.astype(int), len(RAMP) - 2)
    return (RAMP[i] + (RAMP[i + 1] - RAMP[i]) * (u - i)[..., None]).astype(np.uint8), top


def draw(x: np.ndarray, title: str = "", width: int = 1200, wave: int = 110, spec: int = 260, marks: dict | None = None, rows: list | None = None, peak: float | None = None, start: float = 0.0) -> Image.Image:
    """One sound: its name, waveform and spectrogram, with labelled moments. `rows` adds text under it."""
    left, gap, how = 46, 6, 64
    text, w, secs = rows or [], width - left - 10, len(x) / RATE
    names, ends = [], []  # names of moments that lie close together go under each other instead of over each other
    for name, at in sorted((marks or {}).items(), key=lambda m: m[1]):
        if start <= at <= start + secs:
            xx, name = left + int((at - start) / max(secs, 1e-6) * w), str(name)[:22]
            wide = font(11).getlength(name) + 8
            xx_ = min(xx + 3, width - int(wide))
            row = next((i for i, e in enumerate(ends) if e <= xx_), len(ends))
            if row < 5:
                ends[row:row + 1] = [xx_ + wide]
                names.append((xx, xx_, row, name))
    top = 30 + (13 * (len(ends) - 1) + 6 if len(ends) > 1 else 0)
    img = Image.new("RGB", (width, top + wave + gap + how + gap + spec + 26 + 18 * len(text)), PAPER)
    d = ImageDraw.Draw(img)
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
    # how loud it is to an ear, from the loudest moment down to 48 dB under it: the shape a listener follows
    y0 = top + wave + gap
    t, v = moments(st)
    if len(t):
        v = np.interp(np.linspace(0, secs, w), t, np.maximum(v, -120))
        high = float(v.max())
        for down in (12, 24, 36):
            d.line([(left, y0 + how * down / 48), (left + w, y0 + how * down / 48)], (38, 40, 52))
            d.text((4, y0 + how * down / 48 - 7), f"-{down} dB", DIM, font(11))
        line = [(left + i, y0 + how * min(1, (high - float(u)) / 48)) for i, u in enumerate(v)]
        d.polygon([(left, y0 + how), *line, (left + w - 1, y0 + how)], (52, 58, 46))
        d.line(line, (190, 226, 130), 2)
    y0 += how + gap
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
    for xx, at_, row, name in names:
        for yy in range(29 + 13 * row, y0 + spec, 6):
            d.line([(xx, yy), (xx, yy + 2)], HOT)
        d.text((at_, 28 + 13 * row), name, HOT, font(11))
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
