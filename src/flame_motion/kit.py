"""What a move script can call. `m = Move("heavy-punch", stance="fight")`, a few blocks, `m.save()`.

`at` is always the moment that matters: when the fist lands, when the feet leave the floor, when the spell goes off. The wind-up before
it and the settling after it come by themselves. Turning, twisting, looking and tilting are positive to the character's left.
"""
from __future__ import annotations

import difflib
import inspect
import math
from pathlib import Path

import numpy as np

from flame.core import FlameError
from flame.motion import forward
from flame.xform import CF, axis_angle, euler_yxz, unit

from . import body as B
from .body import CHANNELS, GROUP_OF, GROUPS, LEAD, Body, Key, Spot, Swing, Track

BLOCKS: dict[str, tuple] = {}
SPINE = ("at", "hips", "chest", "head")
UPPER = ("chest", "head", "right", "left", "swing")
UPPER_JOINTS = ["Waist", "Neck", *(s + j for s in ("Left", "Right") for j in ("Shoulder", "Elbow", "Wrist"))]
LATE = {"elbow": 0.014, "wrist": 0.03, "flick": 0.03}  # the end of a limb arrives after its root
ARMS = {"hang": (3, 9, 12, 16), "guard": (48, 8, 34, 90), "chin": (34, 8, 38, 116), "cocked": (28, 34, 8, 132), "hip": (-34, 14, 0, 104), "open": (26, 30, 6, 48), "back": (-46, 26, 0, 40),
        "wide": (74, 78, 0, 14), "up": (170, 14, 0, 14), "fists": (16, 26, 16, 74), "fold": (56, -14, 72, 104), "akimbo": (-26, 46, 66, 92), "cover": (96, -10, 26, 122), "chest": (44, 4, 66, 112), "ahead": (88, 6, 0, 8)}


def arm(name: str, side: str = "both", **more) -> dict:
    """A named arm shape as channels: (raise, out, roll, elbow)."""
    row = dict(zip(("raise", "out", "roll", "elbow"), _pick(ARMS, name, "arm shape"))) | {"wrist": 0, "flick": 0} | more
    return {f"{s}_{k}": v for s in (("l", "r") if side == "both" else (side[0],)) for k, v in row.items()}


def _pick(table, name, what):
    if name not in table:
        near = difflib.get_close_matches(str(name), [str(k) for k in table], 3)
        raise FlameError(f"There is no {what} called '{name}'.", "unknown-name", fix=("Did you mean " + " or ".join(near) + "? " if near else "") + "There is: " + ", ".join(map(str, table)))
    return table[name]


