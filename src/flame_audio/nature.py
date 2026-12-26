"""Sources from the natural world: water, fire, weather, creatures and people."""
from __future__ import annotations

import math
import re
from functools import lru_cache

import numpy as np
from scipy.signal import lfilter, sosfilt

from . import air, bodies, breakage, discharge
from .sources import MATERIALS, hit, pieces, soft, source, wide  # noqa: F401
from .synth import RATE, TAU, biquad, bubbles, curve, cut, even, folds, noise, place, resonate, samples, scatter, swell, times, tract, wander

GLOW = [493.88, 587.33, 739.99, 880.0, 987.77, 1174.66, 1479.98, 1760.0, 1975.5, 2349.3, 2960.0, 3520.0]  # D major without its fourth and seventh: any of them fits any other
CHIMES = [round(4 * f, 1) for f in GLOW if 3000 < 4 * f < 9500]  # the same tuning where wind chimes live. Small bells one after another between 1 and 3 kHz are a telephone
GLASS = [round(4 * f, 1) for f in GLOW if 4 * f < 9500]


# --- water ------------------------------------------------------------------------------------------------------------------
@lru_cache(4)
def _shards(kind: str) -> list:
    """Small bodies that ring: slivers of glass or crystal, no two the same shape. One metre long here, cut to size when they are played."""
    return [bodies.plate(1.0, 0.16 + 0.09 * (k % 4), 0.03 + 0.012 * (k % 3), kind, taper=0.5 * (k % 2), chipped=k + 1 if k % 3 else 0, orders=(11, 6), keep=26) for k in range(10)]


def glints(n, rng, at, gain, notes=GLASS, ring=0.5, kind="glass", which=None):
    """Tiny bodies of glass touched one after another. Each is a real sliver with all its own pitches, touched by something hard for a
    few millionths of a second. Pure tones in their place are a toy glockenspiel."""
    out, shards, bank = np.zeros((n, 2)), _shards(kind), {}
    for q, (t, g) in enumerate(zip(at, gain)):
        i, j, take = int(rng.integers(len(notes)) if which is None else which[q]), int(rng.integers(len(shards))), int(rng.integers(3))
        if (i, j, take) not in bank:
            b = shards[j]
            k = notes[i] * rng.uniform(0.985, 1.015) / b.hz[0]
            b = b._replace(hz=b.hz * k, spots=b.spots * k ** 1.5, out=b.out * k ** -0.5, mass=b.mass / k ** 3)
            long = samples(min(ring * 2.2, 3.0))
            x = bodies.ring(b, kind, long, [(0, int(rng.integers(len(b.spots))), bodies.push(rng, rng.uniform(0.00006, 0.00022), 0.3), 1.0)], 1.0, 4.5 / max(ring, 0.02), 1e-3)
            bank[i, j, take] = x / max(np.abs(x).max(), 1e-12)
        place(out, bank[i, j, take] * rng.uniform(0.6, 1), t, g, rng.uniform(-0.9, 0.9))
    return out


@source("water", "something enters or leaves the water: slap, boom of the cavity, spray, falling drops, foam", ("Splash, splatter", "Water", "Slosh", "Waves, surf", "Stream"), 2.5, size=(0.1, 12), height=(0.5, 300), hard=(0, 1), foam=(0, 1), crystal=(0, 1))
def splash(n, rng, size=2.0, height=None, hard=0.6, foam=0.5, crystal=0.0):
    s, t, out = size ** 0.5, times(n), np.zeros((n, 2))
    fall = 2 * math.sqrt(2 * (height or 3 + 5 * size) * 0.28 / 9.8)  # up and back down, at Earth's gravity
    fall = min(fall, 0.8 + 0.4 * fall)  # films hurry the water down, and ears prefer it
    k = min(n, samples(0.35 * s))
    tk = times(k)
    slap = cut(noise(k, rng, -2.5), "low", 900 + 5200 * hard / s ** 0.5) * np.exp(-tk / (0.028 * s)) * np.minimum(1, tk / 0.002)
    place(out, slap * (0.7 + 1.3 * hard), 0, 2.4)
    for _ in range(3 + int(2 * s)):  # the hole in the water closes: deep, rising gulps
        r = rng.uniform(16, 44) * size ** 0.75
        f0, d = 3000 / r, rng.uniform(0.1, 0.24) * s ** 0.5
        m = samples(d * 4)
        tm = times(m)
        gulp = np.sin(TAU * np.cumsum(f0 * (1 + 1.3 * (tm / d) * 0.3)) / RATE) * np.exp(-tm / d) * np.minimum(1, tm / 0.012)
        place(out, soft(gulp, 1.6), 0.03 + rng.exponential(0.11) * s, rng.uniform(0.25, 0.6), rng.uniform(-0.4, 0.4))
    # thrown water: a torn sheet of spray, roaring first and thinning as it falls
    e = np.minimum(1, t / (0.018 * s)) * (np.exp(-t / (0.12 * s + 0.05 * fall)) + 0.24 * np.exp(-((t - fall * 0.72) / (0.3 * fall)) ** 2))

    def spray():
        tatter = 0.35 + 0.65 * np.clip(np.abs(cut(noise(n, rng), "low", 90 / s ** 0.5)) * 9 / s ** 0.25, 0, 1.6)
        return cut(cut(noise(n, rng, -2.6), "high", 260 / s), "low", 2400 + 9000 * np.exp(-t / (0.2 * s)) + 1500 * foam) * tatter * e
    out += wide(spray) * 1.15
    count = [[0, 260 * s], [fall * 0.6, 420 * s, "smooth"], [fall * 1.05, 130 * s, "smooth"], [fall * 2.2, 5, "exp"], [99, 1]]
    at = scatter(rng, n / RATE, count)
    r = np.clip(0.45 * (1 + rng.pareto(1.7, len(at))), 0.35, 9)
    out += bubbles(n, rng, at, r, 0.05 * np.clip(r, 0.4, 5) ** 0.9 * rng.uniform(0.2, 1, len(at)), 0.16, tune=GLOW if crystal > 0.75 else None, ring=1 + 1.2 * crystal) * 1.25
    if foam:
        fz = np.minimum(1, t / (0.4 * s)) * np.exp(-t / (0.9 * s + 0.2 * fall))
        out += wide(lambda: cut(noise(n, rng, -1), "high", 2600) * np.abs(noise(n, rng, -1.5)) ** 1.5 * fz) * 0.13 * foam
    if crystal:
        g = scatter(rng, n / RATE, [[0, 9], [fall * 0.5, 20], [fall * 1.4, 9], [fall * 3, 1]])
        out += glints(n, rng, g, rng.uniform(0.05, 0.4, len(g)) ** 1.4, ring=0.2 + 0.4 * crystal) * crystal * 0.6  # few: many at once are a window breaking
    return soft(out * 0.9, 1.3)


@source("water", "running or pouring water, from a trickle (0.2) to a torrent (5)", ("Water", "Stream", "Pour", "Gurgling", "Waterfall", "Trickle, dribble", "Fill (with liquid)"), 3.0, True, size=(0.1, 10), crystal=(0, 1), rough=(0, 1))
def stream(n, rng, size=1.0, crystal=0.0, rough=0.5):
    at = scatter(rng, n / RATE, 320 * min(size, 3) ** 0.6)
    r = np.clip(0.7 * (1 + rng.pareto(1.5, len(at))), 0.5, 7 * size ** 0.3 + 2)
    lull = 0.55 + 0.45 * wander(n, rng, 3)
    g = 0.06 * np.clip(r, 0.4, 6) ** 0.8 * rng.uniform(0.1, 1, len(at)) * lull[np.minimum((at * RATE).astype(int), n - 1)]
    out = bubbles(n, rng, at, r, g, 0.12, tune=GLOW if crystal > 0.75 else None, ring=1 + 1.2 * crystal) * 2
    out += wide(lambda: cut(noise(n, rng, -3), "band", 700, 0.4) * (0.6 + 0.4 * np.abs(wander(n, rng, 30)))) * 0.07 * size * (0.5 + rough)
    if crystal:
        h = scatter(rng, n / RATE, 9)
        out += glints(n, rng, h, rng.uniform(0.04, 0.25, len(h)) ** 1.3, ring=0.2) * crystal * 0.6
    return out


