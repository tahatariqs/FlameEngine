"""Small synthesis toolkit for the fight sounds. Everything is generated from maths, no samples."""
import numpy as np
import numba as nb
from scipy import signal

SR = 48000


def n_(sec):
    return int(round(sec * SR))


def tt(sec):
    return np.arange(n_(sec)) / SR


def db(x):
    return 10 ** (x / 20)


# ---------- sources ----------
def noise(rng, n, ch=2, tilt=0.0):
    """Noise with a spectral tilt in dB/octave (0 white, -3 pink, -6 brown)."""
    x = rng.standard_normal((n, ch))
    if tilt:
        X = np.fft.rfft(x, axis=0)
        f = np.fft.rfftfreq(n, 1 / SR)
        g = (np.maximum(f, 20) / 1000) ** (tilt / 6.02)
        x = np.fft.irfft(X * g[:, None], n, axis=0)
        x /= x.std() + 1e-12
    return x


def sweep(freq, phase=0.0):
    """Sine whose frequency follows the array freq."""
    return np.sin(2 * np.pi * np.cumsum(freq) / SR + phase)


def saw(freq, phase=0.0):
    """Band-limited saw (PolyBLEP)."""
    dt = freq / SR
    p = (np.cumsum(dt) + phase) % 1.0
    y = 2 * p - 1
    a = p < dt
    u = p[a] / dt[a]
    y[a] -= u + u - u * u - 1
    b = p > 1 - dt
    u = (p[b] - 1) / dt[b]
    y[b] -= u * u + u + u + 1
    return y


def wander(rng, n, rate, ch=1):
    """Smooth random curve, unit variance, moving at about `rate` Hz."""
    k = int(np.ceil(n / SR * rate)) + 6
    from scipy.interpolate import CubicSpline
    pts = rng.standard_normal((k, ch))
    t = np.arange(n) / SR * rate + 2
    y = CubicSpline(np.arange(k), pts, axis=0)(t)
    return y / (y.std(axis=0) + 1e-9) if n > SR / rate * 4 else y


# ---------- envelopes ----------
def ad(n, a, tau, hold=0.0, start=0.0, curve=1.0):
    """Attack (s), hold (s), exponential decay time constant (s), starting at `start`."""
    t = np.arange(n) / SR - start
    e = np.where(t < 0, 0.0, 1.0)
    if a > 0:
        up = np.clip(t / a, 0, 1)
        e = e * np.sin(up * np.pi / 2) ** 2
    d = np.maximum(t - a - hold, 0)
    return e * np.exp(-((d / tau) ** curve))


def curve(n, pts, log=False):
    """Piecewise curve through (time, value) points."""
    t = np.arange(n) / SR
    x = [p[0] for p in pts]
    y = [p[1] for p in pts]
    if log:
        return np.exp(np.interp(t, x, np.log(y)))
    return np.interp(t, x, y)


# ---------- filters ----------
@nb.njit(cache=True)
def _svf(x, g, k, out_lp, out_bp, out_hp):
    for c in range(x.shape[1]):
        s1 = 0.0
        s2 = 0.0
        for i in range(x.shape[0]):
            a1 = 1.0 / (1.0 + g[i] * (g[i] + k[i]))
            hp = (x[i, c] - (k[i] + g[i]) * s1 - s2) * a1
            v = g[i] * hp
            bp = v + s1
            s1 = bp + v
            v = g[i] * bp
            lp = v + s2
            s2 = lp + v
            out_lp[i, c] = lp
            out_bp[i, c] = bp
            out_hp[i, c] = hp


def svf(x, fc, q=0.707, mode="lp"):
    """Filter whose cutoff can move every sample. bp has unity gain at its centre."""
    mono = x.ndim == 1
    x2 = np.ascontiguousarray(x[:, None] if mono else x, dtype=np.float64)
    n = len(x2)
    fc = np.broadcast_to(np.clip(fc, 10, SR * 0.46), (n,))
    k = np.broadcast_to(1.0 / np.asarray(q, float), (n,)).copy()
    g = np.tan(np.pi * fc / SR)
    lp, bp, hp = (np.empty_like(x2) for _ in range(3))
    _svf(x2, g, k, lp, bp, hp)
    y = {"lp": lp, "bp": bp * k[:, None], "hp": hp}[mode]
    return y[:, 0] if mono else y


