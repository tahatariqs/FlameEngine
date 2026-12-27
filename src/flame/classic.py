"""Classic clothing for the people of a preview: a shirt, trousers and a t-shirt that are pictures wrapped round the body, and a flat face on the head, the way
Roblox has always done it. Every picture here is painted by Flame, in Roblox's own layout for classic clothes (585 x 559 pixels), so one can be saved and uploaded.

A picture is painted on a limb unrolled into a strip and folded up afterwards. Coordinates: x runs round the body, y down it, both in the pixels of Roblox's template;
a torso strip is 384 wide (front from 64 to 192, its middle 128, the middle of the back 320), an arm or a leg 256 (front 0 to 64, outside 128, back 192, inside 256)."""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import avatar
from .motion import forward

SIZE = (585, 559)
TORSO = {"R": (165, 74, 64, 128), "F": (231, 74, 128, 128), "L": (361, 74, 64, 128), "B": (427, 74, 128, 128), "U": (231, 8, 128, 64), "D": (231, 204, 128, 64)}
RIGHT = {"L": (19, 355, 64, 128), "B": (85, 355, 64, 128), "R": (151, 355, 64, 128), "F": (217, 355, 64, 128), "U": (217, 289, 64, 64), "D": (217, 485, 64, 64)}
LEFT = {"F": (308, 355, 64, 128), "L": (374, 355, 64, 128), "B": (440, 355, 64, 128), "R": (506, 355, 64, 128), "U": (308, 289, 64, 64), "D": (308, 485, 64, 64)}
K = 4  # painted so many times as fine as it is shown
LIMBS = {"torso": ("Waist", "Root"), "right": ("RightShoulder", "RightElbow", "RightWrist"), "left": ("LeftShoulder", "LeftElbow", "LeftWrist"), "right leg": ("RightHip", "RightKnee", "RightAnkle"), "left leg": ("LeftHip", "LeftKnee", "LeftAnkle")}


