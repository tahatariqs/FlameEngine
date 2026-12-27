"""Sound sources: every kind of sound Flame can make from nothing. This file holds the registry, hits, breaking things and moving air.

A source is one layer's voice, not a finished effect: kit.py stacks them. Each comes out equally loud to the ear, so a layer's gain means
the same thing whatever it plays: 0 is up front, -12 sits behind, -24 is barely there."""
from __future__ import annotations

import difflib
import inspect
import math
from functools import lru_cache

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import lfilter

from . import air, bodies, breakage, discharge, flesh
from .core import Problem
from .synth import RATE, TAU, bubbles, curve, cut, decay, even, folds, loudest, noise, place, resonate, ringing, samples, scatter, swell, times, tone, wander  # noqa: F401

SOURCES: dict[str, dict] = {}
WORDS = {
    "size": "how big the thing is: 1 is hand to person sized, 3 a car, 6 a house, 10 a mountain", "hard": "how sharp the contact is: 0 a pillow, 1 a hammer on steel",
    "bright": "0 dull and dark, 1 full of high detail", "rough": "0 clean, 1 broken and gravelly", "material": "what it is made of", "speed": "how fast it moves: 1 is a swung arm, 3 a blade, 6 a missile",
    "peak": "where in its length it is loudest, 0 to 1", "pitch": "main pitch in hertz, or a curve", "count": "how many", "rate": "how many a second, or a curve", "power": "how much energy it holds",
    "mood": "its character", "crystal": "0 plain, 1 magical and glassy", "notes": "pitches in hertz to use", "edge": "whistle of a thin edge cutting the air", "scream": "how much shriek is on top of the chest voice",
    "breath": "air in the voice", "who": "who is making it", "say": "what they say: stretch it by repeating letters", "height": "how high the water is thrown, in studs", "open": "how wide the mouth opens",
    "rpm": "engine speed, or a curve", "load": "how hard the engine is pushed", "gust": "how much it comes and goes", "howl": "how much it whistles", "crackle": "snaps and pops on top", "foam": "hiss left behind",
    "ring": "how long it rings, 1 is natural", "turn": "how it bends in pitch", "wet": "how wet it is"}


def source(group: str, about: str, like: tuple = (), length: float = 1.0, loops: bool = False, **ranges):
    """`like`: names a listener would give it (checked with the machine ear in the tests). `length`: seconds it naturally lasts."""
    def deco(fn):
        SOURCES[fn.__name__.rstrip("_")] = {"fn": fn, "group": group, "about": about, "like": like, "length": length, "loops": loops, "ranges": ranges}
        return fn
    return deco


def controls(name: str) -> dict:
    return {k: p.default for k, p in inspect.signature(find(name)["fn"]).parameters.items() if k not in ("n", "rng")}


def find(name: str) -> dict:
    if name not in SOURCES:
        near = difflib.get_close_matches(str(name), SOURCES, 3)
        raise Problem(f"There is no sound source called '{name}'.", "unknown-source", fix=("Did you mean " + " or ".join(near) + "? " if near else "") + "flame audio blocks sources lists them.")
    return SOURCES[name]


def check(name: str, params: dict, where: str) -> list[tuple[str, str, str]]:
    known, ranges, out = controls(name), SOURCES[name]["ranges"], []
    for k, v in params.items():
        if k not in known:
            near = difflib.get_close_matches(k, known, 1)
            out.append((f"{where}.{k}", f"'{name}' has no control '{k}'.", (f"Did you mean {near[0]}? " if near else "") + "It has: " + ", ".join(known)))
            continue
        r = ranges.get(k)
        if isinstance(r, list) and v not in r:
            out.append((f"{where}.{k}", f"'{v}' is not a choice for {name}.{k}.", "Choices: " + ", ".join(map(str, r))))
        elif isinstance(r, tuple) and v is not None:
            for u in ([p[1] for p in v] if isinstance(v, (list, tuple)) and v and isinstance(v[0], (list, tuple)) else v if isinstance(v, (list, tuple)) else [v]):
                if isinstance(u, bool) or not isinstance(u, (int, float)) or not math.isfinite(u) or not r[0] <= u <= r[1]:
                    out.append((f"{where}.{k}", f"{name}.{k} = {u} is outside {r[0]} to {r[1]}.", "Pick a value inside the range."))
                    break
    return out


# numbers that a source itself follows from moment to moment. Every other number may be a curve too: _moving() takes care of those
LIVE = {
    "rubble": ("rate",), "fracture": ("rate",), "drops": ("rate",), "birds": ("rate",), "sparkle": ("rate",), "throb": ("rate", "bright"), "orbiters": ("rate",), "arc": ("rate",),
    "mains": ("pitch",), "engine": ("rpm", "load"), "revs": ("rpm", "load"), "motor": ("pitch",), "clockwork": ("rate",), "osc": ("pitch", "rough"), "bell": ("pitch", "ratio", "index"),
}


def is_curve(v) -> bool:
    return isinstance(v, (list, tuple)) and bool(v) and isinstance(v[0], (list, tuple))


def _moving(name: str, n: int, seed: int, params: dict) -> np.ndarray:
    """A source whose numbers change while it sounds. A pitch is bent like a tape; for anything else the same take is made at a few
    settings along the curve and Flame glides between them."""
    k = next((k for k, v in params.items() if is_curve(v) and k not in LIVE.get(name, ())), None)
    if k is None:
        x = np.nan_to_num(np.asarray(find(name)["fn"](n, np.random.default_rng(seed), **params), float))[:n]
        return np.concatenate([x, np.zeros((n - len(x), *x.shape[1:]))]) if len(x) < n else x
    c = curve(params[k], n)
    if k == "pitch":
        mid = math.exp(float(np.log(np.maximum(c, 1)).mean()))
        at = np.cumsum(c / mid)
        at -= at[0]
        x = _moving(name, int(at[-1]) + 2, seed, params | {k: mid})
        i = at.astype(int)
        f = at - i
        return x[i] * (1 - f) + x[i + 1] * f if x.ndim == 1 else x[i] * (1 - f)[:, None] + x[i + 1] * f[:, None]
    a, b = float(c.min()), float(c.max())
    steps = np.linspace(a, b, 1 if b - a < 1e-9 else 4)
    whole = k == "count"
    takes = [_moving(name, n, seed, params | {k: round(float(v)) if whole else float(v)}) for v in steps]
    if len(takes) == 1:
        return takes[0]
    takes = [x * (0.2 / max(loudest(x), 1e-6)) for x in takes]
    u = (c - a) / (b - a) * (len(takes) - 1)
    out = 0
    for i, x in enumerate(takes):
        w = np.sqrt(np.clip(1 - np.abs(u - i), 0, 1))
        out = out + x * (w if x.ndim == 1 else w[:, None])
    return out


def make(name: str, seconds: float, seed: int, params: dict) -> np.ndarray:
    n = samples(seconds)
    x = _moving(name, n, seed, params)
    x = cut(x, "high", 22) if x.ndim == 1 else np.stack([cut(x[:, c], "high", 22) for c in (0, 1)], 1)
    if params.get("even") is False:  # a finished sound that already has the level it should have
        return x
    return x * (0.2 / max(loudest(x), 1e-6))


def wide(fn) -> np.ndarray:
    """Runs something random twice for a left and a right that differ."""
    return np.stack([fn(), fn()], 1)


def soft(x: np.ndarray, drive: float) -> np.ndarray:
    return np.tanh(x * drive) / math.tanh(drive)


