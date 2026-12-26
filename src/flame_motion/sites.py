"""More places to fight in: a corridor in an old mansion by moonlight, a dojo, a rooftop over a city at night. `f.place("corridor")` puts one round a fight, see places.py."""
from __future__ import annotations

import math
import random
from functools import lru_cache

import numpy as np

from .places import _compartment, _put, _shade, curtain, facets, frame, spot, turned


def _lathe_lamp(f, x: float, y: float, z: float, brass: str, lamp: str, k: float = 1.0) -> None:
    """A lamp on a wall: a bracket and a glass that glows."""
    _put(f, turned((0.0, -0.05), (0.34, 0.0), (0.38, 0.12), (0.20, 0.22), (0.10, 0.5), (0.13, 0.9), (0.06, 1.1), (0.0, 1.12)), (x, y, z), 0.8 * k, brass, "metal")
    _put(f, turned((0.16, 0.0), (0.42, 0.18), (0.50, 0.5), (0.40, 0.9), (0.26, 1.12), (0.30, 1.2)), (x - math.copysign(0.18, x), y + 0.55, z), 0.8 * k, lamp, glow=2.0)


def _chandelier(f, y: float, z: float, brass: str, lamp: str) -> None:
    _put(f, "Cylinder", (0, y + 0.9, z), (0.12, 1.9, 0.12), brass, "metal")
    _put(f, turned((0.0, -0.5), (0.18, -0.42), (0.30, -0.1), (0.14, 0.2), (0.22, 0.5), (0.0, 0.7)), (0, y, z), 1.0, brass, "metal")
    for i in range(6):
        a = i * math.pi / 3
        x, w = 1.25 * math.cos(a), 1.25 * math.sin(a)
        _put(f, "Bevel", (x / 2, y - 0.1, z + w / 2), (0.1, 0.1, 1.25), brass, "metal", turn=(0, math.degrees(math.atan2(-x, w)), 0))
        _put(f, turned((0.0, 0.0), (0.14, 0.05), (0.20, 0.3), (0.08, 0.62), (0.0, 0.7)), (x, y, z + w), 1.0, lamp, glow=2.6)


