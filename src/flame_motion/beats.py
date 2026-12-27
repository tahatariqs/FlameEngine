"""Finished pieces of a fight. `f.flurry(a, b)` adds one, two or three shots that belong together: what both do, how the camera sees it, where time
slows down, and what the effects and the sound have to answer. Everybody goes on where the piece before left them, and the camera stays on one side of
the two, so that nobody seems to swap places. Put a dozen of them after each other and it is a fight; put shots of your own between them and it is yours.
"""
from __future__ import annotations

import functools
import inspect
import itertools
import math

import numpy as np

from flame.core import FlameError
from flame.xform import unit

from .fight import Act, Fight, Shot, blade, heading
from .kit import BLUNT, WEAPONS, _pick, arm, mirrored

BEATS: dict[str, tuple] = {}


def beat(about: str):
    def keep(piece):
        @functools.wraps(piece)
        def fn(f, *a, **k):
            n = len(f.shots)
            made = piece(f, *a, **k)
            for s in f.shots[n:]:
                s.piece = s.piece or piece.__name__
            return made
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
    ka, kb = ({q: v[i] or None for q, v in k.items() if v[i] is not None} for i in (0, 1))  # False = empty hands
    for who, p, d, hands in ((a, pa, pb - pa, ka), (b, pb, pa - pb, kb)):
        if "weapon" in hands and hands["weapon"] is None and _armed(who):  # what is let go falls, and lies there from then on
            who.lost = w = _armed(who)
            u = d / max(float(np.hypot(*d)), 1e-6)
            away = -f.side * np.array([f.way[1], -f.way[0]])
            s.thing(w, [(0.0, _spot(p + u * 0.6 + away * 0.8, 3.0), (-20, 30, 0)), (0.12, _spot(p + away * 1.5, 3.1), (60, 70, 0)), (0.26, _spot(p + away * 2.4 - u * 0.5, 1.9), (150, 130, 0)), (0.36, _spot(p + away * 3.0 - u * 0.9, 0.2), (180, 160, 0)),
                        (0.44, _spot(p + away * 3.4 - u * 1.1, 0.5), (190, 190, 0)), (0.52, _spot(p + away * 3.7 - u * 1.3, 0.16), (180, 205, 0))], weapon=w, stays=True)
    out = s.put(a, tuple(pa), heading(pa, pb), **ka), s.put(b, tuple(pb), heading(pb, pa), **kb)
    for X in out:  # what was set on fire goes on burning, whatever the next piece is
        if X.who.alight:
            X.burn(0.0, None, "blade" if X.weapon else "hands", X.who.alight)
    return out


def _toe(s: Shot, A: Act, L: "Lens", weapon: str, t: float = 0.0, foot: str = "right") -> None:
    """A weapon on the floor is flipped up with the toe and caught, within half a second."""
    p = np.array(A.at(0.0))
    yaw = heading((0, 0), tuple(L.side))
    line = lambda side, up, along: _spot(p + L.side * side + L.along * along, up)
    A.wield(None, -1)
    A.wield(weapon, t + 0.5)
    hand = 1.0 if L.toward(A) < 0 else -1.0
    A.keys([(t + 0.12, "stop", {"w_hold": 0, "lean": -2, "nod": 28, "r_raise": 14, "r_elbow": 40}), (t + 0.30, "flow", {"w_hold": 0, "lean": -12, "nod": 6, "r_raise": 50, "r_elbow": 40, "r_out": 24}), (t + 0.5, "snap", {"w_hold": 0, "r_raise": 80, "r_out": 24, "r_elbow": 24, "nod": -4})], back=0.2, start=t)
    A.foot(foot, t, 0.10, Fight.spot(0.4, 2.0, 0.1, pitch=-12), 0.02)  # the toe goes under it
    A.foot(foot, t + 0.12, 0.14, Fight.spot(0.4, 2.3, 1.7, pitch=-44), 0.06)  # and lifts it: from here on it flies
    A.foot(foot, t + 0.34, 0.22, None, 0.05)
    A.touch("right", t + 0.5, line(hand, 3.9, 2.0), hold=0.0, ease_in=0.16, ease_out=0.12, assist=0.4, gap=0)
    keys = [(t, line(0.3, 0.2, 2.1), (0, yaw, 0)), (t + 0.12, line(0.3, 0.3, 2.1), (0, yaw, 0)), (t + 0.26, line(0.4, 2.1, 2.5), (60, yaw, 0)), (t + 0.38, line(0.7 * hand, 4.2, 2.5), (200, yaw, 0)), (t + 0.5, line(hand, 3.9, 2.1), (360, yaw, 0))]
    s.thing(weapon, ([(0.0, *keys[0][1:])] if t > 0 else []) + keys, weapon=weapon)
    s.take_up(weapon)
    A.who.lost = None


def _ready(who, weapon=None) -> str | None:
    """The stance of somebody who fights: that of the weapon, or fists."""
    w = who.last.weapon if who.last else who.weapon
    return None if w else ("fight" if who.stance in ("relaxed", "proud") else who.stance)


def _armed(who) -> str | None:
    return who.last.left_with() if who.last else who.weapon


def _hit(s: Shot, a: Act, b: Act, t: float, way: str, answer: str, hand: str = "right", power: float = 1.0, step: float = 0.2, **k) -> None:
    """A blow with whatever the first one has: a fist or a foot, or the blade."""
    if a.weapon:
        cuts = {"straight": "stab", "hook": "across", "uppercut": "up", "hammer": "over", "gut": "stab", "round": "across", "spin": "back", "jab": "down", "low": "back"}
        dodge = {"slap": "side", "cross": "back", "slip": "side", "lean": "back", "miss": "back"}
        cut = cuts.get(way, "down")
        side, since = getattr(a, "edge_was", (0.0, -9.0))
        if cut in ("across", "down") and side < 0 and t - since < 0.9:  # from where the last one ended
            cut = "back"
        s.cut(a, b, t, cut, dodge.get(answer, answer), power=power, step=step)
    else:
        s.trade(a, b, t, way, answer, hand, power=power, step=step, **k)


SPLITS = tuple(w for w in ("sword", "katana", "greatsword", "scythe", "axe", "saber") if w in WEAPONS)  # long and sharp enough to go right through somebody
EDGES = tuple(w for w in WEAPONS if w not in (*BLUNT, "spear"))  # what cuts


def _near(a: Act, b: Act) -> str:
    """The hand on the camera's side, which strikes the blows that count: the other one lands behind the striker's own body. A weapon stays where it is held."""
    return "left" if not a.weapon and Lens(a.shot, a, b).toward(a) > 0 else "right"


def _past(A: Act, B: Act, t: float) -> None:
    """The fist or the foot shoots past right in front of the nose, and does not stop there."""
    if not A.weapon:
        A.touches = [q for q in A.touches if abs(q["at"] - t) > 0.02]
        L = Lens(B.shot, B, A)
        side = np.array([L.side[0], 0.0, -L.side[1]])
        k = -1 if float(B.ground(t).r[:, 0] @ side) > 0 else 1  # on the cheek that is turned away: whoever watches keeps the whole face
        A.touch("right", t - 0.05, (B, "face", (1.15 * k, 0.1, 0.75)), hold=0.0, ease_in=0.12, ease_out=0.06, assist=0.5)
        A.touch("right", t + 0.06, (B, "face", (1.2 * k, 0.16, -0.5)), hold=0.03, ease_in=0.11, ease_out=0.16, assist=0.5)
        B.shot.faces.append((t + 0.05, B.who.id))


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
    A.dash(0.42, 7.5, 0.34)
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
    return [s, s2]


# --- blow for blow --------------------------------------------------------------------------------------------------------------


