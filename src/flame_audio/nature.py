"""Sources from the natural world: water, fire, weather, creatures and people."""
from __future__ import annotations

import math
import re

import numpy as np
from scipy.signal import sosfilt

from .sources import MATERIALS, hit, pieces, soft, source, wide  # noqa: F401
from .synth import RATE, TAU, biquad, bubbles, curve, cut, folds, noise, place, resonate, ringing, samples, scatter, swell, times, tract, wander

GLOW = [523.25, 587.33, 739.99, 880.0, 987.77, 1174.66, 1479.98, 1760.0, 1975.5, 2349.3, 2960.0, 3520.0]  # an open, floating set of pitches


# --- water ------------------------------------------------------------------------------------------------------------------
def glints(n, rng, at, gain, notes=GLOW, ring=0.5):
    """Droplets that ring like tiny glasses."""
    out = np.zeros((n, 2))
    for t, g in zip(at, gain):
        f = notes[rng.integers(len(notes))] * rng.choice([1, 1, 2])
        k = samples(ring * rng.uniform(0.5, 1.5))
        x = ringing(k, [f, f * 2.76, f * 5.4], [ring, ring * 0.45, ring * 0.2], [1, 0.35, 0.14], rng)
        a = samples(0.0015)
        x[:a] *= np.linspace(0, 1, a)
        place(out, x, t, g, rng.uniform(-0.9, 0.9))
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
        g = scatter(rng, n / RATE, [[0, 26], [fall * 0.5, 60], [fall * 1.4, 26], [fall * 3, 2]])
        out += glints(n, rng, g, rng.uniform(0.05, 0.4, len(g)) ** 1.4, ring=0.13 + 0.12 * crystal) * crystal * 0.5  # short: ringing on turns water into a xylophone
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
    for at in scatter(rng, n / RATE, rate):
        r, p, g = rng.uniform(1.4, 3.6) * size, rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1)
        place(out, cut(noise(samples(0.006), rng), "high", 3000) * np.exp(-times(samples(0.006)) / 0.001), at, 0.12 * g, p)
        for i in range(rng.integers(1, 4)):
            place(out, bubbles(samples(0.3), rng, np.array([0.0]), np.array([r * rng.uniform(0.6, 1.1)]), np.array([1.0]), 0.5, False, ring=1.8), at + 0.012 + 0.03 * i * rng.uniform(0.5, 2), g * 0.7 ** i, p)
        if crystal:
            place(out, glints(samples(1.4), rng, [0.0], [1.0], ring=0.9), at + 0.012, 0.5 * crystal * g, p)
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
        out += glints(n, rng, h, rng.uniform(0.04, 0.2, len(h)), ring=0.7) * crystal * 0.8
    return out


@source("water", "heard from below: pressure, slow churning, rising bubbles", ("Gurgling", "Water", "Boiling", "Rumble"), 4.0, True, size=(0.2, 8), rate=(0, 200), rough=(0, 1))
def underwater(n, rng, size=2.0, rate=14, rough=0.5):
    x = wide(lambda: cut(noise(n, rng, -5), "low", 240 * 2 ** wander(n, rng, 0.7, 0.6), 1.2) * (0.7 + 0.3 * wander(n, rng, 0.9)))
    at = scatter(rng, n / RATE, rate)
    r = rng.uniform(3, 14, len(at)) * size ** 0.4
    x += cut(bubbles(n, rng, at, r, rng.uniform(0.1, 0.6, len(at)), 0.5, ring=1.5), "low", 1500) * 0.8
    f = 48 / size ** 0.3 * 2 ** (0.25 * wander(n, rng, 0.8))
    return x + rough * 0.35 * (np.sin(TAU * np.cumsum(f) / RATE) * (0.5 + 0.5 * wander(n, rng, 0.7)))[:, None]


# --- fire and weather ----------------------------------------------------------------------------------------------------------
@source("fire", "flames: licking air, hiss and snapping wood", ("Fire", "Crackle", "Wood"), 4.0, True, size=(0.2, 8), crackle=(0, 1), rough=(0, 1))
def fire(n, rng, size=1.5, crackle=0.6, rough=0.6):
    lick = lambda: (cut(noise(n, rng, -4.5), "low", 380 * 2 ** (rough * wander(n, rng, 5))) * (0.55 + 0.45 * wander(n, rng, 7)) * size ** 0.4  # noqa: E731
                    + 0.16 * cut(noise(n, rng, -1), "band", 3400, 0.4) * (0.6 + 0.4 * wander(n, rng, 11)))
    out = wide(lick)
    for at in scatter(rng, n / RATE, 26 * crackle * size ** 0.4):
        k, z = samples(0.05), min(rng.pareto(1.4) * 0.35 + 0.1, 2.5)
        x = noise(k, rng) * np.exp(-times(k) / (0.0006 + 0.0016 * z))
        x = cut(x, "band", rng.uniform(1200, 6800) / (0.6 + z) ** 0.5, 1.2) * 2.5
        for i in range(1 + (rng.random() < 0.3) * rng.integers(1, 5)):
            place(out, x, at + i * rng.uniform(0.004, 0.03), 0.9 * z * 0.7 ** i, rng.uniform(-0.8, 0.8))
    return out


