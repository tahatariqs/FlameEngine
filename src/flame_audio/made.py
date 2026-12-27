"""Sources nobody has heard in nature: magic, electricity, gravity, machines and interfaces."""
from __future__ import annotations

import math

import numpy as np

from . import air, bodies, discharge
from .nature import CHIMES, glints
from .sources import hit, soft, source, wide
from .synth import RATE, TAU, choir_of, curve, cut, even, fm, noise, place, resonate, ringing, samples, scatter, swell, times, tone, wander

MOODS = {  # stacked pitch ratios, wave, how rough, brightness, shimmer
    "holy": ((1, 1.5, 2, 2.25, 3, 4), "saw", 0.05, 0.75, 0.9), "arcane": ((1, 1.5, 1.778, 2.25, 3.17), "saw", 0.25, 0.6, 0.6),
    "dark": ((0.5, 1, 1.0595, 1.414, 2.12), "saw", 0.7, 0.3, 0.05), "electric": ((1, 1.02, 2.01, 3.03), "square", 0.8, 0.8, 0.1),
    "nature": ((1, 1.25, 1.5, 2, 2.5), "triangle", 0.1, 0.45, 0.6), "gravity": ((0.5, 0.503, 1, 1.189, 1.782), "saw", 0.45, 0.25, 0.0),
    "water": ((1, 1.5, 1.875, 2.25, 3), "triangle", 0.15, 0.45, 0.7), "fire": ((0.5, 1, 1.5, 2.02), "saw", 0.6, 0.5, 0.0), "ice": ((1, 1.5, 2.25, 3, 4.5), "triangle", 0.05, 0.9, 1.0), "tech": ((1, 2, 3, 4.02), "square", 0.3, 0.7, 0.0)}


def settle(hz: float) -> float:
    """The nearest D, G or A. Whatever Flame tunes by itself shares one key, D major, so a glow, a chime and a menu sound never quarrel."""
    return min((r * 2.0 ** k for r in (36.708, 48.999, 55.0) for k in range(-2, 8)), key=lambda f: abs(math.log(f / hz)))


def _spread(ratios) -> tuple:
    """A mood's chord over three octaves, low voices first."""
    return tuple(sorted(r * k for r in ratios for k in (1, 2, 4)))[:12]


def chord(n, rng, pitch, mood, voices=5):
    ratios, shape, rough, bright, _ = MOODS[mood]
    f, out = curve(pitch, n), np.zeros((n, 2))
    for i, r in enumerate(ratios):
        out += choir_of(f * r, n, rng, voices, 0.004 + 0.012 * rough, shape) / (1 + 0.55 * i)
    return out


# --- energy ---------------------------------------------------------------------------------------------------------------------
@source("energy", "power gathering: rises, tightens and speeds up until it is let go", ("Whoosh, swoosh, swish", "Hum", "Wind", "Synthesizer", "Sound effect", "Vibration"), 2.0, mood=list(MOODS), power=(0, 3), pitch=(20, 2000), turn=(-3, 5), rough=(0, 1), size=(0.2, 10))
def charge(n, rng, mood="arcane", power=1.0, pitch=None, turn=1.6, rough=None, size=2.0):
    """A crowd of voices that disagree is pulled into one chord, one after another, while the air is sucked toward it. The tension is
    in the disagreement; when it is gone, it has to go off."""
    ratios, _, r, bright, glow = MOODS[mood]
    r, secs, u = r if rough is None else rough, n / RATE, np.linspace(0, 1, n)
    rise = u ** 1.7
    f = (pitch or settle(110 / size ** 0.35 * 2 ** turn) / 2 ** turn) * 2 ** (turn * rise)  # it arrives in key
    x = discharge.swarm(n, rng, np.linspace(0.05, 1, 80) ** 1.3, f, 44, 1.5 + r, _spread(ratios), 0.25 + 1.1 * r, 0.8)
    x = cut(x, "low", 260 + (1200 + 11000 * bright) * rise ** 1.3, 0.8)
    beat = np.cumsum(3 + 30 * u ** 2.6) / RATE + 0.12 * wander(n, rng, 6)
    x *= (1 - (0.25 + 0.35 * r) * np.clip(np.sin(TAU * beat), 0, 1) ** 2)[:, None]
    pull = discharge.implode(n, rng, size, 1.0)
    out = 0.75 * even(x) * (0.05 + 0.95 * u ** 1.6)[:, None] + 0.55 * even(pull)
    if mood in ("electric", "tech", "arcane"):
        at = scatter(rng, secs, [[0, 1.5], [secs, 42 if mood == "electric" else 16, "in"]])
        if len(at):
            out += (0.5 if mood == "electric" else 0.22) * even(discharge.arcs(n, rng, at, (0.15 + (at / secs) ** 2) * rng.lognormal(0, 0.5, len(at)), 0.5 * size ** 0.4))
    f0 = 58 / size ** 0.2
    deep = air.living(n, rng, lambda c, t: (0.05 + (t / secs) ** 2.2) * (c / f0) / (1 + (c / f0) ** 3), 0.8, 0.8, 50, 2)
    out += 0.35 * power * even(deep)
    if glow:
        at = scatter(rng, secs, [[0, 2], [secs, 26 * glow, "in"]])  # more, and something is breaking
        out += 0.14 * glow * even(glints(n, rng, at, 0.12 + 0.4 * (at / secs) ** 2, ring=0.12, kind="crystal")) if len(at) else 0
    return soft(even(out) * (0.8 + 0.3 * power), 0.6 + 0.8 * r)


@source("energy", "energy let go at once: a bright burst that falls away; not an explosion, no smoke in it", ("Whoosh, swoosh, swish", "Explosion", "Burst, pop", "Sound effect", "Synthesizer", "Boom"), 1.6, mood=list(MOODS), size=(0.2, 10), power=(0, 3), pitch=(20, 2000))
def release(n, rng, mood="arcane", size=2.0, power=1.0, pitch=None):
    """The chord that was held lets go: for an instant everybody sings the same thing, then they fly apart, and the shock of it runs out."""
    ratios, _, r, bright, glow = MOODS[mood]
    t, s, secs = times(n), size ** 0.4, n / RATE
    f = (pitch or settle(110 / size ** 0.35)) * (1 + 0.6 * np.exp(-t / (0.035 * s)))
    pull = np.interp(np.linspace(0, secs, 160), [0, 0.05 * s, 0.4 * s, max(secs, 0.5 * s)], [1, 0.95, 0.45, 0.1])
    x = discharge.swarm(n, rng, pull, f, 46, 0.9 + 1.3 * r, _spread(ratios), 0.5 + 2.2 * r + 0.6 * power, 0.9)
    x = cut(x, "low", 500 + (3500 + 13000 * bright) * np.exp(-t / (0.2 * s)), 0.7)
    e = np.minimum(1, t / 0.0012) * (0.7 * np.exp(-t / (0.12 * s)) + 0.3 * np.exp(-t / (0.48 * s)))

    def rush(c, tt):  # a jet that tears at first and only breathes at the end
        f0 = 420 / size ** 0.2 + (1800 + 5200 * bright) * np.exp(-tt / (0.13 * s))
        return np.minimum(1, tt / 0.003) * (np.exp(-tt / (0.11 * s)) + 0.16 * np.exp(-tt / (0.6 * s))) * (c / f0) ** 0.7 / (1 + (c / f0) ** 2.2)
    out = 0.75 * even(x * e[:, None]) + 0.75 * even(air.steepen(air.living(n, rng, rush, 1.0, 0.75, 300, 3), 0.7))
    out += 0.45 * even(discharge.blast(n, rng, 0.5 * size, 0.6))
    if mood in ("electric", "tech", "arcane", "holy"):
        k = (30 if mood == "electric" else 12) * s
        at = np.sort(rng.exponential(0.16 * s, int(k)))
        out += (0.7 if mood == "electric" else 0.3) * even(discharge.arcs(n, rng, at, np.exp(-at / (0.3 * s)) * rng.lognormal(0, 0.5, len(at)), 0.7 * s))
    if glow:
        at = rng.exponential(0.22 * s, int(22 * glow * s))
        out += 0.16 * glow * even(glints(n, rng, at, 0.5 * np.exp(-at / (0.4 * s)) * rng.uniform(0.3, 1, len(at)), ring=0.3))
    return soft(even(out), 0.6 + 0.6 * r + 0.3 * power)