def corridor(f, way=(-36.0, 80.0), seed: int = 5, wall="#2C3550", wood="#4A2B20", cloth="#8E1F33", rug="#7A1626", lamp="#FFBE78", doors=((1, 13.5), (1, 40.5))) -> None:
    """A long corridor in an old mansion at night: tall windows on one side that throw moonlight over a chequered marble floor, doors, lamps and pictures on the other, a red
    rug, pillars, chandeliers. It runs along forward, 16 studs wide and 11.6 high; the camera stays in it. Somebody can break out of the `doors`."""
    r = random.Random(seed)
    a, b = way
    mid, long, brass = (a + b) / 2, b - a, "#C9922F"
    trim, dark = _shade(wood, 1.35), _shade(wood, 0.55)
    f.box((0, -0.5, mid), (17, 1, long), "#6E727E", made="stone")
    f.box((0, 0.03, mid), (5.6, 0.07, long), rug, made="carpet")
    for x in (-1, 1):
        _put(f, "Block", (x * 2.62, 0.045, mid), (0.16, 0.075, long), brass, "metal")
    n = int(long / 2.1)
    for i in range(n):  # marble squares on both sides of the rug
        for j, x in enumerate((-6.75, -4.65, 4.65, 6.75)):
            if (i + j) % 2:
                _put(f, "Block", (x, 0.004, a + 1.05 + 2.1 * i), (2.06, 0.02, 2.06), "#1C2029" if (i + j) % 4 else "#232833", "stone")
    doors = [(int(math.copysign(1, x)), round((z - 4.5) / 9) * 9 + 4.5) for x, z in doors if a + 6 < z < b - 6]
    f.doors = [{"tag": f"door-{i + 1}", "at": (x * 8.3, z), "side": x, "size": (4.7, 7.9), "color": _shade(wood, 1.1)} for i, (x, z) in enumerate(doors)]
    for i, (x, z) in enumerate(doors):
        _compartment(f, x, z, wall, wood, brass, lamp, f"door-{i + 1}")
    for x in (-1, 1):
        f.box((x * 8.4, 10.2, mid), (0.8, 3.4, long), wall, made="wood")
        cuts = [a, *(z + q * 2.45 for z in sorted(z for s, z in doors if s == x) for q in (-1, 1)), b]
        for p, q in zip(cuts[::2], cuts[1::2]):
            m, w = (p + q) / 2, q - p
            f.box((x * 8.4, 1.75, m), (0.8, 3.5, w), wall, made="wood")
            _put(f, "Bevel", (x * 7.90, 1.35, m), (0.22, 2.7, w), wood, "wood")
            _put(f, "Bevel", (x * 7.76, 0.30, m), (0.34, 0.60, w), dark, "wood")
            _put(f, "Bevel", (x * 7.74, 2.76, m), (0.42, 0.18, w), trim, "wood")
        _put(f, "Bevel", (x * 7.72, 9.35, mid), (0.5, 0.36, long), trim, "wood")
        _put(f, "Bevel", (x * 7.50, 11.2, mid), (1.0, 0.7, long), dark, "wood")
        _put(f, "Bevel", (x * 7.05, 11.0, mid), (0.2, 0.24, long), brass, "metal")
        face = -90.0 * x
        for k in range(math.ceil((a - 5) / 9), int((b + 5) // 9) + 1):
            z = k * 9.0
            if a - 1 < z < b + 1:  # a pillar between two bays
                f.box((x * 8.3, 6.0, z), (1.0, 5.2, 1.7), wall, made="wood")
                _put(f, "Bevel", (x * 7.72, 5.5, z), (0.5, 11.0, 0.95), _shade(wall, 1.35), "plaster")
                _put(f, "Bevel", (x * 7.58, 0.55, z), (0.72, 1.1, 1.3), dark, "wood")
                _put(f, "Bevel", (x * 7.58, 9.7, z), (0.72, 0.7, 1.3), brass, "metal")
            z += 4.5
            if not a < z < b or (x, z) in doors:
                continue
            if x < 0:  # a tall window
                f.box((x * 8.62, 6.0, z), (0.12, 5.2, 7.4), "#26304A", made="glass", drawn=False)
                _put(f, "Block", (x * 8.70, 6.0, z), (0.06, 6.4, 5.4), "#4E74C8", None, glow=0.7)
                _put(f, frame(5.4, 6.8, 0.42, 0.34), (x * 7.98, 6.0, z), 1.0, trim, "wood", turn=(0, face, 0))
                for q in (-0.9, 0.9):
                    _put(f, "Bevel", (x * 8.40, 6.0, z + q), (0.2, 6.2, 0.12), wood, "wood")
                for y in (4.6, 6.4, 8.0):
                    _put(f, "Bevel", (x * 8.40, y, z), (0.2, 0.12, 5.0), wood, "wood")
                for q in (-1, 1):
                    f.box((x * 8.4, 6.0, z + q * 3.4), (0.8, 5.4, 1.6), wall, made="wood")
                    _put(f, curtain(7.4, 1.7, 0.42, 6, q * int(x), k % 4), (x * 7.46, 9.3, z + q * 2.95), 1.0, cloth, "cloth", turn=(0, face, 0))
            else:  # wallpaper, a picture and lamps
                f.box((x * 8.4, 6.0, z), (0.8, 5.4, 9.0), wall, made="wood")
                w, h = r.choice(((3.0, 3.8), (4.2, 3.0), (2.6, 3.4)))
                _put(f, frame(w + 0.7, h + 0.7, 0.36, 0.3), (x * 7.98, 6.1, z), 1.0, brass, "metal", turn=(0, face, 0))
                _put(f, "Block", (x * 7.95, 6.1, z), (0.05, h, w), r.choice(("#1B2A33", "#33201C", "#22301F")), "plaster")
                _put(f, "Ball", (x * 7.92, 5.9 - h * 0.1, z), (0.06, h * 0.42, w * 0.34), r.choice(("#8A5A3A", "#5A6E7E", "#8E7A4A")), "plaster")
                for q in (-1, 1):
                    _lathe_lamp(f, x * 7.62, 5.6, z + q * 3.15, brass, lamp)
    f.box((0, 11.9, mid), (17, 0.4, long), "#3A4058", made="plaster")
    for z in np.arange(math.ceil(a / 9) * 9.0, b, 9.0):
        _put(f, "Bevel", (0, 11.45, float(z)), (15.4, 0.7, 0.9), dark, "wood")
    for x in (-3.6, 3.6):
        _put(f, "Bevel", (x, 11.5, mid), (0.6, 0.5, long), dark, "wood")
    hang = [float(z) for z in np.arange(math.ceil(a / 18) * 18.0 + 4.5, b, 18.0)]
    for z in hang:
        _chandelier(f, 9.8, z, brass, lamp)
    for z, q in ((a, 1), (b, -1)):  # double doors at each end, a round window over them
        turn = 180.0 if q > 0 else 0.0
        f.box((0, 6.2, z), (17, 13, 0.8), wall, made="wood")
        for x in (-1, 1):
            f.box((x * 1.5, 3.9, z + q * 0.42), (2.9, 7.8, 0.24), _shade(wood, 1.15), made="wood")
            for y, h in ((1.9, 2.6), (5.5, 3.6)):
                _put(f, frame(2.2, h, 0.22, 0.18), (x * 1.5, y, z + q * 0.54), 1.0, trim, "wood", turn=(0, turn, 0))
            _put(f, "Ball", (x * 0.45, 3.9, z + q * 0.72), (0.3, 0.3, 0.3), brass, "metal")
        _put(f, frame(6.8, 8.7, 0.5, 0.5), (0, 4.1, z + q * 0.4), 1.0, wood, "wood", turn=(0, turn, 0))
    f.inside((-7.0, 0.3, a + 0.9), (7.0, 10.6, b - 0.9))
    f.middle, f.length, f.stage = (0.0, mid), long - 4, "indoors"
    lamps = [((x * 12.5, 6.6, z), 13.0, 1.5) for x, z in doors] + [((0, 9.2, z), 24.0, 1.25) for z in hang] + [((6.4, 6.6, k * 9.0 + 4.5), 10.0, 0.9) for k in range(math.ceil(a / 9), int(b // 9))]
    f.light = {"lamps": [{"at": spot(p), "range": w, "color": lamp, "strength": k} for p, w, k in lamps], "key": {"dir": [-0.78, 0.52, 0.30], "color": "#9CBCFF", "strength": 2.3, "shadow": True, "lift": 0.15, "least": 0.35, "radius": 38, "beyond": 0.25},
               "fill": {"sky": "#3E4C86", "ground": "#2A2236", "strength": 0.85}, "rim": {"dir": [-0.5, 0.5, -0.8], "color": "#9CC0FF", "strength": 1.9}, "hero": {"color": "#FFE2C4", "strength": 0.75}, "fog": {"color": "#1E2A4E", "density": 0.006}, "beams": {"color": "#8FB2FF", "power": 1.6, "reach": 60}, **f.light}


def dojo(f, way=(-36.0, 36.0), seed: int = 2, wood="#6B4429", paper="#F3E6C8", mat="#8E8C5A", accent="#A3243B", lamp="#FFC987") -> None:
    """A training hall in the evening: a polished wooden floor with straw mats, paper walls that glow, dark pillars and beams, a rack of weapons, banners. 28 studs wide."""
    a, b = way
    mid, long, w = (a + b) / 2, b - a, 14.0
    dark, light = _shade(wood, 0.55), _shade(wood, 1.3)
    f.box((0, -0.5, mid), (2 * w + 2, 1, long + 2), wood, made="wood")
    for i in range(int(2 * w / 1.6)):  # boards
        _put(f, "Block", (-w + 0.8 + 1.6 * i, 0.006, mid), (1.54, 0.02, long), _shade(wood, 1.0 + 0.14 * math.sin(i * 2.4)), "wood")
    for i in range(int(long // 8)):  # mats in the middle, their edges bound in dark cloth
        for x in (-4.1, 4.1):
            z = a + 6 + 8 * i
            if z < b - 3:
                f.box((x, 0.05, z), (8.0, 0.10, 7.8), mat if (i + (x > 0)) % 2 else _shade(mat, 1.12), made="cloth")
                for q in (-1, 1):
                    _put(f, "Block", (x, 0.105, z + q * 3.75), (8.0, 0.012, 0.3), "#2A2E26", "cloth")
    for x in (-1, 1):
        f.box((x * (w + 0.4), 5.5, mid), (0.6, 11, long), _shade(paper, 0.9), made="wood", drawn=False)
        _put(f, "Block", (x * (w + 0.35), 4.6, mid), (0.2, 7.4, long), paper, "plaster", glow=0.62)
        _put(f, "Block", (x * (w + 0.35), 10.2, mid), (0.3, 3.4, long), _shade(paper, 0.55), "plaster")
        for y, h in ((0.45, 0.9), (8.3, 0.5), (4.6, 0.14), (2.8, 0.14), (6.4, 0.14)):
            _put(f, "Bevel", (x * w, y, mid), (0.36, h, long), dark if h > 0.2 else wood, "wood")
        for z in np.arange(a, b + 0.1, 1.45):
            _put(f, "Bevel", (x * w, 4.6, float(z)), (0.22, 7.2, 0.12), wood, "wood")
        for z in np.arange(a, b + 0.1, (b - a) / 5):
            f.box((x * (w - 0.1), 6, float(z)), (1.1, 12, 1.1), dark, made="wood")
    for z, q in ((a, 1), (b, -1)):
        f.box((0, 5.5, z), (2 * w + 1, 11, 0.6), _shade(paper, 0.8), made="wood")
        _put(f, "Bevel", (0, 1.4, z + q * 0.4), (2 * w, 2.8, 0.2), wood, "wood")
        _put(f, "Bevel", (0, 2.9, z + q * 0.45), (2 * w, 0.3, 0.3), dark, "wood")
        for x in (-9, 9):  # banners
            _put(f, "Block", (x, 6.6, z + q * 0.42), (2.4, 6.4, 0.06), accent, "cloth")
            _put(f, "Ball", (x, 7.4, z + q * 0.46), (1.5, 1.5, 0.05), paper, "cloth")
            _put(f, "Cylinder", (x, 9.9, z + q * 0.46), (0.2, 2.9, 0.2), dark, "wood", turn=(0, 0, 90))
        _put(f, "Ball", (0, 7.0, z + q * 0.36), (5.2, 5.2, 0.10), accent, "plaster")
        for y in (4.0, 4.6, 5.2):  # a rack with practice swords
            _put(f, "Cylinder", (0, y - 0.5, z + q * 0.75), (0.16, 5.6 - 0.4 * (y - 4), 0.16), light, "wood", turn=(0, 0, 90))
    for z in np.arange(a, b + 0.1, (b - a) / 5):
        _put(f, "Bevel", (0, 11.2, float(z)), (2 * w, 1.0, 0.8), dark, "wood")
        _put(f, "Bevel", (0, 9.6, float(z)), (2 * w, 0.5, 0.5), dark, "wood")
    f.box((0, 12.4, mid), (2 * w + 2, 0.4, long + 2), _shade(wood, 0.45), made="wood")
    lanterns = [(x, 8.0, float(z)) for x in (-7.5, 7.5) for z in np.arange(a + long / 10, b, long / 5)]
    for x, y, z in lanterns:
        _put(f, "Cylinder", (x, y + 1.6, z), (0.05, 2.4, 0.05), dark, "wood")
        _put(f, turned((0.0, -0.85), (0.42, -0.8), (0.72, -0.4), (0.78, 0.0), (0.72, 0.4), (0.42, 0.8), (0.0, 0.85)), (x, y, z), 1.0, lamp, glow=1.7)
        for q in (-0.82, 0.82):
            _put(f, "Cylinder", (x, y + q, z), (0.9, 0.12, 0.9), dark, "wood")
    f.inside((-w + 0.9, 0.3, a + 0.9), (w - 0.9, 10.6, b - 0.9))
    f.middle, f.length, f.stage = (0.0, mid), long - 6, "indoors"
    f.light = {"lamps": [{"at": spot(p), "range": 18.0, "color": lamp, "strength": 1.0} for p in lanterns], "key": {"dir": [0.55, 0.62, 0.40], "color": "#FFC98C", "strength": 1.9, "shadow": True, "lift": 0.15, "least": 0.5, "radius": 34, "beyond": 0.6}, "fog": {"color": "#6A4630", "density": 0.0035}, **f.light}


@lru_cache(None)
def windows(w: float, h: float, seed: int, lit: float = 0.4) -> tuple:
    """The lit windows of a tower on its four sides, as one mesh: w studs wide, h high, its middle at the origin."""
    r, V, T = random.Random(seed), [], []
    nx, ny = max(2, int(w / 1.9)), max(3, int(h / 2.6))
    for side in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[side]
        for i in range(nx):
            for j in range(ny):
                if r.random() > lit:
                    continue
                u, y = (i + 0.5) / nx * w - w / 2, (j + 0.5) / ny * h - h / 2
                a, k = w / nx * 0.30, len(V)
                for p, q in ((-a, -0.7), (a, -0.7), (a, 0.7), (-a, 0.7)):
                    V.append((c * (u + p) + s * (w / 2 + 0.05), y + q, -s * (u + p) + c * (w / 2 + 0.05)))
                T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    return facets(V or [(0, 0, 0), (0, 0.01, 0), (0.01, 0, 0)], T or [(0, 1, 2)])


def rooftop(f, way=(-46.0, 46.0), seed: int = 11, stone="#5A6070", neon=("#FF3D7A", "#35D8FF", "#FFB03A")) -> None:
    """The flat roof of a tower at night, over a city full of lit windows: a low wall round it, a water tank, machines, pipes, neon signs. 44 studs wide."""
    r = random.Random(seed)
    a, b = way
    mid, long, w = (a + b) / 2, b - a, 22.0
    f.box((0, -1.5, mid), (2 * w, 3, long), stone, made="stone")
    for i in range(int(2 * w // 5.5)):
        for j in range(int(long // 5.5)):
            _put(f, "Block", (-w + 2.75 + 5.5 * i, 0.006, a + 2.75 + 5.5 * j), (5.38, 0.02, 5.38), _shade(stone, r.uniform(0.62, 0.86)), "plaster")
    for x in (-1, 1):
        f.box((x * (w - 0.4), 0.9, mid), (0.9, 1.8, long), _shade(stone, 0.8), made="stone")
        _put(f, "Bevel", (x * (w - 0.4), 1.86, mid), (1.3, 0.22, long), _shade(stone, 1.2), "stone")
    for z in (a + 0.4, b - 0.4):
        f.box((0, 0.9, z), (2 * w, 1.8, 0.9), _shade(stone, 0.8), made="stone")
        _put(f, "Bevel", (0, 1.86, z), (2 * w, 0.22, 1.3), _shade(stone, 1.2), "stone")
    # what stands on the side away from the camera, tagged so that it steps aside when it is in the way
    f.box((-15, 4.0, a + 16), (9, 8, 9), "#474D5C", made="stone", tag="house")  # the way down
    f.box((-10.4, 2.9, a + 16), (0.3, 5.8, 3.2), "#8A3A2E", made="metal", tag="house")
    _put(f, "Ball", (-10.2, 6.6, a + 16), (0.5, 0.5, 0.9), "#FFD9A0", glow=2.4, tag="house")
    for x, z in ((-16.5, a + 40), (-12.5, a + 47), (-16.5, a + 56), (15.5, a + 20), (16.0, a + 70)):  # machines with fans
        t = f"fan-{z:.0f}-{x:.0f}"
        f.box((x, 1.6, z), (4.4, 3.0, 4.4), "#8C94A2", made="metal", tag=t)
        _put(f, "Cylinder", (x, 3.2, z), (3.4, 0.3, 3.4), "#2B303B", "metal", tag=t)
        _put(f, frame(3.9, 2.4, 0.2, 0.15), (x + (2.2 if x < 0 else -2.2), 1.6, z), 1.0, "#5C6473", "metal", turn=(0, 90 if x < 0 else -90, 0), tag=t)
    f.post((-14, 9.0, a + 74), (8, 8, 8), "#6E4A34", made="wood", tag="tank")  # the water tank on its legs
    _put(f, turned((4.4, 0.0), (0.0, 2.6)), (-14, 13.0, a + 74), 1.0, "#4A3226", "wood", tag="tank")
    for x in (-16.5, -11.5):
        for z in (a + 71.5, a + 76.5):
            _put(f, "Bevel", (x, 2.5, z), (0.5, 5.0, 0.5), "#3A3F4B", "metal", tag="tank")
    for i, (x, z, y, c, s) in enumerate(((-20.5, a + 30, 8.5, neon[0], (0.3, 3.4, 11)), (-20.5, a + 62, 9.5, neon[1], (0.3, 6.5, 3.0)), (-20.5, a + 86, 8.0, neon[2], (0.3, 3.0, 8.0)))):  # signs
        _put(f, "Bevel", (x, y, z), (0.5, s[1] + 0.8, s[2] + 0.8), "#1A1D26", "metal")
        for q in (-1, 1):
            _put(f, "Bevel", (x + 0.35, y, z + q * s[2] / 2), (0.16, s[1], 0.16), c, glow=3.0)
            _put(f, "Bevel", (x + 0.35, y + q * s[1] / 2, z), (0.16, 0.16, s[2]), c, glow=3.0)
            _put(f, "Bevel", (x, y / 2 - s[1] / 4, z + q * s[2] / 3), (0.3, y - s[1] / 2, 0.3), "#2B303B", "metal")
        for k in range(3):
            _put(f, "Bevel", (x + 0.35, y + (k - 1) * s[1] * 0.26, z), (0.14, 0.18, s[2] * (0.66, 0.4, 0.56)[k]), neon[(i + 1) % 3], glow=2.4)
    for n in range(95):  # the city below and round it
        q, far = r.uniform(0, 2 * math.pi), r.uniform(50, 190)
        x, z = far * math.cos(q), mid + far * 1.15 * math.sin(q)
        if abs(x) < w + 14 and a - 16 < z < b + 16:
            continue
        s, top = r.uniform(12, 24), r.uniform(-14, 34) if far > 80 else r.uniform(-22, 12)
        h = top + 70
        c = r.choice(("#1B2338", "#232B42", "#1A1F30", "#28304A"))
        _put(f, "Block", (x, top - h / 2, z), (s, h, s), c, "plaster")
        _put(f, windows(round(s), 60.0, n % 9, r.choice((0.28, 0.4, 0.5))), (x, top - 33, z), (s / round(s), 1.0, s / round(s)), r.choice(("#FFD08A", "#FFC070", "#BFE0FF", "#FFE2B8")), glow=1.25)
        if r.random() < 0.3:
            _put(f, "Bevel", (x, top + 4, z), (0.4, 8, 0.4), "#2B303B", "metal")
            _put(f, "Ball", (x, top + 8.2, z), (0.9, 0.9, 0.9), "#FF4040", glow=3.0)
    f.middle, f.length, f.stage = (0.0, mid), long - 12, "moon"
    f.light = {"fog": {"color": "#1A2650", "density": 0.004}, "lamps": [{"at": spot(p), "range": 30.0, "color": c, "strength": 1.5} for p, c in (((-17, 8, a + 30), neon[0]), ((-17, 8, a + 62), neon[1]), ((-17, 7, a + 86), neon[2]))], **f.light}


def street(f, way=(-90.0, 330.0), seed: int = 4, road: float = 22.0, wall=("#6E4A3C", "#8A7A66", "#4E5A6B", "#7C5A4A", "#5B6470"), day: bool = False, lamp="#FFC27A") -> None:
    """A city street: a road with two lanes and lines, kerbs, pavements, lamps, shops with awnings and houses full of windows on both sides. 22 studs from kerb to kerb and
    long enough to drive. day=True is noon instead of evening."""
    r = random.Random(seed)
    a, b = way
    mid, long, w = (a + b) / 2, b - a, road / 2
    f.box((0, -1.5, mid), (2 * w + 1, 3, long), "#4C5260", made="asphalt")
    for x in (-1, 1):
        f.box((x * (w + 6), -1.25, mid), (12, 3.2, long), "#8D8F94", made="stone")
        _put(f, "Bevel", (x * (w + 0.25), 0.2, mid), (0.6, 0.46, long), "#A9ABB0", "stone")
        _put(f, "Block", (x * (w - 0.9), 0.012, mid), (0.35, 0.02, long), "#D8D4C6", "paint")
    for i in range(int(long // 14)):
        _put(f, "Block", (0, 0.012, a + 7 + 14 * i), (0.4, 0.02, 7.0), "#E2B84A", "paint")
    for i in range(int(long // 7)):
        for x in (-1, 1):
            _put(f, "Block", (x * (w + 6), 0.36, a + 3.5 + 7 * i), (11.4, 0.02, 6.86), _shade("#8D8F94", r.uniform(0.86, 1.04)), "stone")
    for i in range(int(long // 90) + 1):  # where people cross
        for k in range(7):
            _put(f, "Block", (-w + 2.4 + k * (2 * w - 4.8) / 6, 0.013, a + 40 + 90 * i), (1.6, 0.02, 7), "#D8D4C6", "paint")
    lamps, lit = [], 0.12 if day else 0.46
    for i in range(int(long // 34)):
        for x in (-1, 1):
            z = a + 17 + 34 * i + (17 if x > 0 else 0)
            tag = f"lamp-{x}-{i}"
            f.post((x * (w + 1.8), 6.2, z), (0.42, 12, 0.42), "#2B2F38", made="metal", tag=tag)
            _put(f, "Bevel", (x * (w + 0.6), 12.2, z), (3.0, 0.24, 0.3), "#2B2F38", "metal", tag=tag)
            _put(f, "Bevel", (x * (w - 0.4), 12.02, z), (1.5, 0.16, 0.6), lamp if not day else "#DADDE2", "paint", glow=0.0 if day else 3.2, tag=tag)
            lamps.append((x * (w - 0.4), 11.4, z))
    for x in (-1, 1):
        z, i = a, 0
        while z < b:
            d, h, c = r.uniform(20, 32), r.uniform(26, 58), r.choice(wall)
            m, p, face = z + d / 2, x * (w + 12 + 9), -x
            f.box((p, h / 2, m), (18, h, d - 0.4), c, made="stone", tag=f"house-{x}-{i}")
            front = p + face * 9.0
            _put(f, "Bevel", (front, h + 0.3, m), (1.2, 0.9, d), _shade(c, 1.2), "stone")
            _put(f, "Bevel", (front, 7.6, m), (0.9, 0.5, d), _shade(c, 1.25), "stone")
            for k in range(max(2, int(d // 6))):
                n = max(2, int(d // 6))
                q = z + (k + 0.5) * d / n
                for y in range(max(2, int((h - 9) // 7))):
                    on = r.random() < lit
                    _put(f, "Block", (front, 12.2 + 7 * y, q), (0.16, 3.6, 2.4), r.choice(("#FFD08A", "#FFE2B8", "#BFE0FF")) if on else "#232C3C", "glass", glow=1.1 if on and not day else 0.0)
                    _put(f, "Bevel", (front, 10.2 + 7 * y, q), (0.7, 0.3, 3.0), _shade(c, 1.3), "stone")
                shop = r.choice(("#FFD9A0", "#FFE9C8", "#BFE6FF"))
                _put(f, "Block", (front, 3.6, q), (0.18, 5.6, d / n - 0.9), shop if k % 2 == 0 and not day else "#2A3444", "glass", glow=0.55 if k % 2 == 0 and not day else 0.0)
            _put(f, "Wedge", (front + face * 1.4, 6.7, m), (d * 0.82, 1.3, 2.8), r.choice(("#A3243B", "#2F6B5A", "#2C4E9C", "#D9A92E")), "cloth", turn=(0, 90 if x < 0 else -90, 0))
            z, i = z + d, i + 1
    for i in range(int(long // 26)):  # what stands on the pavement
        x, z = r.choice((-1, 1)), a + 9 + 26 * i + r.uniform(0, 8)
        tag, kind = f"stuff-{i}", r.choice(("bin", "box", "plug", "tree"))
        if kind == "tree":
            f.post((x * (w + 3.4), 4.2, z), (0.8, 7.6, 0.8), "#5A4030", made="wood", tag=tag)
            for k in range(4):
                _put(f, "Ball", (x * (w + 3.4) + r.uniform(-1.4, 1.4), 9.2 + r.uniform(-1, 1.6), z + r.uniform(-1.4, 1.4)), (r.uniform(3.6, 5.2),) * 3, r.choice(("#4E7A46", "#5E8A4C", "#3F6A40")), "leaves", tag=tag)
        elif kind == "plug":
            f.post((x * (w + 2.0), 1.25, z), (0.9, 1.8, 0.9), "#B8322C", made="metal", tag=tag)
            _put(f, "Ball", (x * (w + 2.0), 2.2, z), (0.95, 0.7, 0.95), "#B8322C", "metal", tag=tag)
        else:
            f.box((x * (w + 3.2), 1.75, z), (2.2, 2.8, 2.0), "#2F6B5A" if kind == "bin" else "#A5824E", made="metal" if kind == "bin" else "wood", tag=tag)
    f.inside((-w - 7.4, 0.4, a + 4), (w + 7.4, 60.0, b - 4))
    f.middle, f.length, f.stage = (0.0, mid), long - 20, "day" if day else "dusk"
    f.light = {**({} if day else {"lamps": [{"at": spot(p), "range": 26.0, "color": lamp, "strength": 1.1} for p in lamps], "key": {"dir": [0.5, 0.45, -0.7], "color": "#FFC49C", "strength": 1.25, "shadow": True, "lift": 0.15, "least": 0.6, "radius": 34}, "fill": {"sky": "#5D6496", "ground": "#23212E", "strength": 0.95}}),
               "fog": {"color": "#A9C8E6" if day else "#4A3E62", "density": 0.0026 if day else 0.0030}, **f.light}
