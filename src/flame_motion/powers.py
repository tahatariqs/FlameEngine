"""Finished pieces for fighters with powers: a blade that catches fire, somebody who pulls threads through the whole place, and the way from the one to the
other. Like everything in beats.py each is a method of `Fight`, starts where the last one stopped and brings its own cameras.

`fire(a)` says who burns and `threads(b)` who weaves: f.kindle(a, b), f.weave(b, a), f.run_through(a, b) and so on. They work in every place; how far the
threads reach follows the walls."""
from __future__ import annotations

import random

import numpy as np

from .beats import Lens, _armed, _pair, _ready, _wall, beat
from .fight import Act, Fight, Shot, heading
from .kit import arm

RED = "#C8203A"
BEHIND = {"w_hold": 1, "w_plane": 26, "w_angle": -96, "w_lag": -30, "w_reach": 1.0, "w_high": -0.7}  # the blade held low and back, ready
TRAIL = {"w_plane": 20, "w_angle": -104, "w_lag": -30, "w_reach": 1.15, "w_high": -0.2}  # the blade that is drawn behind on a run


def _burns(a: Act, at=0.0, power: float = 1.2, seconds: float | None = None) -> None:
    a.burn(at, seconds, what="blade" if a.weapon else "right-hand", power=power)


def _air(x: float, y: float, z: float, pitch: float = 30):
    return Fight.spot(x, z, y, pitch=pitch, air=True)


def _reach(f: Fight, act: Act, L: Lens) -> tuple[float, float]:
    """How far threads can go to the side of the camera and to the other one: to the walls, or into the trees."""
    out = []
    for k in (1, -1):
        w = _wall(f, act, k * L.side, 4.0)
        out.append(min(24.0, w) if w else 23.0)
    return out[0], out[1]


def _tall(f: Fight, near: float) -> float:
    return 9.0 if near < 12 else 17.0


def _web(f: Fight, s: Shot, act: Act, L: Lens, near: float, far: float, n: int = 8, seed: int = 1, free: float = 0.0, color: str = RED, **k) -> list[tuple]:
    """Threads across the way between two depths, from side to side. free = nobody's face is behind one: they stay out of this height round it (studs from 3 up)."""
    r, (w0, w1), rows = random.Random(seed), _reach(f, act, L), []
    top = _tall(f, w1)
    for i in range(n):
        z = near + (far - near) * (i + r.random()) / n
        a, b = (w0, r.uniform(0.5, top), z + r.uniform(-7, 7)), (-w1, r.uniform(0.5, top), z + r.uniform(-7, 7))
        if free and abs((a[1] + b[1]) / 2 - 3.6) < free:
            a, b = (a[0], a[1] * 0.2, a[2]), (b[0], b[1] * 0.35, b[2])
        rows.append((a, b))
        s.line(L.at(*a), L.at(*b), color=color, **k)
    return rows


def _hands(s: Shot, L: Lens, B: Act, ends, color: str = RED, **k) -> None:
    """Threads from the hands, each to its own side, so that none crosses the face: ends = [(studs to the side, up, along)]; more than 0 is the camera's side."""
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    other = "right-hand" if near == "left-hand" else "left-hand"
    for x, y, z in ends:
        s.line((B, near if x > 0 else other), L.at(x, y, z), color=color, **k)


@beat("eyes open out of the dark, a deep breath that steams, and the whole body coils for the first step. For a hero before the storm")
def awaken(f: Fight, a, b=None) -> list[Shot]:
    s = f.shot(1.15, "eyes open")
    low = {"y": -1.15, "lean": 30, "bend": 14, "nod": 20, **(BEHIND if _armed(a) else {}), **arm("open", "left", elbow=70, roll=30), **({} if _armed(a) else arm("open", "right", elbow=70, roll=30))}
    A = _pair(f, s, a, b, 40.0)[0] if b else s.put(a, f.middle, heading((0, 0), tuple(f.way)))
    if b:
        s.acts.pop(b.id)
    L = Lens(s, A)
    A.keys([(0.0, "stop", low), (0.28, "stop", {**low, "nod": 18}), (0.62, "stop", {**low, "nod": -10}), (1.15, "stop", {**low, "nod": -13, "y": -1.1})], back=None, start=0.0)
    A.mood("closed")
    A.mood("angry", 0.34)
    s.light((0, 0), (0.12, 0.05), (0.55, 1))
    s.film(0, "face", angle=-24 * L.k, high=2, fov=24, roll=-7 * L.k, fill=1.35).film(1.15, "face", high=0, fov=23, roll=-9 * L.k, fill=1.55, how="out")
    s2 = f.shot(2.3, "a breath")
    A = s2.put(a)
    free = {**low, **arm("back", "left", out=30, elbow=14)}
    A.keys([(0.0, "stop", {**free, "nod": -8}), (0.85, "stop", {**free, "nod": -14, "bend": -2, "lean": 20, "y": -0.9, "l_out": 38}), (1.5, "stop", {**free, "nod": -6, "bend": 20, "lean": 34, "y": -1.3}), (2.05, "snap", {**free, "nod": -18, "lean": 48, "bend": 24, "y": -1.6, "fwd": 0.25}), (2.3, "stop", {**free, "nod": -19, "lean": 50, "bend": 25, "y": -1.66, "fwd": 0.3})], back=None, start=0.0)
    A.mood("angry")
    A.tremble(0.4, 1.5, 0.3)
    for t, k in ((0.95, 1.3), (1.18, 0.9)):
        s2.mark("steam", t, where=(A, "face", (0, -0.35, -0.5)), power=k)
    s2.film(0, "close", angle=34 * L.k, high=-3, fov=30, roll=6 * L.k, fill=1.0).film(1.7, "close", high=-5, fov=29, roll=8 * L.k, fill=1.08).film(2.3, "waist", high=-3, fov=34, roll=9 * L.k, fill=0.95, how="in")
    return [s, s2]


