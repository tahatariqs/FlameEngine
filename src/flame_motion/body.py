"""How a body moves here: numbers on curves, feet that stay where they were put, and a weapon that swings round the shoulders.

Nothing in this file knows a punch from a wave. `kit` writes keys into a Body, and `bake` turns it into an ordinary Flame clip.
Lengths are studs, angles degrees. Forward, right and up are positive; a lean, bend or nod is positive when it goes forward.
"""
from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field

import numpy as np

from flame.motion import CHAINS, POLES, R15, SIZES, STAND, forward, solve_limb
from flame.xform import CF, axis_angle, euler_yxz, slerp_matrix, unit

from . import alive

FPS = 60
GROUPS = {"at": ("x", "y", "fwd"), "hips": ("lean", "turn", "tilt"), "chest": ("bend", "twist", "side"), "head": ("nod", "look", "cock"),
          "right": ("r_raise", "r_out", "r_roll", "r_elbow", "r_wrist", "r_flick"), "left": ("l_raise", "l_out", "l_roll", "l_elbow", "l_wrist", "l_flick"),
          "swing": ("w_plane", "w_angle", "w_lag", "w_reach", "w_hold", "w_high", "w_turn", "w_ahead", "w_side", "w_free")}
CHANNELS = [c for g in GROUPS.values() for c in g]
GROUP_OF = {c: g for g, cs in GROUPS.items() for c in cs}
LEAD = {"at": 0.055, "hips": 0.06, "chest": 0.035, "head": 0.045, "right": 0.0, "left": 0.0, "swing": 0.0}  # power travels from the floor to the hand
SOLE = float(forward({})[1]["LeftAnkle"].p[1]) + STAND  # height of a flat foot's middle
HIP_Y = STAND + R15["Root"][1][1]  # height of the point the hips turn about
BALL = np.array([0.0, -0.15, -0.36])  # the ball of the foot, from the foot's middle
LEG = float(np.linalg.norm(np.subtract(R15["LeftKnee"][1], R15["LeftHip"][2])) + np.linalg.norm(np.subtract(R15["LeftAnkle"][1], R15["LeftKnee"][2]))) * 0.994
STRIDE = 1.12  # how far beside its hip a foot may stand before it is pulled along
WRIST = 48.0  # degrees a hand with a weapon bends without giving way
BLADE = np.array([0.0, -math.cos(math.radians(57)), -math.sin(math.radians(57))])  # where a held blade points, seen from the hand; Flame FX draws its blades the same way
SIDES = ("left", "right")
_HALF = {j: [(-v / 2, v / 2) for v in size] for j, size in SIZES.items()}


# --- curves ----------------------------------------------------------------------------------------------------------------
@dataclass
class Key:
    t: float
    v: float
    how: str = "flow"  # flow: pass through; stop: come to rest; hit: arrive fast and go on; snap: arrive fast and stop dead
    a: float | None = None  # slope before and after, when they are fixed
    b: float | None = None


