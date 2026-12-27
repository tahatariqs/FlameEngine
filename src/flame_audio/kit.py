"""Score a clip or a move in a few lines. Every block is a finished, layered sound: snap, body, weight, debris and a tail already in it,
in the right place in the mix. You say what happens, when, and how big it is.

    from flame_audio import Sound
    s = Sound("sea-dragon", 7.0, clip="clips/dragon.mp4", space="outdoor")
    s.sea(0, 7)
    up = s.event("breach", 0.9)
    s.breach(up, size=6)
    s.roar(up + 0.5, 2.4, who="dragon", size=8)
    s.say(up + 1.0, "woahhhh", who="people")
    s.save()

Times are seconds from the start of the clip. `at` is always the moment something is SEEN to happen: blocks that build up to it (a
swing, a charge, a fall) start early by themselves. Names given to `event` can be used in place of numbers: "breach", "breach+0.5".
`flame audio make <id>` runs sounds/<id>/sound.py and writes the recipe beside it."""
from __future__ import annotations

import difflib
import fnmatch
import functools
import inspect
import re
import sys
from pathlib import Path

import numpy as np

from . import library_sources
from .core import Diagnostic, FlameError, digest
from .feel import apply as feel
from .dsp import SPACES
from .made import MOODS
from .nature import CHIMES
from .recipe import BUSES, VERSION, moment, problems, save
from .sources import MATERIALS
from .words import mean

SIZES = "size: 1 a person, 3 a car, 6 a house, 10 a mountain"


class When(float):
    """A moment that remembers which event it hangs on, so the sound follows if the event moves."""
    def __new__(cls, seconds, name="", plus=0.0):
        w = super().__new__(cls, seconds)
        w.name, w.plus = name, plus
        return w

    def __add__(self, o):
        return When(float(self) + float(o), self.name, self.plus + float(o))
    __radd__ = __add__

    def __sub__(self, o):
        return float(self) - float(o) if isinstance(o, When) and o.name else When(float(self) - float(o), self.name, self.plus - float(o))

    def text(self):
        if not self.name:
            return round(float(self), 4)
        p = round(self.plus, 4)
        return self.name + (f"{p:+g}" if p else "")


def _clear(g: float, size: float) -> list:
    """A blast at full strength that then steps back, so that what it broke can be heard falling."""
    a, b = 0.28 + 0.02 * size, 0.95 + 0.07 * size
    return [[0, g], [round(a, 3), g], [round(b, 3), g - 8, "smooth"]]


def _join(f, *curves):
    """f of one or two settings that may be numbers or curves: a number, or a curve with a point wherever one of them has one."""
    if not any(isinstance(c, (list, tuple)) for c in curves):
        return round(f(*curves), 3)
    if len(curves) == 1:
        return [[p[0], round(f(p[1]), 3), *p[2:]] for p in curves[0]]
    ts = sorted({p[0] for c in curves if isinstance(c, (list, tuple)) for p in c})
    vals = [np.interp(ts, [p[0] for p in c], [p[1] for p in c]) if isinstance(c, (list, tuple)) else np.full(len(ts), float(c)) for c in curves]
    return [[t, round(float(f(*v)), 3)] for t, v in zip(ts, zip(*vals))]


def _since(points: list, t: float) -> list:
    """A curve seen from `t` seconds later."""
    now = float(np.interp(t, [p[0] for p in points], [p[1] for p in points]))
    return [[0, now], *([round(p[0] - t, 4), *p[1:]] for p in points if p[0] > t + 1e-4)]


def _thin(points: list) -> list:
    """The same curve without the points a straight line passes through anyway."""
    out = points[:1]
    for a, b in zip(points[1:], points[2:]):
        t0, v0 = out[-1]
        if abs(a[1] - (v0 + (b[1] - v0) * (a[0] - t0) / max(b[0] - t0, 1e-6))) > 0.002 * max(abs(a[1]), 1):
            out.append(a)
    return out + points[-1:] if len(points) > 1 else out


BLOCKS: dict[str, tuple] = {}
KNOWN = {"material": (*MATERIALS, "space"), "mood": tuple(MOODS), "who": ("dragon", "wyrm", "lion", "bear", "demon", "bird", "void", "man", "woman", "kid", "elder", "giant", "monster", "people", "crowd")}
SAID = {q: q for q in KNOWN} | {"into": "material"}  # which option understands which kind of everyday word


NEAREST = {  # not every sound knows every material or creature: this is what comes closest
    "material": {"space": ("glass", "bell"), "glass": ("bell",), "crystal": ("bell",), "ice": ("bell",), "bamboo": ("wood",), "plastic": ("wood",), "bone": ("wood",), "concrete": ("stone",), "dirt": ("stone",),
                 "mud": ("stone",), "sand": ("stone",), "snow": ("stone",), "grass": ("wood",), "cloth": ("wood",), "rubber": ("wood",), "flesh": ("wood",)},
    "who": {"giant": ("demon",), "man": ("demon",), "elder": ("demon",), "woman": ("void",), "kid": ("bird",),
            **dict.fromkeys(("dragon", "wyrm", "lion", "bear", "demon", "void"), ("monster", "giant")), "bird": ("kid",), "people": ("man",), "crowd": ("man",), "monster": ("demon", "giant")},
}


def block(group: str, about: str):
    def deco(fn):
        known = [p for p in inspect.signature(fn).parameters if p != "self"]

        @functools.wraps(fn)
        def asked(self, *a, **k):
            end = k.pop("end", None) if group != "mix" and "end" not in known else None  # any block can be cut short: its tails fade out by then
            if end is not None:
                first = len(self.d["layers"])
                out = asked(self, *a, **k)
                self._stop_by(first, self.when(end))
                return out
            for q in k:
                if q not in known and not any(p.kind is p.VAR_KEYWORD for p in inspect.signature(fn).parameters.values()):
                    near = difflib.get_close_matches(q, known, 1)
                    self._stop(f"s.{fn.__name__} has no option '{q}'.", (f"Did you mean {near[0]}? " if near else "") + "It has: " + ", ".join(known))
            a = [mean(SAID[known[i]], v, KNOWN[SAID[known[i]]]) if i < len(known) and known[i] in SAID else v for i, v in enumerate(a)]
            k = {q: mean(SAID[q], v, KNOWN[SAID[q]]) if q in SAID else v for q, v in k.items()}
            given = dict(zip(known, a)) | k
            curves = {q: given[q] for q in ("gain", "pan") if isinstance(given.get(q), (list, tuple))}
            moving = [q for q, v in given.items() if q not in curves and isinstance(v, (list, tuple)) and v and isinstance(v[0], (list, tuple))]
            n = len(self.d["layers"])
            try:
                if not curves:
                    return fn(self, *a, **k)
                out = fn(self, **given | dict.fromkeys(curves, 0))
            except (TypeError, ValueError):
                if not moving:
                    raise
                del self.d["layers"][n:]
                self._stop(f"s.{fn.__name__} takes one number for {' and '.join(moving)}, not a curve.",
                           f"gain and pan may be curves in every block. For a {moving[0]} that moves, add the sound yourself: s.layer(name, source, at, seconds, {moving[0]}=[[0, ...], [1, ...]]).")
            start = float(self.when(given.get(known[0], 0)))  # a whole block can swell or cross the stage: seconds count from its start, whatever its parts do
            for l in self.d["layers"][n:]:
                late = float(self.when(l.get("at", 0))) - start
                for q, c in curves.items():
                    lim = (lambda x: min(1.0, max(-1.0, x))) if q == "pan" else (lambda x: x)
                    l[q] = _join(lambda x, y: lim(x + y), _since(c, late), l.get(q, 0))
            return out
        BLOCKS[fn.__name__] = (group, about, asked)
        return asked
    return deco


def retake(layers: list[dict], seed: int, n: int) -> list[dict]:
    """The same layers with other dice."""
    return [l | {"seed": int(digest(seed, l["name"], "take", int(n))[:8], 16)} for l in layers]


SETTINGS = [
    'Sound("id", seconds, ...) and what it can be told:',
    "  clip=      the film it belongs to, a path from the project folder. effect= a Flame FX effect whose moments become events",
    "  space=     the place everything rings in (outdoor); none for menus. space_size= 0.3 small to 3 vast, wet= 0 dry to 2",
    "  loop=      True for a sound that goes round without a seam",
    "  seed=      other dice for everything at once",
    "  loudness=  LUFS. Left out, Flame aims at -14 for action, -20 for menus, -26 for places, and lands 1 to 4 lower where quiet parts are worth more; a number you give is met within 1 dB, unless that would crush the peaks",
    "  width=     1; 0 is mono, 1.5 is wide. tilt= -1 dark to 1 bright. glue= 0.3, how much the mix is held together",
    "  phones=    0.5; 0 to 1.5, how much of the deep end is made audible on small speakers",
    "  duck=      12; dB that others step back when a big sound leads, 0 is off",
    "  title=, about=, tags= for you and for the library; about= is what a critic is told was wanted",
]


LAYER = [
    's.layer(name, source, at=0, seconds=None, gain=0, pan=0, why="", chain=None, bus="abilities", ...) adds one raw sound:',
    '  name=      your own; "claw/ring" belongs to the block "claw", so s.level("claw", -3) moves both',
    "  source=    flame audio blocks sources lists them; everything a source can be told goes in as size=4, material=\"stone\", rate=[[0, 5], [2, 30]]",
    "  at=, seconds=  when and how long; at may be an event or hit + 0.2. end= the moment it is over, instead of seconds",
    "  gain=, pan=  dB and side, each a number or a curve: [[seconds from its start, value], ...]",
    "  chain=     processors in order: flame audio blocks processors",
    "  bus=       its group: flame audio blocks bus",
    "  fade=(0.01, 0.3)  in and out. send= 0 to 1, how much of the place it hears. distance= studs. loop=True for a bed",
    "  priority=  1 to 5, who leads. seed= other dice. why= one line for whoever reads it next",
]


LIKE = {  # what lies on the shelf of real recordings for a material
    "concrete": "stone", "crystal": "glass", "steel": "metal", "armor": "metal", "bell": None, "bamboo": "wood", "plastic": None, "rubber": None, "dirt": "gravel", "mud": "gore", "sand": "gravel",
    "snow": "gravel", "grass": "gravel", "leaves": "gravel", "water": "splash", "paper": None, "soft": None, "digital": None, "space": None}
BREAKS = {"wood": "splinter", "bamboo": "splinter", "stone": "stone", "concrete": "stone", "glass": "glass", "crystal": "glass", "ice": "ice", "bone": "bone", "metal": "metal", "steel": "metal", "armor": "metal"}


def _called(layer: str, name: str) -> bool:
    """Is this layer meant? A layer, everything in a block, or with a star all that fit: "boulders*/weight" is the weight of every boulder."""
    return layer == name or layer.startswith(name + "/") or ("*" in name and (fnmatch.fnmatchcase(layer, name) or fnmatch.fnmatchcase(layer, name + "/*")))