@source("water", "single drops, dripping", ("Drip", "Water", "Liquid", "Plop"), 2.0, True, size=(0.2, 6), rate=(0, 60), crystal=(0, 1))
def drops(n, rng, size=1.0, rate=3.0, crystal=0.0):
    out = np.zeros((n, 2))
    when = scatter(rng, n / RATE, rate)
    for at in when if len(when) else [rng.uniform(0, 0.2 * n / RATE)]:  # however short: a drip has at least one drop
        p, g = rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1)
        for i in range(1 + (rng.random() < 0.6)):  # a tick where it lands, then the bubble it leaves, rising as it closes
            k = samples(0.2)
            tk, d = times(k), 0.012 * size ** 0.5 * rng.uniform(0.6, 1.6)  # over at once: a drop that rings on is a telephone
            f = 950 * 2 ** rng.normal(0, 0.2) / size ** 0.7
            x = np.sin(TAU * np.cumsum(f * (1 + 0.29 * np.minimum(tk / d, 3))) / RATE) * np.exp(-tk / d) * np.minimum(1, tk / 0.0012)
            tick = cut(noise(k, rng), "band", 4300 / size ** 0.2, 0.7) * np.exp(-tk / 0.0006)
            spit = scatter(rng, 0.08, 160)  # and the spray it throws: a dozen bubbles too small to have a note
            spray = bubbles(k, rng, spit, rng.uniform(0.5, 3, len(spit)) * size ** 0.4, 0.22 * rng.uniform(0.1, 1, len(spit)) ** 1.5, 0.05).mean(1)
            x = 0.75 * x + 0.25 * tick / max(np.abs(tick).max(), 1e-9) + 0.33 * spray / max(np.abs(spray).max(), 1e-9)
            place(out, x * 0.7, at + i * rng.uniform(0.04, 0.12), g * 0.5 ** i, p)
        if crystal:
            place(out, glints(samples(1.4), rng, [0.0], [1.0], ring=0.6), at + 0.012, 0.4 * crystal * g, p)
    return out


@source("water", "open sea or shore: swells that build, break and hiss away", ("Waves, surf", "Ocean", "Wind", "Water"), 8.0, True, size=(0.2, 8), rate=(0.02, 1), foam=(0, 1), crystal=(0, 1))
def waves(n, rng, size=1.5, rate=None, foam=0.6, crystal=0.0):
    rate, t = rate or 0.24 / size ** 0.3, times(n)

    def side():
        x = cut(noise(n, rng, -5), "low", 420) * (0.4 + 0.2 * wander(n, rng, 0.6)) * 0.8
        at = -rng.uniform(0, 1) / rate
        while at < t[-1]:
            d, g = rng.uniform(0.8, 1.3) / rate, rng.uniform(0.45, 1)
            u = np.clip((t - at) / d, 0, 1)
            rise = np.where(u < 0.38, (u / 0.38) ** 3, np.exp(-(u - 0.38) * 5.5)) * (u > 0) * (u < 1) * np.clip((1 - u) * 8, 0, 1)
            wash = np.where(u < 0.42, 0, np.exp(-(u - 0.42) * 4)) * np.clip((u - 0.42) * 12, 0, 1) * np.clip((1 - u) * 6, 0, 1)
            if (rise.max() + wash.max()) > 0.01:
                x = x + g * (cut(noise(n, rng, -3.5), "low", 300 + 3200 * rise) * rise * 1.2 + foam * 0.35 * cut(noise(n, rng, -1), "band", 5200 - 2400 * u, 0.5) * wash * (0.6 + 0.4 * np.abs(wander(n, rng, 24))))
            at += d * rng.uniform(0.55, 0.8)
        return x
    out = wide(side)
    if crystal:
        h = scatter(rng, n / RATE, 5)
        out += glints(n, rng, h, rng.uniform(0.04, 0.2, len(h)), ring=0.7) * crystal * 0.5
    return out


@source("water", "heard from below: pressure, slow churning, rising bubbles", ("Gurgling", "Water", "Boiling", "Rumble"), 4.0, True, size=(0.2, 8), rate=(0, 200), rough=(0, 1))
def underwater(n, rng, size=2.0, rate=14, rough=0.5):
    z = (size / 2) ** 0.35

    def level(x):
        return x / max(x.std(), 1e-9)
    x = 0.062 * np.stack([level(cut(noise(n, rng, -3.3), "low", 310 / z * 2 ** (0.4 * rough * wander(n, rng, 2)), 1.0) * np.clip(0.7 + 0.4 * wander(n, rng, 0.9), 0.1, 2)) for _ in (0, 1)], 1)
    at, r, g, p = [], [], [], 0.0
    while rate and p < n / RATE:  # air goes up in strings, each bubble a little smaller and higher than the one before
        a, r0, g0 = p, rng.uniform(2.9, 11.2) * z ** 0.3, rng.uniform(0.2, 1)
        for i in range(rng.integers(3, 15)):
            at.append(a), r.append(r0 * rng.uniform(0.6, 1.2) * 0.96 ** i), g.append(0.055 * g0)
            a += rng.exponential(0.25)
        p += rng.exponential(0.25 * 14 / rate) + 0.05
    keep = np.array(at) < n / RATE - 0.05 if at else np.zeros(0, bool)
    if keep.any():
        x += 1.4 * bubbles(n, rng, np.array(at)[keep], np.array(r)[keep], np.array(g)[keep], 0.26, ring=0.8)
    x = np.stack([cut(x[:, c], "low", 1050 + 500 * rough) for c in (0, 1)], 1)
    f = 48 / z * 2 ** (0.25 * wander(n, rng, 0.8))
    return x + rough * 0.025 * (np.sin(TAU * np.cumsum(f) / RATE) * (0.5 + 0.5 * wander(n, rng, 0.7)))[:, None]


# --- fire and weather ----------------------------------------------------------------------------------------------------------
@source("fire", "flames: licking air, hiss and snapping wood", ("Fire", "Crackle", "Wood"), 4.0, True, size=(0.2, 8), crackle=(0, 1), rough=(0, 1))
def fire(n, rng, size=1.5, crackle=0.6, rough=0.6):
    """Flames are small balls of burning gas letting go one after another, so their flutter has a pitch of its own that falls with size;
    over it a thin steady hiss. What makes it a fire is the wood: steam bursting out of it, mostly tiny, now and then a proper pop."""
    z = size ** 0.4
    puff, f0 = 11 / z, 95 / z
    x = even(air.living(n, rng, lambda c, t: (c / f0) ** 0.6 / (1 + (c / f0) ** 1.9), 0.55 + 0.6 * rough, 0.78, 120, puff / 3))
    p = np.cumsum(puff * 2 ** (0.7 * wander(n, rng, 4))) / RATE  # each flame lets go of its tip about ten times a second
    x *= (0.65 + 0.6 * (p % 1.0) ** 1.5 * (0.5 + 0.5 * np.abs(wander(n, rng, 5))))[:, None]
    x += (0.16 + 0.12 * rough) * even(air.living(n, rng, lambda c, t: (c / 3000) ** 0.8 / (1 + (c / 4200 * z ** 0.5) ** 2.2), 0.3 + 0.2 * rough, 0.5, 60, 1.5))
    if crackle:
        lull = np.exp(np.clip(1.0 * wander(400, rng, 1.6 * n / 400), -3, 1.6))
        grid = np.linspace(0, n / RATE, 400)
        at = scatter(rng, n / RATE, [[float(a), float(400 * crackle * min(z, 1.4) * b)] for a, b in zip(grid, lull)])
        big = np.minimum(0.12 * (1 - rng.random(len(at))) ** (-1 / 2.6), 1.5)
        if len(at):
            snaps, loud = breakage.pops(n, rng, at, big, z ** 0.7), big > 0.45
            snaps = snaps + 0.15 * breakage.cracks(n, rng, at[loud], big[loud], "wood", 0.12 * z ** 0.5, 2.5)
            return np.tanh(x * (0.13 - 0.05 * crackle) + (0.35 + 0.4 * crackle) * snaps / max(np.quantile(np.abs(snaps), 0.9995), 1e-9))
    return soft(x * 0.4, 0.8)


@source("weather", "wind: gusts, and a howl through gaps", ("Wind", "Howl", "Wind noise (microphone)", "Whistling"), 8.0, True, speed=(0.1, 6), gust=(0, 1), howl=(0, 1), bright=(0, 1))
def wind(n, rng, speed=1.0, gust=0.6, howl=0.25, bright=0.4):
    # Slow gusts alone read as surf. What says "wind" is the quick, restless flutter of a narrow low band, different in each ear.
    slow = np.clip(0.9 + gust * 0.55 * wander(n, rng, 0.3) + gust * 0.2 * wander(n, rng, 1.1), 0.12, 2) * speed ** 0.4
    g = np.clip(slow * (1 + 0.42 * wander(n, rng, 7.5)), 0.04, 2.6)

    def level(x):
        return x / max(x.std(), 1e-9)

    def side():
        own = np.clip(g * (1 + 0.4 * wander(n, rng, 12)), 0.04, 3)
        x = level(cut(noise(n, rng, -5.6), "band", 105 + 235 * own, 1.5) * own ** 1.8)
        x += (0.03 + 0.09 * bright) * level(cut(noise(n, rng, -2), "band", np.minimum(4600 * (0.6 + 0.6 * own), 12000), 0.45) * own ** 2.4)
        for i in range(3):
            f = (330 + 230 * i) * 2 ** (0.35 * (own - 0.9) + 0.08 * wander(n, rng, 1.3))
            x += howl * 0.55 / (1 + i) * level(cut(noise(n, rng), "band", f, 38) * np.clip(own - 0.35, 0, 2) ** 2)
        return 0.2 * x * speed ** 0.5
    return wide(side)