# --- what things are made of ----------------------------------------------------------------------------------------------------
# stuff and form: what bodies.py solves for a thing of size 1 (metres). hz and ring: where it speaks and for how long, for things that rub and roll
MATERIALS = {
    "metal": dict(stuff="metal", form=("plate", 0.6, 0.23, 0.0065), hz=420, ring=2.6),
    "steel": dict(stuff="steel", form=("plate", 0.8, 0.034, 0.0065), hz=620, ring=3.8),
    "bell": dict(stuff="bell", form=("bell",), hz=360, ring=7.0),
    "armor": dict(stuff="armor", form=("plate", 0.44, 0.36, 0.0024), hz=330, ring=0.55),
    "glass": dict(stuff="glass", form=("plate", 0.23, 0.17, 0.0045), hz=3000, ring=0.25),
    "crystal": dict(stuff="crystal", form=("solid", (1.0, 0.24, 0.22), 0.27), hz=1300, ring=2.4),
    "ice": dict(stuff="ice", form=("solid", (1.0, 0.62, 0.3), 0.42), hz=950, ring=0.28),
    "wood": dict(stuff="wood", form=("plate", 0.62, 0.17, 0.027), hz=430, ring=0.13),
    "bamboo": dict(stuff="bamboo", form=("plate", 0.55, 0.045, 0.007), hz=640, ring=0.12),
    "stone": dict(stuff="stone", form=("solid", (1.0, 0.7, 0.34), 0.5), hz=900, ring=0.11),
    "concrete": dict(stuff="concrete", form=("solid", (1.0, 0.8, 0.26), 0.7), hz=560, ring=0.09),
    "bone": dict(stuff="bone", form=("solid", (1.0, 0.2, 0.17), 0.34), hz=1150, ring=0.08),
    "plastic": dict(stuff="plastic", form=("plate", 0.24, 0.17, 0.004), hz=520, ring=0.06),
    "rubber": dict(stuff="rubber", form=("solid", (1.0, 0.8, 0.5), 0.25), hz=120, ring=0.09),
    "dirt": dict(grain=(1500, 0.9, 0.05, 0.75), hz=95, ring=0.05), "mud": dict(grain=(700, 1.1, 0.06, 0.6), hz=85, ring=0.07), "sand": dict(grain=(5200, 0.7, 0.075, 0.4), hz=80, ring=0.03),
    "snow": dict(grain=(3300, 0.9, 0.09, 0.3), hz=90, ring=0.03), "grass": dict(grain=(5800, 0.8, 0.06, 0.3), hz=75, ring=0.03), "cloth": dict(grain=(3000, 0.6, 0.05, 0.25), hz=110, ring=0.03),
    "flesh": dict(grain=(1500, 0.8, 0.03, 0.9), hz=105, ring=0.07),
}
BELL = (0.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.1, 5.33, 6.8, 8.6, 10.4)


@lru_cache(64)
def thing(material: str) -> bodies.Body:
    m = MATERIALS[material]
    kind, *dims = m["form"]
    if kind == "plate":
        return bodies.plate(*dims, m["stuff"], orders=(26, 5) if dims[1] < dims[0] / 4 else (13, 12), keep=110)
    shape, metres = dims
    return bodies.scaled(bodies.solid(shape, bodies.STUFF[m["stuff"]]["nu"], 11, 0.8, 8, 60), metres, m["stuff"])


def grown(b: bodies.Body, k: float) -> bodies.Body:
    """The same thing k times as big: deeper in proportion, and it holds on to its sound longer."""
    return b._replace(hz=b.hz / k, spots=b.spots * k ** -1.5, out=b.out * k ** 0.5, mass=b.mass * k ** 3)


def hit(n: int, rng, material: str, size: float = 1.0, hard: float = 0.6, ring: float = 1.0, bend: float = 0.0, loose: bool = False, both: bool = False) -> np.ndarray:
    """One contact. The thing is solved as a body (bodies.py), struck at a spot of its own for as long as the two really touch, so its
    pitches follow from size and stuff, and no two hits are the same. `both` gives left and right."""
    m, z = MATERIALS[material], size ** 0.62
    if "grain" in m:
        x = _soft_hit(n, rng, material, size, hard)
    elif material == "bell":
        f = m["hz"] / size ** 0.85 * np.array(BELL) * rng.uniform(0.994, 1.006, len(BELL))
        a = rng.uniform(0.5, 1, len(f)) / (1 + (f / (9000 * (0.15 + 0.85 * hard))) ** 2) / np.sqrt(np.maximum(np.array(BELL), 0.5))
        r = m["ring"] * ring * size ** 0.45 * np.array(BELL) ** -0.75
        x = np.stack([ringing(n, np.concatenate([f, f * (1 + rng.uniform(0.0008, 0.003, len(f)))]), np.tile(r, 2), np.concatenate([a, a * rng.uniform(0.4, 0.9, len(a))]), rng) for _ in (0, 1)], 1)
        x = x + 0.12 * np.abs(x).max() * _bite(n, rng, 0.0004 + 0.002 * (1 - hard), 3500)[:, None]
    else:
        stuff = m["stuff"]
        b = grown(thing(material), z)
        long = bodies.touch(max(b.mass * 0.3, 1e-4), 0.02 * z, 5.0, stuff, "steel" if hard > 0.8 else "stone") * (0.35 + 2.6 * (1 - hard) ** 1.3)
        s, k = bodies.STUFF[stuff], min(n, samples(0.03 + 9 / float(np.min(bodies.dies(b.hz[:4], stuff, 1 / max(ring, 0.05))))))
        f = bodies.push(rng, min(long, 0.02), 0.25 + s["crush"] * (0.4 + 0.6 * hard))
        lies = (6 if loose else 0) + 4 * s["crush"] / max(ring, 0.2)  # what lies on something gives its sound away
        if s["crush"] >= 0.5:  # stone is grains and hairline cracks: the corner crumbles as it lands, and no pitch lives long enough to be a note. A stone with a note is a bubble
            f, lies = breakage._crumbly(rng, f, 0.014 * s["crush"] * z ** 0.5), lies + 190 / max(ring, 0.2) ** 0.4 / z ** 0.3
        hits, metal = [(0, int(rng.integers(len(b.spots))), f, 1.0)], stuff in ("metal", "steel", "armor") and not loose
        if metal and hard > 0.4:  # metal on metal chatters: it springs apart and meets again before you know it
            for q in range(int(rng.integers(1, 4))):
                hits.append((rng.uniform(0.004, 0.014) * (q + 1), int(rng.integers(len(b.spots))), f, rng.uniform(0.25, 0.6) * 0.8 ** q))
        y = bodies.ring(b, stuff, k, hits, 1 / max(ring, 0.05), lies)
        if metal:  # and it takes two to clang: what it met rings as well, in its own pitches. One bar alone is a bell
            d = grown(bodies.plate(0.63, 0.12, 0.011, "steel", taper=0.3, orders=(18, 6), keep=80), z * rng.uniform(0.8, 1.15))
            w = bodies.ring(d, "steel", k, [(a, int(rng.integers(len(d.spots))), g, c) for a, _, g, c in hits], 2.2 / max(ring, 0.05), 3.0)
            y = y / max(np.abs(y).max(), 1e-12) + 0.7 * w / max(np.abs(w).max(), 1e-12)
        c = bodies.click(b.mass, 0.3 * z, stuff, f, k)
        y = y + c[:, None] * 0.35 * np.abs(y).max() / max(np.abs(c).max(), 1e-12)
        x = np.zeros((n, 2))
        x[:k] = y
        if stuff in ("stone", "concrete", "wood", "ice", "bone") and not loose:  # nothing dull is struck in mid-air: what it lies on, or is part of, speaks with it
            under = np.zeros((n, breakage.ZONES))
            under[:min(n, len(f)), int(rng.integers(breakage.ZONES))] = f[:n]
            x = even(x) + 0.55 * even(breakage.answer(under, "wood" if stuff == "wood" else "stone", rng, 0.3))
        if size > 1.2 and stuff in ("stone", "concrete", "wood", "ice"):
            x = even(x) + 0.35 * min(size, 5) ** 0.3 * even(bodies.ground(n, [(0, 60 * size ** 1.5, 1.0)]))[:, None]
    if bend:  # hit hard, thin metal starts sharp and settles
        at = np.cumsum(1 + 0.02 * bend * np.exp(-times(len(x)) / 0.03))
        x = np.stack([np.interp(at - at[0], np.arange(len(x)), x[:, c], right=0) for c in (0, 1)], 1)
    x = x / max(np.abs(x).max(), 1e-12)
    return x if both else x.mean(1)


def _bite(n, rng, long, hz):
    out = np.zeros(n)
    place(out, np.diff(np.pad(bodies.push(rng, long, 0.8), 2)), 0)
    out = cut(out, "low", hz, order=2)
    return out / max(np.abs(out).max(), 1e-12)


def _soft_hit(n, rng, material, size, hard):
    """Earth, sand, snow, cloth: no tone at all, but thousands of grains shoved aside, over the ground giving way under them."""
    top, slope, long, weight = MATERIALS[material]["grain"]
    long = long * size ** 0.4 * (1.4 - 0.6 * hard)
    k = min(n, samples(long * 6))
    t = times(k)
    rate = (5200 if material != "mud" else 900) * size ** 0.3 * np.exp(-t / long) * np.minimum(1, t / (0.004 + 0.02 * (1 - hard))) * np.exp(np.clip(1.2 * air.gusts(k, rng, 20, 500) - 0.5, -4, 1.5))
    out = np.zeros((n, 2))
    for c in (0, 1):
        g = (rng.random(k) < rate / RATE) * np.minimum((1 - rng.random(k)) ** (-1 / 2.0), 10) * rng.choice((-1.0, 1.0), k)
        g = cut(cut(g, "band", top / size ** 0.2 * 2 ** (0.5 * wander(k, rng, 30)), slope), "low", top * 2.2)
        out[:k, c] = g
    out = even(out)
    if material in ("mud", "flesh"):
        skin, meat, chest = flesh.blow(n, rng, 2.5 * size, 7, 0.6, min(3.0, size ** 0.5))
        out = 0.5 * out + (even(meat) + 0.8 * even(chest))[:, None] + 0.7 * flesh.crunch(n, rng, 0.05 * size ** 0.3, 3.0, size, 500)
    return out + weight * even(bodies.ground(n, [(0, 30 * size ** 1.6, 1.0)], 1.6))[:, None]


