"""Scenes with several characters: a fight, a chase, a handshake. `f = Fight("alley")`, fighters, shots, `f.save()`.

A shot is what one camera sees between two cuts. Everybody in it is an `Act`: a Move that stands somewhere in the scene, so every block
works in it. Hands, feet and blades that must meet something are solved afterwards with the whole body, in the scene, against where the
other one really is at that drawing. Places in the scene are (right, up, forward) in studs; a direction of 0 looks forward, 90 to the left.
"""
from __future__ import annotations

import math
import os
import re
import sys
from bisect import bisect_right
from pathlib import Path

import numpy as np

from flame.core import FlameError
from flame.motion import CHAINS, POLES, R15, STAND, forward, solve_limb
from flame.xform import CF, axis_angle, euler_of, euler_yxz, look_at, slerp_matrix, unit

from . import alive, cuts, kit, split
from . import body as B
from .kit import BLUNT, STANCES, WEAPONS, Move, _pick
from .look import GRIP



BACK = 0.65  # studs from the middle of a body to what its back lies against
SPOTS = {  # places on a body that others can reach for: joint, offset in studs
    "face": ("Neck", (0, 0.05, -0.62)), "chin": ("Neck", (0, -0.42, -0.6)), "head": ("Neck", (0, 0, 0)), "top": ("Neck", (0, 0.62, 0)), "neck": ("Neck", (0, -0.62, 0)), "throat": ("Neck", (0, -0.56, -0.66)), "left-cheek": ("Neck", (-0.62, -0.1, -0.2)), "right-cheek": ("Neck", (0.62, -0.1, -0.2)),
    "chest": ("Waist", (0, 0.25, -0.52)), "belly": ("Waist", (0, -0.55, -0.52)), "back": ("Waist", (0, 0.2, 0.52)), "left-side": ("Waist", (-1.0, -0.3, 0)), "right-side": ("Waist", (1.0, -0.3, 0)), "collar": ("Waist", (0, 0.72, -0.5)),
    "hips": ("Root", (0, 0, 0)), "left-shoulder": ("LeftShoulder", (0, 0.4, 0)), "right-shoulder": ("RightShoulder", (0, 0.4, 0)),
    "left-wrist": ("LeftElbow", (0, -0.42, 0)), "right-wrist": ("RightElbow", (0, -0.42, 0)), "left-forearm": ("LeftElbow", (0, 0, 0)), "right-forearm": ("RightElbow", (0, 0, 0)), "left-hand": ("LeftWrist", (0, 0, 0)), "right-hand": ("RightWrist", (0, 0, 0)),
    "left-thigh": ("LeftHip", (0, 0, 0)), "right-thigh": ("RightHip", (0, 0, 0)), "left-shin": ("LeftKnee", (0, 0, -0.5)), "right-shin": ("RightKnee", (0, 0, -0.5)), "left-calf": ("LeftKnee", (0, -0.2, 0.5)), "right-calf": ("RightKnee", (0, -0.2, 0.5)),
    "left-foot": ("LeftAnkle", (0, 0, 0)), "right-foot": ("RightAnkle", (0, 0, 0)),
}
LIMB = {"right": "right-hand", "left": "left-hand", "right-hand": "right-hand", "left-hand": "left-hand", "right-foot": "right-foot", "left-foot": "left-foot"}
PLAYS = {}  # what two people do together; pairs.py adds to it


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


HOW = {"smooth": _smooth, "even": lambda x: x, "in": lambda x: x**2.4, "out": lambda x: 1 - (1 - x) ** 2.4, "whip": lambda x: _smooth(_smooth(x)), "cut": lambda x: 0.0}


def spot3(p) -> np.ndarray:
    """(right, up, forward) as the engine counts."""
    return np.array([float(p[0]), float(p[1]), -float(p[2])])


class Fighter:
    """Somebody in the scene. `look` dresses them for the pictures; in the game it is whoever you hand over."""

    def __init__(self, fight: "Fight", id: str, stance: str, weapon: str | None, look: dict):
        self.fight, self.id, self.stance, self.weapon, self.look = fight, id, stance, weapon, look
        self.last: Act | None = None
        self.gashes: list[dict] = []  # wounds that stay, see split.py
        self.cut: dict | None = None  # how they came apart, see split.py
        self.surface = None  # where their skin and clothes are, worked out once
        self.alight: float | None = None  # how strongly the weapon (or the fists) burn from now on, in every shot, until it goes out
        self.carried: list[tuple] = []  # weapons that can be seen on the back or at the hip until they are drawn: (weapon, number of the shot, second)


