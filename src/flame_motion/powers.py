"""Finished pieces for fighters with powers: a blade that catches fire, somebody who pulls threads through the whole place, and the way from the one to the
other. Like everything in beats.py each is a method of `Fight`, starts where the last one stopped and brings its own cameras.

A good order: f.awaken(a, b), f.kindle(a, b), f.weave(b, a), f.run_through(a, b), f.spiral(a, b), f.ward(a, b), f.snare(b, a), f.burst_free(a, b), f.neck(a, b),
f.last_loop(a, b), where a burns and b weaves. They work in every place: threads are tied to the walls or to the trees that stand there."""
from __future__ import annotations

import random

import numpy as np

from flame.xform import unit

from .beats import Lens, _armed, _pair, _ready, _wall, beat
from .fight import Act, Fight, FlameError, Shot, blade, heading
from .kit import WEAPONS, arm

RED = "#C8203A"
BEHIND = {"w_hold": 1, "w_plane": 90, "w_angle": -66, "w_lag": -72, "w_reach": 0.95, "w_high": -0.7, "w_side": 0.85}  # the arm hangs beside the hip and the blade points back and down, ready
TRAIL = {"w_plane": 90, "w_angle": -64, "w_lag": -92, "w_reach": 0.95, "w_high": -0.7, "w_side": 1.0}  # the blade that is drawn behind on a run


THREADS = {"lightning": "#7FC4FF", "shadow": "#8A4AE8", "ice": "#9ADCFF", "poison": "#7BE04A", "light": "#FFD86A", "wind": "#A8F0E0", "water": "#3AA0FF", "fire": "#FF7A2A", "blossom": "#FF8AC0"}


def _color(f: Fight, who) -> str:
    """The colour of somebody's threads: that of their element, red when it is blood or they have none."""
    return THREADS.get(f.elements.get(who.id), RED)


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
    A.keys([(0.0, "stop", low), (0.28, "stop", {**low, "nod": 18}), (0.62, "stop", {**low, "nod": -8}), (1.15, "stop", {**low, "nod": -20, "y": -0.95, "lean": 26})], back=None, start=0.0)
    A.mood("closed")
    A.mood("weary", 0.28)
    A.mood("focus", 0.40)
    A.mood("angry", 0.66)
    s.light((0, 0), (0.12, 0.05), (0.55, 1))
    s.film(0, "face", angle=-24 * L.k, high=2, fov=24, roll=-7 * L.k, fill=1.35).film(1.15, "face", high=0, fov=22, roll=-9 * L.k, fill=1.95, how="smooth")
    s2 = f.shot(1.7, "a breath")
    A = s2.put(a)
    free = {**low, "l_raise": 6, "l_out": 16, "l_roll": 10, "l_elbow": 24, "l_wrist": 0}  # the free arm hangs, loose
    A.keys([(0.0, "stop", {**free, "nod": -8}), (0.50, "stop", {**free, "nod": -18, "bend": -10, "lean": 12, "y": -0.7, "l_out": 19}), (0.72, "stop", {**free, "nod": -18, "bend": -11, "lean": 11, "y": -0.68, "l_out": 20}), (0.98, "stop", {**free, "nod": -10, "bend": 18, "lean": 36, "y": -1.3}), (1.7, "stop", {**free, "nod": -17, "lean": 46, "bend": 24, "y": -1.6, "fwd": 0.25})], back=None, start=0.0)
    A.mood("angry")
    for t, k in ((1.0, 1.3), (1.18, 1.0)):  # out with it once the head is down: a breath hangs where it left the mouth
        s2.mark("steam", t, where=(A, "face", (0, -0.30, 0.25)), power=k)
    s2.film(0, "close", angle=-38 * L.k, high=-3, fov=32, roll=-6 * L.k, fill=0.95).film(1.0, "close", high=-5, fov=31, roll=-8 * L.k, fill=1.02).film(1.7, "waist", high=-3, fov=36, roll=-9 * L.k, fill=0.95, how="smooth")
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
        A.act("blade behind", [(0.0, "stop", TRAIL), (0.7, "stop", {**TRAIL, "w_angle": -68})], groups=("swing",), back=None, start=0.0)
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
    s2.mark("ignite", 0.16, who=a.id, where=(A, "chest"), power=0.8)
    s2.film(0, "close", angle=-20 * L.k, high=0, fov=34, roll=-7 * L.k, fill=0.92).film(0.20, "face", high=-1, fov=30, roll=-5 * L.k, fill=1.05, how="in").film(0.9, "face", high=0, fov=24, roll=-8 * L.k, fill=1.75, how="smooth")
    return [s, s2]


@beat("somebody who pulls threads: looks up slowly, crosses the arms, tears them open, and the whole place fills with threads while the camera is pulled back over them to the other one, who sees it. a weaves, b is meant")
def weave(f: Fight, a, b, color: str | None = None) -> list[Shot]:
    color = color or _color(f, a)
    quiet = {"y": -0.1, "lean": 6, "bend": 12, "l_raise": 12, "r_raise": 14, "l_out": 14, "r_out": 14, "l_elbow": 18, "r_elbow": 20}
    cross = {"y": -0.7, "lean": 20, "bend": 20, "nod": -12, "l_raise": 40, "r_raise": 46, "l_out": -30, "r_out": -34, "l_roll": 50, "r_roll": 50, "l_elbow": 40, "r_elbow": 34}
    s = f.shot(1.5, "looks up")
    A, B = _pair(f, s, a, b, 13.0, stance=("loose", _ready(b)))
    B.hide(0.0)
    L = Lens(s, A, B)
    for x, u, v, z in ((-1, 9, 3, -7), (-1, 5, 11, -10), (-1, 2, 7, -5), (1, 10, 6, -9)):  # hers is the place: some hang there already
        s.line(L.at(*_tied(f, L, x, u, z)), L.at(*_tied(f, L, -x, v, z - 2)), color=color, thick=0.10)
    A.keys([(0.0, "stop", {**quiet, "nod": 20, "cock": 12, "look": -10}), (0.30, "stop", {**quiet, "nod": 16, "cock": 15, "look": -12}), (0.58, "snap", {**quiet, "nod": -4, "cock": -8, "look": 6, "bend": 4}), (1.0, "stop", {**quiet, "nod": -4, "cock": -11, "look": 8, "bend": 1, "l_out": 34, "r_out": 34}), (1.2, "snap", cross), (1.5, "stop", {**cross, "y": -0.84, "lean": 24, "bend": 24})], back=None, start=0.0)
    A.mood("calm")
    A.mood("grin", 0.62)
    A.mood("angry", 1.2)
    ends = [_tied(f, L, *q) for q in ((1, 1.0, 5), (-1, 1.4, 6), (1, 8.0, -6), (-1, 9.0, -5))]
    _hands(s, L, A, ends, at=1.2, drawn=0.14, color=color)
    s.light((0, 1.25), (1.5, 1.25))
    s.film(0, "waist", angle=24 * -L.k, high=-10, fov=33, roll=-6 * L.k, fill=0.95).film(0.95, "close", high=-7, fov=29, roll=-8 * L.k, fill=1.02).film(1.24, "waist", high=-4, fov=36, roll=5 * L.k, fill=0.95, how="in").film(1.5, "waist", high=-4, fov=35, roll=6 * L.k, fill=1.0)
    s2 = f.shot(2.1, "threads")
    A, B = s2.put(a), s2.put(b)
    L = Lens(s2, A, B)
    wide = {"y": 0.0, "lean": -8, "bend": -16, "nod": -10, "l_raise": 40, "r_raise": 40, "l_out": 96, "r_out": 96, "l_roll": 0, "r_roll": 0, "l_elbow": 14, "r_elbow": 14}
    A.keys([(0.0, "stop", {**cross, "y": -0.9, "lean": 26}), (0.16, "snap", wide), (0.62, "stop", {**wide, "bend": -18}), (1.30, "stop", {**wide, "y": 7.6, "l_out": 102, "r_out": 102, "bend": -10, "nod": 6}), (2.1, "stop", {**wide, "y": 9.0, "l_out": 98, "r_out": 98, "bend": -8, "nod": 12})], back=None, start=0.0)
    for side, x in (("left", -0.35), ("right", 0.35)):  # her threads lift her over the net
        A.foot(side, 0.66, 0.3, _air(x, 0.1 if x < 0 else 0.5, 0.0 if x < 0 else 0.4, 56), 0.0)
    A.mood("shout")
    A.mood("grin", 1.0)
    top = _tall(f, _reach(f, A, L)[1])
    _hands(s2, L, A, ends[:2], at=0.0, color=color, thick=0.10)
    _hands(s2, L, A, [_tied(f, L, *q) for q in ((1, top, 10), (1, top * 0.5, 2), (1, top * 0.8, 20), (-1, top, 10), (-1, top * 0.5, 2), (-1, top * 0.8, 20))], at=0.16, drawn=0.16, color=color, thick=0.12)
    r = random.Random(41)
    for i in range(10):  # one after the other, from the weaver towards the other one, just behind the camera that flees from them
        z = 3 + 1.0 * i
        u, v = (r.uniform(0.3, 2.0), r.uniform(0.3, 2.0)) if i % 2 else (r.uniform(13, 17), r.uniform(13, 17))  # low or high: the one who made them stands free between them
        s2.line(L.at(*_tied(f, L, 1, u, z + r.uniform(-5, 5))), L.at(*_tied(f, L, -1, v, z + r.uniform(-5, 5))), at=0.24 + 0.075 * i, drawn=0.12, color=color, thick=0.10)
    _strung(f, L, color)
    ready = {"y": -0.7, "lean": 16, "bend": 10, **(BEHIND if _armed(b) else {})}
    B.keys([(0.0, "stop", ready), (1.05, "stop", ready), (1.25, "snap", {**ready, "y": -0.4, "lean": -12, "bend": -6, "nod": -8, "l_raise": 60, "l_out": 40, "l_elbow": 50}), (1.55, "stop", {**ready, "y": -0.45, "lean": -10, "bend": -4, "nod": -6, "l_raise": 50, "l_out": 40, "l_elbow": 50}), (1.80, "snap", {**ready, "y": -1.5, "lean": 36, "bend": 20, "nod": -22, "l_raise": -20, "l_out": 40}), (2.1, "stop", {**ready, "y": -1.7, "lean": 42, "bend": 22, "nod": -26, "l_raise": -24, "l_out": 44})], back=None, start=0.0)
    B.mood("wide")
    B.mood("angry", 1.6)
    s2.light((0, 1.3), (0.5, 1.4), (2.1, 1.5))
    s2.shake(0.16, 0.6)
    L.cam((0, (0.7, 2.4, 7.4), (0, 3.6, 0), 46, 0), (0.17, (0.7, 2.4, 8.2), (0, 3.7, 0), 48, 0), (1.05, (-3.4, 2.0, 16.6), (0.4, 8.0, 3), 50, 5, "whip"), (2.1, (-3.0, 2.6, 9.0), (0.2, 10.6, 0), 46, 6, "out"))
    return [s, s2]