def filt(x, kind, f, order=2):
    return signal.sosfilt(signal.butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def eq(x, f, gain_db, q=1.0):
    """Bell EQ."""
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return signal.lfilter(b / a[0], a / a[0], x, axis=0)


def shelf(x, f, gain_db, high=True):
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f / SR
    c, al = np.cos(w), np.sin(w) / 2 * np.sqrt(2)
    s = 1 if high else -1
    r = 2 * np.sqrt(A) * al
    b = np.array([A * ((A + 1) + s * (A - 1) * c + r), -s * 2 * A * ((A - 1) + s * (A + 1) * c), A * ((A + 1) + s * (A - 1) * c - r)])
    a = np.array([(A + 1) - s * (A - 1) * c + r, s * 2 * ((A - 1) - s * (A + 1) * c), (A + 1) - s * (A - 1) * c - r])
    return signal.lfilter(b / a[0], a / a[0], x, axis=0)


# ---------- dirt ----------
def sat(x, drive=1.0, bias=0.0, os=4):
    """Tanh saturation, oversampled so it does not alias."""
    y = signal.resample_poly(x, os, 1, axis=0) * drive
    y = np.tanh(y + bias) - np.tanh(bias)
    return signal.resample_poly(y, 1, os, axis=0)[: len(x)] / np.tanh(max(drive, 1.0))


def norm(x, peak=1.0):
    return x * (peak / (np.abs(x).max() + 1e-12))


# ---------- space ----------
def st(x, pan=0.0):
    """Mono to stereo with constant-power pan, -1..1."""
    if x.ndim == 2:
        return x
    p = (np.asarray(pan) + 1) * np.pi / 4
    return np.stack([x * np.cos(p) * np.sqrt(2), x * np.sin(p) * np.sqrt(2)], 1)


def room(rng, sec, rt, taps=(), pre=0.0, bright=9000, density_ms=0.0):
    """Synthetic impulse response. rt: list of (centre Hz, RT60 s); taps: (time, gain, pan, lowpass)."""
    n = n_(sec)
    t = np.arange(n) / SR
    w = rng.standard_normal((n, 2))
    if density_ms:  # diffusion builds up instead of starting at full density
        w *= np.clip(t / (density_ms / 1000), 0.05, 1)[:, None]
    ir = np.zeros((n, 2))
    fs = [r[0] for r in rt]
    for i, (f, r) in enumerate(rt):
        lo = np.sqrt(f * fs[i - 1]) if i else 20
        hi = np.sqrt(f * fs[i + 1]) if i + 1 < len(fs) else min(bright * 1.4, 22000)
        ir += filt(w, "bandpass", [lo, hi], 2) * np.exp(-6.91 * t / r)[:, None]
    ir /= np.sqrt((ir ** 2).sum(0)).mean()
    if pre:
        ir = np.concatenate([np.zeros((n_(pre), 2)), ir])[:n]
    for time, g, pan, lp in taps:
        imp = np.zeros(n)
        k = n_(time)
        imp[k: k + 48] = rng.standard_normal(48) * np.hanning(48) * 0.35
        imp[k] += 1
        ir += st(filt(imp, "lowpass", lp, 1), pan) * g
    return ir


def conv(x, ir):
    x = st(x)
    return np.stack([signal.fftconvolve(x[:, c], ir[:, c]) for c in range(2)], 1)[: len(x)]


def add(buf, x, at=0.0, g=1.0, pan=0.0):
    """Mix x into buf at a time in seconds."""
    x = st(x, pan)
    i = n_(at)
    m = min(len(x), len(buf) - i)
    if m > 0:
        buf[i: i + m] += x[:m] * g


# ---------- struck objects ----------
def struck(rng, f0, n_modes=14, spread=9.0, tau=0.03, damp=1.0, contact=0.0008, sec=None, bright=0.0):
    """A knock on something solid: many short resonances (irregular, like stone) hit by a rough contact.
    f0 lowest mode, spread = highest/lowest, tau = ring time of the lowest, damp = how much faster highs die."""
    sec = sec or min(tau * 7 + 0.02, 1.2)
    n = n_(sec)
    t = np.arange(n) / SR
    r = np.sort(np.concatenate([[1.0], np.exp(rng.uniform(np.log(1.25), np.log(spread), n_modes - 1))]))
    y = np.zeros(n)
    for m in r:
        f = f0 * m
        if f > 17000:
            continue
        y += rng.normal(0, 1) * m ** (-0.55 + bright) * np.exp(-t / (tau / m ** damp)) * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))
    k = max(int(contact * SR * 6), 8)
    ex = rng.standard_normal(k) * np.exp(-np.arange(k) / (contact * SR))
    ex[0] += 1.5
    y = signal.fftconvolve(y, ex)[:n]
    y *= np.clip(np.arange(n) / 12, 0, 1)
    return y / (np.abs(y).max() + 1e-12)


