"""A beast that stands on its own legs: a dragon with wings, a long neck and a tail, out of joints. It sleeps curled round something, opens an eye, stands up, walks, roars, breathes fire and lies down again, each of
them one line of a scene. In a voxel game it is built of clean blocks with studs, in every other style of rounded, scaled bodies. Heads that rise out of the ground on necks are `s.hydra`, serpents `s.creature`."""
from __future__ import annotations

import json
import math

import numpy as np

from .core import FlameError
from .xform import euler_yxz

TALL = 34.0  # studs from the ground to the top of its head when it stands
SPAN = 1.4  # its wings are this much larger than they are modelled
NECKS, TAILS = 5, 7
JOINTS = {"body": (None, (0, 0, 0)), "wl": ("body", (-5.5, 5.5, 4)), "wr": ("body", (5.5, 5.5, 4)), "wl2": ("wl", (-16 * SPAN, 0, 0)), "wr2": ("wr", (16 * SPAN, 0, 0)),
          "fl": ("body", (-7.4, -1, 7)), "fr": ("body", (7.4, -1, 7)), "hl": ("body", (-7.6, -1, -6.5)), "hr": ("body", (7.6, -1, -6.5)),
          "n0": ("body", (0, 1.5, 11.5)), **{f"n{i}": (f"n{i - 1}", (0, 0, 6.2)) for i in range(1, NECKS)}, "head": (f"n{NECKS - 1}", (0, 0.4, 6.4)), "jaw": ("head", (0, -2.6, 1.4)), "lids": ("head", (0, 0, 0)),
          "t0": ("body", (0, 0.5, -11.5)), **{f"t{i}": (f"t{i - 1}", (0, 0, -6.2)) for i in range(1, TAILS)}}
LATE = {**{f"n{i}": 0.03 * i for i in range(NECKS)}, "head": 0.13, "wl2": 0.07, "wr2": 0.07, **{f"t{i}": 0.05 * i for i in range(TAILS)}}  # the far ends follow
YOUNG = {"head": 1.55, "jaw": 1.55, "lids": 1.55, "n": 0.55, "t": 0.72, "wl": 0.62, "wr": 0.62, "fl": 1.0, "fr": 1.0}  # the parts of a baby, against those of a grown one
RAISED = {"n0": -34, "n1": -14, "n2": 4, "n3": 16, "n4": 18, "head": 8}  # degrees
MOUTH = (0, -3.4, 13.0)  # where fire leaves it, in its head


# --- poses ---------------------------------------------------------------------------------------------------------------
def _pose(at, turn, necks, head=(0, 0, 0), jaw=0, lid=0.0, wing=(0, 0, 0), wing2=(0, 0, 0), legs=((0, 0, 0),) * 2, tails=(), other=None) -> dict:
    """Turns are (pitch, yaw, roll): pitch + bows forward, yaw + looks to its left. Wings are given for the right one. `legs` = (front, hind), `other` = the same for the right side."""
    twin = lambda v: (v[0], -v[1], -v[2])
    q = {"body": turn, "head": head, "jaw": (jaw, 0, 0), "wr": wing, "wl": twin(wing), "wr2": wing2, "wl2": twin(wing2), "fl": legs[0], "hl": legs[1], "fr": (other or legs)[0], "hr": (other or legs)[1]}
    q |= {f"n{i}": v for i, v in enumerate(necks)} | {f"t{i}": v for i, v in enumerate(tails)}
    return {"at": at, "turn": q, "lid": lid}


def _wing(up, sweep=0.0) -> tuple:
    """The turn of the right wing whose arm points `up` degrees above level, its skin hanging in the plane that faces forward; `sweep` swings it back."""
    a, k = math.radians(up), math.radians(sweep)
    x, y = np.array([math.cos(a) * math.cos(k), math.sin(a), -math.cos(a) * math.sin(k)]), np.array([-math.sin(k), 0, -math.cos(k)])
    y = y - x * float(x @ y)
    y /= np.linalg.norm(y)
    R = np.stack([x, y, np.cross(x, y)], 1)
    return tuple(round(math.degrees(v), 2) for v in (math.asin(max(-1.0, min(1.0, -R[1, 2]))), math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1])))


_curl = [(6, 22, 0)] + [(0, 22, 0)] * 4 + [(0, 18, 0)] * 2
_swish = lambda k: [(-4, 10 * k, 0), (-6, 14 * k, 0), (-6, 16 * k, 0), (-4, 10 * k, 0), (4, -8 * k, 0), (8, -18 * k, 0), (8, -22 * k, 0)]
_fold, _fold2 = (-72, 80, 0), (0, 0, 172)
_steady = lambda a: ((a, 0, 0), (a, 0, 0))
_nest = [(8, -20, 0), (6, -24, 0), (0, -22, 0), (0, -16, 0)]
# Places are studs from the nest: x to its left, z the way it looks when it stands. Asleep it lies round the nest, its chin on the floor beside it.
POSES = {
    "sleep": _pose((-4, 6.2, -18), (0, 72, 0), [*_nest, (-15.1, -14, 0)], (10.3, -12, 9.1), 0, 0, _fold, _fold2, ((-82, 0, 0), (-60, 0, 0)), _curl),
    "breathe": _pose((-4, 7.0, -18), (-2, 72, 0), [(9, -20, 0), (6, -24, 0), (1, -22, 0), (0, -16, 0), (-8.2, -14, 0)], (0.3, -12, 10.3), 1, 0, (-68, 79, 0), _fold2, ((-80, 0, 0), (-58, 0, 0)), _curl),
    "wake": _pose((-4, 6.6, -18), (-2, 70, 0), [(6, -20, 0), (5, -24, 0), (0, -22, 0), (0, -16, 0), (-8, -14, 0)], (-4, -18, -6), 0, 1, _fold, _fold2, ((-82, 0, 0), (-60, 0, 0)), _curl),
    "guard": _pose((-4, 7.6, -20), (-2, 66, 0), [(-2, -20, 0), (6, -24, 0), (6, -22, 0), (2, -16, 0), (-6, -14, 0)], (0, -6, 0), 0, 0.85, (-68, 76, 4), (0, 0, 170), ((-70, 0, 0), (-50, 0, 0)), _curl),
    "loom": _pose((-1, 10.8, -42), (-4, 24, 0), [(-16, -10, 0), (-6, -10, 0), (8, -8, 0), (8, 2, 0), (4, 4, 0)], (2, 2, 5), 7, 0.8, (-60, 62, 10), (0, 0, 150), _steady(2), _swish(0.7)),
    "windup": _pose((-1, 12.2, -44), (-20, 22, 0), [(-36, -8, 0), (-16, -6, 0), (4, -4, 0), (20, -2, 0), (22, 0, 0)], (2, 0, 0), 8, 0.8, _wing(20, 50), (0, 60, 0), _steady(22), _swish(-0.6)),
    "roar": _pose((-1, 12.0, -36), (-14, 14, 0), [(-22, -6, 0), (-6, -6, 0), (12, -2, 0), (18, -2, 0), (14, 0, 0)], (2, 0, 0), 56, 1, _wing(48, 8), (0, 26, 0), _steady(14), _swish(1.2)),
    "roar2": _pose((-1, 11.8, -35), (-12, 12, 0), [(-20, -8, 0), (-6, -4, 0), (13, 0, 0), (19, 3, 0), (14, 4, 0)], (4, 5, 9), 49, 1, _wing(38, 14), (0, 36, 0), _steady(12), _swish(0.8)),
    "step-left": _pose((-1, 11.0, -30), (1, 8, 4), [(-22, -8, 0), (-2, -6, 0), (16, -2, 0), (24, 0, 0), (12, 2, 0)], (-4, 4, -6), 8, 0.9, _wing(26, 40), (0, 50, 0), ((-34, 0, 0), (26, 0, 0)), _swish(1.0), ((26, 0, 0), (-32, 0, 0))),
    "step-pass-left": _pose((-1, 12.4, -30), (-3, 8, 2), [(-24, -6, 0), (-6, -5, 0), (14, -2, 0), (24, 0, 0), (14, 1, 0)], (0, 2, -2), 5, 0.9, _wing(34, 40), (0, 55, 0), ((-2, 0, 0), (-4, 0, 0)), _swish(0.3), ((-10, 0, 0), (8, 0, 0))),
    "step-right": _pose((-1, 11.0, -30), (1, 8, -4), [(-22, -4, 0), (-2, -4, 0), (16, -2, 0), (24, 0, 0), (12, 0, 0)], (-4, 0, 6), 8, 0.9, _wing(26, 40), (0, 50, 0), ((26, 0, 0), (-32, 0, 0)), _swish(-1.0), ((-34, 0, 0), (26, 0, 0))),
    "step-pass-right": _pose((-1, 12.4, -30), (-3, 8, -2), [(-24, -6, 0), (-6, -5, 0), (14, -2, 0), (24, 0, 0), (14, 1, 0)], (0, 2, 2), 5, 0.9, _wing(34, 40), (0, 55, 0), ((-10, 0, 0), (8, 0, 0)), _swish(-0.3), ((-2, 0, 0), (-4, 0, 0))),
    "inhale": _pose((-1, 12.6, -28), (-12, 14, 0), [(-34, -6, 0), (-18, -4, 0), (12, 0, 0), (26, 0, 0), (26, 0, 0)], (14, 0, 0), 18, 0.7, _wing(56, 24), (0, 30, 0), _steady(18), _swish(-1)),
    "fire": _pose((-1, 11.4, -25), (-4, 10, 0), [(-34, -4, 0), (-20, -2, 0), (12, 0, 0), (28, 0, 0), (32, 0, 0)], (16, 0, 0), 46, 1, _wing(30, 20), (0, 20, 0), _steady(4), _swish(1.4)),
    "fire2": _pose((-1, 11.2, -24.5), (-2, 9, 0), [(-33, -5, 0), (-20, -3, 0), (13, 0, 0), (29, 1, 0), (32, 1, 0)], (17, 2, -5), 41, 1, _wing(40, 24), (0, 32, 0), _steady(2), _swish(1.0)),
    "proud": _pose((-1, 12.2, -27), (-8, 14, 0), [(-34, -8, 0), (-20, -6, 0), (10, -4, 0), (28, -2, 0), (28, 0, 0)], (14, 2, 6), 3, 0.75, _wing(35, 45), (0, 70, 0), _steady(8), _swish(0.4)),
    "sniff": _pose((-2, 12, -21), (3, 6, 0), [(-14, -4, 0), (-2, -4, 0), (14, -2, 0), (20, 2, 0), (14, 4, 0)], (0, 4, 6), 2, 0.9, (-60, 62, 10), (0, 0, 150), _steady(-3), _swish(0.4)),
    "tilt": _pose((-2, 12, -21), (3, 6, 0), [(-14, -4, 0), (-2, -4, 0), (14, -2, 0), (20, 2, 0), (14, 4, 0)], (3, 14, -13), 0, 0.9, (-60, 62, 10), (0, 0, 150), _steady(-3), _swish(0.4)),
    "snort": _pose((-2, 12, -20.4), (4, 6, 0), [(-14, -4, 0), (0, -4, 0), (15, -2, 0), (21, 2, 0), (14, 4, 0)], (-7, 4, 2), 20, 1, (-58, 60, 12), (0, 0, 148), _steady(-4), _swish(0.4)),
}
STANDS = ("loom", "windup", "roar", "roar2", "step-left", "step-right", "step-pass-left", "step-pass-right", "inhale", "fire", "fire2", "proud", "sniff", "tilt", "snort")