# name: (channels, left foot, right foot, what it is for)
BLUNT = ("rod", "staff", "hammer", "club", "shield")  # breaks and throws, opens nothing
STANCES = {
    "relaxed": ({"y": -0.02, **arm("hang")}, Spot(-0.5, 0.1, yaw=8), Spot(0.5, -0.1, yaw=-8), "standing around"),
    "proud": ({"y": 0.0, "bend": -7, "nod": -4, **arm("hang", out=17, elbow=24)}, Spot(-0.66, 0, yaw=12), Spot(0.66, 0, yaw=-12), "chest out, a boss or a hero"),
    "fight": ({"y": -0.26, "fwd": 0.05, "lean": 7, "bend": 9, "turn": -30, "twist": -12, "nod": 6, **arm("guard", "left"), **arm("chin", "right")}, Spot(-0.55, 0.78, yaw=-8), Spot(0.55, -0.68, yaw=-46), "fists up, left foot in front"),
    "sword": ({"y": -0.24, "lean": 6, "bend": 6, "turn": -20, "twist": -6, "nod": 4, "w_plane": 64, "w_angle": 34, "w_lag": 40, "w_reach": 1.12, "w_hold": 1, "w_high": -0.25, **arm("open", "left", elbow=74, roll=30)}, Spot(-0.55, 0.72, yaw=-4), Spot(0.6, -0.66, yaw=-42), "one-handed weapon ready"),
    "greatsword": ({"y": -0.34, "lean": 9, "bend": 9, "turn": -26, "twist": -10, "nod": 4, "w_plane": 76, "w_angle": 28, "w_lag": 44, "w_reach": 1.08, "w_hold": 1, "w_high": -0.4}, Spot(-0.65, 0.8, yaw=-4), Spot(0.68, -0.74, yaw=-46), "a big weapon in both hands"),
    "spear": ({"y": -0.36, "lean": 7, "bend": 6, "turn": -34, "twist": -10, "nod": 5, "w_plane": 90, "w_angle": -50, "w_lag": 56, "w_reach": 0.9, "w_hold": 1, "w_high": -0.45, "w_side": 1.15, **arm("open", "left", elbow=70, out=12, roll=24)}, Spot(-0.55, 0.95, yaw=-4), Spot(0.62, -0.85, yaw=-48), "a long shaft under the arm, the point at the enemy, the other hand free"),
    "knife": ({"y": -0.5, "lean": 16, "bend": 14, "turn": -24, "twist": -10, "nod": 2, "w_plane": 60, "w_angle": 6, "w_lag": 20, "w_reach": 1.2, "w_hold": 1, "w_high": -0.35, **arm("open", "left", elbow=84, roll=34, out=16)}, Spot(-0.6, 0.95, yaw=-4), Spot(0.62, -0.9, yaw=-46), "low and coiled, the short blade in front"),
    "loose": ({"y": -0.16, "lean": -2, "bend": 3, "turn": -26, "twist": -8, "nod": 2, "l_raise": 34, "l_out": 16, "l_roll": 16, "l_elbow": 34, "l_wrist": 24, "r_raise": 14, "r_out": 14, "r_roll": 30, "r_elbow": 66}, Spot(-0.52, 0.7, yaw=-6), Spot(0.52, -0.62, yaw=-44), "an open hand in front, in no hurry"),
    "mage": ({"y": -0.14, "bend": -3, "turn": -10, **arm("open")}, Spot(-0.56, 0.42, yaw=4), Spot(0.56, -0.38, yaw=-26), "hands open and ready to cast"),
    "power": ({"y": -0.46, "lean": 8, "bend": 6, "nod": -6, **arm("fists")}, Spot(-1.0, 0.1, yaw=22), Spot(1.0, -0.1, yaw=-22), "wide and low, gathering strength"),
    "crouch": ({"y": -0.95, "lean": 26, "bend": 18, **arm("open", elbow=60)}, Spot(-0.6, 0.55, yaw=6), Spot(0.6, -0.5, yaw=-16), "low, sneaking or landing"),
    "hover": ({"y": 1.3, "lean": 6, "bend": -4, "nod": -4, **arm("open", out=40, elbow=34)}, Spot(-0.46, -0.12, 0.05, 6, 38, True), Spot(0.5, -0.5, 0.42, -8, 58, True), "floating in the air"),
    "kneel": ({"y": -1.3, "lean": 16, "bend": 14, "nod": 0, "fwd": 0.1, **arm("open", elbow=60)}, Spot(-0.62, 0.95, yaw=4), Spot(0.6, -0.95, 0.05, yaw=-10, pitch=72), "one knee on the floor"),
    "lying": ({"y": -2.6, "lean": -90, "bend": -3, "nod": -76, "l_raise": 12, "r_raise": 20, "l_out": 46, "r_out": 58, "l_elbow": 18, "r_elbow": 30}, Spot(-0.55, 0.12, 0.1, 6, -34, True), Spot(0.6, 0.5, 0.42, -8, -10, True), "flat on the back"),
    "slumped": ({"y": -1.95, "fwd": -0.1, "lean": -16, "bend": 26, "nod": 34, "l_raise": 16, "r_raise": 22, "l_out": 34, "r_out": 40, "l_elbow": 12, "r_elbow": 14}, Spot(-0.7, 1.75, 0.0, 12, -16), Spot(0.8, 1.45, 0.0, -18, -8), "sitting on the floor against a wall"),
    "tired": ({"y": -0.2, "lean": 20, "bend": 26, "nod": 12, **arm("hang", elbow=20, out=6)}, Spot(-0.6, 0.12, yaw=10), Spot(0.6, -0.12, yaw=-10), "worn out, hurt"),
}
WEAPONS = {  # (blocks drawn in the picture: size, how far along the blade its middle is, colour), hands, stance, weight
    "sword": ([((0.24, 0.1, 3.3), 2.1, "#D7DEE8"), ((0.9, 0.18, 0.2), 0.42, "#C99A3B"), ((0.2, 0.2, 0.8), 0.0, "#4A3428")], 1, "sword", 1.0),
    "dagger": ([((0.2, 0.08, 1.4), 1.1, "#D7DEE8"), ((0.6, 0.16, 0.16), 0.38, "#7C8796"), ((0.18, 0.18, 0.6), 0.0, "#4A3428")], 1, "sword", 0.8),
    "katana": ([((0.09, 0.24, 3.7), 2.3, "#D9DEE6"), ((0.1, 0.07, 3.6), 2.3, "#FF8A3C"), ((0.52, 0.52, 0.1), 0.42, "#2A2A30"), ((0.17, 0.22, 1.1), -0.08, "#2E3A46")], 1, "sword", 1.0),
    "greatsword": ([((0.62, 0.14, 4.8), 3.0, "#C9D3E0"), ((1.5, 0.24, 0.26), 0.55, "#B08636"), ((0.22, 0.22, 1.5), -0.2, "#3B2A22")], 2, "greatsword", 1.45),
    "hammer": ([((0.24, 0.24, 4.2), 1.3, "#6B4A33"), ((2.0, 1.3, 1.2), 3.3, "#8A93A3")], 2, "greatsword", 1.6),
    "axe": ([((0.22, 0.22, 3.6), 1.1, "#6B4A33"), ((1.5, 0.16, 1.1), 2.6, "#B9C4D2")], 2, "greatsword", 1.4),
    "spear": ([((0.18, 0.18, 5.4), 0.9, "#9C6B43"), ((0.4, 0.1, 1.0), 4.0, "#D7DEE8")], 1, "spear", 1.1),
    "rod": ([((0.2, 0.2, 4.2), 0.9, "#AEB8C6"), ((0.28, 0.28, 0.5), -1.1, "#4C5666"), ((0.28, 0.28, 0.4), 2.95, "#4C5666")], 1, "sword", 0.9),
    "knife": ([((0.2, 0.09, 1.25), 1.0, "#DCE4EE"), ((0.2, 0.2, 0.7), 0.0, "#2A2230")], 1, "knife", 0.7),
    "staff": ([((0.2, 0.2, 5.0), 0.7, "#5B4132"), ((0.6, 0.6, 0.6), 3.3, "#7FD4FF")], 1, "sword", 1.0),
    "scythe": ([((0.2, 0.2, 6.2), 0.8, "#2A2230"), ((0.34, 0.46, 0.7), 3.75, "#4A4458")], 2, "greatsword", 1.3),
}
HOOKED = {"scythe": (3.75, 4.6, 1.05, 16.0, -62.0, "#AEB9D0", "#F2F6FF")}  # a blade that leaves the shaft to the side: where, how long, how wide, how it starts out and ends (degrees up from square), its steel, its edge


