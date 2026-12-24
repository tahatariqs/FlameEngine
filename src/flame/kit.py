"""Direct a move like a short fight scene. Every block here is a finished-looking piece with weight, overshoot, glow, debris,
camera shake and an aftermath already in it, so a scene script stays short and the result still has juice.

    from flame.kit import Scene
    s = Scene("void-star", "Void star", 6.0, palette="void", world="void", prompt="...")
    hit = s.mark("hit", 1.4)
    s.act([(0, "gather"), (1.2, "reach-up"), (hit, "slam", "expo-in"), (2.4, "recover")])
    s.star(0.2, (0, 12, -20), size=14)
    s.blast(hit, (0, 6, -20), size=40)
    s.shot(0, (3, 4, 11), (0, 8, -20)); s.cut(hit - 0.3, (8, 2, 4), (0, 8, -20), roll=-10)
    s.save()

Places are studs from the caster's feet: x right, y up, -z forward. Times are seconds from the start of the move.
`flame make <id>` runs effects/<id>/scene.py and writes the effect. Anything a block cannot do goes through `s.add(...)`,
`s.paint(...)` (your own shader-painted texture) and `s.sculpt(...)` (your own mesh).
"""
from __future__ import annotations

import inspect
import json
import math
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import SCHEMA_VERSION, paint as painting
from .core import FlameError, write_text
from .rng import stream


# --- colour -----------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Palette:
    """`ramp` runs from nothing to white hot and colours every painting. `accent` is the second hue, `flecks` are the odd bright chips."""
    ramp: tuple
    accent: str
    flecks: tuple = ("#FFFFFF", "#FFD23A")
    rock: tuple = ("#23263A", "#2E3350", "#1A1C2C")

    dark = property(lambda s: s.ramp[1])
    main = property(lambda s: s.ramp[len(s.ramp) // 2])
    hot = property(lambda s: s.ramp[-2])
    core = property(lambda s: s.ramp[-1])

    @property
    def second(self):
        """The same art in the accent hue."""
        a = self.accent
        return [*self.ramp[:1], mix(a, "#000000", 0.62), a, mix(a, "#FFFFFF", 0.5), "#FFFFFF"]


def mix(a: str, b: str, k: float) -> str:
    p = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * k):02X}" for x, y in zip(p(a), p(b)))


PALETTES = {
    "void": Palette(("#000000", "#0500B4", "#0A46FF", "#14D2FF", "#B4FCFF", "#FFFFFF"), "#9A2BFF", ("#FFFFFF", "#FFD23A", "#4FF6FF", "#FF5BE8"), ("#1B1F38", "#262C52", "#12142A")),
    "crimson": Palette(("#000000", "#8E0516", "#FF1E2E", "#FF8A6A", "#FFF6F0"), "#FF2BA6", ("#FFFFFF", "#FF7AB8", "#FFC04A"), ("#2A1418", "#3A1A20", "#190B0E")),
    "solar": Palette(("#000000", "#C23A00", "#FF9A12", "#FFE066", "#FFFFFF"), "#25D8FF", ("#FFFFFF", "#FFE066", "#5CF0FF"), ("#3A2C22", "#4A3828", "#241A14")),
    "emerald": Palette(("#000000", "#04642C", "#12E86A", "#9CFFC0", "#FFFFFF"), "#FFB01F", ("#FFFFFF", "#FFC933", "#9CFFC0"), ("#16301F", "#1E4029", "#0D1C13")),
    "sea": Palette(("#000000", "#05489E", "#12B8E8", "#8CF4FF", "#FFFFFF"), "#1FFFB0", ("#FFFFFF", "#8CF4FF", "#5CFFC4"), ("#16283A", "#1E3650", "#0D1826")),
    "violet": Palette(("#000000", "#3A0AA8", "#8E3BFF", "#D9A6FF", "#FFFFFF"), "#FF3BD0", ("#FFFFFF", "#FF8AF0", "#FFD23A"), ("#241A3A", "#302350", "#160F26")),
    "ember": Palette(("#000000", "#A01800", "#FF5A0A", "#FFC04A", "#FFFFFF"), "#FFD23A", ("#FFFFFF", "#FFC04A", "#FF7A2A"), ("#2C211E", "#3A2B26", "#1A1311")),
    "frost": Palette(("#000000", "#1C58B8", "#66C8FF", "#D4F6FF", "#FFFFFF"), "#B79BFF", ("#FFFFFF", "#D4F6FF", "#B79BFF"), ("#2A3A4E", "#38506A", "#1A2432")),
    "toxic": Palette(("#000000", "#2F6A00", "#9CFF12", "#E4FF8A", "#FFFFFF"), "#B02BFF", ("#FFFFFF", "#E4FF8A", "#C86BFF"), ("#20281A", "#2C3823", "#12180E")),
    "holy": Palette(("#000000", "#B07A10", "#FFDC6A", "#FFF6CC", "#FFFFFF"), "#8ACBFF", ("#FFFFFF", "#FFF0A8", "#A8DCFF"), ("#4A4438", "#5C5546", "#2C2820")),
    "blossom": Palette(("#000000", "#A8145C", "#FF5CA8", "#FFC4E0", "#FFFFFF"), "#8A5CFF", ("#FFFFFF", "#FFC4E0", "#FFE08A"), ("#3A2230", "#4C2D3F", "#22141C")),
}

# --- stages: what the preview world looks like. In a game the effect plays on your own map; `s.domain()` brings a sky and floor along.
_N = {"bloom": {"strength": 0.17, "threshold": 0.9, "spread": 0.72}, "vignette": 0.25, "far": 1400, "env": 0.7}
WORLDS = {
    "void": {**_N, "sky": {"top": "#010106", "horizon": "#02030E", "ground": "#010104", "stars": 0.5}, "key": {"dir": [0.3, 0.8, -0.5], "color": "#3A52C8", "strength": 0.35}, "fill": {"sky": "#0A0F34", "ground": "#05061A"}, "rim": {"dir": [0, 0.5, -1], "color": "#3C62FF", "strength": 0.9},
             "floor": {"kind": "tiles", "color": "#06070F", "color2": "#0A0C18", "tile": 9, "reflect": 0.35, "gloss": 0.55, "spill": 0.8}},
    "black-mirror": {**_N, "sky": {"top": "#020308", "horizon": "#05070F", "ground": "#010103"}, "key": {"dir": [0.4, 0.9, 0.4], "color": "#A8B4D8", "strength": 0.45}, "fill": {"sky": "#141A2C", "ground": "#07080E"}, "rim": {"dir": [0, 0.5, -1], "color": "#8CA6FF", "strength": 0.6},
                     "floor": {"kind": "mirror", "color": "#06070C", "reflect": 0.85, "gloss": 0.9, "blur": 0.010, "spill": 1.4}},
    "night-arena": {**_N, "sky": {"top": "#060A1C", "horizon": "#1C2644", "ground": "#060810", "stars": 0.7, "clouds": {"cover": 0.42, "color": "#0E1430", "light": "#2E4478", "speed": 0.02, "scale": 0.8}}, "fog": {"color": "#141C36", "density": 0.0022}, "key": {"dir": [0.5, 0.8, 0.3], "color": "#8CA0E0", "strength": 0.55}, "fill": {"sky": "#26325C", "ground": "#0E101C"}, "rim": {"dir": [-0.4, 0.4, -1], "color": "#6C8CFF", "strength": 0.9},
                    "floor": {"kind": "tiles", "color": "#1A1E2E", "color2": "#232940", "tile": 6, "reflect": 0.22, "gloss": 0.4, "spill": 0.9}},
    "dusk-arena": {**_N, "sky": {"top": "#161B46", "horizon": "#B0708C", "ground": "#1A1730", "stars": 0.4, "glow": 0.5, "clouds": {"cover": 0.46, "color": "#2C2A56", "light": "#D08AA8", "speed": 0.02, "scale": 0.8}}, "fog": {"color": "#6A5080", "density": 0.0020}, "key": {"dir": [0.55, 0.42, -0.7], "color": "#FFB39A", "strength": 0.8}, "fill": {"sky": "#4A4C8C", "ground": "#241F3A"}, "rim": {"dir": [-0.6, 0.4, -0.9], "color": "#7FA6FF", "strength": 1.0},
                   "floor": {"kind": "tiles", "color": "#37334B", "color2": "#443F5A", "tile": 4.2, "reflect": 0.16, "gloss": 0.35}},
    "day-field": {**_N, "bloom": {"strength": 0.10, "threshold": 1.1}, "vignette": 0.15, "sky": {"top": "#4F84C4", "horizon": "#BBD3E6", "ground": "#8A8F92", "clouds": {"cover": 0.45, "color": "#9FB2C6", "light": "#FFFFFF", "speed": 0.02, "scale": 0.7}}, "key": {"dir": [0.5, 0.9, 0.4], "color": "#FFF2DC", "strength": 1.3, "shadow": 60}, "fill": {"sky": "#8FB2DA", "ground": "#6B675F"},
                  "floor": {"kind": "tiles", "color": "#7C7F80", "color2": "#8E9090", "tile": 5, "reflect": 0.05, "gloss": 0.2}},
    "blood-moon": {**_N, "sky": {"top": "#12030A", "horizon": "#4A0A1C", "ground": "#0C0206", "style": "painted", "glow": 0.5, "clouds": {"cover": 0.44, "color": "#1E050E", "light": "#A81C34", "speed": 0.02, "scale": 0.7}}, "fog": {"color": "#3A0814", "density": 0.0016}, "key": {"dir": [0.1, 0.5, -1], "color": "#FF4A3A", "strength": 0.8}, "fill": {"sky": "#5A1024", "ground": "#1E060C"}, "rim": {"dir": [0, 0.4, -1], "color": "#FF5A4A", "strength": 1.5},
                   "floor": {"kind": "mirror", "color": "#180409", "reflect": 0.6, "gloss": 0.7, "blur": 0.016, "spill": 1.8}},
    "moonlit-sea": {**_N, "sky": {"top": "#050B26", "horizon": "#1C4478", "ground": "#04101E", "style": "painted", "stars": 0.7, "glow": 0.4, "clouds": {"cover": 0.60, "color": "#0A1638", "light": "#5C9AE0", "speed": 0.03, "scale": 1.0},
                                 "moon": {"dir": [-0.22, 0.34, -1], "size": 13, "color": "#EAF4FF", "glow": "#3C82E8", "brightness": 1.7, "rim": 0.5, "heat": 0.5}}, "fog": {"color": "#10305C", "density": 0.0011}, "key": {"dir": [-0.22, 0.42, -1], "color": "#A8CCFF", "strength": 1.0}, "fill": {"sky": "#1E3C78", "ground": "#081C38"}, "rim": {"dir": [-0.2, 0.4, -1], "color": "#9CCBFF", "strength": 1.6},
                    "water": {"deep": "#021026", "mid": "#0A4C88", "light": "#3CC8F0", "foam": "#E4FBFF", "glow": "#18D8FF", "brush": 0.75, "height": 0.8, "length": 34, "reflect": 0.55, "speed": 0.8, "wind": 24}},
}