@beat("a run, the weapon comes round and catches fire, a ring of flames round the whole body, and the fire stands in the eyes. a needs nothing: bare fists burn too")
def kindle(f: Fight, a, b) -> list[Shot]:
    s = f.shot(1.9, "it catches fire")
    A, B = _pair(f, s, a, b, 60.0, stance=(None, None))
    B.hide(0.0)
    L = Lens(s, A, B)
    p = np.array(A.at(0.0))
    A.travel(0.0, tuple(p + L.along * 13.0), 0.72, "sprint", ready=False)
    if A.weapon:
        A.act("blade behind", [(0.0, "stop", TRAIL), (0.7, "stop", {**TRAIL, "w_angle": -112})], groups=("swing",), back=None, start=0.0)
        A.spin_slash(1.18, turns=2, seconds=0.72)
    else:
        A.punch(1.05, "right", "hook", power=1.4)
    A.go(0.78, 0.8, 8.0, ease="even")
    _burns(A, 0.74, 1.5)
    s.mark("blast", 0.86, where=L.at(-3.5, 1.4, 16.0), power=1.1)
    A.mood("shout", 0.7)
    A.mood("angry", 1.5)
    L.track(0, 0.7, (42, 34), (-4, -5), 50, (-6, -4), fill=0.86)
    L.track(0.95, 1.9, (24, 6), (-4, 2), 50, (4, 8), fill=0.80)
    s2 = f.shot(0.8, "into the eyes")
    A = s2.put(a)
    _burns(A, 0.0, 1.3)
    L = Lens(s2, A)
    up = {"y": -0.6, "lean": 20, "bend": 10, **({"w_hold": 1, "w_plane": 74, "w_angle": 104, "w_lag": 40, "w_reach": 1.05, "w_high": 0.35} if A.weapon else arm("cocked", "right")), **arm("open", "left", elbow=70)}
    A.keys([(0.0, "stop", {**up, "nod": 10}), (0.22, "snap", {**up, "nod": -6}), (0.8, "stop", {**up, "nod": -9, "lean": 23})], back=None, start=0.0)
    A.mood("angry")
    s2.film(0, "close", angle=-16 * L.k, high=1, fov=32, roll=7 * L.k, fill=1.0).film(0.22, "face", high=0, fov=27, roll=5 * L.k, fill=1.3, how="in").film(0.8, "face", high=0, fov=25, roll=4 * L.k, fill=1.42)
    return [s, s2]