@source("weather", "wind: gusts, and a howl through gaps", ("Wind", "Howl", "Wind noise (microphone)", "Whistling"), 8.0, True, speed=(0.1, 6), gust=(0, 1), howl=(0, 1), bright=(0, 1))
def wind(n, rng, speed=1.0, gust=0.6, howl=0.25, bright=0.4):
    g = np.clip(0.6 + gust * 0.7 * wander(n, rng, 0.35) + gust * 0.25 * wander(n, rng, 1.6), 0.05, 2) * speed ** 0.5

    def side():
        own = g * (1 + 0.15 * wander(n, rng, 2.5))
        x = cut(noise(n, rng, -4), "band", 190 + 420 * own, 0.5) * own ** 1.6 + (0.12 + 0.3 * bright) * cut(noise(n, rng, -2), "band", 1300 + 1800 * own, 0.6) * own ** 2.2
        for i in range(3):
            f = (430 + 260 * i) * 2 ** (0.45 * (own - 0.6) + 0.12 * wander(n, rng, 1.2))
            x = x + howl * 1.6 / (1 + i) * cut(noise(n, rng), "band", f, 26) * np.clip(own - 0.35, 0, 2) ** 2
        return x
    return wide(side)


@source("weather", "rain, from drizzle (0.2) to a downpour (4)", ("Rain", "Raindrop", "Rain on surface", "Water"), 6.0, True, size=(0.1, 6), material=["grass", "stone", "metal", "water", "wood"])
def rain(n, rng, size=1.0, material="stone"):
    out = wide(lambda: cut(cut(noise(n, rng, -1.2), "high", 700), "low", 9500) * (0.85 + 0.15 * wander(n, rng, 1.5))) * 0.12 * size ** 0.7
    at = scatter(rng, n / RATE, 190 * min(size, 3) ** 0.7)
    if material == "water":
        r = np.clip(0.6 * (1 + rng.pareto(2.2, len(at))), 0.5, 5)
        return out + bubbles(n, rng, at, r, 0.09 * rng.uniform(0.1, 1, len(at)) * r ** 0.7, 0.2) * 1.6
    bank = [hit(samples(0.03 if material != "metal" else 0.14), rng, material, rng.uniform(0.12, 0.4), 0.8, 0.5) for _ in range(30)]
    for t in at:
        place(out, bank[rng.integers(30)], t, 0.32 * rng.uniform(0, 1) ** 2.5, rng.uniform(-1, 1))
    return out


@source("weather", "thunder: a rip and a crack when close, then claps rolling in from farther and farther up", ("Thunder", "Thunderstorm", "Explosion", "Boom", "Rumble", "Eruption"), 5.0, size=(0.3, 6), bright=(0, 1), height=(20, 8000))
def thunder(n, rng, size=2.0, bright=0.7, height=600):
    from .sources import blast
    t, out, end = times(n), np.zeros((n, 2)), n / RATE
    far, at, i, s = min(max(height * 0.28, 8) / 500, 1.0), 0.0, 0, size ** 0.4
    if far < 0.5:  # the channel tearing open, before the crack
        for a in scatter(rng, 0.3, [[0, 60], [0.3, 190]]):
            k = samples(0.02)
            place(out, noise(k, rng) * np.exp(-times(k) / 0.0014), a, rng.uniform(0.1, 0.5) * (a / 0.3 + 0.2) * (1 - 2 * far) * bright, rng.uniform(-0.7, 0.7))
        at = 0.22
    while at < end * 0.7:  # each clap is a stretch of the channel whose parts arrive together
        dull = 1 / (1 + at * 0.9 + far * 2)
        k = min(n, samples(2.6 * s))
        x = wide(lambda: blast(k, rng, s * rng.uniform(0.7, 1.3), bright * dull, 0.02 + 0.09 * far + 0.02 * min(i, 3)))
        place(out, x, at, 1 if i == 0 else rng.uniform(0.3, 0.95) * math.exp(-at / (1.5 * s)), rng.uniform(-0.6, 0.6))
        at, i = at + 0.08 + rng.exponential(0.42) * size ** 0.3, i + 1
    roll = wide(lambda: cut(noise(n, rng, -4.6), "low", 700 * np.exp(-t / (1.8 * s)) + 160) * np.clip(0.4 + 0.7 * wander(n, rng, 2.6), 0, 1.2))
    return out / max(np.abs(out).max(), 1e-9) + roll * (np.minimum(1, t / 0.4) * np.exp(-t / (1.6 * s)))[:, None] * 0.3


