"""Finished pieces for fighters with powers: a blade that catches fire, somebody who pulls threads through the whole place, and the way from the one to the
other. Like everything in beats.py each is a method of `Fight`, starts where the last one stopped and brings its own cameras.

A good order: f.awaken(a, b), f.kindle(a, b), f.weave(b, a), f.run_through(a, b), f.spiral(a, b), f.ward(a, b), f.snare(b, a), f.burst_free(a, b), f.neck(a, b),
f.last_loop(a, b), where a burns and b weaves. They work in every place: threads are tied to the walls or to the trees that stand there."""
from __future__ import annotations

import random

import numpy as np

from .beats import Lens, _armed, _pair, _ready, _wall, beat
from .fight import Act, Fight, FlameError, Shot, blade, heading
from .kit import WEAPONS, arm

RED = "#C8203A"
BEHIND = {"w_hold": 1, "w_plane": 26, "w_angle": -96, "w_lag": -30, "w_reach": 1.0, "w_high": -0.7}  # the blade held low and back, ready
TRAIL = {"w_plane": 20, "w_angle": -104, "w_lag": -30, "w_reach": 1.15, "w_high": -0.2}  # the blade that is drawn behind on a run


def _burns(a: Act, at=0.0, power: float = 1.2, seconds: float | None = None) -> None:
    a.burns.clear()  # instead of what a weapon that is alight does by itself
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


def _tied(f: Fight, L: Lens, side: float, up: float, along: float) -> tuple[float, float, float]:
    """Where a thread ends that goes to one side (more than 0 = the camera's): at the wall, at the trunk that stands best, or in the ground."""
    k, best = 1 if side > 0 else -1, None
    q = L.p + L.along * along
    for p in f.props:
        if p["size"][1] < 9 or max(p["size"][0], p["size"][2]) > 6:
            continue
        d = np.array([p["position"][0], -p["position"][2]]) - q
        out, off = float(d @ L.side) * k, float(d @ L.along)
        if 6 < out < 34 and abs(off) < 11 and (best is None or abs(off) + 0.3 * abs(out - 14) < best[0]):
            best = abs(off) + 0.3 * abs(out - 14), out - p["size"][0] / 2, off
    if best:
        return k * best[1], up, along + best[2]
    w = _wall(f, L.a, k * L.side, 4.0)
    if w and w < 24:
        return k * w, min(up, 9.0), along
    return k * (12.0 + 0.6 * up), 0.1, along


def _web(f: Fight, s: Shot, act: Act, L: Lens, near: float, far: float, n: int = 8, seed: int = 1, free: float = 0.0, color: str = RED, **k) -> list[tuple]:
    """Threads across the way between two depths, from side to side. free = nobody's face is behind one: they stay out of this height round it (studs from 3 up)."""
    r, w1, rows = random.Random(seed), _reach(f, act, L)[1], []
    top = _tall(f, w1)
    for i in range(n):
        z = near + (far - near) * (i + r.random()) / n
        a, b = _tied(f, L, 1, r.uniform(0.5, top), z + r.uniform(-7, 7)), _tied(f, L, -1, r.uniform(0.5, top), z + r.uniform(-7, 7))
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
    s2 = f.shot(1.7, "a breath")
    A = s2.put(a)
    free = {**low, **arm("back", "left", out=22, elbow=10)}
    A.keys([(0.0, "stop", {**free, "nod": -8}), (0.55, "stop", {**free, "nod": -16, "bend": -6, "lean": 16, "y": -0.8}), (1.0, "stop", {**free, "nod": -6, "bend": 20, "lean": 34, "y": -1.3}), (1.42, "snap", {**free, "nod": -18, "lean": 48, "bend": 24, "y": -1.6, "fwd": 0.25}), (1.7, "stop", {**free, "nod": -19, "lean": 50, "bend": 25, "y": -1.66, "fwd": 0.3})], back=None, start=0.0)
    A.mood("angry")
    A.tremble(0.3, 1.0, 0.3)
    for t, k in ((0.62, 1.4), (0.86, 1.0)):
        s2.mark("steam", t, where=(A, "face", (0, -0.28, 0.3)), power=k)
    s2.film(0, "close", angle=30 * L.k, high=-3, fov=32, roll=6 * L.k, fill=0.95).film(1.2, "close", high=-5, fov=31, roll=8 * L.k, fill=1.02).film(1.7, "waist", high=-3, fov=36, roll=9 * L.k, fill=0.92, how="in")
    return [s, s2]


@beat("a run, the weapon comes round and catches fire, a ring of flames round the whole body, and the fire stands behind the eyes. From then on it burns in every piece. a needs nothing: bare fists burn too")
def kindle(f: Fight, a, b) -> list[Shot]:
    s = f.shot(1.9, "it catches fire")
    A, B = _pair(f, s, a, b, 60.0, stance=(None, None))
    B.hide(0.0)
    L = Lens(s, A, B)
    p = np.array(A.at(0.0))
    A.travel(0.0, tuple(p + L.along * 13.0), 0.72, "sprint", ready=False)
    if A.weapon:
        A.act("blade behind", [(0.0, "stop", TRAIL), (0.7, "stop", {**TRAIL, "w_angle": -112})], groups=("swing",), back=None, start=0.0)
        A.spin_slash(1.18, turns=2, seconds=0.72, high=-0.75)  # at the height of the hips: the head stays above the ring
    else:
        A.punch(1.05, "right", "hook", power=1.4)
    A.go(0.78, 0.8, 8.0, ease="even")
    _burns(A, 0.6, 1.5)
    a.alight = 1.1
    A.mood("angry")
    A.mood("shout", 0.7)
    A.mood("angry", 1.5)
    s.light((0, 1), (0.6, 1), (0.72, 0.72), (1.9, 0.8))  # the night steps back when the fire comes
    s.shake(0.9, 0.5)
    L.track(0, 0.6, (42, 34), (-4, -3), 50, (-6, -4), fill=0.86)
    L.track(0.86, 1.9, (24, 10), (5, 9), 50, (4, 7), fill=0.80)
    s2 = f.shot(0.9, "into the eyes")
    A = s2.put(a)
    _burns(A, 0.0, 1.5)
    L = Lens(s2, A)
    # the blade upright behind the shoulder: its flames stand behind the head
    up = {"y": -0.6, "lean": 18, "bend": 10, **({"w_hold": 1, "w_plane": 82, "w_angle": 100, "w_lag": 6, "w_reach": 0.9, "w_high": 0.0} if A.weapon else arm("cocked", "right")), **arm("back", "left", out=20, elbow=20)}
    A.keys([(0.0, "stop", {**up, "nod": 14}), (0.22, "snap", {**up, "nod": -6}), (0.9, "stop", {**up, "nod": -9, "lean": 22})], back=None, start=0.0)
    A.mood("closed")
    A.mood("angry", 0.16)
    s2.light((0, 0.7), (0.9, 0.7))
    s2.mark("ignite", 0.16, where=(A, "chest"), power=0.8)
    s2.film(0, "close", angle=18 * L.k, high=0, fov=34, roll=7 * L.k, fill=0.92).film(0.22, "face", high=-1, fov=30, roll=5 * L.k, fill=1.12, how="in").film(0.9, "face", high=-1, fov=28, roll=4 * L.k, fill=1.24)
    return [s, s2]