@source("weather", "rain, from drizzle (0.2) to a downpour (4)", ("Rain", "Raindrop", "Rain on surface", "Water"), 6.0, True, size=(0.1, 6), material=["grass", "stone", "metal", "water", "wood"])
def rain(n, rng, size=1.0, material="stone"):
    out = wide(lambda: cut(cut(noise(n, rng, -1.2), "high", 700), "low", 9500) * (0.85 + 0.15 * wander(n, rng, 1.5))) * 0.12 * size ** 0.7
    at = scatter(rng, n / RATE, 190 * min(size, 3) ** 0.7)
    if material == "water":
        r = np.clip(0.6 * (1 + rng.pareto(2.2, len(at))), 0.5, 5)
        return out + bubbles(n, rng, at, r, 0.09 * rng.uniform(0.1, 1, len(at)) * r ** 0.7, 0.2) * 1.6
    bank = []
    for _ in range(30):  # a drop bursts: a tick, and a crown of spray that is over in a few thousandths of a second. The thing under it only colours that
        k = samples(0.03 if material != "metal" else 0.14)
        tt, x = times(k), hit(k, rng, material, rng.uniform(0.12, 0.4), 0.8, 0.5)
        spray = cut(noise(k, rng), "band", rng.uniform(1800, 6500), 0.7) * np.exp(-tt / rng.uniform(0.0012, 0.005)) * np.minimum(1, tt / 0.0002)
        bank.append((1.0 if material == "metal" else 0.35) * x + 0.9 * spray / max(np.abs(spray).max(), 1e-9))
    for t in at:
        place(out, bank[rng.integers(30)], t, 0.32 * rng.uniform(0, 1) ** 2.5, rng.uniform(-1, 1))
    return out


@source("weather", "thunder: a rip and a crack when close, then claps rolling in from farther and farther up", ("Thunder", "Thunderstorm", "Explosion", "Boom", "Rumble", "Eruption"), 5.0, size=(0.3, 6), bright=(0, 1), height=(20, 8000))
def thunder(n, rng, size=2.0, bright=0.7, height=600):
    """A crooked channel kilometres long. Close by, its foot is a crack that tears the air; the parts farther up arrive over seconds as
    claps, each stretch of it that lies across your way one swell, later ones softer and duller; hills and clouds hand it all back."""
    near, s = max(height * 0.28, 12.0), size ** 0.4
    far = min(near / 500, 1.0)
    out, start = np.zeros((n, 2)), 0.0
    if far < 0.5:
        torn = np.sort(0.2 * rng.beta(2.6, 1, 34))  # it feels its way down first, faster and faster
        start = 0.2
        up = 90 + 60 * size
        x, _ = discharge.spark(min(n, samples(0.5)), discharge.crooked(rng, (near * 0.7, near * 0.7, 0), (near + rng.uniform(-0.3, 0.3) * up, near + 0.3 * up, up), 10, 0.24, 2.5), 0.0003 + 0.0006 * size ** 0.5, air=False)
        x = air.steepen(even(discharge.far(x, near * (1.6 - bright))), 0.5 + 0.4 * bright)
        x *= np.exp(-times(len(x)) / 0.09)[:, None]
        place(out, x, start, 1.0)
        place(out, x[:, ::-1], start + rng.uniform(0.09, 0.17), 0.5)
        out += 0.3 * (1 - 2 * far) * bright * discharge.arcs(n, rng, torn, 0.15 + (torn / 0.2) ** 2, 1.5)
    claps = np.concatenate([[start], np.sort(start + rng.exponential(0.72 * s, 5 + int(6 * s)))])
    loud = rng.lognormal(0, 0.55, len(claps)) * np.exp(-(claps - start) / (3.0 * s))
    loud[0] = 1.3
    rise, dull = 0.012 + 0.07 * far, 200 + 1000 * bright * (1 - far)

    def roll(c, t):
        dies = 0.33 * s * (c / 120) ** -0.35
        e = sum(g * (t >= a) * np.minimum(1, np.maximum(t - a, 0) / rise) * np.exp(-np.maximum(t - a, 0) / dies) for a, g in zip(claps, loud))
        top = dull * np.exp(-np.maximum(t - start, 0) / (1.1 * s)) + 170
        return e * (c / 60) ** 0.5 / (1 + (c / top) ** 2.3)
    body = air.steepen(even(air.living(n, rng, roll, 0.55, 0.8, 70, 3)), 0.6 + 0.3 * bright)
    out = (0.8 * out / max(np.abs(out).max(), 1e-9) if far < 0.5 else out) + (0.75 if far < 0.5 else 1.0) * body / max(np.abs(body).max(), 1e-9)
    low = bodies.ground(n, [(float(a), 9000 * size, float(g)) for a, g in zip(claps, loud)])
    out = out + 0.22 * (low / max(np.abs(low).max(), 1e-9))[:, None]
    return np.stack([cut(np.tanh(1.3 * out[:, c]), "high", 26) for c in (0, 1)], 1)


# --- creatures -------------------------------------------------------------------------------------------------------------------
BEASTS = {  # pitch and mouth at size 1, how much shriek, flutter a second, breath, how the pitch travels
    "dragon": (215, 640, 0.45, 60, 1.05, [[0, 0.5], [0.13, 1.25, "smooth"], [0.5, 1.12, "smooth"], [0.78, 0.8, "smooth"], [1, 0.3, "in"]]),
    "wyrm": (270, 700, 0.8, 66, 0.8, [[0, 0.45], [0.18, 1.35, "smooth"], [0.38, 1.0, "smooth"], [0.6, 1.5, "smooth"], [1, 0.35, "in"]]),
    "lion": (178, 520, 0.0, 65, 1.1, [[0, 0.5], [0.11, 1.28, "smooth"], [0.6, 1.0, "smooth"], [1, 0.3, "in"]]),
    "bear": (150, 470, 0.0, 50, 1.3, [[0, 0.6], [0.2, 1.15, "smooth"], [0.6, 1.0, "smooth"], [1, 0.4, "in"]]),
    "demon": (160, 500, 0.1, 22, 1.0, [[0, 0.7], [0.3, 1.05, "smooth"], [0.7, 0.85, "smooth"], [1, 0.4, "in"]]),
    "void": (215, 640, 0.6, 52, 1.05, [[0, 0.5], [0.13, 1.3, "smooth"], [0.42, 0.98, "smooth"], [0.6, 1.32, "smooth"], [0.82, 0.75, "smooth"], [1, 0.28, "in"]]),
    "bird": (900, 1500, 0.9, 60, 0.5, [[0, 0.7], [0.15, 1.3, "smooth"], [1, 0.6]]),
}


def throat(n, rng, f0, mouth, jaw, rough, breath, press=0.66, narrow=0.17):
    """One animal throat: stumbling folds, breath torn by those same folds, and a mouth that opens."""
    x = folds(np.clip(f0, 12, 6000), rng, rough, press, 0.012)
    torn = np.abs(cut(np.abs(x), "low", 300))
    x = x + 0.35 * breath * noise(n, rng, -1) * torn / max(torn.max(), 1e-9)
    a, b, c, d = mouth, mouth * 2.15, mouth * 4.1, mouth * 6.1
    y = tract(x, [[a * (0.55 + 0.6 * jaw), a * narrow, 0], [b * (0.65 + 0.45 * jaw), b * narrow * 0.8, 0], [c, c * 0.25, -15], [d, d * 0.25, -21]])
    y += 0.7 * cut(x, "low", a * 0.8)
    return y / max(np.abs(y).max(), 1e-9)