class Act(Move):
    """What one fighter does during one shot. Seconds count from the cut. A pose at 0 seconds is how the shot opens."""
    opens = True

    def __init__(self, shot: "Shot", who: Fighter, at, face: float, stance: str, weapon: str | None):
        super().__init__(f"{shot.fight.id}-{who.id}", seconds=shot.seconds, stance=stance, weapon=weapon)
        self.shot, self.who = shot, who
        self.place = CF((at[0], at[2] if len(at) > 2 else 0.0, -at[1]), axis_angle((0, 1, 0), math.radians(face)))
        self.touches: list[dict] = []
        self.trembles: list[tuple] = []
        self.burns: list[tuple] = []
        self.rows: list[dict] = []
        self.roots: list[CF] = []
        self.facts: list[dict] = []
        self.world: list[dict | None] = []
        self.gone: list[tuple] = []  # stretches in which this one is not on screen at all
        self.moods: list[tuple] = []
        self.lost: list[tuple] = []  # clothes that have come off
        self.firm: list[tuple] = []  # stretches in which the weapon stays exactly as it is posed, also where it hides something: (from, until)
        self.eaten: tuple | None = None  # the fire takes them: (from when on, how many seconds)
        self.halves: dict | None = None  # cut in two: when, when it opens, to which side the upper half falls
        self.whole: dict = {}  # and the pose they would have in one piece, by drawing
        self.drops: list[tuple] = []  # what the hand lets go: when, what, with what push
        self.holds: list[tuple] = [(-1.0, weapon)]  # what is in the hand from when on
        self.unfolds: tuple | None = None
        self.between: tuple | None = None  # (act before, act after) in a shot that only joins two others
        self.before = who.last  # what this one did in the shot before
        self.restless = 1.0  # how much they shift their weight and move their hands while they wait: 0 = still as a statue
        self.carry = 0.17  # seconds in which the pose of the last shot goes over into this one, so that a cut does not swallow half of a movement

    def _idle_hand(self, joint: str, t: float) -> float:
        """1 for an arm that only hangs there at this moment, 0 for one that holds a weapon or somebody."""
        if joint == "Neck":
            return 1.0
        side = "right" if joint.startswith("Right") else "left"
        w = self.held(t)[0]
        if w and (side == "right" or WEAPONS[w][1] == 2) or any(q["chain"].startswith(side) and q["at"] - 0.2 <= t <= q["at"] + q["hold"] + 0.1 for q in self.touches):
            return 0.0
        return 1.0

    # --- time ---
    def time(self, at) -> float:
        t = super().time(at)
        on = self.shot.on
        return round(t * on) / on if on and isinstance(at, (int, float)) else t

    def pause(self, at, seconds: float) -> None:
        if seconds > 0:
            self.shot.stop(self.time(at), seconds * (1 + 0.8 * self.f["heavier"]))

    def shake(self, at, power: float = 0.6, seconds: float = 0.35) -> None:
        self.shot.shake(self.time(at), power, seconds)

    def flow(self, at, until) -> None:
        self.shot.rate(self.time(at), self.time(until))

    # --- where things are ---
    def ground(self, t: float) -> CF:
        """Where this one stands at a time, on the floor of the scene."""
        b = Move_roads(self)
        return self.place * b.root(t)

    def at(self, t: float) -> tuple[float, float]:
        p = self.ground(t).p
        return float(p[0]), float(-p[2])

    def faces(self, t: float) -> float:
        r = self.ground(t).r
        return math.degrees(math.atan2(r[0, 2], r[2, 2]))

    def local(self, p, t: float) -> tuple[float, float, float]:
        """A place in the scene as this one sees it: (right, up, forward) from between the feet."""
        q = self.ground(t).inverse().at(spot3(p))
        return float(q[0]), float(q[1]), float(-q[2])

    def wall_behind(self, t: float, high: float = 3.0) -> float | None:
        """How far the back can fly before it meets something of the set, at a height."""
        g = self.ground(t)
        p, way = g.p + np.array([0, high, 0]), g.r[:, 2]
        best = None
        for q in self.shot.fight.props:
            if q.get("shape") or q.get("tag") in self.shot.without:
                continue
            R, h = euler_yxz(q["rotation"]), np.array(q["size"], float) / 2
            a, v = R.T @ (p - np.array(q["position"], float)), R.T @ way
            with np.errstate(divide="ignore", invalid="ignore"):
                x = np.sort(np.stack([(-h - a) / v, (h - a) / v]), 0)
            near, far = np.nanmax(x[0]), np.nanmin(x[1])
            if 0 < near < far and (best is None or near < best):
                best = float(near)
        return None if best is None else best - BACK

    # --- getting somewhere ---
    def close(self, at, to, gap: float, seconds: float = 0.3, side: float = 0.0, turn: bool = True, ease="smooth") -> None:
        """Be `gap` studs away from someone at a time, facing them, whatever the distance was: the step that makes a blow land."""
        t = self.time(at)
        there = np.array(to.at(t) if isinstance(to, Act) else to[:2], float)
        t0 = max(0.0, t - seconds)
        here = np.array(self.at(t0))
        d = there - here
        n = float(np.hypot(*d))
        way = d / n if n > 1e-6 else np.array([0.0, 1.0])
        goal = there - way * gap + np.array([way[1], -way[0]]) * side
        yaw = math.radians(self.faces(t0))
        step = goal - here
        fwd = float(step @ np.array([-math.sin(yaw), math.cos(yaw)]))
        right = float(step @ np.array([math.cos(yaw), math.sin(yaw)]))
        look = there - goal
        want = math.degrees(math.atan2(-look[0], look[1]))
        self.go(t0, t - t0, fwd, right, _near(want - self.faces(t0)) if turn else 0.0, ease)
        self.steps(t0, t - t0)

    def walk_to(self, at, to, seconds: float, face=None, ease="smooth") -> None:
        """Travel to a place on the floor (right, forward), arriving at a time."""
        t = self.time(at)
        t0 = t - seconds
        here, yaw = np.array(self.at(t0)), math.radians(self.faces(t0))
        step = np.array(to, float) - here
        self.go(t0, seconds, float(step @ np.array([-math.sin(yaw), math.cos(yaw)])), float(step @ np.array([math.cos(yaw), math.sin(yaw)])), 0.0 if face is None else _near(face - self.faces(t0)), ease)
        self.steps(t0, seconds, run=float(np.hypot(*step)) / seconds > 9)

    def steps(self, t0: float, seconds: float, run: bool = False, lift: float | None = None) -> None:
        """Feet for a stretch of road: as many steps as it needs, one foot after the other, the last two into the stance."""
        a, z = self.ground(t0), self.ground(t0 + seconds)
        d = a.inverse().at(z.p)
        turned = abs(_near(math.degrees(math.atan2(z.r[0, 2], z.r[2, 2]) - math.atan2(a.r[0, 2], a.r[2, 2]))))
        far = float(np.hypot(d[0], d[2]))
        if far < 0.25 and turned < 12:
            return
        if far > 1.6 and far / seconds > 7 and far < 5 and not run:  # a dash: both feet leave the floor, the front one lands first
            front, rear = ("left", "right") if S0(self, t0)[1].fwd >= S0(self, t0)[2].fwd else ("right", "left")
            if d[2] > 0:
                front, rear = rear, front
            self.foot(front, t0, seconds * 0.8, None, 0.3, "smooth", 30, when=t0 + seconds)
            self.foot(rear, t0 + seconds * 0.16, seconds * 0.84, None, 0.26, "smooth", 60, when=t0 + seconds)
            return
        n = max(2, math.ceil(max(far / (3.4 if run else 2.3), turned / 80)))
        S = STANCES[self._stance_at(t0)]
        ahead = "left" if S[1].fwd >= S[2].fwd else "right"
        if abs(d[0]) > abs(d[2]):  # sideways: the foot on that side goes first
            first = "right" if d[0] > 0 else "left"
        else:
            first = ahead if d[2] < 0 and not run else ("right" if ahead == "left" else "left")
        if n % 2 and run:
            first = "right" if first == "left" else "left"
        each = seconds / n
        for i in range(n):
            side = first if i % 2 == 0 else ("right" if first == "left" else "left")
            start = max(0.0, t0 + each * (i - (0.5 if run else 0.15)))
            land = min(t0 + each * (i + 1), t0 + seconds)
            q = STANCES[self._stance_at(land)][1 if side == "left" else 2]
            if i < n - 2:  # a stride in passing: straight ahead of the body
                q = B.Spot(q.x * (0.5 if run else 0.8), q.fwd * 0.3 + (0.9 if run else 0.5), yaw=0)
            self.foot(side, start, land - start, q, lift if lift is not None else (0.55 if run else 0.24), "smooth", 70 if run else 34, when=min(t0 + seconds, land + each * 0.4) if i < n - 2 else t0 + seconds)

    def travel(self, at, to, seconds: float, way: str = "run", face=None, ready: bool = True) -> None:
        """Walk or run over the ground to (right, forward), leaving at `at`: way = stroll, walk, run, sprint. The strides fit the distance;
        `ready` ends in the stance, without it the last stride goes straight into whatever comes next."""
        stride, front, duty, lift, peel, swing, elbow, twist, bob, lean, wide = _pick(GAITS, way, "way to travel")
        t0 = self.time(at)
        here, yaw = np.array(self.at(t0)), self.faces(t0)
        step = np.array(to, float) - here
        far = float(np.hypot(*step))
        if far < 0.05:
            return
        want = heading(here, to) if face is None else face
        y = math.radians(yaw)
        if abs(_near(want - yaw)) > 20:  # turn into it first
            self.go(t0, min(0.2, seconds * 0.3), 0, 0, _near(want - yaw), "out")
            y = math.radians(want)
            self.go(t0 + min(0.2, seconds * 0.3), seconds - min(0.2, seconds * 0.3), float(step @ np.array([-math.sin(y), math.cos(y)])), float(step @ np.array([math.cos(y), math.sin(y)])), 0, "even" if not ready else "travel")
        else:
            self.go(t0, seconds, float(step @ np.array([-math.sin(y), math.cos(y)])), float(step @ np.array([math.cos(y), math.sin(y)])), _near(want - yaw), "even" if not ready else "travel")
        n = max(2, round(far / stride))
        each, base = seconds / n, STANCES[self._stance_at(t0)][0]
        S = STANCES[self._stance_at(t0)]
        first = "right" if S[1].fwd >= S[2].fwd else "left"
        rows = []
        for i in range(n):
            side = first if i % 2 == 0 else ("right" if first == "left" else "left")
            k = 1 if side == "right" else -1  # the arm on the other side goes forward with this foot
            land = t0 + each * (i + 0.75)
            up = max(t0, land - 2 * each * (1 - duty))
            last = ready and i >= n - 2
            spot = None if last else B.Spot(wide * k, front, yaw=-4 * k)
            self.foot(side, up, land - up, spot, lift, "smooth", peel, when=t0 + seconds if last else land)
            if not last or i < n - 1:
                rows.append((land, "flow", {"lean": lean, "bend": lean * 0.35, "twist": -twist * k * -1, "turn": -twist * 0.5 * k, "y": base.get("y", 0) * 0.4 - bob, "nod": -lean * 0.2, "tilt": 2.0 * k,
                                            "l_raise": swing * k + 6, "r_raise": -swing * k + 6, "l_elbow": elbow + 12 * k, "r_elbow": elbow - 12 * k, "l_out": 9, "r_out": 9, "l_roll": 14, "r_roll": 14, **({"w_hold": 1, "w_plane": 90, "w_angle": -62, "w_lag": -94, "w_reach": 0.9, "w_high": -0.75, "w_side": 1.5} if self.weapon and way in ("run", "sprint") else {})}))
                rows.append((land + each * 0.45, "flow", {**rows[-1][2], "y": base.get("y", 0) * 0.4 + bob, "twist": 0, "turn": 0, "tilt": 0, "l_raise": 6, "r_raise": 6, "l_elbow": elbow, "r_elbow": elbow}))
            self.shot.mark("step", land, who=self.who.id, side=side, power=0.4 if way in ("stroll", "walk") else 0.8)
        rows = [r for r in rows if r[0] < t0 + seconds]
        self.act(way, rows, back=min(0.24, seconds * 0.3) if ready else None, moment=t0, start=max(0.0, t0 - 0.02))

    def course(self, at, legs, begins: float | None = None, trail: bool = False, stop: bool = False) -> dict:
        """Straight on at a speed that changes on the way, in one flow: A.course(0, [(2, "walk"), (1.5, "run"), (1, "sprint")]). Paces: stroll, walk, jog, run, sprint, or
        studs a second. begins = the speed they come with (0 = from standing), trail = the arms trail behind as ninjas run, stop = they stand at the end.
        Gives back {"end": when, "speed", "far"}."""
        from .gait import course
        return course(self, at, legs, begins, trail, stop)

    def bound(self, at, forward: float = 24.0, height: float = 8.0, air: float | None = None, speed: float = 24.0, land: str = "low") -> dict:
        """The great leap out of a run, right after `course`: stamps off at `at`, opens wide in the air, lands deep with one hand down (land="low") or runs on (land="run").
        Gives back {"end": when it lands, "top": when it is highest}."""
        from .gait import bound
        return bound(self, at, forward, height, air, speed, land)

    # --- meeting things ---
    def touch(self, limb: str, at, to, hold: float = 0.08, ease_in: float = 0.1, ease_out: float = 0.18, off=(0, 0, 0), assist: float = 0.8, gap: float = 0.14, stretch: float = 0.45, weight: float = 1.0, keep: bool = False, aim=None) -> None:
        """A hand or a foot meets something and stays with it: a place (right, up, forward), or (act, "chin"), (act, "blade", studs along it).
        The hips and the chest go along when the limb is too short, and at the very end the limb is drawn a little longer than it is.
        keep = the hand stays turned as the pose has it, for one that holds a blade; aim = what the blade points at, given like `to`."""
        t = self.time(at)
        self.touches.append({"chain": _pick(LIMB, limb, "limb"), "at": t, "to": to, "hold": hold, "in": ease_in, "out": ease_out, "off": spot3(off), "assist": assist, "gap": gap, "stretch": stretch, "weight": weight, "keep": keep, "aim": aim})

    def tremble(self, at, seconds: float, power: float = 1.0) -> None:
        """Strain that shows in a pose nobody can move: the body quivers."""
        self.trembles.append((self.time(at), seconds, power))

    def burn(self, at=0.0, seconds: float | None = None, what: str = "blade", power: float = 1.0) -> None:
        """The blade, a hand, a foot or both "hands" are on fire (or full of lightning, whatever their element is) from `at` on, for so many seconds or to the end of the shot. Flame FX sets it alight and lets
        every swing leave fire behind, Flame Audio lets it roar; without them it is a note in the moments and nothing more."""
        for one in ("right-hand", "left-hand") if what == "hands" else (what,):
            self.burns.append((self.time(at), seconds, one, power))

    def absent(self, t: float) -> bool:
        """Not on screen at a time."""
        return any(x <= t + 1e-6 < y for x, y in self.gone)

    def hide(self, at=0.0, until=1e9) -> None:
        """Not on screen between two times."""
        self.gone.append((self.time(at), until))

    def ashes(self, at, seconds: float = 1.1, power: float = 1.3, burning: float = 1.2) -> None:
        """The fire takes somebody, whole or in two halves: they turn black, holes with glowing rims eat through them, what comes off flies away as flakes, and after
        `seconds` nobody is there any more. burning=0: no fire, they only crumble. For the end of a fight."""
        t = self.time(at)
        self.eaten = (t, seconds)
        self.shot.mark("ashes", t + 0.30 * seconds, who=self.who.id, where=(self, "chest"), power=power, over=round(0.6 * seconds, 3), **({"burning": burning} if burning else {}))
        self.gone.append((t + seconds, 1e9))

    def split(self, at, opens: float = 0.35, to: str = "right", power: float = 1.6, by: "Act | None" = None, slope: float | None = None, high: float | None = None) -> None:
        """Cut in two. `by` = whoever holds the blade: the cut lies exactly where that blade goes through at `at`, straight through the clothes, the chest and both arms. Without it
        the cut is level with the middle of the chest, `high` studs above or below it, and falls towards their `to` side ("right" or "left"), by `slope` degrees. A red line runs round
        them, `opens` seconds later the upper half slides off along the cut, falls and lands on its back, what was cut off the arms drops, and the lower half goes down on its
        knees and over. Inside is flesh, gut and a backbone, and it bleeds; f.blood = False leaves all of that out. They lie there in the shots that follow, until they burn to
        ashes or the camera looks away."""
        t = self.time(at)
        self.halves = {"t": t, "opens": self.time(t + opens), "side": -1 if to == "left" else 1, "by": by, "slope": slope, "high": high, "in": self.shot}
        go = self.halves["opens"]
        self.mood("wide", t)
        self.mood("closed", go + 0.55)
        self.shot.mark("split", go, who=self.who.id, on=self.who.id, where=(self, "belly"), power=power)
        self.shot.mark("fall", go + split.FALLS, who=self.who.id, where=(self, "chest"), power=1.0)

    def draw_from(self, weapon: str, at) -> None:
        """The hand takes a weapon from the back or the hip at a time. It hangs there from the first shot of the fight on, so that it does not come out of thin air."""
        n, t = self.shot.fight.shots.index(self.shot), self.time(at)
        if not any(w == weapon for w, *_ in self.who.carried):
            self.who.carried.append((weapon, n, t))
        self.wield(None, -1)
        self.wield(weapon, t)

    def wield(self, weapon: str | None, at=0.0) -> None:
        """What the hand holds from now on, for the pictures: taking something up, or letting it go (None)."""
        self.holds.append((self.time(at), weapon))

    def drop(self, at, push=(0.0, 0.0, 0.0)) -> None:
        """The hand opens and what it holds falls out of it: from where it really is, over and over, onto the floor, with one bounce. push = studs a second
        (right, up, forward) on top of what the hand gives it."""
        t = self.time(at)
        self.drops.append((t, self.held(t - 1e-3)[0] or self.weapon, push))
        self.wield(None, t)

    def unfold(self, at, seconds: float = 0.25, start: float = 0.12) -> None:
        """The weapon grows out of the hand to its full length."""
        self.unfolds = (self.time(at), seconds, start)

    def left_with(self) -> str | None:
        """The weapon somebody goes out of a shot with: the one they came with, or one that was caught, taken up or torn away in it (`wield`)."""
        return self.weapon or next((w for q, w in reversed(self.holds) if 0.0 < q <= self.shot.seconds + 1e-6), None)

    def held(self, t: float) -> tuple[str | None, float]:
        """(what is in the hand, how much of its length is out)."""
        w = next((w for q, w in reversed(self.holds) if q <= t + 1e-6), None)
        if t < self.armed_from - 1e-6:
            w = None
        k = 1.0
        if self.unfolds:
            a, s, z = self.unfolds
            k = z + (1 - z) * max(0.0, min(1.0, (t - a) / s)) ** 0.6 if t >= a else z
        return w, k

    def lose(self, tag: str, at=0.0) -> None:
        """Something worn comes off and stays off: a mask, a hat, a torn sleeve. Its clothes carry the tag: dict(..., tag="mask")."""
        self.lost.append((self.time(at), tag))

    def mood(self, face: str, at=0.0) -> None:
        """The face from now on, for the pictures: calm, angry, grin, shout, hurt, closed, focus."""
        self.moods.append((self.time(at), face))