# --- hits -------------------------------------------------------------------------------------------------------------------------------
@source("hits", "an explosion's body: the shock, a churning ball of fire, the ground taking it", ("Explosion", "Boom", "Eruption", "Burst, pop", "Artillery fire", "Thunder"), 2.8, size=(0.2, 10), hard=(0, 1), bright=(0, 1), rough=(0, 1))
def boom(n, rng, size=2.0, hard=0.7, bright=0.5, rough=0.4):
    shock = discharge.blast(n, rng, size, hard)
    ball = discharge.fireball(n, rng, size, bright, 0.3 + 0.45 * rough, 1.0)
    low = bodies.ground(n, [(0, 700 * size ** 1.3, 1.0), (rng.uniform(0.03, 0.07), 1500 * size ** 1.3, 0.8), (rng.uniform(0.09, 0.16), 900 * size ** 1.3, 0.5)])
    z, f0 = size ** 0.4, 210 / size ** 0.22

    def mass(c, t):  # the churning middle of it: what is left when the crack has gone and the floor has not started yet
        return np.minimum(1, t / 0.005) * (np.exp(-t / (0.19 * z)) + 0.3 * np.exp(-t / (0.6 * z))) * (c / f0) ** 0.9 / (1 + (c / f0) ** (2.35 - 0.9 * bright))
    churn = air.steepen(even(air.living(n, rng, mass, 0.35 + 0.3 * rough, 0.6, 90, 8)), 0.8)
    x = 0.45 * hard * even(shock) + 0.75 * even(ball) + 0.8 * even(churn) + 0.4 * even(low)[:, None]
    x = x / max(np.abs(x).max(), 1e-9)
    return soft(air.steepen(x, 0.25 + 0.7 * rough, 3), 2.6 + 1.6 * rough)  # that much pressure bends whatever it goes through: it is dense, not spiky


@source("hits", "weight under a hit: something enormous pushed once, felt more than heard", ("Boom", "Thump, thud", "Bass drum"), 1.4, size=(0.2, 10), pitch=(20, 400), turn=(0, 3), rough=(0, 1))
def sub(n, rng, size=2.0, pitch=None, turn=1.2, rough=0.4):
    """A skin of ground stretched by the blow: tighter while it is pushed far, so it sinks as it calms, in several tones that do not
    line up. One clean falling sine is the first thing everybody makes, and it sounds like it."""
    s, t = size ** 0.5, times(n)
    low, out = pitch or 47 / size ** 0.22, np.zeros(n)
    stretch = 1 + 0.32 * turn * np.exp(-t / (0.075 * s))
    for r, g, d in ((1, 1, 0.16), (1.593, 0.75, 0.085), (2.136, 0.5, 0.06), (2.653, 0.42, 0.05), (3.5, 0.3, 0.034)):
        f = low * r * rng.uniform(0.985, 1.015) * stretch ** (1 / r ** 0.3) * (1 + 0.012 * wander(n, rng, 9))
        out += g * np.sin(TAU * np.cumsum(f) / RATE + rng.uniform(-0.5, 0.5)) * np.exp(-t / (d * s)) * (1 + 0.35 * rough * wander(n, rng, 30))
    out *= np.minimum(1, t / 0.004)
    stir = air.living(n, rng, lambda c, tt: np.exp(-tt / (0.12 * s)) * (c < 340) * (c / 90) ** 0.3, 0.9, 0.5, 60, 4, stereo=False)
    return soft(out / max(np.abs(out).max(), 1e-9) + 0.4 * rough * stir / max(np.abs(stir).max(), 1e-9), 1 + 2.2 * rough)


@source("hits", "the first instant of a hit: a snap that cuts through everything", ("Crack", "Gunshot, gunfire", "Explosion", "Whip", "Clapping", "Burst, pop", "Cap gun"), 0.35, size=(0.2, 10), hard=(0, 1), bright=(0, 1))
def crack(n, rng, size=1.0, hard=0.9, bright=0.7):
    """Something gives all at once: a shock, and the splits that run out of it in the next hundredth of a second."""
    s = size ** 0.4
    at, big = breakage.avalanche(rng, min(n / RATE, 0.12 * s), 0.0, after=5200, p=1.9)
    big = big * np.exp(-at / (0.022 * s))
    x = breakage.cracks(n, rng, at, big, "bone" if bright > 0.4 else "stone", 0.22 * s, 2.5)
    shock = discharge.blast(n, rng, 0.25 * size, hard)
    return air.steepen(even(shock) * (0.6 + 0.5 * hard) + even(x) * (0.35 + 0.65 * bright), 0.5, 3)


@source("hits", "one contact with a material: clang, knock, clink, thud", ("Clang", "Thump, thud", "Wood", "Glass", "Knock", "Bell", "Tap", "Ding", "Coin (dropping)"), 1.2, material=list(MATERIALS), size=(0.05, 20), hard=(0, 1), ring=(0.05, 5), turn=(0, 6))
def strike(n, rng, material="metal", size=1.0, hard=0.7, ring=1.0, turn=0.0):
    return hit(n, rng, material, size, hard, ring, turn, both=True)


@source("hits", "a fist, a kick, a body: skin, meat, ribs and what gives way under it", ("Slap, smack", "Whack, thwack", "Thump, thud", "Smash, crash"), 0.4, power=(0, 3), bright=(0, 1), size=(0.3, 6))
def punch(n, rng, power=1.0, bright=0.5, size=1.0):
    """A fist runs into skin over meat over a rib cage (flesh.py), and everything that is squeezed in between, folds, fat, cloth, air,
    makes the thick noise a foley artist gets out of a leather jacket and a slab of meat. Deep pitches of it hold on, high ones are gone at once."""
    skin, meat, chest = flesh.blow(n, rng, 2.4 * size + 1.4 * power, 6 + 4 * power, 1 + 0.4 * power, size ** 0.5)
    z, f0 = size ** 0.4 * (0.8 + 0.14 * power), 130 / size ** 0.3

    def whack(c, t):
        dies = np.maximum(0.085 * z * (c / 200) ** -0.33, 0.012)
        hold = (0.008 + 0.02 * min(power, 2.5)) * z  # it stays pressed in: a wall for a few hundredths of a second. A spike with nothing behind it is a door
        return np.minimum(1, t / 0.0008 + 0.3) * np.exp(-np.maximum(t - hold, 0) / dies) * (c / f0) ** 0.9 / (1 + (c / f0) ** (2.05 - 0.7 * bright))
    x = 1.25 * even(air.living(n, rng, whack, 0.3, 0.55, 300, 40, True, 0.8))
    x += (0.2 + 0.4 * bright) * even(flesh.slap(n, rng, 0.0045 * size ** 0.4, 0.35 + 0.6 * bright, 26, 1150 / size ** 0.4))
    x += (0.1 * even(skin) + 0.3 * even(cut(meat, "low", 2400)) + (0.25 + 0.1 * power) * even(chest))[:, None]
    x += (0.03 + 0.09 * power) * flesh.crunch(n, rng, 0.022 + 0.016 * power, 0.55, size ** 0.5, 2600)
    return air.steepen(even(x), 0.3 + 0.25 * power, 3)


@source("hits", "what gives way inside: gristle, small bones, wet flesh parting", ("Crunch", "Crack", "Crushing", "Breaking", "Squish", "Chewing, mastication"), 0.3, size=(0.3, 6), wet=(0, 1), power=(0, 3))
def gristle(n, rng, size=1.0, wet=0.5, power=1.0):
    return flesh.crunch(n, rng, min(0.03 + 0.03 * power, 0.5 * n / RATE), wet, size ** 0.5, 1500 + 700 * power)


@source("air", "a sleeve, trouser leg or coat in a fast move: folds that flap and crack, and with `snap` the crack when the limb stops", ("Rustle", "Flap", "Whoosh, swoosh, swish", "Whip", "Crumpling, crinkling"), 0.4, size=(0.3, 6), speed=(0.2, 6), peak=(0.05, 0.95), snap=(0, 1))
def sleeve(n, rng, size=1.0, speed=1.5, peak=0.55, snap=0.0):
    return flesh.flutter(n, rng, peak, speed, size, 0.6, snap >= 0.5)