def _strung(f: Fight, L: Lens, color: str = RED) -> None:
    """What stays of a net for the rest of the fight: threads from trunk to trunk behind the fighters, and high over the way. In a room: under the ceiling and down the corners."""
    if f.strung:
        return
    r, room = random.Random(17), _reach(f, L.a, L)[1] < 12
    trees = [] if room else [p for p in f.props if p["size"][1] >= 9 and max(p["size"][0], p["size"][2]) <= 6]
    m, u = np.array(f.middle, float), np.array(f.way, float)
    side = L.side
    off = lambda p: (float((np.array([p["position"][0], -p["position"][2]]) - m) @ side), float((np.array([p["position"][0], -p["position"][2]]) - m) @ u))
    far = sorted((q[1], q[0], p["size"][0] / 2) for p in trees for q in [off(p)] if -26 < q[0] < -6 and abs(q[1]) < 60)
    at = lambda x, up, z: (lambda q: (float(q[0]), float(up), float(q[1])))(m + side * x + u * z)
    for (z0, x0, w0), (z1, x1, w1) in zip(far, far[1:]):
        if 3 < abs(z1 - z0) < 22:
            for k in range(2):
                f.hang(at(x0 + w0 * 0.4, r.uniform(1.5, 13), z0), at(x1 + w1 * 0.4, r.uniform(1.5, 13), z1), color, r.uniform(0.09, 0.15))
    for z in range(-44, 45, 11):  # over the heads
        if room:
            f.hang(at(4.6, r.uniform(7.5, 9), z), at(-4.6, r.uniform(5.5, 9), z + r.uniform(-6, 6)), color, 0.08)
        else:
            a, b = (_tied(f, L, k, r.uniform(9, 16), z + r.uniform(-4, 4) + float((m - L.p) @ L.along)) for k in (1, -1))
            if min(a[1], b[1]) > 7:
                f.hang(L.at(*a), L.at(*b), color, 0.12)

@beat("one long run through the threads in three pictures: over the first and down through them, low under the next with a hand on the ground, and a turn that cuts the last. a runs at b")
def run_through(f: Fight, a, b, color: str | None = None) -> list[Shot]:
    color = color or _color(f, b)
    w = TRAIL if _armed(a) else {}
    cut = lambda k, **m: {"w_plane": 72, "w_angle": k, "w_lag": 30, "w_reach": 1.3, **m} if _armed(a) else {}
    out = []

    def leg(seconds: float, name: str):
        s = f.shot(seconds, name, plain=not out)
        A, B = _pair(f, s, a, b, 40.0, stance=(None, None))
        B.hide(0.0)
        s.light((0, 0.85), (seconds, 0.85))
        out.append(s)
        return s, A, Lens(s, A, B)

    # a leap over the first threads, right over the camera, and down through the next with the blade
    s, A, L = leg(1.05, "over the first")
    far = lambda x, up, along: L.at(*_tied(f, L, x, up, along))
    A.keys([(0.0, "flow", {"y": 1.6, "lean": 44, "bend": 14, "nod": -24, **w, "l_raise": 90, "l_out": 24, "l_elbow": 14}), (0.20, "flow", {"y": 3.8, "lean": 30, "bend": -8, "nod": -10, **w, "l_raise": 130, "l_out": 34, "l_elbow": 8}), (0.42, "flow", {"y": 3.6, "lean": 0, "bend": -20, "twist": -28, "nod": 14, **cut(140, w_high=0.6), "l_raise": 90, "l_out": 50, "l_elbow": 30}),
            (0.62, "hit", {"y": 0.2, "lean": 38, "bend": 24, "twist": 20, "nod": -20, **cut(0, w_reach=1.5), "l_raise": 20, "l_out": 60, "l_elbow": 20}), (0.74, "stop", {"y": -1.5, "lean": 48, "bend": 26, "nod": -32, **cut(-76), "l_raise": -10, "l_out": 60}), (1.05, "stop", {"y": -1.3, "lean": 52, "bend": 26, "nod": -36, **cut(-84), "l_raise": -20, "l_out": 60})], back=None, start=0.0)
    for side, up, over, down in (("left", _air(-0.45, 0.2, -1.9, 60), _air(-0.45, 1.5, 0.9, 0), f.spot(-0.6, 1.3)), ("right", _air(0.45, 1.3, 0.9, 10), _air(0.45, 1.0, -0.9, 60), f.spot(0.6, -1.2))):
        A.foot(side, 0.0, 0.02, up, 0.0)
        A.foot(side, 0.14, 0.2, over, 0.0)
        A.foot(side, 0.48, 0.17, down, 0.0)
    A.go(0.0, 0.68, 17.0, ease="even")
    A.go(0.68, 0.37, 3.4, ease="out")
    A.mood("shout")
    A.mood("angry", 0.78)
    s.mark("cut", 0.62, who=a.id, power=1.2, way="down")
    for z, y0, y1 in ((7.0, 2.6, 4.4), (8.6, 4.6, 2.0), (10.0, 1.4, 3.4)):  # these he clears
        s.line(far(1, y0, z - 2), far(-1, y1, z + 2), color=color, thick=0.12, tears=False)
    for k, (z, y0, y1) in enumerate(((17.2, 1.6, 5.0), (18.2, 5.4, 1.8), (19.0, 2.4, 4.4), (20.0, 6.0, 3.0))):  # these he does not
        s.line(far(1, y0, z - 3), far(-1, y1, z + 3), color=color, thick=0.12, cut=0.60 + 0.02 * k, share=0.45 + 0.03 * k)
    s.shake(0.64, 0.8)
    L.cam((0, (6.6, 1.0, 11.5), (0, 5.2, 1.0), 52, 6), (0.42, (7.4, 0.9, 12.5), (0, 6.6, 11.5), 56, 0, "even"), (0.66, (8.8, 1.1, 13.5), (0, 3.4, 17.8), 50, -5, "even"), (1.05, (9.0, 1.3, 16.0), (0, 2.6, 21.2), 40, -6, "out"))

    # on the knees under the next ones, thrown back flat, the threads just over the face
    s, A, L = leg(1.15, "under the next")
    far = lambda x, up, along: L.at(*_tied(f, L, x, up, along))
    p = np.array(A.at(0.0))
    to = lambda along: tuple(p + L.along * along)
    A.travel(0.0, to(6), 0.24, "sprint", ready=False)
    A.go(0.24, 0.60, 15.0, ease="even")
    slide = {"y": -2.15, "lean": -34, "bend": 10, "nod": 14, "turn": 0, "w_hold": 0, "r_raise": -20, "r_out": 34, "r_elbow": 14, "r_roll": 0, "l_raise": 34, "l_out": 40, "l_elbow": 24}  # sitting back on one heel, the other leg out in front, the free hand ahead
    A.keys([(0.16, "flow", {"y": -1.0, "lean": 36, "bend": 20, **w}), (0.30, "flow", slide), (0.72, "flow", {**slide, "lean": -38, "nod": 18}), (0.90, "flow", {"y": -1.0, "lean": 40, "bend": 18, "nod": -12, "turn": 0, **w})], back=0.1)
    for side, x, z, up, pitch in (("left", -0.55, 2.45, -0.75, -6), ("right", 0.6, 0.1, 0.55, 95)):  # beside the hips, which are leant back: both slide along with him
        A.foot(side, 0.18, 0.12, _air(x, up, z, pitch), 0.0)
        A.foot(side, 0.76, 0.12, None, 0.0)
    A.travel(0.90, to(27), 0.25, "sprint", ready=False)
    A.mood("angry")
    for z, y in ((9, 4.7), (11, 5.1), (13, 4.6), (15, 5.0), (17, 4.8)):
        s.line(L.at(17.0, y + 5.0, z - 3), L.at(-15.0, y - 3.6, z + 3), color=color, thick=0.12, tears=False)
    for z, y0, y1 in ((4, 11, 9), (10, 9, 13), (24, 12, 8)):
        s.line(L.at(14, y0 + 3, z), far(-1, y1, z + 5), color=color, thick=0.12)
    s.shake(0.32, 0.5, 0.4)
    for t in (0.34, 0.48, 0.62):
        s.mark("puff", t, where=(A, "right-foot", (0, 0, 0)), power=0.8)
    L.track(0, 0.28, (34, 24), (0, -2), 50, (-7, -5), every=0.12, fill=0.86)
    L.track(0.38, 1.15, (12, 2), (-2, 1), 46, (-4, 4), every=0.12, size="full", fill=0.86)

    # up, round, and out through the last ones towards the camera: a wall of threads that bursts
    s, A, L = leg(1.1, "through the last")
    far = lambda x, up, along: L.at(*_tied(f, L, x, up, along))
    p = np.array(A.at(0.0))
    A.travel(0.0, to(5), 0.18, "sprint", ready=False)
    A.keys([(0.30, "flow", {"y": 1.6, "lean": 4, "bend": -10, "turn": -40, "twist": -36, **cut(124, w_plane=14), "l_raise": 100, "l_out": 10, "l_elbow": 40}), (0.50, "hit", {"y": 1.4, "lean": 20, "turn": 26, "twist": 30, "nod": -10, **cut(0, w_plane=12, w_reach=1.5), "l_raise": -10, "l_out": 80, "l_elbow": 14}), (0.60, "flow", {"y": 0.6, "lean": 26, "turn": 40, "twist": 34, "nod": -16, **cut(-90, w_plane=12), "l_raise": -30, "l_out": 76}), (0.78, "stop", {"y": -1.5, "lean": 40, "bend": 22, "nod": -30, **cut(-110, w_plane=12), "l_raise": -20, "l_out": 60}), (1.1, "stop", {"y": -1.3, "lean": 44, "bend": 22, "nod": -34, **cut(-114, w_plane=12), "l_raise": -24, "l_out": 60})], back=None)
    for side, q, down in (("left", _air(-0.5, 1.4, 0.9, 10), f.spot(-0.7, 1.3)), ("right", _air(0.5, 0.4, -1.4, 60), f.spot(0.7, -1.3))):
        A.foot(side, 0.24, 0.12, q, 0.0)
        A.foot(side, 0.58, 0.18, down, 0.0)
    A.go(0.18, 0.56, 13.0, ease="even")
    A.go(0.74, 0.36, 4.0, ease="out")
    A.mood("shout")
    A.mood("angry", 0.86)
    s.mark("cut", 0.50, who=a.id, power=1.5, way="across")
    for k, (z, y0, y1) in enumerate(((13.5, 8.8, 5.4), (14.0, 0.5, 2.6), (15.4, 1.8, 0.4), (15.8, 10.4, 7.6))):
        s.line(L.at(10, y0, z - 2), L.at(-17, y1, z + 2), color=color, thick=0.055, cut=0.49 + 0.012 * k, share=(0.44, 0.52, 0.42, 0.5)[k])
    for z, y0, y1 in ((3, 12, 9), (8, 10, 13)):
        s.line(far(1, y0, z), far(-1, y1, z), color=color, thick=0.12)
    s.shake(0.50, 1.0)
    s.slow(0.49, 0.55, 0.35)
    L.cam((0, (3.0, 2.0, 23.0), (0, 3.6, 5.0), 34, -5), (0.48, (3.2, 1.9, 24.0), (0, 4.6, 12.5), 42, 2, "even"), (0.76, (3.8, 1.6, 26.5), (0, 3.0, 18.0), 46, 5, "even"), (1.1, (4.0, 1.6, 27.0), (0, 2.8, 21.5), 38, 6, "out"))
    return out