def hook(weapon: str, n: int = 8) -> list[tuple]:
    """The curved blade of a weapon that has one, from the shaft to the point: [((side, along) of its middle, half as wide, degrees)], n + 1 of them. It points to where a swing goes."""
    if weapon not in HOOKED:
        return []
    at, long, wide, first, last, *_ = HOOKED[weapon]
    out, p = [], np.array([0.08, at])
    for i in range(n + 1):
        k = i / n
        a = math.radians(first + (last - first) * k)
        out.append((tuple(p), wide / 2 * ((1 - k) ** 0.62 * 0.96 + 0.04), math.degrees(a)))
        p = p + np.array([math.cos(a), math.sin(a)]) * long / n
    return out


def edge(weapon: str, share: float = 0.8) -> np.ndarray:
    """The part of a weapon that is meant to meet somebody, in the hand (right, up, back): far out on a straight blade, the middle of a curved one, never its shaft."""
    if weapon in HOOKED:
        (side, along), *_ = hook(weapon)[4]
        return np.array([0.0, float(side), -float(along)])
    return np.array([0.0, 0.0, -share * max(along + size[2] / 2 for size, along, _ in WEAPONS[weapon][0])])


def resize(weapon: str, by: float) -> None:
    """Makes one kind of weapon longer or shorter for a whole fight, thinner parts less than long ones. 1 = as it came."""
    _pick(WEAPONS, weapon, "weapon")
    blocks, hands, stance, weight = _AS_MADE.setdefault(weapon, WEAPONS[weapon])
    k = by ** 0.5
    WEAPONS[weapon] = ([((a * k, b * k, c * (by if c > 0.6 else k)), along * by, colour) for (a, b, c), along, colour in blocks], hands, stance, round(weight * (0.6 + 0.4 * by), 3))
    if weapon in HOOKED:
        at, long, wide, *more = _HOOK_AS_MADE.setdefault(weapon, HOOKED[weapon])
        HOOKED[weapon] = (at * by, long * by, wide * k, *more)


_AS_MADE, _HOOK_AS_MADE = {}, {}


def hook_blocks(weapon: str) -> list[tuple]:
    """The same blade out of blocks, for the game: [(size, (right, up, back) in the hand, turn, colour)]."""
    rows, out = hook(weapon), []
    for i, ((p, w, a), (q, v, b)) in enumerate(zip(rows, rows[1:])):
        m, t, h, long = (np.array(p) + q) / 2, math.radians((a + b) / 2), (w + v), math.dist(p, q) * 1.14
        inner = m - np.array([-math.sin(t), math.cos(t)]) * h / 2
        for size, c, colour in (((0.13, h, long), m, HOOKED[weapon][5]), ((0.06, 0.1, long), inner, HOOKED[weapon][6])):
            out.append((size, (0.0, float(c[0]), -float(c[1])), (90.0 - math.degrees(t), 0.0, 0.0), colour))
    return out
FEEL = {"bigger": "goes further back, further forward and leans harder", "snappier": "the hit itself is faster", "heavier": "longer wind-up, a longer stop on the hit, a slower way back", "looser": "limbs overshoot and settle",
        "calmer": "less of everything"}


def mirrored(p: dict) -> dict:
    """The same pose for the other hand."""
    out = {}
    for k, v in p.items():
        k = {"l_": "r_", "r_": "l_"}.get(k[:2], k[:2]) + k[2:] if k[:2] in ("l_", "r_") else {"aim_r": "aim_l", "aim_l": "aim_r"}.get(k, k)
        if k.startswith("aim"):
            v = (-v[0], *v[1:])
        elif k in ("x", "turn", "tilt", "twist", "side", "look", "cock"):
            v = -v
        elif k == "w_plane":
            v = 180 - v
        out[k] = v
    return out


def other(side: str) -> str:
    return "left" if side == "right" else "right"


def block(group: str, about: str):
    def keep(fn):
        BLOCKS[fn.__name__] = (group, about, fn)
        fn.__doc__ = fn.__doc__ or about
        return fn
    return keep