@beat("somebody who pulls threads: looks up slowly, crosses the arms, tears them open, and the whole place fills with threads while the camera is pulled back towards the other one. a weaves, b is meant")
def weave(f: Fight, a, b, color: str = RED) -> list[Shot]:
    quiet = {"y": -0.1, "lean": 6, "bend": 12, "l_raise": 12, "r_raise": 14, "l_out": 14, "r_out": 14, "l_elbow": 18, "r_elbow": 20}
    cross = {"y": -0.7, "lean": 20, "bend": 20, "nod": -12, "l_raise": 40, "r_raise": 46, "l_out": -30, "r_out": -34, "l_roll": 50, "r_roll": 50, "l_elbow": 40, "r_elbow": 34}
    s = f.shot(1.7, "looks up")
    A, B = _pair(f, s, a, b, 58.0, stance=("loose", _ready(b)))
    B.hide(0.0)
    L = Lens(s, A, B)
    A.keys([(0.0, "stop", {**quiet, "nod": 34, "cock": 12, "look": -10}), (0.5, "stop", {**quiet, "nod": 26, "cock": 15, "look": -12}), (0.78, "snap", {**quiet, "nod": 2, "cock": -8, "look": 6, "bend": 4}), (1.18, "stop", {**quiet, "nod": -4, "cock": -11, "look": 8, "bend": 1, "l_out": 34, "r_out": 34}), (1.38, "snap", cross), (1.7, "stop", {**cross, "y": -0.84, "lean": 24, "bend": 24})], back=None, start=0.0)
    A.mood("calm")
    A.mood("grin", 0.78)
    A.mood("angry", 1.38)
    _hands(s, L, A, [(9, 1.0, 5), (-9, 1.4, 6), (12, 8.0, -6), (-12, 9.0, -5)], at=1.38, drawn=0.10, color=color)
    s.film(0, "close", angle=24 * -L.k, high=-3, fov=31, roll=-6 * L.k, fill=0.95).film(1.1, "close", high=-6, fov=29, roll=-8 * L.k, fill=1.02).film(1.42, "waist", high=-4, fov=36, roll=5 * L.k, fill=0.95, how="in").film(1.7, "waist", high=-4, fov=35, roll=6 * L.k, fill=1.0)
    s2 = f.shot(1.7, "threads")
    A, B = _pair(f, s2, a, b, 58.0, stance=("loose", _ready(b)))
    L = Lens(s2, A, B)
    wide = {"y": 0.0, "lean": -8, "bend": -16, "nod": -10, "l_raise": 40, "r_raise": 40, "l_out": 96, "r_out": 96, "l_roll": 0, "r_roll": 0, "l_elbow": 14, "r_elbow": 14}
    A.keys([(0.0, "stop", {**cross, "y": -0.9, "lean": 26}), (0.16, "snap", wide), (1.7, "stop", {**wide, "l_out": 102, "r_out": 102, "bend": -19})], back=None, start=0.0)
    A.mood("shout")
    B.mood("wide")
    w0, w1 = _reach(f, A, L)
    top = _tall(f, w1)
    _hands(s2, L, A, [(w0, top, 14), (w0, top * 0.5, 4), (w0 * 0.7, top, 28), (-w1, top, 14), (-w1, top * 0.5, 4), (-w1 * 0.7, top, 28)], at=0.16, drawn=0.10, color=color)
    r = random.Random(41)
    for i in range(15):
        z = 6 + 3.0 * i
        s2.line(L.at(w0, r.uniform(0, top), z + r.uniform(-8, 8)), L.at(-w1, r.uniform(0, top), z + r.uniform(-8, 8)), at=0.2 + 0.055 * i, drawn=0.10, color=color, thick=0.09)
    s2.shake(0.16, 0.6)
    L.cam((0, (0.7, 2.4, 7.4), (0, 3.6, 0), 46, 0), (0.17, (0.7, 2.4, 8.2), (0, 3.7, 0), 48, 0), (1.15, (2.4, 5.0, 66.0), (0, 3.4, 20), 52, 5, "whip"), (1.7, (2.6, 5.1, 68.5), (0, 3.4, 20), 50, 6, "out"))
    return [s, s2]


