"""Cars that drive like cars. `f.car("red", kind="sport")` puts one into the scene, `s.drive(car, [(0, (0, 0)), (1.5, (0, 70)), (2.6, (24, 104))])` sends it
through places at times, and everything else follows from the road and the speed: wheels turn by the distance they roll, the front ones steer, the body
squats, dives and leans on its springs, the tail steps out in a drift, locked or spinning wheels smoke and leave rubber on the road, a jump lands on the
springs, a crash bends the front and throws bits. The camera words for it: `s.chase(car, "low")`.

Made of plain blocks, wedges and cylinders, so that the car in the game is the one of the film, without a model that has to be uploaded first."""
from __future__ import annotations

import math
import random
from functools import lru_cache

import numpy as np

from flame.core import FlameError
from flame.xform import CF, euler_yxz

from . import fight as F
from .kit import _pick
from .look import rgb

RATE = 240  # how often a second the springs are worked out
KEYS = 30  # how often a second the finished movement is written down
FALL = 90.0  # studs a second, every second: what pulls a car down that jumps
RUBBER, STEEL, DARK, GLASS = "#0F1012", "#C9CED6", "#23262D", "#1B2634"
VIEWS = {  # name: (right, up, forward) of the camera seen from the car, what it looks at, field of view, how softly it comes after, whether it stays where it is
    "behind": ((0.0, 5.6, -21.0), (0.0, 2.6, 8.0), 62, 0.34, False), "low": ((5.4, 1.5, -15.0), (0.4, 2.2, 5.0), 66, 0.26, False), "side": ((-19.0, 3.2, 1.5), (0.0, 2.2, 1.5), 46, 0.22, False),
    "front": ((-6.0, 2.0, 19.0), (0.0, 2.3, 0.0), 50, 0.26, False), "wheel": ((-6.6, 1.3, 11.5), (-2.6, 1.6, 2.0), 52, 0.08, False), "high": ((-10.0, 24.0, -22.0), (0.0, 0.0, 8.0), 50, 0.45, False),
    "tyre": ((-6.4, 0.9, -10.6), (-2.6, 1.3, -4.9), 40, 0.08, False), "smoke": ((-9.5, 1.4, -14.5), (-1.0, 2.2, -2.5), 58, 0.30, False),
    "corner": ((-15.0, 3.0, 15.0), (0.0, 2.0, 0.0), 48, 0.30, False), "passing": ((-13.0, 1.6, 6.0), (0.0, 2.2, 0.0), 50, 0.10, True), "round": ((0.0, 4.4, -20.0), (0.0, 2.2, 0.0), 50, 0.22, False)}


# --- what it is made of -----------------------------------------------------------------------------------------------------------


