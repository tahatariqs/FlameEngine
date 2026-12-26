"""Processors. Each takes a sound (mono or stereo, float64, 48 kHz) and gives back one of the same kind.

EFFECTS lists every one with its controls; a layer's `chain` names them: [{"fx": "lowpass", "hz": 800}, {"fx": "space", "kind": "cave"}]."""
from __future__ import annotations

import inspect
import math
from functools import lru_cache

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import fftconvolve, resample_poly, sosfilt

from . import acoustics
from .synth import NYQUIST, RATE, TAU, biquad, curve, cut, db, fade, samples, times, wander

EFFECTS: dict[str, tuple] = {}


def fx(about: str, **ranges):
    """Registers a processor. `ranges` gives (lowest, highest) for numbers or a list of choices; they are enforced."""
    def deco(fn):
        EFFECTS[fn.__name__.rstrip("_")] = (fn, about, ranges)
        return fn
    return deco


def stereo(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 2 else np.stack([x, x], 1)


def mono(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 1 else x.mean(1)


def each(x, fn):
    return fn(x) if x.ndim == 1 else np.stack([fn(x[:, i]) for i in range(x.shape[1])], 1)


def env_like(e, x):
    return e if x.ndim == 1 else e[:, None]


# --- tone -------------------------------------------------------------------------------------------------------------
@fx("keeps what is below a pitch; give a curve to sweep it", hz=(20, 23000), q=(0.3, 20), order=(1, 4))
def lowpass(x, hz=1000, q=0.7071, order=1):
    return cut(x, "low", hz, q, int(order))


@fx("keeps what is above a pitch", hz=(10, 20000), q=(0.3, 20), order=(1, 4))
def highpass(x, hz=100, q=0.7071, order=1):
    return cut(x, "high", hz, q, int(order))


@fx("keeps a band around a pitch; high q rings", hz=(20, 20000), q=(0.3, 60), order=(1, 4))
def bandpass(x, hz=1000, q=1.0, order=1):
    return cut(x, "band", hz, q, int(order))


@fx("removes a band around a pitch", hz=(20, 20000), q=(0.3, 60))
def notch(x, hz=1000, q=4.0):
    return cut(x, "notch", hz, q)


@fx("equaliser: lifts or lowers a region", hz=(20, 20000), gain=(-36, 24), q=(0.2, 20), kind=["peak", "lowshelf", "highshelf"])
def eq(x, hz=1000, gain=3.0, q=1.0, kind="peak"):
    return each(x, lambda v: sosfilt(biquad(kind, hz, q, gain), v))


@fx("one knob from dark (-1) to bright (+1), pivoting around the middle", amount=(-1, 1))
def tilt(x, amount=0.3):
    return eq(eq(x, 250, -7 * amount, 0.6, "lowshelf"), 2500, 7 * amount, 0.6, "highshelf")


@fx("tames a region only while it is too loud (harshness, boom)", hz=(20, 20000), q=(0.3, 10), above=(-60, 0), ratio=(1, 20))
def dynamic_eq(x, hz=3200, q=1.0, above=-24.0, ratio=3.0):
    band = cut(x, "band", hz, q)
    return x + band * (env_like(gain_of(band, above, ratio, 0.003, 0.08), x) - 1)


# --- level -------------------------------------------------------------------------------------------------------------
def follow(x: np.ndarray, attack: float, release: float) -> np.ndarray:
    """How loud it is from moment to moment (peak), measured every 32 samples and joined smoothly."""
    a, step = np.abs(x) if x.ndim == 1 else np.abs(x).max(1), 32
    n = len(a)
    blocks = np.pad(a, (0, -n % step)).reshape(-1, step).max(1).tolist()
    up, down, e, out = math.exp(-step / max(attack * RATE, 1)), math.exp(-step / max(release * RATE, 1)), 0.0, []
    for v in blocks:
        k = up if v > e else down
        e = v + (e - v) * k
        out.append(e)
    return np.interp(np.arange(n), np.arange(len(out)) * step + step / 2, out)


def gain_of(key: np.ndarray, above: float, ratio: float, attack: float, release: float, knee: float = 6.0) -> np.ndarray:
    level = 20 * np.log10(np.maximum(follow(key, attack, release), 1e-7))
    over = level - above
    soft = np.where(over < -knee / 2, 0, np.where(over > knee / 2, over, (over + knee / 2) ** 2 / (2 * knee)))
    return 10 ** (-soft * (1 - 1 / ratio) / 20)


@fx("evens out loudness; `key` in a mix may be another layer (sidechain)", above=(-60, 0), ratio=(1, 30), attack=(0.0001, 0.5), release=(0.005, 3), makeup=(-12, 24), blend=(0, 1))
def compress(x, above=-18.0, ratio=4.0, attack=0.005, release=0.12, makeup=0.0, blend=1.0, key=None):
    g = env_like(gain_of(x if key is None else key, above, ratio, attack, release), x)
    return x * (1 - blend + blend * g * db(makeup))


@fx("compresses lows, mids and highs separately: density without pumping", above=(-60, 0), ratio=(1, 20), low=(60, 500), high=(1000, 9000))
def multiband(x, above=-22.0, ratio=3.0, low=180, high=3200):
    lo = cut(x, "low", low, order=2)
    hi = cut(x, "high", high, order=2)
    mid = x - lo - hi
    return compress(lo, above, ratio, 0.02, 0.2) + compress(mid, above, ratio, 0.008, 0.12) + compress(hi, above - 6, ratio, 0.002, 0.08)


@fx("brings up what is hidden behind the loud parts, in four pitch regions: grit, air and tail come forward and the hit stays as it is. This is the thickness finished sounds have", amount=(0, 1), reach=(3, 40))
def dense(x, amount=0.5, reach=20.0):
    """Loud moments are left alone; quieter ones are lifted toward them, each pitch region by itself, down to `reach` dB below."""
    s, two = stereo(x), np.ndim(x) == 2
    lows = [np.stack([cut(s[:, c], "low", hz, order=1) for c in (0, 1)], 1) for hz in (160, 900, 4500)] + [s]
    out, before = np.zeros_like(s), 0.0
    for low in lows:
        band = low - before
        before = low
        e = follow(np.sqrt((band ** 2).sum(1)), 0.003, 0.09)
        top = e.max()
        if top < 1e-9:
            continue
        down = -20 * np.log10(np.maximum(e / top, 1e-6))
        up = np.where(down < reach, down, np.maximum(reach - 1.6 * (down - reach), 0)) * 0.55 * amount  # what is nearly silence stays silence
        out += band * (10 ** (up / 20))[:, None]
    return out if two else out.mean(1)


@fx("closes when it gets quiet, which removes hiss between sounds", below=(-90, 0), release=(0.005, 2), floor=(-90, 0))
def gate(x, below=-50.0, release=0.08, floor=-60.0):
    e = 20 * np.log10(np.maximum(follow(x, 0.001, release), 1e-7))
    open_ = np.clip((e - below) / 6 + 1, 0, 1)
    return x * env_like(db(floor) + (1 - db(floor)) * uniform_filter1d(open_, samples(0.004)), x)


@fx("expands: quiet parts get quieter, loud parts stay", below=(-60, 0), ratio=(1, 10))
def expand(x, below=-24.0, ratio=2.0):
    e = 20 * np.log10(np.maximum(follow(x, 0.002, 0.08), 1e-7))
    return x * env_like(10 ** (np.minimum(e - below, 0) * (ratio - 1) / 20), x)


@fx("sharpens or softens the hit (punch) and the ring after it (body), in dB", punch=(-18, 18), body=(-18, 18))
def transient(x, punch=4.0, body=0.0):
    fast, slow = follow(x, 0.0005, 0.03), follow(x, 0.02, 0.18)
    r = np.clip(np.log2((fast + 1e-5) / (slow + 1e-5)), -1, 2)
    return x * env_like(10 ** ((punch * np.clip(r, 0, 1) + body * np.clip(-r, 0, 1)) / 20), x)


@fx("rides the loudness slowly toward a level", target=(-40, -6), speed=(0.1, 5))
def level(x, target=-20.0, speed=0.8):
    m = mono(x)
    k = samples(speed)
    rms = np.sqrt(uniform_filter1d(m * m, k) + 1e-10)
    return x * env_like(np.clip(db(target) / rms, 0.1, 6), x)


def true_peak(x: np.ndarray) -> float:
    """The peak between the samples, which is what a speaker plays: measured at four times the rate."""
    if not len(x):
        return 0.0
    return float(max(np.abs(resample_poly(v, 4, 1)).max() for v in (x.T if x.ndim == 2 else [x])))


@fx("a ceiling nothing passes, looking ahead so it does not crackle", ceiling=(-24, 0), release=(0.01, 1), drive=(0, 24))
def limit(x, ceiling=-1.0, release=0.09, drive=0.0):
    x = x * db(drive)
    c = db(ceiling)
    peak = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    up = np.maximum(peak, np.abs(resample_poly(x, 2, 1, axis=0)).reshape(len(peak), 2, -1).max((1, 2)))  # peaks between samples count too
    want = np.minimum(1, c / np.maximum(up, 1e-9))
    look = samples(0.0025)
    hold = minimum_filter1d(want, 2 * look + 1)
    k = math.exp(-1 / (release * RATE))
    step, low, out = 16, 1.0, []
    for v in np.pad(hold, (0, -len(hold) % step), constant_values=1).reshape(-1, step).min(1).tolist():
        low = min(v, 1 - (1 - low) * k ** step)
        out.append(low)
    g = np.minimum(np.repeat(out, step)[:len(hold)], hold)
    g = uniform_filter1d(uniform_filter1d(g, look), look)
    y = x * env_like(g, x)
    return np.clip(y, -c, c)


# --- colour ----------------------------------------------------------------------------------------------------------------
def shaped(x, fn, over: int = 4):
    """Bending a waveform makes new high pitches; doing it at four times the rate keeps them from folding back as grit."""
    return resample_poly(fn(resample_poly(x, over, 1, axis=0)), 1, over, axis=0)[:len(x)]


@fx("warmth and thickness: soft overload, louder on small speakers", drive=(0, 48), bias=(-0.5, 0.5), blend=(0, 1))
def saturate(x, drive=8.0, bias=0.0, blend=1.0):
    peak = max(np.abs(x).max(), 1e-9)
    g = db(drive)
    y = shaped(x / peak, lambda v: (np.tanh(g * v + bias) - math.tanh(bias)) / math.tanh(g + abs(bias)))
    return (x * (1 - blend) + y * peak * blend) if len(y) == len(x) else x


@fx("hard, torn overload", drive=(0, 60), blend=(0, 1), tone=(500, 20000))
def distort(x, drive=24.0, blend=1.0, tone=9000):
    peak = max(np.abs(x).max(), 1e-9)
    y = shaped(x / peak, lambda v: np.clip(np.arctan(v * db(drive)) * 0.9, -1, 1) - 0.12 * np.sin(np.clip(v * db(drive), -8, 8)))
    return x * (1 - blend) + cut(y, "low", tone) * peak * blend


@fx("adds octaves above the bass so a phone can suggest it", hz=(40, 300), amount=(0, 2))
def bass_for_phones(x, hz=120, amount=0.7):
    low = cut(x, "low", hz, order=2)
    peak = max(np.abs(low).max(), 1e-9)
    h = shaped(low / peak, lambda v: np.abs(v) * v * 0.6 + np.tanh(3.2 * v) - v)
    return x + amount * peak * cut(cut(h, "high", hz * 1.4, order=2), "low", hz * 9)


@fx("fewer steps and a lower rate: an old game console", bits=(1, 16), rate=(500, 48000), blend=(0, 1))
def crush(x, bits=8.0, rate=11025, blend=1.0):
    peak = max(np.abs(x).max(), 1e-9)
    hold = (np.arange(len(x)) / RATE * rate).astype(int) / rate * RATE
    y = x[np.minimum(hold.astype(int), len(x) - 1)]
    q = 2 ** (bits - 1)
    return x * (1 - blend) + np.round(y / peak * q) / q * peak * blend


@fx("multiplies by a tone: metallic, robotic, alien", hz=(1, 8000), blend=(0, 1))
def ringmod(x, hz=220, blend=0.6):
    return x * (1 - blend + blend * env_like(np.sin(TAU * np.cumsum(curve(hz, len(x))) / RATE), x))


@fx("loudness wobble; give rate a curve to speed it up", rate=(0.05, 90), depth=(0, 1), shape=["sine", "random", "pulse"], seed=(0, 1e9))
def tremolo(x, rate=6.0, depth=0.5, shape="sine", seed=0):
    p = np.cumsum(curve(rate, len(x))) / RATE
    if shape == "random":
        k = np.random.default_rng(int(seed)).uniform(0, 1, int(p[-1]) + 3)
        w = np.interp(p, np.arange(len(k)), k)
    else:
        w = 0.5 + 0.5 * np.sin(TAU * p)
        w = w ** 3 if shape == "pulse" else w
    return x * env_like(1 - depth * w, x)


def _tap(v, delay):
    """Reads a sound `delay` samples ago, where the delay may move."""
    i = np.arange(len(v)) - delay
    j = np.floor(i).astype(int)
    u = i - j
    ok = (j >= 0) & (j < len(v) - 1)
    j = np.where(ok, j, 0)
    return np.where(ok, v[j] * (1 - u) + v[np.minimum(j + 1, len(v) - 1)] * u, 0)


@fx("several drifting copies: wide and silky", depth=(0, 20), rate=(0.05, 8), voices=(1, 6), blend=(0, 1))
def chorus(x, depth=6.0, rate=0.6, voices=3, blend=0.5):
    x, t = stereo(x), times(len(x))
    wet = np.zeros_like(x)
    for i in range(int(voices)):
        for c in range(2):
            wet[:, c] += _tap(x[:, c], RATE / 1000 * (12 + 5 * i + depth * 0.5 * np.sin(TAU * (rate * (1 + 0.17 * i) * t + i / voices + 0.25 * c))))
    return x * (1 - blend) + wet * blend / math.sqrt(voices)


@fx("jet-like sweep: one very short moving echo", depth=(0, 10), rate=(0.02, 8), feedback=(0, 0.9), blend=(0, 1))
def flanger(x, depth=3.0, rate=0.3, feedback=0.5, blend=0.5):
    t = times(len(x))
    d = RATE / 1000 * (0.6 + depth * (0.5 + 0.5 * np.sin(TAU * rate * t)))

    def one(v):
        w, y = v, np.zeros(len(v))
        for k in range(5):
            w = _tap(w, d)
            y += w * feedback ** k
        return v * (1 - blend * 0.5) + y * blend
    return each(x, one)


@fx("slowly moving hollow notches: dreamy, unreal", rate=(0.02, 8), low=(80, 2000), high=(400, 12000), stages=(2, 10), blend=(0, 1))
def phaser(x, rate=0.4, low=300, high=3000, stages=6, blend=0.7):
    f = low * (high / low) ** (0.5 + 0.5 * np.sin(TAU * rate * times(len(x))))

    def one(v):
        y = v
        for _ in range(int(stages)):
            y = _allpass(y, f)
        return v * (1 - blend / 2) + y * blend / 2
    return each(x, one)


def _allpass(v, f):
    out, xz, yz, step = [], 0.0, 0.0, 16
    g = np.tan(math.pi * np.clip(f[::step], 20, NYQUIST * 0.9) / RATE)
    a = ((g - 1) / (g + 1)).tolist()
    src = v.tolist()
    for b, c in enumerate(a):
        for s in src[b * step:(b + 1) * step]:
            y = c * s + xz - c * yz
            xz, yz = s, y
            out.append(y)
    return np.array(out[:len(v)])


# --- pitch and time ---------------------------------------------------------------------------------------------------------
def _read(x, pos):
    j = np.clip(np.floor(pos).astype(int), 0, len(x) - 1)
    k = np.minimum(j + 1, len(x) - 1)
    u = np.clip(pos - j, 0, 1)
    u = u if x.ndim == 1 else u[:, None]
    return x[j] * (1 - u) + x[k] * u


@fx("plays it faster or slower: 0.5 is an octave lower and twice as big, 2 an octave higher and tiny; a curve bends it like a tape. The layer still lasts its seconds", rate=(0.05, 16))
def speed(x, rate=1.0):
    if isinstance(rate, (list, tuple)):
        r = curve(rate, int(len(x) * 20))
        pos = np.cumsum(r) - r[0]
        pos = pos[:np.searchsorted(pos, len(x) - 1)]
    else:
        pos = np.arange(0, len(x) - 1, float(rate))
    top = float(np.max(np.asarray([p[1] for p in rate]) if isinstance(rate, (list, tuple)) else rate))
    if top > 1.05:
        x = cut(x, "low", NYQUIST * 0.92 / top, order=2)
    return _read(x, pos) if len(pos) else x[:1]


@fx("changes length without changing pitch", factor=(0.1, 12), grain=(0.01, 0.4))
def stretch(x, factor=1.5, grain=0.085):
    """Phase vocoder, with peaks locked so that hits stay hits."""
    if x.ndim == 2:
        a = [stretch(x[:, i], factor, grain) for i in range(2)]
        return np.stack(a, 1)
    n = 2 ** int(round(math.log2(grain * RATE)))
    hop, win = n // 4, np.hanning(n + 1)[:-1]
    y = np.concatenate([np.zeros(n), x, np.zeros(n)])
    pos = np.arange(0, len(y) - n - hop, hop / factor)
    out, ph, om = np.zeros(len(pos) * hop + n), None, TAU * hop * np.arange(n // 2 + 1) / n
    for i, p in enumerate(pos.astype(int)):
        a, b = np.fft.rfft(win * y[p:p + n]), np.fft.rfft(win * y[p + hop:p + hop + n])
        mag = np.abs(b)
        if ph is None:
            ph = np.angle(a)
        d = np.angle(b) - np.angle(a) - om
        ph = ph + om + d - TAU * np.round(d / TAU)
        top = (mag[1:-1] > mag[:-2]) & (mag[1:-1] >= mag[2:])
        k = np.flatnonzero(top) + 1
        if len(k) > 1:  # everything near a peak moves with it
            near = k[np.clip(np.searchsorted((k[1:] + k[:-1]) / 2, np.arange(len(mag))), 0, len(k) - 1)]
            use = np.angle(b) + (ph - np.angle(b))[near]
        else:
            use = ph
        out[i * hop:i * hop + n] += win * np.fft.irfft(mag * np.exp(1j * use), n)
        ph = use
    a = int(n * factor)
    return out[a:a + int(len(x) * factor)] / 1.5


@fx("moves the pitch by semitones and keeps the length", semitones=(-48, 48), grain=(0.01, 0.4))
def pitch(x, semitones=-5.0, grain=0.085):
    r = 2 ** (semitones / 12)
    n = len(x)
    y = speed(stretch(x, r, grain), r) if abs(semitones) > 0.01 else x
    return y[:n] if len(y) >= n else np.concatenate([y, np.zeros((n - len(y), *x.shape[1:]))])


@fx("backwards: suction, dread, magic arriving")
def reverse(x):
    return x[::-1].copy()


@fx("chops it into small overlapping pieces and scatters them: clouds, shimmer, crumble", grain=(0.005, 0.5), density=(2, 400), jitter=(0, 1), spread=(0, 24), length=(0.1, 8), seed=(0, 1e9))
def granulate(x, grain=0.06, density=60, jitter=0.3, spread=0.0, length=1.0, seed=0):
    from .synth import place
    rng = np.random.default_rng(int(seed))
    m, n = mono(x), int(len(x) * length)
    out, k = np.zeros((n, 2)), samples(grain)
    win = np.hanning(k)
    for at in np.arange(0, n / RATE, 1 / density):
        src = (at / length + rng.uniform(-1, 1) * jitter * len(m) / RATE * 0.5) * RATE
        r = 2 ** (rng.uniform(-spread, spread) / 12)
        pos = np.clip(src, 0, len(m) - 2) + np.arange(k) * r
        ok = pos < len(m) - 1
        place(out, np.where(ok, np.interp(pos, np.arange(len(m)), m), 0) * win, at + rng.uniform(0, 1 / density), 1, rng.uniform(-0.8, 0.8))
    return out / max(math.sqrt(density * grain), 1) * 1.3


@fx("passing by: pitch and loudness of something moving past you", speed=(1, 330), near=(0.5, 200), at=(0, 1))
def flyby(x, speed=60.0, near=6.0, at=0.5):
    t = times(len(x))
    s = (t - t[-1] * at) * speed
    r = np.sqrt(s * s + near * near)
    y = _read(x, np.clip(np.arange(len(x)) - (r - r.min()) / 343 * RATE, 0, len(x) - 1))
    pan = np.clip(s / np.maximum(r, 1e-6), -1, 1) * 0.85
    y = mono(y) * near / r
    return y[:, None] * np.stack([np.cos((pan + 1) * math.pi / 4), np.sin((pan + 1) * math.pi / 4)], 1) * 1.414


# --- space ---------------------------------------------------------------------------------------------------------------------
SPACES = {  # seconds to -60 dB in the lows, mids and highs; first echoes (ms); how thick they are; brightness; width
    "room": (0.5, 0.42, 0.28, (4, 28), 60, 7500, 0.7), "hall": (2.4, 2.0, 1.1, (14, 80), 80, 6500, 0.9),
    "cathedral": (6.5, 5.2, 2.2, (30, 160), 90, 5200, 1.0), "cave": (4.2, 3.0, 1.0, (18, 140), 45, 3800, 0.9),
    "arena": (3.4, 2.4, 1.0, (35, 220), 28, 5200, 1.0), "outdoor": (1.9, 1.2, 0.5, (60, 480), 14, 4200, 1.0),
    "canyon": (5.0, 3.4, 1.2, (180, 900), 12, 3400, 1.0), "corridor": (1.7, 1.5, 0.8, (6, 60), 50, 5600, 0.6),
    "tunnel": (3.8, 3.2, 1.3, (10, 120), 60, 3600, 0.5), "underwater": (2.2, 0.7, 0.15, (3, 40), 90, 900, 1.0),
    "forest": (0.9, 0.7, 0.45, (20, 260), 40, 5200, 1.0), "plate": (2.2, 2.6, 2.0, (1, 8), 200, 11000, 1.0),
    "void": (9.0, 6.5, 3.2, (60, 400), 120, 4200, 1.0), "tight": (0.25, 0.2, 0.15, (2, 14), 60, 9000, 0.5)}


@lru_cache(64)
def echo_print(kind: str, size: float = 1.0, seed: int = 0) -> np.ndarray:
    """The fingerprint of a place: what one clap would sound like there, without the clap. Real places are worked out from their walls
    (acoustics.py); a plate, the void and the deep are nowhere, so they are drawn by hand here."""
    if kind in acoustics.places():
        x = acoustics.answer(kind, size, seed)
        return _fair(cut(x, "high", 70 if SPACES[kind][0] < 0.8 else 110, order=1))  # bass left in a tail turns to mud
    lo, mid, hi, (e0, e1), count, bright, width = SPACES[kind]
    rng = np.random.default_rng(1000 + seed + sum(map(ord, kind)))
    lo, mid, hi = lo * size, mid * size, hi * size
    n = samples(min(max(lo, mid) * 1.05, 12))
    t, out = times(n), np.zeros((n, 2))
    for c in range(2):
        w = rng.standard_normal(n)
        parts = (cut(w, "low", 260, order=1) * 1.5, cut(cut(w, "high", 260), "low", 2400), cut(w, "high", 2400) * 0.8)
        out[:, c] = sum(p * 10 ** (-3 * t / r) for p, r in zip(parts, (lo, mid, hi)))
    build = np.clip((t - e0 / 1000) / max(e1 / 1000 * size - e0 / 1000, 1e-3), 0, 1) ** 1.5  # the tail grows out of the first echoes
    out *= build[:, None]
    out /= math.sqrt((out ** 2).sum() / 2)
    early = np.zeros((n, 2))
    for at in e0 + (e1 * size - e0) * rng.power(1.4, count):
        i = samples(at / 1000)
        if i < n - 8:
            g = (e0 + 8) / (at + 8) * rng.choice([-1, 1]) * rng.uniform(0.5, 1)
            p = rng.uniform(-width, width)
            early[i] += g * np.array([math.cos((p + 1) * math.pi / 4), math.sin((p + 1) * math.pi / 4)])
    early = cut(early, "low", bright * 0.9)
    early /= max(math.sqrt((early ** 2).sum() / 2), 1e-9)
    ir = cut(cut(out + 0.9 * early, "low", bright), "high", 130 if lo > 0.8 else 60, order=1)  # bass left in a tail turns to mud
    m = ir.mean(1, keepdims=True)
    return _fair(m + (ir - m) * width)


def _fair(ir: np.ndarray) -> np.ndarray:
    # wet = 1 means a tail as loud as the sound itself, judged as an ear would: evenly over pitch, not over hertz
    k = 1 << 18
    f, h = np.fft.rfftfreq(k, 1 / RATE), (np.abs(np.fft.rfft(ir, k, axis=0)) ** 2).mean(1)
    at = np.geomspace(120, 7000, 60)
    c = np.cumsum(h)
    q = np.searchsorted(f, at)
    return ir / math.sqrt(np.mean([(c[b] - c[a]) / max(b - a, 1) for a, b in zip(q, q[1:])]))


@fx("puts it in a place", kind=list(SPACES), size=(0.2, 3), wet=(0, 1), dry=(0, 1), pre=(0, 0.3), seed=(0, 1e6), tail=(0, 12))
def space(x, kind="hall", size=1.0, wet=0.3, dry=1.0, pre=0.0, seed=0, tail=None):
    """Lets the sound ring on past its own end; `tail` limits by how many seconds."""
    ir = echo_print(kind, float(size), int(seed))
    s = stereo(x)
    w = np.stack([fftconvolve(s[:, c], ir[:, c]) for c in range(2)], 1)
    p = samples(pre) if pre else 0
    out = np.zeros((len(w) + p, 2))
    out[:len(s)] += dry * s
    out[p:p + len(w)] += wet * w
    end = len(s) + samples(tail) if tail is not None else len(out)
    return fade(out[:end], 0, 0.05 if tail is not None else 0.01)


@fx("rings through any sound used as a place (convolution): pass a recording's path", file=None, wet=(0, 1), dry=(0, 1))
def through(x, file="", wet=0.5, dry=0.5):
    from .files import read
    ir = stereo(read(file)[0])
    ir = ir / math.sqrt((ir ** 2).sum() / 2)
    s = stereo(x)
    w = np.stack([fftconvolve(s[:, c], ir[:, c]) for c in range(2)], 1)
    w[:len(s)] *= wet
    w[len(s):] *= wet
    w[:len(s)] += dry * s
    return w


@fx("repeats that fade; `bounce` throws them from side to side", time=(0.01, 3), feedback=(0, 0.95), wet=(0, 1), dark=(300, 20000), bounce=None)
def echo(x, time=0.28, feedback=0.45, wet=0.4, dark=4000, bounce=True):
    s = stereo(x)
    d = samples(time)
    k = max(1, min(40, int(math.log(0.003) / math.log(max(feedback, 0.05)))))
    out = np.zeros((len(s) + d * k, 2))
    out[:len(s)] = s
    w = s
    for i in range(1, k + 1):
        w = cut(w, "low", dark)
        g = wet * feedback ** (i - 1)
        side = [1.0, 0.35] if i % 2 else [0.35, 1.0]
        out[i * d:i * d + len(s)] += w * g * (np.array(side) if bounce else 1)
    return out


@fx("a slap: one clear repeat, as off a far wall", time=(0.02, 2), gain=(-40, 0), dark=(300, 20000))
def slap(x, time=0.12, gain=-9.0, dark=3500):
    d = samples(time)
    out = np.concatenate([x, np.zeros((d, *x.shape[1:]))])
    out[d:] += cut(x, "low", dark) * db(gain)
    return out


@fx("how far away: quieter, duller, more of the place and later, as air does it", studs=(1, 5000), place=list(SPACES), late=None)
def distance(x, studs=60.0, place="outdoor", late=False):
    metres = studs * 0.28
    y = cut(x, "low", max(400, min(20000, 26000 / (1 + metres / 45))), 0.6)
    y = y * (1 / (1 + metres / 12))
    y = space(y, place, wet=min(0.9, metres / 140), dry=1.0)
    if late:
        y = np.concatenate([np.zeros((samples(metres / 343), 2)), y])
    return y


@fx("behind a wall: only the low part gets through", amount=(0, 1))
def behind(x, amount=0.7):
    return cut(x, "low", 20000 * (220 / 20000) ** amount, 0.6, 2) * db(-7 * amount)


@fx("under water: dull, pressing, slowly swaying", depth=(0, 1), seed=(0, 1e9))
def underwater(x, depth=0.7, seed=0):
    rng = np.random.default_rng(int(seed))
    n = len(x)
    f = (2600 * (260 / 2600) ** depth) * 2 ** wander(n, rng, 0.9, 0.35)
    y = cut(x, "low", f, 1.6, 2)
    pos = np.arange(n) + RATE * 0.0015 * depth * wander(n, rng, 2.2)
    return _read(y, np.clip(pos, 0, n - 1)) * 1.4


@fx("left to right; give a curve to move it", at=(-1, 1))
def pan(x, at=0.0):
    p = (curve(at, len(x)) + 1) * math.pi / 4
    if x.ndim == 1:
        return x[:, None] * np.stack([np.cos(p), np.sin(p)], 1) * 1.414
    return x * np.minimum(1.0, np.stack([np.cos(p), np.sin(p)], 1) * 1.414)


@fx("narrower (0) or wider (2); the bass stays in the middle", amount=(0, 2), above=(0, 400))
def width(x, amount=1.4, above=140):
    x = stereo(x)
    m, s = x.mean(1), (x[:, 0] - x[:, 1]) / 2
    s = cut(s, "high", above) * amount if above else s * amount
    return np.stack([m + s, m - s], 1)


@fx("circles your head", rate=(0.02, 6), depth=(0, 1))
def orbit(x, rate=0.4, depth=0.9):
    a = TAU * np.cumsum(curve(rate, len(x))) / RATE
    front = 0.5 + 0.5 * np.cos(a)
    y = mono(x)
    y = y * (0.55 + 0.45 * front) if depth else y
    far = cut(y, "low", 1800)
    return pan(y * front + far * (1 - front), depth * np.sin(a))


# --- shape ---------------------------------------------------------------------------------------------------------------------
@fx("louder or quieter, in dB; give a curve to ride it", db=(-90, 36))
def gain(x, db=0.0):  # noqa: A002
    return x * env_like(10 ** (curve(db, len(x)) / 20), x)


@fx("fades in and out, in seconds", start=(0, 60), end=(0, 60))
def fades(x, start=0.01, end=0.05):
    return fade(x, start, end)


@fx("cuts out a piece, in seconds", start=(0, 600), end=(0, 600))
def trim(x, start=0.0, end=None):
    return fade(x[samples(start) if start else 0:samples(end) if end else None], 0.002 if start else 0, 0.005 if end else 0)


@fx("removes silence at both ends", below=(-90, -20))
def tidy(x, below=-60.0):
    m = np.abs(mono(x))
    k = np.flatnonzero(m > db(below) * max(m.max(), 1e-9))
    return x[max(0, k[0] - 48):k[-1] + 480] if len(k) else x[:1]


@fx("makes it loop without a seam by folding its end over its start", seconds=(0.005, 10))
def loop(x, seconds=0.5):
    k = min(samples(seconds), len(x) // 3)
    u = np.linspace(0, math.pi / 2, k)
    a, b = np.sin(u), np.cos(u)
    p, q = mono(x[:k]), mono(x[-k:])
    same = float(np.clip((p * q).sum() / max(math.sqrt((p ** 2).sum() * (q ** 2).sum()), 1e-12), -0.6, 1))
    fit = 1 / np.sqrt(1 + 2 * same * a * b)  # two waves in step add up to more than two that are not
    a, b = a * fit, b * fit
    y = x[:-k].copy()
    y[:k] = x[:k] * env_like(a, x) + x[-k:] * env_like(b, x)
    return y


@fx("smears it into a frozen cloud: only the colour stays", seconds=(0.05, 4), seed=(0, 1e9))
def freeze(x, seconds=0.5, seed=0):
    rng = np.random.default_rng(int(seed))
    n = 2 ** int(round(math.log2(seconds * RATE)))
    s = stereo(x)
    if len(s) < n:
        s = np.pad(s, ((0, n - len(s)), (0, 0)))
    win, hop, out = np.hanning(n), n // 4, np.zeros((len(s) + n, 2))
    for i in range(0, len(s) - n + 1, hop):
        for c in range(2):
            m = np.abs(np.fft.rfft(win * s[i:i + n, c]))
            out[i:i + n, c] += win * np.fft.irfft(m * np.exp(1j * rng.uniform(0, TAU, len(m))), n)
    return out[:len(x)] / 1.5


@fx("removes a steady hiss or hum learned from the quietest part", amount=(0, 1))
def denoise(x, amount=0.8):
    n, hop, win = 2048, 512, np.hanning(2049)[:-1]

    def one(v):
        p = np.pad(v, (n, n))
        f = np.stack([np.fft.rfft(win * p[i:i + n]) for i in range(0, len(p) - n, hop)])
        m = np.abs(f)
        floor = np.percentile(m, 12, axis=0) * 2.2
        g = np.clip(1 - amount * floor / np.maximum(m, 1e-9), 0.05, 1)
        g = uniform_filter1d(uniform_filter1d(g, 5, axis=0), 3, axis=1)
        out = np.zeros(len(p))
        for i, r in enumerate(f * g):
            out[i * hop:i * hop + n] += win * np.fft.irfft(r, n)
        return out[n:n + len(v)] / 1.5
    return each(x, one)


# --- running a chain -----------------------------------------------------------------------------------------------------------
def controls(name: str) -> dict:
    fn = EFFECTS[name][0]
    return {k: p.default for k, p in inspect.signature(fn).parameters.items() if k not in ("x", "key")}


def check(step: dict, where: str) -> list[tuple[str, str, str]]:
    """What is wrong with one chain step: (path, message, fix)."""
    name = step.get("fx")
    if name not in EFFECTS:
        import difflib
        near = difflib.get_close_matches(str(name), EFFECTS, 3)
        return [(where, f"There is no processor called '{name}'.", ("Did you mean " + " or ".join(near) + "? " if near else "") + "flame audio blocks fx lists them.")]
    out, known, ranges = [], controls(name), EFFECTS[name][2]
    for k, v in step.items():
        if k == "fx":
            continue
        if k not in known:
            out.append((f"{where}.{k}", f"'{name}' has no control '{k}'.", "It has: " + (", ".join(known) or "none")))
            continue
        r = ranges.get(k)
        if isinstance(r, list) and v not in r:
            out.append((f"{where}.{k}", f"'{v}' is not a choice for {name}.{k}.", "Choices: " + ", ".join(map(str, r))))
        elif isinstance(r, tuple):
            vals = [p[1] for p in v] if isinstance(v, (list, tuple)) else [v]
            for u in vals:
                if u is None and known[k] is None:
                    continue
                if not isinstance(u, (int, float)) or isinstance(u, bool) or not math.isfinite(u):
                    out.append((f"{where}.{k}", f"{name}.{k} must be a number.", f"Between {r[0]} and {r[1]}."))
                    break
                if not r[0] <= u <= r[1]:
                    out.append((f"{where}.{k}", f"{name}.{k} = {u} is outside {r[0]} to {r[1]}.", "Pick a value inside the range."))
                    break
    return out


def run(x: np.ndarray, chain: list, extra: dict | None = None) -> np.ndarray:
    for step in chain or []:
        fn = EFFECTS[step["fx"]][0]
        x = fn(x, **{k: v for k, v in step.items() if k != "fx"})
        if not np.isfinite(x).all():
            x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    return x