def rgb(c) -> np.ndarray:
    return np.array([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float)


def mix(a: str, b: str, k: float) -> str:
    return "#" + "".join(f"{round(x + (y - x) * k):02X}" for x, y in zip(rgb(a), rgb(b)))


def dark(c, k=0.3):
    return mix(c, "#05060C", k)


def lite(c, k=0.3):
    return mix(c, "#FFFFFF", k)


class Strip:
    """A limb unrolled. Everything that leaves it on one side comes back in on the other."""

    def __init__(self, wide: int, seed: int = 1):
        from PIL import Image, ImageDraw
        self.w = wide
        self.im = Image.new("RGBA", (wide * K, 128 * K), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.high = np.zeros((256, wide * 2), np.float32)  # folds, twice as fine as the template
        self.lit = np.ones((256, wide * 2), np.float32)
        self.r = np.random.default_rng(seed)
        self.y, self.x = np.mgrid[0:256, 0:wide * 2].astype(np.float32) / 2

    def _all(self, pts, mirror):
        ways = [[(x, y) for x, y in pts]] + ([[(256 - x, y) for x, y in pts]] if mirror else [])
        for q in ways:
            for o in (-self.w, 0, self.w):
                if max(x for x, _ in q) + o > -8 and min(x for x, _ in q) + o < self.w + 8:
                    yield [((x + o) * K, y * K) for x, y in q]

    def fill(self, color, y0=0, y1=128, x0=None, x1=None, mirror=False):
        """A band round everything, or from x0 to x1."""
        a, b = (0, self.w) if x0 is None else (x0, x1)
        return self.poly([(a, y0), (b, y0), (b, y1), (a, y1)], color, mirror=mirror)

    def poly(self, pts, color, mirror=False, line=None, wide=1.2):
        for q in self._all(pts, mirror):
            self.d.polygon(q, fill=color)
            if line:
                self.d.line([*q, q[0]], fill=line, width=max(1, round(wide * K)), joint="curve")
        return self

    def line(self, pts, color, wide=1.5, mirror=False):
        for q in self._all(pts, mirror):
            self.d.line(q, fill=color, width=max(1, round(wide * K)), joint="curve")
            for x, y in (q[0], q[-1]):
                r = wide * K / 2
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)
        return self

    def dot(self, x, y, r, color, mirror=False, line=None, tall=1.0):
        for q in self._all([(x, y)], mirror) if 0 <= x <= self.w else ():
            (a, b), = q
            self.d.ellipse([a - r * K, b - r * K * tall, a + r * K, b + r * K * tall], fill=color, outline=line, width=K if line else 0)
        return self

    def curve(self, pts, color, wide=1.5, mirror=False, n=24):
        """A line that goes smoothly through its points."""
        return self.line(smooth(pts, n), color, wide, mirror)

    # -- light and shade ---------------------------------------------------------------------------------------------------
    def _d(self, x0):
        d = self.x - x0
        return (d + self.w / 2) % self.w - self.w / 2

    def fold(self, x0, y0, x1, y1, wide=5.0, k=1.0, bend=0.0, mirror=False):
        """A fold of the cloth from one place to another: a soft ridge that dies at both ends."""
        for s in ((1, -1) if mirror else (1,)):
            a, b, c = (x0, x1, bend) if s > 0 else (256 - x0, 256 - x1, -bend)
            L = math.hypot(b - a, y1 - y0) or 1.0
            ux, uy = (b - a) / L, (y1 - y0) / L
            dx, dy = self._d(a), self.y - y0
            t = (dx * ux + dy * uy) / L
            off = -dx * uy + dy * ux - c * np.sin(np.pi * np.clip(t, 0, 1))
            self.high += k * wide * 0.5 * np.exp(-(off / (wide * (0.55 + 0.45 * np.sin(np.pi * np.clip(t, 0, 1))))) ** 2) * np.clip(np.minimum(t, 1 - t) * 4 + 0.15, 0, 1) ** 0.8 * ((t > -0.05) & (t < 1.05))
        return self

    def shade(self, x, y, rx, ry, k, mirror=False):
        """A soft dark (k < 0) or bright place."""
        for a in ((x, 256 - x) if mirror else (x,)):
            self.lit *= 1 + k * np.exp(-(self._d(a) / rx) ** 2 - ((self.y - y) / ry) ** 2)
        return self

    def band(self, y, below=5.0, k=-0.32):
        """The shadow under something that goes round: a belt, a hem, a cuff."""
        d = self.y - y
        self.lit *= 1 + k * np.where(d >= 0, np.exp(-d / below), np.exp(-(d / 0.5) ** 2) * 0)
        return self

    def done(self, weave=0.02, deep=1.0) -> np.ndarray:
        """The finished strip (256 rows), with the light of its folds in it."""
        gx = np.gradient(np.pad(self.high, ((0, 0), (4, 4)), "wrap"), axis=1)[:, 4:-4]
        gy = np.gradient(self.high, axis=0)
        s = np.clip(1 + deep * (-(gx * 0.55 + gy * 0.95)) * 0.62 + deep * 0.012 * self.high, 0.42, 1.42) * self.lit
        s *= 1.05 - 0.13 * (self.y / 128)
        for e in range(0, self.w, 64):  # the edges of the block it lies round
            if self.w == 384 and e == 128:
                continue
            s *= 1 - 0.10 * np.exp(-(self._d(e) / 2.2) ** 2) + 0.03 * np.exp(-((np.abs(self._d(e)) - 6) / 4) ** 2)
        s *= 1 + weave * self.r.normal(0, 1, s.shape)
        from PIL import Image
        a = np.asarray(self.im.resize((self.w * 2, 256), Image.BOX), np.float32) / 255
        c = a[..., :3] * s[..., None]
        c = np.where(s[..., None] > 1, 1 - (1 - a[..., :3]) * np.clip(2 - s[..., None], 0, 1), c)
        return np.dstack([np.clip(c, 0, 1), a[..., 3]])


def smooth(pts, n=24) -> list:
    from .choreo import rail_weights
    P = np.asarray(pts, float)
    return [tuple(q) for q in rail_weights(np.linspace(0, 1, n), len(P)) @ P] if len(P) > 2 else [tuple(q) for q in P]


# -- how cloth falls ---------------------------------------------------------------------------------------------------------
def _torso(s: Strip, k=1.0, n=1.0):
    """The folds every shirt has: from under the arms to the middle, across above the belt, long ones down the back."""
    r = s.r
    for y, x1, y1, b in ((16, 116, 40, 5), (26, 104, 58, 6), (40, 92, 78, 4)):
        s.fold(66, y, x1 + r.uniform(-6, 6), y1 + r.uniform(-5, 5), r.uniform(4, 6), 0.9 * k * n, b, mirror=True)
    for i in range(5):
        x = 74 + 24 * i + r.uniform(-6, 6)
        s.fold(x, 88 + r.uniform(-6, 4), x + r.uniform(-14, 14), 70 + r.uniform(-8, 6), r.uniform(3, 5), 0.8 * k, r.uniform(-3, 3))
    for x, y, x1, y1 in ((262, 18, 296, 48), (264, 34, 300, 74), (262, 60, 306, 88)):
        s.fold(x, y, x1, y1, r.uniform(4, 6), 0.9 * k, 5)
        s.fold(640 - x, y, 640 - x1, y1, r.uniform(4, 6), 0.9 * k, -5)
    s.fold(320, 30, 321, 82, 5, 0.5 * k)
    for x in (32, 224):
        s.shade(x, 14, 24, 20, -0.30 * k)
        for i in range(3):
            s.fold(x - 20 + 14 * i, 40 + 18 * i, x + 16, 52 + 18 * i, 4, 0.8 * k, 3)
    s.shade(128, 34, 40, 26, 0.07 * k)
    return s


def _arm(s: Strip, k=1.0):
    r = s.r
    for y, a in ((46, 1.0), (55, 1.3), (64, 1.0)):  # the elbow
        for x in (8, 40, 120, 200):
            s.fold(x + r.uniform(-8, 8), y + r.uniform(-3, 3), x + r.uniform(24, 38), y + r.uniform(-8, 9), r.uniform(3, 4.6), 0.75 * a * k, r.uniform(-3, 3))
    for i in range(6):
        x = 42 * i + r.uniform(-8, 8)
        s.fold(x, 4 + r.uniform(0, 8), x + r.uniform(-14, 14), 38 + r.uniform(-8, 8), r.uniform(4, 6), 0.6 * k, r.uniform(-4, 4))
        s.fold(x + 16, 72, x + 16 + r.uniform(-10, 10), 96, r.uniform(3.5, 5), 0.6 * k, r.uniform(-3, 3))
    return s.shade(224, 24, 26, 40, -0.22 * k).shade(96, 20, 22, 26, 0.08 * k)


def _leg(s: Strip, k=1.0, loose=1.0):
    r = s.r
    for x, y, x1, y1 in ((226, 4, 252, 30), (240, 2, 276, 22), (212, 6, 192, 34)):
        s.fold(x, y, x1, y1, 5, 0.9 * k, 4)
    for y in (52, 60, 68):  # the knee
        for x in (4, 66, 140, 204):
            s.fold(x + r.uniform(-8, 8), y + r.uniform(-3, 3), x + r.uniform(26, 44), y + r.uniform(-7, 7), r.uniform(3, 5), 0.8 * k, r.uniform(-3, 3))
    for i in range(7):
        x = 37 * i + r.uniform(-8, 8)
        s.fold(x, 10 + r.uniform(0, 8), x + r.uniform(-8, 8), 48 + r.uniform(-6, 6), r.uniform(4, 6), 0.5 * k * loose, r.uniform(-3, 3))
        s.fold(x + 12, 72 + r.uniform(-3, 4), x + 12 + r.uniform(-6, 6), 98 + r.uniform(-4, 4), r.uniform(4, 6), 0.55 * k * loose, r.uniform(-3, 3))
    return s.shade(224, 20, 26, 40, -0.25 * k)


def _pleats(s: Strip, y0, y1, n, k=0.9, wide=5.0):
    """Cloth that hangs: folds side by side from y0 to y1, deeper towards the hem."""
    for i in range(n):
        x = s.w * (i + s.r.uniform(-0.25, 0.25)) / n
        s.fold(x, y0, x + s.r.uniform(-4, 4), y1 + 14, wide * s.r.uniform(0.8, 1.2), k * s.r.uniform(0.7, 1.1), s.r.uniform(-2, 2))
    return s


def _skin(s: Strip, c, arm=False):
    """Bare skin with the shape of the muscles on it."""
    s.fill(c)
    d = dark(c, 0.35)
    if arm:
        for x in (32, 160):
            s.shade(x, 22, 17, 24, 0.10).shade(x, 74, 15, 20, 0.08)
        return s.shade(64, 52, 60, 5, -0.10).shade(224, 30, 20, 40, -0.16).shade(128, 8, 40, 8, 0.10)
    s.curve([(70, 40), (92, 48), (112, 47), (127, 39)], d, 1.6, True)
    s.line([(128, 30), (128, 100)], mix(c, d, 0.6), 1.4)
    for y in (60, 76, 91):
        s.curve([(105, y + 1), (116, y + 3), (127, y)], mix(c, d, 0.75), 1.3, True)
    s.curve([(100, 52), (97, 74), (106, 102)], mix(c, d, 0.6), 1.4, True)
    s.curve([(74, 8), (96, 12), (122, 9)], mix(c, d, 0.6), 1.3, True)
    s.shade(98, 32, 22, 12, 0.13, True).shade(112, 68, 8, 6, 0.09, True).shade(112, 84, 8, 6, 0.08, True).shade(98, 46, 24, 5, -0.12, True)
    s.line([(320, 14), (320, 98)], mix(c, d, 0.6), 1.5)
    for q in (-1, 1):
        s.curve([(320 + q * 8, 20), (320 + q * 34, 34), (320 + q * 44, 56)], mix(c, d, 0.55), 1.4)
        s.shade(320 + q * 24, 28, 18, 14, 0.08)
    return s


def _seam(s, pts, c, mirror=False):
    s.line(pts, dark(c, 0.45), 1.1, mirror)
    return s.line([(x + 1.4, y) for x, y in pts], lite(c, 0.10), 0.5, mirror)


def _belt(s, c, y0, y1, trim=None, buckle=None):
    s.fill(c, y0, y1)
    s.fill(lite(c, 0.16), y0, y0 + 1.0).fill(dark(c, 0.45), y1 - 1.2, y1)
    if trim:
        s.fill(trim, y0 + 1.6, y0 + 2.8).fill(trim, y1 - 3.4, y1 - 2.2)
    if buckle:
        m, h = (y0 + y1) / 2, (y1 - y0) / 2
        s.poly([(118, m - h - 1), (138, m - h - 1), (138, m + h + 1), (118, m + h + 1)], buckle, line=dark(buckle, 0.5)).poly([(122, m - h + 2), (134, m - h + 2), (134, m + h - 2), (122, m + h - 2)], dark(buckle, 0.45))
    return s.band(y1, 5)


def _crossed(s, c, under, trim, wide=11, skin=None, deep=62):
    """A robe closed left over right: the bare throat, the shirt under it, and the two edges."""
    if skin:
        s.poly([(96, 0), (160, 0), (128, 40)], skin)
        s.shade(128, 4, 26, 12, -0.18)
    s.poly([(89, 0), (98, 0), (128, 38), (158, 0), (167, 0), (128, 52)], under, line=dark(under, 0.3), wide=0.7)
    s.poly([(158, 0), (158 + wide, 0), (104, deep + 26), (96, deep + 12)], trim, line=dark(trim, 0.5), wide=0.9)
    s.poly([(98 - wide, 0), (98, 0), (156, deep + 24), (149, deep + 34)], trim, line=dark(trim, 0.5), wide=0.9)
    s.poly([(256 + 32, 0), (256 + 96, 0), (256 + 90, 7), (256 + 38, 7)], trim, line=dark(trim, 0.5), wide=0.9)
    return s


def _web(s, c, wide=0.8, y0=60, y1=128, n=8):
    """A spider's web along a hem."""
    step = s.w / n
    for i in range(n):
        x = i * step
        for a in (-0.9, -0.45, 0, 0.45, 0.9):
            s.line([(x + step / 2, y1 + 4), (x + step / 2 + a * step * 0.62, y1 + 4 - (y1 - y0) * (1 - 0.35 * abs(a)))], c, wide)
        for q in (0.3, 0.52, 0.74, 0.92):
            pts = [(x + step / 2 + a * step * 0.62 * q, y1 + 4 - (y1 - y0) * (1 - 0.35 * abs(a)) * q + 2.2 * (1 if k % 2 else 0)) for k, a in enumerate((-0.9, -0.67, -0.45, -0.22, 0, 0.22, 0.45, 0.67, 0.9))]
            s.line(pts, c, wide * 0.8)
    return s


def _blossom(s, x, y, r, c, heart, turn=0.0):
    """A cherry blossom of five notched petals."""
    for i in range(5):
        a = turn + 2 * math.pi * i / 5
        at = lambda q, w: (x + r * (q * math.sin(a) + w * math.cos(a)), y - r * (q * math.cos(a) - w * math.sin(a)))
        s.poly([at(0.1, 0), at(0.45, 0.36), at(0.85, 0.34), at(1.0, 0.16), at(0.88, 0), at(1.0, -0.16), at(0.85, -0.34), at(0.45, -0.36)], c, line=mix(c, heart, 0.35), wide=0.5)
        s.line([(x, y), at(0.5, 0)], heart, 0.6)
    return s.dot(x, y, r * 0.17, heart)


def _petals(s, c, heart, y0, y1, n, size=(5, 9)):
    """Blossoms and single petals that gather toward a hem."""
    for i in range(n):
        x, k = (i + s.r.uniform(-0.3, 0.3)) * s.w / n, float(s.r.random()) ** 0.55
        _blossom(s, x, y0 + (y1 - y0) * k, s.r.uniform(*size) * (0.55 + 0.45 * k), c if i % 3 else mix(c, "#FFFFFF", 0.45), heart, s.r.uniform(0, 6))
    for i in range(n):
        x, y, a = s.r.uniform(0, s.w), s.r.uniform(y0 - 20, y1), s.r.uniform(0, 6)
        s.poly([(x + 2.6 * math.cos(a), y + 2.6 * math.sin(a)), (x + 1.2 * math.cos(a + 1.6), y + 1.2 * math.sin(a + 1.6)), (x - 2.6 * math.cos(a), y - 2.6 * math.sin(a)), (x - 1.2 * math.cos(a + 1.6), y - 1.2 * math.sin(a + 1.6))], c)
    return s


def _flames(s, y, high, colors, n):
    """Tongues of fire that climb up from a hem."""
    for i, c in enumerate(colors):
        q, pts, k = high * (1 - 0.30 * i), [(-6, y + 6)], n * 2
        for j in range(k + 1):
            x = s.w * j / k
            pts += [(x - s.w / k * 0.18, y - q * 0.10), (x + s.w / k * 0.10 + 2, y - q * (1.0 if j % 2 else 0.62)), (x + s.w / k * 0.30, y - q * 0.28)]
        s.poly([*pts, (s.w + 6, y + 6)], c)
    return s


def _plate(s, x0, y0, x1, y1, c, mirror=False, rivets=True):
    """A piece of armour with a bright upper edge, a dark lower one and rivets."""
    cut = min(6, (x1 - x0) * 0.2)
    s.poly([(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1 - cut), (x1 - cut, y1), (x0 + cut, y1), (x0, y1 - cut), (x0, y0 + cut)], c, mirror, dark(c, 0.55), 1.2)
    s.line([(x0 + cut, y0 + 1.6), (x1 - cut, y0 + 1.6)], lite(c, 0.55), 1.0, mirror).line([(x0 + cut, y1 - 1.8), (x1 - cut, y1 - 1.8)], dark(c, 0.35), 1.2, mirror)
    if rivets:
        for x in (x0 + 5, x1 - 5):
            s.dot(x, y0 + 6, 1.3, lite(c, 0.5), mirror, dark(c, 0.6))
    return s.shade((x0 + x1) / 2, y0 + (y1 - y0) * 0.3, (x1 - x0) * 0.4, (y1 - y0) * 0.3, 0.14, mirror)


def _hand(s, skin, y=99):
    s.fill(skin, y, 128)
    for x in (12, 26, 40, 54, 138, 150, 164, 178):
        s.line([(x, 118), (x, 125.5)], dark(skin, 0.25), 0.8)
    return s


def _wraps(s, c, y0, y1, step=7.5):
    """Bandages wound round and round."""
    s.fill(c, y0, y1)
    y, i = y0, 0
    while y < y1 - 2:
        a = 3.2 * (-1) ** i
        s.line([(-8, y + a), (s.w + 8, y - a)], dark(c, 0.42), 1.1)
        s.line([(-8, y + a + 1.4), (s.w + 8, y - a + 1.4)], lite(c, 0.35), 0.6)
        y, i = y + step, i + 1
    return s.band(y0, 3, -0.2)


def _shoe(s, c, sole="#ECE8E0", y=99, lace=None, high=0, toe=None):
    """Lowest part of a leg: a shoe, with `high` a boot that comes up so far."""
    s.fill(c, y - high, 124.5).fill(sole, 122.5, 128)
    s.line([(-4, 122), (s.w + 4, 122)], dark(c, 0.5), 1.2)
    if high:
        s.fill(lite(c, 0.10), y - high, y - high + 4).line([(-4, y - high + 4.5), (s.w + 4, y - high + 4.5)], dark(c, 0.5), 1.0)
        s.fold(6, y - 4, 58, y + 2, 4, 0.9, 3).fold(8, y + 5, 56, y + 8, 4, 0.7, 2)
    if toe:
        s.fill(toe, 113, 122, -8, 72).line([(-8, 113), (72, 113)], dark(toe, 0.4), 1.0)
    if lace:
        for i in range(4 if not high else 6):
            q = 109 - 4.6 * i
            if q > y - high + 5:
                s.line([(22, q), (42, q - 2.4)], lace, 1.5).line([(42, q), (22, q - 2.4)], lace, 1.5)
    return s.band(y - high - 0.5, 2, -0.1).shade(32, 104, 16, 8, 0.10)


# -- shirts: (torso, arm) ----------------------------------------------------------------------------------------------------
def _new(seed=1):
    return Strip(384, seed), Strip(256, seed + 40)


def coat(c, a, skin, **k):
    """An open travelling coat over a dark uniform: a light hem, fire that climbs up from the edges."""
    t, s = _new(3)
    under, hem = "#1B1E2B", "#F3ECE0"
    t.fill(under)
    _seam(t, [(128, 10), (128, 98)], under)
    for y in (22, 40, 58, 76):
        t.dot(123, y, 2.1, "#D9B25A", line="#5A431C")
    t.poly([(100, 0), (156, 0), (150, 9), (106, 9)], lite(under, 0.10), line=dark(under, 0.5)).line([(128, 0), (128, 9)], dark(under, 0.6), 1.2)
    _belt(t, "#EDE6DA", 95, 107, buckle="#C9CED8")
    t.fill(under, 107, 128)
    for q in (0, 1):  # the coat: everything but a strip down the front
        t.poly([(0, 0), (96, 0), (88, 60), (84, 128), (0, 128)] if not q else [(160, 0), (384, 0), (384, 128), (172, 128), (168, 60)], c)
    _flames(t, 128, 46, (mix(c, a, 0.55), a, "#FFD071"), 9)
    t.poly([(108, 9), (148, 9), (150, 95), (106, 95)], under)
    t.poly([(103, 107), (153, 107), (154, 128), (102, 128)], under).poly([(104, 95), (152, 95), (153, 107), (103, 107)], "#EDE6DA").line([(104, 107), (152, 107)], "#8D8574", 1.1)
    t.poly([(119, 95), (137, 95), (137, 107), (119, 107)], "#C9CED8", line="#4B505C").poly([(123, 98), (133, 98), (133, 104), (123, 104)], "#4B505C")
    _seam(t, [(128, 10), (128, 94)], under)
    for y in (22, 40, 58, 76):
        t.dot(123, y, 2.1, "#D9B25A", line="#5A431C")
    t.poly([(108, 9), (148, 9), (152, 0), (104, 0)], lite(under, 0.12), line=dark(under, 0.5)).line([(128, 0), (128, 9)], dark(under, 0.6), 1.2)
    t.poly([(94, 0), (104, 0), (102, 60), (100, 128), (90, 128), (92, 60)], hem, True, dark(hem, 0.55), 0.9)
    t.fill(hem, 0, 4, 256, 384).line([(256, 4.5), (384, 4.5)], dark(hem, 0.5), 0.9)
    _torso(t, 0.9).shade(128, 50, 22, 60, -0.16)
    s.fill(c)
    _flames(s, 88, 40, (mix(c, a, 0.55), a, "#FFD071"), 6)
    s.fill(hem, 88, 95).line([(-4, 95), (260, 95)], dark(hem, 0.6), 1.2).line([(-4, 88), (260, 88)], dark(hem, 0.35), 0.8).fill(under, 95, 100)
    _hand(s, skin, 100)
    return t, _arm(s, 0.9).band(95, 6, -0.4)


def kimono(c, a, skin, **k):
    """A dark silk kimono with a web along sleeves and hem, and a broad belt tied with a cord."""
    t, s = _new(5)
    t.fill(c)
    _web(t, mix(c, a, 0.62), 0.8, 26, 74, 8)
    _crossed(t, c, "#F6EEF0", a, 10, skin, 58)
    d = mix(a, "#12060C", 0.72)
    t.fill(d, 68, 108).fill(a, 68, 71).fill(a, 105, 108)
    for i in range(16):
        x = 24 * i + 12
        t.poly([(x, 78), (x + 8, 88), (x, 98), (x - 8, 88)], mix(d, a, 0.35), line=mix(d, a, 0.7), wide=0.7)
    t.fill("#E9C46A", 86, 90).line([(-4, 86), (388, 86)], "#6A4E1E", 0.7).line([(-4, 90), (388, 90)], "#6A4E1E", 0.7)
    t.dot(128, 88, 5.4, "#E9C46A", line="#6A4E1E").dot(128, 88, 2.4, a)
    t.poly([(300, 62), (340, 62), (346, 104), (294, 104)], a, line=dark(a, 0.6)).poly([(311, 66), (329, 66), (331, 104), (309, 104)], dark(a, 0.25), line=dark(a, 0.6))
    t.band(68, 4, -0.2).band(108, 6)
    _torso(t, 0.6)
    s.fill(c)
    _web(s, mix(c, a, 0.72), 0.8, 34, 90, 5)
    s.fill(a, 90, 96).line([(-4, 90), (260, 90)], dark(a, 0.5), 1.0).fill(dark(c, 0.5), 96, 101)
    _hand(s, skin, 101)
    for x in (12, 26, 40, 54, 138, 150, 164, 178):
        s.dot(x - 5, 126, 2.2, a)
    return t, _pleats(_arm(s, 0.6), 60, 92, 7, 0.7).band(96, 6, -0.4)


def blossom(c, a, skin, **k):
    """A light kimono on which cherry blossom falls, and a broad dark belt."""
    t, s = _new(6)
    heart, d = dark(a, 0.45), mix(a, "#1A0A18", 0.78)
    t.fill(c)
    _petals(t, a, heart, 20, 62, 11, (6, 10))
    _crossed(t, c, "#FFFFFF", d, 10, skin, 58)
    t.fill(d, 68, 108).fill(a, 68, 70.5).fill(a, 105.5, 108).fill(lite(a, 0.35), 86, 90)
    _blossom(t, 128, 88, 10, lite(a, 0.4), heart)
    t.poly([(300, 62), (340, 62), (346, 104), (294, 104)], d, line=a).poly([(311, 66), (329, 66), (331, 104), (309, 104)], lite(d, 0.12), line=a)
    _petals(t, a, heart, 112, 126, 12, (4, 6))
    t.band(68, 4, -0.2).band(108, 6)
    _torso(t, 0.6)
    s.fill(c)
    _petals(s, a, heart, 44, 84, 10, (6, 10))
    s.fill(d, 90, 96).fill("#FFFFFF", 96, 101)
    _hand(s, skin, 101)
    return t, _pleats(_arm(s, 0.6), 60, 92, 7, 0.7).band(96, 6, -0.4)


def robe(c, a, skin, **k):
    """A mage's robe: runes on a stole, stars in the cloth."""
    t, s = _new(7)
    t.fill(c)
    for q, n in ((t, 46), (s, 0)):
        for _ in range(n):
            x, y = q.r.uniform(0, 384), q.r.uniform(4, 100)
            q.dot(x, y, q.r.uniform(0.5, 1.2), mix(c, a, 0.7))
    t.poly([(100, 0), (156, 0), (128, 26)], dark(c, 0.6))
    for m in (False, True):
        g = [(82, 0), (106, 0), (117, 30), (117, 128), (97, 128), (97, 34)]
        t.poly(g, dark(c, 0.45), m, a, 1.3)
    for i, y in enumerate((38, 56, 74, 116)):
        for x in (107, 149):
            t.dot(x, y, 5, None, line=a)
            t.line([(x - 3 + i, y - 3), (x + 3 - i, y + 3)], a, 1.0).line([(x + 2, y - 4), (x - 2 + i, y + 4)], a, 1.0)
    _belt(t, dark(a, 0.62), 94, 106, a)
    t.dot(128, 100, 8, dark(a, 0.3), line="#E9C46A").dot(128, 100, 4.6, lite(a, 0.45))
    t.dot(320, 44, 20, None, line=a).dot(320, 44, 15, None, line=mix(c, a, 0.6))
    for i in range(6):
        w = math.pi / 3 * i
        t.line([(320 + 19 * math.cos(w), 44 + 19 * math.sin(w)), (320 + 19 * math.cos(w + 2.094), 44 + 19 * math.sin(w + 2.094))], a, 1.0)
    _torso(t, 1.0)
    s.fill(c).fill(dark(c, 0.4), 78, 97).fill(a, 78, 80.5).fill(a, 94.5, 97)
    for i in range(8):
        s.dot(16 + 32 * i, 87, 4.2, None, line=a).line([(16 + 32 * i - 3, 87), (16 + 32 * i + 3, 87)], a, 1.0)
    _hand(s, skin, 100).fill("#0B0910", 97, 101)
    return t, _pleats(_arm(s, 0.9), 40, 90, 6, 0.6).band(97, 5, -0.4)


def royal(c, a, skin, **k):
    """A king's doublet: gold braid, a breastplate of brocade, a sash."""
    t, s = _new(9)
    t.fill(c)
    for i in range(16):
        for j in range(5):
            x, y = 24 * i + 12 * (j % 2), 10 + 20 * j
            t.poly([(x, y - 7), (x + 6, y), (x, y + 7), (x - 6, y)], mix(c, a, 0.16), line=mix(c, a, 0.32), wide=0.6)
    red = mix(c, "#8A1226", 0.7)
    t.poly([(92, 0), (164, 0), (154, 94), (102, 94)], red, line=a, wide=2.6)
    for y in (14, 28, 42, 56, 70, 84):
        t.curve([(105 + y * 0.08, y - 3), (117, y + 1), (127, y)], a, 1.8, True).dot(128, y, 2.7, a, line=dark(a, 0.6))
    t.poly([(104, 0), (152, 0), (128, 11)], "#F4EEE4", line="#9C9484")
    t.line([(64, 3), (92, 3)], a, 3, True)
    _belt(t, dark(a, 0.72), 94, 108, a, a)
    t.dot(128, 101, 3.4, "#FF3A4E")
    _torso(t, 0.7)
    s.fill(c).fill(a, 0, 4)
    for i in range(8):
        s.poly([(32 * i, 6), (32 * i + 14, 6), (32 * i + 10, 40), (32 * i + 4, 40)], red, line=dark(red, 0.5), wide=0.7)
    s.fill(a, 42, 45)
    _plate(s, 2, 54, 126, 96, a).fill(a, 54, 96, 128, 256)
    s.line([(128, 60), (256, 60)], lite(a, 0.5), 1.2).line([(128, 90), (256, 90)], dark(a, 0.4), 1.2).dot(64, 74, 8, dark(a, 0.35), line=dark(a, 0.6)).dot(64, 74, 5, "#FF3A4E")
    glove = "#1D1822"
    s.fill(glove, 96, 128)
    return t, _arm(s, 0.45).band(96, 5)


def gi(c, a, skin, **k):
    """A fighter's jacket without sleeves, a rope of beads painted over it, bandaged forearms."""
    t, s = _new(11)
    t.fill(c)
    _crossed(t, c, "#EFE7DA", lite(c, 0.16), 12, skin, 60)
    t.dot(320, 44, 19, "#F1EADC", line=dark(c, 0.5))
    t.curve([(305, 46), (312, 38), (320, 46), (328, 54), (336, 46)], dark(c, 0.2), 4.4).dot(320, 32, 3, dark(c, 0.2)).dot(320, 58, 3, dark(c, 0.2))
    _belt(t, a, 94, 108)
    t.poly([(119, 92), (139, 92), (137, 110), (121, 110)], a, line=dark(a, 0.55)).poly([(121, 106), (128, 106), (122, 128), (113, 128)], a, line=dark(a, 0.55)).poly([(129, 106), (136, 106), (146, 128), (137, 128)], a, line=dark(a, 0.55))
    _torso(t, 1.1)
    _skin(s, skin, True)
    s.fill(c, 0, 17)
    s.poly([(i * 8, 16 + (5 if i % 2 else 0)) for i in range(33)] + [(256, 10), (0, 10)], c)
    _wraps(s, "#F1EADC", 58, 120)
    return t, s.band(19, 6, -0.3)


def bare(c, a, skin, **k):
    """A bare chest with burning marks, claws of black running up the arms."""
    t, s = _new(13)
    _skin(t, skin)
    for y, w in ((26, 40), (46, 34), (66, 26)):
        t.poly([(131, y), (131 + w * 0.5, y - 9), (131 + w * 0.46, y - 3), (131 + w, y - 14), (131 + w * 0.5, y + 4), (131 + w * 0.42, y - 1), (131, y + 7)], a, True)
    t.poly([(311, 12), (329, 12), (324, 40), (334, 70), (320, 100), (306, 70), (316, 40)], a)
    for y in (24, 48, 72):
        for q in (-1, 1):
            t.poly([(320 + q * 6, y), (320 + q * 38, y - 12), (320 + q * 30, y - 2), (320 + q * 44, y + 6), (320 + q * 8, y + 8)], a)
    _belt(t, dark(c, 0.55), 100, 113, buckle="#D8CDB8").fill(dark(c, 0.7), 113, 128)
    _skin(s, skin, True)
    ink = "#120D16"
    s.fill(ink, 64, 128)
    s.poly([(0, 66)] + [(16 * i + 8 * (j - 1) * 0, 66 - (24 if i % 2 else 2) - (8 if i % 4 == 1 else 0)) for i in range(17) for j in (1,)] + [(256, 66)], ink)
    for x in (20, 84, 148, 212):
        s.poly([(x, 8), (x + 12, 26), (x + 4, 26), (x + 14, 46), (x - 4, 30), (x + 3, 30)], a)
    for x in (10, 26, 42, 58, 134, 150, 166, 182):
        s.poly([(x - 3.5, 128), (x + 3.5, 128), (x, 114)], "#E8DCC8")
    return t, s


def shozoku(c, a, skin, **k):
    """A ninja's suit: crossed cloth, straps, mail at the throat, wrapped forearms."""
    t, s = _new(15)
    t.fill(c)
    t.poly([(94, 0), (162, 0), (128, 44)], "#171A22")
    for i in range(-6, 7):
        t.line([(128 + i * 6 - 20, 0), (128 + i * 6 + 20, 40)], "#4A5060", 0.7).line([(128 + i * 6 + 20, 0), (128 + i * 6 - 20, 40)], "#4A5060", 0.7)
    t.poly([(162, 0), (176, 0), (104, 90), (94, 78)], dark(c, 0.35), line=dark(c, 0.7)).poly([(80, 0), (94, 0), (160, 78), (150, 90)], dark(c, 0.35), line=dark(c, 0.7))
    t.poly([(64, 78), (128, 78), (192, 78), (192, 128), (64, 128)], c)
    for q in ([(64, 70), (192, 6)], [(256, 6), (384, 70)], [(192, 6), (256, 6)], [(0, 70), (64, 70)]):
        t.line(q, "#2A1D18", 6.5).line(q, "#5A4032", 1.0)
    for x, y in ((92, 56), (120, 42), (148, 28)):
        t.poly([(x, y - 7), (x + 3, y - 2), (x + 8, y), (x + 3, y + 3), (x, y + 8), (x - 3, y + 3), (x - 8, y), (x - 3, y - 2)], "#C9CED8", line="#30343E", wide=0.8)
    _belt(t, a, 94, 107)
    t.poly([(150, 92), (164, 92), (163, 109), (151, 109)], a, line=dark(a, 0.55)).poly([(152, 107), (158, 107), (154, 128), (145, 128)], a, line=dark(a, 0.55))
    _torso(t, 1.0)
    s.fill(c).fill(a, 24, 29).line([(-4, 24), (260, 24)], dark(a, 0.5), 0.8).line([(-4, 29), (260, 29)], dark(a, 0.5), 0.8)
    _arm(s, 1.0)
    _wraps(s, "#D9D2C6", 60, 98)
    s.fill(dark(c, 0.55), 98, 128)
    s.poly([(4, 98), (60, 98), (54, 116), (32, 122), (10, 116)], "#8890A0", line="#2A2E38").shade(32, 106, 16, 8, 0.2)
    return t, s


def jacket(c, a, skin, **k):
    """A racing jacket, open over a white shirt."""
    t, s = _new(17)
    w = "#F1EEE8"
    t.fill(c).poly([(103, 0), (153, 0), (150, 128), (106, 128)], w)
    t.poly([(104, 0), (152, 0), (128, 15)], skin).curve([(104, 0), (116, 12), (128, 16), (140, 12), (152, 0)], mix(w, "#8A8F9C", 0.45), 2.2)
    t.poly([(80, 0), (103, 0), (108, 60), (107, 128), (98, 128), (98, 62)], dark(c, 0.18), True, dark(c, 0.6), 1.0)
    t.line([(108, 14), (109, 126)], "#D8DCE4", 1.6, True).line([(108, 14), (109, 126)], "#5A6070", 0.5, True)
    t.fill(a, 36, 43, 0, 84).fill(a, 36, 43, 172, 384).fill(w, 44.5, 47, 0, 84).fill(w, 44.5, 47, 172, 384)
    t.fill(dark(c, 0.35), 116, 128, 0, 98).fill(dark(c, 0.35), 116, 128, 158, 384)
    for x in range(0, 384, 5):
        if not 98 < x < 158:
            t.line([(x, 117), (x, 128)], dark(c, 0.6), 0.8)
    _seam(t, [(70, 80), (88, 92)], c, True)
    t.poly([(320, 58), (338, 92), (302, 92)], a, line=dark(c, 0.6)).poly([(320, 66), (330, 88), (310, 88)], c)
    _torso(t, 1.0).shade(128, 60, 18, 70, -0.10)
    s.fill(c).fill(a, 24, 31).fill(w, 32.5, 35)
    s.fill(w, 0, 100, 122, 134).line([(121, 0), (121, 98)], dark(c, 0.5), 0.8).line([(135, 0), (135, 98)], dark(c, 0.5), 0.8)
    s.fill(dark(c, 0.35), 91, 100)
    for x in range(0, 256, 5):
        s.line([(x, 92), (x, 100)], dark(c, 0.6), 0.8)
    _hand(s, skin, 100)
    return t, _arm(s, 1.1).band(100, 5, -0.35)


def hoodie(c, a, skin, **k):
    """A hoodie with a big pocket, strings and a print."""
    t, s = _new(19)
    t.fill(c)
    t.poly([(88, 0), (168, 0), (150, 17), (128, 23), (106, 17)], dark(c, 0.3), line=dark(c, 0.6)).poly([(106, 0), (150, 0), (128, 13)], skin)
    t.poly([(276, 0), (364, 0), (356, 26), (320, 40), (284, 26)], dark(c, 0.14), line=dark(c, 0.55))
    t.line([(112, 14), (110, 44)], "#F4F4F4", 1.8).line([(144, 14), (147, 40)], "#F4F4F4", 1.8).dot(110, 46, 1.9, "#C9CED8").dot(147, 42, 1.9, "#C9CED8")
    t.poly([(128, 34), (138, 50), (133, 50), (142, 68), (119, 52), (125, 52), (118, 40)], a, line=dark(a, 0.5))
    t.poly([(90, 82), (166, 82), (178, 114), (78, 114)], dark(c, 0.10), line=dark(c, 0.55), wide=1.4)
    t.fill(dark(c, 0.28), 116, 128)
    for x in range(0, 384, 5):
        t.line([(x, 117), (x, 128)], dark(c, 0.55), 0.8)
    _torso(t, 1.25)
    s.fill(c).fill(dark(c, 0.28), 90, 100)
    for x in range(0, 256, 5):
        s.line([(x, 91), (x, 100)], dark(c, 0.55), 0.8)
    s.fill(a, 18, 26).line([(-4, 18), (260, 18)], dark(a, 0.4), 0.8).line([(-4, 26), (260, 26)], dark(a, 0.4), 0.8)
    _hand(s, skin, 100)
    return t, _arm(s, 1.35).band(100, 5, -0.35)


def suit(c, a, skin, **k):
    """A long dark coat, a waistcoat, a tie."""
    t, s = _new(21)
    vest = dark(c, 0.35)
    t.fill(c).poly([(94, 0), (162, 0), (150, 128), (106, 128)], vest).poly([(98, 0), (158, 0), (128, 52)], "#F2F2F4")
    t.poly([(98, 0), (110, 0), (126, 14), (115, 22)], "#FFFFFF", True, "#8A8F9C", 0.9)
    t.poly([(124, 12), (132, 12), (134, 19), (132, 21), (136, 58), (128, 68), (120, 58), (124, 21), (122, 19)], a, line=dark(a, 0.5)).line([(123, 30), (133, 36)], lite(a, 0.35), 1.3).line([(122, 42), (134, 48)], lite(a, 0.35), 1.3)
    t.poly([(111, 128), (145, 128), (145, 72), (128, 58), (111, 72)], vest)
    t.poly([(124, 12), (132, 12), (134, 19), (132, 21), (134, 50), (128, 62), (122, 50), (124, 21), (122, 19)], a, line=dark(a, 0.5)).line([(123, 30), (133, 36)], lite(a, 0.35), 1.3).line([(123, 41), (133, 47)], lite(a, 0.35), 1.3)
    for y in (72, 86, 100):
        t.dot(128, y, 2.3, "#D9B25A", line="#5A431C")
    t.poly([(76, 0), (97, 0), (112, 62), (106, 74), (84, 34), (92, 28)], lite(c, 0.10), True, dark(c, 0.6), 1.1)
    _seam(t, [(110, 70), (104, 128)], c, True)
    _seam(t, [(72, 88), (94, 86)], c, True)
    t.poly([(154, 30), (170, 28), (168, 38), (156, 39)], "#F2F2F4", line="#8A8F9C", wide=0.8)
    _seam(t, [(320, 8), (320, 128)], c)
    _torso(t, 0.7)
    s.fill(c).fill("#F2F2F4", 95, 100)
    for y in (78, 84, 90):
        s.dot(116, y, 1.8, "#D9B25A", line="#5A431C")
    _hand(s, skin, 100)
    return t, _arm(s, 0.8).band(95, 3, -0.3)


def plate(c, a, skin, **k):
    """A knight's plate over a coloured tunic."""
    t, s = _new(23)
    m, d = "#B4BDCC", "#59616F"
    t.fill(d)
    _plate(t, 66, 2, 190, 74, m, rivets=False)
    t.line([(128, 4), (128, 72)], dark(m, 0.45), 1.6).curve([(68, 30), (98, 44), (128, 34)], dark(m, 0.4), 1.4, True).curve([(66, 8), (96, 16), (118, 4)], a, 3.0, True)
    t.poly([(128, 16), (140, 24), (138, 42), (128, 54), (118, 42), (116, 24)], c, line=a, wide=2.0).line([(128, 22), (128, 48)], a, 2.4).line([(120, 31), (136, 31)], a, 2.4)
    for i in range(3):
        _plate(t, 68, 72 + 8 * i, 188, 82 + 8 * i, mix(m, d, 0.10 * i), rivets=False)
    _plate(t, 262, 2, 378, 90, m)
    t.line([(320, 6), (320, 88)], dark(m, 0.4), 1.6)
    for x in (32, 224):
        for y in (14, 34, 54, 74):
            t.fill(dark(d, 0.3), y, y + 3, x - 30, x + 30)
    _belt(t, "#4A3020", 96, 107, a, a)
    t.fill(c, 107, 128)
    t.shade(98, 22, 20, 16, 0.24, True)
    s.fill(d)
    _plate(s, 0, 0, 256, 16, m, rivets=False)
    _plate(s, 0, 14, 256, 28, m, rivets=False).fill(a, 27, 29.5)
    for y in range(34, 52, 4):
        s.line([(-4, y), (260, y)], dark(d, 0.4), 1.2)
    _plate(s, 0, 50, 256, 62, m, rivets=False).dot(128, 56, 5, a, line=dark(a, 0.5))
    _plate(s, 0, 62, 256, 100, m).fill(a, 62, 64.5).fill(a, 97, 100)
    s.fill(d, 100, 128)
    for x in (12, 26, 40, 54, 138, 150, 164, 178):
        _plate(s, x - 6, 108, x + 6, 126, m, rivets=False)
    return t, s.shade(32, 78, 14, 20, 0.2).shade(128, 78, 20, 20, 0.18)


def laced(c, a, skin, **k):
    """Laced armour over a crossed robe."""
    t, s = _new(25)
    m = mix(c, "#15161C", 0.55)
    t.fill(c)
    _crossed(t, c, "#F1EADC", "#F1EADC", 9, skin, 40)
    t.poly([(70, 34), (186, 34), (192, 96), (64, 96)], m, line=dark(m, 0.6)).fill(m, 22, 96, 192, 384).fill(m, 34, 96, 0, 64)
    for j, y in enumerate((36, 51, 66, 81)):
        t.line([(-4, y + 13), (388, y + 13)], dark(m, 0.65), 2.0).line([(-4, y), (388, y)], lite(m, 0.4), 1.0)
        for i in range(38):
            t.line([(10 * i + 3, y + 2.5), (10 * i + 7, y + 10)], a, 2.2)
    t.poly([(116, 40), (140, 40), (140, 64), (128, 72), (116, 64)], dark(m, 0.4), line=a, wide=1.8).dot(128, 53, 6.5, a).dot(128, 53, 3.0, dark(m, 0.4))
    _belt(t, a, 96, 107)
    _torso(t, 0.35)
    s.fill(c)
    for j, y in enumerate((0, 11, 22)):
        s.fill(m, y, y + 10).line([(-4, y + 10), (260, y + 10)], dark(m, 0.65), 1.6).line([(-4, y + 1), (260, y + 1)], lite(m, 0.4), 0.9)
        for i in range(26):
            s.line([(10 * i + 3, y + 2.5), (10 * i + 7, y + 8)], a, 2.0)
    _arm(s, 0.7)
    s.fill(m, 64, 99).fill(a, 64, 66.5).fill(a, 96.5, 99)
    for i in range(8):
        s.fill(lite(m, 0.30), 69, 94, 32 * i + 4, 32 * i + 12)
    _hand(s, skin, 99)
    return t, s.band(33, 6, -0.35)


def frame(c, a, skin, **k):
    """A robot: plates, joints, lines of light."""
    t, s = _new(27)
    d = "#262A34"
    t.fill(d)
    _plate(t, 68, 2, 126, 58, c, True)
    t.poly([(110, 14), (146, 14), (154, 32), (128, 58), (102, 32)], d, line=dark(c, 0.5)).dot(128, 32, 12, a, line=lite(a, 0.4)).dot(128, 32, 7, lite(a, 0.65))
    for i in range(4):
        _plate(t, 88, 60 + 9 * i, 168, 68 + 9 * i, "#8B94A6", rivets=False)
    t.line([(72, 62), (84, 92)], a, 2.2, True)
    _plate(t, 262, 4, 378, 60, c)
    for i in range(3):
        t.fill(a, 68 + 9 * i, 71 + 9 * i, 292, 348)
    _plate(t, 4, 6, 60, 56, "#8B94A6", True)
    _plate(t, 66, 98, 190, 126, c, rivets=False)
    _plate(t, 260, 98, 380, 126, c, rivets=False)
    s.fill(d)
    _plate(s, 2, 2, 126, 40, c).fill(c, 2, 40, 130, 254)
    s.fill(a, 43, 46)
    for y in (49, 53, 57):
        s.line([(-4, y), (260, y)], "#59616F", 1.6)
    _plate(s, 2, 61, 126, 98, c).fill(c, 61, 98, 130, 254).fill(a, 78, 81, 8, 58)
    s.fill("#8B94A6", 100, 128)
    for x in (12, 26, 40, 54, 138, 150, 164, 178):
        s.line([(x, 108), (x, 128)], d, 1.6)
    return t, s.shade(32, 20, 16, 12, 0.14).shade(32, 76, 16, 12, 0.14)


def tee(c, a, skin, **k):
    """A plain t-shirt with short sleeves: what a `tshirt` picture goes on."""
    t, s = _new(29)
    t.fill(c).poly([(104, 0), (152, 0), (128, 13)], skin).curve([(103, 0), (116, 11), (128, 15), (140, 11), (153, 0)], dark(c, 0.3), 2.0)
    _torso(t, 1.1)
    _skin(s, skin, True)
    s.fill(c, 0, 44).line([(-4, 42), (260, 42)], dark(c, 0.35), 0.8)
    return t, s.band(44, 6, -0.35)


# -- trousers: (hips, leg) ---------------------------------------------------------------------------------------------------
def _low(seed):
    t, s = _new(seed)
    return t, s


def bound(c, a, skin, wrap="#EDE6DA", shoe="#17151C", **k):
    """Wide trousers, bound below the knee, and flat shoes."""
    t, s = _low(31)
    t.fill(c, 92, 128)
    s.fill(c)
    _leg(s, 1.2)
    s.poly([(0, 58)] + [(16 * i, 64 + (3 if i % 2 else 0)) for i in range(17)] + [(256, 58)], c)
    _wraps(s, wrap, 68, 102)
    s.fill(shoe, 102, 124).fill("#D8CDB8", 124, 128).line([(-4, 102), (260, 102)], dark(shoe, 0.4), 1.0)
    s.line([(32, 102), (10, 114)], "#E9E2D4", 2.6).line([(32, 102), (54, 114)], "#E9E2D4", 2.6)
    return t, s.band(66, 5, -0.4)


def skirt(c, a, skin, **k):
    """The long skirt of a kimono: it closes in front, a web grows up from its hem, wooden sandals under it."""
    t, s = _low(33)
    t.fill(c, 92, 128)
    s.fill(c)
    _web(s, mix(c, a, 0.72), 0.9, 44, 112, 4)
    s.fill(a, 108, 114).line([(-4, 108), (260, 108)], dark(a, 0.5), 1.0)
    s.poly([(238, 0), (252, 0), (252, 114), (232, 114)], a, line=dark(a, 0.55))  # the edge where it closes
    s.fill("#F4ECE8", 114, 121).fill("#3A241C", 121, 128).line([(32, 114), (12, 121)], a, 2.4).line([(32, 114), (52, 121)], a, 2.4)
    return t, _pleats(s, 4, 108, 8, 0.75, 6).band(114, 4, -0.5).shade(224, 40, 20, 70, -0.2)


def petals(c, a, skin, **k):
    """The long skirt that goes with `blossom`: the flowers lie thick at its hem."""
    t, s = _low(34)
    heart, d = dark(a, 0.45), mix(a, "#1A0A18", 0.78)
    t.fill(c, 92, 128)
    s.fill(c)
    _petals(s, a, heart, 40, 106, 16, (6, 11))
    s.fill(d, 108, 114).poly([(238, 0), (250, 0), (250, 108), (234, 108)], mix(c, a, 0.45), line=dark(a, 0.3))
    s.fill("#FFFFFF", 114, 121).fill("#3A241C", 121, 128).line([(32, 114), (12, 121)], a, 2.4).line([(32, 114), (52, 121)], a, 2.4)
    return t, _pleats(s, 4, 108, 8, 0.75, 6).band(114, 4, -0.5).shade(224, 40, 20, 70, -0.2)


def hem(c, a, skin, **k):
    """The lower half of a long robe, runes along its edge, pointed shoes."""
    t, s = _low(35)
    t.fill(c, 92, 128)
    s.fill(c)
    s.fill(dark(c, 0.4), 90, 110).fill(a, 90, 92.5).fill(a, 107.5, 110)
    for i in range(8):
        x = 16 + 32 * i
        s.dot(x, 100, 4.6, None, line=a).line([(x - 3, 97 + i % 3), (x + 3, 103 - i % 3)], a, 1.1)
    s.fill(dark(c, 0.45), 0, 110, 246, 256).fill(dark(c, 0.45), 0, 110, 0, 8).line([(8, 0), (8, 110)], a, 1.6)
    _shoe(s, "#2A2230", "#15111C", 111)
    return t, _pleats(s, 2, 108, 8, 0.9, 6).band(110, 4, -0.5)


def greaves(c, a, skin, metal=None, boot="#2A2028", **k):
    """Fine trousers under armour for the shins."""
    t, s = _low(37)
    m = metal or a
    t.fill(c, 92, 128)
    s.fill(c)
    _leg(s, 0.8)
    _plate(s, 0, 50, 256, 66, m, rivets=False).dot(32, 58, 6, lite(m, 0.2), line=dark(m, 0.5))
    _plate(s, 0, 66, 256, 104, m).line([(32, 68), (32, 102)], lite(m, 0.5), 1.8).line([(35, 68), (35, 102)], dark(m, 0.4), 1.2)
    s.fill(boot, 104, 124).fill("#15111C", 124, 128)
    _plate(s, 2, 106, 62, 121, m, rivets=False)
    return t, s.band(48, 3, -0.2)


def hakama(c, a, skin, **k):
    """Wide pleated trousers down to white socks and straw sandals."""
    t, s = _low(39)
    t.fill(c, 92, 128)
    s.fill(c)
    for x in (10, 32, 54, 140, 164, 186):
        s.line([(x, 0), (x + (x - 32) * 0.05, 104)], dark(c, 0.45), 1.3).line([(x + 1.6, 0), (x + 1.6, 104)], lite(c, 0.12), 0.7)
    s.fill(dark(c, 0.3), 101, 105)
    s.fill("#F2EDE4", 105, 123).fill("#B08A52", 123, 128).line([(32, 107), (10, 122)], "#C9A05C", 3).line([(32, 107), (54, 122)], "#C9A05C", 3).fill("#C9A05C", 108, 111, 100, 160)
    return t, _pleats(s, 2, 100, 9, 0.8, 5).band(105, 5, -0.5)


def torn(c, a, skin, **k):
    """Black trousers in rags, bare clawed feet."""
    t, s = _low(41)
    ink = "#17121A"
    t.fill(ink, 92, 128)
    s.fill(mix(skin, ink, 0.6))
    s.fill(ink, 0, 70)
    s.poly([(0, 60)] + [(9.15 * i, (100, 72, 92, 66, 104, 80, 96)[i % 7]) for i in range(29)] + [(256, 60)], ink, line="#060408")
    _leg(s, 1.1)
    s.poly([(18, 30), (44, 26), (34, 34), (48, 40), (22, 42)], mix(skin, ink, 0.35)).line([(60, 4), (66, 66)], a, 1.5)
    s.fill(mix(skin, ink, 0.75), 106, 128)
    for x in (8, 24, 40, 56):
        s.poly([(x - 5, 128), (x + 5, 128), (x, 114)], "#E8DCC8")
    return t, s


def jeans(c, a, skin, shoe="#F1EEE8", **k):
    """Jeans and trainers."""
    t, s = _low(43)
    t.fill(c, 92, 128)
    s.fill(c)
    _leg(s, 1.25)
    s.shade(32, 30, 14, 26, 0.24).shade(32, 82, 12, 16, 0.12).shade(160, 28, 16, 20, 0.14)
    t.fill(dark(c, 0.15), 96, 104).line([(0, 96.5), (384, 96.5)], "#C98A3A", 0.7).line([(0, 103.5), (384, 103.5)], "#C98A3A", 0.7).fill("#15131A", 97.5, 102.5)
    t.poly([(120, 95), (136, 95), (136, 105), (120, 105)], "#D8DCE4", line="#4B505C")
    for x in (64, 127, 193, 255):
        s.line([(x, 0), (x, 100)], dark(c, 0.4), 1.2).line([(x - 2, 0), (x - 2, 100)], "#C98A3A", 0.5)
    s.curve([(64, 20), (48, 17), (38, 0)], dark(c, 0.4), 1.2).curve([(66, 22), (47, 19), (36, 0)], "#C98A3A", 0.5)
    s.poly([(144, 8), (180, 8), (180, 30), (162, 38), (144, 30)], dark(c, 0.08), line=dark(c, 0.45))
    s.fill(lite(c, 0.25), 98, 103)
    _shoe(s, shoe, "#FFFFFF" if shoe != "#FFFFFF" else "#D8DCE4", 104, a, toe=lite(shoe, 0.5)).fill(a, 118, 121)
    return t, s


def cargo(c, a, skin, shoe="#F2F2F2", **k):
    """Loose trousers with side pockets, gathered at the ankle, over trainers."""
    t, s = _low(45)
    t.fill(c, 92, 128)
    s.fill(c)
    _leg(s, 1.45, 1.2)
    s.poly([(74, 40), (118, 40), (118, 74), (74, 74)], dark(c, 0.12), line=dark(c, 0.5), wide=1.3).poly([(72, 38), (120, 38), (120, 49), (72, 49)], lite(c, 0.05), line=dark(c, 0.5), wide=1.3).dot(96, 45, 1.7, "#C9CED8")
    s.fill(dark(c, 0.35), 95, 101)
    for x in range(0, 256, 5):
        s.line([(x, 95), (x, 101)], dark(c, 0.6), 0.8)
    _shoe(s, shoe, "#FFFFFF", 101, "#30343E").fill(a, 108, 113, 66, 126).fill(a, 118, 121)
    return t, s.band(101, 3, -0.25)


def dress(c, a, skin, **k):
    """Suit trousers with a crease, and polished shoes."""
    t, s = _low(47)
    t.fill(c, 92, 128)
    s.fill(c)
    _leg(s, 0.7)
    s.line([(32, 0), (32, 104)], lite(c, 0.18), 1.2).line([(33.4, 0), (33.4, 104)], dark(c, 0.4), 0.8).line([(160, 0), (160, 104)], dark(c, 0.3), 1.0)
    _shoe(s, "#17181E", "#0B0B0F", 105)
    return t, s.shade(32, 112, 12, 5, 0.5)


def boots(c, a, skin, boot="#3A2A22", **k):
    """Plain trousers in high boots."""
    t, s = _low(49)
    t.fill(c, 92, 128)
    s.fill(c)
    _leg(s, 1.1)
    _shoe(s, boot, dark(boot, 0.6), 99, a, high=26)
    return t, s


def struts(c, a, skin, **k):
    """A robot's legs."""
    t, s = _low(51)
    t.fill("#262A34", 92, 128)
    s.fill("#262A34")
    _plate(s, 2, 2, 126, 46, c).fill(c, 2, 46, 130, 254).fill(a, 49, 52)
    for y in (55, 59, 63):
        s.line([(-4, y), (260, y)], "#59616F", 1.6)
    _plate(s, 2, 67, 126, 102, c).fill(c, 67, 102, 130, 254).fill(a, 82, 85, 8, 58)
    _plate(s, 0, 104, 256, 124, "#8B94A6").fill("#15171E", 124, 128)
    return t, s


SHIRTS = {f.__name__: f for f in (coat, kimono, blossom, robe, royal, gi, bare, shozoku, jacket, hoodie, suit, plate, laced, frame, tee)}
PANTS = {f.__name__: f for f in (bound, skirt, petals, hem, greaves, hakama, torn, jeans, cargo, dress, boots, struts)}


# -- Roblox's layout ---------------------------------------------------------------------------------------------------------
def template(torso: np.ndarray | None, limb: np.ndarray | None) -> np.ndarray:
    """Strips folded up into a classic clothing picture, at twice Roblox's size: (1118, 1170, 4), 0 to 1. The left limb is the right one in a mirror."""
    out = np.zeros((SIZE[1] * 2, SIZE[0] * 2, 4), np.float32)

    def put(rect, a):
        x, y, w, h = (2 * q for q in rect)
        out[y:y + h, x:x + w] = a
        out[y:y + h, x - 2:x] = a[:, :1]  # a little over the edge, so that no line shows where two sides meet
        out[y:y + h, x + w:x + w + 2] = a[:, -1:]
        out[y - 2:y, x:x + w] = a[:1]
        out[y + h:y + h + 2, x:x + w] = a[-1:]
    if torso is not None:
        for f, x in (("R", 0), ("F", 64), ("L", 192), ("B", 256)):
            put(TORSO[f], torso[:, 2 * x:2 * (x + TORSO[f][2])])
        put(TORSO["U"], np.repeat(torso[:2, 128:384].mean(0, keepdims=True), 128, 0))
        put(TORSO["D"], np.repeat(torso[-2:, 128:384].mean(0, keepdims=True), 128, 0) * (0.7, 0.7, 0.7, 1))
    if limb is not None:
        flip = limb[:, ::-1]
        for f, x in (("F", 0), ("L", 64), ("B", 128), ("R", 192)):
            put(LEFT[f], limb[:, 2 * x:2 * x + 128])
        for f, x in (("L", 0), ("B", 64), ("R", 128), ("F", 192)):
            put(RIGHT[f], flip[:, 2 * x:2 * x + 128])
        for box, a in ((LEFT, limb), (RIGHT, flip[:, 384:])):
            put(box["U"], np.repeat(a[:2, :128].mean(0, keepdims=True), 128, 0))
            put(box["D"], np.repeat(a[-2:, :128].mean(0, keepdims=True), 128, 0) * (0.75, 0.75, 0.75, 1))
    return out


@lru_cache(64)
def shirt(name: str, c: str, a: str, skin: str) -> np.ndarray:
    t, s = SHIRTS[name](c, a, skin)
    return template(t.done(), s.done())


@lru_cache(64)
def pants(name: str, c: str, a: str, skin: str) -> np.ndarray:
    t, s = PANTS[name](c, a, skin)
    return template(t.done(), s.done())


def save(a: np.ndarray, file: Path) -> Path:
    """A clothing picture in the size Roblox takes, for its Shirt or Pants."""
    from PIL import Image
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if im.size != SIZE:
        im = im.resize(SIZE, Image.BOX)
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    im.save(file)
    return Path(file)


# -- faces -------------------------------------------------------------------------------------------------------------------
def _eyes(p, kind="oval", ink="#0E0C10", x=0.105, y=0.36, w=0.030, h=0.056):
    for s in (-1, 1):
        cx = 0.5 + s * x
        if kind == "oval":
            p.oval(cx, y, w, h, ink)
        elif kind == "lids":
            p.oval(cx, y, w * 1.1, h * 0.95, ink)
            p.wipe([(cx - 0.08, y - 0.10), (cx + 0.08, y - 0.10), (cx + 0.08, y - 0.012), (cx - 0.08, y - 0.012)])
            p.line([(cx - 0.055, y - 0.014), (cx + 0.055, y - 0.014)], ink, 0.016)
        elif kind == "slant":
            p.oval(cx, y, w * 1.15, h * 0.95, ink)
            p.wipe([(cx - s * 0.08, y - 0.02), (cx - s * 0.08, y - 0.12), (cx + s * 0.08, y - 0.12), (cx + s * 0.08, y - 0.075)])
        elif kind == "shut":
            p.line([(cx - 0.045, y), (cx, y + 0.012), (cx + 0.045, y)], ink, 0.017)
        elif kind == "press":
            p.line([(cx + s * 0.045, y - 0.032), (cx - s * 0.035, y), (cx + s * 0.045, y + 0.032)], ink, 0.018)
        elif kind == "cross":
            p.line([(cx - 0.035, y - 0.035), (cx + 0.035, y + 0.035)], ink, 0.018)
            p.line([(cx - 0.035, y + 0.035), (cx + 0.035, y - 0.035)], ink, 0.018)
        elif kind == "lash":
            p.oval(cx, y, w * 1.12, h, ink)
            for i in range(3):
                p.line([(cx + s * (0.012 + 0.010 * i), y - 0.045 + 0.018 * i), (cx + s * (0.040 + 0.012 * i), y - 0.066 + 0.024 * i)], ink, 0.010)
        elif kind == "round":
            p.oval(cx, y, 0.046, 0.070, ink)
            p.oval(cx, y, 0.036, 0.059, "#FFFFFF")
            p.oval(cx, y + 0.004, 0.014, 0.020, ink)


def _brows(p, tilt=0.05, y=0.262, ink="#0E0C10", wide=0.020, x=0.105, L=0.055):
    for s in (-1, 1):
        cx = 0.5 + s * x
        p.line([(cx - s * L, y + tilt), (cx + s * L * 0.2, y + tilt * 0.05 - 0.006), (cx + s * L * 1.1, y - tilt * 0.5)], ink, wide)


class _Face:
    """A picture one can draw on with numbers from 0 to 1."""
    N = 512

    def __init__(self):
        from PIL import Image, ImageDraw
        self.im = Image.new("RGBA", (self.N * 2, self.N * 2), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def _p(self, pts):
        return [(x * self.N * 2, y * self.N * 2) for x, y in pts]

    def oval(self, x, y, w, h, c):
        n = self.N * 2
        self.d.ellipse([(x - w) * n, (y - h) * n, (x + w) * n, (y + h) * n], fill=c)

    def poly(self, pts, c):
        self.d.polygon(self._p(smooth(pts + pts[:1], 60)), fill=c)

    def wipe(self, pts):
        self.d.polygon(self._p(pts), fill=(0, 0, 0, 0))

    def line(self, pts, c, w):
        q, r = self._p(smooth(pts, 40)), w * self.N
        self.d.line(q, fill=c, width=max(1, round(2 * r)), joint="curve")
        for x, y in q:
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=c)

    def done(self) -> np.ndarray:
        from PIL import Image
        a = np.asarray(self.im.resize((self.N, self.N), Image.LANCZOS), np.float32) / 255
        return a


def face(mood="calm", kind="plain", ink="#0E0C10", glow=None) -> np.ndarray:
    """One of Flame's own faces in the flat classic style, as a (512, 512, 4) picture for the front of the head. kind = plain, lady, beard, fangs, scar."""
    p, red, n = _Face(), "#A8283A", glow or ink
    lady, fangs = kind == "lady", kind == "fangs"
    eye = "lash" if lady else "oval"
    if mood in ("calm", "focus", "angry", "grin", "wide", "weary"):
        style = {"calm": eye, "focus": "lids" if not lady else "lash", "angry": "slant", "grin": eye, "wide": "round", "weary": "lids"}[mood]
        _eyes(p, style, n)
    if mood in ("focus", "angry", "grin") and not (lady and mood == "focus"):
        _brows(p, {"focus": 0.022, "angry": 0.052, "grin": 0.040}[mood], 0.258, wide=0.022 if mood == "angry" else 0.017)
    if mood in ("wide", "weary"):
        _brows(p, -0.030, 0.245 if mood == "wide" else 0.270, wide=0.015)
    lip = red if lady else ink
    if mood == "calm":
        p.line([(0.415, 0.665), (0.5, 0.685), (0.585, 0.665)] if lady else [(0.40, 0.67), (0.60, 0.67)], lip, 0.018)
    elif mood == "focus":
        p.line([(0.42, 0.678), (0.5, 0.664), (0.58, 0.678)], lip, 0.018)
    elif mood == "angry":
        p.line([(0.385, 0.70), (0.44, 0.672), (0.53, 0.665), (0.615, 0.690)], lip, 0.020)
    elif mood in ("grin", "shout"):
        if mood == "shout":
            _eyes(p, "slant", n)
            _brows(p, 0.056, 0.250, wide=0.023)
            p.poly([(0.40, 0.60), (0.5, 0.585), (0.60, 0.60), (0.635, 0.74), (0.5, 0.765), (0.365, 0.74)], ink)
            p.poly([(0.425, 0.615), (0.5, 0.605), (0.575, 0.615), (0.572, 0.640), (0.5, 0.632), (0.428, 0.640)], "#FFFFFF")
            p.poly([(0.42, 0.735), (0.5, 0.700), (0.58, 0.735), (0.5, 0.748)], red)
        else:
            p.poly([(0.345, 0.60), (0.42, 0.655), (0.5, 0.668), (0.58, 0.655), (0.655, 0.60), (0.60, 0.735), (0.5, 0.775), (0.40, 0.735)], ink)
            p.poly([(0.385, 0.645), (0.5, 0.685), (0.615, 0.645), (0.575, 0.715), (0.5, 0.735), (0.425, 0.715)], "#FFFFFF")
        if fangs:
            for s in (-1, 1):
                p.d.polygon(p._p([(0.5 + s * 0.085, 0.625), (0.5 + s * 0.045, 0.632), (0.5 + s * 0.062, 0.695)]), fill="#FFFFFF")
    elif mood in ("pain", "hurt"):
        _eyes(p, "press" if mood == "pain" else "cross", ink)
        if mood == "pain":
            _brows(p, 0.045, 0.262)
            p.poly([(0.385, 0.62), (0.5, 0.632), (0.615, 0.62), (0.625, 0.725), (0.5, 0.712), (0.375, 0.725)], ink)
            p.poly([(0.402, 0.640), (0.5, 0.650), (0.598, 0.640), (0.605, 0.705), (0.5, 0.694), (0.395, 0.705)], "#FFFFFF")
            for x in (0.435, 0.478, 0.522, 0.565):
                p.line([(x, 0.64), (x, 0.70)], ink, 0.007)
            p.line([(0.40, 0.673), (0.60, 0.673)], ink, 0.007)
        else:
            p.oval(0.5, 0.685, 0.052, 0.060, ink)
    elif mood == "closed":
        _eyes(p, "shut", ink)
        p.line([(0.43, 0.675), (0.57, 0.675)], lip, 0.016)
    elif mood == "wide":
        p.oval(0.5, 0.690, 0.045, 0.056, ink)
    elif mood == "weary":
        p.line([(0.42, 0.690), (0.5, 0.672), (0.58, 0.690)], lip, 0.016)
    if kind == "beard":
        mouth = p.im.crop((int(0.36 * 1024), int(0.58 * 1024), int(0.64 * 1024), int(0.78 * 1024)))
        p.poly([(0.17, 0.52), (0.24, 0.62), (0.34, 0.585), (0.5, 0.560), (0.66, 0.585), (0.76, 0.62), (0.83, 0.52), (0.80, 0.80), (0.66, 0.92), (0.5, 0.95), (0.34, 0.92), (0.20, 0.80)], "#2A1C14")
        p.poly([(0.40, 0.655), (0.5, 0.640), (0.60, 0.655), (0.585, 0.725), (0.5, 0.735), (0.415, 0.725)], "#C98A68" if mood in ("calm", "focus", "weary", "closed", "angry") else ink)
        p.im.alpha_composite(mouth, (int(0.36 * 1024), int(0.58 * 1024)))
    if kind == "scar":
        p.line([(0.665, 0.44), (0.745, 0.57)], "#8E2A2A", 0.012)
        p.line([(0.740, 0.46), (0.665, 0.555)], "#8E2A2A", 0.012)
    return p.done()


def bought() -> Path:
    """Where pictures somebody brought along lie: faces, shirts, trousers and t-shirts (`flame wear picture.png --as face`)."""
    from .worn import folder
    return folder() / "pictures"


def theirs(kind: str, name: str | None) -> np.ndarray | None:
    """A picture of the user's own, 0 to 1 with alpha, or None if this computer has none of that name."""
    f = bought() / kind / f"{name}.png" if name else None
    return _open(str(f), f.stat().st_mtime_ns) if f is not None and f.is_file() else None


@lru_cache(64)
def _open(file: str, stamp) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.open(file).convert("RGBA"), np.float32) / 255