# --- creatures -------------------------------------------------------------------------------------------------------------------
BEASTS = {  # pitch and mouth at size 1, how much shriek, flutter a second, breath, how the pitch travels
    "dragon": (215, 640, 0.45, 60, 1.05, [[0, 0.5], [0.13, 1.25, "smooth"], [0.5, 1.12, "smooth"], [0.78, 0.8, "smooth"], [1, 0.3, "in"]]),
    "wyrm": (270, 700, 0.8, 66, 0.8, [[0, 0.45], [0.18, 1.35, "smooth"], [0.38, 1.0, "smooth"], [0.6, 1.5, "smooth"], [1, 0.35, "in"]]),
    "lion": (178, 520, 0.0, 65, 1.1, [[0, 0.5], [0.11, 1.28, "smooth"], [0.6, 1.0, "smooth"], [1, 0.3, "in"]]),
    "bear": (150, 470, 0.0, 50, 1.3, [[0, 0.6], [0.2, 1.15, "smooth"], [0.6, 1.0, "smooth"], [1, 0.4, "in"]]),
    "demon": (160, 500, 0.1, 22, 1.0, [[0, 0.7], [0.3, 1.05, "smooth"], [0.7, 0.85, "smooth"], [1, 0.4, "in"]]),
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
    sc, br, secs = sc if scream is None else scream, br if breath is None else breath, n / RATE
    f0 = (pitch or base / size ** 0.2) * curve([[t * secs, v, *h] for t, v, *h in path], n) * 2 ** (0.05 * wander(n, rng, 7))
    jaw = curve([[0, 0.35], [secs * 0.16, 1, "smooth"], [secs * 0.6, 0.9], [secs, 0.3, "smooth"]], n) * open + (1 - open) * 0.4
    e = curve([[0, 0], [min(0.2, secs * 0.12), 1, "smooth"], [secs * 0.55, 0.86], [secs * 0.8, 0.46, "smooth"], [secs, 0, "smooth"]], n) * (1 + 0.2 * wander(n, rng, 6))
    shake = 1 - 0.3 * rough * np.clip(np.abs(wander(n, rng, rate)), 0, 1)
    m = mouth / size ** 0.12
    main = throat(n, rng, f0, m, jaw, rough, br)
    other = throat(n, rng, f0 * 2 ** (rng.uniform(1, 3) / 12), m * 1.09, jaw, rough, br)  # a second throat, never quite together
    x = np.stack([main + 0.45 * other, 0.45 * np.roll(other, samples(0.009)) + main], 1)
    if size > 1:  # what makes it huge is a chest an octave below, not a slower lion
        chest = cut(throat(n, rng, f0 * 0.5, m * 0.62, jaw, min(1, rough * 1.05), br * 0.6), "low", 900)
        x += (min(0.62, 0.2 * size ** 0.6) * chest)[:, None]
    if sc:
        cry = folds(np.clip(f0 * rng.uniform(4.6, 5.4) * (1 + 0.04 * wander(n, rng, 24)), 60, 5000), rng, 0.25 + 0.2 * rough, 0.9, 0.02) + 0.3 * noise(n, rng, -1) * np.abs(wander(n, rng, 90))
        k = size ** 0.15
        cry = tract(cry, [[1500 / k * (0.7 + 0.5 * jaw), 420, 0], [2700 / k, 520, -4], [4300 / k, 900, -10]]) * swell(n, 0.32, 1.2)
        x += (sc * 0.4 / max(np.abs(cry).max(), 1e-9)) * np.stack([cry, np.roll(cry, samples(0.007))], 1)
    x = x / np.abs(x).max()
    if who == "demon":  # torn on purpose, and beating against itself
        x = soft(x * (0.75 + 0.25 * np.sin(TAU * np.cumsum(f0 * 0.33) / RATE))[:, None], 3.1)
    y = cut(x * (e * shake)[:, None], "low", 5200)
    under = np.sin(TAU * np.cumsum(f0 * 0.25) / RATE) * e * (1 + 0.5 * wander(n, rng, 14))
    return y + (0.05 * min(size, 6) * under)[:, None]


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


@source("creatures", "a thin high shriek: bird of prey, bat, small dragon, ghost", ("Screech", "Bird", "Squawk", "Screaming", "Squeal", "Bird vocalization, bird call, bird song", "Owl"), 1.0, size=(0.2, 6), rough=(0, 1), pitch=(200, 6000), turn=(-2, 2))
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
    "hiyah": ([("i", 0.12, 0.2, 1.2), ("i", 0.16, 1, 0.2), ("y", 0.08, 1, 0.1), ("a", 0.64, 1, 0.3)], [[0, 1.3], [0.35, 1.9, "smooth"], [1, 1.2]]),
}
PEOPLE = {"man": (118, 1.0), "woman": (208, 1.17), "kid": (290, 1.34), "giant": (62, 0.68), "elder": (105, 0.97)}