# ---------- finishing ----------
@nb.njit(cache=True)
def _smooth(gr, rel):
    g = 1.0
    out = np.empty_like(gr)
    for i in range(len(gr)):
        g = gr[i] if gr[i] < g else min(gr[i], g + (1 - g) * rel)
        out[i] = g
    return out


def limit(x, ceil_db=-1.0, look=0.0015, rel=0.06):
    """Look-ahead true-peak limiter."""
    c = db(ceil_db)
    up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1)
    pk = up[: len(x) * 4].reshape(-1, 4).max(1)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    k = n_(look)
    need = np.minimum(1, c / np.maximum(pk, 1e-9))
    need = minimum_filter1d(need, 2 * k + 1)
    g = uniform_filter1d(_smooth(need, 1 - np.exp(-1 / (rel * SR))), k)
    return x * g[:, None]


def comp(x, thr_db, ratio, att=0.005, rel=0.08, knee=6):
    """Stereo-linked compressor."""
    e = np.abs(x).max(1)
    e = _follow(e, 1 - np.exp(-1 / (att * SR)), 1 - np.exp(-1 / (rel * SR)))
    l = 20 * np.log10(e + 1e-9) - thr_db
    over = np.where(l > knee / 2, l, np.where(l < -knee / 2, 0, (l + knee / 2) ** 2 / (2 * knee)))
    return x * db(-over * (1 - 1 / ratio))[:, None]


@nb.njit(cache=True)
def _follow(e, a, r):
    y = 0.0
    out = np.empty_like(e)
    for i in range(len(e)):
        y += (e[i] - y) * (a if e[i] > y else r)
        out[i] = y
    return out


def soft(x, c):
    """Clean below 70 % of c, rounded off above it, never past c. Oversampled."""
    k = .7 * c
    up = signal.resample_poly(x, 4, 1, axis=0)
    a = np.abs(up)
    up = np.sign(up) * np.where(a > k, k + (c - k) * np.tanh(np.maximum(a - k, 0) / (c - k)), a)
    return signal.resample_poly(up, 1, 4, axis=0)[: len(x)]


def master(x, low_db=0.0, high_db=0.0, split=170, low_mono=140, hp=28, ceil_db=-2.0, fade=0.15, rel=0.06):
    """Lows to the middle; lows and highs are clipped apart so a loud sub never eats the crack; then limited."""
    x = filt(x, "highpass", hp, 2)
    mid = x.mean(1)
    side = filt((x[:, 0] - x[:, 1]) / 2, "highpass", low_mono, 2)
    x = np.stack([mid + side, mid - side], 1)
    lo = filt(filt(x, "lowpass", split, 1), "lowpass", split * 2.5, 1)
    hi = x - lo
    lo = soft(lo / np.abs(lo).max() * db(low_db), .62)
    hi = soft(hi / np.abs(hi).max() * db(high_db), .80)
    x = soft(lo + hi, 1.0)
    x = limit(x, ceil_db, rel=rel)
    k = n_(fade)
    x[-k:] *= (np.cos(np.linspace(0, np.pi, k)) * 0.5 + 0.5)[:, None]
    x[:8] *= np.linspace(0, 1, 8)[:, None]
    return x