def signature(name: str) -> str:
    ps = list(inspect.signature(BLOCKS[name][2]).parameters.values())[1:]
    return f"{name}(" + ", ".join(p.name if p.default is p.empty else f"{p.name}={p.default!r}" for p in ps if p.kind != p.VAR_KEYWORD) + ")"


class Move:
    opens = False  # a pose at zero seconds is where it begins, instead of something to get into

    def __init__(self, id: str, seconds: float | None = None, stance: str | None = None, weapon: str | None = None, title: str | None = None, about: str = "", loop: bool = False, priority: str = "action"):
        self.id, self.title, self.about, self.weapon, self.loop = id, title or id.replace("-", " ").capitalize(), about, weapon, loop
        self.asked = seconds
        w = _pick(WEAPONS, weapon, "weapon") if weapon else None
        self.weight = w[3] if w else 1.0
        self.first = stance or (w[2] if w else "relaxed")
        _pick(STANCES, self.first, "stance")
        self.priority = _pick({k: k for k in ("idle", "movement", "action", "action2", "action3", "action4")}, priority, "priority")
        self.f = {"bigger": 0.0, "snappier": 0.0, "heavier": 0.0, "looser": 0.0, "calmer": 0.0}
        self.marks: dict[str, float] = {}
        self.events: list[dict] = []
        self.stops: list[tuple] = []  # (time, seconds): moments where time nearly stands still
        self.cameras: list[dict] = []
        self.shakes: list[tuple] = []
        self.fine: list[str] = []
        self.mask = None
        self.breath = 1.0
        self.cycle = None  # filled by a block that is a loop by nature
        self.end = 0.0
        self.problems: list[tuple] = []
        self.told: list[tuple] = []  # what a block found wrong when it was called
        self.stays = False
        self.armed_from = 0.0  # when the weapon comes into the hand

    # --- time and marks ----------------------------------------------------------------------------------------------------
    def time(self, at) -> float:
        """Seconds, or a moment's name, or "hit+0.2"."""
        if isinstance(at, (int, float)):
            return float(at)
        name, sign, rest = str(at), 1, "0"
        for q in ("+", "-"):
            head, s, tail = str(at).rpartition(q)
            if s and _number(tail):
                name, sign, rest = head, -1 if q == "-" else 1, tail
        return _pick(self.marks, name, "moment") + sign * float(rest)

    def mark(self, name: str, at) -> str:
        """Name a moment. Flame Audio and Flame FX can hang a sound or an effect on it."""
        t, base, n = self.time(at), name, 2
        while name in self.marks and abs(self.marks[name] - t) > 1e-6:
            name, n = f"{base}-{n}", n + 1
        self.marks[name] = t
        self.end = max(self.end, t)
        return name

    def feel(self, **words) -> "Move":
        """How the whole move feels, 0 to 1 each: bigger, snappier, heavier, looser, calmer."""
        for k, v in words.items():
            _pick(FEEL, k, "feeling")
            self.f[k] = max(0.0, min(1.5, float(v)))
        return self

    @property
    def big(self) -> float:
        return 1 + 0.45 * self.f["bigger"] - 0.45 * self.f["calmer"]

    def wind(self, s: float) -> float:
        """A wind-up time, made longer by weight."""
        return s * self.weight * (1 + 0.6 * self.f["heavier"])

    def rush(self, s: float) -> float:
        """The time of the fast part."""
        return s * (0.6 + 0.4 * self.weight) / (1 + 0.5 * self.f["snappier"])

    def rest(self, s: float) -> float:
        return s * (0.5 + 0.5 * self.weight) * (1 + 0.5 * self.f["heavier"])

    # --- the pieces every block is made of ----------------------------------------------------------------------------------
    def act(self, name: str, phases: list[tuple], groups=None, back: float | None = 0.4, moment=None, start: float | None = None, floor: float | None = None) -> None:
        """Body poses in time: [(seconds, how, {channel: value})]. What a pose leaves out is as in the stance."""
        for _, how, p in phases:
            for k in p:
                if k not in CHANNELS and k not in ("aim_r", "aim_l", "_slope"):
                    _pick({c: 1 for c in (*CHANNELS, "aim_r", "aim_l")}, k, "body channel")
        if self.weapon:  # a pose that says where the weapon is holds it, whatever the stance does with the hands
            phases = [(t, how, {**p, "w_hold": 1} if "w_hold" not in p and any(k[:2] == "w_" for k in p) else p) for t, how, p in phases]
        if phases[0][0] <= 1e-6 and self.opens:  # a pose at the very start is not something to get into: it opens like that
            phases, start = [(-0.5, "stop", phases[0][2]), *phases], -1.0
        if moment is not None:
            phases = self._unhurried(phases, moment)
        first = phases[0][0]
        if start is None:
            start = first - max(0.12, min(0.4, 0.5 * ((moment or first) - first) + 0.12))
        last = phases[-1][0]
        self.events.append({"kind": "act", "name": name, "t": start if start < 0 and self.opens else max(0.0, start), "phases": phases, "groups": groups or tuple(GROUPS), "back": back, "moment": moment if moment is not None else last, "end": last + (back or 0)})
        self.end = max(self.end, last + (back or 0))

    def _unhurried(self, phases: list[tuple], moment: float) -> list[tuple]:
        """A blow close on another one that needs the body on the other side first: the arms get there, but hips and chest go only as far as there is
        time for. A body that whips a hundred and fifty degrees there and back between two blows looks like a puppet, not like power."""
        side = lambda p: p.get("turn", 0.0) + p.get("twist", 0.0)
        was = max((e for e in self.events if e["kind"] == "act" and e["name"] != "stance" and -9 < e["moment"] < moment - 0.02), key=lambda e: e["moment"], default=None)
        if was is None or moment - was["moment"] > 0.9:
            return phases
        ended = [side(p) for t, _, p in was["phases"] if t >= was["moment"] - 1e-6] or [0.0]
        ended = max(ended, key=abs)
        less = max(0.3, min(1.0, (moment - was["moment"]) / 0.9))
        return [(t, how, {**p, **{k: p[k] * less for k in ("turn", "twist") if k in p}}) if t < moment - 1e-6 and side(p) * ended < 0 else (t, how, p) for t, how, p in phases]

    def room(self, t: float, start: float, top: float) -> tuple[float, float]:
        """(start, end of the wind-up) of a blow that follows close on another one: the way out of the last one is the way into this one."""
        last = max((e["moment"] for e in self.events if e["kind"] == "act" and e["moment"] < t - 0.02), default=-1.0)
        start = max(0.0, start)
        if last >= 0 and start < last + 0.05:
            start = last + 0.05
            top = max(top, start + 0.55 * (t - start))
        return min(start, t - 0.04), min(top, t - 0.035)

    def foot(self, side: str, at: float, seconds: float, to=None, lift: float = 0.3, ease="smooth", peel=34.0, when: float | None = None) -> None:
        """Send a foot somewhere: it leaves at `at` and arrives `seconds` later. No `to` means back to the stance.
        A travelling character puts it where the body will be at `when`: its landing, or for the stance the end of the road."""
        self.events.append({"kind": "foot", "side": side, "t": max(0.0, at), "t1": max(0.0, at) + seconds, "to": to, "lift": lift, "ease": ease, "peel": peel, "when": when})
        self.end = max(self.end, at + seconds)

    def let_go(self, t: float) -> None:
        """Steps and ways that a blow at about this moment had started are forgotten, because something stronger takes the body away."""
        self.events = [e for e in self.events if not (e["kind"] in ("go", "foot") and t - 0.12 <= e["t"] <= t + 0.5)]

    def go(self, at: float, seconds: float, forward: float = 0.0, right: float = 0.0, turn: float = 0.0, ease="smooth") -> None:
        """The whole character travels: studs forward and right of where it faces, degrees turned to the left."""
        self.events.append({"kind": "go", "t": max(0.0, at), "t1": at + seconds, "forward": forward, "right": right, "turn": turn, "ease": ease})
        self.end = max(self.end, at + seconds)

    def pause(self, at, seconds: float) -> None:
        """A hit stop: everything nearly freezes for a few pictures, then catches up."""
        if seconds > 0:
            self.stops.append((self.time(at), seconds * (1 + 0.8 * self.f["heavier"]) * (1 - 0.6 * self.f["calmer"])))

    def flow(self, at, until) -> None:
        """This stretch is one unbroken stream: a spin, a roll, a swing. In a scene it gets a new drawing for every picture; a move alone is
        smooth anyway."""

    def shake(self, at, power: float = 0.6, seconds: float = 0.35) -> None:
        """A hit the camera feels, for players who watch through the cinematic camera."""
        self.shakes.append((self.time(at), power, seconds))

    def camera(self, keys: list, shake: bool = True) -> None:
        """A camera of your own: [(seconds, eye (right, up, forward), look at (right, up, forward), field of view)]."""
        self.cameras += [{"t": self.time(k[0]), "eye": tuple(k[1]), "at": tuple(k[2]), "fov": float(k[3]) if len(k) > 3 else 50.0} for k in keys]

    def only_upper(self) -> None:
        """The clip moves the chest, head and arms only, so that the legs keep walking under it."""
        self.mask = list(UPPER_JOINTS)

    def stay(self) -> None:
        """The last pose is held until the game stops the effect: for lying down, sitting, a statue."""
        self.stays = True

    def call_fine(self, *codes: str) -> None:
        """Notes you looked at and meant: they are not shown again."""
        self.fine += codes

    # --- putting it together ---------------------------------------------------------------------------------------------------
    def _stance_at(self, t: float) -> str:
        name = self.first
        for e in self.events:
            if e["kind"] == "stance" and e["t"] <= t + 1e-6:
                name = e["name"]
        return name

    def _values(self, p: dict, t: float) -> dict:
        """Every channel of a pose, with the stance under it, exaggeration on it and aimed hands worked out."""
        base = {c: 0.0 for c in CHANNELS} | STANCES[self._stance_at(t)][0]
        v = dict(base)
        for k, x in p.items():
            if k in base:
                near = x - 360 * round(x / 360) if abs(x) > 180 else x  # whole turns stay whole, only what is left of them is exaggerated
                if GROUP_OF[k] in SPINE and abs(near) <= 100 and not (k == "y" and "_slope" in p):
                    fade = (1.9 - abs(near)) / 0.6 if k == "y" else (90 - abs(near)) / 35 if k in ("lean", "nod") else 1  # lying flat is already as far as it goes
                    x += (near - base[k]) * (self.big - 1) * max(0.0, min(1.0, fade))
                v[k] = x
        return v

    def seconds(self) -> float:
        if self.cycle:
            return self.cycle["seconds"]
        return round(max(self.asked or 0.0, 0.2) if self.asked else math.ceil((self.end + 0.05) * 20) / 20, 4)

    def body(self) -> Body:
        T = self.seconds()
        self.problems = list(self.told)
        S = STANCES[self.first]
        b = Body(S[0], (S[1], S[2]))
        b.two_hands = bool(self.weapon and WEAPONS[self.weapon][1] == 2)
        b.blade = max(a + s[2] / 2 for s, a, _ in WEAPONS[self.weapon][0]) if self.weapon else 0.0
        b.breath = self.breath * (1 - 0.5 * self.f["calmer"])
        b.loose = self.f["looser"]
        if getattr(self, "restless", 0.0):  # somebody in a fight, not a clip that has to end where it began
            b.sway, b.pant, b.breath = self.restless, 0.42, b.breath * (1 + 0.9 * self.restless)
        if self.loop:
            b.loop = T
        if self.cycle:
            return self._cycle_body(b)
        self._roads(b, T)
        done: dict[str, dict] = {}
        for e in sorted((e for e in self.events if e["kind"] != "go"), key=lambda e: e["t"]):
            if e["kind"] == "act":
                for g in e["groups"]:
                    q = done.get(g)
                    if q and q["moment"] > e["t"] + 0.02 and q["name"] != e["name"]:
                        self.problems.append(("cut-off", f"{e['name']} starts at {e['t']:.2f} s, before {q['name']} reaches its moment at {q['moment']:.2f} s.", f"Give {e['name']} a later `at`, or a shorter wind-up."))
                        break
                self._write(b, e | {"back": None} if self._flows_on(e) else e)
                done |= {g: e for g in e["groups"]}
            elif e["kind"] == "stance":
                n = e["name"]
                self._write(b, {"t": e["t"], "phases": [(e["t1"], "stop", {})], "groups": tuple(GROUPS), "back": None})
                _pick(STANCES, n, "stance")
            elif e["kind"] == "foot":
                self._send(b, e)
            elif e["kind"] == "hand":
                w = Track(0.0)
                for at, x in ((e["t"], 0.0), (e["at"], 1.0), (e["at"] + e["hold"], 1.0), (e["at"] + e["hold"] + e["out"], 0.0)):
                    w.add(Key(at, x, "stop"))
                b.reaches.append({"side": e["side"], "space": e["space"], "weight": w, "rx": Track(e["to"][0]), "ry": Track(e["to"][1]), "rz": Track(e["to"][2])})
        return b

    def _flows_on(self, e: dict) -> bool:
        """Another block takes over before this one is back in the stance: then the pose is held for it, instead of half a way home and out again."""
        last = e["phases"][-1][0]
        return bool(e["back"]) and any(q["kind"] == "act" and q is not e and set(e["groups"]) <= set(q["groups"]) and last - 0.02 <= q["t"] <= last + 0.75 * e["back"] and q["phases"][0][0] > last for q in self.events)

    def _roads(self, b: Body, T: float) -> None:
        here = np.zeros(3)
        rows = []
        for e in sorted((e for e in self.events if e["kind"] == "go"), key=lambda e: e["t"]):
            t0, t1 = e["t"], e["t1"]
            if rows and rows[-1][0] > t0 - 1e-6:
                t0 = rows[-1][0] + 1e-3
            a = math.radians(here[2])
            f, r = e["forward"], e["right"]
            # left turn is positive, so forward is (-sin, cos) in (right, forward)
            step = np.array([r * math.cos(a) - f * math.sin(a), f * math.cos(a) + r * math.sin(a), e["turn"]])
            n = max(3, min(14, round((t1 - t0) * 24)))
            rows += [(t0 + (t1 - t0) * i / n, *(here + step * B.EASE[e["ease"]](i / n))) for i in range(n + 1)]
            here = here + step
        b.travel = rows

    def _write(self, b: Body, e: dict) -> None:
        loose = 0.05 + 0.11 * self.f["looser"]
        phases = list(e["phases"])
        if e["back"]:
            phases.append((phases[-1][0] + e["back"], "soft", {}))
        vals = [self._values(p, t) for t, _, p in phases]
        aimed = False
        for g in sorted(e["groups"], key=list(GROUPS).index):
            if g in ("right", "left") and not aimed:  # the arms aim from where the body really is at that moment
                aimed = True
                for (t, _, p), v in zip(phases, vals):
                    for k in ("aim_r", "aim_l"):
                        if k in p:
                            v |= aim({**v, **{c: b.value(c, t) for q in SPINE for c in GROUPS[q]}}, k[-1], p[k])
            for c in GROUPS[g]:
                tr = b.tracks[c]
                begin = e["t"]
                tr.cut(begin)
                if c in ("lean", "turn", "tilt", "w_turn"):  # after a spin that was cut off: go on from here, do not unwind it
                    now, speed = tr.at(begin)
                    whole = 360 * round((now - vals[0][c]) / 360)
                    if whole:
                        tr.add(Key(begin + 0.00037, now - whole, a=speed, b=speed))
                        begin += 0.00037
                prev, before, last = begin, tr.at(begin)[0], ""
                for (t, how, p), v in zip(phases, vals):
                    x = v[c]
                    # at the blow itself every turn meets: hips that ran ahead would already have turned past the target
                    lead = 0.0 if "_slope" in p or last in ("hit", "snap") else min(LEAD[g], 0.4 * (t - prev)) * (0.3 if how in ("hit", "snap") and g != "at" else 1)
                    last = how
                    late = LATE.get(c[2:], 0.0) if how in ("stop", "soft", "flow") else 0.0
                    at = max(prev + 0.004, t - lead + late)
                    if t <= 0 and self.opens:  # a pose at the very start is there in the first picture, not on its way
                        tr.keys = [k for k in tr.keys if k.t > 0]
                        at, tr._slopes = 0.0, None
                    if how == "wrap":  # a whole turn is done: the same place, counted from zero again
                        tr.keys[-1].a, tr.keys[-1].b = tr.slopes()[-1][0], 0.0
                        tr.add(Key(tr.keys[-1].t + 0.00037, x, a=0.0, b=0.0))
                        prev, before = tr.keys[-1].t, x
                        continue
                    if how == "soft" and abs(x - before) > 0.5:
                        d = min(0.14, 0.3 * (t - prev))
                        tr.add(Key(at - d, x + (x - before) * loose, "stop"))
                        tr.add(Key(at + d * 0.8, x, "stop"))
                        prev = at + d * 0.8
                    else:
                        fixed = p.get("_slope", {}).get(c)
                        tr.add(Key(at, x, "stop" if how == "soft" else how, *(fixed or ())))
                        prev = at
                    before = x

    def _send(self, b: Body, e: dict) -> None:
        F = b.feet[e["side"]]
        t0, t1 = e["t"], e["t1"]
        if F.swings and F.swings[-1].t1 > t0 + 1e-6:
            last = F.swings[-1]
            if t1 - last.t1 < 0.05:
                F.swings.pop()
            else:
                t0 = last.t1
        to = e["to"] or STANCES[self._stance_at(t1)][1 if e["side"] == "left" else 2]
        when = e["when"] if e["when"] is not None else t1 if e["to"] else max([t1, *(g["t1"] for g in self.events if g["kind"] == "go" and g["t"] < t1 < g["t1"])])
        F.swings.append(Swing(t0, t1, self._placed(b, to, when), e["lift"], e["ease"], e["peel"]))

    @staticmethod
    def _placed(b: Body, s: Spot, t: float) -> Spot:
        if s.air:
            return s
        r = b.root(t)
        p = r.at((s.x, 0, -s.fwd))
        turn = math.degrees(math.atan2(r.r[0, 2], r.r[2, 2]))
        return Spot(float(p[0]), float(-p[2]), s.y, s.yaw + turn, s.pitch)

    def warp(self):
        """Clock time to movement time, for hit stops."""
        T, rows = self.seconds(), [(0.0, 0.0)]
        for t, s in sorted(self.stops):
            if t <= rows[-1][0] + 1e-6 or t + s * 3 >= T:
                continue
            rows += [(t, t), (t + s, t + 0.1 * s), (t + s * 2.9, t + s * 2.9)]
        rows.append((T, T))
        a, b = zip(*rows)
        return lambda t: float(np.interp(t, a, b))

    # --- cycles ------------------------------------------------------------------------------------------------------------------
    def _wave(self, b: Body, c: str, mean: float, amp: float = 0.0, phase: float = 0.0, beats: int = 1, amp2: float = 0.0, phase2: float = 0.0) -> None:
        """A channel that swings `beats` times per loop, biggest at `phase` (a share of the loop); a second swing at double pace can sit on it."""
        T, tr = b.loop, b.tracks[c]
        n = 8 * beats * (2 if amp2 else 1)
        w, w2 = 2 * math.pi * beats / T, 4 * math.pi * beats / T
        for i in range(-2, n + 3):
            t = T * i / n
            v = mean + amp * math.cos(w * t - 2 * math.pi * phase * beats) + amp2 * math.cos(w2 * t - 4 * math.pi * phase2 * beats)
            s = -amp * w * math.sin(w * t - 2 * math.pi * phase * beats) - amp2 * w2 * math.sin(w2 * t - 4 * math.pi * phase2 * beats)
            tr.add(Key(t, v, a=s, b=s))

    def _cycle_body(self, b: Body) -> Body:
        q = self.cycle
        T = b.loop = q["seconds"]
        b.pace = q.get("speed", 0.0)
        for c, row in q["waves"].items():
            self._wave(b, c, *(row if isinstance(row, tuple) else (row,)))
        if q.get("poses"):  # stops dead on every beat
            beat, poses = q["poses"]
            full = [{**{c: b.tracks[c].at(0.0)[0] for c in p}, **p} for p in poses]
            for c in {c for p in poses for c in p}:
                tr, rest = Track(0.0), STANCES[self.first][0].get(c, 0.0)
                val = lambda i: full[i % len(full)].get(c, rest)
                for i in range(-1, len(full) + 1):
                    tr.add(Key(beat * i, val(i - 1), "stop"))
                    tr.add(Key(beat * i + min(0.12, beat * 0.4), val(i), "stop"))
                b.tracks[c] = tr
        if q.get("taps"):  # the feet find the beat, one after the other
            beat, n, lift = q["taps"]
            for side, odd in (("right", 0), ("left", 1)):
                F = b.feet[side]
                F.swings = [Swing(beat * (i + 0.42), beat * (i + 1), F.home, lift, "smooth", 26) for i in range(-2, n + 2) if i % 2 == odd]
        if q.get("feet"):
            f = q["feet"]
            for side, shift, m in (("left", 0.0, -1), ("right", 0.5, 1)):
                at = lambda k: Spot(m * f["wide"], f["front"] + b.pace * T * (k + shift), yaw=-m * f.get("toes", 5), pitch=f.get("pitch", 0))
                b.feet[side].home = at(-2)
                b.feet[side].swings = [Swing((k + shift + f["duty"] - 1) * T, (k + shift) * T, at(k), f["lift"], "smooth", f["peel"]) for k in range(-1, 4)]
        return b

    def _loops(self, seconds: float, waves: dict, feet: dict | None = None, speed: float = 0.0) -> None:
        if self.cycle:
            raise FlameError("One move holds one cycle.", "two-cycles", fix="Make a second move for the other one; the game plays one or the other.")
        if self.events:
            raise FlameError("A cycle fills the whole move, so no other block can share it.", "cycle-and-blocks", fix="Make two moves. An upper-body move plays over a walk: m.only_upper().")
        S = STANCES[self.first][0]
        self.loop, self.cycle, self.priority = True, {"seconds": round(seconds * B.FPS) / B.FPS, "waves": {**{c: v for c, v in S.items()}, **waves}, "feet": feet, "speed": speed}, "movement" if speed else "idle"

    # --- out ---------------------------------------------------------------------------------------------------------------------------
    def bake(self) -> tuple[dict, list]:
        if not (self.events or self.cycle or self.loop or self.asked):
            raise FlameError("This move has no blocks yet.", "empty", fix="Add one, for example m.punch(0.5). `flame motion blocks` lists them.")
        T = self.seconds()
        marks = {k: t for k, t in self.marks.items() if t <= T + 1e-6}
        return B.bake(self.body(), self.id, self.title, T, marks, warp=self.warp())

    def save(self) -> Path:
        """Writes the clip, and the effect file that plays it in the game."""
        from . import work
        return work.save(self)


