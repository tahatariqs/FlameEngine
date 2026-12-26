"""Things that ring because of what they are: a shape and a material are solved for the ways they can vibrate, and a hit wakes them.

Nothing here is a filter somebody tuned. `solid` and `plate` solve the elastic equations of a free body (the Rayleigh-Ritz way, after
Visscher 1991), so a longer blade, a thicker wall or a chipped stone each get their own pitches, and hitting the same thing somewhere
else sounds different. How long two things touch (after Hertz) decides how bright the hit is."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import NamedTuple

import numpy as np
from numpy.polynomial import legendre
from scipy.linalg import eigh
from scipy.signal import fftconvolve

from .synth import NYQUIST, RATE, TAU, cut, samples

AIR = 343.0

# stiffness (GPa; stone as it lies about, full of small cracks, not as a polished sample), sideways squeeze, density (kg/m3), inner friction: the part of its energy a cycle costs, and how that grows with
# pitch; crush: how much of a hard hit goes into breaking grains instead of ringing; soft: the skin of dust or give between two contacts
STUFF = {
    "steel": dict(E=205, nu=0.29, rho=7850, loss=0.00035, grow=0.1, crush=0.02, soft=1.0),
    "metal": dict(E=110, nu=0.33, rho=7600, loss=0.0010, grow=0.15, crush=0.05, soft=1.2),
    "armor": dict(E=190, nu=0.29, rho=7800, loss=0.005, grow=0.1, crush=0.15, soft=1.5),
    "bell": dict(E=105, nu=0.34, rho=8600, loss=0.0004, grow=0.35, crush=0.0, soft=1.6),
    "glass": dict(E=70, nu=0.22, rho=2500, loss=0.0022, grow=0.1, crush=0.05, soft=0.8),
    "crystal": dict(E=78, nu=0.17, rho=2650, loss=0.0007, grow=0.2, crush=0.02, soft=0.8),
    "ice": dict(E=9.3, nu=0.33, rho=917, loss=0.016, grow=0.1, crush=0.4, soft=1.2),
    "stone": dict(E=21, nu=0.24, rho=2650, loss=0.024, grow=0.12, crush=0.55, soft=3.0),
    "concrete": dict(E=15, nu=0.2, rho=2350, loss=0.045, grow=0.1, crush=0.75, soft=3.6),
    "brick": dict(E=8, nu=0.2, rho=1900, loss=0.035, grow=0.1, crush=0.7, soft=2.0),
    "wood": dict(E=11, nu=0.35, rho=620, loss=0.022, grow=0.3, crush=0.25, soft=2.0),
    "bamboo": dict(E=17, nu=0.3, rho=700, loss=0.013, grow=0.3, crush=0.2, soft=1.6),
    "bone": dict(E=17, nu=0.3, rho=1900, loss=0.035, grow=0.2, crush=0.3, soft=1.8),
    "plastic": dict(E=2.6, nu=0.38, rho=1100, loss=0.05, grow=0.0, crush=0.05, soft=2.0),
    "rubber": dict(E=0.05, nu=0.48, rho=1100, loss=0.22, grow=0.1, crush=0.0, soft=3.0),
    "dirt": dict(E=0.08, nu=0.35, rho=1500, loss=0.5, grow=0.0, crush=1.0, soft=6.0),
    "flesh": dict(E=0.0009, nu=0.48, rho=1050, loss=0.4, grow=0.0, crush=0.2, soft=8.0),
}


class Body(NamedTuple):
    """What a shape can do: pitches (Hz), how strongly each spot moves in each of them, and how each one throws sound to the left and right."""
    hz: np.ndarray       # (modes,)
    spots: np.ndarray    # (places to hit, modes)
    out: np.ndarray      # (modes, 2) complex: what reaches the two ears
    where: np.ndarray    # (places, 3) metres
    mass: float


def _legendre(x: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The first n+1 Legendre polynomials at x, scaled to unit energy, with their first and second slopes."""
    c = np.eye(n + 1) * np.sqrt(np.arange(n + 1) + 0.5)
    return tuple(legendre.legval(x, legendre.legder(c, k) if k else c).T for k in range(3))