@beat("one long run through the threads: over the first, cut, low under the next with a hand on the ground, and cut again, the camera beside it all the way. a runs at b")
def run_through(f: Fight, a, b, color: str = RED) -> list[Shot]:
    s = f.shot(3.2, "through the threads")
    A, B = _pair(f, s, a, b, 78.0, stance=(None, None))
    B.hide(0.0)
    L = Lens(s, A, B)
    p = np.array(A.at(0.0))
    to = lambda along, side=0.0: tuple(p + L.along * along + L.side * side)
    _burns(A, 0.0, 1.2)
    w = TRAIL if A.weapon else {}
    cut = lambda k, **m: {"w_plane": 72, "w_angle": k, "w_lag": 30, "w_reach": 1.3, **m} if A.weapon else {}
    # a leap over the first threads, and down through them with the blade
    A.keys([(0.0, "flow", {"y": 2.4, "lean": 34, "bend": 6, "nod": -14, **w, "l_raise": 70, "l_out": 34, "l_elbow": 20}), (0.25, "flow", {"y": 3.2, "lean": 18, "bend": -6, "nod": -4, **w, "l_raise": 100, "l_out": 30, "l_elbow": 14}), (0.44, "flow", {"y": 2.2, "lean": 6, "bend": -14, "twist": -24, **cut(128, w_high=0.5), "l_raise": 110, "l_out": 10, "l_elbow": 40}),
            (0.58, "hit", {"y": 0.2, "lean": 38, "bend": 24, "twist": 20, **cut(0, w_reach=1.5), "l_raise": 20, "l_out": 60, "l_elbow": 20}), (0.68, "stop", {"y": -1.3, "lean": 46, "bend": 26, "nod": -20, **cut(-76), "l_raise": 10, "l_out": 60})], back=0.12, start=0.0)
    for side, q in (("left", _air(-0.5, 0.75, 1.1, 10)), ("right", _air(0.5, 0.35, -1.1, 70))):
        A.foot(side, 0.0, 0.02, q, 0.0)
        A.foot(side, 0.36, 0.26, None, 0.0)
    A.go(0.0, 0.66, 16.0, ease="even")
    A.travel(0.76, to(32), 0.62, "sprint", ready=False)
    # under the next ones, a hand on the ground
    A.go(1.38, 0.52, 11.0, ease="even")
    A.keys([(1.42, "flow", {"y": -1.0, "lean": 44, "bend": 20, **w}), (1.58, "flow", {"y": -2.0, "lean": -34, "bend": 26, "nod": 16, "turn": 40 * L.k, **w, "l_raise": -40, "l_out": 36, "l_elbow": 10}), (1.78, "flow", {"y": -1.9, "lean": -30, "bend": 28, "nod": 14, "turn": 34 * L.k, **w, "l_raise": -36, "l_out": 34, "l_elbow": 12}), (1.94, "flow", {"y": -1.0, "lean": 40, "bend": 18, "nod": -12, "turn": 0, **w})], back=0.1)
    for side, x, z in (("left", -0.5, 1.9), ("right", 0.5, 1.2)):
        A.foot(side, 1.5, 0.08, f.spot(x, z, 0.05 if x < 0 else 0.4, pitch=-20), 0.0)
        A.foot(side, 1.82, 0.12, None, 0.0)
    A.travel(1.94, to(57), 0.5, "sprint", ready=False)
    # up, round, and through the last
    A.keys([(2.42, "flow", {"y": 1.4, "lean": 8, "turn": -40, "twist": -30, **cut(124, w_plane=10), "l_raise": 80, "l_out": 20, "l_elbow": 30}), (2.6, "hit", {"y": 1.6, "lean": 14, "turn": 30, "twist": 26, **cut(0, w_plane=8, w_reach=1.5), "l_raise": 30, "l_out": 70, "l_elbow": 14}), (2.68, "flow", {"y": 0.8, "lean": 20, "turn": 60, "twist": 30, **cut(-90, w_plane=8), "l_raise": 10, "l_out": 66}), (2.84, "stop", {"y": -1.0, "lean": 32, "bend": 18, **cut(-110, w_plane=8), "l_raise": 10, "l_out": 50})], back=0.12)
    for side, q in (("left", _air(-0.5, 0.7, 0.8, 10)), ("right", _air(0.5, 0.5, -0.7, 60))):
        A.foot(side, 2.38, 0.12, q, 0.0)
        A.foot(side, 2.62, 0.2, None, 0.0)
    A.go(2.44, 0.42, 9.0, ease="even")
    A.travel(2.88, to(78), 0.34, "sprint", ready=False)
    A.mood("shout")
    A.mood("angry", 0.5)
    A.mood("shout", 2.5)
    s.mark("cut", 0.58, who=a.id, power=1.2, way="down")
    s.mark("cut", 2.6, who=a.id, power=1.2, way="across")
    w0, w1 = _reach(f, A, L)
    near = min(w0, 9.0)  # they end short of the camera, or one of them is all it sees
    for z, y0, y1, c in ((12.5, 1.2, 5.4, 0.58), (14.5, 6.0, 2.0, 0.58), (16.5, 2.4, 4.6, 0.58), (61, 5.6, 3.0, 2.6), (63, 2.0, 5.8, 2.6), (65, 4.2, 4.4, 2.6)):
        s.line(L.at(near + 6, y0, z - 6), L.at(-w1, y1, z + 6), color=color, cut=c, share=0.45)
    for z, y0, y1 in ((22, 8, 9), (28, 9, 7), (36, 4.4, 5.0), (40, 5.4, 4.2), (44, 4.0, 6.2), (50, 10, 6), (72, 9, 7)):
        s.line(L.at(near + 6, y0, z - 8), L.at(-w1, y1, z + 7), color=color)
    L.track(0, 3.2, (26, 8), (0, 1), 46, (-6, 6), every=0.12, fill=0.74)
    return [s]