class Track:
    """One number over time. Slopes are chosen so that nothing overshoots unless a key asks for it."""

    def __init__(self, rest: float):
        self.rest, self.keys, self._slopes = rest, [], None

    def add(self, k: Key) -> None:
        i = bisect.bisect_left([q.t for q in self.keys], k.t - 1e-4)
        while i < len(self.keys) and abs(self.keys[i].t - k.t) <= 1e-4:
            self.keys.pop(i)
        self.keys.insert(i, k)
        self._slopes = None

    def slopes(self):
        if self._slopes is None:
            K = self.keys
            d = [(q.v - p.v) / (q.t - p.t) for p, q in zip(K, K[1:])]
            out = []
            for i, k in enumerate(K):
                before, after = d[i - 1] if i else 0.0, d[i] if i < len(d) else 0.0
                if k.how == "hit":
                    a = 2.2 * before
                    b = math.copysign(min(abs(a), 3 * abs(after)), a) if before * after > 0 else 0.0
                elif k.how == "snap":
                    a, b = 2.2 * before, 0.0
                elif k.how == "stop" or not i or i == len(d) or before * after <= 0:
                    a = b = 0.0
                else:
                    a = b = 3 * before * after / (max(before, after, key=abs) + 2 * min(before, after, key=abs))  # never steeper than its neighbours allow
                out.append((k.a if k.a is not None else a, k.b if k.b is not None else b))
            self._slopes = out
        return self._slopes

    def at(self, t: float) -> tuple[float, float]:
        """Value and speed."""
        K = self.keys
        if not K:
            return self.rest, 0.0
        if t <= K[0].t:
            return K[0].v, 0.0
        if t >= K[-1].t:
            return K[-1].v, 0.0
        i = bisect.bisect_right([k.t for k in K], t) - 1
        p, q, S = K[i], K[i + 1], self.slopes()
        h, x = q.t - p.t, (t - p.t) / (q.t - p.t)
        m, n = S[i][1] * h, S[i + 1][0] * h
        v = (2 * x**3 - 3 * x**2 + 1) * p.v + (x**3 - 2 * x**2 + x) * m + (3 * x**2 - 2 * x**3) * q.v + (x**3 - x**2) * n
        s = (6 * x**2 - 6 * x) * p.v + (3 * x**2 - 4 * x + 1) * m + (6 * x - 6 * x**2) * q.v + (3 * x**2 - 2 * x) * n
        return v, s / h

    def cut(self, t: float) -> None:
        """Forget what was planned after t, and be at t exactly where and as fast as the plan was."""
        v, s = self.at(t)
        if self.keys:
            for k, (a, b) in zip(self.keys, self.slopes()):  # the way here must not change because the way on did
                k.a, k.b = a, b
        self.keys = [k for k in self.keys if k.t < t - 1e-4]
        self.add(Key(t, v, a=s, b=s))


# --- feet --------------------------------------------------------------------------------------------------------------------
@dataclass
class Spot:
    """Where a foot is: on the floor of the scene, or in the air beside the hips (then it follows them, somersaults included)."""
    x: float
    fwd: float
    y: float = 0.0
    yaw: float = 0.0
    pitch: float = 0.0  # toes down is positive
    air: bool = False


@dataclass
class Swing:
    t0: float
    t1: float
    to: Spot
    lift: float = 0.3
    ease: str = "smooth"
    peel: float = 34.0  # how far the heel comes up as it leaves


@dataclass
class Foot:
    home: Spot
    swings: list = field(default_factory=list)

    def cut(self, t: float) -> None:
        self.swings = [s for s in self.swings if s.t0 < t - 1e-4]

    def spot(self, t: float) -> Spot:
        """The last place it was sent to by time t."""
        return next((s.to for s in reversed(self.swings) if s.t0 <= t), self.home)


EASE = {"smooth": lambda x: x * x * (3 - 2 * x), "in": lambda x: x**2.2, "out": lambda x: 1 - (1 - x) ** 2.2, "even": lambda x: x, "travel": lambda x: x if x < 0.7 else 0.7 + 0.3 * (1.55 * ((x - 0.7) / 0.3) - 0.55 * ((x - 0.7) / 0.3) ** 2)}