def keep(file: Path, kind: str, name: str | None = None) -> str:
    """Takes a face, shirt, trousers or t-shirt picture into Flame's folder."""
    import re

    from PIL import Image

    from .core import FlameError
    file = Path(file)
    if not file.is_file():
        raise FlameError(f"There is no file {file}.", "no-file", str(file), "Give the path of the picture.")
    try:
        im = Image.open(file).convert("RGBA")
    except OSError:
        raise FlameError(f"{file.name} is not a picture.", "bad-picture", str(file), "Give a .png.") from None
    if kind in ("shirt", "pants"):
        if abs(im.width / im.height - SIZE[0] / SIZE[1]) > 0.02:
            raise FlameError(f"{file.name} is {im.width} x {im.height}: that is no classic clothing.", "bad-picture", str(file), "A classic shirt or trousers picture is 585 x 559, in Roblox's template.")
    elif im.width > 512:
        im = im.resize((512, round(im.height * 512 / im.width)), Image.LANCZOS)
    name = re.sub(r"[^a-z0-9]+", "-", (name or file.stem).lower()).strip("-")[:40] or kind
    out = bought() / kind / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return name


# -- on the body -------------------------------------------------------------------------------------------------------------
@lru_cache(None)
def _span() -> dict:
    """{joint: (its limb, where the limb begins and ends, up and down, seen from the joint)}."""
    rest, out = forward({})[1], {}
    for limb, js in LIMBS.items():
        ys = [(avatar.part(j, "block")[0][:, 1] + rest[j].p[1]) for j in js]
        top, low = max(y.max() for y in ys), min(y.min() for y in ys)
        out.update({j: (limb, top - rest[j].p[1], low - rest[j].p[1]) for j in js})
    return out


