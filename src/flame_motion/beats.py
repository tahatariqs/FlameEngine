"""Finished pieces of a fight. `f.flurry(a, b)` adds one, two or three shots that belong together: what both do, how the camera sees it, where time
slows down, and what the effects and the sound have to answer. Everybody goes on where the piece before left them, and the camera stays on one side of
the two, so that nobody seems to swap places. Put a dozen of them after each other and it is a fight; put shots of your own between them and it is yours.
"""
from __future__ import annotations

import inspect
import math

import numpy as np

from flame.core import FlameError

from .fight import Act, Fight, Shot, heading
from .kit import WEAPONS, _pick, arm

BEATS: dict[str, tuple] = {}


def beat(about: str):
    def keep(fn):
        BEATS[fn.__name__] = (about, fn)
        fn.__doc__ = about + ("\n\n" + fn.__doc__ if fn.__doc__ else "")
        setattr(Fight, fn.__name__, fn)
        return fn
    return keep


def signature(name: str) -> str:
    ps = list(inspect.signature(BEATS[name][1]).parameters.values())[1:]
    return f"f.{name}(" + ", ".join(p.name if p.default is p.empty else f"{p.name}={p.default!r}" for p in ps) + ")"


class Lens:
    """Places as the two of them have them: (to the side the camera is on, up, along the way from the first to the second), in studs from the first."""

    def __init__(self, s: Shot, a: Act, b: Act | None = None):
        self.s, self.a, self.b = s, a, b
        f = s.fight
        p = np.array(a.at(0.0))
        if b is None:
            y = math.radians(a.faces(0.0))
            along = np.array([-math.sin(y), math.cos(y)])
        else:
            d = np.array(b.at(0.0)) - p
            along = d / (float(np.hypot(*d)) or 1.0)
        self.p, self.along = p, along
        right = np.array([f.way[1], -f.way[0]])
        if f.side is None:
            f.side = 1
        self.side = right * f.side  # one side of the place for the whole fight, whoever strikes
        self.k = f.side * (1 if along @ f.way >= 0 else -1)

    def at(self, side: float, up: float, along: float) -> tuple[float, float, float]:
        q = self.p + self.side * side + self.along * along
        return float(q[0]), float(up), float(q[1])

    def on(self, who: Act, side: float, up: float, along: float) -> tuple:
        """A place that goes along with somebody; `along` still counts from the first towards the second."""
        q = self.side * side + self.along * along
        y = math.radians(who.faces(0.0))
        return who, (float(q @ np.array([math.cos(y), math.sin(y)])), float(up), float(q @ np.array([-math.sin(y), math.cos(y)])))

    def cam(self, *keys) -> Shot:
        """(seconds, eye, looks at, field of view, roll, how): places as (side, up, along), (who, side, up, along) to go with somebody, or
        (who, "face") for where a part of somebody is at that second. A roll leans the
        picture towards the second one."""
        for t, eye, at, *more in keys:
            fov, roll, how = (*more, None, None, None)[:3]
            put = lambda v: (v if isinstance(v[1], str) else self.on(*v)) if isinstance(v[0], Act) else self.at(*v)
            self.s.cam((t, put(eye), put(at), fov, None if roll is None else roll * self.k, how))
        return self.s

    def track(self, t0: float, t1: float, lead=(0.0, 0.0), high=(3.0, 3.0), fov: float = 46, roll=(0.0, 0.0), every: float = 0.14, **k) -> Shot:
        """`both` again and again between two times, so that nobody leaves the picture however fast they are: lead, high and roll go from one value to the other."""
        n = max(1, round((t1 - t0) / every))
        mix = lambda p, i: p[0] + (p[1] - p[0]) * i / n
        for i in range(n + 1):
            self.both(t0 + (t1 - t0) * i / n, mix(lead, i), mix(high, i), fov, mix(roll, i), "even" if i else "smooth", **k)
        return self.s

    def both(self, t: float, lead=0.0, high: float = 4.0, fov: float = 46, roll: float = 0.0, how: str = "smooth", size: str = "full", fill: float = 1.0, who=None, shift=(0, 0, 0)) -> Shot:
        """The picture that holds everybody (or `who`) at a time, from the camera's side. lead = degrees towards the second one, so that the first one's
        face is seen; less than nothing looks past the first one's back; (-30, 40) takes the best between the two."""
        angle = tuple(-self.k * (90 - x) for x in lead) if isinstance(lead, tuple) else -self.k * (90 - lead)
        return self.s.film(t, size, who=who or tuple(x for x in (self.a, self.b) if x), angle=angle, high=high, fov=fov, roll=roll * self.k, how=how, fill=fill, shift=shift)

    def toward(self, who: Act) -> int:
        """What to multiply a turn or a look with, so that somebody turns to the camera: positive counts to the left."""
        y = math.radians(who.faces(0.0))
        return 1 if np.array([-math.cos(y), -math.sin(y)]) @ self.side > 0 else -1