@source("hits", "one heavy thing meets the floor: a rock, a crate, a slab, a helmet, a person. A corner touches, then an edge, then all of it", ("Thump, thud", "Thunk", "Wood", "Whack, thwack", "Knock", "Door", "Chop", "Clang", "Slam", "Basketball bounce"), 0.8, material=list(MATERIALS), floor=["stone", "concrete", "wood", "metal", "ice", "dirt", "flesh"], size=(0.1, 12), hard=(0, 1))
def drop(n, rng, material="stone", floor="stone", size=1.0, hard=0.5):
    """What you hear of a landing is mostly the floor: a big dead slab pushed for a few thousandths of a second. Then the thing's own dull
    voice, the air squeezed out from under it, dust thrown aside and the weight sinking in. It rocks down, so all of that comes in twos and threes."""
    z, w, m = size ** 0.62, size ** 0.4, MATERIALS[material]
    at, big = [0.0], [0.6]
    for q in range(int(rng.integers(2, 5))):
        at.append(at[-1] + rng.uniform(0.007, 0.02) * w * (1 + 0.6 * q))
        big.append((1.0, 0.45, 0.25, 0.13)[q] * rng.uniform(0.7, 1.1))
    dull = "stuff" in m and m["stuff"] in ("stone", "concrete", "brick", "ice", "bone")
    if dull:  # rock is over at once: one hard knock, then hardly anything. Several soft low ones in a row are a bubble, or a pig
        at, big = at[:3], [1.0, *(0.4 * b for b in big[1:3])]
    below = breakage.FLOORS[floor][1]
    gives = {"dirt": 2.2, "wood": 1.3, "flesh": 3.0}.get(floor, 1.0)
    force, out = np.zeros((n, breakage.ZONES)), np.zeros((n, 2))
    if "stuff" in m and material != "rubber":
        stuff = m["stuff"]
        tinny = stuff in ("metal", "steel", "armor", "bell")
        b = grown(thing(material), z * (2.2 if tinny else 1))  # a barrel, a hatch, a breastplate: big, thin and hollow, never a bar that chimes
        long = min(0.0032 * size ** 0.35 * (1.7 - hard) * {"steel": 0.5, "metal": 0.55, "armor": 0.6, "glass": 0.5, "crystal": 0.5, "ice": 0.8}.get(stuff, 1.0) * gives, 0.02)
        crush, hits = max(bodies.STUFF[stuff]["crush"], 0.6 * bodies.STUFF[below]["crush"]), []
        for t, g in zip(at, big):
            f = bodies.push(rng, long * rng.uniform(0.7, 1.4), 0.25 + crush * (0.4 + 0.6 * hard))
            if crush > 0.2:
                f = breakage._crumbly(rng, f, 0.012 * crush * z ** 0.5)
            hits.append((t, int(rng.integers(len(b.spots))), f, g))
            place(force[:, int(rng.integers(breakage.ZONES))], f, t, g)
        k = min(n, samples(1.2))
        out[:k] = (0.8 if tinny else 0.5) * even(bodies.ring(b, "armor" if tinny else stuff, k, hits, 1.6, 9 if tinny else 190 / z ** 0.3 if dull else 70))
        if dull:  # the edge that is crushed: this is what says rock, up to the top of the ear
            for t, g in zip(at, big):
                q = samples(t)
                e = samples(0.03 * w)
                bite = rng.standard_normal((e, 2))
                bite = np.stack([cut(bite[:, c], "high", 700, 0.6) for c in (0, 1)], 1) * (np.exp(-times(e) / (0.0016 * w)) + 0.05 * np.exp(-times(e) / (0.009 * w)))[:, None]
                out[q:q + e] += (0.2 + 0.35 * hard) * g * bite[:max(0, min(e, n - q))] / max(np.abs(bite).max(), 1e-9) * max(np.abs(out).max(), 1e-9)
        heavy = min(b.mass, 400 * size)
    else:  # soft: meat, cloth, sand. It hardly has a voice, it has a push
        _, meat, chest = flesh.blow(n, rng, 3 + 6 * size, 2.5 + 4 * hard, 0.7, min(size, 6) ** 0.5)
        for t, g in zip(at, big):
            place(force[:, int(rng.integers(breakage.ZONES))], bodies.push(rng, 0.006 * size ** 0.3 * (1.6 - hard), 0.4), t, g)
        out += 0.5 * (even(cut(meat, "low", 1500)) + 0.8 * even(chest))[:, None]
        heavy = 40 * size
    out += even(breakage.answer(force, floor, rng, 1.2 if dull else 0.45))
    f0 = 170 / w

    def whump(c, t):  # the air under it has to go somewhere
        e = sum(g * (t >= q) * np.minimum(1, np.maximum(t - q, 0) / 0.002) * np.exp(-np.maximum(t - q, 0) / ((0.016 if dull else 0.05) * w * (c / 200) ** -0.5)) for q, g in zip(at, big))
        return e * (c / f0) ** 0.8 / (1 + (c / f0) ** (2.6 - 0.6 * hard))
    out += (0.35 if dull else 0.6) * even(air.living(n, rng, whump, 0.6, 0.8, 300, 30))
    out += 0.5 * even(bodies.ground(n, [(t, heavy, g) for t, g in zip(at, big)]))[:, None]
    t = times(n)
    rate = 3500 * size ** 0.2 * sum(g * (t >= q) * np.exp(-np.maximum(t - q, 0) / (0.035 * w)) for q, g in zip(at, big))
    for c in (0, 1):  # dust and crumbs
        g = (rng.random(n) < rate / RATE) * np.minimum((1 - rng.random(n)) ** -0.5, 8) * rng.choice((-1.0, 1.0), n)
        out[:, c] += 0.1 * even(cut(g, "band", {"wood": 1500, "dirt": 900, "flesh": 700}.get(floor, 2600), 0.5))
    return air.steepen(even(out), 0.2 + 0.3 * hard, 3)


@lru_cache(8)
def _swords(size: float) -> tuple:
    """Two blades that are not twins: one longer, one thicker, each ground to an edge and held in a hand."""
    return tuple(grown(bodies.plate(a, w, t, "steel", taper=0.5, sharp=0.75, held=0.45, orders=(30, 5), keep=110), size ** 0.6) for a, w, t in ((0.74, 0.031, 0.0062), (0.63, 0.036, 0.0075)))


@source("hits", "blade on blade: the bite, both of them ringing in their own pitches, chattering apart, and a slide if they stay in touch", ("Clang", "Chink, clink", "Ding", "Cutlery, silverware", "Scrape", "Ping", "Glass"), 1.6, size=(0.3, 12), hard=(0, 1), ring=(0.1, 4), slide=(0, 1))
def clash(n, rng, size=1.0, hard=0.8, ring=1.0, slide=0.35):
    """Two edges meet for less than a tenth of a thousandth of a second, bend, spring apart and meet again two to six times while the arms
    behind them still push. Hands on the grips take the deep notes out quickly; what is left is bright, rough and in no key."""
    pair, out = _swords(size), np.zeros((n, 2))
    hits, t, g = [], 0.0, 1.0
    for _ in range(int(rng.integers(3, 7))):
        hits.append((t, bodies.push(rng, (0.00005 + 0.00022 * (1 - hard)) * rng.uniform(0.8, 1.6) * size ** 0.3, 0.7), g))
        t += rng.uniform(0.005, 0.021) * size ** 0.3
        g *= rng.uniform(0.35, 0.75)
    k = min(n, samples(3.0 * ring))
    for i, b in enumerate(pair):
        x = bodies.ring(b, "steel", k, [(a, int(rng.integers(len(b.spots))), f, q) for a, f, q in hits], 0.6 / ring, 1.0 / ring, 3e-4)
        out[:k] += (1.0 if i else 0.85) * even(x if i else x[:, ::-1])
    c = np.zeros(n)
    for a, f, q in hits:  # the notch each edge cuts into the other
        place(c, bodies.click(0.3 * size, 0.02, "steel", f, samples(0.01)), a, q)
        m = samples(0.012)
        place(c, 0.5 * np.abs(c).max() * cut(noise(m, rng), "band", 5200, 0.4) * np.exp(-times(m) / 0.0022), a, q)
    out = even(out) + (0.1 + 0.15 * hard) * even(c)[:, None]
    if slide:
        long = min(n, samples(0.34 * size ** 0.3))
        out[:long] += 0.9 * slide * even(edges(long, rng, size, 2.4, 0.5, 0.7) * np.minimum(1, times(long) / 0.02)[:, None] * np.exp(-times(long) / (0.1 * size ** 0.3))[:, None])
    return out