@beat("along the ground, off it, up in a spiral of fire towards somebody who floats above, a blow up there that meets crossed sleeves, and both come down hard. a rises at b")
def spiral(f: Fight, a, b, high: float = 9.0, color: str | None = None) -> list[Shot]:
    """One take: the way up is a spin, and that same spin is the blow. Nothing is cut between the two, or it looks as if he had changed his mind in the air."""
    color = color or _color(f, b)
    s = f.shot(3.6, "up in a spiral and down")
    A, B = _pair(f, s, a, b, 17.0, stance=(None, "hover"))
    B = s.put(b, (*B.at(0.0), 0.0), B.faces(0.0), stance="hover")
    L = Lens(s, A, B)
    _burns(A, 0.0, 1.2)
    w = {**TRAIL, "w_angle": -58} if A.weapon else {}
    up, blow, down = 1.10, 1.52, 2.02  # he is as high as she is, the blade is there, both are on the ground
    fist = {"r_raise": 150, "r_out": 30, "r_elbow": 90} if not A.weapon else {}
    # a crouch from the side, face up; then one long turn round the way up, faster and faster, and out of its last round the blade comes across and down
    A.keys([(0.0, "stop", {"y": -1.5, "lean": 30, "bend": 20, "nod": -34, **w, "l_raise": 50, "l_out": 30}), (0.28, "stop", {"y": -2.0, "lean": 34, "bend": 26, "nod": -46, "twist": -24, **w, "l_raise": -40, "l_out": 40}), (0.46, "flow", {"y": 1.8, "lean": 30, "bend": -6, "nod": -40, "turn": 90, "w_turn": 90, **w, "w_reach": 1.4, "l_raise": 120, "l_out": 30, **fist}),
            (up, "flow", {"y": high - 0.5, "lean": 26, "bend": 10, "nod": -30, "turn": 720, "w_turn": 720, **w, "w_reach": 1.45, "l_raise": 130, "l_out": 30, **fist})], back=None, start=0.0)
    if A.weapon:
        A.keys([(blow - 0.13, "flow", {"y": high + 2.1, "lean": -16, "bend": -24, "twist": -24, "nod": -6, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 60, "w_angle": 142, "w_lag": 36, "w_reach": 1.2, "w_high": 0.7, "l_raise": 110, "l_out": 44, "l_elbow": 24}), (blow, "hit", {"y": high + 1.0, "lean": 12, "bend": 16, "twist": 24, "nod": -4, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 52, "w_angle": 20, "w_lag": 10, "w_reach": 1.3, "w_high": 0.3, "l_raise": -20, "l_out": 60, "l_elbow": 40}), (blow + 0.16, "flow", {"y": high + 0.1, "lean": 24, "bend": 26, "twist": 34, "nod": -16, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 62, "w_angle": 14, "w_lag": 6, "w_reach": 1.3, "w_high": 0.2, "l_raise": -40, "l_out": 66}),
                (down, "hit", {"y": -1.5, "lean": 26, "bend": 16, "nod": -10, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 78, "w_angle": 4, "w_lag": 0, "w_reach": 1.3, "w_high": 0.0, "l_raise": -20, "l_out": 60}), (down + 0.62, "stop", {"y": -1.6, "lean": 32, "bend": 20, "nod": -22, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 78, "w_angle": -4, "w_lag": 6, "w_reach": 1.25, "w_high": -0.2, "l_raise": -10, "l_out": 54}),
                (down + 0.95, "flow", {"y": -0.8, "lean": 22, "bend": 14, "nod": -16, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 74, "w_angle": -30, "w_lag": 20, "w_reach": 1.2, "w_high": -0.4, "l_raise": 0, "l_out": 46}), (down + 1.3, "stop", {"y": 0.1, "lean": 6, "bend": 4, "nod": -4, "turn": 1080, "w_turn": 1080, "w_hold": 1, "w_plane": 70, "w_angle": -40, "w_lag": 26, "w_reach": 1.15, "w_high": -0.4, "l_raise": 14, "l_out": 34, "l_elbow": 24})], back=None)  # it stays in the ground for a breath, then he gets up off his knee and draws it out
    else:
        A.keys([(blow, "hit", {"y": high + 1.0, "lean": 28, "bend": 22, "twist": 36, "turn": 1080, "r_raise": 84, "r_out": -6, "r_elbow": 6, "l_raise": 10, "l_out": 70}), (down, "hit", {"y": -1.3, "lean": 36, "bend": 22, "nod": -26, "turn": 1080, "r_raise": 84, "r_out": -6, "r_elbow": 6, "l_raise": 30, "l_out": 60}), (down + 0.62, "stop", {"y": -1.5, "lean": 38, "bend": 22, "nod": -28, "turn": 1080, "r_raise": 80, "r_out": -4, "r_elbow": 8, "l_raise": 24, "l_out": 56}), (down + 1.5, "stop", {"y": -0.5, "lean": 8, "bend": 6, "nod": -6, "turn": 1080})], back=None)
    for side, x in (("left", -0.42), ("right", 0.42)):
        A.foot(side, 0.34, 0.14, _air(x, 0.1 if x < 0 else 0.9, -0.4 if x < 0 else 0.5, 50), 0.0)
    A.go(0.30, up - 0.30, 9.5, ease="even")
    A.go(up, blow - up, 2.9, ease="even")
    A.go(blow, down - blow, 5.0, ease="even")
    A.mood("shout")
    B.mood("grin")
    B.mood("wide", 0.5)
    arms = {"y": high, "l_raise": 40, "r_raise": 40, "l_out": 76, "r_out": 76, "l_elbow": 20, "r_elbow": 20}
    hold = {"lean": -18, "bend": 6, "nod": 0}
    guard = {"l_raise": 86, "r_raise": 60, "l_out": 10, "r_out": 14, "l_elbow": 40, "r_elbow": 50}
    flat = {"lean": -90, "bend": -3, "nod": -80, "y": -2.6, "l_raise": 10, "r_raise": 24, "l_out": 62, "r_out": 74, "l_elbow": 14, "r_elbow": 34}  # smashed out of the air onto her back: who takes such a blow does not land on their feet
    B.keys([(0.0, "stop", {**arms, "nod": 22}), (0.42, "stop", {**arms, "nod": 30, "y": high + 0.2}), (0.66, "snap", {**arms, "nod": 34, "bend": 16, "lean": -10, "l_raise": 80, "r_raise": 80, "l_out": 60, "r_out": 60}), (0.98, "snap", {"y": high, "nod": 14, "bend": 12, "lean": -4, **guard}),
            (blow - 0.02, "stop", {"y": high + 0.2, "lean": -6, "bend": 4, "nod": -2}), (blow + 0.05, "hit", {"y": high - 0.6, **hold, "lean": -26, "bend": 16}), (blow + 0.13, "stop", {"y": high - 0.8, **hold, "lean": -26, "bend": 14}), (down - 0.02, "hit", {**flat, "bend": 10, "nod": -16}), (down + 0.10, "flow", {**flat, "y": -2.05, "bend": 18, "nod": -30, "l_raise": 40, "r_raise": 50}), (down + 0.26, "hit", flat), (down + 0.66, "stop", {**flat, "nod": -70}),
            (down + 0.98, "flow", {"y": -2.0, "lean": -34, "bend": 26, "nod": 14, "l_raise": -30, "r_raise": -36, "l_out": 34, "r_out": 30, "l_elbow": 10, "r_elbow": 14}), (down + 1.45, "stop", {"y": -1.5, "lean": 26, "bend": 24, "nod": -24, "l_raise": 36, "r_raise": -10, "l_out": 24, "r_out": 34, "l_elbow": 24, "r_elbow": 30})], back=None, start=0.0)
    for spot, x, h, z in (("left-hand", L.toward(B), 17, 20), ("right-hand", -L.toward(B), 16, 21), ("left-hand", L.toward(B), 14, 9), ("right-hand", -L.toward(B), 15, 10), ("chest", 1, 19, 24), ("chest", -1, 18, 25)):  # she hangs from them until his blow tears her out
        s.line((B, spot), L.at(*_tied(f, L, x, h, z)), color=color, thick=0.10, tears=False, cut=blow + 0.02, share=0.12)
    n = 34  # the fire he leaves winds up round his way, in one piece
    wind = [(q := i / n, 2.6 + 1.2 * q) for i in range(n + 1)]
    s.stroke(0.36, [L.at(r * float(np.sin(1.6 * np.pi * 2 * q)), 1.2 + (high + 1.6) * q, 1.5 + 9.0 * q - r * float(np.cos(1.6 * np.pi * 2 * q))) for q, r in wind], seconds=1.0, drawn=0.66, wide=1.7, power=1.5, who=A)
    s.mark("launch", 0.34, who=a.id, power=1.8)
    s.shake(0.34, 0.7)
    if A.weapon:  # one blow that her threads hold, and both come down under it
        _taut(s, L, A, B, blow, 0.36, ((1.5, 6.3), (1.9, 2.2)), color, cut=blow + 0.35, since=1.0)
        s.mark("press", blow + 0.05, who=a.id, on=b.id, spot="throat", power=1.2, way="cut")
    for X, t in ((A, down), (B, down - 0.02)):
        for side, x in (("left", -0.6), ("right", 0.6)):
            if X is B:
                X.foot(side, 0.0, 0.02, _air(x, 0.2 if x < 0 else 1.1, 0.2 if x < 0 else -0.7, 50), 0.0)
                X.foot(side, t - 0.16, 0.16, _air(x * 1.2, 0.1, 0.0, -40), 0.0)
                continue
            X.foot(side, t - 0.16, 0.16, f.spot(x * 1.5, 0.9 if x < 0 else -0.9), 0.0)
    B.go(blow, down - blow - 0.12, 4.0 * -1, ease="even")
    B.go(down - 0.12, 0.62, -7.0, ease="out")
    for side, x in (("left", -0.5), ("right", 0.5)):  # and up again
        A.foot(side, down + (0.85 if x < 0 else 1.1), 0.24, f.spot(x * 1.3, 0.5 if x < 0 else -0.6), 0.1)
        B.foot(side, down + (1.02 if x < 0 else 0.80), 0.26, f.spot(x * 1.2, 0.7 if x < 0 else -0.3), 0.1)
    A.mood("angry", down + 0.2)
    B.mood("angry", blow - 0.35)
    B.mood("wide", blow - 0.03)
    B.mood("pain", blow + 0.12)
    B.mood("angry", down + 0.9)
    s.mark("clash" if A.weapon else "blocked", blow, who=a.id, on=b.id, where=_held(s, B), power=2.0)
    s.mark("slam", down + 0.04, where=(lambda i: s.frames(A, i)["Root"].p * [1, 0, 1] + _ahead(s.frames(A, i)["Root"]) * 3.4), power=1.3)  # where the blow goes into the ground, between them
    s.mark("land", down - 0.01, who=b.id, where=(lambda i: s.frames(B, i)["Root"].p * [1, 0, 1]), power=1.6)
    s.slow(blow + 0.01, blow + 0.09, 0.6)
    A.tremble(blow + 0.02, 0.24, 1.2)
    B.tremble(blow + 0.02, 0.24, 1.0)
    s.shake(blow, 0.9)
    s.shake(down + 0.04, 1.3)
    # one camera for all of it: up with him from the ground, level with both when the blow lands, down with them, and round to where both can be seen getting up
    L.cam((0, (12.6, 1.3, 1.6), (0, 5.2, 5.4), 62, 6), (0.32, (12.4, 1.2, 1.8), (0, 5.6, 5.8), 62, 4, "even"), (0.95, (13.2, 3.2, 6.6), (0, 9.4, 11.4), 58, -6, "glide"))
    L.track(blow - 0.14, down, (6, 14), (-10, -3), 48, (4, 0), size="full", fill=0.9)
    L.track(down + 0.14, 3.6, (18, 46), (-2, 7), 48, (0, -3), fill=0.92)
    s.tune(8, 6)
    return [s]