@source("energy", "a steady presence: an aura, a portal, a glowing weapon, a held spell", ("Hum", "Synthesizer", "Vibration", "Sound effect", "Mains hum", "Ambient music", "Chant"), 4.0, True, mood=list(MOODS), pitch=(20, 2000), rough=(0, 1), size=(0.2, 10), rate=(0.05, 30))
def aura(n, rng, mood="arcane", pitch=None, rough=None, size=2.0, rate=0.6):
    """A crowd of voices that nearly agree: one after another they drift off the chord and are drawn back, so it is never the same for two breaths."""
    ratios, _, r, bright, glow = MOODS[mood]
    r, t = r if rough is None else rough, times(n)
    low = bright < 0.65  # a deep drone with soft noise over it is a road with cars on it: these stand higher, without the noise, with glass far above
    f = (pitch or settle((196 if low else 130) / size ** 0.45)) * 2 ** (0.02 * wander(n, rng, 0.5))
    pull = np.clip(0.86 - 0.3 * r + 0.16 * wander(240, rng, 0.7 * n / 240), 0, 1)
    x = discharge.swarm(n, rng, pull, f, 36, 0.5 + 0.8 * r, _spread(ratios), 0.15 + 0.9 * r, 0.9)
    x = cut(x / max(x.std(), 1e-9) * 0.2, "low", (400 + 2600 * bright) * 2 ** (0.9 * np.sin(TAU * rate * t) * 0.5 + 0.4 * wander(n, rng, 0.8)), 1.3)
    x *= (0.75 + 0.25 * np.sin(TAU * rate * 1.31 * t + 1))[:, None]
    x += wide(lambda: cut(noise(n, rng, -2), "band", (900 + 2400 * bright) * 2 ** (0.8 * wander(n, rng, 1.1)), 2.2)) * (0.02 if low else 0.22)
    if low:
        level = 0.35 * x.std()
        for i, up in enumerate((5.33, 7.1, 11.3, 14.2)):
            y = np.sin(TAU * (np.cumsum(f * up * 2 ** (0.05 * wander(n, rng, 0.4))) / RATE + rng.random())) * np.clip(0.3 + wander(n, rng, 0.9), 0, 2)
            side = 0.35 * np.sin(TAU * (0.2 * t + i / 4))
            x += level * y[:, None] * np.stack([0.5 - side, 0.5 + side], 1)
    if r > 0.3:
        x *= (1 - 0.5 * r * np.abs(wander(n, rng, 27)))[:, None]
    if glow:
        at = scatter(rng, n / RATE, 5 * glow)
        x += glints(n, rng, at, rng.uniform(0.05, 0.3, len(at)), ring=1.1) * glow * 0.7
    return x


@source("energy", "a beam or a stream of force being fired", ("Hum", "Buzz", "Synthesizer", "Sound effect", "Steam", "Jet engine", "Static"), 2.0, True, mood=list(MOODS), size=(0.2, 10), pitch=(20, 2000), rough=(0, 1))
def beam(n, rng, mood="electric", size=2.0, pitch=None, rough=0.6):
    """A stream so strong that it tears the air it runs through: a jet with cliffs in its waves, over a chord that cannot hold still."""
    ratios, _, r, bright, _ = MOODS[mood]
    f = (pitch or 105 / size ** 0.3) * 2 ** (0.05 * rough * air.gusts(n, rng, 3, 40))
    x = discharge.swarm(n, rng, np.clip(0.95 - 0.15 * rough + (0.05 + 0.2 * rough) * wander(200, rng, 9.0 * n / 200), 0, 1), f, 40, 0.8, _spread(ratios), 1.4 + 1.8 * rough, 1.0)
    f0 = 900 * (0.7 + 1.4 * bright) / size ** 0.25
    jet = air.living(n, rng, lambda c, t: (c / f0) ** 0.6 / (1 + (c / f0) ** 1.9) + 0.5 * (c / 90) / (1 + (c / 90) ** 3), 0.7 + 0.7 * rough, 0.72, 400, 3)
    out = 0.8 * even(cut(x, "low", 8500)) + 0.95 * even(air.steepen(even(jet), 1.0))
    if mood in ("electric", "tech"):
        out += 0.45 * even(discharge.buzz(n, rng, 57 / size ** 0.2, rough))[:, None]
    return soft(even(out), 0.8 + rough)


@source("energy", "a shot of energy: bolt, blaster, plasma", ("Sound effect", "Whoosh, swoosh, swish", "Beep, bleep", "Synthesizer", "Zing", "Gunshot, gunfire"), 0.5, mood=list(MOODS), pitch=(100, 8000), turn=(-5, 3), size=(0.2, 6))
def bolt(n, rng, mood="tech", pitch=None, turn=-3.2, size=1.0):
    """The gap breaks down, the air claps, and the whole launcher answers like a cable under tension: high first, low after. What it
    throws tears away from you."""
    t, s = times(n), size ** 0.5
    _, _, r, bright, _ = MOODS[mood]
    top = pitch or 2400 / size ** 0.6
    low = float(np.clip(top * 2.0 ** -abs(turn), 70, 4000))
    cry = discharge.tension(n, rng, low, 0.075 * s * (abs(turn) / 3.2) ** 0.5, 5, min(18000, 2600 + 4.2 * top * (0.4 + bright)))
    if turn > 0:
        k = min(n, samples(0.3 * s))
        cry = np.concatenate([cry[:k][::-1], np.zeros((n - k, 2))])
    snap = discharge.blast(n, rng, 0.12 * size, 0.95)
    arc_ = discharge.arcs(n, rng, np.sort(rng.exponential(0.03 * s, 10)), rng.uniform(0.2, 1, 10), 0.4 * s)

    def jet(c, tt):
        f0 = 300 + (1500 + 5200 * bright) / size ** 0.2 * np.exp(-tt / (0.06 * s))
        return np.minimum(1, tt / 0.002) * np.exp(-tt / (0.07 * s)) * (c / f0) ** 0.8 / (1 + (c / f0) ** 2.4)
    tear = air.steepen(air.living(n, rng, jet, 1.0, 0.7, 300, 2), 0.7)
    core = discharge.swarm(n, rng, 0.5, low * 0.5 * (1 + 3 * np.exp(-t / (0.03 * s))), 24, 1.0 + r, (1, 1.5, 2, 3, 4, 6), 0.6 + r, 0.9) * (np.minimum(1, t / 0.001) * np.exp(-t / (0.09 * s)))[:, None]

    def top_(x, g):
        return g * x / max(np.abs(x).max(), 1e-9)
    return soft(top_(cry, 0.9) + top_(snap, 0.6 * min(1.4, s)) + top_(arc_, 0.35 + 0.3 * r) + top_(tear, 0.7) + top_(core, 0.4), 0.9 + 0.8 * r)