@lru_cache(None)
def corners(joint: str, body: str) -> np.ndarray:
    """A part of the body, corner by corner: place, normal and where it lies on the person's picture (see `sheet`)."""
    V, M, T = avatar.part(joint, body)
    i = np.asarray(T).reshape(-1)
    P, N = np.asarray(V, float)[i], np.asarray(M, float)[i]
    if joint == "Neck":
        lo, hi = P.min(0), P.max(0)
        f = np.cross(P[1::3] - P[::3], P[2::3] - P[::3])
        f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
        front = np.repeat((f[:, 2] < -0.12) | (P.reshape(-1, 3, 3)[..., 2].max(1) < lo[2] * 0.55), 3)
        u, v = (hi[0] - P[:, 0]) / (hi[0] - lo[0]), (hi[1] - P[:, 1]) / (hi[1] - lo[1])
        uv = np.where(front[:, None], np.stack([u, v], 1), 0.004)
        return np.hstack([P, N, uv]).astype(np.float32)
    limb, top, low = _span()[joint]
    f = np.cross(P[1::3] - P[::3], P[2::3] - P[::3]) + 1e-9 * N[::3]
    f = np.where((np.einsum("ij,ij->i", f, N[::3]) < 0)[:, None], -f, f) / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12)
    lo, hi = P.min(0), P.max(0)
    q = (P - lo) / np.maximum(hi - lo, 1e-9)
    down = np.clip((top - P[:, 1]) / (top - low), 0, 1)
    k = np.repeat(np.abs(f * (1.0, 1.001, 1.002)).argmax(1), 3)
    s = np.repeat(f, 3, axis=0)
    ends = (k == 1) & ((s[:, 1] > 0) & (P[:, 1] > top - 0.12) | (s[:, 1] < 0) & (P[:, 1] < low + 0.12))
    k = np.where((k == 1) & ~ends, np.where(np.abs(P[:, 2] - (lo[2] + hi[2]) / 2) > np.abs(P[:, 0] - (lo[0] + hi[0]) / 2), 2, 0), k)  # the cut at an elbow or a knee goes on in the colour of the side
    s = np.where(np.abs(s) < 1e-6, P - (lo + hi) / 2, s)
    box = TORSO if limb == "torso" else LEFT if limb.startswith("left") else RIGHT
    side = np.where(k == 2, np.where(s[:, 2] < 0, "F", "B"), np.where(k == 0, np.where(s[:, 0] > 0, "R", "L"), np.where(s[:, 1] > 0, "U", "D")))
    side = np.repeat(side[::3], 3)
    u = np.select([side == "F", side == "B", side == "R", side == "L"], [1 - q[:, 0], q[:, 0], 1 - q[:, 2], q[:, 2]], 1 - q[:, 0])
    v = np.select([side == "U", side == "D"], [1 - q[:, 2], q[:, 2]], down)
    r = np.array([box[x] for x in side], float)
    px = r[:, 0] + 0.5 + u * (r[:, 2] - 1)
    py = r[:, 1] + 0.5 + v * (r[:, 3] - 1) + (SIZE[1] if "leg" in limb else 0)
    return np.hstack([P, N, np.stack([px / SIZE[0], py / (2 * SIZE[1])], 1)]).astype(np.float32)