@lru_cache(None)
def solid(shape: str, size: tuple) -> tuple:
    """(points, normals, triangles) of a block, a wedge that is high at its back, an upright cylinder or a ball."""
    s, faces = np.array(size, float) / 2, []
    if shape == "Wedge":
        P = np.array([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1), (-1, 1, 1), (1, 1, 1)], float) * s
        faces = [P[list(q)] for q in ((0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2))]
    elif shape == "Block":
        P = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * s
        faces = [P[list(q)] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    if faces:
        V, M, T = [], [], []
        for q in faces:
            n = np.cross(q[1] - q[0], q[2] - q[0])
            T += [(len(V), len(V) + i, len(V) + i + 1) for i in range(1, len(q) - 1)]
            V, M = [*V, *q], [*M, *[n / np.linalg.norm(n)] * len(q)]
        return np.array(V), np.array(M), np.array(T)
    n = 22
    a = np.linspace(0, 2 * math.pi, n + 1)
    c, z = np.cos(a), np.sin(a)
    if shape == "Cylinder":
        V = [np.stack([c * s[0], np.full(n + 1, y * s[1]), z * s[2]], 1) for y in (-1, 1)]
        V = np.concatenate([*V, *V, [(0, -s[1], 0), (0, s[1], 0)]])
        M = np.concatenate([np.stack([c, 0 * c, z], 1)] * 2 + [np.tile((0, -1.0, 0), (n + 1, 1)), np.tile((0, 1.0, 0), (n + 1, 1)), [(0, -1, 0), (0, 1, 0)]])
        k, T = n + 1, []
        for i in range(n):
            T += [(i, k + i, i + 1), (i + 1, k + i, k + i + 1), (4 * k, 2 * k + i, 2 * k + i + 1), (4 * k + 1, 3 * k + i + 1, 3 * k + i)]
        return V, M, np.array(T)
    b = np.linspace(-math.pi / 2, math.pi / 2, 11)
    N = np.array([(math.cos(q) * x, math.sin(q), math.cos(q) * y) for q in b for x, y in zip(c, z)])
    return N * s, N, np.array([t for j in range(10) for i in range(n) for t in ((j * (n + 1) + i, (j + 1) * (n + 1) + i, j * (n + 1) + i + 1), (j * (n + 1) + i + 1, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1))])


def part(shape: str, size, at, color: str, turn=(0, 0, 0), made: str = "paint", glow: float = 0.0) -> tuple:
    return shape, tuple(float(x) for x in size), tuple(float(x) for x in at), color, tuple(float(x) for x in turn), made, glow


def shapes(parts, frame: CF):
    """The parts of something, as the pictures want them."""
    for shape, size, at, color, turn, made, glow in parts:
        yield frame * CF((at[0], at[1], -at[2]), euler_yxz(turn)), solid(shape, size), rgb(color), glow, made


def wheel(r: float, wide: float, accent: str) -> list:
    """A wheel that rolls about its own right side. The spokes are what makes it turn for the eye."""
    out = [part("Cylinder", (2 * r, wide, 2 * r), (0, 0, 0), RUBBER, (0, 0, 90), "rubber"), part("Cylinder", (1.42 * r, wide + 0.04, 1.42 * r), (0, 0, 0), DARK, (0, 0, 90), "metal"), part("Cylinder", (0.42 * r, wide + 0.16, 0.42 * r), (0, 0, 0), accent, (0, 0, 90), "metal")]
    for i in range(5):
        a = math.radians(72 * i)
        out.append(part("Block", (wide + 0.1, 0.24 * r, 0.62 * r), (0, 0.38 * r * math.sin(a), 0.38 * r * math.cos(a)), STEEL, (72 * i, 0, 0), "metal"))
    return out


def _both(shape, size, at, color, turn=(0, 0, 0), made="paint", glow=0.0) -> list:
    return [part(shape, size, (x * at[0], at[1], at[2]), color, (turn[0], x * turn[1], x * turn[2]), made, glow) for x in (-1, 1)]


def _sport(c: str, accent: str) -> list:
    low, dark = F._tint(c, 0.62), F._tint(c, 0.8)
    out = [part("Block", (4.9, 1.7, 14.6), (0, 1.85, 0), low), part("Block", (7.0, 1.5, 6.6), (0, 1.75, 0.0), c), part("Block", (7.1, 0.35, 6.8), (0, 0.95, 0), DARK),
           part("Block", (7.0, 1.0, 1.2), (0, 1.75, 7.2), c), part("Wedge", (7.0, 0.55, 1.0), (0, 2.5, 7.3), c), part("Wedge", (6.6, 0.5, 1.0), (0, 1.0, 7.7), DARK, made="metal"),  # the nose
           part("Block", (7.0, 0.5, 5.2), (0, 2.6, 4.3), c), part("Wedge", (6.2, 0.45, 5.0), (0, 3.05, 4.5), dark),  # the bonnet
           part("Block", (7.0, 0.6, 7.4), (0, 2.75, -1.6), c), part("Block", (7.0, 0.95, 3.0), (0, 2.8, -6.2), c), part("Block", (7.0, 1.3, 1.0), (0, 1.9, -7.25), c), part("Block", (5.0, 0.5, 0.5), (0, 1.05, -7.6), DARK, made="metal"),
           part("Wedge", (5.9, 1.6, 2.9), (0, 3.75, 0.55), GLASS, made="glass"), part("Block", (5.9, 1.6, 2.7), (0, 3.75, -2.2), GLASS, made="glass"), part("Wedge", (5.9, 1.6, 2.8), (0, 3.75, -4.95), GLASS, (0, 180, 0), "glass"), part("Block", (5.7, 0.26, 3.1), (0, 4.62, -2.2), c),
           part("Block", (6.8, 0.2, 1.3), (0, 4.45, -7.3), dark), part("Block", (0.9, 0.05, 5.0), (0, 2.88, 4.3), accent, (0, 0, 0)), part("Block", (0.9, 0.06, 3.1), (0, 4.76, -2.2), accent), part("Block", (0.9, 0.05, 2.7), (0, 3.3, -6.2), accent),
           part("Block", (3.2, 0.5, 0.2), (0, 1.75, 7.8), DARK, made="metal"), part("Block", (6.4, 0.22, 0.12), (0, 2.55, -7.8), "#FF2A2A", glow=2.2), part("Block", (1.8, 0.6, 0.1), (0, 1.9, -7.8), "#E9E6E0")]
    out += _both("Block", (1.5, 0.34, 0.16), (2.6, 2.05, 7.82), "#FFF4D6", (0, 0, 8), "paint", 2.6) + _both("Block", (0.22, 0.9, 0.7), (2.7, 3.9, -7.3), DARK, made="metal") + _both("Block", (0.7, 0.4, 0.5), (3.35, 3.45, 1.0), dark, (0, 12, 0))
    out += _both("Wedge", (1.05, 0.9, 0.9), (2.98, 2.0, 3.35), c, (0, 0, 0)) + _both("Wedge", (1.05, 0.9, 0.9), (2.98, 2.0, -3.35), c, (0, 180, 0)) + _both("Block", (0.06, 1.35, 0.08), (3.52, 2.1, 1.3), low) + _both("Block", (0.06, 1.35, 0.08), (3.52, 2.1, -2.6), low) + _both("Block", (0.1, 0.12, 0.7), (3.54, 2.55, -1.9), STEEL, made="metal")
    out += _both("Block", (0.16, 1.7, 0.3), (2.92, 3.75, -0.85), c, (0, 0, 0)) + _both("Block", (0.16, 1.7, 0.3), (2.92, 3.75, -3.5), c) + _both("Cylinder", (0.5, 0.5, 0.5), (1.7, 1.05, -7.8), STEEL, (90, 0, 0), "metal")
    return out


def _van(c: str, accent: str) -> list:
    low, dark = F._tint(c, 0.62), F._tint(c, 0.82)
    out = [part("Block", (5.0, 1.6, 15.2), (0, 1.9, 0), low), part("Block", (7.2, 1.6, 6.8), (0, 1.9, 0), c), part("Block", (7.2, 0.4, 7.0), (0, 1.05, 0), DARK), part("Block", (7.2, 4.6, 11.4), (0, 5.0, -2.2), c), part("Block", (6.8, 0.25, 11.0), (0, 7.4, -2.2), dark),
           part("Block", (7.2, 1.1, 4.4), (0, 3.2, 5.7), c), part("Wedge", (6.7, 2.9, 2.6), (0, 5.2, 4.8), GLASS, made="glass"), part("Wedge", (7.2, 0.7, 2.9), (0, 4.0, 6.5), c), part("Block", (7.2, 1.5, 1.1), (0, 1.9, 7.5), DARK, made="metal"), part("Block", (7.2, 1.2, 0.8), (0, 1.8, -7.6), DARK, made="metal"),
           part("Block", (7.26, 0.5, 11.0), (0, 3.5, -2.3), accent), part("Block", (6.0, 1.5, 0.1), (0, 5.9, -7.95), GLASS, made="glass"), part("Block", (0.1, 4.0, 0.1), (0, 4.9, -7.96), low)]
    out += _both("Block", (1.2, 0.8, 0.2), (2.7, 3.0, 7.95), "#FFF4D6", (0, 0, 0), "paint", 2.4) + _both("Block", (0.4, 1.3, 0.12), (3.3, 3.6, -7.95), "#FF2A2A", (0, 0, 0), "paint", 2.0) + _both("Block", (0.08, 1.7, 2.2), (3.6, 5.5, 1.9), GLASS, made="glass") + _both("Block", (0.7, 0.9, 0.3), (3.9, 4.7, 3.6), DARK) + _both("Block", (0.06, 3.9, 0.1), (3.62, 4.6, 0.4), low)
    return out


def _pickup(c: str, accent: str) -> list:
    low, dark = F._tint(c, 0.62), F._tint(c, 0.82)
    out = [part("Block", (5.0, 1.6, 16.0), (0, 2.4, 0), low), part("Block", (7.3, 1.7, 6.6), (0, 2.5, 0), c), part("Block", (7.5, 0.35, 6.6), (0, 1.5, 0), DARK, made="metal"), part("Block", (7.3, 1.5, 5.4), (0, 3.7, 5.2), c), part("Wedge", (6.6, 0.4, 5.0), (0, 4.6, 5.2), dark),
           part("Block", (7.4, 1.2, 1.0), (0, 2.1, 8.0), STEEL, made="metal"), part("Block", (4.2, 1.1, 0.2), (0, 3.6, 7.95), DARK, made="metal"), part("Block", (7.3, 1.2, 5.2), (0, 3.7, -0.2), c), part("Wedge", (6.4, 2.0, 1.8), (0, 5.2, 1.6), GLASS, made="glass"), part("Block", (6.4, 2.0, 3.4), (0, 5.2, -1.0), GLASS, made="glass"), part("Block", (6.6, 0.3, 3.6), (0, 6.3, -1.0), c),
           part("Block", (7.3, 0.4, 5.6), (0, 3.2, -5.6), DARK), part("Block", (7.3, 1.6, 0.4), (0, 3.9, -8.2), c), part("Block", (7.3, 0.9, 0.7), (0, 2.1, -8.3), STEEL, made="metal"), part("Block", (6.0, 0.4, 0.5), (0, 6.65, 0.3), "#FFF4D6", glow=1.8), part("Block", (7.36, 0.35, 5.0), (0, 3.55, -0.2), accent)]
    out += _both("Block", (0.4, 1.6, 5.6), (3.45, 3.9, -5.5), c) + _both("Block", (1.2, 0.8, 0.2), (2.85, 3.7, 7.95), "#FFF4D6", (0, 0, 0), "paint", 2.4) + _both("Block", (0.4, 0.9, 0.1), (3.3, 3.7, -8.45), "#FF2A2A", (0, 0, 0), "paint", 2.0) + _both("Block", (0.8, 0.7, 0.3), (3.7, 4.9, 1.6), DARK) + _both("Block", (0.2, 2.0, 0.35), (3.2, 5.2, 0.6), c)
    return out


def _police(c: str, accent: str) -> list:
    """The same car in two colours, with a bar of lamps on its roof."""
    out = [q for q in _sport(c, accent) if q[3] != accent and q[2][2] > -7.2 or q[2][1] < 3.5 and q[3] != accent]  # no stripes and no wing
    out += _both("Block", (0.08, 1.3, 3.7), (3.54, 2.15, -0.7), accent) + [part("Block", (5.4, 0.12, 3.0), (0, 4.78, -2.2), accent), part("Block", (4.6, 0.2, 0.9), (0, 4.95, -1.9), DARK, made="metal")]
    return out + [part("Block", (1.9, 0.42, 0.8), (-1.2, 5.2, -1.9), "#FF2338", glow=3.0), part("Block", (1.9, 0.42, 0.8), (1.2, 5.2, -1.9), "#2A5BFF", glow=3.0), part("Block", (0.4, 0.42, 0.8), (0, 5.2, -1.9), "#F2F2F2", glow=1.4)]


KINDS = {  # name: (what draws it, half the way between the axles, how far out the wheels stand, radius, width of a wheel, how soft its springs are, colour, accent)
    "sport": (_sport, 4.75, 3.0, 1.36, 1.05, 1.0, "#C4202E", "#F2F2F2"), "police": (_police, 4.75, 3.0, 1.36, 1.05, 1.05, "#1C2028", "#EDEFF2"), "van": (_van, 4.9, 3.05, 1.45, 1.0, 1.7, "#E8E6DF", "#2C6FB5"), "pickup": (_pickup, 5.2, 3.15, 1.75, 1.2, 1.45, "#2F5C46", "#D9A92E")}


class Car:
    """One car of a scene. `place`, `yaw` and `speed` are where the last drive left it."""

    def __init__(self, fight, id: str, kind: str, at, yaw: float, color: str | None, accent: str | None):
        _pick(KINDS, kind, "car")
        self.fight, self.id, self.kind = fight, id, kind
        self.draws, self.axle, self.out, self.radius, self.wide, self.soft, c, a = KINDS[kind]
        self.color, self.accent = color or c, accent or a
        self.place, self.yaw, self.speed, self.up, self.bent, self.rolled = (float(at[0]), float(at[1])), float(yaw), 0.0, 0.0, None, 0.0
        self.head, self.hangs = self.yaw, {}  # which way it rolls, and how its springs stood at the end of the last drive
        self.seen = []  # the same way without a tail that whips round, for the camera
        self.shot, self.rows = None, []  # the shot it was driven in last, and its way there

    def parts(self) -> list:
        ps = self.draws(self.color, self.accent)
        return crumpled(ps, *self.bent) if self.bent else ps

    def facts(self) -> dict:
        """What effects need to hang on it, in studs from its binding, whose nose looks to -Z: the name of the binding, where the rear wheels touch the road, how far
        ahead and how high the lamps are and how far apart, where the exhausts end."""
        ps = self.draws(self.color, self.accent)
        lamps = [q for q in ps if q[6] > 1 and q[2][2] > 6] or [q for q in ps if q[6] > 1]
        x, y, z = (float(np.mean([abs(q[2][i]) if i == 0 else q[2][i] for q in lamps])) for i in range(3))
        back = min(q[2][2] - q[1][2] / 2 for q in ps)
        return {"binding": f"{self.id}-body", "wheels": [(-self.out, 0.0, self.axle), (self.out, 0.0, self.axle)], "steered": [(-self.out, 0.0, -self.axle), (self.out, 0.0, -self.axle)], "radius": self.radius,
                "rear": self.axle, "front": (0.0, round(y, 2), round(-z, 2)), "apart": round(2 * x, 2), "exhaust": [(-1.7, 1.05, round(-back, 2)), (1.7, 1.05, round(-back, 2))]}

    def things(self, rows) -> list[tuple[str, list, list]]:
        """(name, keys, parts) of the body and the four wheels. rows = [(seconds, right, forward, up, yaw, pitch, roll, heave, steer, rolled)]."""
        out, W = {"body": []}, wheel(self.radius, self.wide, self.accent)
        for t, x, z, up, yaw, pitch, roll, heave, steer, rolled in rows:
            y = math.radians(yaw)
            r, ahead = np.array([math.cos(y), 0, math.sin(y)]), np.array([-math.sin(y), 0, math.cos(y)])  # (right, up, forward)
            if up < 0.05:  # no spring gives way further than the tyre has room under the wing: the body leans until it rests on it, and no further
                lean = self.axle * abs(math.sin(math.radians(pitch))) + self.out * abs(math.sin(math.radians(roll)))
                heave = max(heave, -0.12)
                k = min(1.0, (0.24 + max(0.0, heave) * 0.6) / max(1e-6, lean))
                pitch, roll = pitch * k, roll * k
            out["body"].append((t, (x, up + heave, z), (pitch, yaw, roll)))
            out.setdefault("shade", []).append((t, (x, 0.02 if up < 0.05 else -0.3, z), (0, yaw, 0)))
            air = 0.22 if up > 0.05 else 0.0  # wheels hang when nothing carries them
            for name, i, k in (("front-left", -1, 1), ("front-right", 1, 1), ("back-left", -1, -1), ("back-right", 1, -1)):
                p = np.array([x, up, z]) + r * i * self.out + ahead * k * self.axle
                lift = math.sin(math.radians(pitch)) * k * self.axle if up > 0.05 else 0.0
                out.setdefault(name, []).append((t, (float(p[0]), float(max(self.radius, up + self.radius - air + lift)), float(p[2])), (-rolled[0 if k > 0 else 1], yaw + (steer if k > 0 else 0.0), 0.0)))
        under = [part("Block", (2 * self.out + 0.5, 0.03, 2 * self.axle + 4.6), (0, 0, 0), "#07080A", made="rubber")]  # it stands on the road: under a car it is dark
        return [(n, _few(K), self.parts() if n == "body" else under if n == "shade" else W) for n, K in out.items()]


def crumpled(parts: list, hard: float, seed: int) -> list:
    """The front after a crash: pushed back, bent and dark, the bonnet stands up, one lamp is out."""
    r, out, end = random.Random(seed), [], -1 if hard < 0 else 1  # below nothing it is the back that is bent
    hard = abs(hard)
    for shape, size, at, color, turn, made, glow in parts:
        if at[2] * end > 3.0:
            k = min(1.0, (at[2] * end - 3.0) / 5.0) * min(1.3, hard)
            at = (at[0] * (1 - 0.08 * k), at[1] + r.uniform(-0.15, 0.4) * k + (0.7 * k if size[2] > 3 and at[1] > 2.4 else 0), at[2] - 2.9 * k * end)
            size = (size[0], size[1], size[2] * (1 - 0.34 * k)) if size[2] > 1 else size
            turn = (turn[0] + r.uniform(-5, 14) * k * end + end * (24 * k if size[2] > 3 and at[1] > 2.4 else 0), turn[1] + r.uniform(-9, 9) * k, turn[2] + r.uniform(-7, 7) * k)
            color, glow = F._tint(color, 1 - 0.3 * min(1.0, k)), glow if at[0] > 0 else 0.0
        elif (more := at[2] * end + size[2] / 2 - 4.6) > 0:  # what goes on underneath to the front is as short as the rest
            more = min(more, 2.9 * min(1.3, hard))
            size, at = (size[0], size[1], size[2] - more), (at[0], at[1], at[2] - end * more / 2)
        out.append((shape, size, at, color, turn, made, glow))
    return out


def _few(K: list, far: float = 0.012, turn: float = 0.12) -> list:
    """Only the keys that are needed: what a straight line between two others hits just as well is left out."""
    V = np.array([[*p, *(np.array(e) * far / turn)] for _, p, e in K])
    ts, keep, stack = np.array([k[0] for k in K]), {0, len(K) - 1}, [(0, len(K) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        x = ((ts[a + 1:b] - ts[a]) / max(1e-9, ts[b] - ts[a]))[:, None]
        d = np.linalg.norm(V[a + 1:b] - (V[a] * (1 - x) + V[b] * x), axis=1)
        i = int(np.argmax(d))
        if d[i] > far:
            keep.add(a + 1 + i)
            stack += [(a, a + 1 + i), (a + 1 + i, b)]
    return [K[i] for i in sorted(keep)]


# --- how it drives ------------------------------------------------------------------------------------------------------------------


def _road(P: np.ndarray, first: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    """A smooth road through places: close points and how far along each place is. `first` = which way it sets off."""
    n = len(P)
    h = np.linalg.norm(np.diff(P, axis=0), axis=1)
    m = np.zeros_like(P)
    for i in range(n):
        if i == 0 or i == n - 1:
            m[i] = (P[1] - P[0]) / h[0] if i == 0 else (P[-1] - P[-2]) / h[-1]
        else:
            m[i] = ((P[i] - P[i - 1]) / h[i - 1] * h[i] + (P[i + 1] - P[i]) / h[i] * h[i - 1]) / (h[i] + h[i - 1])
    if n > 2:
        m[-1] = 1.5 * m[-1] - 0.5 * m[-2]
        m[0] = 1.5 * m[0] - 0.5 * m[1]
    if first is not None:
        m[0] = first
    row = [P[0]]
    for i in range(n - 1):
        k = max(8, int(h[i] / 0.4))
        x = np.linspace(0, 1, k + 1)[1:, None]
        row += list((2 * x**3 - 3 * x**2 + 1) * P[i] + (x**3 - 2 * x**2 + x) * h[i] * m[i] + (3 * x**2 - 2 * x**3) * P[i + 1] + (x**3 - x**2) * h[i] * m[i + 1])
        if i == 0:
            at = [0]
        at.append(len(row) - 1)
    row = np.array(row)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(row, axis=0), axis=1))])
    return np.column_stack([row, s]), s[at]


