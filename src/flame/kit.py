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
from dataclasses import dataclass, replace
from pathlib import Path

from . import SCHEMA_VERSION, game
from .core import FlameError, ID_RE, write_text
from .glb import write_glb
from .motion import load_clip
from .rng import stream
from .schema import SELF_TIMED
from .endings import Endings
from .model import Models
from .real import WORLDS as REAL_WORLDS
from .standins import StandIns
from .station import Station
from .breach import Breach
from .wrecks import Wrecks
from .real import Real
from .arsenal import Arsenal
from .roadside import Roadside
from .vehicles import Vehicles
from .volumes import Volumes
from .abyss import Abyss
from .dragon import Beasts
from .blocks import Blocks
from .heist import Heist
from .disasters import Disasters
from .reveal import Reveal
from .assets import RECIPES
from .feats import Feats
from .jaws import Jaws
from .powers import Powers
from .theirs import Theirs
from .turned import Turned
from .strands import Strands


# --- colour -----------------------------------------------------------------------------------------------------------
JOINTS = ("Neck", "Waist", "Root", *(a + b for a in ("Left", "Right") for b in ("Shoulder", "Elbow", "Wrist", "Hip", "Knee", "Ankle")))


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


def _calmer(c: str, k: float) -> str:
    """The same colour as it is in daylight: less loud, just as bright."""
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    grey = "#" + f"{round(0.3 * r + 0.59 * g + 0.11 * b):02X}" * 3
    return mix(c, grey, k).upper()


def _turned(turn):
    from .xform import euler_yxz
    return euler_yxz([float(x) for x in turn])


def mix(a: str, b: str, k: float) -> str:
    """A colour between two: mix("#FF0000", "#FFFFFF", 0.25) is a quarter of the way to white."""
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
    "toxic": Palette(("#000000", "#2F6A00", "#9CFF12", "#E4FF8A", "#FFFFFF"), "#B02BFF", ("#FFFFFF", "#E4FF8A", "#C86BFF"), ("#20281A", "#2C3823", "#12180E")),
    "holy": Palette(("#000000", "#B07A10", "#FFDC6A", "#FFF6CC", "#FFFFFF"), "#8ACBFF", ("#FFFFFF", "#FFF0A8", "#A8DCFF"), ("#4A4438", "#5C5546", "#2C2820")),
    "frost": Palette(("#000000", "#1B5FA8", "#6FD0FF", "#D2F4FF", "#FFFFFF"), "#B9A2FF", ("#FFFFFF", "#D2F4FF", "#9CE4FF"), ("#2A3A52", "#38506E", "#1A2538")),
    "blood": Palette(("#0A0002", "#5A0410", "#C80A22", "#FF3A44", "#FFC8B8", "#FFFFFF"), "#FF7A3A", ("#FFFFFF", "#FF6A6A", "#FF2038"), ("#2A1014", "#3A161C", "#18080B")),
    "storm": Palette(("#0C0B0E", "#3E3A40", "#8E867E", "#CFC6B8", "#F6F1E8"), "#B9A98E", ("#F6F1E8", "#CFC6B8", "#8E867E"), ("#4A4038", "#5C5046", "#2C2620")),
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


def _forward(keys: list) -> list:
    """A block squeezed into little time can put an early key after a late one. The late ones belong to the big moments, so the early one goes."""
    out: list = []
    for q in keys:
        while len(out) > 1 and out[-1][0] >= q[0]:
            out.pop()
        if out and out[-1][0] >= q[0]:
            out.pop()
            q = [max(0.0, q[0]), *q[1:]]
        out.append(q)
    return out


def _plain(v):
    """Numbers and lists as plain Python, whatever library they come from."""
    if isinstance(v, dict):
        return {a: _plain(b) for a, b in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return _plain(v.tolist()) if hasattr(v, "tolist") else v


def _is_track(v) -> bool:
    return isinstance(v, list) and len(v) > 0 and all(isinstance(q, list) and len(q) >= 2 and isinstance(q[0], (int, float)) for q in v)


def _times(v, k):
    return [round(x * k, 4) for x in v] if isinstance(v, (list, tuple)) else round(v * k, 4)


def _smooth(u: float, n: int) -> list:
    """Weights of `n` evenly spaced values at place `u`, for a line without corners."""
    from .choreo import rail_weights
    return [float(x) for x in rail_weights([min(1.0, max(0.0, u))], n)[0]]


def _value(track, default, x: float):
    """What a raw key list is worth at a moment, near enough to start another movement from."""
    if track is None:
        return default
    if not _is_track(track):
        return track
    if x <= track[0][0]:
        return track[0][1]
    for a, b in zip(track, track[1:]):
        if x <= b[0]:
            k = (x - a[0]) / max(1e-6, b[0] - a[0])
            return [round(p + (q - p) * k, 3) for p, q in zip(a[1], b[1])] if isinstance(a[1], (list, tuple)) else round(a[1] + (b[1] - a[1]) * k, 4)
    return track[-1][1]


def _splice(track, a: float, b: float, keys: list) -> list:
    """Replace what a key list does between two moments."""
    keys = [[round(q[0], 4), *q[1:]] for q in keys]
    return [q for q in track if q[0] < a - 0.02] + keys + [q for q in track if q[0] > b + 0.02]


def join(*tracks):
    """Put keyframe lists after one another in time order, dropping keys that would run backwards."""
    out = []
    for k in tracks:
        for q in k:
            if not out or q[0] > out[-1][0] + 1e-4:
                out.append(list(q))
    return out


# --- poses: R15 joints in degrees ---------------------------------------------------------------------------------------
def pose(root=(0, 0, 0), down=0.08, forward=0.0, waist=(0, 0, 0), neck=(0, 0, 0), left=(12, 0, -14), left_elbow=20, right=(12, 0, 14), right_elbow=20, hips=(10, -10), knees=(-10, -10), stance=7, wrist=0) -> dict:
    """A body pose of your own for `s.act` and `s.victim`, in degrees.
    left, right: the shoulders. x raises the arm forward (90 level, 180 overhead), z spreads it (left negative, right positive);
    left_elbow, right_elbow bend it. hips and knees are (left, right): a hip forward is positive, a knee bends with negative values.
    root turns the whole body (x leans it: minus is forward, plus is back; y twists), `down` sinks it in studs, `forward` shifts it, waist and neck turn those joints the same way (minus bends forward). `wrist` tips the right hand and what it holds: minus is down.
    Ready ones: "ready", "gather", "slam" and more, see `flame kit`."""
    return {"Root": {"rot": list(root), "move": [0, round(-down, 3), forward]}, "Waist": list(waist), "Neck": list(neck), "LeftShoulder": list(left), "LeftElbow": [left_elbow, 0, 0], "RightShoulder": list(right), "RightElbow": [right_elbow, 0, 0],
            "LeftHip": [hips[0], 6, -stance], "LeftKnee": [knees[0], 0, 0], "RightHip": [hips[1], -6, stance], "RightKnee": [knees[1], 0, 0], **({"RightWrist": [wrist, 0, 0]} if wrist else {})}



class _Named(dict):
    """A table that says what it has when it is asked for something it lacks."""
    def __init__(self, what, rows):
        super().__init__(rows)
        self.what = what

    def __missing__(self, k):
        import difflib
        near = difflib.get_close_matches(str(k), list(self), 1)
        raise FlameError(f"There is no {self.what} called '{k}'.", f"unknown-{self.what}", fix=(f"Did you mean '{near[0]}'? " if near else "") + "Use one of " + ", ".join(self) + ".")


POSES = _Named("pose", {
    "ready": pose(),
    "gather": pose((-8, -14, 0), 0.34, waist=(-10, -10, 0), neck=(6, 14, 0), left=(48, 0, 10), left_elbow=72, right=(48, 0, -10), right_elbow=72, hips=(57, -7), knees=(-49, -32)),
    "reach-up": pose((6, 0, 0), 0.02, waist=(8, 0, 0), neck=(-16, 0, 0), left=(20, 0, -30), left_elbow=26, right=(172, 0, 10), right_elbow=6, hips=(8, -12), knees=(-6, -8)),
    "both-up": pose((8, 0, 0), 0.02, waist=(10, 0, 0), neck=(-18, 0, 0), left=(164, 0, -22), left_elbow=10, right=(164, 0, 22), right_elbow=10, hips=(10, -10), knees=(-6, -6)),
    "spread": pose((6, 0, 0), 0.10, waist=(10, 0, 0), neck=(-12, 0, 0), left=(70, 0, -78), left_elbow=16, right=(70, 0, 78), right_elbow=16, hips=(16, -16), knees=(-14, -14), stance=12),
    "push": pose((-14, -10, 0), 0.26, 0.35, (-8, -8, 0), (6, 12, 0), (92, 0, -8), 6, (92, 0, 8), 6, (56, 1), (-42, -27)),
    "point": pose((-4, -22, 0), 0.14, 0.1, (-2, -16, 0), (-4, 30, 0), (24, 0, -30), 40, (96, 0, 6), 2, (20, -18), (-20, -10)),
    "call": pose((4, -10, 0), 0.12, waist=(4, -8, 0), neck=(-10, -12, 0), left=(10, 0, -34), left_elbow=30, right=(100, 0, 46), right_elbow=8),
    "wind-up": pose((8, 34, 0), 0.20, -0.15, (6, 26, 0), (-4, -40, 0), (70, 0, -20), 50, (150, 0, 34), 70, (22, -24), (-22, -20)),
    "slam": pose((-34, -8, 0), 0.80, 0.4, (-26, -8, 0), (20, 8, 0), (58, 0, -18), 20, (74, 0, 4), 4, (112, 10), (-78, -50), wrist=-48),
    "thrust": pose((-16, -34, 0), 0.34, 0.6, (-10, -22, 0), (6, 44, 0), (8, 0, -40), 60, (94, 0, -4), 0, (65, 1), (-49, -32)),
    "slash": pose((-10, -46, 0), 0.30, 0.3, (-8, -34, 0), (0, 56, 0), (20, 0, -44), 50, (70, 0, -52), 14, (56, -4), (-46, -30), wrist=-62),
    # the other ways of a sword. Each has the pose it comes from, so that no two cuts of a run are alike: raise > slash-down, low > slash-up, backhand > slash-back
    "raise": pose((14, 12, 0), 0.10, -0.2, (12, 8, 0), (-18, -14, 0), (64, 0, -34), 40, (158, 0, 16), 46, (26, -20), (-20, -18), wrist=-10),
    "slash-down": pose((-28, -10, 0), 0.55, 0.45, (-24, -12, 0), (24, 14, 0), (16, 0, -46), 44, (52, 0, -10), 6, (91, 9), (-63, -41), wrist=-66),
    "low": pose((-16, -48, 0), 0.62, 0.0, (-12, -34, 0), (6, 58, 0), (40, 0, -30), 60, (34, 0, -56), 46, (84, -4), (-68, -43), wrist=-96),
    "slash-up": pose((14, 28, 0), 0.02, 0.35, (12, 24, 0), (-12, -34, 0), (10, 0, -52), 40, (150, 0, 44), 8, (30, -34), (-14, -12), wrist=-24),
    "backhand": pose((-4, -44, 0), 0.34, -0.1, (-4, -36, 0), (0, 60, 0), (30, 0, -40), 60, (100, 0, -66), 84, (32, -26), (-36, -26), wrist=-30),
    "slash-back": pose((-8, 42, 0), 0.30, 0.35, (-6, 32, 0), (0, -52, 0), (34, 0, -50), 60, (84, 0, 74), 6, (54, -6), (-46, -30), wrist=-62),
    "chamber": pose((-6, -26, 0), 0.25, 0.1, (-8, -16, 0), (0, 30, 0), (-20, 0, -50), 60, (-44, 0, 30), 20, (104, -6), (-118, -22), wrist=-34),  # the knee is up: now the foot can go anywhere. The left leg: the sword stays out of its way, film it from that side
    "kick": pose((30, -24, 0), 0.05, 0.35, (-4, -10, 0), (-26, 24, 0), (-40, 0, -50), 30, (-58, 0, 26), 14, (112, -10), (-4, -6), wrist=-34),
    "kick-up": pose((38, -6, 0), 0.06, 0.45, (4, 4, 0), (-34, -4, 0), (-46, 0, -44), 24, (-62, 0, 26), 12, (116, -26), (-2, -8), wrist=-34),  # the whole leg stands straight up, the arms are out of its way
    "turn-away": pose((4, 158, 0), 0.04, waist=(6, 10, 0), neck=(-6, 14, 0), left=(10, 0, -16), left_elbow=22, right=(30, 0, 34), right_elbow=12, hips=(12, -12), knees=(-8, -14), wrist=-40),  # his back to what he has done, the blade low beside him: the last picture
    "clench": pose((2, 158, 0), 0.04, waist=(4, 10, 0), neck=(4, 12, 0), left=(8, 0, -16), left_elbow=20, right=(26, 0, 50), right_elbow=128, hips=(12, -12), knees=(-8, -14)),  # still with their back to it: the hand comes up and closes, it is over
    "guard": pose((-6, 0, 0), 0.03, waist=(-8, 0, 0), neck=(6, 0, 0), left=(112, 0, 14), left_elbow=62, right=(104, 0, -12), right_elbow=70, hips=(17, -15), knees=(-12, -10), stance=9),  # arms up before the face, both feet on the ground: for somebody who waits for a blow (`react` cannot lower a body, so a deep crouch would float)
    "flinch": pose((-6, 0, 0), 0.03, waist=(-20, 0, 0), neck=(-12, 0, 0), left=(124, 0, 22), left_elbow=84, right=(118, 0, -20), right_elbow=92, hips=(30, -14), knees=(-26, -24), stance=11),  # "guard" as it comes down on them: they make themselves small
    "heave": pose((-12, 0, 0), 0.30, waist=(-14, 0, 0), neck=(26, 0, 0), left=(148, 0, -30), left_elbow=62, right=(148, 0, 30), right_elbow=62, hips=(57, 3), knees=(-45, -34), stance=12),  # it is heavy: they go down under it, arms bent, and push it up again ("both-up")
    "brace": pose((-16, 6, 0), 0.50, 0.3, (-12, 4, 0), (-4, -6, 0), (92, 0, 14), 96, (92, 0, -14), 96, (76, -2), (-60, -39)),
    "lean-back": pose((18, 10, 0), 0.22, -0.3, (10, 6, 0), (-18, -8, 0), (60, 0, -50), 30, (60, 0, 50), 30, (30, -4), (-30, -30)),
    "stand-tall": pose((3, 0, 0), 0.0, waist=(4, 0, 0), neck=(-4, 0, 0), left=(6, 0, -10), left_elbow=8, right=(6, 0, 10), right_elbow=8, hips=(4, -4), knees=(-2, -2)),
    "recover": pose((-6, -6, 0), 0.22, 0.2, (-6, -4, 0), (2, 6, 0), (24, 0, -18), 34, (26, 0, 18), 36, (45, -6), (-39, -25)),
    "limp": pose((-10, 0, 4), 0.0, waist=(-8, 0, 6), neck=(26, 10, 8), left=(-18, 0, -34), left_elbow=22, right=(-26, 0, 30), right_elbow=18, hips=(-8, 10), knees=(-26, -40), stance=5),
    "struggle": pose((16, 12, -8), 0.0, waist=(14, 10, 0), neck=(-20, -16, 0), left=(120, 0, -50), left_elbow=46, right=(80, 0, 64), right_elbow=52, hips=(34, -22), knees=(-60, -34), stance=10),
    "bound": pose((0, 0, 0), 0.0, waist=(6, 0, 0), neck=(-22, 12, 0), left=(4, 0, 6), left_elbow=8, right=(4, 0, -6), right_elbow=8, hips=(6, -4), knees=(-8, -14), stance=-1),
    "crushed": pose((-20, 0, 0), 0.0, waist=(-38, 12, 0), neck=(42, 0, 14), left=(58, 0, 26), left_elbow=118, right=(52, 0, -26), right_elbow=122, hips=(96, 84), knees=(-112, -104), stance=-3),
    "hung": pose((0, 0, 0), 0.0, waist=(10, 0, 4), neck=(34, 0, 10), left=(150, 0, -46), left_elbow=10, right=(158, 0, 40), right_elbow=8, hips=(6, -8), knees=(-24, -12), stance=6),
    # what a great blow does to somebody (`send_flying` uses them): folded round it, then thrown open like a doll, then lying where they fell
    "reel-left": pose((0, 0, 0), 0.2, 0, (-6, 38, 14), (8, 44, 10), (64, 0, -84), 20, (-10, 0, 40), 46, (26, -26), (-34, -40)),  # cut from one side: head and chest are torn round, an arm flies
    "reel-right": pose((0, 0, 0), 0.2, 0, (-6, -38, -14), (8, -44, -10), (-10, 0, -40), 46, (64, 0, 84), 20, (-26, 26), (-40, -34)),
    "doubled": pose((0, 0, 0), 0.4, 0, (-48, 8, 0), (-34, 0, 0), (58, 0, -26), 64, (48, 0, 30), 58, (30, 12), (-62, -44)),
    "reel-back": pose((0, 0, 0), 0.1, 0, (30, -8, 0), (34, 0, 0), (-26, 0, -66), 30, (-34, 0, 58), 20, (-22, 16), (-10, -44)),
    "struck": pose((0, 0, 0), 0.0, waist=(-42, 0, -6), neck=(-30, 0, 8), left=(98, 0, -26), left_elbow=10, right=(84, 0, 34), right_elbow=16, hips=(66, 50), knees=(-10, -24), stance=9),  # hips and back driven out, head, arms and feet left behind: a C round the blow
    "flung": pose((0, 0, 0), 0.0, waist=(30, 10, 8), neck=(32, 0, 14), left=(128, 0, -66), left_elbow=24, right=(58, 0, 82), right_elbow=34, hips=(34, -28), knees=(-18, -62), stance=15),
    "sprawled": pose((0, 0, 0), 0.0, waist=(6, 8, 0), neck=(8, 34, 0), left=(14, 0, -96), left_elbow=26, right=(10, 0, 62), right_elbow=22, hips=(4, 22), knees=(-8, -48), stance=13),
    # in the mouth of a beast (`bite` uses them): standing between its teeth, pushing; and hanging out of it
    "wedged": pose((0, 0, 0), 0.0, waist=(6, 0, 0), neck=(16, 0, 0), left=(168, 0, -20), left_elbow=22, right=(168, 0, 20), right_elbow=22, hips=(26, 4), knees=(-34, -22), stance=16),
    "wedged-low": pose((0, 0, 0), 0.0, waist=(-10, 0, 0), neck=(-8, 0, 0), left=(152, 0, -34), left_elbow=66, right=(152, 0, 34), right_elbow=66, hips=(52, 30), knees=(-70, -58), stance=20),
    "draped": pose((0, 0, 0), 0.0, waist=(-46, 8, 0), neck=(-24, 14, 0), left=(120, 0, -20), left_elbow=16, right=(98, 0, 26), right_elbow=22, hips=(4, 14), knees=(-20, -46), stance=8),
    "kneel": pose((-10, 0, 0), 1.9, waist=(-14, 0, 0), neck=(22, 0, 0), left=(10, 0, -12), left_elbow=16, right=(14, 0, 12), right_elbow=20, hips=(84, -8), knees=(-92, -96), stance=8),
    "run": pose((-22, 0, 0), 0.1, waist=(-12, 14, 0), neck=(16, -10, 0), left=(-52, 0, -10), left_elbow=78, right=(66, 0, 10), right_elbow=86, hips=(78, -38), knees=(-64, -58), stance=3),
})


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
    places: tuple = ()


_round = lambda v, n=3: [round(float(x), n) for x in v]


SMOOTH = {"dome", "flare-ring", "helix-band", "fan-blade"}  # surfaces of light: they carry a painting that already has the style

WORLDS.update(REAL_WORLDS)


class Scene(Strands, Powers, Feats, Abyss, Jaws, Beasts, Heist, Reveal, Disasters, Turned, Theirs, Blocks, Endings, Volumes, Vehicles, Models, Real, Arsenal, Roadside, Station, Breach, Wrecks, StandIns):
    def __init__(self, id: str, title: str = "", seconds: float = 6.0, prompt: str = "", palette="void", world="black-mirror", seed: int | None = None, caster=(0, 0, 0), root: Path | None = None):
        self.id, self.title, self.seconds, self.prompt = id, title or id.replace("-", " ").capitalize(), float(seconds), prompt
        self.seed = seed if seed is not None else sum(ord(c) * (i + 7) for i, c in enumerate(id)) % 100000
        self._freezes: list = []
        self.view = None  # where somebody else's camera is, for sheets that fill the picture: view(t) -> (place, aim, field of view)
        self.rng = stream(self.seed, "kit")
        self.pal = self.palette(palette)
        here = Path(inspect.stack()[1].filename).resolve()
        self.root = Path(root) if root else next((p for p in here.parents if (p / "flame.json").is_file()), Path.cwd())
        self.game = game.known(self.root)  # the buyer's own game, if `flame game` has looked at it
        self.style(self.game["style"] if self.game else "anime")
        self.world(world)
        self.marks: dict[str, float] = {"start": 0.0}
        self.layers, self.assets, self.bindings, self.shots, self.shakes, self.actors, self.props = [], {}, [{"id": "root", "kind": "transform", "required": True, "label": "The ground under the caster. Its front (-Z) is where the move goes."}], [], [], [], []
        self._hosts: dict[str, dict] = {}
        self._beasts: dict[str, dict] = {}  # creatures, so that a later block can change how they move
        self.caster_at, self._names, self.low, self._clip, self.preview, self._bind = tuple(caster) if caster else None, {}, {}, None, {}, {}
        self.beats: list[str] = []

    # ==== basics ======================================================================================================
    @staticmethod
    def palette(p) -> Palette:
        if isinstance(p, Palette):
            return p
        if isinstance(p, str):
            if re.fullmatch(r"#[0-9A-Fa-f]{6}", p):  # one colour: everything from its shadow to its white heat
                return Palette(("#000000", mix(p, "#000000", 0.62), p, mix(p, "#FFFFFF", 0.55), "#FFFFFF"), mix(p, "#FFFFFF", 0.3), ("#FFFFFF", mix(p, "#FFFFFF", 0.5), p), tuple(mix(c, p, 0.12) for c in Palette.rock))
            if p not in PALETTES:
                raise FlameError(f"There is no palette '{p}'.", "unknown-palette", fix="Use one of " + ", ".join(PALETTES) + ", one colour such as \"#FF2E88\", or Palette(ramp, accent, flecks, rock).")
            return PALETTES[p]
        return Palette(tuple(p), p[len(p) // 2])

    @staticmethod
    def _colours(c, part="flecks"):
        """Colours as a person may give them: a list, one "#RRGGBB", or the name of a palette."""
        if isinstance(c, str) and c.startswith("#"):
            return [c]
        return list(getattr(Scene.palette(c), part)) if isinstance(c, (str, Palette)) else c

    def _ground(self) -> list | None:
        """Layer after layer of the buyer's own ground, from its top down: turf, earth, deep earth. None when their map is not known."""
        top = ((self.game or {}).get("ground") or {}).get("color")
        return [mix(top, "#000000", 0.12), mix("#7A5230", top, 0.12), "#5E3E22", "#40291A", "#2A1A14", "#1C110C"] if top else None

    def style(self, name: str) -> None:
        """Draw everything the way the buyer's game is drawn: "anime" (painted, hard tones), "realistic" (soft, true colours, no drawn frames), "lowpoly" (facets, flat colours, smooth plastic) or
        "voxel" (cubes and studs, square pixels). `flame game` sets it for the whole project; call this only to differ from it."""
        name = game.CALLED.get(str(name).lower(), name)
        if name not in game.STYLES:
            raise FlameError(f"There is no style '{name}'.", "unknown-style", fix="Use one of " + ", ".join(f"{k} ({v['about']})" for k, v in game.STYLES.items()))
        self.style_name = name

    def _their_stage(self) -> dict:
        """The preview stage that looks like their map: its ground, its hour, its haze."""
        g = self.game or {}
        ground, hour = (g.get("ground") or {}).get("color", "#66705E" if self.style_name != "voxel" else "#5B9A4C"), g.get("clock", 14.0)
        day = 6.5 < hour < 17.5
        base = json.loads(json.dumps(WORLDS["day-field" if day else "night-arena"]))
        base["floor"] = {**base.get("floor", {}), "kind": {"voxel": "studs", "anime": "tiles"}.get(self.style_name, "matte"), "color": mix(ground, "#000000", 0.38) if day else mix(ground, "#0A0E1C", 0.62), "color2": mix(ground, "#000000", 0.44 if day else 0.66), "tile": 16 if self.style_name == "voxel" else 8, "reflect": 0.03 if day else 0.10, "gloss": 0.2}
        return base

    def _by_day(self) -> bool:
        """Is there a bright sky behind this effect?"""
        if self.game and self.game.get("clock") is not None:
            return 6.5 < self.game["clock"] < 17.5
        c = str((self.set.get("sky") or {}).get("horizon", "#000000")).lstrip("#")
        return sum(int(c[i:i + 2], 16) * k for i, k in ((0, 0.3), (2, 0.59), (4, 0.11))) > 120

    def _in_style(self) -> None:
        """The last thing that happens to every scene: what it is made of is brought into the style of their game. Stones and dust take the colour of their ground."""
        if self.__dict__.get("_styled"):
            return
        self._styled = True
        st, ground = game.STYLES[self.style_name], ((self.game or {}).get("ground") or {}).get("color")
        if self._by_day():  # light added to a blue sky turns fire pink: by day a flame covers what is behind it
            for l in self.layers:
                if l["kind"] in ("burst", "stream", "card") and isinstance(l.get("lightEmission"), (int, float)) and 0 < l["lightEmission"] < 0.7:
                    l["lightEmission"] = round(l["lightEmission"] * 0.12, 3)
        if self.style_name == "anime" and not ground:
            return
        grey = {c.upper() for p in PALETTES.values() for c in p.rock} | {c.upper() for c in Palette.rock} | {c.upper() for c in self.pal.rock}
        mine = [mix(ground, "#000000", 0.18), mix(ground, "#FFFFFF", 0.06), mix(ground, "#000000", 0.38)] if ground else None
        if st.get("bricks"):
            self._blocky()
        for a in self.assets.values():
            if "pixels" in st["brush"] and "ink-" in str(a.get("source")) and "brush" not in a:  # it fills the picture: square pixels as large as a hand would be a chess board
                a["brush"] = {"pixels": 128}
            if st["brush"] and a["recipe"] in ("shader-paint", "shader-flipbook", "fluid-flipbook") and "brush" not in a:
                a["brush"] = dict(st["brush"]) if a["recipe"] != "fluid-flipbook" else {k: v for k, v in st["brush"].items() if k != "soft"}
                if st["brush"].get("soft") and a["recipe"] == "fluid-flipbook":
                    a["params"] = {**a.get("params", {}), "steps": 12}
            elif st.get("body") and "brush" not in a and RECIPES.get(a["recipe"], ("",))[0] == "mesh" and a["recipe"] not in SMOOTH:
                a["brush"] = dict(st["body"])
        made = {a["id"] for a in self.assets.values() if a["recipe"] == "supplied-mesh"}  # coins, bricks, a model somebody sculpted: it stays what it is
        for l in self.layers:
            if l["kind"] in ("debris", "orbit") and l.get("asset") in made:
                continue
            if l["kind"] in ("debris", "shape", "orbit", "fracture"):
                if mine and isinstance(l.get("tint"), list) and l["tint"] and all(str(c).upper() in grey for c in l["tint"]):
                    l["tint"] = mine
                elif mine and str(l.get("color", "")).upper() in grey:
                    l["color"] = mine[0]
                if st["stone"] and l.get("material") in ("Slate", "Rock", "Basalt", "Granite", "Concrete", "Cobblestone"):
                    l["material"] = st["stone"]
                if st.get("bricks") and l["kind"] == "debris" and l.get("shape") != "Block" and l.get("asset") not in self.__dict__.get("_lumps_are", ()) and (l.get("material") == "Plastic" or l.get("material") in ("Neon", "CrackedLava") and "skin" not in l):
                    for k in ("asset", "variants", "keepShape", "edgeGlow", "edgeColor", "edgeWidth"):
                        l.pop(k, None)
                    l["shape"] = "Block"
            elif l["kind"] == "liquid" and st.get("facets"):
                l["facets"] = st["facets"]
            if st["glow"] != 1.0 and l["kind"] in ("card", "strand", "ribbon", "stream", "burst", "swarm") and l.get("blend") == "additive" and "brightness" in l:
                b = l["brightness"]
                l["brightness"] = [[q[0], round(q[1] * st["glow"], 3), *q[2:]] for q in b] if isinstance(b, list) else round(b * st["glow"], 3)
        if not st["drawn"]:  # nobody draws a white frame into a realistic game
            self.layers = [l for l in self.layers if not l["id"].startswith(("ink-frame", "invert")) and not l.get("invert")]
        if st.get("calm"):
            for a in self.assets.values():
                if a.get("palette") and "brush" in a:
                    a["palette"] = [_calmer(c, st["calm"]) for c in a["palette"]]

    def world(self, name="black-mirror", **changes) -> dict:
        """Choose the preview stage, and change parts of it: `s.world("void", fog={...}, floor={...})` merges into the named look. "game" = a stage that looks like their own map."""
        street = self.set if getattr(self, "_place", False) and self.props else None
        if isinstance(name, str) and f"city-{name}" in WORLDS and name not in WORLDS:
            name = f"city-{name}"
        if isinstance(name, str) and name != "game" and name not in WORLDS:
            raise FlameError(f"There is no stage '{name}'.", "unknown-kind", fix="Use one of " + ", ".join(["game", *WORLDS]) + ". A street, realistic: s.street(\"dusk\")")
        base = self._their_stage() if name == "game" else json.loads(json.dumps(WORLDS[name] if isinstance(name, str) else name))
        for k, v in changes.items():
            if v is None:
                base.pop(k, None)
            else:
                base[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
        if "water" in base:
            base.pop("floor", None)
        if street:  # another light over the street that already stands there: it keeps its road and its lamps
            base |= {k: street[k] for k in ("floor", "lamps", "real", "windows", "gusts") if k in street and k not in changes and (k == "floor" or k not in base)}
        self.set = base
        return base

    def sky(self, color="#C0203A", moon=True, size=20) -> dict:
        """One colour the power does NOT have, for the whole sky behind it: dark painted clouds lit in it, a great pale moon in it, its light on everybody's edges and a little of it in the floor. A violet beast before a
        violet night cannot be seen; before a red one it is a poster. `moon` = False, or where it stands as a direction such as (0.2, 0.4, -1)."""
        at = [-0.10, 0.44, -1] if moon is True or not moon else [round(float(q), 3) for q in moon]
        dark = lambda k: mix(color, "#000000", k)
        return self.world(self.set if "water" in self.set else "night-arena", sky={"top": dark(0.90), "horizon": dark(0.50), "ground": dark(0.94), "style": "painted", "stars": 0.35, "glow": 0.5, "clouds": {"cover": 0.48, "color": dark(0.86), "light": dark(0.10), "speed": 0.03, "scale": 0.9},
                                                       **({"moon": {"dir": at, "size": size, "color": mix(color, "#FFF6EA", 0.88), "glow": mix(color, "#FFFFFF", 0.12), "brightness": 1.35, "rim": 0.5, "heat": 0.35}} if moon else {})},
                          fog={"color": dark(0.62), "density": 0.0018}, key={"dir": [-0.15, 0.55, -1], "color": mix(color, "#FFFFFF", 0.45), "strength": 0.7}, fill={"sky": dark(0.52), "ground": dark(0.90)}, rim={"dir": [at[0], 0.4, -1], "color": mix(color, "#FFFFFF", 0.35), "strength": 1.4},
                          **({} if "water" in self.set else {"floor": {"color": mix(dark(0.86), "#14141C", 0.4), "color2": mix(dark(0.78), "#1C1C28", 0.4), "reflect": 0.30, "gloss": 0.5}}))

    def film_night(self, color=None, moon=True) -> None:
        """The stage of Flame's own films, for a preview when nobody knows the buyer's place: a dark painted sky in a colour that lets the power stand out, a great moon, a wet floor that takes its light, and light on faces.
        Light on a bright blue day looks like a toy, the same light at night looks like an anime film. It is only the stage: when their map is known (`flame game`), or their game has a style of its own, it does nothing."""
        if self.game or self.style_name != "anime":
            return
        r, g, b = (int(self.pal.main[i:i + 2], 16) for i in (1, 3, 5))
        self.sky(color or ("#1C3C9A" if r > b * 1.2 and r >= g * 0.9 else "#4A2494" if g >= max(r, b) else "#8A2050" if r > g * 1.1 else "#43229A"), moon)
        if moon:
            self.set["sky"]["moon"]["brightness"] = 0.95
        self.set["key"] = {**self.set["key"], "dir": [0.35, 0.7, 0.75], "color": "#DCE4FF", "strength": 0.85}

    def mark(self, name: str, time: float) -> float:
        """Name an important moment. Hang the big things on it (`s.blast(hit, ...)`, `s.shot("hit+0.2", ...)`): change this one number later
        and all of them move with it. The game hears about it too: a script can listen for the marker."""
        self.marks[name] = float(time)
        return float(time)

    def time(self, at) -> float:
        """Seconds of a moment: a number, a marker name, or "marker+0.2"."""
        if isinstance(at, (int, float)):
            return float(at)
        if at in self.marks:  # "shot-15" is a name, not a mark called shot and fifteen seconds before it
            return self.marks[at]
        m = re.match(r"([a-z][\w-]*?)([+-][\d.]+)?$", at)
        if not m or m[1] not in self.marks:
            raise FlameError(f"'{at}' does not name a mark of this scene.", "unknown-marker", fix="Marks: " + ", ".join(self.marks))
        return self.marks[m[1]] + float(m[2] or 0)

    def _name(self, base: str) -> str:
        n = self._names[base] = self._names.get(base, 0) + 1
        return base if n == 1 else f"{base}-{n}"

    def point(self, name: str, at=(0, 0, 0), kind="transform", parent="root", label="", **k) -> str:
        """A named place other things can sit on, and that `move` can carry around."""
        if not ID_RE.match(name):
            small = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "place"
            raise FlameError(f"'{name}' cannot be the name of a place.", "bad-name", fix=f"Small letters, numbers and '-': '{small}'. In the game it may sit on an Attachment of any name: bindings = {{ [\"{small}\"] = gun.Muzzle }}.")
        self.bindings.append({"id": name, "kind": kind, "parent": parent, "offset": _round(at), "allowDrive": True, **({"label": label} if label else {}), **k})
        return name

    def hand(self, side="right") -> str:
        """The caster's hand, as a place."""
        name = f"{side}-hand"
        if not any(b["id"] == name for b in self.bindings):
            self.bindings.append({"id": name, "kind": "attachment", "onMissing": "freeze", "label": f"The caster's {side} hand, such as {side.capitalize()}GripAttachment"})
            self._bind[name] = {"joint": f"{side.capitalize()}Wrist", "offset": [0, -0.15, 0]}
        return name

    def _caster(self) -> None:
        """The character who casts is a place like any other: somebody only has to name it."""
        if not any(b["id"] == "caster" for b in self.bindings):
            self.bindings.append({"id": "caster", "kind": "character", "onMissing": "freeze", "label": "The R15 character who casts"})

    def _feet(self) -> str:
        """The ground under the caster, wherever they are: what "caster" means as a place."""
        self._caster()
        if not any(b["id"] == "caster-ground" for b in self.bindings):
            self.bindings.append({"id": "caster-ground", "kind": "prop", "parent": "caster", "part": "HumanoidRootPart", "offset": [0, -3, 0]})
        return "caster-ground"

    def _where(self, where) -> dict:
        if where is None:
            return {"binding": "root"}
        name, off = (where, (0, 0, 0)) if isinstance(where, str) else where if len(where) == 2 and isinstance(where[0], str) else (None, None)
        if name == "caster":
            where, name = (self._feet(), off), "caster-ground"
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
        l = {"id": self._name(name or kind), "kind": kind, **({"binding": "caster"} if where == "caster" and kind in ("pose", "path", "highlight", "reach") else self._where(where) if kind not in ("post",) or where is not None else {}), "startMarker": near}
        if abs(t - self.marks[near]) > 1e-6:
            l["offsetSeconds"] = round(t - self.marks[near], 4)
        if seconds is None and kind not in SELF_TIMED and "endMarker" not in k:
            seconds = self.seconds - t - 1e-3
        k = {a: _plain(b) for a, b in k.items()}
        for a, lo, hi in (("speed", 0 if kind in ("debris", "fracture") else -500, 500), ("sizeRange", 0.02, 50)):  # very big or very small moves still fit what a layer may hold
            if isinstance(k.get(a), (list, tuple)) and all(isinstance(x, (int, float)) for x in k[a]) and not all(lo <= x <= hi for x in k[a]):
                k[a] = [round(min(hi, max(lo, x)), 4) for x in k[a]]
        if kind in ("burst", "stream", "debris", "fracture"):  # what is still in the air when the scene ends would be cut off
            v = k["lifetimeSeconds"]
            lo, hi = v if isinstance(v, (list, tuple)) else (v, v)
            left = self.seconds - t - sum(k.get(a, 0) for a in ("staggerSeconds", "secondaryDelaySeconds", "holdSeconds", "crackSeconds")) - 2e-3
            if kind == "stream" and seconds + hi > left:
                seconds = max(min(seconds, 0.12), left - hi)
                left -= seconds
            if hi > left > 0.03:
                k["lifetimeSeconds"] = [round(max(0.05, min(lo, left * lo / hi)), 4), round(max(0.05, left), 4)]
        if seconds is not None:
            room = self.seconds - t
            if room <= 0.01:
                raise FlameError(f"'{l['id']}' would start at {t:g} s, but the scene lasts {self.seconds:g} s.", "outside-scene", fix="Start it earlier or give the Scene more seconds.")
            if seconds > room:  # squeeze a long tail so it finishes with the scene
                q = room / seconds
                timed = ("rate",) if kind == "stream" else tuple(a for a in k if a != "path")
                k = {a: [[round(x[0] * q, 4), *x[1:]] for x in b] if a in timed and _is_track(b) else b for a, b in k.items()}
                seconds = room - 1e-4
            l["durationSeconds"] = round(float(seconds), 4)
        if kind not in ("burst", "trail"):
            k = {a: _forward(b) if _is_track(b) and a != "path" else b for a, b in k.items()}  # a path is places, not times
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
        if resolution:
            resolution = 1 << max(4, min(11, round(math.log2(resolution) + 0.2)))  # textures come in powers of two
        extra = {k: params.pop(k) for k in ("source", "palette", "values", "origin", "license", "hollow") if k in params}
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
        """A texture painted by shader code. `source` is one of Flame's (`flame paint`, e.g. "torn-ring"), a file such as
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
            source = f"flame:{source.removeprefix('flame:')}"
        return self.asset("shader-paint", size, source=source, palette=[c.upper() for c in ramp], **({"values": values} if values else {}), **({"seed": seed} if seed is not None else {}))

    def flipbook(self, source: str, size=1024, grid=4, seconds=0.8, palette=None, loop=False, seed=None, **values) -> str:
        """The same, but moving: the painting's `T` runs 0..1 over grid x grid frames."""
        still = self.paint(source, 256, palette, seed, **values)
        a = next(x for x in self.assets.values() if x["id"] == still)
        key = json.dumps(["flip", a["source"], a["palette"], grid, seconds, loop, seed, values, size], sort_keys=True)
        if key not in self.assets:
            used, name = {q["id"] for q in self.assets.values()}, self._name("flip-" + a["id"])
            while name in used:
                name = self._name("flip-" + a["id"])
            self.assets[key] = {"id": name, "recipe": "shader-flipbook", "source": a["source"], "palette": a["palette"], "resolution": size, "quality": {"low": {"resolution": size // 2}},
                                **({"values": values} if values else {}), "params": {"grid": grid, "lifetimeSeconds": seconds, "loop": int(loop), **({"seed": seed} if seed is not None else {})}}
        self._drop_unused = True
        return self.assets[key]["id"]

    def sculpt(self, name: str, model) -> str:
        """Save a `flame.sculpt.Model` as art/<name>.glb and use it as a mesh."""
        m = model.finish()
        p = self.root / "art" / f"{name}.glb"
        p.parent.mkdir(parents=True, exist_ok=True)
        write_glb(m["parts"], p, m["sockets"])
        a = self.asset("supplied-mesh", source=f"art/{name}.glb", origin="Sculpted by this effect's scene script", license="Same as this project")
        self.__dict__.setdefault("_models", {})[a] = model
        return a

    glow_art = property(lambda s: s.asset("radial-glow", 128))
    streak_art = property(lambda s: s.asset("tapered-streak", 128))
    fleck_art = property(lambda s: s.asset("ember-fleck", 256))

    # ==== camera ======================================================================================================
    def shot(self, at, eye, look, fov=60, roll=0, ease="smooth") -> None:
        """The camera reaches this view at `at`, travelling from the previous shot with `ease`. Places are studs from the caster.
        `look` is a point, or a list of things that must all be in the picture: `look=["caster", *heads]`. Flame then aims by itself,
        opens the lens past `fov` when it has to, and steps back if even that is not enough."""
        self._shot(at, eye, look, fov, roll, ease, False)

    def cut(self, at, eye, look, fov=60, roll=0) -> None:
        """A hard cut to a new view. The shot before it keeps drifting forward until the cut. `look` works as in `shot`."""
        self._shot(at, eye, look, fov, roll, "constant", True)

    def last_look(self, at, where, size=36, side=1, fov=48, until=None) -> None:
        """The view a move is remembered by: a hard cut, about a second after the blow, to a high place behind the caster, who stands small at the
        edge of what they did. It looks down into the wound in the ground, swings round and sinks towards it, and the film ends after 1.8 s (`until`),
        before anybody has seen enough. `size` is the `size` of the finish, `side` 1 or -1 the shoulder it looks over. Without it the wound a `finish` leaves is never seen."""
        t, c, me = self.time(at), self._spot(where), self._spot("caster")
        dx, dz = me[0] - c[0], me[2] - c[2]
        far = math.hypot(dx, dz) or 1.0
        dx, dz = dx / far, dz / far
        back = far + max(9.0, size * 0.26)  # so far behind the caster that they are still in the picture
        g = (c[0] + dx * back * 0.27, 0.5, c[2] + dz * back * 0.27)
        eye = lambda k, up, turn: (c[0] + (dx * back - dz * side * size * turn) * k, up * size, c[2] + (dz * back + dx * side * size * turn) * k)
        end = min(self.seconds, self.time(until) if until is not None else t + 1.8)
        self.cut(t, eye(1.20, 0.68, 0.08), g, fov + 2, 5 * side)
        self.shot(end, eye(0.98, 0.44, 0.28), (c[0] + dx * back * 0.38, 0.5, c[2] + dz * back * 0.38), fov - 4, -1 * side, "ease-out")  # nearer, but the one who did it stays whole in the picture
        if until is None:
            self.end_film(min(end, self.seconds - 0.1))

    def beaten_shot(self, at, who, until=None, by="caster", fov=34, far=17.5) -> float:
        """What it comes to, in one picture: beside somebody who has fallen the camera rises over them. They lie large in front, whole, and behind them opens the wound of the blow, and at its far end stands
        the one who did it. Take it after `flying_shot` (or anybody who lies on the floor), 0.8 s, then `last_face` or the end of the film. Returns the time it ends."""
        t = self.time(at)
        end = min(self.seconds, self.time(until) if until is not None else t + 0.85)
        c, me = self._place_at(who, end), self._place_at(by, end) if by != "caster" else self._spot("caster")
        dx, dz = np_unit((c[0] - me[0], c[2] - me[2]))
        eye = lambda k, side, up: (c[0] + dx * far * k - dz * side, up, c[2] + dz * far * k + dx * side)
        look = lambda e, k: tuple(e[i] + (((me[0], 0.0, me[2])[i] - e[i]) / math.dist(me, e) * (1 - k) + (c[i] - e[i]) / math.dist(c, e) * k) * 10 for i in range(3))  # between the two of them
        a, b = eye(0.85, 1.6, 3.6), eye(0.98, 0.6, 7.0)
        self.cut(t, a, look(a, 0.60), fov, -2)
        self.shot(end - 0.02, b, look(b, 0.52), fov - 3, 0, "ease-out")
        self.light(t, end - t + 0.05, (c[0] + dx * 4 - dz * 3, 3.0, c[2] + dz * 4 + dx * 3), 5.0, 15, "#FFF0DC", [[0, 5.0], [end - t + 0.05, 5.0]])
        self.portrait(max(0.0, t - 0.05), end - t + 0.1, by, power=2.2)
        return end

    def last_face(self, at, where, side=-1, who="caster", fov=54, until=None) -> None:
        """The other view a move ends on: low before the face of the one who did it, who has turned their back to it (`act` pose "turn-away", reached just before `at`), and behind them, large,
        what is left. 0.7 s and the film stops (`until`): a second of somebody who stands there is a film that forgot to end. Take it after a wide shot of the hit, or after `last_look`."""
        t, c, me = self.time(at), self._spot(where), self._spot(who)
        aside = math.copysign(1.0, (c[0] - me[0]) or 1.0) * (1 if side < 0 else -1)  # the camera stands on the far side, so that what is left fills the other half of the picture
        spot = lambda back, x, up: (me[0] - aside * x, me[1] + up, me[2] + back)
        end = min(self.seconds, self.time(until) if until is not None else t + 0.75)
        self.cut(t, spot(8.6, 2.5, 1.9), spot(-2.0, -1.0, 4.5), fov, -4 * side)  # near, from the knees up: their face is the last thing anybody sees
        self.shot(end, spot(7.0, 1.9, 2.4), spot(-2.0, -0.7, 4.6), fov - 5, -1 * side, "ease-out")
        self.portrait(max(0.0, t - 0.03), end - t + 0.2, who, power=1.7, turned=True)
        self.embers(max(0.0, t - 0.9), end - t + 0.9, spot(2.5, -1.0, 0.0), 26, (12, 1, 6), 0.2, rise=4)  # what is left of it drifts past them
        self.end_film(min(end, self.seconds - 0.1))

    def hit_shot(self, at, who, hold=0.4, side=1, tall=0.55, lead=0.12, fov=42, up=0.0) -> float:
        """The shot that is most often missing: the one who is hit, seen from the side and close, while it happens. A hard cut `lead` before `at`, square to the line the blow comes along, so that the blow
        crosses the picture and the body fills `tall` of its height; it creeps nearer for `hold` seconds, their face and edges lit. Returns the time it ends: cut to the wide view there
        (`end = s.hit_shot(hit, "target"); s.cut(end, ...)`). `side` = 1 or -1 picks the side, `up` lifts the camera. Without it a blow is something bright far away."""
        t = self.time(at)
        c, me = self._place_at(who, t), self._spot("caster")
        dx, dz = np_unit((c[0] - me[0], c[2] - me[2])) if math.hypot(c[0] - me[0], c[2] - me[2]) > 0.1 else (0.0, -1.0)
        far = 5.6 / (tall * 2 * math.tan(math.radians(fov) / 2))
        look = (c[0], c[1] + 0.4, c[2])
        eye = lambda k: (c[0] + (-dz * side - dx * 0.32) * far * k, max(1.0, c[1] - 0.9 + up), c[2] + (dx * side - dz * 0.32) * far * k)  # a little behind the blow, so that it comes in from the edge of the picture
        a, end = max(0.0, t - lead), min(self.seconds, t + hold)
        self.cut(a, eye(1.0), look, fov, 5 * side)
        self.shot(end - 0.02, eye(0.86), look, fov - 3, 2 * side, "ease-out")
        x, z = (eye(1.0)[0] - c[0]) / far, (eye(1.0)[2] - c[2]) / far
        self.light(max(0.0, a - 0.05), end - a + 0.1, (c[0] + x * 6 - dx * 3, c[1] + 2.5, c[2] + z * 6 - dz * 3), 4.5, 18, "#FFF0DC")
        self.light(max(0.0, a - 0.05), end - a + 0.1, (c[0] - x * 4, c[1] + 3.2, c[2] - z * 4), 8.0, 15, self.pal.main)
        return end

    def change(self, name, only=False, **values) -> list[str]:
        """CHANGE WHAT A BLOCK MADE, in the script itself: `s.change("smoke-column", glow=0.4)`, `s.change("wreck-fire", brightness=2)`. `name` = the beginning of a layer's name, as `flame make` and `flame show` print them; every layer called so gets the values, a number, a colour
        or keys [[seconds, value], ...]. `only=True` = just the one with exactly this name, not "wreck-2" when you say "wreck". Without a value (`s.change("smoke-column")`) it prints what stands there now, with the name of every knob: thin smoke has an opacity of 0.02, not 0.5, so look before you turn. Call it after the block. What `flame set` changes is gone when `flame make` runs the script again; this stays. Gives back the names it changed."""
        got = [l for l in self.layers if l["id"] == name] if only else [l for l in self.layers if l["id"] == name or re.fullmatch(re.escape(name) + r"(-\d+)+", l["id"])] or [l for l in self.layers if l["id"].startswith(name)]
        if not got:
            raise FlameError(f"Nothing in this scene is called '{name}' yet.", "unknown-layer", fix="There is: " + ", ".join(dict.fromkeys(re.sub(r"(-\d+)+$", "", l["id"]) for l in self.layers)))
        if not values:  # what stands there now, for whoever wants to turn it
            for l in got:
                print(f"{l['id']}: " + ", ".join(f"{k}={v}" for k, v in l.items() if k not in ("id", "asset", "variants", "points", "startMarker") and len(str(v)) < 160))
        for l in got:
            l |= {k: [list(q) if isinstance(q, tuple) else q for q in v] if isinstance(v, (list, tuple)) else v for k, v in values.items()}
        return [l["id"] for l in got]

    def start_film(self, at) -> None:
        """The film begins here and not at 0, for a scene whose lamps, fog, smoke or fire must already be there in its first picture: give them 0.3 to 0.8 s before it. In a game they simply begin."""
        self._film_in = self.time(at)

    def end_film(self, at) -> None:
        """The film stops here, while the picture is still at its best. The rest of the scene, in which a game lets everything fade away, is not filmed."""
        t = self.time(at)
        if t > self.seconds + 0.011:  # after its end an effect is taken away, and what it changed in the game is whole again
            raise FlameError(f"The film cannot go on to {t:g} s: the scene is only {self.seconds:g} s long.", "film-too-long", fix=f"Make the scene longer: Scene(..., seconds={t:g}). Everything in it, a burning wreck too, then stays that long.")
        self._film_out = t

    def _shot(self, at, eye, look, fov, roll, ease, cut) -> None:
        many = isinstance(look, (str, list)) and not all(isinstance(q, (int, float)) for q in look)
        self.shots.append(_Shot(self.time(at), tuple(eye), (0, 0, 0) if many else tuple(look), fov, roll, ease, cut, tuple([look] if isinstance(look, str) else look) if many else ()))

    def spot(self, where, at) -> tuple:
        """Where something is in the scene at a moment, in studs: a point, or a place on a creature such as `heads[1]` or
        `(name, (0, -4, -20))`. Use it to put a splash, a victim or a light exactly where a head will be."""
        name, off = (where, (0, 0, 0)) if isinstance(where, str) else where if len(where) == 2 and isinstance(where[0], str) else (None, where)
        if name in (None, "root", "caster"):
            return tuple(_round(off))
        b = self._beasts.get(name)
        if not b:
            q = next((x for x in self.bindings if x["id"] == name), None)
            if not q:
                raise FlameError(f"There is no place called '{name}'.", "unknown-place", fix="Places: caster, " + ", ".join([*self._beasts, *(x["id"] for x in self.bindings)]))
            o = self.spot(q.get("parent") or "root", at)
            if any(l["kind"] == "path" and l["binding"] == name for l in self.layers):  # somebody who is moved is where they are by then
                o = tuple(a + b - c for a, b, c in zip(o, self._place_at(name, self.time(at)), self._spot(name)))
            return tuple(_round(a + c + d for a, c, d in zip(o, q.get("offset", (0, 0, 0)), off)))
        import numpy as np
        from .xform import euler_yxz
        P, F = self._on_beast(name, self.time(at), max(0.0, off[2]))
        if off[2] <= 0 and b["layer"].get("headTurn"):  # a place in the head goes with the head when it turns on its neck
            F = F @ euler_yxz(self._worth(b["layer"]["headTurn"], max(0.0, self.time(at) - b["start"]), 3))
        return tuple(_round(P + F @ np.array((off[0], off[1], min(0.0, off[2])), float)))

    @staticmethod
    def _worth(keys, x: float, size: int) -> list:
        """What a list of keys (or one value for always) is worth at a moment of its layer."""
        from .curves import compile_curve, sample
        if not _is_track(keys):
            return list(keys) if size > 1 else [float(keys)]
        return sample(compile_curve([{"t": q[0], "v": q[1] if size > 1 else [float(q[1])], "ease": q[2] if len(q) > 2 else "smooth"} for q in keys], size), x)

    def _on_beast(self, name: str, t: float, back=0.0) -> tuple:
        """(place, frame) of a creature's body at a moment, `back` studs behind the joint of its head."""
        from . import choreo
        from .curves import compile_curve, sample
        b = self._beasts[name]
        l, x = b["layer"], max(0.0, t - b["start"])
        names = list(l.get("shapes") or {"path": 0})
        if "tables" not in b:
            b["tables"] = [choreo.bake_path(v, None if l.get("side") == "up" else l.get("side", (0, 0, 1))) for v in (l["shapes"].values() if l.get("shapes") else [l["path"]])]
        go = self._worth(l["travel"], x, 1)[0] - back
        w = sample(compile_curve([{"t": q[0], "v": [float(n == q[1]) for n in names], "ease": q[2] if len(q) > 2 else "smooth"} for q in l["shapeKeys"]], len(names)), x) if l.get("shapes") else [1.0]
        got = [(k, *choreo.path_frames(v, go)) for k, v in zip(w, b["tables"]) if abs(k) > 1e-6]
        F = sum(k * f[0] for k, _, f in got)
        X = F[:, 0] / (np_len(F[:, 0]) or 1.0)
        Z = F[:, 2] - X * float(F[:, 2] @ X)
        Z = Z / (np_len(Z) or 1.0)
        F[:, 0], F[:, 1], F[:, 2] = X, [Z[1] * X[2] - Z[2] * X[1], Z[2] * X[0] - Z[0] * X[2], Z[0] * X[1] - Z[1] * X[0]], Z
        return sum(k * p[0] for k, p, _ in got), F

    def _framed(self, q: _Shot) -> _Shot:
        """Aim a shot that was given things instead of a point."""
        import numpy as np
        pts = []
        for w in q.places:
            K = self._beasts[w]["scale"] if isinstance(w, str) and w in self._beasts else 0
            if w in ("caster", "root"):
                pts += [((0, 0.5, 0), 0.5), ((0, 6, 0), 0.8)]
            else:
                pts.append((self.spot((w, (0, 0, -4 * K)) if K else w, q.t), 7.5 * K or 1.0))
        P, R, eye = np.array([a for a, _ in pts], float), np.array([b for _, b in pts], float), np.array(q.eye, float)
        aspect, margin, d = 16 / 9, 1.10, np_unit(P.mean(0) - eye)
        for _ in range(12):
            z = -np.array(d)
            x = np.array(np_unit(np.cross((0, 1, 0), z)))
            y = np.cross(z, x)
            V = P - eye
            far = np.maximum(-(V @ z), 0.5)
            a, b = np.arctan2(V @ x, far), np.arctan2(V @ y, far)
            r = np.arctan2(R, np.linalg.norm(V, axis=1))
            box = [(a - r).min(), (a + r).max(), (b - r).min(), (b + r).max()]
            cx, cy = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
            d = np_unit(-z + x * math.tan(max(-1.2, min(1.2, cx))) + y * math.tan(max(-1.2, min(1.2, cy))))
            tall = max(math.tan((box[3] - box[2]) / 2), math.tan(min(1.5, (box[1] - box[0]) / 2)) / aspect) * margin
            fov = 2 * math.degrees(math.atan(tall))
            if fov > 80:  # even a very wide lens cannot hold it: step back, and stay above the floor
                eye = eye - np.array([d[0], 0, d[2]]) * 0.12 * float(far.max())
        far = float(np.linalg.norm(P - eye, axis=1).mean())
        return replace(q, eye=tuple(_round(eye)), look=tuple(_round(eye + np.array(d) * far)), fov=round(min(84.0, max(q.fov, fov)), 2))

    def handheld(self, much=0.55) -> None:
        """How much the camera breathes, as if somebody held it: 0 a tripod, 0.35 a steady hand, 0.55 as it is, 1.5 somebody who runs."""
        self.preview["handheld"] = float(much)

    def focus(self, at, what, much=1.0, deep=None) -> None:
        """From this moment the lens of the film is sharp at `what` (a place, or how many studs away) and what stands far behind it melts into soft discs of light, as a close shot of a real camera does: a gun, a hand, a car before a lit street. `much` 1 = a long
        lens, 0.4 a hint, 0 everything sharp again. `deep` = how many studs before and behind stay sharp (a third of the distance). Set it again at every cut. For the film only."""
        t = self.time(at)
        if isinstance(what, dict) and "binding" in what:  # what `s.car()` and `s.model()` gave
            what = (what["binding"], (0, what.get("size", (0, 4, 0))[1] / 2, 0))
        if not isinstance(what, (int, float)):
            what = [round(float(v), 3) for v in self._place_at(what, t)]
        self.set.setdefault("focus", []).append([round(t, 4), what, float(much), None if deep is None else float(deep)])
        self.set["focus"].sort(key=lambda q: q[0])

    def shake(self, at, power=1.0, seconds=0.6) -> None:
        """A hit the camera feels. 0.3 is a footstep, 1 a heavy blow, 2 the ground breaking. Shakes add up."""
        self.shakes.append((self.time(at), float(power), float(seconds)))

    def punch(self, at, power=1.0, seconds=0.32, where=None) -> None:
        """The lens rushes at the hit and its colours split for a moment."""
        T = seconds
        self.add("post", at, T, where, "punch", low=False, zoom=[[0, 0], [T * 0.12, round(0.10 * power, 4), "ease-out"], [T, 0]], split=[[0, 0], [T * 0.10, round(0.010 * power, 4), "ease-out"], [T, 0]], importance=6, flash=True)

    def flash(self, at, power=1.0, seconds=0.22, color="#FFFFFF", veil=1.0) -> None:
        """The whole picture blows out for two frames, then the bright things stay overexposed while the black is black again. `veil=0` leaves out the white that lies over
        everything, also over the black: right after an ink frame, or when the thing itself is dark, that is only a grey picture."""
        T, e = seconds, min(0.012, seconds * 0.12)
        self.add("post", at, T, None, "flash", brightness=[[0, 0], [e, round(min(0.98, 0.95 * power) * veil, 3)], [e + 0.018, round(min(0.6, 0.45 * power) * veil, 3), "ease-out"], [e + 0.055, 0]], exposure=[[0, 1], [e, round(1 + 1.9 * power, 3), "ease-out"], [T, 1]], tint=[[0, "#FFFFFF"], [e, color], [T * 0.6, color], [T, "#FFFFFF"]], flash=True, importance=7)

    def impact_frame(self, at, seconds=0.10, dark=0.10, color=None) -> None:
        """Two or three frames of hard black and white right at the hit, the way anime sells a blow. `color` makes them black and that colour."""
        T, e = seconds, min(0.02, seconds * 0.2)
        self.add("post", at, T, None, "impact-frame", saturation=[[0, 0], [e, -1], [T - e, -1], [T, 0]], contrast=[[0, 0], [e, 0.55], [T - e, 0.55], [T, 0]], brightness=[[0, 0], [e, -dark], [T - e, -dark], [T, 0]], tint=color, flash=True, importance=7)

    def dim(self, at, seconds, amount=0.5, up=0.25, down=0.4, color="#FFFFFF") -> None:
        """Take the world's light down so the effect owns the picture."""
        T = seconds
        lo = round(1 - amount, 3)
        self.add("post", at, T, None, "dim", exposure=[[0, 1], [min(up, T * 0.4), lo], [max(T - down, T * 0.6), lo], [T, 1]], tint=[[0, "#FFFFFF"], [min(up, T * 0.4), color], [max(T - down, T * 0.6), color], [T, "#FFFFFF"]], importance=4)

    def grey(self, at, seconds, amount=1.0, color="#FFFFFF", contrast=0.18, up=0.10, down=0.25) -> None:
        """The colour drains out of the whole picture and comes back: a stopped clock, a memory, the second before a big hit. `color`
        tints what is left ("#BFD8FF" is cold). It covers everything, also the effect itself."""
        T = seconds
        a, b = min(up, T * 0.4), max(T - down, T * 0.6)
        self.add("post", at, T, None, "grey", saturation=[[0, 0], [a, -amount, "ease-out"], [b, -amount], [T, 0]], contrast=[[0, 0], [a, contrast], [b, contrast], [T, 0]], tint=[[0, "#FFFFFF"], [a, color], [b, color], [T, "#FFFFFF"]], importance=8)

    # ==== time ========================================================================================================
    def freeze(self, at, seconds, but=("caster",), world=True) -> None:
        """Everything that is in the air at `at` stands still for `seconds`, then goes on from where it was: particles, stones, bodies,
        lights, victims, the sea. Give what must keep moving in `but`: names of layers, points or creatures; "caster" is the player's
        own body. The camera is never held, and whatever starts during the freeze moves normally.
        A thing that was held ends later by that time, so give its keys as if the freeze did not exist."""
        self._freezes.append((self.time(at), float(seconds), (but,) if isinstance(but, str) else tuple(but or ()), world))

    def hitstop(self, at, seconds=0.08) -> None:
        """The trick that makes a blow feel heavy: right after contact the whole picture sticks for a few frames, only the camera shakes.
        0.05 is a jab, 0.08 a heavy blow, 0.14 the last hit of a combo. What `act` does later stays on its time."""
        self.freeze(self.time(at) + 0.035, seconds, ())
        self.__dict__.setdefault("_stops", []).append((self.time(at) + 0.035, float(seconds)))

    def _on_time(self) -> None:
        """A hitstop holds the caster's body too, and everything it does afterwards would come late, blow after blow a little more: the later poses move up by what was lost, so that arm and effect go on meeting."""
        lost = 0.0
        for t, d in sorted(self.__dict__.pop("_stops", [])) if self._clip else []:
            keys, last = self._clip["keys"], 0.0
            lost += d
            for k in keys:
                if k["t"] + lost - d > t + d + 0.10:
                    k["t"] = round(max(last + 0.02, k["t"] - d), 3)
                last = k["t"]

    def time_stop(self, at, seconds, where=(0, 3, 0), but=("caster",), palette=None, size=90, color="#E4ECFF") -> None:
        """Time itself stops: a wave runs out of the caster and turns the world grey behind it, everything hangs in the air, dust glitters
        without moving, and only the caster walks about. When it ends the wave snaps back in, colour returns and all of it falls on."""
        p, t, T = self.palette(palette or self.pal), self.time(at), float(seconds)
        if t > 0.7:  # dust that was already drifting, so that it can hang
            self.motes(t - 0.7, 0.7, where, 90, (size * 0.8, size * 0.3, size * 0.8), life=(1.4, 2.4))
        self.freeze(t + 0.02, T, but)
        self.star(t, where, size * 0.3, 0.35, p, power=3)
        self.impact_frame(t, 0.10)
        self.grey(t + 0.09, T - 0.02, 1.0, color)
        self.punch(t, 1.2)
        self.shake(t, 0.9, 0.5)
        for x, back in ((t, False), (t + T, True)):
            if self.seconds - x < 0.1:
                continue
            if not back:
                self.add("lens", x, 0.7, where, "time-wave", shape="front", radius=[[0, 2, "expo-out"], [0.7, size]], width=[[0, 2], [0.7, size * 0.16]], strength=[[0, 0], [0.04, 0.08], [0.45, 0.03], [0.7, 0]], importance=6, low=False)
            else:
                self.add("lens", x - 0.2, 0.2, where, "time-back", shape="front", radius=[[0, size * 0.7, "ease-in"], [0.2, 2]], width=[[0, size * 0.12], [0.2, 2]], strength=[[0, 0], [0.06, 0.05], [0.18, 0.09], [0.2, 0]], importance=6, low=False)
        self.ring(t, where, size * 0.9, 0.7, p, flat=False)
        self.ring(t + 0.03, (where[0], 0.2, where[2]) if isinstance(where[0], (int, float)) else where, size * 1.1, 0.8, p)
        if self.seconds - t - T > 0.2:
            self.flash(t + T, 0.7, 0.16)
            self.punch(t + T, 1.0)
            self.shake(t + T, 1.2, 0.6)

    def _held(self) -> list:
        """Put the freezes into the layers they catch. Returns when the sky, the sea and idle bodies stand still."""
        from types import SimpleNamespace

        from .project import layer_span
        eff = SimpleNamespace(markers=self.marks, path=self.root / "effects" / self.id / "effect.json")

        def span(l):
            if l["kind"] == "pose" and self._clip and l.get("clip") == self._clip["id"]:  # s.act's clip is not on disk yet
                a = eff.markers.get(l.get("startMarker"), 0.0) + l.get("offsetSeconds", 0.0)
                b = a + l.get("durationSeconds", self._clip["durationSeconds"] / l.get("rate", 1.0))
                return a, b, b
            return layer_span(l, eff)
        carried = {b["id"]: b.get("parent") for b in self.bindings}

        def chain(l):
            got, b = [l["id"], l.get("binding"), l.get("to")], l.get("binding")
            while b in carried and carried[b]:
                b = carried[b]
                got.append(b)
            return [q for q in got if q]
        for t, d, but, world in sorted(self._freezes):
            for l in self.layers:
                if l["kind"] in ("camera", "post") or (l["kind"] == "pose" and "caster" in but):
                    continue
                names = chain(l)
                if any(q == b or q.startswith(b + "-") for b in but if b != "caster" for q in names):
                    continue
                start, _, end = span(l)
                before = sum(h[1] for h in l.get("hold", []))
                if start < t - 1e-4 and end + before > t + 1e-4:
                    l.setdefault("hold", []).append([round(t - start, 4), round(d, 4)])
        for l in self.layers:  # what was held must still be over when the scene is
            if "hold" in l:
                start, stop, end = span(l)
                over = end + sum(h[1] for h in l["hold"]) - self.seconds
                if over > 0 and l["kind"] == "pose" and "durationSeconds" not in l and self._clip and l.get("clip") == self._clip["id"]:  # the body of `act`: its own clip ends sooner
                    L = self._clip["durationSeconds"] = round(max(0.1, self._clip["durationSeconds"] - over - 1e-3), 4)
                    kept = [k for k in self._clip["keys"] if k["t"] <= L]
                    self._clip["keys"] = kept or self._clip["keys"][:1]
                elif over > 0:
                    self._sooner(l, l["hold"][0][0], end - start, max(0.03, end - start - over - 1e-3))
        return [[round(t, 4), round(d, 4)] for t, d, _, world in sorted(self._freezes) if world]

    @staticmethod
    def _sooner(l, still, T, want) -> None:
        """Make a layer end `want` seconds after its start instead of T: only what comes after the freeze plays faster."""
        still = min(still, want * 0.9)
        q = (want - still) / max(T - still, 1e-6)
        if "durationSeconds" in l:
            tail = l.get("trailSeconds", 0) or (max(l["lifetimeSeconds"]) if isinstance(l.get("lifetimeSeconds"), list) else l.get("lifetimeSeconds", 0)) if l["kind"] in ("stream", "trail") else 0
            old = l["durationSeconds"]
            if tail and old > still + 1e-3:  # what it leaves behind lives as long as ever: the pouring itself has to end sooner
                q = max(0.02, min(q, (want - tail - still) / (old - still)))
            l["durationSeconds"] = round(max(0.02, still + (old - still) * q if old > still else min(old, want - tail)), 4)
            for a, b in l.items():
                if a not in ("path", "hold", "size", "color", "opacity") or l["kind"] != "stream":
                    if a not in ("path", "hold") and _is_track(b):
                        l[a] = _forward([[round(x[0] if x[0] <= still else still + (x[0] - still) * q, 4), *x[1:]] for x in b])
        if "lifetimeSeconds" in l and l["kind"] in ("burst", "debris", "fracture"):
            v = l["lifetimeSeconds"]
            lo, hi = v if isinstance(v, list) else (v, v)
            k = min(1.0, max(0.05, want / T))
            l["lifetimeSeconds"] = [round(lo * k, 4), round(hi * k, 4)]

    # ==== people ======================================================================================================
    def act(self, keys, weight=1.0) -> None:
        """What the caster does: [(time, "pose name" or pose(...), ease)]. The time is when that pose is reached, the ease says how. The blows,
        "slash" (from "wind-up"), "slash-down" (from "raise"), "slash-up" (from "low"), "slash-back" (from "backhand"), "kick" and "kick-up" (from "chamber"), "slam", "thrust" and "push", are different: their time is the moment they land. The pose before is held, still loading, until just
        before it, and then the body snaps through, so that the arm and the effect always meet. Every pose brings its face; a fourth entry in a key is another
        one: calm, focus, angry, grin, shout, hurt, pain, closed, wide, weary. "turn-away" is for the end: his back to what he has done."""
        out, fixed, blows, said = [], [], self.__dict__.setdefault("_blows", []), list(keys)
        for i, k in enumerate(keys):
            t, name = round(self.time(k[0]), 3), k[1] if isinstance(k[1], str) else f"key {i + 1}"
            if name.startswith(("slash", "slam", "thrust", "push", "kick")) and i:
                blows.append(t)
                before, after = out[-1]["t"], round(self.time(keys[i + 1][0]), 3) if i + 1 < len(keys) else self.seconds
                if t - 0.06 > before + 0.08:  # the pose before goes on loading a little: nothing alive stands quite still
                    out.append({"t": round(t - 0.06, 3), "label": f"{out[-1]['label']}, loaded", "pose": _deeper(out[-1]["pose"], out[-2]["pose"] if len(out) > 1 else None)})
                    fixed.append((None, None, "ease-in-out"))
                    k = (k[0], k[1], "expo-out")
                t = round(min(t + 0.12, max(t, after - 0.10)), 3)
            out.append({"t": t, "label": name, "pose": POSES[k[1]] if isinstance(k[1], str) else k[1]})
            fixed.append(k)
        keys = fixed
        for a, b in zip(out, keys[1:]):
            a["ease"] = b[2] if len(b) > 2 else "ease-in-out"
        self._clip = {"id": f"{self.id}-act", "title": f"{self.title}: the caster", "rig": "r15", "durationSeconds": self.seconds, "keys": out}
        self._caster()
        self.add("pose", 0, None, "caster", "act", clip=self._clip["id"], importance=8)
        self._moods = said

    def perform(self, clip: str, at=0.0, rate=1.0, seconds=None, travel=True) -> dict:
        """The caster plays a finished body clip, `clips/<clip>.json`: one made with Flame Motion, or your own. Its named moments become
        marks of this scene, so `s.blast("hit", ...)` lands with the fist; a name that is taken gets the clip's name in front. Returns
        {moment: seconds}. A looping clip goes round for `seconds`. Several clips can follow each other. Use this or `act`, not both."""
        c = load_clip(self.root, clip) if (self.root / "clips" / f"{clip}.json").is_file() else None
        if c is None:
            have = sorted(q.stem for q in (self.root / "clips").glob("*.json")) if (self.root / "clips").is_dir() else []
            raise FlameError(f"There is no clip called '{clip}' in this project.", "unknown-clip", "clip", ("There is: " + ", ".join(have) + ". " if have else "") + "Make one with Flame Motion (flame motion make <id>), or pose the caster with s.act.")
        if self._clip:
            raise FlameError("The caster already follows s.act in this scene.", "two-performances", fix="Use s.perform for all of it, or s.act for all of it.")
        t0 = self.time(at)
        self._caster()
        T = seconds if seconds and c.get("loop") else c["durationSeconds"] / rate
        T = min(T, self.seconds - t0 - 1e-3)
        self.add("pose", t0, T, "caster", "perform", clip=clip, importance=8, **({"rate": rate} if rate != 1 else {}), weight=[[0, 1 if t0 < 0.01 else 0, "smooth"], [min(0.1, T * 0.3), 1], [max(T * 0.7, T - 0.15), 1, "smooth"], [T, 0 if self.seconds - t0 - T > 0.1 else 1]])
        road = [[q[0] / rate, (q[1], 0, -q[2]), "linear"] for q in c.get("travel", []) if q[0] / rate <= T]
        if travel and len(road) > 1:
            next(b for b in self.bindings if b["id"] == "caster")["allowDrive"] = True
            turns = [[q[0] / rate, (0, q[3], 0), "linear"] for q in c["travel"] if q[0] / rate <= T]
            self.add("path", t0, T, "caster", "perform-road", keys=road, importance=8, **({"turn": turns} if any(abs(q[1][1]) > 0.01 for q in turns) else {}))
        out = {}
        for m in c.get("markers", []):
            t = t0 + m["time"] / rate
            if t < self.seconds:
                name = m["id"] if m["id"] not in self.marks else f"{clip}-{m['id']}"
                n = 2
                while name in self.marks:
                    name, n = f"{clip}-{m['id']}-{n}", n + 1
                out[m["id"]] = self.mark(name, round(t, 4))
        return out

    def look_of(self, **colors) -> None:
        """What the caster looks like in the preview: colours for head, torso, arms, hands, legs, feet or all; `glow` 0..2; `wears` a list of
        extra parts for hair, hats, armour and capes, each `dict(joint="Neck", size=(1.3, 0.5, 1.3), offset=(0, 0.7, 0), color="#FFD36B")`
        with, if you like, rotation=(x, y, z), glow=0..3, material="Metal", shape="Bevel" | "Block" | "Ball" | "Wedge" | "Cylinder".
        Joints: Neck (the head), Waist (the chest), Root (the hips), LeftShoulder, LeftElbow, LeftWrist, LeftHip, LeftKnee, LeftAnkle, and the
        same for Right. In the game it is the player's own avatar.
        `outfit` = "swordsman", "weaver", "mage", "king", "monk", "demon", "ninja", "fighter", "samurai", "knight", "street", "gentleman", "robot" or "golem" (stone with fire in its cracks) is a finished costume in your
        `color`, `accent` and `hair`: a classic shirt and trousers painted round the body, a flat Roblox face, hair and accessories. Take one for everybody who is seen, or put your own
        together: `shirt=` coat, kimono, blossom, robe, royal, gi, bare, shozoku, jacket, hoodie, suit, plate, laced, frame, tee; `pants=` bound, skirt, petals, hem, greaves, hakama, torn, jeans, cargo,
        dress, boots, struts; `face=` plain, lady, beard, fangs, scar; or the name of a picture that `flame wear` took in, also as `tshirt=`; `gloves=` a colour. `holds` = "katana",
        "greatsword", "dagger", "spear", "scythe" or "staff" (or `("katana", "#FF6FA8")` for the colour of its guard) puts it in the right hand. `wears` adds accessories: `dict(mesh="cape", color=...)` with cape, robe, hood, collar,
        crown, horn, scarf, plate, sash, beads, bow or hair (`style` = "wild", "long", "tail", "spikes", "swept", "short", "bun", "strips"), and cloth on a part:
        `dict(on="Elbow", low=-0.4, high=0.5, flare=0.3, color=...)`. The face follows what they do; `mood` fixes the one at rest."""
        colors = self._costume(colors)
        self._dressed(colors.get("wears"))
        extra = {k: colors.pop(k) for k in ("glow", "wears", "material", "mood", "eyes", "eyeGlow", "outfit", "classic") if k in colors}
        self.preview["character"] = {**self.preview.get("character", {}), "colors": {**self.preview.get("character", {}).get("colors", {}), **colors}, **extra}

    @staticmethod
    def _costume(look: dict) -> dict:
        from .classic import FACES, PANTS, SHIRTS, theirs
        from .outfits import OUTFITS, outfit
        look, drawn = dict(look), []
        if look.get("holds"):
            from .outfits import weapon
            what = look.pop("holds")
            drawn = weapon(what) if isinstance(what, str) else weapon(*what)
        own = {k: look.pop(k) for k in ("shirt", "pants", "tshirt", "face", "gloves") if look.get(k)}
        for k, v in own.items():
            if k == "gloves":
                continue
            table = {"shirt": SHIRTS, "pants": PANTS, "face": FACES, "tshirt": ()}[k]
            if v not in table and theirs(k, v) is None:
                raise FlameError(f"There is no {k} called '{v}'.", "bad-costume", fix="There is: " + ", ".join(table) + f". Or take in a picture of your own: flame wear picture.png --as {k} --name {v}")
        if own.get("face") in FACES:
            own["kind"] = own.pop("face")
        if not look.get("outfit"):
            look.pop("outfit", None)
            if own:
                c, a = look.pop("color", None) or look.get("all") or "#3A4A6A", look.pop("accent", None) or "#F2C14A"
                look = {"mood": "focus", "all": c, **{k: "#EFC4A0" for k in ("head", "arms", "hands", "legs", "feet")}, **look, "classic": {"c": c, "a": a, "flesh": look.get("head", "#EFC4A0"), **own}}
            elif "color" in look:
                look["all"] = look.pop("color") or look.get("all") or "#C9CEDA"
            return {**look, "wears": [*(look.get("wears") or []), *drawn]} if drawn or look.get("wears") else look
        name, paint = look.pop("outfit"), [look.pop(k, None) for k in ("color", "accent", "hair")]
        colors, wears = outfit(name, *paint)
        if own or "classic" in colors:  # a golem wears nothing
            colors["classic"] = {**colors.get("classic", {"c": colors["all"], "a": colors.get("eyes", "#F2C14A"), "flesh": colors["head"]}), **own}
        wears = [x for x in wears if not drawn or x.get("tag") != "hilt"]
        return {**colors, **look, "outfit": [name, *(a or b for a, b in zip(paint, OUTFITS[name][1:]))], "wears": [*wears, *(look.get("wears") or []), *drawn]}

    @staticmethod
    def _dressed(wears) -> None:
        from .people import problem
        for x in wears or []:
            if wrong := problem(x):
                raise FlameError(f"This cannot be worn: {x!r}. {wrong}.", "bad-costume", fix='Each entry is dict(joint="Neck", size=(1.3, 0.5, 1.3), offset=(0, 0.7, 0), color="#FFD36B"), dict(mesh="cape", color="#7A1024") or dict(on="Elbow", low=-0.4, high=0.5, flare=0.3, color="#7A1024"). Joints: ' + ", ".join(JOINTS))

    def victim(self, name: str, at, seconds=None, start=0.0, pose="limp", color=None, floats=0.6, turn=(0, 180, 0), glow=0, scale=1.0, wears=None, **look) -> str:
        """Someone the move happens to, hanging in the air with their own slow bob and roll. Returns a place that `move` can throw about.
        `floats` is how much they stir: 0 hangs perfectly still. `outfit="demon"` (see `look_of`) or `wears` dresses them. Stands in for your game's own enemy."""
        if any(look.get(k) for k in ("outfit", "shirt", "pants", "tshirt", "face", "holds", "gloves")):
            look = self._costume({"color": color, **look, "wears": wears})
            wears, color = look.pop("wears", None), look.pop("all", color)
        color = color or "#C9CEDA"
        self._dressed(wears)
        face = {k: look.pop(k) for k in ("mood", "eyes", "eyeGlow", "outfit", "classic") if k in look}
        T = seconds if seconds is not None else self.seconds - self.time(start)
        self.point(name, at, kind="target", label=f"Target: {name}")
        i = len(self.actors)
        self.actors.append({"binding": name, "standing": False, "pose": {k: v for k, v in (POSES[pose] if isinstance(pose, str) else pose).items() if k != "Root"}, "colors": {"all": color, **look}, "glow": glow, "scale": scale, "rotation": list(turn), "visible": [self.time(start), self.time(start) + T], **face, **({"wears": [_plain(x) for x in wears]} if wears else {}),
                            "idle": {} if not floats else {"LeftShoulder": [[1, 0, 0.3], 12, 0.42, i], "RightShoulder": [[1, 0, -0.3], 13, 0.36, i * 1.7], "LeftHip": [[1, 0, 0], 9, 0.33, i * 0.6], "RightHip": [[1, 0, 0], 10, 0.29, i + 2], "Neck": [[0.6, 1, 0], 8, 0.25, i * 2.1]}})
        self._floats = {**getattr(self, "_floats", {}), name: (floats, i)}
        return name

    def _stand_in(self, who: str) -> dict:
        a = next((a for a in self.actors if a.get("binding") == who), None)
        if a is None:
            raise FlameError(f"There is nobody called '{who}' in this scene.", "unknown-person", fix="People: " + (", ".join(a["binding"] for a in self.actors if a.get("binding")) or "none yet") + ". Make one with s.victim(name, where). The caster acts with s.act.")
        return a

    def react(self, who: str, keys) -> None:
        """What another person does, as `act` for the caster: keys [(when, pose, ease)]. `react("prey", [(1.0, "run"), (1.6, "hung", "back-out"), (3.1, "crushed", "expo-in")])`.
        A pose is reached on its time. A pose of your own (`pose(...)`) moves the limbs only: its `root` and `down` are left out here, turn and shift the whole person with `s.move`. Somebody who holds one pose through a whole move looks like a doll. In a game your own enemy plays its own animation."""
        a = self._stand_in(who)
        a["acts"] = [[round(self.time(k[0]), 3), {j: v for j, v in (POSES[k[1]] if isinstance(k[1], str) else k[1]).items() if j != "Root"}, *k[2:3]] for k in keys]
        a["moods"] = self._faces(keys, a.get("mood"))

    def _faces(self, keys, rest=None) -> list:
        """The face that goes with every pose: [seconds, mood]. It changes a moment before the body is there."""
        from .people import MOODS
        mood = lambda k: k[3] if len(k) > 3 else (rest if k[1] in ("ready", "stand-tall") and rest else None) or MOODS[k[1]]
        return [[round(max(0.0, self.time(k[0]) - 0.08), 3), mood(k)] for k in keys if len(k) > 3 or isinstance(k[1], str) and k[1] in MOODS]


    def flinch(self, who: str, at, power=1.0, way=None) -> None:
        """A blow jerks somebody: chest and head are thrown back, arms fly, and they swing back. Cuts and hits of an element, `ink_slash`, `slash_storm`, `screen_cut` and
        `hit` near a victim do it by themselves; this is for everything else. `way` = the direction of the blow."""
        a, t = self._stand_in(who), self.time(at)
        if way is None:
            c, me = self._spot(who), self.caster_at or (0, 0, 0)
            way = (c[0] - me[0], 0, c[2] - me[2])
            way = (way[0], 0.35 * math.hypot(*way), way[2])
        jolts = a.setdefault("jolts", [])
        if all(abs(q[0] - t) > 0.07 for q in jolts):
            jolts.append([round(t, 3), round(power, 2), _round(np_unit(way))])
            jolts.sort()

    def _hurts(self, at, where, reach, power=1.0) -> None:
        """Something has struck here: whoever is near will flinch."""
        self.__dict__.setdefault("_struck", []).append((self.time(at), where, reach, power))

    def place(self, who, at) -> tuple:
        """Where somebody or something is at a moment, in studs, their `move` included."""
        return tuple(round(float(v), 3) for v in self._place_at(who, self.time(at)))

    def _place_at(self, name, t):
        """Where a named place is at a moment, its `move` included."""
        from .curves import compile_curve, sample
        t, p = max(0.0, t), list(self._spot(name))
        for l in self.layers:
            if l["kind"] == "path" and l["binding"] == name:
                keys = [{"t": q[0], "v": q[1], "ease": q[2] if len(q) > 2 else "smooth"} for q in l["keys"]]
                p = [a + b for a, b in zip(p, sample(compile_curve(keys, 3), max(0.0, t - self.time(l["startMarker"]) - l.get("offsetSeconds", 0))))]
        return p

    def _flinches(self) -> None:
        for t, where, reach, power in self.__dict__.pop("_struck", []):
            c = self._place_at(where, t) if isinstance(where, str) and where != "caster" else self._spot(where)
            for a in self.actors:
                if a.get("binding") and a.get("pose") is not None and not a.get("still") and not a.get("clip") and math.dist(self._place_at(a["binding"], t), c) < reach:
                    self.flinch(a["binding"], t, power)

    def move(self, what: str, at, keys, turn=None, face=False, hover=None, **k) -> str:
        """Carry a point or a victim along: keys [(seconds from `at`, (x, y, z) offset, ease)]; the ease of a key is how it LEAVES it, on the way to the next one. Offsets count from where it was PUT (its place in `s.point` or `s.victim`), not from the scene's middle; `turn` comes on top of how it was turned. `s.place(who, t)` tells where it is. Victims keep floating while they move."""
        ks = [[q[0], _round(q[1]), *q[2:]] for q in keys]
        last = max([ks[-1][0], *(q[0] for q in turn or () if isinstance(q, (list, tuple)))])
        if len(ks) == 1 or last > ks[-1][0]:  # it stays where it is while it turns on, or for a moment
            ks.append([max(last, ks[-1][0] + 0.1), ks[-1][1]])
        f = getattr(self, "_floats", {}).get(what)
        if hover is None and f and f[0]:
            a, i = f
            hover = {"move": [round(0.45 * a, 3), round(1.1 * a, 3), round(0.35 * a, 3)], "turn": [round(9 * a, 2), round(14 * a, 2), round(11 * a, 2)], "seconds": round(2.6 + 0.37 * (i % 4), 2), "phase": round(i * 1.31, 2)}
        self._moved = {*getattr(self, "_moved", ()), what}
        old = next((l for l in self.layers if l["kind"] == "path" and l["binding"] == what), None)
        if old and not face and not old.get("face") and not k:  # one way for one body: what comes later goes on where the first ends
            return self._goes_on(old, self.time(at), ks, turn, hover)
        return self.add("path", at, ks[-1][0], what, f"{what}-path", keys=ks, face=face, **({"turn": turn} if turn else {}), **({"hover": hover} if hover else {}), importance=8, **k)

    def _goes_on(self, l, t: float, keys, turn, hover) -> str:
        """Write a second movement of somebody into the first: from `t` on the new one counts, and after its end whatever the old one still had later."""
        a = self.time(l["startMarker"]) + l.get("offsetSeconds", 0.0)
        z = min(a, t)
        late = lambda ks, d: [[round(q[0] + d, 4), *q[1:]] for q in ks]
        end = t - z + keys[-1][0]
        was = late(l["keys"], a - z)
        l["keys"] = [q for q in was if q[0] < t - z - 1e-4] + late(keys, t - z) + [q for q in was if q[0] > end + 0.02]
        if turn or l.get("turn"):
            old = late(l["turn"], a - z) if _is_track(l.get("turn")) else [[0, l.get("turn") or [0, 0, 0]]]
            new = late([[q[0], _round(q[1]), *q[2:]] for q in turn], t - z) if turn else []
            l["turn"] = [q for q in old if not new or q[0] < t - z - 1e-4] + new + [q for q in old if new and q[0] > end + 0.02]
        if hover is not None:
            l.pop("hover", None)
            if hover:
                l["hover"] = hover
        l["offsetSeconds"] = round(l.get("offsetSeconds", 0.0) + z - a, 4)
        l["durationSeconds"] = round(l["keys"][-1][0], 4)
        return l["id"]

    def prop(self, asset: str | None = None, at=(0, 0, 0), scale=1.0, turn=(0, 0, 0), color="#5A5E70", material="Slate", **k) -> None:
        """Set dressing for the preview only. It never ships with the effect."""
        self.props.append({**({"asset": asset, "scale": scale} if asset else {"size": list(scale) if isinstance(scale, (list, tuple)) else [scale] * 3}), "position": _round(at), "rotation": _round(turn), **({} if color is None else {"color": color}), "material": material, **k})

    # ==== light and particles =========================================================================================
    def light(self, at, seconds, where, power=4.0, reach=45, color=None, shape=None, shadows=False) -> dict:
        """A real light that falls on the ground, the stones and the people. `shape` is its brightness as [[seconds, power, ease]]. Put one in every big moment. `shadows=True`: what stands round it throws shadows (one lamp at a time; for a flash, a blast, a fire). Gives back a lamp for `smoke(lamps=[...])` and `fog(lamps=[...])`."""
        self.add("light", at, seconds, where, "light", brightness=shape or [[0, 0], [min(0.06, seconds * 0.2), power, "ease-out"], [seconds, 0]], range=min(60, reach), color=color or self.pal.main, importance=4, **({"shadows": True} if shadows else {}))
        return self.lamp(where, color=color or self.pal.main, power=round(max(k[1] for k in shape) if shape else power, 2) * 0.5, reach=reach, cone=180)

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
        colors = self._colours(colors)
        cs = colors or self.pal.flecks
        turn = {"rotation": _round(_aim(direction))} if direction else {}
        n = max(1, count // len(cs))
        for i, c in enumerate(cs):
            self.add("burst", at, None, where, "sparks", asset=self.streak_art, count=n if i else count - n * (len(cs) - 1), lifetimeSeconds=list(life), speed=list(speed), spreadDegrees=list(spread), drag=drag, acceleration=[0, -gravity, 0], size=[[0, size * 0.6], [0.12, size * (1.3 - 0.15 * i)], [1, size * 0.1]], squash=[[0, 2.6], [1, 1.2]],
                     orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.9], [1, 0]], color=[[0, "#FFFFFF"], [0.15, c], [1, c]], brightness=power, lightEmission=1, lightInfluence=0, importance=5, **turn, **k)

    def motes(self, at, seconds, where, rate=40, box=(40, 14, 40), rise=3, life=(0.9, 1.8), size=0.35, colors=None, power=2.6, inward=None) -> None:
        """Small bright chips that hang and drift through a whole volume: the air itself feels charged."""
        colors = self._colours(colors)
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
        colors = self._colours(colors)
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
            self.add("burst", at, None, where, "mist", asset=a, count=max(1, count // 2 + (i == 0 and count % 2)), lifetimeSeconds=[seconds * 0.9, seconds], speed=[0, 1.5], spreadDegrees=[180, 20], acceleration=list(drift), size=[[0, min(200.0, size * 0.8)], [1, min(200.0, size * 1.25)]], rotationDegrees=[-14, 14], rotationSpeed=[-2.5, 2.5], opacity=[[0, 0], [0.12, opacity], [0.8, opacity * 0.8], [1, 0]], color="#FFFFFF", brightness=power,
                     lightEmission=1 if additive else 0, lightInfluence=0, emitter={"shape": "Box", "size": _round(box)}, importance=4)

    # ==== ground ======================================================================================================
    def pool(self, at, seconds, where, size=16, palette=None, power=1.8, opacity=1.0) -> None:
        """A pool of light lying on the floor."""
        self.add("card", at, seconds, _up(where, 0.06), "pool", asset=self.paint("floor-pool", 512, palette), size=spring([size, size], seconds, out=min(0.4, seconds * 0.4)), opacity=fade(seconds, 0.08, min(0.5, seconds * 0.4), opacity), brightness=power)

    def lake(self, at, seconds, where, size=16, palette=None, power=1.0, grow=0.5, rings=5, loop=2.0, fade=0.5) -> None:
        """Real liquid lying there, seen from above: blood, water, slime, molten metal. Its folds turn slowly into each other, drops make rings
        in it, its rim is wet. It runs out from its middle in `grow` seconds and dries up in the last `fade` seconds. For a pool under somebody, a domain's floor,
        or the bottom of a crater (`crater_pit(filled=...)`). A camera at least a quarter of its width high sees it best."""
        T = seconds
        art = self.flipbook("liquid-lake", 1024, 4, loop, palette, loop=True, rings=float(rings))
        grow = min(grow, T * 0.5)
        self.add("card", at, T, _up(where, 0.07), "lake", asset=art, blend="alpha", size=[[0, [size * 0.12] * 2, "expo-out"], [grow, [size] * 2], [T, [size * 1.03] * 2]], opacity=[[0, 1], [T - min(fade, T * 0.3), 1], [T, 0]], brightness=power, importance=7)

    def veins(self, at, seconds, where, size=50, palette=None, power=1.25, accent=True, grow=0.35, rate=10, glow=0.35, thick=0.6) -> None:
        """Lightning that crawls out over the floor, flickers, and answers itself in the accent colour."""
        p = self.palette(palette or self.pal)
        T = seconds
        for i, (ramp, k, sd) in enumerate([(p.ramp, 1.0, 3), *([(p.second, 1.15, 8), (p.second, 0.8, 21)] if accent else [(p.ramp, 0.85, 8)])]):
            a = self.paint("veins", 1024, list(ramp), seed=sd, arms=9 - i, glow=glow, thick=thick)
            self.add("card", self.time(at) + 0.05 * i, T - 0.05 * i, _up(where, 0.08 + 0.03 * i), "veins", asset=a, size=[[0, [size * k * 0.12] * 2, "expo-out"], [min(grow, T * 0.4), [size * k] * 2], [T, [size * k * 1.06] * 2]], rotation=[0, 37 * i, 0], opacity=flicker(T - 0.05 * i, rate, 0.25 if i else 0.6, i + 3, 1.0), brightness=power, importance=6 - i, low=None if i == 0 else False)

    def ring(self, at, where, size=60, seconds=0.7, palette=None, art="photon-ring", power=2.4, flat=True, spin=30, way=None, **values) -> None:
        """One shock ring racing outward: flat on the floor, facing the camera (`flat=False`), or along `way`. In a voxel game it is a ring of blocks."""
        if self.style_name == "voxel" and (flat or way is not None):
            return self.hoop(at, _up(where, size * 0.02) if way is None else where, size, min(seconds, 0.55), self.palette(palette or self.pal).main, way or (0, 1, 0), min(2.0, power * 0.7))
        a = self.paint(art, 1024, palette, **values)
        T = seconds
        self.add("card", at, T, _up(where, 0.1) if flat and way is None else where, "ring", asset=a, faceCamera=None if flat or way is not None else True, **({"rotation": self._facing(way)} if way is not None else {}), size=burst([size, size], T), spin=[[0, 0], [T, spin]], opacity=[[0, 1], [T * 0.35, 0.9], [T, 0]], brightness=power, zOffset=0.5, flash=True, importance=6)

    def debris(self, at, where, count=30, size=(0.4, 2.4), speed=(24, 70), up=0.7, gravity=70, life=(1.2, 2.0), floor=0.0, radius=4, glow=0.0, colors=None, spread=70, material="Slate", kind="mixed", spin=(90, 620), delay=0.0, direction=None, low=None, ending=None) -> None:
        """Real chunks of stone thrown up, spinning, bouncing down and lying there. `glow` lights their broken edges.
        kind: mixed | crag (huge torn-out rocks) | stone | plate (flat broken floor) | splinter (long thin pieces) | scrap (torn sheet metal: cars, doors, machines) | gravel | gem (cut stones that glow).
        They fly outward all the way down and never hang in the air. `ending` = how they go: "sink" into the ground (stone does), "melt" (ice does), "shrink"."""
        colors = self._colours(colors, "rock")
        p = self.pal
        w = self._where(where)
        off = w.get("offset", [0, 0, 0])
        if floor == 0.0 and w["binding"] != "root":  # the ground is the ground of the world, also when it is thrown from a named place on a wall
            floor = -self._place_at(w["binding"], self.time(at))[1]
        A = self.asset
        kinds = {"mixed": lambda: [A("boulder", seed=5), A("boulder", seed=9, planes=10, tall=0.6), A("broken-slab", thickness=0.45)], "crag": lambda: [A("crag", seed=2), A("crag", seed=6, lumps=5, tall=0.7), A("crag", seed=11, lumps=9, tall=1.25)],
                 "stone": lambda: [A("boulder", seed=5), A("boulder", seed=9, planes=10, tall=0.6), A("boulder", seed=14, planes=20, tall=1.3)], "plate": lambda: [A("broken-slab", thickness=0.22, length=1.3, cuts=8), A("broken-slab", thickness=0.34, length=0.9, cuts=6), A("broken-slab", thickness=0.16, length=1.0, cuts=9, seed=4)],
                 "gem": lambda: [A("gem", height=1.5, radius=0.42, seed=3), A("gem", height=1.2, radius=0.5, sides=5, seed=8), A("gem", height=1.9, radius=0.36, sides=7, seed=12)],
                 "scrap": self._sheet_metal, "splinter": lambda: [A("boulder", seed=21, planes=9, tall=3.0), A("boulder", seed=22, planes=8, tall=2.2)], "gravel": lambda: [A("boulder", seed=9, planes=10, tall=0.6), A("boulder", seed=5, planes=8)]}
        arts = kinds[kind]()
        if kind == "gem":
            material, colors, glow = "Glass" if material == "Slate" else material, colors or [p.main, mix(p.main, p.hot, 0.4), mix(p.main, p.dark, 0.5)], glow or 1.0
        self.add("debris", at, None, where, "debris", asset=arts[0], variants=arts[1:], material=material, count=min(80, count), sizeRange=list(size), originRadius=radius, speed=list(speed), spreadDegrees=spread, outward=1 - up * 0.7, direction=list(direction or [0, 1, 0]), gravity=gravity, drag=0.25, staggerSeconds=delay,
                 floor=None if floor is None else round(floor - off[1], 3), spin=list(spin), lifetimeSeconds=list(life), fadeFraction=0.12, ending=ending or ("melt" if kind == "gem" and self._icy(self._tinted(colors, p)) else None), tint=list(colors or p.rock), importance=7, low=low, **({"edgeGlow": [[0, glow * 3], [0.4, glow * 1.6], [life[1], 0]], "edgeColor": p.main, "edgeWidth": 0.10} if glow else {}))

    def debris_storm(self, at, where, size=50, power=1.0, floor=0.0, radius=None, colors=None, glow=1.0, seconds=6.0, lens=None, gravity=None) -> None:
        """An explosion's worth of stone in every size at once: a few huge torn-out crags that turn slowly and come down hard, big rocks,
        broken floor plates, splinters, and clouds of gravel that fly furthest. `size` is the size of the blast. Give `lens` (where the
        camera stands) and some of it flies past the picture. Around 400 pieces at power 1."""
        colors = self._colours(colors, "rock")
        s, R, t = size, radius if radius is not None else size * 0.22, self.time(at)
        g = gravity if gravity is not None else s * 0.85
        life = min(seconds, self.seconds - t - 0.12)  # they stay lying where they came to rest until the move ends
        n = lambda k: max(3, min(80, int(k * power)))
        for kind, k, (a, b), (v0, v1), up, gl, spin, d in (
                ("crag", 14, (0.10, 0.27), (0.65, 1.25), 0.90, 0.30, (20, 120), 0.02), ("stone", 40, (0.045, 0.12), (0.7, 1.7), 0.80, 0.28, (60, 320), 0.05), ("plate", 56, (0.05, 0.16), (0.7, 1.8), 0.75, 0.25, (120, 520), 0.04),
                ("splinter", 48, (0.025, 0.065), (1.0, 2.3), 0.70, 0.2, (160, 700), 0.05), ("stone", 80, (0.018, 0.05), (0.9, 2.4), 0.65, 0.2, (120, 700), 0.07), ("gravel", 80, (0.008, 0.022), (1.1, 3.0), 0.55, 0.0, (200, 900), 0.08), ("gravel", 80, (0.007, 0.020), (0.5, 2.0), 0.95, 0.0, (200, 900), 0.10)):
            self.debris(t + 0.015, where, n(k), (max(0.05, s * a * 1.2), s * b * 1.2), (s * v0, s * v1), up, g, (life * 0.9, life), floor, R, gl * glow, colors, 62, kind=kind, spin=spin, delay=d, low=False if kind in ("gravel", "splinter") else None)
        if lens:
            w = self._where(where)
            o = w.get("offset", [0, 0, 0])
            d = [a - b for a, b in zip(lens, o)]
            far = math.sqrt(sum(x * x for x in d))
            aim = np_unit((d[0], d[1] + far * 0.10, d[2]))
            for kind, k, (a, b), q in (("crag", 10, (0.07, 0.15), 1.25), ("plate", 26, (0.03, 0.09), 1.6), ("stone", 44, (0.012, 0.05), 2.0)):
                self.add("debris", t + 0.03, None, (w["binding"], _round((o[0], max(o[1], floor or 0) + s * 0.10, o[2]))), "lens-debris", asset=self.asset({"crag": "crag", "plate": "broken-slab", "stone": "boulder"}[kind], **({"thickness": 0.3, "cuts": 8} if kind == "plate" else {"seed": 7})), material="Slate", count=n(k), sizeRange=[s * a, s * b], originRadius=s * 0.10, speed=[far * q * 0.7, far * q], spreadDegrees=17, direction=_round(aim), gravity=far * 0.35, drag=0.1, spin=[60, 420], staggerSeconds=0.12, lifetimeSeconds=[1.0, 1.5], fadeFraction=0.05, tint=list(colors or self.pal.rock), importance=8, edgeGlow=[[0, 3 * glow], [0.6, 1.0 * glow], [1.5, 0.3 * glow]], edgeColor=self.pal.main, edgeWidth=0.08)

    def upheaval(self, at, where, size=60, steps=4, height=6, seconds=0.9, start=0.35, colors=None, glow=2.0, spare=8) -> None:
        """A shock wave through the ground itself: ring after ring of floor plates rears up and falls back, running outward. It stops
        `spare` studs before the caster, so nobody is buried behind stone (0 lets it run through)."""
        colors = self._colours(colors, "rock")
        r, t = stream(self.seed, "upheaval", str(self.time(at))), self.time(at)
        far, o = None, self._where(where)
        if spare and self.caster_at is not None and o["binding"] == "root":
            far = math.hypot(o["offset"][0] - self.caster_at[0], o["offset"][2] - self.caster_at[2]) - spare
            far = far if far > size * 0.12 else None  # the caster stands in the middle of it: nothing to spare
        self.__dict__.setdefault("_torn", []).append({"t": t, "at": self._spot(where), "r": size / 2 if far is None else min(size / 2, far)})
        for i in range(steps):
            k = start + (1 - start) * i / max(1, steps - 1)
            h, D = height * (1.0 - 0.13 * i), size * k
            if far is not None and D / 2 > far:
                D = far * 2 * (1 - 0.07 * (steps - 1 - i))
            a = self.asset("slab-ring", count=min(60, int(26 + 7 * i)), height=0.10, wide=0.95, leanDegrees=38, chips=3, seed=3 + i % 3)
            T = seconds * (1 + 0.15 * i)
            y = h / 0.10 / D
            self.add("shape", t + 0.055 * i, T, _up(where, -0.05), "upheaval", asset=a, material="Slate", color=(colors or self.pal.rock)[i % len(colors or self.pal.rock)], rotation=[0, round(r.uniform(0, 360), 1), 0], size=[[0, [D * 0.90, 0.05, D * 0.90], "expo-out"], [T * 0.16, [D * 1.0, D * y, D * 1.0], "ease-out"], [T * 0.30, [D * 1.03, D * y * 1.08, D * 1.03], "ease-in"], [T * 0.72, [D * 1.05, D * y * 0.10, D * 1.05]], [T, [D * 1.05, 0.03, D * 1.05]]], importance=6, low=False if i % 2 else None, edgeGlow=[[0, glow * 2.2], [T * 0.4, glow * 0.4], [T, 0]], edgeColor=self.pal.main, edgeWidth=round(size * 0.0012, 3))

    def crater_pit(self, at, where, size=44, depth=None, layers=4, seconds=None, palette=None, colors=None, glow=1.0, open=0.20, molten=True, crumble=True, filled=None) -> None:
        """A real crater blasted into the ground: the floor is gone, broken plates stand up round the lip, and inside it steps down
        through layer after layer of ground (paving, packed earth, rock, burning rock) to a glowing bottom. `size` is its width.
        `filled` (a palette) lets a moving lake of that liquid rise in it: blood, water, slime.
        Look into it from above, or its layers stay hidden: a camera at least a third of its width high."""
        colors = self._colours(colors, "rock")
        p, t = self.palette(palette or self.pal), self.time(at)
        T = seconds if seconds is not None else self.seconds - t
        D = depth if depth is not None else size * 0.30
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        rock, before = p.rock, len(self.layers)
        layers = min(layers, 3) if filled is not None else layers  # nobody sees the deepest step under a lake
        cs = colors or self._ground() or [mix(rock[0], "#8A90A8", 0.55), mix(mix(rock[0], "#7A5A4E", 0.62), p.main, 0.06), mix(rock[-1], "#4A4458", 0.45), mix(p.dark, "#000000", 0.62), mix(p.dark, "#000000", 0.4), mix(p.dark, "#000000", 0.2)]
        wide = [1.0, 0.78, 0.55, 0.34, 0.22, 0.14][:layers]
        low_y = [0.0, 0.22, 0.48, 0.75, 0.88, 0.95][:layers]
        for i, (k, y) in enumerate(zip(wide, low_y)):
            nxt = low_y[i + 1] if i + 1 < layers else 1.0
            W = size * k
            a = self.asset("pit-layer", ledge=1.30 if i == 0 else 1.55, drop=round((nxt - y) * D / W, 3), slope=0.09, jag=0.07 + 0.025 * i, points=52 - 6 * i, rubble=34 - 5 * i, seed=3 + i)
            d, e = 0.018 * i, open * (1 + 0.25 * i)
            Y = o[1] - y * D + (0.10 if i == 0 else 0)
            q = lambda m, v: [round(W * m, 3), round(W * v, 3), round(W * m, 3)]
            self.add("shape", t + d, T - d, (w["binding"], (o[0], Y, o[2])), "crater-layer", asset=a, material="Slate", color=cs[i % len(cs)], rotation=[0, 47 * i, 0], size=[[0, q(0.12, 0.3), "expo-out"], [e * 0.6, q(1.05, 1.1)], [e, q(1.0, 1.0)], [T - d, q(1.0, 1.0)]], move=[[0, [0, y * D * 0.8, 0], "expo-out"], [e, [0, 0, 0]]], importance=9 - i,
                     edgeGlow=[[0, 5 * glow], [0.35, (0.3 + 0.35 * i * i) * glow], [T * 0.6, (0.02 + 0.22 * i * i) * glow], [T - d, 0.16 * i * i * glow]], edgeColor=p.main if i < layers - 1 else p.hot, edgeWidth=round(size * (0.0030 + 0.0012 * i), 3))
        floor = self.set.get("floor")
        if floor is not None:  # the stage floor is really opened; in a game the runtime is handed the floor part to open
            floor.setdefault("holes", []).append({"at": [round(o[0], 3), round(o[2], 3)], "radius": [[round(t, 3), 0], [round(t + 0.002, 3), size * 0.06], [round(t + open * 0.6, 3), size * 0.535], [self.seconds, size * 0.535]]})
        for i, (k, h, lean, n) in enumerate(((1.13, 0.080, 40, 27), (1.32, 0.052, 58, 40))):  # the lip: plates of floor bent up and outward
            a = self.asset("slab-ring", count=n, height=h, wide=1.35, leanDegrees=lean, chips=5, seed=5 + i)
            W = size * k
            q = lambda m, v: [round(W * m, 3), round(W * v, 3), round(W * m, 3)]
            self.add("shape", t + 0.02 + 0.03 * i, T - 0.02 - 0.03 * i, (w["binding"], (o[0], o[1] - 0.15, o[2])), "crater-lip", asset=a, material="Slate", color=cs[0] if i else mix(cs[0], cs[1], 0.4), size=[[0, q(0.5, 0.05), "expo-out"], [open * 0.7, q(1.03, 1.45)], [open * 1.3, q(0.99, 0.88)], [open * 1.9, q(1.0, 1.0)], [T - 0.05 - 0.03 * i, q(1.0, 0.97)]], importance=8, edgeGlow=[[0, 5 * glow], [0.4, 0.5 * glow], [T * 0.4, 0]], edgeColor=p.main, edgeWidth=round(size * 0.0030, 3))
        if filled is not None and T > 0.6:
            q = self.palette(filled)
            self.lake(t + open * 1.2, T - open * 1.2, (w["binding"], (o[0], o[1] - D * 0.36, o[2])), size * 0.84, q, 1.5, grow=min(1.1, T * 0.4), fade=0.04)
            self.light(t + 0.1, T - 0.1, (w["binding"], (o[0], o[1] + size * 0.10, o[2])), 6, min(60, size * 1.2), q.main, [[0, 10 * glow, "ease-out"], [0.5, 5 * glow], [T - 0.1, 2.5 * glow]])
        if molten:
            deep = (w["binding"], (o[0], o[1] - D * 0.97, o[2]))
            W = size * wide[-1] * 1.12
            self.add("card", t, T, deep, "crater-bottom", asset=self.paint("molten-face", 512, [mix(p.dark, "#000000", 0.5), p.dark, p.main, p.hot, "#FFFFFF"], seed=9, rind=0.2, blotch=0.8), size=[[0, [W * 0.2] * 2, "expo-out"], [open, [W] * 2], [T, [W] * 2]], spin=[[0, 0, "linear"], [T, 10 * T]], brightness=[[0, max(0.6, 8 * glow)], [0.5, max(0.5, 3.4 * glow)], [T * 0.7, max(0.4, 2.6 * glow)], [T, max(0.3, 1.4 * glow)]], importance=8)
            self.add("card", t, T, (w["binding"], (o[0], o[1] - D * 0.55, o[2])), "crater-glow", asset=self.glow_art, faceCamera=True, size=[size * 1.15, size * 0.75], opacity=[[0, 0], [open, 1], [0.9, 0.4], [T, 0.18]], color=p.main, brightness=0.7 * glow, importance=6)
            for sx in (-0.30, 0.30):  # pale light on the upper steps, so each layer of ground shows its own colour
                self.light(t, T, (w["binding"], (o[0] + sx * size, o[1] + size * 0.10, o[2] + 0.12 * size)), 3, min(60, size * 0.95), mix(p.core, "#FFFFFF", 0.4), [[0, 9 * glow, "ease-out"], [0.6, 3.4 * glow], [T * 0.6, 2.2 * glow], [T, 0.7 * glow]])
            self.light(t, T, (w["binding"], (o[0], o[1] - D * 0.55, o[2])), 8, min(60, size * 1.1), p.main, [[0, 14 * glow, "ease-out"], [0.5, 7 * glow], [T * 0.7, 4.5 * glow], [T, 2 * glow]])
            self.embers(t + open, max(0.3, T - open - 0.05), (w["binding"], (o[0], o[1] - D * 0.6, o[2])), 70, (size * 0.5, 2, size * 0.5), max(0.25, size * 0.008), None, size * 0.35)
            self.mist(t + open * 0.5, max(0.4, T - open * 0.5 - 0.05), (w["binding"], (o[0], o[1] + size * 0.05, o[2])), size * 0.42, 7, (size * 0.7, 1, size * 0.7), p, 0.7, 0.35, (0, 1, 0))
        for l in self.layers[before:]:  # in a game whose floor cannot be opened, these are lifted above it
            if l["kind"] in ("shape", "card", "light", "stream", "burst") and l.get("offset", [0, 0, 0])[1] < o[1] - 0.1:
                l["sunken"] = round(D, 3)
        self.layers[before]["opensFloor"], self.layers[before]["sunken"] = round(size * 0.535, 3), round(D, 3)
        self._ground_opens(t, (w["binding"], o), size * 0.5, D, before)
        if crumble and T > 1.2:  # the edge is not finished falling
            for i in range(3):
                a = self.rng.uniform(0, 2 * math.pi)
                at_ = (w["binding"], _round((o[0] + math.cos(a) * size * 0.5, o[1] + 0.8, o[2] + math.sin(a) * size * 0.5)))
                self.debris(t + 0.55 + 0.38 * i, at_, 16, (size * 0.006, size * 0.035), (size * 0.05, size * 0.22), 1.0, size * 1.0, (0.9, 1.3), o[1] - D * 0.8, size * 0.05, 0.5, cs[:3], 24, direction=_round((-math.cos(a), 0.25, -math.sin(a))), spin=(80, 400))

    def chasm(self, at, a, b, width=14, depth=None, layers=3, seconds=None, palette=None, colors=None, glow=1.0, open=0.26, line=None, cool=0.5, crumble=True, seed=1) -> None:
        """The ground splits along a line from `a` to `b`, tearing open from `a`: a long jagged chasm, not a round hole. Its walls step down
        through layers of ground to a line of light that burns on and cools, and slabs of floor stand up along both edges. For a cut
        that reaches the ground, a charge that rips the floor, two halves of an arena. `line` colours the light (one colour, or a
        palette); `cool` is the share of the time after which it has cooled. Seen best with the camera above and along the line."""
        from . import ground
        a, b = ([q[0], 0.0, q[1]] if len(q) == 2 else list(q) for q in (a, b))
        dx, dz = b[0] - a[0], b[2] - a[2]
        L = math.hypot(dx, dz)
        if L < width * 1.5:
            raise FlameError("A chasm is a long tear: its ends must lie at least one and a half widths apart.", "chasm", "a", "Use `crater_pit` for a round hole.")
        t, p = self.time(at), self.palette(palette or self.pal)
        T = seconds if seconds is not None else self.seconds - t
        D = depth if depth is not None else width * 0.85
        lit = self.palette(line) if line else p
        colors = self._colours(colors, "rock")
        rock = p.rock
        cs = colors or self._ground() or [mix(rock[0], "#8A90A8", 0.30), mix(rock[0], "#7A5A4E", 0.40), mix(rock[-1], "#4A4458", 0.30), mix(p.dark, "#000000", 0.62)]
        k = sum(1 for q in self.bindings if q["id"].startswith("chasm-line")) + 1
        yaw = math.degrees(math.atan2(dx, dz))
        here = self.point(f"chasm-line-{k}", a, rotation=[0, round(yaw, 3), 0])
        name = f"{self.id}-chasm-{k}"
        share, low_y = [1.0, 0.66, 0.40, 0.24][:layers], [0.0, 0.34, 0.66, 0.85][:layers]
        before = len(self.layers)
        rip = lambda e, y=1.0: [[0, [0.35, 0.3 * y, 0.06], "expo-out"], [e * 0.8, [1.0, 1.08 * y, 1.0]], [e * 1.2, [1.0, y, 1.0]], [T - 0.06, [1.0, y, 1.0]]]
        for i, (n, y) in enumerate(zip(share, low_y)):
            nxt = low_y[i + 1] if i + 1 < layers else 1.0
            ledge = ground.reach(width) * 1.32 - width * 0.525 if i == 0 else width * (share[i - 1] - n) * 0.5 + width * 0.10
            m = self.sculpt(f"{name}-step-{i + 1}", ground.tear(L, width, (nxt - y) * D, n, ledge, seed))
            d = 0.02 * i
            self.add("shape", t + d, T - d, (here, (0, -y * D + (0.10 if i == 0 else 0), 0)), "chasm-step", asset=m, material="Slate", color=cs[i % len(cs)], size=rip(open * (1 + 0.2 * i))[:-1] + [[T - d, [1, 1, 1]]], importance=9 - i,
                     edgeGlow=[[0, 6 * glow], [0.35, (0.5 + 0.5 * i) * glow], [T * cool, (0.08 + 0.3 * i) * glow], [T - d, 0.05 * i * glow]], edgeColor=lit.main, edgeWidth=round(width * 0.010, 3))
        half = round(ground.reach(width), 3)
        floor = self.set.get("floor")
        if floor is not None:
            floor.setdefault("rifts", []).append({"from": [round(a[0], 3), round(a[2], 3)], "to": [round(b[0], 3), round(b[2], 3)], "half": half, "open": [[round(t, 3), 0], [round(t + 0.002, 3), 0.06, "expo-out"], [round(t + open * 0.8, 3), 1], [self.seconds, 1]]})
        for i, (out, big, e) in enumerate(((0.0, 1.0, 1.0), (0.24, 0.62, 1.25))):
            m = self.sculpt(f"{name}-slabs-{i + 1}", ground.plates(L, width, seed + 3 * i, out=out, big=big))
            d = 0.03 + 0.04 * i
            self.add("shape", t + d, T - d, (here, (0, -0.1, 0)), "chasm-slabs", asset=m, material="Slate", color=cs[0] if i else mix(cs[0], cs[1], 0.4), size=[[0, [0.8, 0.05, 0.06], "expo-out"], [open * 0.8 * e, [1, 1.5, 1]], [open * 1.4 * e, [1, 0.88, 1]], [open * 2 * e, [1, 1, 1]], [T - d, [1, 0.97, 1]]], importance=8, edgeGlow=[[0, 6 * glow], [0.4, 0.6 * glow], [T * cool, 0]], edgeColor=lit.main, edgeWidth=round(width * 0.008, 3))
        # the light at the bottom: a white-hot line that burns, then cools from its ends to its middle
        heat = lambda c: [[0, lit.core], [T * cool * 0.45, lit.hot], [T * cool, lit.main], [T, c]]
        m = self.sculpt(f"{name}-line", ground.glow_line(L, width * 0.34, seed))
        self.add("shape", t, T, (here, (0, -D * 0.93, 0)), "chasm-light", asset=m, material="Neon", color=heat(mix(lit.main, lit.dark, 0.55)), size=rip(open)[:-1] + [[T, [1, 1, 1]]], brightness=[[0, 7 * glow], [0.4, 3.6 * glow], [T * cool, 2.0 * glow], [T, 0.7 * glow]], importance=9)
        n = max(3, min(9, round(L / (width * 1.6))))
        for i in range(n):  # light that fills the tear and stands above it, lit one after another as it rips along
            f = (i + 0.5) / n
            late = open * 0.7 * f ** 2
            w = width * (0.5 + 0.7 * math.sqrt(4 * f * (1 - f)))
            self.add("card", t + late, T - late, (here, (0, w * 0.25, f * L)), "chasm-glow", asset=self.glow_art, faceCamera=True, size=[w * 1.9, w * 1.5], color=lit.main, brightness=0.55 * glow, opacity=[[0, 0], [0.05, 1], [0.8, 0.42], [T * cool, 0.26], [T - late, 0.08]], importance=6 if i % 2 else 5)
            if i % 2 == 0 or n < 5:
                self.light(t + late, T - late, (here, (0, -D * 0.35, f * L)), 6, min(60, width * 2.6), lit.main, [[0, 12 * glow, "ease-out"], [0.5, 3.6 * glow], [T * cool, 1.8 * glow], [T - late, 0.5 * glow]])
        self.add("card", t, min(T, 0.7), (here, (0, 0.12, L / 2)), "chasm-flash", asset=self.asset("tapered-streak", 256), size=[[0, [width * 1.2, L * 0.4], "expo-out"], [open, [width * 2.2, L * 1.08]], [min(T, 0.7), [width * 0.3, L * 1.12]]], color=lit.hot, brightness=3.0 * glow, opacity=[[0, 1], [open, 0.8], [min(T, 0.7), 0]], importance=7)
        steps, mine = max(2, min(5, round(L / 28))), self.pal
        self.pal = lit  # its stones glow in the colour of the tear
        for i in range(steps):  # it throws stones and dust as it rips past, and embers rise for as long as it is hot
            f = (i + 0.5) / steps
            late, at_ = open * 0.8 * f ** 2, (a[0] + dx * f, a[1] + 0.8, a[2] + dz * f)
            self.debris(t + late, at_, 24, (width * 0.02, width * 0.15), (width * 1.6, width * 4.6), 0.9, 80, (1.2, 2.2), a[1], width * 0.35, 0.8, cs[:3], 60, spin=(120, 620))
            self.dust(t + late, at_, width * 0.75, 7, (width * 0.8, width * 2.2), 1.5, p, mix(cs[0], "#20222E", 0.45), 0.5)
        if T > open + 0.4:
            for c in (lit.hot, lit.main):
                self.add("stream", t + open * 0.6, T - open * 0.6 - 0.05, (here, (0, 0.2, L / 2)), "chasm-embers", asset=self.fleck_art, rate=[[0, min(90, 14 + L * 0.5)], [T * cool, min(60, 10 + L * 0.3)], [T - open * 0.6 - 0.05, 4]], lifetimeSeconds=[0.9, 2.2], speed=[width * 0.2, width * 0.8], spreadDegrees=[24, 24], acceleration=[0.6, 5, 0], drag=0.7, size=[[0, width * 0.028], [0.6, width * 0.020], [1, 0]], opacity=[[0, 0], [0.1, 1], [0.7, 0.8], [1, 0]],
                         color=[[0, "#FFFFFF"], [0.2, c], [1, lit.dark]], brightness=3 * glow, lightEmission=1, lightInfluence=0, rotationDegrees=[-180, 180], rotationSpeed=[-90, 90], emitter={"shape": "Box", "size": _round((width * 0.6, 0.5, L * 0.84))}, importance=6)
        self.pal = mine
        for l in self.layers[before:]:
            if l.get("binding") == here and l.get("offset", [0, 0, 0])[1] < -0.1 and l["kind"] in ("shape", "card", "light", "stream"):
                l["sunken"] = round(D, 3)
        top = self.layers[before]
        top["opensFloor"], top["opensLength"], top["sunken"] = half, round(L, 3), round(D, 3)
        self._ground_opens(t, (a[0], a[1], a[2]), width * 0.5, D, before, line=(tuple(a), tuple(b), width * 0.5))
        if crumble and T > 1.4:
            for i in range(4):
                f, s = self.rng.uniform(0.2, 0.8), self.rng.choice((-1, 1))
                w = width * 0.5 * math.sqrt(4 * f * (1 - f))
                self.debris(t + 0.6 + 0.34 * i, (here, _round((s * w, 0.6, f * L))), 12, (width * 0.015, width * 0.09), (width * 0.1, width * 0.5), 1.0, width * 3, (0.9, 1.3), -D * 0.8, width * 0.15, 0.5, cs[:3], 24, spin=(80, 400))

    def dust(self, at, where, size=14, count=14, speed=(16, 40), seconds=1.4, palette=None, color=None, opacity=0.7) -> None:
        """A low rolling skirt of painted dust."""
        p = self.palette(palette or self.pal)
        c = color or mix(p.rock[1], p.main, 0.18)
        a = self.paint("torn-fog", 512, ["#000000", mix(c, "#000000", 0.35), c, mix(c, "#FFFFFF", 0.35)], seed=23, flat_=0.75, cover=0.6)
        self.add("burst", at, None, _up(where, size * 0.16), "dust", asset=a, count=count, lifetimeSeconds=[seconds * 0.7, seconds], speed=list(speed), spreadDegrees=[180, 8], drag=2.6, acceleration=[0, 1.2, 0], size=[[0, size * 0.25], [0.25, size * 0.8], [1, size * 1.25]], rotationDegrees=[-180, 180], rotationSpeed=[-25, 25], opacity=[[0, 0], [0.08, opacity], [0.5, opacity * 0.6], [1, 0]],
                 color="#FFFFFF", lightEmission=0.15, lightInfluence=0.35, brightness=1.0, emitter={"shape": "Cylinder", "size": [size * 0.8, 1, size * 0.8], "surface": True})

    def crater(self, at, where, size=20, seconds=3.0, height=None, count=14, palette=None, hot=True, arc=360) -> None:
        """The floor breaks: tall stone teeth punch up in a ring as wide as `size`, leaning outward, cracks burn between them, chunks fly. `height` of the teeth: 9 studs, in a small crater less than half its width."""
        height = min(9, size * 0.42) if height is None else height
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
            far = 2.1 if size >= 18 else 1.4  # how far its cracks run past it
            self.add("card", t0, T, _up(where, 0.07), "crater-cracks", asset=self.paint("veins", 1024, p, seed=17, arms=11, thick=1.6), size=[[0, [size * 0.3] * 2, "expo-out"], [0.16, [size * far] * 2], [T, [size * far * 1.05] * 2]], opacity=[[0, 1], [T * 0.5, 0.85], [T, 0]], brightness=[[0, 3.2], [0.4, 2.0], [T, 0.4]], importance=7)

    # ==== blows in a fight ============================================================================================
    def _facing(self, normal, up=(0, 1, 0)) -> list:
        """Rotation that lays flat art on any surface: its face along `normal`, its top towards `up`."""
        import numpy as np
        y = np.array(np_unit(normal))
        top = np.array(up, float) - y * float(np.dot(up, y))
        top = np.array(np_unit(top if np.linalg.norm(top) > 1e-3 else np.cross(y, (1, 0, 0))))
        return _euler(np.column_stack([np.cross(y, -top), y, -top]))

    def _puffs(self, color, seed=3) -> str:
        """Painted billows, light on top: dust of a colour."""
        t = lambda k: mix(color, "#FFFFFF", k)
        return self.flipbook("dust-roll", 1024, 4, 1.0, [mix(color, "#000000", 0.30), mix(color, "#000000", 0.12), t(0.06), t(0.20), t(0.36), t(0.52)], seed=seed)

    def puff(self, at, where, size=4, count=8, speed=(4, 14), seconds=0.8, color="#A08B74", opacity=0.75, normal=(0, 1, 0), way=None, spread=None, reach=0.5, rise=1.0, seed=3) -> None:
        """A handful of small painted dust billows that burst off a surface and curl away along it: a landing, a step, a wall that was hit.
        `normal` = straight out of the surface; `way` throws them mostly in one direction instead, `spread` degrees wide."""
        if way:
            turn, wide, box = list(_round(_aim(way))), [spread or 38, spread or 38], {"shape": "Box", "size": _round([size * reach] * 3)}
        else:
            turn, wide, box = self._facing(normal), [180, 8], {"shape": "Cylinder", "size": _round([size * reach, 0.2, size * reach]), "surface": True}
        for share, k, fast, sd in ((0.6, 1.0, 1.0, seed), (0.5, 0.58, 1.15, seed + 5)):  # big ones and small ones: all alike would be a string of beads
            z, n = size * k, max(1, round(count * share))
            self.add("burst", at, None, where, "puff", asset=self._puffs(color, sd), count=n, lifetimeSeconds=seconds * (0.72 + 0.28 * k), speed=[speed[0] * fast, speed[1] * fast], spreadDegrees=wide, drag=4.2, acceleration=[0, rise, 0], rotation=turn, size=[[0, z * 0.40], [0.16, z * 0.95], [1, z * 1.55]], rotationDegrees=[-180, 180], rotationSpeed=[-40, 40],
                     opacity=[[0, opacity], [0.35, opacity * 0.72], [1, 0]], color="#FFFFFF", lightEmission=0, lightInfluence=0.25, brightness=1.0, emitter=box, importance=5)

    def hit(self, at, where, way=(0, 0, -1), power=1.0, palette=None) -> None:
        """A blow that lands on a body: a torn white star right where it lands for one picture, then its points behind the body, so that the face stays free, sparks to all sides, needles
        of light on through the body the way the blow went, and light on the two of them; the hardest ones jump out in a ring as well. `power` 0.4 is a
        slap, 1 a clean punch, 2 as hard as it gets. It is gone within a fifth of a second."""
        p, w, t = self.palette(palette or self.pal), np_unit(way), self.time(at)
        self._hurts(at, where, 4 + 2 * power, 0.8 * power)
        T, z, n = 0.10 + 0.05 * power, 1.0 + 0.75 * power, self._names.get("hit-star", 0)
        inks, seed, turn = ["#000000", p.main, mix(p.main, "#FFFFFF", 0.7), "#FFFFFF"], 1 + n % 4 * 3, 47 * n % 90
        star, burst_ = self.paint("hit-star", 512, inks, seed=seed), self.paint("hit-burst", 512, inks, seed=seed)
        self.add("card", t, 0.045, where, "hit-star", asset=star, faceCamera=True, size=[[0, [z * 0.8] * 2, "expo-out"], [0.045, [z * 1.2] * 2]], opacity=[[0, 1], [0.045, 1]], spin=[[0, turn], [0.045, turn]], brightness=[[0, 1.9], [0.045, 1.7]], blend="alpha", zOffset=3.0, flash=True, importance=8)
        z = 2.6 + 1.0 * power  # and at once it is torn open, behind the body on the far side of the blow: its points stick out round it, and the face is to be seen
        behind = tuple(a + b * (1.5 + 0.4 * power) for a, b in zip(where, w)) if power > 0.75 and not isinstance(where, str) else where
        self.add("card", t + 0.045, T, behind, "hit-burst", asset=burst_, faceCamera=True, size=[[0, [z * 0.8] * 2, "expo-out"], [T * 0.5, [z * 1.15] * 2], [T, [z * 1.3] * 2]], opacity=[[0, 1], [T * 0.5, 0.9], [T, 0]], spin=[[0, turn], [T, turn + 9]], brightness=[[0, 1.7], [T, 1.1]], blend="alpha", zOffset=3.0 if behind is where else -0.6, flash=True, importance=7)
        if power > 0.5:
            n = int(8 + 9 * power)
            self.rays(t, where, n, 1.5 + 1.5 * power, (26 + 14 * power, 52 + 34 * power), (0.10, 0.20 + 0.04 * power), p.hot, 1.7, (34, 34), w)
            self.sparks(t, where, int(8 + 14 * power), (12, 26 + 16 * power), (0.14, 0.30 + 0.05 * power), 0.17, ["#FFFFFF", p.hot, p.main], 44, None, (180, 180), 2.2, 3.4)
            if power >= 1.2:
                R, L = 2.4 + 2.2 * power, 0.16 + 0.05 * power
                self.add("card", t + 0.02, L, where, "hit-ring", asset=self.paint("torn-ring", 512, p), rotation=self._facing(w), size=burst([R, R], L, 0.25), opacity=[[0, 0.8], [L * 0.4, 0.5], [L, 0]], brightness=1.2, importance=4)
            self.light(t, 0.18 + 0.06 * power, where, 2.4 + 2.2 * power, 10 + 7 * power, p.hot)

    def clang(self, at, where, way=(0, 1, 0), power=1.0, palette=None, floor=None) -> None:
        """Blades that meet: a hard little cross of light and a shower of sparks that falls."""
        p, w = self.palette(palette or "#FF9A3C"), np_unit(way)
        z = 2.2 + 2.4 * power
        self.add("card", at, 0.13, where, "clang-star", asset=self.paint("star-cross", 512, p), faceCamera=True, size=[[0, [z * 0.7] * 2, "expo-out"], [0.04, [z * 1.5] * 2], [0.13, [z * 0.4] * 2]], opacity=[[0, 1], [0.09, 1], [0.13, 0]], spin=[[0, 24], [0.13, 34]], brightness=2.6, zOffset=1.0, flash=True, importance=8)
        cs = ["#FFF3D0", mix(p.main, "#FFFFFF", 0.35), p.main]
        self.sparks(at, where, int(16 + 20 * power), (12, 34 + 16 * power), (0.18, 0.5 + 0.12 * power), 0.17, cs, 46, w, (70, 70), 1.6, 3.4)
        self.sparks(at, where, int(8 + 8 * power), (6, 20), (0.3, 0.8), 0.12, cs[1:], 52, (0, 1, 0), (180, 180), 1.2, 3.0)
        self.light(at, 0.13, where, 2.4 * power, 7 + 4 * power, mix(p.main, "#FFE9C8", 0.55))

    def thud(self, at, where, power=1.0, color="#A08B74", way=None, size=None) -> None:
        """Feet or a body that come down: dust rolls out low along the floor on all sides, more of it the way the body was going."""
        z = size or 1.5 + 1.5 * power
        self.puff(at, _up(where, 0.25), z, int(4 + 4 * power), (3 + 2 * power, 8 + 8 * power), 0.36 + 0.18 * power, color, 0.52, reach=0.8, rise=1.5)
        if way and any(way):
            self.puff(at, _up(where, 0.3), z * 0.8, int(2 + 2 * power), (6, 12 + 7 * power), 0.34 + 0.16 * power, color, 0.45, way=(way[0], 0.22, way[2]), spread=24)
        if power > 1.1:
            self.debris(at, _up(where, 0.1), int(5 * power), (0.08, 0.30), (7, 13 + 6 * power), 0.8, 60, (0.5, 1.0), 0.0, z * 0.3, colors=[mix(color, "#000000", 0.35), color], kind="gravel", low=False)

    def scuff(self, at, path, power=1.0, color="#A08B74") -> None:
        """Feet that slide over the floor: dust boils up behind them all the way and hangs for a moment. path = [(seconds from `at`, place)]."""
        t0, T = self.time(at), max(0.06, path[-1][0] - path[0][0])
        n = self.point(self._name("scuff"), (0, 0, 0))
        self.move(n, t0, [(q - path[0][0], (x, y + 0.25, z), "linear") for q, (x, y, z) in _thin(path, 40)])
        far = math.dist(path[0][1], path[-1][1])
        z = (1.1 + 0.9 * power) * min(1.0, 0.5 + far * 0.14)  # half a turn on one foot is not a skid
        way = [path[-1][1][i] - path[0][1][i] for i in range(3)]
        for q, s in ((1.0, 3), (0.6, 8)):
            self.add("stream", t0, T, n, "scuff-dust", asset=self._puffs(color, s), rate=min(90, max(10, far * 3.2 * q / T)), lifetimeSeconds=0.42 + 0.22 * power, speed=[1, 3 + 4 * power], spreadDegrees=[60, 26], rotation=list(_round(_aim((way[0], max(0.2, far * 0.3), way[2])))), drag=3.4, acceleration=[0, 0.8, 0], space="world",
                     size=[[0, z * 0.45], [0.25, z * 1.05 * (1.6 - q)], [1, z * 1.7 * (1.6 - q)]], rotationDegrees=[-180, 180], rotationSpeed=[-60, 60], opacity=[[0, 0.6], [0.5, 0.45], [1, 0]], color="#FFFFFF", lightEmission=0, lightInfluence=0.25, brightness=1.0, emitter={"shape": "Box", "size": [0.6, 0.1, 0.6]}, importance=5)

    def grind(self, at, path, normal=(0, 1, 0), power=1.0, palette=None) -> None:
        """A blade that is dragged along a wall or the floor: sparks spray off it the whole way and a glowing scratch stays behind."""
        p, t0, T = self.palette(palette or "#FF9A3C"), self.time(at), max(0.05, path[-1][0] - path[0][0])
        n = self.point(self._name("grind"), (0, 0, 0))
        out = [q * 0.12 for q in np_unit(normal)]
        self.move(n, t0, [(q - path[0][0], tuple(v + o for v, o in zip(w, out)), "linear") for q, w in _thin(path, 60)])
        way = np_unit([path[-1][1][i] - path[0][1][i] for i in range(3)])
        d = [way[i] * 0.9 + np_unit(normal)[i] * 0.7 for i in range(3)]
        for c, k in (("#FFF3D0", 1.0), (mix(p.main, "#FFFFFF", 0.3), 0.8), (p.main, 0.6)):
            self.add("stream", t0, T, n, "grind-sparks", asset=self.streak_art, rate=round(70 + 90 * power * k), lifetimeSeconds=[0.14, 0.42], speed=[14, 30 + 14 * power], spreadDegrees=[34, 34], rotation=list(_round(_aim(d))), drag=1.8, acceleration=[0, -46, 0], space="world", size=[[0, 0.12], [0.2, 0.20 * k + 0.05], [1, 0.03]], squash=[[0, 2.6], [1, 1.3]],
                     orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.9], [1, 0]], color=[[0, "#FFFFFF"], [0.3, c], [1, c]], brightness=3.2, lightEmission=1, lightInfluence=0, importance=6)
        self.add("light", t0, T + 0.1, n, "grind-light", color=mix(p.main, "#FFE9C8", 0.4), brightness=[[0, 1.6 * power], [T, 1.6 * power], [T + 0.06, 0]], range=7)

    def swing(self, at, path, power=1.0, palette=None, hold=0.11, wide=1.0, face=False) -> None:
        """The arc a blade, a fist or a foot leaves in the air, along the way it really went: path = [(seconds from `at`, inner place, outer place)].
        Thin and nearly white where it is new, gone a moment later. It shows speed, so give it only to what is fast. `face` turns the ribbon to the camera: for fists and feet, which
        have no edge to show."""
        p, t0, T = self.palette(palette or self.pal), self.time(at), max(0.05, path[-1][0] - path[0][0])
        a, b = self.point(self._name("swing"), (0, 0, 0)), self.point(self._name("swing-tip"), (0, 0, 0))
        q = _thin(_soften(path), 60)
        self.move(a, t0, [(k[0] - path[0][0], tuple(o + (i - o) * wide for i, o in zip(k[1], k[2])), "linear") for k in q])
        self.move(b, t0, [(k[0] - path[0][0], k[2], "linear") for k in q])
        self.add("trail", t0, T, a, "swing-trail", to=b, asset=self.paint("speed-arc", 512, p, seed=5), trailSeconds=hold, color=[[0, "#FFFFFF"], [0.5, "#FFFFFF"], [1, p.main]], opacity=[[0, min(1.0, 0.45 + 0.3 * power)], [0.5, min(0.8, 0.3 + 0.2 * power)], [1, 0]], widthScale=[[0, 1], [1, 1]], blend="alpha", brightness=1.0, importance=6, faceCamera=True if face else None)

    def _licks(self, palette, seed=2, wisp=False) -> str:
        """Tongues of painted fire that leap up and go out; `wisp` = single torn ones, for what flies off."""
        p = self.palette(palette)
        return self.flipbook("flame-lick", 1024, 4, 0.4, [mix(p.dark, "#000000", 0.2), mix(p.dark, p.main, 0.7), mix(p.main, p.hot, 0.35), p.hot, "#FFFFFF"], seed=seed, **({"lobes": 0} if wisp else {}))

    def crackle(self, at, path, power=1.0, palette=None, size=2.2, along=(0.15, 0.85)) -> None:
        """Lightning that clings to something and goes where it goes: charged fists, a blade, a foot. Bolts strike out of it again and again, a white heart glows in it and
        it lights up who holds it. path = [(seconds from `at`, inner place, outer place)], one entry for every picture in which it moves; `along` = where on the way from
        the inner to the outer place they sit; `size` = studs a bolt reaches."""
        p, t0, z = self.palette(palette or self.pal), self.time(at), size * (0.55 + 0.45 * power)
        for n in range(0, len(path), 60):
            run = path[n:n + 61]
            t, T = t0 + run[0][0] - path[0][0], max(0.05, run[-1][0] - run[0][0] + (1 / 24 if n + 61 >= len(path) else 0))
            T = min(T, self.seconds - 0.02 - t)
            if T < 0.04:
                continue
            for j, x in enumerate(along):
                b, keys = self.point(self._name("crackle"), (0, 0, 0)), []
                for q, i, o in run:
                    w = tuple(round(u + (v - u) * x, 3) for u, v in zip(i, o))
                    if not keys or w != keys[-1][1]:
                        keys.append((max(0.0, q - run[0][0] - 0.004), w, "constant"))
                self.move(b, t, keys if len(keys) > 1 else [keys[0], (T, keys[0][1], "constant")])
                self.bolts(t, T, b, z * 2.6, 3, palette or self.pal, thick=z * 0.055, rate=14 + 3 * j)
                self.add("stream", t, T, b, "crackle-sparks", asset=self.streak_art, rate=round(26 * power), lifetimeSeconds=[0.10, 0.26], speed=[6, 22], spreadDegrees=[180, 180], drag=2.0, acceleration=[0, -14, 0], space="world", size=[[0, 0.13], [1, 0]], squash=2.0,
                         orientation="VelocityParallel", color=[[0, "#FFFFFF"], [0.4, p.hot], [1, p.main]], brightness=3.0, lightEmission=1, lightInfluence=0, importance=5, low=False)
                self.add("card", t, T, b, "crackle-glow", asset=self.glow_art, faceCamera=True, size=[z * 2.0, z * 2.0], opacity=0.42, color=p.main, brightness=0.9 * power, blend="additive", importance=4)
            self.add("light", t, T, b, "crackle-light", color=mix(p.main, p.hot, 0.35), brightness=[[0, 1.4 * power], *[[round(T * q, 3), (2.4 if j % 2 else 0.9) * power] for j, q in enumerate((0.14, 0.2, 0.37, 0.5, 0.58, 0.77, 0.86))], [T, 1.2 * power]], range=round(6 * z, 2))

    def ablaze(self, at, path, power=1.0, palette="ember", size=1.6) -> None:
        """Fire that clings to something and goes where it goes: a burning blade, a fist, a torch. path = [(seconds from `at`, inner place, outer
        place)], one entry for every picture in which it moves. Tongues leap off it and stay behind when it is swung. `size` = studs of a tongue."""
        p, t0 = self.palette(palette), self.time(at)
        arts, wisp, z = [self._licks(palette, 2), self._licks(palette, 7)], self._licks(palette, 4, True), size * (0.4 + 0.6 * power)
        for n in range(0, len(path), 60):
            run = path[n:n + 61]
            start, T = run[0][0] - path[0][0], max(0.05, run[-1][0] - run[0][0] + (1 / 24 if n + 61 >= len(path) else 0))
            t = t0 + start
            if t + T > self.seconds - 0.02:
                T = self.seconds - 0.02 - t
            if T < 0.04:
                continue
            spots = []
            for x in (0.10, 0.40, 0.70, 1.0):
                b, keys = self.point(self._name("ablaze"), (0, 0, 0)), []
                for q, i, o in run:
                    w = tuple(round(u + (v - u) * x, 3) for u, v in zip(i, o))
                    if not keys or w != keys[-1][1]:
                        keys.append((max(0.0, q - run[0][0] - 0.004), w, "constant"))
                self.move(b, t, keys if len(keys) > 1 else [keys[0], (T, keys[0][1], "constant")])
                spots.append(b)
            for i, (b, k) in enumerate(zip(spots, (0.7, 1.0, 1.0, 0.8))):
                self.add("burst", t, None, b, "ablaze-start", asset=arts[i % 2], count=2, lifetimeSeconds=[0.10, 0.26], speed=[0.5, 2.5], spreadDegrees=[12, 12], space="local", offset=[0, z * 0.22 * k, 0], size=[[0, z * 0.9 * k], [0.4, z * 1.2 * k], [1, z * 0.9 * k]], rotationDegrees=[-20, 20], squash=0.25, opacity=[[0, 1], [0.8, 1], [1, 0]], color="#FFFFFF",
                         brightness=1.25, lightEmission=0.35, lightInfluence=0, zOffset=0.3, importance=4, low=False) if n == 0 else None
                self.add("stream", t, T, b, "ablaze-fire", asset=arts[i % 2], rate=round(19 * power), lifetimeSeconds=[0.17, 0.34], speed=[0.5, 2.5], spreadDegrees=[12, 12], acceleration=[0, 8, 0], space="local", offset=[0, z * 0.22 * k, 0], size=[[0, z * 0.7 * k], [0.4, z * 1.2 * k], [1, z * 0.9 * k]],
                         rotationDegrees=[-20, 20], squash=0.25, opacity=[[0, 1], [0.8, 1], [1, 0]], color="#FFFFFF", brightness=1.25, lightEmission=0.35, lightInfluence=0, zOffset=0.3, importance=8 if i % 3 else 6, low=None if i in (1, 2) else False)
            for b, k in ((spots[1], 0.8), (spots[2], 1.0), (spots[3], 0.8)):  # what the air tears off it
                self.add("stream", t, T, b, "ablaze-wisps", asset=wisp, rate=round(15 * power * k), lifetimeSeconds=[0.16, 0.42], speed=[0.5, 4], spreadDegrees=[40, 40], acceleration=[0, 12, 0], drag=1.0, space="world", size=[[0, z * 0.7 * k], [0.4, z * 1.0 * k], [1, z * 0.5 * k]], squash=0.5,
                         rotationDegrees=[-50, 50], opacity=[[0, 1], [0.7, 1], [1, 0]], color="#FFFFFF", brightness=1.2, lightEmission=0.35, lightInfluence=0, zOffset=0.2, importance=5, low=False)
            self.add("stream", t, T, spots[1], "ablaze-embers", asset=self.fleck_art, rate=round(16 * power), lifetimeSeconds=[0.4, 0.9], speed=[1, 5], spreadDegrees=[60, 60], acceleration=[0, 9, 0], drag=1.2, space="world", size=[[0, 0.16], [0.7, 0.11], [1, 0]], color=[[0, "#FFFFFF"], [0.25, p.hot], [1, p.main]], brightness=3, lightEmission=1, lightInfluence=0, importance=3, low=False)
            self.glow(t, T, spots[1], z * 3.4, p.main, 0.5 * power, 0.42, behind=0.6)
            self.add("light", t, T, spots[1], "ablaze-light", color=mix(p.main, p.hot, 0.45), brightness=[[0, 1.3 * power], *[[round(T * q, 3), (1.7 if j % 2 else 1.1) * power] for j, q in enumerate((0.2, 0.36, 0.55, 0.7, 0.86))], [T, 1.2 * power]], range=13 + 4 * power)

    def fire_arc(self, at, path, power=1.0, palette="ember", hold=0.34, wide=1.8, face=False, after=0.0) -> None:
        """The fire a burning blade leaves along its cut: a hot stroke that throws tongues outward and comes apart from behind, embers flung off
        it. path = [(seconds from `at`, inner place, outer place)] as for `swing`; `wide` makes the fire broader than the blade, `hold` is how long
        it stays, `after` keeps small flames running along it for so many seconds more."""
        p, t0, T = self.palette(palette), self.time(at), max(0.05, path[-1][0] - path[0][0])
        q = _thin(path, 60)
        far = sum(math.dist(a[2], b[2]) for a, b in zip(path, path[1:]))
        seen = far * min(1.0, hold / T)  # what of it is in the air at once
        fat = sum(math.dist(k[1], k[2]) for k in q) / len(q)
        ramp = [mix(p.dark, "#000000", 0.2), mix(p.dark, p.main, 0.7), mix(p.main, p.hot, 0.35), p.hot, "#FFFFFF"]
        shift = lambda k, x: tuple(i + (o - i) * x for i, o in zip(k[1], k[2]))
        # a few numbers of tongues only: every other one would be another picture to upload
        for j, (lo, hi, h, op, br) in enumerate(((0.5 - wide * 0.5, 0.5 + wide * 0.62, 1.0, 1.0, 1.15), (0.5 - wide * 0.30, 0.5 + wide * 0.95, 0.72, 0.85, 1.0))):
            a, b = self.point(self._name("fire-arc"), (0, 0, 0)), self.point(self._name("fire-arc-tip"), (0, 0, 0))
            self.move(a, t0, [(k[0] - path[0][0], shift(k, lo), "linear") for k in q])
            self.move(b, t0, [(k[0] - path[0][0], shift(k, hi), "linear") for k in q])
            art = self.paint("fire-arc", 1024, ramp, seed=(3, 11)[j], tongues=min((5, 8, 12, 17), key=lambda n: abs(math.log(n / max(1.0, seen / (fat * wide) * (1.7, 2.6)[j])))), torn=(0.4, 0.75)[j])
            self.add("trail", t0, T, a, "fire-trail", to=b, asset=art, trailSeconds=round(hold * h, 3), color="#FFFFFF", opacity=[[0, op], [0.75, op], [1, 0]], widthScale=[[0, 0.5], [0.16, 1], [0.7, 0.95], [1, 0.6]], blend="alpha", brightness=br, importance=9 - j * 2, faceCamera=True if face else None)
        tip = self.point(self._name("fire-tip"), (0, 0, 0))
        self.move(tip, t0, [(k[0] - path[0][0], shift(k, 1.0), "linear") for k in q])
        self.add("stream", t0, T, tip, "fire-licks", asset=self._licks(palette, 4, True), rate=round(min(150, max(14, far * 2.2 * power / T))), lifetimeSeconds=[0.16, 0.26 + hold * 0.5], speed=[1, 7], spreadDegrees=[70, 70], acceleration=[0, 12, 0], drag=2, space="world", size=[[0, min(1.3, fat * 0.4)], [0.4, min(1.9, fat * 0.65)], [1, min(0.9, fat * 0.3)]], squash=0.7, rotationDegrees=[-70, 70], opacity=[[0, 1], [0.7, 1], [1, 0]], color="#FFFFFF", brightness=1.2, lightEmission=0.35, lightInfluence=0, zOffset=0.4, importance=6, low=False)
        self.add("stream", t0, T, tip, "fire-embers", asset=self.fleck_art, rate=round(min(200, max(24, far * 3 * power / T))), lifetimeSeconds=[0.35, 0.95], speed=[3, 15], spreadDegrees=[180, 180], acceleration=[0, 5, 0], drag=2.4, space="world", size=[[0, 0.24], [0.7, 0.15], [1, 0]], color=[[0, "#FFFFFF"], [0.25, p.hot], [1, p.main]], brightness=3, lightEmission=1, lightInfluence=0, importance=4)
        self.add("light", t0, T + hold * 0.6, tip, "fire-light", color=mix(p.main, p.hot, 0.4), brightness=[[0, 1.5], [T, 3.2 * power], [T + hold * 0.6, 0]], range=16 + 6 * power)
        if after > 0.1:
            lap, run = 0.42, self.point(self._name("fire-run"), (0, 0, 0))
            keys, k0, line = [], 0.0, _thin(path, 14)
            while k0 < after and len(keys) < 48:
                keys += [(round(k0 + lap * (k[0] - path[0][0]) / T, 4) + 1e-4 * i, shift(k, 0.55), "linear") for i, k in enumerate(line)]
                k0 += lap + 0.02
            self.move(run, t0 + T, keys)
            self.add("stream", t0 + T, min(after, keys[-1][0]), run, "fire-after", asset=self._licks(palette, 4, True), rate=[[0, min(190, far * 3)], [after * 0.55, min(120, far * 2)], [after, 0]], lifetimeSeconds=[0.2, 0.5], speed=[0.5, 3], spreadDegrees=[30, 30], acceleration=[0, 7, 0], space="world", size=[[0, fat * 0.35], [0.4, fat * 0.6], [1, fat * 0.25]], squash=0.6, rotationDegrees=[-60, 60], opacity=[[0, 1], [0.75, 1], [1, 0]], color="#FFFFFF", brightness=1.2, lightEmission=0.35, lightInfluence=0, zOffset=0.5, importance=5)

    def fuse(self, at, a, b, seconds=0.4, power=1.0, palette="ember", size=1.1) -> None:
        """Fire that runs along something from a to b and eats it: a fuse, a thread, a rope, a trail of oil. It leaves small flames behind for a moment."""
        p, t = self.palette(palette), self.time(at)
        head, far = self.point(self._name("fuse"), (0, 0, 0)), math.dist(a, b)
        self.move(head, t, [(0, tuple(a), "linear"), (seconds, tuple(b), "linear")])
        n = min(190, far * 1.7 * power / seconds)
        self.fire_river(t, [(round(seconds * k / 8, 4), tuple(x + (y - x) * k / 8 for x, y in zip(a, b))) for k in range(9)], power, palette, width=size * 1.7, burns=min(0.42, max(0.24, seconds * 0.8)), rise=1.8, embers=0.4, light=0.0)  # one line of fire, not a row of flames
        self.glow(t, seconds, head, size * 4.5, p.main, 0.9)
        self.add("stream", t, seconds, head, "fuse-embers", asset=self.fleck_art, rate=round(max(10, n * 0.7)), lifetimeSeconds=[0.4, 1.0], speed=[1, 6], spreadDegrees=[180, 180], acceleration=[0, -5, 0], drag=1.4, space="world", size=[[0, 0.17], [0.7, 0.12], [1, 0]], color=[[0, "#FFFFFF"], [0.25, p.hot], [1, p.main]], brightness=3, lightEmission=1, lightInfluence=0, importance=3, low=False)
        self.add("light", t, seconds + 0.15, head, "fuse-light", color=mix(p.main, p.hot, 0.4), brightness=[[0, 1.0 * power], [seconds, 1.6 * power], [seconds + 0.15, 0]], range=14)

    def snap(self, at, where, way=(1, 0, 0), power=1.0, color="#C8203A") -> None:
        """A taut thread, rope or string parts: a glint where it is cut, and short fibres that fly off along it to both sides and curl down."""
        c = mix(color, "#FFFFFF", 0.35)
        self.star(at, where, 1.6 + 1.2 * power, 0.12, self.palette(color), power=1.6, light=False)
        for k in (1, -1):
            self.sparks(at, where, int(4 + 4 * power), (8, 24 + 10 * power), (0.18, 0.5), 0.13, ["#FFFFFF", c], 26, tuple(k * q for q in np_unit(way)), (34, 34), 2.0, 1.6)

    def _crest(self, made="stone") -> str:
        """What stands up round a hole: broken plates, or long torn planks where the ground is made of boards."""
        if made in ("wood", "carpet", "cloth"):
            return self.asset("slab-ring", count=26, height=0.16, wide=0.42, leanDegrees=56, chips=1, seed=6)
        return self.asset("slab-ring", count=15, height=0.13, wide=1.15, leanDegrees=46, chips=2, seed=4)

    def dent(self, at, where, normal, size=10, power=1.0, color="#8A7A6A", floor=0.0, seconds=None, made="stone") -> None:
        """Somebody is thrown into a wall and the wall gives: the middle is pushed in, a crest of broken plates stands up round them, cracks run
        out, chips fly and fall down, dust rolls out along the wall and trickles from it. `normal` = straight out of the wall, `floor` = height
        of the ground. The dust goes sideways and down, so that whoever sits in the hole can still be seen.
        `made` = what breaks: stone gives lumps and gravel, wood and carpet give splinters and bits of plank, glass gives thin plates."""
        t = self.time(at)
        T = seconds or self.seconds - t - 0.01
        turn, n, w = self._facing(normal), np_unit(normal), self._where(where)
        o = w.get("offset", [0, 0, 0])
        off = lambda k: (w["binding"], tuple(o[i] + n[i] * k for i in range(3)))
        end = min(0.5, T * 0.2) if seconds else 0.0
        gone = [[max(0.2, T - end), 1], [T, 0]] if end else [[T, 1]]
        self.add("card", t, T, off(0.05), "dent-cracks", asset=self.paint("wall-crater", 1024, seed=1 + self._names.get("dent-cracks", 0)), rotation=turn, size=[[0, [size * 0.45] * 2, "expo-out"], [0.07, [size * 1.04] * 2], [0.14, [size] * 2]], opacity=[[0, 1], *gone], color="#FFFFFF", brightness=1.0, blend="alpha", importance=10)
        ring, k = self._crest(made), size * 0.60
        self.add("shape", t, T, off(-0.05), "dent-crest", asset=ring, material="Slate" if made not in ("wood", "carpet", "cloth") else "SmoothPlastic", color=mix(color, "#FFFFFF", 0.06), rotation=turn, size=[[0, [k * 0.7, 0.05, k * 0.7], "expo-out"], [0.06, [k * 1.08, k * 1.35, k * 1.08]], [0.13, [k, k * 0.92, k]], [0.2, [k, k, k]], *([[T - end, [k, k, k]], [T, [k, 0.05, k]]] if end else [])], importance=9)
        shades = [mix(color, "#000000", 0.35), color, mix(color, "#FFFFFF", 0.2)]
        low, dust = floor - o[1], mix(mix(color, "#BCA88C", 0.75), "#FFFFFF", 0.1) if made != "stone" else color
        bits = {"wood": ("splinter", "splinter"), "carpet": ("splinter", "splinter"), "cloth": ("splinter", "splinter"), "glass": ("plate", "splinter"), "ice": ("plate", "splinter")}.get(made, ("stone", "gravel"))
        self.debris(t, off(0.4), int(16 + 12 * power), (0.14, 0.55 + 0.2 * power), (10, 22 + 14 * power), 0.55, 62, (0.9, 1.7), low, size * 0.22, colors=shades, spread=62, direction=n, kind=bits[0], low=False)
        self.debris(t + 0.02, off(0.3), int(14 + 10 * power), (0.06, 0.2), (8, 18 + 10 * power), 0.55, 62, (0.7, 1.5), low, size * 0.26, colors=shades, spread=75, direction=n, kind=bits[1], low=False)
        z = size * 0.42
        self.puff(t, off(0.4), z, int(13 + 5 * power), (9, 15 + 8 * power), 0.62 + 0.16 * power, dust, 0.62, normal=n, reach=1.0, rise=-1.0)  # a ring that opens round the hole
        self.puff(t + 0.04, off(0.7), z * 0.8, int(7 + 3 * power), (3, 9 + 6 * power), 0.95 + 0.2 * power, dust, 0.42, normal=n, reach=1.6, rise=-6.0, seed=8)  # what sinks down the wall
        self.puff(t + 0.24, (w["binding"], (o[0] + n[0] * 1.2, floor + 0.5, o[2] + n[2] * 1.2)), z, int(6 + 3 * power), (5, 13), 1.0, dust, 0.42, way=(n[0], 0.1, n[2]), spread=80, reach=0.9)
        if T > 0.9:  # it goes on trickling for a while
            self.add("stream", t + 0.3, min(1.1, T - 0.7), off(0.35), "dent-trickle", asset=self.fleck_art, rate=22, lifetimeSeconds=[0.4, 0.75], speed=[0, 1.5], spreadDegrees=[40, 40], acceleration=[0, -34, 0], size=[[0, 0.10], [1, 0.07]], color=shades[1], lightEmission=0, lightInfluence=0.6, brightness=1, opacity=[[0, 1], [0.8, 1], [1, 0]], emitter={"shape": "Box", "size": _round([abs(n[2]) * size * 0.5 + 0.2, 0.3, abs(n[0]) * size * 0.5 + 0.2])}, importance=3, low=False)
        self.light(t, 0.2, off(4.0), 1.7 * power, 17 + 4 * power, "#FFF1DC")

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

    def splash(self, at, where, size=30, height=14, seconds=1.2, power=1.0, palette=None, lean=0.0, sheets=2, drops=70, tint="#E4F7FF", wet=None) -> None:
        """Painted water thrown up in a torn crown: it shoots up, hangs for a breath, falls faster and faster while its tips bend
        outward, and lands in a low ring of foam."""
        t0, turn = self.time(at), self.rng.uniform(0, 360)
        T = min(seconds, self.seconds - t0 - 0.02)
        up, hang, land = min(0.18, T * 0.16), T * 0.30, T * 0.76
        skin = lambda i: self.paint("liquid-crown" if wet else "water-crown", 1024, wet, seed=3 + 4 * (i % 2), jag=0.75)
        own = self.pal if not wet else self.palette(palette or self.pal)
        if wet:
            tint = "#FFFFFF"
        ring = lambda i: self.asset("flare-ring", base=(0.42, 0.55)[i % 2], curve=(1.25, 1.5)[i % 2], uneven=0.8, tiles=(2, 1)[i % 2], around=72)
        for i in range(sheets):
            w, h, d = size * (1 - 0.30 * i), height * (1 + 0.45 * i), 0.05 * i
            L = min(land + 0.04 * i, self.seconds - t0 - d - 0.02)
            self.add("shape", t0 + d, L, _up(where, -0.5), "crown", asset=ring(i), skin=skin(i), blend="alpha", material="Neon", color=tint, rotation=[lean * 14, round(turn + 70 * i, 1), -lean * 18], size=[[0, [w * 0.30, 0.4, w * 0.30], "expo-out"], [up, [w * 0.74, h * 2.05, w * 0.74], "ease-out"], [hang, [w * 0.88, h * 2.25, w * 0.88], "ease-in"], [L, [w * (1.42 + 0.1 * i), h * 0.10, w * (1.42 + 0.1 * i)]]],
                     opacity=[[0, 1], [L * 0.90, 0.95], [L, 0]], brightness=1.0 * power, importance=7 - i, low=None if i == 0 else False)
        t1 = t0 + land * 0.94
        L = min(max(0.45, T * 0.5), self.seconds - t1 - 0.02)
        if size >= 24 and L > 0.25:  # what fell comes back up as a low, wide ring
            self.add("shape", t1, L, _up(where, -0.5), "crown-ring", asset=ring(1), skin=skin(1), blend="alpha", material="Neon", color=tint, rotation=[0, round(turn + 140, 1), 0], size=[[0, [size * 0.95, height * 0.08, size * 0.95], "expo-out"], [L * 0.25, [size * 1.30, height * 0.62, size * 1.30], "ease-in"], [L, [size * 1.75, height * 0.04, size * 1.75]]], opacity=[[0, 0.9], [L * 0.7, 0.8], [L, 0]], brightness=0.95 * power, importance=5, low=False)
            self.add("burst", t1, None, where, "slap", asset=self.streak_art, count=max(6, drops // 3), lifetimeSeconds=[L * 0.6, L * 1.1], speed=[height * 0.7, height * 2.0], spreadDegrees=[66, 66], drag=0.8, acceleration=[0, -height * 3.4, 0], size=[[0, 0.2], [0.3, 0.5], [1, 0.1]], squash=2.0, orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.8], [1, 0]], color=[[0, "#FFFFFF" if not wet else own.hot], [1, own.hot if not wet else own.main]], brightness=1.5 * power, lightEmission=0.8, lightInfluence=0.1, emitter={"shape": "Cylinder", "size": [size * 1.1, 1, size * 1.1]}, importance=3)
        if drops:
            for name, share, big, thin in (("drops", 0.25, 1.0, 1.6), ("fine-drops", 0.75, 0.42, 2.6)):  # a few heavy ones among many fine streaks
                self.add("burst", at, None, where, name, asset=self.streak_art, count=max(1, round(drops * share)), lifetimeSeconds=[T * 0.5, T * 1.05], speed=[height * 1.6, height * 4.4], spreadDegrees=[52, 52], drag=0.6, acceleration=[0, -height * 4.2, 0], size=[[0, 0.4 * big], [0.3, big], [1, 0.25 * big]], squash=thin, orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.85], [1, 0]], color=[[0, "#FFFFFF" if not wet else own.hot], [0.5, own.hot if not wet else own.main], [1, own.main]], brightness=1.7 * power,
                         lightEmission=0.8, lightInfluence=0.1, emitter={"shape": "Cylinder", "size": [size * 0.5, 1, size * 0.5]})
            self.add("burst", t0 + 0.04, None, where, "spray", asset=self.paint("torn-fog", 512, ["#000000", "#3FA8DC", "#B4EEFF", "#FFFFFF"] if not wet else ["#000000", own.dark, own.main, own.hot], seed=31, cover=0.5), count=max(4, int(size / 4)), lifetimeSeconds=[T * 0.9, T * 1.5], speed=[height * 0.4, height * 1.2], spreadDegrees=[70, 70], drag=1.8, acceleration=[0, -height * 0.4, 0], size=[[0, size * 0.10], [0.4, size * 0.36], [1, size * 0.5]], rotationDegrees=[-180, 180], opacity=[[0, 0], [0.1, 0.5], [0.5, 0.28], [1, 0]], color="#FFFFFF", lightEmission=0.8, lightInfluence=0, brightness=1.2 * power, importance=4)

    def water_body(self, at, layer, where, seconds=2.0, start=None, size=(64, 32, 42), depth=8, resolution=64, thickness=0.35, gravity=90, drag=0.12, glow=0.9, palette=None, droplets=60, look=None) -> str:
        """Real 3D water, simulated around the true motion of a creature layer: it climbs the body, tears, falls and slops back.
        `where` is the middle of the pool in studs. Simulating takes minutes the first time and is kept afterwards.
        `look` sets its own deepColor, midColor, lightColor, foamColor."""
        p, x = self.palette(palette or self.pal), self._where(where).get("offset", [0, 0, 0])
        t = self.time(at)
        a = self.asset("body-splash", layer=layer, x=x[0], z=x[2], fromSeconds=round(t if start is None else start, 3), seconds=seconds, width=size[0], height=size[1], breadth=size[2], depth=depth, resolution=resolution, timeoutSeconds=7200, thickness=thickness, gravity=gravity, drag=drag, droplets=droplets)
        return self._liquid(t, seconds, x, a, p, glow, look)

    def water_drop(self, at, where, radius=4, speed=90, slant=0, seconds=1.8, size=(60, 36, 60), resolution=96, glow=0.9, palette=None) -> str:
        """Real 3D water thrown up by something heavy falling in."""
        p, x = self.palette(palette or self.pal), self._where(where).get("offset", [0, 0, 0])
        a = self.asset("body-splash", dropRadius=radius, dropSpeed=speed, slant=slant, seconds=seconds, width=size[0], height=size[1], breadth=size[2], resolution=resolution, timeoutSeconds=7200)
        return self._liquid(self.time(at), seconds, x, a, p, glow)

    def blood(self, at, wounds, ground=(0, 0, 0), seconds=3.0, amount=1.0, wide=18.0, since=0.0, until=None) -> str:
        """Blood that is simulated: it bursts out of a wound that may move, pulls into ropes, falls, and runs together on the ground, slowly and unevenly, for as long as
        the wound pours. wounds = [{"t": [0, 0.5], "p": [(x, y, z), ...], "n": [the way out of it, ...], "half": (how wide, how deep), "way": (the way it is thrown), "spurt": 1, "pour": 1}],
        places from `ground`, y up from the ground, seconds from the first drop. `since` lets it begin later in its own time (after a cut of the camera, say). Ready in seconds, no other
        program needed. `s.blood(0.4, [{"t": [0], "p": [(0, 3, 0)], "n": [(0, 1, 0)], "half": (0.4, 0.4), "way": (1, 0, 0)}])` is one wound at the height of a chest."""
        t = self.time(at)
        rows = [{**w, **{k: [[round(float(x), 3) for x in q] for q in w[k]] for k in ("p", "n")}, "t": [round(float(x), 3) for x in w["t"]], "half": [round(float(x), 3) for x in w["half"]], "way": [round(float(x), 3) for x in w.get("way", (0, 0, 0))]} for w in wounds]
        a = self.asset("blood", wounds=json.dumps(rows, separators=(",", ":")), seconds=round(seconds, 3), wide=wide, amount=round(amount, 3))
        T = (self.seconds if until is None else self.time(until)) - t - 0.001
        last = max(0.0, seconds - 1 / 24 - 0.002)  # then it lies there
        run = max(0.0, last - since)
        keys = [[0, min(since, last), "linear"], *([[run, last, "linear"]] if 0 < run < T else []), [T, last if run < T else since + T]]
        return self.add("liquid", t, T, tuple(float(q) for q in ground), "blood", asset=a, time=keys, glow=0, glowColor="#5A0408", opacity=1, importance=9, deepColor="#2A0105", midColor="#8A080E", lightColor="#FF9A92", foamColor="#6A070C")

    def _liquid(self, t, seconds, x, a, p, glow, look=None):
        T = min(seconds, self.seconds - t) - 0.02
        return self.add("liquid", t, T, (x[0], x[1], x[2]), "water", asset=a, glow=glow, glowColor=p.main, opacity=[[0, 1], [T - 0.35, 1], [T, 0]], importance=9, **(look or {}))

    # ==== creatures ==================================================================================================
    def creature(self, name, seconds, path=None, travel=(), shapes=None, shape_keys=None, scale=2.4, length=185, side="up", jaw=(), head=(), roll=0, at=0, seed=None, glow=None, mouth=None, colors=None, **k) -> str:
        """A long inked dragon that swims along a path. `travel` is how far its neck has come along the path (studs), `jaw` how wide the
        mouth is (degrees) and `head` turns the head on its neck. Give the head keys that overshoot: the lag of fins, body and whiskers
        follows by itself. Things can ride on it: (name, (0, 0, 40)) is 40 studs behind the head. `colors` paints it in another palette
        ("ember", "toxic", "holy", ... or your own); without it the dragon is midnight blue with cyan fins. Its back stays up all along the
        path; `side` = a direction keeps its right flank turned that way instead (for a path that is seen from one side)."""
        K = scale
        if colors:
            c = self.palette(colors)
            k = {**self._hide(c), **k}
            glow, mouth = glow or mix(c.main, c.hot, 0.6), mouth or c.main
        glow, mouth = glow or "#2BF0E0", mouth or "#18D8E8"
        self._hosts[name] = {}
        m = self.asset("leviathan", scale=K, length=length, rings=170, fins=15)
        self.add("spine", at, seconds, None, name, asset=m, skin=k.pop("skin", None) or self.asset("armor-leaf", 1024), finSkin=k.pop("finSkin", None) or self.asset("feather-fin", 512), bellySkin=k.pop("bellySkin", None) or self.paint("bone-plate", 512, seed=9), mouthSkin=k.pop("mouthSkin", None) or self.paint("maw", 512, seed=4), **({"shapes": shapes, "shapeKeys": shape_keys} if shapes else {"path": path}), side=side if side == "up" else list(side), length=length, segments=60, travel=[list(q) for q in travel], jaw=[list(q) for q in jaw] or 0, headTurn=[list(q) for q in head] or [0, 0, 0], roll=roll,
                 **{**dict(sway=[[0, 0, "linear"], [seconds, seconds * 0.4]], swayAmount=3.6, swayWaves=1.5, heaveAmount=1.8, heaveWaves=2.1, finLag=0.5, finGlow=0.35, drag=0.10, inked=True, markGlow=2.4, markColor=glow, mouthGlow=1.2, mouthColor=mouth, importance=10,
                           whiskers=[{"at": [q * 1.9, -0.6 * K, -9.6 * K], "dir": [q * 0.35, -0.10, 1], "bend": [0, -0.12, 0], "length": 14 * K, "lag": 0.32, "curl": 0.14, "waves": 0.8, "speed": 0.5, "phase": q, "width": 0.16 * K} for q in (-1, 1)]), **k})
        self._beasts[name] = {"layer": self.layers[-1], "start": self.time(at), "scale": K}
        return name

    def hydra(self, name, at, seconds, where=(0, 0, -44), heads=3, height=78, scale=None, face=(0, 6, 0), spread=1.0, rise=1.1, stagger=0.16, sink=None, water=None, body=True, wings=False, colors=None, **k) -> list:
        """A beast with several long necks that bursts up out of the water (or the ground) and towers over the caster: the outer heads
        come first, the middle one last and tallest. The necks sway and look at `face` by themselves. Returns the names of the heads
        from left to right; use them like creatures: `s.roar(heads, 2.4)`, `s.light(3, 1, (heads[1], (0, -4, -20)), ...)`.
        `sink` is the second at which it goes back under, `body` the armoured chest the necks grow out of, `wings` two great wings with glowing
        skin between long bones, that spread when it has risen (they double its size on screen; leave room at the sides), `colors` a palette for all of it ("ember", "toxic", "holy", ...)."""
        t0, T = self.time(at), min(seconds, self.seconds - self.time(at) - 1e-3)
        o = [float(q) for q in where]
        K = scale or height / 27 / max(1.0, (heads / 3) ** 0.35)
        wide = max(1.15, (heads - 1) / 2 * 0.85)
        f = [face[0] - o[0], face[2] - o[2]]
        n = math.hypot(*f) or 1.0
        f, r = (f[0] / n, f[1] / n), (f[1] / n, -f[0] / n)  # toward the caster, and its right hand seen from the front
        wet = "water" in self.set if water is None else water
        names, r_ = [], stream(self.seed, "hydra", name)
        belly = k.setdefault("bellySkin", self._hide(self.palette(colors))["bellySkin"] if colors else self.paint("bone-plate", 512, seed=9, sea=0.0 if not wet else 0.8))
        spots = [0.0 if heads == 1 else (i - (heads - 1) / 2) / ((heads - 1) / 2) * wide * (4.8 if body else 6.5) * K for i in range(heads)]
        shoulder = height * 0.24 if body else 0.0  # how far the chest stands out of the water
        order = sorted(range(heads), key=lambda i: (-abs(i - (heads - 1) / 2), i))
        high = [1.0 - 0.24 * abs((i - (heads - 1) / 2) / max(0.5, (heads - 1) / 2)) ** 0.8 - (0.10 if heads > 3 and i % 2 == 0 else 0.0) for i in range(heads)]
        for i in range(heads):
            q = 0.0 if heads == 1 else (i - (heads - 1) / 2) / ((heads - 1) / 2)
            tall = height * high[i] / max(high)
            root = (o[0] + r[0] * spots[i], o[1], o[2] + r[1] * spots[i])
            turn = math.radians(-24 * q + (-6 if heads % 2 and abs(q) < 0.01 else 0))  # every neck bends in its own plane, so the outer heads show their profile
            F = (f[0] * math.cos(turn) + r[0] * math.sin(turn), f[1] * math.cos(turn) + r[1] * math.sin(turn))
            X = (F[1], -F[0])
            down_ = -math.degrees(math.atan2(tall * 0.86 - face[1], n)) * 1.05  # how far a head must bow to look at the caster

            def curve(up, out, long):
                """Points along a neck from its elevation (90 straight up, more leans back) and its lean sideways, at eight places."""
                look = lambda v, u: math.radians(sum(a * b for a, b in zip(_smooth(u, len(v)), v)))
                way = lambda u: (e := look(up, u), w := look(out, u)) and (math.cos(w) * math.cos(e) * F[0] + math.sin(w) * X[0], math.cos(w) * math.sin(e), math.cos(w) * math.cos(e) * F[1] + math.sin(w) * X[1])
                pts, at_, steps = [], [root[0], root[1] + shoulder, root[2]], 60
                for j in range(steps + 1):
                    if j % 4 == 0:
                        pts.append(tuple(at_))
                    v = way((j + 0.5) / steps)
                    at_ = [a + b * long / steps for a, b in zip(at_, v)]
                v, under, at_, gap = way(0.0), [], list(pts[0]), long / 15
                for j in range(9):  # under water it runs on the same way and slowly turns straight down
                    at_ = [a - b * gap for a, b in zip(at_, np_unit((v[0] * 0.86 ** j, v[1], v[2] * 0.86 ** j)))]
                    under.append(tuple(at_))
                    gap *= 1.16
                return [_round(v) for v in under[::-1] + pts]
            sg = 1 if (i + (heads > 1)) % 2 else -1
            lean = [(-33 * q * k * spread * wide ** 0.7) + sg * w for k, w in zip((-1.5, -1.6, -1.3, -0.7, -0.3, 0.1, 0.4, 0.2), (0, 10, 15, 6, -10, -16, -8, 0))]
            poses = {"tall": ([82, 98, 118, 116, 90, 40, down_ * 0.6, down_], lean), "tall-b": ([80, 92, 110, 114, 94, 50, down_ * 0.4, down_ * 0.86], [v + sg * w for v, w in zip(lean, (0, -5, -9, -8, 2, 9, 9, 6))]),
                     "back": ([84, 104, 130, 140, 128, 96, 52, 22], [v * 0.8 for v in lean]), "roar": ([78, 84, 88, 82, 58, 14, down_ * 0.8, down_ * 0.92], [v * k for v, k in zip(lean, (1.0, 1.1, 1.3, 1.8, 2.0, 0.9, 0.5, 0.4))]), "strike": ([76, 74, 66, 46, 8, -34, -58, -50], [v * 0.6 for v in lean])}
            long = tall - shoulder
            for _ in range(4):  # the length that makes the raised neck exactly this tall
                top = max(v[1] for v in curve(*poses["tall"], long)) - root[1]
                long *= max(0.2, (tall - shoulder) / (top - shoulder))
            shapes = {a: curve(*v, long) for a, v in poses.items()}
            S = self.along(shapes["tall"], shapes["tall"][-1])
            s0 = self.along(shapes["tall"], root)
            d = order.index(i) * stagger
            go, end = d + 0.10, T
            travel = [[0, s0 - 26 * K, "constant"], [max(d, 1e-3), s0 - 26 * K, "ease-in"], [go, s0 - 12 * K, "linear"], [go + rise * 0.34, s0 + (S - s0) * 0.62, "linear"], [go + rise * 0.62, s0 + (S - s0) * 1.03, "ease-out"], [go + rise * 0.82, S + 3.0 * K, "ease-in-out"], [go + rise * 1.25, S - 1.6 * K, "ease-in-out"], [go + rise * 1.7, S]]
            idle, x, j = [[0, "tall", "linear"]], go + rise * 1.1 + 0.1 * i, 0
            down = None if sink is None else self.time(sink) - t0 + 0.08 * i
            while x < (down or end) - 0.3 and len(idle) < 14:
                idle.append([round(x, 3), ("tall", "tall-b")[(j + i) % 2], "ease-in-out"])
                x, j = x + r_.uniform(0.75, 1.15), j + 1
            if down is not None:
                travel += [[down, S, "back-in"], [min(end, down + 1.1), s0 - 24 * K]]
            hx = 0.0
            head = [[0, [18, 0, 0]], [go + rise * 0.5, [-6, 0, 0], "ease-out"], [go + rise * 0.85, [-16, hx, 0], "ease-in-out"], [go + rise * 1.3, [6, hx, 0]]]
            x, j = go + rise * 1.3 + 0.6, 0
            while x < end - 0.2 and len(head) < 22:
                head.append([round(x, 3), [round(r_.uniform(-5, 6), 1), round(hx + r_.uniform(-9, 9), 1), round(r_.uniform(-6, 6), 1)], "ease-in-out"])
                x, j = x + r_.uniform(0.45, 0.8), j + 1
            nm = f"{name}-{i + 1}"
            self.creature(nm, T, shapes=shapes, shape_keys=idle, scale=round(K * (1.0 if abs(q) < 0.01 or heads == 1 else 0.88), 3), length=round(70 * K), side=(-X[0], 0, -X[1]), at=t0, seed=self.seed + i, travel=travel, head=head,
                          jaw=[[0, 3], [go + rise * 0.7, 6, "ease-out"], [go + rise * 0.95, 22, "ease-in-out"], [go + rise * 1.3, 8]], colors=colors, **{**dict(swayAmount=1.4 * K, swayWaves=1.1, heaveAmount=0.5 * K, heaveWaves=1.3), **k})
            self._beasts[nm] = {"layer": self.layers[-1], "start": t0, "scale": K, "poses": True, "phase": i}
            names.append(nm)
            b = t0 + go + 0.03
            if wet:
                self.splash(b, (root[0], 0, root[2]), 15 * K, 5.4 * K, 0.85, lean=0.3, drops=60)
                self.ripple(b, (root[0], 0, root[2]), 26 * K, 2.8, 1.2, 3)
                for w, (z, a, n_) in enumerate(((-6, 0.25, 1.6), (10, 0.35, 2.0), (26, 0.45, 2.4))):
                    self.shed(b + a, n_, (nm, (0, -2 * K, z * K / 2.4)), 90, 0.34 * K)
            else:
                self.crater(b, (root[0], 0, root[2]), 6.5 * K, height=9)
                self.debris(b, (root[0], 0, root[2]), 30, speed=(20 * K, 44 * K))
            self.shake(b, 1.0, 0.7)
        if body:
            self._torso(name, t0, T, o, f, r, K, spots, shoulder, stagger * (heads - 1) * 0.6 + 0.10, rise, down, wings, colors, belly)
        if wet:
            self.heave(max(0, t0 - 0.35), (o[0], 0, o[2]), 3.0 * K, 12 * K, 1.1)
            self.splash(t0 + 0.30, (o[0], 0, o[2] + 3 * K * f[1]), 32 * K, 3.4 * K, 1.0, sheets=1, drops=80)
            x = 1.3  # the sea keeps boiling where the necks come out of it, and lights them from below
            while x < T - 0.9 and (down is None or x < down):
                self.splash(t0 + x, (o[0] + r[0] * 5 * K * (-1) ** round(x * 7), 0, o[2] + f[1] * 2 * K), 17 * K, 1.7 * K, 0.85, sheets=1, drops=16)
                x += r_.uniform(0.55, 0.8)
            self.light(t0 + 0.1, T - 0.1, (o[0] + f[0] * 12 * K, 4 * K, o[2] + f[1] * 12 * K), 7, 60, self.pal.main, [[0, 0], [0.4, 10], [1.2, 6], [T - 0.1, 5]])
            self.pool(t0 + 0.1, T - 0.1, (o[0], 0.6, o[2]), 46 * K, None, 0.9)
            if down is not None:
                self.splash(t0 + down + 0.55, (o[0], 0, o[2]), 30 * K, 6 * K, 1.0, drops=120)
                self.ripple(t0 + down + 0.5, (o[0], 0, o[2]), 44 * K, 2.8, 1.4, 4)
        return names

    def _torso(self, name, t0, T, o, f, r, K, spots, shoulder, go, rise, down, wings, colors, belly) -> None:
        """The chest and wings of a hydra. Both are bodies on a path, like the necks, so they bend and lag the same way."""
        from . import beasts
        c = self.palette(colors) if colors else None
        paint = {"skin": self.asset("armor-leaf", 1024), "finSkin": self.asset("feather-fin", 512)}
        if c:
            paint = self._hide(c)
        look = {**paint, "bellySkin": belly, "markColor": mix(c.main, c.hot, 0.6) if c else "#2BF0E0", "inked": True, "drag": 0.12, "finGlow": 0.45, "finLag": 0.5, "importance": 10}
        key = f"{len(spots)}-{round(K * 100)}" + ("" if len(set(spots)) == len(spots) else "-x")
        chest = self.sculpt(f"hydra-chest-{key}", beasts.chest(spots, K))
        x, z = o[0] - f[0] * 0.6 * K, o[2] - f[1] * 0.6 * K
        line = [[x - f[0] * a * K, o[1] + shoulder + y, z - f[1] * a * K] for y, a in ((-90 * K, 9), (-50 * K, 5), (-22 * K, 1.6), (-8 * K, 0.3), (0, 0), (30 * K, 0))]
        S = self.along([_round(q) for q in line], (x, o[1] + shoulder, z))
        up = lambda e=0.0: [[0, S - shoulder - 14 * K, "constant"], [go, S - shoulder - 12 * K, "ease-in"], [go + rise * 0.45, S + 1.4 * K, "ease-out"], [go + rise * 0.75, S - 1.0 * K, "ease-in-out"], [go + rise * 1.2, S + 0.3 * K, "ease-in-out"], *[[round(go + rise * 1.2 + 0.9 * j, 3), S + (0.35 if j % 2 else -0.35) * K, "ease-in-out"] for j in range(1, 14) if go + rise * 1.2 + 0.9 * j < (down or T) - 0.2], *([[down, S, "back-in"], [min(T, down + 1.1), S - shoulder - 16 * K]] if down is not None else [])]
        glow = [[0, 1.6], [go + rise, 2.4], [T, 2.2]]
        self.add("spine", t0, T, None, f"{name}-chest", asset=chest, path=[_round(q) for q in line], side=[-r[0], 0, -r[1]], length=round(60 * K, 2), segments=24, travel=up(), swayAmount=0.4 * K, swayWaves=0.6, sway=[[0, 0, "linear"], [T, T * 0.3]], markGlow=glow, **look)
        if not wings:
            return
        side = max(abs(q) for q in spots) + 2.2 * K
        web = self.paint("wing-web", 1024, ["#000000", mix(c.dark, "#000000", 0.72), mix(c.dark, "#000000", 0.2), mix(c.dark, c.main, 0.75), c.hot] if c else ["#01030A", "#04122E", "#083A78", "#1486D0", "#7CF0FF"], seed=9)
        for sx in (-1, 1):
            art = self.sculpt(f"hydra-wing-{'l' if sx < 0 else 'r'}-{round(K * 100)}", beasts.wing(K * 1.75, 3 if sx < 0 else 8))
            base = (o[0] + r[0] * sx * side, o[1] + shoulder - 1.5 * K, o[2] + r[1] * sx * side)
            at = lambda pts: [_round((base[0] + r[0] * sx * a * K - f[0] * c_ * K, base[1] + b * K, base[2] + r[1] * sx * a * K - f[1] * c_ * K)) for a, b, c_ in pts]
            shapes = {"folded": at([(-3, -36, 3), (-2, -14, 3), (0, 0, 2.5), (3, 12, 5), (3, 25, 8), (1, 36, 11)]), "high": at([(-3, -36, 3), (-2, -14, 3), (0, 0, 2.5), (9, 15, 4), (22, 24, 5), (40, 27, 3)]), "low": at([(-3, -36, 3), (-2, -14, 3), (0, 0, 2.5), (12, 13, 4), (27, 17, 4), (44, 10, -2)])}
            L = self.along(shapes["high"], shapes["high"][-1])
            beat, q, j = [[0, "folded", "linear"], [go + rise * 0.55, "folded", "back-in"], [go + rise * 1.05, "high", "ease-in-out"]], go + rise * 1.05 + 0.9, 0
            while q < (down or T) - 0.3 and len(beat) < 16:
                beat.append([round(q, 3), ("low", "high")[j % 2], "ease-in-out"])
                q, j = q + (0.75, 1.15)[j % 2], j + 1
            lift = [[0, L - shoulder - 36 * K, "constant"], [go, L - shoulder - 36 * K, "ease-in"], [go + rise * 0.6, L + 0.8 * K, "ease-out"], [go + rise, L], *([[down, L, "back-in"], [min(T, down + 1.1), L - shoulder - 54 * K]] if down is not None else [])]
            self.add("spine", t0, T, None, f"{name}-wing", asset=art, shapes=shapes, shapeKeys=beat, side=_round((sx * f[0], 0, sx * f[1])), length=round(26 * 1.75 * K, 2), segments=24, travel=lift, swayAmount=0.5 * K, swayWaves=0.8, sway=[[0, 0, "linear"], [T, T * 0.5]], markGlow=glow, **{**look, "drag": 0.18, "finSkin": web, "finGlow": 0.42, "finLag": 0.07})

    def _hide(self, c) -> dict:
        """A dragon's skin, fins and dark hide in the colours of a palette."""
        return {"skin": self.paint("scale-leaf", 1024, ["#000000", mix(c.dark, "#000000", 0.80), mix(c.dark, "#000000", 0.45), mix(c.dark, c.main, 0.25), mix(c.main, c.hot, 0.55)], seed=6), "finSkin": self.paint("fin-bands", 512, ["#000000", mix(c.dark, "#000000", 0.62), c.dark, c.main, c.hot], seed=7), "bellySkin": self.paint("throat-plate", 512, ["#000000", mix(c.dark, "#000000", 0.78), mix(c.dark, "#000000", 0.30), mix(c.dark, c.main, 0.45), c.hot], seed=9), "hideColor": mix(c.dark, "#000000", 0.72)}

    def roar(self, who, at, seconds=1.1, power=1.0, gap=0.0, colors=None) -> None:
        """A roar you can feel: the head winds up and back, is thrown forward with the jaws wide open and trembling, light burns in the
        throat, rings of sound and torn mist rush out of the mouth and the whole picture shakes. `who` is a creature, or a list of
        them: with `gap` 0 they roar together, with 0.3 one after another."""
        for i, name in enumerate([who] if isinstance(who, str) else who):
            b = self._beasts.get(name)
            if not b:
                raise FlameError(f"'{name}' is not a creature of this scene.", "unknown-creature", fix="Creatures: " + (", ".join(self._beasts) or "none yet; make one with s.creature or s.hydra"))
            l, K, t = b["layer"], b["scale"], self.time(at) + gap * i
            x, D = t - b["start"], seconds * (1 + 0.06 * ((i * 2) % 3 - 1))
            r = stream(self.seed, "roar", name, str(t))
            mid = lambda key, v, x: _value(l.get(key), v, x)
            a0, a1 = max(1e-3, x - 0.50), x + D + 0.45
            if b.get("poses"):
                l["shapeKeys"] = _splice(l["shapeKeys"], a0, a1, [[a0, "tall", "ease-in-out"], [x - 0.13, "back", "back-in"], [x + 0.05, "roar", "ease-out"], [x + D * 0.5, "roar", "ease-in-out"], [x + D, "roar", "ease-in-out"], [a1, "tall", "ease-in-out"]])
            j0, h0, h1 = mid("jaw", 4, a0), mid("headTurn", [0, 0, 0], a0), mid("headTurn", [0, 0, 0], a1)
            wide = 47 * min(1.15, 0.75 + 0.25 * power)
            jaw, head = [[a0, j0, "ease-in-out"], [x - 0.13, 12, "ease-in"], [x + 0.05, wide * 1.12, "ease-out"]], [[a0, h0, "ease-in-out"], [x - 0.13, [22, h0[1] * 0.4, h0[2]], "ease-in"], [x + 0.05, [16, h0[1] * 0.6, 0], "ease-out"]]
            m = max(3, int(D / 0.075))
            for q in range(1, m):
                u = q / m
                jaw.append([x + 0.05 + (D - 0.05) * u, round(wide * (1 - 0.14 * u) + (3.6 if q % 2 else -3.6) * (1 - 0.5 * u), 2), "linear"])
                head.append([x + 0.05 + (D - 0.05) * u, [round(14 - 6 * u + r.uniform(-2.5, 2.5), 1), round(h0[1] * 0.6 + 11 * math.sin(u * 6.3 + i) + (3 if q % 2 else -3), 1), round((4 if q % 2 else -4) * (1 - u), 1)], "linear"])
            l["jaw"] = _splice(l["jaw"], a0, a1, [*jaw, [x + D, wide * 0.7, "ease-in"], [x + D + 0.16, 2, "ease-out"], [a1, 8, "ease-in-out"]])
            l["headTurn"] = _splice(l["headTurn"], a0, a1, [*head, [x + D + 0.1, [4, h0[1], 0], "ease-in-out"], [a1, h1, "ease-in-out"]])
            g = mid("mouthGlow", 1.2, a0)
            l["mouthGlow"] = _splice(l.get("mouthGlow") if _is_track(l.get("mouthGlow")) else [[0, l.get("mouthGlow", 1.2)]], a0, a1, [[a0, g, "ease-in"], [x - 0.05, 1.6 * power, "ease-out"], [x + 0.08, 2.5 * power], [x + D * 0.8, 1.9 * power, "ease-in"], [a1, g]])
            eye = mid("markGlow", 2.4, a0)
            l["markGlow"] = _splice(l.get("markGlow") if _is_track(l.get("markGlow")) else [[0, l.get("markGlow", 2.4)]], a0, a1, [[a0, eye, "ease-in"], [x, eye * 2.4, "ease-out"], [x + D, eye * 1.8, "ease-in-out"], [a1, eye]])
            throat, lips = (name, (0, -2.2 * K, -5 * K)), (name, (0, -2.6 * K, -11 * K))
            p = self.palette(colors or self.pal)
            self.glow(t - 0.08, D + 0.3, throat, 13 * K, p.main, 0.9 * power, 0.6, [[0, [4 * K] * 2, "expo-out"], [0.14, [15 * K, 12 * K]], [D, [12 * K, 10 * K]], [D + 0.3, [3 * K] * 2]], behind=-2)
            self.light(t - 0.05, D + 0.3, lips, 4 * power, 44, p.hot, [[0, 0], [0.1, 5 * power], [D, 3 * power], [D + 0.3, 0]])
            n = max(2, int(D / (0.24 if isinstance(who, str) or gap > 0.3 else 0.45)))
            for q in range(n):  # sound you can see: thin rings that open round the mouth one behind another
                L, s0, w = 0.55, 0.02 + D * 0.86 * (q + 0.3 * (i % 3)) / n, K * (10 + 3 * (q % 3)) * (0.8 + 0.2 * power)
                self.add("card", t + s0, L, lips, "roar-ring", asset=self.paint("photon-ring", 1024, p, seed=3 + q % 3, width=0.006, wisps=0.8), faceCamera=True, size=[[0, [5 * K] * 2, "ease-out"], [L, [w * 2] * 2]], spin=[[0, 50 * q], [L, 50 * q + 25]], opacity=[[0, 0], [0.05, 0.55], [L * 0.5, 0.30], [L, 0]], brightness=[[0, 1.8], [L, 0.6]], zOffset=2, importance=6, low=False if q % 2 else None)
            if i < 4:
                self.add("lens", t, D, lips, "roar-air", low=False, shape="front", radius=[[0, 2 * K, "ease-out"], [D, 26 * K]], width=[[0, 1.5 * K], [D, 6 * K]], strength=[[0, 0], [0.05, 0.07 * power], [D * 0.7, 0.03 * power], [D, 0]])
            aim = {"rotation": [-90, 0, 0]}
            self.add("stream", t, D * 0.9, lips, "roar-spray", asset=self.streak_art, **aim, rate=[[0, min(400, 300 * power)], [D * 0.6, 200 * power], [D * 0.9, 0]], lifetimeSeconds=[0.3, 0.75], speed=[34 * K, 62 * K], spreadDegrees=[26, 26], acceleration=[0, -30, 0], drag=2.4, size=[[0, 0.18 * K], [0.3, 0.42 * K], [1, 0.1 * K]], squash=2.6, orientation="VelocityParallel", opacity=[[0, 0.9], [0.7, 0.7], [1, 0]], color=[[0, "#FFFFFF"], [0.6, p.hot], [1, p.main]], brightness=1.8, lightEmission=0.9, lightInfluence=0, space="world")
            for q, s_ in ((0.0, 1.3), (0.28, 0.9), (0.6, 0.7)):
                if q < D:
                    self.shake(t + q, s_ * power * (1 if i == 0 or gap > 0.15 else 0.35), min(0.6, D - q + 0.2))
            if i == 0 or gap > 0.15:
                self.punch(t, 0.45 * power, 0.22)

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

    # ==== cuts and hits ===============================================================================================
    def energy_blade(self, at, seconds, hand="right", length=6.5, thick=0.34, palette=None, cage=True, angle=57, trail=0.24, asset=None, wake=None) -> str:
        """A blazing blade in the caster's hand inside a cage of lightning. Its swing paints a trail by itself: `wake` "torn" (energy, with the cage),
        "clean" (one thin sickle of light), or the name of an element, "fire", "water", "blood", "lightning" ..., which then streams along every cut of `act`; nothing
        chooses: warm colours burn. Returns the place of its tip."""
        p, T, h = self.palette(palette or self.pal), seconds, self.hand(hand)
        a = math.radians(angle)
        d = np_unit((0, -math.cos(a), -math.sin(a)))
        n = self._name("blade")
        tip = self.point(f"{n}-tip", [q * length for q in d], kind="attachment", parent=h)
        mid = [q * length * 0.5 for q in d]
        op = fade(T, 0.05, 0.25)
        self.add("shape", at, T, (h, mid), n, asset=asset or self.asset("gem", height=length, radius=thick * 0.6, sides=6), material="Neon", rotation=[angle, 0, 0], size=1, opacity=op, color=p.core, brightness=2.6, importance=9)
        self.add("bolt", at, T, h, f"{n}-core", to=tip, segments=5, roughness=0.01, branches=0, variants=2, restrikeRate=20, width=thick, haloWidth=5, haloOpacity=0.7, color=p.core, haloColor=p.main, opacity=op, importance=7)
        if cage:
            for i, (r, w) in enumerate(((0.20, 0.17), (0.34, 0.10))):
                self.add("bolt", at, T, h, f"{n}-cage", to=tip, segments=26, roughness=r, branches=8, branchDepth=1, branchLength=0.13, branchAngleDegrees=70, strands=3, variants=6, restrikeRate=24, width=w, haloWidth=6, haloOpacity=0.6, color=mix(p.accent, "#FFFFFF", 0.4), haloColor=p.accent, opacity=op, importance=6, low=False if i else None)
        if trail:
            r, _, b = (int(p.main[i:i + 2], 16) for i in (1, 3, 5))
            wake = wake or ("torn" if cage else "fire" if r > 1.6 * b else "clean")
            if wake == "torn":
                self.add("trail", at, T, tip, f"{n}-trail", to=h, asset=self.paint("torn-ribbon", 512, p, seed=12, cover=0.75, hot=0.9), trailSeconds=trail, color=[[0, "#FFFFFF"], [1, p.main]], opacity=[[0, 1], [1, 0]], widthScale=[[0, 1], [1, 0.7]], blend="additive", brightness=2.4)
            elif wake == "clean":  # drawn for a trail: its old end thins out by itself, so a fast swing never ends in a straight edge
                self.add("trail", at, T, h, f"{n}-trail", to=tip, asset=self.paint("speed-arc", 512, p, seed=5), trailSeconds=trail, color="#FFFFFF", opacity=[[0, 1], [0.75, 1], [1, 0]], widthScale=[[0, 1], [1, 0.9]], blend="additive", brightness=2.0, importance=9)
                self.__dict__.setdefault("_wakes", []).append(self.layers[-1]["id"])
            else:
                t = self.time(at)
                self.__dict__.setdefault("_burning", []).append({"element": self.element(wake, palette or None), "from": t, "until": t + T, "joint": f"{hand.capitalize()}Wrist", "way": d, "length": length, "tip": tip, "hand": h, "palette": p})
        self.light(at, T, h, 4, 24, p.main, [[0, 2.5], [T * 0.5, 4], [T, 0]])
        return tip

    def sword(self, at, seconds, element="fire", kind="katana", hand="right", power=1.0, palette=None, color=None) -> str:
        """A real sword in the caster's hand that burns, drips, crackles: steel with a guard and a wrapped grip, the element runs up the blade from `at` on and streams along the arc of every cut
        of `act`. kind = "katana", "greatsword", "dagger", "spear", "scythe" or "staff"; element = any name `s.element` knows, or None for bare steel. Returns the place of its tip.
        `power` under 1 makes the
        stream behind the cut narrower and shorter, for a close shot in which it would hide who is hit. This is the sword of an anime swordsman; `energy_blade` is one made of light."""
        from .outfits import REACH, weapon
        a, h, n = math.radians(57), self.hand(hand), self._name("sword")
        d, side = np_unit((0, -math.cos(a), -math.sin(a))), hand.capitalize()
        e = self.element(element, palette) if element else None
        p = e.pal if e else self.palette(palette or self.pal)
        self.__dict__.setdefault("_weapons", []).extend(weapon(kind, color or mix(p.main, "#C8963C", 0.5), side, 33))
        out = lambda q: [round(-0.30 * (k == 1) + v * q, 3) for k, v in enumerate(d)]
        tip = self.point(f"{n}-tip", out(REACH.get(kind, 4.8)), kind="attachment", parent=h)
        if e is None:
            return tip
        t, T, L = self.time(at), min(seconds, self.seconds - 0.02 - self.time(at)), REACH.get(kind, 4.8)
        root, end, z = (h, out(L * 0.10)), self.point(f"{n}-end", out(L * 1.22), kind="attachment", parent=h), L * 0.24 * (0.6 + 0.4 * power)
        see = [[0, 0], [min(0.12, T * 0.3), 1], [T - min(0.2, T * 0.3), 1], [T, 0]]
        grow = [[0, 0.02, "expo-out"], [min(0.35, T * 0.5), 1]]
        if e.name == "fire":
            new, old = self._fire(p, eats=(0.22,), tongues=6), self._fire(p, eats=(0.12,), seed=8, dark=True, fat=0.5)
            self.add("strand", t, T, root, "sword-back", to=end, asset=old[0], width=round(z * 1.9, 2), taper=[0.8, 1.1], point=[0.2, 0.3], tile=round(z * 3.4, 2), flow=round(z * 4.5, 2), sway=round(z * 0.10, 3), swayRate=2.2, pieces=6, opacity=see, reveal=grow, brightness=0.9, zOffset=-0.35, importance=6)
            self.add("strand", t, T, root, "sword-body", to=end, asset=new[0], width=round(z * 1.35, 2), taper=[0.7, 1.15], point=[0.16, 0.42], tile=round(z * 2.6, 2), flow=round(z * 7.5, 2), sway=round(z * 0.07, 3), swayRate=2.8, pieces=6, opacity=see, reveal=grow, brightness=1.3 * power, zOffset=-0.15, importance=8)
        else:
            glow, arts = e.name in ("lightning", "light"), (e.stream_art()[0], e.stream_art(seed=8)[0])
            for i, (art, w, run) in enumerate(zip(arts, (1.9, 1.3), (4.5, 8.0))):
                self.add("strand", t, T, root, f"sword-{e.name}", to=end, asset=art, width=round(z * w, 2), taper=[0.8, 1.0], point=[0.18, 0.4], tile=round(z * (3.6 + i), 2), flow=round(z * run, 2), sway=round(z * 0.09, 3), swayRate=2.4 + i, pieces=6, opacity=see, reveal=grow, brightness=round(e.shine * (0.8 + 0.25 * i) * power, 2),
                         blend="additive" if glow else "alpha", zOffset=-0.35 + 0.2 * i, importance=8 - i)
        e.bits(t, T, tip, 1.3, power, 0.5, grain=1.2)
        e.bits(t, T, (h, out(L * 0.5)), 1.3, power, 0.45, grain=1.0)
        self.light(t, T, tip, 4 * power, 26, p.main, [[0, 0], [min(0.3, T * 0.4), 4 * power], [T, 0]])
        self.__dict__.setdefault("_burning", []).append({"element": e, "from": t, "until": t + T, "joint": f"{side}Wrist", "way": d, "length": L * 1.2, "tip": tip, "hand": h, "palette": p, "power": min(1.0, power)})
        return tip

    def arc_cut(self, at, a, b, bulge=0.25, seconds=0.8, eye=None, palette=None, power=3.2, grow=0.35, binding="root", width=1.0, torn=0.4, low=None) -> None:
        """A white-hot crescent drawn in the world from place `a` to place `b`, growing out of `a`: a sword stroke that crosses a mountain or a moon.
        `bulge` is how far it bows, as a share of its length (minus bows the other way). `eye` is where the camera stands."""
        import numpy as np
        p, T = self.palette(palette or self.pal), seconds
        A, B = np.array(a, float), np.array(b, float)
        E = np.array(eye if eye is not None else (0, 5, 20), float)
        L = float(np.linalg.norm(B - A))
        x = (B - A) / L
        v = np.array(np_unit(E - (A + B) / 2))
        n = np.array(np_unit(np.cross(v, x)))
        if n[1] < 0:
            n = -n
        if bulge < 0:
            n = -n
        y = np.cross(-n, x)
        rot = _euler(np.column_stack([x, y, -n]))
        for i, (ramp, k, br, dly) in enumerate(((p.ramp, 1.0, power, 0.0), (p.second, 1.05, power * 0.55, 0.035))):
            art = self.paint("crescent-cut", 1024, list(ramp), seed=3 + i, torn=torn + 0.25 * i, thick=0.34 + 0.12 * i)
            W, H = L / 0.95 * k, abs(bulge) * L / 0.18 * k * width
            t = T * (1 + 0.15 * i)
            put = lambda f, s: _round((-(1 - f) * L / 2, -0.2 * i, 0.22 * H * s))  # its horns, not its frame, sit on the two places
            self.add("card", self.time(at) + dly, t, (binding, _round((A + B) / 2)), "arc-cut", asset=art, rotation=rot, size=[[0, [W * 0.10, H * 0.10], "expo-out"], [grow * 0.4, [W * 0.66, H * 0.55]], [grow, [W, H]], [t * 0.7, [W * 1.02, H * 1.06], "ease-in"], [t, [W * 1.03, H * 0.50]]],
                     move=[[0, put(0.10, 0.10), "expo-out"], [grow * 0.4, put(0.66, 0.55)], [grow, put(1, 1)], [t * 0.7, put(1.02, 1.06), "ease-in"], [t, put(1.03, 0.50)]], opacity=[[0, 1], [t * 0.80, 1], [t, 0]], color=[[0, "#FFFFFF"], [t * 0.62, "#FFFFFF"], [t * 0.86, p.accent], [t, p.dark]], brightness=[[0, br * 1.7], [grow, br], [t, br * 0.7]], zOffset=2 - i, flash=True, importance=10 - i, low=low)
        for i in range(4):  # lightning runs along the inside of the bow
            f0, f1 = 0.03 + 0.10 * i, min(0.97, 0.66 + 0.10 * i)
            dip = lambda f: abs(bulge) * L * (4 * f * (1 - f)) * (0.52 - 0.13 * i)
            P0, P1 = A + (B - A) * f0 + n * dip(f0) + v * 0.6, A + (B - A) * f1 + n * dip(f1) + v * 0.6
            self.add("bolt", self.time(at) + 0.04 + 0.04 * i, T * 0.95, (binding, _round(P0)), "arc-fork", to=_round(P1 - P0), segments=34, roughness=0.10, bow=0.10, branches=9, branchDepth=1, branchLength=0.13, branchAngleDegrees=55, strands=2, variants=5, restrikeRate=16, width=round(L * (0.0060 - 0.0009 * i), 3), haloWidth=7, haloOpacity=0.55, color=mix(p.accent, "#FFFFFF", 0.45), haloColor=p.accent, reveal=[[0, 0], [0.16, 1]], opacity=[[0, 1], [T * 0.6, 0.9], [T * 0.95, 0]], importance=5, low=False if i > 1 else None)

    def slash(self, at, where, size=40, angle=0, seconds=0.45, palette=None, power=3.0, thick=0.45, forks=3, sweep=26, sparks=True) -> None:
        """A swung cut hanging in the air: a white-hot crescent facing the camera, torn on its trailing side, that sweeps on after the
        blow, with lightning along its back. `angle` turns it on the screen (0 is an arch, 90 stands upright)."""
        p, T = self.palette(palette or self.pal), seconds
        for i, (art, k, br) in enumerate(((p.ramp, 1.0, power), (p.second, 1.10, power * 0.6))):
            a = self.paint("crescent-cut", 1024, list(art), seed=3 + i, torn=0.45 + 0.3 * i, thick=0.42 + 0.12 * i)
            self.add("card", self.time(at) + 0.02 * i, T * (1 + 0.25 * i), where, "slash", asset=a, faceCamera=True, size=[[0, [size * 0.35 * k, size * thick * k], "expo-out"], [T * 0.25, [size * 1.04 * k, size * 1.15 * thick * k * 2]], [T, [size * 1.12 * k, size * thick * k * 2]]], spin=[[0, angle - sweep, "expo-out"], [T * 0.35, angle], [T * (1 + 0.25 * i), angle + sweep * 0.25]], opacity=[[0, 1], [T * 0.55, 1], [T * (1 + 0.25 * i), 0]], brightness=[[0, br * 1.6], [T * 0.4, br], [T, br * 0.5]], zOffset=1 - i, flash=True, importance=9 - i)
        w = self._where(where)
        o, r = w.get("offset", [0, 0, 0]), math.radians(angle)
        for i in range(forks):  # lightning strung between the horns of the arc
            q = 0.30 - 0.10 * i
            A = [(-0.46 + 0.06 * i) * size, (0.10 + q * 0.3) * size]
            B = [(0.46 - 0.05 * i) * size, (0.12 + q * 0.4) * size]
            turn = lambda v: (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))
            a, b = turn(A), turn(B)
            self.add("bolt", self.time(at) + 0.03 * i, T * 1.2, (w["binding"], (o[0] + a[0], o[1] + a[1], o[2] + 1)), "slash-fork", to=_round((b[0] - a[0], b[1] - a[1], 0)), segments=30, roughness=0.10, bow=0.16, branches=8, branchDepth=1, branchLength=0.12, branchAngleDegrees=55, strands=1, variants=5, restrikeRate=16, width=size * 0.006, haloWidth=6, haloOpacity=0.5, color=mix(p.accent, "#FFFFFF", 0.35), haloColor=p.accent, reveal=[[0, 0], [T * 0.2, 1]], opacity=[[0, 1], [T * 0.7, 0.85], [T * 1.2, 0]], low=False if i else None)
        if sparks:
            self.sparks(at, where, int(size * 1.4), (size * 0.6, size * 2.2), (0.25, 0.7), size * 0.02, None, 14)
            self.light(at, T * 1.4, where, 9, min(60, size * 1.6), p.main)

    def cleave(self, where, radius=38, angle=52, eye=(0, 5, 17), cut=1.0, open=1.9, shatter=4.4, gap=0.22, palette=None, solid="sphere", skin=None, face=None, start=0.0, cells=31, tilt=7, glow=1.5, fall=1.2, through=None) -> tuple:
        """Something enormous is cut in two and shows its white-hot inside. `angle` is the slope of the cut on the screen seen from `eye`.
        At `cut` one thin line crosses it, at `open` it comes apart along that line, at `shatter` both halves break and fly at you.
        `through` is a place in front of it (a struck person) that the same line has to pass. Returns the unit vectors (along the cut, across the cut, toward the viewer)."""
        import numpy as np
        p = self.palette(palette or self.pal)
        w = self._where(where)
        C, E = np.array(w.get("offset", [0, 0, 0]), float), np.array(eye, float)
        view = np.array(np_unit(C - E))
        right = np.array(np_unit(np.cross(view, [0, 1, 0])))
        up = np.cross(right, view)
        line = np.array(np_unit(right * math.cos(math.radians(angle)) + up * math.sin(math.radians(angle))))
        n = np.array(np_unit(np.cross(view, line)))
        if n[0] > 0:
            n = -n
        t0, tc, to, tb = self.time(start), self.time(cut), self.time(open), self.time(shatter)
        N = {k: round(float(v), 4) for k, v in zip(("normalX", "normalY", "normalZ"), n)}
        solid_a = self.asset("split-solid", solid=solid, radius=radius, upperCells=cells, lowerCells=cells, **N)
        skin = skin or self.paint("magma-planet", 1024, [mix(p.dark, "#000000", 0.93), mix(p.dark, "#000000", 0.55), p.main, p.hot, p.core])
        face = face or self.paint("molten-face", 1024, [mix(p.dark, "#000000", 0.72), mix(p.dark, "#000000", 0.10), mix(p.main, p.accent, 0.22), mix(p.accent, "#FFFFFF", 0.12), "#FFFFFF"], rind=0.75)
        plates = self.paint("molten-face", 512, [p.dark, p.main, mix(p.hot, p.accent, 0.35), mix(p.accent, "#FFFFFF", 0.62), "#FFFFFF"], seed=21, rind=0.0, blotch=0.35)
        G = radius * gap
        life = min(2.2, self.seconds - tb - 0.05)
        O = to - t0
        self.add("fracture", t0, None, where, "whole", asset=solid_a, material="Neon", skin=skin, seamSkin=face, color="#FFFFFF", seamColor="#FFFFFF", holdSeconds=round(tb - t0, 4), crackSeconds=0, secondaryDelaySeconds=0.05, staggerSeconds=0.35, hingeAxis=_round(line, 4),
                 open=[[0, 0], [O - 0.02, 0, "expo-out"], [O + 0.16, G * 0.34, "ease-out"], [O + 0.75, G * 1.06], [O + 1.05, G, "linear"], [tb - t0 - 0.12, G * 1.25, "ease-in"], [tb - t0 + 0.3, G * 1.7]], hinge=[[0, 0], [O, 0, "expo-out"], [O + 0.7, -tilt * 1.1], [O + 1.1, -tilt]],
                 seamGlow=[[0, glow], [O, glow * 2.6, "ease-out"], [O + 0.45, glow * 0.8], [tb - t0 - 0.30, glow * 0.7, "ease-in"], [tb - t0, glow * 3.0], [tb - t0 + 0.5, glow * 0.9], [tb - t0 + life, glow * 0.5]], separate=radius * 0.24, speed=[radius * 1.4, radius * 3.2], outward=1, crackDirection=_round(-view * (radius * 1.16)), gravity=fall, drag=0.10, spin=[30, 130], lifetimeSeconds=[life * 0.85, life], fadeFraction=0.1, importance=10)
        self.add("card", t0, to - t0 + 0.25, where, "limb", asset=self.asset("rim-ring", 1024, width=0.010, roughness=0.12), color=mix(p.main, p.hot, 0.4), faceCamera=True, size=round(2 / 0.82 * radius / math.sqrt(max(0.05, 1 - (radius / float(np.linalg.norm(C - E))) ** 2)) * 1.004, 3), opacity=[[0, 1], [to - t0, 1], [to - t0 + 0.25, 0]], brightness=2.6, zOffset=0, importance=8)
        self.add("card", t0, self.seconds - t0 - 0.1, where, "halo", asset=self.glow_art, faceCamera=True, size=[[0, [radius * 5.2] * 2], [self.seconds - t0 - 0.1, [radius * 5.8] * 2]], opacity=[[0, 0.55], [to - t0, 0.5], [to - t0 + 0.12, 1], [to - t0 + 0.8, 0.7], [tb - t0 - 0.2, 0.7], [tb - t0 + 0.05, 1], [self.seconds - t0 - 0.1, 0]], color=mix(p.main, p.dark, 0.35), brightness=1.5, zOffset=-20)
        A = np.array(through, float) if through is not None else C - line * radius * 1.35 - view * radius * 0.4
        F = C + line * radius * 1.45 - view * radius * 0.30
        a = A - view * 1.2
        d = F - a
        self.add("bolt", tc, to - tc + 0.5, (w["binding"], _round(a)), "cut-line", to=_round(d), segments=3, roughness=0, branches=0, variants=1, restrikeRate=0, width=[[0, radius * 0.016], [0.2, radius * 0.0045], [to - tc - 0.14, radius * 0.005, "ease-in"], [to - tc + 0.03, radius * 0.050], [to - tc + 0.5, radius * 0.004]], haloWidth=6, haloOpacity=0.45, color=p.core, haloColor=p.accent, opacity=[[0, 0], [0.05, 1], [to - tc + 0.1, 1], [to - tc + 0.5, 0]], importance=8)
        self.add("card", to - 0.02, 0.6, where, "cut-flare", asset=self.glow_art, faceCamera=True, size=[[0, [radius * 2.6, radius * 0.2]], [0.10, [radius * 3.4, radius * 1.1], "ease-out"], [0.6, [radius * 3.6, radius * 2.0]]], spin=angle, opacity=[[0, 0], [0.06, 1], [0.6, 0]], color=mix(p.accent, p.main, 0.4), brightness=2.0, zOffset=radius * 0.5, flash=True)
        self.shake(tc, 0.4, 0.3); self.shake(to, 1.1, 0.7); self.shake(tb, 1.5, 0.9)
        self.light(to, max(0.5, self.seconds - to - 0.3), (w["binding"], _round(A + (0, 6, -4))), 7, 60, p.main, [[0, 0], [0.08, 9], [0.6, 5], [tb - to, 5], [tb - to + 0.1, 9], [max(0.5, self.seconds - to - 0.3), 0]])
        hold = tb - to - 0.25
        if hold > 0.5:  # while it hangs open it is still alive: arcs jump the gap, hot grains fall out of it
            for i in range(5):
                f = (-0.62, -0.25, 0.08, 0.36, 0.66)[i]
                lift = radius * math.sqrt(1 - f * f) * 0.80
                q = C + line * radius * f - view * lift
                self.add("bolt", to + 0.12 + 0.09 * i, hold - 0.09 * i, (w["binding"], _round(q + n * G * 0.62)), "gap-arc", to=_round(-n * G * 1.24 + line * radius * 0.10 * (-1) ** i), segments=22, roughness=0.20, bow=0.12 * (-1) ** i, branches=5, branchDepth=1, branchLength=0.25, branchAngleDegrees=60, strands=1, variants=8, restrikeRate=11, width=round(radius * 0.013, 3), haloWidth=7, haloOpacity=0.5, color=mix(p.accent, "#FFFFFF", 0.5), haloColor=p.accent, opacity=flicker(hold - 0.09 * i, 9, 0.0, 3 + i), importance=5, low=False if i > 1 else None)
            self.add("stream", to + 0.05, hold, (w["binding"], _round(C - view * radius * 0.55)), "gap-grains", asset=self.streak_art, rate=90, emitter={"shape": "Box", "size": _round([radius * 0.9, radius * 1.1, 1])}, lifetimeSeconds=[0.7, 1.6], speed=[radius * 0.05, radius * 0.4], spreadDegrees=[70, 70], acceleration=[0, round(-radius * 0.25, 3), 0], size=[[0, radius * 0.018], [1, 0.02]], squash=0.8, orientation="VelocityParallel", opacity=[[0, 1], [0.6, 0.9], [1, 0]], color=[[0, "#FFFFFF"], [0.3, p.hot], [1, p.main]], brightness=3, lightEmission=1, lightInfluence=0, importance=5)
        slabs = [self.asset("broken-slab", thickness=0.28, length=1.4, cuts=8), self.asset("broken-slab", thickness=0.5, length=0.9, cuts=6), self.asset("broken-slab", thickness=0.16, length=1.0, cuts=9, seed=4)]
        for i, sg in enumerate((1, -1)):  # hot pieces of every size leave the bright edges and cross the lens
            for (a, b), k, q, tumble in (((0.13, 0.26), 9, 0.75, (15, 90)), ((0.05, 0.13), 34, 1.0, (40, 220)), ((0.015, 0.045), 70, 1.35, (90, 500))):
                self.add("debris", tb + 0.03, None, (w["binding"], _round(C + n * sg * radius * 0.42 - view * radius * 0.25)), "hot-shards", asset=slabs[0], variants=slabs[1:], material="Neon", skin=plates, count=k, sizeRange=[radius * a, radius * b], originRadius=radius * 0.62, speed=[radius * 0.9 * q, radius * 1.9 * q], spreadDegrees=38, direction=_round(-view + sg * n * 0.12 - line * 0.16), gravity=1.5, drag=0.03, spin=list(tumble), staggerSeconds=0.12, lifetimeSeconds=[life * 0.7, life * 0.97], fadeFraction=0.08, tint=["#FFFFFF", mix(p.hot, "#FFFFFF", 0.5), mix(p.accent, "#FFFFFF", 0.5)], importance=8, low=False if a < 0.02 else None)
        for kind, k, (a, b) in (("crag", 16, (0.05, 0.14)), ("boulder", 60, (0.015, 0.06)), ("boulder", 80, (0.004, 0.015))):
            self.add("debris", tb, None, (w["binding"], _round(C - view * radius * 0.6)), "chips", asset=self.asset(kind, seed=5), material="Basalt", count=k, sizeRange=[radius * a, radius * b], originRadius=radius * 0.8, speed=[radius * 0.5, radius * 1.8], spreadDegrees=85, direction=_round(-view), gravity=3, drag=0.08, spin=[40, 300], staggerSeconds=0.15, lifetimeSeconds=[life * 0.8, life], fadeFraction=0.1, tint=[p.dark, p.main, mix(p.dark, "#000000", 0.6)], importance=6, edgeGlow=1.5, edgeColor=p.main, edgeWidth=round(radius * 0.004, 3))
        self.sparks(tb + 0.02, (w["binding"], _round(C - view * radius * 0.5)), 130, (radius * 0.8, radius * 2.4), (0.6, 1.3), radius * 0.035, None, 8)
        return line, n, -view

    def bolts(self, at, seconds, where, size=16, count=5, palette=None, thick=None, rate=16, low=2, fat=1.0) -> None:
        """A cage of fat white lightning that keeps re-striking from the middle of something out into the air around it."""
        r = stream(self.seed, "bolts", str(self.time(at)))
        p, w = self.palette(palette or self.pal), self._where(where)
        o = w.get("offset", [0, 0, 0])
        k = (thick or size * 0.016) * fat
        for i in range(count):
            a = [np_unit(r.normal(size=3)) for _ in range(2)]
            A, B = [x * size * r.uniform(0.05, 0.25) for x in a[0]], [x * size * r.uniform(0.42, 0.60) for x in a[1]]
            self.add("bolt", at, seconds, (w["binding"], _round([x + y for x, y in zip(o, A)])), "bolts", to=_round([y - x for x, y in zip(A, B)]), segments=20, roughness=0.26, bow=0.18 * (-1) ** i, branches=5, branchDepth=1, branchLength=0.32, branchAngleDegrees=58, strands=1, variants=8, restrikeRate=rate - i, width=round(k * r.uniform(0.7, 1.2), 3), haloWidth=6, haloOpacity=0.55, color="#FFFFFF" if i % 3 else mix(p.accent, "#FFFFFF", 0.6), haloColor=p.main if i % 3 else p.accent, opacity=flicker(seconds, rate * 0.8, 0.1, 5 + i), importance=5, low=None if i < low else False)

    def whirl(self, at, seconds, where, size=24, strokes=11, palette=None, power=1.5, gold=3, tilt=34, until=None) -> None:
        """A storm of fat painted strokes whipped round a point: every blow is a torn arc on its own tilted plane, each one faster and
        shorter than the last, with the accent colour cutting in. Put a spinning weapon or a charging fist in the middle."""
        r = stream(self.seed, "whirl", str(self.time(at)))
        p, T, t0 = self.palette(palette or self.pal), seconds, self.time(at)
        for i in range(strokes):
            q = i / max(1, strokes - 1)
            start = T * 0.86 * (q ** 0.72)
            d = min(T - start, (0.58 - 0.26 * q) * r.uniform(0.9, 1.15))
            if d < 0.10:
                continue
            g = gold and i % gold == gold - 1
            ramp = p.second if g else p.ramp
            W = size * (0.72 + 0.34 * q) * r.uniform(0.82, 1.14) * (1.08 if g else 1)
            a = self.paint("whip", 1024, list(ramp), seed=3 + i % 4, sweep=(0.72, 0.60, 0.80, 0.50)[i % 4], thick=(0.27, 0.20, 0.32, 0.24)[i % 4])
            a0, turn_ = r.uniform(0, 360), r.uniform(300, 430) + 160 * q
            self.add("card", t0 + start, d, where, "whirl", asset=a, rotation=_round((90 + r.uniform(-tilt, tilt), r.uniform(-tilt, tilt), r.uniform(-24, 24)), 1), size=[[0, [W * 0.55] * 2, "expo-out"], [d * 0.35, [W] * 2], [d, [W * 1.12] * 2]], spin=[[0, round(a0, 1), "ease-out"], [d * 0.55, round(a0 + turn_ * 0.86, 1), "ease-out"], [d, round(a0 + turn_, 1)]],
                     opacity=[[0, 0], [min(0.05, d * 0.2), 1], [d * 0.62, 1], [d, 0]], color=[[0, "#FFFFFF"], [d * 0.6, "#FFFFFF"], [d, p.main if not g else p.accent]], brightness=[[0, power * 1.7], [d * 0.4, power], [d, power * 0.5]], zOffset=round(r.uniform(-0.6, 0.8), 2), importance=7, low=False if i % 3 == 1 else None)

    def feathers(self, at, where, size=30, seconds=0.9, count=9, spread=150, palette=None, power=2.0, second=True, gap=0.0) -> None:
        """Thick torn blades of energy that burst out of a point like wings: the shape of a hard hit. The accent colour comes in behind them."""
        r = stream(self.seed, "feathers", str(self.time(at)))
        p, T = self.palette(palette or self.pal), seconds
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        for i in range(count):
            q = (i + 0.5) / count * 2 - 1 + r.uniform(-0.10, 0.10)
            a = q * spread / 2
            back = second and i % 3 == 1
            ramp = p.second if back else p.ramp
            L = size * r.uniform(0.62, 1.12) * (1.0 - 0.28 * abs(q))
            W = L * r.uniform(0.75, 1.10)
            img = self.paint("flame-feather", 512, list(ramp), seed=3 + i % 3, bend=0.40 if q > 0 else -0.40, width=0.24 + 0.08 * (i % 2))
            d = 0.010 * i + (0.05 if back else 0)
            t = T * r.uniform(0.75, 1.0)
            out = lambda k, e=0.0: _round((math.sin(math.radians(a + e)) * L * (k / 2 + gap), math.cos(math.radians(a + e)) * L * (k / 2 + gap), 0))
            lean = 10 if q > 0 else -10  # they sag outward as they burn away
            self.add("card", self.time(at) + d, t, (w["binding"], (o[0], o[1], o[2] + (-0.6 if back else 0.02 * i))), "feather", asset=img, faceCamera=True, spin=[[0, round(-a, 2), "ease-in-out"], [t, round(-a - lean, 2)]], size=[[0, [W * 0.2, L * 0.15], "expo-out"], [t * 0.22, [W, L * 1.12]], [t * 0.45, [W, L]], [t, [W * 0.45, L * 0.92]]],
                     move=[[0, out(0.15), "expo-out"], [t * 0.22, out(1.12)], [t * 0.45, out(1.0)], [t, out(1.02, lean)]], zOffset=-1 if back else 0.2 * (i % 3), opacity=[[0, 1], [t * 0.5, 1], [t, 0]], color=[[0, "#FFFFFF"], [t * 0.5, "#FFFFFF"], [t, p.accent if back else p.dark]], brightness=[[0, power * 2], [t * 0.3, power], [t, power * 0.5]], importance=7, low=False if i % 3 == 2 else None)

    def floaters(self, at, seconds, where, radius=9, height=7, count=40, size=(0.25, 1.6), glow=0.6, colors=None, drop=2.0) -> None:
        """Loose stones let go of the ground one after another and hang turning in the air, as if weight had stopped working."""
        colors = self._colours(colors, "rock")
        T = seconds
        for j, (kind, n, k) in enumerate(((dict(recipe="boulder", seed=5), 0.5, 1.0), (dict(recipe="broken-slab", thickness=0.4), 0.5, 1.15), (dict(recipe="boulder", seed=9, planes=10, tall=0.6), 1.0, 0.3))):
            self.add("orbit", self.time(at) + 0.05 * j, T - 0.05 * j, _up(where, height * 0.5), "floaters", asset=self.asset(**kind), material="Slate", count=max(3, min(80, int(count * n))), radiusRange=[radius * 0.15, radius], heightJitter=height * 0.55, sizeRange=[size[0] * k, size[1] * k], groundDrop=-height * 0.5 - drop, groundSpread=radius * 0.2, delayRange=[0, T * 0.35], lift=[[0, 0, "ease-out"], [T * 0.6, 0.9], [T - 0.05 * j, 1]], radius=[[0, 1.0], [T - 0.05 * j, 1.0]], angle=[[0, 0, "ease-in"], [T - 0.05 * j, 40]], tumble=[15, 140], tint=list(colors or self.pal.rock), opacity=[[0, 1], [T - 0.05 * j - 0.04, 1], [T - 0.05 * j, 0]], importance=6, low=False if j else None, **({"edgeGlow": [[0, 0], [T * 0.6, glow], [T - 0.05 * j, glow * 4]], "edgeColor": self.pal.main, "edgeWidth": 0.08} if glow else {}))

    def seal(self, at, seconds, where, size=40, upright=False, palette=None, power=2.0, spin=40, layers=2, points=8, runes=28, spikes=0, out=0.35, seed=1, breakup=True, tilt=0, metal=False) -> None:
        """A great magic seal drawn in light, flat on the floor or standing behind the caster. It snaps open past its size and settles,
        its layers turn against each other, and it flares before it goes."""
        p, T = self.palette(palette or self.pal), seconds
        for i in range(layers):
            k = (1.0, 0.62, 1.34)[i % 3]
            a = self.paint("seal", 1024, list(p.second if i == 1 else p.ramp), seed=seed + 5 * i, points=(points, max(5, points - 3), points + 4)[i % 3], skip=(3, 2, 5)[i % 3], runes=(runes, max(8, runes // 2), runes + 16)[i % 3], petals=(12, 8, 16)[i % 3], spikes=spikes if i == 0 else 0)
            S, d, dirn = size * k, 0.07 * i, 1 if i % 2 == 0 else -1
            t = T - d
            self.add("card", self.time(at) + d, t, _up(where, 0.10 + 0.05 * i) if not upright else where, "seal", asset=a, **({"rotation": [90 + tilt, 0, 0]} if upright else {}), size=[[0, [S * 0.05] * 2, "expo-out"], [0.16, [S * 1.14] * 2], [0.30, [S * 0.97] * 2], [0.42, [S] * 2], [t - out, [S * 1.03] * 2, "ease-in"], [t, [S * (1.22 if breakup else 0.2)] * 2]], spin=[[0, -120 * dirn, "expo-out"], [0.4, 0, "linear"], [t - out, round(dirn * spin * (t - out - 0.4), 1), "ease-in"], [t, round(dirn * (spin * (t - out - 0.4) + 80), 1)]],
                     opacity=[[0, 0], [0.05, 1], [t - out * 0.5, 1], [t, 0]], brightness=[[0, power * 3], [0.3, power], [t - out, power], [t - out * 0.4, power * 2.4], [t, power]], zOffset=0.1 * i, importance=8 - i)
        if metal:  # raised gold work over the drawing, so it has thickness when the camera is low
            for i, (inner, marks, k, sg) in enumerate(((0.80, 18, 1.06, 1), (0.66, 12, 0.72, -1))):
                a = self.asset("seal-relief", marks=marks, inner=inner, band=0.022 + 0.006 * i, relief=0.012)
                S, H = size * k, size * k * 0.34
                self.add("shape", self.time(at) + 0.05 * i, T - 0.05 * i, _up(where, 0.15 + 0.35 * i) if not upright else where, "seal-metal", asset=a, material="Metal", color=mix(p.main, "#FFFFFF", 0.12), **({"rotation": [90 + tilt, 0, 0]} if upright else {}), size=[[0, [S * 0.05, H * 0.2, S * 0.05], "expo-out"], [0.20, [S * 1.10, H, S * 1.10]], [0.36, [S, H, S]], [T - out, [S, H, S], "ease-in"], [T - 0.05 * i, [S * 1.12, H, S * 1.12]]],
                         spin=[[0, 150 * sg, "expo-out"], [0.5, 0, "linear"], [T - 0.05 * i, round(spin * 1.3 * sg * T, 1)]], opacity=[[0, 1], [T - 0.05 * i - 0.05, 1], [T - 0.05 * i, 0]], edgeGlow=[[0, 5], [0.4, 1.0], [T - out, 1.0], [T - 0.05 * i, 6]], edgeColor=p.hot, edgeWidth=0.10, importance=8)
        self.glow(at, T, where, size * 1.15, p.main, 0.5 * power / 2, 0.55, behind=1)

    def shatter_seal(self, at, where, size=60, count=26, power=1.0, palette=None, lens=None, floor=0.0, life=None) -> None:
        """A seal flies apart into its own golden sections: they spin outward, tumble past the camera, bounce and cool on the ground."""
        p, t = self.palette(palette or self.pal), self.time(at)
        L = life or min(3.0, self.seconds - t - 0.1)
        o = self._where(where).get("offset", [0, 0, 0])
        A = [self.asset("seal-relief", marks=m, inner=0.8, band=b, relief=0.014, portion=q, centred=1) for m, b, q in ((18, 0.022, 0.17), (12, 0.036, 0.09), (18, 0.028, 0.06))]
        common = dict(asset=A[0], variants=A[1:], material="Metal", tint=[p.main, mix(p.main, "#FFFFFF", 0.25), mix(p.main, p.dark, 0.35)], edgeColor=p.hot, edgeWidth=0.08, fadeFraction=0.18)
        self.add("debris", at, None, where, "seal-piece", count=count, sizeRange=[size * 0.08, size * 0.26], originRadius=size * 0.42, speed=[size * 0.35, size * 1.0], spreadDegrees=40, outward=0.7, direction=[0, 1, 0], gravity=size * 0.55, drag=0.4, floor=None if floor is None else round(floor - o[1], 3), spin=[90, 420], lifetimeSeconds=[L * 0.8, L], edgeGlow=[[0, 6 * power], [L * 0.3, 2 * power], [L, 0.3]], importance=8, **common)
        if lens:
            d = [a - b for a, b in zip(lens, o)]
            far = math.sqrt(sum(x * x for x in d))
            self.add("debris", t + 0.05, None, where, "seal-lens", count=max(6, count // 2), sizeRange=[size * 0.05, size * 0.15], originRadius=size * 0.3, speed=[far * 0.5, far * 1.3], spreadDegrees=20, direction=_round(np_unit((d[0], d[1] + far * 0.15, d[2]))), gravity=far * 0.3, drag=0.1, spin=[120, 500], staggerSeconds=0.2, lifetimeSeconds=[1.4, 2.2], edgeGlow=[[0, 6 * power], [1.0, 2 * power]], importance=7, low=False, **common)

    def shatter(self, at, what, where, turn=(0, 0, 0), scale=1.0, pieces=18, since=None, power=1.0, speed=None, gravity=None, toward=None, seconds=1.8, skin=None, color="#FFFFFF", glow=None, material="SmoothPlastic", name="broken", bare=False, clean=False) -> None:
        """Break any mesh into pieces that fit together: a clock, a mask, a statue, a gate, a shield. `what` is a sculpted `Model`, or what
        `s.sculpt` or `s.asset` gave you; `where`, `turn` and `scale` are those of the whole thing, so nothing jumps when it breaks.
        Let your own whole one end exactly at `at`, or give `since`: then this stands whole from that time on, and cracks shine just before.
        Heavy pieces tip away, small ones spray. `toward` throws them at a place too, for example your camera. Parts named glow-* keep
        glowing in `glow` (a colour). `bare` = only the pieces, without flash, sparks and shake. `clean` = straight edges, as glass and ice break."""
        import numpy as np
        t = self.time(at)
        if hasattr(what, "finish"):
            what = self.sculpt(f"{self.id}-{name}", what)
        whole = next(a for a in self.assets.values() if a["id"] == what)
        size = self._size(whole) * scale
        a = self.asset("broken-mesh", of=what, cells=int(pieces), **({"clean": 1} if clean else {}))
        t0 = self.time(since) if since is not None else t
        hold = max(0.0, t - t0)
        L = min(seconds, self.seconds - t - 0.05)
        lo, hi = speed or (min(200, size * 0.35 * power), min(480, size * 1.5 * power))
        push = [0, size * 0.25 * power, 0]
        if toward is not None:
            o = self._where(where).get("offset", [0, 0, 0])
            d = np.array(toward, float) - o
            back = (np.array(_turned(turn)).T @ d).tolist()  # the push is given in the frame of the thing itself
            push = [x / max(L * 0.55, 0.1) for x in back]
        elif any(turn):
            push = (np.array(_turned(turn)).T @ np.array(push)).tolist()
        gl = glow or self.pal.hot
        self.add("fracture", t0, None, where, name, asset=a, rotation=_round(turn), scale=scale, material=material, skin=skin, color=color, seamColor=gl, seamGlow=[[0, 1.6], [max(0.02, hold), 1.6 if hold < 0.1 else 3.4, "ease-out"], [hold + 0.35, 1.8], [hold + L, 0.4]],
                 holdSeconds=round(hold, 4), crackSeconds=0, secondaryDelaySeconds=0.03, staggerSeconds=0.10, separate=round(size * 0.22 * power, 3), speed=[round(lo, 3), round(hi, 3)], outward=1, crackDirection=_round(push), spin=[40, 420], gravity=round(gravity if gravity is not None else size * 0.9, 3),
                 drag=0.35, lifetimeSeconds=[round(L * 0.6, 3), round(L, 3)], fadeFraction=0.3, edgeColor=gl, edgeGlow=[[0, 0], [max(0.02, hold - 0.18), 0.0, "ease-in"], [hold + 0.02, 2.4], [hold + L, 0.3]], edgeWidth=round(size * 0.006, 4), importance=9)
        if bare:
            return
        self.sparks(t, where, int(90 * power), (min(150, size * 0.6), min(450, size * 2.2)), (0.3, 0.9), size * 0.012)
        self.rays(t, where, 26, size * 0.5, (min(200, size * 2), min(480, size * 5)))
        self.glow(t - 0.02, 0.5, where, size * 1.8, gl, 1.6 * power, 0.9, [[0, [size * 0.4] * 2, "expo-out"], [0.08, [size * 2.0] * 2], [0.5, [size * 2.4] * 2]])
        self.light(t, 0.5, where, 8 * power, 60, gl)
        self.shake(t, 0.9 * power, 0.5)

    def _size(self, a) -> float:
        """The longest side of a mesh in studs, before any scale."""
        return max(self._box(a))

    def _box(self, a) -> list:
        """Width, height and depth of a mesh in studs, before any scale."""
        import numpy as np
        if "source" in a and (self.root / a["source"]).is_file():
            from .glb import load
            m = load(self.root / a["source"])["parts"].values()
        else:
            from . import forms
            from .assets import params_of
            if a["recipe"] not in forms.RECIPES:
                return [4.0] * 3
            m = forms.RECIPES[a["recipe"]][0](params_of(a), 1)["parts"].values()
        return [float(x) for x in np.max([q["max"] for q in m], 0) - np.min([q["min"] for q in m], 0)]

    def helix(self, at, seconds, where, radius=6, height=40, turns=3.5, strands=2, palette=None, power=2.0, turn=300, grow=0.7) -> None:
        """Ropes of burning light that wind up round a column, thick and torn, spinning faster as they climb. `where` is the foot."""
        p, T = self.palette(palette or self.pal), seconds
        o = _up(where, height / 2)
        for i in range(strands):
            for j, (w, tex, k, b) in enumerate(((0.10, dict(cover=0.70, hot=0.6), 1.0, 1.0), (0.035, None, 1.0, 1.3))):
                a = self.asset("helix-band", turns=turns, rise=1.0, width=w, uneven=1.4, leanDegrees=20 + 50 * (i % 2), taper=0.12 * (-1) ** i)
                skin = self.paint("torn-ribbon", 512, list(p.ramp), seed=5 + i, **tex) if tex else None
                D = radius * 2 * (1 + 0.16 * i) * k
                a0 = 360 / strands * i
                self.add("shape", at, T, o, "helix", asset=a, material="Neon", blend="additive", color=("#FFFFFF" if j == 0 else mix(p.hot if i % 2 == 0 else p.accent, "#FFFFFF", 0.5)), **({"skin": skin} if skin else {}), brightness=[[0, power * b * 1.6], [grow, power * b], [T, power * b * 1.2]],
                         size=[[0, [D * 0.3, height * 0.04, D * 0.3], "ease-out"], [grow, [D, height, D]], [T - 0.18, [D * 1.12, height, D * 1.12], "ease-in"], [T, [D * 0.05, height, D * 0.05]]], move=[[0, [0, -height * 0.48, 0], "ease-out"], [grow, [0, 0, 0]], [T, [0, 0, 0]]], spin=[[0, a0, "linear"], [grow, a0 + turn * grow * 1.6, "linear"], [T, round(a0 + turn * (T + grow), 1)]], opacity=[[0, 0], [0.08, 1], [T - 0.06, 1], [T, 0]], importance=7, low=None if j == 0 else False)

    def thing(self, name, asset, at, seconds, start=(0, 0, 0), keys=None, turn=None, size=1, material="Metal", color="#FFFFFF", glow=None, offset=(0, 0, 0), grow=0.12, out=0.2, parent="root", **k) -> str:
        """One solid object the move is about (a sword, a hammer, a statue). `keys` [(seconds, (x, y, z), ease)] and `turn`
        [(seconds, (x, y, z) degrees, ease)] carry it, measured from `at`. Returns a place that trails, bolts and lights can ride on."""
        T = seconds
        self.point(name, start, kind="prop", parent=parent)
        self.add("shape", at, T, (name, offset), f"{name}-body", asset=asset, material=material, color=color, size=size if _is_track(size) else [[0, size * 0.3 if grow else size, "back-out"], [max(0.001, grow), size], [T, size]], opacity=[[0, 0], [min(0.04, T * 0.1), 1], [T - out, 1], [T, 0]], importance=10, **({"brightness": glow} if glow is not None else {}), **k)
        if keys or turn:
            ks = [[q[0], _round(q[1]), *q[2:]] for q in (keys or [(0, (0, 0, 0)), (T, (0, 0, 0))])]
            self.add("path", at, max(ks[-1][0], (turn or ks)[-1][0]), name, f"{name}-path", keys=ks, face=False, **({"turn": [[q[0], _round(q[1]), *q[2:]] for q in turn]} if turn else {}), importance=10)
        return name

    # ==== crystal =====================================================================================================
    def crystal(self, at, seconds, where, height=18, radius=4.2, count=26, palette=None, grow=0.4, out=0.3, edge=1.6, star=True, end=None, hold=1.0) -> None:
        """A great cut stone rising out of a crown of smaller ones, lit from inside: bright facet edges, veins of light, a star in its heart.
        It shoots up past its height and settles, breathes, and ends by melting into a puddle ("melt", what ice does unless you say something else), falling into a point ("shrink"), just going out ("cut"),
        or bursting into great splinters of itself ("shatter": when a blow lands on it)."""
        p, T, t = self.palette(palette or self.pal), seconds, self.time(at)
        end = end or ("cut" if out < 0.12 else "melt" if self._icy(p) else "shrink")  # who asks for a sudden end has something that ends it
        out = max(out, min(0.9, T * 0.3)) if end == "melt" else out
        a = self.asset("gem-cluster", height=height, radius=radius, count=count)
        X = [[0, [0.35, 0.02, 0.35], "expo-out"], [grow * 0.40, [0.86, 1.16, 0.86]], [grow * 0.70, [1.07, 0.93, 1.07]], [grow, [1, 1, 1], "ease-in-out"], [max(grow + 0.02, (T - out) * 0.6), [1.02 * hold] * 3, "ease-in-out"], [T - out, [1, 1, 1], "back-in"]]
        X = [*X[:-1], *self._melting((1, 1, 1), T, out, True)] if end == "melt" else X + ([[T, [0.02, 0.02, 0.02]]] if end == "shrink" else [[T, [1.04, 1.04, 1.04]]])
        if end == "melt":
            self.puddle(t + T - out, out, _up(where, 0.02), radius * 5.0, p)
        lift = [[0, [0, 0, 0]], [T - out, [0, 0, 0], "back-in"], [T, [0, height * 0.45, 0]]] if end == "shrink" else None
        self.add("shape", at, T, _up(where, round(-0.07 * height, 3)), "crystal", asset=a, material="Glass", color=mix(p.main, p.dark, 0.30), brightness=[[0, 1.2], [grow, 0.05], [T - out, 0.10], [T, 3]], size=X, **({"move": lift} if lift else {}), edgeGlow=[[0, edge * 4], [grow, edge], [T - out, edge * (0.8 if end == "melt" else 1.4)], [T, 0.1 if end == "melt" else edge * 5]], edgeColor=p.hot, edgeWidth=round(max(0.05, height * 0.006), 3), importance=9)
        if end == "shatter" and self.seconds - t - T > 0.3:
            L = min(1.8, self.seconds - t - T - 0.05)
            self.add("fracture", t + T, None, where, "crystal-breaks", asset=self.asset("broken-mesh", of=a, cells=30, clean=1), scale=1, material="Glass", color=mix(p.main, p.dark, 0.20), seamColor=p.core, seamGlow=[[0, 5.0], [0.3, 2.0], [L, 0.4]], holdSeconds=0, crackSeconds=0, secondaryDelaySeconds=0.02, staggerSeconds=0.05,
                     separate=round(height * 0.10, 3), speed=_round([height * 1.0, height * 2.8]), crackDirection=_round([0, height * 0.35, 0]), spin=[40, 260], gravity=round(height * 1.5, 2), drag=0.3, lifetimeSeconds=[round(L * 0.7, 3), round(L, 3)], fadeFraction=0.25, edgeColor=p.core, edgeGlow=[[0, 5], [0.35, 1.6], [L, 0.5]], edgeWidth=round(height * 0.006, 3), importance=9)
        heart = _up(where, height * 0.62)
        self.glow(at, T, _up(where, height * 0.5), height * 1.5, p.main, 0.9, 0.75, behind=2)
        self.light(at, T, heart, 5, min(60, height * 2.6), p.main, [[0, 9], [grow, 4], [T - out, 5], [T, 0]])
        if star:
            self.add("card", t + grow * 0.5, T - grow * 0.5, heart, "crystal-star", asset=self.paint("star-cross", 512, p), faceCamera=True, size=[[0, [1, 1], "back-out"], [0.25, [height * 0.8] * 2], [T - grow * 0.5 - out, [height * 0.9] * 2, "ease-in"], [T - grow * 0.5, [height * 0.2] * 2]], spin=[[0, 0, "linear"], [T - grow * 0.5, 50]], opacity=flicker(T - grow * 0.5, 7, 0.6, 3), brightness=2.4, zOffset=radius * 1.3, importance=6)

    def crystals(self, at, where, size=50, count=26, seconds=3.0, height=12, inner=0.25, palette=None, wave=0.22, lean=30, edge=1.4, end=None) -> None:
        """Crystals burst out of the ground in a wave running outward from the middle: tall near the hit, smaller and further apart outside,
        all leaning away. Each one overshoots, rings bright on its edges and cools. At the end ice melts into puddles, other stones draw back into the ground; end="shatter" keeps them
        whole until `seconds` are over and then breaks them all at once (for a blow that lands on them)."""
        p, T, t = self.palette(palette or self.pal), seconds, self.time(at)
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        r = stream(self.seed, "crystals", str(t))
        icy = self._icy(p)
        arts = [self.asset("gem-cluster", height=1.0, radius=k, count=n, seed=q) for k, n, q in ((0.17, 0, 3), (0.20, 3, 8), (0.14, 0, 12))]
        for i in range(count):
            q = ((i + 0.5) / count) ** 0.8
            a = 2 * math.pi * (i * 0.381966) + r.uniform(-0.2, 0.2)
            D = size / 2 * (inner + (1 - inner) * q) * r.uniform(0.93, 1.07)
            h = height * (1.15 - 0.72 * q) * r.uniform(0.7, 1.25)
            d = wave * q + r.uniform(0, 0.03)
            L = T - d
            tilt = lean * (0.55 + 0.75 * q) * r.uniform(0.8, 1.2)
            self.add("shape", t + d, L, (w["binding"], (o[0] + math.sin(a) * D, round(o[1] - 0.15 * h * math.cos(math.radians(tilt)), 3), o[2] - math.cos(a) * D)), "spike", asset=arts[i % 3], material="Glass", color=mix(p.main, p.dark, (0.40, 0.20, 0.32, 0.05)[i % 4]), rotation=_round((-tilt, -math.degrees(a), r.uniform(-8, 8)), 2),
                     size=[[0, [h * 0.6, 0.05, h * 0.6], "expo-out"], [0.09, [h * 1.05, h * 1.25, h * 1.05]], [0.18, [h, h * 0.93, h]], [0.28, [h, h, h]], *([[L, [h, h, h]]] if end == "shatter" else self._melting((h, h, h), L, min(0.35 if not icy else 0.75 + 0.3 * r.uniform(0, 1), L * 0.4), icy))], brightness=[[0, 1.8], [0.35, 0.05], [L, 0.02]], edgeGlow=[[0, edge * 5], [0.4, edge * 1.2], [L, edge * 0.6]], edgeColor=p.hot, edgeWidth=round(max(0.03, h * 0.008), 3), importance=7, low=False if i % 2 else None)
            if end == "shatter":
                if i < 14 and self.seconds - t - T > 0.4:
                    self.debris(t + T, (w["binding"], (o[0] + math.sin(a) * D * 1.05, round(o[1] + 0.45 * h, 3), o[2] - math.cos(a) * D * 1.05)), 7, (round(0.05 * h, 3), round(0.30 * h, 3)), (1.2 * h, 4.5 * h), 0.8, colors=[p.hot, mix(p.main, p.hot, 0.3), p.main], kind="gem", glow=0.6, radius=0.3 * h)
            elif icy and i < 10 and L > 1.2:
                self.puddle(t + T - 0.9, 0.9, (w["binding"], (o[0] + math.sin(a) * D, o[1] + 0.01 * i, o[2] - math.cos(a) * D)), h * 0.95, p)

    def frost(self, at, seconds, where, size=40, palette="frost", grow=0.35, power=1.3) -> None:
        """Frost races over the ground: feathers of ice, frozen plates, a torn rim, cold air lying on it."""
        p, T = self.palette(palette), seconds
        out = min(0.5, T * 0.3)
        self.add("card", at, T, _up(where, 0.10), "frost", asset=self.paint("frost", 1024, p, seed=7), size=[[0, [size * 0.08] * 2, "expo-out"], [grow, [size * 1.03] * 2], [grow * 1.5, [size] * 2], [T, [size * 1.02] * 2]], brightness=[[0, power * 3], [grow, power], [T, power * 0.6]], opacity=[[0, 1], [T - out, 0.95], [T, 0]], importance=7)
        self.ring(at, where, size * 1.15, max(0.35, grow * 1.6), p, power=1.6)
        self.mist(self.time(at) + grow * 0.4, max(0.5, T - grow * 0.4), _up(where, 0.8), size * 0.45, 5, (size * 0.8, 1, size * 0.8), p, 0.8, 0.30, (0.6, 0.1, 0))
        self.motes(self.time(at) + grow * 0.5, max(0.3, T - grow * 0.5), _up(where, 2), min(60, size * 0.8), (size * 0.8, 5, size * 0.8), 1.2, (0.8, 1.6), 0.22, [p.core, p.hot])

    def encase(self, who, at, until=None, size=(5.2, 8.8, 4.6), palette="frost", power=1.0, seed=None, shards=26) -> None:
        """Ice closes round someone and holds them: a clear block with spikes bursting out of it, shooting up from the feet, ringing bright
        and cooling. Inside, a `victim` stops moving. At `until` it cracks and flies apart, and a `victim` inside breaks
        into pieces with it (`shatter_body`); without it, it stays to the end. `who` is a
        victim, or any place (the middle of a body). Freeze several one after another, 0.05 to 0.1 s apart, and let them all break at once."""
        from . import ground
        p, t = self.palette(palette), self.time(at)
        end = self.time(until) if until is not None else self.seconds
        T = end - t
        if T < 0.15:
            raise FlameError("Ice needs at least 0.15 s between `at` and `until`.", "encase", "until")
        n = sum(1 for q in self.layers if q["id"].startswith("ice-block")) + 1
        seed = seed if seed is not None else (n - 1) % 3 + 1  # three different blocks are enough for a crowd
        w, h, d = size
        key = f"{self.id}-ice-{seed}" + ("" if tuple(size) == (5.2, 8.8, 4.6) else f"-{round(w * 10)}-{round(h * 10)}-{round(d * 10)}")
        block, spikes = (self.sculpt(f"{key}-{q}", m) for q, m in zip(("block", "spikes"), ground.ice_block(size, seed)))
        up = lambda k, late: [[0, [0.5, 0.03, 0.5], "expo-out"], [0.11 + late, [1.06 * k, 1.16 * k, 1.06 * k]], [0.20 + late, [0.98, 0.95, 0.98]], [0.30 + late, [1, 1, 1]], [T, [1, 1, 1]]]
        rise = [[0, [0, -h * 0.46, 0], "expo-out"], [0.11, [0, h * 0.04, 0]], [0.20, [0, 0, 0]], [T, [0, 0, 0]]]
        crack = max(0.32, T - 0.16)
        ring = lambda a, b: [[0, 3.4 * power], [0.18, a], [crack, b, "ease-in"], [T, 3.4 * power]]
        self.add("shape", t, T, who, "ice-block", asset=block, material="Glass", color=mix(p.main, p.hot, 0.35), opacity=[[0, 0.55], [0.18, 0.13], [crack, 0.13], [T, 0.8]], size=up(1, 0), move=rise, brightness=[[0, 1.2 * power], [0.18, 0.06], [crack, 0.06], [T, 1.2]], edgeGlow=ring(0.85, 0.7), edgeColor=p.hot, edgeWidth=round(h * 0.010, 3), importance=9)
        self.add("shape", t + 0.03, T - 0.03, who, "ice-spikes", asset=spikes, material="Glass", color=mix(p.main, p.dark, 0.25), size=[*up(1.05, 0.04)[:-1], [T - 0.03, [1, 1, 1]]], brightness=[[0, 2.4 * power], [0.35, 0.06], [T - 0.03, 0.3]], edgeGlow=[[0, 7 * power], [0.35, 1.5], [crack, 1.2, "ease-in"], [T - 0.03, 5 * power]], edgeColor=p.core, edgeWidth=round(h * 0.009, 3), importance=8)
        for a in self.actors:
            if a.get("binding") == (who if isinstance(who, str) else None):
                a.setdefault("still", []).append([round(t, 4), round(T, 4)])
        self.star(t, who, h * 1.7, 0.2, p, power=1.4 * power)
        self.sparks(t, who, 26, (12, 40), (0.3, 0.8), 0.32, [p.core, p.hot], 18)
        self.glow(t, min(T, 0.35), who, h * 1.7, p.main, 0.5 * power, 0.6)  # short: whoever is in there must be seen, eyes open, a moment after it has closed
        self.dust(t + 0.02, (who, (0, -h * 0.4, 0)) if isinstance(who, str) else _up(who, -h * 0.4), h * 0.7, 5, (8, 20), 0.9, p, mix(p.hot, "#FFFFFF", 0.3), 0.35)
        if T > 0.9:  # it glints now and then while it holds
            for k in range(min(3, int(T / 0.8))):
                b = (self.rng.uniform(-0.4, 0.4) * w, self.rng.uniform(-0.2, 0.45) * h, d * 0.5)
                self.star(t + 0.5 + k * 0.75 + self.rng.uniform(0, 0.2), (who, _round(b)) if isinstance(who, str) else _round([x + y for x, y in zip(who, b)]), h * 0.55, 0.32, p, power=1.6, light=False)
        if until is None or self.seconds - end < 0.25:
            return
        L = min(1.7, self.seconds - end - 0.05)
        if isinstance(who, str) and any(a.get("binding") == who and a.get("pose") is not None for a in self.actors):
            self.shatter_body(who, end, p, power, mixed=0.22)
        for part, col, k in ((block, mix(p.main, p.hot, 0.45), 1.0), (spikes, mix(p.main, p.dark, 0.15), 1.25)):
            a = self.asset("broken-mesh", of=part, cells=int(shards if part is block else shards * 0.7), clean=1)
            self.add("fracture", end, None, who, "ice-breaks", asset=a, scale=1, material="Glass", color=col, seamColor=p.core, seamGlow=[[0, 3.0], [0.3, 1.2], [L, 0.3]], holdSeconds=0, crackSeconds=0, secondaryDelaySeconds=0.02, staggerSeconds=0.05, separate=round(h * 0.25 * power, 3), speed=_round([h * 1.6 * power * k, h * 5.5 * power * k]), outward=1, ending="melt" if self._icy(p) else "shrink",
                     crackDirection=_round([0, h * 0.45 * power, 0]), spin=[80, 620], gravity=round(h * 6.0, 2), drag=0.35, lifetimeSeconds=[round(L * 0.55, 3), round(L, 3)], fadeFraction=0.3, edgeColor=p.core, edgeGlow=[[0, 2.6 * power], [0.35, 0.6], [L, 0.25]], edgeWidth=round(h * 0.009, 3), importance=8)
        feet = self._where(who).get("offset", [0, 0, 0])[1] - h * 0.5
        self.debris(end, who, 30, (0.12, 0.7), (h * 2.2, h * 8), 0.75, 55, (0.8, 1.6), None if isinstance(who, str) else feet, w * 0.3, 0.6 * power, [p.hot, p.main, mix(p.main, p.dark, 0.4)], 90, kind="gem")
        self.sparks(end, who, 40, (18, 70), (0.3, 0.9), 0.36, [p.core, p.hot], 24)
        self.star(end, who, h * 3.2, 0.42, p, power=2.6 * power)
        self.glow(end, 0.28, who, h * 2.2, p.hot, 0.9 * power, 0.7, [[0, [h] * 2, "expo-out"], [0.1, [h * 2.7] * 2], [0.28, [h * 3.0] * 2]])
        self.dust(end, who, h * 1.0, 5, (14, 38), 1.3, p, mix(p.hot, "#FFFFFF", 0.4), 0.45)
        self.shake(end, 0.5 * power, 0.35)

    def nucleus(self, at, seconds, where, size=10, palette=None, rings=3, grow=0.12, out=0.12, spin=900) -> None:
        """A small white-hot sun with thick rings racing round it on crossing planes: a whole move squeezed into one point."""
        p, T = self.palette(palette or self.pal), seconds
        env = [[0, 0.1, "back-out"], [grow, 1.12], [grow * 1.8, 0.96], [T - out, 1.1, "ease-in"], [T, 0.15]]
        k = lambda m: [[a, [round(size * m * b, 3)] * 2, *e] for a, b, *e in env]
        self.add("card", at, T, where, "nucleus-halo", asset=self.glow_art, faceCamera=True, size=k(4.6), color=p.main, brightness=1.4, zOffset=-2, importance=8)
        self.add("shape", at, T, where, "nucleus", shape="Ball", material="Neon", size=[[a, [round(size * 0.46 * b, 3)] * 3, *e] for a, b, *e in env], color="#FFFFFF", brightness=3, importance=9)
        self.add("card", at, T, where, "nucleus-star", asset=self.paint("star-cross", 512, p), faceCamera=True, size=k(3.2), spin=[[0, 45, "linear"], [T, 95]], brightness=2.2, zOffset=1.5, importance=7)
        band = self.asset("helix-band", turns=0.98, rise=0.0, width=0.07, uneven=0.6, leanDegrees=70)
        for i in range(rings):
            sg, D = (-1) ** i, size * (1.25 + 0.42 * i)
            self.add("shape", at, T, where, "nucleus-ring", asset=band, material="Neon", blend="additive", color=(p.hot, "#FFFFFF", p.main)[i % 3], brightness=2.6, rotation=[62 - 50 * i, 35 * i, 24 * sg], size=[[a, [round(D * b, 3)] * 3, *e] for a, b, *e in env], spin=[[0, 0, "ease-in"], [T, round(spin * sg * T)]], importance=8)
        self.light(at, T, where, 5, min(60, size * 5), p.main, [[0, 0], [grow, 7], [T - out, 6], [T, 1]])

    # ==== cloth and fire ==============================================================================================
    @staticmethod
    def sheet(center, width, height, billow=4.0, seed=0, yaw=0, pitch=0, roll=0, curl=0.0, pinch=0.0, sag=0.0, waist=0.0, rise=0.0, cols=14, rows=5) -> list:
        """One pose of a piece of cloth: a grid of points round `center`. `billow` is how deep its folds are, `curl` (degrees) wraps it round
        its middle (330 closes a cocoon round it, more than 360 with `rise` studs of climb makes a spiral), `waist` 0..1 squeezes a curled sheet in
        the middle like an hourglass, `pinch` 0..1 gathers a flat one toward its centre line, `sag` drops its ends. Give `veil` several of these and it flows between them."""
        import numpy as np
        from .xform import euler_yxz
        r = stream(seed, "sheet")
        a = r.uniform(0, 6.283, 9)
        u, v = np.meshgrid(np.linspace(-1, 1, cols), np.linspace(-1, 1, rows))
        k = 1 - pinch * (0.55 + 0.45 * np.cos(u * 2.4 + a[8]))
        X, Y = u * width / 2 + 0.10 * width * np.sin(v * 1.9 + a[0]) * (1 - 0.4 * pinch), v * height / 2 * k + 0.16 * height * np.sin(u * 3.3 + a[1]) - sag * u * u + rise * u / 2
        W = billow * (0.62 * np.sin(u * 2.9 + v * 1.1 + a[2]) + 0.40 * np.sin(u * 5.6 - v * 1.7 + a[3]) + 0.34 * np.sin(v * 3.1 + u * 1.4 + a[4]))
        if curl:
            c = math.radians(curl) / 2
            R = width / 2 / max(1e-3, c)
            q = (R + W * 0.55) * (1 - waist * (1 - v * v))
            X, Z = np.sin(u * c) * q, -np.cos(u * c) * q + R * max(0.0, 1 - c / 2.6)
        else:
            Z = W
        P = np.stack([X, Y, Z], 2) @ euler_yxz((pitch, yaw, roll)).T + np.asarray(center, float)
        return [[_round(p) for p in row] for row in P]

    def veil(self, at, seconds, poses, palette=None, glass=0.85, folds=1.0, power=1.3, fold_glow=2.2, burn=None, burn_color=None, burn_from=(0.5, 0.5), art="glass-cloth", segments=64, across=26, speed=1.0, out=0.15, **k) -> str:
        """A great sheet of magical cloth that flows from pose to pose: see-through, marbled, with white-hot light along every fold.
        `poses` is [(seconds from `at`, Scene.sheet(...), ease)]. `burn` is a track 0..2: a front of fire eats across it, turns it to embers, strips, nothing."""
        p, T = self.palette(palette or self.pal), seconds
        a = self.paint(art, 1024, list(p.ramp))
        names = {f"p{i}": q[1] for i, q in enumerate(poses)}
        b = {"burn": burn, "burnColor": burn_color or p.accent, "burnFrom": list(burn_from)} if burn is not None else {}
        self.add("surface", at, T, (0, 0, 0), "veil", asset=a, segments=segments, across=across, poses=names, pose=[[round(q[0], 4), f"p{i}", *q[2:]] for i, q in enumerate(poses)], glass=glass, foldGlow=fold_glow, brightness=power, rimColor=p.hot, rimWidth=0.006,
                 folds=[{"amount": 1.1 * folds, "along": 2.6, "across": 0.5, "speed": 0.55 * speed, "sharp": 0.45, "direction": [0.1, 0.8, 0.5]}, {"amount": 0.8 * folds, "along": -1.7, "across": 1.4, "speed": 0.42 * speed, "phase": 0.3, "sharp": 0.35, "direction": [0.2, 0.3, 1]}, {"amount": 0.32 * folds, "along": 7.0, "across": 2.2, "speed": 1.2 * speed, "phase": 0.6, "direction": [0, 0.5, 1]}],
                 shapePhase=[[0, 0, "linear"], [T, round(T * 1.3, 3)]], opacity=[[0, 0], [0.05, 1], [T - out, 1], [T, 0]], importance=9, **b, **k)
        return self.layers[-1]["id"]

    def _scrap(self, seed: int, curl: float) -> str:
        import numpy as np
        from .sculpt import Model
        r, m = stream(seed, "scrap"), Model(seed)
        u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 7))
        torn = 1 + 0.30 * (r.random((7, 11)) - 0.5) * (np.abs(v) > 0.9)
        half = (0.42 - 0.20 * np.abs(u) ** 1.5) * torn
        a = u * curl
        P = np.stack([np.sin(a) / curl * 1.0, np.cos(a) / curl * 0.8 - 0.4 / curl + 0.10 * np.sin(u * 5 + seed) + 0.12 * v * np.sin(u * 3), v * half + 0.16 * np.sin(u * 2.4 + seed)], 2)
        k = r.uniform(0.18, 0.62, 2)
        m.part("cloth", self.pal.main).sheet(P, np.stack([k[0] + 0.10 * u, k[1] + 0.07 * v], 2), both=True, smooth=True)
        return self.sculpt(f"scrap-{seed}", m)

    def scraps(self, at, where, count=60, size=(0.6, 3.2), speed=(18, 60), life=(1.6, 2.8), radius=6, palette=None, gravity=9, direction=None, spread=80, up=0.5, floor=None, power=1.0, art="glass-cloth") -> None:
        """Torn pieces of cloth thrown out and fluttering down: curled, tumbling, glowing with the same painting as the cloth they came from
        (`art`; None for plain glowing colour). For anything that rips."""
        p = self.palette(palette or self.pal)
        A = [self._scrap(q, c) for q, c in ((3, 1.1), (8, 0.6), (14, 1.7))]
        off = self._where(where).get("offset", [0, 0, 0])
        look = {"skin": self.paint(art, 1024, list(p.ramp)), "tint": ["#FFFFFF", mix("#FFFFFF", p.main, 0.35)]} if art else {"tint": [p.main, mix(p.main, p.hot, 0.5), mix(p.dark, p.main, 0.6)]}
        for i, (n, a, b, v) in enumerate(((0.45, 0.45, 1.0, 0.8), (0.55, 0.15, 0.5, 1.25))):
            self.add("debris", at, None, where, "scraps", asset=A[0], variants=A[1:], material="Neon", count=max(2, min(80, int(count * n))), sizeRange=[round(size[1] * a, 3) if i == 0 else size[0], round(size[1] * b, 3)], originRadius=radius, speed=[round(v * speed[0], 2), round(v * speed[1], 2)], spreadDegrees=spread, outward=1 - up * 0.7, direction=list(direction or [0, 1, 0]), gravity=gravity, drag=1.7, staggerSeconds=0.08,
                     floor=None if floor is None else round(floor - off[1], 3), spin=[40, 420], lifetimeSeconds=list(life), fadeFraction=0.3, importance=7, **look)

    def threads(self, at, seconds, lines, palette=None, width=0.07, power=1.0, grow=0.08) -> None:
        """Taut lines of light: [(from, to)] pairs of points in the scene. They shoot across one after another and tremble."""
        p, T = self.palette(palette or self.pal), seconds
        for i, (a, b) in enumerate(lines):
            d = 0.03 * i
            self.add("bolt", self.time(at) + d, T - d, a, "thread", to=_round([y - x for x, y in zip(a, b)]), segments=4, roughness=0.004, branches=0, variants=2, restrikeRate=9, width=width * (1.6 if i % 3 == 0 else 1), haloWidth=7, haloOpacity=0.5 * power, color=p.core, haloColor=p.main, opacity=[[0, 0], [grow, 1], [T - d - 0.12, 0.85], [T - d, 0]], importance=6)

    def fireball(self, at, where, size=40, seconds=1.8, palette=None, smoke="#1C1050", rise=6, floor=None, power=1.0, rays=True, smoulder=True, haze=True) -> None:
        """A huge rolling explosion of painted fire: a white heart, billows that swell and tear open one behind another, curling tongues,
        and coloured smoke where it cools. The fire lights the ground under it. The rim cools first and heavy smoke, lit from inside, rolls up
        behind the last of the fire; `smoulder=False` leaves the smoke out for a quick, clean burst, `haze=False` the glow that
        hangs in the air after it."""
        p, T, t = self.palette(palette or "ember"), seconds, self.time(at)
        ramp = [mix(smoke, "#000000", 0.45), smoke, mix(p.dark, smoke, 0.25), p.main, mix(p.main, p.hot, 0.6), p.hot, "#FFFFFF"]
        flips = [self.flipbook("fire-puff", 1024, 4, 1.0, ramp, seed=q) for q in (3, 11)]
        S = size
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        up = [0, rise, 0]
        if smoulder:
            o = [o[0], o[1] + (S * 0.10 if floor is not None else 0), o[2]]
            heart = self.flipbook("fire-puff", 1024, 4, 1.0, [mix(p.dark, smoke, 0.5), p.dark, p.main, mix(p.main, p.hot, 0.45), p.hot, "#FFFFFF", "#FFFFFF"], seed=5)
            fume = self.flipbook("smoke-puff", 1024, 4, 1.0, [mix(smoke, "#000000", 0.72), mix(smoke, "#000000", 0.45), smoke, mix(smoke, p.dark, 0.6), p.main, p.hot], seed=7)
            for n, d, sz, sp, life, dl, art, z, y, lift, spin in (  # count, delay, size, speed, life, -, picture, toward the lens, height, rise, turning
                (12, 0.10, 0.62, 1.5, 1.25, 0, fume, -0.20, 0.10, 2.2, 22), (9, 0.22, 0.52, 1.0, 1.35, 0, fume, -0.10, 0.22, 3.0, 26),
                (12, 0.00, 0.52, 2.4, 0.52, 0, flips[0], 0.02, 0.05, 1.0, 40), (14, 0.05, 0.42, 1.8, 0.66, 0, flips[1], 0.10, 0.08, 1.4, 40), (9, 0.00, 0.66, 0.7, 0.80, 0, heart, 0.16, 0.10, 1.8, 30), (8, 0.24, 0.40, 0.9, 0.86, 0, heart, 0.22, 0.16, 2.6, 34)):
                self.add("burst", t + d, None, (w["binding"], (o[0], o[1] + S * y, o[2])), "smoke" if art == fume else "fire", asset=art, count=n, lifetimeSeconds=[T * life * 0.72, T * life], speed=[S * sp * 0.30, S * sp], spreadDegrees=[180, 80 if floor is not None else 180], drag=4.6, acceleration=[0, rise * lift, 0],
                         size=[[0, S * sz * 0.35], [0.12, S * sz * 0.9], [1, S * sz * (1.6 if art == fume else 1.25)]], rotationDegrees=[-24, 24] if art == fume else [-180, 180], rotationSpeed=[-spin, spin], opacity=1, color="#FFFFFF", brightness=(1.0 if art == fume else 1.35) * power, lightEmission=0.05 if art == fume else 0.42, lightInfluence=0, zOffset=round(min(20, S * abs(z)) * (1 if z > 0 else -1), 2), importance=8)
        for i, (n, d, sz, sp, life, dl, em) in enumerate(() if smoulder else ((9, 0.0, 0.80, 0.8, 0.66, 0, 1.0), (16, 0.02, 0.62, 1.8, 0.88, 1, 0.9), (22, 0.06, 0.50, 2.8, 1.0, 1, 0.8), (14, 0.18, 0.44, 1.7, 0.95, 0, 0.8), (10, 0.36, 0.38, 1.0, 0.9, 0, 0.75))):
            self.add("burst", t + d, None, (w["binding"], (o[0], o[1] + S * (0.02 + 0.03 * i), o[2])), "fire", asset=flips[i % 2], count=n, lifetimeSeconds=[T * life * 0.75, T * life], speed=[S * sp * 0.35, S * sp], spreadDegrees=[180, 180], drag=4.6, acceleration=up, size=[[0, S * sz * 0.35], [0.12, S * sz * 0.9], [1, S * sz * 1.35]], rotationDegrees=[-180, 180], rotationSpeed=[-34, 34], opacity=1, color="#FFFFFF", brightness=1.35 * power, lightEmission=em * 0.45, lightInfluence=0, zOffset=round((min(18, S * 0.22), 4, -2, min(12, S * 0.14), 2)[i], 2), importance=9 - i // 2)
        lit = T if haze else T * 0.4
        self.glow(at, lit * 0.75, where, S * 1.5, p.hot, 2.2 * power, 0.9, [[0, [S * 0.3] * 2, "expo-out"], [0.08, [S * 1.7] * 2], [lit * 0.75, [S * 1.1] * 2]], behind=3)
        self.glow(at, lit, where, S * 2.8, p.main, 0.8 * power, 0.7, behind=6)
        self.star(at, where, S * 1.3, 0.35, p, power=3)
        self.light(at, T, _up(where, S * 0.12), 9, 60, p.main, [[0, 0], [0.04, 12], [T * 0.5, 6], [T, 0]])
        if rays:
            self.rays(at, where, 34, S * 0.30, (S * 2, S * 6), (0.14, 0.34), p.hot)
        self.sparks(at, where, 130, (S * 0.6, S * 2.6), (0.5, 1.5), S * 0.018, [p.hot, p.main, "#FFFFFF"], 26)
        if floor is not None:
            self.pool(at, T, (o[0], floor, o[2]), S * 2.2, p, 1.6)

    # ==== powers people ask for by name =================================================================================
    def _aimed(self, a, b):
        """Rotation and length for something built along -Z that starts at `a` and ends at `b`."""
        d = [y - x for x, y in zip(a, b)]
        n = math.sqrt(sum(q * q for q in d)) or 1.0
        return (round(math.degrees(math.asin(max(-1, min(1, d[1] / n)))), 3), round(math.degrees(math.atan2(-d[0], -d[2])), 3), 0), n

    def _shell(self):
        """A tube along -Z, one stud long and one across, in three separate torn sheets: the body of a beam."""
        if not getattr(self, "_shell_art", None):
            import numpy as np
            from .sculpt import Model
            m = Model(5)
            for i in range(3):
                a = np.linspace(0, math.radians(150), 13) + i * math.radians(120)
                z = np.linspace(0, 1, 25)
                r = 0.5 * np.minimum(1, 0.35 + 2.6 * z) ** 0.6 * (1 + 0.05 * i)
                m.sheet(np.stack([np.stack([np.cos(q) * r, np.sin(q) * r, -z], 1) for q in a], 1), np.stack(np.meshgrid(-z * 2.0 + 0.33 * i, np.linspace(0.02, 0.98, 13), indexing="ij"), 2))
            self._shell_art = self.sculpt("beam-shell", m)
        return self._shell_art

    def ray(self, at, seconds, a, b, width=7, palette=None, power=1.0, charge=0.0, impact=True, twist=True, grow=0.10) -> None:
        """A great beam of energy from `a` to `b`: a blast from the hands, a dragon's breath, a laser. It shoots across in a few frames with
        an overshoot, streams, pulses and thins out at the end. White-hot core, torn sheets of light round it, two ropes winding along,
        light on everything it passes and a fountain of sparks where it lands. `charge` is how many seconds of gathering come before
        `at`. When `a` sits on a creature, such as `(head, (0, -5, -26))`, the beam follows the head and `b` only says how far it reaches."""
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        A, B = self.spot(a, t), self.spot(b, t)
        rot, L = self._aimed(A, B)
        rides = not isinstance(a[0], (int, float)) and (a if isinstance(a, str) else a[0]) in self._beasts
        o, turn = (a, (0, 0, 0)) if rides else (A, rot)
        W, out = width, min(0.28, T * 0.3)
        if charge > 0.05:
            c = t - charge
            self.pull(c, charge, o, W * 3.4, 90, p.hot, W * 0.10)
            self.glow(c, charge + 0.06, o, W * 3, p.main, 2.0, 0.95, [[0, [W * 0.2] * 2, "ease-in"], [charge * 0.85, [W * 2.8] * 2, "back-in"], [charge, [W * 1.0] * 2, "expo-out"], [charge + 0.06, [W * 5] * 2]])
            self.nucleus(c, charge, o, W * 0.26) if charge > 0.35 else None
            self.shake(c + charge * 0.4, 0.35 * power, charge * 0.6)
        thick = lambda k: [[0, [W * k * 0.3, W * k * 0.3, L * 0.02], "expo-out"], [grow, [W * k * 1.45, W * k * 1.45, L * 1.03], "ease-out"], [grow * 2.2, [W * k * 0.92, W * k * 0.92, L]], *[[round(grow * 2.2 + (T - out - grow * 2.2) * q, 3), [W * k * v, W * k * v, L], "ease-in-out"] for q, v in ((0.2, 1.10), (0.36, 0.95), (0.55, 1.14), (0.75, 0.98), (1.0, 1.16))], [T, [W * k * 0.02, W * k * 0.02, L]]]
        op = [[0, 0], [0.02, 1], [T - 0.05, 1], [T, 0]]
        shell = self._shell()
        for i, (k, ramp, br, speed, spin) in enumerate(((0.55, p.ramp, 0.9, 7.0, 200), (1.0, p.ramp, 0.6, 5.2, -150), (1.5, p.second, 0.85, 3.6, 110))):
            self.add("shape", t, T, o, "ray", asset=shell, skin=self.paint("torn-ribbon", 1024, list(ramp), seed=21 + i, cover=(0.85, 0.62, 0.42)[i], strands=(5, 9, 13)[i], hot=(1.0, 0.7, 0.4)[i]), blend="additive", material="Neon", rotation=list(turn), size=thick(k), spin=[[0, 40 * i, "linear"], [T, 40 * i + spin * T]], spinAxis=[0, 0, 1], scroll=[[0, [0, 0], "linear"], [T, [round(speed * T, 3), 0]]], opacity=op, brightness=[[0, br * 1.8 * power], [grow * 2, br * power], [T, br * 1.3 * power]], importance=10 - i, low=None if i < 2 else False)
        hub = o if rides else A
        end = (0, 0, -L) if rides else [y - x for x, y in zip(A, B)]
        self.add("bolt", t, T, hub, "ray-core", to=_round(end), segments=3, roughness=0.0, branches=0, variants=2, restrikeRate=0, width=[[0, 0], [grow, W * 0.42, "ease-out"], [grow * 2.2, W * 0.26], [T - out, W * 0.34, "ease-in"], [T, 0]], haloWidth=3.4, haloOpacity=0.55, color="#FFFFFF", haloColor=p.hot, reveal=[[0, 0], [grow, 1]], opacity=op, importance=10) if not rides else None
        for i in range(2):  # lightning that crawls along it
            self.add("bolt", t + 0.05, T - 0.08, hub, "ray-spark", to=_round(end), segments=40, roughness=0.05, branches=7, branchDepth=1, branchLength=0.08, branchAngleDegrees=60, strands=2, variants=8, restrikeRate=17 - 3 * i, width=W * 0.055, haloWidth=6, haloOpacity=0.5, color=mix(p.accent, "#FFFFFF", 0.5), haloColor=p.accent, opacity=op, importance=5, low=False) if not rides else None
        if twist:
            for i in range(2):
                band = self.asset("helix-band", turns=max(1.5, min(5, round(L / W / 5.5 * 2) / 2)), rise=1.0, width=0.018, uneven=1.2, leanDegrees=55)
                self.add("shape", t + 0.03, T - 0.03, (o[0], [x + y for x, y in zip(o[1], (0, 0, -L / 2))]) if rides and not isinstance(o, str) else (o, (0, 0, -L / 2)) if rides else _round([(x + y) / 2 for x, y in zip(A, B)]), "ray-rope", asset=band, material="Neon", blend="additive", rotation=[rot[0] + 90 if not rides else 90, turn[1], 0], color=(p.hot, mix(p.accent, "#FFFFFF", 0.3))[i],
                         size=[[0, [W * 0.4, L * 0.1, W * 0.4], "expo-out"], [grow * 1.4, [W * (1.7 + 0.35 * i), L, W * (1.7 + 0.35 * i)]], [T - out, [W * (1.45 + 0.3 * i), L, W * (1.45 + 0.3 * i)], "ease-in"], [T - 0.03, [W * 0.1, L, W * 0.1]]], spin=[[0, 180 * i, "linear"], [T, 180 * i + 900 * T]], opacity=op, brightness=2.2 * power, importance=6, low=None if i == 0 else False)
        self.star(t, hub, W * 5, 0.4, p, power=3)
        self.glow(t, T, hub, W * 3.6, p.main, 1.0 * power, 0.7, [[0, [W] * 2, "expo-out"], [0.08, [W * 5.5] * 2], [0.25, [W * 3.6] * 2], [T - out, [W * 4.2] * 2], [T, [W * 0.4] * 2]])
        self.add("card", t, 0.7, hub if rides else _round([x + (y - x) * 0.10 for x, y in zip(A, B)]), "ray-ring", asset=self.paint("spike-ring", 1024, p), rotation=[rot[0] + 90, rot[1], 0] if not rides else [90, 0, 0], size=[[0, [W] * 2, "expo-out"], [0.7, [W * 6.5] * 2]], opacity=[[0, 1], [0.12, 0.8], [0.45, 0]], brightness=1.7 * power, importance=7, flash=True)
        for q in (0.15, 0.5, 0.85):
            self.light(t, T, (o[0], [x + y for x, y in zip(o[1], (0, 0, -L * q))]) if rides and not isinstance(o, str) else (o, (0, 0, -L * q)) if rides else _round([x + (y - x) * q for x, y in zip(A, B)]), 5 * power, 60, p.main, [[0, 0], [grow, 6 * power, "ease-out"], [0.3, 3 * power], [T - out, 3.6 * power], [T, 0]])
        self.shake(t, 1.3 * power, 0.5)
        self.shake(t + 0.3, 0.55 * power, max(0.3, T))
        self.punch(t, 0.8 * power, 0.26, None if rides else A)
        if impact and not rides:
            C, back = B, [(x - y) / L for x, y in zip(A, B)]
            self.star(t + grow, C, W * 7, 0.5, p, power=3)
            self.glow(t + grow, T - grow + 0.25, C, W * 6, p.main, 2.0 * power, 0.95, [[0, [W * 2] * 2, "expo-out"], [0.10, [W * 9] * 2], [0.3, [W * 6] * 2], [T - grow, [W * 7] * 2], [T - grow + 0.25, [W * 12] * 2]])
            self.feathers(t + grow, C, W * 6, 0.7, 11, 330, p)
            for i in range(max(1, int((T - grow) / 0.22))):
                self.sparks(t + grow + 0.22 * i, C, 60, (W * 4, W * 14), (0.3, 0.9), W * 0.13, [*p.flecks, p.main], 40, direction=back, spread=(75, 75))
                if i % 2 == 0:
                    self.ring(t + grow + 0.22 * i, C, W * 5.5, 0.5, p, flat=False)
            if C[1] < W * 2:
                self.scar(t + grow, min(3.5, self.seconds - t - grow - 0.05), (C[0], 0, C[2]), W * 5, p)
                self.debris(t + grow, (C[0], 0, C[2]), 34, (0.5, W * 0.45), (30, 90), glow=0.8)
                self.dust(t + grow, (C[0], 0, C[2]), W * 2.4, 14, (20, 60), 1.4, p)

    def aura(self, at, seconds, where=(0, 0, 0), size=10, palette=None, power=1.0, bolts=True, burst=True) -> None:
        """Power blazing off a body: tall torn flames that leap up all round it, a white-hot rim, lightning that jumps, stones that lift,
        wind on the floor. It bursts out at `at` and beats like a heart. `size` is how tall the flames are; a person is 5 studs."""
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        put = lambda dx=0.0, dy=0.0, dz=0.0: (w["binding"], (o[0] + dx, o[1] + dy, o[2] + dz))
        beat = lambda lo, hi, k=1.0: [[0, lo * 1.6 * k, "expo-out"], [0.12, hi * 1.35 * k], [0.3, lo * k], *[[round(0.3 + (T - 0.5) * q, 3), (hi if j % 2 == 0 else lo) * k, "ease-in-out"] for j, q in enumerate((0.14, 0.3, 0.45, 0.6, 0.74, 0.88))], [T, 0]] if T > 0.7 else [[0, lo * 1.6 * k, "expo-out"], [T * 0.2, hi * 1.35 * k], [T * 0.6, lo * k], [T, 0]]  # a short flare has no time to beat
        for j, (ramp, k, box, rate, z, br) in enumerate(((p.second, 1.30, 0.36, 20, -2.6, 0.9), (p.ramp, 1.0, 0.30, 34, -1.8, 1.05), (["#000000", p.main, p.hot, p.hot, "#FFFFFF"], 0.60, 0.20, 12, 1.4, 0.7))):
            for v in range(2):
                art = self.paint("flame-feather", 512, list(ramp), seed=31 + v + 2 * j, bend=(0.22, -0.22)[v], width=0.26, torn=0.7)
                self.add("stream", t, T, put(0, size * 0.30 * k), "aura-flame", asset=art, rate=[[0, rate * 1.8], [min(0.25, T * 0.3), rate / 1.6], [max(T - 0.3, T * 0.6), rate / 1.6], [T, 0]], lifetimeSeconds=[0.26, 0.52], speed=[size * 0.7, size * 1.5], spreadDegrees=[7, 7], size=[[0, size * 0.45 * k], [0.3, size * 0.95 * k], [1, size * 0.55 * k]], opacity=[[0, 0], [0.12, 0.95], [0.6, 0.8], [1, 0]], rotationDegrees=[-9, 9], color="#FFFFFF", brightness=br * power, lightEmission=1, lightInfluence=0, zOffset=z, emitter={"shape": "Box", "size": _round((size * box, 0.4, size * box))}, importance=9 - j, low=None if j == 1 and v == 0 else False)
        self.glow(t, T, put(0, size * 0.36), size * 2.2, p.main, 0.7 * power, 0.6, [[q[0], [q[1] * size * 1.6, q[1] * size * 2.2], *q[2:]] for q in beat(0.85, 1.1)], behind=2.5)
        self.light(t, T, put(0, size * 0.35), 7, 50, p.main, beat(4, 7.5, power))
        self.pool(t, T, put(0, 0.05), size * 3.4, p, 1.5 * power)
        self.embers(t, T, put(0, 0.2), 46, (size * 1.5, 0.5, size * 1.5), size * 0.030, rise=size * 1.6)
        self.floaters(t + 0.05, T - 0.1, put(), size * 1.15, size * 0.7, 22, (size * 0.02, size * 0.11), 0.5) if T > 0.8 else None
        x = 0.1
        while x < T - 0.35:  # gusts that race out over the floor
            self.ring(t + x, put(0, 0.12), size * 4.6, 0.6, p, "dash-ring", 1.1)
            x += 0.55
        if bolts:
            self.bolts(t + 0.05, T - 0.1, put(0, size * 0.32), size * 1.15, 4, p, rate=11, fat=0.7)
        if burst:
            self.star(t, put(0, size * 0.32), size * 2.6, 0.4, p)
            self.ring(t, put(0, 0.2), size * 9, 0.7, p, "spike-ring", 2.0)
            self.rays(t, put(0, size * 0.3), 30, size * 0.5, (size * 4, size * 11), color=p.hot)
            self.dust(t, put(), size * 0.8, 12, (18, 46), 1.1, p)
            self.shake(t, 0.9 * power, 0.5)
        self.shake(t + 0.4, 0.22 * power, T)

    def strike(self, at, where, height=95, power=1.0, palette=None, size=26, hits=3, lean=(8, -10), crack=True, haze=1.0) -> None:
        """Lightning from the sky: a thin leader feels its way down, then the bolt lands three or four times within a third of a second,
        fatter each time, with a white flash, a burst of light on the ground, sparks, thrown stones and burning cracks. `haze` = how much of its light fills the air (0.3 when it is one of many in the same moment)."""
        p, t = self.palette(palette or self.pal), self.time(at)
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        top = (w["binding"], (o[0] + lean[0], o[1] + height, o[2] + lean[1]))
        to = [-lean[0], -height, -lean[1]]
        if t > 0.16:
            self.add("bolt", t - 0.16, 0.16, top, "leader", to=to, segments=30, roughness=0.16, branches=8, branchDepth=1, branchLength=0.22, branchAngleDegrees=38, strands=1, variants=3, restrikeRate=0, width=0.35 * power, haloWidth=6, haloOpacity=0.5, color=p.hot, haloColor=p.main, reveal=[[0, 0, "ease-in"], [0.16, 1]], opacity=0.8, importance=5)
        for i in range(hits):
            d, T = (0.0, 0.09, 0.20, 0.34, 0.5)[min(i, 4)], 0.13 + 0.09 * (i == hits - 1)
            k = power * (1.0 + 0.45 * i)
            self.add("bolt", t + d, T, top, "strike", to=to, segments=34, roughness=0.17, branches=10, branchDepth=2, branchLength=0.26, branchAngleDegrees=44, strands=2, variants=4, restrikeRate=0 if i else 24, width=[[0, 2.3 * k], [T, 0.5 * k]], haloWidth=7, haloOpacity=0.75, color="#FFFFFF", haloColor=p.main if i % 2 == 0 else p.accent, opacity=[[0, 1], [T * 0.6, 1], [T, 0]], importance=10, flash=True)
            self.star(t + d, _up(where, 1.5), size * (0.8 + 0.4 * i) * (0.6 + 0.4 * haze), 0.24, p, power=3)
            self.shake(t + d, 0.8 * k, 0.4)
        self.flash(t, 0.5 * power * haze, 0.2, mix(p.hot, "#FFFFFF", 0.5), veil=0.3)
        self.light(t, 0.75, _up(where, 4), 14, 60, p.hot, [[q, v * (0.4 + 0.6 * haze)] for q, v in ((0, 14 * power), (0.07, 4), (0.09, 13 * power), (0.18, 5), (0.20, 15 * power), (0.75, 0))])
        self.glow(t, 0.46, _up(where, 2), size * 2, p.main, 1.0 * power * haze, 0.55, [[0, [size] * 2, "expo-out"], [0.08, [size * 2.6] * 2], [0.24, [size * 2.4] * 2, "ease-in"], [0.46, [size * 1.2] * 2]])
        self.ring(t + 0.02, _up(where, 0.15), size * 3.4, 0.7, p, "spike-ring")
        self.rays(t, _up(where, 1), int(36 * power), size * 0.3, (size * 2, size * 6), color=p.hot)
        self.sparks(t, _up(where, 0.6), int(110 * power), (size * 0.8, size * 3.2), (0.4, 1.3), size * 0.03, [*p.flecks, p.main], 46)
        if crack:
            self.scar(t + 0.02, min(3.0, max(0.4, self.seconds - t - 0.05)), where, size * 1.5, p)
            self.debris(t, where, 30, (0.4, size * 0.12), (size, size * 3), glow=0.7)
            self.dust(t + 0.04, where, size * 0.5, 12, (size * 0.6, size * 1.6), 1.2, p)

    def meteor(self, at, where, start=(-80, 150, -150), size=26, seconds=1.1, palette=None, lens=None, power=1.0, hit=True) -> None:
        """A burning mountain falls out of the sky and lands at `at`: it leaves the clouds small, grows, speeds up, trails a storm of fire
        and smoke, and ends in a rolling explosion, a crater and stones of every size. `seconds` is how long it is on its way."""
        p, t, T = self.palette(palette or "ember"), self.time(at), min(seconds, self.time(at) - 1e-3)
        g, b = t - T, self.spot(where, at)
        d = [x - y for x, y in zip(b, start)]
        n = self._name("meteor")
        self.point(n, start, kind="prop")
        rock = self.asset("crag", seed=6, lumps=11, tall=0.95)
        blocky = self.style_name == "voxel"   # lines of light round every small cube are only noise: there glowing blocks break through dark ones
        self.add("shape", g, T, n, f"{n}-rock", asset=rock, material="Basalt", color=mix("#4A3A34", p.dark, 0.2) if blocky else mix(p.rock[2], "#000000", 0.35), size=[[0, size * 0.55, "ease-in"], [T, size]], opacity=[[0, 0], [min(0.1, T * 0.15), 1], [T, 1]], spin=[[0, 0, "ease-in"], [T, 260]], spinAxis=[0.6, 0.3, 0.7], **({} if blocky else {"edgeGlow": [[0, 1.5], [T, 5]], "edgeColor": p.hot, "edgeWidth": round(size * 0.012, 3)}), importance=10)
        if blocky:
            for i, (tone, k) in enumerate(((p.main, 0.97), (p.hot, 0.90))):
                self.add("shape", g, T, n, f"{n}-heat", asset=rock, material="Neon", color=tone, rotation=[70 + 60 * i, 40, 110 * i], size=[[0, size * 0.55 * k, "ease-in"], [T, size * k]], spin=[[0, 0, "ease-in"], [T, 260]], spinAxis=[0.6, 0.3, 0.7], importance=9)
        self.add("path", g, T, n, f"{n}-path", keys=[[0, [0, 0, 0], "ease-in"], [T, _round(d)]], face=False, importance=10)
        ramp = [mix("#1C1050", "#000000", 0.45), mix(p.dark, "#1C1050", 0.6), p.dark, p.main, mix(p.main, p.hot, 0.6), p.hot, "#FFFFFF"]
        fire = self.flipbook("fire-puff", 1024, 4, 0.7, ramp, seed=5)
        for k, r, life, z in ((1.5, 46, (0.30, 0.55), 1), (1.0, 60, (0.45, 0.85), -1)):
            self.add("stream", g, T, n, f"{n}-fire", asset=fire, rate=[[0, r * 0.6], [T, r * 1.4]], lifetimeSeconds=list(life), speed=[1, size * 0.5], spreadDegrees=[180, 180], size=[[0, size * k * 1.0], [0.3, size * k * 1.25], [1, size * k * 0.6]], rotationDegrees=[-180, 180], rotationSpeed=[-60, 60], opacity=1, color="#FFFFFF", brightness=1.5 * power, lightEmission=0.5, lightInfluence=0, zOffset=z, space="world", importance=9)
        self.add("stream", g, T, n, f"{n}-cloak", asset=fire, rate=[[0, 30], [T, 46]], lifetimeSeconds=[0.22, 0.42], speed=[1, size * 0.35], spreadDegrees=[180, 180], size=[[0, size * 1.2], [0.4, size * 1.75], [1, size * 1.1]], rotationDegrees=[-180, 180], rotationSpeed=[-90, 90], opacity=0.92, color="#FFFFFF", brightness=1.6 * power, lightEmission=0.6, lightInfluence=0, zOffset=size * 0.2, space="local", importance=9)
        self.add("stream", g, T, n, f"{n}-sparks", asset=self.streak_art, rate=[[0, 60], [T, 200]], lifetimeSeconds=[0.4, 1.0], speed=[size * 0.4, size * 2], spreadDegrees=[180, 180], acceleration=[0, -18, 0], drag=0.6, size=[[0, size * 0.05], [0.3, size * 0.09], [1, 0]], squash=2.4, orientation="VelocityParallel", color=[[0, "#FFFFFF"], [0.3, p.hot], [1, p.main]], opacity=[[0, 1], [0.7, 0.8], [1, 0]], brightness=3, lightEmission=1, lightInfluence=0, space="world", importance=6)
        self.glow(g, T, n, size * 4, p.main, 1.8 * power, 0.95, [[0, [size * 2.2] * 2, "ease-in"], [T, [size * 5.5] * 2]], behind=3)
        self.star(g, n, size * 3, 0.5, p)
        self.light(g, T, n, 8, 60, p.main, [[0, 3], [T, 12]])
        self.shake(g + T * 0.35, 0.5 * power, T * 0.65)
        if hit:
            c = (b[0], b[1] + size * 0.4, b[2])
            self.impact_frame(t, 0.07)
            self.flash(t + 0.05, 0.9 * power, 0.26, mix(p.hot, "#FFFFFF", 0.5), veil=0.3)
            self.fireball(t + 0.02, c, size * 2.6, 2.1, p, floor=b[1])
            self.blast(t, c, size * 2.0, p, b[1], power, lens=lens)
            self.crater_pit(t + 0.02, b, size * 1.5)
            self.upheaval(t + 0.04, b, size * 4.0)
            self.embers(t + 0.5, max(0.5, self.seconds - t - 0.55), b, 60, (size * 5, 1, size * 5))

    def geyser(self, at, where, height=60, width=12, seconds=2.4, power=1.0, palette=None, tint="#E4F7FF") -> None:
        """A pillar of water that shoots up out of the sea or the ground, stands there roaring and twisting, opens at the top into a torn
        crown and comes down again as heavy rain. For waterspouts, water walls (several side by side), a water punch, a burst pipe."""
        p, t, T = self.palette(palette or self.pal), self.time(at), min(seconds, self.seconds - self.time(at) - 0.02)
        up, hold = min(0.26, T * 0.16), T * 0.62
        turn = self.rng.uniform(0, 360)
        self.splash(t, where, width * 3.0, height * 0.17, min(1.2, T * 0.6), power, sheets=2, drops=50, tint=tint)
        rise = lambda w, h: [[0, [w * 0.45, h * 0.05, w * 0.45], "expo-out"], [up, [w * 1.18, h * 2.10, w * 1.18], "ease-in-out"], [up + 0.16, [w * 0.90, h * 1.92, w * 0.90], "ease-in-out"], *[[round(up + 0.16 + (hold - up - 0.16) * i / 4, 3), [w * k, h * j, w * k], "ease-in-out"] for i, k, j in ((1, 1.06, 2.02), (2, 0.95, 1.95), (3, 1.04, 2.00))],
                             [hold, [w * 0.98, h * 1.94, w * 0.98], "ease-in"], [T, [w * 1.35, h * 1.5, w * 1.35]]]
        for i, (k, tall, twist, speed) in enumerate(((0.92, 1.0, 1.0, 210), (0.62, 1.10, -1.0, -260))):  # an outer wall with gaps and a second one seen through them
            self.add("shape", t + 0.02 * i, T - 0.02 * i, _up(where, -0.6), "geyser", asset=self.asset("flare-ring", base=(0.62, 0.8)[i], curve=2.2, uneven=(0.30, 0.45)[i], tiles=1, around=72), skin=self.paint("water-fall", 1024, self._deep(p), seed=5 + 6 * i, torn=(0.42, 0.05)[i], lean=twist), blend="alpha", material="Neon", color=tint, rotation=[0, round(turn + 90 * i, 1), 0],
                     size=[[min(q[0], T - 0.02 * i), *q[1:]] for q in rise(width * k, height * tall)], spin=[[0, 0, "linear"], [T - 0.02 * i, round(speed * T)]], move=[[0, [0, 0, 0], "linear"], [hold, [0, 0, 0], "ease-in"], [T - 0.02 * i, [0, round(-height * 1.05, 3), 0]]], scroll=[[0, [0, 0], "linear"], [T - 0.02 * i, [0, round(1.5 * T, 3)]]], opacity=[[0, 1], [T * 0.92, 1], [T - 0.02 * i, 0]], brightness=1.05 * power, importance=8 - i, low=None if i == 0 else False)
        gusts = max(2, min(6, round((hold - up) / 0.36)))
        for i in range(gusts):  # bursts of water racing up the outside, one after another: this is what makes it roar
            d, L, k = up * 0.4 + (hold - up * 0.4) * i / gusts, 0.62 + 0.05 * (i % 3), 1 + 0.16 * (i % 2)
            L = min(L, T - d - 0.05)
            self.add("shape", t + d, L, _up(where, -0.6), "gust", asset=self.asset("flare-ring", base=(0.72, 0.58)[i % 2], curve=1.6, uneven=0.9, tiles=1, around=72), skin=self.paint("water-gust", 1024, seed=3 + 4 * (i % 2), jag=0.9, torn=0.6), blend="alpha", material="Neon", color=tint, rotation=[self.rng.uniform(-6, 6), round(turn + 137 * i, 1), self.rng.uniform(-6, 6)],
                     size=[[0, [width * 1.15 * k, height * 0.16, width * 1.15 * k], "ease-out"], [L * 0.35, [width * 1.22 * k, height * 0.62, width * 1.22 * k], "ease-out"], [L, [width * 1.75 * k, height * 0.40, width * 1.75 * k]]], move=[[0, [0, 0, 0], "ease-out"], [L, [0, height * (0.70 + 0.05 * (i % 2)), 0]]], spin=[[0, 0, "linear"], [L, 150 if i % 2 else -170]], opacity=[[0, 0], [0.05, 1], [L * 0.7, 0.95], [L, 0]], brightness=power, importance=5, low=False)
        top = lambda y: _up(where, height * y)
        for i, (w, h, y) in enumerate(((2.9, 0.40, 0.70), (1.8, 0.52, 0.80))):  # the head of the pillar breaks open and falls over
            d = up * 0.55 + 0.05 * i
            L = T * 0.94 - d
            self.add("shape", t + d, L, top(y), "plume", asset=self.asset("flare-ring", base=0.24, curve=(1.5, 1.9)[i], uneven=0.9, tiles=(2, 1)[i], around=72), skin=self.paint("water-gust", 1024, seed=3 + 4 * i, jag=0.8), blend="alpha", material="Neon", color=tint, rotation=[self.rng.uniform(-7, 7), round(turn + 200 * i, 1), self.rng.uniform(-7, 7)],
                     size=[[0, [width * 0.7, height * 0.05, width * 0.7], "expo-out"], [0.20, [width * w * 0.86, height * h * 2.1, width * w * 0.86], "ease-out"], [hold * 0.6, [width * w * 1.05, height * h * 1.75, width * w * 1.05], "ease-in-out"], [hold, [width * w * 1.18, height * h * 1.6, width * w * 1.18], "ease-in"], [L, [width * w * 1.7, height * h * 0.5, width * w * 1.7]]],
                     move=[[0, [0, -height * 0.45, 0], "expo-out"], [0.20, [0, height * 0.05, 0], "ease-in-out"], [hold, [0, 0, 0], "ease-in"], [L, [0, -height * 0.66, 0]]], spin=[[0, 0, "linear"], [L, (70, -90)[i]]], opacity=[[0, 1], [L * 0.9, 0.95], [L, 0]], brightness=power, importance=7 - i, low=False if i else None)
        for name, rate, big, thin, sp in (("rain", 46, 0.15 * width, 2.0, (0.35, 0.95)), ("fine-rain", 130, 0.065 * width, 3.0, (0.5, 1.4))):
            self.add("stream", t + up * 0.7, T * 0.80, top(0.86), name, asset=self.streak_art, rate=[[0, rate * 2.2], [T * 0.15, rate], [T * 0.6, rate], [T * 0.80, rate * 0.3]], lifetimeSeconds=[0.9, 1.5], speed=[round(height * q, 1) for q in sp], spreadDegrees=[62, 62], drag=0.9, acceleration=[0, -height * 1.9, 0], size=[[0, 0.5 * big], [0.3, 1.15 * big], [1, 0.3 * big]], squash=thin, orientation="VelocityParallel",
                     opacity=[[0, 1], [0.75, 0.85], [1, 0]], color=[[0, "#FFFFFF"], [0.5, p.hot], [1, p.main]], brightness=1.7 * power, lightEmission=0.8, lightInfluence=0.1, emitter={"shape": "Cylinder", "size": [width * 0.9, 1, width * 0.9]}, importance=5)
        fog = self.paint("torn-fog", 512, ["#000000", "#3FA8DC", "#B4EEFF", "#FFFFFF"], seed=31, cover=0.5)
        for name, y, k, push in (("foot-spray", 0.03, 2.2, 1.0), ("head-spray", 0.86, 1.6, 0.6)):
            self.add("stream", t + up * 0.5, T * 0.8, top(y), name, asset=fog, rate=[[0, 26], [T * 0.2, 13], [T * 0.8, 5]], lifetimeSeconds=[0.7, 1.3], speed=[width * 0.6 * push, width * 2.0 * push], spreadDegrees=[80, 80], drag=1.6, acceleration=[0, -height * 0.10, 0], size=[[0, width * 0.3], [0.4, width * 0.8 * k], [1, width * 1.15 * k]], rotationDegrees=[-180, 180], rotationSpeed=[-40, 40], opacity=[[0, 0], [0.12, 0.42], [0.5, 0.24], [1, 0]], color="#FFFFFF", lightEmission=0.8, lightInfluence=0, brightness=1.15 * power, importance=4)
        self.glow(t, T, top(0.45), width * 3, p.main, 0.55 * power, 0.5, [[0, [width] * 2, "expo-out"], [up, [width * 4.5, height * 0.9]], [hold, [width * 4.7, height * 0.9]], [T, [width * 6, height * 0.4]]], behind=5)
        self.light(t, T, top(0.12), 6, height * 1.1, p.hot, [[0, 0], [up, 5 * power], [hold, 4 * power], [T, 0]])
        self.ripple(t + 0.1, where, width * 8, max(1.2, T), min(2.0, height * 0.02), 3, p)
        if self.seconds - t - T * 0.86 > 0.5:  # it comes down as one heavy slap
            self.splash(t + T * 0.86, where, width * 3.6, height * 0.13, min(1.3, self.seconds - t - T * 0.86 - 0.03), power, sheets=1, drops=40, tint=tint)
        self.shake(t, 0.8 * power, 0.5)
        self.shake(t + 0.4, 0.25 * power, hold)

    def tornado(self, at, seconds, where, height=70, radius=22, palette=None, power=1.0, rocks=60, path=None) -> None:
        """A roaring funnel: torn sheets of wind stacked from a narrow foot to a wide mouth, each turning at its own speed while the whole
        thing bends and staggers, with stones caught in it, lightning inside and a skirt of dust. `path` moves it: [(seconds, (x, y, z), ease)]."""
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        r = stream(self.seed, "tornado", str(t))
        n = self._name("tornado")
        self.point(n, self.spot(where, at), kind="prop")
        keys = path or [(0, (0, 0, 0)), (T * 0.3, (radius * 0.4, 0, -radius * 0.3), "ease-in-out"), (T * 0.65, (-radius * 0.5, 0, radius * 0.2), "ease-in-out"), (T, (radius * 0.2, 0, 0))]
        self.add("path", t, T, n, f"{n}-path", keys=[[q[0], _round(q[1]), *q[2:]] for q in keys], face=False, importance=10)
        rows, up = 6, min(0.6, T * 0.3)
        for i in range(rows):
            q = i / (rows - 1)
            y, tall, wide = height * (0.0 + 0.72 * q), height * (0.56 + 0.16 * q), radius * (0.34 + 1.30 * q ** 1.5)
            for j, (ramp, k, cover, br) in enumerate(((p.ramp, 1.0, 0.62, 1.15), (p.second if i % 2 else p.ramp, 1.22, 0.40, 0.8))):
                a = self.asset("flare-ring", base=round(0.58 + 0.10 * (i % 2), 2), curve=1.3, uneven=0.5, tiles=2, around=72)
                sp = (620 - 330 * q) * (1 if j == 0 else 0.7) * r.uniform(0.9, 1.1)
                sway = [[0, [0, 0, 0]], *[[round(T * k_ / 5, 3), _round((math.sin(k_ * 2.1 + i * 0.7) * radius * 0.16 * q, 0, math.cos(k_ * 1.7 + i * 0.7) * radius * 0.16 * q)), "ease-in-out"] for k_ in range(1, 5)], [T, [0, 0, 0]]]
                self.add("shape", t + 0.03 * i, T - 0.03 * i, (n, (0, y, 0)), "tornado", asset=a, skin=self.paint("torn-ribbon", 1024, list(ramp), seed=41 + i % 3 + 3 * j, cover=cover, strands=10 + 3 * j, hot=0.35), blend="additive", material="Neon", rotation=[r.uniform(-5, 5), 60 * i, r.uniform(-5, 5)], move=sway,
                         size=[[0, [wide * 0.4, tall * 0.1, wide * 0.4], "back-out"], [up, [wide * 2 * k, tall, wide * 2 * k]], [T * 0.6, [wide * 2.15 * k, tall, wide * 2.15 * k], "ease-in-out"], [T - 0.3 - 0.03 * i, [wide * 2.0 * k, tall, wide * 2.0 * k], "ease-in"], [T - 0.03 * i, [wide * 3.4 * k, tall * 0.3, wide * 3.4 * k]]], spin=[[0, 0, "linear"], [T, round(sp * T)]], opacity=[[0, 0], [up * 0.5, 0.95], [T - 0.35, 0.9], [T - 0.03 * i, 0]], brightness=br * power, importance=8 - j, low=None if j == 0 and i % 2 == 0 else False)
        for j, (k, count, a, b, y) in enumerate(((1.25, rocks, 0.02, 0.07, 0.18), (1.6, rocks // 2, 0.05, 0.13, 0.42), (2.0, max(4, rocks // 6), 0.12, 0.26, 0.62))):
            self.add("orbit", t + 0.1, T - 0.1, (n, (0, height * y, 0)), "caught", asset=self.asset("boulder", seed=5 + 4 * j), variants=[self.asset("broken-slab", thickness=0.34, length=0.9, cuts=6)], material="Slate", count=max(3, min(80, int(count))), radiusRange=[radius * 0.4 * k, radius * 0.85 * k], heightJitter=height * 0.20, sizeRange=[radius * a, radius * b], groundDrop=-height * y, groundSpread=radius * 0.8, delayRange=[0, T * 0.3], lift=[[0, 0, "ease-out"], [min(1.2, T * 0.5), 1], [T - 0.1, 1]], radius=[[0, 1.3], [T * 0.7, 0.95], [T - 0.1, 2.6]], angle=[[0, 0, "linear"], [T - 0.1, round((330 - 70 * j) * T)]], tumble=[60, 400], tint=list(p.rock), opacity=[[0, 1], [T - 0.3, 1], [T - 0.1, 0]], importance=6, low=False if j == 1 else None, edgeGlow=0.4, edgeColor=p.main, edgeWidth=0.06)
        self.bolts(t + up, T - up - 0.2, (n, (0, height * 0.45, 0)), radius * 2.2, 5, p, rate=9)
        self.glow(t, T, (n, (0, height * 0.35, 0)), radius * 3, p.main, 0.8 * power, 0.6, [[0, [radius] * 2, "ease-out"], [up, [radius * 3.2, height * 1.1]], [T - 0.3, [radius * 3.4, height * 1.15]], [T, [radius * 5, height * 0.4]]], behind=6)
        self.light(t, T, (n, (0, 6, 0)), 7, 60, p.main, [[0, 0], [up, 8 * power], [T - 0.3, 7 * power], [T, 0]])
        self.pool(t, T, (n, (0, 0.1, 0)), radius * 4, p, 1.3 * power)
        x = 0.05
        while x < T - 0.5:
            self.dust(t + x, (n, (0, 0.3, 0)), radius * 0.7, 9, (radius * 0.7, radius * 1.8), 1.1, p)
            x += 0.4
        self.shake(t, 0.7 * power, 0.5)
        self.shake(t + 0.4, 0.4 * power, T)

    # ==== big moments =================================================================================================
    def blast(self, at, where, size=50, palette=None, floor=0.0, power=1.0, ring=True, debris=True, star=True, flash=True, lens=None) -> None:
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
            self.debris_storm(t + 0.01, ground, s, power * (debris if not isinstance(debris, bool) else 1.0), floor, lens=lens)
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
        A = self.asset
        for j, (arts, n, (r0, r1), (a, b), sp, tum, glo) in enumerate((  # stone in every size: a few torn-out crags, rocks, floor plates, rubble, grit
                ([A("crag", seed=2), A("crag", seed=6, lumps=5, tall=0.7), A("crag", seed=11, lumps=9, tall=1.25)], 12, (1.9, 3.3), (0.22, 0.62), 40, (8, 50), 0.35), ([A("boulder", seed=5), A("boulder", seed=9, planes=10, tall=0.6), A("boulder", seed=14, planes=20, tall=1.3)], 40, (1.6, 4.2), (0.08, 0.26), 56, (20, 160), 0.3),
                ([A("broken-slab", thickness=0.22, length=1.3, cuts=8), A("broken-slab", thickness=0.34, length=0.9, cuts=6)], 40, (1.8, 4.4), (0.08, 0.32), 50, (30, 200), 0.3), ([A("boulder", seed=21, planes=9, tall=3.0), A("boulder", seed=5)], 72, (1.4, 4.8), (0.03, 0.09), 74, (60, 400), 0.0), ([A("boulder", seed=9, planes=10, tall=0.6)], 80, (1.2, 4.6), (0.012, 0.035), 96, (90, 600), 0.0))):
            n = max(0, min(80, round(n * rocks / 34)))
            if n:
                self.add("orbit", t + 0.04 * j, T - 0.04 * j, where, "captured", asset=arts[0], variants=arts[1:], material="Slate", count=n, radiusRange=[R * r0, R * r1], heightJitter=R * (0.75 + 0.12 * j), sizeRange=[R * a, R * b], rotation=[tilt[0], 0, tilt[1]], groundDrop=-R * 2.2, groundSpread=R * 2.4, lift=[[0, 0], [open * (2.8 - 0.25 * j), 1, "ease-out"], [T - 0.04 * j, 1]],
                         radius=[[0, 1.5], [open * 2, 1.15], [c, 0.85, "ease-in"], [T - 0.04 * j, 0.04]], angle=[[0, 0, "ease-in"], [c, round(sp * c, 1), "ease-in"], [T - 0.04 * j, round(sp * c + 300, 1)]], tumble=list(tum), tint=list(p.rock), delayRange=[0, 0.5], vanishRadius=R * 0.7, importance=7 if j < 3 else 5, low=False if j > 2 else None,
                         **({"edgeGlow": [[0, 0.2 * glo], [c, 1.0 * glo, "ease-in"], [T - 0.04 * j, 6 * glo]], "edgeColor": p.main, "edgeWidth": 0.06} if glo else {}))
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
        shots = [self._framed(q) if q.places else q for q in sorted(self.shots, key=lambda q: (q.t, q.cut))]
        for i, (a, b) in enumerate(zip(shots, shots[1:])):
            if b.cut and not a.cut and b.t - a.t < 0.02:  # the end of one view and the cut to the next, written at the same second
                shots[i] = replace_shot(a, t=max(shots[i - 1].t + 0.01 if i else 0.0, b.t - 0.034))
            elif a.cut and not b.cut and b.t - a.t < 0.16 and math.dist(a.eye, b.eye) > 8:
                raise FlameError(f"The camera would race {math.dist(a.eye, b.eye):.0f} studs in {b.t - a.t:.2f} s: right after the cut at {a.t:g} s stands a shot at {b.t:g} s from another place.", "camera-race", fix=f"The shot at {b.t:g} s belongs before the cut (give it an earlier second) or is a rest of an older plan (take it out).")
        if shots[0].t > 0:
            shots.insert(0, replace_shot(shots[0], t=0.0, cut=False))
        keys = []
        for i, q in enumerate(shots):
            nxt = shots[i + 1] if i + 1 < len(shots) else None
            keys.append([q.t, q, nxt.ease if nxt and not nxt.cut else "constant" if nxt else "ease-out"])  # before a cut it holds: one that glides on would fly past everything in the last picture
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

    def _free_view(self) -> None:
        """Ground that rears up may stand round what happens, never before the lens: teeth and plates that would come within a few studs of the camera are left out or stop short of it. In a game of blocks they are lower, and plain: a glowing edge on every cube hides everything else."""
        blocky = self.style_name == "voxel"
        cam, away = next((l for l in self.layers if l["id"] == "camera"), None), []
        for l in self.layers:
            tooth = re.match(r"tooth(?:-\d+)?$", l["id"])
            if l["kind"] != "shape" or not (tooth or re.match(r"upheaval(?:-\d+)?$", l["id"])) or not _is_track(l["size"]):
                continue
            if blocky:
                for k in ("edgeGlow", "edgeColor", "edgeWidth"):
                    l.pop(k, None)
                l["size"] = [[k[0], _round([k[1][0] * (0.7 if tooth else 1), k[1][1] * 0.45, k[1][2] * (0.7 if tooth else 1)]), *k[2:]] for k in l["size"]]
            if not cam or l["binding"] != "root":
                continue
            t0, o, L = self.time(l["startMarker"]) + l.get("offsetSeconds", 0), l.get("offset", [0, 0, 0]), l["durationSeconds"]
            eyes = [_value(cam["position"], 0, t0 + L * i / 16) for i in range(17)]
            near, wide = min(math.hypot(e[0] - o[0], e[2] - o[2]) for e in eyes), max(max(k[1][0], k[1][2]) for k in l["size"])
            tall = max(k[1][1] for k in l["size"])
            if tooth and near < tall * 0.8 + 3:
                away.append(l)
            elif not tooth and near < wide * 0.5 + 4 and min(e[1] for e in eyes) < o[1] + tall + 3:
                top = 2 * (near - 5)
                if top < wide * 0.3:
                    away.append(l)
                else:
                    l["size"] = [[k[0], _round([k[1][0] * top / wide, k[1][1], k[1][2] * top / wide]), *k[2:]] for k in l["size"]]
        self.layers = [l for l in self.layers if not any(l is q for q in away)]

    def _dry_lens(self):
        """A crown of water that spreads over the camera fills the picture with white holes, so it stops a few studs short of it."""
        cam = next((l for l in self.layers if l["id"] == "camera"), None)
        if not cam:
            return
        for l in self.layers:
            if l["kind"] != "shape" or l["binding"] != "root" or not l["id"].startswith("crown") or not _is_track(l["size"]):
                continue
            t0, o, L = self.time(l["startMarker"]) + l.get("startOffsetSeconds", 0), l.get("offset", [0, 0, 0]), l["durationSeconds"]
            near = math.inf
            for i in range(25):
                e, s = _value(cam["position"], 0, t0 + L * i / 24), _value(l["size"], 0, L * i / 24)
                if e[1] < o[1] + s[1] * 0.82 + 2:
                    near = min(near, math.hypot(e[0] - o[0], e[2] - o[2]))
            widest = max(k[1][0] for k in l["size"])
            top = max(widest * 0.3, 2 * (near - 10))
            if widest > top:  # squeeze only what would reach the camera, and keep the order of the keys
                knee = top * 0.7
                fit = lambda w: w if w <= knee else knee + (top - knee) * (w - knee) / (widest - knee)
                l["size"] = [[k[0], _round([fit(k[1][0]), k[1][1], fit(k[1][2])]), *k[2:]] for k in l["size"]]

    def _cut_wakes(self) -> None:
        """A blade leaves its trail only while it strikes. Taking it back for the next blow is no blow. A blade of an element throws a body of that element along the very
        arc its tip runs in the clip, so it is a crescent at any frame rate."""
        blows = sorted(set(getattr(self, "_blows", [])))
        for lid in self.__dict__.pop("_wakes", []) if blows else []:
            i = next(j for j, q in enumerate(self.layers) if q["id"] == lid)
            l = self.layers.pop(i)
            t0 = self.time(l["startMarker"]) + l.get("offsetSeconds", 0)
            stop = t0 + l["durationSeconds"]
            for n, t in enumerate(b for b in blows if t0 <= b - 0.07 and b + 0.05 < stop):
                self.layers.insert(i + n, {**l, "id": f"{lid}-{n + 1}" if n else lid, "startMarker": "start", "offsetSeconds": round(t - 0.07, 3), "durationSeconds": round(min(0.22, stop - t + 0.07), 3)})
        burning = self.__dict__.pop("_burning", [])
        for b in burning if not (blows and self._clip) else []:  # a clip of Flame Motion moves it: nobody told where its cuts are, so it leaves a drawn trail all the time
            p = b["palette"]
            art = self.paint("fire-arc", 1024, [mix(p.dark, "#000000", 0.2), mix(p.dark, p.main, 0.7), mix(p.main, p.hot, 0.35), p.hot, "#FFFFFF"], seed=3, tongues=5, torn=0.5)
            self.add("trail", b["from"], b["until"] - b["from"], b["hand"], "blade-trail", to=b["tip"], asset=art, trailSeconds=0.3, color="#FFFFFF", opacity=[[0, 1], [0.75, 1], [1, 0]], widthScale=[[0, 1], [1, 0.9]], blend="alpha", brightness=1.3, importance=9)
        for b in burning if blows and self._clip else []:
            from . import motion
            from .xform import CF
            clip, feet = motion.compile_clip(self._clip), self.caster_at or (0, 0, 0)
            for t in blows:
                if not b["from"] <= t - 0.07 or t + 0.12 > b["until"]:
                    continue
                path = []
                for k in range(15):
                    x = t - 0.075 + 0.2 * k / 14
                    hand = motion.forward(motion.pose_at(clip, x), root=CF((feet[0], feet[1] + 3, feet[2])))[1][b["joint"]]
                    path.append((round(x - t + 0.075, 4), *(tuple(round(float(q), 3) for q in hand.at([o + d * b["length"] * u for o, d in zip((0, -0.15, 0), b["way"])])) for u in (0.45, 1.12))))
                run = [path[0]] + [q for p, q in zip(path, path[1:]) if math.dist(p[2], q[2]) > 0.05]
                step = [[y - x for x, y in zip(p[2], q[2])] for p, q in zip(run, run[1:])]
                # only the blow itself streams: where the arm swings back, the stream would fold over itself
                parts = [[0]] if step else []
                for i in range(1, len(step)):
                    if sum(x * y for x, y in zip(step[i], step[i - 1])) > 0.3 * math.hypot(*step[i]) * math.hypot(*step[i - 1]):
                        parts[-1].append(i)
                    else:
                        parts.append([i])
                best = max(parts, key=lambda q: sum(math.hypot(*step[i]) for i in q), default=None)
                run = run[best[0]:best[-1] + 2] if best else run
                if len(run) > 3:
                    b["element"].trail(t - 0.075, run, 1.0, b["length"] * 0.85 * (0.5 + 0.5 * b.get("power", 1.0)), 0.5 * (0.4 + 0.6 * b.get("power", 1.0)))

    def data(self) -> dict:
        """The finished effect as plain data."""
        self._camera()
        self._dry_lens()
        self._free_view()
        self._keep_in_sight()
        self._fit_view()
        self._flinches()
        self._cut_wakes()
        for v in getattr(self, "_floats", {}):
            if v not in getattr(self, "_moved", ()):
                self.move(v, 0, [(0, (0, 0, 0)), (self.seconds, (0, 0, 0))])
        self._tidy_ground()
        self._in_style()
        self._on_time()
        still = self._held()
        there = {l["id"] for l in self.layers}
        self.low = {k: v for k, v in self.low.items() if k in there}  # a scene may take a layer out again
        used = json.dumps([self.layers, self.props])
        used += json.dumps([a["params"]["of"] for a in self.assets.values() if a["recipe"] == "broken-mesh"])
        assets = [a for a in self.assets.values() if f'"{a["id"]}"' in used]
        T = self.seconds
        n = 16
        medium = {l["id"]: {"count": max(5, round(l["count"] * 0.55))} for l in self.layers if l["kind"] in ("debris", "orbit", "swarm") and l["count"] > 8}  # loose stones are the dearest part of a move
        character = None
        if self.__dict__.get("_place"):
            self.set["real"] = True  # `flame watch` measures it as a camera's picture, not as a power
        if self.__dict__.get("_place") and "character" not in self.preview and '"caster"' not in used and not self.__dict__.get("_weapons"):
            self.caster_at = None  # nobody has a part in it: an explosion on a street needs no figure standing by
        if self.caster_at is not None:
            character = {"position": _round(self.caster_at), "rotation": [0, 0, 0], **self.preview.pop("character", {"colors": {"all": "#20283C", "head": "#2A3450"}})}
            if any(l["kind"] == "path" and l["binding"] == "caster" and not l.get("from") for l in self.layers):  # the one who casts is somewhere else in the middle of it (`blink`): body, sword and hands go along
                character["binding"] = "caster"
                self._bind.setdefault("caster", {"position": character["position"]})
            if self.__dict__.get("_weapons"):
                character["wears"] = [*(x for x in character.get("wears", []) if x.get("tag") != "hilt"), *self._weapons]  # what is in the hand is not in its sheath
            if character.get("mood") and getattr(self, "_moods", None):
                character["moods"] = self._faces(self._moods, character["mood"])
        e = {"schemaVersion": SCHEMA_VERSION, "id": self.id, "title": self.title, "seed": self.seed, "durationSeconds": round(T, 4), "anchor": "root", "request": {"prompt": self.prompt or self.title},
             "bindings": self.bindings, "assets": assets, "markers": [{"id": k, "time": round(v, 4)} for k, v in sorted(self.marks.items(), key=lambda q: q[1])], "layers": self.layers, "quality": {**({"low": self.low} if self.low else {}), **({"medium": medium} if medium else {})},
             "preview": {"stage": "dusk", "in": round(getattr(self, "_film_in", 0), 4), "out": round(min(T, getattr(self, "_film_out", T)), 4), "times": [round(T * (i + 0.5) / n, 3) for i in range(n)], "set": self.set, "bindings": {"root": {"position": [0, 0, 0]}, **({"caster": {"position": _round(self.caster_at)}} if self.caster_at and any(b["id"] == "caster-ground" for b in self.bindings) else {}), **{b["id"]: {"position": b["offset"]} for b in self.bindings if b.get("parent") == "root"}, **self._bind}, **({"character": character} if character else {}), "actors": self.actors, "props": self.props,
                         "views": {"player": {"eye": [4, 7, 15], "target": [0, 6, -16], "fov": 65}, "side": {"eye": [48, 12, -18], "target": [0, 8, -20], "fov": 55}, "phone": {"eye": [4, 7, 15], "target": [0, 6, -16], "fov": 65}, "three-quarter": {"eye": [28, 16, 12], "target": [0, 7, -18], "fov": 58}}, **self.preview}}
        if still:
            e["preview"]["still"] = still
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


def _deeper(now, before, more=0.12):
    """The same pose gone a little further the way it was going."""
    if not before:
        return now
    return {j: _round([a + (a - b) * more for a, b in zip(q, before.get(j, (0, 0, 0)))]) if len(q) == 3 else q for j, q in now.items()}


def _euler(M):
    """Rotation degrees (the engine's order) for a frame whose columns are the x, y and z directions."""
    from .xform import euler_of
    return _round(euler_of(M))  # what lies on an upright wall looks straight up here, and there the plain formula forgets which wall it was


def np_len(v) -> float:
    return math.sqrt(sum(float(x) ** 2 for x in v))


def np_unit(v):
    n = math.sqrt(sum(float(x) ** 2 for x in v))
    return tuple(float(x) / n for x in v)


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


def _thin(path, most):
    """At most so many points of a path, its ends among them."""
    n = len(path)
    return list(path) if n <= most else [path[round(i * (n - 1) / (most - 1))] for i in range(most)]


def _soften(path, each=3):
    """A path drawn as a soft line through all its points: what swings goes in arcs, and few drawings a second would leave corners in them."""
    n = len(path)
    if n < 3 or n > 40:
        return list(path)
    out = []
    for i in range(n - 1):
        a, b, c, d = path[max(0, i - 1)], path[i], path[i + 1], path[min(n - 1, i + 2)]
        for j in range(each):
            x = j / each
            soft = lambda p, q, r, s: tuple(0.5 * (2 * v + (w - u) * x + (2 * u - 5 * v + 4 * w - z) * x * x + (3 * v - u - 3 * w + z) * x**3) for u, v, w, z in zip(p, q, r, s))
            out.append((b[0] + (c[0] - b[0]) * x, *(soft(a[k], b[k], c[k], d[k]) for k in range(1, len(b)))))
    return [*out, path[-1]]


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