# --- the body ---------------------------------------------------------------------------------------------------------------
class Body:
    def __init__(self, rest: dict, feet: tuple[Spot, Spot]):
        self.tracks = {c: Track(float(rest.get(c, 0.0))) for c in CHANNELS}
        self.feet = {"left": Foot(feet[0]), "right": Foot(feet[1])}
        self.travel: list[tuple[float, float, float, float]] = []  # (time, x, forward, turn): where the whole character has walked to
        self.reaches: list[dict] = []  # hands sent to a place
        self.two_hands = False
        self.grips = (0.16, -0.34)  # how far along the shaft each hand holds it
        self.blade = 0.0  # how far the held thing reaches past the hand
        self.breath = 1.0
        self.loose = 0.0
        self.pant, self.sway = 0.29, 0.0  # breaths a second; how restless they stand
        self.loop: float | None = None
        self.pace = 0.0  # studs per second of a loop that walks on the spot
        self.drop = np.zeros(1)

    # -- where things are ----------------------------------------------------------------------------------------------------
    def value(self, c: str, t: float) -> float:
        return self.tracks[c].at(t)[0]

    def root(self, t: float) -> CF:
        if self.pace:
            return CF((0, 0, -self.pace * t))
        T = self.travel
        if not T:
            return CF()
        if t <= T[0][0]:
            x, f, a = T[0][1:]
        elif t >= T[-1][0]:
            x, f, a = T[-1][1:]
        else:
            i = bisect.bisect_right([k[0] for k in T], t) - 1
            u = (t - T[i][0]) / (T[i + 1][0] - T[i][0])
            x, f, a = (p + (q - p) * u for p, q in zip(T[i][1:], T[i + 1][1:]))
        return CF((x, 0, -f), axis_angle((0, 1, 0), math.radians(a)))

    def _state(self, t: float) -> dict:
        if self.loop:
            t %= self.loop
        s = {c: k.at(t)[0] for c, k in self.tracks.items()}
        if self.breath:
            n = round((self.loop or 0) / 3.4) or 1
            w = 2 * math.pi * (n / self.loop if self.loop else self.pant) * t
            b = self.breath
            if self.sway and not self.loop:  # nobody who is about to fight stands like a post: the weight goes from foot to foot, the hands do not rest
                k, u = self.sway * max(0.0, 1 - abs(s["lean"]) / 60) * (s["y"] > -1.7), 2 * math.pi * 0.5 * t + 1.1
                s["x"] += 0.11 * k * math.sin(u)
                s["tilt"] += 1.6 * k * math.sin(u + 0.5)
                s["turn"] += 3.8 * k * math.sin(0.73 * u - 0.6)
                s["twist"] += 4.4 * k * math.sin(0.73 * u - 1.3)
                s["y"] -= 0.08 * k * (0.5 + 0.5 * math.sin(2 * u))
                s["nod"] += 2.2 * k * math.sin(w - 1.6)
                s["l_raise"] += 5.5 * k * math.sin(1.37 * u + 0.4)
                s["r_raise"] += 4.5 * k * math.sin(1.37 * u - 1.5)
                s["w_angle"] += 3.5 * k * math.sin(1.1 * u - 0.8)  # and what they hold is never nailed to the air
                s["w_high"] += 0.05 * k * math.sin(1.1 * u + 0.3)
                s["w_plane"] += 2.0 * k * math.sin(0.8 * u)
            s["bend"] -= 1.3 * b * math.sin(w)
            s["y"] += 0.012 * b * math.sin(w - 0.4)
            for a in ("l", "r"):
                s[a + "_out"] += 1.6 * b * math.sin(w - 0.7)
                s[a + "_elbow"] += 1.8 * b * math.sin(w - 1.1)
        return s

    def _hips(self, s: dict, t: float, drop=0.0) -> CF:
        """The frame the hips turn about, in the scene."""
        r = self.root(t)
        return CF(r.at((s["x"], HIP_Y + s["y"] - drop, -s["fwd"])), r.r @ euler_yxz((-s["lean"], s["turn"], s["tilt"])))

    def _on(self, spot: Spot, hips: CF, t: float) -> CF:
        turn = euler_yxz((-spot.pitch, spot.yaw, 0))
        if spot.air:
            return CF(hips.at((spot.x, spot.y - HIP_Y + SOLE, -spot.fwd)), hips.r @ turn)
        flat = axis_angle((0, 1, 0), math.radians(spot.yaw))
        toe = np.array([spot.x, SOLE + spot.y, -spot.fwd]) + flat @ BALL
        return CF(toe - turn @ BALL, turn)

    def _heel(self, f: CF, side: str, hips: CF) -> tuple[CF, float]:
        """A planted foot behind the body lifts its heel before the leg runs out."""
        hip = hips.at((-0.5 if side == "left" else 0.5, 0, 0))
        ankle = np.array(R15["LeftAnkle"][2])
        far = lambda g: float(np.linalg.norm(g.at(ankle) - hip))
        ahead = float((hip - f.at(ankle)) @ (f.r @ np.array([0, 0, -1.0])))  # how far the hip is in front of the ankle
        want = LEG - 0.012
        if ahead <= 0 or far(f) <= want:
            return f, 0.0
        ball = f.at(BALL)
        roll = lambda deg: (lambda r: CF(ball - r @ BALL, r))(f.r @ axis_angle((1, 0, 0), -math.radians(deg)))
        lo, hi = 0.0, 58.0
        if far(roll(hi)) > want:
            return roll(hi), hi
        for _ in range(14):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if far(roll(mid)) <= want else (mid, hi)
        return roll(hi), hi

    def _dragged(self, f: CF, side: str, hips: CF) -> tuple[CF, float]:
        """A leg that carries weight never lies down along the floor: when the body goes on without it, the foot slides after."""
        hip, ankle = hips.at((-0.5 if side == "left" else 0.5, 0, 0)), f.at(np.array(R15["LeftAnkle"][2]))
        d = (hip - ankle) * np.array([1.0, 0, 1.0])
        far = float(np.linalg.norm(d))
        if far <= STRIDE:
            return f, 0.0
        pulled = far - STRIDE - 0.3 * math.tanh((far - STRIDE) / 0.3)
        return CF(f.p + d / far * pulled, f.r), pulled

    def foot(self, side: str, t: float, hips: CF, frames=None) -> tuple[CF, bool, float]:
        """(frame of the foot, planted, how far its heel is up)."""
        F = self.feet[side]
        i = next((i for i in range(len(F.swings) - 1, -1, -1) if F.swings[i].t0 <= t), None)
        first = F.swings[0] if F.swings and F.swings[0].to.air and F.swings[0].t0 < 0.12 and self._begins_high() else None
        if first and (i is None or i == 0 and t < first.t1):  # a shot that begins in the middle of a flight: no foot was ever on the floor in it
            return _above(self._on(first.to, hips, t)), False, 0.0
        if i is None or t >= F.swings[i].t1:
            spot = F.home if i is None else F.swings[i].to
            f = self._on(spot, hips, t)
            if spot.air or spot.y > 0.02:
                return _above(f), False, 0.0
            f, pulled = self._dragged(f, side, hips)
            f, heel = self._heel(f, side, hips)
            return f, spot.pitch < 1 and pulled < 0.03, heel
        s = F.swings[i]
        old = F.home if i == 0 else F.swings[i - 1].to
        if old.air:
            a = self._on(old, hips, t)
        else:  # it leaves the floor from the exact place and angle it had
            h0 = frames(s.t0) if frames else hips
            a, _ = self._heel(self._dragged(self._on(old, h0, s.t0), side, h0)[0], side, h0)
        b = self._on(s.to, hips, t)
        x = (t - s.t0) / (s.t1 - s.t0)
        u = EASE[s.ease](x)
        r = slerp_matrix(a.r, b.r, u)
        if not old.air and not s.to.air:
            curl = s.peel * math.sin(math.pi * min(1, x / 0.72)) ** 1.0 * (1 if x < 0.72 else 0) - (0.36 * s.peel) * (math.sin(math.pi * (x - 0.72) / 0.28) if x >= 0.72 else 0)
            r = r @ axis_angle((1, 0, 0), -math.radians(curl))
        return _above(CF(a.p + (b.p - a.p) * u + np.array([0, s.lift * math.sin(math.pi * x**0.86), 0]), r)), False, 0.0

    def _begins_high(self) -> bool:
        """Whether the hips are higher at the start than anybody's legs reach."""
        return float(self._state(0.0).get("y", 0.0)) > 0.9

    # -- one moment --------------------------------------------------------------------------------------------------------------
    def settle_hips(self, T: float) -> None:
        """Works out, for the whole move, how far the hips must sink so that both feet reach the floor they stand on."""
        n = max(2, round(T * FPS) + 1)
        need = np.zeros(n)
        for i in range(n):
            t = i / FPS
            hips = self._hips(self._state(t), t)
            for side in SIDES:
                f, planted, _ = self.foot(side, t, hips, lambda q: self._hips(self._state(q), q))
                if not planted:
                    continue
                hip, ankle = hips.at((-0.5 if side == "left" else 0.5, 0, 0)), f.at(R15["LeftAnkle"][2])
                flat = math.hypot(hip[0] - ankle[0], hip[2] - ankle[2])
                need[i] = max(need[i], hip[1] - ankle[1] - math.sqrt(max(0.05, LEG**2 - flat**2)))
        need = np.maximum(need, 0)
        k = 5
        around = (lambda a, m: np.pad(a[:-1], m, mode="wrap") if self.loop else np.pad(a, m, mode="edge"))
        wide = around(need, 2 * k)
        top = np.array([wide[j:j + 2 * k + 1].max() for j in range(len(wide) - 2 * k)])
        w = np.hanning(2 * k + 3)[1:-1]
        out = np.convolve(top, w / w.sum(), "valid")
        self.drop = np.append(out, out[0]) if self.loop else out
        self._off_the_floor(n)

    def _off_the_floor(self, n: int) -> None:
        """Lying, rolling and kneeling: the body rests on the floor instead of sinking into it, whatever height was asked for."""
        up = np.zeros(n)
        for i in range(n):
            P = forward(self.pose(i / FPS)[0])[1]
            for j in ("Root", "Waist", "Neck", "LeftHip", "RightHip", "LeftKnee", "RightKnee"):
                low = min(P[j].at((x, y, z))[1] for x in _HALF[j][0] for y in _HALF[j][1] for z in _HALF[j][2]) + STAND
                up[i] = max(up[i], -low - (0.0 if j[-4:] not in ("Knee",) else 0.12))
        if up.max() > 0.01:
            w = np.hanning(7)[1:-1]
            top = np.array([np.pad(up, 2, mode="edge")[i:i + 5].max() for i in range(n)])
            self.drop = self.drop - np.convolve(np.pad(top, 2, mode="edge"), w / w.sum(), "valid")

    def _drop(self, t: float) -> float:
        x = min(max((t % self.loop if self.loop else t) * FPS, 0), len(self.drop) - 1)
        i = min(int(x), len(self.drop) - 2) if len(self.drop) > 1 else 0
        return float(self.drop[i] + (self.drop[i + 1] - self.drop[i]) * (x - i)) if len(self.drop) > 1 else float(self.drop[0])

    def pose(self, t: float) -> tuple[dict, dict]:
        """(joint rotations, facts) at time t, both seen from the character's root part."""
        s = self._state(t)
        frames = lambda q: self._hips(self._state(q), q, self._drop(q))
        hips, root = frames(t), self.root(t)
        root = CF((root.p[0], STAND, root.p[2]), root.r)
        back = root.inverse()
        P = {"Root": CF((s["x"], s["y"] - self._drop(t), -s["fwd"]), euler_yxz((-s["lean"], s["turn"], s["tilt"]))), "Waist": CF((0, 0, 0), euler_yxz((-s["bend"], s["twist"], s["side"])))}
        chest = forward(P)[1]["Waist"].r
        want = euler_yxz((-s["nod"], s["look"], s["cock"]))  # the head looks where it is told, whatever the chest does under it
        neck = chest.T @ want
        ang = math.degrees(math.acos(max(-1, min(1, (np.trace(neck) - 1) / 2))))
        P["Neck"] = CF((0, 0, 0), slerp_matrix(np.eye(3), neck, min(1.0, 68 / max(ang, 1e-6)) * max(0.0, min(1.0, (172 - ang) / 55))))  # upside down it goes with the body
        for side, c, m in (("Left", "l", -1), ("Right", "r", 1)):
            up = s[c + "_raise"]
            if up < -40:  # an arm goes only so far behind the back
                up = -40 - 14 * math.tanh((-40 - up) / 14)
            P[side + "Shoulder"] = CF((0, 0, 0), euler_yxz((up, 0, m * s[c + "_out"])) @ axis_angle((0, 1, 0), math.radians(m * s[c + "_roll"])))
            P[side + "Elbow"] = CF((0, 0, 0), axis_angle((1, 0, 0), math.radians(max(0, min(150, s[c + "_elbow"])))))
            P[side + "Wrist"] = CF((0, 0, 0), euler_yxz((s[c + "_wrist"], 0, m * s[c + "_flick"])))
        facts = {"planted": {}, "heel": {}, "short": {}}
        for side in SIDES:
            f, on, heel = self.foot(side, t, hips, frames)
            g = back * f
            facts["planted"][side], facts["heel"][side] = on, heel
            face = np.array([0, 0, -1.0])
            knee = unit(P["Root"].r @ face + 0.7 * (g.r @ face) + np.array([0, 0.1, 0]))
            P = solve_limb(P, f"{side}-foot", g, 1.0, pole=knee)
        if s["w_hold"] > 0.001:
            P, facts["grip"] = self._weapon(P, s)
        for r in self.reaches:
            w = r["weight"].at(t)[0]
            if w > 0.001:
                at = np.array([r[k].at(t)[0] for k in ("rx", "ry", "rz")])
                p = forward(P)[1]
                goal = p["Waist"].at((at[0], at[1], -at[2])) if r["space"] == "chest" else p["Neck"].at((at[0], at[1], -at[2])) if r["space"] == "head" else np.array([at[0], at[1] - STAND, -at[2]])
                P = solve_limb(P, r["side"] + "-hand", CF(goal), min(1.0, w), pole=p["Waist"].r @ np.array(((0.9 if r["side"] == "right" else -0.9), -0.15, 0.5) if r["space"] == "floor" else POLES[r["side"] + "-hand"]))
        for side in SIDES:  # hands lie on the floor, they never go through it
            W, Side = forward(P)[1], side.capitalize()
            hand = W[Side + "Wrist"]
            low = min(hand.at((x, y, z))[1] for x in _HALF["LeftWrist"][0] for y in _HALF["LeftWrist"][1] for z in _HALF["LeftWrist"][2]) + STAND
            deep = max(0.2 - hand.p[1] - STAND, -0.12 - low)
            if deep > 0:  # the elbow stays on its side and gives way upwards, so nothing jumps when the hand comes down
                top = W[Side + "Shoulder"].p
                line = unit(hand.p - top)
                bend = W[Side + "Elbow"].p - top
                bend = bend - line * float(bend @ line)
                P = solve_limb(P, side + "-hand", CF(hand.p + np.array([0, deep, 0])), min(1.0, deep / 0.15), pole=bend + np.array([0.12 if side == "right" else -0.12, 0.1 + 1.5 * deep, 0.05]))
        return P, facts

    def _weapon(self, P: dict, s: dict) -> tuple[dict, float]:
        """The hand runs on a circle round the chest, in a plane that can be turned; the blade lags behind it and then overtakes.
        Angle 0 is where the character faces, however far the chest is twisted, so a cut lands in front."""
        chest = forward(P)[1]["Waist"]
        round_ = euler_yxz((-0.6 * (s["lean"] + s["bend"]), s["w_turn"], 0))
        a, th, lag, w = math.radians(s["w_plane"]), math.radians(s["w_angle"]), math.radians(s["w_lag"]), min(1.0, s["w_hold"])
        e, f = np.array([math.cos(a), math.sin(a), 0]), np.array([0, 0, -1.0])
        way = lambda q: f * math.cos(q) + e * math.sin(q)
        middle = np.array([(0.0 if self.two_hands else 0.42) + s["w_side"], 0.28 + s["w_high"], -0.12 - s["w_ahead"]])
        grip, d = chest.at(middle) + round_ @ way(th) * s["w_reach"], round_ @ way(th + lag)
        if not self.two_hands:  # a shoulder lets the hand go only so far behind the back, the less the higher it is
            own = chest.r.T @ (grip - chest.p)
            far = 0.80 - 0.30 * max(0.0, min(1.0, own[1] + 0.4))
            if own[2] > far - 0.3:
                own[2] = far - 0.3 + 0.3 * math.tanh((own[2] - far + 0.3) / 0.3)
                grip = chest.p + chest.r @ own
        if self.blade and STAND + grip[1] + d[1] * self.blade < 0.06:  # the floor stops a blade
            y = (0.06 - STAND - grip[1]) / self.blade
            flat = np.array([d[0], 0, d[2]]) + 0.35 * unit((round_ @ f) * (1, 0, 1))  # a blade that points straight down lies down forward, always the same way
            d = unit(flat if np.linalg.norm(flat) > 1e-3 else np.array([0, 0, -1.0])) * math.sqrt(max(0.05, 1 - min(1, y * y))) + np.array([0, max(-0.97, min(0.97, y)), 0])
            d = unit(d)
        poles = {"right": (0.8, -0.75, 0.15), "left": (-0.8, -0.75, 0.15)}
        off = 0.0
        for side, along in (("right", self.grips[0]), *((("left", self.grips[1]),) if self.two_hands else ())):
            goal = grip + d * along
            Q = solve_limb(P, f"{side}-hand", CF(goal), 1.0, pole=chest.r @ np.array(poles[side]))
            Side = side.capitalize()
            arm = forward(Q)[1][Side + "Elbow"].r
            Q[Side + "Wrist"] = CF((0, 0, 0), arm.T @ _onto(arm @ BLADE, d, None if self.two_hands else WRIST) @ arm)
            hand = forward(Q)[1][Side + "Wrist"].p
            off = max(off, float(np.linalg.norm(hand - goal)))
            k = w * (1 - max(0.0, min(1.0, s["w_free"]))) if side == "left" else w  # the second hand can let go
            for j in ("Shoulder", "Elbow", "Wrist"):
                P[Side + j] = CF((0, 0, 0), slerp_matrix(P[Side + j].r, Q[Side + j].r, k))
        return P, off


