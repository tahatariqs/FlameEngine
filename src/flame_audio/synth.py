"""The raw materials: oscillators, noise, envelopes, resonators, bubbles, grains and vocal folds.

Everything is a float64 array at 48,000 samples a second. Time is seconds and pitch is hertz. Anything random takes a generator, so the
same seed gives the same sound. A control can be a number or a curve: [[time, value], ...]."""
from __future__ import annotations

import math

import numpy as np
from scipy.signal import lfilter, sosfilt

RATE = 48000
NYQUIST = RATE / 2
TAU = 2 * math.pi


def samples(seconds: float) -> int:
    return max(1, int(round(seconds * RATE)))


def times(n: int) -> np.ndarray:
    return np.arange(n) / RATE


def db(x: float) -> float:
    return 10 ** (x / 20)


# --- curves --------------------------------------------------------------------------------------------------
def curve(v, n: int, unit: float = 1.0) -> np.ndarray:
    """A number, or [[time, value], ...] with an optional third item naming how to travel TO that point: linear, exp (even steps in
    pitch or loudness), smooth, in (starts slow), out (ends slow), hold. `unit` stretches the times."""
    if not isinstance(v, (list, tuple, np.ndarray)):
        return np.full(n, float(v))
    if isinstance(v, np.ndarray):
        return v if len(v) == n else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v)
    t, out = times(n), np.empty(n)
    pts = [(p[0] * unit, float(p[1]), p[2] if len(p) > 2 else "linear") for p in v]
    out[:] = pts[0][1]
    for (t0, a, _), (t1, b, how) in zip(pts, pts[1:]):
        i, j = np.searchsorted(t, [t0, t1])
        if t1 > t0 and j > i:
            u = (t[i:j] - t0) / (t1 - t0)
            if how == "exp" and a * b > 0:
                out[i:j] = a * (b / a) ** u
                out[j:] = b
                continue
            u = {"smooth": lambda u: u * u * (3 - 2 * u), "in": lambda u: u ** 2.5, "out": lambda u: 1 - (1 - u) ** 2.5, "hold": lambda u: u * 0}.get(how, lambda u: u)(u)
            out[i:j] = a + (b - a) * u
        out[j:] = b
    return out


def decay(n: int, half: float, attack: float = 0.001) -> np.ndarray:
    """Rises in `attack` seconds, then loses 60 dB every `half` seconds x 10: a natural ring-out where `half` is the time to -6 dB."""
    t = times(n)
    e = 0.5 ** (np.maximum(t - attack, 0) / max(half, 1e-4))
    a = min(samples(attack), n)
    e[:a] *= 0.5 - 0.5 * np.cos(math.pi * np.arange(a) / a)
    return e


def adsr(n: int, attack: float, fall: float, sustain: float, release: float) -> np.ndarray:
    s = n / RATE
    return curve([[0, 0], [attack, 1, "smooth"], [attack + fall, sustain, "out"], [max(s - release, attack + fall), sustain], [s, 0, "smooth"]], n)


def swell(n: int, peak: float = 0.5, power: float = 2.0) -> np.ndarray:
    """Up to a peak and down again; `peak` is where in the length (0 to 1) it is loudest."""
    u = np.linspace(0, 1, n)
    p = min(max(peak, 0.01), 0.99)
    x = np.where(u < p, u / p, (1 - u) / (1 - p))
    return np.sin(x * math.pi / 2) ** power