def look(a: dict) -> dict:
    """What an actor of a preview has on as classic clothes: {"shirt", "pants", "c", "a", "skin", ...}, or the plain colours of the body."""
    col = a.get("colors", {})
    base = col.get("all", "#D9DCE4")
    out = {"skin": {z: col.get(z, col.get("arms" if z == "hands" else "legs" if z == "feet" else z, base)) for z in ("head", "torso", "arms", "hands", "legs", "feet")}}
    dressed = dict(a.get("classic") or {})
    name, *own = a.get("outfit") or [None]
    if name:
        from .worn import wardrobe
        for x in wardrobe().get(name, []):  # pictures the user brought for this outfit
            dressed.update({k: x[k] for k in ("shirt", "pants", "tshirt", "face", "faces", "stays") if k in x})
        out["own"] = own[:2]
    return {**out, **{k: v for k, v in dressed.items() if v}}


@lru_cache(64)
def sheet(spec: str) -> np.ndarray:
    """Everything classic one person has on, in one picture: above torso and arms, below the legs, each in Roblox's layout, skin where nothing is worn."""
    d = json.loads(spec)
    skin, (c, a) = d["skin"], (d.get("own") or [None, None])
    W, H = SIZE[0] * 2, SIZE[1] * 2
    out = np.ones((2 * H, W, 4), np.float32)

    def paint(y0, box, col, low=None):
        for x, y, w, h in box.values():
            out[y0 + 2 * y - 2:y0 + 2 * (y + h) + 2, 2 * x - 2:2 * (x + w) + 2, :3] = rgb(col) / 255
            if low and h == 128:
                out[y0 + 2 * y + 2 * 99:y0 + 2 * (y + h) + 2, 2 * x - 2:2 * (x + w) + 2, :3] = rgb(low) / 255
    paint(0, TORSO, skin["torso"])
    for box in (LEFT, RIGHT):
        paint(0, box, skin["arms"], skin["hands"])
        paint(H, box, skin["legs"], skin["feet"])

    def over(y0, a_, rows=slice(None)):
        if a_ is None:
            return
        if a_.shape[:2] != (H, W):
            from PIL import Image
            a_ = np.asarray(Image.fromarray((a_ * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS), np.float32) / 255
        t = out[y0:y0 + H][rows]
        al = a_[rows][..., 3:]
        t[..., :3] = t[..., :3] * (1 - al) + a_[rows][..., :3] * al
    flesh = d.get("flesh") or skin["head"]
    made = lambda kind, table, f: theirs(kind, d.get(kind)) if d.get(kind) and d[kind] not in table else f(d[kind], d.get("c") or c, d.get("a") or a, flesh) if d.get(kind) else None
    low, up = made("pants", PANTS, lambda n, *q: pants(n, d.get("p") or q[0], *q[1:])), made("shirt", SHIRTS, shirt)
    top = slice(0, 2 * 272)
    over(0, low, top)
    over(H, low, slice(2 * 272, None))
    over(0, up)
    if d.get("gloves"):
        for box in (LEFT, RIGHT):
            for x, y, w, h in box.values():
                a0 = 2 * (y + 97) if h == 128 else 2 * y if y > box["F"][1] else None  # from the wrist down, and the fist from below
                if a0 is not None:
                    g = out[a0:2 * (y + h) + 2, 2 * x - 2:2 * (x + w) + 2, :3]
                    g[:] = rgb(d["gloves"]) / 255
                    if h == 128:
                        g[:6] *= 0.55
                        g[34:36] *= 0.7
    t = theirs("tshirt", d.get("tshirt"))
    if t is not None:
        from PIL import Image
        x, y, w, h = (2 * q for q in TORSO["F"])
        q = np.asarray(Image.fromarray((t * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255
        out[y:y + h, x:x + w, :3] = out[y:y + h, x:x + w, :3] * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]
    return out


FACES = ("plain", "lady", "beard", "fangs", "scar")
MOODS = {"calm": "Stare", "focus": "FuriousFinnFace", "angry": "FuriousGeorge", "shout": "DrillSergeant", "grin": "Vampire", "pain": "NotAgain", "hurt": "GreaterThanUnderScoreLessThan", "closed": "DashUnderscoreDash", "wide": "Shocked", "weary": "TiredFace"}


@lru_cache(64)
def head(spec: str) -> np.ndarray:
    """The skin of the head with the face on it, seen from the front."""
    d = json.loads(spec)
    out = np.ones((512, 512, 4), np.float32)
    out[..., :3] = rgb(d["skin"]) / 255

    def fit(f):
        if f.shape[:2] == (512, 512):
            return f
        from PIL import Image
        return np.asarray(Image.fromarray((f * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), np.float32) / 255
    f = theirs("face", d.get("picture"))
    f = fit(face(d.get("mood", "calm"), d.get("kind", "plain"), glow=d.get("eyes")) if f is None else f)
    own = theirs("face", d["over"][0]) if d.get("over") else None
    if own is not None:  # the part of their own face that a mood does not change
        x0, y0, x1, y1 = (round(512 * q) for q in d["over"][1:])
        f = f.copy()
        f[y0:y1, x0:x1] = fit(own)[y0:y1, x0:x1]
    out[..., :3] = out[..., :3] * (1 - f[..., 3:]) + f[..., :3] * f[..., 3:]
    out[:6, :6, :3] = rgb(d["skin"]) / 255
    return out


def names(a: dict, joint: str, mood: str | None) -> str:
    """The name of the picture that lies on this part of somebody; `picture` gives it."""
    d = look(a)
    if joint != "Neck":
        d.pop("face", None)
        d.pop("faces", None)
        d.pop("stays", None)
        return "classic:" + json.dumps(d, sort_keys=True)
    mood = (mood or "calm").partition("-")[0]
    faces = d.get("faces") or {}
    own = faces.get(mood) or (d.get("face") if mood in ("calm", "focus", "grin") else None)  # an angry one looks angry, whatever face they came with
    q = {"skin": d["skin"]["head"], "mood": mood, "kind": d.get("kind", "plain"), "eyes": a.get("eyes") if a.get("eyeGlow") else None}
    if own or theirs("face", MOODS.get(mood, "").lower()) is not None:
        q["picture"] = own or MOODS[mood].lower()
        if not own and d.get("face") and d.get("stays"):
            q["over"] = [d["face"], *d["stays"]]
    return "face:" + json.dumps({k: v for k, v in q.items() if v}, sort_keys=True)


@lru_cache(256)
def _tones(name: str) -> dict:
    p, out = picture(name), {}
    for j in [q for js in LIMBS.values() for q in js]:
        D = corners(j, "block")[::3]
        c = p[np.clip(D[:, 7] * p.shape[0], 0, p.shape[0] - 1).astype(int), np.clip(D[:, 6] * p.shape[1], 0, p.shape[1] - 1).astype(int), :3].mean(axis=0)
        out[j] = "#" + "".join(f"{round(float(v) * 255):02X}" for v in c)
    return out


def tone(a: dict, joint: str) -> str:
    """The one colour that stands for what somebody has on there: for pieces of a body in a game."""
    return look(a)["skin"]["head"] if joint == "Neck" else _tones(names(a, joint, None))[joint]


def picture(name: str) -> np.ndarray:
    kind, _, spec = name.partition(":")
    return head(spec) if kind == "face" else sheet(spec)


def shape(a: dict, joint: str, mood: str | None = None, body: str | None = None) -> tuple:
    """(mesh, colour) of a part of somebody, with its picture on it, for a renderer that takes `people.Loose` (flame.over)."""
    from .people import Loose
    D = corners(joint, body or avatar.usual())
    m = Loose((D[:, :3], D[:, 3:6], np.arange(len(D)).reshape(-1, 3)))
    m.uv, m.picture = D[:, 6:8], names(a, joint, mood)
    p = picture(m.picture)
    i = (np.clip(D[::3, 7] * p.shape[0], 0, p.shape[0] - 1).astype(int), np.clip(D[::3, 6] * p.shape[1], 0, p.shape[1] - 1).astype(int))
    return m, tuple(float(q) for q in p[i][:, :3].mean(axis=0))


__all__ = ["FACES", "PANTS", "SHIRTS", "corners", "face", "keep", "look", "names", "pants", "picture", "save", "shape", "shirt", "tone"]
