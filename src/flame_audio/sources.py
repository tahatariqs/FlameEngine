"""Sound sources: every kind of sound Flame can make from nothing. This file holds the registry, hits, breaking things and moving air.

A source is one layer's voice, not a finished effect: kit.py stacks them. Each comes out equally loud to the ear, so a layer's gain means
the same thing whatever it plays: 0 is up front, -12 sits behind, -24 is barely there."""
from __future__ import annotations

import difflib
import inspect
import math

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import lfilter

from . import synth as S
from .core import Problem
from .synth import RATE, TAU, bubbles, curve, cut, decay, folds, noise, place, resonate, ringing, samples, scatter, swell, times, tone, wander  # noqa: F401

SOURCES: dict[str, dict] = {}
WORDS = {
    "size": "how big the thing is: 1 is hand to person sized, 3 a car, 6 a house, 10 a mountain", "hard": "how sharp the contact is: 0 a pillow, 1 a hammer on steel",
    "bright": "0 dull and dark, 1 full of high detail", "rough": "0 clean, 1 broken and gravelly", "material": "what it is made of", "speed": "how fast it moves: 1 is a swung arm, 3 a blade, 6 a missile",
    "peak": "where in its length it is loudest, 0 to 1", "pitch": "main pitch in hertz, or a curve", "count": "how many", "rate": "how many a second, or a curve", "power": "how much energy it holds",
    "mood": "its character", "crystal": "0 plain, 1 magical and glassy", "notes": "pitches in hertz to use", "edge": "whistle of a thin edge cutting the air", "scream": "how much shriek is on top of the chest voice",
    "breath": "air in the voice", "who": "who is making it", "say": "what they say: stretch it by repeating letters", "height": "how high the water is thrown, in studs", "open": "how wide the mouth opens",
    "rpm": "engine speed, or a curve", "load": "how hard the engine is pushed", "gust": "how much it comes and goes", "howl": "how much it whistles", "crackle": "snaps and pops on top", "foam": "hiss left behind",
    "ring": "how long it rings, 1 is natural", "turn": "how it bends in pitch", "wet": "how wet the ground is"}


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