def _above(f: CF) -> CF:
    """A foot in the air goes over the floor, not through it."""
    low = min(float(f.at((x, y, z))[1]) for x in _HALF["LeftAnkle"][0] for y in _HALF["LeftAnkle"][1] for z in _HALF["LeftAnkle"][2])
    return f if low >= 0 else CF(f.p + np.array([0, -low, 0]), f.r)


def _onto(a, b, most: float | None = None) -> np.ndarray:
    """The smallest turn that takes direction a to direction b. `most` = degrees from which on it gives way: a wrist bends only so far, the rest the blade stays behind."""
    a, b = unit(a), unit(b)
    turn = math.degrees(math.atan2(float(np.linalg.norm(np.cross(a, b))), float(a @ b)))
    if most and turn > most:
        if turn > 179:
            return np.eye(3)
        fade = max(0.0, (turn - 140) / 39)  # close to pointing the wrong way there is no best side to turn to, so it does not turn, or it would flip over
        return axis_angle(np.cross(a, b), math.radians((most + 22 * math.tanh((turn - most) / 40)) * (1 - fade * fade * (3 - 2 * fade))))
    x = np.cross(a, b)
    n = np.linalg.norm(x)
    if n < 1e-6:
        return np.eye(3) if a @ b > 0 else axis_angle(unit(np.cross(a, (0.3, 1, 0.2))), math.pi)
    return axis_angle(x, math.atan2(n, float(a @ b)))