@beat("somebody who pulls threads: looks up slowly, crosses the arms, tears them open, and the whole place fills with threads while the camera is pulled back over them to the other one, who sees it. a weaves, b is meant")
def weave(f: Fight, a, b, color: str = RED) -> list[Shot]:
    quiet = {"y": -0.1, "lean": 6, "bend": 12, "l_raise": 12, "r_raise": 14, "l_out": 14, "r_out": 14, "l_elbow": 18, "r_elbow": 20}
    cross = {"y": -0.7, "lean": 20, "bend": 20, "nod": -12, "l_raise": 40, "r_raise": 46, "l_out": -30, "r_out": -34, "l_roll": 50, "r_roll": 50, "l_elbow": 40, "r_elbow": 34}
    s = f.shot(1.5, "looks up")
    A, B = _pair(f, s, a, b, 46.0, stance=("loose", _ready(b)))
    B.hide(0.0)
    L = Lens(s, A, B)
    A.keys([(0.0, "stop", {**quiet, "nod": 34, "cock": 12, "look": -10}), (0.36, "stop", {**quiet, "nod": 26, "cock": 15, "look": -12}), (0.62, "snap", {**quiet, "nod": 2, "cock": -8, "look": 6, "bend": 4}), (1.0, "stop", {**quiet, "nod": -4, "cock": -11, "look": 8, "bend": 1, "l_out": 34, "r_out": 34}), (1.2, "snap", cross), (1.5, "stop", {**cross, "y": -0.84, "lean": 24, "bend": 24})], back=None, start=0.0)
    A.mood("calm")
    A.mood("grin", 0.62)
    A.mood("angry", 1.2)
    ends = [_tied(f, L, *q) for q in ((1, 1.0, 5), (-1, 1.4, 6), (1, 8.0, -6), (-1, 9.0, -5))]
    _hands(s, L, A, ends, at=1.2, drawn=0.14, color=color)
    s.light((0, 1.25), (1.5, 1.25))
    s.film(0, "close", angle=24 * -L.k, high=-3, fov=31, roll=-6 * L.k, fill=0.95).film(0.95, "close", high=-6, fov=29, roll=-8 * L.k, fill=1.02).film(1.24, "waist", high=-4, fov=36, roll=5 * L.k, fill=0.95, how="in").film(1.5, "waist", high=-4, fov=35, roll=6 * L.k, fill=1.0)
    s2 = f.shot(2.1, "threads")
    A, B = _pair(f, s2, a, b, 46.0, stance=("loose", _ready(b)))
    L = Lens(s2, A, B)
    wide = {"y": 0.0, "lean": -8, "bend": -16, "nod": -10, "l_raise": 40, "r_raise": 40, "l_out": 96, "r_out": 96, "l_roll": 0, "r_roll": 0, "l_elbow": 14, "r_elbow": 14}
    A.keys([(0.0, "stop", {**cross, "y": -0.9, "lean": 26}), (0.16, "snap", wide), (2.1, "stop", {**wide, "l_out": 102, "r_out": 102, "bend": -19})], back=None, start=0.0)
    A.mood("shout")
    top = _tall(f, _reach(f, A, L)[1])
    _hands(s2, L, A, [_tied(f, L, *q) for q in ((1, top, 12), (1, top * 0.5, 2), (1, top * 0.8, 24), (-1, top, 12), (-1, top * 0.5, 2), (-1, top * 0.8, 24))], at=0.16, drawn=0.16, color=color)
    r = random.Random(41)
    for i in range(15):  # one after the other, from the weaver towards the other one, just behind the camera that flees from them
        z = 7 + 2.3 * i
        u, v = r.uniform(0, top), r.uniform(0, top)
        if abs((u + v) / 2 - 4.0) < 1.6:  # the one who made them stays in sight between them
            u, v = u * 0.3, v * 0.3
        s2.line(L.at(*_tied(f, L, 1, u, z + r.uniform(-8, 8))), L.at(*_tied(f, L, -1, v, z + r.uniform(-8, 8))), at=0.24 + 0.055 * i, drawn=0.12, color=color, thick=0.09)
    ready = {"y": -0.7, "lean": 16, "bend": 10}
    B.keys([(0.0, "stop", ready), (1.1, "stop", ready), (1.3, "snap", {"y": -0.5, "lean": -8, "bend": -4, "nod": -8}), (1.62, "stop", {"y": -1.05, "lean": 26, "bend": 16, "nod": -14}), (2.1, "stop", {"y": -1.1, "lean": 28, "bend": 17, "nod": -15})], back=None, start=0.0)
    B.mood("wide")
    B.mood("angry", 1.6)
    s2.light((0, 1.25), (0.5, 1.2), (2.1, 1.2))
    s2.shake(0.16, 0.6)
    L.cam((0, (0.7, 2.4, 7.4), (0, 3.6, 0), 46, 0), (0.17, (0.7, 2.4, 8.2), (0, 3.7, 0), 48, 0), (1.1, (3.6, 3.6, 49.5), (0.4, 4.2, 20), 50, 5, "whip"), (2.1, (3.0, 3.8, 51.0), (0.4, 4.2, 20), 44, 6, "out"))
    return [s, s2]