def _pair(f: Fight, s: Shot, a, b, gap: float | None = None, **k) -> tuple[Act, Act]:
    """Both where the last shot left them, face to face. A cut may cheat: with `gap` they stand that far apart, on the line they were on."""
    if a.last is None and b.last is None:
        g = gap or 14.0
        pa, pb = np.array(f.middle, float) - f.way * g / 2, np.array(f.middle, float) + f.way * g / 2
    else:
        pa, pb = (np.array(x.last.at(x.last.shot.seconds)) if x.last else None for x in (a, b))
        if pa is None or pb is None:
            g, one = gap or 8.0, pa if pa is not None else pb
            pa, pb = (one, one + f.way * g) if pb is None else (one - f.way * g, one)
        d = pb - pa
        far = float(np.hypot(*d))
        u = d / far if far > 0.8 else f.way
        if abs(u @ f.way) < 0.94:  # the cut brings them back onto the way the place has
            u = f.way * (1 if u @ f.way >= 0 else -1)
        g = gap or max(3.2, far)
        mid = (pa + pb) / 2
        side = np.array([f.way[1], -f.way[0]])
        m0 = np.array(f.middle, float)
        off = float((mid - m0) @ side)
        mid = mid - side * (off - max(-1.0, min(1.0, off)))  # and near its middle
        if f.length:
            run = float((mid - m0) @ f.way)
            lim = max(0.0, f.length / 2 - g / 2 - 3)
            mid = mid + f.way * (max(-lim, min(lim, run)) - run)
        pa, pb = mid - u * g / 2, mid + u * g / 2
    f.way_now = pb - pa
    ka, kb = ({q: v[i] for q, v in k.items() if v[i] is not None} for i in (0, 1))
    return s.put(a, tuple(pa), heading(pa, pb), **ka), s.put(b, tuple(pb), heading(pb, pa), **kb)


def _ready(who, weapon=None) -> str | None:
    """The stance of somebody who fights: that of the weapon, or fists."""
    w = who.last.weapon if who.last else who.weapon
    return None if w else ("fight" if who.stance in ("relaxed", "proud") else who.stance)


def _armed(who) -> str | None:
    return who.last.weapon if who.last else who.weapon


def _hit(s: Shot, a: Act, b: Act, t: float, way: str, answer: str, hand: str = "right", power: float = 1.0, step: float = 0.2, **k) -> None:
    """A blow with whatever the first one has: a fist or a foot, or the blade."""
    if a.weapon:
        cuts = {"straight": "stab", "hook": "across", "uppercut": "up", "hammer": "over", "gut": "stab", "round": "across", "spin": "back", "jab": "down", "low": "back"}
        dodge = {"slap": "side", "cross": "back", "slip": "side", "lean": "back", "miss": "back"}
        s.cut(a, b, t, cuts.get(way, "down"), dodge.get(answer, answer), power=power, step=step)
    else:
        s.trade(a, b, t, way, answer, hand, power=power, step=step, **k)


# --- before the first blow ------------------------------------------------------------------------------------------------------


@beat("two who will fight see each other: the wide picture past the one, both pairs of eyes, a foot that digs in")
def standoff(f: Fight, a, b, gap: float = 17.0, long: float = 1.0) -> list[Shot]:
    s = f.shot(1.9 * long, "standoff")
    A, B = _pair(f, s, a, b, gap, stance=("relaxed" if not _armed(a) else None, "relaxed" if not _armed(b) else None))
    A.keys([(0.0, "stop", {"bend": -4, "nod": 4}), (s.seconds, "stop", {"bend": 5, "nod": -3, "lean": 2})], back=None)
    L = Lens(s, A, B)
    L.cam((0, (4.6, 0.9, -7.6), (1.3, 3.5, 4.0), 44, -5), (s.seconds, (4.2, 1.1, -5.4), (1.3, 3.5, 6.0), 42, -3, "even"))
    A.mood("calm")
    B.mood("calm")
    out = [s]
    for i, (who, other, face, then) in enumerate(((b, a, "calm", "grin"), (a, b, "calm", "focus"))):
        s = f.shot(0.8 * long, "eyes")
        P, Q = _pair(f, s, a, b, gap)
        me = Q if who is b else P
        me.mood(face)
        me.mood(then, 0.42)
        me.keys([(0.0, "stop", {"nod": 14, "look": 0}), (0.42, "stop", {"nod": 12}), (0.54, "snap", {"nod": -5}), (0.8 * long, "stop", {"nod": -6})], back=None)
        k = 1 if me is Q else -1
        L = Lens(s, P, Q)
        n = 0.0 if me is P else gap
        L.cam((0, (1.0, 4.75, n - 4.4 * k), (0.05, 4.35, n), 30, 5 * k), (0.8 * long, (0.7, 4.65, n - 3.7 * k), (0.05, 4.4, n), 27, 3 * k, "even"))
        out.append(s)
    s = f.shot(0.6, "the first step")
    A, B = _pair(f, s, a, b, gap, stance=(_ready(a), None))
    A.stance(0.0, _ready(a) or A._stance_at(0), 0.05)
    A.foot("right", 0.08, 0.2, f.spot(0.75, -1.5, yaw=-40), 0.12)
    A.dash(0.46, 9.0, 0.3)
    s.mark("step", 0.28, who=a.id, side="right", power=1.0)
    L = Lens(s, A, B)
    L.cam((0, (3.0, 0.7, -4.0), (0.0, 0.9, -0.6), 44, 6), (0.44, (2.7, 0.6, -3.7), (0.0, 1.0, -0.6), 42, 7), (0.6, (2.7, 0.6, -3.7), (0.0, 1.4, 1.0), 52, 7))
    return out + [s]