def fade(x: np.ndarray, start: float = 0.002, end: float = 0.01) -> np.ndarray:
    x = np.array(x, dtype=float)
    for k, side in ((min(samples(start), len(x) // 2), 0), (min(samples(end), len(x) // 2), 1)):
        if k > 1:
            r = 0.5 - 0.5 * np.cos(math.pi * np.arange(k) / k)
            r = r if x.ndim == 1 else r[:, None]
            if side:
                x[-k:] *= r[::-1]
            else:
                x[:k] *= r
    return x


def wander(n: int, rng, hz: float, amount: float = 1.0) -> np.ndarray:
    """A smooth random walk between -amount and +amount that changes its mind about `hz` times a second."""
    k = max(4, int(n / RATE * hz) + 4)
    p = rng.uniform(-1, 1, k + 3)
    x = np.linspace(0, k - 1.001, n)
    i, u = x.astype(int), x % 1
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[np.minimum(i + 3, k + 2)]
    return amount * np.clip(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3), -1.2, 1.2)


# --- sources of energy -------------------------------------------------------------------------------------------
SLOPES = {"white": 0.0, "pink": -3.0, "brown": -6.0, "blue": 3.0, "violet": 6.0}


def noise(n: int, rng, colour="white") -> np.ndarray:
    """Steady noise, loudness 1 (rms). Colour is a name or a slope in dB per octave: white 0, pink -3, brown -6."""
    slope = SLOPES[colour] if isinstance(colour, str) else float(colour)
    x = rng.standard_normal(n)
    if slope:
        s = np.fft.rfft(x)
        f = np.maximum(np.fft.rfftfreq(n, 1 / RATE), 18.0)
        s *= (f / 1000) ** (slope / 6.0206)
        s[0] = 0
        x = np.fft.irfft(s, n)
    return x / max(x.std(), 1e-12)


def phase(hz, n: int, start: float = 0.0) -> np.ndarray:
    return start + np.cumsum(curve(hz, n)) / RATE


def tone(hz, n: int, shape: str = "sine", start: float = 0.0) -> np.ndarray:
    """One steady or gliding pitch. Saw, square and triangle are band-limited (no harsh digital mirror pitches)."""
    f = np.clip(curve(hz, n), 0, NYQUIST * 0.95)
    p = start + np.cumsum(f) / RATE
    if shape == "sine":
        return np.sin(TAU * p)
    u, d = p % 1.0, np.maximum(f / RATE, 1e-9)

    def blep(u):
        a = u < d
        b = u > 1 - d
        x = np.where(a, u / d, np.where(b, (u - 1) / d, 0))
        return np.where(a, 2 * x - x * x - 1, np.where(b, x * x + 2 * x + 1, 0))
    if shape == "saw":
        return 2 * u - 1 - blep(u)
    sq = np.where(u < 0.5, 1.0, -1.0) + blep(u) - blep((u + 0.5) % 1.0)
    if shape == "square":
        return sq
    return np.clip(lfilter([1], [1, -0.9995], sq * 4 * f / RATE), -1.5, 1.5)  # triangle


def choir_of(hz, n: int, rng, voices: int = 7, spread: float = 0.012, shape: str = "saw") -> np.ndarray:
    """Several slightly out-of-tune copies, in stereo: thick and alive where one oscillator sounds like a phone."""
    out = np.zeros((n, 2))
    for i in range(voices):
        d = 0 if voices == 1 else (i / (voices - 1) * 2 - 1)
        x = tone(curve(hz, n) * (1 + spread * d * abs(d) ** 0.5), n, shape, rng.random())
        a = (d * 0.8 + 1) * math.pi / 4
        out += np.outer(x, [math.cos(a), math.sin(a)])
    return out / math.sqrt(voices)


def fm(carrier, ratio, index, n: int) -> np.ndarray:
    """Frequency modulation: bells and glass at odd ratios, growls and metal at low ones. All three can be curves."""
    c = curve(carrier, n)
    return np.sin(TAU * np.cumsum(c) / RATE + curve(index, n) * np.sin(TAU * np.cumsum(c * curve(ratio, n)) / RATE))


# --- filters that can move -----------------------------------------------------------------------------------------
def _norm(b0, b1, b2, a0, a1, a2):
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])