def _ears(points: np.ndarray, push: np.ndarray, modes: np.ndarray, hz: np.ndarray, side: float = 0.55) -> np.ndarray:
    """Sound thrown toward each ear: every patch of the surface pushes air, and patches that move against each other cancel."""
    out = np.empty((len(hz), 2), complex)
    for e, s in enumerate((-side, side)):
        way = np.array([s, -0.35, 0.8])
        way /= np.linalg.norm(way)
        late = points @ way
        k = TAU * hz / AIR
        out[:, e] = (modes * push[:, None] * np.exp(1j * np.outer(late, k))).sum(0)
    return out


@lru_cache(256)
def solid(shape: tuple = (1.0, 0.8, 0.7), nu: float = 0.24, bent: int = 0, rough: float = 0.0, order: int = 7, keep: int = 48) -> Body:
    """A chunky body one metre across its first side, of stiffness and density 1. `scaled` turns it into a real stone.

    `bent` picks an irregular shape and `rough` how far it is from a brick. All sizes of one shape share one solution."""
    a = np.array(shape, float) / 2
    g, w = legendre.leggauss(order + 3)
    q = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    wq = np.einsum("i,j,k->ijk", w, w, w).ravel()
    rng = np.random.default_rng(bent)
    lean, twist, chip = rng.normal(0, 0.22 * rough, (3, 3)), rng.normal(0, 0.16 * rough, (3, 3, 3)), rng.uniform(0.1, 0.4, 3) * rough

    def bend(u):  # a brick pushed out of shape: leaning sides, rounded corners, one end thicker than the other
        r2 = (u ** 2).sum(-1, keepdims=True)
        v = u * (1 - 0.12 * rough * (r2 - 1)) + u @ lean + 0.5 * np.einsum("ni,nj,ijk->nk", u, u, twist)
        return v * (1 - chip * u[:, ::-1] ** 2 * 0.5) * a

    def slopes(u, h=1e-4):
        return np.stack([(bend(u + h * e) - bend(u - h * e)) / (2 * h) for e in np.eye(3)], 1)
    x = bend(q)
    vol = np.abs(np.linalg.det(slopes(q))) * wq
    reach = np.abs(x).max(0) * 1.02
    idx = [(i, j, k) for i in range(order + 1) for j in range(order + 1 - i) for k in range(order + 1 - i - j)]
    i, j, k = np.array(idx).T

    def basis(p):
        L = [_legendre(p[:, c] / reach[c], order) for c in range(3)]
        f = L[0][0][:, i] * L[1][0][:, j] * L[2][0][:, k]
        d = (L[0][1][:, i] * L[1][0][:, j] * L[2][0][:, k] / reach[0], L[0][0][:, i] * L[1][1][:, j] * L[2][0][:, k] / reach[1], L[0][0][:, i] * L[1][0][:, j] * L[2][1][:, k] / reach[2])
        return f, d
    f, d = basis(x)
    nb = len(idx)
    G = [[(d[r] * vol[:, None]).T @ d[c] for c in range(3)] for r in range(3)]
    lam, mu = nu / ((1 + nu) * (1 - 2 * nu)), 1 / (2 * (1 + nu))
    K, M = np.zeros((3 * nb, 3 * nb)), np.zeros((3 * nb, 3 * nb))
    mm = (f * vol[:, None]).T @ f
    for r in range(3):
        M[r * nb:(r + 1) * nb, r * nb:(r + 1) * nb] = mm
        for c in range(3):
            b = lam * G[r][c] + mu * G[c][r]
            if r == c:
                b = b + mu * (G[0][0] + G[1][1] + G[2][2])
            K[r * nb:(r + 1) * nb, c * nb:(c + 1) * nb] = b
    M += np.eye(3 * nb) * 1e-9 * np.trace(M) / (3 * nb)
    ev, vec = eigh((K + K.T) / 2, (M + M.T) / 2, subset_by_index=[6, min(5 + keep, 3 * nb - 1)])
    hz = np.sqrt(np.maximum(ev, 0)) / TAU
    face, m = [], 7
    s = (np.arange(m) + 0.5) / m * 2 - 1
    for ax in range(3):
        for sign in (-1, 1):
            u = np.empty((m * m, 3))
            uu, vv = np.meshgrid(s, s, indexing="ij")
            u[:, ax], u[:, (ax + 1) % 3], u[:, (ax + 2) % 3] = sign, uu.ravel(), vv.ravel()
            jac = slopes(u)
            face.append((bend(u), sign * np.cross(jac[:, (ax + 1) % 3], jac[:, (ax + 2) % 3]) * (2 / m) ** 2))
    p, area = np.concatenate([q for q, _ in face]), np.concatenate([n for _, n in face])
    fs = basis(p)[0]
    move = np.stack([fs @ vec[r * nb:(r + 1) * nb] for r in range(3)], -1)  # (points, modes, xyz)
    size = np.linalg.norm(area, axis=1)
    normal = area / size[:, None]
    along = np.einsum("pmi,pi->pm", move, normal)
    return Body(hz, along, _raw_ears(p, size, along), p, float(vol.sum()))