# --- into a clip ---------------------------------------------------------------------------------------------------------------
def degrees(m) -> list[float]:
    """The YXZ angles of a rotation, as clips store them."""
    x = math.asin(max(-1.0, min(1.0, -float(m[1, 2]))))
    if abs(m[1, 2]) > 0.99999:
        y, z = math.atan2(-m[2, 0], m[0, 0]), 0.0
    else:
        y, z = math.atan2(m[0, 2], m[2, 2]), math.atan2(m[1, 0], m[1, 1])
    return [round(math.degrees(v), 2) for v in (x, y, z)]


def _angle(a, b) -> float:
    return math.degrees(2 * math.asin(min(1.0, float(np.linalg.norm(a - b)) / (2 * math.sqrt(2)))))


def thin(ms: list, slack: float, apart=_angle, between=slerp_matrix) -> list[int]:
    """Which samples must stay so that straight lines between them are never more than `slack` off."""
    keep, a, n = [0], 0, len(ms)
    while a < n - 1:
        b = min(n - 1, a + 2)
        good = a + 1
        while b < n:
            if any(apart(between(ms[a], ms[b], (i - a) / (b - a)), ms[i]) > slack for i in range(a + 1, b)):
                break
            good, b = b, b + 1
        a = good
        keep.append(a)
    return keep