def _number(s) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


# --- aiming ------------------------------------------------------------------------------------------------------------------------
def _torso(v: dict) -> dict:
    return {"Root": CF((v["x"], v["y"], -v["fwd"]), euler_yxz((-v["lean"], v["turn"], v["tilt"]))), "Waist": CF((0, 0, 0), euler_yxz((-v["bend"], v["twist"], v["side"])))}


def aim(v: dict, side: str, to) -> dict:
    """Raise and spread that point this arm, bent as it is, at a place: (right, up from the floor, forward)."""
    P, S, m = _torso(v), {"l": "Left", "r": "Right"}[side], -1 if side == "l" else 1
    J, parts = forward(P)
    want = unit(np.array([to[0], to[1] - 3.0, -to[2]]) - J[S + "Shoulder"].p)

    def off(r, o):
        Q = {**P, S + "Shoulder": CF((0, 0, 0), euler_yxz((r, 0, m * o)) @ axis_angle((0, 1, 0), math.radians(m * v[side + "_roll"]))), S + "Elbow": CF((0, 0, 0), axis_angle((1, 0, 0), math.radians(v[side + "_elbow"])))}
        J, W = forward(Q)
        return unit(W[S + "Wrist"].p - J[S + "Shoulder"].p) - want
    d = parts["Waist"].r.T @ want
    r, o = math.degrees(math.atan2(-d[2], -d[1])), math.degrees(math.asin(max(-1, min(1, m * d[0]))))
    r = r + 360 if r < -90 else r
    for _ in range(12):
        e = off(r, o)
        A = np.column_stack([(off(r + 1, o) - e), (off(r, o + 1) - e)])
        s = np.linalg.lstsq(A, -e, rcond=1e-3)[0]
        r, o = r + float(np.clip(s[0], -25, 25)), o + float(np.clip(s[1], -25, 25))
    return {side + "_raise": max(-80.0, min(210.0, r)), side + "_out": max(-80.0, min(150.0, o))}


from . import moves  # noqa: E402,F401  the blocks add themselves to Move