def saying(text: str) -> tuple[str, float]:
    """The word behind a spelling, and how stretched it is: "woaaahhhh" is woah, long."""
    t = re.sub(r"[^a-z]", "", text.lower())
    flat = re.sub(r"(.)\1+", r"\1", t)
    alias = {"whoa": "woah", "woa": "woah", "wo": "woah", "whoah": "woah", "a": "ah", "ahh": "ah", "o": "ooh", "oh": "ooh", "oo": "ooh", "hah": "ha", "hya": "hiyah", "hiya": "hiyah", "aah": "ah", "argh": "scream", "arg": "scream", "uh": "grunt", "ugh": "grunt", "hm": "grunt"}
    word = t if t in SAYINGS else flat if flat in SAYINGS else alias.get(flat, "")
    return word, max(0, len(t) - len(flat))


def shriek(n, rng, who):
    """A real scream: the voice thrown up to three times its pitch, torn by breath, the mouth wide open."""
    f0, scale = PEOPLE[who]
    secs, t = n / RATE, times(n)
    f = float(np.clip(3 * f0, 560, 760)) * rng.uniform(0.95, 1.05) * curve([[0, 0.75], [min(0.15, secs * 0.2), 1, "smooth"], [secs * 0.67, 0.95], [secs, 0.6, "in"]], n)
    f *= 2 ** (1.26 * (0.3 * wander(n, rng, 7) + 0.2 * wander(n, rng, 23) + 0.25 * np.sin(TAU * 6 * t)) / 12)
    x = folds(f, rng, 0.12, 0.84, 0.029)
    x = x + 1.2 * noise(n, rng) * np.abs(cut(np.abs(x), "low", 900))
    for i, c in enumerate((1120, 1300, 2600, 3500, 4600)):
        c = np.maximum(c * scale, f * 1.02) if i == 0 else np.full(n, c * scale)
        x = cut(x, "low", c, float(np.mean(c)) / ((80, 100, 140, 200, 260)[i] * 1.6))
        x = x / max(np.abs(x).max(), 1e-9)
    for c in range(5500, 12500, 1000):
        x = cut(x, "low", min(c * scale, 21000), c / 500)
    x = sosfilt(biquad("highshelf", 1200, 0.6, -3), sosfilt(biquad("peak", 2900, 0.8, 11), x / max(np.abs(x).max(), 1e-9)))
    return x * curve([[0, 0], [min(0.05, secs * 0.1), 1, "smooth"], [secs * 0.67, 0.9], [secs, 0, "smooth"]], n)


def speak(n, rng, word, who, effort, breath):
    f0, scale = PEOPLE[who]
    if word == "scream":
        return shriek(n, rng, who)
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


# --- feet and ground -----------------------------------------------------------------------------------------------------------------
def crunch(n, rng, count, low, high, spread, soften=1.0):
    out = np.zeros(n)
    for at in np.sort(np.abs(rng.normal(0.03, spread, count))):
        k = samples(rng.uniform(0.002, 0.012) * soften)
        place(out, cut(noise(k * 3, rng), "band", rng.uniform(low, high), 1.0) * np.exp(-np.arange(k * 3) / k), at, rng.uniform(0.1, 1) ** 2)
    return out