def _ahead(f) -> np.ndarray:
    """The way somebody faces, along the ground."""
    v = -f.r[:, 2] * [1, 0, 1]
    return v / (float(np.linalg.norm(v)) or 1.0)


def _held(s: Shot, X: Act):
    """The middle between two hands: where threads that are held taut meet an edge."""
    return lambda i: (s.where((X, "left-hand"), i) + s.where((X, "right-hand"), i)) / 2


def _taut(s: Shot, L: Lens, A: Act, B: Act, at: float, seconds: float, hands, color: str = RED, cut: float | None = None, share: float = 0.66, n: int = 3, since: float = 0.0, side=(-0.45, 0.55), thick: float = 0.065, blade_too: bool = True, off: float = 0.10, upright: bool = False) -> None:
    """b holds threads taut between both hands, and from `at` on the edge of a stands against them for so long: hands = (in front of b, up) for the hand on the far
    side and for the one on the camera's. Keep the far one high and the near one low: then no sleeve stands before her face.
    `upright`: a long stand; the blade is on edge between the two faces, its point up, whatever the arm does."""
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    other = "right-hand" if near == "left-hand" else "left-hand"
    face = lambda i: s.frames(B, i)["Root"]
    base = lambda i: float(face(i).p[1]) - 3.0 + 0.55
    front = lambda i: (lambda v: v / (float(np.linalg.norm(v)) or 1.0))((-face(i).r[:, 2]) * [1, 0, 1])
    for hand, (x, y), z in zip((other, near), hands, side):
        B.touch(hand, max(since, at - 0.14), lambda i, x=x, y=y, z=z: face(i).p * [1, 0, 1] + front(i) * x + np.array([L.side[0] * z, base(i) + y, -L.side[1] * z]), hold=seconds + min(0.14, at - since), ease_in=0.12 if at - since > 0.2 else 0.0, ease_out=off, assist=0.2, gap=0, stretch=0.5)
    mid = _held(s, B)
    if A.weapon and blade_too:
        tip = max(p[1] + p[0][2] / 2 for p in WEAPONS[A.weapon][0])
        up = lambda i: unit(np.array([0.0, 1.0, 0.0]) - front(i) * 0.16 - np.array([L.side[0], 0.0, -L.side[1]]) * 0.22)
        stands = {"aim": lambda i: mid(i) + up(i) * tip} if upright else {}
        A.touch("right", at, (lambda i: mid(i) - up(i) * tip * share) if upright else lambda i: mid(i) + blade(A, s.frames(A, i)).r[:, 2] * tip * share, hold=seconds, ease_in=0.1, ease_out=0.14, assist=0.5, stretch=0.4, gap=0, keep=True, **stands)
    for j in range(n):
        apart = 0.26 * (j - (n - 1) / 2)
        s.line((B, near, (0, apart, 0)), (B, other, (0, apart, 0)), at=since, drawn=0.06, cut=cut if cut is None or isinstance(cut, float) else cut[j], share=0.5 + 0.06 * (j - 1), color=color, thick=thick, tears=False)