@source("creatures", "a roar: chest, throat and shriek at once, as large as you like", ("Roar", "Roaring cats (lions, tigers)", "Growling", "Bellow"), 2.6, who=list(BEASTS), size=(0.3, 12), rough=(0, 1), scream=(0, 1), breath=(0, 2), open=(0, 1), pitch=(15, 2000))
def roar(n, rng, who="dragon", size=3.0, rough=0.95, scream=None, breath=None, open=0.9, pitch=None):  # noqa: A002
    base, mouth, sc, rate, br, path = BEASTS[who]
    sc, br, secs, raw = sc if scream is None else scream, 0.06 * br if breath is None else 0.5 * breath, n / RATE, 0.55 * rough
    # A roar is pushed out in heaves, and pitch, mouth and strength all follow each one. Held steady for a second it is a lorry
    c = max(1, round(secs / 0.62))
    u = np.cumsum(1 + 0.35 * wander(n, rng, 1.5))
    u = u / u[-1] * c
    heave = np.where(u % 1 < 0.22, np.sin(math.pi / 2 * (u % 1) / 0.22) ** 2, np.cos(math.pi / 2 * (u % 1 - 0.22) / 0.78))
    heave = heave * np.concatenate([[1.0], rng.uniform(0.85, 1, c)])[np.minimum(u.astype(int), c)]
    f0 = (pitch or (1.76 if who != "bird" else 1) * base / size ** 0.2) * curve([[t * secs, v, *h] for t, v, *h in path], n) * 2 ** (0.05 * wander(n, rng, 7) + 0.6 * (heave - 0.6))
    jaw = curve([[0, 0.35], [secs * 0.16, 1, "smooth"], [secs * 0.6, 0.9], [secs, 0.3, "smooth"]], n) * open + (1 - open) * 0.4
    jaw = jaw * (1 - 0.88 * open * (1 - heave))
    e = curve([[0, 0], [min(0.2, secs * 0.12), 1, "smooth"], [secs * 0.55, 0.86], [secs * 0.8, 0.46, "smooth"], [secs, 0, "smooth"]], n) * (1 + 0.2 * wander(n, rng, 6)) * (1 - 0.42 * (1 - heave))
    shake = 1 - 0.09 * rough * np.clip(np.abs(wander(n, rng, 0.5 * rate)), 0, 1)
    m = mouth / size ** 0.12
    main = throat(n, rng, f0, m, jaw, raw, br, 0.57, 0.1)
    other = throat(n, rng, f0 * 2 ** (rng.uniform(1, 3) / 12), m * 1.09, jaw, raw, br, 0.57, 0.1)  # a second throat, never quite together
    x = np.stack([main + 0.45 * other, 0.45 * np.roll(other, samples(0.009)) + main], 1)
    if size > 1:  # a trace of chest an octave below; more of it and the ear goes back to the lorry
        chest = cut(throat(n, rng, f0 * 0.5, m * 0.62, jaw, raw, br * 0.6, 0.57, 0.1), "low", 900)
        x += (0.05 * chest)[:, None]
    if sc:
        cry = folds(np.clip(f0 * rng.uniform(4.6, 5.4) * (1 + 0.04 * wander(n, rng, 24)), 60, 5000), rng, 0.25 + 0.2 * raw, 0.9, 0.02) + 0.3 * noise(n, rng, -1) * np.abs(wander(n, rng, 90))
        k = size ** 0.15
        cry = tract(cry, [[1500 / k * (0.7 + 0.5 * jaw), 420, 0], [2700 / k, 520, -4], [4300 / k, 900, -10]]) * swell(n, 0.32, 1.2)
        x += (sc * 0.4 / max(np.abs(cry).max(), 1e-9)) * np.stack([cry, np.roll(cry, samples(0.007))], 1)
    x = x / np.abs(x).max()
    if who == "demon":  # torn on purpose, and beating against itself
        x = soft(x * (0.75 + 0.25 * np.sin(TAU * np.cumsum(f0 * 0.33) / RATE))[:, None], 3.1)
    y = cut(x * (e * shake)[:, None], "low", 9000)
    folds_ = np.abs(cut(np.abs(x.mean(1)), "low", 160))
    rasp = wide(lambda: cut(noise(n, rng), "band", 3600 * (0.7 + 0.5 * jaw), 0.7)) * (e * folds_ / max(folds_.max(), 1e-9))[:, None]  # breath torn to shreds on the way out: what makes it close
    y += 0.10 * (0.6 + sc) * rasp / max(np.abs(rasp).max(), 1e-9)
    under = np.sin(TAU * np.cumsum(f0 * 0.25) / RATE) * e * (1 + 0.5 * wander(n, rng, 14))
    return y + (0.02 * min(size, 6) * under)[:, None]  # felt in the floor; more than this only eats the room the voice needs


@source("creatures", "low breathing growl of something big and close", ("Growling", "Roar", "Roaring cats (lions, tigers)", "Snoring", "Purr", "Breathing"), 2.5, who=list(BEASTS), size=(0.3, 12), rough=(0, 1), breath=(0, 2))
def growl(n, rng, who="dragon", size=3.0, rough=0.85, breath=1.0):
    base, mouth, _, _, _, _ = BEASTS[who]
    # a growl is a snarl held back: pressed folds, a narrow throat, a mouth nearly shut. A bigger beast gets a chest under it, not mud
    k = size ** 0.1
    f0 = max(base * 0.86, 120) / k * 2 ** (0.05 * wander(n, rng, 2.8))
    jaw = 0.46 + 0.3 * wander(n, rng, 2)
    m = max(mouth * 1.2, 560) / k
    y = throat(n, rng, f0, m, jaw, 0.62 * rough, 0.87 * breath, 1.0, 0.116) + 0.21 * cut(throat(n, rng, f0 * 0.5, m * 0.62, jaw, 0.62 * rough, 0.87 * breath), "low", 900)
    y = cut(y, "low", 1700) + 0.35 * cut(y, "high", 1700)
    if size > 2:
        y += min(0.5, 0.1 * size ** 0.6) * cut(throat(n, rng, f0 * 0.27, m * 0.4, jaw, rough, breath), "low", 380)
    return cut(y, "low", 6400) * swell(n, 0.4, 0.7) * (1 + 0.1 * wander(n, rng, 3))


@source("creatures", "a thin high shriek: bird of prey, bat, small dragon, ghost", ("Bird", "Squawk", "Screaming", "Squeal", "Bird vocalization, bird call, bird song", "Owl"), 1.0, size=(0.2, 6), rough=(0, 1), pitch=(200, 6000), turn=(-2, 2))
def screech(n, rng, size=1.0, rough=0.5, pitch=None, turn=-0.6):
    f = (pitch or 1500 / size ** 0.6) * 2 ** (turn * np.linspace(-0.3, 1, n) ** 2 * np.sign(np.linspace(-0.3, 1, n)) + 0.06 * wander(n, rng, 32) + 0.04 * np.sin(TAU * 11 * times(n)))
    x = folds(np.clip(f, 80, 6000), rng, 0.55 * rough, 1.0, 0.02) + rough * 0.5 * noise(n, rng, -1) * np.abs(wander(n, rng, 110))
    y = tract(x, [[f * 1.0, 300, 0], [f * 2.02, 500, -2], [3600 / size ** 0.2, 900, -6], [6200 / size ** 0.2, 1500, -12]])
    return soft(y / max(np.abs(y).max(), 1e-9) * swell(n, 0.3, 0.7), 2 + 2 * rough)


# --- people --------------------------------------------------------------------------------------------------------------------------
VOWELS = {  # five resonances of an adult man's mouth
    "a": (750, 1220, 2550, 3400, 4500), "ah": (680, 1120, 2500, 3400, 4500), "o": (520, 880, 2450, 3300, 4400), "oh": (460, 800, 2400, 3300, 4400), "u": (330, 760, 2280, 3250, 4300),
    "uh": (600, 1180, 2450, 3400, 4500), "e": (520, 1800, 2520, 3500, 4500), "i": (290, 2250, 3000, 3600, 4600), "w": (300, 640, 2250, 3200, 4300), "m": (260, 1050, 2200, 3200, 4300),
    "n": (270, 1500, 2500, 3300, 4300), "y": (270, 2200, 2950, 3600, 4600), "r": (340, 1150, 1550, 3200, 4300)}
