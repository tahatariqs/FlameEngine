"""Things that break, and everything that comes off them.

Breaking is not a burst of noise. Small cracks tick first, quicker and quicker, until the whole thing lets go at once; then it settles in
smaller and smaller slips. That is how real rock is measured to fail (Omori's law before and after, sizes by a power law), and it is
also what a sound designer builds by hand: tension, hit, aftermath.

What comes off is thrown, falls under gravity, hits the floor, bounces, turns over and rolls to a stop. Each contact is worked out from
the piece's own size, weight, speed and material, so big ones come down late, slow and deep while chips patter, and no two are alike."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import NamedTuple

import numpy as np

from . import bodies as B
from .air import gusts
from .synth import NYQUIST, RATE, TAU, cut, even, samples

G = 9.81
SHAPES = 10
FLAT = ("glass", "crystal", "metal", "steel", "armor")  # these break into sheets and slivers, the rest into lumps


class Hits(NamedTuple):
    """Every contact of a fall: when, which piece, how hard (momentum, kg m/s), how fast, and where it is (metres right, metres away)."""
    at: np.ndarray
    piece: np.ndarray
    jolt: np.ndarray
    speed: np.ndarray
    x: np.ndarray
    y: np.ndarray


def sizes(rng, count: int, small: float, big: float, slope: float = 2.1) -> np.ndarray:
    """Broken pieces follow a power law: a few big ones, very many small ones."""
    a, b = small ** -slope, big ** -slope
    return (a - rng.random(count) * (a - b)) ** (-1 / slope)


def fall(rng, metres: np.ndarray, rho: float, seconds: float, power: float = 5.0, up: float = 0.55, height: float = 0.6, start: float = 0.03, near: float = 3.0, bounce: float = 0.36, wide: float = 1.0, drop: bool = False, gravity: float = G) -> Hits:
    """Throws pieces and follows each until it lies still. `power` is how fast fist-sized ones leave (m/s); small ones leave faster.
    `drop` lets them come down from `height` instead of being thrown."""
    n = len(metres)
    v = power * np.clip((0.12 / metres) ** 0.33, 0.35, 2.4) * rng.lognormal(0, 0.45, n)
    ang, lift = rng.uniform(0, TAU, n), np.clip(rng.normal(up, 0.32, n), -0.15, 1.3)
    if drop:
        v *= 0.25
    vx, vy, vz = v * np.cos(lift) * np.cos(ang) * wide, v * np.cos(lift) * np.sin(ang), v * np.sin(lift)
    x, y = rng.normal(0, 0.3 * wide, n), near + rng.normal(0, 0.3, n)
    z = height * rng.uniform(0.4, 1.15, n) if drop else rng.uniform(0, height, n)
    t = rng.exponential(start, n) if not drop else rng.beta(1.2, 2.6, n) * start
    mass = rho * metres ** 3 * 0.45
    live, got = np.ones(n, bool), []
    ids = np.arange(n)
    for b in range(14):
        down = (vz + np.sqrt(np.maximum(vz ** 2 + 2 * gravity * np.maximum(z, 0), 0))) / gravity
        t = t + down
        x, y = x + vx * down, y + vy * down
        hit = np.sqrt(np.maximum(vz ** 2 + 2 * gravity * np.maximum(z, 0), 0))
        z = np.zeros(n)
        live &= (t < seconds) & (hit > 0.12)
        if not live.any():
            break
        e = np.clip(bounce * (metres / 0.05) ** -0.12 * rng.uniform(0.35, 1.45, n) * (1 if b else 0.85), 0.03, 0.72)
        k = live
        got.append((t[k], ids[k], mass[k] * hit[k] * (1 + e[k]), hit[k], x[k], y[k]))
        # it rarely lands flat: the corner touches, then an edge, then a face, closer and closer together
        for q in range(1, 4):
            again = live & (rng.random(n) < (0.75, 0.5, 0.3)[q - 1])
            if again.any():
                late = rng.uniform(0.004, 0.03, n) * (metres / 0.08) ** 0.5 * q
                f = rng.uniform(0.12, 0.55, n) / q
                got.append(((t + late)[again], ids[again], (mass * hit * f)[again], (hit * f)[again], x[again], y[again]))
        vz = hit * e
        drag = rng.uniform(0.45, 0.8, n)
        vx, vy = vx * drag + rng.normal(0, 0.12, n) * hit, vy * drag + rng.normal(0, 0.12, n) * hit
    # round ones roll on: little knocks, one per corner, as long as they have speed
    roll = np.flatnonzero((np.hypot(vx, vy) > 0.35) & (rng.random(n) < 0.35) & (metres > 0.012))
    for i in roll[:60]:
        speed, at = float(np.hypot(vx[i], vy[i])), float(t[i])
        while speed > 0.15 and at < seconds:
            at += metres[i] * rng.uniform(0.35, 1.1) / speed
            got.append((np.array([at]), np.array([i]), np.array([mass[i] * speed * rng.uniform(0.06, 0.3)]), np.array([speed * 0.4]), x[i:i + 1], y[i:i + 1]))
            speed *= rng.uniform(0.86, 0.97)
    if not got:
        return Hits(*(np.zeros(0) for _ in range(6)))
    h = Hits(*(np.concatenate(c) for c in zip(*got)))
    o = np.argsort(h.at)
    return Hits(*(c[o] for c in h))


@lru_cache(64)
def _bank(stuff: str, thin: bool) -> list:
    nu = B.STUFF[stuff]["nu"]
    if thin:
        return [B.plate(1.0, 0.55 + 0.09 * (k % 5), 0.055 + 0.012 * (k % 4), stuff, chipped=k + 1, orders=(9, 8), keep=44) for k in range(SHAPES)]
    rng = np.random.default_rng(9)
    return [B.solid(tuple(np.round([1, rng.uniform(0.45, 0.9), rng.uniform(0.16, 0.6)], 3)), nu, k + 1, 1.0, 7, 36) for k in range(SHAPES)]


def _pitched(b: B.Body, metres: float, stuff: str, thin: bool) -> B.Body:
    if not thin:
        return B.scaled(b, metres, stuff)
    # a plate solved at one metre: pitches go with 1 over size, everything else follows from its weight
    k = 1 / metres
    return b._replace(hz=b.hz * k, spots=b.spots * k ** 1.5, out=b.out * metres ** 0.5, mass=b.mass * metres ** 3)


FLOORS = {  # what a floor is: (length, width, thickness) of the slab that answers, its material, how dead it lies, how much of it is heard
    "stone": ((2.3, 1.7, 0.11), "stone", 15.0, 1.0), "concrete": ((2.4, 1.9, 0.12), "concrete", 11.0, 1.0), "wood": ((2.2, 0.9, 0.03), "wood", 6.0, 1.25), "metal": ((1.6, 1.1, 0.012), "metal", 9.0, 1.0),
    "ice": ((2.0, 1.4, 0.2), "ice", 9.0, 0.9), "dirt": ((1.5, 1.2, 0.3), "concrete", 26.0, 0.5), "flesh": ((0.6, 0.4, 0.2), "rubber", 3.0, 0.5)}


ZONES = 6


@lru_cache(16)
def slab(floor: str) -> tuple[B.Body, str, float, float]:
    (a, b, c), stuff, dead, heard = FLOORS.get(floor, FLOORS["stone"])
    return B.plate(a, b, c, stuff, orders=(13, 11), keep=120), stuff, dead, heard


def answer(force: np.ndarray, floor: str, rng, damp: float = 1.0) -> np.ndarray:
    """What the floor under it all says back: every contact is also a knock on a big, dead slab, and most of the middle of the sound comes from there."""
    b, stuff, dead, heard = slab(floor)
    out = np.zeros((len(force), 2))
    for z in range(ZONES):  # it is hit all over, and no two places on it answer alike
        if not np.any(force[:, z]):
            continue
        a = (0.8 * (z / (ZONES - 1) * 2 - 1) + 1) * math.pi / 4
        x = B.through(force[:, z], b, stuff, int(rng.integers(len(b.spots))), dead * damp * rng.uniform(0.8, 1.3), 0.4)
        out += x * np.array([math.cos(a), math.sin(a)]) * 1.414
    return out * heard


GRIT, DEAD, CLICK, UNDER, DULL, EVEN = 0.06, 200.0, 0.5, 0.35, 8500, 0.42
ROTTEN = 6.0  # broken stone is full of cracks and has no note left. A lump that keeps one clean tone for 10 ms is heard as a bubble


def _crumbly(rng, f: np.ndarray, seconds: float) -> np.ndarray:
    """Stone does not meet stone once. The corner that touches is crushed, slips and catches again: dozens of small contacts in a few
    thousandths of a second. Without them a falling pebble is one clean note, and one clean note that dies fast is a drop of water."""
    k = max(len(f), samples(seconds))
    out = np.zeros(k + len(f))
    out[:len(f)] += f
    for u in rng.beta(0.8, 2.2, int(rng.integers(8, 22))):
        i = int(u * k)
        w = min(len(f), k + len(f) - i)
        out[i:i + w] += f[:w] * rng.lognormal(-1.2, 0.8) * (1 - u) * rng.choice((1.0, -0.6))
    return out[:k] / max(np.abs(out[:k]).sum(), 1e-9)


def patter(n: int, rng, h: Hits, metres: np.ndarray, stuff: str, floor: str = "stone", near: float = 3.0, damp: float = 1.6, thin: bool | None = None, weight: float = 1.0, takes: int = 3) -> np.ndarray:
    """Plays every contact of a fall. Stereo."""
    out, thuds, force_in = np.zeros((n, 2)), [], np.zeros((n, ZONES))
    if not len(h.at):
        return out
    m = B.STUFF[stuff]
    thin = stuff in FLAT if thin is None else thin
    bank = _bank(stuff, thin)
    crush = max(m["crush"], 0.7 * B.STUFF.get(floor, m)["crush"])
    cache: dict = {}
    force = (h.jolt * h.speed) ** EVEN  # what a contact carries, on the scale an ear uses: in the open, one boulder would hide every pebble
    force = force / force.max()
    for at, i, strong, speed, x, y in zip(h.at, h.piece, force, h.speed, h.x, h.y):
        i = int(i)
        d = metres[i]
        pos = samples(at) if at > 0 else 0
        if pos >= n:
            continue
        step = int(round(math.log2(d / 0.001) * 5))  # pieces within a seventh of each other may share a voice
        hard = 0 if speed < 0.8 else 1 if speed < 3 else 2
        key = (step, i % SHAPES, int(rng.integers(takes)), hard)
        if key not in cache:
            size = 0.001 * 2 ** (step / 5) * 1.0
            b = _pitched(bank[i % SHAPES], size, stuff, thin)
            long = B.touch(max(b.mass, 1e-7), size * 0.12, (0.5, 1.8, 6.0)[hard], stuff, floor)
            f = B.push(rng, min(long, 0.03), crush * (0.4 + 0.3 * hard), 0.6)
            rough = GRIT * crush * size ** 0.4
            if rough > 0.0002:
                f = _crumbly(rng, f, rough)
            lost = DEAD * (m["crush"] + 0.02) * (1 if thin or m["crush"] < 0.5 else ROTTEN)
            secs = min(1.6, 0.02 + 7 / float(np.min(B.dies(b.hz[:6], stuff, damp)) + lost))
            k = samples(secs)
            spots = rng.integers(len(b.spots), size=1 if crush < 0.3 else 3)  # rough things touch in several places
            g = B.ring(b, stuff, k, [(0.0004 * q, int(sp), f if not q else rng.permutation(f), 1.0 / (1 + q)) for q, sp in enumerate(spots)], damp, floor=lost, cut_at=1e-3)
            c = B.click(max(b.mass, 1e-9), size, stuff, f, k)
            g = g / max(np.abs(g).max(), 1e-12) + CLICK * crush * c[:, None] / max(np.abs(c).max(), 1e-12)
            cache[key] = g / max(math.sqrt(float((g[:samples(0.004)] ** 2).mean())), np.abs(g).max() * 0.25, 1e-12), f / np.abs(f).max()
        g, f = cache[key]
        dist = max(0.8, math.hypot(x, y))
        side = math.atan2(x, max(y, 0.3)) / (math.pi / 2)
        a = (min(max(side, -0.95), 0.95) + 1) * math.pi / 4
        amp = strong * (near / dist) ** 0.7
        late = pos + int(dist / 343 * RATE)
        k = min(len(g), n - late)
        if k > 0:
            lr = np.array([math.cos(a), math.sin(a)]) * 1.414 * amp
            out[late:late + k] += g[:k] * lr
            q = min(len(f), k)
            force_in[late:late + q, int(np.clip((side + 1) / 2 * ZONES + rng.normal(0, 0.8), 0, ZONES - 1))] += f[:q] * amp
        mass = m["rho"] * d ** 3 * 0.45
        if mass > 1.5:  # lighter ones do not move the ground; giving each a soft low blip of its own makes a pot of bubbles
            thuds.append((at + dist / 343, mass, strong * near / dist))
    under = answer(force_in, floor, rng)
    if DULL and not thin and stuff not in ("metal", "steel", "armor"):  # dust and broken edges: nothing about a stone is brilliant
        out = np.stack([cut(out[:, c], "low", DULL, 0.6, order=1) for c in (0, 1)], 1)
    out = even(out) + UNDER * even(under)
    if thuds and weight:
        low = B.ground(n, sorted(thuds, key=lambda q: -q[2])[:220])
        out += 0.4 * weight * even(low)[:, None]
    return out


def avalanche(rng, seconds: float, climax: float, before: float = 500.0, after: float = 2400.0, p: float = 1.05, slope: float = 1.6) -> tuple[np.ndarray, np.ndarray]:
    """Moments and sizes of the cracks before and after something gives way at `climax`. They crowd toward it and thin out behind it."""
    at, big = [], []
    if climax > 0.02:
        grid = np.linspace(0, climax - 0.001, 600)
        rate = before / (climax - grid + 0.05) ** 0.9 * 0.05
        c = np.cumsum(rate) * (grid[1] - grid[0])
        k = rng.poisson(c[-1])
        at.append(np.interp(np.sort(rng.uniform(0, c[-1], k)), c, grid))
        big.append(0.12 * (1 - rng.random(k)) ** (-1 / slope) * (0.25 + 0.75 * (at[-1] / climax) ** 2))
    left = seconds - climax
    if left > 0.01:
        grid = np.geomspace(0.002, left, 800)
        rate = after * 0.05 / (grid + 0.03) ** p
        c = np.concatenate([[0], np.cumsum((rate[1:] + rate[:-1]) / 2 * np.diff(grid))])
        k = rng.poisson(c[-1])
        t = np.interp(np.sort(rng.uniform(0, c[-1], k)), c, grid)
        at.append(climax + t)
        big.append(0.3 * (1 - rng.random(k)) ** (-1 / slope) / (1 + t * 3) ** 0.6)
    if not at:
        return np.zeros(0), np.zeros(0)
    return np.concatenate(at), np.minimum(np.concatenate(big), 6)


def cracks(n: int, rng, at: np.ndarray, big: np.ndarray, stuff: str, metres: float, damp: float = 1.8, run: float = 0.35) -> np.ndarray:
    """Every crack is a sudden slip inside the body it runs through. The block it happens in rings for an instant, darker for a long crack
    than for a short one, and the crack travels from side to side as it runs."""
    out = np.zeros((n, 2))
    m, thin = B.STUFF[stuff], stuff in FLAT
    bank = _bank(stuff, thin)
    walk, last = rng.uniform(-0.4, 0.4), -1.0
    grains: dict = {}
    for t, g in zip(at, big):
        if t - last > 0.02:
            walk = float(np.clip(walk + rng.normal(0, run), -0.95, 0.95))
        last = t
        i = samples(t) if t > 0 else 0
        if i >= n:
            continue
        lane = int(np.clip(round(math.log2(max(g, 0.02)) * 2), -8, 6))
        key = (lane, int(rng.integers(6)))
        if key not in grains:
            size = max(0.012, metres * 0.32 * 2 ** (lane / 5) * rng.uniform(0.75, 1.3))
            b = _pitched(bank[int(rng.integers(SHAPES))], size, stuff, thin)
            long = np.clip(size / 2600 * rng.uniform(0.6, 1.6), 0.00004, 0.004)  # a crack runs at a good part of the speed of sound in stone
            f = B.push(rng, long, 0.5 + 0.5 * m["crush"], 1.4)
            if m["crush"] > 0.2:
                f = _crumbly(rng, f, 0.035 * m["crush"] * size ** 0.5)
            lost = 1.3 * DEAD * (m["crush"] + 0.05)
            k = samples(min(0.5, 0.015 + 6 / (float(np.min(B.dies(b.hz[:6], stuff, damp))) + lost)))
            x = B.ring(b, stuff, k, [(0.0003 * q, int(rng.integers(len(b.spots))), f, 1 / (1 + q)) for q in range(3)], damp, floor=lost, cut_at=2e-3)
            c = B.click(max(b.mass, 1e-9), size, stuff, f, k)
            x = x / max(np.abs(x).max(), 1e-12) + (0.4 + 0.8 * m["crush"]) * c[:, None] / max(np.abs(c).max(), 1e-12)
            grains[key] = x / max(np.abs(x).max(), 1e-12)
        x = grains[key]
        k = min(len(x), n - i)
        a = (np.clip(walk + rng.normal(0, 0.12), -1, 1) + 1) * math.pi / 4
        out[i:i + k] += x[:k] * g ** 0.7 * np.array([math.cos(a), math.sin(a)]) * 1.414
    return out


def pops(n: int, rng, at: np.ndarray, big: np.ndarray, deep: float = 1.0) -> np.ndarray:
    """Pockets of steam bursting out of burning wood: a puff that is over in a fraction of a thousandth of a second, the little hollow it
    leaves whistling for a few waves, and splinters. Small ones by the dozen, a loud one now and then. Stereo."""
    out, bank = np.zeros((n, 2)), {}
    for t, g in zip(at, big):
        i = samples(t) if t > 0 else 0
        lane = int(np.clip(round(math.log2(max(g, 0.03)) * 2), -10, 6))
        key = (lane, int(rng.integers(8)))
        if key not in bank:
            z = 2 ** (lane / 2) * deep
            k = samples(0.012 + 0.03 * min(z, 3) ** 0.5)
            tt = np.arange(k) / RATE
            long = 0.00005 * (1 + 2.2 * z ** 0.6) * rng.uniform(0.7, 1.5)
            puff = (1 - tt / long) * np.exp(-tt / long)  # what a puff of gas does to the air: out, and a softer pull back
            hz = float(np.clip(4300 / (0.4 + z) ** 0.4 * 2 ** rng.normal(0, 0.45), 500, 15000))
            hollow = np.exp(-tt * hz * rng.uniform(0.5, 1.1)) * np.sin(TAU * hz * tt * (1 + 0.25 * np.exp(-tt / 0.001)))
            dust = rng.standard_normal(k) * np.exp(-tt / (0.0008 + 0.0045 * min(z, 3)))
            x = puff + rng.uniform(0.35, 0.8) * hollow + rng.uniform(0.25, 0.6) * cut(dust, "band", min(hz * 1.3, 13000), 0.4) * 1.5
            bank[key] = x / max(np.abs(x).max(), 1e-12)
        x = bank[key]
        k = min(len(x), n - i)
        a = (rng.uniform(-0.8, 0.8) + 1) * math.pi / 4
        if k > 0:
            out[i:i + k] += (x[:k] * g)[:, None] * np.array([math.cos(a), math.sin(a)])
    return out


def grind(n: int, rng, stuff: str, metres: float, speed, load=1.0) -> np.ndarray:
    """Two rough faces dragged over each other: thousands of tiny contacts a second, each a small push into the same block. `speed` (m/s)
    and `load` may be arrays. Stereo."""
    v = np.broadcast_to(np.asarray(speed, float), (n,)) * np.broadcast_to(np.asarray(load, float), (n,)) ** 0.3
    catch = np.exp(1.1 * gusts(n, rng, 3, 120) - 0.6)  # it sticks and lets go, on every scale
    rate = np.clip(np.abs(v) * 1400 * catch, 0, 9000) / RATE
    tick = (rng.random(n) < rate) * (1 - rng.random(n)) ** (-1 / 2.2)
    tick = np.minimum(tick, 14) * rng.choice((-1.0, 1.0), n) * np.sqrt(np.maximum(np.abs(v) * catch, 0))
    slip = cut(tick, "low", 9000)
    thin = stuff in FLAT
    b = _pitched(_bank(stuff, thin)[int(rng.integers(SHAPES))], metres, stuff, thin)
    c = _pitched(_bank(stuff, thin)[int(rng.integers(SHAPES))], metres * 0.55, stuff, thin)
    x = B.through(slip, b, stuff, int(rng.integers(len(b.spots))), 3.0, 0.4) + 0.7 * B.through(slip, c, stuff, int(rng.integers(len(c.spots))), 3.0, 0.4)
    rub = cut(slip, "band", min(NYQUIST * 0.5, 2600 / metres ** 0.3), 0.6)
    return even(x) + 0.8 * even(rub)[:, None]