@beat("cut after cut against threads that are held taut between two hands: each one stops the edge with a flash, tears, and drives the weaver a step back; the last goes through all of them. a needs a weapon, b weaves")
def ward(f: Fight, a, b, cuts: int = 4, color: str | None = None) -> list[Shot]:
    color = color or _color(f, b)
    if not _armed(a):
        raise FlameError(f"{a.id} holds nothing to cut with.", "no-weapon", fix=f'Give one: f.fighter("{a.id}", weapon="katana"), or use f.flurry(a, b) for bare hands.')
    n = max(2, min(6, cuts))
    kinds = [("hold", "duck", "lash")[k % 3] for k in range(n - 1)] + ["break"]  # no two answers in a row are the same
    at, t = [], 0.32
    for kind in kinds:
        t += 0.14 if kind == "break" else 0.0
        at.append(t)
        t += {"hold": 0.50, "duck": 0.52, "lash": 0.50, "break": 0.0}[kind]
    s = f.shot(at[-1] + 0.62, "against the threads")
    A, B = _pair(f, s, a, b, 7.6, stance=(None, "loose"))
    L = Lens(s, A, B)
    tip = max(p[1] + p[0][2] / 2 for p in WEAPONS[_armed(a)][0])
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    other = "right-hand" if near == "left-hand" else "left-hand"
    low, far = f"{near[0]}_", f"{other[0]}_"
    hands = [((1.8, 6.4), (2.1, 2.9)), ((1.5, 6.7), (2.3, 2.2))]  # (in front of her, up): the hand on the far side is always the high one, so that her face stands free
    rows, held = [(0.0, "stop", {"y": -0.45, "lean": -4, "bend": 4, "nod": -4})], 0
    for k, (t, kind) in enumerate(zip(at, kinds)):
        u, c = (k + 1) / n, (-1) ** k  # each one harder than the last: she bends further, sinks deeper and loses more ground
        if kind in ("hold", "break"):  # threads drawn tight between both hands catch the edge
            end = kind == "break"
            rows += [(t - 0.12, "snap", {"y": -0.45 - 0.2 * u, "lean": -4 - 4 * u, "bend": 4, "nod": -4}), (t + 0.05, "hit", {"y": -0.7 - 0.7 * u, "lean": -10 - 18 * u, "bend": 8 + 10 * u, "nod": -2, "cock": 14 * c * u, "twist": 16 * c * u})]
            A.close(t, B, 3.1 + 0.72 * tip, 0.24)
            A.slash(t, "down", power=1.8 if end else 1.2, step=False)
            _taut(s, L, A, B, t, 0.10 if end else 0.14, hands[held % 2], color, cut=t + 0.02 if end else t + 0.16, since=max(0.0, t - 0.24), thick=0.09, off=0.10)
            s.mark("clash", t, who=a.id, on=b.id, where=_held(s, B), power=2.2 if end else 1.2)
            B.go(t, 0.42 if end else 0.26, -7.0 if end else -1.6, ease="out")
            B.mood("hurt" if end else "wide" if held == 0 else "pain", t)
            s.shake(t, 1.2 if end else 0.45)
            held += 1
        elif kind == "duck":  # it goes over her, and takes what hung there
            rows += [(t - 0.16, "snap", {"y": -0.7, "lean": 4, "bend": 10, "nod": -6}), (t - 0.02, "hit", {"y": -2.15, "lean": 24, "bend": 34, "nod": -34, "twist": -20 * c, "l_raise": 10, "r_raise": 10, "l_out": 62, "r_out": 62, "l_elbow": 30, "r_elbow": 30}),
                     (t + 0.12, "flow", {"y": -2.2, "lean": 20, "bend": 30, "nod": -36, "twist": -34 * c, "l_raise": 0, "r_raise": 0, "l_out": 70, "r_out": 70, "l_elbow": 24, "r_elbow": 24})]
            A.close(t, B, 3.0 + 0.74 * tip, 0.24)
            A.slash(t, "across", power=1.3, step=False)
            B.mood("angry", t - 0.1)
        else:  # her turn: she comes up out of it and lashes at him, and his blade has to stop it
            whip = {f"{far}raise": 88, f"{far}out": -6, f"{far}elbow": 4, f"{low}raise": -30, f"{low}out": 44, f"{low}elbow": 50}
            back = {f"{far}raise": 150, f"{far}out": 40, f"{far}elbow": 70, f"{low}raise": 60, f"{low}out": 30, f"{low}elbow": 30}
            turn = 34 if far == "r_" else -34
            rows += [(t - 0.16, "snap", {"y": -0.6, "lean": -14, "bend": -10, "nod": 6, "twist": -turn, **back}), (t, "hit", {"y": -0.8, "lean": 24, "bend": 12, "nod": -12, "twist": turn, **whip}), (t + 0.16, "flow", {"y": -0.8, "lean": 26, "bend": 14, "nod": -12, "twist": turn * 1.1, **whip})]
            A.block_hit(t, hold=0.12, push=1.0)
            A.go(t, 0.22, -1.6, ease="out")
            for j in range(4):
                s.line((B, other, (0, 0.12 * (j - 1.5), 0)), lambda i, j=j: blade(A, s.frames(A, i)).at((0, 0, -tip * (0.38 + 0.11 * j))), at=t - 0.07, until=t + 0.40, drawn=0.07, cut=t + 0.17 + 0.02 * j, share=0.7, color=color, thick=0.10, tears=False)
            s.mark("clash", t, who=b.id, on=a.id, where=lambda i: blade(A, s.frames(A, i)).at((0, 0, -tip * 0.55)), power=1.4)
            B.mood("angry", t - 0.12)
            A.mood("pain", t)
            A.mood("shout", t + 0.24)
            s.shake(t, 0.6)
    down = {f"{low}raise": -20, f"{low}out": 36, f"{low}elbow": 30}  # the arm on the camera's side hangs, her face is seen
    rows += [(at[-1] + 0.22, "stop", {"y": -1.5, "lean": 12, "bend": 34, "nod": 14, "l_raise": 40, "r_raise": 40, "l_out": 60, "r_out": 60, "l_elbow": 30, "r_elbow": 30, **down}), (s.seconds, "stop", {"y": -1.3, "lean": 24, "bend": 24, "nod": -26, "l_raise": 34, "r_raise": 34, "l_out": 64, "r_out": 64, "l_elbow": 34, "r_elbow": 34, **down})]
    B.keys(rows, back=None, start=0.0)
    A.mood("shout")
    B.mood("angry")
    B.mood("pain", at[-1] + 0.10)
    B.mood("angry", at[-1] + 0.46)
    s.slow(at[-1], at[-1] + 0.06, 0.3)
    s.light((0, 0.9), (s.seconds, 0.9))
    L.track(0, s.seconds, (22, -16), (-3, 3), 46, (-6, 6), fill=0.92)
    return [s]


def _bound(s: Shot, X: Act, spot: str, r: tuple[float, float], high=(-0.25, 0.25), color: str = RED, **k) -> None:
    """Threads wound round a part of somebody."""
    corner = [(-r[0], -r[1]), (r[0], -r[1]), (r[0], r[1]), (-r[0], r[1])]
    for h in high:
        for i in range(4):
            (x, z), (u, v) = corner[i], corner[(i + 1) % 4]
            s.line((X, spot, (x, h + 0.10 * i, z)), (X, spot, (u, h + 0.10 * (i + 1), v)), color=color, thick=0.05, tears=False, **k)


@beat("threads close round somebody who fights against them: the weaver pulls with both arms, the other one is held and strains, teeth bared, until fire breaks out of them and runs along the threads. a pulls, b is caught")
def snare(f: Fight, a, b, color: str | None = None) -> list[Shot]:
    color = color or _color(f, a)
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
            s.line((A, hand), (B, q), at=0.02 + 0.03 * len(s.lines) % 0.12, drawn=0.17, color=color, thick=0.085, tears=False)
    for i, t in enumerate((0.34, 0.60, 0.86)):  # dragged nearer in jolts, the heels in the ground
        B.go(t, 0.12, 0.7 + 0.15 * i, ease="out")
        s.shake(t, 0.3)
        s.mark("puff", t, where=(B, "left-foot", (0, 0, 0)), power=0.9)
    if b.alight:  # the threads choke the fire on the blade
        B.burns.clear()
        B.burn(0.0, 0.40, "blade" if B.weapon else "right-hand", 0.8)
        B.burn(0.40, 0.75, "blade" if B.weapon else "right-hand", 0.4)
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
    s2.mark("ignite", 1.38, who=b.id, where=(B, "chest"), power=1.0)
    s2.shake(1.4, 0.9)
    s2.film(0, "knee", angle=-20 * L.k, high=-4, fov=40, roll=5 * L.k, fill=0.86).film(0.8, "waist", high=-5, fov=36, roll=7 * L.k, fill=0.95, how="in").film(1.3, "close", high=-5, fov=34, roll=9 * L.k, fill=0.90).film(1.46, "knee", high=-5, fov=42, roll=4 * L.k, fill=0.82, how="out").film(2.0, "knee", high=-5, fov=42, roll=3 * L.k, fill=0.80)
    return [s, s2]