SAYINGS = {  # (mouth shape, share of the time, how voiced, how breathy), and the tune over the length
    "woah": ([("w", 0.09, 1, 0.1), ("oh", 0.2, 1, 0.12), ("o", 0.4, 1, 0.12), ("uh", 0.2, 1, 0.2), ("oh", 0.11, 0.7, 0.5)], [[0, 0.86], [0.22, 1.28, "smooth"], [0.45, 1.16], [1, 0.72, "smooth"]]),
    "wow": ([("w", 0.12, 1, 0.1), ("a", 0.42, 1, 0.12), ("o", 0.26, 1, 0.15), ("u", 0.2, 0.8, 0.3)], [[0, 0.9], [0.3, 1.35, "smooth"], [1, 0.75, "smooth"]]),
    "ah": ([("ah", 0.7, 1, 0.15), ("a", 0.3, 0.8, 0.4)], [[0, 1], [0.25, 1.12, "smooth"], [1, 0.85]]),
    "ooh": ([("u", 0.35, 1, 0.12), ("oh", 0.3, 1, 0.12), ("u", 0.35, 0.8, 0.35)], [[0, 0.9], [0.4, 1.22, "smooth"], [1, 0.82]]),
    "hey": ([("e", 0.16, 0.1, 1.0), ("e", 0.44, 1, 0.12), ("i", 0.4, 0.9, 0.2)], [[0, 1.05], [0.3, 1.3, "smooth"], [1, 0.9]]),
    "ha": ([("a", 0.3, 0.05, 1.2), ("a", 0.5, 1, 0.3), ("ah", 0.2, 0.4, 0.9)], [[0, 1.2], [1, 0.85]]),
    "no": ([("n", 0.16, 1, 0.05), ("o", 0.44, 1, 0.12), ("u", 0.4, 0.9, 0.2)], [[0, 1.1], [0.25, 1.3, "smooth"], [1, 0.75]]),
    "gasp": ([("uh", 0.35, 0.0, 1.3), ("a", 0.65, 0.0, 1.0)], [[0, 1], [1, 1.2]]),
    "scream": ([("a", 0.15, 1, 0.3), ("a", 0.85, 1, 0.35)], [[0, 1.5], [0.15, 2.5, "smooth"], [0.7, 2.35], [1, 1.6, "in"]]),
    "grunt": ([("uh", 0.6, 1, 0.3), ("m", 0.4, 0.6, 0.5)], [[0, 1.1], [1, 0.7]]),
    "yeah": ([("y", 0.1, 1, 0.1), ("e", 0.2, 1, 0.12), ("a", 0.5, 1, 0.15), ("ah", 0.2, 0.7, 0.4)], [[0, 1.1], [0.25, 1.65, "smooth"], [0.7, 1.45], [1, 0.95, "smooth"]]),
    "woo": ([("w", 0.1, 1, 0.1), ("u", 0.75, 1, 0.12), ("u", 0.15, 0.7, 0.3)], [[0, 1.3], [0.25, 2.3, "smooth"], [0.75, 2.2], [1, 1.5, "smooth"]]),
    "yay": ([("y", 0.12, 1, 0.1), ("e", 0.5, 1, 0.12), ("i", 0.38, 0.9, 0.2)], [[0, 1.2], [0.3, 1.8, "smooth"], [0.7, 1.7], [1, 1.2, "smooth"]]),
    "boo": ([("m", 0.05, 0.6, 0.1), ("u", 0.8, 1, 0.12), ("u", 0.15, 0.6, 0.3)], [[0, 1], [0.2, 0.92], [1, 0.7, "smooth"]]),
    "haha": ([], []),
    "hiyah": ([("i", 0.12, 0.2, 1.2), ("i", 0.16, 1, 0.2), ("y", 0.08, 1, 0.1), ("a", 0.64, 1, 0.3)], [[0, 1.3], [0.35, 1.9, "smooth"], [1, 1.2]]),
}
PEOPLE = {"man": (118, 1.0), "woman": (208, 1.17), "kid": (290, 1.34), "giant": (62, 0.68), "elder": (105, 0.97)}


def saying(text: str) -> tuple[str, float]:
    """The word behind a spelling, and how stretched it is: "woaaahhhh" is woah, long."""
    t = re.sub(r"[^a-z]", "", text.lower())
    flat = re.sub(r"(.)\1+", r"\1", t)
    alias = {"whoa": "woah", "woa": "woah", "wo": "woah", "whoah": "woah", "a": "ah", "ahh": "ah", "o": "ooh", "oh": "ooh", "oo": "ooh", "hah": "ha", "hya": "hiyah", "ya": "yeah", "yea": "yeah", "yes": "yeah", "yah": "yeah", "whoo": "woo", "wu": "woo", "wuhu": "woo", "wohu": "woo", "hurray": "yay", "huray": "yay", "horay": "yay", "yipe": "yay", "bu": "boo", "hahaha": "haha", "hehe": "haha", "laugh": "haha", "laughter": "haha", "lol": "haha", "hiya": "hiyah", "aah": "ah", "argh": "scream", "arg": "scream", "uh": "grunt", "ugh": "grunt", "hm": "grunt"}
    if re.fullmatch(r"(w+h*o{2,}(h+o+)*)+|bo{2,}", t):  # woooo, woohoo, booo: two o's or more, not the one in whoa
        return ("boo" if t[0] == "b" else "woo"), len(t) - 3
    word = t if t in SAYINGS else flat if flat in SAYINGS else alias.get(flat, "")
    return word, max(0, len(t) - len(flat))


@source("creatures", "the cry of something small and wild: a throat torn by its own breath, too rough to be a person", ("Animal", "Wild animals", "Crow", "Bird", "Caw", "Screaming"), 0.9, pitch=(200, 1500), rough=(0, 1))
def cry(n, rng, pitch=624, rough=1.0):
    scale = 1.17
    secs, t = n / RATE, times(n)
    f = pitch * rng.uniform(0.95, 1.05) * curve([[0, 0.75], [min(0.15, secs * 0.2), 1, "smooth"], [secs * 0.67, 0.95], [secs, 0.6, "in"]], n)
    f *= 2 ** (1.26 * (0.3 * wander(n, rng, 7) + 0.2 * wander(n, rng, 23) + 0.25 * np.sin(TAU * 6 * t)) / 12)
    x = folds(f, rng, 0.12 * rough, 0.84, 0.029 * rough)
    x = x + 1.2 * rough * noise(n, rng) * np.abs(cut(np.abs(x), "low", 900))
    for i, c in enumerate((1120, 1300, 2600, 3500, 4600)):
        c = np.maximum(c * scale, f * 1.02) if i == 0 else np.full(n, c * scale)
        x = cut(x, "low", c, float(np.mean(c)) / ((80, 100, 140, 200, 260)[i] * 1.6))
        x = x / max(np.abs(x).max(), 1e-9)
    for c in range(5500, 12500, 1000):
        x = cut(x, "low", min(c * scale, 21000), c / 500)
    x = sosfilt(biquad("highshelf", 1200, 0.6, -3), sosfilt(biquad("peak", 2900, 0.8, 11), x / max(np.abs(x).max(), 1e-9)))
    return x * curve([[0, 0], [min(0.05, secs * 0.1), 1, "smooth"], [secs * 0.67, 0.9], [secs, 0, "smooth"]], n)


SHRIEK = {"man": 960, "woman": 1230, "kid": 1210, "giant": 800, "elder": 900}


def shriek(n, rng, who, effort=1.0):
    """A real scream: the voice thrown up to a thousand cycles and more, torn by breath, trembling seventy times a second, the mouth wide open."""
    scale, secs, t = max(PEOPLE[who][1], 0.85), n / RATE, times(n)
    f = SHRIEK[who] * (0.72 + 0.3 * effort) * rng.uniform(0.94, 1.06) * curve([[0, 0.7], [min(0.12, secs * 0.2), 1, "smooth"], [secs * 0.67, 0.96], [secs, 0.7, "in"]], n)
    f *= 2 ** ((0.3 * wander(n, rng, 7) + 0.2 * wander(n, rng, 23) + 0.25 * np.sin(TAU * 6 * t)) / 12)
    x = folds(f, rng, 0.05, 0.4 + 0.5 * effort, 0.007)
    x = x * (1 + 0.45 * effort * np.sin(TAU * np.cumsum(70 + 15 * wander(n, rng, 5)) / RATE))
    x = x + (0.5 + 0.7 * effort) * noise(n, rng) * np.abs(cut(np.abs(x), "low", 900))
    for i, c in enumerate((1120, 1500, 2800, 3700, 4700)):
        c = np.maximum(c * scale, f * 1.02) if i == 0 else np.full(n, c * scale)
        x = cut(x, "low", c, float(np.mean(c)) / ((80, 100, 140, 200, 260)[i] * (1.3 + (1.5 * effort if i == 0 else 0.3))))
        x = x / max(np.abs(x).max(), 1e-9)
    for c in range(5500, 12500, 1000):
        x = cut(x, "low", min(c * scale, 21000), c / 500)
    x = sosfilt(biquad("highshelf", 1700, 0.6, -5 + 9 * effort), sosfilt(biquad("peak", 2900, 0.8, 3 + 5 * effort), x / max(np.abs(x).max(), 1e-9)))
    return x * curve([[0, 0], [min(0.05, secs * 0.1), 1, "smooth"], [secs * 0.67, 0.9], [secs, 0, "smooth"]], n)


def laugh(n, rng, who, effort, breath):
    """Puffs of "ha", five a second, each a little lower and weaker than the last, and a breath in between runs."""
    out, t, f, i = np.zeros(n), 0.0, 1.45 + 0.5 * effort, 0
    run = int(rng.integers(5, 9))
    while t < n / RATE - 0.08:
        k = samples(rng.uniform(0.15, 0.19))
        place(out, ha(k, rng, who, f * (0.965 ** i) * rng.uniform(0.96, 1.04), effort, breath), t, 0.93 ** i * rng.uniform(0.8, 1))
        t, i = t + rng.uniform(0.17, 0.215), i + 1
        if i >= run:
            t, i, run = t + rng.uniform(0.18, 0.4), 0, int(rng.integers(4, 8))
    return out