def _raw_ears(p, size, along):
    """Surface points, patch sizes and movement packed for `scaled`, which needs the true pitch before it can add them up."""
    return (p, size, along)


def scaled(b: Body, metres: float, stuff: str) -> Body:
    """The same shape at a real size, in a real material. Small and stiff is high, big and heavy is deep."""
    m = STUFF[stuff]
    hz = b.hz * math.sqrt(m["E"] * 1e9 / m["rho"]) / metres
    p, size, along = b.out
    mass = b.mass * m["rho"] * metres ** 3
    norm = 1 / math.sqrt(m["rho"] * metres ** 3)
    return Body(hz, b.spots * norm, _ears(p * metres, size * metres ** 2, along * norm, hz), b.where * metres, mass)


@lru_cache(128)
def plate(length: float = 1.0, width: float = 0.05, thick: float = 0.004, stuff: str = "steel", taper: float = 0.0, sharp: float = 0.0, held: float = 0.0, chipped: int = 0, orders: tuple = (34, 5), keep: int = 90) -> Body:
    """Something thin: a blade, a shard, a plank, a sheet, a shield. `taper` narrows it toward the far end, `sharp` thins its long edges,
    `held` is how much of the near end sits in a hand or a wall (a hand swallows what moves there), `chipped` makes the outline a shard's."""
    m = STUFF[stuff]
    nx, ny = orders
    gx, wx = legendre.leggauss(nx + 8)
    gy, wy = legendre.leggauss(ny + 8)
    X, Y = (v.ravel() for v in np.meshgrid(gx, gy, indexing="ij"))
    W = np.outer(wx, wy).ravel()
    t = thick * (1 - 0.45 * taper * (X + 1) / 2) * (1 - 0.8 * sharp * Y ** 2)
    half = (1 - 0.55 * taper * ((X + 1) / 2) ** 1.5) * width / 2
    if chipped:
        rng = np.random.default_rng(chipped)
        ang = np.arctan2(Y, X)
        edge = 0.72 + 0.12 * sum(np.cos(k * ang + rng.uniform(0, TAU)) * rng.uniform(0.2, 1) for k in (2, 3, 5))
        W = W / (1 + np.exp((np.hypot(X, Y) - edge * 1.25) * 24))
    lx = length / 2
    (A0, A1, A2), (B0, B1, B2) = _legendre(gx, nx), _legendre(gy, ny)
    area = W * lx * width / 2 * (half / (width / 2))
    D = m["E"] * 1e9 * t ** 3 / (12 * (1 - m["nu"] ** 2))

    def outer(P, Q):
        return np.einsum("ai,bj->abij", P, Q).reshape(len(X), -1)
    f = outer(A0, B0)
    xx, yy, xy = outer(A2, B0) / lx ** 2, outer(A0, B2) / half[:, None] ** 2, outer(A1, B1) / (lx * half[:, None])
    k1, k2 = (D * area)[:, None], 2 * (1 - m["nu"])
    K = ((xx + yy) * k1).T @ (xx + yy) - (1 - m["nu"]) * ((xx * k1).T @ yy + (yy * k1).T @ xx) + k2 * (xy * k1).T @ xy
    M = (f * (m["rho"] * t * area)[:, None]).T @ f
    if held:
        grip = 1 / (1 + np.exp((X + 1 - 0.3 * held) * 30))
        K += (f * (2e7 * held * grip * area)[:, None]).T @ f
    M += np.eye(len(M)) * 1e-9 * np.trace(M) / len(M)
    ev, vec = eigh((K + K.T) / 2, (M + M.T) / 2)
    ok = ev > (TAU * 12) ** 2
    hz, vec = np.sqrt(ev[ok]) / TAU, vec[:, ok]
    hz, vec = hz[hz < NYQUIST * 0.92][:keep], vec[:, :min(keep, int((hz < NYQUIST * 0.92).sum()))]
    move = f @ vec
    p = np.stack([X * lx, Y * half, np.zeros(len(X))], 1)
    ears = _ears(p, area, move, hz)
    ka = TAU * hz / AIR * width / 2  # a thin edge lets the air slip round it, so its deep pitches hardly leave the metal
    ears *= (ka / np.sqrt(1 + ka ** 2))[:, None]
    solid_part = area > area.max() * 0.02
    return Body(hz, move[solid_part], ears, p[solid_part], float((m["rho"] * t * area).sum()))