@beat("one of them runs at the other, the camera races along, and the first blow meets crossed arms and drives them back over the floor")
def rush(f: Fight, a, b, way: str = "straight", gap: float = 24.0) -> list[Shot]:
    s = f.shot(1.0, "rush")
    A, B = _pair(f, s, a, b, gap, stance=(_ready(a), _ready(b)))
    A.travel(0.0, tuple(np.array(A.at(0)) + (np.array(B.at(0)) - np.array(A.at(0))) * (1 - 5.5 / gap)), 1.0, "sprint", ready=False)
    A.mood("shout")
    B.mood("focus")
    L = Lens(s, A, B)
    L.cam((0, (A, 6.8, 1.3, 4.2), (A, 0, 3.0, 1.4), 52, -7), (1.0, (A, 5.6, 1.7, 4.9), (A, 0, 3.2, 1.6), 58, -10, "even"))
    s2 = f.shot(1.15, "first blow")
    A, B = _pair(f, s2, a, b, 6.6, stance=(_ready(a), _ready(b)))
    _hit(s2, A, B, 0.29, way, "cross" if not A.weapon else "back", power=1.7, step=0.26)
    if not A.weapon:
        B.skid(0.42, back=5.0, seconds=0.5)
    A.mood("shout")
    B.mood("focus")
    B.mood("angry", 0.5)
    L = Lens(s2, A, B)
    L.cam((0, (5.6, 1.8, 7.6), (0, 3.4, 2.6), 50, 6), (0.29, (5.2, 2.0, 8.0), (0, 3.5, 4.6), 46, 6), (1.15, (6.4, 1.7, 9.6), (0.2, 2.8, 7.6), 52, 3, "out"))
    s2.tune(26, 6)
    return [s, s2]


# --- blow for blow --------------------------------------------------------------------------------------------------------------