# --- small builders for keyframes: times are seconds from the start of the layer --------------------------------------
def fade(T, up=0.05, down=0.35, top=1.0):
    """In quickly, hold, out softly."""
    up, down = min(up, T * 0.4), min(down, T * 0.6)
    return [[0, 0], [up, top], *([[T - down, top, "ease-in"]] if T - down > up + 1e-4 else []), [T, 0]]


def spring(size, T, rise=0.32, start=0.0, over=0.16, out=0.0, end=0.0):
    """Shoot past the target size, dip under it, settle; optionally collapse during the last `out` seconds."""
    rise = min(rise, T * 0.5)
    f = lambda k: _times(size, k)
    k = [[0, f(start), "expo-out"], [rise * 0.45, f(1 + over)], [rise * 0.8, f(1 - over * 0.35)], [rise, f(1)]]
    if out and T - out > rise + 0.02:
        k += [[T - out, f(1.0)], [T - out * 0.6, f(1.0 + over * 0.5), "ease-in"], [T, f(end)]]
    elif T > rise + 0.02:
        k += [[T, f(1.0)]]
    return k


def burst(size, T, start=0.06, curve="expo-out"):
    """Almost full size at once, then a slow drift: how a shockwave feels."""
    return [[0, _times(size, start), curve], [T, _times(size, 1)]]


def flicker(T, rate=14, low=0.35, seed=1, top=1.0):
    """Uneven electric flicker, fading in and out at the ends."""
    r = stream(seed, "flicker")
    n = max(3, min(40, int(T * rate)))
    k = [[0, 0]]
    for i in range(1, n):
        k.append([round(T * (i + r.uniform(-0.3, 0.3)) / n, 3), round(top * (r.uniform(low, 1) if i % 2 else r.uniform(0.8, 1)), 3)])
    return [*k, [T, 0]]


def _is_track(v) -> bool:
    return isinstance(v, list) and len(v) > 0 and all(isinstance(q, list) and len(q) >= 2 and isinstance(q[0], (int, float)) for q in v)


def _times(v, k):
    return [round(x * k, 4) for x in v] if isinstance(v, (list, tuple)) else round(v * k, 4)


def join(*tracks):
    """Put keyframe lists after one another in time order, dropping keys that would run backwards."""
    out = []
    for k in tracks:
        for q in k:
            if not out or q[0] > out[-1][0] + 1e-4:
                out.append(list(q))
    return out


# --- poses: R15 joints in degrees ---------------------------------------------------------------------------------------
def pose(root=(0, 0, 0), down=0.08, forward=0.0, waist=(0, 0, 0), neck=(0, 0, 0), left=(12, 0, -14), left_elbow=20, right=(12, 0, 14), right_elbow=20, hips=(10, -10), knees=(-10, -10), stance=7) -> dict:
    """Shoulders: x raises the arm forward (90 level, 180 overhead), z spreads it (left negative, right positive)."""
    return {"Root": {"rot": list(root), "move": [0, round(-down, 3), forward]}, "Waist": list(waist), "Neck": list(neck), "LeftShoulder": list(left), "LeftElbow": [left_elbow, 0, 0], "RightShoulder": list(right), "RightElbow": [right_elbow, 0, 0],
            "LeftHip": [hips[0], 6, -stance], "LeftKnee": [knees[0], 0, 0], "RightHip": [hips[1], -6, stance], "RightKnee": [knees[1], 0, 0]}


POSES = {
    "ready": pose(),
    "gather": pose((8, -14, 0), 0.34, waist=(10, -10, 0), neck=(-6, 14, 0), left=(48, 0, 10), left_elbow=72, right=(48, 0, -10), right_elbow=72, hips=(28, -20), knees=(-34, -30)),
    "reach-up": pose((-6, 0, 0), 0.02, waist=(-8, 0, 0), neck=(16, 0, 0), left=(20, 0, -30), left_elbow=26, right=(172, 0, 10), right_elbow=6, hips=(8, -12), knees=(-6, -8)),
    "both-up": pose((-8, 0, 0), 0.02, waist=(-10, 0, 0), neck=(18, 0, 0), left=(164, 0, -22), left_elbow=10, right=(164, 0, 22), right_elbow=10, hips=(10, -10), knees=(-6, -6)),
    "spread": pose((-6, 0, 0), 0.10, waist=(-10, 0, 0), neck=(12, 0, 0), left=(70, 0, -78), left_elbow=16, right=(70, 0, 78), right_elbow=16, hips=(16, -16), knees=(-14, -14), stance=12),
    "push": pose((14, -10, 0), 0.26, 0.35, (8, -8, 0), (-6, 12, 0), (92, 0, -8), 6, (92, 0, 8), 6, (36, -28), (-40, -14)),
    "point": pose((4, -22, 0), 0.14, 0.1, (2, -16, 0), (4, 30, 0), (24, 0, -30), 40, (96, 0, 6), 2, (20, -18), (-20, -10)),
    "call": pose((-4, -10, 0), 0.12, waist=(-4, -8, 0), neck=(10, -12, 0), left=(10, 0, -34), left_elbow=30, right=(100, 0, 46), right_elbow=8),
    "wind-up": pose((-8, 34, 0), 0.20, -0.15, (-6, 26, 0), (4, -40, 0), (70, 0, -20), 50, (150, 0, 34), 70, (22, -24), (-22, -20)),
    "slam": pose((34, -8, 0), 0.80, 0.4, (26, -8, 0), (-20, 8, 0), (58, 0, -18), 20, (74, 0, 4), 4, (74, -30), (-86, -46)),
    "thrust": pose((16, -34, 0), 0.34, 0.6, (10, -22, 0), (-6, 44, 0), (8, 0, -40), 60, (94, 0, -4), 0, (52, -38), (-52, -8)),
    "slash": pose((10, -46, 0), 0.30, 0.3, (8, -34, 0), (0, 56, 0), (20, 0, -44), 50, (70, 0, -52), 14, (40, -30), (-40, -16)),
    "brace": pose((16, 6, 0), 0.50, 0.3, (12, 4, 0), (4, -6, 0), (92, 0, 14), 96, (92, 0, -14), 96, (46, -32), (-50, -44)),
    "lean-back": pose((-18, 10, 0), 0.22, -0.3, (-10, 6, 0), (18, -8, 0), (60, 0, -50), 30, (60, 0, 50), 30, (30, -4), (-30, -30)),
    "stand-tall": pose((-3, 0, 0), 0.0, waist=(-4, 0, 0), neck=(4, 0, 0), left=(6, 0, -10), left_elbow=8, right=(6, 0, 10), right_elbow=8, hips=(4, -4), knees=(-2, -2)),
    "recover": pose((6, -6, 0), 0.22, 0.2, (6, -4, 0), (-2, 6, 0), (24, 0, -18), 34, (26, 0, 18), 36, (24, -18), (-26, -22)),
    "limp": pose((10, 0, 4), 0.0, waist=(8, 0, 6), neck=(-26, 10, 8), left=(-18, 0, -34), left_elbow=22, right=(-26, 0, 30), right_elbow=18, hips=(-8, 10), knees=(-26, -40), stance=5),
    "struggle": pose((-16, 12, -8), 0.0, waist=(-14, 10, 0), neck=(20, -16, 0), left=(120, 0, -50), left_elbow=46, right=(80, 0, 64), right_elbow=52, hips=(34, -22), knees=(-60, -34), stance=10),
}


@dataclass
class Place:
    binding: str | None = None
    offset: tuple = (0.0, 0.0, 0.0)


@dataclass
class _Shot:
    t: float
    eye: tuple
    look: tuple
    fov: float
    roll: float
    ease: str
    cut: bool


_round = lambda v, n=3: [round(float(x), n) for x in v]


