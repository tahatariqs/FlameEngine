"""What a beast's head does to somebody: it bites them, lifts them, shakes them and slams, throws or swallows them, or it rams them. The neck finds its own way there, the body stays
between the teeth in every picture, and the camera knows where to stand. Works with every head that `s.hydra` gives back (one head is a serpent out of the ground)."""
from __future__ import annotations

import math

import numpy as np

from .core import FlameError
from .xform import axis_angle, euler_of, euler_yxz

HINGE = np.array([0.0, -0.95, -1.2])  # where the lower jaw hangs, in head sizes; the head looks along -z with its neck at 0
WEDGED = 3.0  # half of somebody who stands in a mouth with their arms up, in studs


def _flat(v) -> np.ndarray:
    v = np.array([float(v[0]), 0.0, float(v[2])])
    return v / (np.linalg.norm(v) or 1.0)


def _blend(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Between two turns, the short way."""
    from .motion import slerp_matrix
    return slerp_matrix(a, b, min(1.0, max(0.0, k)))


class Jaws:
    """Mixed into `flame.kit.Scene`."""

    def _head(self, name: str) -> dict:
        b = self._beasts.get(name)
        if not b or not b.get("poses"):
            heads = [n for n, q in self._beasts.items() if q.get("poses")]
            raise FlameError(f"'{name}' is not a head that can bite.", "unknown-head", fix=("Heads: " + ", ".join(heads) + "." if heads else "There is none yet.") + ' heads = s.hydra("beast", at, seconds, where, heads=3) gives them back; heads=1 is a single serpent.')
        return b

    def _head_frame(self, name: str, t: float) -> tuple[np.ndarray, np.ndarray, float]:
        """Where a head is at a moment: its place, its frame (right, up, back) with the turn on its neck, and how wide the mouth is."""
        P, F = self._on_beast(name, t, 0.0)
        l, x = self._beasts[name]["layer"], max(0.0, t - self._beasts[name]["start"])
        return P, F @ euler_yxz(self._worth(l.get("headTurn") or [[0, [0, 0, 0]]], x, 3)), float(self._worth(l.get("jaw") or [[0, 0]], x, 1)[0])

    def _neck(self, b: dict, end, way, over=0.0, reach=6.0, arch=0.62) -> list:
        """A line for a neck that leaves the ground where this head's neck does and brings its head to `end`, looking along `way`. `arch` = how high it rises on its way there, `over` = how far it swings to its side."""
        tall = np.array(b["layer"]["shapes"]["tall"], float)
        K, way = b["scale"], np.asarray(way, float) / np.linalg.norm(way)
        end, foot = np.asarray(end, float), tall[8]
        height = tall[:, 1].max() - foot[1]
        gap = end - foot
        ahead = _flat(gap)
        aside, d = np.array([-ahead[2], 0.0, ahead[0]]) * over, float(np.hypot(gap[0], gap[2]))
        top = max(foot[1] + height * arch, end[1] + 3.2 * K)
        back = min(0.35 * height, max(0.0, 9 * K - 0.3 * d))  # too near to reach straight: it leans away first
        before = end - way * 5.5 * K + np.array([0, 1.4 * K, 0])
        pts = [foot + np.array([0, (top - foot[1]) * 0.42, 0]) - ahead * back * 0.6 + aside * 0.3, foot + np.array([0, (top - foot[1]) * 0.86, 0]) - ahead * back * 0.8 + ahead * d * 0.06 + aside * 0.8,
               np.array([0, top, 0]) + (foot * 0.62 + before * 0.38) * (1, 0, 1) + aside - ahead * back * 0.3, before, end, end + way * reach * K]
        if way[1] > 0.4:  # it ends looking up: no arch over its own end, it climbs all the way
            pts[2] = foot * 0.45 + before * 0.55 + np.array([0, 0.12 * (before[1] - foot[1]), 0]) + aside - ahead * 1.5 * K
            pts[1] = foot * 0.8 + before * 0.2 + np.array([0, 0.10 * (before[1] - foot[1]), 0]) + aside * 0.6 - ahead * back * 0.5
        # evenly spaced points along it, or the line would hurry and wait
        from .choreo import rail_weights
        fine = rail_weights(np.linspace(0, 1, 400), len(pts) + 1) @ np.vstack([foot, *pts])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]
        line = np.stack([np.interp(np.linspace(0, s[-1], 20), s, fine[:, k]) for k in range(3)], 1)
        return [[round(float(q), 3) for q in p] for p in np.vstack([tall[:8], line])]

    def _teach(self, name: str, a: float, b: float, deeds: list, jaw: list, turn: list) -> None:
        """Give a head a deed of its own between two moments: deeds = [(when, line or the name of one it knows, ease, where its head is on it)]."""
        q = self._beasts[name]
        l, t0 = q["layer"], q["start"]
        rest = l["travel"][-1][1] if not q.get("rest") else q["rest"]
        q["rest"] = rest
        shapes, travel = [], []
        for t, line, way, *end in deeds:
            if not isinstance(line, str):
                key = f"deed-{len(l['shapes'])}"
                l["shapes"][key] = line
                go = self.along(line, end[0], l.get("side", (0, 0, 1)))
            else:
                key, go = line, rest
            shapes.append([t - t0, key, way])
            travel.append([t - t0, round(go, 3), way])
        q.pop("tables", None)
        from .kit import _splice
        l["shapeKeys"] = _splice(l["shapeKeys"], a - t0, b - t0, shapes)
        l["travel"] = _splice(l["travel"], a - t0, b - t0, travel)
        l["jaw"] = _splice(l["jaw"], a - t0, b - t0, [[t - t0, round(v, 2), e] for t, v, e in jaw])
        l["headTurn"] = _splice(l["headTurn"], a - t0, b - t0, [[t - t0, [round(float(x), 2) for x in v], e] for t, v, e in turn])

    def bite(self, head: str, who: str, at, hold=1.25, then="slam", to=None, power=1.0, palette=None, element=None, side=None) -> tuple:
        """A HEAD OF THE BEAST TAKES SOMEBODY. It draws back, comes low over the ground with its jaws wide open, scoops them up at `at` and lifts them. They stand between its teeth and push against them for `hold`
        seconds, it shakes them, and the jaws shut: they hang out of its mouth. `then` = "slam" (it swings up and beats them into the ground at `to`), "throw" (it whips round and lets go: they are sent flying
        along `to` = (x, z) and come down hard), "swallow" (it throws its head back and they are gone) or "hold". Returns (when it is over, where): put your finish there, `power.finish(end, place, 34)`.
        Film it with `s.bite_shot(head)`. `heads = s.hydra(...)` gives the heads; it wants 0.8 s before `at`, after the beast has risen, and somebody who stands 1 to 5 mouths before it."""
        if then not in ("slam", "throw", "swallow", "hold"):
            raise FlameError(f"A bite cannot end with '{then}'.", "unknown-end", fix='then="slam", "throw", "swallow" or "hold".')
        b, a, t = self._head(head), self._stand_in(who), self.time(at)
        l, K, p = b["layer"], b["scale"], self.palette(palette or (element.pal if element else self.pal))
        after = {"slam": 0.50, "throw": 0.46, "swallow": 0.55, "hold": 0.0}[then]
        shut, done = t + hold, t + hold + 0.42 * (then != "hold") + after
        if t - 0.8 < b["start"] + 0.3 or done + 0.3 > self.seconds:
            raise FlameError(f"The bite takes from {t - 0.8:.2f} to {done + 0.3:.2f} s; the beast is there from {b['start']:.2f} and the scene ends at {self.seconds:g}.", "too-short", fix="Let the beast rise earlier, bite later, or give a shorter `hold=`.")
        home, V = np.array(self._spot(who), float), np.array(self._place_at(who, max(0.0, t - 0.01)), float)
        foot = np.array(l["shapes"]["tall"][8], float)
        ahead = _flat(V - foot)
        cam = side or self._free_side(head, ahead)  # the side of the mouth that they hang out of, and from which it is filmed
        # how wide it must open so that somebody fits upright, a third of the way in
        deep = 4.4 * K
        wide = min(58.0, max(24.0, math.degrees(math.atan((2 * WEDGED - 0.5 * K) / deep))))
        in_jaw = lambda deg: HINGE * K + axis_angle((1, 0, 0), -math.radians(deg)) @ np.array([0, -0.30 * K + WEDGED - 0.3, -deep])
        jaw_turn = lambda deg: axis_angle((1, 0, 0), -math.radians(deg))
        frame = lambda w: np.stack([np.cross(w, (0, 1.0, 0)) / np.linalg.norm(np.cross(w, (0, 1.0, 0))), np.cross(np.cross(w, (0, 1.0, 0)) / np.linalg.norm(np.cross(w, (0, 1.0, 0))), w), -np.asarray(w)], 1)
        pitched = lambda deg: axis_angle((1, 0, 0), math.radians(deg))
        ground = self._where((0, 0, 0)).get("offset", [0, 0, 0])[1]
        # 1. low over the ground: the head is thrown back as far as the jaw hangs down, so that the jaw runs flat over the floor and goes under their feet
        at_them = lambda off, w, deg_up, deg: np.asarray(off, float) - frame(w) @ pitched(deg_up) @ in_jaw(deg)
        N = at_them(V + (0, 0.4, 0), ahead, wide, wide)
        N[1] = max(N[1], ground + 0.5 + 1.75 * K + 0.95 * K * math.cos(math.radians(wide)) - 1.2 * K * math.sin(math.radians(wide)))
        low = self._neck(b, N, ahead)
        before = self._neck(b, N - ahead * 8.5 * K + (0, 1.6 * K, 0), ahead + (0, -0.12, 0), arch=0.75)
        # 2. up with them, to where everybody can see it
        tall = max(q[1] for q in l["shapes"]["tall"]) - foot[1]
        up_way = ahead + (0, 0.10, 0)
        U = foot + ahead * max(5 * K, min(12 * K, np.dot(V - foot, ahead) - 4 * K)) + (0, tall * 0.62, 0)
        lifted = self._neck(b, U, up_way, arch=0.80, over=0.10 * tall * cam)
        deeds = [(t - 0.80, "tall", "ease-in-out"), (t - 0.34, "back", "ease-in-out"), (t - 0.10, before, "ease-in", N - ahead * 8.5 * K + (0, 1.6 * K, 0)), (t, low, "linear", N), (t + 0.07, low, "ease-in-out", N + ahead * 1.5 * K), (t + 0.46, lifted, "back-out", U)]
        jaw = [(t - 0.80, 8, "ease-in-out"), (t - 0.34, 20, "ease-in"), (t - 0.12, wide * 1.25, "ease-out"), (t - 0.02, wide * 1.18, "ease-in"), (t + 0.05, wide, "back-out")]
        turn = [(t - 0.80, (0, 0, 0), "ease-in-out"), (t - 0.34, (24, 0, 0), "ease-in"), (t - 0.10, (wide * 0.8, 0, 0), "linear"), (t, (wide, 0, 0), "linear"), (t + 0.10, (wide, 0, 0), "ease-in-out"), (t + 0.46, (wide * 0.55, 0, 0), "ease-in-out")]
        # 3. it presses, they push: the mouth gives and takes, and it shakes them once to each side
        q, i = t + 0.58, 0
        while q < shut - 0.16:
            jaw.append((q, wide * (0.90 if i % 2 else 1.03) - 1.5 * i, "ease-in-out"))
            turn.append((q, (wide * 0.5 + (4 if i % 2 else -3), (13, -15, 9, -8)[i % 4] * power, (6, -7, 4, -4)[i % 4]), "ease-in-out"))
            q, i = q + 0.17, i + 1
        jaw += [(shut - 0.05, wide * 0.96, "ease-in"), (shut, 13, "linear"), (shut + 0.05, 17, "ease-in-out")]
        turn += [(shut - 0.05, (wide * 0.6, 0, 0), "ease-in"), (shut, (4, 0, 0), "back-out"), (shut + 0.18, (8, 0, 10 * cam), "ease-in-out")]
        back = done + 1.1
        place = V.copy()
        if then == "slam":
            G = np.array(self._spot(to) if to is not None else (V + ahead * 2.0) * (1, 0, 1), float)
            down = ahead + (0, -0.14, 0)
            high = foot + ahead * 2.5 * K + (0, tall * 1.02, 0)
            raised = self._neck(b, high, ahead + (0, 0.25, 0), arch=0.94)
            hang = np.array([cam * 1.2 * K, -1.1 * K, -deep - 1.2 * K])
            H = G + (0, 1.0, 0) - frame(down / np.linalg.norm(down)) @ hang
            H[1] = ground + 3.5 * K
            struck = self._neck(b, H, down, arch=0.70)
            deeds += [(shut + 0.12, lifted, "ease-in-out", U), (done - 0.24, raised, "expo-in", high), (done, struck, "ease-out", H), (done + 0.16, struck, "ease-in-out", H + ahead * 0.6 * K), (done + 0.62, "back", "ease-in-out"), (back, "tall", "ease-in-out")]
            jaw += [(done - 0.24, 14, "ease-in"), (done - 0.01, 16, "linear"), (done + 0.06, 34, "ease-in-out"), (done + 0.5, 10, "ease-in-out"), (back, 8, "ease-in-out")]
            turn += [(done - 0.24, (16, 0, -14 * cam), "ease-in"), (done, (-5, 0, 0), "back-out"), (done + 0.62, (14, 0, 0), "ease-in-out"), (back, (0, 0, 0), "ease-in-out")]
            place = G
        elif then == "throw":
            away = np.array([cam * 1.0, 0, 0.35]) if to is None else _flat((to[0], 0, to[-1]))
            wind = self._neck(b, U - away * 5 * K + (0, 1.5 * K, 0), up_way, arch=0.85, over=-0.12 * tall * cam)
            let = self._neck(b, U + away * 4 * K, ahead + away * 0.55, arch=0.80, over=0.16 * tall * cam)
            deeds += [(shut + 0.12, lifted, "ease-in-out", U), (done - 0.17, wind, "expo-in", U - away * 5 * K + (0, 1.5 * K, 0)), (done, let, "ease-out", U + away * 4 * K), (done + 0.5, "roar", "ease-in-out"), (back, "tall", "ease-in-out")]
            jaw += [(done - 0.17, 14, "ease-in"), (done, 44, "ease-out"), (done + 0.5, 30, "ease-in-out"), (back, 8, "ease-in-out")]
            turn += [(done - 0.17, (10, 26 * cam, -14 * cam), "ease-in"), (done, (6, -26 * cam, 10 * cam), "ease-out"), (done + 0.5, (12, 0, 0), "ease-in-out"), (back, (0, 0, 0), "ease-in-out")]
        elif then == "swallow":
            high = foot + ahead * 3 * K + (0, tall * 0.95, 0)
            gulp = self._neck(b, high, ahead * 0.55 + (0, 1.0, 0), arch=0.80)
            deeds += [(shut + 0.12, lifted, "ease-in-out", U), (done - 0.45, gulp, "ease-in-out", high), (done + 0.25, gulp, "ease-in-out", high + (0, 1.0 * K, 0)), (back, "tall", "ease-in-out")]
            jaw += [(done - 0.45, 26, "ease-out"), (done - 0.20, 46, "ease-in"), (done, 2, "ease-in-out"), (done + 0.2, 7, "ease-in-out"), (done + 0.4, 1, "ease-in-out"), (back, 8, "ease-in-out")]
            turn += [(done - 0.45, (24, 0, 0), "ease-in-out"), (done, (10, 0, 0), "ease-in-out"), (back, (0, 0, 0), "ease-in-out")]
        else:
            deeds, jaw, turn = [*deeds, (back, lifted, "ease-in-out", U)], [*jaw, (back, 15, "ease-in-out")], [*turn, (back, (8, 0, 8 * cam), "ease-in-out")]
        self._teach(head, t - 0.82, back, deeds, jaw, turn)
        # they are between its teeth in every picture: standing in the lower jaw with their hands against the upper one, then across the closed mouth
        end = done if then != "hold" else min(back, self.seconds)
        across = np.stack([(0, 0, cam), (cam, 0, 0), (0, 1, 0)], 1).astype(float)  # on their belly, head out of the side
        R0 = self._stands(who, t)
        keys, turns, gone = [], [], self.seconds
        times = sorted({round(t + q, 4) for q in np.arange(0, end - t, 1 / 30)} | {round(shut, 4), round(end - 0.001, 4)})
        for x in times:
            P, F, deg = self._head_frame(head, x)
            k = min(1.0, max(0.0, (x - shut + 0.02) / 0.09))
            stand, lie = in_jaw(deg if x < shut else 13.0), np.array([cam * 1.25 * K, -0.92 * K, -deep - 0.6 * K])
            R = F @ _blend(jaw_turn(deg) @ axis_angle((0, 1, 0), math.radians(-48 * cam)), across, k)
            o = P + F @ (stand * (1 - k) + lie * k)
            if then == "swallow" and x > done - 0.45:  # down the throat, head first
                u = (x - done + 0.45) / 0.45
                o = P + F @ (lie * (1 - u) + np.array([0, -0.9, 1.0]) * K * u)
                R = F @ _blend(across, np.stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)], 1).astype(float), min(1.0, u * 1.6))
            if x - t < 0.10:  # the jaw goes under them, and takes them along
                u = min(1.0, (x - t) / 0.08)
                o, R = V + (o - V) * u, _blend(R0, R, u)
            if then != "throw":
                o[1] = max(o[1], ground + 0.7)
            keys.append((x - t, tuple(o - home), "linear"))
            turns.append((x - t, R))
        if then == "slam":
            lies = np.array([place[0], ground + 0.95, place[2]])
            keys += [(end - t + 0.03, tuple(lies - home), "linear"), (end - t + 0.13, tuple(lies + (0, 1.1, 0) + ahead * 0.8 - home), "ease-out"), (end - t + 0.26, tuple(lies + ahead * 1.4 - home), "ease-in")]
            on_back = np.stack([np.cross(ahead, (0, -1, 0)), ahead, (0, -1, 0)], 1).astype(float)
            turns += [(end - t + 0.03, on_back)]
            place = lies * (1, 0, 1)
        elif then == "swallow":
            keys.append((end - t + 0.01, (0, -400, 0), "constant"))
            gone = done
        self.move(who, t, keys, turn=self._turns(who, turns), hover={})
        b["bite"] = {"who": who, "t": t, "shut": shut, "done": done, "then": then, "ahead": ahead, "side": cam, "V": V, "place": place, "K": K, "height": U[1]}
        was = [k for k in a.get("acts") or [[0.0, a["pose"]]] if k[0] < t - 0.03]
        moods = [k for k in a.get("moods") or [] if k[0] < t - 0.05]
        acts = [*was, [round(t - 0.004, 3), was[-1][1] if was else a["pose"]]]
        deed = [(t + 0.10, "flinch", "expo-out"), (t + 0.34, "wedged", "back-out")]
        deed += [(t + 0.34 + 0.17 * i, ("wedged", "wedged-low")[i % 2], "ease-in-out") for i in range(1, max(1, int((shut - t - 0.45) / 0.17)))]
        deed += [(shut - 0.02, "wedged-low", "ease-in"), (shut + 0.06, "draped", "expo-out")]
        deed += [(done - 0.06, "draped"), (done + 0.03, "crushed", "expo-out"), (done + 0.26, "sprawled", "back-out")] if then == "slam" else []
        self.react(who, deed)
        a["acts"], a["moods"] = acts + a["acts"], moods + a["moods"]
        # what everybody feels of it: the run over the floor, the teeth on their armour, the bite, the end
        lip = (head, (0, -0.8 * K, -deep))
        self.dust(t - 0.10, tuple(V - ahead * 6 * K * (1, 0, 1) - (0, V[1] - 0.3, 0)), 3, 10, (10, 30), 0.9)
        self.debris(t - 0.04, (V[0], ground + 0.3, V[2]), int(20 * power), (0.2, 0.9), (18, 46), 0.8, radius=1.2 * K)
        self.star(t, tuple(V + (0, 0.6, 0)), 11, 0.16, p, power=2.2 * power)
        self.sparks(t, tuple(V + (0, 0.5, 0)), int(40 * power), (24, 70), (0.12, 0.35), 0.18)
        self.shake(t, 1.2 * power, 0.35)
        self.punch(t, 0.45 * power, 0.22)
        self.sparks(shut, lip, int(70 * power), (30, 90), (0.15, 0.45), 0.2)
        self.star(shut, lip, 15, 0.18, p, power=2.6 * power)
        self.ring(shut + 0.01, lip, 9 * K, 0.35, p, flat=False)
        self.debris(shut, lip, int(12 * power), (0.15, 0.5), (12, 34), 0.8, radius=0.5)  # their armour
        self.shake(shut, 1.4 * power, 0.32)
        if element:
            element.bits(shut, None, lip, 2.4, 1.3 * power, 0.7, burst=60)
        if gone >= self.seconds:
            self.light(t - 0.3, end - t + 0.3, (who, tuple(ahead * 6 + (0, 1.5, 0) + np.cross(ahead, (0, 1, 0)) * 4 * cam)), 2.6, 14, "#FFF0DC", [[0, 0], [0.3, 2.6, "ease-out"], [end - t + 0.3, 2.6]])
        if then == "slam":
            self.crater_pit(done, tuple(place), 9, palette=p)
            self.shake(done, 1.8 * power, 0.6)
        if then == "throw":
            c = self._place_at(who, done - 0.002)
            go = _flat((to[0], 0, to[-1])) if to is not None else _flat((cam, 0, 0.35))
            return self.send_flying(who, done, (go[0], go[2]), 30, 3.0, 0.9, power, palette, element, side=cam) if done + 0.6 < self.seconds else (done, tuple(c))
        return done, tuple(round(float(q), 3) for q in place)

    def ram(self, head: str, who: str, at, power=1.0, way=None, far=36, high=8.0, seconds=0.9, palette=None, element=None) -> tuple:
        """A head of the beast runs somebody down: it draws back, comes low over the ground like a train and throws them away in front of it. Everything stands still for a moment when it touches them. Then they fly,
        along `way` = (x, z) (else the way the head runs, but never into the caster), with all that `send_flying` does; film it with `s.flying_shot(who, at, lead=0.4)`. Returns (when they land, where)."""
        b, t = self._head(head), self.time(at)
        l, K = b["layer"], b["scale"]
        V = np.array(self._place_at(who, max(0.0, t - 0.01)), float)
        ahead = _flat(V - np.array(l["shapes"]["tall"][8], float))
        ground = self._where((0, 0, 0)).get("offset", [0, 0, 0])[1]
        N = V - ahead * (13.0 * K + 0.6)  # the snout is that far before the neck
        N[1] = max(V[1] + 0.8 * K, ground + 2.9 * K)
        if t - 0.8 < b["start"] + 0.3:
            raise FlameError("The beast is not up yet when it should ram.", "too-short", fix=f"`at` at {b['start'] + 1.2:.2f} s or later.")
        behind, on = N - ahead * 10 * K + (0, 1.2 * K, 0), N + ahead * 7 * K
        hold = 0.12
        self._teach(head, t - 0.82, t + 1.5, [(t - 0.80, "tall", "ease-in-out"), (t - 0.34, "back", "ease-in-out"), (t - 0.12, self._neck(b, behind, ahead + (0, -0.1, 0), arch=0.7), "ease-in", behind), (t, self._neck(b, N, ahead, reach=9), "linear", N), (t + hold, self._neck(b, N + ahead * 0.5, ahead, reach=9), "expo-out", N + ahead * 0.5),
                                              (t + hold + 0.22, self._neck(b, on, ahead + (0, 0.25, 0), reach=9), "ease-in-out", on), (t + 1.0, "roar", "ease-in-out"), (t + 1.48, "tall", "ease-in-out")],
                    [(t - 0.80, 8, "ease-in-out"), (t - 0.34, 26, "ease-in-out"), (t - 0.05, 6, "linear"), (t + hold, 4, "ease-in"), (t + 0.5, 30, "ease-in-out"), (t + 1.0, 44, "ease-in-out"), (t + 1.48, 8, "ease-in-out")],
                    [(t - 0.80, (0, 0, 0), "ease-in-out"), (t - 0.34, (20, 0, 0), "ease-in"), (t - 0.08, (-6, 0, 0), "linear"), (t + hold, (-6, 0, 0), "ease-out"), (t + hold + 0.22, (20, 0, 0), "ease-in-out"), (t + 1.0, (12, 0, 0), "ease-in-out"), (t + 1.48, (0, 0, 0), "ease-in-out")])
        self.dust(t - 0.12, tuple(V * (1, 0, 1) - ahead * 8 * K + (0, ground + 0.3, 0)), 4, 14, (14, 40), 1.0)
        self.debris(t - 0.05, (V[0], ground + 0.3, V[2]), int(22 * power), (0.2, 0.9), (20, 54), 0.8, radius=1.4 * K)
        go, side = ahead if way is None else _flat((way[0], 0, way[-1])), 1
        if self.caster_at is not None:
            me = np.array(self._spot("caster"), float) - V
            away = -1.0 if np.cross(go, me)[1] > 0 else 1.0
            side = 1 if away > 0 else -1  # the camera stands on the other side of them than the caster
            if way is None and np.linalg.norm(me) < far * 1.6 and _flat(me) @ go > 0.75:
                go = axis_angle((0, 1, 0), away * math.radians(40)) @ go
        return self.send_flying(who, t, (go[0], go[2]), far, high, seconds, power, palette, element, side=side, press=hold)

    def bite_shot(self, head: str, lead=0.42, until=None) -> float:
        """The camera for `bite` (call that first): low before them, so that everybody sees the open jaws come up behind them; with them, near, while they push against the teeth and it shuts; and a wide, low one for
        the slam or the gulp. Returns when it ends: a slam leaves you in the wide picture, there the burst belongs; a throw goes on with `s.flying_shot(who, ...)` by itself."""
        b = self._head(head)
        f = b.get("bite")
        if not f:
            raise FlameError(f"'{head}' bites nobody.", "no-bite", fix=f's.bite("{head}", who, at) first, then s.bite_shot("{head}").')
        t, shut, done, ahead, V, K = f["t"], f["shut"], f["done"], f["ahead"], f["V"], f["K"]
        out = np.cross(ahead, (0, 1.0, 0)) * f["side"]
        eye = V + ahead * 11.5 + out * 8.0
        eye[1] = 1.9
        look = V + (0, 2.2, 0) - ahead * 1.5 * K
        self.cut(t - lead, tuple(eye + ahead * 1.2), tuple(look + (0, 1.6, 0)), 64, 5 * f["side"])
        self.shot(t - 0.02, tuple(eye), tuple(look), 58, 1, "ease-in")
        self.shot(t + 0.08, tuple(eye + (0, 0.1, 0)), tuple(look + (0, 0.8, 0)), 60, -1, "ease-out")
        for q in (0.20, 0.32):  # it goes up with them, and stays as high as they are, or only the chin of the beast is seen
            m = np.array(self._place_at(f["who"], t + q))
            e = eye + ahead * 3 * q + out * 14 * q
            self.shot(t + q, (float(e[0]), max(1.9, float(m[1]) - 1.5), float(e[2])), tuple(m - (0, 0.5, 0)), 58, -2, "linear")

        def near(x, dist, off):
            m = np.array(self._place_at(f["who"], x))
            return tuple(m + ahead * dist + out * off + (0, 0.4, 0)), tuple(m + ahead * 0.5 * K + (0, 0.3, 0))
        self.cut(t + 0.44, *near(t + 0.50, 3.4 * K, 5.0 + 4.6 * K), 50, 4)  # from the side the snout can shake as it likes, and the near teeth stand in front of them
        mid = (t + 0.5 + shut) / 2
        self.shot(mid, *near(mid, 3.0 * K, 4.6 + 4.2 * K), 47, 1, "ease-in-out")
        self.shot(shut - 0.02, *near(shut, 2.6 * K, 4.2 + 3.9 * K), 44, -2, "ease-in-out")
        self.shot(shut + 0.12, *near(shut + 0.12, 2.8 * K, 4.8 + 4.2 * K), 50, 1, "expo-out")
        self.light(t + 0.40, shut - t + 0.1, tuple(near(shut - 0.3, 2 * K, 3 + 3 * K)[0]), 2.0, 20, "#FFF0DC", [[0, 2.0], [shut - t + 0.1, 2.0]])
        if f["then"] == "slam":
            G = f["place"]
            for q in (0.45, 1.0):  # it swings up, and we are carried along beside them
                x = shut + 0.12 + (done - 0.24 - shut - 0.12) * q
                self.shot(x, *near(x, (2.8 + q) * K, 5.5 + (4.4 + 1.5 * q) * K), 54 + 6 * q, -3 * q, "linear")
            e = tuple(G + ahead * 8 + out * 15 + (0, 1.5, 0))
            here = lambda x, k: tuple(np.array(self._place_at(f["who"], x)) * k + (G + (0, 4, 0)) * (1 - k))
            self.cut(done - 0.22, e, here(done - 0.2, 0.75), 66, 6 * f["side"])
            for q, k in ((0.15, 0.7), (0.10, 0.6), (0.05, 0.4)):
                self.shot(done - q, e, here(done - q, k), 66, 3 * f["side"], "linear")
            self.shot(done, e, tuple(G + (0, 3.6, 0)), 62, 0, "linear")
            return done
        if f["then"] == "swallow":
            g = np.array(self._place_at(f["who"], done - 0.2))
            alone = abs(self._crowded(head, ahead)) > 1.0 or sum(1 for q in self._beasts.values() if q.get("poses")) < 2
            e = g + (ahead * 11 * K + out * 13 * K if alone else ahead * 16 * K + out * 3.5 * K)  # with a neck on either side it is only free from in front
            e[1] = max(2.0, g[1] - 6 * K)
            self.cut(shut + 0.24, tuple(e), tuple(g), 62, 5)
            self.shot(done + 0.25, tuple(e), tuple(g + (0, 1.2 * K, 0)), 56, 0, "ease-in-out")
            return done + 0.25
        if f["then"] == "throw" and f["who"] in self.__dict__.get("_flown", {}):
            m = np.array(self._place_at(f["who"], done - 0.17))
            self.cut(shut + 0.22, tuple(m + ahead * 15 + out * 4 + (0, -4, 0)), tuple(m), 62, 4)
            self.shot(done - 0.01, tuple(m + ahead * 15 + out * 4 + (0, -4, 0)), tuple(self._place_at(f["who"], done - 0.01)), 64, -3, "ease-in")
            return self.flying_shot(f["who"], done, until)
        return shut + 0.12

    # ---- small helpers -------------------------------------------------------------------------------------------------------
    def _free_side(self, head: str, ahead) -> int:
        """The side of a head where no other neck stands before the lens (1 = its right)."""
        return -1 if self._crowded(head, ahead) < -1.0 else 1

    def _crowded(self, head: str, ahead) -> float:
        """Which way the other necks stand: more than 0 when they are on its left."""
        foot = np.array(self._beasts[head]["layer"]["shapes"]["tall"][8], float)
        others = [np.array(q["layer"]["shapes"]["tall"][8], float) for n, q in self._beasts.items() if n != head and q.get("poses")]
        right = np.cross(ahead, (0, 1.0, 0))
        return sum(float((foot - o) @ right) for o in others)

    def _turns(self, who: str, turns: list) -> list:
        """World turns of somebody as the `turn` keys of `move`: relative to how they were placed, and without jumps of a whole round."""
        base = self._placed_turn(who)
        out, last = [], np.zeros(3)
        for x, R in turns:
            e = np.array(euler_of(R @ base.T))
            other = np.array([180 - e[0], e[1] + 180, e[2] + 180])  # the same turn, written the other way
            near = [q + 360 * np.round((last - q) / 360) for q in (e, other)]
            last = min(near, key=lambda q: float(np.abs(q - last).sum()))
            out.append((x, tuple(round(float(q), 2) for q in last), "linear"))
        return out

    def _placed_turn(self, who: str) -> np.ndarray:
        return euler_yxz(self._stand_in(who).get("rotation") or (0, 0, 0))

    def _stands(self, who: str, t: float) -> np.ndarray:
        l = next((l for l in self.layers if l["kind"] == "path" and l["binding"] == who and l.get("turn")), None)
        turn = self._worth(l["turn"], t - self.time(l["startMarker"]) - l.get("offsetSeconds", 0), 3) if l else (0, 0, 0)
        return euler_yxz(turn) @ self._placed_turn(who)