@beat("the fire runs along the threads to the one who holds them, everything goes up at once, the weaver is thrown through the air and hits the ground, and the other one comes turning out of the flames. a comes through, b weaves")
def burst_free(f: Fight, a, b, color: str | None = None) -> list[Shot]:
    color = color or _color(f, b)
    s = f.shot(1.95, "everything burns")
    B, A = _pair(f, s, b, a, 26.0, stance=("loose", None))
    A.hide(0.0)
    L = Lens(s, B, A)
    near = "left-hand" if L.toward(B) > 0 else "right-hand"
    other = "right-hand" if near == "left-hand" else "left-hand"
    for i, (x, y, z) in enumerate(((7, 3.4, 22), (4.5, 1.0, 20), (9, 7.0, 18), (-6, 3.0, 22), (-3.5, 0.8, 20), (-9, 7.4, 18))):  # from where he stands to her hands, and the fire comes this way
        s.line(L.at(x, y, z), (B, near if x > 0 else other), color=color, thick=0.09, fire=0.02 * i, burns=0.44, tears=False, by=a.id)
    pull = {"y": -0.4, "lean": -4, "bend": 4, "l_raise": 40, "r_raise": 40, "l_out": 58, "r_out": 58, "l_elbow": 30, "r_elbow": 30}
    B.keys([(0.0, "stop", {**pull, "nod": 6}), (0.14, "snap", {**pull, "nod": -2, "look": 34, "lean": -8}), (0.32, "snap", {**pull, "look": -30, "lean": -10, "l_out": 70, "r_out": 70}), (0.50, "snap", {**pull, "look": 0, "nod": 6, "y": -0.9, "bend": 24, "lean": 6, "l_raise": 100, "r_raise": 100, "l_out": 0, "r_out": 0, "l_elbow": 60, "r_elbow": 60})], back=None, start=0.0)
    B.launched(0.47, back=14.0, height=4.6, air=0.66, land="back", power=2.0)
    f.embers = a.id  # from here on what is left of the net burns
    B.mood("grin")
    B.mood("wide", 0.12)
    B.mood("hurt", 0.47)
    for t, x, y, z, k in ((0.46, -2.4, 1.4, 4.4, 1.2), (0.56, -7.5, 2.4, 8.5, 1.0), (0.68, -10.0, 3.4, -5.0, 1.1)):  # the first goes up right before her
        s.mark("blast", t, who=a.id, where=L.at(x, y, z), power=k)
    s.mark("slam", 1.13, where=L.at(0, 0.0, -14.4), power=1.2)
    s.light((0, 1.2), (0.3, 1.1), (0.5, 0.85), (1.7, 0.9))
    s.shake(0.47, 1.4, 0.6)
    s.shake(1.13, 1.0)
    s.slow(0.56, 0.60, 0.4)
    # her face, and as the fire comes the camera whips round to the side: the blow, and her flight out of it, in one take
    L.cam((0, (2.6, 2.2, 10.0), (0, 3.6, 0), 44, 5), (0.32, (2.4, 2.0, 9.0), (0, 3.6, 0), 42, 7, "even"), (0.50, (9.4, 2.2, 5.4), (0, 4.0, -0.6), 48, 6, "in"), (0.70, (11.6, 2.0, -1.6), (0, 5.2, -4.8), 46, 6, "even"), (1.12, (9.0, 1.8, -8.0), (0, 2.8, -13.2), 46, 3, "even"), (1.7, (7.0, 2.4, -11.0), (0, 1.4, -15.5), 38, 1, "out"))
    s2 = f.shot(1.45, "out of the flames")
    A, B = _pair(f, s2, a, b, 26.0, stance=(None, "loose"))
    B.hide(0.0)
    L = Lens(s2, A, B)
    a.alight = a.alight or 1.2
    _burns(A, 0.0, 1.8)
    for t, x, y, z, k in ((0.0, -6.5, 2.6, -6.0, 1.5), (0.06, 7.0, 3.0, -8.0, 1.4), (0.2, 0.0, 6.0, -12.0, 1.5)):
        s2.mark("blast", t, who=a.id, where=L.at(x, y, z), power=k)
    up = lambda k, lag=30: {"w_hold": 1, "w_plane": 78, "w_angle": k, "w_lag": lag, "w_reach": 1.2, "w_high": 0.7} if A.weapon else {}
    both = {"l_raise": 150, "l_out": 10, "l_elbow": 30} if A.weapon else {"l_raise": 60, "l_out": 60, "r_raise": 160, "r_elbow": 60}
    # high out of the fire with the blade over the head, and down with it right before the camera
    A.keys([(0.0, "stop", {"y": -0.6, "lean": 30, "bend": 24, "nod": -30, **up(60), "l_raise": 60, "l_out": 30}), (0.16, "flow", {"y": 3.2, "lean": 24, "bend": -8, "nod": -26, **up(110), **both}), (0.42, "flow", {"y": 6.4, "lean": -6, "bend": -28, "twist": -16, "nod": 4, **up(104, 20), **both}), (0.60, "flow", {"y": 5.2, "lean": 6, "bend": -24, "twist": -18, "nod": -6, **up(118, 20), **both})], back=None, start=0.0)
    land = {"lean": 42, "bend": 26, "nod": -40, **({"w_hold": 1, "w_plane": 80, "w_angle": -12, "w_lag": -10, "w_reach": 1.3, "w_high": -0.4} if A.weapon else {"r_raise": 60, "r_elbow": 6}), "l_raise": -30, "l_out": 60, "l_elbow": 20}
    A.keys([(0.70, "flow", {"y": 2.6, "lean": 24, "bend": -4, "nod": -20, **up(60, 10), **both}), (0.80, "hit", {**land, "y": -1.7}), (0.98, "stop", {**land, "y": -1.9}), (1.45, "stop", {**land, "y": -1.5, "nod": -44, "lean": 38, **(BEHIND if A.weapon else {})})], back=None)
    for side, x in (("left", -0.45), ("right", 0.45)):
        A.foot(side, 0.02, 0.12, _air(x, 0.3 if x < 0 else 1.2, -1.2 if x < 0 else 0.6, 60 if x < 0 else 10), 0.0)
        A.foot(side, 0.40, 0.14, _air(x, 1.2 if x < 0 else 0.5, 0.8 if x < 0 else -1.0, 10 if x < 0 else 60), 0.0)
        A.foot(side, 0.64, 0.16, f.spot(x * 2.0, 1.1 if x < 0 else -0.9), 0.0)
    A.go(0.02, 0.78, 13.5, ease="even")
    A.mood("shout")
    A.mood("angry", 0.95)
    s2.mark("slam", 0.80, where=(A, "left-foot", (0, 0, 1.0)), power=1.0)
    s2.impact(0.02, 0.8)
    s2.shake(0.80, 1.2)
    s2.slow(0.42, 0.45, 0.4)
    s2.light((0, 1.0), (0.5, 1.15), (1.45, 1.0))
    L.cam((0, (3.4, 1.3, 20.5), (0, 3.6, 0), 40, 4), (0.44, (3.2, 1.2, 20.0), (0, 8.4, 7.0), 40, 6, "even"), (0.60, (3.1, 1.3, 21.5), (0, 7.4, 10.0), 46, 4, "even"), (0.80, (3.0, 1.4, 22.0), (0, 2.9, 13.5), 46, 1, "even"), (1.45, (2.6, 1.6, 21.6), (0, 2.7, 14.0), 36, -3, "out"))
    return [s, s2]


def _low(X: Act, L: Lens, seconds: float | None = None) -> None:
    """The arm on the camera's side hangs behind, so that nothing stands before the two faces."""
    c = "l" if L.toward(X) > 0 else "r"
    low = {f"{c}_raise": -58, f"{c}_out": 18, f"{c}_roll": 0, f"{c}_elbow": 26, f"{c}_wrist": 0}
    end = seconds or X.shot.seconds
    X.act("arm low", [(0.0, "stop", low), (end, "stop", {**low, f"{c}_raise": -64})], back=None, moment=0.0, start=0.0, groups=("left" if c == "l" else "right",))