class Sound:
    def __init__(self, id: str, seconds: float, title: str = "", clip: str | None = None, effect: str | None = None, space: str = "outdoor", space_size: float = 1.0, wet: float = 1.0,  # noqa: A002
                 loudness: float | None = None, seed: int = 1, about: str = "", loop: bool = False, tags: list | None = None, root: Path | None = None, recordings: bool = True, **master):
        space = mean("space", space, (*SPACES, "none"))
        self.d = {"schemaVersion": VERSION, "id": id, "title": title or id.replace("-", " ").capitalize(), "about": about, "seconds": float(seconds), "seed": seed, "events": {}, "space": {"kind": space, "size": space_size, "wet": wet},
                  "master": ({} if loudness is None else {"loudness": loudness}) | master, "moments": [], "layers": []}
        self.d |= {k: v for k, v in (("clip", clip), ("effect", effect), ("loop", loop), ("tags", tags)) if v}
        self.seconds, self.root, self._big = float(seconds), Path(root) if root else None, []
        self._shelf = recordings  # False: every block is made from nothing, with no real recording under it
        self._told = False  # has the script named the climax itself?
        self.now_and_then: dict = {}

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        near = difflib.get_close_matches(name, BLOCKS, 2)
        self._stop(f"There is no block called '{name}'.", (f"Did you mean {' or '.join(near)}? " if near else "") + "`flame audio blocks` lists them all.")

    @staticmethod
    def _stop(message, fix):
        if sys.argv and sys.argv[0].endswith("sound.py"):
            line = next((f.lineno for f in inspect.stack() if f.filename.endswith("sound.py")), None)
            print(f"line {line}: {message} {fix}", file=sys.stderr)
            raise SystemExit(3)
        raise FlameError(message, "script", fix=fix)

    def _stop_by(self, first: int, end: When):
        """Everything added since `first` has faded out by `end`; what would only begin after it is left out."""
        keep = []
        for l in self.d["layers"][first:]:
            room = float(end) - float(self.when(l.get("at", 0)))
            long = float(self.when(l["end"])) - float(self.when(l.get("at", 0))) if "end" in l else l.get("seconds") or (library_sources().find(l["source"])["length"] if l["source"] != "recording" else 1e9)
            if room <= 0.03:
                continue
            if long > room:
                l.pop("seconds", None)
                l["end"] = end.text()
                fade = l.get("fade") or [0.0, 0.0]
                l["fade"] = [round(min(fade[0], room / 3), 3), round(min(room * 0.6, max(fade[1], 0.45)), 3)]
            keep.append(l)
        self.d["layers"][first:] = keep

    def _nobody(self, name: str):
        """A name that is not there: show the nearest, or the parts of the block it was meant to be in."""
        every = [l["name"] for l in self.d["layers"]]
        blocks = list(dict.fromkeys(n.split("/")[0] for n in every))
        block, _, part = name.partition("/")
        inside = [n for n in every if part and n.startswith(block + "/")]
        near = difflib.get_close_matches(name, every + blocks, 2)
        self._stop(f"There is no block or layer called '{name}' so far.", (f"In '{block}' there are: " + ", ".join(inside) if inside else (f"Did you mean {' or '.join(near)}? " if near else "") + "There are: " + ", ".join(blocks)) + ". A star takes all that fit: \"boulders*/landing\".")

    # --- time and names ---
    def event(self, name: str, at: float) -> When:
        """Names a moment. Everything hung on it moves when it moves."""
        self.d["events"][name] = round(float(at), 4)
        return When(at, name)

    def when(self, at) -> When:
        if isinstance(at, When):
            return at
        if isinstance(at, str):
            t = moment(at, self.d["events"])
            m = re.match(r"\s*([A-Za-z_][\w-]*?)\s*(?:[+-]\s*[\d.]+)?\s*$", at)
            name = at.strip() if at.strip() in self.d["events"] else m[1]
            return When(t, name, t - self.d["events"][name])
        return When(at)

    def _name(self, name: str) -> str:
        used = {l["name"].split("/")[0] for l in self.d["layers"]}
        n, i = name, 2
        while n in used:
            n, i = f"{name}-{i}", i + 1
        return n

    # --- one layer ---
    def layer(self, name: str, source: str, at=0.0, seconds: float | None = None, gain=0.0, pan=0.0, why: str = "", chain: list | None = None, bus: str = "abilities", send: float | None = None, until=None, loop: bool = False, end=None,
              fade: tuple | None = None, distance=None, seed: int | None = None, priority: int | None = None, **params) -> "Sound":
        """Adds a single source yourself: `flame audio blocks sources` lists them. gain is dB (0 up front, -12 behind, -24 barely there)
        or a curve [[seconds, dB], ...]; pan runs -1 to 1; chain is a list of processors, [{"fx": "lowpass", "hz": 900}]."""
        w = self.when(at)
        if float(w) < 0:  # a build-up that began before the film did: start at zero, keep its end where it was
            if seconds:
                seconds = max(0.05, seconds + float(w))
            w = When(0.0)
        ranges = library_sources().find(source)["ranges"] if source != "recording" else {}
        params = {k: mean(k, v, ranges.get(k)) if isinstance(ranges.get(k), list) else v for k, v in params.items()}
        l = {"name": name, "source": source, "at": w.text(), "bus": mean("bus", bus, BUSES)}
        if why:
            l["why"] = why
        until = until if until is not None else end
        if until is not None:
            l["end"] = self.when(until).text()
        elif seconds:
            l["seconds"] = round(float(seconds), 4)
        if isinstance(gain, (list, tuple)):
            l["gain"] = [list(p) for p in gain]
        elif gain:
            l["gain"] = round(float(gain), 2)
        for k, v in (("pan", pan), ("chain", chain), ("send", send), ("loop", loop), ("fade", list(fade) if fade else None), ("distance", distance), ("seed", seed), ("priority", priority)):
            if v or (k in ("send", "seed", "priority") and v is not None):
                l[k] = v
        params = {k: v for k, v in params.items() if v is not None}
        if params:
            l["params"] = params
        self.d["layers"].append(l)
        return self

    def _set(self, name, at, gain, pan, bus, distance=None):
        """A small helper: returns a function that adds layers of one block, sharing its name, level, side and group."""
        base, w = self._name(name), self.when(at)
        self._level = gain
        self._first = len(self.d["layers"])

        def add(part, source, plus=0.0, seconds=None, g=0.0, why="", bus_=None, pan_=None, **kw):
            k = kw.pop("chain", None)
            for q, r in library_sources().find(source)["ranges"].items():  # a block never asks for more than its sounds can do
                if q in NEAREST and isinstance(r, list) and kw.get(q) not in (None, *r):
                    kw[q] = next((m for m in NEAREST[q].get(kw[q], ()) if m in r), kw[q])
                if q in kw and isinstance(r, tuple) and isinstance(kw[q], (int, float)) and not isinstance(kw[q], bool):
                    kw[q] = min(max(kw[q], r[0]), r[1])
            self.layer(f"{base}/{part}", source, w + plus, seconds, [[q[0], q[1] + gain, *q[2:]] for q in g] if isinstance(g, (list, tuple)) else g + gain, pan if pan_ is None else pan_, why, k, bus_ or bus, distance=distance, **kw)
        return add, w, base

    def _real(self, add, of: str, t, secs, g, why: str, part: str = "real", **kw):
        """A real recording under what Flame makes: dirt, air and accidents. For one in front see `_lead`."""
        kind = LIKE.get(of, of)
        if self._shelf and kind:
            add(part, "real", t, secs, g, why, of=kind, **kw)

    def _lead(self, add, of: str, t, secs, g, why: str, under: float = 6.0, part: str = "lead", **kw):
        """A real recording in front: the second version of a block, for when it is asked for. What the block made so far steps back by
        `under` dB and gives it what a recording lacks: weight, size, and a hit that is never twice the same."""
        for l in self.d["layers"][self._first:]:
            g0 = l.get("gain", 0)
            l["gain"] = [[p[0], p[1] - under, *p[2:]] for p in g0] if isinstance(g0, list) else round(g0 - under, 2)
        add(part, "real", t, secs, g, why, of=of, **kw)

    def _picked(self, since: int, db: dict):
        """The balance a person chose by ear, on top of what the block works out: `db` says how much louder each part is, by the end of
        its name. `since` is the block's first layer."""
        for l in self.d["layers"][since:]:
            plus = next((v for k, v in db.items() if re.search(k + "$", l["name"])), 0)
            if plus:
                g = l.get("gain", 0)
                l["gain"] = [[p[0], p[1] + plus, *p[2:]] for p in g] if isinstance(g, list) else round(g + plus, 2)

    def _made_of(self, add, mood: str, t, secs: float, way: str, g: float, size: float):
        """What a power is made of has to be heard in it, or every spell is the same spell: fire burns, ice cracks, water runs, the dark
        breathes. `way` is how it moves: rise (gathering), fall (let go) or hold."""
        env = {"rise": [[0, g - 16], [secs * 0.6, g - 5], [secs, g]], "fall": [[0, g], [secs * 0.25, g - 3], [secs, g - 16]], "hold": g}[way]
        rate = {"rise": lambda a, b: [[0, a], [secs, b]], "fall": lambda a, b: [[0, b], [secs, a]], "hold": lambda a, b: (a + b) / 2}[way]
        f = {"rise": (min(0.1, secs * 0.2), 0.02), "fall": (0.0, min(0.4, secs * 0.4)), "hold": (min(0.4, secs * 0.25), min(0.4, secs * 0.25))}[way]
        z, k = size ** 0.5, {"fade": f}
        shy = env - 6 if way == "hold" else [[a, b - 6] for a, b in env]
        if mood == "fire":
            add("flames", "fire", t, secs, env, "it burns", size=1.2 * size, crackle=0.6, rough=0.8, **k)
            self._real(add, "flame", t, secs, shy, "real fire in it", "real-flames", size=size, **k)
        elif mood == "ice":
            add("frost", "fracture", t, secs, env, "ice growing and splitting", material="ice", size=0.35 * z, rate=rate(4, 60), rough=0.2, **k)
            self._real(add, "ice", t, secs, shy, "real ice in it", "real-frost", size=0.6 * z, rate=rate(2, 24), **k)
        elif mood == "water":
            add("water", "stream", t, secs, env, "water running through it", size=0.8 * size, rough=0.6, **k)
        elif mood == "nature":
            add("leaves", "rubble", t, secs, env, "twigs and leaves dragged along", material="wood", size=0.12 * z, rate=rate(20, 160), hard=0.15, **k)
            self._real(add, "splinter", t, secs, shy, "real twigs in it", "real-twigs", size=0.5 * z, rate=rate(1, 9), **k)
            add("breeze", "wind", t, secs, (env if way == "hold" else [[a, b - 3] for a, b in env]), "wind in the branches", speed=2.0, howl=0.0, bright=0.7, **k)
        elif mood == "dark":
            add("breath", "growl", t, secs, env, "something breathes in it", who="void", size=2 + size, rough=0.7, breath=1.6, **k)
        elif mood == "gravity":
            add("bend", "warp", t, secs, env, "space leans in", size=size, turn=0.6 if way == "rise" else -0.6, rough=0.6, **k)
        elif mood == "tech":
            add("coils", "motor", t, secs, (env if way == "hold" else [[a, b - 6] for a, b in env]), "coils spinning", pitch=[[0, 160], [secs, 620]] if way == "rise" else [[0, 620], [secs, 150]] if way == "fall" else 240, size=0.6 * z, rough=0.4, load=0.7, **k)
        elif mood == "electric":
            self._real(add, "spark", t, secs, shy, "real sparks in it", "real-sparks", size=z, rate=rate(3, 26), **k)
        elif mood == "arcane":
            add("grains", "rubble", t, secs, env, "crystal grains humming in the air", material="crystal", size=0.1 * z, rate=rate(8, 90), hard=0.25, **k)
        elif mood == "holy":
            add("voices", "aura", t, secs, (env if way == "hold" else [[a, b + 2] for a, b in env]), "a far choir", mood="holy", size=size, pitch=196, rate=0.3, chain=[{"fx": "eq", "hz": 720, "gain": 12, "q": 3}, {"fx": "eq", "hz": 1180, "gain": 10, "q": 4}, {"fx": "eq", "hz": 2700, "gain": 9, "q": 4}, {"fx": "highpass", "hz": 240}], **k)

    def _weigh(self, at, weight: float):
        """Remembers how big a hit is, so that the biggest can lead the mix."""
        self._big.append((weight * 10 ** (self._level / 20), at))

    # --- hits ---
    @block("hits", "something heavy lands: a slam, a landing, a giant fist, a fallen sword. Snap, body, weight, shockwave and debris")
    def impact(self, at, size: float = 3, material: str = "stone", power: float = 1.0, debris: bool = True, mood: str | None = None, gain=0, pan=0, name="impact", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "impacts", distance)
        self._weigh(w, size * (0.7 + 0.3 * power))
        z = size ** 0.5
        add("snap", "crack", 0, 0.35, -6, "the first instant: cuts through everything", size=size * 0.5, bright=0.6)
        rings = material in ("metal", "steel", "bell", "crystal", "glass", "ice", "armor")  # these must be heard through the blow, or every slam is the same slam
        add("contact", "strike", 0, 1.6 + (0.12 * size if rings else 0), 2 if rings else -5, f"what was hit: {material}", material=material, size=max(0.6, size * (0.6 if rings else 0.7)), hard=0.75, ring=0.9)
        self._real(add, material, 0, 1.2, -5 if rings else -4, "the same thing, for real", size=max(0.7, 0.5 * size), count=3)
        add("mass", "drop", 0.002, 1.0 + 0.1 * size, -3 if rings else 0, "all of its weight arriving, corner first", material=material, floor=material if material in ("wood", "ice", "dirt", "concrete") else "dirt" if material in ("mud", "sand", "snow", "grass") else "stone", size=size, hard=min(1.0, 0.7 + 0.2 * power), chain=[{"fx": "dense", "amount": 0.5}])
        add("body", "boom", 0.006 + 0.003 * z, 0.5 + 0.16 * size, _clear(-11 if rings else -6, size), "the push behind it", size=size * 0.7, hard=0.6, bright=0.35, rough=0.45)
        cracked = {"dirt": None, "mud": None, "sand": None, "snow": None, "grass": None, "cloth": None, "flesh": None, "rubber": None}.get(material, material if material in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone") else None)
        if cracked and debris:
            add("splits", "fracture", 0.004, 0.4 + 0.08 * size, -8, "it splits under the blow", "destruction", material=cracked, size=size, rate=[[0, 120], [0.05, 60], [0.12, 14], [0.4, 3]])
        add("sub", "sub", 0.008, 0.9 + 0.12 * size, -7 + min(power, 2), "pressure in the chest", size=size)
        if size >= 2:
            add("wave", "shockwave", 0.02 + 0.012 * z, 1.0 + 0.2 * size, -10, "air pushed outward", size=size)
        if debris:
            if material in BREAKS and not rings:  # small metal pieces are a wind chime
                self._real(add, BREAKS[material], 0.06, 1.2 + 0.3 * size, -15, "real pieces among them", "real-debris", size=0.4 + 0.2 * size, rate=[[0, 26], [0.5, 10], [1.2 + 0.3 * size, 1]])
            add("debris", "rubble", 0.05, 1.4 + 0.4 * size, -15 if material in ("metal", "steel", "armor", "bell") else -9, "pieces thrown up, landing and settling", "destruction", material=material if material in ("wood", "ice", "glass", "metal", "steel", "concrete", "crystal", "bone", "dirt", "sand", "snow", "mud") else "stone", size=0.8 + size * 0.3, hard=0.4 + 0.2 * power)
            add("dust", "rumble", 0.12, 1.4 + 0.35 * size, -19, "the ground still shaking", "destruction", size=size, fade=(0.1, 1.0))
        if mood:
            add("magic", "release", 0.008, 1.4 + 0.1 * size, -8, "the spell in the hit", mood=mood, size=size)
        return self

    @block("hits", "an explosion: pressure front, two bodies, fire, a rolling echo and debris. `mood` makes it magical; lead=True is a second version with a real explosion in front")
    def explosion(self, at, size: float = 5, mood: str | None = None, debris: str | None = "stone", fire: bool = True, gain=0, pan=0, name="explosion", distance=None, lead: bool = False):
        add, w, _ = self._set(name, at, gain, pan, "impacts", distance)
        self._weigh(w, size * 1.3)
        z = size ** 0.5
        thick = [{"fx": "dense", "amount": 0.7}]
        add("front", "crack", 0, 0.5, -3, "the pressure front", size=size * 0.6, bright=0.55)
        add("body", "boom", 0.002, 1.8 + 0.35 * size, _clear(0, size), "the blast", size=size, hard=0.9, bright=0.6, rough=0.5, chain=thick)
        add("second", "boom", 0.035 + 0.02 * z, 2.2 + 0.35 * size, _clear(-3, size), "a bigger, darker one right behind it: the fuel catches", size=min(10, size * 1.6), hard=0.3, bright=0.5, rough=0.6, chain=thick)
        add("sub", "sub", 0.01, 1.0 + 0.12 * size, -6, "pressure in the chest", size=min(10, size * 1.2), turn=1.6)
        add("wave", "shockwave", 0.03 + 0.015 * z, 1.4 + 0.25 * size, -8, "the wave passing you", size=size)
        self._real(add, "blast", 0, 3.5, -5, "a real one, further off", size=max(1.0, 0.6 * size), count=2)
        if fire:
            self._real(add, "ignite", 0.04, 2.0, -9, "real flames in it", "real-fire", size=max(0.8, 0.5 * size))
            add("fire", "fire", 0.1, 1.2 + 0.2 * size, [[0, -5], [0.35, -4], [0.7 + 0.08 * size, -13], [1.2 + 0.2 * size, -22]], "burning air", "destruction", fade=(0.06, 0.9), size=min(8, size), crackle=0.12)
        if debris:
            self._real(add, BREAKS.get(debris, "stone"), 0.2, 1.8 + 0.3 * size, -12, "real pieces among them", "real-debris", size=0.9 + 0.3 * size, rate=[[0, 3], [0.4, 9], [1.8 + 0.3 * size, 1.2]])
            add("torn", "fracture", 0.004, 0.4 + 0.03 * size, [[0, -7], [0.4 + 0.03 * size, -20]], "what stood there comes apart", "destruction", material=debris if debris in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal") else "stone", size=size, rate=[[0, 160], [0.12, 60], [0.4, 8]])
            add("debris", "rubble", 0.12, 2.2 + 0.4 * size, -8, "what was thrown up comes down", "destruction", material=debris, size=1 + size * 0.35, hard=0.9)
        add("roll", "rumble", 0.25, 2.0 + 0.45 * size, -15, "it rolls away into the distance", "destruction", size=size, fade=(0.3, 1.6))
        if lead and self._shelf:
            self._lead(add, "boom", 0, 6.0, [[0, 4], [0.3, 1], [0.9, -7], [2.0 + 0.1 * size, -15], [6.0, -34]], "a real explosion: the blast, the air and the land answering", size=0.45 * size)
            self._real(add, "boom", 0.03 + 0.01 * z, 6.0, [[0, -2], [0.4, -6], [1.2, -14], [6.0, -36]], "a second one inside it, slower and deeper", "lead-2", size=1.1 * size)
            if debris in ("stone", "concrete"):
                self._real(add, "smash", 0.01, 1.4, -5, "what stood there is smashed", "smash", size=0.7 * size)
                self._real(add, "scree", 0.35, 4.5, [[0, -16], [1.0, -12], [4.5, -24]], "real rocks coming down", "real-debris-2", size=0.4 * size, bright=0.65, fade=(0.3, 1.5))
        else:
            self._picked(self._first, {"/second": 2, "/torn": 3, "/front": -2, "/debris": -3, "/roll": -5, "/real-debris": -8, "/real": 2})  # stones as loud as the blast make the blast small
        if mood:
            add("magic", "release", 0.01, 1.8 + 0.12 * size, -5, "the energy let go", mood=mood, size=size)
        return self

    @block("hits", "a punch or kick landing; a flurry is several of these. power 0.5 a jab, 1 a clean hit, 2 one that moves the body, 3 the most. lead=True is a second version with a real blow in front")
    def punch(self, at, power: float = 1.0, size: float = 1.0, mood: str | None = None, into: str = "flesh", gain=0, pan=0, name="punch", lead: bool = False):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        add("sleeve", "sleeve", -0.2, 0.3, -15, "cloth snapping along the arm", "movement", size=size, speed=1.2 + 0.7 * power, peak=0.66, snap=1 if power > 0.7 else 0)
        add("arm", "whoosh", -0.2, 0.29, -13 + min(power, 2), "the arm coming in", "movement", size=0.7 * size, speed=1.6 + 0.5 * power, peak=0.68, edge=0.12)
        add("fist", "punch", 0, 0.42, 0, "skin, meat and ribs", power=power, size=size, send=0.14, chain=[{"fx": "saturate", "drive": 6 + 4 * min(power, 2)}])  # a punch is close and over at once; a long tail makes it a bomb
        add("tok", "sub", 0, 0.16, -9 + min(power, 2), "the hard knock in the middle: the skin of a chest, tight and let go", size=0.9 * size, pitch=150 / size ** 0.25, turn=3, rough=0.7, send=0.1, fade=(0, 0.08), chain=[{"fx": "saturate", "drive": 10}])
        self._real(add, "flesh", 0, 0.5, -6, "a real hit under it", size=size * (0.8 + 0.4 * power), count=3)
        self._real(add, "cloth", -0.22, 0.34, -15, "a real sleeve", "real-sleeve", size=size, peak=0.62)
        if power > 0.8:
            add("snap", "crack", 0.001, 0.2, -14 + min(power, 2), "makes it sting; much louder and it is a gun", size=0.35 * size, bright=0.5)
        add("meat", "strike", 0.008, 0.25, -14 + min(power, 2), "the body behind the skin gives", material="flesh", size=1.2 * size + 0.4 * power, hard=0.25)
        hard = min(1.0, max(0.0, (power - 0.6) / 1.4))  # how far past ordinary it is: everything below grows with it, nothing switches on
        if hard:
            add("smack", "strike", 0.003, 0.22, -11 + 9 * hard, "skin, right in the middle of the ear: this is what a phone plays", material="flesh", size=0.7 * size, hard=1.0)
            add("knock", "drop", 0, 0.3, -16 + 8 * hard, "the whole body takes it", material="flesh", floor="stone", size=(1.4 + 0.8 * power) * size, hard=0.7, send=0.14, fade=(0, 0.15))
        if power > 1.1:
            self._real(add, "bone", 0.01, 0.13, -18 + 2 * min(power, 2), "a real crack", "real-bone", size=1.5 * size, fade=(0, 0.05))
            add("ribs", "gristle", 0.012, 0.16, -17 + 2 * min(power, 2), "something inside gives way", size=size, wet=0.45, power=power)
        add("sub", "sub", 0.006, 0.26, -15 + min(power, 2), "weight behind it", size=0.5 * size * power, pitch=72 / size ** 0.2, turn=0.8, fade=(0, 0.16))
        if into not in ("flesh", "cloth"):
            add("into", "strike", 0.002, 0.9, -1 if lead else -4, f"what it lands on: {into}", material=into, size=1.2 * size, hard=0.6, ring=0.6)
        add("cloth", "sleeve", 0.04, 0.26, -24, "the clothes of whoever was hit", "movement", size=1.4 * size, speed=1.0, peak=0.15)
        if power > 1.2:  # more than a person could do: a second, deeper edge a moment later is what reads as huge
            more = min(1.0, (power - 1.2) / 0.8)
            secs = 0.3 + 0.16 * more
            add("second", "boom", 0.07, secs, [[0, -15 + 5 * more], [0.1, -20 + 4 * more], [secs, -38]], "a deeper blow inside the first: it goes on through", size=(1.5 + 1.2 * power) * size, hard=0.35, bright=0.3, rough=0.5, send=0.12, chain=[{"fx": "lowpass", "hz": 1100}, {"fx": "dense", "amount": 0.5}])
            if power > 2:
                add("wave", "shockwave", 0.035, 0.45, -19, "the air pushed out of its way", size=1.4 * size * power)
        if lead and self._shelf:
            self._lead(add, "fist", 0, 0.6, 5, "a real blow: this is what a punch is", under=7, size=0.6 * size * (0.7 + 0.3 * power), send=0.12, chain=[{"fx": "dense", "amount": 0.4}])
            self._real(add, "fist", 0.004, 0.6, -5, "a second one right on it, lower and wider", "lead-2", size=2.2 * size * (0.7 + 0.3 * power), send=0.14)
        else:
            self._picked(self._first, {"/smack": 2, "/second": 3})
        if mood:
            add("magic", "release", 0.012, 0.9, -8, "power in the fist", mood=mood, size=size)
        return self

    @block("hits", "blade on blade: the bite, both blades ringing and chattering apart, sparks, the arms behind it. power 0.5 a parry, 1 a real blow, 2 a blow that throws somebody back")
    def clash(self, at, power: float = 1.0, size: float = 1.0, slide: float = 0.35, sparks: bool = True, gain=0, pan=0, name="clash"):
        """`slide` is how long the edges stay on each other before they part: 0 they spring apart, 1 they grate all the way down."""
        add, w, _ = self._set(name, at, gain, pan, "weapons")
        self._weigh(w, 0.8 * power * size)
        add("blades", "clash", 0, 1.3 + 0.7 * min(size, 3), 0, "edge on edge, two blades in two pitches", size=size * 1.15, hard=min(1.0, 0.55 + 0.25 * power), ring=0.7, slide=slide, chain=[{"fx": "dense", "amount": 0.55}])
        self._real(add, "metal", 0, 1.4, -3, "real steel on steel", size=1.2 * size, count=3)
        self._real(add, "blade", 0, 1.0, -9, "a real edge", "real-edge", size=size, count=2)
        add("bite", "crack", 0, 0.16, -13 + min(power, 2), "the instant they meet", size=0.25 * size, bright=0.95)
        add("arms", "punch", 0.003, 0.3, -16 + 2 * min(power, 2), "grips, wrists and shoulders taking it", "impacts", power=0.5 + 0.5 * power, size=1.2 * size, bright=0.2)
        add("weight", "drop", 0.002, 0.4, -16 + 2 * min(power, 2), "the blow behind the steel", "impacts", material="steel", floor="flesh", size=0.8 * size * power, hard=0.7)
        if sparks:
            add("sparks", "fire", 0.01, 0.5, [[0, -17], [0.08, -20], [0.5, -34]], "hot steel spitting", "abilities", size=0.4, crackle=1, rough=0.3)
        if power > 1.5:
            add("wave", "shockwave", 0.015, 0.9, -10, "the air between them thrown out", "impacts", size=1.2 * size * power, bright=0.5)
            add("sub", "sub", 0.006, 0.5, -11, "you feel it in the chest", "impacts", size=size * power)
        return self

    @block("hits", "two blades locked and pressed together: grating, trembling, crying out, tighter and tighter until they part. Put a clash at the start")
    def bind(self, start, seconds: float = 1.2, size: float = 1.0, power: float = 1.0, part: bool = True, gain=0, pan=0, name="bind"):
        add, w, _ = self._set(name, start, gain, pan, "weapons")
        grow = [[0, -9], [seconds * 0.15, -5], [seconds * 0.9, -1 + min(power, 2)], [seconds, -6]]
        add("edges", "edges", 0, seconds, grow, "edge grating on edge", size=size * 1.2, speed=[[0, 0.35], [seconds, 0.8 + 0.4 * power]], hard=min(1.0, 0.5 + 0.25 * power), rough=0.8, fade=(0.03, 0.06))
        add("strain", "creak", 0, seconds, -17, "leather and wood of the grips", material="wood", size=0.35 * size, speed=1.6, squeak=0.25, fade=(0.1, 0.05))
        add("sleeves", "cloth", 0, seconds, -21, "two bodies pushing", "movement", size=1.2, speed=1.0, fade=(0.1, 0.1))
        if part:
            add("part", "blade", seconds - 0.12, 1.2, -6, "they slide off each other and sing", size=size * 1.2, ring=0.9, hard=0.7, speed=2.6)
            add("off", "whoosh", seconds - 0.08, 0.35, -9, "both swing free", "movement", size=size, speed=2.4, peak=0.45, edge=0.5)
        return self

    @block("hits", "a body is thrown into a wall, a crate, a pillar: it hits, the wall answers. through=True and it goes straight on through")
    def slam(self, at, into: str = "wood", power: float = 1.0, size: float = 1.0, through: bool = False, gain=0, pan=0, name="slam"):
        """`into` is what the wall is made of. Under `power` 1 it holds, above it cracks; `through` breaks it and leaves pieces falling behind."""
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        self._weigh(w, (1.6 + power) * size * (1.5 if through else 1))
        wall = {"cloth": "wood", "flesh": "wood"}.get(into, into)
        z = size * (0.8 + 0.4 * power)
        add("flight", "whoosh", -0.2, 0.3, -12, "the body coming through the air", "movement", size=1.6 * size, speed=2.2, peak=0.7, edge=0.05)
        add("body", "punch", 0, 0.5, -2, "back and shoulders meet it flat", power=1 + 0.5 * power, size=1.5 * size, bright=0.35)
        self._real(add, "flesh", 0, 0.5, -8, "a real body", size=1.8 * size, count=3)
        self._real(add, "slam" if wall == "wood" else wall, 0.002, 1.2, -6, f"real {wall}", "real-wall", size=1.4 * z, count=3)
        add("wall", "drop", 0.002, 1.1, 0, f"the whole wall answers: {into}", material="flesh", floor=wall if wall in ("stone", "concrete", "wood", "metal", "ice", "dirt") else "metal" if wall in ("steel", "armor") else "stone", size=2.2 * z, hard=min(1.0, 0.5 + 0.2 * power), chain=[{"fx": "dense", "amount": 0.5}])
        add("knock", "strike", 0.004, 0.8, -8, "its own voice", material=wall, size=1.8 * z, hard=0.4, ring=0.35)
        add("ribs", "gristle", 0.012, 0.18, -16 + 2 * min(power, 2), "it knocks the air out of them", size=size, wet=0.35, power=power)
        add("clothes", "sleeve", 0.02, 0.35, -17, "clothes catching up", "movement", size=1.5 * size, speed=1.4, peak=0.15)
        add("sub", "sub", 0.006, 0.6, -9 + min(power, 2), "weight", size=1.2 * z)
        brittle = wall in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone")
        if through or (power >= 1 and brittle):
            add("splits", "fracture", 0.004, 0.45 + 0.15 * power, -3 if through else -8, "it gives", "destruction", material=wall if brittle else "metal", size=1.5 * z, rate=[[0, 140], [0.05, 70], [0.14, 14], [0.5, 3]])
        if through:
            self._real(add, BREAKS.get(wall, "stone"), 0.006, 1.6, -3, "it really breaks", "real-break", size=1.2 * z, count=5)
            add("breaks", "shatter", 0.01, 1.6 + 0.3 * z, 0, "it bursts open around the body", "destruction", material=wall if wall in ("glass", "crystal", "ice", "stone", "wood", "bone", "metal", "steel", "concrete", "plastic") else "stone", size=1.8 * z, hard=0.9)
            add("push", "boom", 0.012, 0.9, -6, "dust and air blown through the hole", "destruction", size=1.4 * z, hard=0.4, bright=0.3, rough=0.6)
            add("pieces", "rubble", 0.3, 1.8 + 0.3 * z, -8, "what is left of it comes down", "destruction", material=wall if brittle or wall in ("metal", "steel") else "stone", size=1.0 * z, hard=0.5)
        elif power >= 1:
            add("dust", "rubble", 0.12, 1.2, -16, "bits of it trickle down", "destruction", material=wall if brittle else "stone", size=0.5 * z, rate=[[0, 30], [0.6, 6], [1.2, 1]], hard=0.3)
        return self

    @block("hits", "a body falls to the floor: hip and shoulder, then arms, legs and head, clothes, and it lies still")
    def bodyfall(self, at, floor: str = "stone", size: float = 1.0, power: float = 1.0, armor: bool = False, gain=0, pan=0, name="bodyfall"):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        rng = np.random.default_rng(int(digest(self.d["id"], self.d["seed"], name, len(self.d["layers"]))[:8], 16))
        on = floor if floor in ("stone", "concrete", "wood", "metal", "ice", "dirt") else "metal" if floor in ("steel", "armor") else "dirt" if floor in ("grass", "sand", "snow", "mud", "leaves", "gravel") else "stone"
        add("clothes", "sleeve", -0.12, 0.4, -15, "clothes and air on the way down", "movement", size=1.4 * size, speed=1.2, peak=0.4)
        t, g = 0.0, 0.0
        for i, (part, z, why) in enumerate((("hip", 1.7, "hip and back"), ("shoulder", 1.2, "shoulder"), ("arm", 0.55, "an arm"), ("legs", 0.8, "the legs"))):
            add(part, "drop", t, 0.7, round(g, 1), why, material="flesh", floor=on, size=z * size, hard=min(1.0, 0.3 + 0.25 * power))
            t += float(rng.uniform(0.05, 0.13)) * size ** 0.3
            g -= float(rng.uniform(3, 6))
        add("skin", "punch", 0.002, 0.35, -9, "meat on the floor", power=0.5 + 0.5 * power, size=1.6 * size, bright=0.15)
        self._real(add, "flesh", 0, 0.5, -6, "a real body", size=1.8 * size, count=3)
        self._real(add, "cloth", 0.05, 0.5, -15, "real clothes", "real-cloth", size=1.4 * size, peak=0.3, count=2)
        add("weight", "sub", 0.004, 0.45, -11 + 2 * min(power, 2), "weight", size=1.1 * size)
        if armor:
            for i in range(3):
                add(f"plate-{i + 1}", "drop", 0.01 + 0.07 * i, 0.8, -6 - 4 * i, "armour on the floor", "weapons", material="armor", floor=on, size=0.5 * size * (1, 0.6, 0.35)[i], hard=0.7)
        if floor in ("grass", "sand", "snow", "mud", "leaves", "gravel", "water"):
            add("ground", "step", 0.0, 0.5, -5, f"the {floor} under it", "footsteps", material=floor, size=2.6 * size, speed=0.8)
        add("settles", "cloth", 0.18, 0.6, -20, "and lies still", "movement", size=1.2 * size, speed=0.7)
        return self

    @block("hits", "a whole fight at once: every blow, clash, step, slide, swing and fall gets its sound from the moments.json that Flame Motion writes next to a film. ground: what they walk on where the set does not say. hush: before how many of the hardest blows everything holds its breath")
    def fight(self, moments, ground: str = "wood", start: float = 0.0, steps: bool = True, swings: bool = True, hush: int = 2, only: list | None = None, gain=0, name="fight"):
        from .fight import score
        if isinstance(moments, str) and not Path(moments).is_file():
            here = Path(sys.argv[0]).resolve().parent if sys.argv and sys.argv[0].endswith("sound.py") else self.root or Path.cwd()
            moments = next((str(p) for p in (here / moments, (self.root or Path.cwd()) / moments) if p.is_file()), moments)
        score(self, moments, ground, start, gain, steps, swings, hush, only)
        return self

    # --- blades and air ---
    @block("air", "a weapon, a wheel of blades or a vortex spins faster and faster: it passes left, right, left, and the passes close up")
    def spin(self, start, seconds: float = 1.5, size: float = 3, turns: tuple = (2, 8), blade: bool = True, mood: str | None = None, gain=0, pan=0, name="spin"):
        """turns: how many times a second it goes round, at the start and at the end."""
        a, b = (turns, turns) if isinstance(turns, (int, float)) else (float(turns[0]), float(turns[-1]))
        t0, t, i = self.when(start), 0.0, 0
        add, w, _ = self._set(name, t0, gain, pan, "movement")
        rate = [[0, max(0.3, a)], [seconds, max(0.3, b)]]
        add("wall", "beam" if mood else "wind", 0, seconds, [[0, -24], [seconds * 0.6, -14], [seconds, -9]], "the passes melt into one wall of air", "abilities" if mood else None, fade=(0.1, 0.05),
            chain=[{"fx": "tremolo", "rate": rate, "depth": 0.6}], **({"mood": mood, "size": size} if mood else {"speed": 2.5, "howl": 0.3}))
        while t < seconds and i < 40:
            u, r = t / seconds, a + (b - a) * t / seconds
            g, side = -13 + 9 * u - (3 if r > 9 else 0), round(float(np.clip(pan + 0.65 * (-1) ** i, -1, 1)), 2)
            add(f"pass-{i + 1}", "whoosh", t, min(0.42, 1.3 / r + 0.06), g, "it comes round", pan_=side, size=size * (0.7 + 0.4 * u), speed=1.6 + 1.6 * u, peak=0.5, edge=0.45 if blade else 0.1)
            if blade and (r < 7 or i % 2 == 0):
                add(f"edge-{i + 1}", "blade", max(0.0, t - 0.03), 0.36, g - 4, "and sings", "weapons", pan_=side, size=size * 0.6, hard=0.6, ring=0.35, speed=2.4)
            t, i = t + 1 / max(r, 0.5), i + 1
        return self

    @block("air", "something big or fast passes: a swing, a dash, a throw. `at` is when it is closest")
    def whoosh(self, at, size: float = 1.5, speed: float = 1.5, seconds: float | None = None, edge: float = 0.2, gain=0, pan=0, name="whoosh"):
        secs = seconds or 0.36 + 0.14 * size / max(speed, 0.4)
        add, w, _ = self._set(name, at, gain, pan, "movement")
        add("air", "whoosh", -secs * 0.55, secs, -3, "air torn aside", size=size, speed=speed, peak=0.55, edge=edge)
        self._real(add, "whoosh", -secs * 0.55, secs, -7, "a real swing", size=size * 1.5 / max(speed, 0.4), peak=0.55, count=2)
        if size > 2.5:
            add("low", "whoosh", -secs * 0.6, secs * 1.25, -8, "the bulk behind it", size=size * 2, speed=speed * 0.5, peak=0.5, edge=0)
        return self

    @block("air", "a blade cuts: swing, singing metal and, with `mood`, a tear in the air. cuts=5 makes a flurry; hang=0.8 leaves a glowing slash in the air for that many seconds. It is a heavy blade; light=True is a quick, light one. Mix them in a combo: light, light, heavy")
    def slash(self, at, size: float = 1.5, mood: str | None = None, cuts: int = 1, gap: float = 0.09, metal: bool = True, hang: float = 0.0, into: str | None = None, gain=0, pan=0, name="slash", light: bool = False):
        for i in range(int(cuts)):
            side = pan if cuts == 1 else (0.55 if i % 2 else -0.55)
            add, w, _ = self._set(name, self.when(at) + i * gap, gain, side, "weapons")
            z = size * (0.9 + 0.2 * ((i * 7) % 3) / 2)
            fast = 1.0 if cuts == 1 else min(1.0, max(0.5, gap / 0.18))  # a flurry is quick cuts, each one with air around it
            up, long, whip = (0.15 + 0.02 * z) * fast, (0.5 + 0.06 * z) * fast, min(6.0, 2.6 / fast ** 1.35)
            add("swing", "swipe", -up, long, 0, "the blade tearing through: low, middle and edge as one", size=z, speed=whip, peak=up / long, edge=0.6, chain=[{"fx": "dense", "amount": 0.45}])
            add("edge", "whoosh", (-0.2 - 0.02 * z) * fast, (0.36 + 0.05 * z) * fast, -9, "the thin whistle of its edge", size=z, speed=2.8, peak=0.58, edge=0.9)
            self._real(add, "whoosh", (-0.2 - 0.02 * z) * fast, (0.36 + 0.05 * z) * fast, -8, "a real swing", size=0.8 * z, peak=0.58, count=2)
            add("snap", "crack", -0.004, 0.16, -17, "the instant it is fastest", size=0.25 * z, bright=0.9)
            if not hang:
                add("wake", "crescent", 0, 0.3 + 0.08 * z, -19, "the air closing behind it", size=1.1 * z, ring=0.2, turn=-0.8)
            add("arm", "sleeve", -0.2, 0.32, -23, "the arm behind it", "movement", size=0.8 * z, speed=1.8, peak=0.6)
            if metal:
                add("ring", "shing", -up, 1.0 + 0.15 * z, -12 if cuts == 1 else -14 if i == cuts - 1 else -21, "steel: the whole edge sings, and settles", size=z, ring=1, peak=(up + 0.01) / (1.0 + 0.15 * z))
            if light and self._shelf:
                self._lead(add, "swing", (-0.2 - 0.02 * z) * fast, (0.36 + 0.05 * z) * fast, 4, "a real blade through the air", under=5, size=0.9 * z, peak=0.58, count=2, chain=[{"fx": "dense", "amount": 0.4}])
                if metal and i == cuts - 1:
                    self._real(add, "steel", -up, 1.0 + 0.15 * z, -10, "real steel", "steel", size=0.6 * z, peak=(up + 0.01) / (1.0 + 0.15 * z))
            else:
                self._picked(self._first, {"/ring": -1, "/snap": 4, "/real": 3})
            if into:  # what it goes through says so
                add("bite", "crack", 0, 0.2, -15 if into in ("flesh", "cloth") else -9, "the instant it bites", size=0.3 * z, bright=0.95)
                if into in ("flesh", "cloth"):
                    add("cut", "gristle", 0.004, 0.25, -5, "through skin and meat", "impacts", size=0.8 * z, wet=0.8, power=1.5)
                    self._real(add, "gore", 0.002, 0.5, -7, "real, and wet", "real-cut", size=z, count=2)
                    add("open", "tear", 0.006, 0.18, -13, "cloth and skin opening", "impacts", size=0.6, speed=4)
                    add("meat", "strike", 0.01, 0.3, -11, "the body it stops in", "impacts", material="flesh", size=z, hard=0.4)
                elif into in ("steel", "metal", "armor"):
                    add("cut", "clash", 0, 1.4, -1, "steel into steel", "impacts", size=0.9 * z, hard=0.8, ring=0.8, slide=0.5)
                    self._real(add, "metal", 0, 1.4, -8, "real steel", "real-cut", size=0.9 * z, count=2)
                    add("sparks", "fire", 0.01, 0.5, [[0, -17], [0.08, -20], [0.5, -34]], "hot steel spitting", "abilities", size=0.4, crackle=1, rough=0.3)
                else:
                    add("cut", "strike", 0, 1.2, -2, f"against {into}", "impacts", material=into, size=0.8 * z, hard=0.95, ring=0.8)
                    self._real(add, BREAKS.get(into, into), 0, 1.0, -7, f"real {into}", "real-cut", size=0.8 * z, count=3)
                    add("sparks", "rubble", 0.02, 0.5, -17, "chips flying", "destruction", material=into, size=0.2, hard=0.9)
            if mood:
                add("split" if into else "cut", "crack", 0, 0.22, -12, "the air gives", size=0.35 * z, bright=0.95)
                add("tear", "tear", 0, 0.42 + 0.05 * z, -11, "the air ripping open", "abilities", material="space", size=z, speed=2.4)
                add("magic", "release", 0.01, 0.9 + 0.1 * z, -9, "light in the wound", "abilities", mood=mood, size=z)
            if hang:
                add("hang", "crescent", 0.02, 0.25 + hang, 1, "the cut stays in the air and burns down", "abilities", size=z)
                if mood in ("electric", "tech"):
                    add("arcs", "arc", 0.05, hang, [[0, -12], [hang, -26]], "sparks run along it", "abilities", power=1, size=z * 0.5, rate=16)
                elif mood in ("holy", "ice", "water", "nature"):
                    add("glints", "sparkle", 0.08, hang + 0.3, -19, "light coming off it", "abilities", ring=0.25, turn=-0.6)
        return self

    @block("air", "a blade is drawn or appears: a bright metal ring that hangs in the air")
    def draw(self, at, size: float = 1.5, ring: float = 1.4, gain=0, pan=0, name="draw"):
        add, w, _ = self._set(name, at, gain, pan, "weapons")
        add("steel", "blade", -0.1, 1.2 + ring, -3, "steel sliding free", size=size, ring=ring)
        self._real(add, "blade", 0, 1.0, -9, "a real edge", size=0.8 * size, count=2)
        add("air", "whoosh", -0.12, 0.4, -14, "a breath of movement", size=size, speed=1.4)
        return self

    @block("air", "something falls from high up and gets louder until it lands at `at`; put an impact there")
    def fall(self, at, seconds: float = 1.2, size: float = 4, metal: bool = False, mood: str | None = None, gain=0, pan=0, name="fall"):
        add, w, _ = self._set(name, at, gain, pan, "movement")
        add("air", "whoosh", -seconds, seconds * 1.02, -5, "air screaming past it", size=size, speed=3, peak=0.95, edge=0.35)
        add("weight", "suck", -seconds * 0.8, seconds * 0.8, -8, "pressure closing in", size=size, power=1.0)
        add("whistle", "osc", -seconds, seconds, [[0, -34], [seconds * 0.95, -17]], "the falling whistle", pitch=[[0, 1500 / size ** 0.4], [seconds, 420 / size ** 0.4, "in"]], count=4, rough=0.012, chain=[{"fx": "lowpass", "hz": 2600}, {"fx": "tremolo", "rate": 11, "depth": 0.3}])
        if metal:
            add("steel", "blade", -seconds, seconds, [[0, -26], [seconds * 0.9, -10]], "the blade humming as it drops", size=size, ring=3)
        if mood:
            add("magic", "charge", -seconds, seconds, -11, "light gathering on it", mood=mood, size=size, power=0.7)
        return self

    # --- breaking ---
    @block("breaking", "something brittle bursts: glass, crystal, ice, stone, wood")
    def shatter(self, at, material: str = "glass", size: float = 2, gain=0, pan=0, name="shatter"):
        add, w, _ = self._set(name, at, gain, pan, "destruction")
        self._weigh(w, size * 0.5)
        clear = material in ("glass", "crystal", "ice")
        add("burst", "shatter", 0, 1.8 + 0.35 * size, 0, f"{material} giving way", material=material if material in ("glass", "crystal", "ice", "stone", "wood", "bone", "metal", "steel", "concrete", "plastic") else "glass", size=size)
        self._real(add, BREAKS.get(material, material), 0, 1.6 + 0.3 * size, -4, f"real {material}", size=max(0.5, 0.5 * size), count=4)
        if not clear and size > 1.5 and material in ("stone", "concrete"):
            self._real(add, "rubble", 0.08, 2.4, -12, "real rubble", "real-rubble", size=0.5 * size)
        add("snap", "crack", 0, 0.3, -7 if clear else -5, "the break itself", size=0.5 * size, bright=0.85 if clear else 0.55)
        add("contact", "strike", 0.001, 0.8, -8, "the blow that did it", material=material, size=max(0.5, 0.6 * size), hard=0.8, ring=0.5)
        if not clear:
            add("splits", "fracture", 0.006, 0.6 + 0.12 * size, -4, "cracks running through what is left", material=material if material in ("stone", "wood", "concrete", "bone", "metal") else "stone", size=size, rate=[[0, 200], [0.1, 60], [0.5, 5]])
            add("weight", "sub", 0.01, 0.5 + 0.1 * size, -10, "the mass of it", size=size)
        if size > 2:
            add("body", "boom", 0.012, 0.8 + 0.2 * size, -7 if clear else -4, "how much of it there was", size=size * 0.7, hard=0.4, bright=0.4, chain=[{"fx": "dense", "amount": 0.5}])
        if clear:
            add("dust", "sparkle", 0.12, 1.0 + 0.2 * size, -20, "the last crumbs", rate=[[0, 60], [0.8 + 0.2 * size, 2]], ring=0.1, bright=1.0)
        else:
            add("chunks", "rubble", 0.1, 1.6 + 0.4 * size, -5, "the big pieces come down", material=material if material in MATERIALS else "stone", size=1 + 0.45 * size, hard=0.4)
        return self

    @block("breaking", "ground or a building gives way over time: a running crack, groans, falling stones. lead=True is a second version with real falling rock in front")
    def crumble(self, start, seconds: float = 2.0, size: float = 4, material: str = "stone", gain=0, pan=0, name="crumble", lead: bool = False):
        add, w, _ = self._set(name, start, gain, pan, "destruction")
        cracked = material if material in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal") else "stone"
        if seconds < 1.6:  # too short for more than one rush
            add("cracks", "fracture", 0, seconds, -4, "cracks running", material=cracked, size=size)
            add("falling", "rubble", 0.1, seconds * 1.25, -7, "pieces coming loose", material=material, size=0.8 + size * 0.3, rate=[[0, 12], [seconds * 0.5, 30], [seconds * 1.25, 3, "exp"]])
        else:  # most of it goes at once, then rock after rock, each heard landing and bouncing by itself, and at last nothing. It thins out and dies away: a lone loud stone at the end is a mistake
            rng = np.random.default_rng(int(digest("rock", self.d["seed"], name, "rocks")[:8], 16))  # not by the sound's id: this is the fall a person picked
            u, k, end = seconds, 0.7 + 0.08 * size, round(seconds * 1.25, 3)
            wild = [round(float(q), 2) for q in rng.uniform(0.6, 1.4, 3)]  # no two walls thin out alike
            big = [[0, round(9 * k, 1)], [round(u * 0.25, 3), round(7 * k * wild[0], 1)], [round(u * 0.6, 3), round(3.5 * k * wild[1], 1)], [end, 0.6]]
            add("cracks", "fracture", 0, seconds, [[0, -13], [seconds * 0.4, -23], [seconds, -34]], "what is still up there splitting", material=cracked, size=size, rate=[[0, 26], [seconds, 3]])
            add("rocks", "rubble", 0.03, end, [[0, -5], [u * 0.5, -8], [end, -18]], "rocks landing one by one, each with its own bounces", material=material, size=size, hard=0.3, lumps=1, rate=big, chain=[{"fx": "dense", "amount": 0.4}])
            add("falling", "rubble", 0.05, end, [[0, -11], [u * 0.35, -17], [end, -28]], "chips between them", material=material, size=0.8 + size * 0.3, hard=0.15, rate=[[0, 26], [u * 0.4, 12 * wild[2]], [end, 2]], chain=[{"fx": "dense", "amount": 0.4}])
            if material in ("stone", "concrete", "dirt", "sand", "ice"):
                add("slide", "scrape", 0, seconds * 0.7, [[0, -15], [seconds * 0.12, -12], [seconds * 0.35, -24], [seconds * 0.7, -36]], "the mass of it sliding", material=material, size=min(10, size * 0.9), speed=0.7, rough=0.9, fade=(0.05, seconds * 0.3))
        if lead and self._shelf and cracked in ("stone", "concrete"):  # what is sharp and gritty leads. Rock without its top end is heard as bubbles, however heavy it is
            end = max(1.2, min(5.0, 1.6 * seconds))
            self._lead(add, "scree", 0, end, [[0, 1], [0.4 * end, -2], [end, -18]], "real stone and grit pouring down", under=9, size=0.9, fade=(0.02, 0.4 * end))
            self._real(add, "scree", 0.2, end, [[0, -9], [0.4 * end, -13], [end, -28]], "slower: big pieces. As loud as the first it is a stir, not a fall", "big", size=0.8 * size, bright=0.7, fade=(0.04, 0.4 * end))
        elif cracked in ("stone", "concrete"):
            self._real(add, "stone", 0.05, seconds * 1.2, [[0, -9], [seconds * 0.5, -13], [seconds * 1.2, -24]], "a real stone, dropped again and again, among them", size=0.4 * size, rate=[[a, 0.8 * b] for a, b in big] if seconds >= 1.6 else [[0, 8], [seconds * 0.5, 14], [seconds * 1.2, 2]])
            self._real(add, "rubble", 0.05, 1.2, -14, "real rubble, crushed", "real-rubble", size=0.6 * size)
        else:
            self._real(add, BREAKS.get(cracked, "stone"), 0.05, seconds * 1.2, -11, f"real {cracked}", size=0.5 + 0.2 * size, rate=[[0, 10], [seconds * 0.6, 14], [seconds * 1.2, 2]])
        add("ground", "rumble", 0, seconds * 1.3, [[0, -10], [seconds * 0.4, -16], [seconds * 1.3, -26]], "the ground moving", size=size, fade=(min(0.4, seconds * 0.2), min(1.2, seconds * 0.5)))
        return self

    @block("breaking", "a wall of rock, brick, ice or wood breaks: a crack races through it, it bursts open, the upper half comes down and then it falls apart rock by rock. `at` is the burst. lead=True is a second version with real breaking concrete and falling rock in front")
    def wall(self, at, material: str = "stone", size: float = 5, seconds: float = 2.4, warning: float = 0.24, gain=0, pan=0, name="wall", lead: bool = False):
        w0 = self.when(at)
        add, w, _ = self._set(name, at, gain, pan, "destruction")
        self._weigh(w, size * 1.4)
        hard = material if material in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal") else "stone"
        floor = hard if hard in ("stone", "concrete", "wood", "metal", "ice") else "stone"
        early = min(warning, max(0.0, float(w0)))
        if early > 0.08:
            add("warning", "fracture", -early, early - 0.01, [[0, -20], [early, -8]], "a crack races through it", material=hard, size=0.6 * size, rate=[[0, 15], [early, 90]])
            self.hush(w0 - 0.03, 0.03, -14)
        real = lead and self._shelf and hard in ("stone", "concrete")  # what is made steps back behind what is real
        add("burst", "drop", 0, 1.1, 0, "the whole face of it gives", material=hard, floor=floor, size=size, hard=0.7, chain=[{"fx": "dense", "amount": 0.5}])
        add("knock", "strike", 0.004, 0.8, -8, "its own voice", material=hard, size=0.8 * size, hard=0.4, ring=0.35)
        self._real(add, BREAKS.get(hard, "stone"), 0.004, 1.4, -3, "it really breaks", "real-break", size=0.6 * size, count=5)
        add("splits", "fracture", 0.004, 0.6, -9 if real else -5, "split after split, in a tenth of a second", material=hard, size=0.8 * size, rate=[[0, 140], [0.05, 70], [0.14, 14], [0.6, 2]])
        add("breaks", "shatter", 0.01, 0.9, 0, "it bursts open", material=hard, size=0.8 * size, hard=0.8, fade=(0, 0.4))
        add("push", "boom", 0.008, 0.8, -5, "dust and air blown out of it", size=0.8 * size, hard=0.5, bright=0.3, rough=0.6)
        add("sub", "sub", 0.004, 0.6, -8, "weight", "impacts", size=size)
        if real:
            self._lead(add, "smash", 0, 1.4, 1, "real concrete smashed: the moment it gives", under=7, size=0.45 * size, count=2)
        else:
            self._picked(self._first, {"/real-break": 3, "/knock": 5, "/splits": 3, "/sub": -4, "/breaks": 4, "/burst": 2, "/push": 3})
        after = len(self.d["layers"])
        g = (lambda d: gain + d - (9 if real else 0)) if isinstance(gain, (int, float)) else (lambda d: d)
        self.thud(w0 + 0.4, size=0.9 * size, material=hard, bounces=1, gain=g(-4), pan=-0.2, name=f"{name}-slab")
        falls = max(1.6, 0.8 * seconds)
        self.crumble(w0 + (0.24 if real else 0.3), falls, size=size, material=material, gain=gain if real else g(-1), pan=pan, name=f"{name}-falls", lead=real)
        self.boulders(w0 + 0.6, max(0.8, 0.55 * seconds), count=3, size=size, material=hard, gain=g(-6), name=f"{name}-rocks")
        if not real:
            self._picked(after, {"-slab/landing": 3, r"-rocks(-3)?/landing": 3, "-falls/ground": -4, "-falls/cracks": -7, "-falls/falling": -5, "-falls/real-rubble": -4})  # small clicks are fire, not stone
        return self

    @block("breaking", "pieces raining down after a blast. lead=True is a second version with real falling stones in front")
    def debris(self, at, seconds: float = 2.0, material: str = "stone", size: float = 1.5, gain=0, pan=0, name="debris", lead: bool = False):
        add, w, _ = self._set(name, at, gain, pan, "destruction")
        add("pieces", "rubble", 0, seconds, -6, "landing, bouncing, settling", material=material, size=size)
        if lead and self._shelf and material in ("stone", "concrete", "dirt"):
            self._lead(add, "scree", 0, min(5.0, 1.2 * seconds), [[0, -4], [0.5 * seconds, -10], [1.2 * seconds, -26]], "real stones coming down", part="real", size=0.7 * size, fade=(0.02, 0.4 * seconds))
        else:
            self._real(add, BREAKS.get(material, "stone"), 0, seconds, [[0, -9], [0.5 * seconds, -14], [seconds, -24]], "real ones among them", size=size, rate=[[0, 16], [seconds, 2]])
        return self

    def _lands(self, add, t, z, material, g, floor="stone", grit=True):
        """One heavy thing meets the ground. Only a little depth under it: more is a blast."""
        add("landing", "drop", t, 0.9, g, f"{material} on {floor}", material=material, floor=floor, size=z, hard=min(0.9, 0.35 + 0.05 * z))
        self._real(add, material, t, 1.0, g - 6, f"real {material}", size=max(0.6, 0.6 * z), count=3)
        if z > 3 and grit:  # only the first and only a big one: a soft low note under every stone is a pot of bubbles
            add("weight", "sub", t + 0.004, 0.22, g - 14, "weight", size=1, pitch=62, turn=0.2, rough=1, fade=(0, 0.15))
        if material in ("metal", "steel", "armor", "bell"):  # hollow or not, metal tells you so
            add("clank", "strike", t, 0.9, g - 5, "the clank of it", material="armor" if material == "metal" else material, size=0.8 * z, hard=0.7, ring=0.35)
        if grit:
            add("grit", "rubble", t + 0.03, 0.5, g - 13, "what it knocks loose", material=material if material in ("wood", "glass", "ice", "crystal", "bone") else "stone", size=max(0.3, z * 0.2), rate=[[0, 40], [0.3, 4]], hard=0.2)

    @block("breaking", "one heavy thing lands and bounces once or twice: a rock, a crate, a slab, a helmet. `material` is what it is made of")
    def thud(self, at, size: float = 3, material: str = "stone", bounces: int = 2, floor: str = "stone", gain=0, pan=0, name="thud"):
        rng, t, g = np.random.default_rng(int(digest("rock", self.d["seed"], name, len(self.d["layers"]))[:8], 16)), 0.0, 0.0
        dull = material in ("stone", "concrete", "ice", "bone")
        for i in range(1 + max(0, int(bounces))):
            add, w, _ = self._set(name, self.when(at) + round(t, 3), gain, pan, "destruction")
            self._lands(add, 0, size, material, -1 + g, floor, i == 0)
            if dull and i == 0:
                add("grind", "scrape", 0.02, 0.3 + 0.05 * size, [[0, -17], [0.08, -15], [0.3 + 0.05 * size, -36]], "it slides the last bit", material=material, size=min(10, size), speed=0.5, rough=1)
            if dull:  # rock hardly springs back: it tips over, meets the ground with a smaller edge and grinds to a stop. Two alike landings are a ball
                t += 0.17 * (size / 3) ** 0.2 * 0.75 ** i * rng.uniform(0.75, 1.3)
                size *= rng.uniform(0.35, 0.6)
                g -= 5
                continue
            t += 0.3 * (size / 3) ** 0.3 * 0.6 ** i * rng.uniform(0.85, 1.15)
            g -= 8
        return self

    @block("breaking", "big pieces landing one after another, each with its own weight, from every side: boulders, slabs, crates, chunks of ice")
    def boulders(self, at, seconds: float = 2.0, count: int = 6, size: float = 4, material: str = "stone", floor: str = "stone", gain=0, pan=0, name="boulders"):
        """Uneven on purpose: an even stream of pieces is taken for rain, single landings are taken for stones."""
        rng = np.random.default_rng(int(digest("rock", self.d["seed"], name, len(self.d["layers"]))[:8], 16))
        for i, u in enumerate(np.sort(np.clip((np.arange(count) + rng.uniform(0.1, 0.9, count)) / count, 0, 1))):
            z, side = size * float(rng.choice([0.45, 0.6, 0.8, 1.0, 1.25]) if count > 2 else 1.0), float(np.clip(pan + rng.uniform(0.25, 0.75) * (-1) ** i, -1, 1))
            add, w, _ = self._set(name, self.when(at) + round(float(u) * seconds, 3), round(gain - 8 + 5 * (z / size - 0.45) - 5 * float(u), 1), round(side, 2), "destruction")
            self._lands(add, 0, z, material, 0, floor)
        return self

    @block("breaking", "spikes shoot up out of the ground one after another: crystal, ice, stone, bone")
    def spikes(self, at, seconds: float = 0.5, count: int = 5, size: float = 3, material: str = "crystal", gain=0, pan=0, name="spikes"):
        """Each one: the ground cracks, it rushes up, and it stops with a ring. The last is the biggest."""
        t0, glassy, clear = self.when(at), material in ("crystal", "ice", "glass"), material in ("crystal", "glass")
        for i in range(count):
            u, z, last = i / max(1, count - 1), size * (0.55 + 0.45 * (i + 1) / count), i == count - 1
            side = float(np.clip(pan + 0.6 * u * (-1) ** i, -1, 1))
            uneven = 0 if i == 0 or last else 0.36 * seconds / max(1, count - 1) * (0, 1, -0.7, 0.5, -1)[i % 5]  # even gaps are a machine gun
            add, w, _ = self._set(name, t0 + round(u ** 0.85 * seconds + uneven, 3), round(gain - 4 + 4 * (i + 1) / count, 1), round(side, 2), "destruction")
            add("rush", "whoosh", -0.12, 0.36, 0, "it shoots up", "movement", size=z * 1.3, speed=2, peak=0.7, edge=0.25)
            add("ring", "strike", 0.06, 0.5 + 0.15 * z, -12 if clear else -6 if glassy else -10, "and stands there, ringing", material=material, size=z * (1.25 - 0.13 * (i % 4)), hard=0.8 if clear else 0.5 if glassy else 0.15, ring=0.35 if clear else 0.8)
            if clear:  # ringing alone is a musical instrument: it has to break something on its way up
                add("burst", "shatter", 0, 0.5 + 0.1 * z, -3, "it breaks through", material=material, size=z * 0.8, count=int(26 + 8 * z), ring=0.5)
            if last:
                add("ground", "boom", 0, 1.2, -7, "the biggest one shakes the floor", size=z * 0.75, hard=0.1, bright=0.1)
        add, w, _ = self._set(name, t0, gain, pan, "destruction")  # what holds them together: one tear running through the ground
        add("below", "rumble", -0.25, seconds + 0.9, -3, "it works its way under the floor", size=size * 0.75, rate=16, rough=0.8, fade=(0.15, 0.5))
        add("splinters", "rubble", -0.1, seconds + 0.8, -8, "the floor breaks up around them", material="crystal" if glassy else "dirt" if material == "stone" else material, size=max(0.3, size * 0.3), rate=[[0, 60], [seconds, 220], [seconds + 0.8, 20]], fade=(0.15, 0.4))
        return self

    @block("breaking", "cloth or silk or space being ripped")
    def tear(self, at, seconds: float = 0.7, material: str = "cloth", size: float = 1.5, gain=0, pan=0, name="tear"):
        add, w, _ = self._set(name, at, gain, pan, "destruction")
        soft = {"flesh": "cloth", "rubber": "cloth", "grass": "paper", "mud": "cloth", "snow": "paper", "sand": "paper", "dirt": "paper"}
        if material in ("cloth", "paper", "space", *soft):
            material = soft.get(material, material)
            add("rip", "tear", 0, seconds, -2, "thread after thread giving way", material=material, size=size)
            if material != "space":
                self._real(add, "tear", 0, seconds + 0.3, -4, "a real rip", size=0.8 * size, count=2)
            add("cloth", "cloth", 0, seconds * 1.3, -12, "the two halves swinging free", "movement", size=size, speed=2)
        elif material in ("metal", "steel", "armor", "bell"):  # sheet metal pulled apart: it screams along the edge and pops where it was riveted
            add("rip", "edges", 0, seconds, [[0, -6], [seconds * 0.7, 0], [seconds, -9]], "metal screaming along the edge", size=2 * size, speed=3, hard=0.6, rough=1.0, fade=(0.01, 0.08))
            add("give", "rubble", 0, seconds, -8, "it gives, bit by bit", material="armor", size=size, rate=[[0, 34], [seconds, 12]], hard=0.8)
            add("pop", "strike", 0, 0.35, -8, "the first rivet goes", material="armor", size=size * 1.3, hard=0.9, ring=0.2)
            add("off", "strike", seconds, 0.6, -9, "and it is off", material="armor", size=size * 1.6, hard=0.6, ring=0.35)
        else:  # nothing here has threads: it splits
            add("rip", "fracture", 0, seconds, -2, "splitting from end to end", material={"bamboo": "wood", "plastic": "glass"}.get(material, material), size=size, rate=[[0, 60], [seconds, 18]], rough=0.8)
            add("bits", "rubble", 0.05, seconds + 0.4, -13, "crumbs off the edge", material=material, size=size * 0.4, rate=[[0, 30], [seconds + 0.4, 3]])
        if material == "space":
            add("low", "sub", 0, 1.2, -9, "the hole behind it", size=size * 1.5)
        return self

    # --- energy ---
    @block("magic", "power gathers from `start` until `until`, tightening the whole way, then a breath of silence. Put the release at `until`")
    def charge(self, start, until, mood: str = "arcane", size: float = 3, power: float = 1.0, hush: float = 0.12, gain=0, pan=0, name="charge"):
        a, b = self.when(start), self.when(until)
        secs = max(0.15, float(b) - float(a) - hush)
        add, w, base = self._set(name, a, gain, pan, "abilities")
        end = b - hush
        add("rise", "charge", 0, None, [[0, -10], [secs, 0]], "it climbs and quickens", mood=mood, size=size, power=power, until=end)
        add("ground", "rumble", 0, None, [[0, -26], [secs, -11]], "the floor starts to feel it", "destruction", size=size, until=end, fade=(0.1, 0.02))
        if secs > 0.5:
            add("pull", "suck", secs - min(1.3, secs * 0.6), min(1.3, secs * 0.6), -7, "the air is drawn in", size=size, power=power)
        if mood in ("electric", "arcane") and secs > 0.4:
            add("sparks", "arc", 0, None, [[0, -30], [secs, -14 if mood == "electric" else -20]], "it spits as it fills", until=end, rate=[[0, 4], [secs, 40]], size=min(6, size), power=power)
        if secs > 0.3:
            self._made_of(add, mood, 0, secs, "rise", -3, size)
        if mood == "dark" and secs > 0.4:  # the dark does not spit. It groans, and leans on you
            add("groan", "warp", 0, None, [[0, -24], [secs, -10]], "something under it bends", until=end, size=size, turn=0.5, rough=0.7, fade=(0.1, 0.02))
        if hush:
            self.hush(end, hush, -34)
        return self

    @block("magic", "a spell goes off: a bright burst with a falling shimmer. No smoke; add an explosion for that")
    def burst(self, at, mood: str = "arcane", size: float = 3, power: float = 1.0, gain=0, pan=0, name="burst"):
        add, w, _ = self._set(name, at, gain, pan, "abilities")
        self._weigh(w, size * 0.7 * power)
        add("light", "release", 0, 1.4 + 0.2 * size, -1, "energy let go", mood=mood, size=size, power=power)
        add("snap", "crack", 0, 0.25, -11, "its edge", size=size * 0.3, bright=0.85)
        add("wave", "shockwave", 0.01, 1.0 + 0.15 * size, -9, "the push of it", size=size, bright=0.6)
        add("sub", "sub", 0, 1.0, -9, "weight under the light", size=size)
        self._made_of(add, mood, 0.01, 1.1 + 0.2 * size, "fall", -3, size)
        if mood in ("holy", "ice", "nature", "arcane"):
            add("dust", "sparkle", 0.08, 1.4 + 0.2 * size, -15, "glitter left in the air", ring=0.8, turn=-0.5)
        return self

    @block("magic", "a steady presence: a glowing blade, a shield, a held spell, a floating crystal")
    def aura(self, start, seconds: float = 3.0, mood: str = "arcane", size: float = 2, gain=0, pan=0, name="aura"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        f = min(0.5, seconds * 0.25)
        if mood == "electric":
            add("hum", "mains", 0, seconds, -27, "it hums to itself", pitch=120, rough=0.8, bright=1.0, fade=(f, f), loop=seconds > 8)
        else:
            add("hum", "aura", 0, seconds, -9, "it hums to itself", mood=mood, size=size, fade=(f, f), loop=seconds > 8)
            self._made_of(add, mood, 0, seconds, "hold", -11, size)
        if mood == "electric":
            add("sparks", "arc", 0, seconds, -9, "the current in it, and stray sparks", rate=11, power=0.8, rough=0.5, size=min(size, 1.5), fade=(f, f), loop=seconds > 4)
        if mood == "dark":  # sparks here are rain on a roof. The dark breathes
            add("bend", "warp", 0, seconds, -15, "it bends whatever is near", size=size * 1.5, turn=-0.12, rough=0.6, fade=(f, f), loop=seconds > 4)
        return self

    @block("magic", "a beam or breath of force held on")
    def beam(self, start, seconds: float = 1.6, mood: str = "electric", size: float = 3, gain=0, pan=0, name="beam"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        add("strike", "release", 0, 0.7, -5, "it lights", mood=mood, size=size)
        add("snap", "crack", 0, 0.25, -21, "its very first instant", size=size * 0.3, bright=0.8)
        add("body", "beam", 0, seconds, -2, "the stream itself", mood=mood, size=size, fade=(0.01, min(0.25, seconds * 0.3)))
        add("air", "whoosh", 0, seconds, -11, "air burning along it", size=size, speed=2, peak=0.3)
        self._made_of(add, mood, 0, seconds, "hold", -5, size)
        add("ground", "rumble", 0, seconds + 0.6, -11, "what it does to the floor", "destruction", size=size, fade=(0.03, 0.6))
        add("end", "blink", seconds - 0.25, 0.6, -13, "it cuts out", mood=mood, size=size * 0.5, turn=-2)
        return self

    @block("magic", "one bolt, bullet or blaster shot")
    def shot(self, at, mood: str = "tech", size: float = 1, gain=0, pan=0, name="shot"):
        add, w, _ = self._set(name, at, gain, pan, "weapons")
        add("bolt", "bolt", 0, 0.5 + 0.08 * size, 0, "the discharge", mood=mood, size=size)
        if mood == "tech":
            add("kick", "crack", 0, 0.2, -16, "the recoil", size=0.4 * size, bright=0.4)
        add("cry", "surge", 0, 0.35 + 0.08 * size, -2, "what is fired, falling away", mood=mood, size=0.8 * size, turn=-3.2)
        add("trail", "crescent", 0.015, 0.45 + 0.08 * size, -9, "it leaves, and the air closes behind it", size=1.2 * size, ring=0.35, turn=-1.6)
        if mood != "tech":
            self._made_of(add, mood, 0, 0.5 + 0.1 * size, "fall", -7, size)
        return self

    @block("magic", "an energy blast out of two hands: power gathers, a breath, then all of it leaves at once, tearing downward and roaring away. `at` is when it leaves; charge up to 0.5 is one breath in, more seconds gather with a sound of their own, 0 is nothing. lead=True is a second version with real current and a real blast in it")
    def energy_blast(self, at, mood: str = "tech", size: float = 4, charge: float = 0.3, seconds: float = 1.6, gain=0, pan=0, name="energy-blast", lead: bool = False):
        if charge > 0.5:  # a long gathering has a body; the last of it is always one breath in
            self.charge(f"{at}-{charge}" if isinstance(at, str) else self.when(at) - charge, at, mood=mood, size=size, power=1.2, hush=0, gain=gain - 9 if isinstance(gain, (int, float)) else gain, pan=pan, name=f"{name}-gather")
        add, w, _ = self._set(name, at, gain, pan, "abilities")
        self._weigh(w, size * 1.2)
        away = [[0, 0.0], [seconds, 0.45]] if pan == 0 else pan
        if charge > 0.05:
            breath = min(charge, 0.5)
            add("pull", "suck", -breath, breath - 0.014, -9, "one breath in: the air is pulled together and stops dead", size=min(size, 3), fade=(0.02, 0.002), send=0)
            self.hush(w - 0.014, 0.013, -40)
        add("cry", "surge", 0, seconds, 2, "the power itself: a voice tearing downward over a beam with teeth", mood=mood, size=size)
        add("kick", "boom", 0, 0.4 + 0.08 * size, [[0, -6], [0.1, -13], [0.4 + 0.08 * size, -34]], "the kick of letting go", "impacts", size=size, hard=0.95, bright=0.5, chain=[{"fx": "dense", "amount": 0.5}])
        add("weight", "sub", 0.002, 0.6 + 0.05 * size, -5, "you feel it in the chest", "impacts", size=size, pitch=62, turn=2.2)
        add("crack", "bolt", 0, 0.5, -15, "the air breaks where it starts: any louder and it is a gun", mood=mood, size=size ** 0.7)
        add("light", "release", 0.004, 0.7 + 0.08 * size, [[0, -14], [0.2, -23], [0.7 + 0.08 * size, -40]], "all that was gathered, let go", mood=mood, size=size, power=1.4)
        add("rush", "crescent", 0.02, seconds + 0.3, [[0, -17], [0.4 * seconds, -23], [seconds + 0.3, -40]], "the air torn open behind it", "movement", size=1.5 * size, ring=0.4, turn=-1.4, pan_=away)
        if lead and self._shelf:
            if mood in ("tech", "electric", "arcane", "holy"):
                self._real(add, "arc", 0, 2.0, [[0, 1], [0.5 * seconds, -6], [seconds + 0.3, -26]], "real current jumping", "arcs", size=0.5, count=3)
            self._real(add, "boom", 0, 3.0, [[0, -9], [0.5, -18], [3.0, -36]], "a real blast under the kick", "blast", size=0.4 * size)
        else:
            self._picked(self._first, {"/pull": -2, "/crack": -4, "/kick": 1, "/weight": -3, "/cry": 2, "/light": 6, "/rush": 5})  # the voice leads; a snap in front makes it a gun
        self._made_of(add, mood, 0.02, 0.6 * seconds, "fall", -14, size)
        return self

    @block("magic", "something thrown or fired travels from `start` and arrives at `hit`: it hisses past and swells")
    def flight(self, start, hit, mood: str | None = "fire", size: float = 2, gain=0, pan=0, name="flight"):
        a, b = self.when(start), self.when(hit)
        add, w, _ = self._set(name, a, gain, pan, "movement")
        secs = max(0.08, float(b) - float(a))
        add("air", "whoosh", 0, None, -4, "it cuts through the air", size=size, speed=2.4, peak=0.8, edge=0.3, until=b)
        if mood == "fire":
            add("flame", "fire", 0, None, [[0, -14], [secs, -6]], "fire streaming off it", until=b, size=size, crackle=0.06, fade=(0.02, 0.02))
        elif mood:
            add("glow", "charge", 0, None, -10, "what it is made of", until=b, mood=mood, size=size, turn=0.5)
        return self

    @block("magic", "a seal, rune or magic circle stamps itself into the world: a deep bell, weight and rising light")
    def seal(self, at, mood: str = "holy", size: float = 4, gain=0, pan=0, name="seal"):
        add, w, _ = self._set(name, at, gain, pan, "abilities")
        self._weigh(w, size * 0.7)
        add("bell", "strike", 0, 3.2 + 0.2 * size, -5, "struck once, enormous", material="bell", size=size * 0.8, hard=0.7, ring=0.7)
        add("stamp", "boom", 0, 1.4 + 0.1 * size, -5, "it lands", size=size, hard=0.6, bright=0.3)
        add("sub", "sub", 0, 1.3, -6, "you feel it in the floor", size=size)
        add("light", "release", 0, 1.8, -8, "the lines catch light", mood=mood, size=size)
        add("dust", "sparkle", 0.04, 1.8, -14, "sparks climbing off it", ring=0.9, turn=0.6)
        return self

    @block("magic", "a portal or rift opens and stays open; it snaps shut at the end")
    def portal(self, start, seconds: float = 3.0, mood: str = "dark", size: float = 4, gain=0, pan=0, name="portal"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        add("open", "tear", 0, 0.7, 1, "the hole opens", material="space", size=size, speed=1.4)
        add("sub", "sub", 0.02, 1.4, -3, "the drop behind it", size=size)
        add("hum", "aura", 0.1, seconds - 0.1, -13, "the other side", mood=mood, size=size, fade=(0.3, 0.15))
        add("wind", "wind", 0.05, seconds - 0.05, -15, "air pouring through", "ambience", speed=2.4, howl=0.7, fade=(0.3, 0.1))
        add("pulse", "throb", 0.05, seconds - 0.05, -13, "it breathes", mood=mood, size=size, rate=2.2, bright=0.4, fade=(0.2, 0.1))
        add("bend", "warp", 0.05, seconds - 0.05, -17, "space bending round it", size=size, fade=(0.3, 0.1))
        add("shut", "blink", seconds - 0.45, 0.9, 1, "it closes", mood=mood, size=size, turn=-2)
        return self

    @block("magic", "a teleport, a dodge, a vanish")
    def blink(self, at, mood: str = "arcane", size: float = 1.5, gain=0, pan=0, name="blink"):
        add, w, _ = self._set(name, at, gain, pan, "movement")
        add("snap", "blink", -0.36, 0.9, -1, "gone, and here", mood=mood, size=size)
        add("air", "crack", 0, 0.2, -13, "the air closing", size=0.6 * size, bright=0.4)
        return self

    @block("magic", "a black hole: `start` it bends space, at `collapse` it swallows everything, silence, and at `burst` it lets go. Leave burst out if it never does")
    def black_hole(self, start, collapse, burst=None, size: float = 8, debris: str = "stone", gain=0, name="black-hole"):
        a, c = self.when(start), self.when(collapse)
        add, w, _ = self._set(name, a, gain, 0, "abilities")
        secs = max(0.4, float(c) - float(a))
        add("pulse", "throb", 0, None, [[0, -18], [secs * 0.3, -9], [secs * 0.75, -5], [secs, 1]], "gravity breathing, quicker and quicker", until=c, mood="gravity", size=size, rate=[[0, 1.6], [secs * 0.6, 3.6], [secs, 13]], bright=[[0, 0.3], [secs, 0.9]], fade=(0.1, 0.01))
        add("streaks", "orbiters", secs * 0.05, None, [[0, -20], [secs * 0.3, -11], [secs * 0.75, -6], [secs * 0.95, 1]], "light whipping round it, from ear to ear", until=c, size=size, rate=[[0, 0.45], [secs * 0.7, 1.1], [secs * 0.95, 4.2]], count=8, fade=(0.2, 0.01))
        add("bend", "warp", 0, None, [[0, -22], [secs * 0.3, -14], [secs * 0.8, -8], [secs, -3]], "pitches sliding down for ever", until=c, size=size, turn=-0.5, rough=0.7, fade=(0.2, 0.02))
        add("hum", "aura", 0, None, [[0, -22], [secs, -7]], "the thing itself", until=c, mood="gravity", size=size, fade=(0.3, 0.02))
        add("ground", "rumble", 0, None, [[0, -26], [secs, -11]], "the arena shaking loose", "destruction", until=c, size=size, rough=0.7)
        add("orbit", "rubble", secs * 0.25, None, [[0, -22], [secs * 0.75, -11]], "stones lifting and circling", "destruction", until=c, material=debris, size=1.6, rate=[[0, 6], [secs * 0.75, 44]], chain=[{"fx": "orbit", "rate": [[0, 0.3], [secs, 1.7]]}])
        add("wind", "wind", secs * 0.1, None, [[0, -26], [secs * 0.9, -11]], "air dragged in", "ambience", until=c, speed=3, howl=0.6, gust=0.4)
        if burst is not None:
            b = self.when(burst)
            hush = min(0.28, max(0.1, (float(b) - float(c)) * 0.4))
            self.layer(f"{name}/swallow", "suck", c, None, 1 + gain, why="everything goes in at once", bus="abilities", until=b - hush, size=size, power=1.6, priority=5)
            self.layer(f"{name}/tighten", "charge", c, None, -5 + gain, why="squeezed past breaking", bus="abilities", until=b - hush, mood="gravity", size=size, power=1.5, turn=2.4)
            self.hush(b - hush, hush, -60)
            self.explosion(b, size, "gravity", debris, fire=False, gain=gain + 1, name=f"{name}-burst")
            self.layer(f"{name}/after", "warp", b + 0.3, 3.0, -12 + gain, why="space settling back", bus="abilities", size=size, turn=0.4, fade=(0.5, 2.0))
        else:
            add("swallow", "suck", secs - 1.0, 1.0, 0, "the last of it goes in", size=size, power=1.4)
        return self

    @block("magic", "glitter, healing, a wish: tiny bells")
    def sparkle(self, at, seconds: float = 1.6, turn: float = 0.4, ring: float = 0.8, gain=0, pan=0, name="sparkle"):
        add, w, _ = self._set(name, at, gain, pan, "abilities")
        add("bells", "sparkle", 0, seconds, -7, "light, made audible", turn=turn, ring=ring)
        return self

    @block("magic", "time stops at `at` for `seconds`: the world is sucked away, one tick hangs, everything is dull until it starts again")
    def time_stop(self, at, seconds: float = 2.0, gain=0, name="time-stop"):
        add, w, _ = self._set(name, at, gain, 0, "abilities")
        add("stop", "suck", -0.5, 0.5, -3, "the world draws breath", size=5, power=1)
        add("bell", "strike", 0, 3.0, -5, "the moment itself", material="bell", size=3, hard=0.5, ring=0.8)
        add("sub", "sub", 0, 1.6, -5, "everything stops", size=6, turn=2)
        add("tick", "clockwork", 0.35, max(0.4, seconds - 0.4), -11, "the only thing still moving", rate=1.6, size=2, ring=0.6)
        self.d["moments"].append({"do": "muffle", "at": (w + 0.12).text(), "seconds": round(seconds - 0.15, 3), "hz": 900})
        add("again", "whoosh", seconds - 0.25, 0.5, -6, "time runs again", size=5, speed=2)
        return self

    @block("magic", "clockwork: gears and ticking, steady or speeding up")
    def clock(self, start, seconds: float = 2.0, rate=3.0, size: float = 1.5, material: str = "metal", gain=0, pan=0, name="clock"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        add("ticks", "clockwork", 0, seconds, -7, "wheel after wheel", rate=rate, size=size, material=material)
        return self

    # --- electricity and fire ---
    @block("electric", "a lightning strike: near ones rip and crack, far ones roll")
    def lightning(self, at, size: float = 3, height: float = 300, gain=0, pan=0, name="lightning"):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        self._weigh(w, size * 1.1)
        if height < 1500:
            add("strike", "zap", 0, 1.4, 0, "the bolt", size=size, power=1.2)
            self._real(add, "spark", 0, 1.0, -9, "real sparks", "real-sparks", size=0.6 * size, rate=[[0, 40], [0.6, 4]])
            add("sub", "sub", 0.01, 1.2, -6, "the ground takes it", size=size)
        add("thunder", "thunder", 0.02, 3.0 + size * 0.4, -3, "the sky after it", size=min(6, size * 0.7), height=height)
        self._real(add, "thunder", 0.03, 4.0 + size * 0.5, -5, "a real sky", size=max(0.6, 0.4 * size), fade=(0.01, 2.0))
        return self

    @block("electric", "electricity crawling over something")
    def electricity(self, start, seconds: float = 2.0, power: float = 1.0, size: float = 1.5, rate=14, gain=0, pan=0, name="electricity"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        add("arcs", "arc", 0, seconds, -6, "snaps and buzz", power=power, size=size, rate=rate, fade=(0.03, 0.1))
        self._real(add, "spark", 0, seconds, -10, "real sparks", size=size, rate=min(40, 0.8 * (rate if isinstance(rate, (int, float)) else 14)), fade=(0.03, 0.1))
        return self

    @block("fire", "a fire burning")
    def fire(self, start, seconds: float = 3.0, size: float = 2, gain=0, pan=0, name="fire"):
        add, w, _ = self._set(name, start, gain, pan, "ambience")
        add("flames", "fire", 0, seconds, -7, "licking and snapping", size=size, fade=(min(0.3, seconds * 0.2), min(0.8, seconds * 0.3)), loop=seconds > 8)
        self._real(add, "flame", 0, seconds, -11, "a real fire", size=0.7 * size, fade=(min(0.3, seconds * 0.2), min(0.8, seconds * 0.3)))
        return self

    @block("fire", "fire that moves: a burning blade swung, a torch swept past, a stream of flame held on, a fireball roaring by. swings=0 is a steady stream")
    def blaze(self, start, seconds: float = 1.5, size: float = 2, swings: int = 0, power: float = 1.0, gain=0, pan=0, name="blaze"):
        """Moving air tears at the flames: with every swing they dip, then roar. `swings` spreads that many over the time."""
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        fade = (min(0.12, seconds * 0.2), min(0.5, seconds * 0.35))
        if swings:
            step, dips = seconds / swings, []
            for i in range(int(swings)):
                m = (i + 0.5) * step
                dips += [[round(max(0.0, m - 0.3 * step), 3), -13], [round(m, 3), -1], [round(m + 0.3 * step, 3), -10]]
                add(f"tear-{i + 1}", "whoosh", m - 0.28 * step - 0.05, min(0.9, 0.6 * step + 0.1), -6 + min(power, 2), "the flames are torn along", size=1.6 * size, speed=1.6, peak=0.5, edge=0.0, rough=0.9, pan_=round(float(np.clip(pan + 0.5 * (-1) ** i, -1, 1)), 2))
        else:
            dips = [[0, -8], [min(0.15, seconds * 0.2), 0], [seconds * 0.8, -2], [seconds, -8]]
        add("flames", "fire", 0, seconds, dips, "burning and spitting", size=size * 1.3, crackle=0.7, rough=0.7, fade=fade)
        self._real(add, "flame", 0, seconds, [[p[0], p[1] - 6] for p in dips], "a real fire", size=size, fade=fade)
        add("roar", "wind", 0, seconds, [[p[0], p[1] - 9 + min(power, 2)] for p in dips], "the roar of it", speed=2.2 + power, gust=0.8, howl=0, bright=0.35, fade=fade, chain=[{"fx": "tremolo", "rate": 13, "depth": 0.4, "shape": "random"}, {"fx": "lowpass", "hz": 900}])
        add("push", "beam", 0, seconds, -16 + 2 * min(power, 2), "heat pushing", mood="fire", size=size, fade=fade)
        return self

    @block("fire", "flames burst to life or roar out: a fire breath, a fist catching light")
    def ignite(self, at, seconds: float = 1.6, size: float = 3, gain=0, pan=0, name="ignite"):
        add, w, _ = self._set(name, at, gain, pan, "abilities")
        add("whoomp", "shockwave", -0.02, 0.9 + 0.1 * size, -4, "air catching", size=size, bright=0.5)
        self._real(add, "ignite", -0.02, 2.0, -5, "real flames catching", size=0.7 * size, count=2)
        add("rush", "whoosh", -0.1, seconds, -6, "flame rushing out", size=size, speed=1.2, peak=0.2, rough=0.8)
        add("flames", "fire", 0, seconds + 0.5, -7, "and burning", size=size * 1.2, crackle=0.45, rough=0.8, fade=(0.04, min(0.8, seconds * 0.5)))
        add("sub", "sub", 0, 0.8, -10, "weight in the flame", size=size)
        return self

    # --- water ---
    @block("water", "a splash, from a stone to a whale. `crystal` 0 to 1 makes the drops ring like glass")
    def splash(self, at, size: float = 2, height: float | None = None, crystal: float = 0.0, gain=0, pan=0, name="splash", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "water", distance)
        add("water", "splash", 0, 1.8 + 0.45 * size, 0, "slap, gulp, spray and falling drops", size=size, height=height, crystal=crystal)
        self._real(add, "splash", 0, 2.6, -5, "real water", size=0.8 * size, count=1 + (size > 1.5))
        if size > 2.5:
            add("weight", "boom", 0, 1.0 + 0.2 * size, -9, "how much water moved", size=size * 0.8, hard=0.2, bright=0.15, rough=0.2)
            add("rain", "rain", 0.35 + 0.05 * size, 1.4 + 0.35 * size, -18, "it rains back down", size=2, material="water", fade=(0.4, 1.2))
        if crystal > 0.2:
            add("glass", "sparkle", 0.05, 1.6 + 0.2 * size, -20 + 6 * crystal, "drops like little glasses", ring=0.6, turn=-0.5, rate=[[0, 24], [1.2, 9], [1.6 + 0.2 * size, 2]])
        return self

    @block("water", "something huge comes up out of the water: pressure below, the surface bursts, water pours off it")
    def breach(self, at, size: float = 6, crystal: float = 0.0, seconds: float = 2.6, gain=0, pan=0, name="breach"):
        add, w, _ = self._set(name, at, gain, pan, "water")
        self._weigh(w, size * 1.1)
        add("below", "underwater", -0.9, 1.1, [[0, -20], [0.9, -5]], "something is coming", size=size, rough=0.9, fade=(0.2, 0.1))
        add("push", "rumble", -0.8, 1.6, [[0, -24], [0.8, -7]], "the sea bed shakes", "destruction", size=size)
        add("burst", "splash", 0, 2.4 + 0.3 * size, 1, "the surface breaks", size=size, hard=0.8, crystal=crystal)
        self._real(add, "splash", 0, 3.0, -4, "real water", size=0.6 * size, count=4)
        add("second", "splash", 0.16, 2.6 + 0.25 * size, -4, "the rest of it follows", size=min(12, size * 1.3), hard=0.4, height=8 + 9 * size, crystal=crystal * 0.6)
        add("weight", "boom", 0, 1.8 + 0.2 * size, -5, "tons of water thrown aside", "impacts", size=size, hard=0.3, bright=0.2, rough=0.3)
        add("sub", "sub", 0.01, 1.4, -7, "you feel it in the boat", "impacts", size=size)
        add("body", "whoosh", -0.05, 1.3, -8, "its body rising past you", "movement", size=size * 1.2, speed=1, peak=0.35)
        add("pouring", "rain", 0.3, seconds + 0.6, -12, "water streaming off it", size=3.5, material="water", fade=(0.3, 1.2))
        add("streams", "stream", 0.4, seconds, -15, "gushing back into the sea", size=4, crystal=crystal, fade=(0.3, 1.0))
        if crystal > 0.2:
            add("glass", "sparkle", 0.05, seconds + 0.6, -17 + 5 * crystal, "every drop rings", ring=0.9, turn=-0.3, rate=[[0, 12], [seconds, 3]])
        return self

    @block("water", "a big body goes back under: slap, a deep closing gulp, bubbles")
    def dive(self, at, size: float = 5, crystal: float = 0.0, gain=0, pan=0, name="dive"):
        add, w, _ = self._set(name, at, gain, pan, "water")
        self._weigh(w, size * 0.8)
        add("slap", "splash", 0, 2.2 + 0.35 * size, 0, "it hits the water", size=size, hard=0.9, crystal=crystal)
        self._real(add, "splash", 0, 3.0, -4, "real water", size=0.6 * size, count=3)
        add("weight", "boom", 0, 1.4 + 0.15 * size, -6, "the weight of it", "impacts", size=size, hard=0.4, bright=0.2, rough=0.3)
        add("under", "underwater", 0.25, 2.2, -14, "going down", size=size, rate=60, fade=(0.2, 1.2))
        add("rain", "rain", 0.4, 2.0, -18, "drops falling back", size=2, material="water", fade=(0.3, 1.2))
        if crystal > 0.2:
            add("glass", "sparkle", 0.05, 2.2, -20 + 6 * crystal, "drops like little glasses", ring=0.6, turn=-0.6)
        return self

    @block("water", "the sea or a shore, for as long as you like")
    def sea(self, start=0.0, seconds: float | None = None, size: float = 1.5, crystal: float = 0.0, wind: float = 0.6, gain=0, name="sea"):
        secs = seconds or self.seconds - float(self.when(start))
        add, w, _ = self._set(name, start, gain, 0, "ambience")
        f = min(0.6, secs * 0.15)
        add("waves", "waves", 0, secs, -11, "swells building and breaking", size=size, crystal=crystal, fade=(f, f), loop=secs > 16)
        if wind:
            add("wind", "wind", 0, secs, -20 + 4 * wind, "air over the water", speed=0.8 + wind, howl=0.15, fade=(f, f), loop=secs > 16)
        add("lapping", "stream", 0, secs, -23, "small water close by", size=0.6, crystal=crystal, fade=(f, f), loop=secs > 6)
        return self

    @block("water", "the camera or player is under the surface: everything goes dull, bubbles and pressure")
    def underwater(self, start, seconds: float = 2.0, size: float = 2, gain=0, name="underwater"):
        add, w, _ = self._set(name, start, gain, 0, "ambience")
        add("pressure", "underwater", 0, seconds, -7, "pressure in the ears", size=size, fade=(0.05, 0.2), loop=seconds > 8)
        self.d["moments"].append({"do": "muffle", "at": w.text(), "seconds": round(seconds, 3), "hz": 1500})
        return self

    # --- creatures and people ---
    @block("creatures", "a roar: it draws breath, then chest, throat and shriek together. who: dragon, wyrm, lion, bear, demon, bird, or void: torn, echoing, not of this world")
    def roar(self, at, seconds: float = 2.4, who: str = "dragon", size: float = 6, scream: float | None = None, rough: float = 0.95, wet: float = 0.0, gain=0, pan=0, name="roar", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "creatures", distance)
        self._weigh(w, size * 1.15)
        if who == "void":  # three voices that do not agree, and the end of the world answering
            far = {"fx": "space", "kind": "canyon", "wet": 0.35, "dry": 1}
            add("torn", "roar", 0.03, seconds * 0.92, -4, "a scream dragged up and let sink", who="lion", size=3, rough=1.0, scream=1.0, open=1.0,
                chain=[{"fx": "speed", "rate": [[0, 0.82], [seconds * 0.18, 1.22], [seconds * 0.5, 1.0], [seconds, 0.68]]}, {"fx": "eq", "hz": 2500, "gain": 8, "q": 0.7, "kind": "highshelf"}, far])
            add("cry", "screech", seconds * 0.1, seconds * 0.75, -8, "the unearthly part", size=3, rough=0.35, pitch=640, turn=-0.9, chain=[{"fx": "chorus", "depth": 6, "rate": 0.7, "voices": 3, "blend": 0.4}, far])
            add("echo", "roar", min(0.55, seconds * 0.4), seconds, -12, "it comes back from the far end of nowhere", who="void", size=size * 1.3, rough=1.0, scream=0.6,
                chain=[{"fx": "lowpass", "hz": 1500}, {"fx": "space", "kind": "canyon", "wet": 1, "dry": 0.2}])
        add("breath", "growl", -0.42, 0.5, -15, "it draws breath", who=who, size=size, breath=2.0, rough=0.6)
        add("voice", "roar", 0, seconds, 1, "the roar", who=who, size=size, scream=scream, rough=rough)
        if who in ("dragon", "wyrm") and (scream is None or scream > 0.3):
            add("shriek", "screech", seconds * 0.08, seconds * 0.8, -13, "a second voice, torn and high, that does not agree with the first", size=min(6, 1 + size * 0.4))
        if size > 2.5:
            add("under", "roar", 0.05, seconds * 0.9, -14, "a second, deeper throat makes it huge; gone before the voice is, or it drives off like a car", who=who, size=min(12, size * 2.2), pitch=round(max(48, 165 / size ** 0.4), 1), scream=0, rough=min(1, rough + 0.05))
            add("force", "shockwave", 0.1, min(3, seconds), -24, "the push of its breath", size=size * 0.7)
            add("floor", "rumble", 0.08, seconds * 0.7, -34, "the ground answers", "destruction", size=size, fade=(0.15, min(1.2, seconds * 0.5)))
        if wet:
            add("spit", "stream", 0.05, seconds * 0.8, -18 + 6 * wet, "water flung from its jaws", "water", size=1.5, fade=(0.1, 0.5))
        return self

    @block("creatures", "a low growl close by")
    def growl(self, at, seconds: float = 1.8, who: str = "dragon", size: float = 5, gain=0, pan=0, name="growl"):
        add, w, _ = self._set(name, at, gain, pan, "creatures")
        add("throat", "growl", 0, seconds, -4, "it knows you are there", who=who, size=size)
        add("deep", "growl", 0.03, seconds * 1.1, -10, "the size of it", who=who, size=min(12, size * 2))
        return self

    @block("creatures", "a thin shriek: a bird of prey, a ghost, a small dragon")
    def screech(self, at, seconds: float = 0.9, size: float = 1.2, gain=0, pan=0, name="screech"):
        add, w, _ = self._set(name, at, gain, pan, "creatures")
        rate = 1.5 / max(size, 0.2) ** 0.25  # a throat in it, too small and too fast to be a person. The cry alone is a skidding tyre
        add("throat", "cry", 0, seconds, -3, "a throat tearing", chain=[{"fx": "speed", "rate": round(rate, 3)}, {"fx": "distort", "drive": 10}])
        add("cry", "screech", 0, seconds, -8 if size <= 2.5 else -17, "high and torn over it", size=min(size, 2.5))
        if size > 2.5:
            add("chest", "roar", 0.02, seconds, -2, "there is a body behind it", who="demon", size=size * 0.5, rough=1.0, scream=0.8)
        return self

    @block("creatures", "jaws snap shut on something: a lunge, teeth, meat and a gulp")
    def bite(self, at, size: float = 4, material: str = "bone", swallow: bool = True, gain=0, pan=0, name="bite"):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        add("lunge", "whoosh", -0.3, 0.42, -6, "the head coming in", "movement", size=size, speed=2, peak=0.8)
        add("teeth", "strike", 0, 0.5, -3, "teeth meeting", material=material, size=size * 0.7, hard=0.95, ring=1.4)
        add("jaw", "strike", 0.022, 0.6, -6, "the jaw behind them", material="wood", size=size * 0.9, hard=0.8)
        add("snap", "crack", 0, 0.25, -6, "the snap", size=size * 0.4, bright=0.6)
        add("meat", "punch", 0.01, 0.4, -7, "what was in the way", power=1.6, size=size * 0.5)
        self._real(add, "bone", 0, 0.8, -5, "real bones", size=0.6 * size, count=3)
        self._real(add, "gore", 0.02, 0.8, -9, "real, and wet", "real-meat", size=0.5 * size, count=2)
        add("sub", "sub", 0, 0.8, -7, "weight", size=size)
        if swallow:
            add("gulp", "drops", 0.36, 0.7, -13, "down it goes", size=3, rate=5, chain=[{"fx": "speed", "rate": [[0, 1], [0.5, 0.5]]}, {"fx": "lowpass", "hz": 600}])
        return self

    @block("creatures", "a huge body moving through the air or over the ground: scales, mass, displaced air")
    def body(self, start, seconds: float = 1.6, size: float = 6, material: str = "stone", gain=0, pan=0, name="body"):
        add, w, _ = self._set(name, start, gain, pan, "movement")
        add("air", "whoosh", 0, seconds, -6, "the air it moves", size=size, speed=0.8, peak=0.5, edge=0)
        add("skin", "scrape", 0.05, seconds * 0.9, -16, "scale over scale", material=material, size=size * 0.5, speed=0.6, fade=(seconds * 0.2, seconds * 0.4))
        add("mass", "rumble", 0, seconds, -13, "tons of it", size=size, fade=(seconds * 0.25, seconds * 0.4))
        return self

    @block("creatures", "wings beating, or one great flap")
    def wings(self, start, seconds: float = 2.0, size: float = 4, gain=0, pan=0, name="wings"):
        add, w, _ = self._set(name, start, gain, pan, "movement")
        add("beats", "flap", 0, seconds, -4, "leather and air", size=size)
        return self

    @block("people", "a person or crowd reacts: \"woahhh\", \"wow\", \"ahh\", \"ooh\", \"hey\", \"haha\", \"yeah\", \"woo\", \"yay\", \"boo\", \"noooo\", \"gasp\", \"scream\", \"grunt\", \"hiyah\". Repeat letters to stretch it. who: man, woman, kid, elder, giant, people, crowd")
    def say(self, at, what: str = "woahhh", who: str = "man", power: float = 0.6, seconds: float | None = None, count: int | None = None, gain=0, pan=0, name="voice", distance=None):
        from .nature import SAYINGS, saying
        word, extra = saying(what)
        if not word:
            raise FlameError(f"Flame cannot say '{what}'.", "unknown-word", fix="It knows " + ", ".join(SAYINGS) + ". For real speech import a recording.")
        natural = {"woah": 0.75, "wow": 0.6, "ah": 0.6, "ooh": 0.7, "hey": 0.45, "ha": 0.32, "no": 0.6, "gasp": 0.5, "scream": 1.2, "grunt": 0.35, "hiyah": 0.5, "yeah": 0.7, "woo": 0.8, "yay": 0.7, "boo": 0.9, "haha": 1.3}[word]
        secs = seconds or min(4.0, natural + 0.16 * extra)
        add, w, _ = self._set(name, at, gain, pan, "voices", distance)
        add(word, "voice", 0, secs, -3 if who in ("crowd", "people") else -5, f"{who}: {what}", say=word, who=who, power=power, count=count)
        return self

    @block("people", "a crowd goes wild: shouts, woos, screams, whistles and clapping over a roar of voices. size 1 is a few friends, 4 a busy server, 10 a stadium. kids= 0 to 1, how many are children")
    def cheer(self, start, seconds: float = 4.0, size: float = 4, power: float = 0.6, kids: float = 0.85, whistles: float = 0.6, clapping: float = 0.3, gain=0, pan=0, name="cheer"):
        add, w, _ = self._set(name, start, gain, pan, "voices")
        add("front", "cheer", 0, seconds, -4, "people you could point at", size=size, power=power, kids=kids, whistles=whistles, clapping=clapping, send=0.12)
        if size > 2.5:
            add("behind", "cheer", 0.12, seconds, -13, "everybody behind them", size=min(5, size), power=max(0, power - 0.2), kids=kids, whistles=0.2, clapping=clapping, send=0.3, chain=[{"fx": "lowpass", "hz": 2600}])
        return self

    @block("people", "clapping: count=1 is one pair of hands, 40 a room, 200 a hall. together=1 claps in one beat. pace is claps a second")
    def applause(self, start, seconds: float = 3.0, count: int = 40, pace: float = 4.4, together: float = 0.0, gain=0, pan=0, name="applause"):
        add, w, _ = self._set(name, start, gain, pan, "voices")
        add("hands", "claps", 0, seconds, -6, "hands", count=count, pace=pace, together=together, fade=(0.02 if together else 0.25, min(1.2, seconds * 0.4)) if count > 1 else None, send=0.12)
        return self

    @block("people", "somebody snaps their fingers, crisp and dry. power above 1 gives it the weight of a spell: a ring of air and a low push behind it")
    def snap(self, at, power: float = 1.0, gain=0, pan=0, name="snap"):
        add, w, _ = self._set(name, at, gain, pan, "voices")
        add("fingers", "fingers", 0, 0.4, 0, "finger off thumb into the palm", hard=min(1, 0.5 + 0.3 * power), send=0.1)
        if power > 1:
            add("weight", "sub", 0.004, 0.5, -20 + 5 * min(2, power), "it means something", size=1 + power, pitch=75)
            add("air", "shockwave", 0.01, 0.7, -26 + 5 * min(2, power), "the air moves", size=1 + power)
        return self

    @block("people", "whispered words, close and dry: any short line. A comma or full stop is a pause. who: woman, man, kid, elder, giant, monster")
    def whisper(self, at, what: str = "I see you", who: str = "woman", seconds: float | None = None, gain=0, pan=0, name="whisper"):
        from .mouth import length
        add, w, _ = self._set(name, at, gain, pan, "voices")
        secs = seconds or 1.25 * length(what)
        add("words", "whisper", 0, secs, -5, what, text=what, who=who, send=0.35)
        add("lips", "breath", -0.3, 0.3, -28, "the breath before it", how="in", who=who, power=0.2, send=0.2)
        return self

    @block("people", "breathing: `pace` is breaths a second (0.3 asleep, 0.5 calm, 1.4 running, 2 panic). who: man, woman, kid, elder, giant, monster. `scared` makes it shake")
    def breathe(self, start, seconds: float = 4.0, pace: float = 0.5, who: str = "man", scared: float = 0.0, wet: float = 0.0, gain=0, pan=0, name="breath"):
        add, w, _ = self._set(name, start, gain, pan, "creatures" if who == "monster" else "voices")
        rng = np.random.default_rng(int(digest(self.d["id"], self.d["seed"], name, len(self.d["layers"]))[:8], 16))
        t, i, hard = 0.0, 0, min(1.0, 0.25 + 0.4 * pace + 0.3 * scared)
        while t < seconds - 0.15:
            whole = rng.uniform(0.92, 1.08) / pace
            inn, out = min(1.6, 0.4 * whole), min(2.0, 0.5 * whole)
            g = -5 + 2.0 * rng.uniform(-1, 1) * (0.4 + scared)
            for part, at_, secs in (("in", t, inn), ("out", t + inn + 0.03 * whole, out)):
                if at_ < seconds - 0.1:
                    add(f"{part}-{i + 1}", "breath", at_, min(secs, seconds - at_), g - (2 if part == "in" else 0), "in" if part == "in" else "out", how=part, who=who, power=hard, rough=min(1.0, 0.15 + 0.6 * scared), wet=wet)
                    if who in ("man", "woman") and part == "out":
                        self._real(add, "breath", at_, min(secs * 1.2, seconds - at_), g - 9, "a real throat in it", f"real-{i + 1}", size=1.0 if who == "man" else 0.8)
            t, i = t + whole, i + 1
        return self

    # --- feet, ground, machines ---
    @block("ground", "a door. kind: open (latch, hinge, stop), close, slam, locked (the handle rattles, it does not give), knock, kick (it flies open). creak 0 to 1 is how dry the hinge is")
    def door(self, at, kind: str = "open", material: str = "wood", size: float = 3, creak: float = 0.6, seconds: float = 1.6, count: int = 3, stops: float | None = None, gain=0, pan=0, name="door"):
        kinds = ("open", "close", "slam", "locked", "knock", "kick")
        kind = mean("kind", kind, kinds)
        if kind not in kinds:
            self._stop(f"A door has no kind '{kind}'.", "Choices: " + ", ".join(kinds))
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        hinge = "metal" if material in ("metal", "steel", "armor", "bell") else "wood"

        def leaf(t, z, g, hard=0.35):  # the whole door meeting its frame: a flat, dull bang with no note in it
            add(f"leaf{t:g}", "drop", t, 0.8, g, "the door against its frame", material="armor" if hinge == "metal" else "wood", floor="metal" if hinge == "metal" else "wood", size=z, hard=hard)
            add(f"frame{t:g}", "drop", t + 0.004, 0.6, g - 6, "the wall behind it", material="wood", floor="stone", size=z * 1.4, hard=0.25)
            self._real(add, "slam", t, 1.0, g - 5, "a real one", f"real{t:g}", size=0.4 * z, count=2)

        def latch(t, g=-9):
            add(f"latch{t:g}", "click", t, 0.2, g, "the latch", material="metal", size=2.2, hard=0.8)
            add(f"bolt{t:g}", "strike", t + 0.028, 0.16, g - 8, "the bolt in its plate", material="armor", size=0.5, hard=0.6, ring=0.25)
        if kind == "open":
            swing = 0.22
            if stops:  # it swings exactly as long as the door on screen does
                swing, seconds = min(0.22, 0.2 * stops), max(0.08, stops - min(0.3, 0.2 * stops))
            latch(0)
            if creak:
                add("hinge", "creak", swing, seconds * 0.75, -9 + 6 * creak, "the hinge sticks and slips", material=hinge, size=size * 0.5, squeak=min(1.0, 0.3 + 0.5 * creak), rough=creak)
                add("hinge-2", "creak", swing + 0.03 + seconds * 0.8, seconds * 0.2, -15 + 6 * creak, "it gives a little more", material=hinge, size=size * 0.6, squeak=0.4, rough=creak)
            add("air", "whoosh", swing - 0.02, seconds, -17, "a big flat thing pushing air", "movement", size=size * 1.5, speed=0.5, edge=0)
            leaf(stops or 0.3 + seconds, size * 0.6, -14, 0.2)
        elif kind == "close":
            if creak:
                add("hinge", "creak", -seconds * 0.6, seconds * 0.55, -17 + 9 * creak, "the hinge", material=hinge, size=size * 0.5, squeak=0.4, rough=creak)
            leaf(0, size * 0.8, -6)
            latch(0.035, -10)
        elif kind in ("slam", "kick"):
            add("air", "whoosh", -0.24, 0.3, -9, "it swings", "movement", size=size * 1.4, speed=2.2, peak=0.85, edge=0.1)
            leaf(0, size * 1.3, 0, 0.6)
            add("boom", "boom", 0, 0.7, -9, "the whole room jumps", size=size * 0.6, hard=0.4, bright=0.15)
            add("rattle", "rubble", 0.05, 0.5, -17, "everything on it shakes", material="metal" if hinge == "metal" else "wood", size=0.4, rate=[[0, 40], [0.5, 4]], hard=0.4, fade=(0, 0.3))
            if kind == "kick":
                add("splinters", "fracture", 0, 0.45, -7, "the lock tears out", material="wood", size=size * 0.6, rough=0.8)
                leaf(0.33, size, -7)
            else:
                latch(0.012, -12)
        elif kind == "locked":
            for i, t in enumerate((0, 0.13, 0.31, 0.42, 0.6)[:max(2, count + 2)]):
                latch(t, -8 - 1.5 * (i % 2))
                if i % 2 == 0:
                    leaf(t + 0.05, size * 0.5, -13, 0.3)
        else:
            t = 0.0
            for i in range(max(1, count)):
                add(f"knock-{i + 1}", "strike", t, 0.3, -8 - 1.2 * (i % 2), "knuckles", material=material if material in ("wood", "metal", "steel", "stone", "glass") else "wood", size=1.2 + 0.2 * size, hard=0.4, ring=0.35)
                self._real(add, "wood" if hinge == "wood" else "metal", t, 0.5, -6 - 1.2 * (i % 2), "real knuckles", f"real-{i + 1}", take=3 + (i + 1) % 2 if hinge == "wood" else None)
                add(f"panel-{i + 1}", "drop", t, 0.5, -2 - 1.2 * (i % 2), "the panel answers", material="bone", floor="metal" if hinge == "metal" else "stone" if material == "stone" else "wood", size=0.25 + 0.05 * size, hard=0.6)
                t += 0.27 + 0.035 * ((i * 5) % 3 - 1)
        return self

    @block("ground", "something dry gives under a load: a floorboard, a hinge, a ship, a rope. size 0.5 a chair, 2 a floor, 6 a ship")
    def creak(self, at, seconds: float = 1.2, size: float = 1.5, material: str = "wood", squeak: float = 0.5, gain=0, pan=0, name="creak"):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        add("give", "creak", 0, seconds, -4, "it sticks and slips", material="metal" if material in ("metal", "steel", "armor", "bell") else "wood", size=size, squeak=squeak)
        return self

    @block("ground", "walking or running; pace is steps a second")
    def footsteps(self, start, seconds: float = 2.0, material: str = "stone", pace: float = 2.0, size: float = 1.0, wet: float = 0.0, gain=0, pan=0, name="steps"):
        add, w, _ = self._set(name, start, gain, pan, "footsteps")
        dry = 0.03 if (self.d.get("space") or {}).get("kind", "outdoor") in ("outdoor", "forest") else None  # nobody hears their own steps come back across a field
        for i in range(max(1, int(seconds * pace))):
            add(f"{i + 1}", "step", i / pace + 0.018 * ((i * 5) % 3 - 1) / pace, 0.45, -6 - 1.5 * (i % 2) - (i * 7 % 3) * 0.6, "left" if i % 2 == 0 else "right", material=material, size=size * (1 + 0.06 * ((i * 3) % 4 - 1.5)), speed=min(3, pace / 2), wet=wet, send=dry, pan_=(-0.12 if i % 2 == 0 else 0.12) + (pan if not isinstance(pan, (list, tuple)) else 0))
            under = {"stone": "step", "concrete": "step", "wood": "step", "metal": None, "steel": None, "ice": None, "glass": None}.get(material, LIKE.get(material))
            if under in ("step", "gravel"):
                self._real(add, under, i / pace + 0.018 * ((i * 5) % 3 - 1) / pace, 0.4, -11 - 1.5 * (i % 2) - (i * 7 % 3) * 0.6, "a real foot", f"real-{i + 1}", size=size, send=dry, pan_=(-0.12 if i % 2 == 0 else 0.12) + (pan if not isinstance(pan, (list, tuple)) else 0))
        return self

    @block("ground", "someone lands from a jump")
    def land(self, at, material: str = "stone", size: float = 1.0, gain=0, pan=0, name="land"):
        add, w, _ = self._set(name, at, gain, pan, "footsteps")
        add("feet", "step", 0, 0.5, -2, "both feet", material=material, size=size * 1.6, speed=2)
        self._real(add, "gravel" if LIKE.get(material) == "gravel" else "step", 0, 0.5, -6, "real feet", size=1.6 * size, count=2)
        add("weight", "sub", 0, 0.5, -10, "knees taking it", size=size)
        add("cloth", "cloth", -0.05, 0.4, -16, "clothes catching up", size=size, speed=2)
        return self

    @block("ground", "deep shaking: an earthquake, something waking up")
    def rumble(self, start, seconds: float = 3.0, size: float = 5, gain=0, name="rumble"):
        add, w, _ = self._set(name, start, gain, 0, "destruction")
        add("deep", "rumble", 0, seconds, -6, "felt before it is heard", size=size, fade=(min(0.8, seconds * 0.3), min(1.0, seconds * 0.35)), loop=seconds > 8)
        return self

    @block("machines", "an engine. rpm and load can be curves: [[0, 900], [2, 6500], [2.1, 4200]] is a pull and a gear change. lead=True is a real supercar engine at exactly those speeds: cylinders=8 screams, 10 or 12 howls")
    def engine(self, start, seconds: float = 4.0, rpm=2400, load=0.5, cylinders: int = 4, size: float = 1.0, rough: float = 0.6, turbo: float = 0, top: float | None = None, gain=0, pan=0, name="engine", lead: bool = False):
        add, w, _ = self._set(name, start, gain, pan, "vehicles")
        top = float(top or max(8000, max(p[1] for p in rpm) if isinstance(rpm, list) else rpm))

        def quiet(r):  # an engine turning slowly has strokes, not a note
            return -26 * max(0, 1 - r / (0.35 * top))
        add("body", "engine", 0, seconds, -3, "firing order, exhaust and intake", rpm=rpm, load=load, count=cylinders, size=size, rough=rough if isinstance(rpm, list) else min(1.0, rough + 0.3 * max(0, 1 - rpm / (0.3 * top))), fade=(0.03, 0.1),
            chain=[{"fx": "saturate", "drive": 8, "bias": 0.2, "blend": 0.8}, {"fx": "eq", "hz": 1400, "gain": 3, "q": 0.7}, {"fx": "eq", "hz": 3500, "gain": 3, "kind": "highshelf"}])
        add("note", "osc", 0, seconds, _join(lambda r, x: -23 + 7 * x + quiet(r), rpm, load), "the note of the exhaust, clear on a phone", shape="saw", pitch=_join(lambda r: max(10, r / 120 * cylinders), rpm), count=3, rough=0.02, fade=(0.03, 0.1),
            chain=[{"fx": "saturate", "drive": 16, "bias": 0.15}, {"fx": "tremolo", "rate": _join(lambda r: max(0.1, r / 120), rpm), "depth": 0.8, "shape": "sine"}, {"fx": "highpass", "hz": 240}, {"fx": "eq", "hz": 900, "gain": 6, "q": 1.2},
                   {"fx": "eq", "hz": 2300, "gain": 7, "q": 1.4}, {"fx": "lowpass", "hz": _join(lambda x: 2000 + 4500 * x, load), "order": 2}])
        add("growl", "osc", 0, seconds, _join(lambda r, x: -18 + 3 * x + quiet(r), rpm, load), "the uneven half beat that makes it angry", shape="saw", pitch=_join(lambda r: max(10, r / 240 * cylinders), rpm), count=2, rough=0.01, fade=(0.03, 0.1),
            chain=[{"fx": "distort", "drive": 14, "blend": 0.7, "tone": 3000}, {"fx": "highpass", "hz": 90}, {"fx": "lowpass", "hz": _join(lambda x: 1200 + 700 * x, load)}])
        if lead and self._shelf:  # the real one in front. What is made only lies under it: its clean notes beside a real engine are a siren and a synthesizer
            made = self.d["layers"][self._first:]
            self.d["layers"][self._first:] = [l for l in made if l["name"].endswith("/body")]
            for l in made:
                l["gain"] = [[p[0], round(p[1] - 12, 2), *p[2:]] for p in l["gain"]] if isinstance(l["gain"], list) else round(l["gain"] - 12, 2)
            v10 = cylinders in (5, 10, 12)  # the eight was recorded right above the engine and hisses; the ten from outside

            def open_up(r, x):  # a real one is 20 dB louder with the foot down than when it idles or coasts
                return 1 - 13 * (1 - x) ** 1.3 - 9 * max(0, 1 - r / (0.5 * top))
            add("lead", "revs", 0, seconds, _join(open_up, rpm, load), "a real engine, driven", of="v10" if v10 else "v8", rpm=rpm, load=load, fade=(0.03, 0.1),
                chain=[{"fx": "saturate", "drive": 5, "blend": 0.5}, {"fx": "eq", "hz": 3000, "gain": 4 if v10 else -6, "kind": "highshelf"}, {"fx": "lowpass", "hz": _join(lambda x: 3500 + (12500 if v10 else 8500) * x, load)}])
            strokes = cylinders / 12  # the pipe belongs to a twelve: as many strokes a second is what makes the two one car

            def chest(r, x):  # strong while it pulls from low down; the scream at the top belongs to the engine alone
                return -3 - 11 * (1 - x) - 9 * max(0, r * strokes / 3300 - 0.9) - 9 * max(0, 1 - r / (0.4 * top))
            add("pipe", "revs", 0, seconds, _join(chest, rpm, load), "the exhaust, from right behind it: chest and growl", of="pipe", rpm=_join(lambda r: max(500, r * strokes), rpm), load=load, fade=(0.03, 0.1),
                chain=[{"fx": "saturate", "drive": 8, "blend": 0.6}, {"fx": "lowpass", "hz": _join(lambda x: 900 + 2600 * x, load)}])
        if turbo:
            add("turbo", "osc", 0, seconds, _join(lambda r, x: -52 + 30 * x * turbo + 0.5 * quiet(r), rpm, load), "the turbo whistles under load", pitch=_join(lambda r: 2600 + 4600 * r / top, rpm), shape="sine", count=2, rough=0.004)
        return self

    @block("machines", "a standing car showing off: it idles, and at each of `blips` the foot goes down and up again. top 0 to 1 is how far up it goes. With lead=True a real supercar")
    def rev(self, start, seconds: float = 4.0, blips=(0.5, 1.8), top: float = 0.85, idle: float = 1050, redline: float = 8500, cylinders: int = 8, size: float = 1.0, turbo: float = 0, pops: float = 1.0, gain=0, pan=0, name="rev", lead: bool = False):
        rpm, load, lifts = [[0, idle]], [[0, 0.1]], []
        blips = sorted(float(b) for b in blips)
        for i, t in enumerate(blips):
            high = idle + (redline - idle) * min(1.0, top * (0.92 + 0.08 * (i % 2)))  # no two alike
            k = min(1.0, max(0.45, blips[i + 1] - t)) if i + 1 < len(blips) else 1.0  # two close together are both short, or they melt into one
            now = round(float(np.interp(t, [p[0] for p in rpm], [p[1] for p in rpm])))
            rpm, load = [p for p in rpm if p[0] < t] or rpm[:1], [p for p in load if p[0] < t] or load[:1]
            rpm.append([round(t, 3), now])
            rpm += [[round(t + 0.32 * k, 3), round(high * 0.93), "in"], [round(t + 0.42 * k, 3), round(high)]]
            load += [[round(t, 3), 0.1], [round(t + 0.04, 3), 1], [round(t + 0.4 * k, 3), 1], [round(t + 0.46 * k, 3), 0]]
            for later, much in ((0.66, 0.6), (0.95, 0.33), (1.35, 0.1), (1.8, 0.0)):  # it falls quickly from the top, slowly near the bottom
                rpm.append([round(t + later * k, 3), round(idle + (high - idle) * much)])
            load.append([round(t + 1.8 * k, 3), 0.1])
            lifts.append((t + 0.5 * k, 0.8 * k))
        rpm, load = [p for p in rpm if p[0] < seconds] + [[seconds, round(float(np.interp(seconds, [p[0] for p in rpm], [p[1] for p in rpm])))]], [p for p in load if p[0] < seconds] + [[seconds, 0.1]]
        base = self.when(start)
        self.engine(start, seconds, rpm=rpm, load=load, cylinders=cylinders, size=size, turbo=turbo, top=redline, gain=gain, pan=pan, name=name, lead=lead)
        for t, n in lifts:
            if lead and self._shelf and pops and t < seconds - 0.1:
                self.crackle(base + t, min(n, seconds - t), pops, gain=gain, pan=pan, name=f"{name}-crackle")
        return self

    @block("machines", "the exhaust crackles and pops after the foot comes off: recorded, the way fast cars do it. amount 0.5 a few, 1 a sports car, 2 a show-off. `rev` and `drive` with lead=True bring their own")
    def crackle(self, at, seconds: float = 0.9, amount: float = 1.0, size: float = 1.0, gain=0, pan=0, name="crackle"):
        add, w, _ = self._set(name, at, gain, pan, "vehicles")
        n = max(0.2, seconds)
        narrow = [{"fx": "width", "amount": 0.35}]
        thin = [[0, 10 * amount], [round(0.4 * n, 3), 6 * amount], [n, 1 * amount]]
        if self._shelf:
            add("pops", "real", 0, n, [[0, -7], [n, -12]], "fuel going off in the pipe", of="pop", rate=thin, size=size, bright=0.65, chain=narrow)
            add("bang", "real", 0.05, 0.5, -15 + 4 * min(2, amount), "one of them is a real bang", of="bang", size=size, chain=[{"fx": "highpass", "hz": 70}])
        else:
            add("pops", "rubble", 0, n, -12, "fuel going off in the pipe", material="wood", size=0.15 * size, rate=thin, hard=0.9, chain=[*narrow, {"fx": "saturate", "drive": 12}])
        return self

    @block("machines", "a whole car driving, gear changes and all, from its speed: 0 stands, 1 is flat out. speed=[[0, 0], [5, 1], [6, 0.6]] pulls away, then brakes. lead=True is a real supercar: cylinders=8 or 10, turbo=0, redline=8300")
    def drive(self, start, seconds: float = 6.0, speed=None, gears: int = 5, idle: float = 950, redline: float = 7600, cylinders: int = 4, size: float = 1.0, turbo: float = 0.8, pops: float = 1.0, gain=0, pan=0, name="car", lead: bool = False):
        if not speed and lead:  # every gear takes longer than the one before, as air pushes back harder and harder
            speed = [[round(seconds * q, 3), round(0.93 * (1 - (1 - q) ** 1.9), 3)] for q in np.linspace(0, 1, 13)]
        speed = speed or [[0, 0], [seconds * 0.8, 0.95], [seconds, 1]]
        ts, vs = [p[0] for p in speed], [min(1.0, max(0.0, float(p[1]))) for p in speed]
        first = [(g / gears) ** 1.25 for g in range(gears + 1)]
        rpm, load, gear, t, shifts = [], [], 0, 0.0, []
        while t <= seconds + 1e-6:
            u = float(np.interp(t, ts, vs))
            push = float(np.interp(t + 0.1, ts, vs)) - float(np.interp(t, ts, vs))
            was = gear
            if gear < gears - 1 and u > first[gear + 1] + 0.012:
                gear += 1
            elif gear and u < first[gear] - 0.03:
                gear -= 1
            low = 0 if gear == 0 else 0.42
            r = idle + (redline - idle) * min(1.0, max(0.0, low + (1 - low) * (u - first[gear]) / (first[gear + 1] - first[gear])))
            if lead:  # as the gears really lie: a long climb in first, and every change up falls less than the one before
                away = idle + (2600 if push > 0.0005 else 0) * min(1.0, u / 0.03)  # the clutch slips until the wheels have caught up
                r = min(redline, max(away, redline * u / first[gear + 1]))
            x = 1.0 if push > 0.0005 else 0.12 if u < 0.01 or push < -0.0005 else 0.45
            if gear != was and rpm:  # the throttle closes while the next gear goes in
                shifts.append((t, gear > was))
                gap = 0.07 if lead else 0.12  # a supercar's gearbox has the next gear waiting
                rpm += [[round(t, 3), rpm[-1][1]], [round(t + gap, 3), round(r)]]
                blip = 1.0 if lead and gear < was else 0.0  # changing down it gives gas for a moment, to meet the lower gear
                load += [[round(t, 3), blip], [round(t + gap - 0.02, 3), blip]]
                t += gap + 0.04
                continue
            rpm.append([round(t, 3), round(r)])
            load.append([round(t, 3), x])
            t = round(t + 0.1, 3)
        base = self.when(start)
        real = lead and self._shelf
        level = gain
        if real and isinstance(gain, (int, float)):  # in front when something happens, a step back on a long pull: that is how the big racing games keep it from wearing you out
            level, last = [[0, gain]], 0.0
            for t, up in shifts:
                if t - last > 0.5:
                    level.append([round(t - 0.02, 3), round(gain - min(3.0, 1.1 * (t - last)), 2)])
                level.append([round(t + 0.1, 3), gain + 0.5])
                last = t
            level.append([seconds, round(gain - min(3.0, 1.1 * (seconds - last)), 2)]) if seconds - last > 0.5 else None
        self.engine(start, seconds, rpm=_thin(rpm), load=_thin(load), cylinders=cylinders, size=size, turbo=turbo, top=redline, gain=level, pan=pan, name=f"{name}-engine", lead=lead)
        for t, up in shifts:
            self.gear_change(base + t, gain=gain - (4 if up else 8), pan=pan, turbo=turbo if up else 0, name=f"{name}-gear", lead=lead and up)
        if real:
            at, foot = np.array([p[0] for p in load]), np.array([p[1] for p in load])
            for t in at[1:][(foot[1:] < 0.2) & (foot[:-1] > 0.9)]:  # the foot comes off, and not for a gear
                fast = float(np.interp(t, [p[0] for p in rpm], [p[1] for p in rpm])) / redline
                if pops and fast > 0.45 and not any(abs(t - q) < 0.15 for q, _ in shifts):
                    self.crackle(base + float(t), min(1.4, seconds - float(t)) * fast, pops, gain=gain, pan=pan, name=f"{name}-crackle")
            add, w, _ = self._set(f"{name}-running", start, gain, pan, "vehicles")
            quick = [[p[0], min(1.0, max(0.0, p[1]))] for p in speed]
            add("gears", "osc", 0, seconds, _join(lambda v, x: -44 + 10 * v + 5 * x, quick, load), "the gearbox whines with the wheels, not with the engine", shape="triangle", pitch=_join(lambda v: 150 + 2300 * v, quick), count=2, rough=0.012, fade=(0.05, 0.1), chain=[{"fx": "saturate", "drive": 6}])
            add("tyres", "rumble", 0, seconds, _join(lambda v: -34 + 22 * v ** 0.8, quick), "tyres on the road, more with every step of speed", size=0.8, rough=0.8, rate=14, chain=[{"fx": "highpass", "hz": 90}])
            if vs[0] < 0.03 and np.interp(ts[0] + 1.0, ts, vs) > 0.1:
                t = next((float(q) for q in np.arange(0, seconds, 0.05) if np.interp(q, ts, vs) > 0.03), 0.0)
                add("spin", "real", t, 0.7, [[0, -13], [0.7, -30]], "the back tyres let go for a moment", of="squeal", size=1.0)
        if max(vs) > 0.4:
            self.layer(self._name(f"{name}-air") + "/rush", "wind", base, seconds, [[a, round(gain - 40 + 30 * v ** 0.7, 1)] for a, v in zip(ts, vs)], pan, "air over the body", bus="vehicles", speed=5.0, gust=0.06, howl=0.0, bright=0.7)
        return self

    @block("machines", "a fast car goes by: it comes, screams past and is gone, with the drop in pitch. `at` is when it is beside you. speed in metres a second: 30 a street, 60 a chase, 90 a race; near is how many metres away")
    def car_pass(self, at, speed: float = 60, near: float = 6, seconds: float = 4.0, rpm: float = 7000, cylinders: int = 8, gain=0, pan=0, name="car-pass", lead: bool = True):
        n, hit = max(2.5, seconds), self.when(at)
        first, h, shift = len(self.d["layers"]), n / 2, round(0.5 * n + 0.75, 3)  # it comes with the foot down, and the next gear goes in when it has just gone by
        shift = min(shift, n - 0.5)
        up = [[0, round(rpm * 0.66)], [shift, round(rpm)], [round(shift + 0.07, 3), round(rpm * 0.74)], [n, round(rpm * 0.86)]]
        foot = [[0, 1], [round(shift - 0.01, 3), 1], [shift, 0], [round(shift + 0.06, 3), 0], [round(shift + 0.08, 3), 1], [n, 1]]
        self.engine(hit - h, n, rpm=up, load=foot, cylinders=cylinders, top=max(8000, rpm * 1.1), gain=gain + 2, pan=pan, name=f"{name}-engine", lead=lead)
        self.gear_change(hit - h + shift, turbo=0, gain=gain - 2, pan=pan, name=f"{name}-gear", lead=lead)
        self.layer(self._name(f"{name}-road") + "/tyres", "rumble", hit - h, n, gain - 10, pan, "tyres on the road", bus="vehicles", size=0.8, rough=0.8, rate=14)
        self.layer(self._name(f"{name}-road") + "/hiss", "hiss", hit - h, n, gain - 15, pan, "air and tyres, close", bus="vehicles", slope=-3)
        for l in self.d["layers"][first:]:
            t = float(self.when(l["at"])) - float(hit) if isinstance(l["at"], (int, float)) else 0.0
            if l["seconds"] < n - 0.1:  # what happens behind it, once: already going away
                far = float(np.hypot(speed * max(0.0, t), near)) / near
                l["gain"] = round(l["gain"] - 20 * np.log10(far), 2) if isinstance(l["gain"], (int, float)) else l["gain"]
                continue
            l["chain"] = [*(l.get("chain") or []), {"fx": "lowpass", "hz": [[0, 2200], [round(h - 0.35, 3), 7000], [h, 16000], [round(h + 0.3, 3), 5500], [n, 1500]]}, {"fx": "flyby", "speed": speed, "near": near, "at": 0.5}]
        self.whoosh(hit, size=3 + speed / 30, speed=min(4, speed / 25), gain=gain - 8, pan=pan, name=f"{name}-air")
        return self

    @block("machines", "a car's door. kind: open (handle, latch, the seal lets go) or close (a swing of air, the thud, the latch). `at` is when the latch goes. size 0.7 a light old car, 1 a sports car, 1.8 a heavy limousine")
    def car_door(self, at, kind: str = "close", size: float = 1.0, gain=0, pan=0, name="car-door"):
        kind = mean("kind", kind, ("open", "close"))
        if kind not in ("open", "close"):
            self._stop(f"A car's door has no kind '{kind}'.", "Choices: open, close. For a door in a house: s.door")
        add, w, _ = self._set(name, at, gain, pan, "vehicles")
        panel = [{"fx": "lowpass", "hz": 2600}, {"fx": "dense", "amount": 0.3}]
        if kind == "open":
            add("handle", "click", -0.09, 0.12, -17, "the handle", material="metal", size=1.6, hard=0.6)
            add("latch", "strike", 0, 0.18, -10, "the latch springs open", material="armor", size=0.9 * size, hard=0.7, ring=0.1)
            add("panel", "drop", 0.004, 0.35, -9, "the door jumps out of its seal", material="armor", floor="wood", size=1.1 * size, hard=0.2, chain=panel)
            add("seal", "hiss", 0.01, 0.16, [[0, -22], [0.16, -36]], "rubber letting go", slope=-3)
            self._real(add, "doorpull", -0.02, 1.0, 1, "a real one", "lead", size=size)
        else:
            add("air", "whoosh", -0.3, 0.34, -20, "it swings in", "movement", size=1.6 * size, speed=1.2, peak=0.85, edge=0.05)
            add("panel", "drop", 0, 0.45, -5, "the door in its seal: heavy, dull, over at once", material="armor", floor="wood", size=1.5 * size, hard=0.3, chain=panel)
            add("weight", "sub", 0, 0.22, -9, "what makes it an expensive one", size=1.1 * size, pitch=74 / size ** 0.3, turn=0.8, fade=(0, 0.12))
            add("latch", "strike", 0.014, 0.14, -14, "the latch bites", material="armor", size=0.7 * size, hard=0.8, ring=0.08)
            self._real(add, "doorshut", 0, 1.0, 1, "a real one", "lead", size=size)
        return self

    @block("machines", "a gear change: the lever, the gears, and with a turbo its breath let go. lead=True is a fast gearbox under full power, recorded: a crack from the exhaust")
    def gear_change(self, at, turbo: float = 0.8, size: float = 1.0, gain=0, pan=0, name="gear", lead: bool = False):
        add, w, _ = self._set(name, at, gain, pan, "vehicles")
        add("lever", "strike", 0, 0.1, -15, "the lever", material="steel", size=1.1 * size, hard=0.6, ring=0.05)
        add("teeth", "strike", 0.035, 0.2, -11, "the gears meet", material="armor", size=2.4 * size, hard=0.5, ring=0.08)
        add("thump", "punch", 0.03, 0.2, -10, "the push in the back", power=0.8, size=1.6 * size)
        if lead:
            self._lead(add, "shift", 0, 0.3, 0, "a real one, under full power", under=8, size=1)
            if self._shelf:
                add("bang", "real", 0.012, 0.45, -4, "the next gear goes in with a bang", of="bang", size=0.9 * size, bright=0.6)
            add("crack", "boom", 0.01, 0.2, -13, "fuel that burns in the exhaust", size=0.5 * size, hard=1.0, bright=0.7, rough=0.7, chain=[{"fx": "highpass", "hz": 90}, {"fx": "saturate", "drive": 10}])
        if turbo:
            n = 0.25 + 0.3 * turbo
            add("breath", "hiss", 0.05, n, [[0, -8], [0.12, -9], [n, -26]], "the turbo lets its pressure go: psshh-tu-tu-tu", slope=-1, fade=(0.008, 0.08),
                chain=[{"fx": "bandpass", "hz": [[0, 5200], [n, 2100, "exp"]], "q": 1.3}, {"fx": "tremolo", "rate": [[0, 34], [n, 17]], "depth": 0.75, "shape": "sine"}])
        return self

    @block("machines", "bangs out of the exhaust when the driver lifts off")
    def backfire(self, at, count: int = 3, size: float = 1.0, gain=0, pan=0, name="backfire"):
        add, w, _ = self._set(name, at, gain, pan, "vehicles")
        t = 0.0
        for i in range(int(count)):
            z, g = size * (1.15 - 0.18 * (i % 4)), -3 * (i % 4)
            add(f"crack-{i + 1}", "crack", t, 0.12, g - 5, "burning fuel in the pipe", size=0.7 * z, hard=0.8, bright=0.6)
            add(f"bang-{i + 1}", "boom", t, 0.35, g - 6, "burning fuel in the pipe", size=0.55 * z, hard=1.0, bright=0.7, rough=0.7, chain=[{"fx": "highpass", "hz": 70}, {"fx": "saturate", "drive": 12}, {"fx": "eq", "hz": 900, "gain": 5, "q": 0.8}])
            add(f"pipe-{i + 1}", "strike", t, 0.25, g - 14, "the pipe rings", material="steel", size=1.6 * z, hard=0.7, ring=0.12)
            t += (0.09, 0.14, 0.07, 0.21)[i % 4]
        return self

    @block("machines", "tyres letting go: a drift, hard braking, a burnout. lead=True puts real ones in front")
    def skid(self, start, seconds: float = 1.5, size: float = 1.0, gain=0, pan=0, name="skid", lead: bool = False):
        add, w, _ = self._set(name, start, gain, pan, "vehicles")
        first = len(self.d["layers"])
        n, hz = seconds, 900 / size ** 0.4
        bend = [[0, 1.18], [0.1 * n, 0.95, "smooth"], [0.27 * n, 1.07, "smooth"], [0.45 * n, 0.92, "smooth"], [0.7 * n, 1.05, "smooth"], [n, 0.86, "smooth"]]
        fade = (min(0.04, n / 5), min(0.2, n / 4))
        for part, ratio, q, g, drive, side in (("squeal", 1.0, 13, -10, 22, 0.0), ("left", 1.31, 15, -13, 20, -0.15), ("right", 2.07, 11, -15, 16, 0.18)):
            add(part, "hiss", 0, n, g, "a narrow scream pushed into overload, so it tears like rubber instead of singing", pan_=max(-1, min(1, pan + side)) if not isinstance(pan, (list, tuple)) else None, slope=0, fade=fade,
                chain=[{"fx": "bandpass", "hz": [[p[0], round(p[1] * hz * ratio, 1), *p[2:]] for p in bend], "q": q, "order": 2}, {"fx": "gain", "db": 18}, {"fx": "saturate", "drive": drive, "bias": 0.2}, {"fx": "highpass", "hz": 400}, {"fx": "lowpass", "hz": 7000}])
        add("tear", "hiss", 0, n, -11, "smoke and grit", slope=-3, fade=fade, chain=[{"fx": "bandpass", "hz": 2300, "q": 0.6}, {"fx": "tremolo", "rate": 30, "depth": 0.6, "shape": "random"}])
        add("rubber", "scrape", 0, n, -14, "tread dragging", material="rubber", size=2 * size, speed=2.5, rough=0.8, fade=fade)
        if lead and self._shelf:  # real ones, one after another for as long as it lasts
            for l in self.d["layers"][first:]:
                l["gain"] = round(l["gain"] - 9, 2)
            for i in range(max(1, int(np.ceil((n - 0.4) / 0.9)))):
                add(f"lead-{i + 1}", "real", 0.9 * i, min(1.4, n - 0.9 * i), -2 - 2 * (i % 2), "real tyres letting go", of="squeal", size=size * (1 + 0.15 * (i % 3)), fade=(0.05, 0.2))
        return self

    @block("machines", "nitro, a booster, a rocket motor: a gulp of air, the kick, then burning gas that climbs")
    def nitro(self, at, seconds: float = 2.0, size: float = 1.0, gain=0, pan=0, name="nitro"):
        add, w, _ = self._set(name, at, gain, pan, "vehicles")
        self._weigh(w, 1.5 * size)
        n = min(0.45, 0.4 * seconds)

        def climb(a, b):
            return [[0, a], [n, b, "exp"], [seconds, round(b * 1.12, 1)]]
        fade = (0.02, min(0.3, seconds / 4))
        add("gulp", "suck", -0.22, 0.22, -9, "the pipe draws in", size=2 * size, power=1.6, bright=0.7)
        add("kick", "boom", 0, 0.7, -2, "it lights", size=2.2 * size, hard=0.9, bright=0.7, rough=0.8, chain=[{"fx": "saturate", "drive": 8}])
        add("snap", "crack", 0, 0.15, -7, "the first spark", size=1.4 * size, hard=0.9, bright=0.7)
        add("weight", "sub", 0, 0.8, -6, "pushed into the seat", size=2.5 * size, pitch=72, turn=1.0)
        add("flame", "fire", 0, seconds, -13, "the flame", size=3 * size, crackle=0.0, rough=1.0, fade=fade,
            chain=[{"fx": "compress", "above": -30, "ratio": 6, "attack": 0.003, "release": 0.04, "makeup": 6}, {"fx": "saturate", "drive": 16}, {"fx": "highpass", "hz": 70}, {"fx": "eq", "hz": 700, "gain": 6, "q": 0.7}, {"fx": "lowpass", "hz": 4500}])
        add("rush", "hiss", 0, seconds, -6, "gas rushing out", slope=-2, fade=fade, chain=[{"fx": "bandpass", "hz": climb(800, 2600), "q": 0.5}, {"fx": "flanger", "depth": 2, "rate": 0.35, "feedback": 0.4, "blend": 0.3}])
        add("howl", "osc", 0, seconds, -10, "the climb you feel in the stomach", shape="saw", count=2, rough=0.02, pitch=climb(85, 205), fade=fade, chain=[{"fx": "distort", "drive": 16, "blend": 0.6, "tone": 5000}, {"fx": "bandpass", "hz": climb(500, 1500), "q": 0.7}])
        return self

    @block("machines", "a vehicle crashes: snap, weight, sheet metal folding in jerks, glass, then the parts")
    def crash(self, at, size: float = 2.0, glass: bool = True, gain=0, pan=0, name="crash", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "impacts", distance)
        self._weigh(w, 1.5 * size)
        add("snap", "crack", 0, 0.15, -4, "the first instant", size=1.2 * size, hard=1.0, bright=0.6)
        add("body", "boom", 0, 0.7, -5, "two tons stop", size=1.5 * size, hard=1.0, bright=0.4, rough=0.6)
        add("weight", "sub", 0, 0.6, -7, "in the chest", size=1.6 * size, pitch=64, turn=0.8)
        add("ring", "strike", 0, 1.2, -10, "the frame", material="metal", size=2 * size, hard=0.9, ring=0.5)
        for k, (t, z, g, side) in enumerate(((0.0, size, 1, 0.0), (0.13, 0.7 * size, -2, -0.3))):  # nothing in the sheet metal may ring, or it turns into a drum kit
            n = 0.22 + 0.2 * z
            add(f"panel-{k + 1}", "strike", t, 0.3, g - 4, "a panel takes the hit", pan_=pan + side, material="armor", size=1.3 * z, hard=0.9, ring=0.07, chain=[{"fx": "saturate", "drive": 14}])
            add(f"crumple-{k + 1}", "hiss", t, n, [[0, g + 3], [round(n * 0.35, 3), g - 1], [round(n, 3), g - 22]], "and folds in jerks", pan_=pan + side, slope=-4, fade=(0.002, 0.05),
                chain=[{"fx": "tremolo", "rate": [[0, 60], [n, 22]], "depth": 0.95, "shape": "random"}, {"fx": "saturate", "drive": 14}, {"fx": "highpass", "hz": 160}, {"fx": "eq", "hz": 1500, "gain": 7, "q": 0.7}])
        if glass:
            add("glass", "shatter", 0.04, 1.4 + 0.2 * size, 0, "the windows", "destruction", pan_=min(1, pan + 0.15), material="glass", size=0.9 * size, hard=0.9)
        add("parts", "rubble", 0.22, 1.2 + 0.2 * size, -7, "parts on the road", "destruction", pan_=max(-1, pan - 0.2), material="armor", size=0.3 * size, rate=[[0, 34], [1.4, 3]], hard=0.8)
        return self

    @block("machines", "metal dragged along something hard: a car on a barrier, a blade down a wall. Grinding, a shriek, sparks")
    def grind(self, start, seconds: float = 1.2, size: float = 1.0, gain=0, pan=0, name="grind"):
        add, w, _ = self._set(name, start, gain, pan, "impacts")
        fade = (min(0.03, seconds / 6), min(0.12, seconds / 4))
        add("metal", "scrape", 0, seconds, -5, "metal giving way", material="metal", size=2.5 * size, speed=3, rough=0.7, fade=fade, chain=[{"fx": "compress", "above": -24, "ratio": 4, "attack": 0.005, "release": 0.05, "makeup": 6}, {"fx": "saturate", "drive": 12}, {"fx": "highpass", "hz": 180}])
        add("shriek", "hiss", 0, seconds, -9, "its cry", slope=0, fade=fade, chain=[{"fx": "bandpass", "hz": 1730, "q": 30, "order": 2}, {"fx": "gain", "db": 18}, {"fx": "saturate", "drive": 18, "bias": 0.3}, {"fx": "tremolo", "rate": 16, "depth": 0.5, "shape": "random"}, {"fx": "highpass", "hz": 900}])
        add("sparks", "arc", 0, seconds, -14, "sparks", power=1.4, rate=22, size=0.6, rough=0.8, fade=fade)
        add("rattle", "rubble", 0, seconds, -14, "everything loose", "destruction", material="steel", size=1.0 * size, rate=16, hard=0.6, fade=fade)
        return self

    @block("machines", "an engine started: key, starter motor, it coughs, catches and settles. lead=True is a real supercar: cylinders=8 or 10, turbo=0")
    def start_engine(self, at, idle: float = 950, cylinders: int = 4, size: float = 1.0, turbo: float = 0.6, seconds: float = 3.0, gain=0, pan=0, name="start", lead: bool = False):
        add, w, base = self._set(name, at, gain, pan, "vehicles")
        add("key", "strike", 0, 0.08, -16, "the key", material="steel", size=0.4, hard=0.8, ring=0.06)
        labour = [[0, 7], [0.72, 12]]  # it slows at every compression; a clean whine here would be a tune
        add("starter", "hiss", 0.08, 0.72, -10, "the starter motor labours", slope=0, fade=(0.02, 0.05), chain=[{"fx": "bandpass", "hz": [[0, 1400], [0.72, 2300]], "q": 2}, {"fx": "tremolo", "rate": labour, "depth": 0.85, "shape": "sine"}, {"fx": "saturate", "drive": 10}])
        add("turnover", "engine", 0.1, 0.72, -4, "it turns over", rpm=[[0, 300], [0.72, 430]], load=0.9, count=cylinders, size=1.2 * size, rough=1.0)
        if lead and self._shelf:
            self._lead(add, "starter", 0.1, 0.72, 0, "a real starter turning a big engine over", under=9)
            n = max(1.6, seconds - 0.76)  # it catches with a bark, stays high for a moment while it is cold, and settles
            self.engine(w + 0.76, n, rpm=[[0, 700], [0.14, 2900], [0.24, 3300], [0.7, 2100], [1.3, idle * 1.25], [n, idle]], load=[[0, 1], [0.2, 1], [0.3, 0.1], [n, 0.12]], cylinders=cylinders, size=size, rough=0.8, turbo=turbo, top=8500, gain=gain + 1 if isinstance(gain, (int, float)) else gain, pan=pan, name=f"{name}-engine", lead=True)
            self.backfire(w + 0.78, 1, 0.9, gain=gain - 9 if isinstance(gain, (int, float)) else gain, pan=pan, name=f"{name}-catch")
            return self
        n = max(1.4, seconds - 0.8)
        self.engine(w + 0.8, n, rpm=[[0, 500], [0.16, 4300], [0.3, 4600], [0.95, idle + 350], [1.15, idle], [n, idle]], load=[[0, 1], [0.24, 1], [0.32, 0.05], [0.95, 0.1], [n, 0.14]], cylinders=cylinders, size=size, rough=0.8, turbo=turbo, gain=gain, pan=pan, name=f"{name}-engine")
        self.backfire(w + 0.82, 1, 0.8, gain=gain - 11, pan=pan, name=f"{name}-catch")
        return self

    @block("cloth", "silk, a cape or a banner unfolding or sweeping by; `at` is its fullest moment")
    def cloth(self, at, seconds: float = 1.2, size: float = 2, magic: str | None = None, gain=0, pan=0, name="cloth"):
        add, w, _ = self._set(name, at, gain, pan, "movement")
        add("fabric", "cloth", -seconds * 0.4, seconds, -5, "folds sliding over folds", size=size, peak=0.4)
        self._real(add, "cloth", -seconds * 0.4, seconds, -6, "real cloth", size=0.45 * size ** 0.5, peak=0.4, count=2 + int(2 * seconds), chain=[{"fx": "highpass", "hz": 150}])
        add("air", "whoosh", -seconds * 0.45, seconds, -17, "the air under it", size=size * 0.8, speed=0.8, peak=0.45, edge=0, chain=[{"fx": "highpass", "hz": 170}])
        if magic:
            add("glow", "aura", -seconds * 0.4, seconds * 1.3, -14, "light in the weave", "abilities", mood=magic, size=size, fade=(seconds * 0.4, seconds * 0.6))
        return self

    @block("cloth", "threads, wires or strings: pulled tight, plucked or snapped (how=tight, pluck, snap)")
    def threads(self, start, seconds: float = 1.2, count: int = 8, size: float = 1.5, mood: str | None = "holy", how: str = "tight", gain=0, pan=0, name="threads"):
        """how: tight (they fly out, are pulled taut and hold), pluck (somebody touches them, one after another), snap (they break, one after another)."""
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        rng = np.random.default_rng(int(digest(self.d["id"], self.d["seed"], name, len(self.d["layers"]))[:8], 16))
        notes = [220, 247, 330, 370, 440, 494, 554, 660, 740, 880]
        for i in range(int(count)):
            f, side = notes[(i * 3) % len(notes)] / size ** 0.5 * float(rng.uniform(0.94, 1.06)), ((i * 7) % 5 - 2) / 2.6
            t = seconds * (i / count) ** 0.8 + float(rng.uniform(0, 0.25)) * seconds / count
            if how == "snap":
                add(f"snap-{i + 1}", "wire", t, 0.7, -4 - (i * 5 % 4), "a line breaks", how="snap", pitch=f, size=size, hard=0.9, pan_=side)
            else:
                add(f"pluck-{i + 1}", "wire", t, 1.3, -9 - (i * 5 % 4), "a line snapping tight" if how == "tight" else "a line touched", how="pluck", pitch=f, size=size, ring=0.8, hard=0.8 if how == "tight" else 0.5, pan_=side)
            if how == "tight":
                add(f"flick-{i + 1}", "whoosh", t - 0.09, 0.2, -14, "it flies out", "movement", size=0.4, speed=4, peak=0.6, edge=0.6, pan_=side)
        if how == "tight":
            add("strain", "wire", 0, seconds + 0.2, -8, "all of them holding, tighter and tighter", how="pull", pitch=150 / size ** 0.4, turn=0.8, size=size)
            if mood:
                add("glow", "charge", 0, seconds, -19, "what runs along them", mood=mood, size=size, power=0.4, turn=0.7)
        return self

    # --- places ---
    @block("places", "the air of a place: forest, night, ocean, beach, cave, hospital, city, storm, wind, factory, space, dungeon, room, field, underwater, volcano, magic, train")
    def ambience(self, place: str = "forest", start=0.0, seconds: float | None = None, gain=0, name="ambience"):
        from .places import PLACES
        if place not in PLACES:
            raise FlameError(f"There is no place called '{place}'.", "unknown-place", fix="Places: " + ", ".join(PLACES))
        secs = seconds or self.seconds - float(self.when(start))
        add, w, base = self._set(name, start, gain, 0, "ambience")
        PLACES[place][1](self, add, w, secs)
        return self

    @block("places", "rain, wind and far thunder")
    def storm(self, start=0.0, seconds: float | None = None, power: float = 1.0, gain=0, name="storm"):
        secs = seconds or self.seconds - float(self.when(start))
        add, w, _ = self._set(name, start, gain, 0, "ambience")
        f = min(0.8, secs * 0.2)
        add("rain", "rain", 0, secs, -9, "rain on everything", size=1.5 * power + 0.5, fade=(f, f), loop=secs > 12)
        add("wind", "wind", 0, secs, -11, "wind leaning on it", speed=1.5 + power, howl=0.45, fade=(f, f), loop=secs > 16)
        for i in range(int(secs / 6) + 1):
            if i * 6 + 1.5 < secs:
                self._real(add, "thunder", i * 6 + 1.1 + (i * 37 % 20) / 10, 6.5, -15, "a real one", f"real-thunder-{i + 1}", bus_="ambience", size=1.5, fade=(0.05, 2.5))
                add(f"thunder-{i + 1}", "thunder", i * 6 + 1.0 + (i * 37 % 20) / 10, 5, -12, "far off", "ambience", size=2 + power, height=3500, bright=0.4)
        return self

    @block("places", "wind on its own")
    def wind(self, start=0.0, seconds: float | None = None, speed: float = 1.2, howl: float = 0.3, gain=0, name="wind"):
        secs = seconds or self.seconds - float(self.when(start))
        add, w, _ = self._set(name, start, gain, 0, "ambience")
        add("air", "wind", 0, secs, -11, "gusts", speed=speed, howl=howl, fade=(min(0.6, secs * 0.2),) * 2, loop=secs > 16)
        return self

    # --- interface ---
    @block("interface", "a menu sound. kind: hover, press, release, open, close, select, confirm, error, reward, notify, coin, equip, tab, type, level-up, buy")
    def button(self, at, kind: str = "press", pitch: float = 1.0, gain=0, pan=0, name=None):
        from .places import BUTTONS
        if kind not in BUTTONS:
            raise FlameError(f"There is no button sound '{kind}'.", "unknown-button", fix="Kinds: " + ", ".join(BUTTONS))
        add, w, _ = self._set(name or kind, at, gain, pan, "interface")
        for part, source, plus, secs, g, why, kw in BUTTONS[kind]:
            if pitch != 1 and source == "sparkle":  # the glitter moves with the tune
                kw = {**kw, "notes": [round(f * pitch, 2) for f in kw.get("notes") or CHIMES]}
            add(part, source, plus, secs, g, why, **{k: v * pitch if k == "pitch" else v for k, v in kw.items()})
        return self

    # --- recordings ---
    @block("recordings", "a sound file from your project, treated like any other layer")
    def play(self, file: str, at=0.0, seconds: float | None = None, start: float = 0.0, gain=0, pan=0, bus: str = "abilities", chain: list | None = None, name=None, even: bool = True, **kw):
        if seconds is None:
            from .files import about
            p = Path(file) if Path(file).is_absolute() else (self.root or Path(".")) / file
            seconds = max(0.02, (about(p)["seconds"] or 1.0) - start)
        self.layer(self._name(name or Path(file).stem), "recording", at, seconds, gain, pan, "a recording", chain, bus, file=file, start=start or None, even=None if even else False, **kw)
        return self

    # --- shaping what is there ---
    @block("mix", "near-silence just before something huge; the ear leans in, and the hit lands twice as hard. keep=\"click\" (or a list) names what may still be heard in it")
    def hush(self, at, seconds: float = 0.2, depth: float = -40, keep: str | list | None = None):
        m = {"do": "hush", "at": self.when(at).text(), "seconds": round(float(seconds), 3), "depth": depth}
        self.d["moments"].append(m | ({"keep": [keep] if isinstance(keep, str) else list(keep)} if keep else {}))
        return self

    @block("mix", "this is meant to be so: name a sound (\"monitor\") or a note (\"stray\") and Flame stops asking about it. Real faults are still told")
    def fine(self, *names: str):
        self.d["fine"] = sorted({*(self.d.get("fine") or []), *names})
        return self

    @block("mix", "the one moment everything serves: the rest is held back so that this hits `lift` dB harder. Flame picks the biggest hit by itself; use this to choose another, or s.climax(None) for none")
    def climax(self, at, lift: float = 4, lead: float = 4.5):
        self.d["moments"] = [m for m in self.d["moments"] if m["do"] != "climax"]
        self._told = True
        if at is not None:
            self.d["moments"].append({"do": "climax", "at": self.when(at).text(), "lift": lift} | ({} if lead == 4.5 else {"lead": lead}))
        return self

    @block("mix", "the world goes dull for a while: a shock, being under water, slow motion, falling into something. ease: seconds it takes to go dull")
    def muffle(self, at, seconds: float = 1.0, hz: float = 420, ease: float = 0.03):
        self.d["moments"].append({"do": "muffle", "at": self.when(at).text(), "seconds": round(float(seconds), 3), "hz": hz} | ({"ease": ease} if ease != 0.03 else {}))
        return self

    @block("mix", "everything sags in pitch and time, like a tape grabbed by hand")
    def slow(self, at, seconds: float = 0.6):
        self.d["moments"].append({"do": "slow", "at": self.when(at).text(), "seconds": round(float(seconds), 3)})
        return self

    @block("mix", "changes the character of a block after adding it, by its name: s.feel(\"impact\", heavier=0.6, darker=0.3). Words: bigger smaller heavier lighter sharper softer brighter darker rougher cleaner longer shorter closer farther colder warmer angrier calmer stranger metallic; 0 to 1")
    def feel(self, name: str, **words):
        hit = [l for l in self.d["layers"] if name == "all" or _called(l["name"], name)]
        if not hit:
            self._nobody(name)
        feel(hit, words)
        return self

    @block("mix", "these blocks no longer step back when something bigger sounds: crystal water that must glitter under a roar")
    def keep_up(self, *names: str):
        for name in names:
            hit = [l for l in self.d["layers"] if _called(l["name"], name)]
            if not hit:
                self._nobody(name)
            for l in hit:
                l["priority"] = 5
        return self

    @block("mix", "turns a block or layer up or down in dB")
    def level(self, name: str, db: float):
        hit = [l for l in self.d["layers"] if name == "all" or _called(l["name"], name)]
        if not hit:
            self._nobody(name)
        for l in hit:
            g = l.get("gain", 0)
            l["gain"] = [[p[0], max(-90, p[1] + db), *p[2:]] for p in g] if isinstance(g, list) else max(-90, round(g + db, 2))
        return self

    @block("mix", "the same block with other dice: every number is another roar, another splash. flame audio takes <id> <name> makes ten and says which is best")
    def take(self, name: str, n: int):
        hit = [l for l in self.d["layers"] if _called(l["name"], name)]
        if not hit:
            self._nobody(name)
        for l, new in zip(hit, retake(hit, self.d.get("seed", 1), n)):
            l["seed"] = new["seed"]
        return self

    # --- finishing ---
    def check(self) -> list[Diagnostic]:
        return problems(self.d)

    def save(self, path: Path | None = None) -> Path:
        if self._big and not self._told and self.seconds >= 2.5 and not self.d.get("loop"):
            top = max(self._big, key=lambda b: (b[0], float(b[1])))
            self.d["moments"] = [m for m in self.d["moments"] if m["do"] != "climax"] + [{"do": "climax", "at": top[1].text(), "lift": 4}]
        bad = [p for p in self.check() if p.severity == "error"]
        if bad:
            if sys.argv and sys.argv[0].endswith("sound.py"):  # run as a script: say what is wrong, not where Python stopped
                print("\n".join(f"{b.path or 'sound'}: {b.message} {b.fix}" for b in bad), file=sys.stderr)
                raise SystemExit(3)
            raise FlameError(f"This sound has {len(bad)} problem(s): {bad[0].message} {bad[0].fix}", diagnostics=bad)
        if path is None:
            here = Path(sys.argv[0]).resolve() if sys.argv and sys.argv[0].endswith("sound.py") else None
            f = inspect.stack()[1].filename
            path = (Path(f).resolve().parent if f.endswith("sound.py") else here.parent if here else Path.cwd() / "sounds" / self.d["id"]) / "sound.json"
        save(path, self.d)
        return path


def signature(name: str) -> str:
    p = [x for x in inspect.signature(BLOCKS[name][2]).parameters.values() if x.name != "self"]
    return f"s.{name}(" + ", ".join(x.name + ("" if x.default is x.empty else f"={x.default!r}") for i, x in enumerate(p) if i == 0 or x.name not in ("name", "gain", "pan", "distance")) + ")"


_ = (library_sources, BUSES)