@beat("from behind: along the ground, off it, and up in a spiral of fire towards somebody who floats above. a rises at b")
def spiral(f: Fight, a, b, high: float = 9.0) -> list[Shot]:
    s = f.shot(1.7, "up in a spiral")
    A, B = _pair(f, s, a, b, 22.0, stance=(None, "hover"))
    L = Lens(s, A, B)
    B = s.put(b, (*B.at(0.0), high), B.faces(0.0), stance="hover")
    _burns(A, 0.0, 1.5)
    w = {**TRAIL, "w_angle": -70} if A.weapon else {}
    A.keys([(0.0, "stop", {"y": -1.7, "lean": 44, "bend": 30, "nod": -30, **w, "l_raise": 40, "l_out": 50}), (0.42, "stop", {"y": -1.9, "lean": 34, "bend": 28, "nod": -34, "turn": -50, "twist": -30, **w}), (0.66, "flow", {"y": 2.4, "lean": 14, "bend": -6, "nod": -30, "turn": 170, "w_turn": 170, **w, "w_reach": 1.4, "l_raise": 60, "l_out": 60}), (1.1, "flow", {"y": 6.4, "lean": 14, "bend": -4, "nod": -24, "turn": 470, "w_turn": 470, **w, "w_reach": 1.45, "l_raise": 60, "l_out": 70}),
            (1.7, "flow", {"y": high - 0.4, "lean": 8, "nod": -20, "turn": 800, "w_turn": 800, **w, "w_reach": 1.45, "l_raise": 60, "l_out": 70})], back=None, start=0.0)
    for side, x in (("left", -0.42), ("right", 0.42)):
        A.foot(side, 0.5, 0.16, _air(x, 0.1 if x < 0 else 0.6, -0.4 if x < 0 else 0.4, 50), 0.0)
    A.go(0.46, 1.2, 15.0, ease="out")
    A.mood("shout", 0.5)
    B.mood("angry")
    B.mood("wide", 1.0)
    B.keys([(0.0, "stop", {"l_raise": 60, "r_raise": 60, "l_out": 60, "r_out": 60}), (1.1, "stop", {"l_raise": 100, "r_raise": 100, "l_out": 60, "r_out": 60, "bend": -10, "nod": 24}), (1.7, "stop", {"l_raise": 60, "r_raise": 60, "l_out": 80, "r_out": 80, "bend": 14, "nod": 34})], back=None, start=0.0)
    s.mark("launch", 0.5, who=a.id, power=1.8)
    s.shake(0.5, 0.7)
    L.cam((0, (3.4, 1.1, -7.0), (0.2, 2.4, 3.0), 54, 8), (0.46, (3.0, 1.1, -6.0), (0, 2.6, 5.0), 54, 6, "even"), (1.0, (2.0, 1.0, -1.6), (0, 8.0, 8.4), 58, -4, "glide"), (1.7, (0.8, 1.0, 1.4), (0, high + 1.2, 15.0), 58, -12, "glide"))
    return [s]


@beat("threads close round somebody who fights against them: the weaver pulls with both arms, the other one is held in the middle of the picture and strains, teeth bared. a pulls, b is caught")
def snare(f: Fight, a, b, color: str = RED) -> list[Shot]:
    s = f.shot(1.15, "pulled tight")
    A, B = _pair(f, s, a, b, 16.0, stance=("loose", _ready(b)))
    B.hide(0.0)
    L = Lens(s, A, B)
    taut = {"y": -0.5, "lean": -6, "bend": 4, "nod": -4, "r_raise": 14, "r_out": 78, "r_roll": 0, "r_elbow": 26, "l_raise": 14, "l_out": 78, "l_roll": 0, "l_elbow": 26}
    A.keys([(0.0, "stop", {**taut, "r_raise": 60, "l_raise": 60, "r_out": 4, "l_out": 4, "r_elbow": 40, "l_elbow": 40, "lean": 12}), (0.16, "snap", taut), (1.15, "stop", {**taut, "r_out": 86, "l_out": 86, "lean": -10, "y": -0.62})], back=None, start=0.0)
    A.tremble(0.25, 0.9, 0.9)
    A.mood("angry")
    A.mood("grin", 0.6)
    _hands(s, L, A, [(9, 1.2, 9), (11, 3.0, 11), (10, 6.0, 10), (-9, 1.2, 9), (-11, 3.0, 11), (-10, 6.0, 10)], color=color)
    s.film(0, "waist", angle=-14 * L.k, high=-3, fov=36, roll=-3 * L.k, fill=0.86).film(1.15, "waist", high=-4, fov=34, roll=-6 * L.k, fill=0.98)
    s2 = f.shot(1.7, "held")
    B, A = _pair(f, s2, b, a, 16.0, stance=(_ready(b), "loose"))
    A.hide(0.0)
    L = Lens(s2, B, A)
    w0, w1 = _reach(f, B, L)
    top = _tall(f, w1)
    for spot, x, y, z in (("left-forearm", 1, top * 0.6, 5), ("left-forearm", 1, 0.6, -4), ("right-forearm", -1, top * 0.6, 5), ("right-forearm", -1, 0.8, -4), ("left-shin", 1, 1.0, 6), ("right-shin", -1, 1.0, 6), ("belly", 1, top * 0.5, -10), ("belly", -1, top * 0.5, -10)):
        x *= 1 if L.toward(B) > 0 else -1  # each to its own side
        s2.line((B, spot), L.at(x * (w0 if x > 0 else w1), y, z), color=color, thick=0.09)
    pull = {"y": -0.9, "lean": 14, "bend": 12, "nod": -8, "l_raise": 24, "r_raise": 24, "l_out": 62, "r_out": 62, "l_elbow": 30, "r_elbow": 30}
    B.keys([(0.0, "stop", {**pull, "lean": -4, "bend": -8, "nod": 14, "l_out": 88, "r_out": 88}), (0.5, "stop", {**pull, "nod": 6}), (0.85, "snap", {**pull, "lean": 24, "bend": 18, "nod": -14, "l_out": 48, "r_out": 48, "y": -1.05}), (1.7, "stop", {**pull, "lean": 28, "bend": 20, "nod": -18, "l_out": 42, "r_out": 42, "y": -1.1})], back=None, start=0.0)
    B.tremble(0.1, 1.55, 1.2)
    B.mood("hurt")
    B.mood("angry", 0.6)
    s2.mark("steam", 0.9, where=(B, "face", (0, -0.35, -0.5)), power=1.0)
    s2.film(0, "knee", angle=20 * L.k, high=-4, fov=40, roll=-5 * L.k, fill=0.86).film(0.8, "waist", high=-5, fov=36, roll=-7 * L.k, fill=0.95, how="in").film(1.7, "close", high=-5, fov=32, roll=-9 * L.k, fill=0.92)
    return [s, s2]