@beat("one long run through the threads in three pictures: over the first and down through them, low under the next with a hand on the ground, and a turn that cuts the last. a runs at b")
def run_through(f: Fight, a, b, color: str = RED) -> list[Shot]:
    w = TRAIL if _armed(a) else {}
    cut = lambda k, **m: {"w_plane": 72, "w_angle": k, "w_lag": 30, "w_reach": 1.3, **m} if _armed(a) else {}
    out = []

    def leg(seconds: float, name: str):
        s = f.shot(seconds, name)
        A, B = _pair(f, s, a, b, 40.0, stance=(None, None))
        B.hide(0.0)
        s.light((0, 0.85), (seconds, 0.85))
        out.append(s)
        return s, A, Lens(s, A, B)

    # a leap over the first threads, and down through them with the blade, towards the camera
    s, A, L = leg(1.0, "over the first")
    far = lambda x, up, along: L.at(*_tied(f, L, x, up, along))
    A.keys([(0.0, "flow", {"y": 2.0, "lean": 34, "bend": 6, "nod": -14, **w, "l_raise": 70, "l_out": 34, "l_elbow": 20}), (0.26, "flow", {"y": 3.4, "lean": 18, "bend": -6, "nod": 4, **w, "l_raise": 100, "l_out": 40, "l_elbow": 14}), (0.48, "flow", {"y": 2.4, "lean": 6, "bend": -14, "twist": -24, "nod": 6, **cut(128, w_high=0.5), "l_raise": 80, "l_out": 60, "l_elbow": 30}),
            (0.62, "hit", {"y": 0.2, "lean": 38, "bend": 24, "twist": 20, "nod": -20, **cut(0, w_reach=1.5), "l_raise": 20, "l_out": 60, "l_elbow": 20}), (0.74, "stop", {"y": -1.3, "lean": 46, "bend": 26, "nod": -30, **cut(-76), "l_raise": 10, "l_out": 60}), (1.0, "stop", {"y": -1.2, "lean": 50, "bend": 26, "nod": -34, **cut(-84), "l_raise": 10, "l_out": 60})], back=None, start=0.0)
    for side, q in (("left", _air(-0.5, 0.75, 1.1, 10)), ("right", _air(0.5, 0.35, -1.1, 70))):
        A.foot(side, 0.0, 0.02, q, 0.0)
        A.foot(side, 0.44, 0.2, None, 0.0)
    A.go(0.0, 0.68, 15.0, ease="even")
    A.go(0.68, 0.32, 3.0, ease="out")
    A.mood("shout")
    A.mood("angry", 0.72)
    s.mark("cut", 0.62, who=a.id, power=1.2, way="down")
    for z, y0, y1 in ((13.0, 1.6, 5.0), (15.0, 5.4, 1.8), (16.6, 2.2, 4.4)):
        s.line(far(1, y0, z - 3), far(-1, y1, z + 3), color=color, cut=0.62, share=0.45)
    for z, y0, y1 in ((6, 13, 10), (22, 12, 9), (2, 1, 0.6)):
        s.line(far(1, y0, z), far(-1, y1, z + 5), color=color)
    s.shake(0.64, 0.7)
    L.cam((0, (2.6, 1.0, 25.0), (0, 5.4, 2.0), 46, 5), (0.5, (2.8, 1.2, 25.5), (0, 5.0, 11.0), 48, 2, "even"), (1.0, (3.4, 1.5, 27.5), (0, 2.4, 17.6), 44, -3, "out"))

    # under the next ones, a hand on the ground, the camera beside it
    s, A, L = leg(1.15, "under the next")
    far = lambda x, up, along: L.at(*_tied(f, L, x, up, along))
    p = np.array(A.at(0.0))
    to = lambda along: tuple(p + L.along * along)
    A.travel(0.0, to(9), 0.34, "sprint", ready=False)
    A.go(0.34, 0.50, 11.0, ease="even")
    A.keys([(0.24, "flow", {"y": -1.0, "lean": 44, "bend": 20, **w}), (0.38, "flow", {"y": -2.2, "lean": -46, "bend": 30, "nod": 20, "turn": 40 * L.k, **w, "l_raise": -40, "l_out": 36, "l_elbow": 10}), (0.70, "flow", {"y": -2.15, "lean": -42, "bend": 28, "nod": 14, "turn": 34 * L.k, **w, "l_raise": -36, "l_out": 34, "l_elbow": 12}), (0.86, "flow", {"y": -1.0, "lean": 40, "bend": 18, "nod": -12, "turn": 0, **w})], back=0.1)
    for side, x, z in (("left", -0.5, 1.9), ("right", 0.5, 1.2)):
        A.foot(side, 0.30, 0.08, f.spot(x, z, 0.05 if x < 0 else 0.4, pitch=-20), 0.0)
        A.foot(side, 0.74, 0.12, None, 0.0)
    A.travel(0.86, to(27), 0.27, "sprint", ready=False)
    A.mood("angry")
    for z, y in ((14, 5.3), (16, 4.9), (18, 5.5)):
        s.line(L.at(9.0, y - 0.2, z - 5), far(-1, y + 0.5, z + 3), color=color, tears=False)
    for z, y0, y1 in ((4, 11, 9), (10, 9, 13), (24, 12, 8)):
        s.line(L.at(14, y0, z), far(-1, y1, z + 5), color=color)
    L.track(0, 1.15, (30, 12), (-3, 1), 48, (-7, 4), every=0.12, fill=0.80)

    # up, round, and through the last, seen from behind: the way to the other one is open
    s, A, L = leg(1.1, "through the last")
    far = lambda x, up, along: L.at(*_tied(f, L, x, up, along))
    p = np.array(A.at(0.0))
    A.travel(0.0, to(5), 0.18, "sprint", ready=False)
    A.keys([(0.30, "flow", {"y": 1.4, "lean": 8, "turn": -40, "twist": -30, **cut(124, w_plane=10), "l_raise": 80, "l_out": 20, "l_elbow": 30}), (0.50, "hit", {"y": 1.6, "lean": 14, "turn": 30, "twist": 26, **cut(0, w_plane=8, w_reach=1.5), "l_raise": 30, "l_out": 70, "l_elbow": 14}), (0.60, "flow", {"y": 0.8, "lean": 20, "turn": 60, "twist": 30, **cut(-90, w_plane=8), "l_raise": 10, "l_out": 66}), (0.78, "stop", {"y": -1.0, "lean": 32, "bend": 18, **cut(-110, w_plane=8), "l_raise": 10, "l_out": 50})], back=0.12)
    for side, q in (("left", _air(-0.5, 0.7, 0.8, 10)), ("right", _air(0.5, 0.5, -0.7, 60))):
        A.foot(side, 0.24, 0.12, q, 0.0)
        A.foot(side, 0.54, 0.2, None, 0.0)
    A.go(0.18, 0.56, 12.0, ease="even")
    A.travel(0.80, to(28), 0.30, "sprint", ready=False)
    A.mood("shout")
    s.mark("cut", 0.50, who=a.id, power=1.4, way="across")
    for z, y0, y1 in ((13.5, 5.6, 3.0), (15, 2.4, 5.4), (16.5, 4.4, 4.0)):
        s.line(far(1, y0, z - 3), far(-1, y1, z + 3), color=color, cut=0.50, share=0.5)
    for z, y0, y1 in ((22, 12, 9), (30, 10, 13), (26, 0.8, 1.2)):
        s.line(far(1, y0, z), far(-1, y1, z), color=color)
    s.shake(0.52, 0.7)
    L.cam((0, (4.4, 2.0, -8.5), (0, 3.2, 4.0), 48, -6), (0.5, (4.0, 2.2, 2.0), (0, 4.2, 12.5), 50, 2, "even"), (1.1, (3.4, 2.4, 10.0), (0, 3.4, 24.0), 48, 6, "out"))
    return out