@source("hits", "two blades pressed together, or an edge dragged along steel: it grates, trembles and cries out where it sticks", ("Scrape", "Squeal", "Grind", "Clang", "Cutlery, silverware", "Filing (rasp)", "Scratch"), 1.4, True, size=(0.3, 12), speed=(0.05, 6), hard=(0, 1), rough=(0, 1))
def edges(n, rng, size=1.0, speed=0.7, hard=0.6, rough=0.6):
    """Every nick of one edge catches in the other: thousands of small hard pushes a second into both blades, in shudders, because two
    people pushing are never still. Where the pressure is high it sticks and one of the blade's own notes cries out."""
    pair = _swords(size)
    shudder = np.exp(np.clip((0.5 + 0.9 * rough) * air.gusts(n, rng, 5, 90) - 0.2, -4, 1.4))
    rate = np.clip(4200 * speed ** 0.7 * shudder, 0, 14000)
    f = (rng.random(n) < rate / RATE) * np.minimum((1 - rng.random(n)) ** (-1 / 1.9), 12) * rng.choice((-1.0, 1.0), n) * shudder ** 0.5
    f = np.convolve(f, (0.4, 1.0, 0.4))[:n]
    out = even(bodies.through(f, pair[0], "steel", int(rng.integers(len(pair[0].spots))), 9.0, 0.6)) + 0.8 * even(bodies.through(f, pair[1], "steel", int(rng.integers(len(pair[1].spots))), 9.0, 0.6))[:, ::-1]
    raw = cut(cut(f, "high", 2200), "low", 12000)
    out = even(out) + 0.55 * even(raw)[:, None]
    if hard > 0.2:
        notes = [h for h in pair[1].hz if 1300 < h * 1.0 < 5200][:6] or [2400.0]
        cry, u = np.zeros((n, 2)), 0.0
        while u < n / RATE:
            m = min(samples(rng.uniform(0.05, 0.3)), n - samples(u))
            if m > 200 and rng.random() < 0.25 + 0.5 * hard:
                h = float(notes[int(rng.integers(len(notes)))]) * np.exp(0.02 * wander(m, rng, 25) + 0.012 * wander(m, rng, 900))
                p = np.cumsum(h) / RATE
                w = np.sin(TAU * p) + 0.5 * np.sin(2 * TAU * p + 1) + 0.35 * np.sin(3 * TAU * p + 2)
                place(cry, w * np.sin(np.pi * np.linspace(0, 1, m)) ** 0.7 * np.exp(1.1 * air.gusts(m, rng, 30, 2500) - 0.5), u, rng.uniform(0.3, 1), rng.uniform(-0.4, 0.4))
            u += max(m / RATE, 0.01) + rng.exponential(0.07)
        if np.abs(cry).max() > 0:
            out = out + 0.24 * hard * even(cry)
    return out


@source("air", "a string, a wire, a thread: plucked, pulled tight until it groans, or snapping", ("Plucked string instrument", "Zing", "Boing", "Twang", "Whip", "Guitar", "Creak", "Sitar"), 1.0, how=["pluck", "pull", "snap"], pitch=(30, 4000), turn=(-2, 4), size=(0.2, 8), ring=(0.05, 5), hard=(0, 1))
def wire(n, rng, how="pluck", pitch=320, turn=0.0, size=1.0, ring=1.0, hard=0.6):
    """A real string: every partial a little sharper than the last because the wire is stiff, silent where the finger held it, gone from
    the top down. A string alone is nearly mute; what you hear is the thing it is tied to."""
    board = _board()

    def string(m, hz, spot, bright, last):
        k = np.arange(1, min(48, int(19000 / hz)) + 1)
        f = hz * k * np.sqrt(1 + 0.0011 * k ** 2) * (1 + 0.004 * rng.standard_normal(len(k)))
        a = np.sin(np.pi * k * spot) / k ** (1.5 - 0.9 * bright)
        r = last * (hz / 300) ** -0.35 / (1 + (k / 7) ** 1.3)
        amps = np.concatenate([a, 0.6 * a])[:, None] * np.stack([rng.uniform(0.5, 1, 2 * len(k)), rng.uniform(0.5, 1, 2 * len(k))], 1) * np.exp(1j * rng.uniform(0, TAU, 2 * len(k)))[:, None]
        return bodies._sing(amps, np.concatenate([-1 / r + 1j * TAU * f, -1.6 / r + 1j * TAU * f * rng.uniform(1.001, 1.004)]), m)  # it swings up and down and side to side, not quite in step
    out = np.zeros((n, 2))
    if how == "pull":  # the fibres slip one after another, each slip a tiny pluck at the pitch of that moment, quicker and higher as it tightens
        u = np.sort(rng.beta(1.7, 0.8, int(min(140, 60 * n / RATE * size ** 0.3 + 12))))
        for q in u:
            m = min(samples(0.16), n - samples(q * n / RATE))
            if m > 64:
                place(out, string(m, pitch * 2 ** (turn * q ** 1.5) * (1, 1.27, 1.61, 0.83)[int(rng.integers(4))] * rng.uniform(0.96, 1.04), rng.uniform(0.05, 0.45), 0.8, 0.045 * ring), q * n / RATE, rng.lognormal(-0.4, 0.7) * (0.25 + q ** 2))
        dry = breakage.cracks(n, rng, u * n / RATE, 0.12 + 0.5 * rng.random(len(u)) ** 3, "bamboo", 0.05 * size ** 0.5, 2.5)
        slip = air.living(n, rng, lambda c, t: (t / max(n / RATE, 1e-6)) ** 1.5 * (c / 2600) ** 1.2 / (1 + (c / 3600) ** 3), 1.2, 0.7, 300, 8)
        out = 0.6 * even(out) + 0.6 * even(dry) + 0.4 * even(slip)
    else:
        broke = how == "snap"
        x = string(n, pitch * (0.9 if broke else 1.0), rng.uniform(0.07, 0.2), 0.35 + 0.6 * hard, (0.07 if broke else 0.42) * ring)
        bend = np.cumsum(2 ** ((1.6 if broke else 0.05 * hard) * np.exp(-times(n) / (0.045 if broke else 0.03)) + turn * times(n) / max(n / RATE, 1e-6)))
        x = np.stack([np.interp(bend - bend[0], np.arange(n), x[:, c], right=0) for c in (0, 1)], 1)
        m = samples(0.006)
        nail = cut(noise(m, rng), "band", 3800, 0.5) * np.exp(-times(m) / 0.0009)
        out = even(x)
        place(out, 0.5 * np.abs(out).max() * nail / max(np.abs(nail).max(), 1e-9), 0, hard)
        if broke:  # the load lets go at once: a whip crack, and the loose ends flail
            c = np.zeros((n, 2))
            for q in range(3):
                place(c, air.n_wave(rng.uniform(0.00012, 0.0004) * size ** 0.4), 0.0 if not q else rng.uniform(0.008, 0.05) * q, 0.45 ** q, rng.uniform(-0.6, 0.6))
            out = 0.7 * out + 0.8 * even(c) + 0.14 * even(flesh.flutter(n, rng, 0.08, 2.2, 0.3 * size, 0.9) * np.exp(-times(n) / 0.12)[:, None])
    held = bodies.through(out.mean(1), board, "wood", int(rng.integers(len(board.spots))), 2.0, 0.25)
    return even(out) + 0.6 * even(held)


@lru_cache(1)
def _board() -> bodies.Body:
    return bodies.plate(0.62, 0.34, 0.006, "wood", orders=(12, 9), keep=90)


@source("hits", "a shockwave rolling outward: a wall of air that opens and passes", ("Boom", "Explosion", "Whoosh, swoosh, swish", "Thunder", "Wind"), 2.0, size=(0.2, 10), bright=(0, 1))
def shockwave(n, rng, size=3.0, bright=0.4):
    s = size ** 0.5

    def front(c, t):
        f0 = 80 / size ** 0.2 + (700 + 4200 * bright) * np.exp(-t / (0.16 * s))
        e = np.minimum(1, t / (0.018 * s)) * (np.exp(-t / (0.17 * s)) + 0.12 * np.exp(-t / (0.7 * s)))
        return e * (c / f0) ** 0.8 / (1 + (c / f0) ** 2.4)
    x = air.living(n, rng, front, 0.85, 0.8, 220, 3)
    t = np.arange(n)
    back = t - RATE * (0.0006 + 0.011 * (1 - np.exp(-t / RATE / (0.4 * s))))  # it meets its own echo off the ground, later and later as it leaves
    for c in (0, 1):
        x[:, c] += 0.6 * np.interp(back, t, x[:, c], left=0)
    return air.steepen(even(x), 0.5, 3)