@source("energy", "all of a power leaving at once: one voice made of dozens, tearing downward, snarling and spitting as it goes. The heart of an energy blast", ("Sound effect", "Synthesizer", "Whoosh, swoosh, swish", "Roar", "Zing", "Buzz"), 1.2, mood=list(MOODS), size=(0.2, 10), pitch=(80, 4000), turn=(-5, 3), rough=(0, 1))
def surge(n, rng, mood="tech", size=3.0, pitch=None, turn=-2.8, rough=0.6):
    """What says energy, and not wind, is a voice you can follow: it starts high, falls fast and then slower. Three voices, not forty: a
    crowd is fog. Under it a beam with teeth, chopped by its own current, slower and slower. The sparks fly on the same beats, so the ear
    hears one thing and not a tone with noise beside it."""
    t, s = times(n), size ** 0.4
    ratios, _, r, bright, _ = MOODS[mood]
    secs = t[-1]
    top = pitch or 1150 / size ** 0.35
    low = top * 2.0 ** turn

    def sing(hz):
        return np.sin(TAU * np.cumsum(hz * np.ones(n)) / RATE + rng.uniform(0, TAU))
    shiver = 1 + 0.045 * rough * np.sin(TAU * 17 * t + rng.uniform(0, 6)) * np.minimum(1, t / 0.1) + 0.02 * rough * wander(n, rng, 14)
    f = (low + (top - low) * np.exp(-t / (0.14 * s)) + 2.0 * top * np.exp(-t / (0.022 * s))) * shiver
    second, third = [q / ratios[0] for q in ratios if q > 1.2 * ratios[0]][:2]
    voice = np.zeros((n, 2))
    for off, side, much in ((1, 0, 1), (1.008, -0.9, 0.7), (0.992, 0.9, 0.7), (0.5, 0, 0.8)):
        bend = sing(f * off * second) * (0.5 + 0.5 * bright + (0.9 + 0.9 * rough) * np.exp(-t / (0.13 * s))) + sing(f * off * (third + 0.01)) * 0.6 * np.exp(-t / (0.08 * s))
        turn_ = np.sin(TAU * np.cumsum(f * off) / RATE + bend)
        voice += much * turn_[:, None] * np.array([math.cos((side + 1) * math.pi / 4), math.sin((side + 1) * math.pi / 4)])
    voice *= (np.minimum(1, t / 0.001) * np.exp(-np.maximum(t - 0.05 * s, 0) / (0.2 * secs)))[:, None]
    voice = soft(even(voice), 1.6)
    # the current that chops everything: quick at first, then slower, never quite even
    beat = np.cumsum((19 + 24 * np.exp(-t / (0.3 * s))) * np.exp(0.1 * wander(n, rng, 12))) / RATE
    chop = 1 - (0.45 + 0.45 * rough) * (0.5 + 0.5 * np.sin(TAU * beat)) ** 1.5
    # the beam: a few saws close together, whose mouth closes. It stays when the cry has gone by, and it is what has size
    root = 118 / s ** 0.42 * (1 + 0.8 * np.exp(-t / 0.06) - 0.28 * np.clip(t / (1.3 * secs), 0, 1)) * (1 + 0.008 * wander(n, rng, 9))
    growl = np.zeros((n, 2))
    for step, much in ((0.5, 0.7), (1, 1), (1.5, 0.55), (2, 0.7), (3, 0.35)):
        for side in (-0.9, -0.3, 0.35, 0.8):
            hz = root * step * (1 + 0.0065 * side)
            u = (np.cumsum(hz) / RATE + rng.random()) % 1
            d = hz / RATE  # the corner of the saw, rounded so that it does not fold back
            saw = 2 * u - 1 - np.where(u < d, 2 * (u / d) - (u / d) ** 2 - 1, 0) - np.where(u > 1 - d, ((u - 1) / d) ** 2 + 2 * ((u - 1) / d) + 1, 0)
            growl += much * saw[:, None] * np.array([math.cos((side + 1) * math.pi / 4), math.sin((side + 1) * math.pi / 4)])
    mouth_ = np.clip(330 + (2600 + 4200 * bright) * np.exp(-t / (0.1 * s)) + 2300 * np.exp(-t / (0.42 * secs)), 200, 12000)
    hold = np.minimum(1, t / 0.003) * np.exp(-np.maximum(t - 0.14 * s, 0) / (0.17 * secs))
    growl = even(cut(growl, "low", mouth_, 2.2)) + 0.6 * even(cut(growl, "band", 0.42 * mouth_, 2.5))
    growl = soft(even(growl * hold[:, None]), 1.8) * chop[:, None]
    # plasma: noise torn by the same current through a narrow place that sinks, so that it has a pitch as well
    sink = 600 + 5000 * np.exp(-t / (0.16 * s))
    tear = wide(lambda: cut(noise(n, rng, -1.5), "band", sink, 3.0) + 0.7 * cut(noise(n, rng, -1.5), "band", np.minimum(2.1 * sink, 14000), 4.0))
    back = np.arange(n) - (0.0006 + 0.0034 * (1 - np.exp(-t / 0.5))) * RATE
    tear += 0.8 * np.stack([np.interp(back, np.arange(n), tear[:, c], left=0) for c in (0, 1)], 1)
    tear *= (np.minimum(1, t / 0.0015) * np.exp(-np.maximum(t - 0.05 * s, 0) / (0.2 * secs)) * (0.25 + 0.75 * chop))[:, None]
    on = np.flatnonzero(np.diff(np.floor(beat), prepend=-1) > 0) / RATE
    keep = on[rng.random(len(on)) < 0.25 + 0.5 * bright]
    spit = discharge.arcs(n, rng, keep, rng.lognormal(-0.4, 0.6, len(keep)) * np.exp(-keep / (0.25 * secs)), 0.35 * s) if len(keep) else np.zeros((n, 2))
    # and now and then a piece of it jumps out and dives: few, each one heard
    dives = np.zeros((n, 2))
    for u in np.sort(rng.beta(1.0, 1.8, int(8 + 18 * bright * rough))) * 0.75 * secs + 0.05:
        k = samples(rng.uniform(0.02, 0.08))
        v = np.arange(k) / k
        hz = rng.uniform(3000, 8000) * rng.uniform(0.12, 0.35) ** v
        z = np.sin(TAU * np.cumsum(hz) / RATE) + 0.3 * rng.standard_normal(k)
        z *= np.sin(np.pi * v ** 0.35) ** 1.2 * (0.15 + 0.85 * (np.sin(TAU * rng.uniform(90, 240) * np.arange(k) / RATE) > 0.1))
        place(dives, cut(z, "low", 11000), u, rng.uniform(0.25, 1) * np.exp(-u / (0.55 * secs)), rng.uniform(-0.9, 0.9))
    out = 0.85 * even(voice) + 1.0 * even(growl) + (0.35 + 0.3 * rough) * even(tear) + (0.2 + 0.3 * r) * even(spit) + (0.3 + 0.5 * rough) * bright * even(dives)
    away = np.exp(-np.maximum(t - 0.25 * secs, 0) / (0.28 * secs))  # it leaves: what stays equally loud is a machine
    return soft(even(out), 1.0 + 0.8 * rough) * (away * np.minimum(1, (secs - t) / (0.25 * secs)))[:, None]