@beat("along the ground, off it, up in a spiral of fire towards somebody who floats above, a blow up there that meets crossed sleeves, and both come down hard. a rises at b")
def spiral(f: Fight, a, b, high: float = 9.0) -> list[Shot]:
    s = f.shot(1.05, "up in a spiral")
    A, B = _pair(f, s, a, b, 22.0, stance=(None, "hover"))
    L = Lens(s, A, B)
    B = s.put(b, (*B.at(0.0), high), B.faces(0.0), stance="hover")
    _burns(A, 0.0, 1.5)
    w = {**TRAIL, "w_angle": -70} if A.weapon else {}
    A.keys([(0.0, "stop", {"y": -1.8, "lean": 44, "bend": 30, "nod": -30, **w, "l_raise": 40, "l_out": 50}), (0.28, "stop", {"y": -1.9, "lean": 34, "bend": 28, "nod": -34, "turn": -50, "twist": -30, **w}), (0.46, "flow", {"y": 2.4, "lean": 14, "bend": -6, "nod": -30, "turn": 170, "w_turn": 170, **w, "w_reach": 1.4, "l_raise": 60, "l_out": 60}), (1.05, "flow", {"y": high - 1.4, "lean": 14, "bend": -4, "nod": -24, "turn": 560, "w_turn": 560, **w, "w_reach": 1.45, "l_raise": 60, "l_out": 70})], back=None, start=0.0)
    for side, x in (("left", -0.42), ("right", 0.42)):
        A.foot(side, 0.34, 0.14, _air(x, 0.1 if x < 0 else 0.6, -0.4 if x < 0 else 0.4, 50), 0.0)
    A.go(0.30, 0.75, 14.0, ease="out")
    A.mood("shout")
    B.mood("grin")
    B.mood("wide", 0.6)
    B.keys([(0.0, "stop", {"l_raise": 40, "r_raise": 40, "l_out": 70, "r_out": 70, "nod": 26}), (0.8, "stop", {"l_raise": 60, "r_raise": 60, "l_out": 60, "r_out": 60, "bend": 4, "nod": 30})], back=None, start=0.0)
    s.mark("launch", 0.34, who=a.id, power=1.8)
    s.shake(0.34, 0.7)
    L.cam((0, (3.6, 1.1, -6.0), (0.2, 2.6, 4.0), 54, 8), (0.32, (3.4, 1.1, -5.0), (0, 3.4, 6.0), 54, 5, "even"), (1.05, (3.2, 1.2, 1.0), (0, high + 0.6, 15.0), 52, -10, "glide"))
    # up there: one blow, and it meets both sleeves
    s2 = f.shot(1.25, "in the air")
    A, B = _pair(f, s2, a, b, 6.4, stance=(None, "hover"))
    B = s2.put(b, (*B.at(0.0), 0.0), B.faces(0.0), stance="hover")
    L = Lens(s2, A, B)
    _burns(A, 0.0, 1.5)
    ward = {"nod": 6, "l_raise": 118, "r_raise": 112, "l_out": -26, "r_out": -30, "l_roll": 40, "r_roll": 40, "l_elbow": 44, "r_elbow": 40}
    if A.weapon:
        A.keys([(0.0, "stop", {"y": high + 0.4, "lean": -10, "bend": -16, "twist": -20, "w_hold": 1, "w_plane": 80, "w_angle": 138, "w_lag": 40, "w_reach": 1.1, "w_high": 0.7, "l_raise": 100, "l_out": 40, "l_elbow": 30}), (0.16, "stop", {"y": high + 0.8, "lean": -14, "bend": -20, "twist": -26, "w_hold": 1, "w_plane": 80, "w_angle": 150, "w_lag": 44, "w_reach": 1.1, "w_high": 0.8, "l_raise": 110, "l_out": 40, "l_elbow": 30}),
                (0.28, "hit", {"y": high + 0.2, "lean": 26, "bend": 22, "twist": 16, "w_hold": 1, "w_plane": 80, "w_angle": 26, "w_lag": 20, "w_reach": 1.45, "w_high": 0.5, "l_raise": 20, "l_out": 70, "l_elbow": 20}), (0.46, "flow", {"y": high - 1.0, "lean": 34, "bend": 24, "twist": 20, "w_hold": 1, "w_plane": 80, "w_angle": -20, "w_lag": -10, "w_reach": 1.45, "w_high": 0.2, "l_raise": 0, "l_out": 70}),
                (0.86, "hit", {"y": -1.7, "lean": 36, "bend": 22, "nod": -26, "w_hold": 1, "w_plane": 26, "w_angle": -84, "w_lag": -30, "w_reach": 1.1, "l_raise": 30, "l_out": 60}), (1.25, "stop", {"y": -1.4, "lean": 34, "bend": 20, "nod": -26, "w_hold": 1, "w_plane": 26, "w_angle": -90, "w_lag": -30, "w_reach": 1.1, "l_raise": 20, "l_out": 60})], back=None, start=0.0)
    else:
        A.keys([(0.0, "stop", {"y": high + 0.6, "lean": -8, "bend": -14, "twist": -40, "r_raise": 150, "r_out": 30, "r_elbow": 90, "l_raise": 90, "l_out": 10, "l_elbow": 30}), (0.28, "hit", {"y": high + 0.2, "lean": 28, "bend": 22, "twist": 36, "r_raise": 84, "r_out": -6, "r_elbow": 6, "l_raise": 10, "l_out": 70}), (0.86, "hit", {"y": -1.7, "lean": 36, "bend": 22, "nod": -26, "l_raise": 30, "l_out": 60}), (1.25, "stop", {"y": -1.4, "lean": 34, "bend": 20, "nod": -26})], back=None, start=0.0)
    B.keys([(0.0, "stop", {"y": high, **ward}), (0.27, "stop", {"y": high - 0.1, **ward}), (0.34, "hit", {"y": high - 0.9, "lean": -22, "bend": 20, **ward}), (0.72, "hit", {"y": -2.0, "lean": -8, "bend": 34, "nod": 10, "l_raise": 50, "r_raise": 40, "l_out": 70, "r_out": 80, "l_elbow": 30, "r_elbow": 20}), (1.25, "stop", {"y": -1.1, "lean": 22, "bend": 20, "nod": -16, "l_raise": 30, "r_raise": 20, "l_out": 60, "r_out": 70, "l_elbow": 40, "r_elbow": 40})], back=None, start=0.0)
    for X, down in ((A, 0.78), (B, 0.64)):
        for side, x in (("left", -0.6), ("right", 0.6)):
            X.foot(side, 0.0, 0.02, _air(x, 0.2 if x < 0 else 0.9, 0.2 if x < 0 else -0.6, 50), 0.0)
            X.foot(side, down - 0.16, 0.16, f.spot(x * 1.5, 0.7 if x < 0 else -0.9), 0.0)
    B.go(0.30, 0.42, -7.0, ease="even")
    B.go(0.72, 0.4, -4.0, ease="out")
    A.go(0.30, 0.55, 2.0, ease="even")
    A.mood("shout")
    A.mood("angry", 0.8)
    B.mood("wide")
    B.mood("pain", 0.3)
    B.mood("angry", 0.95)
    s2.mark("clash" if A.weapon else "blocked", 0.28, who=a.id, on=b.id, where=(B, "left-forearm"), power=2.0)
    s2.mark("slam", 0.72, where=(B, "left-foot", (0, 0, 0)), power=1.0)
    s2.slow(0.29, 0.36, 0.2)
    s2.shake(0.28, 0.8)
    s2.shake(0.72, 1.1)
    L.track(0, 0.42, (6, 10), (-10, -8), 46, (8, 4), size="knee", fill=0.96)
    L.track(0.56, 1.25, (14, 22), (-3, 0), 50, (0, -5), fill=0.90)
    return [s, s2]