def clap(rng, hz=None):
    """Two hands: a slap with the hollow of the palms in it, over in a few hundredths of a second."""
    k = samples(0.09)
    c, t, x = hz or rng.uniform(1300, 2700), times(k), noise(k, rng)
    x = cut(cut(x, "band", c, 3.0) + 0.1 * cut(x, "band", c * 2.3, 1.6) + 0.3 * cut(x, "high", 4500), "high", 500)
    x *= np.minimum(1, t / 0.0008) * (np.exp(-t / 0.011) + 0.3 * np.exp(-t / 0.05))
    return x / max(np.abs(x).max(), 1e-9)


@source("people", "somebody snaps their fingers", ("Finger snapping", "Hands", "Clapping"), 0.4, pitch=(1500, 4000), hard=(0, 1))
def fingers(n, rng, pitch=2300, hard=0.7):
    """The finger slides off the thumb, then lands in the hollow of the hand, which rings for a moment."""
    out, k, c = np.zeros(n), min(n, samples(0.14)), pitch * rng.uniform(0.94, 1.06)
    t = times(k)

    def part(kind, hz, q=0.7):
        x = cut(noise(k, rng), kind, hz, q)
        return x / max(np.abs(x).max(), 1e-9)
    x = (part("band", c, 11) + 0.16 * part("band", c * 2.4, 7)) * (np.exp(-t / 0.004) + 0.44 * np.exp(-t / 0.041))
    x += (0.05 + 0.3 * hard) * 0.5 * part("high", 6000) * np.exp(-t / 0.002) + 0.42 * part("band", 420, 2) * np.exp(-t / 0.006)
    out[:k] = x * np.minimum(1, t / 0.0003)
    return out


@source("people", "clapping: one pair of hands, a few people, or a hall full of them", ("Clapping", "Applause", "Hands", "Finger snapping"), 3.0, True, count=(1, 400), pace=(0.5, 9), together=(0, 1))
def claps(n, rng, count=40, pace=4.4, together=0.0):
    """Everyone keeps a pace of their own. With together=1 they fall into one beat."""
    out, crowd = np.zeros((n, 2)), int(count)
    kit = [clap(rng) for _ in range(min(crowd * 3, 48))]
    for i in range(min(crowd, 160)):
        own, mine = rng.uniform(0.8, 1.2) if together < 1 else 1.0, [kit[int(j)] for j in rng.integers(0, len(kit), 3)]
        beat = 1 / pace * (own * (1 - together) + together)
        t, g, p = rng.uniform(0, beat) * (1 - together) if crowd > 1 else 0.0, rng.uniform(0.15, 1) ** 2.2 if crowd > 1 else 1.0, rng.uniform(-0.9, 0.9) if crowd > 1 else 0.0
        while t < n / RATE - 0.02:
            place(out, mine[int(rng.integers(3))], max(0, t + rng.normal(0, 0.012)), g * rng.uniform(0.7, 1), p)
            t += beat * rng.uniform(0.93, 1.07) if together < 1 else beat
    return out


@source("people", "a crowd going wild: shouts, woos, screams and whistles over a roar of voices", ("Cheering", "Crowd", "Applause", "Shout", "Whoop", "Screaming", "Children shouting", "Yell"), 4.0, size=(1, 10), power=(0, 1), kids=(0, 1), whistles=(0, 1), clapping=(0, 1))
def cheer(n, rng, size=4.0, power=0.6, kids=0.85, whistles=0.6, clapping=0.3):
    """Nobody starts or stops with anybody else, and no two hold the same note: that is what tells a cheer from a choir."""
    out, secs = np.zeros((n, 2)), n / RATE
    long = min(1.0, 0.35 + 0.17 * size)  # a handful of high voices holding on is an alarm: few people shout short and low, a stadium holds
    words, share = ["scream", "woo", "yeah", "yay", "ah", "hey"], np.array([0.3 + 1.2 * power, 2.6, 1.6, 1.9, 2.3, 0.8])
    for i in range(int(secs * (4.4 + 1.15 * size)) + 2):
        t = rng.uniform(0, 0.25) if i < 8 else rng.uniform(0, max(0.1, secs - 0.5))
        last = min(rng.uniform(0.75, 1.8) * long, secs - t)
        p, w = "kid" if rng.uniform() < kids * long else ("man", "woman")[int(rng.integers(2))], words[int(rng.choice(6, p=share / share.sum()))]
        if last > 0.2:
            f0 = PEOPLE[p][0] * rng.uniform(0.9, 1.53) * (1 if p == "kid" else 0.9 + 0.6 * long)
            x = speak(samples(last), rng, w, p, float(np.clip(power + rng.normal(0.1, 0.2), 0, 1)), 0.35, f0)
            far = rng.uniform() ** 0.76  # most of a crowd stands behind the front row
            place(out, cut(x, "low", 9000 - 6000 * far), t, (1 - 0.8 * far) * rng.uniform(0.5, 1), rng.uniform(-0.9, 0.9))
    out /= max(np.abs(out).max(), 1e-9)
    for side in range(2):  # the thousands behind them: throats without words
        x = noise(n, rng)
        x = cut(x, "band", 1288 + 120 * wander(n, rng, 0.7), 1.74) + 0.55 * cut(x, "band", 3350, 1.4) + 0.3 * cut(x, "band", 644, 1.2)
        out[:, side] += 0.3 * min(1.0, size / 4) ** 2 * x / max(np.abs(x).max(), 1e-9) * (1 + 0.25 * wander(n, rng, 2.5))
    for _ in range(int(rng.poisson(whistles * (0.6 + secs)))):  # two fingers in the mouth
        k = samples(rng.uniform(0.3, 0.7))
        hz = rng.uniform(1900, 2900) * np.interp(np.linspace(0, 1, k), [0, 0.18, 0.4, 0.62, 1], [0.62, 1, 0.72, 1.12, 0.7])
        place(out, (np.sin(TAU * np.cumsum(hz) / RATE) + 0.06 * noise(k, rng)) * swell(k, 0.1, 1.2), rng.uniform(0, max(0.05, secs - 0.4)), rng.uniform(0.05, 0.14), rng.uniform(-0.9, 0.9))
    if clapping:
        hands = claps(n, rng, int(8 + 8 * size), 4.6)
        out += 0.4 * clapping * hands / max(np.abs(hands).max(), 1e-9)
    return out * curve([[0, 0], [min(0.18, secs * 0.2), 1, "smooth"], [secs * 0.6, 0.9], [secs, 0, "smooth"]], n)[:, None]


def ha(n, rng, who, tune, effort, breath):
    return speak(n, rng, "ha", who, effort, breath + 0.2, tune * PEOPLE[who][0])


def speak(n, rng, word, who, effort, breath, at=None):
    f0, scale = PEOPLE[who]
    f0 = at or f0
    if word == "scream":
        return shriek(n, rng, who, effort)
    if word == "haha":
        return laugh(n, rng, who, effort, breath)
    parts, tune = SAYINGS[word]
    secs = n / RATE
    marks = np.concatenate([[0], np.cumsum([p[1] for p in parts])])
    marks = marks / marks[-1] * secs
    mids = (marks[1:] + marks[:-1]) / 2
    mids[0], mids[-1] = 0, secs

    def path(values):
        return curve([[t, v, "smooth"] for t, v in zip(mids, values)], n)
    f = f0 * rng.uniform(0.92, 1.1) * curve([[t * secs, v, *h] for t, v, *h in tune], n) * (1 + 0.35 * effort)
    f *= 2 ** ((0.25 * np.sin(TAU * np.cumsum(5.2 + 0.5 * wander(n, rng, 2)) / RATE) * np.clip(times(n) - 0.35, 0, 0.6) + 0.3 * wander(n, rng, 7) + 0.12 * wander(n, rng, 23)) / 12)  # a voice is never still
    src = folds(f, rng, 0.02 + 0.12 * max(0, effort - 0.7), 0.25 + 0.6 * effort, 0.004)
    puff = cut(np.abs(src), "low", 900)
    air = noise(n, rng) * (0.25 + 0.75 * puff / max(puff.max(), 1e-9))
    x = src * path([p[2] for p in parts]) + 0.05 * air * path([p[3] for p in parts]) * (0.5 + breath) * (1.2 - effort * 0.6)
    for i in range(5):  # the mouth in a row, as in a real one: each resonance shapes what the last let through
        centre = path([VOWELS[p[0]][i] for p in parts]) * scale * rng.uniform(0.97, 1.03)
        if i == 0:
            centre = np.maximum(centre, f * 1.02) * (1 + 0.18 * effort)  # people open wider to be louder
        x = cut(x, "low", centre, float(np.mean(centre)) / ((80, 100, 140, 200, 260)[i] * (1 + 0.8 * breath)))
        x = x / max(np.abs(x).max(), 1e-9)
    for c in range(5500, 12500, 1000):  # the resonances above speech: without them a voice sounds like it is under a blanket
        x = cut(x, "low", min(c * scale * rng.uniform(0.97, 1.03), 21000), c / 500)
    x = sosfilt(biquad("highshelf", 1200, 0.6, 4 * effort), sosfilt(biquad("peak", 2900, 0.8, 3 + 7 * effort), x / max(np.abs(x).max(), 1e-9)))
    e = curve([[0, 0], [min(0.05, secs * 0.1), 1, "smooth"], [secs * 0.62, 0.92], [secs, 0, "smooth"]], n)
    return x * e * (1 + 0.08 * wander(n, rng, 5))