@beat("the last cut does not go through: she gets up out of the crater, the blade comes for the neck and stands against threads held taut before it, they snap one after the other while she is driven back over the ground, and at the last one it goes on through. a cuts, b holds against it. a needs a weapon")
def neck(f: Fight, a, b, color: str | None = None) -> list[Shot]:
    color = color or _color(f, b)
    out = []
    hands, wide = ((1.8, 6.4), (2.0, 2.2)), (-0.4, 0.5)  # one high on the far side, one low on the camera's: the threads stand upright and taut between the two faces, and both are seen
    s = f.shot(2.3, "it does not go through")
    A, B = _pair(f, s, a, b, 16.0, stance=(None, "loose"))
    L = Lens(s, A, B)
    near = "l" if L.toward(B) > 0 else "r"
    see = {"look": 12 * L.toward(B), "cock": -8 * L.toward(B)}  # the face goes away from the edge, towards the camera
    for x, z in ((-2.4, 17.5), (2.6, 15.6)):
        s.mark("puff", 0.0, where=L.at(x, 0.2, z), power=1.6)
    _burns(A, 0.0, 0.8)
    B.burn(0.0, 0.7, "left-hand" if near == "r" else "right-hand", 0.5)  # her sleeve still burns
    B.keys([(0.0, "stop", {"y": -1.9, "lean": 44, "bend": 34, "nod": 10, "l_raise": 40, "r_raise": 30, "l_out": 20, "r_out": 24, f"{near}_raise": 6}), (0.30, "stop", {"y": -1.7, "lean": 36, "bend": 28, "nod": -30, "l_raise": 30, "r_raise": 30, "l_out": 26, "r_out": 26, f"{near}_raise": 0}), (0.62, "stop", {"y": -1.0, "lean": 10, "bend": 14, "nod": -12, "l_raise": 40, "r_raise": 40, "l_out": 30, "r_out": 30}),
            (0.80, "snap", {"y": -0.5, "lean": -6, "bend": 2, "nod": -4}), (0.98, "stop", {"y": -0.5, "lean": -6, "bend": 2, "nod": -4}), (1.06, "hit", {"y": -0.6, "lean": -14, "bend": -2, "nod": 2, **see}), (1.40, "flow", {"y": -0.7, "lean": -20, "bend": -4, "nod": 6, **see}), (1.72, "flow", {"y": -0.7, "lean": -15, "bend": -2, "nod": 2, **see}), (2.3, "stop", {"y": -0.8, "lean": -22, "bend": -6, "nod": 6, **see})], back=None, start=0.0)
    A.travel(0.0, L.at(0, 0, 9.0)[::2], 0.80, "sprint", ready=False)
    A.burn(0.8, 1.5, "blade", 1.0)
    _taut(s, L, A, B, 1.0, 1.3, hands, color, since=0.72, share=0.60, side=wide, n=4, thick=0.10, upright=True)
    _against(A, 1.0, 1.3, look=46 * L.toward(A))
    A.close(1.0, B, 5.6, 0.22)
    s.mark("press", 1.0, who=a.id, on=b.id, spot="throat", power=1.2, way="cut")
    s.mark("clash", 1.0, who=a.id, on=b.id, where=_held(s, B), power=2.0)
    B.go(1.0, 0.3, -1.6, ease="out")
    A.go(1.0, 0.3, 1.6, ease="out")
    A.mood("angry")
    A.mood("shout", 0.8)
    A.mood("angry", 1.6)
    B.mood("pain")
    B.mood("wide", 0.32)
    B.mood("angry", 0.72)
    B.mood("wide", 1.0)
    B.mood("pain", 1.5)
    s.light((0, 0.95), (2.3, 0.95))
    s.shake(1.0, 1.2)
    s.slow(1.0, 1.05, 0.25)
    # first she alone, then both from the side, near: two faces, and between them the burning edge and the threads that hold it
    L.cam((0, (4.6, 1.5, 9.8), (0, 2.6, 16.2), 40, -5), (0.66, (4.8, 2.0, 9.0), (0, 3.6, 16.0), 44, -5, "even"), (0.98, (9.4, 3.0, 9.0), (0, 3.7, 13.6), 46, -7, "in"), (1.10, (B, 10.4, 3.4, -3.4), (B, 0.0, 3.4, -2.7), 42, -5, "out"), (2.3, (B, 8.0, 3.4, -3.0), (B, 0.0, 3.6, -2.7), 40, -8, "even"))
    s.tune(0, 0)  # as it stands: both faces from the side, and the edge between them
    out.append(s)
    s = f.shot(1.3, "driven back")
    A, B = _pair(f, s, a, b, 6.0, stance=(None, "loose"))
    L = Lens(s, A, B)
    _burns(A, 0.0, 0.9)
    _taut(s, L, A, B, 0.0, 1.3, hands, color, cut=(0.30, 0.60, 0.92, None), share=0.60, side=wide, n=4, thick=0.10, upright=True)
    _against(A, 0.0, 1.3, landed=True, look=46 * L.toward(A))
    s.mark("press", 0.0, who=a.id, on=b.id, spot="throat", power=1.5, way="cut")
    held = {"y": -0.8, "lean": -20, "bend": -6, "nod": 6, **see}
    B.keys([(0.0, "stop", held), (0.27, "stop", {**held, "lean": -10, "bend": 4, "nod": 0, "y": -0.7}), (0.37, "hit", {**held, "lean": -26, "y": -1.0, "cock": 10}), (0.57, "stop", {**held, "lean": -14, "bend": 2, "nod": 2, "y": -0.85}), (0.67, "hit", {**held, "lean": -29, "bend": -9, "y": -1.15, "cock": -8}), (0.89, "stop", {**held, "lean": -18, "bend": 0, "y": -0.95}), (0.99, "hit", {**held, "lean": -33, "bend": -12, "nod": 12, "y": -1.3}), (1.3, "stop", {**held, "lean": -31, "bend": -10, "nod": 12, "y": -1.15})], back=None, start=0.0)
    for t in (0.30, 0.60, 0.92):  # a thread goes, and she gives way a step
        s.shake(t, 0.8)
    for X, k in ((A, 1), (B, -1)):
        X.go(0.0, 1.3, 11.0 * k, ease="even")
        X.steps(0.0, 1.3)
    for t in (0.06, 0.3, 0.54, 0.78, 1.02):  # the heels plough the ground
        s.mark("puff", t, where=(B, "right-foot" if near == "r" else "left-foot", (0, 0, 0)), power=1.1)
    A.mood("shout")
    B.mood("pain")
    B.mood("wide", 0.92)
    s.light((0, 0.95), (1.3, 0.95))
    z = float(L.along @ (np.array(B.at(0.0)) - L.p))
    L.cam((0, (6.6, 3.3, z - 8.0), (0, 3.4, z - 1.9), 42, 6), (1.3, (5.8, 2.6, z + 2.4), (0, 3.3, z + 8.4), 42, -5, "even"))  # from the side, a little slower than they are
    out.append(s)
    return out


def _against(A: Act, at: float, seconds: float, landed: bool = False, look: float = 0.0) -> None:
    """The body behind a blade that stands against something: low, all the weight behind it, in jolts. `look` = the face goes so far towards the camera."""
    t = at
    drive = {"y": -0.9, "lean": 26, "bend": 10, "nod": -4, "turn": 10, "twist": 26, "fwd": 0.3, "w_plane": 6, "w_angle": 34, "w_lag": 24, "w_reach": 1.3, "w_high": -0.1, "l_raise": 70, "l_out": -10, "l_elbow": 40}
    if not landed:
        A.keys([(t - 0.24, "stop", {"y": -0.8, "lean": 10, "bend": 0, "turn": -30, "twist": -44, "w_hold": 1, "w_plane": 10, "w_angle": 130, "w_lag": 50, "w_reach": 1.1, "w_high": 0.2, "l_raise": 60, "l_out": 10, "l_elbow": 50})], back=None)
    drive |= {"look": look, "w_plane": 80, "w_angle": 30, "w_lag": 40}  # across the threads, its point up beside the head of the other one
    n = max(1, round(seconds / 0.36))
    rows = [(t + (0.0 if landed else 0.03), "stop" if landed else "hit", drive)]
    for i in range(1, n + 1):
        k = 1 if i % 2 else -0.4
        rows.append((t + seconds * i / n, "flow" if i < n else "stop", {**drive, "lean": 26 + 8 * k, "y": -0.9 - 0.2 * k, "twist": 26 + 8 * k, "fwd": 0.3 + 0.25 * k}))
    A.keys(rows, back=None, **({"start": 0.0} if landed else {}))
    A.tremble(t, seconds, 1.2)