@beat("cut after cut against threads that are held taut between two hands: each one stops the edge with a flash, tears, and drives the weaver a step back; the last goes through all of them. a needs a weapon, b weaves")
def ward(f: Fight, a, b, cuts: int = 4, color: str = RED) -> list[Shot]:
    if not _armed(a):
        raise FlameError(f"{a.id} holds nothing to cut with.", "no-weapon", fix=f'Give one: f.fighter("{a.id}", weapon="katana"), or use f.flurry(a, b) for bare hands.')
    n = max(2, min(6, cuts))
    at = [0.26 + 0.42 * i for i in range(n)]
    at[-1] += 0.16
    s = f.shot(at[-1] + 0.62, "against the threads")
    A, B = _pair(f, s, a, b, 7.6, stance=(None, "loose"))
    L = Lens(s, A, B)
    tip = max(p[1] + p[0][2] / 2 for p in WEAPONS[a.weapon if hasattr(a, "weapon") and a.weapon else _armed(a)][0])
    # where the two hands go: (front, up) of the one on the far side and of the one on the camera's side, so that the threads between them lie across the picture
    high = {"y": -0.5, "lean": -6, "bend": 2, "nod": 0}, ((2.5, 4.9), (-0.5, 6.3))
    one = {"y": -0.5, "lean": -4, "bend": 4, "nod": -2}, ((1.7, 5.5), (2.1, 1.5))
    two = {"y": -0.6, "lean": -2, "bend": 8, "nod": -2}, ((2.2, 1.4), (1.6, 5.6))
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    other = "right-hand" if near == "left-hand" else "left-hand"
    front = -L.along
    ways = [("down", high), ("across", one), ("back", two), ("over", high), ("across", one), ("back", two)]
    rows, last = [], 0.0
    far = lambda i: (s.where((B, "left-hand"), i) + s.where((B, "right-hand"), i)) / 2
    for k, t in enumerate(at):
        way, (hold, hands) = ways[k % len(ways)] if k < n - 1 else ("down", high)
        end = k == n - 1
        for hand, (x, y), side in zip((other, near), hands, (-0.25, 0.45)):
            B.touch(hand, t - 0.12, lambda i, x=x, y=y, side=side: s.frames(B, i)["Root"].p * [1, 0, 1] + np.array([L.side[0] * side + front[0] * x, y, -(L.side[1] * side + front[1] * x)]), hold=0.17, ease_in=0.10, ease_out=0.10, assist=0.3, gap=0)
        back = {q: v for q, v in hold.items()}
        push = {**back, "lean": back["lean"] - (16 if end else 9), "bend": back["bend"] + 8, "y": back["y"] - 0.25}
        rows += [(t - 0.10, "snap", back), (t + 0.05, "hit", push)]
        A.close(t, B, 2.0 + 0.72 * tip, 0.24)
        A.slash(t, way, power=1.7 if end else 1.1, step=False)
        if not end:
            A.touch("right", t, lambda i: far(i) + blade(A, s.frames(A, i)).r[:, 2] * tip * 0.72, hold=0.06, ease_in=0.1, ease_out=0.14, assist=0.5, stretch=0.4, gap=0, keep=True)
        for j in range(3):
            s.line((B, "left-hand", (0, 0.18 * (j - 1), 0)), (B, "right-hand", (0, 0.18 * (j - 1), 0)), at=last, until=t + 0.3, drawn=0.06, cut=t, share=0.4 + 0.1 * j, color=color, thick=0.08, tears=False)
        s.mark("clash", t, who=a.id, on=b.id, where=far, power=1.2 if not end else 2.0)
        B.go(t, 0.24, -(1.6 if not end else 6.0), ease="out")
        s.shake(t, 0.35 if not end else 1.0)
        last = t + 0.10
    rows += [(at[-1] + 0.24, "stop", {"y": -0.9, "lean": 20, "bend": 26, "nod": 0, "l_raise": 30, "r_raise": 30, "l_out": 70, "r_out": 70, "l_elbow": 30, "r_elbow": 30}), (s.seconds, "stop", {"y": -0.95, "lean": 24, "bend": 22, "nod": -20, "l_raise": 24, "r_raise": 24, "l_out": 64, "r_out": 64, "l_elbow": 34, "r_elbow": 34})]
    B.keys([(0.0, "stop", ways[0][1][0]), *rows], back=None, start=0.0)
    A.mood("shout")
    B.mood("angry")
    B.mood("wide", at[-1] - 0.1)
    B.mood("pain", at[-1] + 0.03)
    B.mood("angry", at[-1] + 0.4)
    s.slow(at[-1], at[-1] + 0.05, 0.22)
    s.light((0, 0.85), (s.seconds, 0.85))
    L.track(0, s.seconds, (16, -20), (-2, 4), 48, (-6, 6), fill=0.96)
    return [s]


def _bound(s: Shot, X: Act, spot: str, r: tuple[float, float], high=(-0.25, 0.25), color: str = RED, **k) -> None:
    """Threads wound round a part of somebody."""
    corner = [(-r[0], -r[1]), (r[0], -r[1]), (r[0], r[1]), (-r[0], r[1])]
    for h in high:
        for i in range(4):
            (x, z), (u, v) = corner[i], corner[(i + 1) % 4]
            s.line((X, spot, (x, h + 0.10 * i, z)), (X, spot, (u, h + 0.10 * (i + 1), v)), color=color, thick=0.05, tears=False, **k)


