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
from .nature import GLOW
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


BLOCKS: dict[str, tuple] = {}
KNOWN = {"material": (*MATERIALS, "space"), "mood": tuple(MOODS), "who": ("dragon", "wyrm", "lion", "bear", "demon", "bird", "void", "man", "woman", "kid", "elder", "giant", "people", "crowd")}


def block(group: str, about: str):
    def deco(fn):
        known = [p for p in inspect.signature(fn).parameters if p != "self"]

        @functools.wraps(fn)
        def asked(self, *a, **k):
            for q in k:
                if q not in known and not any(p.kind is p.VAR_KEYWORD for p in inspect.signature(fn).parameters.values()):
                    near = difflib.get_close_matches(q, known, 1)
                    self._stop(f"s.{fn.__name__} has no option '{q}'.", (f"Did you mean {near[0]}? " if near else "") + "It has: " + ", ".join(known))
            a = [mean(known[i], v, KNOWN.get(known[i])) if i < len(known) and known[i] in KNOWN else v for i, v in enumerate(a)]
            return fn(self, *a, **{q: mean(q, v, KNOWN[q]) if q in KNOWN else v for q, v in k.items()})
        BLOCKS[fn.__name__] = (group, about, asked)
        return asked
    return deco


def retake(layers: list[dict], seed: int, n: int) -> list[dict]:
    """The same layers with other dice."""
    return [l | {"seed": int(digest(seed, l["name"], "take", int(n))[:8], 16)} for l in layers]


