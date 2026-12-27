"""Air that behaves like air: turbulence that comes in gusts inside gusts, blades that shed whirls, and pressure so strong it steepens.

Plain noise with a filter on it is what cheap sound is made of: every instant is like every other. In real wind, fire and blasts each
pitch region swells and drops on its own and with its neighbours, on every scale from seconds to milliseconds (McDermott and Simoncelli
2011 measured how much an ear depends on that). `living` makes noise that does it, for whatever shape in pitch and time you hand it."""
from __future__ import annotations

import math

import numpy as np
from scipy.fft import irfft, next_fast_len, rfft

from .synth import NYQUIST, RATE, TAU, cut, samples, times, wander

BANDS = 30


def centres(count: int = BANDS, low: float = 30.0, high: float = 19000.0) -> np.ndarray:
    """Pitches evenly spaced the way an ear spaces them."""
    e = np.linspace(21.4 * math.log10(1 + 0.00437 * low), 21.4 * math.log10(1 + 0.00437 * high), count)
    return (10 ** (e / 21.4) - 1) / 0.00437


def gusts(n: int, rng, slow: float = 0.7, fast: float = 180.0, steep: float = 0.35) -> np.ndarray:
    """Gusts inside gusts: one random curve per octave of speed, each a little weaker than the one it rides on. Mean 0, spread 1."""
    octaves = max(1, int(math.log2(fast / slow)) + 1)
    step = max(1, int(RATE / (fast * 12)))  # nothing in it is quicker than `fast`, so it need not be worked out for every sample
    m = n // step + 3
    out, total = np.zeros(m), 0.0
    for o in range(octaves):
        g = 2 ** (-steep * o * 0.5)
        out += g * wander(m, rng, slow * 2 ** o * step)
        total += g * g
    out /= math.sqrt(total * 0.3)
    return out[:n] if step == 1 else np.interp(np.arange(n), np.arange(m) * step, out)


def living(n: int, rng, shape, wild: float = 0.8, together: float = 0.55, fast: float = 180.0, slow: float = 0.7, stereo: bool = True, width: float = 0.8) -> np.ndarray:
    """Noise with a life of its own. `shape(hz, t)` says how strong each pitch is at each moment (t in seconds, in 5 ms steps).

    `wild` is how hard it gusts (0 is dead studio noise, 1.5 tears), `together` how much all pitches gust at once: high for a jet or a
    blast that comes in one breath, low for water and leaves."""
    f = centres()
    steps = max(2, int(n / RATE / 0.005) + 2)
    tt = np.linspace(0, n / RATE, steps)
    gain = np.stack([np.broadcast_to(np.asarray(shape(c, tt), float), (steps,)) for c in f])
    size = next_fast_len(n + 1024)
    freq = np.fft.rfftfreq(size, 1 / RATE)
    pos = np.interp(np.log(np.maximum(freq, 1)), np.log(f), np.arange(len(f)))
    chans = 2 if stereo else 1
    base = [rfft(rng.standard_normal(size)) for _ in range(chans)]
    if stereo:
        m = (base[0] + base[1]) / math.sqrt(2)
        base = [b * width + m * math.sqrt(max(0, 1 - width ** 2)) for b in base]
    common = gusts(n, rng, slow, fast)
    out, x = np.zeros((n, chans)), np.arange(n)
    own = None
    grid = np.linspace(0, n - 1, steps)
    for b, c in enumerate(f):
        if gain[b].max() <= 1e-5 * max(gain.max(), 1e-12):
            continue
        fresh = gusts(n, rng, slow, min(fast, max(20.0, c / 5)))
        own = fresh if own is None else 0.62 * own + 0.785 * fresh  # neighbours in pitch swell together, far ones do not
        e = np.exp(np.clip(wild * (together * common + math.sqrt(1 - together ** 2) * own), -5, 2.6) - 0.5 * wild ** 2)
        lo, hi = np.searchsorted(pos, [b - 1, b + 1]) if 0 < b < len(f) - 1 else (np.searchsorted(pos, b - 1) if b else 1, np.searchsorted(pos, b + 1) if b < len(f) - 1 else len(freq))
        w = np.zeros(len(freq))
        w[lo:hi] = np.cos(np.clip(np.abs(pos[lo:hi] - b), 0, 1) * math.pi / 2)
        env = e * np.interp(x, grid, gain[b])
        for k in range(chans):
            y = irfft(base[k] * w, size)[:n]
            out[:, k] += y * env
    return out if stereo else out[:, 0]


def whirls(speed: np.ndarray, across: np.ndarray | float, rng, spread: float = 0.12, strouhal: float = 0.2) -> np.ndarray:
    """The tone of air tearing off a moving edge: speed over thickness gives its pitch (Strouhal), and it is never a clean note, because
    every whirl leaves a little early or late. Power rises with the sixth power of speed, so only the fast part of a swing is heard."""
    n = len(speed)
    hz = np.clip(strouhal * speed / np.maximum(across, 1e-4), 1, NYQUIST * 0.8)
    late = np.cumsum(rng.standard_normal(n) * np.sqrt(TAU * spread * hz / RATE * 2))
    p = TAU * np.cumsum(hz) / RATE + late + rng.uniform(0, TAU)
    body = np.sin(p) + 0.18 * np.sin(3 * p + rng.uniform(0, 6)) * (hz * 3 < NYQUIST)
    return body * speed ** 3 * np.exp(0.45 * gusts(n, rng, 6, 300) - 0.1)