# --- breaking ----------------------------------------------------------------------------------------------------------------------------
def pieces(rng, material: str, kinds: int, low: float, high: float, hard: float, ring: float = 1.0, secs: float = 0.6) -> list:
    """A handful of different fragments to scatter."""
    return [(z := float(rng.uniform(0, 1) ** 1.6 * (high - low) + low), hit(samples(min(secs, 0.12 + MATERIALS[material]["ring"] * ring * 1.3 * z ** 0.4)), rng, material, z, hard * rng.uniform(0.6, 1), ring, loose=True)) for _ in range(kinds)]


def _stuff(material: str) -> str:
    return MATERIALS[material].get("stuff", {"flesh": "bone", "cloth": "bamboo", "grass": "bamboo"}.get(material, "dirt"))


FLOOR = {"wood": "wood", "metal": "concrete", "steel": "concrete", "armor": "concrete", "dirt": "dirt", "mud": "dirt", "sand": "dirt", "snow": "dirt", "ice": "ice"}


SLIDE = 0.2  # how much of a rockfall is grit running, next to stones landing


def _thrown(n, rng, material, size, count, power, late=0.03, height=0.5, drop=False, ring=1.0, weight=1.0, near=3.0):
    stuff = _stuff(material)
    big = {"glass": 0.14, "crystal": 0.12, "ice": 0.3, "metal": 0.35, "steel": 0.35, "armor": 0.35, "bone": 0.16, "plastic": 0.15}.get(material, 0.42) * size ** 0.5
    d = breakage.sizes(rng, int(count), 0.02 if stuff not in ("glass", "crystal") else 0.007, big, 1.3)
    h = breakage.fall(rng, d, bodies.STUFF[stuff]["rho"], n / RATE - 0.05, power, height=height, start=late, near=near, drop=drop, wide=0.6 + 0.25 * size ** 0.5)
    return breakage.patter(n, rng, h, d, stuff, FLOOR.get(material, "stone"), near, (7.0 if stuff in ("metal", "steel", "armor") else 1.6) / ring, None, weight)  # loose metal on a floor lies dead: it clatters, it does not chime


@source("breaking", "something brittle bursts and its pieces rain down", ("Shatter", "Glass", "Breaking", "Smash, crash", "Chink, clink", "Crushing"), 1.8, material=["glass", "crystal", "ice", "stone", "wood", "bone", "metal", "steel", "concrete", "plastic"], size=(0.2, 10), count=(5, 1500), hard=(0, 1), ring=(0.1, 4))
def shatter(n, rng, material="glass", size=1.5, count=None, hard=0.85, ring=1.0):
    s, stuff = size ** 0.5, _stuff(material)
    at, big = breakage.avalanche(rng, min(n / RATE, 0.5 * s), 0.0, after=6500 * (0.5 + hard), p=1.9)
    big = big * np.exp(-at / (0.09 * s))
    x = even(breakage.cracks(n, rng, at, big, stuff, 0.3 * s, 1.8 / ring)) * 1.1
    x += 0.4 * hard * even(discharge.blast(n, rng, 0.35 * size, hard))
    fall = _thrown(n, rng, material, size, min(count or 240 * s, 900), 2.6 + 1.6 * hard, 0.05 * s, 0.9 * s, ring=ring, weight=0.35 if stuff in ("glass", "crystal") else 0.8)
    return soft(x + 0.55 * even(fall), 0.5)


@source("breaking", "stones falling, tumbling and settling; also debris, coins, bones or planks", ("Crushing", "Breaking", "Crack", "Crackle", "Smash, crash", "Clatter", "Rattle", "Coin (dropping)", "Crunch"), 2.5, material=list(MATERIALS), size=(0.1, 10), rate=(0, 400), hard=(0, 1), lumps=(0, 1))
def rubble(n, rng, material="stone", size=1.5, rate=None, hard=0.6, lumps=0.0):
    """Every piece is thrown, falls, bounces and comes to rest; rate, if given, is how many come loose each second. `lumps`: 0 many
    chips and few rocks, 1 mostly rocks, each heard landing and bouncing by itself."""
    secs, s = n / RATE, size ** 0.5
    if rate is None:
        x = _thrown(n, rng, material, size, min(400, 65 * s), 2.5 + 3 * hard, 0.12 * s, 0.6 * s)
    else:
        x, stuff = np.zeros((n, 2)), _stuff(material)
        when = scatter(rng, secs, rate if isinstance(rate, (list, tuple)) else [[0, rate], [secs, rate]])[:1500]
        when = when if len(when) else np.array([0.0])  # at least one always comes loose
        d = breakage.sizes(rng, len(when), 0.014 + 0.03 * lumps, 0.4 * s, 2.1 - 1.3 * lumps)
        h = breakage.fall(rng, d, bodies.STUFF[stuff]["rho"], secs, 1.2 + 1.5 * hard, height=0.5 * s, start=0.0001, drop=False)  # each comes loose by itself, far enough up to be heard bouncing
        x = breakage.patter(n, rng, h._replace(at=h.at + when[h.piece.astype(int)]), d, stuff, FLOOR.get(material, "stone"), damp=7.0 if stuff in ("metal", "steel", "armor") else 1.6)
    if material in ("stone", "concrete", "dirt"):  # and the grit that runs after them
        e = np.sqrt(np.maximum(uniform_filter1d((x ** 2).sum(1), samples(0.07)), 0))
        x = even(x) + SLIDE * even(breakage.grind(n, rng, "stone", 0.3 * s, 0.05 + 2.2 * (e / max(e.max(), 1e-9)) ** 0.8))
    return x


@source("breaking", "the ground or a wall giving way: ticks that crowd together, the break, slips that die away", ("Crack", "Breaking", "Crackle", "Crushing", "Wood"), 1.5, material=["stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal"], size=(0.2, 10), rate=(0, 200), rough=(0, 1))
def fracture(n, rng, material="stone", size=2.0, rate=None, rough=0.6):
    secs, s, stuff = n / RATE, size ** 0.5, _stuff(material)
    if rate is None:
        at, big = breakage.avalanche(rng, secs, 0.36 * secs, 700, 2600)
    else:
        at = scatter(rng, secs, [[p[0], p[1] * 7, *p[2:]] for p in rate] if isinstance(rate, (list, tuple)) else rate * 7)
        big = np.minimum(0.2 * (1 - rng.random(len(at))) ** (-1 / 1.5), 5)
        at = np.sort(at + 0.05 * wander(len(at), rng, 200) if len(at) > 8 else at)
    x = breakage.cracks(n, rng, at, big, stuff, 0.45 * s, 1.6)
    if not np.abs(x).max() > 0:
        return x + 1e-9
    e = np.sqrt(np.maximum(uniform_filter1d((x ** 2).sum(1), samples(0.05)), 0))
    e = (e / max(e.max(), 1e-9)) ** 0.7
    drag = breakage.grind(n, rng, stuff, 0.9 * s, 0.05 + 1.2 * e, 1.0)  # the two faces of the crack sliding over each other
    x = even(x) + 0.55 * rough * even(drag)
    if stuff not in ("glass", "crystal"):
        jolts = [(float(a), 260 * size * g, g) for a, g in zip(at, big) if g > 1.3][:60]
        if jolts:
            x += 0.5 * min(1.3, s * 0.6) * even(bodies.ground(n, jolts))[:, None]
    return soft(x, 0.4)