@source("energy", "tiny bells and glass dust: magic arriving, healing, a reward", ("Wind chime", "Chime", "Glockenspiel", "Jingle bell", "Bell", "Mallet percussion", "Music"), 2.0, rate=(0, 200), notes=(100, 12000), ring=(0.05, 4), turn=(-1, 1), bright=(0, 1))
def sparkle(n, rng, rate=None, notes=None, ring=0.7, turn=0.0, bright=0.6):
    secs, notes = n / RATE, sorted([notes] if isinstance(notes, (int, float)) else notes or CHIMES)
    rate = rate if rate is not None else [[0, 34], [secs * 0.5, 14], [secs, 3]]
    at = scatter(rng, secs, rate)
    u = np.asarray(at) / secs
    lean = np.clip(u if turn >= 0 else 1 - u, 0, 1) * abs(turn) * 0.9 + rng.random(len(at)) * (1 - 0.75 * abs(turn))
    which = np.clip((lean * len(notes)).astype(int), 0, len(notes) - 1)
    loud, bank, out = rng.uniform(0.1, 1, len(at)) ** 1.6, {}, np.zeros((n, 2))
    for a, w, g in zip(at, which, loud):
        k = (int(w), int(rng.integers(3)))
        if k not in bank:  # a hanging bar: no octaves in it, and never quite round, so every note is two that beat
            f, d = notes[k[0]] * rng.uniform(0.994, 1.006), ring * rng.uniform(0.6, 1.5) * min(1.3, (2500 / notes[k[0]]) ** 0.3)
            r = np.array([q for q in (1, 2.76, 5.4, 8.93, 13.3) if f * q < 19000])
            m = len(r)
            spot = np.abs(np.sin(np.pi * np.arange(1, m + 1) * rng.uniform(0.2, 0.5))) + 0.15
            amp = spot / r ** (0.9 - 0.7 * bright)
            fall = 1 / (d * 0.15 / r ** 0.6)
            hz = np.concatenate([f * r, f * r * (1 + rng.uniform(0.0006, 0.0035, m))])
            amps = np.concatenate([amp, amp * rng.uniform(0.4, 0.9, m)])[:, None] * rng.uniform(0.6, 1, (2 * m, 2)) * np.exp(1j * rng.uniform(0, TAU, (2 * m, 1)))
            x = bodies._sing(amps, np.concatenate([-fall, -fall * 1.3]) + 1j * TAU * hz, samples(min(d * 1.2, 3)))
            c = samples(0.004)
            x[:c] += 0.5 * np.abs(x).max() * cut(noise(c, rng), "high", 5000)[:, None] * np.exp(-times(c) / 0.0006)[:, None]
            bank[k] = x / max(np.abs(x).max(), 1e-9)
        place(out, bank[k] * rng.uniform(0.7, 1), a, g, rng.uniform(-0.9, 0.9))
    dust = np.sort(np.concatenate([a + rng.exponential(0.05, 5) for a in at])) if len(at) else at  # and glass dust round every one
    dust = dust[dust < secs]
    out += 0.25 * glints(n, rng, dust, rng.uniform(0.1, 1, len(dust)) ** 2, [f * 2 for f in notes if f < 8000] or notes, 0.16 * ring ** 0.5, "crystal")
    return out + 0.05 * wide(lambda: cut(noise(n, rng), "high", 8000) * np.abs(wander(n, rng, 12))) * bright * swell(n, 0.2, 1)[:, None]


# --- gravity and portals -------------------------------------------------------------------------------------------------------------
@source("energy", "space bending: pitches sliding down for ever, pressure closing in", ("Rumble", "Hum", "Sound effect", "Synthesizer", "Vibration", "Jet engine"), 4.0, True, size=(0.3, 10), turn=(-4, 4), rough=(0, 1), pitch=(15, 400))
def warp(n, rng, size=4.0, turn=-0.35, rough=0.5, pitch=None):
    t, base, out = times(n), pitch or 36 / size ** 0.25, np.zeros((n, 2))
    span = 6
    for i in range(span * 2):  # an endless staircase: each voice fades in at one end and out at the other, so it never arrives
        o = (i / 2 + turn * t) % span
        f = base * 2 ** o * (1 + 0.004 * wander(n, rng, 3))
        g = np.exp(-((o - 1.7) / 1.25) ** 2)
        jump = np.abs(np.diff(o, prepend=o[0])) > 1
        g *= 1 - np.clip(np.convolve(jump, np.ones(480), "same"), 0, 1)
        p = 0.6 * np.sin(TAU * (0.11 * t + i / 7))
        x = np.sin(TAU * np.cumsum(f) / RATE + 1.2 * rough * np.sin(TAU * np.cumsum(f * 0.5) / RATE)) * g
        out += x[:, None] * np.stack([1 - p * 0.6, 1 + p * 0.6], 1)
    air = wide(lambda: cut(noise(n, rng, -3), "band", 220 * 2 ** (1.3 * wander(n, rng, 0.5)), 3.5) * (0.6 + 0.4 * wander(n, rng, 5)))
    return soft(out * 0.55 + air * (0.35 + 0.5 * rough), 1 + rough)