@source("people", "a person or a crowd making a sound: woah, wow, ah, ooh, hey, ha, no, gasp, scream, grunt, hiyah", ("Shout", "Yell", "Speech", "Gasp", "Screaming", "Children shouting", "Crowd", "Cheering", "Hubbub, speech noise, speech babble", "Singing", "Whoop", "Vocal music", "Choir", "Chant"), 1.4, say=None, who=[*PEOPLE, "crowd", "people"], power=(0, 1), breath=(0, 1), count=(1, 40))
def voice(n, rng, say="woah", who="man", power=0.5, breath=0.3, count=None):
    word, _ = saying(say)
    if not word:
        from .core import Problem
        raise Problem(f"Flame cannot say '{say}'.", "unknown-word", fix="It knows " + ", ".join(SAYINGS) + " (repeat letters to stretch them). For real speech, import a recording: flame audio import line.wav")
    if who in ("crowd", "people"):
        out = np.zeros((n, 2))
        for _ in range(count or (16 if who == "crowd" else 3)):
            late = rng.uniform(0, 0.16) if who == "people" else rng.exponential(0.12)
            k = max(samples(0.3), int((n - samples(late)) * rng.uniform(0.72, 1)))
            x = speak(k, rng, word, rng.choice(["man", "man", "woman", "woman", "kid"]), np.clip(power + rng.normal(0, 0.15), 0, 1), breath)
            place(out, x, late, rng.uniform(0.4, 1), rng.uniform(-0.8, 0.8))
        return out
    return speak(n, rng, word, who, power, breath)


@source("creatures", "insects at night: crickets and a far shimmer", ("Cricket", "Insect", "Mosquito", "Chirp, tweet"), 6.0, True, count=(1, 30), rate=(0.2, 8))
def crickets(n, rng, count=6, rate=1.6):
    out = np.zeros((n, 2))
    for _ in range(int(count)):
        f, r, p, g, t = rng.uniform(3900, 5200), rate * rng.uniform(0.7, 1.4), rng.uniform(-1, 1), rng.uniform(0.1, 1) ** 2, rng.uniform(0, 1)
        k = samples(0.17)
        u = times(k)
        chirp = np.sin(TAU * f * u) * np.maximum(0, np.sin(TAU * 33 * u)) ** 1.5 * swell(k, 0.4, 0.6)
        while t < n / RATE:
            place(out, chirp, t, g * rng.uniform(0.7, 1), p)
            t += rng.uniform(0.9, 1.15) / r
    return out


@source("creatures", "small birds calling", ("Bird", "Bird vocalization, bird call, bird song", "Chirp, tweet"), 6.0, True, rate=(0.05, 6), pitch=(900, 7000))
def birds(n, rng, rate=0.8, pitch=3200):
    out = np.zeros((n, 2))
    kinds = [(pitch * rng.uniform(0.7, 1.5), rng.integers(2, 7), rng.uniform(0.05, 0.14), rng.uniform(-0.8, 0.8), rng.uniform(-1, 1)) for _ in range(4)]
    for at in scatter(rng, n / RATE, rate):
        f, notes, d, bend, p = kinds[rng.integers(4)]
        g = rng.uniform(0.15, 1)
        for i in range(notes):
            k = samples(d * rng.uniform(0.7, 1.2))
            u = np.linspace(0, 1, k)
            hz = f * 2 ** (bend * u + 0.12 * np.sin(TAU * 28 * u * d * 3) + rng.uniform(-0.1, 0.1))
            place(out, (np.sin(TAU * np.cumsum(hz) / RATE) + 0.15 * np.sin(2 * TAU * np.cumsum(hz) / RATE)) * swell(k, 0.3, 1), at + i * d * 1.35, g, p)
    return out


@source("ground", "something dry gives under a load: a hinge, a floorboard, a ship, a rope", ("Creak", "Squeak", "Door", "Wood", "Cupboard open or close"), 1.4, material=["wood", "metal"], size=(0.2, 8), speed=(0.1, 6), squeak=(0, 1), rough=(0, 1))
def creak(n, rng, material="wood", size=1.0, speed=1.0, squeak=0.55, rough=0.5):
    """It sticks and slips. Slowly that is single dry ticks; quicker they run together and the panel cries out, a different length and pitch each time."""
    s, k_, secs = size ** 0.4, 1.6 if material == "metal" else 1.0, n / RATE
    ticks = np.maximum(0, np.diff(np.floor(np.cumsum(19 * speed / s ** 0.5 * np.clip(1 + 0.9 * wander(n, rng, 9), 0.1, 4)) / RATE), prepend=0)) * rng.uniform(0.2, 1, n)
    dry = resonate(lfilter([1], [1, -math.exp(-1 / (0.006 * RATE))], ticks) * (0.2 + 0.8 * rng.standard_normal(n)), 510 * k_ / s * np.array([1, 1.44, 2.31, 3.76, 5.5]), 0.006, [0.9, 0.7, 0.35, 0.3, 0.6])
    f, a, t = np.zeros(n), np.zeros(n), 0.01
    while t < secs - 0.05:
        d = 0.38 * s ** 0.5 / speed ** 0.5 * rng.uniform(0.4, 1.8)
        i, k = samples(t), min(samples(d), n - samples(t))
        u = np.linspace(0, 1, k)
        f[i:i + k] = 417 * k_ / s * 2 ** (0.42 * rng.normal()) * (0.75 + 0.25 * np.sin(math.pi * u ** 1.9)) * 2 ** ((0.36 * wander(k, rng, 20)) if k > 4000 else 0)
        a[i:i + k] = swell(k, 0.25, 0.9) * rng.uniform(0.25, 1)
        t += d + rng.exponential(0.004 + 0.12 * rough)
    slips = np.maximum(0, np.diff(np.floor(np.cumsum(f * (1 + 0.4 * wander(n, rng, 150))) / RATE), prepend=0)) * a
    modes = 1190 * k_ / s * np.array([1, 1.44, 2.31, 3.1, 3.76, 5.5, 6.9])
    cry = resonate(slips * (0.92 + 0.08 * rng.standard_normal(n)), np.minimum(modes, 16000), 0.017 * (modes / modes[0]) ** -0.6, [0.9, 0.7, 0.8, 0.5, 0.6, 0.5, 0.3])
    y = squeak * cry / max(np.abs(cry).max(), 1e-9) + (1 - 0.55 * squeak) * 0.8 * dry / max(np.abs(dry).max(), 1e-9)
    return soft(y / max(np.abs(y).max(), 1e-9), 1.2)


# --- feet and ground -----------------------------------------------------------------------------------------------------------------
# loose ground: grains a second under the sole, their pitch and its spread in octaves, how much each rings, how long, and the hiss between
LOOSE = {"gravel": (1500, 900, 0.64, 3.9, 0.0095, 0.3), "snow": (1900, 760, 0.55, 3.6, 0.011, 0.34), "sand": (1700, 1300, 0.5, 1.4, 0.007, 0.5), "dirt": (800, 560, 0.5, 2.2, 0.010, 0.2),
         "grass": (900, 1700, 0.6, 1.5, 0.007, 0.34), "leaves": (1200, 2500, 0.7, 2.0, 0.005, 0.26)}


def grains(n, rng, gap, many, hz, spread, q, ring, hiss, z=1.0):
    """Hundreds of small contacts pressed together under heel and ball. A few loud ones would be shots; this many are a crunch."""
    out, bank = np.zeros(n), []
    for _ in range(18):
        k = samples(ring * 7)
        x = cut(noise(k, rng), "band", np.clip(hz * 2 ** rng.normal(0, spread) / z ** 0.4, 120, 14000), q) * np.exp(-times(k) / (ring * rng.uniform(0.5, 2))) * np.minimum(1, times(k) / 0.0006)
        bank.append(x / max(np.abs(x).max(), 1e-9))
    end = min(n / RATE - 0.01, 0.42)
    at = [[float(u), float(many * (math.exp(-((u - 0.025) / 0.03) ** 2) + 1.4 * math.exp(-((u - gap - 0.01) / (0.045 * z)) ** 2)))] for u in np.linspace(0, end, 40)]
    for a in scatter(rng, end, at):
        place(out, bank[rng.integers(18)], a, 0.09 * rng.lognormal(0, 0.6))
    t = times(n)
    air = cut(noise(n, rng), "band", 2300 * (hz / 900) ** 0.4, 0.4)
    e = np.minimum(1, t / 0.012) * np.exp(-t / 0.026) + 0.6 * np.minimum(1, np.maximum(0, t - gap) / 0.012) * np.exp(-np.maximum(0, t - gap) / 0.03)
    return out + hiss * 0.35 * air / max(air.std() * 3, 1e-9) * e