def dies(hz: np.ndarray, stuff: str, more: float = 1.0) -> np.ndarray:
    """How fast each pitch fades (per second): inner friction, more of it higher up."""
    m = STUFF[stuff]
    return math.pi * hz * m["loss"] * more * (1 + (hz / 2500) ** (0.5 + m["grow"])) / 2 + 1.2


def touch(mass: float, radius: float, speed: float, a: str, b: str = "steel") -> float:
    """How long two things stay in contact, in seconds (Hertz). Steel on steel is a click, a fist on a chest is a push."""
    p, q = STUFF[a], STUFF[b]
    e = 1 / ((1 - p["nu"] ** 2) / (p["E"] * 1e9) + (1 - q["nu"] ** 2) / (q["E"] * 1e9))
    return 2.87 * (mass ** 2 / (max(radius, 1e-4) * e ** 2 * max(speed, 0.05))) ** 0.2 * max(p["soft"], q["soft"])


def push(rng, length: float, crush: float = 0.0, grains: float = 1.0) -> np.ndarray:
    """The force of one contact over time. Real surfaces meet at many small points one after another, and brittle ones crumble while
    they touch, so the push is ragged: that raggedness is the 'grit' no clean click has. Adds up to 1."""
    n = max(4, samples(length))
    u = (np.arange(n) + 0.5) / n
    f = np.sin(math.pi * u) ** 1.5
    if crush > 0:
        k = max(2, int(n * 1.0))
        slip = np.zeros(k)
        count = max(1, int(rng.poisson(6 + 26 * crush * grains)))
        at = (np.sort(rng.beta(1.3, 2.4, count)) * k).astype(int)
        big = (1 - rng.random(count)) ** (-1 / 1.5)
        np.add.at(slip, at, np.minimum(big, 12) * rng.choice((-1, 1), count, p=(0.3, 0.7)))
        tail = np.exp(-np.arange(min(k, samples(0.0006))) / max(2.0, 0.00009 * RATE))
        rag = np.convolve(slip, tail)[:n]
        f = f * (1 + 0.5 * crush * rng.standard_normal(n)) + crush * 1.3 * rag / max(np.abs(rag).max(), 1e-9) * np.sqrt(f)
    return f / max(np.abs(f.sum()), f.max() * 0.2, 1e-9)