@source("breaking", "cloth, paper or space itself being ripped", ("Tearing", "Zipper (clothing)", "Crumpling, crinkling"), 0.8, material=["cloth", "paper", "space"], size=(0.2, 8), speed=(0.2, 6), rough=(0, 1))
def tear(n, rng, material="cloth", size=1.0, speed=1.5, rough=0.6):
    """Threads letting go one by one: uneven little snaps, quick at first, over fibres that crackle. Any hiss in between turns it into water."""
    t, u = times(n), np.linspace(0, 1, n)
    e = np.minimum(1, t / 0.016) * np.minimum(1, (t[-1] - t) / 0.04 + 0.001) * (0.15 + 0.85 * u ** 0.7)
    if material == "space":  # it splits instead of ripping: tones slide apart, air rushes through the gap, and nothing in it is even. Even snaps this low are a rude noise
        def seam():
            snap = (rng.random(n) < (50 * speed * (1 - u) + 17 * speed * u) / size ** 0.2 * np.clip(1 + 0.7 * wander(n, rng, 12), 0.05, 3) / RATE) * rng.uniform(0.15, 1, n) ** 2
            g = lfilter([1], [1, -math.exp(-1 / (0.002 * RATE))], snap) * rng.standard_normal(n)
            return cut(g, "band", np.clip(2600 / size ** 0.12 * (0.6 + 0.9 * u), 200, 15000), 1.4) + 0.04 * cut(g, "high", 6000)
        y = wide(seam)
        y = y / max(np.abs(y).max(), 1e-9)
        apart = sum(np.sin(TAU * np.cumsum(hz / size ** 0.3 * 2 ** (d * u ** 1.5)) / RATE + rng.uniform(0, 6)) for hz, d in ((310, 1.2), (327, -1.1), (505, 1.6), (535, -1.4), (820, 0.9), (860, -1.0))) / 6
        air = wide(lambda: cut(noise(n, rng, -2), "band", 300 + 3400 * u ** 1.6, 1.1))
        low = cut(noise(n, rng, -4), "low", 130)
        y += 0.35 * min(1.0, 0.6 / t[-1]) * (apart * (1 - 0.7 * rough * np.abs(wander(n, rng, 40))))[:, None] + 0.6 * air / max(np.abs(air).max(), 1e-9) + (0.5 * low / max(np.abs(low).max(), 1e-9))[:, None]
        y = y * (e * np.minimum(1, (1 - u) / 0.35) ** 1.5)[:, None]  # it closes again: a rip that stops at its loudest is a zip
        return soft(y / max(np.abs(y).max(), 1e-9), 1.6)
    f = {"cloth": 365, "paper": 480}[material] * (speed / 1.5) ** 0.6 / size ** 0.2 * (1 - 0.5 * u) * 2 ** (0.76 * (0.5 + 0.8 * rough) * wander(n, rng, 31))
    ticks = np.maximum(0, np.diff(np.floor(np.cumsum(f) / RATE), prepend=0)) * rng.uniform(0.1, 1, n) ** 3.6
    centre = np.clip({"cloth": 4100, "paper": 5200}[material] / size ** 0.12 * (1 + 0.6 * u), 200, 15000)

    def side():
        g = lfilter([1], [1, -math.exp(-1 / (0.0015 * RATE))], ticks) * rng.standard_normal(n)
        return cut(g, "band", centre, 1.94) + 0.04 * cut(g, "high", 6000)
    y = wide(side) * e[:, None]
    return soft(y / max(np.abs(y).max(), 1e-9), 1.22)


# --- moving air -----------------------------------------------------------------------------------------------------------------------------
@source("air", "something passes through the air: a swing, a throw, a dash", ("Whoosh, swoosh, swish", "Wind", "Whip", "Arrow"), 0.6, size=(0.1, 10), speed=(0.2, 8), peak=(0.05, 0.95), edge=(0, 1), rough=(0, 1))
def whoosh(n, rng, size=1.0, speed=1.5, peak=0.5, edge=0.25, rough=0.2):
    """An edge sheds whirls that sing, a bulk shoves air aside, cloth snaps along. `edge` says how much of each."""
    side, t = int(rng.choice((-1, 1))), times(n)
    secs = max(t[-1], 1e-6)
    out = np.zeros((n, 2))
    if edge > 0.04:
        thin = 0.0045 + 0.022 * (1 - edge) ** 2 * size ** 0.4
        out += (0.5 + 1.0 * edge) * even(air.swing(n, rng, 0.62 * size ** 0.55, thin, 15 + 13 * speed ** 0.9, peak, 1.5 + 0.7 * speed ** 0.4, 1.2 + 0.25 * size ** 0.5, 0.03 * size ** 0.5, 0.35 + 0.6 * edge, side))
    a = np.where(t / secs < peak, np.sin(np.clip(t / secs / peak, 0, 1) * math.pi / 2) ** 2.4, np.cos(np.clip((t / secs - peak) / (1 - peak), 0, 1) * math.pi / 2) ** 1.8)

    def bulk(c, tt):  # a body of air shoved aside: its pitch is its speed over its width
        v = np.interp(tt, t, a)
        f0 = 60 + 330 * speed ** 0.75 / size ** 0.42 * (0.25 + 1.1 * v)
        return v ** 1.5 * ((c / f0) ** 0.8 / (1 + (c / f0) ** 2.3) + 0.09 * speed ** 0.3 * v * (c / (f0 * 7)) ** 0.7 / (1 + (c / (f0 * 7)) ** 2.6))
    x = air.living(n, rng, bulk, 0.55 + 0.7 * rough, 0.7, 240, 3)
    p = (0.8 * side * np.tanh((t / secs - peak) * 4) + 1) * math.pi / 4  # it crosses in front of you
    out += (1.1 - 1.0 * edge ** 0.45) * even(x * np.stack([np.cos(p), np.sin(p)], 1))
    if rough > 0.5:
        out += 0.5 * rough * even(flesh.flutter(n, rng, peak, speed, size))
    return out


@source("air", "a weapon swung hard past you: the shove, the torn middle and the thin edge climb and fall as one", ("Whoosh, swoosh, swish", "Arrow", "Whip", "Sound effect"), 0.55, size=(0.3, 12), speed=(0.4, 6), peak=(0.05, 0.95), edge=(0, 1))
def swipe(n, rng, size=1.5, speed=2.6, peak=0.33, edge=0.6):
    """What makes it a swing and not a gust: every part of the air rides on one curve, the speed of the blade. It climbs in pitch and level
    together, is fullest for an instant, and is gone. The low part lags, because more air has to get moving."""
    side, t = int(rng.choice((-1, 1))), times(n)
    top, quick = peak * t[-1], (2.6 / speed) ** 0.75 * size ** 0.12
    up, down = 0.075 * quick, 0.11 * quick
    big = (1.5 / size) ** 0.35

    def going(tt, late):
        d = np.asarray(tt) - late - top
        return np.where(d < 0, np.exp(-(d / up) ** 2), np.exp(-(np.abs(d) / down) ** 1.5))
    # low, high, width in octaves, how steeply its level follows the speed, how much, how late it is
    parts = ((68, 300, 0.6, 1.3, 1.75, 0.014), (170, 1250, 0.4, 1.5, 1.15, 0.006), (420, 3300, 0.33, 1.7, 0.95, 0.0), (1000, 7200, 0.4, 2.1, 0.35 + 0.5 * edge, -0.004))
    out = np.zeros((n, 2))
    for low, high, wide_, steep, much, late in parts:
        def shape(c, tt, low=low * big, high=high * big ** 0.6, wide_=wide_, steep=steep, late=late):
            v = going(tt, late)
            return v ** steep * np.exp(-0.5 * (np.log2(c / (low * (high / low) ** v)) / wide_) ** 2)
        x = even(air.living(n, rng, shape, 0.35 if low < 100 else 0.6, 0.6, 240, 6))
        p = ((0.25 if low < 100 else 0.75) * side * np.tanh((t - top) / (1.2 * down)) + 1) * math.pi / 4
        out += much * x * np.stack([np.cos(p), np.sin(p)], 1) * math.sqrt(2)
    return soft(even(out), 1.0 + 0.5 * edge)


@source("air", "the steel of a swung blade: it lights up from low to high as it passes, hangs, and settles", ("Clang", "Chink, clink", "Scrape", "Ding", "Whoosh, swoosh, swish"), 1.1, size=(0.3, 12), ring=(0.1, 5), peak=(0.02, 0.9))
def shing(n, rng, size=1.5, ring=1.0, peak=0.14):
    """Not a bell and not two clean notes: air brushes a whole edge, so dozens of its own tones wake, one after the other, close together."""
    t = times(n)
    top = peak * t[-1]
    b = grown(bodies.plate(0.86, 0.036, 0.0058, "steel", taper=0.5, sharp=0.8, held=0.35, orders=(34, 5), keep=150), size ** 0.35)
    own = np.concatenate([b.hz, b.hz * 1.037, b.hz * 0.971])  # flat, back and edge of one blade are not equally thick
    own = np.sort(own[(own > 2000) & (own < 11000)])
    own = own[np.linspace(0, len(own) - 1, min(len(own), 54)).astype(int)]
    brush = noise(n, rng, 0) * (0.35 * np.exp(-((t - 0.6 * top) / max(0.45 * top, 0.02)) ** 2) + np.where(t < top, np.exp(-((t - top) / 0.014) ** 2), np.exp(-(t - top) / 0.035)) + 0.07 * np.exp(-((t - top) / 0.3) ** 2))  # and the air goes on brushing it a while: that keeps it from being a bell
    out = np.zeros((n, 2))
    climb = np.clip(t / (top + 0.1), 0, 1)
    for hz in own:  # each of its tones, lit when the brush gets to it
        f = hz * (1 + 0.018 * np.exp(-np.maximum(t - top, 0) / 0.1))  # it was bent by the swing and straightens
        tau = 0.27 * ring * (2300 / hz) ** 0.55 * rng.uniform(0.6, 1.3)
        lit = np.exp(-((np.log2(hz / 1900) / 2.6 - climb) / 0.5) ** 2)
        turn = np.exp(1j * TAU * np.cumsum(f) / RATE)
        env = lfilter([1], [1, -math.exp(-1 / (tau * RATE))], brush * np.conj(turn) * (0.3 + 0.7 * lit))
        y = np.real(env * turn) * min(1, (5200 / hz) ** 0.7) * rng.uniform(0.5, 1) / tau ** 0.5
        p = (rng.uniform(-0.75, 0.75) + 1) * math.pi / 4
        out += y[:, None] * np.array([math.cos(p), math.sin(p)])
    return out * np.minimum(1, (t[-1] - t) / 0.08)[:, None]