def _going(ts: np.ndarray, S: np.ndarray, v0: float, v1: float | None, t: np.ndarray) -> np.ndarray:
    """How far along the road at each time: never backwards, without a jolt, from speed v0 to v1."""
    h, d = np.diff(ts), np.diff(S) / np.diff(ts)
    m = np.zeros(len(ts))
    for i in range(1, len(ts) - 1):
        a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else (a + b) / (a / d[i - 1] + b / d[i])
    m[0], m[-1] = min(v0, 3 * d[0]), min(3 * d[-1], (1.5 * d[-1] - 0.5 * m[-2] if len(ts) > 2 else 2 * d[-1] - m[0]) if v1 is None else v1)
    m[-1] = max(0.0, m[-1])
    i = np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2)
    x = np.clip((t - ts[i]) / h[i], 0, 1)
    return (2 * x**3 - 3 * x**2 + 1) * S[i] + (x**3 - 2 * x**2 + x) * h[i] * m[i] + (3 * x**2 - 2 * x**3) * S[i + 1] + (x**3 - x**2) * h[i] * m[i + 1]


def _soft(v: np.ndarray, seconds: float) -> np.ndarray:
    n = max(1, int(seconds * RATE / 2))
    w = np.hanning(2 * n + 3)[1:-1]
    return np.convolve(np.pad(v, n, mode="edge"), w / w.sum(), "valid")