def swing(n: int, rng, length: float = 0.9, thick: float = 0.006, tip: float = 45.0, peak: float = 0.55, arc: float = 2.6, near: float = 1.3, chord: float = 0.035, sharp: float = 0.6, side: int = 1, parts: int = 14, ease: float = 2.0) -> np.ndarray:
    """Something long swung past you. It is cut into short pieces; each has its own speed, sheds its own whirls and stands at its own
    place, so the hiss runs along the blade and bends in pitch as it passes. Stereo, two ears 17 cm apart."""
    t = times(n)
    u = t / max(t[-1], 1e-9)
    bell = np.where(u < peak, np.sin(np.clip(u / peak, 0, 1) * math.pi / 2) ** ease, np.cos(np.clip((u - peak) / (1 - peak), 0, 1) * math.pi / 2) ** (ease * 0.9))
    spin = bell * tip / (length + 0.55)  # an arm in front of the grip
    ang = np.cumsum(spin) / RATE
    ang = (ang / max(ang[-1], 1e-9) - np.interp(peak, u, ang / max(ang[-1], 1e-9))) * arc * side
    out = np.zeros((n, 2))
    reach = np.linspace(0.35, 1, parts) ** 0.6 * length + 0.55
    idx = np.arange(n)
    wash = np.zeros((n, 2))
    for r in reach:
        v = spin * r
        x, y = np.sin(ang) * r, near + 0.55 + length * 0.4 - np.cos(ang) * r
        d_edge = thick * (1.25 - 0.55 * (r - reach[0]) / max(reach[-1] - reach[0], 1e-9))
        tone = whirls(v, d_edge, rng, 0.16)
        flat = whirls(v, chord, rng, 0.35, 0.21)  # the flat of it, whenever it does not cut perfectly straight
        s = tone * sharp + flat * (1.05 - sharp)
        for e, ear in enumerate((-0.085, 0.085)):
            d = np.sqrt((x - ear) ** 2 + y ** 2)
            pos = np.clip(idx - (d - d.min()) / 343 * RATE, 0, n - 1)
            j = pos.astype(int)
            k = pos - j
            late = s[j] * (1 - k) + s[np.minimum(j + 1, n - 1)] * k
            shade = 1 - 0.38 * np.clip(-(x - ear) * (1 if e else -1) / d, 0, 1)
            out[:, e] += late / d * shade
            wash[:, e] += (v ** 2.6) / d * shade
    wash /= max(wash.max(), 1e-12)
    out /= max(np.abs(out).max(), 1e-12)
    vm = bell

    def torn(c, tt):
        s = np.interp(tt, t, vm)
        f0 = 500 + 5200 * s * min(1.6, (tip / 45)) * (0.006 / max(thick, 1e-4)) ** 0.25
        return s ** 2.2 * (c / f0) ** 0.7 / (1 + (c / f0) ** 2.6)
    rush = living(n, rng, torn, 0.75, 0.5, 260, 4)
    rush /= max(np.abs(rush).max(), 1e-12)
    lean = wash / max(wash.max(), 1e-12)
    return out * 0.75 + rush * (0.35 + 0.65 * lean) * 0.7


def steepen(x: np.ndarray, how: float = 0.5, passes: int = 5) -> np.ndarray:
    """What very loud sound does to itself on its way to you: crests travel faster than troughs until the wave has cliffs in it. That
    crackle is why a rocket or a blast sounds dangerous and a loud speaker does not. (Burgers' equation, a few steps of it.)"""
    y = x if x.ndim == 2 else x[:, None]
    top = max(np.abs(y).max(), 1e-12)
    y = y / top
    n = len(y)
    i = np.arange(n, dtype=float)
    for _ in range(passes):
        for c in range(y.shape[1]):
            ahead = i - y[:, c] * how * 9 / passes  # strong parts arrive early
            ahead = np.maximum.accumulate(ahead)
            y[:, c] = np.interp(i, ahead + np.arange(n) * 1e-9, y[:, c])
        y = 0.94 * y + 0.03 * (np.roll(y, 1, 0) + np.roll(y, -1, 0))
    y = y * top
    return y if x.ndim == 2 else y[:, 0]


def far(x: np.ndarray, metres: float) -> np.ndarray:
    """Air swallows high pitches on the way, more with every metre."""
    return cut(x, "low", max(350.0, min(20000.0, 60000 / (1 + metres / 14))), 0.6)


def n_wave(length: float, soft: float = 0.00003) -> np.ndarray:
    """A shock passing: a jump, a straight fall to as far below, and a jump back. Thunder, whips and sparks are made of these."""
    n = max(3, samples(length))
    x = np.linspace(1, -1, n)
    k = max(1, samples(soft))
    return np.convolve(np.concatenate([np.zeros(k), x, np.zeros(k)]), np.ones(k) / k, "same")