def _sing(amps: np.ndarray, turns: np.ndarray, n: int) -> np.ndarray:
    """Adds up fading tones: `amps` (tones, 2) and `turns` (tones,), which is -fade + i * 2 pi pitch. Every tone at every moment would be
    a matrix as long as the sound; a short stretch times the starts of all stretches is the same thing for a twentieth of the work."""
    if n <= 0 or not len(turns):
        return np.zeros((max(n, 0), 2))
    k = max(16, int(math.sqrt(n)))
    m = -(-n // k)
    near, far = np.exp(np.outer(np.arange(k) / RATE, turns)), np.exp(np.outer(turns, np.arange(m) * k / RATE))
    return np.stack([(near @ (far * amps[:, c:c + 1])).real.T.ravel()[:n] for c in (0, 1)], 1)


def ring(b: Body, stuff: str, n: int, hits: list[tuple[float, int, np.ndarray, float]], damp: float = 1.0, floor: float = 0.0, cut_at: float = 1e-4) -> np.ndarray:
    """What you hear when a body is hit: `hits` are (second, spot, push, strength). Stereo, `n` samples.

    `damp` above 1 is a hand on it or a pile around it; `floor` adds what it loses to whatever it lies on, whatever the pitch."""
    out = np.zeros((n, 2))
    use = np.flatnonzero((b.hz > 16) & (b.hz < NYQUIST * 0.95))
    if not len(use):
        return out
    w = TAU * b.hz[use]
    turn = -(dies(b.hz, stuff, damp) + floor)[use] + 1j * w
    together: dict[int, np.ndarray] = {}
    for at, spot, f, strength in hits:
        got = np.exp(-1j * np.outer(w, np.arange(len(f)) / RATE)) @ f  # how much of each pitch this push contains
        a = (b.spots[spot % len(b.spots), use] * got * w)[:, None] * b.out[use] * strength
        i = samples(at) if at > 0 else 0
        near = next((q for q in together if abs(q - i) < 0.0025 * RATE), None)  # contacts this close wake the same tones a little late: one sum does
        if near is None:
            together[i] = a
        else:
            together[near] = together[near] + a * np.exp(-1j * w * (i - near) / RATE)[:, None]
    for i, a in together.items():
        if i >= n:
            continue
        level = np.abs(a).max(1)
        top = level.max()
        if top <= 0:
            continue
        on = level > top * cut_at
        long = int(min(n - i, max(np.log(level[on] / (top * cut_at)) / -turn.real[on]) * RATE + 8))
        x = _sing(a[on], turn[on], long)
        f = hits[0][2]
        if len(f) > 6:  # the ring begins inside the contact, not after a jump
            k = min(len(f) // 2 + 1, long)
            x[:k] *= np.linspace(0, 1, k)[:, None] ** 0.5
        out[i:i + long] += x
    return out


def click(b_mass: float, metres: float, stuff: str, f: np.ndarray, n: int, strength: float = 1.0) -> np.ndarray:
    """The knock of a whole body stopping dead: the air around it is shoved and swings back, nothing to do with ringing. A ball that is
    pushed gives off exp(-t) (cos t - sin t), counted in the time sound needs to cross half of it (Kirchhoff; Chadwick 2012), so a
    pebble knocks at 3000 Hz and a boulder at 200. For stones it is most of what you hear."""
    late = max(metres * 0.32, 0.0008) / AIR
    k = min(n, max(8, samples(late * 7)))
    u = np.arange(k) / RATE / late
    h = np.exp(-u) * (np.cos(u) - np.sin(u))
    x = cut(np.convolve(f, h)[:n], "high", 40) * metres ** 3 / max(b_mass, 1e-9) * strength
    return np.concatenate([x, np.zeros(n - len(x))])


def ground(n: int, hits: list[tuple[float, float, float]], give: float = 1.0) -> np.ndarray:
    """The floor taking the blows: (second, mass, momentum). The ground is a stiff, very lossy spring, so a heavy stone moves it slowly
    and once, a light one hardly at all. This is weight, and it needs no falling sine wave to fake it."""
    out = np.zeros(n)
    for at, mass, jolt in hits:
        r = max(mass / 2400, 1e-6) ** (1 / 3)
        hz = min(260.0, 26 / max(r, 0.02) ** 0.62 / give ** 0.5)
        k = min(n - samples(at) if at > 0 else n, samples(9 / hz))
        if k < 8:
            continue
        i = samples(at) if at > 0 else 0
        t = np.arange(k) / RATE
        w = TAU * hz
        out[i:i + k] += jolt * w ** 1.5 * np.exp(-0.5 * w * t) * np.sin(w * t * (1 + 0.25 * np.exp(-w * t * 0.4))) * np.minimum(1, t * hz * 5)
    return out


def through(x: np.ndarray, b: Body, stuff: str, spot: int = 0, damp: float = 1.0, seconds: float = 1.0) -> np.ndarray:
    """Any sound sent through a body, as if it were rubbed, blown or shaken by it. Stereo."""
    n = min(samples(seconds), samples(3))
    use = (b.hz > 16) & (b.hz < NYQUIST * 0.95)
    ir = _sing((-1j * TAU * b.hz[use] * b.spots[spot % len(b.spots), use])[:, None] * b.out[use], -dies(b.hz[use], stuff, damp) + 1j * TAU * b.hz[use], n)
    return np.stack([fftconvolve(x, ir[:, c])[:len(x)] for c in (0, 1)], 1)