@beat("threads close round somebody who fights against them: the weaver pulls with both arms, the other one is held and strains, teeth bared, until fire breaks out of them and runs along the threads. a pulls, b is caught")
def snare(f: Fight, a, b, color: str = RED) -> list[Shot]:
    s = f.shot(1.15, "pulled tight")
    A, B = _pair(f, s, a, b, 11.0, stance=("loose", _ready(b)))
    L = Lens(s, A, B)
    taut = {"y": -0.5, "lean": -6, "bend": 4, "nod": -4, "r_raise": 14, "r_out": 78, "r_roll": 0, "r_elbow": 26, "l_raise": 14, "l_out": 78, "l_roll": 0, "l_elbow": 26}
    A.keys([(0.0, "stop", {**taut, "r_raise": 60, "l_raise": 60, "r_out": 4, "l_out": 4, "r_elbow": 40, "l_elbow": 40, "lean": 12}), (0.16, "snap", taut), (1.15, "stop", {**taut, "r_out": 86, "l_out": 86, "lean": -10, "y": -0.62})], back=None, start=0.0)
    c = "l" if L.toward(A) > 0 else "r"  # the arm on the camera's side pulls back, so that the face is free
    A.keys([(0.16, "snap", {f"{c}_raise": -42, f"{c}_out": 40, f"{c}_elbow": 60}), (1.15, "stop", {f"{c}_raise": -50, f"{c}_out": 44, f"{c}_elbow": 64})], back=None)
    A.tremble(0.25, 0.9, 0.9)
    A.mood("angry")
    A.mood("grin", 0.6)
    caught = {"w_hold": 1, "w_plane": 60, "w_angle": -70, "w_lag": 0, "w_reach": 0.9, "w_high": -0.5, "l_out": 74, "r_out": 74, "l_raise": 40, "r_raise": 40, "l_elbow": 20, "r_elbow": 20}
    B.keys([(0.0, "stop", {"y": -0.7, "lean": 20, "bend": 12}), (0.16, "hit", {"y": -0.5, "lean": -10, "bend": -16, "nod": -20, **caught}), (0.5, "stop", {"y": -0.8, "lean": 6, "bend": 4, "nod": 10, **caught}), (1.15, "stop", {"y": -0.9, "lean": 10, "bend": 8, "nod": 14, **caught})], back=None, start=0.0)
    B.tremble(0.2, 0.9, 1.0)
    B.mood("wide")
    B.mood("pain", 0.3)
    left = L.toward(A) > 0  # each hand pulls at the side it is on
    for hand, spots in ((("left-hand", "right-hand")[not left], (("right-forearm", "left-forearm")[not left], "right-shin", "chest")), (("right-hand", "left-hand")[not left], (("left-forearm", "right-forearm")[not left], "left-shin", "belly"))):
        for q in spots:
            s.line((A, hand), (B, q), at=0.02, drawn=0.12, color=color, thick=0.08, tears=False)
    s.shake(0.16, 0.5)
    s.light((0, 1.15), (1.15, 1.15))
    L.both(0, 52, 2, 46, -4, fill=0.92)
    L.both(1.15, 46, 0, 42, -7, "even", size="knee", fill=0.96)
    s2 = f.shot(2.0, "held")
    B, A = _pair(f, s2, b, a, 16.0, stance=(_ready(b), "loose"))
    A.hide(0.0)
    if b.alight:  # the threads have put it out, for now
        B.burns.clear()
    L = Lens(s2, B, A)
    top = _tall(f, _reach(f, B, L)[1])
    k = 1 if L.toward(B) > 0 else -1  # each to its own side
    for i, (spot, x, y, z) in enumerate((("left-forearm", 1, top * 0.6, 5), ("left-forearm", 1, 0.6, -4), ("right-forearm", -1, top * 0.6, 5), ("right-forearm", -1, 0.8, -4), ("left-shin", 1, 1.0, 6), ("right-shin", -1, 1.0, 6), ("belly", 1, top * 0.5, -10), ("belly", -1, top * 0.5, -10))):
        s2.line((B, spot), L.at(*_tied(f, L, x * k, y, z)), color=color, thick=0.09, tears=False, fire=1.36 + 0.03 * i, burns=0.6)
    for spot, r in (("left-forearm", (0.60, 0.60)), ("right-forearm", (0.60, 0.60)), ("chest", (1.12, 0.62))):
        _bound(s2, B, spot, r, (-0.3, 0.1) if spot != "chest" else (-0.55, -0.1), color=color, until=1.45)
    pull = {"y": -0.9, "lean": 14, "bend": 12, "nod": -8, "l_raise": 24, "r_raise": 24, "l_out": 62, "r_out": 62, "l_elbow": 30, "r_elbow": 30, "w_hold": 0}
    B.keys([(0.0, "stop", {**pull, "lean": -4, "bend": -8, "nod": 14, "l_out": 88, "r_out": 88}), (0.5, "stop", {**pull, "nod": 12}), (0.85, "snap", {**pull, "lean": 24, "bend": 18, "nod": -14, "l_out": 48, "r_out": 48, "y": -1.05}), (1.28, "stop", {**pull, "lean": 30, "bend": 22, "nod": -8, "l_out": 40, "r_out": 40, "y": -1.2}), (1.40, "hit", {**pull, "lean": 2, "bend": -12, "nod": -14, "l_out": 74, "r_out": 74, "y": -0.7}), (2.0, "stop", {**pull, "lean": 0, "bend": -14, "nod": -16, "l_out": 78, "r_out": 78, "y": -0.7})], back=None, start=0.0)
    B.tremble(0.1, 1.25, 1.2)
    B.mood("pain")
    B.mood("angry", 0.8)
    B.mood("shout", 1.38)
    _burns(B, 1.34, 1.7)
    s2.mark("steam", 0.92, where=(B, "face", (0, -0.28, 0.3)), power=1.2)
    s2.mark("ignite", 1.38, where=(B, "chest"), power=1.0)
    s2.shake(1.4, 0.9)
    s2.film(0, "knee", angle=20 * L.k, high=-4, fov=40, roll=-5 * L.k, fill=0.86).film(0.8, "waist", high=-5, fov=36, roll=-7 * L.k, fill=0.95, how="in").film(1.3, "close", high=-5, fov=34, roll=-9 * L.k, fill=0.90).film(1.46, "knee", high=-5, fov=42, roll=-4 * L.k, fill=0.82, how="out").film(2.0, "knee", high=-5, fov=42, roll=-3 * L.k, fill=0.80)
    return [s, s2]