@source("ground", "one footstep: heel, ball and whatever the ground does", ("Walk, footsteps", "Thump, thud", "Tap", "Clip-clop", "Run", "Crunch", "Crushing", "Slosh", "Wood"), 0.45, material=list(MATERIALS) + ["gravel", "water", "leaves"], size=(0.3, 12), speed=(0.3, 3), wet=(0, 1))
def step(n, rng, material="stone", size=1.0, speed=1.0, wet=0.0):
    solid = {"gravel": "stone", "water": "mud", "leaves": "dirt"}.get(material, material)
    out, gap, hard = np.zeros(n), rng.uniform(0.055, 0.085) / speed, min(1, 0.32 + 0.22 * speed)
    for at, g in ((0.0, 1.0), (gap, rng.uniform(0.45, 0.75))):  # heel, then ball
        place(out, hit(samples(0.35), rng, solid, 1.4 * size, hard, 0.4), at, g)
        m = samples(0.12)
        place(out, np.sin(TAU * np.cumsum(68 / size ** 0.4 + 60 * np.exp(-times(m) / 0.01)) / RATE) * np.exp(-times(m) / (0.024 * size ** 0.4)), at, g * (0.5 + 0.3 * size))
    crisp = {"snow": (70, 900, 3200, 0.05, 2.2), "gravel": (60, 1400, 6500, 0.05, 1), "sand": (90, 1200, 5000, 0.05, 1.5), "leaves": (70, 2500, 8500, 0.06, 1), "grass": (45, 1500, 6000, 0.05, 1.3), "dirt": (22, 700, 3000, 0.04, 1.3)}.get(material)
    if crisp:
        out += crunch(n, rng, int(crisp[0] * size ** 0.3), *crisp[1:]) * 1.3
    if material == "water" or wet:
        w = max(wet, 1.0 if material == "water" else 0)
        x = splash(n, rng, 0.25 * size, 0.6, 0.35, 0.2)
        out += w * x.mean(1) / max(np.abs(x).max(), 1e-9) * 1.2
    return out


@source("ground", "dragging, scraping or sliding across a surface", ("Scrape", "Scratch", "Rub", "Skidding", "Squeak"), 1.2, True, material=list(MATERIALS), size=(0.2, 10), speed=(0.1, 6), rough=(0, 1))
def scrape(n, rng, material="stone", size=1.0, speed=1.0, rough=0.6):
    m = MATERIALS[material]
    bumps = np.maximum(0, noise(n, rng, -2) - 1.6 + rough * 0.7) ** 1.4
    drive = cut(bumps + 0.18 * noise(n, rng, -1.5), "low", 1200 + 5200 * speed) * (0.75 + 0.25 * wander(n, rng, 7 * speed))
    f = m["hz"] / size ** 0.8 * np.array([1, *m.get("modes", (1, 1.63, 2.24, 3.17, 4.3, 5.9))[1:6], 9.1])
    x = resonate(drive, f, np.minimum(m["ring"], 0.35) * (f / f[0]) ** -0.4, 1 / np.sqrt(f / f[0]))
    x = x / max(np.abs(x).max(), 1e-9) + 0.35 * cut(drive, "band", 2300, 0.4) / max(np.abs(drive).max(), 1e-9)
    return x


@source("ground", "something round rolling", ("Rumble", "Skateboard", "Thump, thud"), 2.0, True, material=list(MATERIALS), size=(0.2, 12), speed=(0.1, 6))
def roll(n, rng, material="stone", size=2.0, speed=1.0):
    turn = 1.7 * speed / size ** 0.5
    p = np.cumsum(np.full(n, turn) * (1 + 0.1 * wander(n, rng, 1))) / RATE
    bump = 0.5 + 0.5 * np.sin(TAU * p) * np.sin(TAU * p * 2.3 + 1)
    x = scrape(n, rng, material, size, speed * 0.6, 0.9) * bump
    return x + cut(noise(n, rng, -5), "low", 150 / size ** 0.3) * (0.4 + 0.6 * bump) * 0.6


@source("ground", "deep rumbling: an earthquake, something huge moving below", ("Rumble", "Thunder", ), 4.0, True, size=(0.3, 10), rough=(0, 1), rate=(0.2, 20))
def rumble(n, rng, size=3.0, rough=0.5, rate=6.0):
    def side():
        x = cut(noise(n, rng, -5.5), "low", 210 / size ** 0.35, 0.9) * (0.65 + 0.35 * wander(n, rng, rate))
        return x + rough * 0.35 * cut(noise(n, rng, -3.5), "band", 330, 0.6) * np.clip(wander(n, rng, rate * 2.2), 0, 1) ** 1.5
    return soft(wide(side), 1 + rough)