@source("energy", "gravity breathing: heavy pulses that swell backwards and snap shut, again and again, faster and faster if `rate` climbs", ("Throbbing", "Synthesizer", "Hum", "Sound effect", "Vibration", "Whoosh, swoosh, swish"), 3.0, mood=list(MOODS), size=(0.2, 10), rate=(0.2, 40), pitch=(20, 1000), bright=(0, 1), rough=(0, 1))
def throb(n, rng, mood="gravity", size=4.0, rate=2.0, pitch=None, bright=0.5, rough=0.5):
    """Something enormous draws breath: a crowd of low voices pulled together until they snap, a rush of air into the same point, and the
    room giving way under it."""
    ratios = MOODS[mood][0]
    r = curve(rate, n)
    turn = np.cumsum(r) / RATE
    u = turn % 1.0  # where we are inside one pulse
    fold = np.exp(-4.2 * (1 - u)) * np.minimum(1, (1 - u) / np.maximum(r, 1e-6) / 0.008)  # grows like a held breath, then gone at once
    f = (pitch or settle(92 / size ** 0.3)) * (1 + 0.5 * fold)
    grid = np.linspace(0, n - 1, max(8, n // 512)).astype(int)
    x = even(discharge.swarm(n, rng, 0.15 + 0.8 * np.sqrt(fold[grid]), f, 40, 1.6 + rough, _spread(ratios), 0.5 + 1.6 * rough, 0.9))
    x = cut(x, "low", 140 + (700 + 6200 * curve(bright, n)) * fold ** 1.4, 0.9)
    rush = even(air.living(n, rng, lambda c, tt: (c / 700) ** 0.5 / (1 + (c / 1400) ** 1.6), 0.8, 0.8, 200, 3)) * fold[:, None] ** 1.3
    f0 = 44 / size ** 0.15
    deep = even(air.living(n, rng, lambda c, tt: (c / f0) ** 1.5 / (1 + (c / f0) ** 4), 0.5, 0.5, 40, 2)) * (np.exp(-u * 4) * np.minimum(1, u / 0.03))[:, None]
    return soft(x * (0.1 + fold)[:, None] + (0.25 + 0.5 * curve(bright, n))[:, None] * rush + 0.75 * deep, 0.9 + rough)


@source("energy", "streaks of light or matter circling you: each one bends in pitch and slides from ear to ear as it goes by", ("Whoosh, swoosh, swish", "Synthesizer", "Sound effect", "Vehicle", "Zing", "Hum"), 3.0, size=(0.2, 10), rate=(0.05, 12), count=(1, 24), bright=(0, 1), pitch=(60, 6000), mood=list(MOODS))
def orbiters(n, rng, size=4.0, rate=0.8, count=7, bright=0.6, pitch=None, mood="gravity"):
    ratios, out, turn = MOODS[mood][0], np.zeros((n, 2)), np.cumsum(curve(rate, n)) / RATE
    for i in range(int(count)):
        a = TAU * (turn * rng.uniform(0.7, 1.4) + rng.random())
        near = 1 / (0.12 + rng.uniform(0.7, 1.1) * (1 - np.cos(a))) ** 1.25
        bend = 2 ** (0.42 * np.sin(a) * near ** 0.2)  # rising towards you, falling away
        f = np.clip((pitch or 760 / size ** 0.2) * ratios[i % len(ratios)] * 2 ** int(rng.integers(0, 3)) * bend, 30, 9000)
        f = f * (1 + 0.004 * wander(n, rng, 14))
        p, q = TAU * np.cumsum(f) / RATE, TAU * np.cumsum(f * rng.uniform(1.002, 1.006)) / RATE
        flick = np.exp(np.clip(0.8 * wander(n, rng, 23), -2.5, 1.2))  # it flickers as it burns: a steady tone is a machine
        tone = (np.sin(p) + 0.8 * np.sin(q) + 0.5 * np.sin(2.76 * p) + 0.45 * np.sin(2.78 * q) + 0.3 * bright * np.sin(5.4 * p)) * flick * 0.6  # thin and glassy: a hum here would be a car going by
        air = cut(noise(n, rng, -1), "band", np.clip(f * 3.2, 80, 15000), 5)
        air = air / max(np.sqrt((air ** 2).mean()), 1e-9) * 0.5
        x = (0.32 * tone + air * (0.6 + bright)) * near / 6 * rng.uniform(0.5, 1)
        p = np.sin(a)
        out += x[:, None] * np.stack([np.sqrt(0.5 - 0.48 * p), np.sqrt(0.5 + 0.48 * p)], 1)
    return soft(out / max(np.abs(out).max(), 1e-9) * 1.5, 0.6)


@source("energy", "everything is pulled in: a backwards breath that ends in a cut", ("Whoosh, swoosh, swish", "Wind", "Reverberation", "Gasp", "Sound effect"), 1.2, size=(0.2, 10), power=(0, 3), bright=(0, 1))
def suck(n, rng, size=3.0, power=1.0, bright=0.6):
    x = discharge.implode(n, rng, size / (0.4 + 1.2 * bright) ** 2, 0.997)
    u = np.linspace(0, 1, n)
    f0 = 46 / size ** 0.2
    low = air.living(n, rng, lambda c, t: np.exp((t * RATE / n - 1) * 5) * (c / f0) / (1 + (c / f0) ** 3), 0.7, 0.8, 60, 3)
    return soft(even(even(x) + 0.5 * power * even(low)) * np.minimum(1, (1 - u) * n / samples(0.004))[:, None], 0.8)


@source("energy", "here one instant, gone the next: a blink, a teleport, a portal snapping", ("Whoosh, swoosh, swish", "Sound effect", "Synthesizer", "Zing", "Burst, pop"), 0.9, mood=list(MOODS), size=(0.2, 8), turn=(-4, 4))
def blink(n, rng, mood="arcane", size=1.0, turn=2.2):
    m, out = int(n * 0.42), np.zeros((n, 2))
    place(out, suck(m, rng, size, 0.4, 0.8), 0, 0.8)
    k = n - m
    t = times(k)
    f = 260 / size ** 0.4 * 2 ** (turn * np.exp(-t / 0.05))
    f = f * np.ones(k)
    x = 0.6 * even(cut(discharge.swarm(k, rng, 0.8, f, 40, 1.2, _spread(MOODS[mood][0]), 0.8, 0.9), "low", 900 + 8000 * np.exp(-t / 0.08), 0.8) * np.exp(-t / 0.09)[:, None])
    cry = discharge.tension(min(k, samples(0.4)), rng, 420 / size ** 0.3, 0.07 * size ** 0.3, 3, 12000)
    x[:len(cry)] += (0.45 if turn > 0 else 0.3) * even(cry)
    x += 0.7 * even(discharge.blast(k, rng, 0.15 * size, 0.9))  # the hole the body left fills with a clap
    x += glints(k, rng, rng.exponential(0.08, 14), rng.uniform(0.1, 0.5, 14), ring=0.4) * MOODS[mood][4]
    place(out, x, m / RATE, 0.9)
    return out


# --- electricity ------------------------------------------------------------------------------------------------------------------------
@source("electric", "arcs and sparks crawling over something", ("Crackle", "Static", "Buzz", "Sound effect"), 2.0, True, power=(0, 3), rate=(0, 80), size=(0.2, 6), rough=(0, 1))
def arc(n, rng, power=1.0, rate=11, size=1.0, rough=0.7):
    """Every spark takes its own crooked way through the air, several times over. Between them the current finds a path and holds it for a
    moment, buzzing and fizzing, until it breaks off."""
    secs, often = n / RATE, curve(rate, n)
    fits = np.exp(np.clip(1.5 * wander(300, rng, 3.6 * n / 300), -3, 1.1))  # it comes in fits
    grid = np.linspace(0, n - 1, 300).astype(int)
    at = scatter(rng, secs, [[float(a / RATE), float(often[a] * 4 * b)] for a, b in zip(grid, fits)])
    out = np.zeros((n, 2))
    if len(at):
        x = discharge.arcs(n, rng, at, np.minimum(0.25 * (1 - rng.random(len(at))) ** (-1 / 1.6), 3), 0.28 * size ** 0.6 * (0.6 + 0.4 * power))
        x = np.stack([cut(x[:, c], "high", 300) for c in (0, 1)], 1)
        out += 0.7 * x / max(np.quantile(np.abs(x), 1 - min(0.0004, 0.02 * len(at) / n * 10)), 1e-9)
    live = (np.interp(np.arange(n), grid, fits) ** 1.2)[:, None]
    out += 0.034 * (0.25 + rough) * power ** 0.5 * live * discharge.relight(n, rng, 170 / size ** 0.2, deep=1500)
    fizz = air.living(n, rng, lambda c, t: (c / 7000) ** 1.5 / (1 + (c / 8000) ** 3), 0.5, 0.4, 200, 3)
    out += 0.012 * (0.25 + rough) * live * fizz / max(fizz.std(), 1e-9)
    return soft(out, 0.6 + 0.4 * power)


@source("electric", "the hum of electricity: a tube light, a transformer, a neon sign, a machine left on", ("Mains hum", "Hum", "Buzz", "Static"), 4.0, True, pitch=(40, 400), rough=(0, 1), bright=(0, 1))
def mains(n, rng, pitch=100, rough=0.5, bright=0.5):
    """The current pushes twice a cycle; what you hear is thin metal rattling along with it, so the harmonics carry it and not the note."""
    ph = np.cumsum(curve(pitch, n) * (1 + 0.0002 * wander(n, rng, 0.5))) / RATE % 1
    push = np.exp(-ph / 0.254)
    lo, hi = 10 + 1230 * bright, 3000 * 3.9 ** bright
    x = np.stack([cut(cut(0.37 * (push - push.mean()) + 0.05 * 5.3 ** rough * noise(n, rng) * push, "high", lo), "low", hi) for _ in (0, 1)], 1)
    return 0.1 * x / max(x.std(), 1e-9) * (1 + 0.12 * wander(n, rng, 0.7))[:, None]


@source("electric", "one lightning strike close by: a rip, a crack and a sizzle", ("Thunder", "Crackle", "Explosion", "Whip", "Crack", "Gunshot, gunfire"), 1.4, size=(0.2, 8), power=(0, 3), bright=(0, 1))
def zap(n, rng, size=2.0, power=1.0, bright=0.7):
    """A bolt that lands beside you: a crooked spark many metres long, struck three to six times down the same channel, and what it leaves crawling."""
    s, out = size ** 0.4, np.zeros((n, 2))
    way = discharge.crooked(rng, (rng.uniform(-3, 3), 4 / (0.6 + 0.4 * power), 0), (rng.uniform(-12, 12), 9, 26 * s), 9, 0.23, 1.8)
    bolt, _ = discharge.spark(min(n, samples(0.4 * s + 0.1)), way, 0.00012 + 0.0002 * (1 - bright), air=False)
    bolt = air.steepen(even(bolt), 0.8) * np.exp(-times(len(bolt)) / (0.05 * s))[:, None]
    at = 0.0
    for i in range(3 + int(3 * power)):
        place(out, bolt, at, 1.0 if i == 0 else rng.uniform(0.2, 0.55) * 0.8 ** i)
        at += rng.exponential(0.035) * s + 0.008
    late = np.sort(rng.exponential(0.2 * s, int(26 + 24 * power)))
    crawl = discharge.arcs(n, rng, late, (0.15 + rng.random(len(late)) ** 3) * np.exp(-late / (0.25 * s)), 0.5 * s)
    hot = discharge.relight(n, rng, 150 / s ** 0.5) * np.exp(-times(n) / (0.16 * s))[:, None] * np.minimum(1, times(n) / 0.01)[:, None]  # it goes on buzzing in the air for a moment

    def sheet(c, t):
        return np.exp(-t / (0.14 * s * (c / 300) ** -0.45)) * (c / 150) ** 0.7 / (1 + (c / (900 + 2600 * bright)) ** 2.2)
    air_ = air.steepen(even(air.living(n, rng, sheet, 0.6, 0.8, 200, 12)), 0.7)

    def top(x, g):
        return g * x / max(np.abs(x).max(), 1e-9)
    low = bodies.ground(n, [(0.0, 500 * size, 1.0), (0.04, 900 * size, 0.6)])
    out = top(out, 0.9) + top(discharge.blast(n, rng, size, 0.9), 0.35) + top(air_, 0.45) + top(crawl, 0.4) + 0.05 * hot + top(low, 0.25)[:, None]
    return np.stack([cut(soft(out[:, c], 0.9), "high", 28) for c in (0, 1)], 1)


# --- machines -----------------------------------------------------------------------------------------------------------------------------------
@source("machines", "a combustion engine at a speed, or following a curve of speeds", ("Engine", "Medium engine (mid frequency)", "Heavy engine (low frequency)", "Car", "Idling", "Accelerating, revving, vroom", "Race car, auto racing", "Motorcycle", "Vehicle", "Light engine (high frequency)", "Engine starting"), 3.0, True, rpm=(300, 16000), load=(0, 1), count=(1, 16), size=(0.2, 6), rough=(0, 1))
def engine(n, rng, rpm=2400, load=0.5, count=4, size=1.0, rough=0.4):
    count = int(count)
    r, L = curve(rpm, n) * (1 + 0.006 * wander(n, rng, 7)), curve(load, n)
    cycle = np.cumsum(r) / RATE / 120  # one firing of every cylinder takes two turns
    uneven = rng.uniform(1 - 0.35 * rough, 1, count)
    skew = np.cumsum(np.ones(count)) / count + rng.uniform(-0.03, 0.03, count) * rough
    x = np.zeros(n)
    width = 0.055 + 0.03 * (4 / count)
    for c in range(count):  # each cylinder pushes a puff of pressure into the pipe
        p = (cycle - skew[c]) % 1
        x += uneven[c] * np.where(p < width, np.sin(math.pi * p / width) ** 2 * np.exp(-p / width * 1.6), 0)
    fires = np.diff(np.floor(cycle * count), prepend=0) > 0
    jitter = np.interp(np.arange(n), np.flatnonzero(fires) if fires.any() else [0], rng.uniform(1 - 0.25 * rough, 1, max(1, int(fires.sum()))))
    x = np.diff(x * jitter, prepend=0) * RATE / 900
    blast = noise(n, rng, -1.5) * cut(np.abs(x), "low", 700) * (0.25 + 0.9 * L)
    pipe = np.array([85, 172, 263, 410, 640, 1150, 2100]) / size ** 0.5
    y = resonate(x + blast, pipe, [0.05, 0.045, 0.04, 0.03, 0.022, 0.014, 0.009], [1, 0.9, 0.8, 0.7, 0.55, 0.45, 0.35])
    y = y / max(np.abs(y).max(), 1e-9) + 0.35 * x / max(np.abs(x).max(), 1e-9)
    y = cut(np.tanh(y * (1.2 + 2.6 * L)), "low", 500 + 900 * L + r * (0.35 + 0.75 * L), 0.7)
    turn = r / 60
    whine = sum(g * np.sin(TAU * np.cumsum(turn * k) / RATE + p) for k, g, p in ((7.3, 0.3, 0), (11.9, 0.22, 1), (23.0, 0.12, 2)))
    top = cut(noise(n, rng), "band", np.clip(turn * 34, 300, 9000), 1.4) * (0.3 + 0.7 * (np.sin(TAU * cycle * count) > 0.6))
    intake = cut(noise(n, rng, -2), "band", np.clip(280 + r * 0.16, 200, 4000), 1.2) * L
    return y + 0.05 * whine + 0.05 * top + 0.22 * intake


@source("machines", "an electric motor or servo: robot arm, lift, drone", ("Electric toothbrush", "Mechanical fan", "Hum", "Drill", "Power tool", "Mechanisms", "Vehicle", "Whir", "Sewing machine", "Buzz"), 1.5, True, pitch=(40, 3000), size=(0.2, 6), rough=(0, 1), load=(0, 1))
def motor(n, rng, pitch=240, size=1.0, rough=0.35, load=0.4):
    f = curve(pitch, n) / size ** 0.4 * (1 + 0.0025 * wander(n, rng, 18))
    p = np.cumsum(f) / RATE

    def level(x):
        return x / max(x.std(), 1e-9)
    coil = level(sum(g * np.sin(TAU * p * k + a) for k, g, a in ((1, 1, 0), (2, 0.55, 1), (3, 0.38, 2), (4, 0.3, 0.4), (6, 0.22, 0.3), (12, 0.12, 1.1))))
    # the gears are what makes it a machine: noise at the teeth, chopped by the shaft. The coil alone is a siren.
    teeth = level(cut(noise(n, rng), "band", np.clip(f * 14.6, 400, 12000), 2.1) * (0.24 + 0.76 * (0.5 + 0.5 * np.sin(TAU * p * 0.25))))
    return soft((0.05 + 0.04 * (1 - rough) + 0.03 * load) * np.clip((230 / f) ** 1.2, 0.1, 1) * coil + (0.10 + 0.05 * rough + 0.03 * load) * teeth, 0.6 + 1.2 * load)


@source("machines", "gears and clockwork: ticks with weight behind them", ("Tick-tock", "Tick", "Clock", "Mechanisms", "Ratchet, pawl", "Gears"), 3.0, True, rate=(0.1, 60), size=(0.2, 8), material=["metal", "steel", "bell", "wood", "stone", "armor"], ring=(0.05, 4))
def clockwork(n, rng, rate=2.0, size=1.0, material="metal", ring=0.35):
    r, out = curve(rate, n), np.zeros((n, 2))
    beats = np.flatnonzero(np.diff(np.floor(np.cumsum(r) / RATE), prepend=-1) > 0)
    low, sing, last = {"wood": (0.32, 0.0, 1.6), "stone": (0.4, 0.0, 1.3), "armor": (0.6, 0.5, 1.0), "bell": (0.7, 1.6, 1.0), "steel": (1.1, 1.2, 1.0)}.get(material, (1.0, 1.0, 1.0))
    z, gap = size ** 0.45, 0.019 * size ** 0.4

    def tick(f, body):  # a tooth caught by a pawl: a very short bright knock, and a breath of the plate it sits on
        k = samples(min(0.12 + 0.5 * ring * z, 1.2))
        t = times(k)
        x = cut(noise(k, rng), "band", min(f, 14000), 5) * np.exp(-t / (0.005 * z * last))
        y = sum(g * np.sin(TAU * p * t + rng.uniform(0, 6)) * np.exp(-t / (0.13 * ring * z / d)) for p, g, d in ((f * 1.32, 1, 1), (f * 3.06, 0.6, 1.8), (body * low / z, 0.36, 2.6)) if p < 21000)
        return x / max(np.abs(x).max(), 1e-9) + 0.25 * sing * y / max(np.abs(y).max(), 1e-9)
    a, b = 3680 * low / z, 6000 * low / z
    kinds = [[tick(f * rng.uniform(0.99, 1.01), c) for _ in range(3)] for f, c in ((a, 19900), (b, 15500), (a * 1.42, 19800), (b * 1.42, 2030))]
    for i, j in enumerate(beats):
        g, side = rng.uniform(0.85, 1), 0.15 * (-1) ** i
        place(out, kinds[i % 2][rng.integers(3)], j / RATE, 0.4 * g, side)
        place(out, kinds[2 + i % 2][rng.integers(3)], j / RATE + gap, 0.27 * g, -side)  # the wheel lands after the catch lets go
        m = samples(0.16)  # and it all pushes a little against the case it hangs in
        place(out, np.sin(TAU * 100 / size ** 0.5 * times(m)) * np.exp(-times(m) / (0.01 * z ** 1.5)) * np.minimum(1, times(m) / 0.002), j / RATE, 0.03 * size)
    return out


@source("machines", "a door, hatch or piston: hiss, slide and lock", ("Sliding door", "Door", "Steam", "Hiss", "Mechanisms", "Air brake", "Slam"), 1.2, size=(0.2, 8), power=(0, 3), bright=(0, 1))
def hatch(n, rng, size=2.0, power=1.0, bright=0.5):
    t, end = times(n), n / RATE * 0.78
    hiss = wide(lambda: cut(noise(n, rng, -0.5), "band", 2600 + 3600 * bright, 0.5)) * (np.minimum(1, t / 0.01) * (np.exp(-t / 0.16) + 0.25 * (t < end)))[:, None]
    slide = motor(n, rng, [[0, 70], [end * 0.4, 190], [end, 120]], size, 0.6) * np.clip(np.sin(math.pi * np.clip(t / end, 0, 1)), 0, 1) ** 0.6 * 0.5
    out = hiss + slide[:, None]
    place(out, hit(samples(0.5), rng, "armor", 1.6 * size, 0.8), end, 1.5 * power)
    place(out, hit(samples(0.3), rng, "metal", 0.8 * size, 0.8, 0.2), end + 0.05, 0.7 * power)
    m = samples(0.2)
    place(out, np.sin(TAU * 58 * times(m)) * np.exp(-times(m) / 0.05), end, 1.4 * power)
    return soft(out, 1.2)


# --- interface --------------------------------------------------------------------------------------------------------------------------------
STEPS = {"up": (0, 7, 12), "down": (7, 0), "yes": (0, 5, 12), "no": (3, -3), "reward": (0, 4, 7, 12, 16), "one": (0,), "open": (0, 12), "close": (12, 0), "level": (0, 4, 7, 11, 14, 19), "run": (0, 4, 7, 12, 16, 19, 24), "far": (0, 7, 12, 16, 19, 24, 28, 31, 36)}
STRUM = ("run", "far")  # a hand over a harp: every string rings on. The same notes cut short, one after another, are a telephone


@source("interface", "a small tuned blip for buttons and menus: `tune` says what it means", ("Beep, bleep", "Ding", "Chime", "Bell", "Ping", "Glockenspiel", "Music", "Marimba, xylophone", "Sine wave"), 0.5, tune=list(STEPS), pitch=(100, 6000), bright=(0, 1), ring=(0.03, 3), speed=(0.3, 5), material=["glass", "wood", "metal", "soft", "digital"])
def blip(n, rng, tune="one", pitch=880, bright=0.5, ring=0.35, speed=1.0, material="soft"):
    out = np.zeros(n)
    parts = {"glass": ([1, 2.76, 5.4], [1, 0.4, 0.2]), "wood": ([1, 3.93, 9.2], [1, 0.3, 0.1]), "metal": ([1, 2.0, 2.99, 4.2, 5.43], [1, 0.4, 0.3, 0.25, 0.2]), "soft": ([1, 2, 3], [1, 0.18, 0.05]), "digital": ([1, 3, 5, 7], [1, 0.33, 0.2, 0.14])}[material]
    for i, st in enumerate(STEPS[tune]):
        f = pitch * 2 ** (st / 12)
        last = i == len(STEPS[tune]) - 1
        d = ring * (1.4 if last or tune in STRUM else 0.6) * (0.4 if material == "wood" else 1)
        k = samples(d * 1.4 + 0.02)
        x = ringing(k, [f * r for r in parts[0]], [d / r ** 0.5 for r in parts[0]], [a * (0.4 + 1.2 * bright) if j else a for j, a in enumerate(parts[1])], None)
        a = samples(0.0015)
        x[:a] *= np.linspace(0, 1, a)
        tick = cut(noise(samples(0.004), rng), "band", 3000 + 5000 * bright, 0.7) * np.exp(-np.arange(samples(0.004)) / 40)
        place(x, tick, 0, 0.25)
        place(out, x, i * (0.05 if tune in STRUM else 0.068) / speed, 0.5 + 0.5 * i / (len(STEPS[tune]) - 1) if tune in STRUM else 0.8 + 0.2 * last)
    return out


@source("interface", "the feel of a key or a switch: a tiny contact and its body", ("Tick", "Tap", "Typing", "Computer keyboard", "Mouse", "Clicking", "Finger snapping"), 0.15, material=["plastic", "wood", "metal", "glass", "stone", "rubber"], size=(0.1, 5), hard=(0, 1), bright=(0, 1))
def click(n, rng, material="plastic", size=0.6, hard=0.7, bright=0.5, back=0.0):
    # tuned by ear on what a listener calls a key: a dry high tap, a little box under it, and the way back up
    hz, box, d, thump = {"plastic": (7400, 1120, 1.0, 0.05), "wood": (2600, 620, 1.3, 0.16), "metal": (8600, 2300, 1.6, 0.03), "glass": (9400, 3100, 1.2, 0.02), "stone": (4200, 900, 0.8, 0.08), "rubber": (1300, 340, 1.8, 0.2)}[material]
    z, out = (size / 0.6) ** 0.45, np.zeros(n)
    k = min(n, samples(0.09 * z))
    t = times(k)

    def level(x):
        return x / max(np.abs(x).max(), 1e-9)
    for at, g in ((0, 1.0), (0.11 * z ** 0.5, 0.27 * back)):
        if at + 0.01 > n / RATE:
            break
        x = level(cut(noise(k, rng), "band", min(14000, hz * 2 ** (1.2 * (bright - 0.5)) / z * rng.uniform(0.96, 1.04)), 4 - 2 * hard) * np.exp(-t / (0.0041 * d)))
        x += 0.12 * (0.4 + hard) * level(cut(noise(k, rng), "band", box / z, 2.7) * np.exp(-t / (0.0136 * d))) + thump * np.sin(TAU * 200 / z * t) * np.exp(-t / 0.015)
        place(out, x, at, g * 0.7)
    return out


@source("interface", "coins, gems, loot pouring out", ("Coin (dropping)", "Jingle, tinkle", "Chink, clink", "Glass", "Wind chime", "Jingle bell"), 1.0, count=(1, 200), size=(0.2, 4), material=["metal", "steel", "glass", "crystal"])
def loot(n, rng, count=9, size=0.35, material="steel"):
    out, secs = np.zeros((n, 2)), n / RATE
    f0, ring = {"glass": (4300, 0.02), "crystal": (3900, 0.05), "metal": (2900, 0.03)}.get(material, (3570, 0.024))
    f0, ring = f0 * (0.35 / size) ** 0.5, ring * (size / 0.35) ** 0.4

    def coin():  # one struck edge: a click, a disc of clashing tones that are over before you notice them, and the table under it
        k = samples(min(6 * ring, 0.9))
        t, f = times(k), f0 * 2 ** rng.normal(0, 0.2)  # no two are alike: a handful at one pitch is a telephone
        x = np.zeros(k)
        for i, m in enumerate((1, 1.73, 2.33, 3.91, 4.11, 6.3)):
            for q, g in ((1, 1), (rng.uniform(1.03, 1.1), 0.8)):
                if f * m * q < 20000:
                    x += g * 0.96 ** i * rng.uniform(0.4, 1) * np.sin(TAU * f * m * q * t + rng.uniform(0, 6)) * np.exp(-t * (1 + 0.5 * i) / (ring * rng.uniform(0.4, 1.2)))
        for g, y in ((np.abs(x).max(), cut(noise(k, rng), "high", 4000) * np.exp(-t / 0.002)), (0.65, cut(noise(k, rng), "band", 700 * (0.35 / size) ** 0.3, 1) * np.exp(-t / 0.012))):
            x = x + g * y / max(np.abs(y).max(), 1e-9)
            x /= max(np.abs(x).max(), 1e-9)
        return x
    when = np.sort(rng.beta(1.2, 2.2, int(count))) * secs * 0.75
    for at in when - when[0]:  # the first one is there at once: a button that answers late feels broken
        x, g, p = coin(), rng.uniform(0.25, 1), rng.uniform(-0.7, 0.7)
        place(out, x, at, 0.4 * g, p)
        gap = rng.uniform(0.02, 0.075)
        for b in range(rng.integers(1, 6)):  # it bounces, sooner each time
            at += gap * 0.75 ** b
            place(out, x, at, 0.4 * g * 0.6 ** (b + 1), p)
    return out


# --- plain materials for your own designs ---------------------------------------------------------------------------------------------------------
@source("plain", "one oscillator: sine, triangle, square or saw", ("Sine wave", "Telephone", "Dial tone", "Hum", "Synthesizer", "Buzzer", "Alarm"), 1.0, True, pitch=(10, 16000), shape=["sine", "triangle", "square", "saw"], count=(1, 16), rough=(0, 0.2))
def osc(n, rng, pitch=220, shape="sine", count=1, rough=0.01):
    return choir_of(pitch, n, rng, int(count), rough, shape) if count > 1 else tone(pitch, n, shape)


@source("plain", "plain noise: `slope` in dB an octave (0 white, -3 pink, -6 brown)", ("White noise", "Pink noise", "Static", "Waterfall", "Wind"), 1.0, True, slope=(-12, 12))
def hiss(n, rng, slope=0.0):
    return wide(lambda: noise(n, rng, slope))


@source("plain", "frequency modulation: bells at odd ratios, growls at low ones; `index` is how far it bends", ("Synthesizer", "Bell", "Sound effect", "Buzz"), 1.0, pitch=(10, 12000), ratio=(0.01, 20), index=(0, 40), ring=(0, 10))
def bell(n, rng, pitch=440, ratio=1.41, index=4.0, ring=0.8):
    e = np.exp(-6.908 * times(n) / ring) if ring else np.ones(n)
    return fm(pitch, ratio, curve(index, n) * (e ** 0.5 if ring else 1), n) * e * np.minimum(1, times(n) / 0.001)


@source("plain", "your own set of resonances struck once: `modes` in hertz with ring times and loudnesses", ("Bell", "Clang", "Ding"), 1.0, modes=(15, 23000), rings=(0.001, 30), gains=(0, 10), turn=(0, 6))
def modal(n, rng, modes=(440, 1213, 2378), rings=(1.0, 0.6, 0.4), gains=(1, 0.6, 0.4), turn=0.0):
    return ringing(n, modes, rings, gains, rng, turn)