class Sound:
    def __init__(self, id: str, seconds: float, title: str = "", clip: str | None = None, effect: str | None = None, space: str = "outdoor", space_size: float = 1.0, wet: float = 1.0,  # noqa: A002
                 loudness: float | None = None, seed: int = 1, about: str = "", loop: bool = False, tags: list | None = None, root: Path | None = None, **master):
        space = mean("space", space, (*SPACES, "none"))
        self.d = {"schemaVersion": VERSION, "id": id, "title": title or id.replace("-", " ").capitalize(), "about": about, "seconds": float(seconds), "seed": seed, "events": {}, "space": {"kind": space, "size": space_size, "wet": wet},
                  "master": ({} if loudness is None else {"loudness": loudness}) | master, "moments": [], "layers": []}
        self.d |= {k: v for k, v in (("clip", clip), ("effect", effect), ("loop", loop), ("tags", tags)) if v}
        self.seconds, self.root, self._big = float(seconds), Path(root) if root else None, []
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
    def layer(self, name: str, source: str, at=0.0, seconds: float | None = None, gain=0.0, pan=0.0, why: str = "", chain: list | None = None, bus: str = "abilities", send: float | None = None, until=None, loop: bool = False,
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

        def add(part, source, plus=0.0, seconds=None, g=0.0, why="", bus_=None, pan_=None, **kw):
            k = kw.pop("chain", None)
            for q, r in library_sources().find(source)["ranges"].items():  # a block never asks for more than its sounds can do
                if q in kw and isinstance(r, tuple) and isinstance(kw[q], (int, float)) and not isinstance(kw[q], bool):
                    kw[q] = min(max(kw[q], r[0]), r[1])
            self.layer(f"{base}/{part}", source, w + plus, seconds, [[q[0], q[1] + gain, *q[2:]] for q in g] if isinstance(g, (list, tuple)) else g + gain, pan if pan_ is None else pan_, why, k, bus_ or bus, distance=distance, **kw)
        return add, w, base

    def _weigh(self, at, weight: float):
        """Remembers how big a hit is, so that the biggest can lead the mix."""
        self._big.append((weight * 10 ** (self._level / 20), at))

    # --- hits ---
    @block("hits", "something heavy lands: a slam, a landing, a giant fist, a fallen sword. Snap, body, weight, shockwave and debris")
    def impact(self, at, size: float = 3, material: str = "stone", power: float = 1.0, debris: bool = True, mood: str | None = None, gain=0, pan=0, name="impact", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "impacts", distance)
        self._weigh(w, size * (0.7 + 0.3 * power))
        add("snap", "crack", 0, 0.35, -5, "the first instant: cuts through everything", size=size * 0.5, bright=0.65)
        add("body", "boom", 0, 1.2 + 0.35 * size, _clear(-1, size), "the weight in the middle", size=size, hard=0.8, bright=0.45, rough=0.45)
        add("contact", "strike", 0, 1.2, -9, f"what was hit: {material}", material=material, size=max(0.6, size * 0.5), hard=0.75, ring=0.8)
        add("sub", "sub", 0.004, 0.9 + 0.12 * size, -5 + min(power, 2), "pressure in the chest", size=size)
        if size >= 2:
            add("wave", "shockwave", 0.03, 1.0 + 0.2 * size, -10, "air pushed outward", size=size)
        if debris:
            add("debris", "rubble", 0.1, 1.2 + 0.4 * size, -12, "pieces thrown up, landing and settling", "destruction", material=material if material in ("wood", "ice", "glass", "metal", "concrete", "crystal", "bone") else "stone", size=0.8 + size * 0.25)
            add("dust", "rumble", 0.12, 1.4 + 0.35 * size, -21, "the ground still shaking", "destruction", size=size, fade=(0.1, 1.0))
        if mood:
            add("magic", "release", 0, 1.4 + 0.1 * size, -9, "the spell in the hit", mood=mood, size=size)
        return self

    @block("hits", "an explosion: pressure front, two bodies, fire, a rolling echo and debris. `mood` makes it magical")
    def explosion(self, at, size: float = 5, mood: str | None = None, debris: str | None = "stone", fire: bool = True, gain=0, pan=0, name="explosion", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "impacts", distance)
        self._weigh(w, size * 1.3)
        add("front", "crack", 0, 0.4, -4, "the pressure front", size=size * 0.6, bright=0.6)
        add("body", "boom", 0, 2.0 + 0.35 * size, _clear(0, size), "the blast", size=size, hard=0.9, bright=0.55, rough=0.5)
        add("second", "boom", 0.09, 2.2 + 0.35 * size, _clear(-5, size), "a bigger, darker blast right behind it", size=min(10, size * 1.6), hard=0.3, bright=0.25, rough=0.4)
        add("sub", "sub", 0.004, 1.2 + 0.12 * size, -4, "pressure in the chest", size=min(10, size * 1.2), turn=1.6)
        add("wave", "shockwave", 0.05, 1.4 + 0.25 * size, -8, "the wave passing you", size=size)
        if fire:
            add("fire", "fire", 0.06, 1.4 + 0.3 * size, -9, "burning air", "destruction", fade=(0.02, 1.2), size=min(8, size), crackle=0.12, chain=[{"fx": "lowpass", "hz": 1700}])
        if debris:
            add("debris", "rubble", 0.28, 1.8 + 0.4 * size, -11, "what was thrown up comes down", "destruction", material=debris, size=1 + size * 0.25)
        add("roll", "rumble", 0.2, 2.0 + 0.45 * size, -17, "it rolls away into the distance", "destruction", size=size, fade=(0.3, 1.6))
        if mood:
            add("magic", "release", 0, 1.8 + 0.12 * size, -7, "the energy let go", mood=mood, size=size)
        return self

    @block("hits", "a punch or kick landing; a flurry is several of these")
    def punch(self, at, power: float = 1.0, size: float = 1.0, mood: str | None = None, gain=0, pan=0, name="punch"):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        add("fist", "punch", 0, 0.45, 0, "skin, bone and cloth", power=power, size=size)
        if power > 0.8:
            add("snap", "crack", 0, 0.25, -9, "makes it sting", size=0.4 * size, bright=0.55)
            add("sub", "sub", 0.002, 0.5, -8, "weight behind it", size=size * power)
        if power > 1.6:
            add("body", "boom", 0, 1.2, -7, "more than a person could do", size=1.5 * size, hard=0.9, bright=0.35)
        add("arm", "whoosh", -0.16, 0.24, -13, "the arm coming in", "movement", size=0.7 * size, speed=2.2, peak=0.75)
        if mood:
            add("magic", "release", 0, 0.9, -8, "power in the fist", mood=mood, size=size)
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
        if size > 2.5:
            add("low", "whoosh", -secs * 0.6, secs * 1.25, -8, "the bulk behind it", size=size * 2, speed=speed * 0.5, peak=0.5, edge=0)
        return self

    @block("air", "a blade cuts: swing, singing metal and, with `mood`, a tear in the air. cuts=5 makes a flurry")
    def slash(self, at, size: float = 1.5, mood: str | None = None, cuts: int = 1, gap: float = 0.09, metal: bool = True, gain=0, pan=0, name="slash"):
        for i in range(int(cuts)):
            side = pan if cuts == 1 else (0.55 if i % 2 else -0.55)
            add, w, _ = self._set(name, self.when(at) + i * gap, gain, side, "weapons")
            z = size * (0.9 + 0.2 * ((i * 7) % 3) / 2)
            add("swing", "whoosh", -0.17, 0.32 + 0.03 * z, -2, "the edge coming through", size=z, speed=2.6, peak=0.55, edge=0.55)
            add("cut", "crack", 0, 0.22, -11, "the instant it bites", size=0.35 * z, bright=0.95)
            if metal:
                add("ring", "blade", -0.03, 0.9 + 0.2 * z, -10 if cuts == 1 else -13, "the metal singing after", size=z, ring=0.7, speed=2)
            if mood:
                add("tear", "tear", 0, 0.42 + 0.05 * z, -11, "the air ripping open", "abilities", material="space", size=z, speed=2.4)
                add("magic", "release", 0, 0.9 + 0.1 * z, -10, "light in the wound", "abilities", mood=mood, size=z)
        return self

    @block("air", "a blade is drawn or appears: a bright metal ring that hangs in the air")
    def draw(self, at, size: float = 1.5, ring: float = 1.4, gain=0, pan=0, name="draw"):
        add, w, _ = self._set(name, at, gain, pan, "weapons")
        add("steel", "blade", -0.1, 1.2 + ring, -3, "steel sliding free", size=size, ring=ring)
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
        add("burst", "shatter", 0, 1.4 + 0.3 * size, 0, f"{material} giving way", material=material if material in ("glass", "crystal", "ice", "stone", "wood", "bone", "metal", "steel", "concrete", "plastic") else "glass", size=size)
        add("snap", "crack", 0, 0.3, -3, "the break itself", size=0.5 * size, bright=0.85)
        if size > 2:
            add("body", "boom", 0, 1.0 + 0.2 * size, -6, "how much of it there was", size=size * 0.7, bright=0.4)
        add("dust", "sparkle", 0.12, 1.0 + 0.2 * size, -17, "the last crumbs", rate=[[0, 60], [0.8 + 0.2 * size, 2]], ring=0.18, bright=1.0) if material in ("glass", "crystal", "ice") else add("dust", "rubble", 0.25, 1.4, -14, "the last crumbs", material="stone", size=0.4)
        return self

    @block("breaking", "ground or a building gives way over time: a running crack, groans, falling stones")
    def crumble(self, start, seconds: float = 2.0, size: float = 4, material: str = "stone", gain=0, pan=0, name="crumble"):
        add, w, _ = self._set(name, start, gain, pan, "destruction")
        add("cracks", "fracture", 0, seconds, -4, "cracks running", material=material if material in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal") else "stone", size=size)
        add("falling", "rubble", 0.1, seconds * 1.25, -7, "pieces coming loose", material=material, size=0.8 + size * 0.3, rate=[[0, 12], [seconds * 0.5, 48], [seconds * 1.25, 3, "exp"]])
        add("ground", "rumble", 0, seconds * 1.3, -8, "the ground moving", size=size, fade=(min(0.4, seconds * 0.2), min(1.2, seconds * 0.5)))
        return self

    @block("breaking", "pieces raining down after a blast")
    def debris(self, at, seconds: float = 2.0, material: str = "stone", size: float = 1.5, gain=0, pan=0, name="debris"):
        add, w, _ = self._set(name, at, gain, pan, "destruction")
        add("pieces", "rubble", 0, seconds, -6, "landing, bouncing, settling", material=material, size=size)
        return self

    @block("breaking", "big pieces landing one after another, each with its own weight, from every side: boulders, slabs, crates, chunks of ice")
    def boulders(self, at, seconds: float = 2.0, count: int = 6, size: float = 4, material: str = "stone", gain=0, pan=0, name="boulders"):
        """Uneven on purpose: an even stream of pieces is taken for rain, single landings are taken for stones."""
        rng = np.random.default_rng(int(digest(self.d["id"], self.d["seed"], name, len(self.d["layers"]))[:8], 16))
        for i, u in enumerate(np.sort(np.clip((np.arange(count) + rng.uniform(0.1, 0.9, count)) / count, 0, 1))):
            z, side = size * float(rng.choice([0.45, 0.6, 0.8, 1.0, 1.25]) if count > 2 else 1.0), float(np.clip(pan + rng.uniform(0.25, 0.75) * (-1) ** i, -1, 1))
            add, w, _ = self._set(name, self.when(at) + round(float(u) * seconds, 3), round(gain - 9 + 5 * (z / size - 0.45) - 3 * float(u), 1), round(side, 2), "destruction")
            add("thud", "boom", 0, 0.45 + 0.1 * z, -1, "it lands, with its weight", size=z * 0.45, hard=0.35, bright=0.25)
            add("knock", "strike", 0, 0.5, -6, "one piece on another", material="concrete" if material == "stone" else material, size=z * 1.5, hard=0.35, ring=0.5)
            add("roll", "rubble", 0.05, 0.3 + 0.06 * z, -9, "it breaks and settles", material=material, size=max(0.3, z * 0.7), rate=[[0, 24], [0.3 + 0.06 * z, 4]], hard=0.4)
        return self

    @block("breaking", "spikes shoot up out of the ground one after another: crystal, ice, stone, bone")
    def spikes(self, at, seconds: float = 0.5, count: int = 5, size: float = 3, material: str = "crystal", gain=0, pan=0, name="spikes"):
        """Each one: the ground cracks, it rushes up, and it stops with a ring. The last is the biggest."""
        t0 = self.when(at)
        for i in range(count):
            u, z = i / max(1, count - 1), size * (0.55 + 0.45 * (i + 1) / count)
            side = float(np.clip(pan + 0.6 * u * (-1) ** i, -1, 1))
            add, w, _ = self._set(name, t0 + round(u ** 0.85 * seconds, 3), round(gain - 4 + 4 * (i + 1) / count, 1), round(side, 2), "destruction")
            add("crack", "crack", 0, 0.25, -7, "the ground lets it through", size=z * 0.5, bright=0.55)
            add("rush", "whoosh", -0.05, 0.22, -8, "it shoots up", "movement", size=z, speed=3, peak=0.75, edge=0.4)
            add("ring", "strike", 0.05, 0.4 + 0.12 * z, -7, "and stands there, ringing", material=material, size=z, hard=0.85, ring=0.7)
            add("ground", "boom", 0, 0.5 + 0.1 * z, -7, "the floor jumps", size=z * 0.5, hard=0.5, bright=0.3)
        add, w, _ = self._set(name, t0, gain, pan, "destruction")
        add("splinters", "shatter" if material in ("crystal", "ice", "glass") else "rubble", 0.05, seconds + 0.7, -13, "splinters falling off them", material=material, size=max(0.5, size * 0.5))
        return self

    @block("breaking", "cloth or silk or space being ripped")
    def tear(self, at, seconds: float = 0.7, material: str = "cloth", size: float = 1.5, gain=0, pan=0, name="tear"):
        add, w, _ = self._set(name, at, gain, pan, "destruction")
        add("rip", "tear", 0, seconds, -2, "thread after thread giving way", material=material, size=size)
        add("cloth", "cloth", 0, seconds * 1.3, -12, "the two halves swinging free", "movement", size=size, speed=2)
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
        if mood in ("electric", "arcane", "dark", "gravity") and secs > 0.4:
            add("sparks", "arc", 0, None, [[0, -30], [secs, -14]], "it spits as it fills", until=end, rate=[[0, 4], [secs, 40]], size=min(6, size), power=power)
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
        if mood in ("holy", "ice", "nature", "arcane"):
            add("dust", "sparkle", 0.08, 1.4 + 0.2 * size, -15, "glitter left in the air", ring=0.8, turn=-0.5)
        return self

    @block("magic", "a steady presence: a glowing blade, a shield, a held spell, a floating crystal")
    def aura(self, start, seconds: float = 3.0, mood: str = "arcane", size: float = 2, gain=0, pan=0, name="aura"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        f = min(0.5, seconds * 0.25)
        add("hum", "aura", 0, seconds, -9, "it hums to itself", mood=mood, size=size, fade=(f, f), loop=seconds > 8)
        if mood in ("electric", "dark"):
            add("sparks", "arc", 0, seconds, -17, "stray sparks", rate=6, size=size, fade=(f, f), loop=seconds > 4)
        return self

    @block("magic", "a beam or breath of force held on")
    def beam(self, start, seconds: float = 1.6, mood: str = "electric", size: float = 3, gain=0, pan=0, name="beam"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        add("strike", "crack", 0, 0.3, -5, "it lights", size=size * 0.5, bright=0.8)
        add("body", "beam", 0, seconds, -2, "the stream itself", mood=mood, size=size, fade=(0.01, min(0.25, seconds * 0.3)))
        add("air", "whoosh", 0, seconds, -11, "air burning along it", size=size, speed=2, peak=0.3)
        add("ground", "rumble", 0, seconds + 0.6, -11, "what it does to the floor", "destruction", size=size, fade=(0.03, 0.6))
        add("end", "blink", seconds - 0.25, 0.6, -13, "it cuts out", mood=mood, size=size * 0.5, turn=-2)
        return self

    @block("magic", "one bolt, bullet or blaster shot")
    def shot(self, at, mood: str = "tech", size: float = 1, gain=0, pan=0, name="shot"):
        add, w, _ = self._set(name, at, gain, pan, "weapons")
        add("bolt", "bolt", 0, 0.5 + 0.08 * size, 0, "the discharge", mood=mood, size=size)
        add("kick", "crack", 0, 0.2, -10, "the recoil", size=0.4 * size, bright=0.5)
        add("trail", "whoosh", 0.01, 0.4, -14, "it leaves", size=size, speed=4, peak=0.2)
        return self

    @block("magic", "something thrown or fired travels from `start` and arrives at `hit`: it hisses past and swells")
    def flight(self, start, hit, mood: str | None = "fire", size: float = 2, gain=0, pan=0, name="flight"):
        a, b = self.when(start), self.when(hit)
        add, w, _ = self._set(name, a, gain, pan, "movement")
        secs = max(0.08, float(b) - float(a))
        add("air", "whoosh", 0, None, -4, "it cuts through the air", size=size, speed=2.4, peak=0.8, edge=0.3, until=b)
        if mood == "fire":
            add("flame", "fire", 0, None, [[0, -14], [secs, -6]], "fire streaming off it", until=b, size=size, crackle=0.3, fade=(0.02, 0.02))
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
        add("pulse", "throb", 0, None, [[0, -18], [secs * 0.25, -3], [secs, 1]], "gravity breathing, quicker and quicker", until=c, mood="gravity", size=size, rate=[[0, 1.6], [secs * 0.6, 3.6], [secs, 13]], bright=[[0, 0.3], [secs, 0.9]], fade=(0.1, 0.01))
        add("streaks", "orbiters", secs * 0.05, None, [[0, -20], [secs * 0.3, -5], [secs * 0.95, 1]], "light whipping round it, from ear to ear", until=c, size=size, rate=[[0, 0.45], [secs * 0.7, 1.1], [secs * 0.95, 4.2]], count=8, fade=(0.2, 0.01))
        add("bend", "warp", 0, None, [[0, -22], [secs * 0.3, -9], [secs, -3]], "pitches sliding down for ever", until=c, size=size, turn=-0.5, rough=0.7, fade=(0.2, 0.02))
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
            add("sub", "sub", 0.01, 1.2, -6, "the ground takes it", size=size)
        add("thunder", "thunder", 0.02, 3.0 + size * 0.4, -3, "the sky after it", size=min(6, size * 0.7), height=height)
        return self

    @block("electric", "electricity crawling over something")
    def electricity(self, start, seconds: float = 2.0, power: float = 1.0, size: float = 1.5, rate=14, gain=0, pan=0, name="electricity"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        add("arcs", "arc", 0, seconds, -6, "snaps and buzz", power=power, size=size, rate=rate, fade=(0.03, 0.1))
        return self

    @block("fire", "a fire burning")
    def fire(self, start, seconds: float = 3.0, size: float = 2, gain=0, pan=0, name="fire"):
        add, w, _ = self._set(name, start, gain, pan, "ambience")
        add("flames", "fire", 0, seconds, -7, "licking and snapping", size=size, fade=(min(0.3, seconds * 0.2), min(0.8, seconds * 0.3)), loop=seconds > 8)
        return self

    @block("fire", "flames burst to life or roar out: a fire breath, a fist catching light")
    def ignite(self, at, seconds: float = 1.6, size: float = 3, gain=0, pan=0, name="ignite"):
        add, w, _ = self._set(name, at, gain, pan, "abilities")
        add("whoomp", "shockwave", -0.02, 0.9 + 0.1 * size, -4, "air catching", size=size, bright=0.5)
        add("rush", "whoosh", -0.1, seconds, -6, "flame rushing out", size=size, speed=1.2, peak=0.2, rough=0.8)
        add("flames", "fire", 0, seconds + 0.5, -7, "and burning", size=size * 1.2, crackle=0.8, fade=(0.04, min(0.8, seconds * 0.5)))
        add("sub", "sub", 0, 0.8, -10, "weight in the flame", size=size)
        return self

    # --- water ---
    @block("water", "a splash, from a stone to a whale. `crystal` 0 to 1 makes the drops ring like glass")
    def splash(self, at, size: float = 2, height: float | None = None, crystal: float = 0.0, gain=0, pan=0, name="splash", distance=None):
        add, w, _ = self._set(name, at, gain, pan, "water", distance)
        add("water", "splash", 0, 1.8 + 0.45 * size, 0, "slap, gulp, spray and falling drops", size=size, height=height, crystal=crystal)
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
        add("second", "splash", 0.16, 2.6 + 0.25 * size, -4, "the rest of it follows", size=min(12, size * 1.3), hard=0.4, height=8 + 9 * size, crystal=crystal * 0.6)
        add("weight", "boom", 0, 1.8 + 0.2 * size, -5, "tons of water thrown aside", "impacts", size=size, hard=0.3, bright=0.2, rough=0.3)
        add("sub", "sub", 0.01, 1.4, -7, "you feel it in the boat", "impacts", size=size)
        add("body", "whoosh", -0.05, 1.3, -8, "its body rising past you", "movement", size=size * 1.2, speed=1, peak=0.35)
        add("pouring", "rain", 0.3, seconds + 0.6, -14, "water streaming off it", size=3.5, material="water", fade=(0.3, 1.2))
        add("streams", "stream", 0.4, seconds, -18, "gushing back into the sea", size=4, crystal=crystal, fade=(0.3, 1.0))
        if crystal > 0.2:
            add("glass", "sparkle", 0.05, seconds + 0.6, -20 + 7 * crystal, "every drop rings", ring=0.6, turn=-0.3, rate=[[0, 26], [seconds, 5]])
        return self

    @block("water", "a big body goes back under: slap, a deep closing gulp, bubbles")
    def dive(self, at, size: float = 5, crystal: float = 0.0, gain=0, pan=0, name="dive"):
        add, w, _ = self._set(name, at, gain, pan, "water")
        self._weigh(w, size * 0.8)
        add("slap", "splash", 0, 2.2 + 0.35 * size, 0, "it hits the water", size=size, hard=0.9, crystal=crystal)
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
                chain=[{"fx": "speed", "rate": [[0, 0.82], [seconds * 0.18, 1.22], [seconds * 0.5, 1.0], [seconds, 0.68]]}, far])
            add("cry", "screech", seconds * 0.1, seconds * 0.75, -8, "the unearthly part", size=3, rough=0.35, pitch=640, turn=-0.9, chain=[{"fx": "chorus", "depth": 6, "rate": 0.7, "voices": 3, "blend": 0.4}, far])
            add("echo", "roar", min(0.55, seconds * 0.4), seconds, -12, "it comes back from the far end of nowhere", who="void", size=size * 1.3, rough=1.0, scream=0.6,
                chain=[{"fx": "lowpass", "hz": 1500}, {"fx": "space", "kind": "canyon", "wet": 1, "dry": 0.2}])
        add("breath", "growl", -0.42, 0.5, -15, "it draws breath", who=who, size=size, breath=2.0, rough=0.6)
        add("voice", "roar", 0, seconds, 1, "the roar", who=who, size=size, scream=scream, rough=rough)
        if who in ("dragon", "wyrm") and (scream is None or scream > 0.3):
            add("shriek", "screech", seconds * 0.08, seconds * 0.8, -13, "a second voice, torn and high, that does not agree with the first", size=min(6, 1 + size * 0.4))
        if size > 2.5:
            add("under", "roar", 0.05, seconds * 1.12, -14, "a second, deeper throat makes it huge", who=who, size=min(12, size * 2.2), pitch=round(max(48, 165 / size ** 0.4), 1), scream=0, rough=min(1, rough + 0.05))
            add("force", "shockwave", 0.1, min(3, seconds), -24, "the push of its breath", size=size * 0.7)
            add("floor", "rumble", 0.08, seconds * 1.1, -30, "the ground answers", "destruction", size=size, fade=(0.15, 0.8))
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
        add("cry", "screech", 0, seconds, -3, "high and torn", size=size)
        return self

    @block("creatures", "jaws snap shut on something: a lunge, teeth, meat and a gulp")
    def bite(self, at, size: float = 4, material: str = "bone", swallow: bool = True, gain=0, pan=0, name="bite"):
        add, w, _ = self._set(name, at, gain, pan, "impacts")
        add("lunge", "whoosh", -0.3, 0.42, -6, "the head coming in", "movement", size=size, speed=2, peak=0.8)
        add("teeth", "strike", 0, 0.5, -3, "teeth meeting", material=material, size=size * 0.7, hard=0.95, ring=1.4)
        add("jaw", "strike", 0.022, 0.6, -6, "the jaw behind them", material="wood", size=size * 0.9, hard=0.8)
        add("snap", "crack", 0, 0.25, -6, "the snap", size=size * 0.4, bright=0.6)
        add("meat", "punch", 0.01, 0.4, -7, "what was in the way", power=1.6, size=size * 0.5)
        add("sub", "sub", 0, 0.8, -7, "weight", size=size)
        if swallow:
            add("gulp", "drops", 0.38, 0.8, -10, "down it goes", size=4.5, rate=5, chain=[{"fx": "lowpass", "hz": 700}])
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

    @block("people", "a person or crowd reacts: \"woahhh\", \"wow\", \"ahh\", \"ooh\", \"hey\", \"haha\", \"noooo\", \"gasp\", \"scream\", \"grunt\", \"hiyah\". Repeat letters to stretch it. who: man, woman, kid, elder, giant, people, crowd")
    def say(self, at, what: str = "woahhh", who: str = "man", power: float = 0.6, seconds: float | None = None, count: int | None = None, gain=0, pan=0, name="voice", distance=None):
        from .nature import SAYINGS, saying
        word, extra = saying(what)
        if not word:
            raise FlameError(f"Flame cannot say '{what}'.", "unknown-word", fix="It knows " + ", ".join(SAYINGS) + ". For real speech import a recording.")
        natural = {"woah": 0.75, "wow": 0.6, "ah": 0.6, "ooh": 0.7, "hey": 0.45, "ha": 0.32, "no": 0.6, "gasp": 0.5, "scream": 1.2, "grunt": 0.35, "hiyah": 0.5}[word]
        secs = seconds or min(4.0, natural + 0.16 * extra)
        add, w, _ = self._set(name, at, gain, pan, "voices", distance)
        add(word, "voice", 0, secs, -3 if who in ("crowd", "people") else -5, f"{who}: {what}", say=word, who=who, power=power, count=count)
        return self

    # --- feet, ground, machines ---
    @block("ground", "walking or running; pace is steps a second")
    def footsteps(self, start, seconds: float = 2.0, material: str = "stone", pace: float = 2.0, size: float = 1.0, wet: float = 0.0, gain=0, pan=0, name="steps"):
        add, w, _ = self._set(name, start, gain, pan, "footsteps")
        for i in range(max(1, int(seconds * pace))):
            add(f"{i + 1}", "step", i / pace + 0.018 * ((i * 5) % 3 - 1) / pace, 0.45, -6 - 1.5 * (i % 2) - (i * 7 % 3) * 0.6, "left" if i % 2 == 0 else "right", material=material, size=size * (1 + 0.06 * ((i * 3) % 4 - 1.5)), speed=min(3, pace / 2), wet=wet, pan_=(-0.12 if i % 2 == 0 else 0.12) + (pan if not isinstance(pan, (list, tuple)) else 0))
        return self

    @block("ground", "someone lands from a jump")
    def land(self, at, material: str = "stone", size: float = 1.0, gain=0, pan=0, name="land"):
        add, w, _ = self._set(name, at, gain, pan, "footsteps")
        add("feet", "step", 0, 0.5, -2, "both feet", material=material, size=size * 1.6, speed=2)
        add("weight", "sub", 0, 0.5, -10, "knees taking it", size=size)
        add("cloth", "cloth", -0.05, 0.4, -16, "clothes catching up", size=size, speed=2)
        return self

    @block("ground", "deep shaking: an earthquake, something waking up")
    def rumble(self, start, seconds: float = 3.0, size: float = 5, gain=0, name="rumble"):
        add, w, _ = self._set(name, start, gain, 0, "destruction")
        add("deep", "rumble", 0, seconds, -6, "felt before it is heard", size=size, fade=(min(0.8, seconds * 0.3), min(1.0, seconds * 0.35)), loop=seconds > 8)
        return self

    @block("machines", "an engine. rpm and load can be curves: [[0, 900], [2, 6500], [2.1, 4200]] is a pull and a gear change")
    def engine(self, start, seconds: float = 4.0, rpm=2400, load=0.5, cylinders: int = 4, size: float = 1.0, rough: float = 0.4, gain=0, pan=0, name="engine"):
        add, w, _ = self._set(name, start, gain, pan, "vehicles")
        add("engine", "engine", 0, seconds, -3, "firing order and exhaust", rpm=rpm, load=load, count=cylinders, size=size, rough=rough, fade=(0.03, 0.1))
        return self

    @block("cloth", "silk, a cape or a banner unfolding or sweeping by; `at` is its fullest moment")
    def cloth(self, at, seconds: float = 1.2, size: float = 2, magic: str | None = None, gain=0, pan=0, name="cloth"):
        add, w, _ = self._set(name, at, gain, pan, "movement")
        add("fabric", "cloth", -seconds * 0.4, seconds, -4, "folds sliding over folds", size=size, peak=0.4)
        add("air", "whoosh", -seconds * 0.45, seconds, -9, "the air under it", size=size * 1.4, speed=0.8, peak=0.45, edge=0)
        if magic:
            add("glow", "aura", -seconds * 0.4, seconds * 1.3, -14, "light in the weave", "abilities", mood=magic, size=size, fade=(seconds * 0.4, seconds * 0.6))
        return self

    @block("cloth", "threads pulled tight: plucks and a rising strain")
    def threads(self, start, seconds: float = 1.2, count: int = 8, size: float = 1.5, mood: str = "holy", gain=0, pan=0, name="threads"):
        add, w, _ = self._set(name, start, gain, pan, "abilities")
        notes = [220, 247, 330, 370, 440, 494, 554, 660, 740, 880]
        for i in range(int(count)):
            f = notes[(i * 3) % len(notes)] / size ** 0.3
            add(f"pluck-{i + 1}", "modal", seconds * (i / count) ** 0.8, 1.6, -10 - (i * 5 % 4), "a line snapping tight", modes=[f, f * 2.003, f * 3.01, f * 4.03, f * 5.06], rings=[1.1, 0.7, 0.5, 0.35, 0.2], gains=[1, 0.7, 0.5, 0.35, 0.25], turn=4, pan_=((i * 7) % 5 - 2) / 2.6)
            add(f"flick-{i + 1}", "whoosh", seconds * (i / count) ** 0.8 - 0.09, 0.2, -17, "it flies out", "movement", size=0.4, speed=4, peak=0.6, edge=0.5, pan_=((i * 7) % 5 - 2) / 2.6)
        add("strain", "charge", 0, seconds, -15, "all of them holding", mood=mood, size=size, power=0.4, turn=0.7)
        return self

    # --- places ---
    @block("places", "the air of a place: forest, night, ocean, beach, cave, hospital, city, storm, wind, factory, space, dungeon, room, field, underwater, volcano, magic")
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
                kw = {**kw, "notes": [round(f * pitch, 2) for f in kw.get("notes") or GLOW]}
            add(part, source, plus, secs, g, why, **{k: v * pitch if k == "pitch" else v for k, v in kw.items()})
        return self

    # --- recordings ---
    @block("recordings", "a sound file from your project, treated like any other layer")
    def play(self, file: str, at=0.0, seconds: float | None = None, start: float = 0.0, gain=0, pan=0, bus: str = "abilities", chain: list | None = None, name=None, **kw):
        if seconds is None:
            from .files import about
            p = Path(file) if Path(file).is_absolute() else (self.root or Path(".")) / file
            seconds = max(0.02, (about(p)["seconds"] or 1.0) - start)
        self.layer(self._name(name or Path(file).stem), "recording", at, seconds, gain, pan, "a recording", chain, bus, file=file, start=start or None, **kw)
        return self

    # --- shaping what is there ---
    @block("mix", "near-silence just before something huge; the ear leans in, and the hit lands twice as hard")
    def hush(self, at, seconds: float = 0.2, depth: float = -40):
        self.d["moments"].append({"do": "hush", "at": self.when(at).text(), "seconds": round(float(seconds), 3), "depth": depth})
        return self

    @block("mix", "the one moment everything serves: the rest is held back so that this hits `lift` dB harder. Flame picks the biggest hit by itself; use this to choose another, or s.climax(None) for none")
    def climax(self, at, lift: float = 4):
        self.d["moments"] = [m for m in self.d["moments"] if m["do"] != "climax"]
        self._told = True
        if at is not None:
            self.d["moments"].append({"do": "climax", "at": self.when(at).text(), "lift": lift})
        return self

    @block("mix", "the world goes dull for a while: a shock, being under water, slow motion")
    def muffle(self, at, seconds: float = 1.0, hz: float = 420):
        self.d["moments"].append({"do": "muffle", "at": self.when(at).text(), "seconds": round(float(seconds), 3), "hz": hz})
        return self

    @block("mix", "everything sags in pitch and time, like a tape grabbed by hand")
    def slow(self, at, seconds: float = 0.6):
        self.d["moments"].append({"do": "slow", "at": self.when(at).text(), "seconds": round(float(seconds), 3)})
        return self

    @block("mix", "changes the character of a block after adding it, by its name: s.feel(\"impact\", heavier=0.6, darker=0.3). Words: bigger smaller heavier lighter sharper softer brighter darker rougher cleaner longer shorter closer farther colder warmer angrier calmer stranger metallic; 0 to 1")
    def feel(self, name: str, **words):
        hit = [l for l in self.d["layers"] if name == "all" or l["name"] == name or l["name"].startswith(name + "/")]
        if not hit:
            raise FlameError(f"There is no block or layer called '{name}'.", "unknown-layer", fix="Names: " + ", ".join(dict.fromkeys(l["name"].split("/")[0] for l in self.d["layers"])))
        feel(hit, words)
        return self

    @block("mix", "turns a block or layer up or down in dB")
    def level(self, name: str, db: float):
        hit = [l for l in self.d["layers"] if name == "all" or l["name"] == name or l["name"].startswith(name + "/")]
        if not hit:
            raise FlameError(f"There is no block or layer called '{name}'.", "unknown-layer", fix="Names: " + ", ".join(dict.fromkeys(l["name"].split("/")[0] for l in self.d["layers"])))
        for l in hit:
            g = l.get("gain", 0)
            l["gain"] = [[p[0], p[1] + db, *p[2:]] for p in g] if isinstance(g, list) else round(g + db, 2)
        return self

    @block("mix", "the same block with other dice: every number is another roar, another splash. flame audio takes <id> <name> makes ten and says which is best")
    def take(self, name: str, n: int):
        hit = [l for l in self.d["layers"] if l["name"] == name or l["name"].startswith(name + "/")]
        if not hit:
            raise FlameError(f"There is no block or layer called '{name}'.", "unknown-layer", fix="Names: " + ", ".join(dict.fromkeys(l["name"].split("/")[0] for l in self.d["layers"])))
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