GAITS = {  # stride, how far ahead a foot lands, share of the time it stands, lift, heel, arms, elbows, chest, bob, lean, how wide
    "stroll": (2.3, 0.75, 0.62, 0.26, 36, 15, 14, 7, 0.05, -2, 0.36), "walk": (2.5, 0.85, 0.60, 0.3, 40, 26, 24, 12, 0.06, 4, 0.38), "run": (4.4, 0.85, 0.42, 0.7, 76, 54, 88, 24, 0.14, 18, 0.3), "sprint": (5.8, 0.95, 0.36, 0.95, 88, 72, 84, 30, 0.2, 30, 0.24)}


def S0(a, t: float):
    return STANCES[a._stance_at(t)]


def _near(d: float) -> float:
    return (d + 180) % 360 - 180


def Move_roads(m: Move) -> B.Body:
    b = B.Body({}, (B.Spot(0, 0), B.Spot(0, 0)))
    m._roads(b, m.seconds())
    return b


class Shot:
    def __init__(self, fight: "Fight", seconds: float, name: str, on: float):
        self.fight, self.seconds, self.name, self.on = fight, float(seconds), name, on
        self.start = 0.0
        self.acts: dict[str, Act] = {}
        self.stops: list[tuple] = []
        self.shakes: list[tuple] = []
        self.keys: list[dict] = []
        self.marks: dict[str, float] = {}
        self.things: list[dict] = []
        self.lines: list[dict] = []
        self.strokes: list[dict] = []
        self.engines, self.rubber, self.driven = [], [], set()  # cars, see cars.py
        self.lights: list[tuple] = []
        self.days: list[tuple] = []
        self.hits: list[dict] = []
        self.own: list[dict] = []  # what blocks know will happen; a mark of the script for the same thing goes first
        self.without: set[str] = set()
        self.link: tuple | None = None  # between which two shots this one stands, when nobody wrote it (cuts.py)
        self.hold = 0.0
        self.movers: list[str] = []
        self.solved = False
        self.faces: list[tuple] = []  # (seconds, whose face has to be seen then), besides everybody who is hit
        self.jumps: list[float] = []  # when the camera cuts inside the shot
        self.plain = False  # the cut before it stays a cut
        self.fresh = False  # another time or place than the shot before: nothing goes on from there
        self.piece: str | None = None  # the finished piece this shot comes from (`flame motion beats`)
        self.free: tuple | None = (30.0, 14.0)  # how far the camera may be turned (sideways, up) until the faces and the blows can be seen
        self.broken: list[tuple] = []  # (seconds, tag): parts of the set that are gone from then on
        self.nudge = (0.0, 0.0, 0.0)  # and how far it was, and how much further away it went
        self.slows: list[tuple] = []  # stretches in slow motion
        self.rates: list[tuple] = []  # stretches with more or fewer drawings than the rest
        self.open = 36.0  # degrees that heads turn towards the camera when it sees them from the side (0 = not at all)
        self.clear = True  # arms are led out of the way of heads
        self.solid = True  # bodies and weapons are kept out of each other
        self.hidden: list = []  # tagged parts of the set that stand in the way, drawing by drawing

    def put(self, who: Fighter, at=None, face=None, stance: str | None = None, weapon: str | None = "same") -> Act:
        """Brings a fighter into this shot: where (right, forward), or (right, forward, up) on something, and which way. Left out, they go on
        where the last shot left them."""
        last = who.last
        if at is None:
            at = last.at(last.shot.seconds) if last else (0.0, 0.0)
        if face is None:
            face = last.faces(last.shot.seconds) if last else 0.0
        elif isinstance(face, Act):
            face = heading(at, face.at(0.0))
        elif isinstance(face, tuple):
            face = heading(at, face)
        weapon = (last.left_with() if last else who.weapon) if weapon == "same" else weapon
        own = WEAPONS[weapon][2] if weapon and weapon != (last.left_with() if last else None) else None  # a weapon taken up brings its own stance
        a = Act(self, who, at, float(face), stance or own or (last._stance_at(1e9) if last else who.stance), weapon)
        if last and last.moods:
            a.moods.append((0.0, last.moods[-1][1]))
        a.lost += [(-1.0, tag) for _, tag in last.lost] if last else []
        if last and last.halves:
            gone = last.shot.seconds if last.shot is not self else 0.0
            a.halves = {**last.halves, "t": last.halves["t"] - gone, "opens": last.halves["opens"] - gone}
        self.acts[who.id] = who.last = a
        return a

    def mark(self, name: str, at: float, **facts) -> str:
        """A moment sounds and effects can hang on. It may carry who, on, which way and how hard, or `where` = a place (right, up, forward)
        of its own: s.mark("blast", 0.4, where=(0, 3, 90), power=2) is an explosion there, s.mark("steam", 0.4, where=(act, "face"), power=1) a breath that
        hangs in the cold air."""
        base, n, t = name, 2, float(at)
        while name in self.marks:
            name, n = f"{base}-{n}", n + 1
        self.marks[name] = t
        if facts:
            self.hits.append({"id": name, "t": t, **facts})
            hurt = self.fight.fighters.get(facts.get("on"))
            if hurt and base == "hit" and facts.get("way") in ("cut", "thrust") and getattr(self.acts.get(facts.get("who")), "weapon", None) not in BLUNT and facts.get("power", 1.0) >= 0.8 and not ((c := self.acts.get(hurt.id)) and c.halves):  # an edge leaves something behind
                split.gash(hurt, len(self.fight.shots) - 1, t, facts.get("spot", "chest"), facts.get("power", 1.0), (24, -30, 8, -14)[len(hurt.gashes) % 4] if facts["way"] == "cut" else 70)
        return name

    def stop(self, at: float, seconds: float) -> None:
        """A hit stop. Everybody in the shot stands still together; two blows at once stop it once."""
        self.stops = [q for q in self.stops if abs(q[0] - at) > 0.12] + [(at, max([seconds, *(s for t, s in self.stops if abs(t - at) <= 0.12)]))]

    def shake(self, at: float, power: float, seconds: float = 0.35) -> None:
        """The camera shakes from a moment on: power 0.3 is a step nearby, 1 a heavy blow, 2 a wall that breaks."""
        self.shakes.append((at, power, seconds))

    def rate(self, at: float, until: float, on: float = 24) -> "Shot":
        """So many drawings a second between two times, whatever the rest of the shot has: 24 makes a turn or a swing one stream, 8 gives
        something huge its weight. Blows stay on the shot's own few drawings, and that difference is what makes them hit."""
        self.rates.append((float(at), float(until), on))
        return self

    def slow(self, at: float, until: float, rate: float = 0.25) -> "Shot":
        """Slow motion between two times of the shot: bodies, camera and effects run at `rate` of their speed there, and the film gets longer by
        what that takes. For the one moment nobody may miss: a fist that passes a nose, the last cut."""
        self.slows.append((float(at), float(until), max(0.05, min(1.0, rate))))
        return self

    def to_film(self, t: float) -> float:
        """Seconds of the shot as seconds of the film after the cut."""
        return t + sum((min(max(t, a), z) - a) * (1 / k - 1) for a, z, k in self.slows)

    def to_shot(self, c: float) -> float:
        """Seconds of the film after the cut as seconds of the shot."""
        for a, z, k in sorted(self.slows):
            if c <= a:
                break
            c = a + (c - a) * k if c < a + (z - a) / k else c - (z - a) * (1 / k - 1)
        return c

    @property
    def length(self) -> float:
        """How long the shot is in the film."""
        return round(self.to_film(self.seconds) * 24) / 24

    def cam(self, *keys) -> "Shot":
        """The camera: (seconds, eye, looks at, field of view, roll, how it gets there). Eye and look are places in the scene, or
        (act, (right, up, forward)) to go along with somebody, seen from how they faced at the cut, or (act, "face") for where a part of
        somebody is at that second (as in `touch`, with an offset as a third value). how = smooth, even, in, out, whip,
        or glide: through all its places without stopping at any."""
        for k in keys:
            k = tuple(k) + (None,) * (6 - len(k))
            self.keys.append({"t": float(k[0]), "eye": k[1], "at": k[2], "fov": float(k[3] or (self.keys[-1]["fov"] if self.keys else 50)), "roll": float(k[4] if k[4] is not None else (self.keys[-1]["roll"] if self.keys else 0)), "how": k[5] or "smooth"})
        return self

    def film(self, at, size: str = "full", who=None, angle=None, high: float = 4.0, fov: float = 40, roll: float | None = None, how: str = "smooth", fill: float = 1.0, shift=(0, 0, 0)) -> "Shot":
        """The camera by what it shows: size = far, wide, full, knee, waist, close, face, hands, feet of `who` (an act or several, else everybody).
        Without an angle it looks for the one that shows the blows, the faces and both bodies side by side. An angle counts round the first of
        them: 0 looks into their face (or from the other one), 90 at their left side, 180 is behind them; (30, 80) takes the best one
        between the two. high = degrees up, negative from below.
        The next `film` keeps the angle. Parts of the set with a tag that are in the way are left out by themselves."""
        from .camera import film_key
        t = float(at)
        who = [who] if isinstance(who, Act) else list(who) if who else None
        self.keys.append({"t": t, "eye": None, "at": None, "fov": float(fov), "roll": float(roll if roll is not None else (self.keys[-1]["roll"] if self.keys else 0)), "how": how, "film": film_key(size, who, angle, high, fill, shift)})
        return self

    def tune(self, wide: float = 30.0, high: float = 14.0) -> "Shot":
        """The camera of a shot is turned round what it looks at, so far to either side and up or down, until faces and blows can be seen and no sleeve is in
        front of them. All its places turn together, so that its way stays what it was. `s.tune(0, 0)` keeps it exactly where you put it."""
        self.free = (wide, high) if wide or high else None
        return self

    def follow(self, at, until, size: str = "full", every: float = 0.16, how: str = "even", **k) -> "Shot":
        """`film` again and again between two times, so that the camera travels along."""
        t0, t1 = float(at), float(until)
        n = max(1, round((t1 - t0) / every))
        for i in range(n + 1):
            self.film(t0 + (t1 - t0) * i / n, size, how=how if i else "smooth", **k)
        return self

    def cut_away(self, *tags: str) -> "Shot":
        """Leave parts of the set out of this whole shot. Tags are given to `f.box(..., tag="left")`. What stands between the camera and
        the fighters goes by itself for as long as it is in the way, if it has a tag."""
        self.without |= set(tags)
        return self

    def thing(self, id: str, keys: list, **box) -> None:
        """Something that moves by itself in this shot: a thrown weapon, a door. keys = [(seconds, (right, up, forward), (pitch, yaw, roll))].
        weapon="spear" is a weapon, boxes=[(size, place, colour)] blocks of your own; stays=True leaves it lying there for the rest of the fight,
        out_of=act lets it begin exactly where the hand of somebody has it at that moment, instead of at the first key."""
        q = {"id": id, "keys": keys, **box}
        self.things.append(q)
        if box.get("stays"):  # it lies there in the shots that follow too
            self.fight.wreck.append((len(self.fight.shots), {**q, "out_of": None, "keys": [(0.0, *keys[-1][1:]), (1e3, *keys[-1][1:])]}))

    def line(self, a, b, at=0.0, until=1e9, thick: float = 0.07, color: str = "#C8203A", glow: float = 0.5, cut=None, share: float = 0.5, drawn: float = 0.0, fire=None, burns: float = 0.4, tears: bool = True, by: str | None = None) -> None:
        """Something taut between two ends: a thread, a rope, a chain. An end is a place, or (act, "right-hand"). `drawn` = seconds in which it
        shoots out from a to b. At `cut` it parts, at that share of its length, and both halves whip back to their ends.
        At `fire` it catches fire at a and burns away towards b within `burns` seconds. Whoever runs into one tears it, at the place and the moment
        they touch it, unless `tears` is off or it is tied to them. `by` = whose fire it is: it burns in their element."""
        self.lines.append({"a": a, "b": b, "at": float(at), "until": float(until), "thick": thick, "color": color, "glow": glow, "cut": cut, "share": share, "drawn": drawn, "fire": fire, "burns": burns, "tears": tears, "by": by})

    def strung(self, who: Act, at, count: int = 6, color: str = "#C8203A", thick: float = 0.12, long: float = 13.0, seed: int = 1) -> None:
        """Threads, ropes or chains right in the way of a blade, wherever the swing goes: it cuts through every one of them around `at`, the moment the blow
        lands. Call it after the slash and the way there are written. `count` = how many, `long` = how far they reach to each side."""
        import random
        r, b = random.Random(seed), who.body()
        b.settle_hips(self.seconds)

        def edge(t: float, out: float) -> np.ndarray:
            w = b.root(t)
            P = forward(b.pose(t)[0], root=who.place * CF((w.p[0], STAND, w.p[2]), w.r))[1]
            return blade(who, P).at((0, 0, -out))
        at = self.time(at) if hasattr(self, "time") else float(at)
        for k in range(count):
            t = max(0.0, at - 0.09 + 0.12 * k / max(1, count - 1))
            p, go = edge(t, r.uniform(1.4, 3.6)), edge(t + 0.02, 2.5) - edge(max(0.0, t - 0.02), 2.5)
            d = np.cross(go, edge(t, 3.0) - edge(t, 0.0))
            d = unit(d) if np.linalg.norm(d) > 1e-6 else np.array([1.0, 0, 0])
            d = unit(d + 0.32 * np.array([r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)]))
            ends = []
            for way in (d, -d):  # as far as it reaches, or to the ground
                n = long * r.uniform(0.8, 1.2)
                if way[1] < 0 and p[1] + way[1] * n < 0.1:
                    n = max(0.5, (p[1] - 0.1) / -way[1])
                q = p + way * n
                ends.append(np.array([q[0], max(0.1, q[1]), q[2]]))
            a, z = ends
            self.line((a[0], a[1], -a[2]), (z[0], z[1], -z[2]), color=color, thick=thick, cut=round(t, 3), share=float(np.linalg.norm(p - a) / np.linalg.norm(z - a)))

    def stroke(self, at, points, seconds: float = 1.2, drawn: float = 0.2, wide: float = 2.4, burning: bool = True, power: float = 1.0, who: Act | None = None) -> None:
        """A sweep that stays in the air after the blow: `points` = places (right, up, forward) a soft line goes through, painted within `drawn`
        seconds and gone after `seconds`. For the loop of a last cut, seen from far away. Flame FX paints it, as fire or as plain light."""
        self.strokes.append({"at": float(at), "points": [tuple(map(float, p)) for p in points], "seconds": seconds, "drawn": drawn, "wide": wide, "burning": burning, "power": power, "who": who.who.id if who else None})

    def breach(self, at, door: int | None = None, power: float = 1.0) -> tuple[float, float]:
        """A door in the side of the place (`f.doors`, the train has two) is kicked off its hinges at a time: it breaks into planks that fly across, and
        they lie there for the rest of the fight. Gives back where the door is: (right, forward). Without `door` it takes the one nearest to the middle."""
        import random
        f = self.fight
        whole = [d for d in f.doors if d["tag"] not in f.gone]
        if not whole:
            raise FlameError("There is no door left that could break.", "no-door", fix='f.place("train") has two. In other places let somebody come out of the dark, or from above.')
        d = whole[door] if door is not None else min(whole, key=lambda d: math.dist(d["at"], f.middle))
        (x, z), (w, h), side, r = d["at"], d["size"], d["side"], random.Random(d["tag"])
        self.broken.append((float(at), d["tag"]))
        f.gone.add(d["tag"])
        n, rows = 4, [(0.0, 0.42), (0.42, 1.0)]
        for i in range(n):
            for lo, hi in rows:
                tall, wide = (hi - lo) * h - 0.08, w / n - 0.04
                p = np.array([x, (lo + hi) / 2 * h, z - w / 2 + (i + 0.5) * w / n])
                v = np.array([-side * r.uniform(15, 30) * (0.8 + 0.4 * power), r.uniform(3, 14), (i - 1.5) * r.uniform(3, 8) + r.uniform(-4, 4)])
                spin, keys, q, e, t = (r.uniform(-500, 500), r.uniform(-260, 260), r.uniform(-420, 420)), [(float(at), tuple(p), (0, 0, 0))], p.copy(), np.zeros(3), float(at)
                while q[1] > 0.2 or v[1] > 0:
                    t += 1 / 24
                    v[1] -= 62 / 24
                    q, e = q + v / 24, e + np.array(spin) / 24
                    if abs(q[0]) > abs(x) - 1.2 and q[0] * side < 0:  # the other wall throws it back
                        q[0], v[0] = -side * (abs(x) - 1.2), -v[0] * 0.25
                    keys.append((round(t, 4), (float(q[0]), max(0.2, float(q[1])), float(q[2])), tuple(e)))
                flat = (360.0 * round(e[0] / 360), e[1], 90.0 + 180 * round((e[2] - 90) / 180))  # it comes to rest on its broad side
                keys.append((round(t + 0.1, 4), (float(q[0]) + v[0] * 0.04, 0.2 + 0.12 * r.random(), float(q[2]) + v[2] * 0.04), flat))
                boxes = [((0.28, tall, wide), (0, 0, 0), _tint(d["color"], r.uniform(0.75, 1.15)))]
                self.things.append({"id": f"{d['tag']}-plank", "keys": keys, "boxes": boxes, "stays": True, "made": "wood"})
                f.wreck.append((len(f.shots), {"id": f"{d['tag']}-plank", "keys": [(0.0, *keys[-1][1:]), (1e3, *keys[-1][1:])], "boxes": boxes, "stays": True, "made": "wood"}))
        self.mark("breach", at, where=(x, h * 0.5, z), power=power, normal=[-side, 0, 0])
        return x, z

    def take_up(self, weapon: str) -> None:
        """A weapon that lies about since an earlier shot is picked up in this one: it does not lie there any more."""
        for _, q in self.fight.wreck:
            if q.get("weapon") == weapon and "taken" not in q:
                q["taken"] = len(self.fight.shots)
                return

    def leftovers(self) -> None:
        """What broke in the shots before and lies near: put back into this one."""
        at = [a.at(0.0) for a in self.acts.values()]
        n = self.fight.shots.index(self) + 1
        self.things += [q for k, q in self.fight.wreck if k < n < q.get("taken", 1e9) and (not at or any(math.dist((q["keys"][0][1][0], q["keys"][0][1][2]), p) < 40 for p in at)) and q not in self.things]
        if self.link and self.fight.cars and not self.driven and n > 1:  # a shot that was put in between: the cars stand as they stood
            self.things += [{**q, "keys": [(0.0, *q["keys"][-1][1:]), (self.seconds, *q["keys"][-1][1:])]} for q in self.fight.shots[n - 2].things if q.get("car") and q.get("stays")]

    def impact(self, at, power: float = 1.0) -> None:
        """An impact frame: for two or three pictures the world is nothing but black, white and one colour. For the one or two heaviest blows of a fight."""
        self.mark("impact", at, power=power)

    def light(self, *keys) -> "Shot":
        """How bright the scene is: (seconds, 0..1 or more). For a fade, a tunnel, a flash."""
        self.lights += [(float(t), float(k)) for t, k in keys]
        return self

    def lit(self, t: float) -> float:
        return float(np.interp(t, *zip(*sorted(self.lights)))) if self.lights else 1.0

    def day(self, *keys) -> "Shot":
        """How much sun and sky there is: (seconds, 0..1). 0 is a train in a tunnel or a cloud before the moon: lamps, sparks and fire are all the light left.
        It stays as it is in the shots after this one, until one of them says otherwise."""
        self.days += [(float(t), float(k)) for t, k in keys]
        return self

    def sun(self, t: float) -> float:
        return float(np.interp(t, *zip(*sorted(self.days)))) if self.days else 1.0

    def warp(self):
        rows = [(0.0, 0.0)]
        for t, s in sorted(self.stops):
            if t <= rows[-1][0] + 1e-6 or t + s * 2.9 >= self.seconds:
                s = min(s, (self.seconds - t) / 2.95)
                if t <= rows[-1][0] + 1e-6 or s < 0.03:
                    continue
            rows += [(t, t), (t + s, t + 0.06 * s), (t + s * 2.9, t + s * 2.9)]
        rows.append((self.seconds, self.seconds))
        a, b = zip(*rows)
        return lambda t: float(np.interp(t, a, b))

    # --- working it out ---
    def drawings(self) -> list[float]:
        if not self.on or not (self.rates or self.slows):
            n = max(1, round(self.seconds * (self.on or 60)))
            return [i / (self.on or 60) for i in range(n)]
        out, last, since = [], None, 0
        for i in range(max(1, round(self.length * 24))):  # on the pictures of a film
            t = self.to_shot(i / 24)
            on = max((r for a, z, r in [*self.rates, *((a, z, 24) for a, z, _ in self.slows)] if a - 1e-6 <= t < z - 1e-6), default=self.on)
            if on != last:
                last, since = on, i if on < self.on else 0
            if (i - since) % max(1, round(24 / on)) == 0 or i == 0:
                out.append(t)
        return out

    def _frayed(self) -> None:
        """What tore in a shot before hangs down from both its ends in this one."""
        rows = []
        for q in self.lines:
            was = q.get("strung")
            if not was or was["torn"] is None or was["torn"][0] >= self.fight.shots.index(self):
                rows.append(q)
                continue
            a, b, u = np.array(was["a"]), np.array(was["b"]), was["torn"][1]
            for end, other, share in ((a, b, u), (b, a, 1 - u)):
                long = min(float(end[1]) - 0.15, share * float(np.linalg.norm(b - a)))
                if long > 0.8:
                    d = (other - end) * [1, 0, 1]
                    tip = end + 0.9 * d / (float(np.linalg.norm(d)) or 1.0) - [0, long, 0]
                    rows.append({**q, "a": tuple(end), "b": tuple(tip), "tears": False, "strung": None})
        self.lines = rows

    def solve(self) -> None:
        """Where everybody is in every drawing. What has been worked out before comes out of a drawer (kept.py)."""
        from . import kept
        if self.solved:
            return
        self.solved = True
        self.leftovers()
        self._frayed()
        was = kept.before(self)
        if not kept.get(self, was):
            self._solve()
            kept.put(self, was)

    def _solve(self) -> None:
        from . import stage
        ts, warp = self.drawings(), self.warp()
        self.ts = ts
        for a in self.acts.values():
            b = a.body()
            a.problems_of = a.problems
            b.settle_hips(self.seconds)
            made = [(b.pose(warp(c)), b.root(warp(c))) for c in ts]
            a.rows, a.facts = [P for (P, _), _ in made], [q for (_, q), _ in made]
            a.roots = [a.place * CF((r.p[0], STAND, r.p[2]), r.r) for _, r in made]
            alive.follow(a.rows, a.roots, ts, a._idle_hand)
            for i, c in enumerate(ts):
                for t0, s, k in a.trembles:
                    if t0 <= c < t0 + s:
                        a.rows[i] = _shiver(a.rows[i], c, k * min(1.0, (c - t0 + 0.03) / 0.12, (t0 + s - c) / 0.12))
            a.world = [None] * len(ts)
            a.body_made = b
            cuts.fit(a) if a.between else stage.carry_on(a)
        if self.link:  # nothing here meets anything: it starts and ends on pictures that are worked out already
            stage.calm(self)
            for a in self.acts.values():
                cuts.fit(a)
            self._tear()
            split.come_apart(self)
            cuts.film(self)
            from .camera import clear_view
            clear_view(self)
            return
        if self.open:
            stage.open_faces(self)
        for k in range(3):  # each one's hands move the other, so go round until it has settled
            for a in self.acts.values():
                for q in a.touches:
                    self._meet(a, q, ts, first=k == 0)
        if self.clear:
            from .camera import settle
            settle(self)
            stage.clear_faces(self)
        if self.solid:
            from .solid import part
            part(self)
        self._aim()
        if self.clear:
            stage.clear_blades(self)
        stage.calm(self)
        self._fall()
        self._tear()
        split.come_apart(self)
        from .camera import settle
        settle(self)

    def _aim(self) -> None:
        """A blade that is held against something keeps its line, whatever the arm had to do since: no edge that beats up and down like a wiper."""
        for a in self.acts.values():
            for q in a.touches:
                if q["aim"] is None or q["hold"] < 0.08 or not a.weapon:
                    continue
                at = [i for i, t in enumerate(self.ts) if q["at"] - 1e-6 <= t <= q["at"] + q["hold"] + 1e-6]
                e = CHAINS[q["chain"]][2]
                b = CHAINS[q["chain"]][1]
                want = {i: unit(np.asarray(self.where(q["aim"], i), float) - self.frames(a, i)[e].p) for i in at}
                for i in at:
                    P = self.frames(a, i)
                    to = unit(sum(want[k] * (1.0 - 0.28 * abs(k - i)) for k in range(i - 3, i + 4) if k in want))
                    now = P[e].r @ GRIP @ np.array([0, 0, -1.0])
                    axis = np.cross(now, to)
                    n = float(np.linalg.norm(axis))
                    if n > 1e-6:
                        a.rows[i] = {**a.rows[i], e: CF(a.rows[i][e].p if e in a.rows[i] else (0, 0, 0), P[b].r.T @ axis_angle(axis / n, math.atan2(n, float(now @ to))) @ P[e].r)}
                for i in at:
                    a.world[i] = None

    def _fall(self) -> None:
        """What a hand lets go falls from exactly where the hand had it, turning, and comes to rest flat on the floor."""
        for q in self.things:
            if q.get("out_of"):
                F, K = blade(q["out_of"], self.frames(q["out_of"], self.drawing(q["keys"][0][0]))), q["keys"]
                e = np.array(euler_of(F.r), float)
                e += 360 * np.round((np.array(K[1][2], float) - e) / 360)  # the short way round to the next key
                q["keys"] = [(K[0][0], (float(F.p[0]), float(F.p[1]), float(-F.p[2])), tuple(float(x) for x in e)), *K[1:]]
                q["out_of"] = None
        for a in self.acts.values():
            for t, w, push in a.drops:
                if not w:
                    continue
                ends = [m + k * z[2] / 2 for z, m, _ in WEAPONS[w][0] for k in (-1, 1)]
                low = lambda p, e: float(p[1]) - max(euler_yxz(e)[1, 2] * x for x in ends)  # its lowest point, not only the grip
                i = self.drawing(t)
                F = blade(a, self.frames(a, i))
                now, was = F.p.copy(), blade(a, self.frames(a, max(0, i - 1))).p
                v = (now - was) / max(1 / 24, self.ts[i] - self.ts[max(0, i - 1)]) * 0.4 + np.array(spot3(push), float)
                e, spin = np.array(euler_of(F.r), float), np.array([-150.0, 90.0, 60.0])
                keys, c, bounced = [], t, 0.0
                while c < t + 2.0:
                    keys.append((round(c, 4), (float(now[0]), float(now[1]), float(-now[2])), tuple(float(x) for x in e)))
                    if bounced and c > bounced + 0.24:
                        break
                    c += 1 / 24
                    v[1] -= 70 / 24
                    now, e = now + v / 24, e + spin / 24
                    if low(now, e) <= 0.16:
                        now[1] += 0.16 - low(now, e)
                        if not bounced:  # flat, one short hop, and still
                            v, bounced = v * (0.45, -0.28, 0.45), c
                            spin = np.array([(180.0 * round(e[0] / 180) - e[0]) * 4, 160.0, (90.0 * round(e[2] / 90) - e[2]) * 4])  # over onto its side within a quarter of a second
                            self.mark("clatter", c, who=a.who.id, power=0.8, where=(float(now[0]), 0.1, float(-now[2])))
                self.things.append({"id": f"{w}-dropped", "keys": keys, "weapon": w, "stays": True})
            a.drops = []

    def _tear(self) -> None:
        """Nobody runs through a taut thread as if it were air: it parts where the body meets it."""
        joints = (("Neck", 0.85), ("Waist", 1.0), ("Root", 0.9), ("LeftKnee", 0.5), ("RightKnee", 0.5))
        for q in self.lines:
            if not q["tears"] or q["cut"] is not None or q["fire"] is not None:
                continue
            tied = [e[0] for e in (q["a"], q["b"]) if isinstance(e, tuple) and isinstance(e[0], Act)]
            for i, t in enumerate(self.ts):
                if not q["at"] + q["drawn"] <= t < q["until"] or q["cut"] is not None:
                    continue
                a, b = (np.asarray(self.where(q[k], i), float) for k in "ab")
                d = b - a
                for who in self.acts.values():
                    if who in tied or any(x <= t < y for x, y in who.gone):
                        continue
                    P = self.frames(who, i)
                    for j, r in joints:
                        u = float(np.clip((P[j].p - a) @ d / max(1e-9, d @ d), 0, 1))
                        if np.linalg.norm(a + d * u - P[j].p) < r:
                            q["cut"], q["share"] = t, min(0.92, max(0.08, u))
                            if q.get("strung") is not None and q["strung"]["torn"] is None:
                                q["strung"]["torn"] = (self.fight.shots.index(self), q["share"])
                            break
                    if q["cut"] is not None:
                        break
        self.lines = [q for q in self.lines if q["cut"] is None or q["cut"] > q["at"] + 1e-6 or not q["tears"]]  # one that would hang through somebody from the start is not there

    def drawing(self, t: float) -> int:
        """Which drawing is on screen at a time."""
        return max(0, bisect_right(self.ts, t + 1e-4) - 1)

    def away(self, i: int) -> frozenset:
        """What is left out of the set at drawing i."""
        return frozenset(self.without) | {g for t, g in self.broken if self.ts[i] >= t - 1e-6} | (self.hidden[i] if self.hidden else frozenset())

    def glide(self, a: Act, i: int, now: float | None, fast: float = 9.0):
        """How far a fast body has travelled since its last drawing: the pose waits for the next drawing, the way over the ground does not.
        Without it somebody who runs or flies would shake on a screen that follows them."""
        if now is None or i + 1 >= len(self.ts) or now <= self.ts[i] + 1e-6:
            return None
        h = self.ts[i + 1] - self.ts[i]
        d = self.frames(a, i + 1)["Root"].p - self.frames(a, i)["Root"].p
        return d * min(1.0, (now - self.ts[i]) / h) if float(np.hypot(d[0], d[2])) > fast * h else None

    def frames(self, a: Act, i: int) -> dict:
        if a.world[i] is None:
            a.world[i] = forward(a.rows[i], root=a.roots[i])[1]
        return a.world[i]

    def where(self, to, i: int) -> np.ndarray:
        """The place something is at, at drawing i, as the game counts: (right, up, BACK). `s.put`, `s.thing` and `s.mark` count (right, up, FORWARD): turn the sign of
        the last number before you give it to them. To hang something on a body give them the pair itself: (act, "right-hand")."""
        if callable(to):
            return np.asarray(to(i), float)
        if isinstance(to[0], Act):
            a, name = to[0], to[1]
            P = self.frames(a, i)
            if name == "blade":
                return blade(a, P).at((0, 0, -float(to[2])))
            j, o = _pick(SPOTS, name, "place on a body")
            return P[j].at(np.add(o, spot3(to[2]) if len(to) > 2 else 0))
        return spot3(to)

    def _meet(self, a: Act, q: dict, ts, first: bool) -> None:
        if first:
            q["raw"] = {}
        for i, t in enumerate(ts):
            w = 1.0 if q["at"] - 1e-6 <= t <= q["at"] + q["hold"] + 1e-6 else _smooth(1 - (q["at"] - t) / q["in"]) if t < q["at"] and q["in"] > 1e-6 else _smooth(1 - (t - q["at"] - q["hold"]) / q["out"]) if t > q["at"] and q["out"] > 1e-6 else 0.0
            w *= q["weight"]
            if w <= 0.001:
                continue
            goal = self.where(q["to"], i) + a.roots[i].r @ q["off"]
            P, miss = reach(a.rows[i], a.roots[i], q["chain"], goal, w, a.facts[i], q["assist"], q["stretch"], q["gap"], q["keep"], self.where(q["aim"], i) if q["aim"] is not None else None)
            a.rows[i], a.world[i] = P, None
            if w > 0.99:
                q["miss"] = max(q.get("miss", 0.0) if not first else 0.0, miss)