def drive(self, car: Car, way: list, drift: float = 0.0, stop: bool = False, jump: tuple | None = None, crash: float | None = None, back: bool = False, bounce: float = 1.0, marks: bool = True, burnout: tuple | None = None,
          donut: tuple | None = None) -> dict:
    """Sends a car of `f.car` through places at times: way = [(seconds, (right, forward)), ...]. It starts from a stand at its own place, or already rolling when the
    first place is another one or the last shot left it rolling. drift = 0..1 how far the tail steps out in the corners, stop=True ends with the brakes on, jump=(leaves, lands)
    in seconds flies over a ramp, crash=seconds is when something hard is in the way: it bends, bounces off and stays there. back=True drives backwards, bounce makes the
    springs softer (up to 2) or harder. burnout=(from, to) lets it stand on its brakes in that time while the rear wheels spin and smoke and the tail swings; donut=(from, to) or
    (from, to, turns) whips the tail round the nose, minus turns the other way. Both leave the standing to this: the way goes on at `to`, or give way=[] and it stays. Gives back what happened: {"skids": [(from, until)], "fastest": studs a second, "leans": degrees}."""
    s, f = self, self.fight
    hot = [(float(q[0]), float(q[1]), float(q[2]) if len(q) > 2 else 0.0 if q is burnout else max(1.0, round((q[1] - q[0]) / 1.35))) for q in (burnout, donut) if q]
    for a, b, _ in hot:
        if b - a < 0.4 or a < 0:
            raise FlameError(f"Wheels that spin from {a:g} to {b:g} s make no smoke yet.", "bad-burnout", "burnout", "Give it 1.5 to 2.5 s: burnout=(0.2, 2.2). One round of a donut takes about 1.3 s: donut=(0.2, 2.9, 2).")
    way, stop = _stands(car, list(way), sorted(hot), stop, car.speed > 3 and car.shot == len(f.shots) - 1)
    if len(way) < 2 or any(b[0] <= a[0] for a, b in zip(way, way[1:])):
        raise FlameError("A drive needs at least two places, one after the other in time.", "bad-way", "way", "way=[(0, (0, 0)), (1.5, (0, 70)), (2.6, (24, 104))]")
    way = [(float(t), (float(p[0]), float(p[1]))) for t, p in way]
    here = math.dist(way[0][1], car.place) < 1.0 + 0.06 * car.speed
    if here:  # exactly there: a shot may end a hair earlier than asked for
        way[0] = (way[0][0], car.place)
    if crash is not None:
        way = [w for w in way if w[0] < crash - 0.05] + [(float(crash), _at(way, crash))]
    P = np.array([p for _, p in way])
    if np.linalg.norm(np.diff(P, axis=0), axis=1).min() < 0.05:
        raise FlameError("Two places of this drive are the same one.", "bad-way", "way", "To let a car stand, end the drive with stop=True and start the next one later.")
    ts = np.array([t for t, _ in way])
    on = here and car.speed > 3 and car.shot == len(f.shots) - 1  # the last shot goes on
    if not on:
        car.head, car.hangs = car.yaw, {}
    y = math.radians(car.head)
    nose = np.array([-math.sin(y), math.cos(y)]) * (-1 if back else 1)
    road, S = _road(P, nose if here else None)
    v0 = car.speed if here else float((S[1] - S[0]) / (ts[1] - ts[0]))
    end = s.seconds
    t = np.arange(0, end + 1.0 / RATE, 1.0 / RATE)
    far = _going(ts, S, v0, 0.0 if stop else None, np.clip(t, ts[0], ts[-1]))
    v = np.gradient(far, t)
    if not stop and crash is None and ts[-1] < end:  # it rolls on the way it was going
        k = t > ts[-1]
        v1 = float(v[max(0, np.searchsorted(t, ts[-1]) - 3)])
        far[k] = S[-1] + v1 * (t[k] - ts[-1])
        road = np.vstack([road, [*(road[-1, :2] + (road[-1, :2] - road[-2, :2]) / max(1e-9, road[-1, 2] - road[-2, 2]) * 400), road[-1, 2] + 400]])
        v = np.gradient(far, t)
    x, z = np.interp(far, road[:, 2], road[:, 0]), np.interp(far, road[:, 2], road[:, 1])
    d = np.gradient(road[:, :2], road[:, 2], axis=0)
    head = np.degrees(np.unwrap(np.arctan2(-d[:, 0], d[:, 1])))
    yaw = _soft(np.interp(far, road[:, 2], head), 0.16) + (180 if back else 0)
    yaw += 360 * round((car.head - yaw[0]) / 360) if here else 0
    fast = max(1.0, float(v.max()))
    burn, tail, reach = _spun(t, hot, car.axle)
    along, turn = _soft(np.gradient(v, t), 0.10), _soft(np.gradient(np.radians(yaw), t), 0.08)
    side = v * turn * (-1 if back else 1)
    along = along * (-1 if back else 1)
    fly = (t > jump[0]) & (t < jump[1]) if jump else np.zeros(len(t), bool)
    slip = _spring(np.clip(side * 0.95 * drift, -52, 52) * (v > 8), t, 1.7, 0.75, start=car.hangs.get("slip"))  # the tail goes the other way than the corner, and comes back like a pendulum
    up = np.zeros(len(t))
    tilt = np.zeros(len(t))
    if jump:
        a, b = float(jump[0]), float(jump[1])
        T, g, high = b - a, FALL, 2.4
        q = t - a
        rise = (0.5 * g * T * T - high) / T
        up = np.where(fly, high + rise * q - 0.5 * g * q * q, 0.0)
        ramp = 13.0 / max(20.0, float(np.interp(a, t, v)))
        on = (t <= a) & (t > a - ramp)
        up = np.where(on, high * np.clip((t - a + ramp) / ramp, 0, 1) ** 1.6, up)
        tilt = np.where(fly, 11 - 19 * q / T, np.where(on, 11 * (t - a + ramp) / ramp, 0.0))
        _ramp(f, s, (float(np.interp(a, t, x)), float(np.interp(a, t, z))), float(np.interp(a, t, yaw)), high)
    soft = car.soft * bounce
    push = np.where(fly, 0.0, 1.0)
    pitch = _spring(np.clip(along * 0.050 * soft, -5.5, 4.5) * push, t, 1.75 / math.sqrt(soft), 0.26, start=car.hangs.get("pitch"))
    roll = _spring(np.clip(-side * 0.052 * soft, -8, 8) * push, t, 1.55 / math.sqrt(soft), 0.30, start=car.hangs.get("roll"))
    r = random.Random(f"{f.id}{car.id}{len(f.shots)}")
    kicks = [(q, r.uniform(-1, 1) * 0.35 * min(1.0, fast / 80)) for q in np.arange(0.1, end, 0.23)]  # no road is flat
    kicks += [(float(jump[1]), -9.0)] if jump else []
    kicks += [(q, r.uniform(-1, 1) * 2.6) for a, b, _ in hot for q in np.arange(a + 0.1, b, 0.055)]  # the engine and the hopping tyres shake it
    heave = _spring(np.zeros(len(t)), t, 2.1 / math.sqrt(soft), 0.28, kicks, car.hangs.get("heave"))
    pitch += _spring(np.zeros(len(t)), t, 1.9, 0.3, [(q, k * 3) for q, k in kicks]) + tilt
    pitch += 1.9 * soft * _soft(burn, 0.35) * push  # the tail is pushed down
    whirl = np.radians(_soft(np.gradient(tail, t), 0.08))
    roll += _spring(np.clip(whirl * np.abs(whirl) * reach * 0.030 * soft, -7, 7), t, 1.55 / math.sqrt(soft), 0.30) + _spring(np.zeros(len(t)), t, 3.1, 0.2, [(q, r.uniform(-1, 1) * 26 * soft) for a, b, _ in hot for q in np.arange(a + 0.1, b, 0.08)])
    bent = t >= crash if crash is not None else np.zeros(len(t), bool)
    if crash is not None:
        i = int(np.searchsorted(t, crash))
        hard, q = min(1.5, float(v[max(0, i - 4)]) / 70), t - crash
        off = np.where(bent, (1 - np.exp(-3.4 * np.maximum(q, 0))) * 3.4 * hard, 0.0)
        h = math.radians(yaw[i])
        x, z = x + math.sin(h) * off, z - math.cos(h) * off
        round_ = r.choice((-1, 1)) * np.where(bent, (1 - np.exp(-3.0 * np.maximum(q, 0))) * 17 * hard, 0.0)
        yaw = yaw + round_
        side_kick = [(float(crash), r.choice((-1, 1)) * 60 * hard)]
        pitch += _spring(np.zeros(len(t)), t, 1.7, 0.24, [(float(crash), -150 * hard)])
        roll += _spring(np.zeros(len(t)), t, 1.7, 0.24, side_kick)
        heave += _spring(np.zeros(len(t)), t, 1.9, 0.26, [(float(crash), 10 * hard)])
        far = np.where(bent, far[i], far)
        v = np.where(bent, 0.0, v)
    heave = np.clip(heave, -0.55, 0.8)
    # the wheels: how far they turn, when they lock or spin, where they point
    lock = _soft(np.clip((-along - 62) / 40, 0, 1), 0.06) * (v > 4) * push
    spin = _soft(np.clip((along - 40) / 40, 0, 1), 0.06) * (v < 45) * push
    sign = -1 if back else 1
    calm = yaw + slip, x, z  # how the camera takes it: a tail that whips round does not take the picture with it
    y0, y1 = np.radians(yaw + slip), np.radians(yaw + slip + tail)
    x, z = x + (np.sin(y1) - np.sin(y0)) * reach, z - (np.cos(y1) - np.cos(y0)) * reach  # it turns about the place where the front wheels hold it
    back_wheels = np.cumsum(v * (1 - 0.92 * lock) + 46 * np.maximum(spin, 2.3 * burn)) / RATE
    front_wheels = np.cumsum(v * (1 - 0.92 * lock) + np.abs(whirl) * np.maximum(0.0, reach - car.axle)) / RATE
    steer = np.clip(np.degrees(np.arctan2(2 * car.axle * turn, np.maximum(v, 6.0))) * sign * 1.25 - slip + np.clip(np.degrees(whirl) * 0.16 - (0 if any(q[2] for q in hot) else 1) * tail * 1.2, -32, 32), -34, 34) * (~bent)
    nose_ = yaw + slip + tail
    k = np.unique(np.append(np.clip(np.round(np.arange(0, end + 1e-6, 1 / KEYS) * RATE).astype(int), 0, len(t) - 1), len(t) - 1))
    deg = 180 / math.pi / car.radius * sign
    rows = [(round(float(t[i]), 4), float(x[i]), float(z[i]), float(up[i]), float(nose_[i]), float(pitch[i]), float(roll[i]), float(heave[i]), float(steer[i]),
             (car.rolled + float(front_wheels[i]) * deg, car.rolled + float(back_wheels[i]) * deg)) for i in k]
    if crash is not None:
        whole = [q for q in rows if q[0] < crash - 1e-6]
        after = [q for q in rows if q[0] >= crash - 1e-6]
        whole.append((after[0][0], *whole[-1][1:]))
        f._car_goes(s, car, whole, "")
        car.bent = (hard, r.randrange(1000))
        f._car_goes(s, car, after, "-bent")
        _wrecked(s, car, float(crash), hard, yaw[i])
        _shoved(s, car, float(crash), hard, yaw[i])
    else:
        f._car_goes(s, car, rows, "")
    skids = _skids(s, car, t, x, z, nose_, v, np.maximum(lock, np.clip((np.abs(slip) - 9) / 14, 0, 1) * (v > 14) * push), spin, marks, burn)
    if jump and jump[1] < end:
        i = int(np.searchsorted(t, jump[1]))
        s.mark("land", float(jump[1]), where=(float(x[i]), 0.05, float(z[i])), power=1.8, way=[0, 1, 0])
        s.shake(float(jump[1]), 0.35)
    s.engines.append({"id": car.id, "speed": [(round(float(q), 3), round(max(float(np.interp(q, t, v)) / 110, 0.62 * float(np.interp(q, t, burn))), 3)) for q in np.arange(0, end + 0.05, 0.1)], "crash": crash, "skids": skids, "at": (float(x[len(x) // 2]), float(z[len(z) // 2]))})
    car.place, car.yaw, car.speed, car.up, car.rolled = (float(x[-1]), float(z[-1])), float(nose_[-1]) - 360 * round(float(tail[-1]) / 360), 0.0 if stop or crash is not None else float(v[-1]), 0.0, float(rows[-1][-1][1]) % 360
    car.shot, car.rows, car.head = len(f.shots), rows, float(yaw[-1])
    car.seen = [(q[0], float(calm[1][i]), float(calm[2][i]), q[3], float(calm[0][i])) for q, i in zip(rows, k)]
    car.hangs = {k: (float(q[-1]), float((q[-1] - q[-2]) * RATE)) for k, q in (("slip", slip), ("pitch", pitch - tilt), ("roll", roll), ("heave", heave))}
    return {"skids": skids, "fastest": round(fast, 1), "leans": round(float(np.abs(roll).max()), 1)}


def _stands(car: Car, way: list, hot: list, stop: bool, rolls: bool) -> tuple[list, bool]:
    """The way of a car that stands for a while with its wheels spinning: it pushes forward by a step in that time, then the way goes on."""
    for a, b, turns in hot:
        before, after = [w for w in way if w[0] < a - 0.05], [w for w in way if w[0] > b + 0.05]
        if rolls and not before:
            raise FlameError("The car is still rolling from the shot before, so it cannot stand and spin its wheels at once.", "bad-burnout", "burnout", "End the drive before with stop=True, or let this way begin with the place where it stops, at least 0.8 s before the burnout.")
        p = _at(way, a) if before else car.place
        if len(before) > 1 or before and math.dist(before[0][1], p) > 1:
            d = np.array(p) - np.array(before[-1][1])
        else:
            y = math.radians(car.yaw)
            d = np.array([-math.sin(y), math.cos(y)])
        q = np.array(p) + d / np.linalg.norm(d) * (0.5 if turns else 1.1 * (b - a))
        if after and math.dist(after[0][1], q) < 4:  # the place it stands at, said once more
            after = after[1:]
        stop = stop or not after
        way = [*before, (a, tuple(p)), (b, tuple(map(float, q))), *after]
    return way, stop


def _spun(t: np.ndarray, hot: list, axle: float) -> tuple:
    """What spinning wheels do to a car that stands: how hard they spin (0..1), how far the tail is round, and where that takes the middle, seen from a car that looks ahead."""
    burn, tail, reach = np.zeros(len(t)), np.zeros(len(t)), np.full(len(t), axle)
    for a, b, turns in hot:
        q = np.clip((t - a) / (b - a), 0, 1)
        burn = np.maximum(burn, np.clip((t - a) / 0.18, 0, 1) * np.clip((b + 0.25 - t) / 0.3, 0, 1))
        if turns:
            x = np.clip((q - 0.04) / 0.96, 0, 1)
            k = 0.16
            go = np.where(x < k, x * x / (2 * k), np.where(x > 1 - k, 1 - k - (1 - x) ** 2 / (2 * k), x - k / 2)) / (1 - k)
            tail += 360.0 * turns * go
            reach = np.where((t >= a) & (t <= b), axle + 3.2 * np.sin(np.pi * np.clip(q * 4, 0, 1) / 2) * np.sin(np.pi * np.clip((1 - q) * 4, 0, 1) / 2), reach)
        else:
            hold = np.sin(np.pi * np.clip(q, 0, 1)) ** 0.6
            tail += hold * (15.0 * np.sin(2 * math.pi * 0.62 * (t - a)) + 2.6 * np.sin(2 * math.pi * 1.7 * (t - a) + 1.0))  # it steps out to one side, is caught, and steps out to the other
    return burn, tail, reach


def _at(way: list, t: float) -> tuple:
    return tuple(float(np.interp(t, [w[0] for w in way], [w[1][i] for w in way])) for i in (0, 1))


def _spring(want: np.ndarray, t: np.ndarray, hz: float, damp: float, kicks: list = (), start: tuple | None = None) -> np.ndarray:
    """What hangs on a spring and wants to be somewhere: it comes late, goes past and swings back. A kick is (seconds, speed), `start` = (where it is, how fast it goes)."""
    w, h, out = 2 * math.pi * hz, 1.0 / RATE, np.empty(len(t))
    p, v = start or (float(want[0]), 0.0)
    at = {int(q * RATE): k for q, k in kicks}
    for i, g in enumerate(want.tolist()):
        v += at.get(i, 0.0)
        v += (w * w * (g - p) - 2 * damp * w * v) * h
        p += v * h
        out[i] = p
    return out


def _ramp(f, s, at, yaw: float, high: float) -> None:
    y = math.radians(yaw)
    long = 13.0
    m = (at[0] + math.sin(y) * long / 2, at[1] - math.cos(y) * long / 2)
    s.things.append({"id": f"ramp-{len(f.shots)}", "keys": [(0.0, (m[0], high / 2, m[1]), (0, yaw, 0)), (1e3, (m[0], high / 2, m[1]), (0, yaw, 0))], "boxes": [], "stays": True,
                     "parts": [part("Wedge", (9.0, high, long), (0, 0, 0), "#8A8F98", (0, 180, 0), "metal"), *_both("Wedge", (0.5, high + 0.05, long + 0.1), (4.4, 0.02, 0), "#E8B23A", (0, 180, 0), "paint")]})
    f.wreck.append((len(f.shots), s.things[-1]))


def _skids(s, car: Car, t, x, z, yaw, v, slide, spin, marks: bool, burn=None) -> list:
    """Where rubber stays on the road: a dark strip under each wheel that slides, and smoke behind it."""
    burn = np.zeros(len(t)) if burn is None else burn
    out, all_, on = [], np.maximum(np.maximum(slide, spin), burn), None
    for i in range(0, len(t), 4):
        hot = all_[i] > 0.25
        if hot and on is None:
            on = i
        if on is not None and (not hot or i + 4 >= len(t)):
            if t[i] - t[on] > 0.10:
                out.append((round(float(t[on]), 3), round(float(t[i]), 3)))
            on = None
    for n, (a, b) in enumerate(out):
        i, k = int(a * RATE), min(len(t) - 1, int(b * RATE))
        stands = burn[i:k].max() > 0.25
        both = not stands and slide[i:k].max() > 0.25 and slide[i:k].max() >= spin[i:k].max()
        for w, (side, end) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))[:4 if both else 2]):
            y = np.radians(yaw[i:k + 1])
            px = x[i:k + 1] + np.cos(y) * side * car.out - np.sin(y) * end * car.axle
            pz = z[i:k + 1] + np.sin(y) * side * car.out + np.cos(y) * end * car.axle
            if end < 0:
                step = max(1, (k - i) // (36 if stands else 14))
                path = [(round(float(t[i + j]), 3), (float(px[j]), 0.05, float(-pz[j]))) for j in range(0, k - i + 1, step)]
                if len(path) > 1:
                    s.mark("skid", a, where=(float(px[0]), 0.05, float(pz[0])), power=1.7 if stands else round(min(1.7, 0.75 + float(v[i:k + 1].max()) / 90), 2), **({"spin": True} if stands else {}), path=path, until=b, made="tyre", surface="#C9CCD2", speed=round(float(v[i:k + 1].max()), 1), way=[0, 0, -1])
            if not marks:
                continue
            p, j = (float(px[0]), float(pz[0])), 0
            for q in range(1, len(px)):
                if math.hypot(px[q] - p[0], pz[q] - p[1]) >= 2.2 or q == len(px) - 1 and math.hypot(px[q] - p[0], pz[q] - p[1]) > 0.4:
                    long, turn = math.hypot(px[q] - p[0], pz[q] - p[1]), math.degrees(math.atan2(-(px[q] - p[0]), pz[q] - p[1]))
                    at = ((px[q] + p[0]) / 2, 0.035 + 0.002 * w, (pz[q] + p[1]) / 2)
                    s.rubber.append({"id": f"{car.id}-rubber-{len(s.fight.shots)}-{n}-{w}-{j}", "keys": [(round(float(t[min(len(t) - 1, i + q)]), 3), at, (0, turn, 0)), (1e3, at, (0, turn, 0))], "boxes": [], "stays": True, "parts": [part("Block", (car.wide * 0.62, 0.012, long + 0.1), (0, 0, 0), "#1A1B20", made="rubber")]})
                    p, j = (float(px[q]), float(pz[q])), j + 1
    for q in s.rubber:
        if q not in s.things:
            s.things.append(q)
            s.fight.wreck.append((len(s.fight.shots), {**q, "keys": [(0.0, *q["keys"][0][1:]), (1e3, *q["keys"][0][1:])]}))
    s.rubber = []
    return out


def _wrecked(s, car: Car, t: float, hard: float, yaw: float) -> None:
    """What a crash throws: glass, trim and a bumper that bounce over the road, dust, steam, a picture that jumps."""
    f, r = s.fight, random.Random(f"{car.id}{t}")
    y = math.radians(yaw)
    ahead, right = np.array([-math.sin(y), 0, math.cos(y)]), np.array([math.cos(y), 0, math.sin(y)])
    k = [q for q in s.things if q["id"].startswith(f"{car.id}-body")][-1]["keys"][0][1]
    nose = np.array([k[0], 2.0, k[2]]) + ahead * 7.4
    s.mark("crash", t, where=(float(nose[0]), 2.2, float(nose[2])), power=round(1.3 + 0.6 * hard, 2), normal=[float(-ahead[0]), 0.0, float(ahead[2])], way=[float(ahead[0]), 0.0, float(-ahead[2])], made="metal", surface="#8A8F98")
    s.mark("steam", t + 0.25, where=(float(nose[0] - 2 * ahead[0]), 3.2, float(nose[2] - 2 * ahead[2])), power=1.4)
    s.shake(t, 0.9 * hard)
    for i in range(int(9 + 7 * hard)):
        big = i == 0
        size, color, made = ((6.4, 0.7, 0.4), car.color, "paint") if big else ((r.uniform(0.2, 0.9), 0.12, r.uniform(0.2, 0.8)), r.choice((car.color, DARK, GLASS, "#FFF4D6", STEEL)), "paint")
        p = nose + right * r.uniform(-2.8, 2.8) * (0 if big else 1)
        v = -ahead * r.uniform(-6, 26) * hard + right * r.uniform(-24, 24) * hard + np.array([0, r.uniform(12, 34) * hard, 0])
        e, w, K, q = np.zeros(3), np.array([r.uniform(-700, 700), r.uniform(-300, 300), r.uniform(-500, 500)]) * (0.35 if big else 1), [(t, tuple(map(float, p)), (0.0, yaw, 0.0))], t
        e[1] = yaw
        while q < s.seconds + 1.2:
            q += 1 / KEYS
            v[1] -= FALL / KEYS
            p, e = p + v / KEYS, e + w / KEYS
            if p[1] < 0.12:
                p[1], v, w = 0.12, v * [0.55, -0.34, 0.55], w * 0.5
                if abs(v[1]) < 5:
                    K.append((round(q, 3), tuple(map(float, p)), (0.0, float(e[1]), 0.0)))
                    break
            K.append((round(q, 3), tuple(map(float, p)), tuple(map(float, e))))
        K = [*_few(K, 0.05, 3.0), (1e3, K[-1][1], K[-1][2])]
        s.things.append({"id": f"{car.id}-bit-{len(f.shots)}-{i}", "keys": K, "boxes": [], "stays": True, "parts": [part("Block", size, (0, 0, 0), color, made=made)]})
        f.wreck.append((len(f.shots), {**s.things[-1], "keys": [(0.0, *K[-1][1:]), (1e3, *K[-1][1:])]}))


def _shoved(s, car: Car, t: float, hard: float, yaw: float) -> None:
    """Another car that stands in the way is not a wall: it jumps forward, rocks on its springs and is bent where it was hit."""
    f, y = s.fight, math.radians(yaw)
    k = [q for q in s.things if q["id"].startswith(f"{car.id}-body")][-1]["keys"][0][1]
    way = np.array([-math.sin(y), math.cos(y)])
    nose = np.array([k[0], k[2]]) + way * 7.5
    for o in f.cars.values():
        if o is car or o.id in s.driven or math.dist(o.place, nose) > 10.5:
            continue
        q = np.arange(0, s.seconds + 1e-6, 1 / RATE)
        go = np.where(q > t, 1 - np.exp(-2.8 * np.maximum(q - t, 0)), 0.0)
        side = float(way @ [math.cos(math.radians(o.yaw)), math.sin(math.radians(o.yaw))])  # hit from beside or along
        along = float(way @ [-math.sin(math.radians(o.yaw)), math.cos(math.radians(o.yaw))])
        off = (np.array(o.place) - nose) @ [way[1], -way[0]]
        yaw_ = o.yaw + go * float(np.clip(off * -5, -24, 24)) * hard
        pitch, roll = _spring(0 * q, q, 1.6, 0.22, [(t, 90 * hard * along)]), _spring(0 * q, q, 1.5, 0.22, [(t, -110 * hard * side)])
        heave = np.clip(_spring(0 * q, q, 1.9, 0.26, [(t, 7 * hard)]), -0.5, 0.8)
        x, z = o.place[0] + way[0] * go * 8 * hard, o.place[1] + way[1] * go * 8 * hard
        rolled = o.rolled - go * 8 * hard * along / o.radius * 57.3 * -1
        i = np.unique(np.append(np.clip(np.round(np.arange(0, s.seconds + 1e-6, 1 / KEYS) * RATE).astype(int), 0, len(q) - 1), len(q) - 1))
        rows = [(round(float(q[j]), 4), float(x[j]), float(z[j]), 0.0, float(yaw_[j]), float(pitch[j]), float(roll[j]), float(heave[j]), 0.0, (float(rolled[j]),) * 2) for j in i]
        before = [r for r in rows if r[0] < t - 1e-6]
        f._car_goes(s, o, [*before, (rows[len(before)][0], *before[-1][1:])], "")
        o.bent = (-0.8 * hard if along > 0.4 else 0.8 * hard, int(t * 100))
        f._car_goes(s, o, rows[len(before):], "-bent")
        o.place, o.yaw, o.rolled, o.shot, o.rows, o.seen = (float(x[-1]), float(z[-1])), float(yaw_[-1]), float(rolled[-1]) % 360, len(f.shots), rows, []


# --- where it is seen from -----------------------------------------------------------------------------------------------------------


def chase(self, car: Car, view: str = "behind", at: float = 0.0, until: float | None = None, near: float = 1.0, turn: float = 0.0) -> "F.Shot":
    """The camera goes with a car that was sent off with `s.drive` before: behind, low, side, front, corner, wheel, tyre (a rear wheel that fills the picture), smoke (low behind a rear wheel), high, round (circles it once in the shot, or by `turn` degrees),
    passing (stands beside the road and turns after it as it shoots by). Two calls with `at` and `until` go from one view into the next. near < 1 comes closer."""
    _pick(VIEWS, view, "view of a car")
    rows = (car.seen if len(car.seen) == len(car.rows) else car.rows) if car.shot == len(self.fight.shots) else None
    end = min(self.seconds, self.seconds if until is None else float(until))
    if rows is None:
        rows = [(q, *car.place, 0.0, car.yaw, 0, 0, 0, 0, (0, 0)) for q in (0.0, self.seconds)]
    ts = np.array([q[0] for q in rows])
    X = [np.array([q[i] for q in rows], float) for i in (1, 2, 3, 4)]
    X = [np.concatenate([x[:1] - (x[1:2] - x[:1]) / max(1e-6, ts[1] - ts[0]), x, x[-1:] + (x[-1:] - x[-2:-1]) / max(1e-6, ts[-1] - ts[-2])]) for x in X]  # as if it had come from somewhere and went on
    ts = np.concatenate([[ts[0] - 1], ts, [ts[-1] + 1]])
    (ex, ey, ez), look, fov, lag, stands = VIEWS[view]
    w, bell = np.linspace(-1, 1, 7), np.hanning(9)[1:-1] / np.hanning(9)[1:-1].sum()
    mean = lambda x, q, wide: float(np.interp(q + wide * w, ts, x) @ bell)

    def where(q: float, late: float) -> tuple:
        """Where the car is for the camera. It turns after the car a little late, and falls back when the car shoots off."""
        x, z, u, y = mean(X[0], q, late), mean(X[1], q, late), mean(X[2], q, late), math.radians(mean(X[3], q - late * 0.7, late))
        go = [(mean(x_, q + 0.2, 0.1) - 2 * mean(x_, q, 0.1) + mean(x_, q - 0.2, 0.1)) / 0.04 for x_ in X[:2]] if late > 0.06 else (0.0, 0.0)
        n = math.hypot(*go)
        k = min(1.0, 5.0 / max(1e-6, n * 0.07)) * 0.07 * near
        return x - go[0] * k, z - go[1] * k, u, y

    def seen(p: tuple, o, up: float = 0.0) -> tuple:
        x, z, u, y = p
        return x + math.cos(y) * o[0] - math.sin(y) * o[2], o[1] + u * up, z + math.sin(y) * o[0] + math.cos(y) * o[2]
    still = seen(where(at + (end - at) * 0.5, 0.0), (ex * near, ey, ez)) if stands else None
    n = max(1, round((end - at) * 12))
    for i in range(n + 1):
        q = at + (end - at) * i / n
        a = math.radians((turn or (300 if view == "round" else 0)) * (i / n))
        o = (ex * near * math.cos(a) - ez * near * math.sin(a), ey, ex * near * math.sin(a) + ez * near * math.cos(a))
        self.cam((q, still or seen(where(q, lag), o, 0.4), seen(where(q, 0.05), look, 0.8), fov, None, "even" if i else "smooth"))
    return self


def car(self, id: str = "car", kind: str = "sport", at=(0.0, 0.0), yaw: float = 0.0, color: str | None = None, accent: str | None = None) -> Car:
    """A car in the scene, at a place (right, forward), its nose `yaw` degrees to the left of forward: kind = sport, police, van, pickup. It stands there in every shot until
    `s.drive(car, ...)` sends it off, and stays where that ends. The camera: `s.chase(car, "low")`."""
    c = Car(self, id, kind, at, yaw, color, accent)
    self.cars[id] = c
    return c


def _car_goes(self, s, car: Car, rows: list, more: str) -> None:
    for name, K, parts in car.things(rows):
        s.things.append({"id": f"{car.id}-{name}{more}", "keys": K, "boxes": [], "parts": parts, "stays": rows[-1][0] >= s.seconds - 0.05, "car": car.id})
    s.driven.add(car.id)


def frame_of(keys: list, t: float) -> CF:
    ts = [k[0] for k in keys]
    p, e = ([float(np.interp(t, ts, [k[n][i] for k in keys])) for i in range(3)] for n in (1, 2))
    return CF((p[0], p[1], -p[2]), euler_yxz(e))


def middles(shot, t: float) -> list:
    """Where the cars are that are driven in a shot: what the light and the camera care about when nobody else is there."""
    return [frame_of(q["keys"], t).p for q in shot.things if q.get("car") in shot.driven and "-body" in q["id"] and q["keys"][0][0] - 1e-6 <= t <= q["keys"][-1][0] + 0.05]


def park(shot) -> None:
    """Every car that nobody drives in this shot stands where it is. Called when the shot is finished."""
    for c in shot.fight.cars.values():
        if c.id not in shot.driven:
            q = (*c.place, 0.0, c.yaw, 0.0, 0.0, 0.0, 0.0, (c.rolled, c.rolled))
            shot.fight._car_goes(shot, c, [(0.0, *q), (shot.seconds, *q)], "-bent" if c.bent else "")
            c.speed = 0.0


for _f in (drive, chase):
    setattr(F.Shot, _f.__name__, _f)
F.Fight.car, F.Fight._car_goes = car, _car_goes