@beat("the end of somebody with powers: the last sweep closes one ring of fire round both, seen past the face of the one who was hit; the cut opens late, down on the knees and over, while the ring burns out; the other lets the blade sink, the fire on it dies, and breathes. a wins")
def last_loop(f: Fight, a, b) -> list[Shot]:
    """One take from the last thread to the last flake of ash. The cut, the moment in which nobody knows yet, the falling apart and the blood are one thing: with a cut
    between them the picture before and the picture after do not belong together."""
    s = f.shot(5.84, "and through")
    color, held_back = _color(f, b), len(f.shots) > 1 and f.shots[-2].name == "driven back"
    A, B = (s.put(a), s.put(b, stance="loose")) if held_back else _pair(f, s, a, b, 6.0, stance=(None, "loose"))
    L = Lens(s, A, B)
    out = L.toward(B)
    _burns(A, 0.0, 1.4)
    cut, opens, up = 0.94, 2.14, 3.84  # the blade is through; she knows; he gets up
    if held_back:  # the last thread goes, and the blade goes on right where it stood
        _taut(s, L, A, B, 0.0, 0.42, ((1.8, 6.4), (2.0, 2.2)), color, cut=0.42, share=0.60, n=1, thick=0.12, off=0.04, side=(-0.4, 0.5), upright=True)
        _against(A, 0.0, 0.42, landed=True, look=46 * L.toward(A))
        s.mark("press", 0.0, who=a.id, on=b.id, spot="throat", power=2.0, way="cut")
        A.tremble(0.0, 0.42, 1.8)
        B.tremble(0.0, 0.42, 2.0)
        lean = {"y": -0.8, "lean": -20, "bend": -6, "nod": 6, "look": 12 * out, "cock": -8 * out}
        B.keys([(0.0, "stop", {**lean, "lean": -30, "bend": -10, "nod": 12, "y": -1.1}), (0.41, "stop", {**lean, "lean": -32, "bend": -11, "nod": 12, "y": -1.2})], back=None, start=0.0)
    else:
        A.keys([(0.0, "stop", {"y": -0.8, "lean": 14, "bend": 8, "turn": -34, "twist": -40, **({"w_hold": 1, "w_plane": 10, "w_angle": 128, "w_lag": 50, "w_reach": 1.1, "w_high": 0.0} if A.weapon else arm("back", "right", out=50))}), (0.36, "stop", {"y": -1.3, "lean": 22, "bend": 12, "turn": -40, "twist": -46})], back=None, start=0.0)
        B.keys([(0.0, "stop", {"y": -0.5, "lean": 4, "bend": 8}), (0.40, "stop", {"y": -0.5, "lean": -4, "bend": 2})], back=None, start=0.0)
    # past her on the far side, and the camera looks along his road, so that both are seen beside each other: his edge goes round and through her, and her face is there
    flat = {"y": -1.45, "lean": 26, "bend": 12, "nod": -8, "turn": 14, "twist": 34, "l_raise": -30, "l_out": 50, "l_elbow": 20, **({"w_hold": 1, "w_plane": 8, "w_angle": -100, "w_lag": -8, "w_reach": 1.45, "w_high": -0.35} if A.weapon else {"r_raise": 60, "r_out": 80, "r_elbow": 6})}
    w = lambda x: {"w_angle": x} if A.weapon else {}
    level = {**flat, "y": -0.95, "lean": 20, **({"w_high": 0.35} if A.weapon else {})}  # through the middle of the body, and then he sinks
    coil = {"y": -1.3, "lean": 16, "bend": 8, "nod": -8, "turn": -34, "twist": -46, "look": 0, "l_raise": 70, "l_out": 6, "l_elbow": 40, **({"w_hold": 1, "w_plane": 0, "w_angle": 128, "w_lag": 20, "w_reach": 1.15, "w_high": -0.1} if A.weapon else arm("back", "right", out=50))}  # the thread is gone: the whole body goes back once and loads
    A.go(0.42, 0.24, -1.5, ease="out")
    B.go(0.42, 0.24, -1.2, ease="out")
    A.firm.append((0.74, 5.84))
    A.keys([(0.60, "stop", coil), (0.75, "stop", {**coil, "y": -1.5, "twist": -54}), (0.82, "hit", {**level, "turn": -6, "twist": -20, **w(60)}), (0.89, "flow", {**level, "turn": 0, "twist": 6, **w(-10)}), (0.98, "hit", {**level, **w(-92)}), (1.14, "flow", {**flat, **w(-112)}), (1.94, "stop", {**flat, "y": -1.6, "lean": 30, **w(-114)}), (up - 0.35, "stop", {**flat, "y": -1.55, "lean": 29, **w(-113)}),
            (up + 0.75, "flow", {**flat, "y": -0.6, "lean": 12, "bend": 8, "turn": 6, "twist": 8, "nod": 8, "l_raise": 0, "l_out": 20, **({"w_angle": -80, "w_high": -0.5, "w_reach": 1.2} if A.weapon else {"r_raise": 6, "r_out": 16})}), (5.84, "stop", {**flat, "y": -0.35, "lean": 8, "bend": 12, "turn": 0, "twist": 0, "nod": 22, "l_raise": 4, "l_out": 14, "l_elbow": 16, **({"w_hold": 1, "w_plane": 60, "w_angle": -74, "w_lag": 34, "w_high": -0.6, "w_reach": 1.3} if A.weapon else {"r_raise": 4, "r_out": 14, "r_elbow": 16})})], back=None)
    A.go(0.62, 0.20, 0.0, right=-3.0 * out, ease="smooth")  # beside her before he is level with her, or their bodies push each other away
    A.go(0.67, 0.36, 13.7, ease="even")
    A.go(1.08, 0.34, 1.8, right=5.4 * out, ease="out")  # and round behind them, to be seen again beside them
    for side, t, x, z, lift in (("left", 0.76, -0.6, 1.4, 0.4), ("right", 0.90, 0.6, 1.4, 0.4), ("left", 1.04, -0.7, 2.0, 0.3), ("right", 1.14, 0.8, -1.8, 0.1)):
        A.foot(side, t, 0.14, f.spot(x, z), lift)
    A.foot("right", up + 0.2, 0.34, f.spot(0.6, -0.3), 0.14)
    A.foot("left", up + 0.6, 0.30, f.spot(-0.6, 0.4), 0.12)
    # she is through before she knows: only her hair and her sleeves move, then the line opens
    hang = {"l_raise": 6, "r_raise": 6, "l_out": 20, "r_out": 20, "l_elbow": 12, "r_elbow": 12}
    B.keys([(0.58, "stop", {"y": -0.6, "lean": -14, "bend": 2, "nod": -2, "look": 0, "cock": 0, "l_raise": 30, "r_raise": 30, "l_out": 62, "r_out": 62, "l_elbow": 20, "r_elbow": 20}), (0.86, "snap", {"y": -0.5, "lean": -8, "bend": -4, "nod": 0, "look": 0, "cock": 0, **hang}), (0.96, "hit", {"y": -0.55, "lean": -16, "bend": -18, "nod": -22, "twist": 22 * out, **hang, "l_out": 58, "r_out": 58, "l_raise": -20, "r_raise": -20}), (1.12, "flow", {"y": -0.45, "lean": -8, "bend": -12, "nod": -14, "twist": 8 * out, **hang, "l_out": 40, "r_out": 40}), (1.39, "stop", {"y": -0.35, "lean": -1, "bend": -5, "nod": -4, "twist": 0, **hang}), (opens, "stop", {"y": -0.35, "lean": 0, "bend": -3, "nod": 10, "twist": 0, **hang})], back=None)
    B.mood("angry")
    B.mood("wide", 0.44)
    if f.blood:
        B.split(cut, opens=opens - cut, by=A if A.weapon else None, power=1.7)
    else:
        s.mark("wound", cut + 0.1, who=a.id, on=b.id, where=(B, "chest", (0, 0.1, 0)), power=1.6, burning=1.2)
    A.mood("shout")
    A.mood("focus", 1.34)
    for t, what in ((4.09, "left-foot"), (4.19, "right-hand"), (4.29, "right-foot"), (4.39, "left-hand")):  # the fire runs up on what lies there
        B.burn(t, 4.79 - t, what, 0.8)
    B.ashes(4.29, 1.15)
    s.mark("cut", 0.78, who=a.id, on=b.id, power=2.0, way="across")
    s.mark("hit", cut, who=a.id, on=b.id, spot="chest", power=2.0, way="cut" if A.weapon else "hook")
    s.mark("sever", cut, who=a.id, on=b.id, where=(B, "chest"), power=2.0, burning=1.5, way=(1.0, 0.10, 0.0))
    s.light((0, 0.9), (0.70, 0.75), (0.84, 1.1), (1.84, 1.0), (5.84, 0.95))
    s.slow(0.78, 0.86, 0.6)
    s.slow(0.86, cut + 0.03, 0.22)  # the edge goes through before their eyes
    s.shake(cut, 1.5)
    s.shake(opens + 0.75, 0.5)
    # it stands still while he goes through, swings round to her face while nothing happens yet, watches both halves come down, and goes on over them to him
    z = float(L.along @ (np.array(B.at(0.0)) - L.p))
    L.cam((0, (9.0, 2.4, z - 7.6), (0, 3.4, z - 3.4), 40, -8), (0.62, (5.6, 2.2, z - 13.0), (-0.9, 3.2, z - 2.6), 44, -3, "even"), (0.94, (2.6, 2.3, z - 10.4), (-1.5, 3.0, z + 0.6), 46, 5, "even"), (1.14, (2.8, 2.5, z - 9.6), (-1.0, 3.0, z + 0.8), 45, 4, "even"),
          (1.94, (5.6, 3.7, z - 7.0), (0.1, 3.0, z + 0.4), 42, 1, "glide"), (2.64, (4.4, 4.1, z - 7.4), (0.0, 2.5, z + 0.4), 42, 0, "glide"), (3.64, (2.2, 5.0, z - 7.4), (0.0, 1.5, z + 1.0), 42, 0, "glide"), (4.94, (1.6, 5.6, z - 8.0), (0.0, 1.3, z + 1.8), 44, 0, "glide"), (5.84, (0.4, 4.4, z - 4.6), (0.3, 2.7, z + 5.4), 40, 0, "even"))  # what burns stays in the picture until it is gone, then the camera goes up to him
    s.tune(0, 0)
    s2 = f.shot(2.4, "looks up")
    A = s2.put(a, stance="crouch")
    a.alight = None
    f.embers = False
    what = "blade" if A.weapon else "right-hand"
    for t, T, k in ((0.0, 0.42, 0.7), (0.42, 0.34, 0.45), (0.76, 0.34, 0.26), (1.10, 0.30, 0.12)):  # it dies down, step by step
        A.burn(t, T, what, k)
    L = Lens(s2, A)
    low = {"w_hold": 1, "w_plane": 80, "w_lag": 34, "w_reach": 1.3, "w_high": -0.6} if A.weapon else {}
    A.keys([(0.0, "stop", {"y": -0.35, "lean": 8, "bend": 12, "nod": 22, **low, "w_angle": -74, "l_raise": 4, "l_out": 14, "l_elbow": 16}), (0.9, "stop", {"y": -0.45, "lean": 10, "bend": 14, "nod": 16, **low, "w_angle": -74, "l_raise": 4, "l_out": 14, "l_elbow": 16}), (1.40, "stop", {"y": -0.18, "lean": -4, "bend": -12, "nod": -20, "look": 8, **low, "w_angle": -76, "l_raise": 2, "l_out": 20, "l_elbow": 14}), (2.0, "stop", {"y": -0.42, "lean": 6, "bend": 6, "nod": -26, "look": 12, **low, "w_angle": -76, "l_raise": 2, "l_out": 12, "l_elbow": 12})], back=None, start=0.0)
    if not A.weapon:
        A.keys([(0.0, "stop", {"r_raise": 4, "r_out": 14, "r_elbow": 16}), (2.4, "stop", {"r_raise": 2, "r_out": 12, "r_elbow": 12})], back=None)
    A.mood("focus")
    A.mood("weary", 1.05)
    s2.mark("steam", 1.45, where=(A, "face", (0.25 * L.k, -0.34, 0.7)), power=0.6)
    s2.light((0, 1), (1.8, 1), (2.35, 0))
    s2.film(0, "waist", angle=-32 * L.k, high=1, fov=36, roll=3 * L.k, fill=0.90).film(2.4, "close", high=-3, fov=33, roll=5 * L.k, fill=0.95)
    return f.shots[-2:]