# --- bodies --------------------------------------------------------------------------------------------------------------
class _Blocks:
    """Clean blocks with studs, for a game made of them."""

    def __init__(self, c, eye="#FFD21E", glow="#FFB030"):
        self.c, self.eye, self.glow = c, eye, glow

    def new(self, seed):
        from .sculpt import Model
        return Model(seed)

    def studs(self, m, w, l, y, z, step=2.0, skip=0.0):
        nx, nz = max(1, int(w // step)), max(1, int(l // step))
        for i in range(nx):
            for j in range(nz):
                x = (i - (nx - 1) / 2) * step
                if abs(x) >= skip:
                    m.box((1.1, 0.36, 1.1), (x, y + 0.18, z + (j - (nz - 1) / 2) * step))

    def body(self):
        m, c = self.new(1), self.c
        m.part("skin", c["skin"]).box((15, 11, 20), (0, 0, 0)).box((12, 9, 5), (0, 0.5, 11)).box((13, 3, 16), (0, 6.5, -1)).box((10, 8, 4), (0, 0.8, -11))
        self.studs(m, 13, 16, 8.0, -1, skip=1.5)
        m.part("belly", c["belly"]).box((10, 2, 19), (0, -5.6, 1)).box((9, 7.5, 1.4), (0, -1.5, 13.4)).box((9.6, 1, 1.6), (0, -3.0, 13.6)).box((9.6, 1, 1.6), (0, 0.4, 13.6))
        m.part("dark", c["dark"])
        for i, z in enumerate((6, 1.5, -3, -7.5)):
            m.box((1.6, 3.2 - 0.3 * i, 2.8), (0, 9.2, z)).box((1.6, 1.6, 1.6), (0, 11.2 - 0.3 * i, z - 0.9))
        for z in (5, -1, -7):
            m.box((15.2, 1.2, 1.2), (0, 3.5, z))
        return m

    def neck(self, i):
        w, L, m, c = 8.6 - 0.45 * i, 7.4, self.new(2 + i), self.c
        m.part("skin", c["skin"]).box((w, w, L), (0, 0, L / 2 - 0.6))
        self.studs(m, w, L, w / 2, L / 2 - 0.4, skip=1.2)
        m.part("dark", c["dark"]).box((1.4, 2.4, 2.4), (0, w / 2 + 1.1, 3.4)).box((1.4, 1.3, 1.3), (0, w / 2 + 2.8, 2.7)).box((w + 0.2, 1.1, 1.1), (0, w * 0.18, 2.4))
        m.part("belly", c["belly"]).box((w * 0.7, 1.2, L * 0.44), (0, -w / 2 - 0.2, 1.3)).box((w * 0.7, 1.2, L * 0.44), (0, -w / 2 - 0.2, 5.0))
        return m

    def plates(self, i):
        w, m = 8.6 - 0.45 * i, self.new(9)
        m.part("glow-plate", self.glow).box((w * 0.74, 1.3, 2.96), (0, -w / 2 - 0.3, 1.3)).box((w * 0.74, 1.3, 2.96), (0, -w / 2 - 0.3, 5.0))
        return m

    def head(self):
        m, c = self.new(20), self.c
        m.part("skin", c["skin"]).box((10.4, 7, 8.6), (0, 0.4, 3.4)).box((8.4, 3.6, 8), (0, -0.7, 11)).box((8.6, 1.4, 2.6), (0, 1.5, 13.4)).box((1.8, 4, 3), (-5.6, 0.2, 0.6)).box((1.8, 4, 3), (5.6, 0.2, 0.6))
        self.studs(m, 8, 7, 3.9, 3, skip=1.2)
        for x in (-2, 2):
            for z in (8.6, 10.6):
                m.box((1.1, 0.36, 1.1), (x, 1.28, z))
        m.part("dark", c["dark"]).box((3.6, 1.3, 5.2), (-3.5, 4.2, 5.6)).box((3.6, 1.3, 5.2), (3.5, 4.2, 5.6)).box((1.4, 2.4, 3), (0, 4.6, 1.5)).box((1.4, 1.6, 1.6), (0, 6.2, 0.6)).box((1.3, 0.9, 1.0), (-2.2, 1.9, 14.8)).box((1.3, 0.9, 1.0), (2.2, 1.9, 14.8))
        for q in (-1, 1):
            m.box((2.4, 1.6, 1.6), (q * 7.0, 1.2, -0.6)).box((1.6, 1.2, 1.2), (q * 8.4, 1.8, -1.4)).box((2.2, 1.4, 1.4), (q * 6.8, -1.6, -0.4))
        m.part("bone", c["bone"])
        for q in (-1, 1):
            m.box((2.2, 3.0, 2.4), (q * 3.6, 5.0, -0.2)).box((1.9, 2.6, 2.4), (q * 4.0, 7.2, -1.6)).box((1.5, 2.4, 2.2), (q * 4.5, 9.0, -3.2)).box((1.0, 2.0, 1.6), (q * 4.9, 10.4, -4.8))
            for z, h in ((14.4, 1.8), (12.4, 1.2), (10.4, 1.4), (8.4, 1.0)):
                m.box((0.9, h, 1.0), (q * 3.6, -2.5 - h / 2, z))
        for x in (-1.6, 0, 1.6):
            m.box((0.9, 1.1, 0.9), (x, -3.0, 14.5))
        m.part("maw", c["maw"]).box((7.4, 0.5, 9), (0, -2.6, 9))
        return m

    def jaw(self):
        m, c = self.new(21), self.c
        m.part("dark", c["dark"]).box((8.2, 1.8, 12.6), (0, -0.9, 6.2)).box((9.4, 2.4, 3), (0, -0.6, 0.8))
        for q in (-1, 1):  # cheeks: the jaw hangs in the head and not under it
            m.part("skin", c["skin"]).box((1.0, 3.6, 3.2), (q * 4.9, 0.6, 0.9))
        for z in (2.1, 4.8, 7.5, 10.2):
            m.part("belly", c["belly"]).box((6.4, 0.9, 2.2), (0, -2.05, z))
        m.part("tongue", "#F0608A").box((3.6, 0.8, 8.6), (0, 0.3, 6.4))
        m.part("bone", c["bone"])
        for q in (-1, 1):
            for z, h in ((11.8, 1.9), (9.6, 1.2), (7.4, 1.4)):
                m.box((0.9, h, 0.9), (q * 3.3, h / 2, z))
        return m

    def eyes(self):
        m = self.new(22)
        for q in (-1, 1):
            m.part("glow-eye", self.eye).box((2.6, 2.6, 2.8), (q * 4.3, 1.9, 6.8))
        return m

    def pupils(self):
        m = self.new(24)
        for q in (-1, 1):
            m.part("pupil", "#0C0202").box((1.0, 2.4, 1.0), (q * 5.35, 1.9, 7.95))
            m.part("shine", "#FFFFFF").box((0.42, 0.6, 0.42), (q * 5.72, 2.45, 8.32))
        return m

    def lids(self):
        m = self.new(23)
        for q in (-1, 1):
            m.part("skin", self.c["skin"]).box((3.7, 2.9, 3.6), (q * 4.35, 1.9, 6.95))
            m.part("dark", self.c["dark"]).box((3.8, 0.45, 3.7), (q * 4.35, 0.75, 6.95))
            m.part("lash", "#1A0505").box((3.95, 0.5, 3.0), (q * 4.35, 1.05, 6.95)).box((3.95, 0.9, 0.5), (q * 4.35, 1.4, 5.55)).box((3.95, 0.9, 0.5), (q * 4.35, 1.4, 8.35))  # a shut eye is a dark curve
        return m

    def wing(self, part, q):
        m, c, n = self.new(30 + part), self.c, 8 if part == 1 else 10
        m.part("dark", c["dark"]).box((n * 2 + 0.6, 1.9, 1.9), (q * n, 0, 0)).box((1.5, 3.4, 1.5), (q * n * 2, 1.6, 0.6)).box((1, 2, 1), (q * n * 2, 3.8, 1.2))
        for i, d in enumerate(WINGS[part]):
            m.part(f"web-{i % 2}", c["web"][i % 2]).box((2, 0.7, d), (q * (1 + 2 * i), 0, -d / 2 - 0.5))
            if part == 2 and i % 3 == 0 or part == 1 and i == 7:
                m.part("dark", c["dark"]).box((0.9, 1.1, d + 1.4), (q * (1 + 2 * i), 0, -d / 2 - 0.8))
        return m

    def tail(self, i):
        w, L, m, c = 8 - 0.95 * i, 7.2, self.new(40 + i), self.c
        m.part("skin", c["skin"]).box((w, w * 0.9, L), (0, 0, -L / 2 + 0.6))
        self.studs(m, w, L, w * 0.45, -L / 2 + 0.4, skip=1.2)
        m.part("dark", c["dark"]).box((1.3, 2.2 - 0.15 * i, 2.2), (0, w * 0.45 + 0.9, -3))
        m.part("belly", c["belly"]).box((w * 0.7, 0.9, L * 0.8), (0, -w * 0.45 - 0.1, -L / 2 + 0.6))
        if i == TAILS - 1:
            m.part("dark", c["dark"]).box((6, 1.6, 2.4), (0, 0, -7)).box((4, 1.6, 2.4), (0, 0, -9)).box((1.8, 1.6, 2.4), (0, 0, -11)).box((8, 1.6, 1.6), (0, 0, -5.4))
        return m

    def leg(self, front):
        L, m, c = 12.5 if front else 9.5, self.new(50 + front), self.c
        m.part("skin", c["skin"]).box((5, L * 0.62, 5.6) if front else (5.6, 8.5, 9), (0, -L * 0.25, 0)).box((4.2, L * 0.5, 4.4), (0, -L * 0.7, 0)).box((5.4, 2.2, 7), (0, -L + 0.6, 1.4))
        m.part("bone", c["bone"])
        for x in (-1.8, 0, 1.8):
            m.box((1.1, 1.3, 1.8), (x, -L + 0.2, 5.4))
        return m


WINGS = {1: [9, 11, 12, 12.5, 13, 13.5, 14, 15], 2: [16, 15, 16.5, 13, 14, 10.5, 11, 7, 7, 3]}


class _Flesh(_Blocks):
    """Rounded bodies with scales, horns and skin, for every other style; `lowpoly` cuts them into facets by itself."""

    def limb(self, m, path, radius, around=14, squash=1.0, rings=12):
        """A closed, rounded piece."""
        P, r = [np.array(p, float) for p in path], list(radius)
        a, b = P[0] - P[1], P[-1] - P[-2]
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        P = [P[0] + a * r[0] * 0.62, P[0] + a * r[0] * 0.42, *P, P[-1] + b * r[-1] * 0.42, P[-1] + b * r[-1] * 0.62]
        r = [0.02, r[0] * 0.72, *r, r[-1] * 0.72, 0.02]
        return m.tube(P, r, around=around, squash=squash, smooth_path=rings + 6)

    def scales(self, m, z0, z1, w, y, rows=3):
        """Dark scales that lie over each other along a back."""
        for i, z in enumerate(np.linspace(z0, z1, rows)):
            for q in (-1, 0, 1):
                m.feather((q * w * 0.34, y - abs(q) * w * 0.10, z), (q * 0.25, 0.10, -1), (q * 0.4, 1, 0), length=w * 0.42, width=w * 0.30, curl=0.15)

    def body(self):
        m, c = self.new(1), self.c
        self.limb(m.part("skin", c["skin"]), [(0, 0.6, -13), (0, 0.8, -7), (0, 0.6, 1), (0, 0.6, 8), (0, 1.2, 13)], [4.6, 7.6, 8.2, 7.4, 4.8], 20, 0.86, 18)
        self.limb(m.part("belly", c["belly"]), [(0, -2.2, -8), (0, -2.8, 1), (0, -1.6, 9), (0, 0.2, 13.4)], [4.4, 5.6, 5.4, 3.6], 16, 0.8, 14)
        m.part("dark", c["dark"])
        self.scales(m, 8, -10, 15, 7.0, 5)
        for i, z in enumerate((9, 5, 1, -3, -7, -11)):
            m.spike((0, 6.2 - 0.1 * i, z), (0, 11.4 - 0.4 * abs(i - 2), z - 2.6), 1.3, 6, (0, 0, 0.5))
        return m

    def neck(self, i):
        w, L, m, c = 8.6 - 0.45 * i, 7.4, self.new(2 + i), self.c
        self.limb(m.part("skin", c["skin"]), [(0, 0, -0.6), (0, 0, L / 2), (0, 0, L - 0.8)], [w * 0.52, w * 0.51, w * 0.49], 16, 1.0, 9)
        m.part("belly", c["belly"])
        for z in (0.4, 2.6, 4.8):
            self.limb(m, [(0, -w * 0.20, z), (0, -w * 0.19, z + 1.9)], [w * 0.37, w * 0.36], 14, 1.0, 5)
        m.part("dark", c["dark"])
        self.scales(m, 6, 1, w, w * 0.46, 3)
        m.spike((0, w * 0.44, 4.0), (0, w / 2 + 3.2, 1.8), 0.9, 6, (0, 0, 0.4))
        return m

    def plates(self, i):
        w, m = 8.6 - 0.45 * i, self.new(9)
        m.part("glow-plate", self.glow)
        for z in (0.4, 2.6, 4.8):
            self.limb(m, [(0, -w * 0.22, z), (0, -w * 0.21, z + 1.9)], [w * 0.36, w * 0.35], 14, 1.0, 5)
        return m

    def head(self):
        m, c = self.new(20), self.c
        self.limb(m.part("skin", c["skin"]), [(0, 0.2, -1.5), (0, 0.8, 2.6), (0, 0.7, 6.4), (0, -0.4, 10), (0, -0.7, 13.4)], [3.6, 4.9, 4.5, 3.4, 2.9], 18, 0.80, 18)
        for q in (-1, 1):
            self.limb(m, [(q * 1.7, 1.3, 12.2), (q * 1.8, 1.2, 14.6)], [1.1, 0.9], 10, 1.0, 5)
        m.part("dark", c["dark"])
        for q in (-1, 1):
            self.limb(m, [(q * 2.2, 3.4, 9.2), (q * 3.8, 4.0, 6.4), (q * 4.4, 3.4, 2.6)], [0.7, 1.15, 0.9], 10, 0.8, 8)
            m.spike((q * 1.9, 1.6, 15.2), (q * 2.2, 1.5, 15.9), 0.45, 6)
            for k, (y, z, l) in enumerate(((1.6, 0.4, 5.0), (-0.6, 0.0, 4.2), (-2.4, 0.4, 3.2))):
                m.spike((q * 3.8, y, z), (q * (4.6 + l * 0.8), y + 0.6 - 0.8 * k, z - l), 0.9, 6, (0, 0.3, 0))
        self.scales(m, 7, 0, 8, 4.2, 3)
        m.part("bone", c["bone"])
        for q in (-1, 1):
            m.tube([(q * 2.8, 3.4, 0.8), (q * 3.8, 6.2, -1.6), (q * 4.8, 8.4, -5.2), (q * 5.2, 9.6, -9.2)], [1.35, 1.05, 0.7, 0.05], around=10, smooth_path=14)
            for z, h in ((14.2, 2.4), (12.6, 1.5), (11.0, 1.9), (9.4, 1.3), (7.8, 1.5)):
                x = q * (2.0 if z > 13 else 2.7 + (12 - z) * 0.10)
                m.spike((x, -2.1, z), (x * 1.02, -2.4 - h, z - 0.3), 0.42, 6, (0, 0, 0.15))
        m.part("maw", c["maw"])
        self.limb(m, [(0, -1.5, 3.4), (0, -1.9, 8), (0, -1.8, 12.6)], [2.9, 2.6, 2.0], 12, 0.5, 8)
        return m

    def jaw(self):
        m, c = self.new(21), self.c
        self.limb(m.part("skin", c["skin"]), [(0, 0.2, 0.2), (0, -0.7, 4), (0, -0.9, 8.6), (0, -0.6, 12)], [3.4, 3.2, 2.6, 1.9], 16, 0.46, 14)
        self.limb(m.part("belly", c["belly"]), [(0, -1.2, 1.6), (0, -1.6, 6), (0, -1.4, 10.6)], [2.5, 2.3, 1.6], 14, 0.42, 10)
        self.limb(m.part("tongue", "#C8405E"), [(0, 0.7, 2.5), (0, 0.9, 6.5), (0, 0.7, 10)], [1.5, 1.5, 0.8], 10, 0.35, 8)
        m.part("bone", c["bone"])
        for q in (-1, 1):
            for z, h in ((12.0, 2.2), (10.4, 1.4), (8.8, 1.7), (7.2, 1.2)):
                x = q * (1.5 if z > 11.5 else 2.3 + (10 - z) * 0.08)
                m.spike((x, 0.1, z), (x, 0.4 + h, z - 0.2), 0.38, 6, (0, 0, 0.12))
        return m

    def _ball(self, m, at, r):
        a = np.linspace(-math.pi / 2, math.pi / 2, 9)
        with m.place(at=at):
            m.revolve([(max(0.0, r * math.cos(q)), r * math.sin(q)) for q in a], around=14)

    def eyes(self):
        m = self.new(22).part("glow-eye", self.eye)
        for q in (-1, 1):
            self._ball(m, (q * 3.3, 1.9, 6.4), 1.45)
        return m

    def pupils(self):
        m = self.new(24)
        for q in (-1, 1):
            with m.part("pupil", "#0C0202").place(at=(q * 4.42, 2.0, 7.05), turn=(0, q * 58, 0)):
                self.limb(m, [(0, -0.7, 0), (0, 0.7, 0)], [0.24, 0.24], 8, 1.0, 4)
            self._ball(m.part("shine", "#FFFFFF"), (q * 4.55, 2.5, 7.3), 0.2)
        return m

    def lids(self):
        m = self.new(23).part("skin", self.c["skin"])
        for q in (-1, 1):
            self._ball(m, (q * 3.25, 1.9, 6.3), 1.72)
        return m

    def wing(self, part, q):
        m, c, n = self.new(30 + part), self.c, 8 if part == 1 else 10
        m.part("dark", c["dark"]).tube([(0, 0, 0), (q * n, 0.5, 0.6), (q * n * 2, 0, 0)], [1.5, 1.2, 1.0] if part == 1 else [1.1, 0.75, 0.2], around=10, smooth_path=10)
        m.spike((q * n * 2 if part == 1 else 0, 0.6, 0.4), (q * n * 2 if part == 1 else 0, 4.6, 2.2), 0.7, 6, (0, 0, 0.6))
        D = np.array(WINGS[part], float)
        X = np.linspace(0, 2 * n, 33)
        d = np.interp(X, 1 + 2 * np.arange(n), D)
        bones = [7.5 * 2] if part == 1 else [0, 6, 12, 18]
        d *= 1 - 0.16 * np.abs(np.sin(np.pi * X / (6 if part == 2 else 7.5)))  # hollow between the bones
        grid = [[(q * x, -1.1 * math.sin(math.pi * v) * (0.6 + 0.4 * math.sin(math.pi * x / n)), -v * (dd + 0.6)) for v in np.linspace(0, 1, 7)] for x, dd in zip(X, d)]
        m.part("web", c["web"][0]).sheet(grid if q > 0 else grid[::-1])
        m.part("dark", c["dark"])
        for x in bones:
            dd = float(np.interp(x, 1 + 2 * np.arange(n), D)) + 1.2
            m.tube([(q * x, 0, 0), (q * x, -0.7, -dd * 0.5), (q * x, 0, -dd)], [0.55, 0.4, 0.05], around=8, smooth_path=8)
        return m

    def tail(self, i):
        w, L, m, c = 8 - 0.95 * i, 7.2, self.new(40 + i), self.c
        v = max(1.2, w - 0.95)
        self.limb(m.part("skin", c["skin"]), [(0, 0, 0.4), (0, 0, -L / 2), (0, 0, -L + 1)], [w * 0.5, (w + v) * 0.25, v * 0.5], 14, 0.94, 9)
        self.limb(m.part("belly", c["belly"]), [(0, -w * 0.16, 0), (0, -w * 0.15, -L + 1.2)], [w * 0.40, v * 0.40], 12, 0.94, 6)
        m.part("dark", c["dark"])
        self.scales(m, 0.5, -4, w, w * 0.42, 3)
        m.spike((0, w * 0.38, -2), (0, w * 0.45 + 2.4 - 0.12 * i, -4.4), 0.8, 6, (0, 0, 0.4))
        if i == TAILS - 1:
            m.spike((0, 0, -5), (0, 0, -14), 1.3, 6)
            for q in (-1, 1):
                m.spike((q * 0.5, 0, -6), (q * 5.4, 0.2, -10.4), 1.1, 6, (q * 0.8, 0, 0.6))
        return m

    def leg(self, front):
        L, m, c = 12.5 if front else 9.5, self.new(50 + front), self.c
        m.part("skin", c["skin"])
        self.limb(m, [(0, 1.0, 0), (0, -L * 0.42, 0.6 if front else 2.6)], [3.1, 2.3] if front else [4.4, 3.0], 14, 1.0, 8)
        self.limb(m, [(0, -L * 0.42, 0.6 if front else 2.6), (0, -L + 1.4, -0.4)], [2.2 if front else 2.6, 1.5], 12, 1.0, 8)
        self.limb(m, [(0, -L + 1.1, -0.6), (0, -L + 0.9, 3.0)], [1.7, 1.5], 12, 0.8, 6)
        m.part("dark", c["dark"])
        m.spike((0, -L * 0.42, -1.2), (0, -L * 0.36, -4.2), 0.8, 6)
        m.part("bone", c["bone"])
        for x in (-1.5, 0, 1.5):
            m.spike((x, -L + 1.0, 3.4), (x * 1.25, -L + 0.1, 6.4), 0.62, 6, (0, 0.4, 0))
        return m


# --- the beast in a scene ------------------------------------------------------------------------------------------------
class Dragon:
    """What `s.dragon` gives back. Its deeds take a moment and give back when they are over; they may follow each other as closely as they return."""

    def __init__(self, scene, name, nest, yaw, size, colors, eye, start, end, pose, baby=False):
        self.baby = baby
        self.s, self.name, self.nest, self.yaw, self.K, self.c, self.eye, self.start, self.end = scene, name, np.array(nest, float), yaw, size, colors, eye, start, end
        self.keys = [(0.0, pose, "smooth")]
        self.way: list = [[0.0, 0.0, 0.0]]  # when, how far ahead it has walked, how far to its left
        self.layers: dict = {}
        self.own: dict = {}  # poses aimed at somebody

    def _k(self, joint) -> float:
        """How large this part is: a young one has a big head, small wings and a short neck."""
        return self.K * (YOUNG.get(joint.rstrip("0123456789"), 1.0) if self.baby else 1.0)

    def _body(self, pose) -> tuple:
        """Where its body is in a pose: a grown one stands behind its nest, a young one in it."""
        x, y, z = pose["at"]
        return (x, y, (z + 28) * 0.3 - 12) if self.baby else (x, y, z)

    def _angle(self, pose, joint) -> tuple:
        """How a joint is turned in a pose. A young one holds its head higher, on a neck like an S."""
        v = pose["turn"].get(joint, (0, 0, 0))
        return (v[0] + RAISED.get(joint, 0), v[1], v[2]) if self.baby else tuple(v)

    def _hangs(self, joint) -> np.ndarray:
        """Where a joint sits on the one that carries it, in studs."""
        parent, off = JOINTS[joint]
        k = self._k("t" if joint[0] == "t" and joint != "t0" else "n" if joint == "head" or joint[0] == "n" and joint != "n0" else parent or "body")
        return np.array(off, float) * k

    # -- where it is ------------------------------------------------------------------------------------------------------
    def _turn(self, joint, t):
        return euler_yxz(self.s._worth(self.layers[joint]["turn"], t, 3))

    def at(self, joint="head", off=(0, 0, 0), t=0.0) -> tuple:
        """Where a place on it is at a moment, in studs of the scene: joints body, n0 to n4, head, jaw, wl, wr, fl, fr, hl, hr, t0 to t6; `off` = (to its left, up, forward) from that joint, in the size it is modelled in."""
        t, chain, j = self.s.time(t), [], joint
        while j:
            chain.append(j)
            j = JOINTS[j][0]
        R = euler_yxz((0, self.yaw, 0))
        o = self.nest + np.array(self.s._worth(self.layers["root"]["keys"], t, 3), float)
        for j in reversed(chain):
            o = o + R @ (self._hangs(j) + np.array(self.s._worth(self.layers[j]["keys"], t, 3), float))
            R = R @ self._turn(j, t)
        return tuple(round(float(v), 3) for v in o + R @ (np.array(off, float) * self._k(joint)))

    def _stands(self, pose, way, joint, off=(0, 0, 0)):
        """Where a place on it would be in a pose, `way` = (ahead, aside) it has walked, and which way that joint looks."""
        chain, j = [], joint
        while j:
            chain.append(j)
            j = JOINTS[j][0]
        R = euler_yxz((0, self.yaw, 0))
        o = self.nest + R @ (np.array((way[1], 0, way[0]), float) + np.array(self._body(pose), float) * self.K)
        for j in reversed(chain):
            o = o + R @ (self._hangs(j) * (j != "body"))
            R = R @ euler_yxz(self._angle(pose, j))
        return o + R @ (np.array(off, float) * self._k(joint)), R[:, 2]

    def _aimed(self, name, who, far=None, dip=True) -> tuple:
        """This pose, turned so that its mouth looks exactly at a place, and how far it must walk for it to be `far` = (least, most) studs from its mouth. The aim is found by trying: it is a chain of eight joints."""
        C, way = np.array(who, float), list(self.way[-1][1:])
        q = json.loads(json.dumps(POSES[name]))
        front = euler_yxz((0, self.yaw, 0))[:, 2]
        for _ in range(14):
            M, look = self._stands(q, way, "head", MOUTH)
            d = C - M
            if far:
                flat = float(np.hypot(d[0], d[2])) * (1 if d @ front > 0 else -1)
                step = flat - far[1] * self.K if flat > far[1] * self.K else flat - far[0] * self.K if flat < far[0] * self.K else 0.0
                way[0] += step
                d = d - front * step
            side = lambda y: self._off(q, way, y, C)
            now = q["turn"]["body"][1]
            miss = side(now)
            grows = (side(now + 1.0) - miss) or -1.0  # the mouth is far from its feet: a small turn moves it a long way
            q["turn"]["body"][1] += max(-14, min(14, -miss / grows if abs(grows) > 0.3 else miss * 0.5))
            d = d / (np.linalg.norm(d) or 1.0)
            if dip:
                q["turn"]["head"][0] += max(-20, min(20, math.degrees(math.asin(max(-1, min(1, look[1]))) - math.asin(max(-1, min(1, d[1])))))) * 0.7
        q["turn"]["head"][0] = max(-40, min(46, q["turn"]["head"][0]))
        mine = f"{name}@{len(self.own)}"
        self.own[mine] = q
        return mine, way

    def _off(self, pose, way, yaw, C) -> float:
        """How many degrees the mouth looks past a place, seen from above, when the body is turned by `yaw`."""
        turn = {**pose["turn"], "body": [pose["turn"]["body"][0], yaw, pose["turn"]["body"][2]]}
        M, look = self._stands({**pose, "turn": turn}, way, "head", MOUTH)
        d = C - M
        return (math.degrees(math.atan2(d[0], d[2]) - math.atan2(look[0], look[2])) + 180) % 360 - 180

    def _go(self, t, seconds, way) -> None:
        """It shifts its weight to there, without a step, when that is only a little."""
        if abs(way[0] - self.way[-1][1]) + abs(way[1] - self.way[-1][2]) > 0.3:
            self.way += [[t, *self.way[-1][1:]], [t + seconds, *way]]

    def mouth(self, t) -> tuple:
        """Where its fire leaves it."""
        return self.at("head", MOUTH, t)

    # -- what it does -----------------------------------------------------------------------------------------------------
    def pose(self, at, name, ease="ease-in-out") -> "Dragon":
        """It is in this pose at that moment. Poses: sleep, breathe, wake, guard (lying); loom, windup, roar, roar2, step-left, step-right, inhale, fire, fire2, proud, sniff, tilt, snort (standing)."""
        if name not in POSES and name not in self.own:
            raise FlameError(f"A dragon has no pose '{name}'.", "unknown-pose", fix="Poses: " + ", ".join(k for k in POSES if "pass" not in k))
        t = self.s.time(at)
        self.keys = sorted([k for k in self.keys if abs(k[0] - t) > 0.02] + [(t, name, ease)], key=lambda k: k[0])
        self._write()
        return self

    def _was(self, t) -> str:
        return [k for k in self.keys if k[0] <= t + 1e-6][-1][1]

    def _hold(self, t) -> None:
        """It keeps the pose it has until then, so that the next deed starts there and not long before."""
        last = self._was(t)
        if t - max(k[0] for k in self.keys if k[0] <= t + 1e-6) > 0.05:
            self.pose(t, {"sleep": "sleep", "breathe": "sleep"}.get(last, last))

    def asleep(self, at, until) -> float:
        """It breathes in its sleep, slowly: its side rises, and warm air comes out of its nose."""
        t, end = self.s.time(at), self.s.time(until)
        n = max(1, round((end - t) / 1.6))
        for i in range(n):
            self.pose(t + (end - t) * (i + 0.5) / n, "breathe")
            self.pose(t + (end - t) * (i + 1) / n, "sleep")
        for i in range(n):  # it breathes out while its side sinks
            u = t + (end - t) * (i + (0.05 if i == 0 else 0.0) + 0.5 * (i > 0)) / n
            a, b = np.array(self.at("head", (0, 0.4, 15.5), u)), np.array(self.at("head", (0, 1.0, 26), u))
            self._huff(u, a, b, 12, 0.55)
        return end

    def born(self, at) -> float:
        """A young one (`baby=True`) that has just come out of its egg: it sits there small, shakes itself, looks to one side and the other, puts its head on one side and throws its wings open for the first time. 1.7 s. Then `roar`."""
        s, t = self.s, self.s.time(at)
        self._hold(t)
        side = lambda name, yaw, roll, bow=0: self._bent(name, head=(bow, yaw, roll))
        for u, name, ease in ((0.02, side("sniff", 0, 0, 12), "smooth"), (0.30, side("sniff", 14, 22, 6), "ease-in-out"), (0.42, side("sniff", -14, -22, 6), "ease-in-out"), (0.54, side("sniff", 10, 16, 2), "ease-in-out"), (0.68, side("tilt", 34, 0, -8), "ease-in-out"),
                              (0.92, side("tilt", 34, 0, -8), "smooth"), (1.10, side("tilt", -30, 8, -8), "ease-in-out"), (1.34, side("tilt", -30, 8, -8), "smooth"), (1.62, "proud", "back-out")):
            self.pose(t + u, name, ease)
        s.debris(t + 0.34, self.at("head", (0, 5, 4), t + 0.34), 10, (0.8 * self.K, 2.4 * self.K), (4, 12), 1.0, 44, (0.6, 1.0), radius=6 * self.K, material="SmoothPlastic", colors=["#F2F2E6", "#D8DCC8"])
        return t + 1.7

    def _bent(self, name, **joints) -> str:
        """A pose with some joints turned differently."""
        q, mine = json.loads(json.dumps(POSES[name])), f"{name}+{len(self.own)}"
        q["turn"].update({k: list(v) for k, v in joints.items()})
        self.own[mine] = q
        return mine

    def _huff(self, t, a, b, count, hard=1.0):
        """Air out of its nose, from `a` towards `b`."""
        s, K, way = self.s, self.K, tuple(float(v) for v in b - a)
        if s.style_name == "voxel":
            s.cubes(t, tuple(float(v) for v in a), ["#FFFFFF", "#E8ECEA", "#CFD6D2"], count, (0.45 * K, 1.1 * K), (12 * hard * K, 26 * hard * K), 0.2, -5, (0.45, 0.8), 1.0 * K, False, 20, way, 0.3, 1.8, floor=-99, name="huff", lumps=True)
        else:
            s.puff(t, tuple(float(v) for v in a), 5 * K, max(4, count // 2), (8 * hard * K, 20 * hard * K), 0.8, "#D9D4CC", 0.45, way=way, spread=16, reach=0.3)

    def wake(self, at, stand=True) -> float:
        """An eye opens; then the head comes up and it rises on its legs, earth falling off it. `stand=False` leaves it lying with open eyes. 1.5 s."""
        s, t = self.s, self.s.time(at)
        self._hold(t)
        self.pose(t + 0.40, "wake")
        if not stand:
            return t + 0.4
        self.pose(t + 0.72, "wake")
        self.pose(t + 1.45, "loom", "back-out")
        K, foot = self.K, self._ground("body", t + 1.2)
        for i in range(3):
            s.shake(t + 0.85 + 0.25 * i, 0.22 + 0.10 * i, 0.22)
            self._earth(t + 0.85 + 0.2 * i, foot, 16, (3, 11), 9 * K)
        s.dust(t + 1.3, foot, 30 * K, 12, (10, 24), 1.2)
        return t + 1.5

    def roar(self, at, seconds=1.2, power=1.0) -> float:
        """It rears back, throws its wings open and roars: rings of sound out of its mouth, wind and earth in every direction, the picture shakes. It must be on its legs (`wake` before it)."""
        s, t, K = self.s, self.s.time(at), self.K
        self._hold(t - 0.34)
        self.pose(t - 0.04, "windup")
        self.pose(t + 0.14, "roar", "back-out")
        n = max(1, round((seconds - 0.2) / 0.42))
        for i in range(n):
            self.pose(t + 0.14 + (seconds - 0.14) * (i + 1) / n, ("roar2", "roar")[i % 2])
        a, b = np.array(self.at("head", MOUTH, t + 0.3)), np.array(self.at("head", (0, -6, 25), t + 0.3))
        way, foot = b - a, self._ground("body", t + 0.1)
        for i in range(3):
            self._hoop(t + 0.14 + 0.15 * i, a + way * (0.25 + 0.25 * i), (24 + 8 * i) * K, way, i)
        s.star(t + 0.1, tuple(a), 26 * K, 0.3)
        k = min(1.0, 1.6 * K)
        s.light(t + 0.05, seconds + 0.2, tuple(a), 9 * k, 60 * k, s.pal.main, [[0, 0], [0.12, 12 * k], [seconds * 0.8, 8 * k], [seconds + 0.2, 0]])
        s.shake(t + 0.1, 1.4 * power, seconds)
        s.punch(t + 0.12, 0.6 * power, 0.25)
        for k in range(2):
            self._earth(t + 0.12 + 0.08 * k, foot, 46, (30, 66), 12 * K, 0.6)
        s.dust(t + 0.12, foot, 50 * K, 26, (40, 80), 1.1)
        return t + seconds

    def walk(self, at, ahead=20.0, steps=2, seconds=None, aside=0.0) -> float:
        """It walks (or charges: 0.3 s a step) `ahead` studs, or until it stands before somebody (`ahead="thief"`), a leg on each side in turn, and the ground jumps under every step. After somebody, its jaws open wide and
        snap shut behind their back with every step."""
        s, t = self.s, self.s.time(at)
        T = seconds or 0.62 * steps
        d = T / steps
        self._hold(t)
        z, x, prey = self.way[-1][1], self.way[-1][2], ahead if isinstance(ahead, str) else None
        if prey:
            ahead = self._aimed("fire", s._place_at(ahead, t + T), (16, 24))[1][0] - z
        self.way.append([t, z, x])
        for i in range(steps):
            side = ("left", "right")[i % 2]
            u = t + d * (i + 1)
            self.pose(u - d * 0.5, self._gape(f"step-pass-{side}", 44, -9) if prey else f"step-pass-{side}", "ease-out")
            self.pose(u, self._gape(f"step-{side}", 0, 8) if prey else f"step-{side}", "ease-in")
            self.way.append([u, z + ahead * (i + 1) / steps, x + aside * (i + 1) / steps])
        self._write()
        for i in range(steps):
            u = t + d * (i + 1)
            foot = self._ground(("fl", "fr")[i % 2], u)
            s.shake(u, 0.45, 0.35)
            self._earth(u, foot, 24, (14, 34), 3.5 * self.K, 0.8)
            s.dust(u, foot, 14 * self.K, 10, (12, 26), 0.8)
            if prey:  # teeth on teeth
                m = tuple(float(v) for v in self.at("head", (0, -3, 13), u))
                s.star(u - 0.01, m, 9 * self.K, 0.14, light=False)
                s.sparks(u, m, 14, (14, 40), (0.15, 0.35), 0.14, ["#FFFFFF", "#FFE9A0", "#FFB52E"], 40)
        return t + T

    def _gape(self, name, jaw, bow) -> str:
        """A pose with its mouth further open (or shut) and its head bowed by so many degrees more."""
        q = json.loads(json.dumps(POSES[name]))
        q["turn"]["jaw"] = [jaw, 0, 0]
        q["turn"]["head"][0] += bow
        self.own[f"{name}-{jaw}"] = q
        return f"{name}-{jaw}"

    def fire(self, at, who, seconds=1.2, palette=None, power=1.0) -> float:
        """IT BREATHES FIRE. A second before `at` it breathes in, the plates of its throat light up one after another, there is a short stillness; at `at` the flame reaches `who` (a victim or a place) and stays on them for
        `seconds`. The heart of the flame is white and yellow, and it goes past them on both sides, so that they are seen in it. Put `power.finish` or `s.explosion` 0.4 s after `at`."""
        from .kit import mix
        s, t, K = self.s, self.s.time(at), self.K
        p = s.palette(palette or s.pal)
        if t - 1.05 < self.start:
            raise FlameError("It has no time to breathe in.", "too-short", fix="Let it breathe fire at least 1.1 s after it has come.")
        self._hold(t - 1.0)
        C = np.array(s._place_at(who, t) if isinstance(who, str) else who, float)
        out, way = self._aimed("fire", C, (14, 46))
        self._go(t - 1.0, 0.75, way)
        inn = self._aimed("inhale", C, dip=False)[0]
        self.pose(t - 0.45, inn)
        self.pose(t - 0.32, inn)
        self.pose(t - 0.20, out, "expo-out")
        n = max(1, round(seconds / 0.45))
        for i in range(n):
            e = t + seconds * (i + 1) / n
            to = tuple(np.array(s._place_at(who, min(e, s.seconds)) if isinstance(who, str) else who, float))
            self.pose(e, self._aimed(("fire2", "fire")[i % 2], to if np.linalg.norm(np.subtract(to, C)) < 8 else C)[0])
        self.pose(t + seconds + 0.45, "proud")
        for i in range(NECKS):  # it climbs up its throat
            a = t - 1.0 + 0.11 * i
            L = t + seconds + 0.3 - a
            s.add("shape", a, L, f"{self.name}-n{i}", f"{self.name}-throat", asset=self.skin(f"plates-{i}", glow=mix(p.main, p.hot, 0.2 * i)), material="Neon", color="#FFFFFF", size=self.K,
                  brightness=[[0, 0.1], [0.22, 0.75], [t - a, 0.95], [L - 0.3, 0.7], [L, 0.1]], opacity=[[0, 0], [0.12, 1], [L - 0.3, 1], [L, 0]], importance=7)
        throat = (f"{self.name}-head", tuple(round(v * K, 3) for v in (0, -3, 11)))
        s.pull(t - 1.0, 0.6, throat, 30 * K, 120, p.main, 0.9, 2.4)
        s.glow(t - 0.95, 0.75, throat, 18 * K, p.main, 1.6, 0.9, [[0, [2, 2]], [0.55, [20 * K, 20 * K]], [0.75, [12 * K, 12 * K]]])
        s.light(t - 0.9, 0.8, throat, 9, 60, p.main, [[0, 0], [0.6, 11], [0.8, 8]])
        A = np.array(self.at("head", MOUTH, t - 0.05))
        s.breath(t - 0.30, seconds + 0.25, tuple(A), tuple(C), 9.5 * K * (0.8 + 0.2 * power), p)
        s.star(t - 0.26, tuple(A), 22 * K, 0.25)
        s.light(t - 0.05, seconds + 0.4, (C[0], C[1] + 3, C[2]), 14, 60, p.main, [[0, 0], [0.08, 7 * power], [seconds, 6 * power], [seconds + 0.4, 0]])
        s.shake(t - 0.1, 0.8 * power, seconds)
        return t + seconds

    def sniff(self, at, who=None, puff=True) -> float:
        """It bends down to what is left of them (`who` = that place or person), tilts its head and (`puff`) blows once through its nose. 1.4 s. Returns the moment of the puff, or its end."""
        s, t = self.s, self.s.time(at)
        self._hold(t)
        near, tilt, snort = "sniff", "tilt", "snort"
        if who is not None:
            C = np.array(s._place_at(who, t) if isinstance(who, str) else who, float)
            near, way = self._aimed("sniff", C, (8, 11), dip=False)
            self._go(t, 0.6, way)
            tilt, snort = (self._aimed(k, C, dip=False)[0] for k in ("tilt", "snort"))
        self.pose(t + 0.62, near)
        self.pose(t + 0.80, near)
        self.pose(t + 1.05, tilt)
        if not puff:
            return t + 1.4
        self.pose(t + 1.22, tilt)
        self.pose(t + 1.32, snort, "back-out")
        self.pose(t + 1.75, near)
        a, b = np.array(self.at("head", (0, 0.4, 15.5), t + 1.3)), np.array(self.at("head", (0, -8, 30), t + 1.3))
        self._huff(t + 1.3, a, b, 26, 1.7)
        return t + 1.32

    def carry(self, what, at, until, to=None) -> float:
        """It takes a thing up in its teeth at `at` and sets it down at `until`, on `to` (else where it first stood). Do it over a `lie_down`, and the egg comes home."""
        s, a, b = self.s, self.s.time(at), self.s.time(until)
        base = np.array(next(q for q in s.bindings if q["id"] == what)["offset"], float)
        end = np.array(to, float) if to is not None else base
        P = np.array(s._place_at(what, a), float)
        n = max(3, round((b - a) / 0.08))
        keys = [(0, tuple(P - base), "linear")]
        for i in range(1, n):
            k, q = i / n, np.array(self.at("head", (0, -5.2, 13.5), a + (b - a) * i / n)) - (0, 3, 0)
            q[1] = max(q[1], self.nest[1])
            near, late = min(1, k / 0.25), max(0.0, (k - 0.72) / 0.28)
            q = P + (q - P) * near
            keys.append(((b - a) * k, tuple(q + (end - q) * late * late * (3 - 2 * late) - base), "linear"))
        s.move(what, a, [*keys, (b - a, tuple(end - base), "linear")], hover={})
        return b

    def lie_down(self, at) -> float:
        """It goes back to its nest, curls up and keeps one eye on you. 1.4 s."""
        t = self.s.time(at)
        self._hold(t)
        self.way += [[t, *self.way[-1][1:]], [t + 1.1, 0.0, 0.0]]
        self.pose(t + 0.5, "loom")
        self.pose(t + 1.3, "guard", "ease-in-out")
        self.s.shake(t + 1.25, 0.4, 0.3)
        self.s.dust(t + 1.25, self._ground("body", t + 1.3), 20 * self.K, 8, (10, 24), 0.8)  # low: the camera is often near
        return t + 1.4

    def eye_shot(self, at, until, fov=44) -> float:
        """The camera close on the eye, when it opens."""
        s, a, b = self.s, self.s.time(at), self.s.time(until)
        s.cut(a, self.at("head", (-13, 3.5, 14), a), self.at("head", (-3, 1.6, 6), a), fov, 4)
        s.shot(b - 0.02, self.at("head", (-10, 3.0, 12), a + 0.4), self.at("head", (-3.4, 1.8, 7), a + 0.4), fov - 4, -3, "ease-out")
        return b

    # -- how it is built --------------------------------------------------------------------------------------------------
    def _ground(self, joint, t) -> tuple:
        p = self.at(joint, (0, 0, 0), t)
        return (p[0], round(float(self.nest[1]), 3), p[2])

    def _earth(self, t, where, count, speed, radius, up=0.9):
        g = ((self.s.game or {}).get("ground") or {}).get("color")
        k = min(1.0, 1.8 * self.K)
        self.s.debris(t, where, count, (0.4 * k, 1.7 * k), tuple(v * max(0.4, k) for v in speed), up, 60, (0.7, 1.2), radius=radius, **({"colors": [g, "#7A5230"]} if g else {}))

    def _hoop(self, t, at, size, way, i):
        s = self.s
        s.ring(t, tuple(float(v) for v in at), size, 0.45, power=2.0 - 0.3 * i, way=tuple(float(v) for v in way))

    def skin(self, part: str, only=None, glow="#FFB030") -> str | None:
        """The mesh of one part of it: all of it, `only` its hide, or only the "rest"."""
        s = self.s
        made = (_Blocks if s.style_name == "voxel" else _Flesh)(self.c, self.eye, glow)
        kind, _, n = part.partition("-")
        m = {"neck": lambda: made.neck(int(n)), "tail": lambda: made.tail(int(n)), "plates": lambda: made.plates(int(n)), "wing": lambda: made.wing(int(n[1]), 1 if n[0] == "r" else -1), "leg": lambda: made.leg(int(n))}.get(kind, lambda: getattr(made, kind)())()
        if only:
            m.parts = {k: v for k, v in m.parts.items() if (k == "skin") == (only == "skin")}
            if not m.parts:
                return None
        a = s.sculpt(f"{s.id}-{self.name}-{part}{'-' + only if only else ''}{'-' + glow[1:].lower() if kind == 'plates' else ''}", m)
        if s.style_name == "voxel":
            s._as_built(a)
        return a

    def _build(self):
        from .kit import mix
        s, n, T = self.s, self.name, self.end
        s.point(n, tuple(self.nest), kind="prop", label="The nest of the beast: the place it lies round")
        s.add("path", 0, T, n, f"{n}-way", keys=[[0, [0, 0, 0]]], turn=[[0, [0, self.yaw, 0]]], face=False, importance=10)
        self.layers["root"] = s.layers[-1]
        parts = {"body": "body", "head": "head", "jaw": "jaw", "lids": "lids", "wl": "wing-l1", "wr": "wing-r1", "wl2": "wing-l2", "wr2": "wing-r2", "fl": "leg-1", "fr": "leg-1", "hl": "leg-0", "hr": "leg-0",
                 **{f"n{i}": f"neck-{i}" for i in range(NECKS)}, **{f"t{i}": f"tail-{i}" for i in range(TAILS)}}
        stuff, made = "Plastic" if s.style_name == "voxel" else "SmoothPlastic", {}
        c = self.c["skin"]
        hide = None if s.style_name in ("voxel", "lowpoly") else s.paint("dragon-hide", 1024, [mix(c, "#000000", 0.92), mix(c, "#000000", 0.62), mix(c, "#000000", 0.22), c, mix(c, "#FFC890", 0.28), mix(c, "#FFE0B8", 0.55)])
        for j, (parent, off) in JOINTS.items():
            s.point(f"{n}-{j}", tuple(float(v) for v in self._hangs(j)), kind="prop", parent=f"{n}-{parent}" if parent else n)
            s.add("path", 0, T, f"{n}-{j}", f"{n}-{j}-path", keys=[[0, [0, 0, 0]]], turn=[[0, [0, 0, 0]]], face=False, importance=10)
            self.layers[j] = s.layers[-1]
            size = round(self._k(j) * (SPAN if j[0] == "w" else 1), 4)
            for only in ("skin", "rest") if hide and j[0] != "w" and j != "lids" else (None,):  # the painted hide lies only on the parts that are hide
                key = (parts[j], only)
                a = made[key] = made.get(key) or self.skin(parts[j], only)
                if a:
                    s.add("shape", self.start, T - self.start, f"{n}-{j}", f"{n}-{j}-{only or 'body'}", asset=a, material=stuff, color="#FFFFFF", size=size, importance=10, **({"skin": hide} if only == "skin" else {}))
        s.add("shape", self.start, T - self.start, f"{n}-head", f"{n}-eyes", asset=self.skin("eyes"), material="Neon", color=self.eye, size=round(self._k("head"), 4), brightness=0.9, importance=10)
        s.add("shape", self.start, T - self.start, f"{n}-head", f"{n}-pupils", asset=self.skin("pupils"), material=stuff, color="#FFFFFF", size=round(self._k("head"), 4), importance=9)
        self._write()
        return self

    def _write(self) -> None:
        """Its poses, as keys of every joint."""
        if not self.layers:
            return
        K, T = self.K, self.end
        R = euler_yxz((0, self.yaw, 0))
        way = {}
        for t, z, x in sorted(self.way, key=lambda q: q[0]):
            way[round(min(t, T), 3)] = [round(float(v), 3) for v in R @ np.array([x, 0, z], float)]
        way.setdefault(round(T, 3), way[max(way)])
        self.layers["root"]["keys"] = [[t, v, "linear"] for t, v in way.items()]
        self.layers["root"]["turn"] = [[0, [0, round(self.yaw, 2), 0]]]
        for j in JOINTS:
            turn, keys = [], []
            for t, name, ease in self.keys:
                q, u = self.own.get(name) or POSES[name], round(min(t + (LATE.get(j, 0) if t > 0 else 0), T), 3)
                if turn and u <= turn[-1][0] + 0.004:
                    continue
                turn.append([u, [round(float(v), 2) for v in self._angle(q, j)], ease])
                lift = (0, 2.75 * q["lid"], 0.3 * q["lid"]) if self.s.style_name == "voxel" else (0, 2.1 * q["lid"], -1.1 * q["lid"])
                keys.append([u, [round(float(v) * (self._k("lids") if j == "lids" else K), 3) for v in (self._body(q) if j == "body" else lift if j == "lids" else (0, 0, 0))], "expo-out" if j == "lids" else ease])
            if len(keys) < 2:  # it has not been told to do anything yet
                keys.append([T, *keys[0][1:]])
            self.layers[j]["turn"], self.layers[j]["keys"] = turn, keys


class Beasts:
    """Mixed into `flame.kit.Scene`."""

    def dragon(self, name="dragon", nest=(0, 0, -20), face=(0, 0, 0), height=TALL, color="#C41E16", belly="#F2BF40", wings=None, eye="#FFD21E", asleep=True, at=0, seconds=None, baby=False) -> Dragon:
        """A DRAGON ON FOUR LEGS, with wings, a long neck and a tail: a boss, a pet, the guardian of an egg or a treasure. It lies curled round `nest` (asleep) or stands behind it, and looks towards `face`. `height` = studs from the
        ground to its head when it stands. `baby=True` = a small one with a big head and stubby wings, 6 studs tall unless you say more, that stands in the nest itself. In a voxel game it is made of blocks with studs. Gives back the beast; each deed is one line and returns when it is over:
        `d.asleep(0, 2)` breathes · `up = d.wake(2.3)` an eye opens, it rises (1.5 s) · `d.roar(4.3)` · `d.walk(5.5, ahead=20, steps=3)` · `d.fire(hit, "thief", 1.2)` the flame reaches them at `hit` · `d.sniff(8)` ·
        `d.lie_down(10)` · `d.pose(t, "proud")` any pose · `d.at("head", (0, 0, 14), t)`, `d.mouth(t)` where something is · `d.eye_shot(2.3, 3)` the camera on its eye."""
        if name in self._beasts or any(b["id"] == name for b in self.bindings):
            raise FlameError(f"There is already a '{name}'.", "duplicate", fix="Give each beast its own name.")
        if baby:
            height, asleep = 6.0 if height == TALL else height, False
        t0 = self.time(at)
        end = min(self.seconds, t0 + seconds) if seconds else self.seconds
        from .kit import mix
        c = {"skin": color, "dark": mix(color, "#000000", 0.42), "belly": belly, "bone": "#F2F2E6", "maw": "#4A0808", "web": [wings, mix(wings, "#000000", 0.12)] if wings else [mix(belly, "#E8480C", 0.45), mix(belly, "#C83A08", 0.55)]}
        way = np.array([face[0] - nest[0], face[2] - nest[2]], float)
        yaw = math.degrees(math.atan2(way[0], way[1])) if np.linalg.norm(way) > 0.1 else 0.0
        d = Dragon(self, name, nest, yaw, height / TALL, c, eye, t0, round(end, 4), "sleep" if asleep else "loom", baby)
        return d._build()