class Scene:
    def __init__(self, id: str, title: str = "", seconds: float = 6.0, prompt: str = "", palette="void", world="black-mirror", seed: int | None = None, caster=(0, 0, 0), root: Path | None = None):
        self.id, self.title, self.seconds, self.prompt = id, title or id.replace("-", " ").capitalize(), float(seconds), prompt
        self.seed = seed if seed is not None else sum(ord(c) * (i + 7) for i, c in enumerate(id)) % 100000
        self.rng = stream(self.seed, "kit")
        self.pal = self.palette(palette)
        here = Path(inspect.stack()[1].filename).resolve()
        self.root = root or next((p for p in here.parents if (p / "flame.json").is_file()), Path.cwd())
        self.world(world)
        self.marks: dict[str, float] = {"start": 0.0}
        self.layers, self.assets, self.bindings, self.shots, self.shakes, self.actors, self.props = [], {}, [{"id": "root", "kind": "transform", "required": True, "label": "The ground under the caster. Its front (-Z) is where the move goes."}], [], [], [], []
        self._hosts: dict[str, dict] = {}
        self.caster_at, self._names, self.low, self._clip, self.preview, self._bind = tuple(caster) if caster else None, {}, {}, None, {}, {}
        self.beats: list[str] = []

    # ==== basics ======================================================================================================
    @staticmethod
    def palette(p) -> Palette:
        if isinstance(p, Palette):
            return p
        if isinstance(p, str):
            if p not in PALETTES:
                raise FlameError(f"There is no palette '{p}'.", "unknown-palette", fix="Use one of " + ", ".join(PALETTES) + ", or Palette(ramp, accent, flecks, rock).")
            return PALETTES[p]
        return Palette(tuple(p), p[len(p) // 2])

    def world(self, name="black-mirror", **changes) -> dict:
        """Choose the preview stage, and change parts of it: `s.world("void", fog={...}, floor={...})` merges into the named look."""
        base = json.loads(json.dumps(WORLDS[name] if isinstance(name, str) else name))
        for k, v in changes.items():
            if v is None:
                base.pop(k, None)
            else:
                base[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
        if "water" in base:
            base.pop("floor", None)
        self.set = base
        return base

    def mark(self, name: str, time: float) -> float:
        """Name an important moment, so it can be retimed later from outside: `flame edit` moves everything that hangs on it."""
        self.marks[name] = float(time)
        return float(time)

    def time(self, at) -> float:
        if isinstance(at, (int, float)):
            return float(at)
        m = re.match(r"([a-z][\w-]*?)([+-][\d.]+)?$", at)
        if not m or m[1] not in self.marks:
            raise FlameError(f"'{at}' does not name a mark of this scene.", "unknown-marker", fix="Marks: " + ", ".join(self.marks))
        return self.marks[m[1]] + float(m[2] or 0)

    def _name(self, base: str) -> str:
        n = self._names[base] = self._names.get(base, 0) + 1
        return base if n == 1 else f"{base}-{n}"

    def point(self, name: str, at=(0, 0, 0), kind="transform", parent="root", label="", **k) -> str:
        """A named place other things can sit on, and that `move` can carry around."""
        self.bindings.append({"id": name, "kind": kind, "parent": parent, "offset": _round(at), "allowDrive": True, **({"label": label} if label else {}), **k})
        return name

    def hand(self, side="right") -> str:
        """The caster's hand, as a place."""
        name = f"{side}-hand"
        if not any(b["id"] == name for b in self.bindings):
            self.bindings.append({"id": name, "kind": "attachment", "onMissing": "freeze", "label": f"The caster's {side} hand, such as {side.capitalize()}GripAttachment"})
            self._bind[name] = {"joint": f"{side.capitalize()}Wrist", "offset": [0, -0.15, 0]}
        return name

    def _where(self, where) -> dict:
        if where is None:
            return {"binding": "root"}
        name, off = (where, (0, 0, 0)) if isinstance(where, str) else where if len(where) == 2 and isinstance(where[0], str) else (None, None)
        if name in self._hosts:  # something riding on a creature gets its own place on the body
            key = (name, tuple(_round(off)))
            if key not in self._hosts[name]:
                self._hosts[name][key] = self.point(f"{name}-spot-{len(self._hosts[name]) + 1}", off, parent=name)
                self.bindings[-1].pop("allowDrive")
            return {"binding": self._hosts[name][key]}
        if isinstance(where, str):
            return {"binding": where}
        if len(where) == 2 and isinstance(where[0], str):
            return {"binding": where[0], "offset": _round(where[1])}
        return {"binding": "root", "offset": _round(where)}

    def add(self, kind: str, at, seconds=None, where=None, name: str = "", low=None, **k) -> str:
        """Any single layer. `at` and `seconds` are times, `where` a place; keyframe times inside `k` count from the start of the layer."""
        t = self.time(at)
        near = max((m for m in self.marks if self.marks[m] <= t + 1e-6), key=lambda m: self.marks[m])
        l = {"id": self._name(name or kind), "kind": kind, **(self._where(where) if kind not in ("post",) or where is not None else {}), "startMarker": near}
        if abs(t - self.marks[near]) > 1e-6:
            l["offsetSeconds"] = round(t - self.marks[near], 4)
        if seconds is not None:
            room = self.seconds - t
            if room <= 0.01:
                raise FlameError(f"'{l['id']}' would start at {t:g} s, but the scene lasts {self.seconds:g} s.", "outside-scene", fix="Start it earlier or give the Scene more seconds.")
            if seconds > room:  # squeeze a long tail so it finishes with the scene
                q = room / seconds
                timed = ("rate",) if kind == "stream" else tuple(k)
                k = {a: [[round(x[0] * q, 4), *x[1:]] for x in b] if a in timed and _is_track(b) else b for a, b in k.items()}
                seconds = room - 1e-4
            l["durationSeconds"] = round(float(seconds), 4)
        l.update({a: b for a, b in k.items() if b is not None})
        if kind in ("debris", "orbit") and "asset" in l:
            l.setdefault("keepShape", True)
        self.layers.append(l)
        n = l.get("count", 0) if kind in ("burst", "orbit", "debris") else 0
        if low is False:
            self.low[l["id"]] = {"enabled": False}
        elif isinstance(low, dict):
            self.low[l["id"]] = low
        elif n > 12:
            self.low[l["id"]] = {"count": max(4, int(n * (0.35 if kind == "burst" else 0.45)))}
        elif kind == "stream":
            self.low[l["id"]] = {"rate": 16 if not isinstance(l["rate"], list) else max(4, min(20, max(q[1] for q in l["rate"]) * 0.3))}
        return l["id"]

    # ==== art =========================================================================================================
    def asset(self, recipe: str, resolution: int | None = None, **params) -> str:
        """Use a recipe from `flame recipes`. The same request twice gives the same asset."""
        extra = {k: params.pop(k) for k in ("source", "palette", "values", "origin", "license") if k in params}
        key = json.dumps([recipe, resolution, params, extra], sort_keys=True)
        if key not in self.assets:
            base = Path(extra["source"].split(":")[-1]).stem if "source" in extra else recipe
            base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
            used = {a["id"] for a in self.assets.values()}
            i, name = 1, base
            while name in used:
                i += 1
                name = f"{base}-{i}"
            a = {"id": name, "recipe": recipe, **extra}
            if resolution:
                a["resolution"] = resolution
                if resolution >= 512:
                    a["quality"] = {"low": {"resolution": resolution // 2}}
            if params:
                a["params"] = params
            self.assets[key] = a
        return self.assets[key]["id"]

    def paint(self, source: str, size=1024, palette=None, seed=None, **values) -> str:
        """A texture painted by shader code. `source` is one of Flame's (`flame paint --list`, e.g. "torn-ring"), a file such as
        "art/scales.glsl", or the GLSL text itself. The palette colours it from dark to white hot."""
        pal = self.pal if palette is None else palette
        ramp = pal if isinstance(pal, (list, tuple)) else self.palette(pal).ramp
        if "(" in source:
            import hashlib
            text = inspect.cleandoc(source) + "\n"
            rel = f"art/{self.id}-{hashlib.sha256(text.encode()).hexdigest()[:8]}.glsl"
            if not (self.root / rel).exists():
                write_text(self.root / rel, text)
            source = rel
        elif not source.endswith(".glsl"):
            source = f"flame:{source}"
        return self.asset("shader-paint", size, source=source, palette=[c.upper() for c in ramp], **({"values": values} if values else {}), **({"seed": seed} if seed is not None else {}))

    def flipbook(self, source: str, size=1024, grid=4, seconds=0.8, palette=None, loop=False, seed=None, **values) -> str:
        """The same, but moving: the painting's `T` runs 0..1 over grid x grid frames."""
        self.paint(source, 256, palette, seed, **values)
        a = next(reversed(self.assets.values()))
        key = json.dumps(["flip", a["source"], a["palette"], grid, seconds, loop, seed, values, size], sort_keys=True)
        if key not in self.assets:
            self.assets[key] = {"id": self._name("flip-" + a["id"]), "recipe": "shader-flipbook", "source": a["source"], "palette": a["palette"], "resolution": size, "quality": {"low": {"resolution": size // 2}},
                                **({"values": values} if values else {}), "params": {"grid": grid, "lifetimeSeconds": seconds, "loop": int(loop), **({"seed": seed} if seed is not None else {})}}
        self._drop_unused = True
        return self.assets[key]["id"]

    def sculpt(self, name: str, model) -> str:
        """Save a `flame.sculpt.Model` as art/<name>.glb and use it as a mesh."""
        from . import forms
        m = model.finish()
        p = self.root / "art" / f"{name}.glb"
        p.parent.mkdir(parents=True, exist_ok=True)
        forms.write_glb(m["parts"], p, m["sockets"])
        return self.asset("supplied-mesh", source=f"art/{name}.glb", origin="Sculpted by this effect's scene script", license="Same as this project")

    glow_art = property(lambda s: s.asset("radial-glow", 128))
    streak_art = property(lambda s: s.asset("tapered-streak", 128))
    fleck_art = property(lambda s: s.asset("ember-fleck", 256))

    # ==== camera ======================================================================================================
    def shot(self, at, eye, look, fov=60, roll=0, ease="smooth") -> None:
        """The camera reaches this view at `at`, travelling from the previous shot with `ease`. Places are studs from the caster."""
        self.shots.append(_Shot(self.time(at), tuple(eye), tuple(look), fov, roll, ease, False))

    def cut(self, at, eye, look, fov=60, roll=0) -> None:
        """A hard cut to a new view. The shot before it keeps drifting forward until the cut."""
        self.shots.append(_Shot(self.time(at), tuple(eye), tuple(look), fov, roll, "constant", True))

    def shake(self, at, power=1.0, seconds=0.6) -> None:
        """A hit the camera feels. 0.3 is a footstep, 1 a heavy blow, 2 the ground breaking. Shakes add up."""
        self.shakes.append((self.time(at), float(power), float(seconds)))

    def punch(self, at, power=1.0, seconds=0.32, where=None) -> None:
        """The lens rushes at the hit and its colours split for a moment."""
        T = seconds
        self.add("post", at, T, where, "punch", low=False, zoom=[[0, 0], [T * 0.12, round(0.10 * power, 4), "ease-out"], [T, 0]], split=[[0, 0], [T * 0.10, round(0.010 * power, 4), "ease-out"], [T, 0]], importance=6, flash=True)

    def flash(self, at, power=1.0, seconds=0.22, color="#FFFFFF") -> None:
        """The whole picture blows out for two or three frames."""
        T = seconds
        self.add("post", at, T, None, "flash", brightness=[[0, 0], [T * 0.08, round(min(0.98, 0.95 * power), 3)], [T * 0.38, round(min(0.9, 0.80 * power), 3), "ease-out"], [T, 0]], exposure=[[0, 1], [T * 0.08, round(1 + 1.8 * power, 3), "ease-out"], [T, 1]], tint=[[0, "#FFFFFF"], [T * 0.1, color], [T * 0.6, color], [T, "#FFFFFF"]], flash=True, importance=7)

    def impact_frame(self, at, seconds=0.10, dark=0.10) -> None:
        """Two or three frames of hard black and white right at the hit, the way anime sells a blow."""
        T, e = seconds, min(0.02, seconds * 0.2)
        self.add("post", at, T, None, "impact-frame", saturation=[[0, 0], [e, -1], [T - e, -1], [T, 0]], contrast=[[0, 0], [e, 0.55], [T - e, 0.55], [T, 0]], brightness=[[0, 0], [e, -dark], [T - e, -dark], [T, 0]], flash=True, importance=7)

    def dim(self, at, seconds, amount=0.5, up=0.25, down=0.4, color="#FFFFFF") -> None:
        """Take the world's light down so the effect owns the picture."""
        T = seconds
        lo = round(1 - amount, 3)
        self.add("post", at, T, None, "dim", exposure=[[0, 1], [min(up, T * 0.4), lo], [max(T - down, T * 0.6), lo], [T, 1]], tint=[[0, "#FFFFFF"], [min(up, T * 0.4), color], [max(T - down, T * 0.6), color], [T, "#FFFFFF"]], importance=4)

    # ==== people ======================================================================================================
    def act(self, keys, weight=1.0) -> None:
        """What the caster does: [(time, "pose name" or pose(...), ease)]. The ease says how that pose is reached."""
        out = []
        for i, k in enumerate(keys):
            q = POSES[k[1]] if isinstance(k[1], str) else k[1]
            out.append({"t": round(self.time(k[0]), 3), "label": k[1] if isinstance(k[1], str) else f"key {i + 1}", "pose": q})
        for a, b in zip(out, keys[1:]):
            a["ease"] = b[2] if len(b) > 2 else "ease-in-out"
        self._clip = {"id": f"{self.id}-act", "title": f"{self.title}: the caster", "rig": "r15", "durationSeconds": self.seconds, "keys": out}
        if not any(b["id"] == "caster" for b in self.bindings):
            self.bindings.append({"id": "caster", "kind": "character", "onMissing": "freeze", "label": "The R15 character who casts"})
        self.add("pose", 0, None, "caster", "act", clip=self._clip["id"], importance=8)

    def look_of(self, **colors) -> None:
        """Colours of the preview caster: head, torso, arms, hands, legs, all; `glow` 0..2; `wears` a list of extra parts."""
        extra = {k: colors.pop(k) for k in ("glow", "wears", "material") if k in colors}
        self.preview["character"] = {**self.preview.get("character", {}), "colors": {**self.preview.get("character", {}).get("colors", {}), **colors}, **extra}

    def victim(self, name: str, at, seconds=None, start=0.0, pose="limp", color="#C9CEDA", floats=0.6, turn=(0, 180, 0), glow=0, scale=1.0, **look) -> str:
        """Someone the move happens to, hanging in the air with their own slow bob and roll. Returns a place that `move` can throw about."""
        T = seconds if seconds is not None else self.seconds - self.time(start)
        self.point(name, at, kind="target", label=f"Target: {name}")
        i = len(self.actors)
        self.actors.append({"binding": name, "standing": False, "pose": {k: v for k, v in (POSES[pose] if isinstance(pose, str) else pose).items() if k != "Root"}, "colors": {"all": color, **look}, "glow": glow, "scale": scale, "rotation": list(turn), "visible": [self.time(start), self.time(start) + T],
                            "idle": {"LeftShoulder": [[1, 0, 0.3], 12, 0.42, i], "RightShoulder": [[1, 0, -0.3], 13, 0.36, i * 1.7], "LeftHip": [[1, 0, 0], 9, 0.33, i * 0.6], "RightHip": [[1, 0, 0], 10, 0.29, i + 2], "Neck": [[0.6, 1, 0], 8, 0.25, i * 2.1]}})
        self._floats = {**getattr(self, "_floats", {}), name: (floats, i)}
        return name

    def move(self, what: str, at, keys, turn=None, face=False, hover=None, **k) -> str:
        """Carry a point or a victim along: keys [(seconds from `at`, (x, y, z) offset, ease)]. Victims keep floating while they move."""
        ks = [[q[0], _round(q[1]), *q[2:]] for q in keys]
        f = getattr(self, "_floats", {}).get(what)
        if hover is None and f and f[0]:
            a, i = f
            hover = {"move": [round(0.45 * a, 3), round(1.1 * a, 3), round(0.35 * a, 3)], "turn": [round(9 * a, 2), round(14 * a, 2), round(11 * a, 2)], "seconds": round(2.6 + 0.37 * (i % 4), 2), "phase": round(i * 1.31, 2)}
        self._moved = {*getattr(self, "_moved", ()), what}
        return self.add("path", at, ks[-1][0], what, f"{what}-path", keys=ks, face=face, **({"turn": turn} if turn else {}), **({"hover": hover} if hover else {}), importance=8, **k)

    def prop(self, asset: str | None = None, at=(0, 0, 0), scale=1.0, turn=(0, 0, 0), color="#5A5E70", material="Slate", **k) -> None:
        """Set dressing for the preview only. It never ships with the effect."""
        self.props.append({**({"asset": asset, "scale": scale} if asset else {"size": list(scale) if isinstance(scale, (list, tuple)) else [scale] * 3}), "position": _round(at), "rotation": _round(turn), "color": color, "material": material, **k})

    # ==== light and particles =========================================================================================
    def light(self, at, seconds, where, power=4.0, reach=45, color=None, shape=None) -> None:
        self.add("light", at, seconds, where, "light", brightness=shape or [[0, 0], [min(0.06, seconds * 0.2), power, "ease-out"], [seconds, 0]], range=min(60, reach), color=color or self.pal.main, importance=4)

    def glow(self, at, seconds, where, size=10, color=None, power=1.4, opacity=1.0, shape=None, behind=0.0) -> None:
        """A soft bloom of light that always faces you."""
        self.add("card", at, seconds, where, "glow", asset=self.glow_art, faceCamera=True, size=shape or spring([size, size], seconds, out=min(0.3, seconds * 0.4)), opacity=fade(seconds, 0.05, seconds * 0.4, opacity), color=color or self.pal.main, brightness=power, zOffset=-behind)

    def star(self, at, where, size=16, seconds=0.5, palette=None, spin=20, power=2.4, light=True) -> None:
        """A star flare that snaps open, holds one breath and closes."""
        T, p = seconds, self.palette(palette or self.pal)
        a = self.paint("star-cross", 512, p)
        self.add("card", at, T, where, "star", asset=a, faceCamera=True, size=[[0, [size * 0.1] * 2, "expo-out"], [T * 0.22, [size * 1.15] * 2], [T * 0.5, [size * 0.9] * 2, "ease-in"], [T, [size * 0.05] * 2]], opacity=fade(T, 0.02, T * 0.3), spin=[[0, -spin], [T, spin * 0.4]], brightness=power, zOffset=1.5, flash=True, importance=7)
        self.glow(at, T * 1.2, where, size * 1.3, p.main, 0.9, 0.7)
        if light:
            self.light(at, T * 1.3, where, 5, size * 2.6, p.main)

    def sparks(self, at, where, count=60, speed=(18, 60), life=(0.35, 0.9), size=0.5, colors=None, gravity=22, direction=None, spread=(180, 180), drag=2.2, power=3.2, **k) -> None:
        """Hot slivers thrown out and falling: thin along their flight, in several colours, never one even spray."""
        cs = colors or self.pal.flecks
        turn = {"rotation": _round(_aim(direction))} if direction else {}
        n = max(1, count // len(cs))
        for i, c in enumerate(cs):
            self.add("burst", at, None, where, "sparks", asset=self.streak_art, count=n if i else count - n * (len(cs) - 1), lifetimeSeconds=list(life), speed=list(speed), spreadDegrees=list(spread), drag=drag, acceleration=[0, -gravity, 0], size=[[0, size * 0.6], [0.12, size * (1.3 - 0.15 * i)], [1, size * 0.1]], squash=[[0, 2.6], [1, 1.2]],
                     orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.9], [1, 0]], color=[[0, "#FFFFFF"], [0.15, c], [1, c]], brightness=power, lightEmission=1, lightInfluence=0, importance=5, **turn, **k)

    def motes(self, at, seconds, where, rate=40, box=(40, 14, 40), rise=3, life=(0.9, 1.8), size=0.35, colors=None, power=2.6, inward=None) -> None:
        """Small bright chips that hang and drift through a whole volume: the air itself feels charged."""
        for i, c in enumerate(colors or self.pal.flecks[:3]):
            self.add("stream", at, seconds, where, "motes", asset=self.streak_art, rate=[[0, 0], [min(0.3, seconds * 0.2), rate / 3], [seconds * 0.85, rate / 3], [seconds, 0]], lifetimeSeconds=list(life), speed=[1, 6], spreadDegrees=[180, 180], acceleration=[0, rise, 0], size=[[0, 0], [0.2, size * (1 + 0.4 * i)], [1, 0.02]], squash=1.4, orientation="VelocityParallel",
                     opacity=[[0, 0], [0.15, 1], [0.75, 0.9], [1, 0]], color=c, brightness=power, lightEmission=1, lightInfluence=0, emitter={"shape": "Box", "size": _round(box)})

    def pull(self, at, seconds, where, reach=24, rate=70, color=None, size=0.6, power=2.6) -> None:
        """Streaks rushing inward to a point: something is about to happen here."""
        L = 0.45
        self.add("stream", at, seconds, where, "pull", asset=self.streak_art, rate=[[0, rate * 0.3], [seconds, rate]], lifetimeSeconds=[L * 0.8, L * 1.2], speed=[-reach / L, -reach / L * 0.8], spreadDegrees=[180, 180], size=[[0, size * 0.3], [0.5, size], [1, size * 0.4]], squash=2.6, orientation="VelocityParallel", opacity=[[0, 0], [0.3, 0.9], [0.9, 1], [1, 0]],
                 color=[[0, self.pal.main], [1, color or "#FFFFFF"]], brightness=power, lightEmission=1, lightInfluence=0, emitter={"shape": "Sphere", "size": [reach * 2] * 3, "surface": True})

    def beam(self, at, seconds, where, height=40, width=18, palette=None, power=2.2) -> None:
        """A shaft of light coming down on a place (its foot)."""
        o = _up(where, height / 2)
        a = self.paint("beam", 512, palette)
        for i, turn in enumerate((0, 90)):
            self.add("card", at, seconds, o, "beam", asset=a, rotation=[90, 0, turn] if turn else [90, 0, 0], size=[[0, [width * 0.1, height], "expo-out"], [seconds * 0.25, [width, height]], [seconds, [width * 0.6, height]]], opacity=fade(seconds, 0.03, seconds * 0.4, 0.85 if i else 1), brightness=power, flash=True, importance=6)

    def embers(self, at, seconds, where, rate=50, box=(40, 1, 40), size=0.4, colors=None, rise=5) -> None:
        """What is left: glowing specks lifting off the ground and going out."""
        for i, c in enumerate(colors or [self.pal.main, self.pal.hot]):
            self.add("stream", at, seconds, where, "embers", asset=self.fleck_art, rate=[[0, rate / 2], [seconds * 0.5, rate / 3], [seconds, 0]], lifetimeSeconds=[0.6, 1.5], speed=[1, 5], spreadDegrees=[40, 40], acceleration=[0.6, rise, 0], drag=0.8, size=[[0, size], [0.6, size * 0.7], [1, 0]], opacity=[[0, 0], [0.1, 1], [0.7, 0.8], [1, 0]], color=[[0, "#FFFFFF"], [0.2, c], [1, self.pal.dark]], brightness=3, lightEmission=1, lightInfluence=0, rotationDegrees=[-180, 180], rotationSpeed=[-90, 90], emitter={"shape": "Box", "size": _round(box)})

    def scar(self, at, seconds, where, size=40, palette=None, power=2.2) -> None:
        """Burnt cracks in the floor that glow hard and cool slowly: the mark the move leaves behind."""
        p = self.palette(palette or self.pal)
        T = seconds
        self.add("card", at, T, _up(where, 0.09), "scar", asset=self.paint("veins", 1024, p, seed=29, arms=13, thick=1.1, glow=0.8), size=[[0, [size * 0.4] * 2, "expo-out"], [0.14, [size] * 2], [T, [size * 1.04] * 2]], opacity=[[0, 1], [T * 0.7, 0.9], [T, 0]], color=[[0, "#FFFFFF"], [T * 0.3, p.hot], [T * 0.75, p.main], [T, p.ramp[2]]], brightness=[[0, power * 1.6], [T * 0.3, power], [T, power * 0.5]], importance=8)

    def rays(self, at, where, count=40, length=9, speed=(60, 140), life=(0.14, 0.34), color=None, power=3, spread=(180, 180), direction=None) -> None:
        """Hard light needles shot outward for a few frames."""
        turn = {"rotation": _round(_aim(direction))} if direction else {}
        self.add("burst", at, None, where, "rays", asset=self.streak_art, count=count, lifetimeSeconds=list(life), speed=list(speed), spreadDegrees=list(spread), drag=4, size=[[0, length * 0.2], [0.3, length * 0.55], [1, length * 0.1]], squash=3, orientation="VelocityParallel", opacity=[[0, 1], [0.6, 0.8], [1, 0]], color=[[0, "#FFFFFF"], [0.5, color or self.pal.hot], [1, self.pal.main]], brightness=power, lightEmission=1, lightInfluence=0, flash=True, **turn)

    def mist(self, at, seconds, where, size=30, count=5, box=(50, 6, 20), palette=None, power=1.0, opacity=0.55, drift=(2, 0.4, 0), additive=True) -> None:
        """Banks of painted fog that glow in the palette and slide by."""
        p = self.palette(palette or self.pal)
        for i in range(2):
            a = self.paint("torn-fog", 512, [p.ramp[0], mix(p.ramp[1], "#000000", 0.45), p.ramp[1], mix(p.ramp[1], p.main, 0.7)], seed=11 + i * 5, cover=0.55)
            self.add("burst", at, None, where, "mist", asset=a, count=max(1, count // 2 + (i == 0 and count % 2)), lifetimeSeconds=[seconds * 0.9, seconds], speed=[0, 1.5], spreadDegrees=[180, 20], acceleration=list(drift), size=[[0, size * 0.8], [1, size * 1.25]], rotationDegrees=[-14, 14], rotationSpeed=[-2.5, 2.5], opacity=[[0, 0], [0.12, opacity], [0.8, opacity * 0.8], [1, 0]], color="#FFFFFF", brightness=power,
                     lightEmission=1 if additive else 0, lightInfluence=0, emitter={"shape": "Box", "size": _round(box)}, importance=4)

    # ==== ground ======================================================================================================
    def pool(self, at, seconds, where, size=16, palette=None, power=1.8, opacity=1.0) -> None:
        """A pool of light lying on the floor."""
        self.add("card", at, seconds, _up(where, 0.06), "pool", asset=self.paint("floor-pool", 512, palette), size=spring([size, size], seconds, out=min(0.4, seconds * 0.4)), opacity=fade(seconds, 0.08, min(0.5, seconds * 0.4), opacity), brightness=power)

    def veins(self, at, seconds, where, size=50, palette=None, power=1.25, accent=True, grow=0.35, rate=10, glow=0.35, thick=0.6) -> None:
        """Lightning that crawls out over the floor, flickers, and answers itself in the accent colour."""
        p = self.palette(palette or self.pal)
        T = seconds
        for i, (ramp, k, sd) in enumerate([(p.ramp, 1.0, 3), *([(p.second, 1.15, 8), (p.second, 0.8, 21)] if accent else [(p.ramp, 0.85, 8)])]):
            a = self.paint("veins", 1024, list(ramp), seed=sd, arms=9 - i, glow=glow, thick=thick)
            self.add("card", self.time(at) + 0.05 * i, T - 0.05 * i, _up(where, 0.08 + 0.03 * i), "veins", asset=a, size=[[0, [size * k * 0.12] * 2, "expo-out"], [min(grow, T * 0.4), [size * k] * 2], [T, [size * k * 1.06] * 2]], rotation=[0, 37 * i, 0], opacity=flicker(T - 0.05 * i, rate, 0.25 if i else 0.6, i + 3, 1.0 if i else 1.0), brightness=power, importance=6 - i, low=None if i == 0 else False)

    def ring(self, at, where, size=60, seconds=0.7, palette=None, art="photon-ring", power=2.4, flat=True, spin=30, **values) -> None:
        """One shock ring racing outward: flat on the floor, or facing the camera."""
        a = self.paint(art, 1024, palette, **values)
        T = seconds
        self.add("card", at, T, _up(where, 0.1) if flat else where, "ring", asset=a, faceCamera=None if flat else True, size=burst([size, size], T), spin=[[0, 0], [T, spin]], opacity=[[0, 1], [T * 0.35, 0.9], [T, 0]], brightness=power, zOffset=0.5, flash=True, importance=6)

    def debris(self, at, where, count=30, size=(0.4, 2.4), speed=(24, 70), up=0.7, gravity=70, life=(1.2, 2.0), floor=0.0, radius=4, glow=0.0, colors=None, spread=70, material="Slate") -> None:
        """Real chunks of stone thrown up, spinning, bouncing down and lying there. `glow` lights their broken edges."""
        p = self.pal
        off = self._where(where).get("offset", [0, 0, 0])
        self.add("debris", at, None, where, "debris", asset=self.asset("boulder", seed=5), variants=[self.asset("boulder", seed=9, planes=10, tall=0.6), self.asset("broken-slab", thickness=0.45)], material=material, count=min(80, count), sizeRange=list(size), originRadius=radius, speed=list(speed), spreadDegrees=spread, outward=1 - up * 0.7, direction=[0, 1, 0], gravity=gravity, drag=0.25,
                 floor=round(floor - off[1] + size[0] * 0.3, 3), spin=[90, 620], lifetimeSeconds=list(life), fadeFraction=0.12, tint=list(colors or p.rock), importance=7, **({"edgeGlow": [[0, glow * 3], [0.4, glow * 1.6], [life[1], 0]], "edgeColor": p.main, "edgeWidth": 0.10} if glow else {}))

    def dust(self, at, where, size=14, count=14, speed=(16, 40), seconds=1.4, palette=None, color=None, opacity=0.7) -> None:
        """A low rolling skirt of painted dust."""
        p = self.palette(palette or self.pal)
        c = color or mix(p.rock[1], p.main, 0.18)
        a = self.paint("torn-fog", 512, ["#000000", mix(c, "#000000", 0.35), c, mix(c, "#FFFFFF", 0.35)], seed=23, flat_=0.75, cover=0.6)
        self.add("burst", at, None, _up(where, size * 0.16), "dust", asset=a, count=count, lifetimeSeconds=[seconds * 0.7, seconds], speed=list(speed), spreadDegrees=[180, 8], drag=2.6, acceleration=[0, 1.2, 0], size=[[0, size * 0.25], [0.25, size * 0.8], [1, size * 1.25]], rotationDegrees=[-180, 180], rotationSpeed=[-25, 25], opacity=[[0, 0], [0.08, opacity], [0.5, opacity * 0.6], [1, 0]],
                 color="#FFFFFF", lightEmission=0.15, lightInfluence=0.35, brightness=1.0, emitter={"shape": "Cylinder", "size": [size * 0.8, 1, size * 0.8], "surface": True})

    def crater(self, at, where, size=20, seconds=3.0, height=9, count=14, palette=None, hot=True, arc=360) -> None:
        """The floor breaks: tall stone teeth punch up in a ring, leaning outward, cracks burn between them, chunks fly."""
        p, T, t0 = self.palette(palette or self.pal), seconds, self.time(at)
        w = self._where(where)
        base = w.get("offset", [0, 0, 0])
        r = stream(self.seed, "crater", str(t0))
        arts = [self.asset("spire", seed=s) for s in (3, 8, 13)]
        for i in range(count):
            a = math.radians(arc) * (i + r.uniform(-0.35, 0.35)) / count
            R = size * 0.5 * r.uniform(0.80, 1.12)
            h = height * r.uniform(0.5, 1.15)
            d = 0.012 * i + r.uniform(0, 0.05)
            L = T - d
            back = min(0.45, L * 0.25)
            self.add("shape", t0 + d, L, (w["binding"], (base[0] + math.sin(a) * R, base[1] - 0.3, base[2] - math.cos(a) * R)), "tooth", asset=arts[i % 3], material="Slate", color=p.rock[i % len(p.rock)], rotation=_round((r.uniform(-34, -18), -math.degrees(a), r.uniform(-9, 9)), 2),
                     size=[[0, [h * 0.8, 0.05, h * 0.8], "expo-out"], [0.10, [h * 1.05, h * 1.22, h * 1.05]], [0.20, [h, h * 0.94, h]], [0.30, [h, h, h]], [L - back, [h, h, h], "ease-in"], [L, [h * 0.8, 0.05, h * 0.8]]], importance=6, low=False if i % 2 else None,
                     **({"edgeGlow": [[0, 5], [0.5, 2.2], [L * 0.8, 0.5], [L, 0]], "edgeColor": p.main, "edgeWidth": 0.05} if hot else {}))
        if hot:
            self.add("card", t0, T, _up(where, 0.07), "crater-cracks", asset=self.paint("veins", 1024, p, seed=17, arms=11, thick=1.6), size=[[0, [size * 0.3] * 2, "expo-out"], [0.16, [size * 2.1] * 2], [T, [size * 2.2] * 2]], opacity=[[0, 1], [T * 0.5, 0.85], [T, 0]], brightness=[[0, 3.2], [0.4, 2.0], [T, 0.4]], importance=7)

    # ==== water ======================================================================================================
    def ripple(self, at, where, size=60, seconds=3.0, height=1.2, rings=3, palette=None, power=0.9) -> None:
        """Ripple waves running outward over a water surface: painted rings, and real swells when the stage is a sea."""
        p, t = self.palette(palette or self.pal), self.time(at)
        o = self._where(where).get("offset", [0, 0, 0])
        for i in range(2):
            T = min(seconds, self.seconds - t - 0.3 * i - 0.01)
            if T < 0.3:
                break
            self.add("card", t + 0.3 * i, T, _up(where, 0.55 + 0.05 * i), "ripple", asset=self.paint("ripples", 1024, p, seed=3 + i), size=[[0, [size * 0.12] * 2, "ease-out"], [T * 0.5, [size * (0.75 + 0.2 * i)] * 2, "ease-out"], [T, [size * (1.1 + 0.2 * i)] * 2]], spin=[[0, 40 * i], [T, 40 * i + 6]], opacity=[[0, 0], [0.12, 1], [T * 0.45, 0.7], [T, 0]], brightness=power, importance=5)
        if "water" in self.set:
            self.set["water"].setdefault("swells", []).append({"at": [o[0], o[2]], "from": round(t, 3), "count": rings, "every": 0.30, "seconds": seconds * 1.2, "radius": size * 0.06, "speed": round(size * 0.55 / seconds * 1.6, 2), "height": height})
            self.set["water"].setdefault("rings", []).append({"at": [o[0], o[2]], "from": round(t, 3), "radius": size * 0.10, "grow": round(size * 0.30 / seconds * 2, 2), "strength": 1.0, "seconds": seconds, "width": 2.2, "fill": 0.6, "squash": 1.0})

    def heave(self, at, where, height=5, width=12, seconds=1.4) -> None:
        """The sea bulges up before something breaks through. Only a sea stage shows it."""
        if "water" in self.set:
            t, o = self.time(at), self._where(where).get("offset", [0, 0, 0])
            self.set["water"].setdefault("bumps", []).append({"at": [o[0], o[2]], "height": [[round(t, 3), 0], [round(t + seconds * 0.35, 3), height, "ease-out"], [round(t + seconds * 0.6, 3), -height * 0.25], [round(t + seconds, 3), 0]], "width": width})

    def splash(self, at, where, size=30, height=14, seconds=1.2, power=1.0, palette=None, lean=0.0, sheets=2, drops=70, tint="#E4F7FF") -> None:
        """Painted water thrown up in a torn crown: it climbs, hangs for a breath, falls back, and leaves foam and ripples."""
        T, turn = seconds, self.rng.uniform(0, 360)
        for i in range(sheets):
            w, h, d = size * (1 - 0.30 * i), height * (1 + 0.45 * i), 0.05 * i
            m = self.asset("flare-ring", base=(0.42, 0.55)[i % 2], curve=(1.25, 1.5)[i % 2], uneven=0.8, tiles=(2, 1)[i % 2], around=72)
            self.add("shape", self.time(at) + d, T, _up(where, -0.5), "crown", asset=m, skin=self.paint("water-crown", 1024, seed=3 + 4 * (i % 2), jag=0.75), blend="alpha", material="Neon", color=tint, rotation=[lean * 14, round(turn + 70 * i, 1), -lean * 18], size=[[0, [w * 0.30, 0.4, w * 0.30], "expo-out"], [T * 0.30, [w * 0.80, h * 2.1, w * 0.80], "ease-out"], [T * 0.46, [w * 0.95, h * 2.2, w * 0.95], "ease-in"], [T, [w * 1.35, h * 0.12, w * 1.35]]],
                     opacity=[[0, 1], [T * 0.72, 0.95], [T, 0]], brightness=1.0 * power, importance=7 - i, low=None if i == 0 else False)
        if drops:
            self.add("burst", at, None, where, "drops", asset=self.streak_art, count=drops, lifetimeSeconds=[T * 0.6, T * 1.25], speed=[height * 1.6, height * 4.4], spreadDegrees=[52, 52], drag=0.6, acceleration=[0, -height * 3.6, 0], size=[[0, 0.4], [0.3, 1.0], [1, 0.25]], squash=1.6, orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.85], [1, 0]], color=[[0, "#FFFFFF"], [0.5, self.pal.hot], [1, self.pal.main]], brightness=1.7 * power,
                     lightEmission=0.8, lightInfluence=0.1, emitter={"shape": "Cylinder", "size": [size * 0.5, 1, size * 0.5]})
            self.add("burst", self.time(at) + 0.04, None, where, "spray", asset=self.paint("torn-fog", 512, ["#000000", "#3FA8DC", "#B4EEFF", "#FFFFFF"], seed=31, cover=0.5), count=max(4, int(size / 4)), lifetimeSeconds=[T * 0.9, T * 1.5], speed=[height * 0.4, height * 1.2], spreadDegrees=[70, 70], drag=1.8, acceleration=[0, -height * 0.4, 0], size=[[0, size * 0.10], [0.4, size * 0.36], [1, size * 0.5]], rotationDegrees=[-180, 180], opacity=[[0, 0], [0.1, 0.5], [0.5, 0.28], [1, 0]], color="#FFFFFF", lightEmission=0.8, lightInfluence=0, brightness=1.2 * power, importance=4)

    def water_body(self, at, layer, where, seconds=2.0, start=None, size=(66, 38, 46), depth=12, resolution=112, thickness=0.35, gravity=90, drag=0.12, glow=0.9, palette=None, droplets=60) -> str:
        """Real 3D water, simulated around the true motion of a creature layer: it climbs the body, tears, falls and slops back.
        `where` is the middle of the pool in studs. Simulating takes minutes the first time and is kept afterwards."""
        p, x = self.palette(palette or self.pal), self._where(where).get("offset", [0, 0, 0])
        t = self.time(at)
        a = self.asset("body-splash", layer=layer, x=x[0], z=x[2], fromSeconds=round(t if start is None else start, 3), seconds=seconds, width=size[0], height=size[1], breadth=size[2], depth=depth, resolution=resolution, thickness=thickness, gravity=gravity, drag=drag, droplets=droplets)
        return self._liquid(t, seconds, x, a, p, glow)

    def water_drop(self, at, where, radius=4, speed=90, slant=0, seconds=1.8, size=(60, 36, 60), resolution=96, glow=0.9, palette=None) -> str:
        """Real 3D water thrown up by something heavy falling in."""
        p, x = self.palette(palette or self.pal), self._where(where).get("offset", [0, 0, 0])
        a = self.asset("body-splash", dropRadius=radius, dropSpeed=speed, slant=slant, seconds=seconds, width=size[0], height=size[1], breadth=size[2], resolution=resolution)
        return self._liquid(self.time(at), seconds, x, a, p, glow)

    def _liquid(self, t, seconds, x, a, p, glow):
        T = min(seconds, self.seconds - t) - 0.02
        return self.add("liquid", t, T, (x[0], x[1], x[2]), "water", asset=a, glow=glow, glowColor=p.main, opacity=[[0, 1], [T - 0.35, 1], [T, 0]], importance=9)

    # ==== creatures ==================================================================================================
    def creature(self, name, seconds, path=None, travel=(), shapes=None, shape_keys=None, scale=2.4, length=185, side=(0, 0, -1), jaw=(), head=(), roll=0, at=0, seed=None, glow="#2BF0E0", mouth="#18D8E8", **k) -> str:
        """A long inked dragon that swims along a path. `travel` is how far its neck has come along the path (studs), `jaw` how wide the
        mouth is (degrees) and `head` turns the head on its neck. Give the head keys that overshoot: the lag of fins, body and whiskers
        follows by itself. Things can ride on it: (name, (0, 0, 40)) is 40 studs behind the head."""
        K = scale
        self._hosts[name] = {}
        m = self.asset("leviathan", scale=K, length=length, rings=170, fins=15)
        self.add("spine", at, seconds, None, name, asset=m, skin=self.asset("armor-leaf", 1024), finSkin=self.asset("feather-fin", 512), bellySkin=self.asset("plate-band", 512), **({"shapes": shapes, "shapeKeys": shape_keys} if shapes else {"path": path}), side=list(side), length=length, segments=60, travel=[list(q) for q in travel], jaw=[list(q) for q in jaw] or 0, headTurn=[list(q) for q in head] or [0, 0, 0], roll=roll,
                 **{**dict(sway=[[0, 0, "linear"], [seconds, seconds * 0.4]], swayAmount=3.6, swayWaves=1.5, heaveAmount=1.8, heaveWaves=2.1, finLag=0.5, finGlow=0.35, drag=0.10, inked=True, markGlow=2.4, markColor=glow, mouthGlow=1.2, mouthColor=mouth, importance=10,
                           whiskers=[{"at": [q * 1.9, -0.6 * K, -9.6 * K], "dir": [q * 0.35, -0.10, 1], "bend": [0, -0.12, 0], "length": 14 * K, "lag": 0.32, "curl": 0.14, "waves": 0.8, "speed": 0.5, "phase": q, "width": 0.16 * K} for q in (-1, 1)]), **k})
        return name

    @staticmethod
    def along(path, near, side=(0, 0, -1)) -> float:
        """How many studs along a creature's path the place nearest to `near` is: write `travel` keys with it."""
        import numpy as np
        from . import choreo
        b = choreo.bake_path(path, side)
        q = np.array(b["p"]).reshape(-1, 3)
        return float(np.argmin(np.linalg.norm(q - np.array(near, float), axis=1)) * b["step"])

    def shed(self, at, seconds, where, rate=90, size=1.2, box=(8, 1, 8)) -> None:
        """Water running off something that has just come up."""
        self.add("stream", at, seconds, where, "shed", asset=self.streak_art, rate=[[0, 0], [min(0.2, seconds * 0.2), rate], [seconds, rate * 0.15]], lifetimeSeconds=[0.5, 1.0], speed=[0.5, 2.5], spreadDegrees=[30, 30], acceleration=[0, -34, 0], size=[[0, size * 0.4], [0.3, size], [1, size * 0.3]], squash=2.2, orientation="VelocityParallel", opacity=[[0, 0.9], [0.7, 0.8], [1, 0]], color=[[0, "#FFFFFF"], [0.5, self.pal.hot], [1, self.pal.main]], brightness=1.5, lightEmission=0.8, lightInfluence=0.1, space="world", emitter={"shape": "Box", "size": _round(box)})

    # ==== big moments =================================================================================================
    def blast(self, at, where, size=50, palette=None, floor=0.0, power=1.0, ring=True, debris=True, star=True, flash=True) -> None:
        """A detonation with layers that arrive one after another: white frame, star, core, toothed ring past the edge of the picture,
        a flat disk of light, floor ring, needles, sparks, stone, dust and a long cooling glow."""
        p, t = self.palette(palette or self.pal), self.time(at)
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        ground = (w["binding"], (o[0], floor, o[2]))
        s = size
        if flash:
            self.flash(t, power, 0.26, mix(p.accent, "#FFFFFF", 0.74))
            self.punch(t, 1.1 * power, 0.36, where)
        self.shake(t, 1.5 * power, 1.0)
        if star:
            self.add("card", t, 0.42, where, "blast-star", asset=self.paint("star-cross", 1024, p, skew=0.05), faceCamera=True, size=[[0, [s * 0.3, s * 0.3], "expo-out"], [0.05, [s * 2.6, s * 1.5]], [0.42, [s * 1.2, s * 0.2]]], opacity=[[0, 1], [0.18, 1], [0.42, 0]], brightness=4, zOffset=3, flash=True, importance=9)
        self.add("card", t, 0.7, where, "blast-core", asset=self.glow_art, faceCamera=True, size=[[0, [s * 0.4] * 2, "expo-out"], [0.08, [s * 1.5] * 2], [0.7, [s * 2.0] * 2]], opacity=[[0, 1], [0.10, 1], [0.3, 0.5], [0.7, 0]], color=[[0, "#FFFFFF"], [0.12, p.hot], [0.5, p.main], [0.7, p.dark]], brightness=2.2, zOffset=1, flash=True, importance=8)
        self.add("card", t, 1.1, where, "blast-wash", asset=self.glow_art, faceCamera=True, size=[[0, [s * 2] * 2, "expo-out"], [0.2, [s * 7] * 2], [1.1, [s * 9] * 2]], opacity=[[0, 0.9], [0.35, 0.75], [1.1, 0]], color=p.ramp[2], brightness=1.1, zOffset=-8, importance=5)
        if ring:
            for i, (a, k, T, d, br) in enumerate((("spike-ring", 4.6, 1.25, 0.05, 2.2), ("torn-ring", 3.0, 1.05, 0.09, 1.5), ("photon-ring", 5.6, 1.5, 0.14, 1.2))):
                self.add("card", t + d, T, where, "blast-ring", asset=self.paint(a, 1024, p), faceCamera=True, size=[[0, [s * 0.12] * 2, "ease-out"], [T * 0.22, [s * k * 0.55] * 2, "ease-out"], [T, [s * k * 1.2] * 2]], spin=[[0, 20 * i], [T, 20 * i + (14 if i % 2 else -10)]], opacity=[[0, 1], [T * 0.4, 0.95], [T * 0.75, 0.35], [T, 0]], color=[[0, "#FFFFFF"], [T * 0.35, "#FFFFFF"], [T * 0.65, p.hot], [T, p.ramp[2]]], brightness=[[0, br * 1.6], [T * 0.4, br], [T, br * 0.8]], zOffset=0.5 - i, importance=8 - i, flash=i == 0)
            self.add("shape", t + 0.04, 0.95, where, "blast-disk", asset=self.asset("disk-band", inner=0.55, wave=0.03, tiles=2), skin=self.paint("torn-ribbon", 1024, p), blend="additive", material="Neon", rotation=[4, 0, -3], size=[[0, [s * 0.1, 1, s * 0.1], "expo-out"], [0.95, [s * 3.4, s * 0.3, s * 3.4]]], spin=[[0, 0, "ease-out"], [0.95, 70]], opacity=[[0, 1], [0.4, 0.9], [0.95, 0]], brightness=2.6, importance=7)
        self.add("card", t + 0.03, 1.1, _up(ground, 0.12), "blast-floor", asset=self.paint("spike-ring", 1024, p, needles=0.7), size=[[0, [s * 0.2] * 2, "expo-out"], [1.1, [s * 3.0] * 2]], opacity=[[0, 1], [0.45, 0.8], [1.1, 0]], spin=[[0, 0], [1.1, 25]], brightness=2.4, importance=7)
        self.pool(t, 1.6, ground, s * 1.5, p, 2.6)
        self.light(t, 1.3, where, 14 * power, 60, p.hot, [[0, 14 * power, "expo-out"], [0.25, 6 * power], [1.3, 0]])
        self.rays(t, where, int(46 * power), s * 0.20, (s * 2.2, s * 5), color=p.hot)
        self.sparks(t + 0.01, where, int(130 * power), (s * 0.7, s * 2.6), (0.5, 1.5), 0.9, [*p.flecks, p.main], 26)
        if debris:
            self.debris(t + 0.02, ground, int(34 * power), (0.5, 0.06 * s), (s * 0.6, s * 1.7), floor=floor, radius=s * 0.14, glow=0.35)
            self.dust(t + 0.06, ground, s * 0.34, 16, (s * 0.5, s * 1.2), 1.5, p)
        self.mist(t + 0.05, 1.5, where, s * 1.8, 7, (s * 2.4, s * 0.5, s * 0.4), p, 1.5, 0.75, (0, 1, 0))

    def black_hole(self, at, until, where, size=16, tilt=(22, -15), palette=None, open=0.55, close=0.42, power=1.0, rocks=34, bend=True) -> None:
        """A black hole with weight: it tears open with an overshoot, two painted storms and a burning disk that crosses in front
        turn round it at different speeds, stones and light fall in, space bends, and it swells once before it collapses. `size` is
        the width of the black middle; the storm around it is four to five times wider."""
        p, t, T = self.palette(palette or self.pal), self.time(at), self.time(until) - self.time(at)
        R = size / 2
        c = T - close
        def grow(k, lag=0.0, end=0.0):
            v = lambda q: [round(x * q, 3) for x in k]
            return join([[0, v(0.01), "expo-out"], [open * (0.45 + lag), v(1.20)], [open * (0.8 + lag), v(0.93)], [open * (1.1 + lag), v(1.02)], [open * (1.5 + lag), v(1.0)]], [[(open * 1.5 + c) / 2, v(1.05), "smooth"], [c - 0.12, v(1.0), "ease-out"], [c + close * 0.22, v(1.14), "ease-in"], [T - 0.02, v(max(end, 0.03))], [T, v(max(end, 0.02))]])
        def turning(speed, d=1):
            return [[0, -90 * d, "expo-out"], [open, 70 * d, "linear"], [c, round(d * (70 + speed * (c - open)), 1), "ease-in"], [T, round(d * (70 + speed * (c - open) + 560), 1)]]
        seen = [[0, 0], [min(0.08, open * 0.3), 1], [T - 0.05, 1], [T, 0]]
        W = lambda k: [round(R * k, 3)] * 2
        self.glow(t, T, where, 1, p.ramp[1], 1.2, 0.8, grow(W(13)), behind=6)
        self.add("shape", t, T, where, "hole", shape="Ball", material="Neon", color="#000000", brightness=0, size=grow([R * 2] * 3), importance=10)
        rim = self.paint("photon-ring", 1024, p, width=0.013)
        self.add("card", t, T, where, "hole-rim", asset=rim, faceCamera=True, size=grow(W(3.10)), spin=turning(40), opacity=seen, brightness=[[0, 8], [open, 4.5], [c, 4.5, "ease-in"], [T, 9]], zOffset=R * 0.4, importance=10)
        for i, (k, sp, br, vals) in enumerate(((5.0, 105, 1.0, {"cover": 0.62, "arcs": 4, "inner": 0.385}), (7.6, 66, 0.7, {"cover": 0.50, "arcs": 7, "inner": 0.30}), (11.0, 34, 0.8, {"cover": 0.16, "arcs": 10, "inner": 0.42}))):
            self.add("card", t + 0.03 * i, T - 0.03 * i, where, "storm", asset=self.paint("torn-ring", 1024, p, seed=5 + 6 * i, **vals), faceCamera=True, size=[[q[0], *q[1:]] for q in grow(W(k), 0.08 * i) if q[0] < T - 0.03 * i - 1e-3] + [[T - 0.03 * i, W(k * 0.02)]], spin=[q for q in turning(sp) if q[0] < T - 0.03 * i - 1e-3] + [[T - 0.03 * i, turning(sp)[-1][1]]], opacity=[[0, 0], [0.1, 1], [T - 0.03 * i - 0.05, 1], [T - 0.03 * i, 0]], brightness=br * power, zOffset=-0.3 - 0.4 * i, importance=9 - i)
        for i, (inner, outer, dy, sp, br, vals, lean) in enumerate(((0.38, 6.8, 0.05, 150, 1.15, {"cover": 0.58, "strands": 16, "hot": 0.35}, (0, 0)), (0.36, 7.8, 0.10, 92, 1.0, {"cover": 0.36, "strands": 22, "hot": 0.1}, (5, 7)))):
            sz = [R * outer, R * outer * 0.8, R * outer]
            self.add("shape", t + 0.06 + 0.05 * i, T - 0.1 - 0.05 * i, where, "disk", asset=self.asset("disk-band", inner=inner, wave=dy, uneven=0.06, tiles=2, seed=4 + i), skin=self.paint("torn-ribbon", 1024, p, seed=9 + i, **vals), blend="additive", material="Neon", rotation=[tilt[0] + lean[0], 20 * i, tilt[1] - lean[1]],
                     size=[q for q in grow(sz, 0.1) if q[0] < T - 0.16 - 0.05 * i] + [[T - 0.1 - 0.05 * i, [round(x * 0.02, 3) for x in sz]]], spin=[q for q in turning(sp) if q[0] < T - 0.16 - 0.05 * i] + [[T - 0.1 - 0.05 * i, turning(sp)[-1][1]]], opacity=[[0, 0], [0.12, 1], [T - 0.22 - 0.05 * i, 1], [T - 0.1 - 0.05 * i, 0]], brightness=br * power, importance=9 - i)
        if rocks:
            self.add("orbit", t, T, where, "captured", asset=self.asset("boulder", seed=5), variants=[self.asset("boulder", seed=9, planes=10, tall=0.6)], material="Slate", count=rocks, radiusRange=[R * 1.5, R * 4.6], heightJitter=R * 0.8, sizeRange=[R * 0.05, R * 0.32], rotation=[tilt[0], 0, tilt[1]], groundDrop=-R * 2.2, groundSpread=R * 2, lift=[[0, 0], [open * 2.2, 1, "ease-out"], [T, 1]], radius=[[0, 1.5], [open * 2, 1.15], [c, 0.85, "ease-in"], [T, 0.04]], angle=[[0, 0, "ease-in"], [c, round(58 * c, 1), "ease-in"], [T, round(58 * c + 300, 1)]],
                     tumble=[20, 160], tint=list(p.rock), delayRange=[0, 0.4], vanishRadius=R * 0.7, importance=7)
        self.pull(t + open * 0.6, max(0.3, T - open * 0.6 - 0.1), where, R * 4.2, 60 * power, p.core, R * 0.10)
        for i, k in enumerate((1, -1)):
            self.light(t, T, (self._where(where)["binding"], [a + b for a, b in zip(self._where(where).get("offset", [0, 0, 0]), (k * R * 1.6, -R * 0.4, R * 1.6))]), 5 * power, 60, p.main, [[0, 0], [open * 0.5, 8 * power], [open, 5 * power], [c, 6 * power], [T, 0]])
        if bend:
            self.add("lens", t, T, where, "bend", low=False, shape="hole", radius=grow([R])[:1] and [[q[0], q[1][0], *q[2:]] for q in grow([R * 1.02])], strength=[[0, 0], [open, 0.22], [c, 0.26], [T, 0]], twist=0.0)
        self.shake(t + open * 0.3, 0.9 * power, 0.7)
        self.shake(c + t, 0.8 * power, close)

    def domain(self, at, seconds, radius=170, palette=None, cover=0.55, cliffs=True, fade_in=0.4, fade_out=0.5, center=(0, 0, -20), floor=True) -> None:
        """The move brings its own world: a painted sky dome and a wall of stone that close over the map and lift again."""
        p, T = self.palette(palette or self.pal), seconds
        ramp = [mix(p.ramp[1], "#000000", 0.97), mix(p.ramp[1], "#000000", 0.80), mix(p.ramp[1], "#000000", 0.45), p.ramp[1], p.main]
        op = [[0, 0], [fade_in, 1], [T - fade_out, 1], [T, 0]]
        self.add("shape", at, T, center, "sky-dome", asset=self.asset("dome", tiles=2), skin=self.paint("nebula-sky", 1024, ramp, cover=cover), blend="alpha", material="Neon", size=[radius * 2] * 3, opacity=op, brightness=1.0, importance=6)
        if cliffs:
            self.add("shape", at, T, (center[0], center[1] - 1, center[2]), "cliffs", asset=self.asset("cliff-ring", count=64, height=0.13), material="Slate", color=p.rock[0], size=[radius * 1.25] * 3, opacity=op, importance=5, low=False)

    # ==== finishing ===================================================================================================
    def _camera(self):
        if not self.shots:
            return
        shots = sorted(self.shots, key=lambda q: q.t)
        if shots[0].t > 0:
            shots.insert(0, replace_shot(shots[0], t=0.0, cut=False))
        keys = []
        for i, q in enumerate(shots):
            nxt = shots[i + 1] if i + 1 < len(shots) else None
            keys.append([q.t, q, nxt.ease if nxt and not nxt.cut else "ease-out"])
            stop = (nxt.t - 0.004) if nxt and nxt.cut else self.seconds if nxt is None and self.seconds > q.t + 0.05 else None
            if stop is not None and stop > q.t + 0.05:  # a held shot never sits still: it leans in a little until the cut
                k = min(0.10, 0.045 * (stop - q.t))
                keys[-1][2] = "linear"
                keys.append([stop, replace_shot(q, eye=tuple(a + (b - a) * k for a, b in zip(q.eye, q.look)), roll=q.roll + (0.6 if q.roll >= 0 else -0.6)), "constant"])
        T = lambda f: [[round(k[0], 4), f(k[1]), k[2]] for k in keys]
        end = self.seconds
        self.shakes.sort()
        self.layers.append({"id": "camera", "kind": "camera", "binding": "root", "startMarker": "start", "durationSeconds": end, "modes": ["cinematic"], "position": T(lambda q: _round(q.eye)), "lookAt": T(lambda q: _round(q.look)), "fov": T(lambda q: round(float(q.fov), 2)), "roll": T(lambda q: round(float(q.roll), 2)), "handheld": self.preview.pop("handheld", 0.55),
                            "shake": self._shake_track(0.34, end), "shakeTurn": self._shake_track(1.05, end), "weight": [[0, 1], [end - 0.25, 1], [end, 0]] if self.preview.pop("give_back", True) else 1, "importance": 10})

    def _shake_track(self, k, end):
        if not self.shakes:
            return 0
        import numpy as np
        ts = {0.0, end}
        for t, p, T in self.shakes:
            ts |= {max(0, t - 0.001), t + 0.02, t + T * 0.2, t + T * 0.5, t + T}
        ts = sorted({round(min(max(x, 0), end), 4) for x in ts})
        if len(ts) > 62:
            ts = sorted({round(x, 4) for x in np.linspace(0, end, 62)})
        def level(x):
            return sum(p * (0 if x < t else min(1, (x - t) / 0.02) * max(0.0, 1 - (x - t) / T) ** 1.7) for t, p, T in self.shakes)
        cap = 4.2 if k < 0.5 else 10.0
        return [[x, round(min(cap, k * level(x)), 4), "linear"] for x in ts]

    def data(self) -> dict:
        """The finished effect as plain data."""
        self._camera()
        for v, (amount, i) in getattr(self, "_floats", {}).items():
            if v not in getattr(self, "_moved", ()):
                self.move(v, 0, [(0, (0, 0, 0)), (self.seconds, (0, 0, 0))])
        used = json.dumps([self.layers, self.props])
        assets = [a for a in self.assets.values() if f'"{a["id"]}"' in used]
        T = self.seconds
        n = 16
        character = None
        if self.caster_at is not None:
            character = {"position": _round(self.caster_at), "rotation": [0, 0, 0], **self.preview.pop("character", {"colors": {"all": "#20283C", "head": "#2A3450"}})}
        e = {"schemaVersion": SCHEMA_VERSION, "id": self.id, "title": self.title, "seed": self.seed, "durationSeconds": round(T, 4), "anchor": "root", "request": {"prompt": self.prompt or self.title},
             "bindings": self.bindings, "assets": assets, "markers": [{"id": k, "time": round(v, 4)} for k, v in sorted(self.marks.items(), key=lambda q: q[1])], "layers": self.layers, "quality": {"low": self.low} if self.low else {},
             "preview": {"stage": "dusk", "in": 0, "out": round(T, 4), "times": [round(T * (i + 0.5) / n, 3) for i in range(n)], "set": self.set, "bindings": {"root": {"position": [0, 0, 0]}, **{b["id"]: {"position": b["offset"]} for b in self.bindings if b.get("parent") == "root"}, **self._bind}, **({"character": character} if character else {}), "actors": self.actors, "props": self.props,
                         "views": {"player": {"eye": [4, 7, 15], "target": [0, 6, -16], "fov": 65}, "side": {"eye": [48, 12, -18], "target": [0, 8, -20], "fov": 55}, "phone": {"eye": [4, 7, 15], "target": [0, 6, -16], "fov": 65}, "three-quarter": {"eye": [28, 16, 12], "target": [0, 7, -18], "fov": 58}}, **self.preview}}
        if not e["quality"]:
            e.pop("quality")
        return e

    def save(self) -> Path:
        """Write effects/<id>/effect.json (and the caster's clip). Then: flame look <id>."""
        e = self.data()
        p = self.root / "effects" / self.id / "effect.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        write_text(p, pretty(e) + "\n")
        if self._clip:
            c = self.root / "clips" / f"{self._clip['id']}.json"
            c.parent.mkdir(exist_ok=True)
            write_text(c, pretty(self._clip) + "\n")
        return p


def replace_shot(q: _Shot, **k) -> _Shot:
    return replace(q, **k)


def _up(where, dy):
    """The same place a little higher, so flat art never fights the floor."""
    if where is None:
        return (0, dy, 0)
    if isinstance(where, str):
        return (where, (0, dy, 0))
    if len(where) == 2 and isinstance(where[0], str):
        return (where[0], (where[1][0], where[1][1] + dy, where[1][2]))
    return (where[0], where[1] + dy, where[2])


def _aim(d):
    """Pitch and yaw that point an emitter's up axis along a direction."""
    x, y, z = d
    return (round(math.degrees(math.atan2(math.hypot(x, z), y)), 3), round(math.degrees(math.atan2(x, z)), 3), 0) if math.hypot(x, z) > 1e-6 else (0 if y >= 0 else 180, 0, 0)


def pretty(x, ind=0, w=170) -> str:
    """JSON with one layer or keyframe list per line, so changes read well."""
    one = json.dumps(x, ensure_ascii=False)
    if len(one) + ind <= w and not (isinstance(x, dict) and ind <= 2):
        return one
    pad = " " * (ind + 2)
    if isinstance(x, dict) and x:
        return "{\n" + ",\n".join(f"{pad}{json.dumps(k)}: {pretty(v, ind + 2, w)}" for k, v in x.items()) + "\n" + " " * ind + "}"
    if isinstance(x, list) and x:
        return "[\n" + ",\n".join(pad + pretty(v, ind + 2, w) for v in x) + "\n" + " " * ind + "]"
    return one