def blade(a: Act, P: dict) -> CF:
    """The frame of what a fighter holds: it points along -Z."""
    return P["RightWrist"] * CF((0, 0, 0), GRIP)


def heading(a, b) -> float:
    """Degrees to the left that somebody at a must turn to look at b."""
    return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))


def _shiver(P: dict, t: float, k: float) -> dict:
    """Strain: a fast, small sway that flows, not a jump there and back with every drawing, which looks broken."""
    s, s2 = 0.62 * math.sin(2 * math.pi * 6.3 * t), 0.62 * math.sin(2 * math.pi * 4.7 * t + 1.1)
    out = dict(P)
    for j, (x, z) in {"Waist": (0.8, 0.7), "Neck": (0.9, -0.8), "LeftShoulder": (1.6, 0.9), "RightShoulder": (-1.4, 0.9), "LeftElbow": (1.5, 0), "RightElbow": (1.7, 0)}.items():
        q = out.get(j, CF())
        out[j] = CF(q.p, q.r @ euler_yxz((x * k * s, 0.6 * k * s2, z * k * s)))
    r = out.get("Root", CF())
    out["Root"] = CF(r.p + np.array([0.022 * k * s, 0, 0.018 * k * s2]), r.r)
    return out


def reach(P: dict, root: CF, chain: str, goal, w: float, facts: dict | None = None, assist: float = 0.8, stretch: float = 0.45, gap: float = 0.0, keep: bool = False, aim=None) -> tuple[dict, float]:
    """Puts the end of a limb on a place in the scene with the whole body: (pose, how much it still misses).
    First the limb alone; what is missing the hips and the chest give, with the standing feet left where they are; the last bit is a limb
    drawn longer than it is, as an animator would."""
    a, b, e, _ = CHAINS[chain]
    foot = "foot" in chain
    J, W = forward(P, root=root)
    l1 = float(np.linalg.norm(np.subtract(R15[b][1], R15[a][2])))
    l2 = float(np.linalg.norm(np.subtract(R15[e][1], R15[b][2]) if foot else np.subtract(np.subtract(R15[e][1], R15[b][2]), R15[e][2])))
    turned_as = W[e].r
    goal = np.asarray(goal, float)
    goal = goal + unit(J[a].p - goal) * gap
    far = lambda J: float(np.linalg.norm(goal - J[a].p)) - (l1 + l2) * 0.985
    short = far(J)
    if short > 0 and assist > 0:
        move = min(short, assist) * w
        u = unit(goal - J[a].p)
        feet = {s: W[s.capitalize() + "Ankle"] for s in B.SIDES if facts and facts["planted"][s] and chain != f"{s}-foot"}
        P = dict(P)
        if not foot:  # the chest turns its shoulder in
            pivot = J["Waist"].p
            arm = J[a].p - pivot
            ax = np.cross(arm, u)
            n = float(np.linalg.norm(ax))
            if n > 1e-5:
                ang = min(math.radians(26), 0.55 * move / max(0.4, n / 1.0) * 1.0)
                turned = axis_angle(ax / n, ang) @ W["Waist"].r
                was = W["Neck"].r
                P["Waist"] = CF((0, 0, 0), W["Root"].r.T @ turned)
                P["Neck"] = CF((0, 0, 0), turned.T @ was)
                J, W = forward(P, root=root)
                move = max(0.0, min(assist, far(J))) * w
        if move > 0:
            q = P.get("Root", CF())
            P["Root"] = CF(q.p + root.r.T @ (unit(goal - J[a].p) * np.array([1, 0.6, 1])) * move, q.r)
        for s, f in feet.items():
            P = solve_limb(P, f"{s}-foot", f, 1.0, root=root, pole=root.r.T @ (W["Root"].r @ np.array([0, 0, -1.0]) + 0.7 * (f.r @ np.array([0, 0, -1.0])) + np.array([0, 0.1, 0])))
        J, W = forward(P, root=root)
    if foot:
        pole = root.r.T @ (W["Root"].r @ np.array([0, 0.25, -1.0]))
    else:
        side = 1 if chain[0] == "r" else -1
        pole = root.r.T @ (W["Waist"].r @ (np.array(POLES[chain], float) + np.array([0.45 * side, -0.25, -0.2])))
    out = solve_limb(P, chain, CF(goal, W[e].r), w, root=root, pole=pole)
    short = far(J)
    if short > 0 and stretch > 0:
        x = min(short, stretch) * w
        for j, part in ((b, 0.55), (e, 0.45)):
            out[j] = CF((0, -x * part, 0), out[j].r)
    if aim is not None:  # turn the hand on the shortest way until what it holds points there
        hand = forward(out, root=root)[1][e]
        now, want = hand.r @ GRIP @ np.array([0, 0, -1.0]), unit(np.asarray(aim, float) - hand.p)
        axis = np.cross(now, want)
        n = float(np.linalg.norm(axis))
        turned_as = axis_angle(axis / n, math.atan2(n, float(now @ want))) @ hand.r if n > 1e-6 else hand.r
    if keep or aim is not None:
        out[e] = CF(out[e].p if e in out else (0, 0, 0), slerp_matrix(out[e].r if e in out else np.eye(3), forward(out, root=root)[1][b].r.T @ turned_as, w))
    end = forward(out, root=root)
    miss = float(np.linalg.norm((end[0][e].p if foot else end[1][e].p) - goal))
    return out, miss