@beat("a quick exchange: blows and answers without a pause while the camera swings round them, and the last one lands. blows = how many")
def flurry(f: Fight, a, b, blows: int = 7, every: float = 0.24, turnabout: bool = True) -> list[Shot]:
    n = max(3, blows)
    T = 0.42 + every * (n - 1) + 0.95
    s = f.shot(T, "exchange")
    A, B = _pair(f, s, a, b, 5.8, stance=(_ready(a), _ready(b)))
    ways = [("straight", "slap", "right"), ("hook", "cross", "left"), ("straight", "slap", "right"), ("gut", "slap", "left"), ("hook", "duck", "right"), ("straight", "slap", "left"), ("round", "cross", "right"), ("jab", "slap", "left")]
    P, Q, t = A, B, 0.42
    for i in range(n - 1):
        way, answer, hand = ways[i % len(ways)]
        if turnabout and i in (n // 2, n - 2):  # now the other one strikes
            P, Q, t = Q, P, t + 0.1
        _hit(s, P, Q, t, way, answer, hand, power=0.75, step=0.16)
        t += every + (0.16 if answer == "duck" else 0.0)
    if t > T - 0.9:
        s.seconds = round((t + 0.95) * 24) / 24
        A.asked = B.asked = s.seconds
    last = t + 0.08
    _hit(s, P, Q, last, "hook", "take", "right", power=1.5, step=0.2)
    s.shake(last, 0.7)
    A.mood("angry")
    B.mood("angry")
    Q.mood("hurt", last)
    L = Lens(s, A, B)
    E = s.seconds
    L.cam((0, (7.0, 2.2, -1.6), (0, 3.3, 2.6), 50, -6), (E * 0.45, (6.6, 3.2, 3.4), (0, 3.4, 2.9), 47, 0, "glide"), (last, (5.2, 2.0, 6.8), (0, 3.6, 3.0), 46, 7, "glide"), (E, (4.8, 1.9, 7.6), (0, 3.4, 3.2), 44, 9, "glide"))
    return [s.tune(22, 7)]


@beat("a blow goes past the face by a hair, in slow motion, and the answer comes at full speed. a strikes, b slips it and strikes back")
def slip(f: Fight, a, b, answer: str = "uppercut", slow: float = 0.16) -> list[Shot]:
    s = f.shot(0.62, "past the nose")
    A, B = _pair(f, s, a, b, 5.4, stance=(_ready(a), _ready(b)))
    _hit(s, A, B, 0.34, "straight", "lean", power=1.0, step=0.18)
    B.mood("wide", 0.2)
    A.mood("angry")
    s.slow(0.27, 0.43, slow)
    s.mark("slow", 0.27)
    L = Lens(s, A, B)
    g = 4.2
    L.cam((0, (3.6, 4.0, g - 2.6), (B, "face"), 44, 4), (0.27, (3.2, 3.9, g - 1.8), (B, "face"), 42, 6), (0.43, (3.0, 3.9, g - 0.6), (B, "face"), 38, 11, "even"), (0.62, (3.6, 3.9, g - 1.4), (B, "face"), 44, 8))
    s.tune(24, 8)
    s2 = f.shot(1.05, "the answer")
    B, A = _pair(f, s2, b, a, 3.6, stance=(_ready(b), _ready(a)))
    _hit(s2, B, A, 0.25, answer, "take", power=1.7, step=0)
    B.mood("shout")
    A.mood("angry")
    A.mood("hurt", 0.25)
    s2.impact(0.27, 0.8)
    L = Lens(s2, B, A)
    L.cam((0, (5.0, 1.2, 0.4), (0, 3.2, 1.8), 50, 4), (0.25, (4.6, 1.0, 1.0), (0, 3.9, 2.4), 48, 8), (1.05, (5.2, 0.9, 1.6), (0, 4.0, 2.8), 50, 11, "out"))
    return [s, s2.tune(24, 5)]


@beat("one blow with everything behind it: the wind-up close, the hit, the flight with the camera beside it, and how it ends: into = floor, wall or feet")
def launch(f: Fight, a, b, into: str = "floor", far: float = 22.0, way: str = "straight") -> list[Shot]:
    _pick({"floor": 1, "wall": 1, "feet": 1}, into, "end of a flight")
    s = f.shot(0.72, "wind-up")
    A, B = _pair(f, s, a, b, 5.0, stance=(_ready(a), _ready(b)))
    wound = {"turn": -34, "twist": -26, "lean": -4, "y": -0.6, "r_raise": 14, "r_out": 64, "r_roll": 0, "r_elbow": 138, "l_raise": 40, "l_out": 20, "l_roll": 20, "l_elbow": 60, "nod": 8}
    if not A.weapon:
        A.keys([(0.0, "stop", {**wound, "twist": -14, "r_elbow": 110}), (0.3, "stop", wound), (0.7, "stop", {**wound, "turn": -44, "twist": -34, "lean": -8, "y": -0.8, "r_raise": 2, "r_elbow": 146})], back=None, start=0.0)
        A.tremble(0.25, 0.5, 0.6)
    A.mood("focus")
    A.mood("grin", 0.3)
    A.mood("shout", 0.64)
    s.mark("charge", 0.1, who=a.id, power=1.0)
    L = Lens(s, A, B)
    L.cam((0, (2.6, 3.2, 5.0), (0.1, 3.9, 0.0), 40, 5), (0.72, (1.9, 3.3, 3.9), (0.1, 4.0, 0.0), 36, 9, "in"))
    s.tune(34, 6)
    s2 = f.shot(0.6, "it lands")
    A, B = _pair(f, s2, a, b, 4.1, stance=(_ready(a), _ready(b)))
    t = 0.17
    if A.weapon:
        s2.cut(A, B, t, "across", "take", power=1.8, step=0)
    else:
        A.punch(t, "right", way, power=1.9)
        A.touch("right", t, (B, "chest" if way == "straight" else "chin"), hold=0.05, ease_in=0.08, stretch=0.6)
        s2.mark("hit", t, who=a.id, on=b.id, spot="chest", power=2.0, way=way)
    B.launched(t, back=far * 0.55, height=2.4, air=0.62, land="feet", power=1.9)
    B.mood("hurt")
    A.mood("shout")
    s2.impact(t + 0.02, 1.0)
    s2.slow(t + 0.05, t + 0.10, 0.2)
    L = Lens(s2, A, B)
    L.cam((0, (5.4, 1.6, -0.4), (0, 3.4, 2.6), 46, -7), (t, (5.0, 1.5, 0.6), (0, 3.4, 3.0), 44, -8), (0.6, (6.0, 1.7, 3.0), (0, 3.4, 8.0), 60, -4, "out"))
    s2.tune(24, 5)
    s3 = f.shot(0.84, "the flight")
    A, B = _pair(f, s3, a, b, 9.0, stance=(None, "crouch"))
    A.hide(0.0)
    c = Lens(s3, A, B).toward(B)
    B.keys([(0.0, "stop", {"y": 1.6, "lean": -30, "bend": 40, "nod": 24, "turn": 38 * c, "look": 24 * c, **arm("hip", out=46, elbow=26)}), (0.4, "flow", {"y": 1.9, "lean": -48, "bend": 32, "nod": 20, "turn": 46 * c, "look": 30 * c, "tilt": 10 * c, **arm("hang", out=58, elbow=34)}), (0.84, "stop", {"y": 1.2, "lean": -66, "bend": 22, "nod": 16, "turn": 52 * c, "look": 30 * c, "tilt": 18 * c, **arm("wide", out=66, elbow=24)})], back=None, start=0.0)
    for side, x, up in (("left", -0.5, 0.9), ("right", 0.55, 1.3)):
        B.foot(side, 0.0, 0.02, f.spot(x, 1.6 - 0.4 * (x > 0), up, pitch=10, air=True), 0.0)
        B.foot(side, 0.2, 0.6, f.spot(x * 1.2, 1.2 + 0.5 * (x > 0), up + 0.3 * (x < 0), pitch=-10, air=True), 0.0)
    B.go(0.0, 0.84, -far * 0.8, ease="even")
    B.mood("hurt")
    s3.mark("fly", 0.0, who=b.id, power=1.5)
    L = Lens(s3, A, B)
    L.cam((0, (B, 6.8, 3.4, -2.6), (B, 0, 4.7, 0.4), 56, 8), (0.84, (B, 5.8, 2.6, 3.0), (B, 0, 4.4, 0.2), 60, 12, "even"))
    return [s, s2, s3, crash(f, b, a, into)]


def crash(f: Fight, b, a, into: str = "floor") -> Shot:
    """How a flight ends. b is the one who flies."""
    s = f.shot(1.75 if into != "feet" else 1.3, "crash")
    B, A = _pair(f, s, b, a, 26.0, stance=(_ready(b), _ready(a)))
    A.hide(0.0)
    if into == "wall":
        far = B.wall_behind(0.0)
        if far is None or far > 60:
            into = "floor"
        elif abs(far - 9.0) > 0.3:  # the cut puts them where the wall is in reach
            p, u = np.array(B.at(0.0)), -Lens(s, B, A).along
            p = p + u * (far - 9.0)
            B, A = s.put(b, tuple(p), heading(p, p - u * 10)), s.put(a, tuple(p - u * 26.0), heading(p - u * 10, p))
            A.hide(0.0)
    L = Lens(s, B, A)
    B.mood("hurt")
    if into == "wall":
        B.launched(0.0, back=None, height=2.4, air=0.4, land="wall", power=1.9)
        s.mark("wall", 0.4, who=b.id, power=2.0)
        s.shake(0.4, 1.2, 0.6)
        s.slow(0.42, 0.52, 0.25)
        L.cam((0, (4.6, 1.2, 3.2), (0, 3.4, -4.0), 56, 6), (0.4, (4.0, 1.1, 0.4), (0, 3.6, -8.2), 52, 6, "even"), (1.75, (3.2, 1.0, -1.4), (0, 2.8, -8.4), 48, 4, "out"))
    elif into == "floor":
        B.launched(0.0, back=10, height=1.7, air=0.36, land="back", power=1.9)
        s.mark("slam", 0.36, who=b.id, on=b.id, power=1.7)
        s.shake(0.36, 1.0, 0.5)
        L.cam((0, (5.4, 1.0, 0.0), (0, 2.8, -4.0), 56, 6), (0.36, (5.0, 0.8, -7.4), (0, 1.6, -10.0), 52, 7, "even"), (1.75, (4.6, 1.0, -9.6), (0, 1.0, -11.4), 46, 5, "out"))
    else:
        B.keys([(0.0, "stop", {"y": 1.4, "lean": -20, "bend": 24, **arm("wide", out=60, elbow=30)}), (0.2, "flow", {"y": -0.4, "lean": 24, "bend": 20, **arm("back", out=50)})], back=None, start=0.0)
        B.skid(0.22, back=9, seconds=0.8, down=True)
        B.mood("angry", 0.6)
        L.cam((0, (B, 5.6, 1.4, 3.4), (B, 0, 2.6, -0.4), 52, 7), (1.3, (B, 4.0, 1.2, 4.0), (B, 0, 2.6, 0.2), 44, 4, "even"))
    return s


@beat("a flying kick out of a run: the take-off low, the flight along the camera, and the blow that crossed arms can only half stop")
def leap(f: Fight, a, b, stopped: bool = True) -> list[Shot]:
    s = f.shot(0.62, "take-off")
    A, B = _pair(f, s, a, b, 24.0, stance=(_ready(a), _ready(b)))
    p, q = np.array(A.at(0)), np.array(B.at(0))
    A.travel(0.0, tuple(p + (q - p) * 0.3), 0.46, "sprint", ready=False)
    A.keys([(0.44, "stop", {"y": -1.0, "lean": 30, "bend": 18, **arm("back")}), (0.62, "flow", {"y": 0.9, "lean": 10, "bend": -6, "nod": -8, **arm("wide", out=60, elbow=20)})], back=None, start=0.38)
    A.mood("shout")
    L = Lens(s, A, B)
    L.cam((0, (3.4, 0.6, 9.0), (0, 2.4, 3.0), 54, 6), (0.62, (2.4, 0.6, 10.6), (0, 4.0, 7.6), 58, 10, "even"))
    s2 = f.shot(1.35, "flying kick")
    A, B = _pair(f, s2, a, b, 13.6, stance=(_ready(a), _ready(b)))
    t = 0.5
    A.fly_kick(t, "right", forward=9.8, height=1.7, power=1.7, air=0.44)
    if stopped:
        A.touch("right-foot", t, (B, "left-forearm"), hold=0.05, ease_in=0.08, ease_out=0.1, gap=0.6, assist=0.4)
        B.guard(t, power=1.4, hold=0.02)
        B.skid(t + 0.12, back=8.0, seconds=0.5)
        s2.mark("blocked", t, who=a.id, on=b.id, power=1.8, way="kick")
    else:
        A.touch("right-foot", t, (B, "chest"), hold=0.05, ease_in=0.08, ease_out=0.1, gap=0.5, assist=0.4)
        B.launched(t, back=11, height=2.0, air=0.55, land="feet", power=1.8)
        s2.mark("hit", t, who=a.id, on=b.id, spot="chest", power=1.9, way="kick")
        B.mood("hurt", t)
    s2.slow(t - 0.16, t - 0.04, 0.3)
    A.mood("shout")
    B.mood("focus") if stopped else None
    L = Lens(s2, A, B)
    L.track(0, 1.35, (0, 16), (-4, 0), 49, (-6, 4), fill=0.92)
    return [s, s2]


@beat("after somebody who has been struck away: the first one overtakes them and drives them into the floor from above, which breaks")
def chase(f: Fight, a, b) -> list[Shot]:
    s = f.shot(0.75, "overtaken")
    B, A = _pair(f, s, b, a, 9.0, stance=(None, _ready(a)))
    p, q = np.array(B.at(0)), np.array(A.at(0))
    u = (p - q) / float(np.hypot(*(p - q)))
    c = Lens(s, A, B).toward(B)
    B.keys([(0.0, "stop", {"y": 1.5, "lean": -40, "bend": 34, "nod": 22, "turn": 40 * c, "look": 24 * c, **arm("hip", out=50, elbow=26)}), (0.75, "flow", {"y": 1.8, "lean": -66, "bend": 22, "nod": 14, "turn": 50 * c, "look": 30 * c, **arm("wide", out=64, elbow=24)})], back=None, start=0.0)
    for side, x, up in (("left", -0.5, 0.9), ("right", 0.55, 1.3)):
        B.foot(side, 0.0, 0.02, f.spot(x, 1.5, up, pitch=10, air=True), 0.0)
    B.go(0.0, 0.75, -15.0, ease="even")
    A.travel(0.0, tuple(q + u * 27.0), 0.75, "sprint", ready=False)
    A.go(0.0, 0.7, 0.0, 1.9, ease="even")
    A.mood("grin")
    B.mood("hurt")
    L = Lens(s, A, B)
    L.cam((0, (B, 6.6, 2.0, 5.0), (B, 0, 3.8, -1.5), 60, 8), (0.75, (B, 5.6, 1.8, 6.0), (B, 0, 3.8, 1.0), 64, 11, "even"))
    s2 = f.shot(2.1, "from above")
    A, B = _pair(f, s2, a, b, 5.0, stance=(_ready(a), None))
    t = 1.15
    A.slam(t, height=6.5, forward=3.4, way="weapon" if A.weapon else "both", power=1.9)
    B.keys([(0.0, "stop", {"y": 1.6, "lean": -76, "bend": 10, **arm("wide", out=64, elbow=24)}), (t - 0.02, "flow", {"y": 0.2, "lean": -88, "bend": 6, **arm("wide", out=70, elbow=30)}), (t + 0.06, "hit", {"y": -2.6, "lean": -90, "bend": 12, "nod": -10, **arm("wide", out=80, elbow=20)}),
            (t + 0.2, "flow", {"y": -2.1, "lean": -88, "bend": 24, "nod": 10, **arm("up", out=40, elbow=40)}), (t + 0.42, "hit", {"y": -2.6, "lean": -90, "bend": -3, "nod": -60, **arm("wide", out=70, elbow=26)}), (2.1, "stop", {"y": -2.6, "lean": -90, "bend": -3, "nod": -66, **arm("wide", out=68, elbow=26)})], back=None, start=0.0)
    B.stays = True
    for side, x in (("left", -0.5), ("right", 0.55)):
        B.foot(side, 0.0, 0.02, f.spot(x, 0.6, 0.6, pitch=10, air=True), 0.0)
        B.foot(side, t + 0.06, 0.14, f.spot(x * 1.3, 0.0, 0.5, pitch=-40, air=True), 0.0)
        B.foot(side, t + 0.26, 0.16, f.spot(x * 1.3, 0.0, 0.1, pitch=-40, air=True), 0.0)
    B.hide(0.0, t - 0.34)
    s2.mark("slam", t, who=a.id, on=b.id, power=2.1)
    s2.impact(t + 0.02, 1.0)
    s2.shake(t, 1.6, 0.7)
    s2.slow(t - 0.30, t - 0.19, 0.22)
    A.mood("shout")
    B.mood("hurt")
    L = Lens(s2, A, B)
    L.cam((0, (5.8, 0.9, 7.0), (0, 5.6, 2.6), 58, 6), (t - 0.36, (6.2, 0.8, 5.6), (0, 6.6, 3.6), 62, 9, "even"), (t - 0.19, (6.6, 0.9, 3.0), (0, 5.4, 4.2), 66, 9, "even"))
    L.both(t, 6, 3, 52, 4, "in")
    L.both(2.1, 24, 7, 48, 2, "out")
    return [s, s2]


# --- with something in the hand -------------------------------------------------------------------------------------------------


@beat("somebody brings out a weapon: it grows out of the hand close to the camera, turns once or twice and stops at the other's face")
def arms(f: Fight, a, b, weapon: str = "spear") -> list[Shot]:
    _pick(WEAPONS, weapon, "weapon")
    s = f.shot(1.0, "steel")
    A, B = _pair(f, s, a, b, 12.0, weapon=(weapon, _armed(b)), stance=(None, _ready(b)))
    A.wield(None, -1)
    A.keys([(0.0, "stop", {"w_hold": 0, "r_raise": 24, "r_out": 30, "r_elbow": 40, "nod": 14, "lean": 6}), (0.34, "stop", {"w_hold": 0, "r_raise": 40, "r_out": 60, "r_elbow": 30, "nod": 12, "lean": 8}), (0.46, "snap", {"w_hold": 0, "r_raise": 62, "r_out": 66, "r_elbow": 8, "nod": -4, "lean": 0, "twist": -16}), (1.0, "stop", {"w_hold": 0, "r_raise": 58, "r_out": 64, "r_elbow": 10, "nod": -6, "lean": 0, "twist": -18})], back=None, start=0.0)
    A.wield(weapon, 0.36)
    A.unfold(0.38, 0.18, 0.14)
    s.mark("unfold", 0.38, who=a.id, power=1.0)
    A.mood("focus")
    A.mood("grin", 0.5)
    L = Lens(s, A, B)
    L.cam((0, (3.0, 2.6, 4.4), (A, "right-hand"), 34, 6), (0.34, (3.0, 2.7, 4.2), (A, "right-hand"), 32, 7), (0.52, (5.0, 1.8, 8.0), (0.4, 4.4, 0.4), 52, 4, "out"), (1.0, (4.6, 1.8, 7.4), (0.4, 4.3, 0.4), 50, 3, "even"))
    s.tune(40, 6)
    s2 = f.shot(1.25, "flourish")
    A, B = _pair(f, s2, a, b, 12.0, stance=(None, _ready(b)))
    A.twirl(0.08, 0.7, turns=2, way="side" if weapon in ("knife", "dagger") else "front")
    A.mood("grin")
    B.mood("focus")
    L = Lens(s2, A, B)
    L.cam((0, (5.4, 1.0, 8.6), (0, 4.4, 0.2), 56, -5), (0.8, (4.6, 1.1, 7.4), (0, 4.3, 0.2), 54, -2, "even"), (1.25, (3.2, 2.6, 6.6), (0.0, 3.6, 0.0), 42, 3))
    return [s, s2.tune(30, 6)]


@beat("cut after cut, and the other one gets out of the way of each: under it, over it, back, aside. a needs a weapon")
def assault(f: Fight, a, b, cuts: int = 4) -> list[Shot]:
    if not _armed(a):
        raise FlameError(f"{a.id} has nothing to cut with.", "no-weapon", fix=f'Call f.arms({a.id}, ...) before it, or make the fighter with weapon="sword".')
    plan = [("down", "side", 0.42), ("across", "duck", 0.46), ("back", "back", 0.40), ("across", "hop", 0.5), ("down", "side", 0.42), ("stab", "back", 0.4)]
    n = max(2, min(6, cuts))
    T = 0.4 + sum(plan[i][2] for i in range(n - 1)) + 0.75
    s = f.shot(T, "assault")
    A, B = _pair(f, s, a, b, 8.5, stance=(None, _ready(b)))
    t = 0.4
    for i in range(n):
        way, answer, wait = plan[i]
        s.cut(A, B, t, way, answer, power=1.0 + 0.1 * i, step=0.22)
        t += wait
    A.mood("angry")
    B.mood("focus")
    B.mood("wide", 0.4 + plan[0][2])
    B.mood("focus", 0.4 + plan[0][2] + 0.4)
    L = Lens(s, A, B)
    L.track(0, T, (-14, 20), (-2, 3), 46, (6, -7), fill=0.9)
    return [s]


@beat("two weapons meet and lock: the faces across the steel, sparks, both shake, then the force throws both back. Both need a weapon")
def lock(f: Fight, a, b, seconds: float = 1.3) -> list[Shot]:
    for x in (a, b):
        if not _armed(x):
            raise FlameError(f"{x.id} holds no weapon for a lock.", "no-weapon", fix=f"Call f.arms({x.id}, ...) before it, or use f.grapple(a, b) for bare hands.")
    s = f.shot(0.42 + seconds, "blade on blade")
    A, B = _pair(f, s, a, b, 8.0)
    s.clash(A, B, 0.3, ("down", "down"), seconds=seconds, step=0.26, power=1.7)
    A.mood("shout")
    B.mood("angry")
    A.mood("angry", 0.7)
    s.impact(0.31, 0.7)
    L = Lens(s, A, B)
    g = 3.6
    L.cam((0, (7.0, 2.0, g - 3.4), (0, 3.3, g - 0.6), 52, -8), (0.3, (6.4, 2.0, g - 2.4), (0, 3.6, g - 0.4), 48, -8), (0.42 + seconds, (4.6, 3.2, g + 2.6), (0, 4.0, g - 0.3), 38, 8, "even"))
    s.tune(24, 6)
    s2 = f.shot(1.0, "thrown apart")
    A, B = _pair(f, s2, a, b, 6.4)
    for x in (A, B):
        x.skid(0.08, back=7.0, seconds=0.62)
        x.mood("angry")
    s2.mark("clash", 0.06, who=a.id, on=b.id, power=2.0)
    s2.shake(0.06, 1.0)
    L = Lens(s2, A, B)
    L.track(0, 1.0, (0, 0), (-3, 0), 46, (5, 2), fill=0.86)
    return [s, s2]


@beat("hand to hand: a blade or a fist held off a hand's breadth from the face, and then the one underneath throws the other over")
def grapple(f: Fight, a, b, seconds: float = 1.2) -> list[Shot]:
    if any(_armed(x) and max(p[1] for p in WEAPONS[_armed(x)][0]) > 1.4 for x in (a, b)):
        raise FlameError("A long weapon has no room in a grapple.", "too-long", fix="Take f.lock(a, b) when both hold one, or f.assault(a, b). A grapple is for bare hands and knives.")
    s = f.shot(seconds, "a hand's breadth")
    A, B = _pair(f, s, a, b, 4.0, stance=(None if _armed(a) else "fight", None if _armed(b) else "fight"))
    s.clinch(A, B, 0.0, seconds=seconds, power=1.3)
    A.mood("angry")
    B.mood("angry")
    L = Lens(s, A, B)
    L.both(0, (-46, 46), 9, 38, -6, size="waist", fill=0.9)
    s.film(seconds, "waist", high=11, fov=35, roll=-10 * L.k, how="even", fill=0.94)
    s2 = f.shot(1.3, "swept away")
    B, A = _pair(f, s2, b, a, 3.0, stance=(None, None))
    s2.trade(B, A, 0.3, "low", "miss", "right", power=1.2, step=0)
    A.knock_down(0.32, power=1.0, stay=1.5)
    s2.mark("hit", 0.3, who=b.id, on=a.id, spot="left-shin", power=1.4, way="low")
    A.mood("hurt", 0.3)
    B.mood("focus")
    L = Lens(s2, B, A)
    L.both(0, 10, -5, 46, 5)
    L.both(0.3, 16, -5, 46, 7)
    L.both(1.3, 28, 6, 44, 3, "out", fill=0.94)
    return [s, s2]


# --- the end of a round, and the end ---------------------------------------------------------------------------------------------


@beat("a breath between two storms: both a few steps apart, chests heaving, one wipes the mouth and grins")
def breath(f: Fight, a, b, gap: float = 13.0) -> list[Shot]:
    s = f.shot(1.7, "breath")
    A, B = _pair(f, s, a, b, gap, stance=(_ready(a), _ready(b)))
    for X, k in ((A, 0.0), (B, 0.12)):
        X.keys([(0.0, "stop", {"bend": 22, "nod": 16, "y": -0.5}), (0.45 + k, "flow", {"bend": 12, "nod": 4, "y": -0.36}), (0.95 + k, "flow", {"bend": 22, "nod": 14, "y": -0.5}), (1.5 + k, "flow", {"bend": 11, "nod": 0, "y": -0.32})], back=None, start=0.0)
        X.mood("angry")
    A.keys([(0.55, "flow", {"r_raise": 92, "r_out": -24, "r_roll": 20, "r_elbow": 118, "look": 8}), (0.8, "stop", {"r_raise": 92, "r_out": -2, "r_roll": 10, "r_elbow": 120, "look": -10}), (1.15, "snap", {"r_raise": 30, "r_out": 40, "r_elbow": 40, "look": 0})], back=0.3)
    A.mood("grin", 0.85)
    L = Lens(s, A, B)
    L.both(0, 38, 3, 40, -4)
    L.cam((1.7, (4.6, 3.0, 5.4), (A, "neck"), 38, -2, "smooth"))
    return [s]


@beat("both run at each other for the last time: feet, faces, the wide picture, and then only light")
def charge_in(f: Fight, a, b, gap: float = 46.0) -> list[Shot]:
    out = []
    for i, (x, y, seconds) in enumerate(((a, b, 0.62), (b, a, 0.62))):
        s = f.shot(seconds, "run")
        P, Q = _pair(f, s, a, b, gap - 10 * i, stance=(_ready(a), _ready(b)))
        me, to = (P, Q) if x is a else (Q, P)
        p, q = np.array(me.at(0)), np.array(to.at(0))
        me.travel(0.0, tuple(p + (q - p) / float(np.hypot(*(q - p))) * 15.0), seconds, "sprint", ready=False)
        me.mood("shout" if i else "angry")
        L = Lens(s, me, to)
        if i == 0:
            L.cam((0, (me, 3.4, 0.7, 3.6), (me, 0, 1.6, 0.4), 56, 8), (seconds, (me, 3.0, 1.4, 5.2), (me, 0, 3.0, 0.4), 54, 5, "even"))
        else:
            L.cam((0, (me, 2.2, 3.2, 6.4), (me, 0, 3.7, 0.4), 44, -6), (seconds, (me, 1.6, 3.3, 5.2), (me, 0, 3.9, 0.4), 42, -8, "even"))
        out.append(s)
    s = f.shot(0.7, "the two of them")
    P, Q = _pair(f, s, a, b, 30.0, stance=(_ready(a), _ready(b)))
    p, q = np.array(P.at(0)), np.array(Q.at(0))
    u = (q - p) / 30.0
    P.travel(0.0, tuple(p + u * 12.2), 0.7, "sprint", ready=False)
    Q.travel(0.0, tuple(q - u * 12.2), 0.7, "sprint", ready=False)
    P.mood("shout")
    Q.mood("shout")
    L = Lens(s, P, Q)
    L.track(0, 0.7, (0, 0), (1, 1), 48, (0, 0), fill=0.9)
    return out + [s]


@beat("the last blow: they pass each other, silence, the cut opens late, one falls and the other does not turn round")
def finish(f: Fight, a, b) -> list[Shot]:
    s = f.shot(0.75, "the last blow")
    A, B = _pair(f, s, a, b, 9.0, stance=(_ready(a), _ready(b)))
    t = 0.3
    if A.weapon:
        A.slash(t, "across", power=1.8, step=False)
    else:
        A.lunge(t, "right", power=1.8)
    A.go(t - 0.16, 0.26, 17.0, 1.3, ease="smooth")
    A.mood("shout")
    B.mood("shout")
    s.mark("hit", t, who=a.id, on=b.id, spot="chest", power=2.0, way="cut" if A.weapon else "straight")
    s.impact(t, 1.3)
    s.slow(t - 0.03, t + 0.06, 0.16)
    L = Lens(s, A, B)
    L.track(0, 0.75, (-10, 12), (-4, 0), 46, (8, 3), every=0.1, fill=0.94)
    s2 = f.shot(3.1, "silence")
    B, A = _pair(f, s2, b, a, 7.0, stance=(None, None))
    y = heading(B.at(0), A.at(0))
    B, A = s2.put(b, B.at(0), y + 180), s2.put(a, A.at(0), y)  # back to back
    A.weapon and A.keys([(0.0, "stop", {"y": -0.9, "lean": 22, "bend": 12, "w_plane": 6, "w_angle": -70, "w_lag": -30, "w_reach": 1.2}), (1.25, "stop", {"y": -0.94, "lean": 23, "bend": 12, "w_plane": 6, "w_angle": -72, "w_lag": -30, "w_reach": 1.2}), (1.6, "stop", {"y": -0.9, "lean": 21, "bend": 12, "w_plane": 6, "w_angle": -70, "w_lag": -30, "w_reach": 1.2})], back=0.5, start=0.0)
    A.stance(2.0, "relaxed", 0.7)
    if not A.weapon:
        A.keys([(0.0, "stop", {"y": -0.8, "lean": 24, "bend": 10, **arm("ahead", "right", elbow=6), **arm("back", "left", out=36)}), (1.25, "stop", {"y": -0.84, "lean": 25, "bend": 10, **arm("ahead", "right", elbow=6), **arm("back", "left", out=36)}), (1.9, "flow", {"y": -0.05, "lean": 0, "bend": -4, **arm("hang")})], back=0.5, start=0.0)
    B.keys([(0.0, "stop", {"y": -0.5, "lean": 8, "bend": 6, "nod": 4}), (1.0, "stop", {"y": -0.52, "lean": 8, "bend": 7, "nod": 5})], back=0.2, start=0.0)
    B.die(1.75, way="knees", seconds=1.3)
    A.mood("focus")
    A.mood("calm", 1.4)
    B.mood("wide")
    B.mood("hurt", 1.05)
    B.mood("closed", 1.7)
    s2.mark("hit", 1.05, who=a.id, on=b.id, spot="chest", power=1.6, way="cut")
    s2.shake(1.05, 0.6)
    L = Lens(s2, B, A)
    L.both(0, 0, 0, 44, -3, fill=0.84)
    L.both(1.0, 0, 0, 44, -3, "even", fill=0.88)
    L.both(3.1, -22, 3, 42, 0, fill=0.92)
    return [s, s2]