# numbers that a source itself follows from moment to moment. Every other number may be a curve too: _moving() takes care of those
LIVE = {
    "rubble": ("rate",), "fracture": ("rate",), "drops": ("rate",), "birds": ("rate",), "sparkle": ("rate",), "throb": ("rate", "bright"), "orbiters": ("rate",), "arc": ("rate",),
    "mains": ("pitch",), "engine": ("rpm", "load"), "motor": ("pitch",), "clockwork": ("rate",), "osc": ("pitch", "rough"), "bell": ("pitch", "ratio", "index"),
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
# modes: pitch of each resonance over the first; hz: first pitch at size 1; ring: seconds to -60 dB of the first; damp: how much
# faster high ones die; dust: noise in the contact; crowd: extra closely packed modes; top: highest pitch the contact excites
MATERIALS = {
    "metal": dict(modes=(1, 1.52, 2.35, 2.76, 3.42, 4.61, 5.40, 6.79, 8.93, 11.3), hz=420, ring=2.6, damp=0.55, dust=0.12, crowd=14, top=14000),
    "steel": dict(modes=(1, 2.76, 5.40, 8.93, 13.34, 18.64), hz=620, ring=3.8, damp=0.5, dust=0.08, crowd=10, top=17000),
    "bell": dict(modes=(0.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.1, 5.33, 6.8), hz=360, ring=7.0, damp=0.75, dust=0.05, crowd=0, top=9000),
    "armor": dict(modes=(1, 1.41, 1.93, 2.45, 3.1, 3.9, 4.7), hz=330, ring=0.55, damp=0.5, dust=0.3, crowd=16, top=9000),
    "glass": dict(modes=(1.7, 2.32, 3.1, 4.25, 5.2, 6.63, 9.38), hz=3000, ring=0.25, damp=0.7, dust=0.85, crowd=24, top=18000),
    "crystal": dict(modes=(1, 2.0, 2.76, 4.07, 5.4, 8.1), hz=1300, ring=2.4, damp=0.6, dust=0.05, crowd=2, top=17000),
    "ice": dict(modes=(1, 1.78, 2.6, 3.9, 5.6, 7.7), hz=950, ring=0.28, damp=0.5, dust=0.4, crowd=8, top=15000),
    "wood": dict(clack=(0.9, 1, 0.7, 0.35), dies=(0.03, 0.028, 0.014, 0.006), hz=430, q=3.5, tone=1.5, ring=0.13, top=6000, damp=0.7, dust=0.25),
    "bamboo": dict(modes=(1, 2.76, 5.1), hz=640, ring=0.12, damp=0.8, dust=0.15, crowd=2, top=7000),
    "stone": dict(clack=(0.5, 1, 1.25, 0.8), dies=(0.011, 0.016, 0.022, 0.012), hz=900, q=2.9, tone=1.2, ring=0.11, top=9000, damp=0.6, dust=0.5),
    "concrete": dict(clack=(0.8, 1, 0.8, 0.5), dies=(0.016, 0.018, 0.016, 0.01), hz=560, q=2.2, tone=0.8, ring=0.09, top=7000, damp=0.6, dust=0.6),
    "bone": dict(clack=(0.4, 1, 1.1, 0.6), dies=(0.012, 0.02, 0.014, 0.006), hz=1150, q=4.0, tone=1.6, ring=0.08, top=9000, damp=0.6, dust=0.3),
    "plastic": dict(modes=(1, 1.9, 3.3, 4.6), hz=520, ring=0.06, damp=0.9, dust=0.3, crowd=4, top=6000),
    "rubber": dict(modes=(1, 1.6), hz=120, ring=0.09, damp=1.2, dust=0.15, crowd=0, top=1100),
    "dirt": dict(modes=(1, 1.7), hz=95, ring=0.05, damp=1.2, dust=1.6, crowd=0, top=1700),
    "mud": dict(modes=(1, 1.5), hz=85, ring=0.07, damp=1.2, dust=1.8, crowd=0, top=1100),
    "sand": dict(modes=(1,), hz=80, ring=0.03, damp=1.2, dust=4.0, crowd=0, top=5200),
    "snow": dict(modes=(1,), hz=90, ring=0.03, damp=1.2, dust=4.0, crowd=0, top=3600),
    "grass": dict(modes=(1,), hz=75, ring=0.03, damp=1.2, dust=3.2, crowd=0, top=6500),
    "cloth": dict(modes=(1,), hz=110, ring=0.03, damp=1.2, dust=2.6, crowd=0, top=3200),
    "flesh": dict(modes=(1, 1.7, 2.6), hz=105, ring=0.07, damp=1.0, dust=0.9, crowd=0, top=2600),
}


def clack(n: int, rng, m: dict, size: float, hard: float, ring: float) -> np.ndarray:
    """Stone, wood and bone do not sing: a contact is a dense burst whose highs die first, over a few short, crooked tones."""
    out, t, base, k = np.zeros(n), times(n), m["hz"] / size ** 0.6 * rng.uniform(0.9, 1.1), size ** 0.4
    for at, g, d in zip((0.5, 1.2, 2.8, 6.5), m["clack"], m["dies"]):
        f = min(base * at * rng.uniform(0.8, 1.25), 15000)
        x = cut(noise(n, rng), "band", f, m["q"])
        out += g * (1 if at < 2 else 0.25 + 1.1 * hard) * x / max(math.sqrt(float((x ** 2).mean())), 1e-9) * np.exp(-t / (d * k * (0.6 + 0.4 * ring)))
    f = base * rng.uniform(0.7, 5, 5)
    out += m["tone"] * ringing(n, f, m["ring"] * ring * k * (f / base) ** -m["damp"], rng.uniform(0.4, 1.2, 5), rng)
    return 0.3 * out * np.minimum(1, t / (0.0004 + 0.003 * (1 - hard)))


FROST = dict(clack=(0.3, 0.8, 1.2, 1.2), dies=(0.008, 0.012, 0.012, 0.008), hz=1500, q=4.0, tone=1.0, ring=0.06, damp=0.4)


def ice(n: int, rng, size: float, hard: float, ring: float) -> np.ndarray:
    """Ice has no note. It cracks, and chips of it skitter like glass; as clean tones it turns into a car horn, a phone or a violin."""
    out = clack(n, rng, FROST, size, hard, ring)
    out /= max(np.abs(out).max(), 1e-9)
    for i in range(3):
        x = hit(min(n, samples(0.6)), rng, "glass", rng.uniform(0.4, 1.2) * size ** 0.3, 0.5 + 0.45 * hard, 1.6 * ring)
        place(out, x / max(np.abs(x).max(), 1e-9), 0 if i == 0 else rng.uniform(0.004, 0.07) * size ** 0.3, rng.uniform(0.3, 0.6))
    return 0.6 * out


def hit(n: int, rng, material: str, size: float = 1.0, hard: float = 0.6, ring: float = 1.0, bend: float = 0.0, loose: bool = False) -> np.ndarray:
    """One contact. The object's pitch falls with its size; a soft contact lasts longer and cannot wake the high resonances."""
    m = MATERIALS[material] | (LOOSE.get(material, {}) if loose else {})
    if material == "ice" and not loose:
        return ice(n, rng, size, hard, ring)
    if "clack" in m:
        return clack(n, rng, m, size, hard, ring)
    base = m["hz"] / size ** 0.85 * rng.uniform(0.94, 1.06)
    ratios = list(m["modes"]) + list(rng.uniform(1.2, m["modes"][-1] * 1.5, m["crowd"]))
    f = base * np.array(ratios) * rng.uniform(0.985, 1.015, len(ratios))
    top = m["top"] * (0.12 + 0.88 * hard) / size ** 0.25
    amps = rng.uniform(0.35, 1, len(f)) / (1 + (f / top) ** 2) / np.sqrt(np.maximum(f / base, 0.5))
    amps[len(m["modes"]):] *= 0.4
    rings = m["ring"] * ring * size ** 0.45 * np.maximum(f / base, 0.4) ** -m["damp"]
    pair = f * (1 + rng.uniform(0.0008, 0.004, len(f)))  # nothing real is perfectly symmetrical: each mode is two, and they beat
    out = ringing(n, np.concatenate([f, pair]), np.concatenate([rings, rings * 0.9]), np.concatenate([amps, amps * 0.6]), rng, bend)
    k = min(n, samples(0.004 + 0.05 * size ** 0.5 * (1 - 0.7 * hard) + 0.02 * min(m["dust"], 2)))
    contact = noise(k, rng, -1.5) * np.exp(-np.arange(k) / k * 5)
    contact = cut(cut(contact, "low", min(top * 1.3, 20000), order=2), "high", min(base * 0.5, 2500))
    out[:k] += contact * m["dust"] * 1.1
    a = max(2, samples(0.0002 + 0.004 * (1 - hard)))
    out[:min(a, n)] *= np.linspace(0, 1, a)[:n]
    return out


# --- hits -------------------------------------------------------------------------------------------------------------------------------
def blast(n, rng, s, bright, attack=0.02):
    """Air set roaring: thick low noise that opens bright and closes slowly. The long middle is what tells a blast from a thud."""
    t = times(n)
    e = np.minimum(1, t / attack) * (0.2 * np.exp(-t / (0.13 * s)) + 0.34 * np.exp(-t / (0.2 * s)) + 0.26 * np.exp(-t / (0.58 * s)))
    f = (250 + 1100 * bright) / s ** 0.4 + (1500 + 7000 * bright) * np.exp(-t / (0.13 * s)) + (700 + 8000 * bright) * np.exp(-t / (0.65 * s))
    air = noise(n, rng, -4.8) * (1 + 0.45 * wander(n, rng, 80)) * (1 + 0.6 * np.abs(wander(n, rng, 180)))
    return cut(air, "low", f) * e


@source("hits", "an explosion's body: pressure front, roaring air, thump", ("Explosion", "Boom", "Eruption", "Burst, pop", "Artillery fire", "Thunder"), 2.8, size=(0.2, 10), hard=(0, 1), bright=(0, 1), rough=(0, 1))
def boom(n, rng, size=2.0, hard=0.7, bright=0.5, rough=0.4):
    s, t = (size / 2) ** 0.4, times(n)
    front = np.zeros(n)
    for i in range(6):  # the blast, then the same blast off the ground and whatever stands around
        place(front, S.pressure_wave(samples(0.15 * s), 0.003 * s * rng.uniform(0.7, 1.6)), 0 if i == 0 else rng.uniform(0.005, 0.12) * s, 1 if i == 0 else rng.uniform(0.2, 0.6))
    f = 38 / s + 125 / s * np.exp(-t / (0.05 * s))
    thump = np.sin(TAU * np.cumsum(f) / RATE) * np.exp(-t / (0.09 * s)) * np.minimum(1, t / 0.002)
    body = wide(lambda: blast(n, rng, s, bright, 0.003 + 0.022 * (1 - hard * 0.5)))
    body = body / max(np.abs(body).max(), 1e-9)
    x = body + (0.5 * hard * front + 0.42 * thump)[:, None]
    return soft(x, 0.4 + 2.2 * rough) if rough else x


@source("hits", "a bass drop under a hit: felt more than heard", ("Boom", "Thump, thud", "Bass drum"), 1.4, size=(0.2, 10), pitch=(20, 400), turn=(0, 3), rough=(0, 1))
def sub(n, rng, size=2.0, pitch=None, turn=1.2, rough=0.4):
    s, t = size ** 0.5, times(n)
    low = pitch or 44 / size ** 0.25
    f = low * (1 + turn * 1.6 * 0.5 ** (t / (0.05 * s)))
    p = TAU * np.cumsum(f) / RATE
    x = np.sin(p) + rough * 0.35 * np.sin(2 * p + 0.4) + rough * 0.22 * np.sin(3 * p)  # the overtones let small speakers suggest it
    return soft(x * np.minimum(1, t / 0.006) * 0.5 ** (t / (0.115 * s)), 1 + 2.5 * rough)


@source("hits", "the first instant of a hit: a snap that cuts through everything", ("Crack", "Gunshot, gunfire", "Explosion", "Whip", "Clapping", "Burst, pop", "Cap gun"), 0.35, size=(0.2, 10), hard=(0, 1), bright=(0, 1))
def crack(n, rng, size=1.0, hard=0.9, bright=0.7):
    s, out = size ** 0.5, np.zeros((n, 2))
    for i in range(1 + int(3 * s)):  # a few splits milliseconds apart sound torn; one alone sounds like a click
        k = samples(0.16 * s)
        t = times(k)
        x = noise(k, rng, -1.0 - 2 * (1 - bright)) * (np.exp(-t / (0.0035 * s)) + 0.16 * np.exp(-t / (0.028 * s)))
        x = cut(cut(x, "low", 4500 + 14000 * bright), "high", 180 / s) + 1.3 * S.pressure_wave(k, 0.0011 * s)
        place(out, x * (0.4 + 0.6 * hard), 0 if i == 0 else rng.uniform(0.001, 0.022) * s, 1 if i == 0 else rng.uniform(0.2, 0.6), 0 if i == 0 else rng.uniform(-0.6, 0.6))
    return soft(out, 2.0)


@source("hits", "one contact with a material: clang, knock, clink, thud", ("Clang", "Thump, thud", "Wood", "Glass", "Knock", "Bell", "Tap", "Ding", "Coin (dropping)"), 1.2, material=list(MATERIALS), size=(0.05, 20), hard=(0, 1), ring=(0.05, 5), turn=(0, 6))
def strike(n, rng, material="metal", size=1.0, hard=0.7, ring=1.0, turn=0.0):
    return hit(n, rng, material, size, hard, ring, turn)


@source("hits", "a fist, a kick, a body: slap, meat and cloth", ("Slap, smack", "Whack, thwack", "Thump, thud", "Smash, crash"), 0.4, power=(0, 3), bright=(0, 1), size=(0.3, 6))
def punch(n, rng, power=1.0, bright=0.5, size=1.0):
    t, s, x = times(n), size ** 0.3, np.zeros(n)

    def bang(f, q, d, at, g, slope=0, rise=0.0005):
        k = n - samples(at)
        if k > 32:
            tk = times(k)
            y = cut(noise(k, rng, slope), "band", f, q) * np.exp(-tk / d) * np.minimum(1, tk / rise)
            place(x, y / max(np.abs(y).max(), 1e-9), at, g)
    skin = 1300 + 1500 * bright
    bang(skin / s, 1.95, 0.032 * s, 0, 0.9)  # skin
    bang(skin * 0.9 / s, 1.95, 0.017 * s, 0.047 * s, 0.22 + 0.1 * power)  # the glove or the cloth folding right after
    bang(170 / s, 1.0, 0.07 * s, 0.002, 0.12 + 0.12 * power, -2, 0.002)  # the chest it lands on
    f = 96 / s * (1 + 1.3 * np.exp(-t / 0.021))
    x += (0.12 + 0.16 * power) * np.sin(TAU * np.cumsum(f) / RATE) * np.exp(-t / (0.032 * s * (1 + 0.3 * power))) * np.minimum(1, t / 0.002)
    for at in np.sort(rng.exponential(0.016, int(2 + 4 * power))):  # knuckles
        place(x, hit(samples(0.05), rng, "bone", 0.6, 0.8), at, (0.15 + 0.25 * power) * rng.uniform(0.3, 1))
    return soft(x / max(np.abs(x).max(), 1e-9), 1.3 + 0.5 * power)


@source("hits", "a shockwave rolling outward: a push of air that opens and passes", ("Boom", "Explosion", "Whoosh, swoosh, swish", "Thunder", "Wind"), 2.0, size=(0.2, 10), bright=(0, 1))
def shockwave(n, rng, size=3.0, bright=0.4):
    s, t = size ** 0.5, times(n)
    e = np.minimum(1, t / (0.02 * s)) * np.exp(-t / (0.25 * s))
    f = 90 + (900 + 5000 * bright) * np.exp(-t / (0.2 * s))

    def side():
        return cut(noise(n, rng, -3.5) * e, "band", f, 0.7) + 0.6 * cut(noise(n, rng, -5) * e, "low", 160)
    x = wide(side)
    comb = samples(0.0021)
    x[comb:] += 0.55 * x[:-comb] * np.exp(-t[comb:] / (0.5 * s))[:, None]  # the front and its echo off the ground, almost together
    return soft(x * 1.6, 1.5)


# --- breaking ----------------------------------------------------------------------------------------------------------------------------
LOOSE = {  # broken off, a thing no longer rings on: short, high and dense, or falling crystal is a glockenspiel
    "crystal": dict(hz=2600, ring=0.3, crowd=16, dust=0.4), "metal": dict(ring=0.2, crowd=45), "steel": dict(ring=0.3, crowd=40), "bell": dict(ring=0.6), "armor": dict(ring=0.2, crowd=36), "ice": dict(hz=2000, ring=0.11, crowd=18, dust=0.8)}


def pieces(rng, material: str, kinds: int, low: float, high: float, hard: float, ring: float = 1.0, secs: float = 0.6) -> list:
    """A handful of different fragments to scatter: making thousands from scratch would add nothing an ear could tell."""
    return [(z := float(rng.uniform(0, 1) ** 1.6 * (high - low) + low), hit(samples(min(secs, 0.12 + MATERIALS[material]["ring"] * ring * 1.3 * z ** 0.4)), rng, material, z, hard * rng.uniform(0.6, 1), ring, loose=True) if material != "ice" or i % 2 else knock(rng, "ice", z, hard)) for i in range(kinds)]


@source("breaking", "something brittle bursts and its pieces rain down", ("Shatter", "Glass", "Breaking", "Smash, crash", "Chink, clink", "Crushing"), 1.8, material=["glass", "crystal", "ice", "stone", "wood", "bone", "metal", "steel", "concrete", "plastic"], size=(0.2, 10), count=(5, 1500), hard=(0, 1), ring=(0.1, 4))
def shatter(n, rng, material="glass", size=1.5, count=None, hard=0.85, ring=1.0):
    s, secs = size ** 0.5, n / RATE
    if material in TUMBLE:  # it bursts, and what is left tumbles
        out = rubble(n, rng, material, size * 0.6, [[0, 60], [min(0.5, secs * 0.2) * s, 40], [secs * 0.8, 6, "exp"], [secs, 0]], hard) * 0.7
        place(out, fracture(min(n, samples(0.35 * s)), rng, material, size, [[0, 160], [0.35 * s, 20, "exp"]], 0.1), 0, 0.8)
        place(out, crack(samples(0.2 * s), rng, size * 0.8, hard, 0.6), 0, 0.9)
        return soft(out, 1.2)
    out = np.zeros((n, 2))
    place(out, crack(samples(0.2 * s), rng, size * 0.8, hard, 0.85 if material in ("glass", "crystal", "ice") else 0.45), 0, 1.0)
    for _ in range(3 + int(3 * s)):  # the big plates give way first
        z = rng.uniform(1.2, 3.2) * s
        place(out, hit(samples(0.5 * s), rng, material, z, hard, ring, loose=True), rng.uniform(0, 0.05) * s, rng.uniform(0.3, 0.7), rng.uniform(-0.7, 0.7))
    bank = pieces(rng, material, 48, 0.25, 1.2, hard, ring)
    count = count or int(220 * s)
    for at in rng.exponential(0.2 * s ** 0.7, count):
        z, x = bank[rng.integers(len(bank))]
        g, gap, t, p = z ** 0.8 * rng.uniform(0.12, 0.5), rng.uniform(0.05, 0.2) * s, float(at), rng.uniform(-1, 1)
        for _ in range(rng.integers(1, 5)):  # each piece lands, bounces and settles
            if t > secs:
                break
            place(out, x, t, g, p)
            g, t, gap = g * rng.uniform(0.35, 0.6), t + gap, gap * rng.uniform(0.45, 0.7)
    hiss = cut(noise(n, rng), "high", 5200 if material in ("glass", "crystal", "ice") else 1800) * np.exp(-times(n) / (0.09 * s))
    return soft(out / max(np.abs(out).max(), 1e-9) + 0.5 * hiss[:, None], 1.3)


TUMBLE = {  # how a loose piece answers when it knocks: pitch, weight of four bands and how fast each dies, dead tones, the ground's thud
    "stone": dict(hz=880, bands=(0.25, 1, 0.7, 0.7), dies=(0.025, 0.032, 0.018, 0.009), tones=0.65, ring=0.11, thud=(0.4, 80, 0.08)),
    "concrete": dict(hz=560, bands=(0.6, 1, 0.8, 0.5), dies=(0.035, 0.032, 0.018, 0.009), tones=0.4, ring=0.08, thud=(0.7, 72, 0.08)),
    "wood": dict(hz=520, bands=(0.8, 1, 0.6, 0.25), dies=(0.04, 0.03, 0.014, 0.006), tones=1.7, ring=0.12, thud=(0.3, 110, 0.05)),
    "ice": dict(hz=1700, bands=(0.2, 1, 1.2, 1), dies=(0.016, 0.022, 0.014, 0.008), tones=1.1, ring=0.06, thud=(0.25, 100, 0.06)),
    "bone": dict(hz=1300, bands=(0.3, 1, 1.1, 0.5), dies=(0.014, 0.022, 0.014, 0.005), tones=1.9, ring=0.09, thud=(0.1, 130, 0.04))}


def knock(rng, material: str, z: float, hard: float) -> np.ndarray:
    """One contact of a loose piece of size z (1 is a fist)."""
    if material not in TUMBLE:
        return hit(samples(min(0.6, 0.12 + MATERIALS[material]["ring"] * 1.3 * z ** 0.4)), rng, material, z, 0.4 + 0.5 * hard, loose=True)
    m = TUMBLE[material]
    n = samples(0.05 + 0.16 * z ** 0.6)
    t, base, x = times(n), m["hz"] / z ** 0.5 * rng.uniform(0.75, 1.3), np.zeros(n)
    for at, g, d in zip((0.45, 1, 2.3, 5), m["bands"], m["dies"]):
        y = cut(noise(n, rng), "band", min(base * at, 14000), 2.9)
        x += g * (hard if at > 3 else 1) * y / max(math.sqrt(float((y ** 2).mean())), 1e-9) * np.exp(-t / (d * z ** 0.4))
    f = base * np.sort(rng.uniform(0.6, 4.5, 7))
    x += m["tones"] * ringing(n, f, m["ring"] * z ** 0.35 * (f / base) ** -0.8, rng.uniform(0.3, 1.1, 7), rng)
    x *= np.minimum(1, t / (0.0004 + 0.0015 * (1 - hard)))
    if z > 0.8:
        g, hz, d = m["thud"]
        x += 2.2 * g * z ** 0.5 * np.sin(TAU * np.cumsum(hz / z ** 0.35 * (1 + 0.6 * np.exp(-t / 0.02))) / RATE) * np.exp(-t / (d * z ** 0.35))
    return x


@source("breaking", "stones falling, tumbling and settling; also debris, coins, bones or planks", ("Crushing", "Breaking", "Crack", "Crackle", "Smash, crash", "Clatter", "Rattle", "Coin (dropping)", "Crunch"), 2.5, material=list(MATERIALS), size=(0.1, 10), rate=(0, 400), hard=(0, 1))
def rubble(n, rng, material="stone", size=1.5, rate=None, hard=0.6):
    """Stones come in rushes, quick at first and thinning out; each one bounces, turns over and rattles to a stop. Evenly scattered knocks would be rain."""
    secs, out, s = n / RATE, np.zeros((n, 2)), size ** 0.45
    bank = [(z, [knock(rng, material, z * s, h * (0.5 + 0.8 * hard)) for h in (1.0, 0.6, 0.3)])
            for z in [*rng.uniform(1.4, 4.2, 9), *np.clip(0.2 * (1 - rng.random(38)) ** (-1 / 1.7), 0.18, 1.4)]]
    dens = curve(rate, n) if isinstance(rate, (list, tuple)) else np.full(n, 1.0 if rate is None else rate / 34)
    dens = dens / 34 if isinstance(rate, (list, tuple)) else dens  # 34 stones a second is the busiest it gets by itself
    t = 0.0
    while t < secs:
        d = float(dens[min(int(t * RATE), n - 1)]) * (1 if rate is not None else max(0.15, 1 - 0.85 * t / secs))
        if d > 0.02:
            gaps = rng.exponential(0.05 * s ** 0.5 / min(1.6, max(0.35, d)), max(1, round(rng.integers(4, 24) * min(d, 1.6) / s ** 0.4)))  # the bigger they are, the fewer
            for i, at in enumerate(t + np.cumsum(gaps)):
                _tumble(out, rng, bank, at, i == 0 and rng.random() < 0.75 or rng.random() < 0.05 * s, secs)
        t += rng.uniform(0.25, 0.75) * (1 + t / secs) / max(0.5, min(1.5, d))
    out /= max(np.abs(out).max(), 1e-9)
    # gravel that runs after the stones, never a steady hiss
    e = np.sqrt(np.maximum(uniform_filter1d((out ** 2).sum(1), samples(0.05)), 0))
    grit, k = np.zeros((n, 2)), samples(0.012)
    for at in scatter(rng, secs, 60 * min(2, s)):
        place(grit, cut(noise(k, rng), "band", rng.uniform(1400, 5200), 1.2) * np.exp(-times(k) / 0.0025), at, rng.uniform(0.2, 1), rng.uniform(-0.9, 0.9))
    e = (e / max(e.max(), 1e-9))[:, None]
    out += 0.9 * grit * e ** 0.7
    if material in ("stone", "concrete", "dirt"):  # and the big ones thud
        thuds, at, k = np.zeros((n, 2)), 0.02, samples(0.45)
        swing = np.sin(TAU * np.cumsum(62 * (1 + 0.9 * np.exp(-times(k) / 0.05))) / RATE) * np.exp(-times(k) / 0.09)
        while at < secs - 0.15:
            d = hit(k, rng, "dirt", rng.uniform(1.7, 5.2) * size, 0.2, 0.5)
            place(thuds, d / max(np.abs(d).max(), 1e-9) + 0.25 * swing, at, rng.uniform(0.4, 1) * float(dens[min(int(at * RATE), n - 1)] ** 0.5 if rate is not None else 1 - 0.5 * at / secs), rng.uniform(-0.7, 0.7))
            at += rng.uniform(0.12, 0.5) * s ** 0.5
        out = _dragged(out, n, rng, 3 + size * 1.3, 0.8) + 0.5 * min(1.0, size / 1.2) * np.minimum(1.2, thuds)
    return soft(out, 0.95)


def _dragged(out, n, rng, size, much):
    """Stones drag over one another as they go. Without that, bare knocks in the open are gunfire."""
    from .nature import scrape
    drag = scrape(n, rng, "stone", size, 0.8, 0.8)
    drag = drag if drag.ndim == 2 else np.stack([drag, drag], 1)
    e = np.sqrt(np.maximum(uniform_filter1d((out ** 2).sum(1), samples(0.12)), 0))
    return 0.7 * out / max(np.abs(out).max(), 1e-9) + much * drag / max(np.abs(drag).max(), 1e-9) * ((e / max(e.max(), 1e-9)) ** 0.7)[:, None]


def _tumble(out, rng, bank, at, heavy, secs):
    z, takes = bank[rng.integers(0, 9) if heavy else rng.integers(9, len(bank))]
    g, p, t, gap = z ** 0.45 * rng.uniform(0.3, 1) * (1 - 0.4 * min(at / secs, 1)), rng.uniform(-0.9, 0.9), float(at), rng.uniform(0.07, 0.22) * z ** 0.3
    for b in range(rng.integers(2, 6)):
        if t > secs:
            return
        for j in range(rng.integers(1, 4)):  # corner, edge, face: never one clean knock
            place(out, takes[min(b + (j > 0), 2)], t + j * rng.uniform(0.006, 0.03) * z ** 0.4, g * (1 if j == 0 else rng.uniform(0.2, 0.7)), p)
        t, gap, g, p = t + gap, gap * rng.uniform(0.55, 0.85), g * rng.uniform(0.4, 0.72), float(np.clip(p + rng.normal(0, 0.12), -0.95, 0.95))


@source("breaking", "the ground or a wall giving way: creaks, snaps, a running crack", ("Crack", "Breaking", "Crackle", "Crushing", "Wood"), 1.5, material=["stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal"], size=(0.2, 10), rate=(0, 200), rough=(0, 1))
def fracture(n, rng, material="stone", size=2.0, rate=None, rough=0.6):
    secs, s, out = n / RATE, size ** 0.5, np.zeros((n, 2))
    rate = rate if rate is not None else [[0, 30], [secs * 0.3, 60], [secs, 3, "exp"]]
    if material == "wood":  # wood does not run like a crack in stone, it splinters piece by piece and creaks as it lets go
        often = curve(rate, n) * 1.25
        out = rubble(n, rng, "wood", size * 0.5, [[float(a / RATE), float(often[a])] for a in np.linspace(0, n - 1, 40).astype(int)], 0.9)
        f = 75 / s * (1 + 0.5 * wander(n, rng, 5)) * 2 ** (1.4 * wander(n, rng, 2.5))
        creak = resonate(np.maximum(0, np.diff(np.floor(np.cumsum(f) / RATE), prepend=0)) * rng.uniform(0.4, 1, n), np.array([233, 415, 660, 1120, 1900, 2700]) / s ** 0.6, [0.05, 0.04, 0.03, 0.02, 0.012, 0.008], [0.6, 0.9, 1, 0.8, 0.6, 0.4])
        return soft(out / max(np.abs(out).max(), 1e-9) + 0.5 * rough * (creak / max(np.abs(creak).max(), 1e-9) * swell(n, 0.35, 0.6))[:, None], 1.3)
    bank = [(z, knock(rng, "ice" if material in ("crystal", "glass") and rng.random() < 0.6 else material, z * s ** 0.6 * (0.6 if material in ("stone", "concrete", "wood") else 1), 1.0)) for z in np.clip(0.22 * (1 - rng.random(40)) ** (-1 / 1.6), 0.2, 2.6)]
    walk, last = 0.0, -1.0
    for at in scatter(rng, secs, rate):
        if at - last > 0.004:  # one split runs into the next, and the crack travels
            walk = float(np.clip(walk + rng.normal(0, 0.25), -0.9, 0.9))
        z, x = bank[rng.integers(len(bank))]
        for j in range(rng.integers(1, 5)):  # every split a different piece: the same one twice in 10 ms is a note
            place(out, x, at + j * rng.uniform(0.003, 0.018), (0.25 + 0.5 * z) * rng.uniform(0.3, 1) * 0.7 ** j, walk + rng.uniform(-0.3, 0.3))
            z, x = bank[rng.integers(len(bank))]
        last = at
    out /= max(np.abs(out).max(), 1e-9)
    # splinters: without this fine crackle between the big ones, a running crack is a machine gun
    brittle, fine = material in ("ice", "glass", "crystal"), np.zeros((n, 2))
    small = [knock(rng, material, rng.uniform(0.05, 0.16), 1.0) for _ in range(30)]
    often = curve(rate, n)
    grid = np.linspace(0, n - 1, 40).astype(int)
    for at in scatter(rng, secs, [[float(a / RATE), float(often[a]) * (4.3 if brittle else 8.3)] for a in grid]):
        place(fine, small[rng.integers(30)], at, rng.uniform(0.1, 1) ** 2, rng.uniform(-0.9, 0.9))
    out += (0.5 if brittle else 1.0) * fine / max(np.abs(fine).max(), 1e-9)
    if material in ("stone", "concrete"):
        out = _dragged(out, n, rng, 4 + size, 0.3)
    # slow groan: surfaces stick, then slip, faster and slower
    f = 34 / s * (1 + 0.6 * wander(n, rng, 5)) * 2 ** (1.2 * wander(n, rng, 2))
    groan = resonate(np.maximum(0, np.diff(np.floor(np.cumsum(f) / RATE), prepend=0)) * rng.uniform(0.4, 1, n), np.array([140, 233, 415, 660, 1120]) / s ** 0.5, [0.09, 0.07, 0.05, 0.04, 0.02], [1, 0.9, 0.7, 0.5, 0.3])
    groan /= max(np.abs(groan).max(), 1e-9)
    return soft(out + rough * 0.1 * (groan * swell(n, 0.4, 0.5))[:, None], 1.7)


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
        y = y * e[:, None]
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
    a = swell(n, peak, 2.2)
    centre = 620 * speed ** 0.7 / size ** 0.45 * (0.35 + 1.25 * a ** 0.8)
    flutter = 1 + rough * 0.7 * wander(n, rng, 45)

    def side():
        air = cut(noise(n, rng, -2.5), "band", centre, 0.8) * 1.6
        sheen = cut(noise(n, rng, -1), "band", np.minimum(centre * 3.1, 14000), 1.4) * 0.5 * a
        return (air + sheen) * flutter
    x = wide(side) * a[:, None]
    low = cut(noise(n, rng, -5), "low", 170 / size ** 0.3) * a ** 1.5 * min(size, 4) * 0.35
    f = centre * 1.9 * (1 + 0.02 * wander(n, rng, 9))
    whistle = (cut(noise(n, rng), "band", f, 28) * 5 + 0.25 * np.sin(TAU * np.cumsum(f) / RATE)) * a ** 2 * edge
    p = (np.linspace(-0.75, 0.75, n) * rng.choice([-1, 1]) + 1) * math.pi / 4
    return (x + (low + whistle)[:, None]) * np.stack([np.cos(p), np.sin(p)], 1) * 1.3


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
    k = min(n, samples(0.16 * size ** 0.4 / speed ** 0.5))
    u = np.linspace(0, 1, k)
    scrape = cut(noise(k, rng, 1.5), "band", 2600 + 6500 * u, 0.9) * (u ** 0.7) * (1 - np.clip((u - 0.92) / 0.08, 0, 1)) * (0.6 + 0.4 * np.abs(wander(k, rng, 180)))
    drive = np.zeros(n)
    drive[:k] = scrape
    base = 900 / size ** 0.55
    r = np.concatenate([np.array([1, 2.76, 5.40, 8.93, 13.3]), rng.uniform(1.5, 13, 26)])
    f = base * r * rng.uniform(0.99, 1.01, len(r))
    f = np.concatenate([f, f * (1 + rng.uniform(0.001, 0.004, len(f)))])
    rings = 1.9 * ring * size ** 0.35 * (f / base) ** -0.45
    amp = (0.25 + 0.75 * np.exp(-((np.log2(f / 5200)) / 1.5) ** 2)) * rng.uniform(0.3, 1, len(f))
    left, right = (resonate(drive, f[i::2], rings[i::2], amp[i::2]) for i in (0, 1))
    x = np.stack([left + 0.6 * right, right + 0.6 * left], 1)
    x /= max(np.abs(x).max(), 1e-9)
    x[:k] += scrape[:, None] / max(np.abs(scrape).max(), 1e-9) * 0.5 * hard
    return x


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
    """Fibre over fibre: a thousand tiny brushes a second, thickest when the sheet is fullest, over the soft push of the air under it."""
    secs, t = n / RATE, np.arange(n) / n
    e = np.exp(-((t - peak) / (0.225 / speed ** 0.25)) ** 2)
    brush = []
    for _ in range(24):
        k = samples(0.0265 * rng.uniform(0.4, 2.5))
        u = np.arange(k) / k
        brush.append(cut(noise(k, rng), "band", min(15000, (4400 + 5100 * bright) / size ** 0.12 * 2 ** rng.normal(0, 0.14)), 2.2) * np.minimum(1, u / 0.14) * np.exp(-3 * u))

    def side():
        air = cut(noise(n, rng, -3), "band", 150 / size ** 0.2 * (1 + 0.83 * e), 0.6) * e * (0.84 + 0.16 * wander(n, rng, 9.5 * speed))
        many = np.linspace(0, secs, 60)
        thick = e[np.minimum((many * RATE).astype(int), n - 1)] * np.clip(1 + 0.17 * wander(60, rng, RATE / 10), 0.2, 2)
        x = np.zeros(n)
        for at in scatter(rng, secs, [[float(a), float(1300 * b)] for a, b in zip(many, thick)]):
            place(x, brush[rng.integers(24)], at, rng.lognormal(0, 0.12))
        return 3.0 * air + 0.37 * x / max(np.abs(x).std() * 6, 1e-9)
    y = wide(side)
    return soft(y / max(np.abs(y).max(), 1e-9), 0.96)