MADE: list = []  # the scenes a script has made, while `load` runs it


def load(script: Path) -> "Fight":
    """The scene a script describes, without writing anything."""
    import runpy
    MADE[:] = [None]
    try:
        runpy.run_path(str(script), run_name="flame_motion_script")
        f = MADE[-1]
    finally:
        MADE.clear()
    if f is not None:
        f._whole()
    if f is None:
        raise FlameError(f"{script.name} makes no Fight.", "no-fight", str(script), 'Start it with f = Fight("id") and end it with f.save().')
    return f


class Fight:
    """A scene for two or more: fighters, a set, shots one after the other."""

    def __init__(self, id: str, title: str | None = None, about: str = "", on: float = 12, stage: str | None = None):
        self.id, self.title, self.about, self.on, self.stage, self.staged = id, title or id.replace("-", " ").capitalize(), about, on, stage or "dusk", stage is not None  # day, dusk, moon, night; a place brings its own
        self.fighters: dict[str, Fighter] = {}
        self.shots: list[Shot] = []
        self.props: list[dict] = []
        self.pieces: list = []  # what the place looks like where nobody can touch it (places.py)
        self.light: dict = {}  # changes to how the stage is lit, for Flame FX: any of the values in flame.over.STAGES, such as {"fog": {...}, "lamps": [...]}
        if MADE:
            MADE.append(self)
        who = sys._getframe(1)
        self.script = os.path.abspath(who.f_code.co_filename)  # every shot is worked out by a program of its own, which reads the script again
        self.again = who.f_globals.get("__name__") == "__mp_main__"
        self.space: tuple | None = None
        self.side: int | None = None  # which side of the two the camera is on, for beats.py
        self.middle, self.way, self.length = (0.0, 0.0), (0.0, 1.0), 0.0  # where a place wants its fight: round this, along that way, over so many studs (0 = no end)
        self.doors: list[dict] = []  # doors of the place that somebody can break out of
        self.gone: set[str] = set()  # tagged parts that are broken for good
        self.strung: list[dict] = []  # threads that hang in the place from a shot on, see `hang`
        self.embers: bool | str = False  # they burn: True, or who set them on fire
        self.loaded, self.cars = False, {}
        self.wreck: list[tuple] = []  # what lies about since a shot: (its number, a thing)
        self.colors: dict = {}  # of its effects: dust, trail, hit, sparks
        self.blood = True  # wounds, blood and dark red cut faces; False for a game that must stay without them
        for w in tuple(kit._AS_MADE):  # another fight in this process had it bigger
            kit.resize(w, 1.0)
        self.styles: dict = {}  # an effect of your own for a kind of moment, or None for no effect
        self.where: str | None = None  # the finished place it stands in, for the sound
        self.elements: dict = {}  # what the blows of a fighter are made of, for Flame FX: {"red": "fire"}
        self.flowing, self.joined = True, False  # what is missing between two shots is put there, see cuts.py
        self.done = False

    def fighter(self, id: str, stance: str = "fight", weapon: str | None = None, element: str | tuple | None = None, wear: str | None = None, color: str | None = None, accent: str | None = None, **look) -> Fighter:
        """`wear` = clothes by name (`flame motion blocks wear` lists them), with `color` and `accent` of your own; whatever else a look can say goes on top.
        `element` = what their blows are made of when Flame FX draws them: fire, water, blood, lightning, ice, shadow, wind, light, poison, blossom.
        In other colours: element=("fire", "crimson")."""
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,30}", id) or id in ("root", "camera", *self.fighters):
            raise FlameError(f"A fighter cannot be called '{id}'.", "invalid-id", fix="One lowercase word, another for each: f.fighter(\"red\"). root and camera are taken.")
        _pick(STANCES, stance, "stance")
        if weapon:
            _pick(WEAPONS, weapon, "weapon")
        if wear:
            from .wear import dress
            put = dress(wear, color, accent)
            taken = [x.look["hair"][1] for x in self.fighters.values() if x.look.get("hair")]
            if put["hair"] and put["hair"][1] in taken and "hair" not in look:  # two with the same head cannot be told apart in a fast shot
                put = dress(wear, color, accent, next((c for c in ("#E8E2D6", "#8A4B22", "#C79A3A", "#5A6478") if c not in taken), None))
            look = {**put, **look, "clothes": [*put["clothes"], *look.get("clothes", [])]}
        self.fighters[id] = Fighter(self, id, stance, weapon, look)
        if element:
            self.elements[id] = element
        return self.fighters[id]

    def weapon_size(self, weapon: str, by: float) -> None:
        """Makes a kind of weapon bigger or smaller for this whole fight: f.weapon_size("scythe", 1.4). Say it before the first shot; reach and distances follow."""
        kit.resize(weapon, by)

    def box(self, at, size, color: str, turn=(0, 0, 0), **more) -> None:
        """A block of the set: its middle (right, up, forward), its size (right, up, forward), a colour. made="wood", "stone", "carpet", "metal"
        tells the effects and the sound what happens when somebody meets it."""
        p = spot3(at)
        self.props.append({"position": [round(float(x), 3) for x in p], "size": [float(x) for x in size], "color": color, "rotation": [float(x) for x in turn], **more})

    def ball(self, at, size, color: str, turn=(0, 0, 0), **more) -> None:
        """A round block of the set: a rock, a hill, a bush. size may differ in every direction."""
        self.box(at, size, color, turn, shape="ball", **more)

    def post(self, at, size, color: str, turn=(0, 0, 0), **more) -> None:
        """An upright round block: a trunk, a pillar, a barrel. size = (width, height, depth)."""
        self.box(at, size, color, turn, shape="post", **more)

    def place(self, name: str, **k) -> None:
        """A finished place round the fight: "forest" (way=(from, to) along forward, wide=(left, right) free of trees)."""
        from . import places
        places.build(self, name, **k)
        self.where = name

    def inside(self, low, high) -> None:
        """The room the camera never leaves, corner to corner in (right, up, forward): put it a little inside the walls. A camera asked for
        behind a wall stands in front of it and looks wider, so that it shows the same and no wall has to go."""
        self.space = np.minimum(spot3(low), spot3(high)), np.maximum(spot3(low), spot3(high))

    def _indoors(self, eye, at, fov: float) -> tuple:
        if self.space is None:
            return eye, fov
        lo, hi = self.space
        at = np.clip(at, lo + 0.05, hi - 0.05)
        d = eye - at
        with np.errstate(divide="ignore", invalid="ignore"):
            k = np.where(d > 1e-9, (hi - at) / d, np.where(d < -1e-9, (lo - at) / d, 9.0))
        k = float(min(1.0, np.min(k)))
        return at + d * k, min(100.0, 2 * math.degrees(math.atan(math.tan(math.radians(fov) / 2) / max(k, 0.05))))

    def shot(self, seconds: float, name: str = "", on: float | None = None, fresh: bool = False, plain: bool = False) -> Shot:
        """The next shot. `on` is how many drawings a second its bodies get: 12 is anime, 24 for a fast turn, 0 for as many as the screen shows.
        It goes on where the last one stopped: whoever has to be somewhere else, or up from the floor, is seen getting there first, in a short shot that is put in
        between by itself. fresh=True is a real cut to another time or place, plain=True leaves only this one cut as it is."""
        on = self.on if on is None else on
        if self.shots:
            cars.park(self.shots[-1])
        s = Shot(self, round(seconds * 24) / 24, name or f"shot-{len(self.shots) + 1}", on)
        s.start = round(sum(q.length for q in self.shots), 6)
        s.without |= self.gone
        s.fresh, s.plain = fresh, plain
        if self.shots and (was := self.shots[-1].sun(1e9)) < 1.0:  # a tunnel goes on after the cut
            s.day((0.0, was))
        self.shots.append(s)
        for n, q in enumerate(self.strung):
            s.line(q["a"], q["b"], color=q["color"], thick=q["thick"], fire=0.02 if self.embers and n % 3 == len(self.shots) % 3 else None, burns=max(1.6, seconds * 1.4), by=self.embers if isinstance(self.embers, str) else None)
            s.lines[-1]["strung"] = q  # the thread itself: `f.strung.clear()` takes them down for the shots after
        return s

    def hang(self, a, b, color: str = "#C8203A", thick: float = 0.11) -> None:
        """A thread, a rope or a chain that hangs in the place from the next shot to the end of the fight, between two places (right, up, forward). Whoever runs into it tears it,
        and what is left of it goes on hanging from both ends. After `f.embers = True` they burn, some in every shot. `f.strung.clear()` takes all of them down for the shots that come after."""
        self.strung.append({"a": tuple(map(float, a)), "b": tuple(map(float, b)), "color": color, "thick": thick, "torn": None})

    @staticmethod
    def spot(right: float, forward: float, up: float = 0.0, yaw: float = 0.0, pitch: float = 0.0, air: bool = False) -> B.Spot:
        """A place for a foot, for `act.foot`: seen from between the feet, or with air=True beside the hips."""
        return B.Spot(right, forward, up, yaw, pitch, air)

    @property
    def seconds(self) -> float:
        return round(sum(s.length for s in self.shots), 4)

    def solve(self, only=None) -> "Fight":
        for s in self.shots:
            if only is None or s in only or s.name in only:
                s.solve()
        return self

    def view(self, s: Shot, t: float) -> tuple[list, list, float]:
        """The camera of a shot at a time as three plain things: where it is, what it looks at, its field of view."""
        c, fov = self.camera(s, min(t, s.seconds))
        return c.p.tolist(), (c.p - c.r[:, 2] * 10).tolist(), fov

    @property
    def way(self) -> np.ndarray:
        """Along which line (right, forward) a place wants its fight. Any two numbers will do."""
        return self._way

    @way.setter
    def way(self, to) -> None:
        d = np.array([float(x) for x in to])
        self._way = d / (float(np.hypot(*d)) or 1.0)

    def camera(self, s: Shot, t: float) -> tuple[CF, float]:
        """The camera of a shot at a time, without any shake."""
        K = s.keys or [{"t": 0.0, "eye": (6, 5, -8), "at": (0, 3, 0), "fov": 50.0, "roll": 0.0, "how": "smooth"}]
        def place(v, when=None):
            if isinstance(v[0], Act):
                return s.where(v, s.drawing(when if when is not None else t)) if isinstance(v[1], str) else s_follow(s, v, t)
            return spot3(v)
        i = max(0, sum(1 for k in K if k["t"] <= t + 1e-9) - 1)
        k = K[i]
        n = K[min(i + 1, len(K) - 1)]
        if n["how"] == "glide" and n is not k:  # on a smooth road through all its places
            near = K[max(0, i - 1):i + 3]
            row = np.array([[*place(q["eye"], q["t"]), *place(q["at"], q["t"]), q["roll"], q["fov"]] for q in near])
            v = _glide([q["t"] for q in near], row, t, min(i, 1))
            eye, fov = self._indoors(_turned(v[:3], v[3:6], s.nudge), v[3:6], float(v[7]))
            c = look_at(eye, v[3:6])
            return CF(c.p, c.r @ axis_angle((0, 0, 1), math.radians(v[6]))), fov
        x = 0.0 if n is k else HOW[n["how"]](max(0.0, min(1.0, (t - k["t"]) / max(1e-6, n["t"] - k["t"]))))
        mix = lambda a, b: a + (b - a) * x
        eye, at = mix(place(k["eye"], k["t"]), place(n["eye"], n["t"])), mix(place(k["at"], k["t"]), place(n["at"], n["t"]))
        eye, fov = self._indoors(_turned(eye, at, s.nudge), at, mix(k["fov"], n["fov"]))
        c = look_at(eye, at)
        return CF(c.p, c.r @ axis_angle((0, 0, 1), math.radians(mix(k["roll"], n["roll"])))), fov

    def at(self, t: float) -> tuple[Shot, float]:
        for s in self.shots:
            if t < s.start + s.length - 1e-6:
                return s, s.to_shot(t - s.start)
        return self.shots[-1], self.shots[-1].seconds - 1e-3

    def save(self) -> Path:
        """Writes the clips, the effect file that plays all of it in a game, and what the pictures need."""
        if MADE or self.again:  # only read
            return Path()
        from . import work
        self._whole()
        return work.save_fight(self)

    def _whole(self) -> None:
        """What is done once, when the script has said everything: the cars stand where they were left, and the short shots between its shots are put in. The programs
        that draw it, those that write it for the game and the one that runs the script must all have the same shots."""
        if self.loaded:
            return
        self.loaded = True  # out of a script of its own: what is worked out for it may be kept
        if self.shots:
            cars.park(self.shots[-1])
            cuts.join(self)