@beat("every thread in the place catches fire at once and bursts, the weaver is thrown off the ground, and the other one comes through the flames. a comes through, b weaves")
def burst_free(f: Fight, a, b, color: str = RED) -> list[Shot]:
    s = f.shot(1.25, "everything burns")
    B, A = _pair(f, s, b, a, 24.0, stance=("loose", None))
    A.hide(0.0)
    L = Lens(s, B, A)
    w0, w1 = _reach(f, B, L)
    ends = [(w0 * 0.8, 9, 20), (w0 * 0.7, 3, 26), (w0 * 0.5, 6, 30), (-w1 * 0.8, 9, 20), (-w1 * 0.7, 3, 26), (-w1 * 0.5, 6, 30)]
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    for i, (x, y, z) in enumerate(ends):
        s.line(L.at(x, min(y, _tall(f, w1)), z), (B, near if x > 0 else ("right-hand" if near == "left-hand" else "left-hand")), color=color, fire=0.03 * i, burns=0.34)
    for t, x, y, z, k in ((0.0, -8, 4, 17, 2.4), (0.14, 7, 5, 21, 2.6), (0.36, 0, 3, 24, 3.4)):
        s.mark("blast", t, where=L.at(x, y, z), power=k)
    B.keys([(0.0, "flow", {"y": 0.2, "lean": 10, "bend": 12, "l_raise": 60, "r_raise": 60, "l_out": 40, "r_out": 40, "l_elbow": 60, "r_elbow": 60}), (0.42, "hit", {"y": 1.6, "lean": -16, "bend": -14, "nod": -8, "l_raise": 40, "r_raise": 64, "l_out": 84, "r_out": 76, "l_elbow": 30, "r_elbow": 40}), (1.25, "flow", {"y": 2.6, "lean": -24, "bend": -18, "nod": -12, "l_raise": 50, "r_raise": 80, "l_out": 88, "r_out": 80, "l_elbow": 30, "r_elbow": 50})], back=None, start=0.0)
    B.foot("left", 0.36, 0.1, _air(-0.45, 0.1, 0.1, 40), 0.0)
    B.foot("right", 0.36, 0.1, _air(0.45, 0.9, -0.5, 70), 0.0)
    B.go(0.36, 0.9, -5.0, ease="out")
    B.mood("wide")
    s.light((0, 1.0), (0.12, 1.5), (0.36, 1.7), (0.6, 1.25), (1.25, 1.2))
    s.shake(0.36, 1.2, 0.6)
    L.cam((0, (6.2, 1.6, -7.0), (0, 3.8, 1.5), 50, 6), (0.36, (6.0, 1.6, -7.4), (0, 4.2, 1.5), 50, 7, "even"), (1.25, (5.6, 1.4, -10.5), (0, 5.0, -2.5), 50, 9, "out"))
    s2 = f.shot(1.15, "out of the flames")
    A, B = _pair(f, s2, a, b, 24.0, stance=(None, "loose"))
    B.hide(0.0)
    L = Lens(s2, A, B)
    _burns(A, 0.0, 1.6)
    s2.mark("blast", 0.0, where=L.at(-4.4, 2.6, -5.0), power=2.2)
    s2.mark("blast", 0.06, where=L.at(4.6, 3.0, -7.0), power=2.4)
    w = {**BEHIND, "w_angle": -120} if A.weapon else {}
    A.keys([(0.0, "stop", {"y": -1.5, "lean": 50, "bend": 26, "nod": -14, **w, "l_raise": 60, "l_out": 20, "l_elbow": 60}), (0.2, "flow", {"y": 1.8, "lean": 34, "bend": 6, "nod": -22, **w, "l_raise": 90, "l_out": 30, "l_elbow": 40}), (0.62, "flow", {"y": 1.9, "lean": 26, "bend": 2, "nod": -16, **w, "l_raise": 96, "l_out": 34, "l_elbow": 40}), (0.86, "stop", {"y": -1.1, "lean": 40, "bend": 22, "nod": -20, **w, "l_raise": 40, "l_out": 30, "l_elbow": 60})], back=0.2, start=0.0)
    for side, q in (("left", _air(-0.4, 0.9, 0.8, 10)), ("right", _air(0.4, 0.2, -0.9, 70))):
        A.foot(side, 0.06, 0.12, q, 0.0)
        A.foot(side, 0.62, 0.22, None, 0.0)
    A.go(0.06, 0.8, 11.0, ease="even")
    A.mood("shout")
    A.mood("angry", 0.7)
    s2.impact(0.02, 0.8)
    s2.shake(0.84, 0.6)
    s2.slow(0.26, 0.42, 0.3)
    L.cam((0, (1.6, 1.4, 13.0), (0, 3.0, 0), 50, 4), (0.5, (1.4, 1.5, 14.0), (0, 4.4, 6.0), 50, 6, "even"), (1.15, (2.0, 2.6, 17.0), (0, 3.0, 10.6), 44, 3, "out"))
    return [s, s2]