@source("air", "a cut that stays in the air: an energy slash that hangs, burns down and lets go", ("Whoosh, swoosh, swish", "Arrow", "Sound effect", "Whip"), 1.1, size=(0.3, 12), ring=(0, 3), turn=(-2, 2))
def crescent(n, rng, size=4.0, ring=1.0, turn=-0.23):
    """Air that rushes through a gap and falls from bright to dark, with metal in it that is more breath than tone. A chord held this long is a car horn."""
    t, u, z = times(n), np.linspace(0, 1, n), (size / 4) ** 0.25
    hold = 0.24 * t[-1]
    e = np.minimum(1, t / 0.006) * np.where(t < hold, 1, np.exp(-(t - hold) * 5.6 / t[-1])) * np.clip((t[-1] - t) / min(0.08, 0.2 * t[-1]), 0, 1)
    air = wide(lambda: cut(noise(n, rng, -1), "band", 6556 / z * 0.07 ** (u ** 0.7), 2.48))
    back = np.arange(n) - 0.000887 * RATE * 3.85 ** u  # the same air a moment later, a moment that grows: it bends as it passes
    air += 0.585 * np.stack([np.interp(back, np.arange(n), air[:, c], left=0) for c in (0, 1)], 1)
    f0, s = 637 / z * 2 ** (turn * u) * (1 + 0.004 * wander(n, rng, 7)), np.zeros(n)
    for r, a in zip((1, 1.51, 2.32, 3.14, 4.21, 5.4), (1, 0.8, 0.7, 0.5, 0.35, 0.25)):
        f = f0 * r * (1 + 0.003 * rng.standard_normal())
        s += a * (0.06 * np.sin(TAU * (np.cumsum(f) / RATE + rng.random())) + 5.65 * cut(noise(n, rng), "band", np.minimum(f, 15000), 30))
    s *= 1 - 0.45 * (0.5 + 0.5 * np.sin(TAU * 34 * t + 2 * wander(n, rng, 3)))
    low = cut(noise(n, rng, -5), "low", 170 / z)
    x = air / max(air.std(), 1e-9) + (0.633 * ring * s / max(s.std(), 1e-9) + 1.1 * z * low / max(low.std(), 1e-9))[:, None]
    return soft(x * e[:, None] * 0.3, 1.2)


@source("air", "a blade: the metal sings as it is drawn, swung or stopped", ("Scrape", "Clang", "Chink, clink", "Ding", "Whoosh, swoosh, swish", "Cutlery, silverware", "Tuning fork"), 1.4, size=(0.3, 12), hard=(0, 1), ring=(0.1, 5), speed=(0.2, 6))
def blade(n, rng, size=1.0, hard=0.7, ring=1.0, speed=1.0):
    """A real blade: long, thin, tapered, ground to an edge and held in a hand. It leaves the sheath grating, and what rings on is its own metal."""
    k = min(n, samples(0.16 * size ** 0.4 / speed ** 0.5))
    b = grown(bodies.plate(0.74, 0.031, 0.0062, "steel", taper=0.55, sharp=0.75, held=0.6, orders=(30, 4), keep=100), size ** 0.6)
    u = np.linspace(0, 1, k)
    teeth = np.zeros(n)
    rate = (1500 + 5200 * u ** 1.5) * np.exp(np.clip(0.9 * air.gusts(k, rng, 20, 400), -3, 1.5))
    teeth[:k] = (rng.random(k) < rate / RATE) * np.minimum((1 - rng.random(k)) ** (-1 / 2.0), 9) * rng.choice((-1.0, 1.0), k) * u ** 0.6
    teeth[k - 1] += 9 * hard  # the tip leaves the mouth of the sheath
    f = np.convolve(teeth, np.sin(np.pi * np.arange(1, 5) / 5) ** 1.5)[:n]
    x = bodies.through(f, b, "steel", int(rng.integers(len(b.spots))), 1.6 / ring, min(3.0, n / RATE))
    y = bodies.through(f, b, "steel", int(rng.integers(len(b.spots))), 2.2 / ring, min(3.0, n / RATE))[:, ::-1]  # two places on it, one nearer each ear
    grate = cut(cut(f, "high", 1800), "low", 13000)
    return even(x + 0.6 * y) + 0.5 * hard * even(grate)[:, None]


@source("air", "wings beating, a cape or a flag", ("Flap", "Bird flight, flapping wings", "Whoosh, swoosh, swish", "Wind"), 2.0, size=(0.3, 10), rate=(0.2, 30))
def flap(n, rng, size=2.0, rate=None):
    out, rate, z = np.zeros((n, 2)), rate or 3.2 / size ** 0.6, (size / 2) ** 0.35
    t = 0.0
    while t < n / RATE:
        k = samples(min(0.72 / rate, 1.5))
        u = np.linspace(0, 1, k)
        e = np.where(u < 0.6, (u / 0.6) ** 2, np.exp(-(u - 0.6) * 15 / z ** 1.5))  # it gathers air on the way down and lets go at once
        torn = np.clip(1 + 0.3 * wander(k, rng, 100 / z), 0, 2.5)  # skin and feathers shake in what they push

        def level(x):
            return x / max(np.abs(x).max(), 1e-9)
        x = level(cut(noise(k, rng, -4.5), "band", (150 + 160 * e) / z, 0.55) * e) * (0.4 + 0.6 * torn)
        x += level(cut(noise(k, rng, -1), "band", 5000 / z ** 0.5, 1.6) * e ** 1.5 * torn)
        place(out, x, t, 0.6 * rng.uniform(0.8, 1), rng.uniform(-0.3, 0.3))
        t += rng.uniform(0.93, 1.07) / rate
    return out


@source("air", "cloth moving: rustle, sleeves, silk unfolding", ("Rustle", "Rustling leaves", "Whoosh, swoosh, swish", "Crumpling, crinkling"), 1.0, size=(0.2, 6), speed=(0.2, 6), peak=(0.05, 0.95), bright=(0, 1))
def cloth(n, rng, size=1.0, speed=1.0, peak=0.4, bright=0.5):
    """Folds, not hiss: the sheet turns over in a handful of uneven flaps. Each one is a rush of fibres brushing past each other, wide
    from low to high, with a slap of air under it; between them it only whispers."""
    secs, t = n / RATE, np.arange(n) / n
    e = np.exp(-((t - peak) / (0.225 / speed ** 0.25)) ** 2)
    flaps, at = [], rng.uniform(0, 0.03)
    while at < secs:
        flaps.append((at, float(e[min(int(at * RATE), n - 1)]) ** 1.3 * rng.lognormal(0, 0.35), 0.045 * size ** 0.35 * rng.uniform(0.6, 1.7)))
        at += rng.gamma(3, 0.026) * size ** 0.4 / speed ** 0.6
    many = np.linspace(0, secs, max(24, int(secs * 160)))
    thick = 0.05 * np.interp(many, t * secs, e)
    for f, g, d in flaps:
        u = many - f
        thick = thick + g * np.clip(u / 0.006 + 1, 0, 1) * np.exp(-np.maximum(u, 0) / d)

    def side():
        x = noise(n, rng, -4.5 + 2.5 * bright)  # threads brushing threads: wide, soft on top, and rougher the faster they go
        x = cut(x, "high", 300) * np.interp(t * secs, many, thick) * (1 + 0.35 * np.clip(wander(n, rng, 90), -2, 2))
        air = np.zeros(n)
        for f, g, d in flaps:
            k = samples(2.2 * d)
            u = np.arange(k) / k
            place(air, cut(noise(k, rng, -3), "band", 230 / size ** 0.3 * rng.uniform(0.7, 1.5), 0.7) * np.sin(np.pi * u ** 0.45) ** 2, max(0.0, f - 0.4 * d), g)
        return x / max(np.abs(x).std() * 6, 1e-9) + 0.75 * air / max(np.abs(air).std() * 6, 1e-9)
    y = wide(side)
    y = soft(y / max(np.abs(y).max(), 1e-9), 0.96)
    y = y * 0.5 / max(loudest(y), 1e-9) + 0.2 * even(flesh.flutter(n, rng, peak, 0.7 * speed ** 0.7, 1.3 * size, 0.1 + 0.5 * bright))
    return np.stack([cut(y[:, c], "high", 210 / size ** 0.3) for c in (0, 1)], 1)  # cloth pushes air about but it cannot thump