@beat("the fire runs along the threads to the one who holds them, everything goes up at once, the weaver is thrown through the air and hits the ground, and the other one comes turning out of the flames. a comes through, b weaves")
def burst_free(f: Fight, a, b, color: str = RED) -> list[Shot]:
    s = f.shot(1.7, "everything burns")
    B, A = _pair(f, s, b, a, 26.0, stance=("loose", None))
    A.hide(0.0)
    L = Lens(s, B, A)
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    other = "right-hand" if near == "left-hand" else "left-hand"
    for i, (x, y, z) in enumerate(((7, 3.4, 22), (4.5, 1.0, 20), (9, 7.0, 18), (-6, 3.0, 22), (-3.5, 0.8, 20), (-9, 7.4, 18))):  # from where he stands to her hands, and the fire comes this way
        s.line(L.at(x, y, z), (B, near if x > 0 else other), color=color, fire=0.02 * i, burns=0.5, tears=False)
    pull = {"y": -0.4, "lean": -4, "bend": 4, "l_raise": 40, "r_raise": 40, "l_out": 58, "r_out": 58, "l_elbow": 30, "r_elbow": 30}
    B.keys([(0.0, "stop", {**pull, "nod": 6}), (0.14, "snap", {**pull, "nod": -2, "look": 34, "lean": -8}), (0.32, "snap", {**pull, "look": -30, "lean": -10, "l_out": 70, "r_out": 70}), (0.50, "snap", {**pull, "look": 0, "nod": 6, "y": -0.9, "bend": 24, "lean": 6, "l_raise": 100, "r_raise": 100, "l_out": 0, "r_out": 0, "l_elbow": 60, "r_elbow": 60})], back=None, start=0.0)
    B.launched(0.56, back=13.0, height=4.2, air=0.62, land="back", power=2.0)
    B.mood("grin")
    B.mood("wide", 0.12)
    B.mood("pain", 0.52)
    for t, x, y, z, k in ((0.52, -7.0, 2.0, 1.0, 1.15), (0.58, 7.5, 3.0, -1.0, 1.0), (0.70, -8.0, 4.0, -9.0, 1.2)):
        s.mark("blast", t, where=L.at(x, y, z), power=k)
    s.mark("slam", 1.18, where=L.at(0, 0.0, -13.4), power=1.1)
    s.light((0, 1.0), (0.3, 0.95), (0.55, 0.8), (1.7, 0.8))
    s.shake(0.54, 1.2, 0.6)
    s.shake(1.18, 1.0)
    s.slow(0.60, 0.68, 0.22)
    L.cam((0, (2.6, 2.2, 10.0), (0, 3.6, 0), 44, 5), (0.5, (2.4, 2.0, 9.0), (0, 3.6, 0), 42, 7, "even"), (0.66, (4.2, 1.8, 7.0), (0, 4.6, -3.0), 50, 8, "out"), (1.16, (5.4, 1.6, 0.5), (0, 2.6, -12.0), 48, 3, "even"), (1.7, (5.2, 1.7, -2.0), (0, 1.8, -13.5), 44, 1, "out"))
    s2 = f.shot(1.45, "out of the flames")
    A, B = _pair(f, s2, a, b, 26.0, stance=(None, "loose"))
    B.hide(0.0)
    L = Lens(s2, A, B)
    a.alight = a.alight or 1.2
    _burns(A, 0.0, 1.8)
    for t, x, y, z, k in ((0.0, -6.5, 2.6, -6.0, 1.5), (0.06, 7.0, 3.0, -8.0, 1.4), (0.2, 0.0, 6.0, -12.0, 1.5)):
        s2.mark("blast", t, where=L.at(x, y, z), power=k)
    wheel = lambda k: {"w_hold": 1, "w_plane": 88, "w_angle": k, "w_lag": 20, "w_reach": 1.4, "w_high": 0.1} if A.weapon else {}
    long = {"l_raise": 150, "l_out": 30, "l_elbow": 8}
    # stretched out through the fire, once over with the burning blade as a wheel round the body, and down on both feet
    A.keys([(0.0, "stop", {"y": -1.3, "lean": 40, "bend": 24, "nod": -30, **wheel(-60), "l_raise": 60, "l_out": 30}), (0.12, "flow", {"y": 0.8, "lean": 62, "bend": -8, "nod": -44, **wheel(40), **long}), (0.32, "flow", {"y": 3.6, "lean": 80, "bend": -10, "nod": -50, **wheel(60), **long}), (0.52, "flow", {"y": 4.4, "lean": 200, "bend": 24, "nod": 10, **wheel(70), "l_raise": 70, "l_out": 40, "l_elbow": 60}), (0.70, "flow", {"y": 3.0, "lean": 350, "bend": 10, "nod": -10, **wheel(50), "l_raise": 60, "l_out": 70, "l_elbow": 30})], back=None, start=0.0)
    land = {"lean": 400, "bend": 22, "nod": -34, **({**BEHIND, "w_angle": -84, "w_reach": 1.2} if A.weapon else {}), "l_raise": 50, "l_out": 50, "l_elbow": 30}
    A.keys([(0.86, "hit", {**land, "y": -1.9}), (1.02, "stop", {**land, "y": -1.5}), (1.45, "stop", {**land, "y": -1.45, "nod": -36})], back=None)
    for side, x in (("left", -0.45), ("right", 0.45)):
        A.foot(side, 0.02, 0.12, _air(x, 0.9, -1.3, 70), 0.0)
        A.foot(side, 0.40, 0.14, _air(x, 1.0, 0.8, 20), 0.0)
        A.foot(side, 0.70, 0.16, f.spot(x * 2.0, 0.8 if x < 0 else -0.7), 0.0)
    A.go(0.02, 0.84, 13.5, ease="even")
    A.mood("shout")
    A.mood("angry", 0.88)
    s2.mark("slam", 0.86, where=(A, "left-foot", (0, 0, 0)), power=0.7)
    s2.impact(0.02, 0.8)
    s2.shake(0.86, 0.9)
    s2.slow(0.40, 0.50, 0.24)
    s2.light((0, 0.8), (1.45, 0.8))
    L.cam((0, (2.4, 1.3, 19.0), (0, 3.4, 0), 48, 4), (0.48, (2.2, 1.3, 20.0), (0, 6.2, 7.0), 48, 7, "even"), (0.86, (2.0, 1.4, 20.5), (0, 2.8, 13.0), 46, 2, "even"), (1.45, (1.6, 1.6, 19.6), (0, 2.9, 13.6), 40, -2, "out"))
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
    s = f.shot(1.55, "it does not go through")
    A, B = _pair(f, s, a, b, 8.6, stance=(None, "loose"))
    L = Lens(s, A, B)
    way = "back" if L.toward(A) > 0 else "across"  # the edge lies on the camera's side of the neck, where it can be seen
    _burns(A, 0.0, 0.9)
    s.press(A, B, 0.42, seconds=1.1, power=1.4, way=way)
    _low(B, L)
    s.impact(0.43, 0.8)
    A.mood("shout")
    A.mood("angry", 0.7)
    B.mood("angry")
    B.mood("wide", 0.40)
    B.mood("pain", 0.9)
    s.light((0, 0.85), (1.55, 0.85))
    s.shake(0.42, 1.1)
    s.slow(0.40, 0.44, 0.2)
    L.both(0, -4, 1, 48, -5, fill=0.94)
    L.both(0.40, 2, 4, 46, -6, "even", fill=0.98)
    L.both(0.60, 6, 9, 40, -6, "in", size="waist", fill=0.86)
    L.both(1.55, 12, 11, 37, -9, "even", size="waist", fill=0.94)
    out.append(s)
    s = f.shot(1.25, "driven back")
    A, B = _pair(f, s, a, b, 4.1, stance=(None, "loose"))
    L = Lens(s, A, B)
    _burns(A, 0.0, 0.75)
    s.press(A, B, 0.0, seconds=1.25, power=1.5, slide=9, step=0, landed=True, way=way)
    _low(B, L)
    A.steps(0.0, 1.2)
    B.steps(0.0, 1.2)
    A.mood("shout")
    B.mood("pain")
    s.light((0, 0.85), (1.25, 0.85))
    L.track(0, 1.25, (24, 6), (7, 11), 46, (6, -4), fill=0.96)  # from a little above, so that her face stands over the blade
    out.append(s)
    s = f.shot(1.3, "and through")
    A, B = _pair(f, s, a, b, 4.1, stance=(None, "loose"))
    L = Lens(s, A, B)
    _burns(A, 0.0, 1.9)
    s.press(A, B, 0.0, seconds=0.34, power=2.0, step=0, landed=True, way=way)
    _low(B, L)
    A.keys([(0.56, "stop", {"y": -1.1, "lean": 12, "bend": 4, "turn": -56, "twist": -40, "w_plane": 6, "w_angle": 140, "w_lag": 60, "w_reach": 1.1, "l_raise": 50, "l_out": 10, "l_elbow": 50})], back=0.05)
    A.go(0.36, 0.2, -1.4, ease="out")
    A.slash(0.78, "across", power=2.0, step=False)
    A.go(0.68, 0.3, 8.6, right=1.7, ease="in")
    B.keys([(0.40, "snap", {"y": -0.5, "lean": 4, "bend": 10, "nod": 4}), (0.80, "stop", {"y": -0.5, "lean": -4, "bend": 0, "nod": -6}), (0.90, "hit", {"y": -0.4, "lean": -16, "bend": -14, "nod": -24, "l_out": 60, "r_out": 60}), (1.3, "stop", {"y": -0.42, "lean": -18, "bend": -16, "nod": -28, "l_out": 66, "r_out": 66})], back=None)
    B.mood("pain")
    B.mood("wide", 0.4)
    A.mood("shout")
    A.mood("angry", 0.4)
    A.mood("shout", 0.7)
    s.light((0, 0.85), (0.36, 0.7), (0.76, 0.6), (0.84, 1.1), (1.3, 0.9))
    s.mark("cut", 0.78, who=a.id, on=b.id, power=2.0, way="across")
    s.mark("sever", 0.79, who=a.id, on=b.id, where=(B, "chest"), power=2.0, burning=1.5, way=(1.0, 0.12, 0.0))
    s.slow(0.77, 0.83, 0.3)
    s.shake(0.79, 1.3)
    L.both(0, 16, 10, 44, -10, size="knee", fill=0.90)
    L.both(0.50, 14, 4, 46, -8, "even", fill=0.96)
    L.track(0.66, 1.3, (10, 0), (0, -3), 48, (-5, -2), every=0.09, fill=0.88)
    out.append(s)
    return out