def _low(X: Act, L: Lens, seconds: float | None = None) -> None:
    """The arm on the camera's side hangs behind, so that nothing stands before the two faces."""
    c = "l" if L.toward(X) > 0 else "r"
    low = {f"{c}_raise": -58, f"{c}_out": 18, f"{c}_roll": 0, f"{c}_elbow": 26, f"{c}_wrist": 0}
    end = seconds or X.shot.seconds
    X.act("arm low", [(0.0, "stop", low), (end, "stop", {**low, f"{c}_raise": -64})], back=None, moment=0.0, start=0.0, groups=("left" if c == "l" else "right",))


@beat("the last cut does not go through: the edge stands at the neck, sparks and fire, both push, one is driven back over the ground; then the blade lights up and it does. a cuts, b holds against it. a needs a weapon")
def neck(f: Fight, a, b) -> list[Shot]:
    out = []
    s = f.shot(1.35, "it does not go through")
    A, B = _pair(f, s, a, b, 6.2, stance=(None, "loose"))
    L = Lens(s, A, B)
    way = "back" if L.toward(A) > 0 else "across"  # the edge lies on the camera's side of the neck, where it can be seen
    _burns(A, 0.0, 0.9)
    s.press(A, B, 0.22, seconds=1.1, power=1.4, way=way)
    _low(B, L)
    s.impact(0.23, 0.8)
    A.mood("shout")
    A.mood("angry", 0.4)
    B.mood("angry")
    B.mood("wide", 0.22)
    s.shake(0.22, 1.0)
    L.both(0, -8, 4, 44, -5, fill=0.92)
    L.both(0.24, 0, 12, 40, -6, size="waist", fill=0.86)
    L.both(1.35, 8, 15, 37, -9, "even", size="waist", fill=0.94)
    out.append(s)
    s = f.shot(1.25, "driven back")
    A, B = _pair(f, s, a, b, 4.1, stance=(None, "loose"))
    L = Lens(s, A, B)
    _burns(A, 0.0, 1.0)
    s.press(A, B, 0.0, seconds=1.25, power=1.5, slide=9, step=0, landed=True, way=way)
    _low(B, L)
    A.steps(0.0, 1.2)
    B.steps(0.0, 1.2)
    A.mood("shout")
    B.mood("hurt")
    L.track(0, 1.25, (-46, -36), (12, 8), 42, (6, -4), size="waist", fill=0.92)  # past the shoulder of the one, into the face of the other
    out.append(s)
    s = f.shot(0.98, "and through")
    A, B = _pair(f, s, a, b, 4.1, stance=(None, "loose"))
    L = Lens(s, A, B)
    _burns(A, 0.0, 2.0)
    s.press(A, B, 0.0, seconds=0.3, power=2.0, step=0, landed=True, way=way)
    _low(B, L)
    A.keys([(0.46, "stop", {"y": -1.1, "lean": 12, "bend": 4, "turn": -56, "twist": -40, "w_plane": 6, "w_angle": 140, "w_lag": 60, "w_reach": 1.1, "l_raise": 50, "l_out": 10, "l_elbow": 50})], back=0.05)
    A.slash(0.66, "across", power=2.0, step=False)
    A.go(0.56, 0.3, 7.0, right=1.6, ease="in")
    B.mood("wide")
    A.mood("angry")
    A.mood("shout", 0.36)
    s.light((0, 0.9), (0.28, 0.75), (0.34, 1.3), (0.98, 1.15))
    s.mark("cut", 0.66, who=a.id, on=b.id, power=2.4, way="across")
    s.impact(0.66, 1.3)
    s.shake(0.66, 1.2)
    L.both(0, 16, 4, 44, -10, size="knee", fill=0.90)
    L.both(0.46, 14, 2, 44, -8, "even", fill=0.96)
    L.track(0.60, 0.98, (8, 2), (0, -2), 48, (-4, -2), every=0.09, fill=0.84)
    out.append(s)
    return out