def biquad(kind: str, hz: float, q: float = 0.7071, gain: float = 0.0) -> np.ndarray:
    w = TAU * min(max(hz, 5.0), NYQUIST * 0.98) / RATE
    c, al, A = math.cos(w), math.sin(w) / (2 * q), 10 ** (gain / 40)
    if kind == "low":
        return _norm((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + al, -2 * c, 1 - al)
    if kind == "high":
        return _norm((1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + al, -2 * c, 1 - al)
    if kind == "band":
        return _norm(al, 0, -al, 1 + al, -2 * c, 1 - al)
    if kind == "notch":
        return _norm(1, -2 * c, 1, 1 + al, -2 * c, 1 - al)
    if kind == "peak":
        return _norm(1 + al * A, -2 * c, 1 - al * A, 1 + al / A, -2 * c, 1 - al / A)
    r = 2 * math.sqrt(A) * al
    if kind == "lowshelf":
        return _norm(A * (A + 1 - (A - 1) * c + r), 2 * A * (A - 1 - (A + 1) * c), A * (A + 1 - (A - 1) * c - r), A + 1 + (A - 1) * c + r, -2 * (A - 1 + (A + 1) * c), A + 1 + (A - 1) * c - r)
    if kind == "highshelf":
        return _norm(A * (A + 1 + (A - 1) * c + r), -2 * A * (A - 1 + (A + 1) * c), A * (A + 1 + (A - 1) * c - r), A + 1 - (A - 1) * c + r, 2 * (A - 1 - (A + 1) * c), A + 1 - (A - 1) * c - r)
    raise ValueError(kind)


def _moving(x: np.ndarray, hz: np.ndarray, q: float, kind: str) -> np.ndarray:
    """A state-variable filter whose cutoff moves every 16 samples: stays stable however fast you sweep it.

    Between two moves the filter is linear, so all the short stretches run side by side: once from rest, to learn what each one
    leaves behind, then again from the state it really starts in. Same numbers as one sample after another, a tenth of the time."""
    n, step, k = len(x), 16, 1 / q
    if not n:
        return np.zeros(0)
    g = np.tan(math.pi * np.clip(hz[::step], 10, NYQUIST * 0.96) / RATE)
    c1 = 1 / (1 + g * (g + k))
    c2 = g * c1
    c3 = g * c2
    v = np.zeros(len(g) * step)
    v[:n] = x
    v = v.reshape(-1, step)
    a, b, d = 2 * c1 - 1, 2 * c2, 1 - 2 * c3  # one sample on: i1 = a i1 - b i2 + b v,  i2 = b i1 + d i2 + 2 c3 v
    i1, i2 = np.zeros(len(g)), np.zeros(len(g))
    for j in range(step):
        u = b * (v[:, j] - i2)
        i1, i2 = a * i1 + u, b * i1 + d * i2 + 2 * c3 * v[:, j]
    m = (a, -b, b, d)
    for _ in range(4):  # sixteen samples on, with nothing coming in
        m = (m[0] * m[0] + m[1] * m[2], m[1] * (m[0] + m[3]), m[2] * (m[0] + m[3]), m[2] * m[1] + m[3] * m[3])
    s1, s2, first, second = 0.0, 0.0, [], []
    for m0, m1, m2, m3, r1, r2 in zip(*(w.tolist() for w in (*m, i1, i2))):
        first.append(s1)
        second.append(s2)
        s1, s2 = m0 * s1 + m1 * s2 + r1, m2 * s1 + m3 * s2 + r2
    i1, i2, out = np.array(first), np.array(second), np.empty_like(v)
    for j in range(step):
        v3 = v[:, j] - i2
        v1 = c1 * i1 + c2 * v3
        v2 = i2 + c2 * i1 + c3 * v3
        i1, i2 = 2 * v1 - i1, 2 * v2 - i2
        out[:, j] = v2 if kind == "low" else k * v1 if kind == "band" else v[:, j] - k * v1 - v2
    return out.reshape(-1)[:n]


def awake(x: np.ndarray, ring: float = 0.0) -> tuple[int, int]:
    """Where a sound begins and ends inside its silence, with room for `ring` seconds more. Most layers of a film are silent most of the time."""
    on = np.flatnonzero(x if x.ndim == 1 else np.abs(x).max(1))
    return (int(on[0]), min(len(x), int(on[-1]) + 1 + int(ring * RATE))) if len(on) else (0, 0)


def cut(x: np.ndarray, kind: str, hz, q: float = 0.7071, order: int = 1) -> np.ndarray:
    """low, high, band or notch. `hz` may be a curve, which sweeps it. `order` repeats it for a steeper edge."""
    x = np.asarray(x, float)
    if x.ndim == 2:
        return np.stack([cut(x[:, i], kind, hz, q, order) for i in range(2)], 1)
    if isinstance(hz, (list, tuple, np.ndarray)):
        for _ in range(order):
            x = _moving(x, curve(hz, len(x)), q, kind)
        return x
    a, b = awake(x, order * (0.02 + 8 * max(q, 0.5) / max(hz, 10)))  # silence in, silence out: by then it has rung down 200 dB
    out = np.zeros(len(x))
    if b > a:
        y = x[a:b]
        for _ in range(order):
            y = sosfilt(biquad(kind, hz, q), y)
        out[a:b] = y
    return out


# --- things that ring --------------------------------------------------------------------------------------------------
def resonate(x: np.ndarray, hz, ring, amps) -> np.ndarray:
    """Pushes a sound through a set of resonances, the way a strike pushes a bell. `ring` is each one's time to -60 dB."""
    out = np.zeros(len(x))
    for f, r, a in zip(np.atleast_1d(hz), np.atleast_1d(ring), np.atleast_1d(amps)):
        if 15 < f < NYQUIST * 0.95 and a:
            p = math.exp(-6.908 / (max(r, 1e-4) * RATE))
            w = TAU * f / RATE
            out += lfilter([a * math.sin(w)], [1, -2 * p * math.cos(w), p * p], x)
    return out


def ringing(n: int, hz, ring, amps, rng=None, bend: float = 0.0) -> np.ndarray:
    """Struck resonances on their own. `bend` starts them sharp and lets them settle, as hard-hit metal does."""
    out = np.zeros(n)
    for f, r, a in zip(np.atleast_1d(hz), np.atleast_1d(ring), np.atleast_1d(amps)):
        if not 15 < f < NYQUIST * 0.95 or abs(a) < 1e-6:
            continue
        m = min(n, samples(r * 1.4))
        t = times(m)
        ph = rng.random() * TAU if rng is not None else 0.0
        p = f * t + (f * bend * 0.02 * (1 - np.exp(-t / 0.02)) if bend else 0)
        out[:m] += a * np.sin(TAU * p + ph) * np.exp(-6.908 * t / max(r, 1e-4))
    return out


def place(out: np.ndarray, x: np.ndarray, at: float, gain: float = 1.0, pan: float = 0.0) -> None:
    """Adds a short sound into a longer one, in place. Pan is -1 left to +1 right."""
    i = int(round(at * RATE))
    j = max(0, -i)
    i = max(0, i)
    m = min(len(x) - j, len(out) - i)
    if m <= 0:
        return
    if out.ndim == 1:
        out[i:i + m] += gain * x[j:j + m]
    else:
        a = (min(max(pan, -1), 1) + 1) * math.pi / 4
        if x.ndim == 1:
            out[i:i + m, 0] += gain * math.cos(a) * 1.414 * x[j:j + m]
            out[i:i + m, 1] += gain * math.sin(a) * 1.414 * x[j:j + m]
        else:
            out[i:i + m] += gain * x[j:j + m] * [min(1, 1.414 * math.cos(a)), min(1, 1.414 * math.sin(a))]


def scatter(rng, seconds: float, rate, start: float = 0.0) -> np.ndarray:
    """Random moments whose density follows `rate` per second (a number or a curve): rain, crackle, falling stones."""
    n = 2000
    dens = np.maximum(curve(rate, n, unit=n / RATE / max(seconds, 1e-6)) if isinstance(rate, (list, tuple)) else np.full(n, float(rate)), 0)
    total = np.concatenate([[0], np.cumsum(dens) * seconds / n])
    count = rng.poisson(total[-1]) if total[-1] > 0 else 0
    return start + np.interp(np.sort(rng.uniform(0, total[-1], count)), total, np.linspace(0, seconds, n + 1))


def pressure_wave(n: int, length: float) -> np.ndarray:
    """What an explosion does to the air: a jump, a fall below normal, and a return (the Friedlander curve)."""
    t = times(n) / max(length, 1e-5)
    e = (1 - t) * np.exp(-t * 1.2)
    k = min(n, max(2, samples(min(length * 0.02, 0.0004))))
    e[:k] *= np.linspace(0, 1, k)
    return e


def bubbles(n: int, rng, at: np.ndarray, radius: np.ndarray, gain: np.ndarray, rise: float = 0.1, stereo: bool = True, width: float = 0.9, tune=None, ring: float = 1.0) -> np.ndarray:
    """Water is mostly bubbles: each rings at 3 m/s over its radius, dies quickly and bends upward as it nears the surface
    (after Minnaert, and van den Doel 2005). `radius` is in millimetres. `tune` moves pitches onto a list of notes."""
    out = np.zeros((n, 2)) if stereo else np.zeros(n)
    f0 = 3000.0 / np.maximum(radius, 0.12)
    if tune is not None:
        notes = np.asarray(tune, float)
        f0 = np.array([notes[np.argmin(np.abs(np.log2(notes / f)))] if notes.min() * 0.7 < f < notes.max() * 1.5 else f for f in f0])
    damp = (0.13 / (radius / 1000) + 0.0072 * (radius / 1000) ** -1.5) / ring
    pans = rng.uniform(-width, width, len(at))
    up = rng.uniform(0, 1, len(at)) ** 2 * rise * 10
    for t0, f, d, g, p, u in zip(at, f0, damp, gain, pans, up):
        if f > NYQUIST * 0.8 or g < 1e-5:
            continue
        m = min(samples(7 / d), samples(0.7), n)
        t = times(m)
        hz = f * (1 + u * d * t * 0.1)
        x = np.sin(TAU * np.cumsum(hz) / RATE) * np.exp(-d * t)
        a = min(m, max(4, int(RATE / f / 4)))
        x[:a] *= np.linspace(0, 1, a)
        place(out, x, t0, g, p)
    return out


# --- throats --------------------------------------------------------------------------------------------------------------
def folds(hz: np.ndarray, rng, rough: float = 0.0, press: float = 0.5, flutter: float = 0.02) -> np.ndarray:
    """Vocal folds: one puff of air per cycle. `rough` breaks the rhythm: the length of each cycle stumbles and groups of puffs
    weaken, which is what makes a roar a roar and not a motor. `press` sharpens the closing snap (bright, shouted)."""
    n = len(hz)
    out = np.zeros(n + 4)
    jitter, weak, uneven = flutter + 0.11 * rough, 0.62 * rough, 0.04 + 0.18 * rough
    i, k, drift, group, left = 0.0, 0, 0.0, int(rng.integers(2, 4)), int(rng.integers(6, 30))
    f = hz.tolist()
    while i < n:
        drift, left = 0.7 * drift + rng.normal(0, jitter), left - 1
        if left <= 0:
            group, left = int(rng.integers(1, 5)), int(rng.integers(5, 40))
        length = RATE / max(f[int(i)] * 2 ** drift, 8.0)
        g = (1 - (weak if k % group else 0) * rng.uniform(0.6, 1)) * max(0.05, 1 + rng.normal(0, uneven))
        opening, closing = length * (0.62 - 0.22 * press), length * (0.24 - 0.17 * press)
        m, a = int(opening + closing), int(i)
        if m > 3 and a + m < n:
            t = np.arange(m) - (i - a)
            out[a:a + m] += g * np.where(t < opening, 0.5 - 0.5 * np.cos(math.pi * t / opening), np.cos(math.pi / 2 * np.clip((t - opening) / max(closing, 1), 0, 1)))
        i += length
        k += 1
    out = np.diff(out[:n + 1])  # lips turn flow into pressure
    return out / max(np.abs(out).max(), 1e-9)


def tract(x: np.ndarray, formants: list) -> np.ndarray:
    """The mouth and throat: a list of [hz, width, loudness in dB], where hz may be a curve (a jaw opening)."""
    out = np.zeros(len(x))
    for hz, width, level in formants:
        centre = np.mean(curve(hz, 64)) if isinstance(hz, (list, tuple)) else float(np.mean(hz))
        if centre < NYQUIST * 0.9:
            out += db(level) * cut(x, "band", hz, max(centre / width, 0.5))
    return out


# --- how loud ------------------------------------------------------------------------------------------------------------------
def loudest(x: np.ndarray) -> float:
    """How loud its loudest moment is to an ear, which hears middle pitches far better than deep ones and needs a fifth of a second
    to take a level in: a crack must be stronger than a hum to seem as loud."""
    m = x if x.ndim == 1 else np.sqrt((x ** 2).mean(1)) * np.sign(x.sum(1))
    w = cut(m, "high", 90)
    c = np.concatenate([[0], np.cumsum(w * w)])

    def over(secs):
        k = samples(secs)
        return ((c[k:] - c[:-k]).max() if len(w) >= k else c[-1]) / k
    return (max(over(0.08), 1e-18) * max(over(0.4), 1e-18)) ** 0.25


def even(x: np.ndarray, level: float = 1.0) -> np.ndarray:
    """The same sound, as loud to an ear as any other sound that went through here."""
    return x * (level / max(loudest(x), 1e-12))