def _tint(color: str, k: float) -> str:
    return "#" + "".join(f"{max(0, min(255, round(int(color[i:i + 2], 16) * k))):02X}" for i in (1, 3, 5))


def _turned(eye, at, nudge) -> np.ndarray:
    """The eye, led round what it looks at by (degrees to the side, degrees up, how much further away)."""
    if not any(nudge):
        return eye
    d = axis_angle((0, 1, 0), math.radians(nudge[0])) @ (eye - at)
    flat = float(np.hypot(d[0], d[2])) or 1e-6
    r, e = float(np.linalg.norm(d)) * (1 + (nudge[2] if len(nudge) > 2 else 0.0)), math.radians(max(-24.0, min(74.0, math.degrees(math.atan2(d[1], flat)) + nudge[1])))
    p = at + np.array([d[0] / flat * r * math.cos(e), r * math.sin(e), d[2] / flat * r * math.cos(e)])
    p[1] = max(0.45, p[1])
    return p


def _glide(ts, P: np.ndarray, t: float, i: int) -> np.ndarray:
    """A curve through points at given times without a stop at any of them, between point i and the next."""
    def slope(j):
        a, b = max(0, j - 1), min(len(ts) - 1, j + 1)
        return (P[b] - P[a]) / max(1e-6, ts[b] - ts[a])
    h = ts[i + 1] - ts[i]
    x = max(0.0, min(1.0, (t - ts[i]) / h))
    return (2 * x**3 - 3 * x**2 + 1) * P[i] + (x**3 - 2 * x**2 + x) * h * slope(i) + (3 * x**2 - 2 * x**3) * P[i + 1] + (x**3 - x**2) * h * slope(i + 1)


def s_follow(s: Shot, v, t: float) -> np.ndarray:
    """A place that goes along with somebody, softly: their hips over the last and next moments, seen from how they faced at the cut."""
    a, off = v[0], v[1]
    soft = float(v[2]) if len(v) > 2 else 0.22
    if a.rows:
        ts = s.ts
        mids = [(x + y) / 2 for x, y in zip(ts, [*ts[1:], s.seconds])]
        def hips(q):
            i = float(np.interp(q, mids, range(len(ts))))
            k = int(i)
            n = min(len(ts) - 1, k + 1)
            return s.frames(a, k)["Root"].p * (1 - (i - k)) + s.frames(a, n)["Root"].p * (i - k)
    else:
        def hips(q):
            return a.ground(q).p + np.array([0, 2.0, 0])
    n = 9
    w = np.hanning(n + 2)[1:-1]
    p = sum(hips(t + soft * (k / (n - 1) * 2 - 1)) * w[k] for k in range(n)) / w.sum()
    p = np.array([p[0], 0.0 if len(v) < 4 else p[1], p[2]])
    return p + a.place.r @ spot3(off)


from . import beats, cars, pairs, powers  # noqa: E402,F401  what two do together adds itself to Shot, and finished pieces to Fight