@beat("a quick exchange: blows and answers without a pause while the camera swings round them, and the last one lands. blows = how many")
def flurry(f: Fight, a, b, blows: int = 6, every: float = 0.36, turnabout: bool = True) -> list[Shot]:
    n = max(3, blows)
    T = 0.24 + every * (n - 1) + 0.95
    s = f.shot(T, "exchange")
    A, B = _pair(f, s, a, b, 5.8, stance=(_ready(a), _ready(b)))
    ways = [("straight", "slap", "right"), ("hook", "cross", "left"), ("straight", "slap", "right"), ("gut", "slap", "left"), ("hook", "duck", "right"), ("straight", "slap", "left"), ("round", "cross", "right"), ("jab", "slap", "left")]
    P, Q, t = A, B, 0.24  # it starts in the middle of the first blow
    for i in range(n - 1):
        way, answer, hand = ways[i % len(ways)]
        if turnabout and i in (n // 2, n - 2):  # now the other one strikes
            P, Q, t = Q, P, t + 0.1
        if way not in ("straight", "jab"):  # an arm that comes round from the far side lands behind two backs
            hand = _near(P, Q)
        _hit(s, P, Q, t, way, answer, hand, power=1.0, step=0.2)
        if answer in ("slap", "cross"):  # what is stopped still weighs something: it drives the guard back, the other one comes after it
            Q.go(t + 0.01, 0.13, -0.8, ease="out")
            Q.tremble(t, 0.10, 1.4)
            P.go(t + 0.05, 0.16, 0.8, ease="smooth")
            Q.mood("hurt", t)
            Q.mood("angry", t + 0.13)
        t += every + (0.16 if answer == "duck" else 0.0)
    if t > T - 1.2:
        s.seconds = round((t + 0.80) * 24) / 24
        A.asked = B.asked = s.seconds
    last = t + 0.08
    _hit(s, P, Q, last, "hook", "take", _near(P, Q), power=1.5, step=0.2)
    s.shake(last, 0.7)
    Q.skid(last + 0.14, back=4.5, seconds=0.42)  # nobody stands there after a blow like that: the one is driven off, the other goes after them
    P.go(last + 0.26, 0.36, 3.0, ease="smooth")
    P.steps(last + 0.26, last + 0.62)
    A.mood("angry")
    B.mood("angry")
    Q.mood("hurt", last)
    L = Lens(s, A, B)
    E = s.seconds
    k = 1 if Q is A else -1  # it ends on the face of the one who is hit
    L.track(0, last, (-24 * k, 18 * k), (0, 5), 48, (-6, 5), fill=0.98)  # it swings round them and never loses one
    L.both(last + 0.12, 20 * k, -2, 46, 8, "in", fill=1.0)
    L.both(E, 24 * k, -3, 44, 9, "even", fill=0.94)
    return [s]


@beat("a storm of fists: inside the other one's reach, each blow sooner than the last, left and right into chest and chin, and then the big one. a strikes with empty hands, b takes it all. blows = how many")
def storm(f: Fight, a, b, blows: int = 8) -> list[Shot]:
    if _armed(a):
        raise FlameError(f"{a.id} holds a weapon, and a storm of fists needs both hands.", "no-weapon", a.id, "f.assault or f.duel is the piece for a blade, or let go of it first: f.disarm(a, b).")
    n = max(4, min(14, blows))
    times, t = [], 0.30
    for i in range(n):
        times.append(round(t, 3))
        t += max(0.17, 0.29 - 0.04 * i)
    last = times[-1] + 0.56
    s = f.shot(last + 0.72, "storm of fists")
    A, B = _pair(f, s, a, b, 3.7, stance=("fight", _ready(b)))
    near = _near(A, B)
    fist = {"y": -0.55, "lean": 16, "bend": 10, "nod": -10, "turn": 14, "twist": 20, "fwd": 0.2, "r_raise": 88, "r_out": 0, "r_roll": 0, "r_elbow": 4, "l_raise": -20, "l_out": 16, "l_roll": 0, "l_elbow": 112}
    # nothing between the fists and the chest: the guard is broken open, and what is held hangs behind
    open_ = {**({"w_hold": 1, "w_plane": 90, "w_angle": -64, "w_lag": -92, "w_reach": 0.95, "w_high": -0.7, "w_side": 1.0} if B.weapon else {"r_out": 40, "r_elbow": 46, "r_raise": 6}), "l_out": 46, "l_elbow": 50, "l_raise": 10}
    rows, beaten = [], [(0.0, "stop", {**open_, "y": -0.3, "lean": 6})]
    for i, t in enumerate(times):
        hand = near if i % 2 == 0 else ("left" if near == "right" else "right")
        k, spot = 1 if hand == "right" else -1, ("chest", "chin", "chest", "chest", "chin")[i % 5]
        rows.append((t, "hit", fist if k > 0 else mirrored(fist)))
        A.touch(hand, t, (B, spot), hold=0.03, ease_in=0.05, ease_out=0.05, stretch=0.6)
        s.mark("hit", t, who=a.id, on=b.id, spot=spot, power=round(0.8 + 0.6 * i / n, 2), way="straight")
        beaten.append((t + 0.035, "hit", {**open_, "y": -0.35 - 0.02 * i, "lean": -8 - i, "bend": 20 if spot == "chest" else -12, "nod": 18 if spot == "chest" else -26, "twist": -24 * k, "turn": -8 * k, "look": -18 * k}))
        B.go(t + 0.01, 0.09, -0.42, ease="out")
        A.go(t + 0.02, 0.09, 0.42, ease="out")
    A.keys(rows, back=0.12, start=0.10)
    B.keys([*beaten, (last - 0.12, "stop", {**open_, "y": -0.5, "lean": 4, "bend": 26, "nod": 30})], back=0.1, start=0.0)
    s.trade(A, B, last, "straight", "take", near, power=1.9, charge=0.18, step=0.2)
    s.impact(last + 0.045, 0.7)
    s.shake(times[n // 2], 0.4, 0.8)
    s.shake(last, 1.1)
    s.slow(last + 0.045, last + 0.10, 0.25)
    B.skid(last + 0.10, back=6.0, seconds=0.5)
    A.mood("angry")
    A.mood("shout", 0.8)
    B.mood("angry")
    B.mood("hurt", 0.3)
    B.mood("pain", 0.9)
    L = Lens(s, A, B)
    L.track(0, times[-1], (-40, -26), (1, 3), 44, (-5, 4), fill=1.12)
    L.both(last - 0.14, -24, 0, 42, 6, "even", fill=1.10)
    L.both(last, -20, -3, 44, 8, "in", fill=1.06)
    L.both(s.seconds, -10, -3, 50, 9, "out", fill=0.95)
    return [s]


@beat("a blow goes past the face by a hair, in slow motion, and the answer comes at full speed. a strikes, b slips it and strikes back")
def slip(f: Fight, a, b, answer: str = "uppercut", slow: float = 0.16) -> list[Shot]:
    s = f.shot(0.62, "past the nose")
    A, B = _pair(f, s, a, b, 5.4, stance=(_ready(a), _ready(b)))
    _hit(s, A, B, 0.34, "straight", "lean", power=1.0, step=0.18)
    away = {"lean": -20, "bend": -20, "nod": -8, "fwd": -0.4, "y": -0.3, "l_raise": -14, "r_raise": -20, "l_out": 34, "r_out": 38, "l_elbow": 18, "r_elbow": 22}
    B.keys([(0.24, "stop", {"lean": -4, "bend": -4}), (0.33, "snap", away), (0.62, "stop", {**away, "lean": -24, "bend": -22})], back=None, start=0.1)  # the arms fly back: nothing is before the face but the fist
    _past(A, B, 0.34)
    B.mood("wide", 0.2)
    A.mood("angry")
    s.slow(0.27, 0.43, slow)
    s.mark("slow", 0.27)
    L = Lens(s, A, B)
    g = 4.2
    L.cam((0, (3.6, 4.0, g - 2.6), (B, "face"), 44, 4), (0.27, (3.2, 3.9, g - 1.8), (B, "face"), 42, 6), (0.43, (3.0, 3.9, g - 0.6), (B, "face"), 38, 11, "even"), (0.62, (3.6, 3.9, g - 1.4), (B, "face"), 44, 8))
    s2 = f.shot(1.05, "the answer")
    B, A = _pair(f, s2, b, a, 3.6, stance=(_ready(b), _ready(a)))
    _hit(s2, B, A, 0.25, answer, "take", _near(B, A), power=1.7, step=0)
    B.mood("shout")
    A.mood("angry")
    A.mood("hurt", 0.25)
    s2.impact(0.30, 0.8)
    L = Lens(s2, B, A)
    L.cam((0, (5.0, 1.2, 0.4), (0, 3.2, 1.8), 50, 4), (0.25, (4.6, 1.0, 1.0), (0, 3.9, 2.4), 48, 8), (1.05, (5.2, 0.9, 1.6), (0, 4.0, 2.8), 50, 11, "out"))
    return [s, s2]


@beat("one blow with everything behind it: the wind-up close, the hit, the flight with the camera beside it, and how it ends: into = floor, wall or feet")
def launch(f: Fight, a, b, into: str = "floor", far: float = 22.0, way: str = "straight") -> list[Shot]:
    _pick({"floor": 1, "wall": 1, "feet": 1}, into, "end of a flight")
    s = f.shot(0.56, "wind-up")
    A, B = _pair(f, s, a, b, 5.0, stance=(_ready(a), _ready(b)))
    wound = {"turn": -40, "twist": -34, "lean": 14, "bend": 12, "y": -0.95, "nod": -6, "r_raise": -48, "r_out": 16, "r_roll": 0, "r_elbow": 104, "l_raise": 74, "l_out": -8, "l_roll": 0, "l_elbow": 18}
    hand = _near(A, B)
    way_ = (lambda p: p) if hand == "right" else mirrored
    if not A.weapon:
        A.keys([(q0, how, way_(p)) for q0, how, p in [(0.0, "stop", {**wound, "turn": -10, "twist": 0, "y": -0.4, "lean": 4, "r_raise": 10, "r_elbow": 80, "l_raise": 40, "l_elbow": 60}), (0.24, "stop", wound), (0.54, "stop", {**wound, "turn": -54, "twist": -42, "lean": 18, "y": -1.2, "r_raise": -62, "r_elbow": 112})]], back=None, start=0.0)
        k = 1 if hand == "right" else -1
        A.foot(hand, 0.04, 0.24, f.spot(0.7 * k, -1.5, yaw=-50 * k), 0.1)
        A.tremble(0.2, 0.36, 0.6)
    A.mood("focus")
    A.mood("grin", 0.2)
    A.mood("shout", 0.48)
    s.mark("charge", 0.12, who=a.id, where=(A, f"{hand}-hand", (0, 0, 0)), small=True, power=1.0, seconds=0.42)
    B.keys([(0.12, "stop", {"y": -0.2, "lean": -4}), (0.34, "snap", {"y": -0.5, "lean": -14, "bend": 6, "nod": 8, "l_raise": 40, "r_raise": 34, "l_elbow": 80, "r_elbow": 80}), (0.56, "stop", {"y": -0.55, "lean": -18, "bend": 4, "nod": 6, "l_raise": 30, "r_raise": 24, "l_out": 30, "r_out": 30})], back=None, start=0.06)  # he sees it coming, and it is too late
    B.go(0.26, 0.28, -0.9, ease="out")
    B.mood("wide", 0.28)
    L = Lens(s, A, B)
    L.cam((0, (4.6, 2.2, 5.6), (0.1, 3.0, 0.0), 46, 5), (0.56, (3.7, 2.0, 4.6), (0.1, 3.0, -0.2), 44, 10, "in"))
    s2 = f.shot(0.6, "it lands")
    A, B = _pair(f, s2, a, b, 4.1, stance=(_ready(a), _ready(b)))
    t = 0.17
    if A.weapon:
        s2.cut(A, B, t, "across", "take", power=1.8, step=0)
    else:
        A.punch(t, hand, way, power=1.9)
        A.keys([(0.0, "stop", way_({**wound, "turn": -46, "twist": -38, "y": -1.1}))], back=None, start=0.0)
        A.touch(hand, t, (B, "chest" if way == "straight" else "chin"), hold=0.10, ease_in=0.08, stretch=0.6)
        s2.mark("hit", t, who=a.id, on=b.id, spot="chest", power=2.0, way=way)
    c = Lens(s2, A, B).toward(B)
    B.keys([(0.0, "stop", {"lean": -6, "y": -0.3, "turn": 32 * c, "look": -16 * c, "l_raise": -38, "r_raise": -34, "l_out": 44, "r_out": 44, "l_elbow": 24, "r_elbow": 30})], back=None, start=0.0)  # the guard is open: the fist and both faces are free
    B.launched(t, back=far * 0.55, height=2.4, air=0.62, land="feet", power=1.9, show=c)
    B.mood("wide")
    B.mood("hurt", t)
    A.mood("shout")
    s2.impact(t + 0.045, 1.0)
    s2.slow(t + 0.045, t + 0.10, 0.2)
    L = Lens(s2, A, B)
    L.cam((0, (5.4, 1.6, -0.4), (0, 3.4, 2.6), 46, -7), (t, (5.0, 1.5, 0.6), (0, 3.4, 3.0), 44, -8), (0.6, (6.0, 1.7, 3.0), (0, 3.4, 8.0), 60, -4, "out"))
    s3 = f.shot(0.58, "the flight")
    A, B = _pair(f, s3, a, b, 9.0, stance=(None, "crouch"))
    A.hide(0.0)
    c = Lens(s3, A, B).toward(B)
    B.keys([(0.0, "flow", {"y": 1.7, "lean": -34, "bend": 34, "nod": 20, "turn": 26 * c, "look": 24 * c, **arm("ahead", out=20, elbow=10)}), (0.28, "flow", {"y": 2.5, "lean": -12 if into == "wall" else -56, "bend": 42 if into == "wall" else 12, "nod": 24 if into == "wall" else -20, "turn": 34 * c, "look": 30 * c, "tilt": 12 * c, "l_raise": 120, "r_raise": 96, "l_out": 40, "r_out": 60, "l_elbow": 14, "r_elbow": 30}),
            (0.58, "flow", {"y": 1.5, "lean": -94 if into == "feet" else -72, "bend": -6, "nod": -20, "turn": 10 * c, "look": 20 * c, "tilt": 6 * c, **({"y": 2.4, "lean": -6, "bend": 46, "nod": 18, "turn": 36 * c} if into == "wall" else {}), "l_raise": 150, "r_raise": 130, "l_out": 34, "r_out": 50, "l_elbow": 10, "r_elbow": 16})], back=None, start=0.0)
    for side, x in (("left", -0.5), ("right", 0.55)):
        B.foot(side, 0.0, 0.02, f.spot(x, 1.4 - 0.4 * (x > 0), 0.6, pitch=20, air=True), 0.0)
        B.foot(side, 0.06, 0.28, f.spot(x * 1.3, 0.5 + 0.9 * (x > 0), 0.1 + 0.4 * (x > 0), pitch=50, air=True), 0.0)
        B.foot(side, 0.34, 0.24, f.spot(x * 1.5, -0.3 + 0.8 * (x > 0), 0.1 + 0.3 * (x > 0), pitch=60, air=True), 0.0)
    # it ends as the crash begins: the cut between them must not be seen on the body
    B.go(0.0, 0.58, -far * 0.8, ease="even")
    B.mood("hurt")
    s3.mark("fly", 0.0, who=b.id, power=1.5)
    L = Lens(s3, A, B)
    L.cam((0, (B, 7.6, 3.2, -3.4), (B, 0, 4.4, 0.6), 56, 8), (0.58, (B, 6.8, 2.8, 3.4), (B, 0, 4.0, 0.0), 58, 12, "even"))
    return [s, s2, s3, crash(f, b, a, into)]


def crash(f: Fight, b, a, into: str = "floor") -> Shot:
    """How a flight ends. b is the one who flies, and is in the air already in the first picture."""
    s = f.shot({"wall": 1.75, "floor": 1.6, "feet": 1.5}[into], "crash", plain=True)  # flown there since the last picture
    B, A = _pair(f, s, b, a, 26.0, stance=("lying" if into == "floor" else _ready(b), _ready(a)))
    A.hide(0.0)
    if into == "wall":
        q = _face(f, np.array(B.at(0.0)), np.array(B.at(0.0)) - np.array(A.at(0.0)))
        if q is None:
            into = "floor"
        else:  # the cut puts them before a wall that is big enough, and he flies straight into it
            p, u = q
            B, A = s.put(b, tuple(p + u * 10.5), heading(p, p + u * 10)), s.put(a, tuple(p + u * 26.0), heading(p + u * 26, p))
            A.hide(0.0)
    B.carry = 0.0
    L = Lens(s, B, A)
    c = L.toward(B)
    B.mood("pain")
    limp = {"l_raise": 104, "r_raise": 84, "l_out": 26, "r_out": 44, "l_elbow": 8, "r_elbow": 24}
    if into == "wall":
        B.launched(0.0, back=None, height=3.0, air=0.26, land="wall", power=2.0, begun=True)
        s.mark("wall", 0.26, who=b.id, power=2.0)
        s.shake(0.26, 1.5, 0.7)
        s.slow(0.27, 0.36, 0.25)
        s.light((0, 1), (0.26, 1.2), (0.7, 1.1), (1.75, 1.15))
        L.cam((0, (5.8, 1.5, 5.4), (0, 4.2, -2.6), 58, 6), (0.26, (4.8, 1.2, 1.4), (0, 4.0, -7.4), 52, 6, "even"), (1.75, (3.4, 1.4, -2.0), (0, 2.4, -8.4), 46, 4, "out"))
    elif into == "floor":  # shoulders first, a bounce, a slide, an arm falls down
        flat = {"y": -2.6, "lean": -90, "bend": -3, "nod": -60, "look": 30 * c}
        B.keys([(0.0, "flow", {"y": 1.4, "lean": -70, "bend": -10, "nod": -20, "look": 20 * c, **limp}), (0.16, "hit", {**flat, "bend": 10, "nod": -10, **limp}), (0.30, "flow", {"y": -1.5, "lean": -112, "bend": 26, "nod": 10, "look": 20 * c, "l_raise": 60, "r_raise": 40, "l_out": 60, "r_out": 80, "l_elbow": 30, "r_elbow": 40}),
                (0.48, "hit", {**flat, "bend": 6, "l_raise": 70, "r_raise": 30, "l_out": 50, "r_out": 80, "l_elbow": 20, "r_elbow": 40}), (0.62, "flow", {**flat, "y": -2.42, "l_raise": 60, "r_raise": 24, "l_out": 44, "r_out": 74, "l_elbow": 60, "r_elbow": 30}), (0.86, "hit", {**flat, "l_raise": 14, "r_raise": 20, "l_out": 60, "r_out": 72, "l_elbow": 10, "r_elbow": 30}), (1.6, "stop", {**flat, "nod": -66, "l_raise": 14, "r_raise": 20, "l_out": 60, "r_out": 72, "l_elbow": 10, "r_elbow": 30})], back=None, start=0.0)
        for side, x in (("left", -0.5), ("right", 0.55)):
            B.foot(side, 0.0, 0.02, f.spot(x, 0.6 + 0.5 * (x > 0), 0.3, pitch=10, air=True), 0.0)
            B.foot(side, 0.12, 0.18, f.spot(x * 1.3, 0.9, 1.5, pitch=-20, air=True), 0.0)
            B.foot(side, 0.34, 0.16, f.spot(x * 1.3, 0.1, 0.4 + 0.4 * (x > 0), pitch=-40, air=True), 0.0)
            B.foot(side, 0.56, 0.2, f.spot(x * 1.4, 0.0 + 0.4 * (x > 0), 0.1 + 0.3 * (x > 0), pitch=-34, air=True), 0.0)
        B.go(0.0, 0.16, -4.4, ease="even")
        B.go(0.16, 0.8, -7.6, ease="out")
        B.stays = True
        s.mark("slam", 0.16, who=b.id, on=b.id, power=1.8)
        s.mark("land", 0.48, who=b.id, power=1.5)
        s.shake(0.16, 1.4, 0.5)
        s.shake(0.48, 0.6, 0.3)
        s.slow(0.17, 0.24, 0.25)
        B.mood("closed", 1.1)
        L.cam((0, (6.8, 1.8, -1.0), (0, 2.6, -3.6), 54, 6), (0.16, (6.8, 2.2, -4.6), (0, 1.5, -6.0), 50, 7, "even"), (1.6, (5.6, 3.0, -11.0), (0, 0.8, -12.4), 44, 5, "out"))
    else:  # over the back onto the feet, a hand claws the floor
        B.act("tumble back", [(0.0, "flow", {"y": 0.9, "lean": -96, "bend": 0, "nod": -10, **limp}), (0.13, "hit", {"y": -1.9, "lean": -150, "bend": 34, "nod": 34, **arm("wide", out=70, elbow=30)}), (0.30, "flow", {"y": -1.3, "lean": -262, "bend": 50, "nod": 20, **arm("ahead", out=30, elbow=40)}), (0.40, "flow", {"y": -1.5, "lean": -330, "bend": 36, "nod": -10, **arm("ahead", out=40, elbow=24)}), (0.405, "wrap", {"y": -1.5, "lean": 30, "bend": 36, "nod": -10, **arm("ahead", out=40, elbow=24)})], back=0.1, moment=0.13, start=0.0)
        for side, x in (("left", -0.5), ("right", 0.55)):
            B.foot(side, 0.0, 0.02, f.spot(x, 0.6 + 0.5 * (x > 0), 0.3, pitch=10, air=True), 0.0)
            B.foot(side, 0.1, 0.2, f.spot(x * 1.2, 0.8, 0.9, pitch=20, air=True), 0.0)
        B.go(0.0, 0.40, -7.0, ease="even")
        B.skid(0.40, back=8.0, seconds=0.62, down=True)
        s.mark("slam", 0.13, who=b.id, on=b.id, power=1.5)
        s.shake(0.13, 1.3, 0.5)
        s.shake(0.42, 0.5, 0.3)
        s.slow(0.14, 0.20, 0.25)
        B.mood("angry", 0.62)
        L.both(0, 0, 5, 50, 7, fill=0.62)
        L.track(0.16, 0.9, (6, 26), (4, 2), 48, (7, 4), fill=0.72)
        L.both(1.5, 38, 2, 42, 3, "out", size="knee", fill=0.86)
    return s


def _face(f: Fight, p: np.ndarray, way: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """The side of something high and wide that suits a flight in a direction on the floor: (the place on the floor before it, straight out of it). It has to
    look into the middle of the place, and the more it lies ahead and the nearer it is, the better."""
    from flame.xform import euler_yxz
    way, mid, best = way / max(float(np.hypot(*way)), 1e-6), np.array(f.middle, float), None
    for q in f.props:
        if q.get("shape") or q.get("drawn") is False or q["size"][1] < 6 or q["position"][1] - q["size"][1] / 2 > 1:
            continue
        R, h, at = euler_yxz(q["rotation"]), np.array(q["size"], float) / 2, np.array(q["position"], float)
        for k, w in ((0, 2), (2, 0)):
            if h[w] < 4:
                continue
            out = np.array([R[0, k], -R[2, k]])
            out = out * (1 if out @ (mid - (at[0], -at[2])) >= 0 else -1)
            c, side = np.array([at[0], -at[2]]) + out * h[k], np.array([out[1], -out[0]])
            c = c + side * float(np.clip((p - c) @ side, 3.4 - h[w], h[w] - 3.4))
            leaf = any(o is not q and o["size"][1] > 3 and min(o["size"][0], o["size"][2]) < 0.8 and abs(float((np.array([o["position"][0], -o["position"][2]]) - c) @ out)) < 0.8
                       and abs(float((np.array([o["position"][0], -o["position"][2]]) - c) @ side)) < 4.5 for o in f.props)
            score = -float(out @ way) - 0.012 * float(np.hypot(*(p - c))) - 0.6 * leaf  # not into a door: a hole in the wall round a door that stands there whole
            if (p - c) @ out > -4 and (best is None or score > best[0]):
                best = score, c, out
    return best and best[1:]


@beat("a flying kick out of a run: the take-off low, the flight along the camera, and the blow that crossed arms can only half stop")
def leap(f: Fight, a, b, stopped: bool = True) -> list[Shot]:
    s = f.shot(0.62, "take-off")
    A, B = _pair(f, s, a, b, 24.0, stance=(_ready(a), _ready(b)))
    p, q = np.array(A.at(0)), np.array(B.at(0))
    A.travel(0.0, tuple(p + (q - p) * 0.3), 0.46, "sprint", ready=False)
    A.keys([(0.44, "stop", {"y": -1.0, "lean": 30, "bend": 18, **arm("back")}), (0.62, "flow", {"y": 0.9, "lean": 10, "bend": -6, "nod": -8, **arm("back", out=16, elbow=40)})], back=None, start=0.38)
    A.mood("shout")
    L = Lens(s, A, B)
    L.cam((0, (3.4, 0.8, 9.6), (0, 2.4, 3.0), 54, 6), (0.62, (3.4, 1.0, 13.6), (0, 4.4, 8.0), 56, 10, "even"))
    s2 = f.shot(1.35, "flying kick")
    A, B = _pair(f, s2, a, b, 17.6, stance=(_ready(a), _ready(b)))
    t = 0.42
    A.fly_kick(t, "right", forward=13.8, height=1.9, power=1.7, air=0.38)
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


@beat("somebody strolls along and thinks of nothing: a door is kicked to pieces beside them (or a shadow drops from above), a fist goes past the nose in slow motion, and the next one meets crossed arms. a attacks, b is surprised")
def ambush(f: Fight, a, b) -> list[Shot]:
    way = f.way
    side = np.array([way[1], -way[0]])
    whole = [d for d in f.doors if d["tag"] not in f.gone]
    m = np.array(f.middle, float)
    if f.side is None:
        f.side = 1
        if whole:  # the camera is opposite the door
            f.side = -int(np.sign((np.array(min(whole, key=lambda d: math.dist(d["at"], f.middle))["at"]) - m) @ side)) or 1
    door = min(whole, key=lambda d: math.dist(d["at"], f.middle)) if whole else None
    T, hit = 1.62, 1.3
    s = f.shot(T, "a stroll")
    at = np.array(door["at"], float) if door else m
    on = m + way * ((at - m) @ way)
    B = s.put(b, tuple(on - way * 6.4), heading((0, 0), tuple(way)), stance="relaxed")
    B.travel(0.0, tuple(on - way * 1.0), 1.5, "stroll", ready=False)
    B.keys([(hit + 0.10, "snap", {"look": 0, "nod": 0}), (hit + 0.22, "hit", {"lean": -8, "bend": -6, "look": 60 * (1 if door and (at - m) @ side < 0 else -1), "l_raise": 40, "r_raise": 40, "l_out": 40, "r_out": 40, "l_elbow": 70, "r_elbow": 70}), (T, "stop", {"lean": -12, "bend": -8, "look": 64 * (1 if door and (at - m) @ side < 0 else -1), "l_raise": 46, "r_raise": 46, "l_out": 44, "r_out": 44, "l_elbow": 70, "r_elbow": 70})], back=None, start=hit)
    B.mood("calm")
    B.mood("wide", hit + 0.08)
    if door:
        s.breach(hit, power=1.2)
        out = np.sign((at - m) @ side)
        p0, p1 = at + side * out * 3.4, on + side * out * 4.2 + way * 0.6
        A = s.put(a, tuple(p0), heading(tuple(p0), tuple(p1)), stance=_ready(a))
        A.hide(0.0, hit - 0.02)
        A.travel(hit - 0.3, tuple(p1), T - hit + 0.3, "sprint", ready=False)
    else:
        p1 = on + way * 6.0
        A = s.put(a, tuple(p1), heading(tuple(p1), tuple(on)), stance=_ready(a))
        A.hide(0.0, hit - 0.34)
        A.keys([(hit - 0.34, "stop", {"y": 11.0, "lean": 10, "bend": 20, **arm("wide", out=60, elbow=30)}), (hit, "in", {"y": -1.3, "lean": 30, "bend": 24, "nod": -20, **arm("wide", out=50, elbow=30)}), (T, "stop", {"y": -1.0, "lean": 26, "bend": 20, "nod": -24, **arm("back", out=40)})], back=None, start=0.0)
        s.mark("land", hit, who=a.id, power=1.6)
        s.shake(hit, 0.8)
    A.mood("shout")
    L = Lens(s, B, None)
    L.cam((0, (3.4, 0.9, 15.5), (0.2, 3.4, 3.0), 44, 7), (hit - 0.1, (3.2, 0.9, 14.6), (0.2, 3.5, 4.6), 42, 7, "even"), (hit + 0.12, (3.4, 0.8, 15.2), (-0.6, 3.4, 5.6), 52, 9, "out"), (T, (3.3, 0.9, 14.4), (-0.8, 3.4, 5.6), 50, 10, "even"))
    s.shake(hit, 0.9)
    s2 = f.shot(0.62, "past the nose")
    B, A = _pair(f, s2, b, a, 4.3, stance=("relaxed" if not _armed(b) else None, _ready(a)))
    _hit(s2, A, B, 0.34, "straight", "miss", power=1.0, step=0.18)
    away = {"lean": -20, "bend": -20, "nod": -8, "fwd": -0.4, "y": -0.3, "l_raise": -14, "r_raise": -20, "l_out": 34, "r_out": 38, "l_elbow": 18, "r_elbow": 22}
    B.keys([(0.22, "stop", {"lean": -4, "bend": -4}), (0.33, "snap", away), (0.62, "stop", {**away, "lean": -24, "bend": -22})], back=None, start=0.1)
    _past(A, B, 0.34)
    B.mood("focus")
    B.mood("wide", 0.27)
    A.mood("angry")
    s2.slow(0.30, 0.41, 0.22)
    s2.mark("slow", 0.30)
    L = Lens(s2, B, A)
    L.cam((0, (3.4, 4.3, 3.2), (B, "face"), 42, -5), (0.27, (3.0, 4.2, 2.6), (B, "face"), 40, -6), (0.43, (2.8, 4.1, 1.7), (B, "face"), 37, -10, "even"), (0.62, (3.4, 4.1, 2.4), (B, "face"), 42, -8))
    s3 = f.shot(1.05, "crossed arms")
    B, A = _pair(f, s3, b, a, 6.4, stance=(_ready(b), _ready(a)))
    _hit(s3, A, B, 0.32, "hook", "cross" if not A.weapon else "back", _near(A, B), power=1.6, step=0.26)
    if not A.weapon:
        B.skid(0.42, back=4.0, seconds=0.45)
    B.mood("focus")
    A.mood("angry")
    s3.shake(0.32, 0.6)
    L = Lens(s3, B, A)
    L.track(0, 1.05, (24, 6), (-3, 2), 46, (6, 2), fill=0.92)
    return [s, s2, s3]


@beat("a spinning kick takes the air where a head was; the other one is already down there, and comes up straight through. a kicks, b answers")
def undercut(f: Fight, a, b) -> list[Shot]:
    s = f.shot(1.05, "over the head")
    B, A = _pair(f, s, b, a, 4.4, stance=(_ready(b), _ready(a)))
    s.trade(A, B, 0.5, "spin", "duck", _near(A, B), power=1.5, step=0)  # the leg is long there: over the head, not beside it
    B.stance(0.5, "crouch", 0.2)
    B.mood("wide", 0.34)
    B.mood("focus", 0.8)
    A.mood("angry")
    s.slow(0.44, 0.54, 0.3)
    L = Lens(s, B, A)
    L.track(0, 1.05, (-6, 10), (-5, -2), 48, (-5, -10), fill=0.90)
    s2 = f.shot(1.0, "straight through")
    B, A = _pair(f, s2, b, a, 6.0, stance=("crouch", _ready(a)))
    s2.trade(B, A, 0.25, "lunge", "take", _near(B, A), power=1.7, step=0)
    A.skid(0.33, back=9, seconds=0.5)
    A.mood("hurt", 0.25)
    B.mood("shout")
    s2.shake(0.25, 0.8)
    s2.slow(0.29, 0.35, 0.3)
    L = Lens(s2, B, A)
    L.track(0, 1.0, (-8, 14), (-4, 0), 50, (5, 0), fill=0.92)
    return [s, s2]


TRAILING = {"w_plane": 90, "w_angle": -64, "w_lag": -92, "w_reach": 0.95, "w_high": -0.7, "w_side": 1.0, "l_out": 40, "l_elbow": 60}  # a weapon that is drawn behind on a run
HIGH = {"w_plane": 86, "w_angle": 96, "w_lag": 30, "w_reach": 1.1, "w_high": 0.7}  # and one lifted over the head


# --- with something in the hand -------------------------------------------------------------------------------------------------


@beat("somebody draws a weapon: from the back or the hip, where it hung all the time, straight out into the picture; the first one is turned round the body once and stops at the other's face, a second one is only a flash and two quick cuts")
def arms(f: Fight, a, b, weapon: str = "spear") -> list[Shot]:
    _pick(WEAPONS, weapon, "weapon")
    long = max(p[1] + p[0][2] / 2 for p in WEAPONS[weapon][0])
    shaft, again = weapon in ("spear", "rod", "staff"), any(q.name == "steel" for q in f.shots)
    s = f.shot(1.0 if not again else 0.9, "steel")
    A, B = _pair(f, s, a, b, 12.0, weapon=(weapon, None), stance=(None, _ready(b)))
    L = Lens(s, A, B)
    c = L.toward(A)
    if long > 1.8:  # over the shoulder
        reach = {"w_hold": 0, "twist": -12, "turn": 34 * c, "look": 20 * c, "bend": -4, "lean": 6, "nod": -4, "y": -0.35, "r_raise": 172, "r_out": 14, "r_roll": 20, "r_elbow": 118, "l_raise": 40, "l_out": 20, "l_elbow": 40}
        half = {**reach, "r_raise": 120, "r_elbow": 90, "nod": 10}
        out = {"w_hold": 1, "w_plane": 80, "w_angle": 62, "w_lag": 26, "w_reach": 1.25, "w_high": 0.5, "turn": 26 * c, "twist": -20, "lean": 8, "y": -0.6, "nod": -4, **arm("back", "left", out=40, elbow=20)}
        ends = {**out, "w_angle": 4, "w_lag": 12, "w_reach": 1.45, "w_high": 0.15, "twist": 18, "lean": 14, "y": -0.8}
    else:  # across the body, from the left hip
        reach = {"w_hold": 0, "twist": 28, "turn": 16 * c, "bend": 14, "lean": 14, "nod": -8, "y": -0.7, "r_raise": 38, "r_out": -46, "r_roll": 30, "r_elbow": 58, "l_raise": -20, "l_out": 34, "l_elbow": 40}
        half = {**reach, "y": -0.4, "r_out": -10}
        out = {"w_hold": 1, "w_plane": 14, "w_angle": 76, "w_lag": 26, "w_reach": 1.5, "w_high": 0.25, "turn": -26, "twist": -34, "lean": 10, "y": -0.75, "nod": -8, **arm("back", "left", out=46, elbow=30)}
        ends = {**out, "w_angle": 96, "w_lag": 6, "y": -0.95, "lean": 14}
    A.keys([(0.0, "stop", half), (0.2, "stop", reach), (0.34, "stop", {**reach, "nod": reach["nod"] - 6}), (0.44, "hit", out), (0.58, "stop", ends), (s.seconds, "stop", {**ends, "y": ends["y"] - 0.1})], back=None, start=0.0)
    A.draw_from(weapon, 0.32)
    if shaft:
        A.unfold(0.40, 0.14, 0.42)
    s.mark("unfold", 0.38, who=a.id, power=1.2)
    s.mark("drawn", 0.44, who=a.id, power=1.2)
    s.shake(0.44, 0.5, 0.2)
    A.mood("focus")
    A.mood("grin" if not again else "angry", 0.46)
    far = 0.9 * long
    if again:
        L.cam((0, (4.2, 0.9, 6.2), (0, 2.8, 0.2), 52, -8), (0.34, (4.0, 0.9, 5.8), (0, 2.9, 0.3), 50, -9, "even"), (0.9, (3.4, 1.0, 5.0), (0, 3.1, 0.4), 48, -11, "even"))
    else:
        L.cam((0, (5.4, 2.4, 2.6), (0, 3.3, 0.2), 44, 5), (0.34, (5.0, 2.4, 3.0), (0, 3.5, 0.2), 42, 6, "even"), (0.56, (5.4 + far, 2.2, 3.4 + far), (0, 3.7, 0.6 + 0.2 * long), 48, 2, "out"), (1.0, (5.0 + far, 2.1, 3.6 + far), (0, 3.7, 0.6 + 0.2 * long), 46, 0, "even"))
    if again:
        return [s]
    s2 = f.shot(1.3, "flourish")
    A, B = _pair(f, s2, a, b, 12.0, stance=(None, _ready(b)))
    L = Lens(s2, A, B)
    if long > 1.8:  # a wheel in front, a step and a turn of the whole body under it, and the point comes to rest at the other's face
        A.twirl(0.02, 0.42, turns=1.5, way="front")
        A.spin_slash(0.74, turns=1, seconds=0.32)
        A.step(0.74, forward=2.2, seconds=0.34)
        aim = {"w_hold": 1, "w_plane": 88, "w_angle": -4, "w_lag": 6, "w_reach": 1.45, "w_high": 0.2, "turn": -20, "twist": 6, "lean": 18, "bend": 8, "y": -1.0, "nod": -10, **arm("back", "left", out=44, elbow=30)}
        A.keys([(0.92, "snap", aim), (1.3, "stop", {**aim, "y": -1.06, "lean": 19})], back=None)
    else:
        A.slash(0.22, "across", power=1.0, step=False)
        A.slash(0.46, "back", power=1.0, step=False)
        A.step(0.5, forward=1.8, seconds=0.3)
        low = {"y": -1.2, "lean": 26, "bend": 20, "nod": -22, "w_hold": 1, "w_plane": 10, "w_angle": 60, "w_lag": 30, "w_reach": 1.2, "w_high": 0.1, **arm("ahead", "left", out=6, elbow=40)}
        A.keys([(0.74, "stop", low), (1.3, "stop", {**low, "y": -1.28})], back=None)
    s2.shake(0.92, 0.3, 0.2)
    A.mood("grin")
    A.mood("focus", 0.9)
    B.mood("focus")
    L.cam((0, (6.6, 1.0, 8.6), (0, 3.7, 0.4), 56, -5), (0.8, (5.6, 1.1, 8.4), (0, 3.5, 1.2), 54, -2, "even"), (1.3, (4.4, 2.0, 8.2), (0.0, 3.3, 1.8), 46, 3))
    return [s, s2]


@beat("cut after cut, and the other one gets out of the way of each: under it, over it, back, aside. a needs a weapon")
def assault(f: Fight, a, b, cuts: int = 4) -> list[Shot]:
    if not _armed(a):
        raise FlameError(f"{a.id} has nothing to cut with.", "no-weapon", fix=f'Call f.arms({a.id}, ...) before it, or make the fighter with weapon="sword".')
    # each cut begins where the last one ended: one flowing weapon, not a body that whips there and back
    plan = [("down", "back", 0.52), ("back", "duck", 0.56), ("across", "back", 0.52), ("back", "hop", 0.6), ("over", "side", 0.55), ("stab", "back", 0.5)]
    n = max(2, min(6, cuts))
    T = 0.4 + sum(plan[i][2] for i in range(n - 1)) + 0.75
    s = f.shot(T, "assault")
    A, B = _pair(f, s, a, b, 7.8, stance=(None, _ready(b)))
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
    L.both(0, -14, -4, 50, -8, fill=0.90)
    L.both(0.3, -8, -4, 48, -8, fill=0.98)
    L.both(0.42 + seconds, 10, 0, 40, 7, "even", size="waist", fill=0.92)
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
    A, B = _pair(f, s, a, b, 5.9, stance=(None if _armed(a) else "fight", None if _armed(b) else "fight"))
    s.clinch(A, B, 0.0, seconds=seconds, power=1.3)
    A.mood("angry")
    B.mood("angry")
    L = Lens(s, A, B)
    L.both(0, (-16, 12), 4, 38, -6, size="waist", fill=0.9)
    s.film(seconds, "waist", high=5, fov=34, roll=-10 * L.k, how="even", fill=0.94)
    s2 = f.shot(1.9, "swept away")
    B, A = _pair(f, s2, b, a, 3.0, stance=(None, None))
    s2.trade(B, A, 0.3, "low", "miss", _near(B, A), power=1.2, step=0)
    shin = "left-shin" if Lens(s2, B, A).toward(A) > 0 else "right-shin"
    B.touch(_near(B, A) + "-foot", 0.3, (A, shin), hold=0.08, ease_in=0.12, ease_out=0.2, assist=0.6)
    A.knock_down(0.32, power=1.0, stay=0.2)
    A.get_up(1.12, 0.66, "kip")  # down, and up again in one go
    s2.mark("hit", 0.3, who=b.id, on=a.id, spot=shin, power=1.2, way="low")
    A.mood("hurt", 0.3)
    A.mood("angry", 1.2)
    B.mood("focus")
    L = Lens(s2, B, A)
    L.both(0, 10, -4, 46, 5)
    L.track(0.3, 1.1, (14, 26), (-4, 1), 46, (7, 5), fill=0.88)
    L.both(1.9, 34, 4, 44, 2, "even", fill=0.90)
    return [s, s2]


@beat("a long weapon drives somebody back against the wall and its point goes in beside the head; they look at it, grin and kick the other one away. a needs a weapon, the place a wall")
def pin(f: Fight, a, b) -> list[Shot]:
    if not _armed(a):
        raise FlameError(f"{a.id} has nothing to pin somebody with.", "no-weapon", fix=f'Call f.arms({a.id}, "spear") before it.')
    s = f.shot(2.0, "to the wall")
    A, B = _pair(f, s, a, b, 6.6, stance=(None, _ready(b)))
    L = Lens(s, A, B)
    far, shift = _stretch(f, B, L, (0, 1, -1.75), 4.9)  # where there is wood beside the head, and not a window or an open door
    if far is None:
        raise FlameError("There is no wall near enough to be pinned to.", "no-wall", fix='Fight in f.place("train"), set up walls with f.box, or use f.assault(a, b) instead.')
    p = np.array(B.at(0.0))
    p = p + L.along * shift
    wall = p - L.side * (far - 0.62)  # with the back against it
    s.cut(A, B, 0.24, "across", "back", power=1.1, step=0.2)
    B.walk_to(0.62, tuple(wall), 0.3, face=heading((0, 0), tuple(L.side)))
    q = wall + L.side * 5.4 - L.along * 1.6
    A.walk_to(0.62, tuple(q), 0.3, face=heading(tuple(q), tuple(wall)))
    A.stab(0.78, power=1.5, hold=0.7)
    # past the side of the head that is turned away from the camera: the face stays free, and the steel is seen in the wood beside it
    A.touch("right", 0.78, _spot(wall + L.side * 2.6 - L.along * 1.7, 4.2), hold=0.62, ease_in=0.1, assist=0.5, keep=True, aim=_spot(wall - L.side * 0.5 - L.along * 1.75, 4.95))
    flat = {"lean": -8, "bend": -6, "l_raise": -10, "r_raise": -10, "l_out": 15, "r_out": 15, "l_elbow": 8, "r_elbow": 8}  # low: no sleeve before the point in the wood
    flat["r_out" if float(np.array([L.side[1], -L.side[0]]) @ L.along) < 0 else "l_out"] = -10  # he leans away from it, and that would lift the arm on this side in front of it
    B.keys([(0.70, "stop", {"y": -0.2, **flat}), (0.78, "snap", {"tilt": -12, "side": -10, "cock": -16, "y": -0.5, **flat}), (1.42, "stop", {"tilt": -11, "side": -9, "cock": -8, "look": 14 * (1 if L.k > 0 else -1), "y": -0.52, **flat, "nod": -8})], back=0.1)
    s.trade(B, A, 1.6, "front", "take", _near(B, A), power=1.3, step=0)  # and out from the wall with one foot
    out_ = {"y": -0.5, "lean": -6, "bend": -4, "w_hold": 1, "w_plane": 80, "w_reach": 0.9, "l_raise": 30, "l_out": 40}
    up_ = {"w_hold": 1, "w_plane": 80, "w_reach": 0.9, "w_high": 0.4}
    A.keys([(1.42, "stop", {**out_, "w_angle": 30}), (1.56, "snap", {**out_, "w_angle": 104, "w_high": 0.5}), (1.8, "stop", {**out_, "w_angle": 96, "w_high": 0.2, "lean": 16})], back=0.3)  # the point is out of the wood and up before the foot lands: nobody stands before a blade
    A.keys([(1.62, "stop", {**up_, "w_angle": 108}), (2.0, "stop", {**up_, "w_angle": 98})], back=None, start=1.605)
    A.skid(1.64, back=6.0, seconds=0.4)
    s.shake(1.6, 0.6)
    s.mark("stuck", 0.78, who=a.id, power=1.4)
    s.shake(0.78, 0.7)
    B.mood("wide", 0.4)
    B.mood("grin", 1.25)
    B.mood("shout", 1.5)
    A.mood("shout")
    A.mood("pain", 1.6)
    side = far - 0.62  # studs from their line to the wall
    b0 = float((p - L.p) @ L.along)  # where he stands against it
    L.cam((0, (8.2, 2.6, b0 * 0.5), (0, 3.2, b0 * 0.5), 48, 6), (0.45, (7.0, 2.4, b0 * 0.5 + 0.6), (-1.6, 3.2, b0 * 0.7), 48, 5, "even"), (0.70, (-side + 7.8, 3.3, b0 + 1.5), (-side + 1.0, 3.8, b0 - 0.9), 46, -6, "in"), (1.36, (-side + 6.6, 3.8, b0 + 1.1), (-side + 0.8, 4.05, b0 - 0.9), 40, -8, "out"), (1.6, (-side + 7.6, 2.8, b0 + 4.6), (-side + 2.0, 3.2, b0 - 0.8), 46, -5, "whip"), (2.0, (-side + 9.0, 2.7, b0 + 4.8), (-side + 4.0, 3.0, b0 - 1.4), 48, -3, "out"))
    return [s]


def _spot(p, up: float) -> tuple[float, float, float]:
    return float(p[0]), float(up), float(p[1])


def _wall(f: Fight, act: Act, way: np.ndarray, high: float | None = None, along: float = 0.0) -> float | None:
    """How far it is from somebody to a wall in a direction on the floor. A window, a curtain or a lamp in it is not the wall, so several heights are asked; `high` asks
    only that one, `along` so far to the side of them."""
    u = np.array([way[1], -way[0]]) * along
    x, z = act.at(0.0)[0] + u[0], act.at(0.0)[1] + u[1]
    found = sorted(d for d in (_ray(f, act, (x, h, -z), way) for h in ((high,) if high else (1.2, 2.2, 3.0, 4.4, 5.4))) if d is not None)
    return found[(len(found) - 1) // 2] if found else None


def _stretch(f: Fight, act: Act, L: Lens, spots, high: float | None = None) -> tuple[float | None, float]:
    """(how far the wall behind them is, how far along they have to go for it): the nearest place at which there is wall at every one of `spots` (studs along from them), and
    not an open door, a compartment or a window (`high` = at that height as well)."""
    k = float(np.sign(np.array([-L.side[1], L.side[0]]) @ L.along)) or 1.0
    way = -L.side
    row = {d: _wall(f, act, way, None, k * d) for d in range(-14, 15)}
    near = min((x for x in row.values() if x is not None and x > 1.5), default=None)
    if near is None:
        return None, 0.0
    fits = lambda x: x is not None and abs(x - near) < 0.7
    for d in sorted(range(-8, 9), key=abs):
        at = None if high is None else _wall(f, act, way, high, k * (d + spots[-1]))
        if all(fits(row.get(round(d + q))) for q in spots) and (high is None or at is not None and abs(at - near) < 0.3):  # a window lies only a little deeper than the wood round it
            return near, float(d)
    return row[0], 0.0


def _ray(f: Fight, act: Act, p, way) -> float | None:
    from flame.xform import euler_yxz
    p, v = np.array(p, float), np.array([way[0], 0.0, -way[1]])
    best = None
    for q in f.props:
        if q.get("shape") or q.get("tag") in act.shot.without:
            continue
        R, h = euler_yxz(q["rotation"]), np.array(q["size"], float) / 2
        a, u = R.T @ (p - np.array(q["position"], float)), R.T @ v
        with np.errstate(divide="ignore", invalid="ignore"):
            x = np.sort(np.stack([(-h - a) / u, (h - a) / u]), 0)
        near, far = np.nanmax(x[0]), np.nanmin(x[1])
        if 0 < near < far and near < 24 and (best is None or near < best):
            best = float(near)
    return best


@beat("up the wall in three steps, over in the air under the ceiling, and down point first; the other one rolls out from under it and the weapon is stuck in the floor. a needs a weapon")
def dive(f: Fight, a, b) -> list[Shot]:
    if not _armed(a):
        raise FlameError(f"{a.id} has no weapon to come down with.", "no-weapon", fix=f'Call f.arms({a.id}, "spear") before it, or use f.chase({a.id}, {b.id}) with bare hands.')
    s = f.shot(1.0, "up the wall")
    A, B = _pair(f, s, a, b, 14.0, stance=(None, _ready(b)))
    L = Lens(s, A, B)
    far, shift = _stretch(f, A, L, (0, 1.5, 3.5, 5.5, 7))  # he runs along it: no door may stand open there
    if far and shift:
        A, B = (s.put(w, tuple(np.array(X.at(0.0)) + L.along * shift), X.faces(0.0), stance=q) for w, X, q in ((a, A, None), (b, B, _ready(b))))
        L = Lens(s, A, B)
    if far:
        k = 1 if L.toward(A) > 0 else -1  # which side of the body the wall is on: right is positive
        p = np.array(A.at(0.0))
        out = max(1.0, far - 1.9)  # the hips stay a leg's length away from it
        lie = {"tilt": 66 * k, "lean": 10, "bend": 12, "nod": -6, "look": 34 * k}
        A.keys([(0.0, "stop", {"y": -0.9, "lean": 34, "bend": 18, **TRAILING}), (0.12, "flow", {"y": 0.2, **lie, "tilt": 26 * k, **TRAILING}), (0.26, "flow", {"y": 2.0, **lie, **TRAILING, "l_raise": 60}), (0.42, "flow", {"y": 3.6, **lie, "tilt": 74 * k, **TRAILING, "l_raise": -20}), (0.56, "flow", {"y": 4.7, **lie, "tilt": 78 * k, "bend": 26, **TRAILING, "l_raise": 50}),
                (0.68, "flow", {"y": 5.6, "tilt": 30 * k, "lean": -30, "bend": -24, "nod": -20, "look": 0, "l_raise": 120, "l_out": 40, "l_elbow": 10, **HIGH, "w_plane": 30, "w_angle": 40}), (1.0, "flow", {"y": 5.4, "tilt": 0, "lean": 24, "bend": 10, "nod": 20, "look": 0, "l_raise": 100, "l_out": 50, "l_elbow": 10, **HIGH, "w_plane": 24, "w_angle": 48})], back=None, start=0.0)  # across over the head: upright it would be in the ceiling
        A.go(0.0, 0.14, 1.2, out * k, ease="even")
        A.go(0.14, 0.44, 5.6, 0, ease="even")
        A.go(0.58, 0.42, 3.0, -out * 0.8 * k, ease="even")
        for i in range(4):  # four steps on it, one foot after the other
            t, foot = 0.13 + 0.12 * i, ("right", "left")[i % 2]
            q = p + L.along * (1.6 + 1.35 * i) - L.side * (far - 0.12)
            A.touch(foot + "-foot", t, _spot(q, 0.9 + 1.15 * i), hold=0.08, ease_in=0.07, ease_out=0.07, assist=0.25, gap=0.0)
            s.mark("puff", t, where=_spot(q, 0.9 + 1.15 * i), power=0.8, normal=tuple(float(x) for x in (L.side[0], 0.0, -L.side[1])))
        for foot, x in (("left", -0.45), ("right", 0.45)):
            A.foot(foot, 0.0, 0.1, f.spot(x, 0.8 if x > 0 else -0.6, 0.3, pitch=0, air=True), 0.0)
            A.foot(foot, 0.62, 0.2, f.spot(x, -0.6 + 0.9 * (x > 0), 0.5, pitch=40, air=True), 0.0)
        s.mark("puff", 0.6, where=_spot(p + L.along * 7.0 - L.side * (far - 0.12), 5.4), power=1.8, normal=tuple(float(x) for x in (L.side[0], 0.0, -L.side[1])))
    else:
        A.jump(0.2, height=5.5, forward=9.0, way="flip", air=0.7)
    A.mood("shout")
    B.mood("wide", 0.4)
    z = far or 6.0  # from in front, so that the body lies across the picture and the feet are seen on the wall
    L.cam((0, (0.6, 1.3, 14.5), (-z * 0.34, 3.0, 0.0), 40, 5), (0.5, (0.8, 1.2, 15.5), (-z * 0.55, 5.2, 5.0), 42, -7, "even"), (1.0, (0.4, 1.2, 18.0), (-z * 0.2, 5.6, 8.6), 50, -4))
    s2 = f.shot(1.2, "point first")
    B, A = _pair(f, s2, b, a, 4.6, stance=("crouch", None))
    down = {"w_plane": 89, "w_reach": 1.0, "w_high": 0.2, "w_lag": -34}
    long, there = max(p[1] + p[0][2] / 2 for p in WEAPONS[A.weapon][0]), np.array(B.at(0.0))
    stuck = {**down, "y": -1.1, "lean": 28, "bend": 24, "w_angle": 8, "nod": 14}
    tug = {**stuck, "lean": 6, "bend": 32, "fwd": -0.4, "nod": 0, "w_angle": 10}
    A.keys([(0.0, "stop", {**down, "y": 4.8, "lean": 30, "bend": 24, "w_angle": 60, "w_lag": -70, "w_reach": 0.9, "w_high": 0.3}), (0.33, "hit", {**down, "y": -0.8, "lean": 26, "bend": 22, "w_angle": 14, "nod": 14}), (0.42, "stop", stuck), (0.60, "stop", {**stuck, "y": -1.2}), (0.70, "hit", tug), (0.84, "stop", {**stuck, "lean": 24}), (0.94, "hit", {**tug, "lean": 2, "fwd": -0.5}), (1.2, "stop", {**stuck, "nod": -24, "look": 0})], back=None, start=0.0)
    for foot, x in (("left", -0.5), ("right", 0.5)):
        A.foot(foot, 0.0, 0.02, f.spot(x, -0.2, 0.7, pitch=40, air=True), 0.0)
        A.foot(foot, 0.2, 0.13, None, 0.0)
    A.go(0.0, 0.33, 1.9, ease="even")
    A.tremble(0.70, 0.12, 0.9)
    A.tremble(0.94, 0.14, 1.1)
    L = Lens(s2, B, A)
    away = heading((0, 0), tuple(-L.along))
    B = s2.put(b, B.at(0.0), away, stance="crouch")
    L = Lens(s2, B, A)
    tip = _spot(there + L.along * 0.5 + L.side * 0.6, -0.25)
    A.touch("right", 0.33, lambda i: s2.where(tip, i) + unit(np.array([0, 1.0, 0]) + unit((s2.frames(A, i)["Waist"].p - s2.where(tip, i)) * [1, 0, 1]) * 0.62) * long * 0.97, hold=0.72, ease_in=0.12, ease_out=0.14, assist=0.6, gap=0, keep=True, aim=tip)
    A.touch("left", 0.40, lambda i: s2.where((A, "blade", -0.8), i), hold=0.62, ease_in=0.1, ease_out=0.14, assist=0.3, gap=0)
    B.roll(0.0, forward=6.6, seconds=0.38)  # out from under it, away from the one who comes down: the point goes in where he stood
    B.walk_to(0.80, tuple(there - L.along * 7.6), 0.22, face=away + 180)
    B.mood("grin", 0.8)
    A.mood("shout")
    A.mood("angry", 0.5)
    B.mood("wide")
    s2.mark("stab", 0.33, who=a.id, power=1.8)
    s2.mark("slam", 0.34, where=tip, power=0.8)
    s2.shake(0.33, 1.1)
    s2.slow(0.29, 0.35, 0.3)
    L.track(0, 1.2, (-10, 6), (-2, 3), 50, (7, 3), fill=0.96)
    return [s, s2]


@beat("both hands on one weapon: they wrestle for it, it is torn away, flies past the camera and stays lying there. a loses it to b")
def disarm(f: Fight, a, b) -> list[Shot]:
    w = _armed(a)
    if not w or max(p[1] for p in WEAPONS[w][0]) < 1.2:
        raise FlameError(f"{a.id} holds nothing long enough to be grabbed.", "no-weapon", fix=f'Call f.arms({a.id}, "spear") before it, or use f.grapple({a.id}, {b.id}).')
    s = f.shot(2.1, "both hands on it")
    B, A = _pair(f, s, b, a, 5.4, stance=(_ready(b), None))
    if B.weapon:
        B.wield(None, -1)
    A.stab(0.33, power=1.0)
    s.wrestle(A, B, 0.33, seconds=0.92, sway=1.25)
    mine = {"w_hold": 1, "w_plane": 90, "w_angle": 180, "w_lag": 0, "w_reach": 1.1, "w_high": 0.0}  # it is his now, and everybody sees it: point behind him, as it lay when they pulled
    B.keys([(1.29, "stop", {"turn": 40, "twist": 30, "lean": -4, "l_raise": 90, "r_raise": 90, "l_out": 30, "r_out": -20, "l_elbow": 30, "r_elbow": 60, "y": -0.5, **mine, "w_hold": 0}), (1.42, "snap", {"turn": -60, "twist": -40, "lean": 6, "l_raise": 100, "r_raise": 90, "l_out": -20, "r_out": 80, "l_elbow": 20, "r_elbow": 10, "y": -0.55, **mine}), (1.56, "stop", {"turn": -66, "twist": -44, "lean": -2, "l_raise": 90, "r_raise": 130, "l_out": -10, "r_out": 60, "l_elbow": 30, "r_elbow": 40, "y": -0.4, **mine, "w_high": 0.5, "w_angle": 170}), (1.68, "snap", {"turn": -56, "twist": -48, "lean": 4, "l_raise": 70, "r_raise": 40, "l_out": 10, "r_out": 70, "l_elbow": 40, "r_elbow": 10, "y": -0.6}), (2.1, "stop", {"turn": -40, "twist": -30, "lean": 7, "l_raise": 60, "r_raise": 50, "l_out": 10, "r_out": 60, "l_elbow": 50, "r_elbow": 40, "y": -0.7})], back=None)
    A.wield(None, 1.30)  # one jerk, and it has changed hands
    B.wield(w, 1.30)
    B.wield(None, 1.64)
    A.hurt(1.33, "body", 1.2)
    A.skid(1.40, back=3.2, seconds=0.34)
    A.stance(1.62, "fight", 0.24)  # caught, and the hands are up again
    L = Lens(s, B, A)
    p, face = np.array(B.at(0.0)), heading((0, 0), tuple(-L.along))
    line = lambda side, up, along: _spot(p + L.side * side + L.along * along, up)
    s.thing(w, [(1.64, line(0.6, 4.2, -1.8), (0, face, 0)), (1.72, line(-1.6, 5.0, -4.0), (30, face, 0)), (1.81, line(-4.5, 2.5, -6.9), (56, face, 0)), (1.84, line(-4.8, 2.2, -7.2), (58, face, 0)), (1.90, line(-4.8, 2.2, -7.2), (51, face, 0)), (2.1, line(-4.8, 2.2, -7.2), (415, face, 0))], weapon=w, stays=True, out_of=B)  # and away with it, over the shoulder, point first into the floor, beside the way both still have to run
    s.mark("stab", 1.83, where=line(-4.8, 0.05, -7.6), power=0.9)
    s.mark("torn away", 1.33, who=b.id, power=1.0)
    a.last.weapon = None
    A.mood("angry")
    A.mood("wide", 1.34)
    B.mood("angry")
    B.mood("grin", 1.45)
    L.track(0, 1.2, (-6, 8), (0, 3), 42, (4, -3), fill=0.96)
    L.both(1.42, 8, 0, 48, -4, "in", fill=0.70)
    L.both(2.1, 4, 1, 50, 0, "out", fill=0.66, shift=(0, 0, 0))
    return [s]


@beat("somebody on the ropes finds something on the floor, flips it up with the toe and catches it in time to stop the next blow. a picks up, b attacks")
def snatch(f: Fight, a, b, weapon: str = "rod") -> list[Shot]:
    _pick(WEAPONS, weapon, "weapon")
    s = f.shot(0.8, "something on the floor", plain=True)
    A, B = _pair(f, s, a, b, 15.0, weapon=(False, None), stance=("tired", _ready(b)))
    L = Lens(s, A, B)
    p = np.array(A.at(0.0))
    on = p + L.along * 1.9 + L.side * 0.5
    yaw = heading((0, 0), tuple(L.side))
    A.keys([(0.0, "stop", {"nod": 26, "lean": 10, "bend": 14}), (0.44, "stop", {"nod": 32, "lean": 12, "bend": 16}), (0.58, "snap", {"nod": 30, "lean": 6, "bend": 8}), (0.8, "stop", {"nod": 28, "lean": 6, "bend": 8})], back=None, start=0.0)
    A.foot("right", 0.40, 0.2, f.spot(0.3, 1.8, 0.12, pitch=-10), 0.3)
    s.thing(weapon, [(0.0, _spot(on, 0.14), (0, yaw, 0)), (0.8, _spot(on, 0.14), (0, yaw, 0))], weapon=weapon)
    s.take_up(weapon)
    A.mood("hurt")
    A.mood("focus", 0.45)
    L.cam((0, (3.4, 1.0, 4.6), (0.4, 0.7, 1.6), 44, 6), (0.8, (3.0, 0.9, 4.2), (0.3, 1.0, 1.4), 40, 7, "even"))
    s2 = f.shot(1.35, "up it goes")
    A, B = _pair(f, s2, a, b, 13.0, weapon=(weapon, None), stance=(None, _ready(b)))
    L = Lens(s2, A, B)
    _toe(s2, A, L, weapon)
    q = np.array(B.at(0.0))
    B.travel(0.3, tuple(q - L.along * 6.4), 0.55, "sprint", ready=False)
    if B.weapon:
        s2.clash(B, A, 1.0, ("down", "down"), step=0.16, power=1.6)
    else:
        s2.cut(A, B, 1.0, "across", "take", power=1.4, step=0.2)
    s2.shake(1.0, 0.8)
    A.mood("focus")
    A.mood("grin", 0.5)
    B.mood("shout")
    L.cam((0, (3.6, 1.8, 6.4), (0.2, 2.6, 0.6), 48, 5), (0.52, (3.4, 2.2, 5.8), (0.1, 3.6, 0.4), 46, 6, "even"))
    L.track(0.86, 1.35, (0, 12), (0, 3), 46, (4, -3), fill=0.92)
    return [s, s2]


@beat("a fast bout with weapons: steel on steel, once high and once low, a sweep at the legs that is jumped, a thrust that drives the other one back. Both need a weapon")
def duel(f: Fight, a, b) -> list[Shot]:
    for x in (a, b):
        if not _armed(x):
            raise FlameError(f"{x.id} holds no weapon.", "no-weapon", fix=f'Call f.arms({x.id}, "sword") before it, or use f.flurry(a, b) for bare hands.')
    s = f.shot(2.5, "steel on steel")
    A, B = _pair(f, s, a, b, 6.8)
    s.clash(A, B, 0.28, ("down", "down"), step=0.2, power=1.0)
    s.clash(B, A, 0.66, ("back", "back"), step=0.2, power=1.0)
    s.clash(A, B, 1.02, ("across", "down"), step=0.2, power=1.2)
    s.cut(A, B, 1.42, "across", "hop", power=1.2, step=0)
    s.cut(A, B, 1.9, "stab", power=1.5, step=0.26)
    B.keys([(1.66, "stop", {"y": -0.8, "lean": 4, "bend": 0, "twist": -20}), (1.86, "snap", {"y": -0.6, "lean": 16, "bend": -6, "nod": -4, "twist": -34, "r_raise": 158, "r_out": 24, "r_elbow": 70, "l_raise": 60, "l_out": 10, "l_elbow": 40})], back=None, start=1.56)  # he comes with a blow of his own, and runs into the point
    B.go(1.72, 0.17, 0.9, ease="in")
    B.skid(1.96, back=9.0, seconds=0.5)
    A.mood("angry")
    B.mood("angry")
    B.mood("shout", 1.66)
    B.mood("hurt", 1.9)
    s.slow(1.88, 1.93, 0.25)
    s.shake(1.9, 1.0)
    L = Lens(s, A, B)
    L.track(0, 2.5, (-16, 22), (0, 4), 46, (-5, 6), fill=0.92)
    return [s]


@beat("a sword dance in one long take, both whole in the picture from the side: a whirls and strikes without a stop, over, under and right over the head of the other one, who meets every cut. Both need a weapon")
def dance(f: Fight, a, b) -> list[Shot]:
    for x in (a, b):
        if not _armed(x):
            raise FlameError(f"{x.id} holds no weapon.", "no-weapon", fix=f'Call f.arms({x.id}, "sword") before it, or use f.flurry(a, b) for bare hands.')
    s = f.shot(5.6, "sword dance")
    A, B = _pair(f, s, a, b, 8.6)
    # a whole turn brings the first cut: whoever strikes keeps turning the same way, and every cut is the wind-up of the next
    A.close(0.44, B, 6.2, 0.4)
    A.spin_slash(0.36, seconds=0.42)
    s.clash(A, B, 0.62, ("back", "back"), step=0.16, power=1.1)
    B.go(0.66, 0.2, -1.0, ease="out")
    s.cut(A, B, 1.14, "across", "duck", power=1.2, step=0.24)
    s.clash(B, A, 1.62, ("up", "down"), step=0.22, power=1.2)  # out of the crouch, from below
    A.go(1.66, 0.18, -0.9, ease="out")
    # over the head, in one leap, and down behind the back
    up, far = 2.12, float(np.hypot(*(np.array(A.at(2.1)) - np.array(B.at(2.1)))))
    A.jump(up, height=5.6, way="flip", air=0.62)
    A.go(up - 0.03, 0.68, far + 5.4, 0, 180, ease="even")  # half a turn on the way: he lands with his face to the other one
    B.dodge(up + 0.24, "duck", far=0.8)
    B.go(up + 0.40, 0.3, 0, 0, -180, ease="smooth")
    B.steps(up + 0.40, 0.3)
    s.clash(B, A, 3.16, ("over", "up"), step=0.24, power=1.3)
    s.clash(A, B, 3.62, ("back", "back"), step=0.2, power=1.1)
    s.cut(A, B, 4.12, "across", "hop", power=1.2, step=0.2)
    s.clash(A, B, 4.72, ("over", "up"), step=0.26, power=2.0)
    A.skid(4.80, back=4.5, seconds=0.5)
    B.skid(4.80, back=6.0, seconds=0.55)
    A.mood("grin")
    B.mood("angry")
    A.mood("shout", 4.5)
    B.mood("shout", 4.55)
    A.mood("grin", 5.0)
    B.mood("angry", 5.0)
    s.slow(4.74, 4.80, 0.25)
    s.shake(4.72, 0.9)
    L = Lens(s, A, B)
    L.track(0, up + 0.26, (-22, 6), (2, 3), 44, (-3, 0), every=0.2, fill=0.72)
    L.a, L.b = B, A  # they have changed places: the camera stays on its side
    L.track(up + 0.40, 5.6, (4, 26), (3, 4), 44, (0, 3), every=0.2, fill=0.74)
    return [s]


@beat("a tackle: the shoulder goes in low, both fly and hit the floor, the blade comes down beside the face, the one below grins and throws the other one over the head. a jumps at b")
def pounce(f: Fight, a, b) -> list[Shot]:
    s = f.shot(0.92, "off the feet")
    A, B = _pair(f, s, a, b, 9.0, stance=("fight", _ready(b)))
    L = Lens(s, A, B)
    c = L.toward(B)
    A.close(0.26, B, 2.3, 0.26, ease="in")
    low = {"y": -1.0, "lean": 52, "bend": 16, "nod": -34, "w_hold": 0, "r_raise": 74, "r_out": 30, "r_elbow": 40, "l_raise": 80, "l_out": 20, "l_elbow": 60}
    A.keys([(0.0, "stop", {**low, "lean": 40, "y": -0.7, "r_raise": 20}), (0.24, "hit", {**low, "look": -16 * c}), (0.46, "flow", {**low, "y": 0.5, "lean": 66, "nod": -44, "look": -30 * c}), (0.68, "hit", {**low, "y": -1.1, "lean": 66, "nod": -44, "look": -30 * c}), (0.80, "flow", {**low, "y": -0.9, "lean": 50, "nod": -34, "look": -30 * c}), (0.92, "stop", {**low, "y": -0.8, "lean": 42, "nod": -26, "look": -24 * c})], back=None, start=0.0)
    A.go(0.26, 0.42, 7.6, 0, ease="even")
    A.go(0.68, 0.24, 1.8, 0, ease="out")
    air = {"l_raise": 96, "l_out": 46, "l_elbow": 20, "r_raise": 84, "r_out": 54, "r_elbow": 24}
    B.go(0.26, 0.42, -7.6, 0, ease="even")
    B.go(0.68, 0.24, -1.8, 0, ease="out")
    B.keys([(0.18, "stop", {"y": -0.3, "nod": 4, "l_raise": 60, "r_raise": 40, "l_elbow": 60, "r_elbow": 60}), (0.26, "hit", {"y": -0.2, "lean": 16, "bend": 44, "nod": 26, "look": 10 * c, **air}), (0.46, "flow", {"y": 0.7, "lean": -40, "bend": 26, "nod": 10, "look": 30 * c, **air}), (0.68, "hit", {"y": -2.35, "lean": -84, "bend": -10, "nod": -16, "look": 36 * c, "l_raise": 130, "l_out": 60, "l_elbow": 10, "r_raise": 120, "r_out": 66, "r_elbow": 10}), (0.78, "flow", {"y": -2.0, "lean": -78, "bend": 16, "nod": 14, "look": 36 * c, "l_raise": 90, "l_out": 70, "r_raise": 80, "r_out": 70}), (0.92, "stop", {"y": -2.42, "lean": -88, "bend": 0, "nod": 0, "look": 30 * c, "l_raise": 40, "l_out": 60, "l_elbow": 14, "r_raise": 40, "r_out": 64, "r_elbow": 14})], back=None, start=0.0)
    for X, at in ((A, 0.30), (B, 0.24)):
        for foot, x in (("left", -0.6), ("right", 0.6)):
            X.foot(foot, at, 0.14, f.spot(x, (-1.9 if X is A else 1.9) + 0.4 * x, 0.6, pitch=30 if X is A else 0, air=True), 0.0)
            X.foot(foot, 0.62, 0.12, f.spot(1.5 * x, -1.5 + 0.3 * x, 0.12, pitch=62, air=True) if X is A else f.spot(x * 2.7, 2.3 + 0.3 * x, yaw=-30 * x), 0.0)  # the legs fall apart: the other face is between them and not behind a shoe
    s.mark("hit", 0.26, who=a.id, on=b.id, where=(B, "chest", (0, 0.1, 0.1)), power=1.1)
    s.mark("land", 0.68, who=b.id, power=1.8)  # dust and a floor that shakes, but no hole: he lies there for the next shots, and what is broken would stand through him
    if B.weapon:  # what was in the hand is knocked out of it, and lies there until somebody wants it
        w, p = B.weapon, np.array(B.at(0.0))
        b.lost, face = w, heading((0, 0), tuple(L.side))
        go = lambda side, up, along: _spot(p + L.side * side + L.along * along, up)
        B.wield(None, 0.27)
        s.thing(w, [(0.27, go(-1.8, 3.8, 0.2), (30, face, 0)), (0.42, go(-3.3, 5.4, -1.2), (200, face + 40, 0)), (0.58, go(-4.2, 3.6, -2.6), (330, face + 80, 0)), (0.70, go(-4.6, 0.16, -3.4), (360, face + 100, 0)), (0.78, go(-4.8, 0.5, -3.8), (364, face + 110, 0)), (0.86, go(-4.9, 0.16, -4.0), (360, face + 114, 0))], weapon=w, stays=True, out_of=B)
        b.last.weapon = None
    s.shake(0.26, 0.5)
    s.shake(0.68, 0.9)
    A.mood("shout")
    B.mood("wide")
    B.mood("hurt", 0.26)
    L.track(0, 0.92, (12, 30), (2, 9), 48, (4, 5), fill=0.96)
    s.tune(10, 8)
    s2 = f.shot(1.15, "beside the face")
    B, A = _pair(f, s2, b, a, 3.2, stance=("lying", "kneel"))
    p, y = np.array(B.at(0.0)), heading(B.at(0.0), A.at(0.0))
    u = np.array([-math.sin(math.radians(y)), math.cos(math.radians(y))])
    L = Lens(s2, B, A)
    q = p - u * 0.5  # astride: one knee on each side of the hips, the face over the other face
    A = s2.put(a, tuple(q), heading(tuple(q), tuple(p - u * 4.0)), stance="crouch")
    for foot, x in (("left", -1.9), ("right", 1.9)):  # as wide as the chest between them
        A.foot(foot, 0.0, 0.02, f.spot(x, -0.9, 0.1, pitch=40), 0.0)
    over = {"y": -0.3, "lean": 44, "bend": 24, "nod": -24, "fwd": 0.0, "w_hold": 0, "l_raise": 40, "l_out": 34, "l_roll": 10, "l_elbow": 30}
    c = L.toward(B)  # the blade goes in a hand before the eyes, the face turns to it and to the camera
    down = lambda up: _spot(p - u * 3.8 + L.side * 1.25, up)
    A.keys([(0.0, "stop", {**over, "y": -0.2, "lean": 16, "bend": 0, "nod": 6, "r_raise": 168, "r_out": 8, "r_elbow": 40}), (0.14, "stop", {**over, "y": -0.1, "lean": 8, "bend": -10, "nod": 14, "r_raise": 178, "r_out": 8, "r_elbow": 50}), (0.27, "hit", {**over, "r_raise": 70, "r_elbow": 14}), (0.6, "stop", {**over, "lean": 47, "r_raise": 70, "r_elbow": 14}), (1.15, "stop", {**over, "lean": 45, "nod": -34, "r_raise": 70, "r_elbow": 14})], back=None, start=0.0)
    A.touch("right", 0.27, down(1.95), hold=1.6, ease_in=0.1, assist=0.4, gap=0, aim=down(-0.6))
    n = "l" if c > 0 else "r"  # and the arm on the camera's side lies flat
    flat = {f"{n}_raise": 0, f"{n}_out": 14, f"{n}_elbow": 8}
    B.keys([(0.0, "stop", {"look": 0, **flat}), (0.2, "stop", {"look": 0, **flat}), (0.29, "snap", {"look": 62 * c, "nod": 8, **flat}), (0.66, "stop", {"look": 52 * c, "nod": 8, **flat}), (0.78, "stop", {"look": 16 * c, "nod": 26, **flat}), (1.15, "stop", {"look": 12 * c, "nod": 30, **flat})], back=None, start=0.0)
    A.tremble(0.34, 0.8, 1.0)
    B.mood("wide")
    B.mood("closed", 0.2)
    B.mood("wide", 0.42)
    B.mood("grin", 0.76)
    A.mood("shout")
    A.mood("angry", 0.6)
    s2.mark("stab" if A.weapon else "stomp", 0.27, where=down(0.05), power=1.0)
    s2.shake(0.27, 0.7)
    k = L.side
    s2.cam((0, _spot(p + k * 7.4 - u * 5.6, 3.0), _spot(p - u * 2.8, 2.9), 50, 4 * L.k), (0.24, _spot(p + k * 6.4 - u * 5.2, 2.2), _spot(p - u * 3.0, 2.0), 46, 7 * L.k, "in"), (0.33, _spot(p + k * 5.4 - u * 4.1, 1.5), _spot(p - u * 3.3 + k * 0.4, 1.25), 38, 9 * L.k, "out"), (0.74, _spot(p + k * 5.0 - u * 3.9, 1.4), _spot(p - u * 3.3 + k * 0.4, 1.25), 36, 10 * L.k, "even"), (1.15, _spot(p + k * 6.0 - u * 5.4, 1.5), _spot(p - u * 2.9, 1.8), 42, 8 * L.k))  # in with the blade: the edge and the eye fill the picture, then back out to both faces
    s2.tune(8, 6)
    s3 = f.shot(1.45, "over the head he goes")
    B, A = _pair(f, s3, b, a, 3.2, stance=("lying", "crouch"))
    y = heading(B.at(0.0), A.at(0.0))
    p, u = np.array(B.at(0.0)), np.array([-math.sin(math.radians(y)), math.cos(math.radians(y))])
    A = s3.put(a, tuple(p - u * 0.5), y + 180, stance="crouch")  # still astride, as in the picture before
    for foot, x in (("left", -1.9), ("right", 1.9)):
        A.foot(foot, 0.0, 0.02, f.spot(x, -0.9, 0.1, pitch=40), 0.0)
    A.keys([(0.0, "stop", {**over, "lean": 45, "nod": -34, "r_raise": 70, "r_elbow": 14}), (0.14, "stop", {**over, "lean": 34, "nod": -30, "r_raise": 40, "r_out": 60, "r_elbow": 20, "l_raise": -10, "l_out": 70, "l_elbow": 20})], back=None, start=0.0)  # the weight comes off the hands: both arms go out, and the face is free
    B.keys([(0.0, "stop", {"look": 12 * c, "nod": 30, **flat})], back=0.12, start=0.0)
    s3.flip_over(B, A, 0.17, far=9.0, height=3.6, air=0.58)
    B.stance(0.80, "fight", 0.3)
    B.get_up(0.62, 0.86)  # over one side, a hand and a foot down, and up into the guard
    A.mood("wide", 0.2)
    A.mood("pain", 0.8)
    B.mood("shout")
    s3.shake(0.82, 0.8)
    L = Lens(s3, B, A)
    L.track(0, 0.86, (0, 10), (3, 2), 48, (3, -3), fill=0.86)  # both in the picture from the feet in the belly to the floor
    L.both(1.45, 12, 3, 48, 0, "even", fill=0.88)
    s3.tune(0, 0)  # from the side, whoever's face that costs: a throw is an outline
    return [s, s2, s3]


@beat("both palms land and both feet kick back: the two are thrown apart, and one of them goes through what is behind. a pushes, b flies; into = wall or floor for b")
def burst(f: Fight, a, b, into: str = "wall") -> list[Shot]:
    s = f.shot(1.0, "both palms")
    A, B = _pair(f, s, a, b, 6.4, weapon=(False, None), stance=("fight", _ready(b)))
    A.keys([(0.0, "stop", {"y": -0.9, "lean": 30, "bend": 16, "turn": 0, "twist": 0, **arm("hip", elbow=120)}), (0.26, "stop", {"y": -1.0, "lean": 20, "bend": 10, "turn": 0, "twist": 0, **arm("hip", elbow=130)})], back=0.1, start=0.0)
    A.close(0.40, B, 4.7, 0.34)
    s.blast(A, B, 0.42, back=17, height=2.2, air=0.62, land="feet", step=0.0, power=2.0)
    A.mood("shout")
    B.mood("angry")
    B.mood("hurt", 0.42)
    s.impact(0.465, 0.9)
    s.shake(0.42, 1.0)
    s.slow(0.465, 0.52, 0.25)
    L = Lens(s, A, B)
    L.track(0, 0.42, (-10, -2), (-4, -3), 48, (6, 7), fill=0.94)
    L.track(0.56, 1.0, (4, 14), (-3, 0), 52, (6, 3), fill=0.90)
    return [s, crash(f, b, a, into)]


# --- the end of a round, and the end ---------------------------------------------------------------------------------------------


@beat("one person alone: strolls along, looks up and grins, breaks into a run, sprints flat out and takes off in one great leap, and lands deep with a hand on the floor. pace = how they run: plain, or ninja with the arms trailing behind. Needs a long place, such as the street")
def free_run(f: Fight, a, pace: str = "plain", height: float = 9.0, forward: float = 28.0) -> list[Shot]:
    trail = _pick({"plain": False, "ninja": True}, pace, "pace")
    out, way = [], f.way
    start = np.array(f.middle, float) - way * (f.length * 0.36 if f.length else 50.0) if a.last is None else None
    yaw = heading((0, 0), tuple(way))

    def open_(seconds: float, name: str) -> tuple[Shot, Act, Lens]:
        s = f.shot(seconds, name)
        A = s.put(a, tuple(start), yaw) if start is not None and not out else s.put(a)
        L = Lens(s, A)
        L.along = way  # it looks along the road, whatever the shot before did
        out.append(s)
        return s, A, L
    # 1. nothing hurries. The camera backs off before them
    s, A, L = open_(2.7, "a stroll")
    q = A.course(0.0, [(1.5, "stroll"), (1.2, "walk")])
    A.mood("calm")
    A.mood("grin", 1.7)
    L.cam((0, (A, 3.4, 1.3, 9.5), (A, 0, 2.9, 0.0), 40, 3), (1.5, (A, 3.0, 2.6, 7.6), (A, 0, 3.6, 0.0), 38, 2), (2.7, (A, 2.2, 3.7, 5.4), (A, 0, 4.2, 0.0), 34, -3))
    # 2. and off. From the side, low, the street begins to fly past
    s, A, L = open_(2.1, "off")
    q = A.course(0.0, [(0.5, "jog"), (1.6, "run")], begins=q["speed"], trail=trail)
    A.mood("focus")
    L.cam((0, (A, 10.5, 1.5, 3.4), (A, 0, 2.9, 0.6), 44, -3), (2.1, (A, 9.0, 1.2, -2.6), (A, 0, 2.9, 1.4), 48, 4))
    # 3. flat out, towards the camera and past it, and the leap, all in one take
    T = 1.25
    air = 0.27 * math.sqrt(height) + 0.1
    s, A, L = open_(round((T + 0.14 + air + 1.5) * 24) / 24, "the leap")
    q = A.course(0.0, [(T, "sprint")], begins=q["speed"], trail=trail)
    b = A.bound(T + 0.14, forward, height, air, q["speed"])
    A.mood("shout", T)
    A.mood("angry", b["end"])
    A.mood("grin", b["end"] + 0.8)
    s.shake(T - 0.5, 0.25, 0.5)
    s.slow(b["top"] - 0.10, b["top"] + 0.12, 0.35)
    s.mark("dash", 0.1, who=a.id, power=1.3)
    L.cam((0, (A, 4.6, 0.9, 12.5), (A, 0, 3.0, 0.0), 50, 6), (T - 0.15, (A, 6.6, 0.8, 7.0), (A, 0, 3.2, 1.0), 54, 4), (b["top"], (A, 9.0, 1.0, 7.5), (A, 0, height * 0.86 + 2.6, 0.5), 50, -6), (b["top"] + 0.28 * air, (A, 8.6, 1.1, 7.0), (A, 0, height * 0.62 + 2.6, 0.5), 52, -4, "even"), (b["end"], (A, 8.2, 1.3, 6.4), (A, 0, 2.6, 0.4), 48, -2, "even"), (s.seconds, (A, 5.4, 1.6, 5.6), (A, 0, 2.9, 0.3), 40, 2))
    return out


@beat("a breath between two storms: both a few steps apart, chests heaving, one wipes the mouth and grins")
def breath(f: Fight, a, b, gap: float = 13.0) -> list[Shot]:
    s = f.shot(0.9, "breath")
    heave = lambda k, h: [(0.0, "stop", {"bend": 22, "nod": 14, "y": -0.5, **h}), (0.45 + k, "flow", {"bend": 12, "nod": 2, "y": -0.36, **h}), (0.95 + k, "flow", {"bend": 22, "nod": 12, "y": -0.5, **h})]
    A, B = _pair(f, s, a, b, gap, stance=(_ready(a), _ready(b)))
    for X, k in ((A, 0.0), (B, 0.12)):
        X.keys(heave(k, {} if X.weapon else arm("open", elbow=30)), back=None, start=0.0)
        X.mood("angry")
    L = Lens(s, A, B)
    L.both(0, -6, 2, 44, -4, fill=0.92)
    L.both(0.9, 2, 2, 42, -2, "even", fill=0.96)
    s2 = f.shot(1.15, "a grin")
    A, B = _pair(f, s2, a, b, gap, stance=(_ready(a), _ready(b)))
    L = Lens(s2, A, B)
    h = "l" if L.toward(A) < 0 or A.weapon else "r"  # the arm the camera does not look past
    low = arm("open", elbow=30)
    A.keys([(0.0, "stop", {"bend": 18, "nod": 10, "y": -0.45, **low}), (0.22, "flow", {**low, "bend": 14, "nod": 8, f"{h}_raise": 92, f"{h}_out": -24, f"{h}_roll": 20, f"{h}_elbow": 118, "look": 8}), (0.42, "stop", {**low, "bend": 14, "nod": 6, f"{h}_raise": 92, f"{h}_out": -2, f"{h}_roll": 10, f"{h}_elbow": 120, "look": -10}),
            (0.66, "snap", {**low, "bend": 4, "nod": -6, f"{h}_raise": 30, f"{h}_out": 40, f"{h}_elbow": 40, "look": 0}), (1.15, "stop", {**low, "bend": 2, "nod": -9, f"{h}_raise": 28, f"{h}_out": 42, f"{h}_elbow": 40, "look": 0})], back=None, start=0.0)
    A.mood("hurt")
    A.mood("grin", 0.5)
    B.mood("angry")
    L.cam((0, (2.6, 3.6, 6.4), (0, 3.7, 0.2), 40, 5), (1.15, (2.2, 3.4, 5.4), (0, 3.9, 0.2), 38, 7, "even"))
    return [s, s2]


@beat("both run at each other for the last time: feet, faces, the wide picture, and then only light")
def charge_in(f: Fight, a, b, gap: float = 46.0) -> list[Shot]:
    out = []
    for i, (x, y, seconds) in enumerate(((a, b, 0.62), (b, a, 0.62))):
        s = f.shot(seconds, "run", plain=f.shots[-1].name == "run" if f.shots else False)
        P, Q = _pair(f, s, a, b, gap - 10 * i, stance=(_ready(a), _ready(b)))
        me, to = (P, Q) if x is a else (Q, P)
        p, q = np.array(me.at(0)), np.array(to.at(0))
        me.travel(0.0, tuple(p + (q - p) / float(np.hypot(*(q - p))) * 15.0), seconds, "sprint", ready=False)
        me.mood("shout" if i else "angry")
        L = Lens(s, me, to)
        if i == 0:
            L.cam((0, (me, 3.4, 0.8, 6.6), (me, 0, 2.5, 0.6), 56, 8), (seconds, (me, 3.0, 1.0, 5.4), (me, 0, 2.7, 0.6), 54, 5, "even"))
        else:
            L.cam((0, (me, 3.6, 1.4, 7.6), (me, 0, 2.7, 0.4), 50, -6), (seconds, (me, 2.6, 1.8, 6.2), (me, 0, 2.9, 0.4), 48, -8, "even"))
        out.append(s)
    s = f.shot(0.7, "the two of them", plain=True)
    P, Q = _pair(f, s, a, b, 27.0, stance=(_ready(a), _ready(b)))
    p, q = np.array(P.at(0)), np.array(Q.at(0))
    u = (q - p) / 27.0
    P.travel(0.0, tuple(p + u * 10.6), 0.7, "sprint", ready=False)
    Q.travel(0.0, tuple(q - u * 10.6), 0.7, "sprint", ready=False)
    P.mood("shout")
    Q.mood("shout")
    L = Lens(s, P, Q)
    L.track(0, 0.7, (0, 0), (1, 1), 48, (0, 0), fill=0.9)
    return out + [s]


@beat("the light goes: a tunnel swallows the train, or a cloud the moon. Both stand and look at each other while lamps and eyes are all that is left; it stays dark until the end of the fight, so call it right before f.charge_in")
def darkness(f: Fight, a, b, gap: float = 16.0) -> list[Shot]:
    s = f.shot(1.45, "the light goes")
    lost = [None if _armed(x) else getattr(x, "lost", None) for x in (a, b)]  # what fell out of a hand before is taken up again
    A, B = _pair(f, s, a, b, gap, stance=[None if w else _ready(x) for x, w in zip((a, b), lost)], weapon=lost)
    s.day((0.55, 1), (0.62, 0.45), (0.70, 0.8), (0.80, 0.0))  # it flickers, and is gone
    for X, k in ((A, 0.0), (B, 0.15)):
        X.keys([(0.0, "stop", {"bend": 20, "nod": 16, "y": -0.5}), (0.7 + k, "flow", {"bend": 10, "nod": 6, "y": -0.3}), (1.45, "stop", {"nod": 0, "bend": 6, "y": -0.26})], back=None, start=0.0)
        X.mood("hurt")
        X.mood("angry", 0.95 + k)
    for X, Y, w, t in ((A, B, lost[0], 0.25), (B, A, lost[1], 0.45)):
        if w:
            _toe(s, X, Lens(s, X, Y), w, t)
    L = Lens(s, A, B)
    L.cam((0, (4.4, 1.0, -7.4), (1.0, 3.2, 4.0), 48, -5), (1.45, (4.0, 1.3, -5.2), (1.0, 3.3, 6.0), 45, -3, "even"))  # past the one at the other, and the dark comes over both
    out = [s]
    for i, who in enumerate((b, a)):  # and what is left of it are two pairs of eyes
        s = f.shot(0.62, "eyes in the dark")
        P, Q = _pair(f, s, a, b, gap)
        me, k, n = (Q, 1, gap) if who is b else (P, -1, 0.0)
        me.keys([(0.0, "stop", {"nod": 18, "bend": 8}), (0.26, "stop", {"nod": 16, "bend": 8}), (0.36, "snap", {"nod": -6, "bend": 2}), (0.62, "stop", {"nod": -7, "bend": 2})], back=None, start=0.0)
        me.mood("closed")
        me.mood("angry", 0.3)
        s.light((0, 0.42), (0.3, 0.42), (0.36, 1.1), (0.62, 0.95))  # black, and then the eyes
        for x in (-0.22, 0.22):  # one in each eye, once the head is up
            s.mark("glint", 0.38, where=(me, "face", (x, 0.27, 0.05)), power=0.5)
        Lens(s, P, Q).cam((0, (1.2, 4.0, n - 5.0 * k), (me, "face"), 34, 6 * k), (0.62, (0.8, 3.9, n - 4.1 * k), (me, "face"), 30, 3 * k, "even"))
        out.append(s)
    return out


@beat("the last clash as the end of a fight without a loser: weapons lock, nothing but sparks lights the two faces, both push with all they have, and then light bursts in behind them. Both need a weapon; best after f.darkness and f.charge_in")
def last_clash(f: Fight, a, b, seconds: float = 3.0) -> list[Shot]:
    for x in (a, b):
        if not _armed(x):
            raise FlameError(f"{x.id} holds no weapon for a clash.", "no-weapon", fix=f"Call f.arms({x.id}, ...) before it, or end with f.finish(a, b).")
    s = f.shot(0.3 + seconds, "the last clash")
    A, B = _pair(f, s, a, b, 7.4)
    s.clash(A, B, 0.2, ("down", "down"), seconds=seconds, step=0.18, power=2.0)
    A.mood("shout")
    B.mood("shout")
    A.mood("angry", 0.8)
    B.mood("angry", 1.0)
    s.impact(0.21, 1.0)
    s.shake(0.2, 1.2)
    dawn = 0.3 + seconds * 0.66
    for t, far in ((0.3 + seconds * 0.12, 1.9), (0.3 + seconds * 0.38, -2.6)):  # neither gives way for long: the one drives the other back, and is driven back
        A.go(t, seconds * 0.18, far, ease="smooth")
        B.go(t, seconds * 0.18, -far, ease="smooth")
        (B if far > 0 else A).mood("pain", t)
        (B if far > 0 else A).mood("angry", t + seconds * 0.2)
        s.mark("puff", t + 0.05, where=(B if far > 0 else A, "left-foot", (0, 0, 0)), power=1.2)
        s.shake(t, 0.7)
    s.day((0, s.sun(0.0)), (dawn, s.sun(0.0)), (dawn + 0.22, 1.35))
    s.light((dawn, 1.0), (dawn + 0.12, 1.5), (dawn + 0.7, 1.12))
    A.mood("shout", dawn)
    B.mood("shout", dawn)
    s.mark("clash", dawn + 0.05, who=a.id, on=b.id, power=2.0)  # with the light both throw everything they have left into it
    s.shake(dawn + 0.05, 1.2)
    L = Lens(s, A, B)
    L.both(0, -12, -4, 48, -8, fill=0.92)
    L.track(0.24, dawn - 0.2, (-46, 40), (-4, 0), 44, (-8, 5), every=0.12, fill=0.9)  # with them, and round them: first the one face over the blades, then the other
    L.both(dawn, 34, 0, 40, 6, "even", size="waist", fill=0.94)
    L.both(dawn + 0.16, 20, -5, 48, 5, "out", fill=0.98)
    L.both(0.3 + seconds, 8, -7, 50, 1, "even", fill=0.92)
    return [s]


@beat("the last blow: they pass each other, silence, the cut opens late, one falls and the other does not turn round")
def finish(f: Fight, a, b) -> list[Shot]:
    if _armed(a) not in EDGES:
        return _knock_out(f, a, b)
    s = f.shot(1.25, "the last blow")
    A, B = _pair(f, s, a, b, 11.0, stance=(_ready(a), _ready(b)))
    t = 0.66
    if A.weapon:  # low, a breath, and past them on the far side, so that everybody sees the edge come out on this one
        A.keys([(0.0, "stop", {"y": -0.2}), (0.24, "stop", {"y": -0.75, "lean": 30, "bend": 10})], back=0.3, start=0.0)
        A.slash(t, "across", power=1.8, step=False)
    else:
        A.lunge(t, _near(A, B), power=1.8)
    if B.weapon:  # he comes too, his own blow over the head already, and it is half way down when the other edge is through
        up = {"y": -0.3, "lean": 6, "bend": -12, "twist": -22, **HIGH, "w_hold": 1, "l_raise": 70, "l_out": 20, "l_elbow": 40}
        B.keys([(0.30, "stop", up), (t - 0.10, "flow", {**up, "y": -0.6, "lean": 16, "bend": -14, "w_angle": 112}), (t + 0.02, "hit", {**up, "y": -0.8, "lean": 24, "bend": 8, "twist": 6, "w_angle": 52, "w_lag": 10})], back=0.3, start=0.04)
        B.go(t - 0.30, 0.26, 1.8, ease="in")
    A.go(t - 0.34, 0.62, 19.0, 2.5 * Lens(s, A, B).toward(A), ease="smooth")
    A.mood("shout")
    B.mood("shout")
    s.mark("hit", t, who=a.id, on=b.id, spot="chest", power=2.0, way="cut" if A.weapon else "straight")
    s.impact(t, 1.3)
    s.slow(t - 0.03, t + 0.06, 0.16)
    L = Lens(s, A, B)
    L.track(0, 1.25, (-14, 16), (-3, 1), 46, (8, 2), every=0.12, fill=0.86)
    s2 = f.shot(3.7, "silence")
    if s2.sun(0.0) < 0.9:  # out of the tunnel at the moment the cut opens
        s2.day((1.02, s2.sun(0.0)), (1.2, 1.0))
    B, A = _pair(f, s2, b, a, 7.0, stance=(None, None))
    y = heading(B.at(0), A.at(0))
    B, A = s2.put(b, B.at(0), y + 180), s2.put(a, A.at(0), y)  # back to back
    A.weapon and A.keys([(0.0, "stop", {"y": -0.9, "lean": 22, "bend": 12, "w_plane": 6, "w_angle": -70, "w_lag": -30, "w_reach": 1.2}), (1.25, "stop", {"y": -0.94, "lean": 23, "bend": 12, "w_plane": 6, "w_angle": -72, "w_lag": -30, "w_reach": 1.2}), (1.6, "stop", {"y": -0.9, "lean": 21, "bend": 12, "w_plane": 6, "w_angle": -70, "w_lag": -30, "w_reach": 1.2})], back=0.5, start=0.0)
    A.stance(2.0, "relaxed", 0.7)
    if not A.weapon:
        A.keys([(0.0, "stop", {"y": -0.8, "lean": 24, "bend": 10, **arm("ahead", "right", elbow=6), **arm("back", "left", out=36)}), (1.25, "stop", {"y": -0.84, "lean": 25, "bend": 10, **arm("ahead", "right", elbow=6), **arm("back", "left", out=36)}), (1.9, "flow", {"y": -0.05, "lean": 0, "bend": -4, **arm("hang")})], back=0.5, start=0.0)
    B.keys([(0.0, "stop", {"y": -0.5, "lean": 8, "bend": 6, "nod": 4}), (1.0, "stop", {"y": -0.52, "lean": 8, "bend": 7, "nod": 5})], back=0.2, start=0.0)
    apart = f.blood and _armed(a) in SPLITS  # a long blade that goes right through somebody leaves two halves
    if apart:
        B.split(1.05, opens=0.45, to="right" if Lens(s2, B, A).toward(B) > 0 else "left")
    else:
        B.die(1.75, way="knees", seconds=1.3)
    if B.weapon:  # it slips out of the hand first
        L = Lens(s2, B, A)
        w, h, away = B.weapon, np.array(B.at(0.0)), -L.side if L.toward(B) > 0 else L.side
        B.wield(None, 1.5)
        s2.thing(w, [(1.5, _spot(h + away * 1.5 - L.along * 0.8, 2.4), (-10, 20, 0)), (1.66, _spot(h + away * 1.7 - L.along * 1.0, 1.7), (20, 34, 0)), (1.8, _spot(h + away * 1.9 - L.along * 1.2, 0.2), (4, 44, 0)), (1.9, _spot(h + away * 2.0 - L.along * 1.3, 0.55), (-12, 50, 0)), (2.02, _spot(h + away * 2.1 - L.along * 1.4, 0.16), (0, 55, 0))], weapon=w, stays=True, out_of=B)
    A.mood("focus")
    A.mood("weary", 1.4)
    B.mood("wide")
    B.mood("hurt", 1.05 if not apart else 1.12)
    B.mood("closed", 1.7 if not apart else 1.95)
    s2.mark("hit", 1.05, who=a.id, on=b.id, spot="chest", power=1.6, way="cut")
    s2.shake(1.05, 0.6)
    L = Lens(s2, B, A)
    L.cam((0, (2.9, 2.5, -7.8), (0.3, 3.0, 1.4), 44, -4), (1.05, (2.7, 2.4, -7.3), (0.3, 3.0, 1.4), 43, -4, "even"), (3.7, (3.3, 1.6, -8.9), (0.5, 2.2, 1.4), 44, 0, "even"))  # past the face of the one, at the back of the other
    return [s, s2]


def _knock_out(f: Fight, a, b) -> list[Shot]:
    """The end without an edge: one blow with everything, straight into the body, and it stays there. The other one hangs on it, lets go of what he holds, and goes down."""
    s = f.shot(0.95, "the last blow")
    A, B = _pair(f, s, a, b, 12.3, stance=(_ready(a), _ready(b)))
    t, n = 0.42, _near(A, B)
    k = 1 if n == "right" else -1
    long = max(p[1] + p[0][2] / 2 for p in WEAPONS[A.weapon][0]) if A.weapon else 0.0
    B.go(0.0, t - 0.02, 4.2, ease="in")  # he comes with everything he has left, and runs into it
    B.steps(0.0, t, run=True)
    B.keys([(0.0, "stop", {"y": -0.6, "lean": 22, "bend": 8, "nod": -10, "twist": -14, "r_raise": 60, "r_out": 30, "r_elbow": 70}), (t - 0.05, "flow", {"y": -0.45, "lean": 20, "bend": -4, "nod": -8, "twist": -34, "r_raise": 160, "r_out": 24, "r_elbow": 66, "l_raise": 70, "l_out": 8, "l_elbow": 30})], back=None, start=0.0)
    if A.weapon:
        s.cut(A, B, t, "stab", "take", power=2.0, step=0.3, gap=2.9 + long * 0.9)
    else:
        s.trade(A, B, t, "lunge", "take", n, power=2.0, step=0.3)
    if B.weapon:  # it is over his head already and comes down, and does not get there
        up = {**HIGH, "w_hold": 1, "l_raise": 70, "l_out": 20, "l_elbow": 40}
        B.events = [e for e in B.events if e.get("name") != "open up"]  # both arms are up there anyway
        B.act("a blow of his own", [(0.16, "stop", {"y": -0.6, "lean": 12, "bend": -8, "nod": -8, "twist": -26, **up}), (t - 0.08, "flow", {"y": -0.45, "lean": 18, "bend": -10, "nod": -8, "twist": -34, **up, "w_angle": 112}), (t + 0.01, "flow", {"y": -0.5, "lean": 20, "bend": 4, "nod": -4, "twist": -14, **up, "w_angle": 74, "w_lag": 6})], back=0.08, start=0.02, moment=t + 0.01)
    held = {"y": -0.62, "lean": 24, "bend": 8, "nod": -10, "fwd": 0.6}
    if A.weapon:
        held |= {"w_hold": 1, "w_plane": 88, "w_angle": 2, "w_lag": 4, "w_reach": 1.5, "w_high": -0.1, "turn": 20, "twist": 16, **arm("back", "left", out=34)}
    else:
        held |= {"turn": 22 * k, "twist": 22 * k, **arm("ahead", n, elbow=2), **arm("back", "left" if k > 0 else "right", out=30)}
    c = Lens(s, A, B).toward(B)
    for X, k_ in ((A, 1), (B, -1)):  # it takes him off his toes and carries both along
        X.go(t + 0.06, 0.42, 4.6 * k_, ease="out")
    A.steps(t + 0.06, t + 0.46)
    B.steps(t + 0.08, t + 0.48)
    for q in (0.08, 0.2, 0.32):
        s.mark("puff", t + q, where=(B, "left-foot", (0, 0, 0)), power=1.2)
    folded = {"turn": 26 * c, "y": -0.45, "lean": 8, "bend": 26, "nod": 42, "fwd": -0.3, **arm("hang", out=26, elbow=26)}

    def stays(S, A, B, t0, hold, out):  # the end of it rests on the body, however the two move
        if A.weapon:
            A.touch("right", t0, lambda i: S.where((B, "chest", (0, -0.5, 0.12)), i) + blade(A, S.frames(A, i)).r[:, 2] * long, hold=hold, ease_in=0.0 if t0 <= 0 else 0.05, ease_out=out, assist=0.5, stretch=0.4, gap=0, keep=True, aim=(B, "chest", (0, -0.5, 0)))
        else:
            A.touch(n, t0, (B, "chest", (0, -0.4, 0)), hold=hold, ease_in=0.0 if t0 <= 0 else 0.05, ease_out=out, stretch=0.5)
    A.keys([(t + 0.12, "stop", held), (0.95, "stop", held)], back=None, start=t + 0.05)
    B.keys([(t + 0.2, "flow", {**folded, "y": 0.1, "bend": 34}), (t + 0.42, "stop", folded), (0.95, "stop", folded)], back=None, start=t + 0.13)
    stays(s, A, B, t + 0.02, 0.95 - t - 0.02, 0.0)
    A.mood("shout", 0.2)
    B.mood("shout")
    B.mood("wide", t + 0.04)
    B.mood("pain", t + 0.3)
    s.impact(t + 0.045, 1.3)
    s.shake(t, 1.3)
    s.slow(t + 0.045, t + 0.11, 0.16)
    L = Lens(s, A, B)
    L.track(0, 0.95, (-8, 10), (-3, -1), 44, (-6, 4), every=0.1, fill=0.94)
    s2 = f.shot(4.0, "silence")
    if s2.sun(0.0) < 0.9:  # out of the tunnel
        s2.day((0.5, s2.sun(0.0)), (0.9, 1.0))
    A, B = _pair(f, s2, a, b, stance=(None, None))
    A.keys([(0.0, "stop", held), (0.9, "stop", {**held, "lean": 25}), (1.3, "stop", {**held, "lean": 12, "y": -0.4, **({"w_reach": 1.1, "w_angle": -30} if A.weapon else {})})], back=0.6, start=0.0)
    A.stance(1.35, "relaxed", 0.8)
    stays(s2, A, B, 0.0, 0.95, 0.3)
    B.keys([(0.0, "stop", folded), (0.95, "stop", {**folded, "y": -0.6, "bend": 31, "nod": 46})], back=0.2, start=0.0)
    if B.weapon:
        B.drop(0.62)
    B.tremble(0.1, 0.9, 0.8)
    B.die(1.45, way="knees", seconds=1.4)
    A.mood("angry")
    A.mood("weary", 1.2)
    B.mood("pain")
    B.mood("weary", 0.9)
    B.mood("closed", 1.6)
    L = Lens(s2, A, B)
    L.both(0, 10, -1, 44, 4, fill=0.92)
    L.both(1.3, 12, 0, 42, 2, "even", fill=0.92)
    L.both(4.0, 18, 5, 44, 0, "even", fill=0.80)
    return [s, s2]


# --- a whole fight ---------------------------------------------------------------------------------------------------------------


@beat("a whole fight from one line: it starts tense, gets faster and harder, breathes once or twice, breaks things, and ends with one last blow. a wins. weapons = (what a draws, what b draws) or None for bare hands; seconds = about how long; seed = another fight")
def whole_fight(f: Fight, a, b, seconds: float = 40.0, weapons=("katana", "spear"), seed: int = 1, start: str = "") -> list[Shot]:
    if any(x.id in f.elements or _armed(x) or _weaves(x) for x in (a, b)):
        return _great_fight(f, a, b, seconds, seed, start)
    wa, wb = weapons or (None, None)
    armed = bool(wa and wb)
    rooms = _has_walls(f)
    out, n0 = [], len(f.shots)
    do = lambda name, *q, **k: _piece(f, out, name, *q, **k)
    long = lambda: sum(s.length for s in f.shots[n0:])
    tail = 9.0 + (4.6 if armed else 3.4)  # what the end takes: the last charge and the last blow, and a lock or a grapple before it
    do(start or ("ambush" if seed % 2 else "standoff"), b, a)
    if not start and not seed % 2:
        do("rush", b, a)
    first = [("flurry", b, a), ("undercut", b, a), ("launch", a, b), ("leap", b, a), ("slip", a, b), ("chase", a, b)]  # bare hands: b presses, a answers
    if seed % 3 == 0:
        first = [("flurry", b, a), ("slip", b, a), ("leap", b, a), ("launch", a, b), ("breath", a, b), ("undercut", b, a), ("chase", a, b)]
    second = [("arms", b, a, wb), ("assault", b, a), ("pin", b, a) if rooms else ("slip", b, a), ("dive", b, a), ("disarm", b, a), ("burst", a, b), ("breath", b, a), ("arms", a, b, wa), ("arms", b, a, wb), ("duel", a, b), ("pounce", b, a)] if armed else [
        ("breath", a, b), ("storm", a, b), ("burst", b, a), ("grapple", b, a), ("flurry", a, b), ("rush", a, b), ("undercut", a, b), ("launch", b, a), ("slip", b, a), ("pounce", b, a)]
    share = 0.42 if armed else 0.5
    ends = itertools.cycle(["wall", "floor", "feet"] if rooms else ["floor", "feet", "floor"])
    for i, (part, until) in enumerate(((first, (seconds - tail) * share), (second, seconds - tail))):
        for name, x, y, *more in part:
            if long() > until - 1.0 and not (armed and i and name == "arms"):
                continue
            if name in ("assault", "pin", "dive", "disarm") and not _armed(x) or name in ("arms", ) and _armed(x) == more[0]:
                continue
            if name == "duel" and not (_armed(x) and _armed(y)):
                continue
            if name in ("launch", "burst"):
                more = [next(ends)]
            do(name, x, y, *more)
    if armed:
        for x, y, w in ((a, b, wa), (b, a, wb)):
            if not _armed(x):
                do("arms", x, y, w)
        do("lock", a, b)
    elif not any(s.name == "swept away" for s in f.shots[n0:]):
        do("grapple", b, a)
    if seconds >= 30:
        do("darkness", a, b)
    do("charge_in", a, b)
    do("finish", a, b)
    return out


def _piece(f: Fight, out: list, name: str, *q, **k) -> bool:
    """One piece of a whole fight. If it has no room here (no wall to be pinned to, nothing to grab), the fight goes on without it as if it had never been asked."""
    who = [(x, x.last, dict(vars(x))) for x in f.fighters.values()]
    n, wreck, gone, strung = len(f.shots), len(f.wreck), set(f.gone), len(f.strung)
    try:
        out.extend(BEATS[name][1](f, *q, **k))
        return True
    except FlameError:
        del f.shots[n:], f.wreck[wreck:], f.strung[strung:]
        f.gone.clear()
        f.gone.update(gone)
        for x, _, was in who:
            vars(x).clear()
            vars(x).update(was)
        return False


def _weaves(who) -> bool:
    """Whether somebody fights with threads: dressed as a weaver, and with empty hands."""
    return (who.look.get("outfit") or [""])[0] == "weaver" and not _armed(who)


def _great_fight(f: Fight, a, b, seconds: float, seed: int, start: str) -> list[Shot]:
    """The same for people who bring powers or weapons of their own: they show what they have, answer each other with it, and it ends in light."""
    out, n0, rooms = [], len(f.shots), _has_walls(f)
    powers = [x for x in (a, b) if x.id in f.elements]
    long = lambda: sum(s.length for s in f.shots[n0:])

    def do(name, *q, **k):
        return _piece(f, out, name, *q, **k)

    def fill(part, until):
        for name, *q in part:
            if long() < until - 1.0:
                do(name, *q)
    if _weaves(b) and not _weaves(a):  # threads against a blade: the story of f.weave, f.snare and f.neck
        tail = 15.5 if _armed(a) else 13.0
        do(start or "awaken", a, b)
        do("kindle", a, b)
        do("weave", b, a)
        fill([("run_through", a, b), ("spiral", a, b)] + ([("ward", a, b)] if _armed(a) else []) + [("undercut", a, b), ("leap", a, b), ("flurry", b, a), ("launch", a, b, "wall" if rooms else "floor")], seconds - tail)
        do("snare", b, a)
        do("burst_free", a, b)
        if _armed(a):
            do("neck", a, b)
        do("last_loop", a, b)
        return out
    both = _armed(a) and _armed(b)
    big = lambda x: _armed(x) and max(p[1] for p in WEAPONS[_armed(x)][0]) > 1.4
    ends = itertools.cycle(["wall", "floor", "feet"] if rooms else ["floor", "feet", "floor"])
    do(start or ("awaken" if a in powers and seed % 2 else "standoff"), *((a, b) if a in powers and seed % 2 and not start else (b, a)))
    if b in powers and seconds >= 24:
        do("kindle", b, a)
    else:
        do("rush", b, a)
    tail = (5.6 if both else 4.4) + (4.2 if a in powers else 3.9) + 2.0 + (2.8 if seconds >= 30 else 0)
    first = [("dance", b, a) if both else ("flurry", b, a), ("undercut", b, a), ("launch", b, a, next(ends)), ("leap", b, a)]
    if seed % 3 == 0:
        first = [("leap", b, a), ("duel", b, a) if both else ("flurry", b, a), ("slip", b, a), ("launch", b, a, next(ends))]
    fill(first, 4 + (seconds - tail) * 0.45)
    if a in powers:  # and now the one who was pressed shows what they have
        do("kindle", a, b)
    else:
        do("breath", a, b)
    second = [("assault", a, b) if big(a) else ("flurry", a, b), ("burst", a, b, next(ends)) if not both else ("launch", a, b, next(ends)), ("spiral", a, b) if a in powers and not rooms else ("slip", b, a), ("chase", a, b),
              ("dive", b, a) if big(b) else ("leap", b, a), ("undercut", a, b), *([] if _armed(a) else [("storm", a, b)]), ("breath", b, a), ("flurry", b, a), ("launch", b, a, next(ends)), ("leap", a, b), ("duel", a, b) if both else ("slip", a, b)]
    fill(second, seconds - tail)
    if seconds >= 30:
        do("darkness", a, b)
    do("charge_in", a, b)
    if both:
        do("last_clash", a, b, 2.2)
    do("last_loop" if a in powers else "finish", a, b)
    return out


def _has_walls(f: Fight) -> bool:
    return any(not p.get("shape") and p["size"][1] > 5 and min(p["size"][0], p["size"][2]) < 3 for p in f.props)