def _soften_flips(poses: list[dict], reach: int = 3) -> None:
    """A straight limb can turn over from one picture to the next, because either way round fits. Seen up close that is a flicker, so it is
    given a few pictures of time. Only lone jumps are touched: a fast blow is fast before and after its fastest picture too."""
    n = len(poses)
    for j in R15:
        ms = [p[j].r for p in poses]
        step = [0.0] + [_angle(a, b) for a, b in zip(ms, ms[1:])] + [0.0] * 3
        least = 85 if j[-3:] in ("Hip", "nee", "kle") else 70  # softening a leg costs its foot the hold on the floor
        done = 0
        for i in range(1, n):
            if step[i] < least or step[i] < 2.2 * max(step[max(0, i - 2)], step[i + 2]) or i < done:
                continue
            a, b = max(0, i - 1 - reach), min(n - 1, i + reach)
            for k in range(a + 1, b):
                q = (k - a) / (b - a)
                poses[k][j] = CF(poses[k][j].p, slerp_matrix(ms[a], ms[b], q * q * (3 - 2 * q)))
            done = b


def bake(body: Body, id: str, title: str, seconds: float, marks: dict, slack: float = 0.9, warp=lambda t: t) -> tuple[dict, list[dict]]:
    """(clip, facts of every sample). The clip holds as few keys as the movement allows."""
    n = max(2, round(seconds * FPS) + 1)
    ts = [min(seconds, i / FPS) for i in range(n)]
    ts[-1] = seconds
    body.settle_hips(seconds)
    rows = [body.pose(warp(t)) for t in ts]
    poses, facts = [r[0] for r in rows], [r[1] for r in rows]
    if not body.loop:
        busy = {side for q in body.reaches for side in ([q["side"]] if q["side"] in SIDES else SIDES)} | (set(SIDES) if body.two_hands else {"right"} if body.blade else set())
        alive.follow(poses, [body.root(warp(t)) for t in ts], ts, lambda j, t: 0.0 if any(j == side.capitalize() + "Shoulder" for side in busy) else 1.0, 0.6 + 0.5 * body.loose)
    _soften_flips(poses)
    if body.loop:  # the last picture is the first one again
        poses[-1] = poses[0]
    keys: dict[int, dict] = {}
    for j in R15:
        ms = [p[j].r for p in poses]
        for i in thin(ms, slack * (0.6 if j in ("Root", "Waist") else 1)):
            keys.setdefault(i, {})[j] = degrees(ms[i])
    mv = [p["Root"].p for p in poses]
    for i in thin(mv, 0.008, lambda a, b: float(np.linalg.norm(a - b)), lambda a, b, u: a + (b - a) * u):
        q = keys.setdefault(i, {})
        q["Root"] = {**({"rot": q["Root"]} if "Root" in q else {}), "move": [round(float(x), 4) for x in mv[i]]}
    contacts = []
    if not body.loop and not body.travel:
        for side in SIDES:
            a = None
            for i, f in enumerate([*facts, None]):
                on = f is not None and f["planted"][side] and f["heel"][side] < 0.5
                if on and a is None:
                    a = i
                elif not on and a is not None:
                    lo, hi = ts[a] + (0.1 if a else 0), ts[i - 1] - (0.1 if i < n else 0)  # the game eases a contact in and out, so it starts inside the time the foot really stands
                    if hi - lo > 0.12:
                        contacts.append({"limb": f"{side}-foot", "from": round(lo, 4), "to": round(hi, 4)})
                    a = None
    clip = {"id": id, "title": title, "rig": "r15", "durationSeconds": round(seconds, 4), **({"loop": True} if body.loop else {}),
            "keys": [{"t": round(ts[i], 4), "pose": keys[i], "ease": "linear"} for i in sorted(keys)],
            "markers": [{"id": k, "time": round(v, 4)} for k, v in sorted(marks.items(), key=lambda q: q[1])], "contacts": contacts}
    return clip, facts


LIMBS = {side: CHAINS[f"{side}-foot"][2] for side in SIDES}