@source("ground", "one footstep: heel, ball and whatever the ground does", ("Walk, footsteps", "Thump, thud", "Tap", "Clip-clop", "Run", "Crunch", "Crushing", "Slosh", "Wood"), 0.45, material=list(MATERIALS) + ["gravel", "water", "leaves"], size=(0.3, 12), speed=(0.3, 3), wet=(0, 1))
def step(n, rng, material="stone", size=1.0, speed=1.0, wet=0.0):
    """Heel, then ball. A shoe hardly sounds; what sounds is the floor it pushes on, the air it squeezes out, the sole turning under the
    weight and, on anything loose, the grains it grinds together."""
    loose = material in LOOSE or material in ("mud", "cloth", "water", "gravel", "flesh")
    floor = {"wood": "wood", "metal": "metal", "steel": "metal", "armor": "metal", "bell": "metal", "ice": "ice", "glass": "ice", "crystal": "ice", "plastic": "wood", "bone": "wood"}.get(material, "dirt" if loose else "stone")
    z = size ** 0.4
    gap = rng.uniform(0.075, 0.1) * z / speed ** 0.6
    at, big = [0.0, gap], [1.0, rng.uniform(0.4, 0.6)]
    if rng.random() < 0.5:  # the toes come down last
        at, big = at + [gap * rng.uniform(1.2, 1.5)], big + [0.2]
    t, force = times(n), np.zeros((n, breakage.ZONES))
    zone = int(rng.integers(breakage.ZONES))
    for i, (u, g) in enumerate(zip(at, big)):
        f = bodies.push(rng, rng.uniform(0.0022, 0.0034) * z * (1 + 0.9 * (i > 0)) * (1.6 if loose else 1.0) / speed ** 0.3, 0.35)
        place(force[:, zone], f, u, g)
        if i == 0 and not loose:  # the edge of the heel gets there first, and it is hard
            place(force[:, zone], bodies.push(rng, 0.0007 * z, 0.4), u, 0.35 * speed ** 0.5)
    out = even(breakage.answer(force, floor, rng, 2.0)) * (0.35 if loose else 1.0)
    f0 = 210 / z

    def whump(c, tt):
        e = sum(g * (tt >= q) * np.minimum(1, np.maximum(tt - q, 0) / 0.003 + 0.1) * np.exp(-np.maximum(tt - q, 0) / (0.02 * z * (c / 200) ** -0.4)) for q, g in zip(at, big))
        return e * (c / f0) ** 0.9 / (1 + (c / f0) ** 2.4)
    out = out + (0.75 if not loose else 0.5) * even(air.living(n, rng, whump, 0.4, 0.85, 200, 20, True, 0.4))
    out += (0.25 + 0.12 * min(size, 4)) * even(bodies.ground(n, [(u, 18 * size ** 1.5, g) for u, g in zip(at, big)]))[:, None]
    # the sole turns and slides a little as the weight rolls over it, on whatever dust lies there
    turn = np.exp(-((t - 0.75 * gap) / (0.4 * gap)) ** 2) + 0.7 * np.exp(-((t - 2.1 * gap) / (0.5 * gap)) ** 2)
    rate = 2600 * z * turn * np.exp(np.clip(1.1 * air.gusts(n, rng, 12, 300) - 0.4, -4, 1.4))
    for c in (0, 1):
        g = (rng.random(n) < rate / RATE) * np.minimum((1 - rng.random(n)) ** (-1 / 2.2), 6) * rng.choice((-1.0, 1.0), n)
        out[:, c] += (0.05 + 0.03 * speed) * even(cut(cut(g, "band", 1500 if floor == "wood" else 2300, 0.45), "low", 7000))
    if material in LOOSE:
        out = 0.45 * out + 0.6 * even(grains(n, rng, gap, *LOOSE[material], z))[:, None]
    if material in ("water", "mud") or wet:
        w = max(wet, 1.0 if material == "water" else 0.35 if material == "mud" else 0)
        out += w * even(splash(n, rng, 0.25 * size, 0.6, 0.35, 0.2))
    return out


@source("ground", "dragging, scraping or sliding across a surface", ("Scrape", "Scratch", "Rub", "Skidding", "Squeak"), 1.2, True, material=list(MATERIALS), size=(0.2, 10), speed=(0.1, 6), rough=(0, 1))
def scrape(n, rng, material="stone", size=1.0, speed=1.0, rough=0.6):
    """Two real faces over each other: thousands of small catches a second, each a knock on the thing that is dragged (breakage.py)."""
    m = MATERIALS[material]
    if "stuff" in m and material != "rubber":
        x = breakage.grind(n, rng, m["stuff"], 0.34 * size ** 0.6, (0.35 + 0.8 * speed) * np.exp(np.clip(0.7 * rough * air.gusts(n, rng, 2, 30), -3, 1.2)), 1 + rough)
    else:
        top = m.get("grain", (900, 0.8, 0, 0))[0] / size ** 0.2 * speed ** 0.25
        x = even(air.living(n, rng, lambda c, t: (c / top) ** 0.9 / (1 + (c / top) ** 2.8), 0.7 + 0.9 * rough, 0.75, 500, 4))
    if size > 1.5:  # its weight on the ground
        f0 = 150 / size ** 0.3
        x = even(x) + 0.3 * min(size, 6) ** 0.5 * even(air.living(n, rng, lambda c, t: (c / f0) ** 0.8 / (1 + (c / f0) ** 3.2), 0.9, 0.8, 60, 3))
    return x


@source("ground", "something round rolling", ("Rumble", "Skateboard", "Thump, thud"), 2.0, True, material=list(MATERIALS), size=(0.2, 12), speed=(0.1, 6))
def roll(n, rng, material="stone", size=2.0, speed=1.0):
    z, turn = size ** 0.35, 1.9 * speed / size ** 0.5
    p = np.cumsum(np.full(n, turn) * np.clip(1 + 0.12 * wander(n, rng, 1), 0.3, 2)) / RATE
    shape = 0.5 + 0.5 * np.sin(TAU * p) * np.sin(TAU * p * 2.3 + 1)  # nothing that rolls is quite round

    def level(x):
        return x / max(x.std(), 1e-9)
    x = level(cut(noise(n, rng, -4), "low", 420 / z) * (0.35 + 0.65 * shape ** 1.4) * np.clip(1 + 0.45 * wander(n, rng, 14 * speed ** 0.5), 0.1, 2.5))
    x += 0.4 * level(cut(noise(n, rng, -2), "band", MATERIALS[material]["hz"] / z, 0.9) * shape ** 2 * np.clip(wander(n, rng, 26), 0, 2) ** 1.5)
    x *= 0.22
    solid = {"metal": "armor", "steel": "armor", "bell": "armor", "crystal": "glass"}.get(material, material)  # in contact all the time, so it never rings free
    flat = [hit(samples(0.22), rng, solid, size * rng.uniform(0.5, 0.9), 0.5, 0.5) for _ in range(4)]
    for i in np.flatnonzero(np.diff(np.floor(p * 2.3)) > 0):  # its corners meet the ground
        place(x, flat[rng.integers(4)], i / RATE + rng.normal(0, 0.012), rng.uniform(0.1, 0.3))
    return soft(x, 1.1)


@source("ground", "deep rumbling: an earthquake, something huge moving below", ("Rumble", "Thunder", ), 4.0, True, size=(0.3, 10), rough=(0, 1), rate=(0.2, 20))
def rumble(n, rng, size=3.0, rough=0.5, rate=6.0):
    f0 = 74 / size ** 0.25
    x = air.living(n, rng, lambda c, t: (c / f0) ** 0.9 / (1 + (c / f0) ** 3.4) + (0.05 + 0.12 * rough) / (1 + (c / 420) ** 3), 0.6 + 0.6 * rough, 0.88, max(16.0, rate * 7), max(0.5, rate / 5))
    at = scatter(rng, n / RATE, 4 + 2.2 * rate)
    jolts = bodies.ground(n, [(float(a), 1500 * size * m, m) for a, m in zip(at, rng.lognormal(-0.4, 0.7, len(at)))]) if len(at) else np.zeros(n)
    return soft(even(x) + (0.2 + 0.5 * rough) * even(jolts)[:, None], 0.6 + rough)