@beat("the end of somebody with powers: far away and quiet, one loop of fire stays in the air, the one who was cut sinks to the knees, the other has long passed and looks up while the light goes. a wins")
def last_loop(f: Fight, a, b) -> list[Shot]:
    s = f.shot(2.7, "one loop")
    B, A = _pair(f, s, b, a, 7.4, stance=("loose", None))
    y = heading(B.at(0.0), A.at(0.0))
    B, A = s.put(b, B.at(0.0), y + 180, stance="loose"), s.put(a, A.at(0.0), y, stance="crouch")  # back to back
    L = Lens(s, B, A)
    _burns(A, 0.0, 0.7, 1.6)
    s.stroke(0.0, [L.at(*q) for q in ((-1, 1.2, -17), (-1.4, 7.0, -9), (-2, 10.0, -1), (-1.5, 7.6, 6.5), (-0.5, 2.6, 7.0), (0.5, 1.2, 1.5), (0.6, 4.2, -4.5), (0.0, 7.4, -1.0), (-0.6, 5.6, 6.5), (-1, 1.6, 15))], seconds=1.9, drawn=0.34, wide=2.2, power=1.6, who=A)
    done = {"y": -1.35, "lean": 36, "bend": 18, "nod": -4, "turn": 24, "twist": 24, **({"w_hold": 1, "w_plane": 8, "w_angle": -96, "w_lag": -8, "w_reach": 1.45, "w_high": -0.1} if A.weapon else arm("back", "right", out=50)), "l_raise": -30, "l_out": 50, "l_elbow": 20}
    A.keys([(0.0, "stop", done), (1.4, "stop", {**done, "y": -1.5, "lean": 39}), (2.7, "stop", {**done, "y": -1.42, "lean": 38})], back=None, start=0.0)
    B.keys([(0.0, "stop", {"nod": -36, "lean": -18, "bend": -18, "l_raise": 40, "r_raise": 50, "l_out": 60, "r_out": 66}), (1.0, "stop", {"nod": -8, "lean": -4, "bend": 4, "y": -0.3, "l_raise": 10, "r_raise": 10, "l_out": 18, "r_out": 18})], back=0.2, start=0.0)
    B.die(1.55, "knees", seconds=1.2)
    B.mood("wide")
    B.mood("closed", 1.4)
    A.mood("focus")
    L.both(0, 0, 4, 38, -3, fill=0.50)
    L.both(2.7, 0, 5, 37, -2, "even", fill=0.66)
    s2 = f.shot(2.0, "looks up")
    A = s2.put(a, stance="crouch")
    _burns(A, 0.0, 0.35, 0.9)
    L = Lens(s2, A)
    A.keys([(0.0, "stop", {**done, "nod": -4}), (0.8, "stop", {**done, "nod": -26, "look": 26 * L.k, "y": -1.2, "lean": 28}), (2.0, "stop", {**done, "nod": -32, "look": 30 * L.k, "y": -1.15, "lean": 26})], back=None, start=0.0)
    A.mood("angry")
    A.mood("calm", 0.8)
    s2.mark("steam", 0.95, where=(A, "face", (0, -0.35, -0.5)), power=1.1)
    s2.light((0, 1), (1.3, 1), (1.95, 0))
    s2.film(0, "close", angle=40 * L.k, high=1, fov=33, roll=-3 * L.k, fill=0.92).film(2.0, "close", high=-2, fov=31, roll=-5 * L.k, fill=1.0)
    return [s, s2]