@beat("the end of somebody with powers: one ring of fire stands round both in the quiet, the cut opens late, the one who was hit goes down on the knees and falls, the other has long passed, lets the blade go out and looks up. a wins")
def last_loop(f: Fight, a, b) -> list[Shot]:
    s = f.shot(3.4, "one loop")
    B, A = _pair(f, s, b, a, 7.4, stance=("loose", None))
    y = heading(B.at(0.0), A.at(0.0))
    B, A = s.put(b, B.at(0.0), y + 180, stance="loose"), s.put(a, A.at(0.0), y, stance="crouch")  # back to back
    L = Lens(s, B, A)
    _burns(A, 0.0, 0.8, 1.7)
    # one ring from his blade round both: low before them, high behind them, so that nobody stands behind it
    turn = np.radians(np.linspace(0, 385, 13))
    s.stroke(0.0, [L.at(-5.6 * float(np.sin(q)), 3.0 + 2.5 * float(np.sin(q)), 3.6 + 7.4 * float(np.cos(q))) for q in turn], seconds=1.8, drawn=0.42, wide=2.3, power=1.4, who=A)
    done = {"y": -1.35, "lean": 36, "bend": 18, "nod": -4, "turn": 24, "twist": 24, **({"w_hold": 1, "w_plane": 8, "w_angle": -96, "w_lag": -8, "w_reach": 1.45, "w_high": -0.1} if A.weapon else arm("back", "right", out=50)), "l_raise": -30, "l_out": 50, "l_elbow": 20}
    A.keys([(0.0, "stop", done), (1.4, "stop", {**done, "y": -1.5, "lean": 39}), (3.4, "stop", {**done, "y": -1.42, "lean": 38})], back=None, start=0.0)
    still = {"nod": -20, "lean": -12, "bend": -12, "l_raise": 30, "r_raise": 36, "l_out": 56, "r_out": 60}
    B.keys([(0.0, "stop", still), (1.18, "stop", {**still, "nod": -16, "lean": -10}), (1.28, "hit", {"nod": -34, "lean": -8, "bend": -24, "y": -0.1, "l_raise": 20, "r_raise": 24, "l_out": 74, "r_out": 78}), (1.62, "stop", {"nod": 16, "lean": 6, "bend": 16, "y": -0.4, "l_raise": 8, "r_raise": 8, "l_out": 18, "r_out": 18})], back=0.2, start=0.0)
    B.die(1.95, "knees", seconds=1.0)
    B.mood("wide")
    B.mood("closed", 1.9)
    A.mood("focus")
    s.mark("wound", 1.2, who=a.id, on=b.id, where=(B, "chest", (0, 0.1, 0)), power=1.5, burning=1.0)
    s.mark("fall", 2.92, who=b.id, where=(B, "chest"), power=1.1)
    s.shake(1.2, 0.5)
    L.both(0, 0, 3, 40, -3, fill=0.62)
    L.both(1.1, 0, 3, 38, -2, "even", fill=0.72)
    L.both(3.4, -4, 5, 36, -2, "even", fill=0.86)
    s2 = f.shot(2.2, "looks up")
    A = s2.put(a, stance="crouch")
    a.alight = None
    _burns(A, 0.0, 0.7, 0.45)
    A.burn(0.45, 0.45, "blade" if A.weapon else "right-hand", 0.35)
    L = Lens(s2, A)
    A.keys([(0.0, "stop", {**done, "nod": -4}), (0.8, "stop", {**done, "nod": -26, "look": 26 * L.k, "y": -1.2, "lean": 28}), (1.5, "stop", {"y": -0.5, "lean": 8, "bend": 4, "nod": -26, "look": 28 * L.k, **({"w_hold": 1, "w_plane": 80, "w_angle": -60, "w_lag": 0, "w_reach": 1.0, "w_high": -0.6} if A.weapon else {}), "l_raise": 4, "l_out": 14, "l_elbow": 16}), (2.2, "stop", {"y": -0.4, "lean": 5, "bend": 2, "nod": -30, "look": 30 * L.k, **({"w_hold": 1, "w_plane": 80, "w_angle": -62, "w_lag": 0, "w_reach": 1.0, "w_high": -0.6} if A.weapon else {}), "l_raise": 4, "l_out": 12, "l_elbow": 14})], back=None, start=0.0)
    A.mood("angry")
    A.mood("closed", 0.62)
    A.mood("calm", 1.0)
    s2.mark("steam", 1.1, where=(A, "face", (0, -0.5, 0.8)), power=0.8)
    s2.light((0, 1), (1.6, 1), (2.15, 0))
    s2.film(0, "waist", angle=36 * L.k, high=1, fov=36, roll=-3 * L.k, fill=0.90).film(2.2, "close", high=-3, fov=33, roll=-5 * L.k, fill=0.92)
    return [s, s2]
