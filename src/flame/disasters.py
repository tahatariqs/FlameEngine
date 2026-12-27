"""What many people do when something happens to a whole place: they look up, run, are thrown through the air, are sucked in, and get up again."""
from __future__ import annotations

import math

import numpy as np

from .rng import stream


def _bodies() -> dict:
    from .kit import pose
    return {
        "look-up": pose(waist=(12, 0, 0), neck=(34, 0, 0), left=(16, 0, -14), left_elbow=26, right=(16, 0, 14), right_elbow=26, hips=(4, -8), knees=(-4, -8)),
        "point-up": pose(waist=(10, 14, 0), neck=(28, -10, 0), left=(14, 0, -20), left_elbow=40, right=(142, 0, 6), right_elbow=4, hips=(10, -12), knees=(-8, -12)),
        "shield": pose(waist=(-26, 0, 0), neck=(-14, 0, 0), left=(150, 0, 26), left_elbow=100, right=(150, 0, -26), right_elbow=100, hips=(52, 34), knees=(-76, -70), down=0.5),
        "on-knees": pose(waist=(-24, 0, 0), neck=(-8, 0, 0), left=(26, 0, -10), left_elbow=10, right=(26, 0, 10), right_elbow=10, hips=(20, 4), knees=(-104, -94)),
        "dizzy": pose(waist=(-12, 8, 6), neck=(-16, 0, 10), left=(150, 0, 30), left_elbow=110, right=(14, 0, 16), right_elbow=20, hips=(14, -10), knees=(-20, -14), down=0.12),
    }


class Disasters:
    def looks_up(self, names, at, points=True) -> None:
        """THEY SEE IT COME: one after another they lift their heads, and the first one points at the sky."""
        B = _bodies()
        for i, n in enumerate(names):
            t = self.time(at) + 0.09 * (i * 2 % 5)
            self._feels(n, [(t, self._pose_then(n, t), "smooth", "ready"), (t + 0.26, B["point-up" if points and i % 4 == 0 else "look-up"], "back-out", "wide")])

    def runs(self, names, at, away, far=16, seconds=1.4) -> None:
        """THEY RUN FOR IT, away from the place `away` (or, with `away` a list of places, everybody to a place of their own), arms in the air. Call `s.scattered` for the blow that catches them."""
        for i, n in enumerate(names):
            t = self.time(at) + 0.07 * (i * 2 % 5)
            P = np.array(self._place_at(n, t), float)
            if isinstance(away, list):
                to = np.array(away[i % len(away)], float)
            else:
                d = P - np.array(away, float)
                b = math.atan2(d[0], d[2]) + 0.22 * ((i * 7 % 5) - 2) / 2
                to = P + np.array((math.sin(b), 0, math.cos(b))) * far * (0.85 + 0.3 * (i % 3) / 2) - (0, 3, 0)
            T = seconds - 0.07 * (i * 2 % 5)
            steps = max(2, round(T / 0.17))
            B = self._panic()
            q = np.array((to[0], P[1], to[2]))
            self._walks(n, t, [(t + T * j / steps, tuple(P + (q - P) * j / steps), "linear") for j in range(steps + 1)])
            self._feels(n, [(t + T * j / steps, B[f"panic-{j % 2 + 1}"], "ease-in-out", "shout") for j in range(steps + 1)])

    def scattered(self, names, at, centre, far=30, high=9, power=1.0, way=None, floor=0.0, wave=70) -> dict:
        """EVERYBODY IS THROWN: a blast at `centre` reaches them one after another (`wave` studs a second), tears them off their feet, they turn over in the air, come down, bounce and lie there. The nearer, the higher and the farther.
        `way` = one direction (x, z) for all, for a wave or a wind. Gives back {name: when they lie still}; `s.gets_up(name, at)` for the ones who live."""
        down, lies, C, B = {}, [], np.array(centre, float), _bodies()
        for i, n in enumerate(names):
            r = stream(self.seed, "scattered", n, str(self.time(at)))
            P0 = np.array(self._place_at(n, self.time(at)), float)
            off = P0 - C
            gap = float(math.hypot(off[0], off[2]))
            t = self.time(at) + gap / wave
            P = np.array(self._place_at(n, t), float)
            b = (math.atan2(way[0], way[1]) if way is not None else math.atan2(P[0] - C[0], P[2] - C[2])) + float(r.uniform(-0.18, 0.18))
            near = max(0.45, 1.25 - gap / 70) * power
            L, H, T = far * near * float(r.uniform(0.85, 1.15)), high * near * float(r.uniform(0.85, 1.2)), 0.75 + 0.5 * near
            for _ in range(12):  # nobody comes down on top of somebody
                goes = P[[0, 2]] + np.array((math.sin(b), math.cos(b))) * L
                if all(math.hypot(*(goes - q)) > 5.5 for q in lies):
                    break
                b, L = b + float(r.uniform(-0.3, 0.3)), L * float(r.uniform(0.9, 1.15))
            lies.append(goes)
            d = np.array((math.sin(b), 0.0, math.cos(b)))
            home = np.array(next(q for q in self.bindings if q["id"] == n)["offset"], float)
            flat = floor + 0.85   # their middle, lying down
            keys = [(0, P)]
            for k in (0.12, 0.28, 0.46, 0.64, 0.82, 1.0):
                keys.append((T * k, P + d * L * (1 - (1 - k) ** 1.25) * 0.86 + (0, H * 4 * k * (1 - k) + (flat - P[1]) * k, 0)))
            end = keys[-1][1]
            keys += [(T + 0.13, end + d * L * 0.07 + (0, 1.3 * near, 0)), (T + 0.27, end + d * L * 0.12), (T + 0.55, end + d * L * 0.15)]
            was = float(self.__dict__.setdefault("_look_way", {}).get((n, "was"), (0, 0, 0))[1])
            yaw = min((math.degrees(b) + 180 * k for k in range(-6, 7)), key=lambda v: abs(v - was))   # the axis they turn over lies across the way they fly
            side = 1 if round((yaw - math.degrees(b)) / 180) % 2 == 0 else -1
            turns = side * (90 + 360 * (1 if near < 0.95 else 2 if i % 3 == 0 else 1))
            turn = [(0, (0, was, 0), "linear"), (T * 0.18, (turns * 0.10, yaw, 0), "ease-in"), (T, (turns - side * 14, yaw, 0), "linear"), (T + 0.13, (turns + side * 10, yaw, 0), "ease-out"), (T + 0.27, (turns, yaw, 0), "ease-in")]
            self._look_way[(n, "was")] = (turns, yaw, 0)
            self.move(n, t, self._until_the_end(t, [(q, tuple(v - home), "linear") for q, v in keys]), turn=self._until_the_end(t, [(round(q, 3), tuple(round(x, 1) for x in v), e) for q, v, e in turn]), hover={})
            rows = [(t - 0.16, B["shield"], "ease-out", "wide"), (t + 0.02, "struck", "expo-out", "shout"), (t + 0.30 * T, "flung", "back-out", "shout"), (t + 0.62 * T, "crushed", "ease-in-out", "shout"), (t + 0.9 * T, "flung", "ease-in-out", "pain"), (t + T, "crushed", "ease-in", "pain"), (t + T + 0.24, "sprawled", "back-out", "closed")]
            self._feels(n, rows)
            if t + T < self.seconds - 0.2:
                self.dust(t + T, (float(end[0]), floor + 0.1, float(end[2])), 5, 6)
            down[n] = round(t + T + 0.55, 3)
        return down

    def sucked_in(self, names, at, to, seconds=2.2, turns=1.4, gap=0.16, gone=True) -> float:
        """IT TAKES THEM: they lose the ground, circle it nearer and nearer and are gone. For a tornado, a black hole, a ship in the sky. `to` = the place, or a function of the time that tells where it is. Gives back when the last one is gone."""
        last = self.time(at)
        for i, n in enumerate(names):
            t, T = self.time(at) + gap * i, seconds * (1 + 0.12 * (i % 3))
            P, home = np.array(self._place_at(n, t), float), np.array(next(q for q in self.bindings if q["id"] == n)["offset"], float)
            goal = lambda q: np.array(to(q) if callable(to) else to, float)
            o = P - goal(t)
            r0, b0 = float(math.hypot(o[0], o[2])), math.atan2(o[0], o[2])
            keys = []
            for j in range(15):
                k = j / 14
                G, r, b = goal(t + T * k), r0 * (1 - k ** 1.7), b0 + 2 * math.pi * turns * k ** 1.6
                y = P[1] + (G[1] - P[1]) * k ** 1.3 + 2.2 * math.sin(math.pi * k)
                keys.append((round(T * k, 3), tuple(np.array((G[0] + math.sin(b) * r, y, G[2] + math.cos(b) * r)) - home), "linear"))
            was = self.__dict__.setdefault("_look_way", {}).get((n, "was"), (0, 0, 0))
            way = 1 if i % 2 else -1
            self.move(n, t, self._until_the_end(t, keys), turn=self._until_the_end(t, [(0, was, "linear"), (T, (was[0] + 420 * way, was[1] + 300, was[2] + 160 * way), "ease-in")]), hover={})
            self._feels(n, [(t, "struck", "expo-out", "shout"), *((t + T * k, q, "ease-in-out", "shout") for k, q in ((0.2, "flung"), (0.45, "struggle"), (0.7, "flung"), (0.95, "crushed")))])
            if gone:
                for a in self.actors:
                    if a["binding"] == n:
                        a["visible"] = [a["visible"][0], round(t + T - 0.03, 3), *a["visible"][2:]]
            last = max(last, t + T)
        return last

    def gets_up(self, name, at, seconds=1.5, floor=0.0) -> float:
        """Somebody who was thrown comes to: up on their knees, then on their feet, a hand on their head."""
        t, B = self.time(at), _bodies()
        T = max(0.3, min(seconds, self.seconds - t - 0.05))
        P, home = np.array(self._place_at(name, t), float), np.array(next(q for q in self.bindings if q["id"] == name)["offset"], float)
        x, y, z = self.__dict__.setdefault("_look_way", {}).get((name, "was"), (0, 0, 0))
        up = 360 * round((x - math.copysign(90, x)) / 360) if x else 0
        o = P - home
        at_y = lambda h: (float(o[0]), float(floor + h - home[1]), float(o[2]))
        self.move(name, t, [(0, tuple(o)), (T * 0.42, at_y(2.0), "ease-in-out"), (T * 0.62, at_y(2.0)), (T, at_y(3.0), "back-out")], turn=[(0, (x, y, z), "linear"), (T * 0.42, (up, y, 0), "ease-in-out")], hover={})
        self._look_way[(name, "was")] = (up, y, 0)
        self._feels(name, [(t, "sprawled", "smooth", "closed"), (t + T * 0.42, B["on-knees"], "ease-in-out", "pain"), (t + T * 0.62, B["on-knees"], "smooth", "wide"), (t + T, B["dizzy"], "ease-in-out", "pain")])
        return t + T

    def climbs_out(self, who, at, seconds=2.4, palette=None, power=1.0) -> float:
        """A GIANT COMES OUT OF THE GROUND: make him with `s.victim("boss", (0, 3 * 7, -50), scale=7, floats=0, outfit="king")`, where he shall stand at the end. The floor cracks, two fists break through, he pulls himself out in three heaves, each with a shock and
        flying ground, and stands there. Gives back when he stands: then let him roar (`s.react(who, [(t, "lean-back", "back-out")])`) and strike (`s.pounds`)."""
        t, T, p = self.time(at), seconds, self.palette(palette or self.pal)
        a = self._stand_in(who)
        k = float(a.get("scale") or 1.0)
        P = self._place_at(who, t)
        x, z, tall = float(P[0]), float(P[2]), 6.2 * k
        h = lambda f: (0, round(-tall * f, 2), 0)
        beats = [(0.10, 0.62), (0.42, 0.34), (0.74, 0.0)]   # (share of the time, how deep he still is)
        keys, was = [(0, h(1.05))], 1.05
        for u, deep in beats:
            keys += [(T * u, h(was + 0.015)), (T * u + 0.24, h(deep - (0.05 if deep == 0 else 0.03)), "expo-out"), (T * u + 0.24 + T * 0.06, h(deep), "ease-in-out")]
            was = deep
        self.move(who, t, keys, hover={})
        acts = [(t, "both-up", "smooth", "angry"), (t + T * 0.10 + 0.25, "both-up", "smooth", "angry"), (t + T * 0.36, "gather", "ease-in-out", "angry"), (t + T * 0.42 + 0.2, "low", "expo-out", "shout"), (t + T * 0.70, "gather", "ease-in-out", "angry"), (t + T * 0.74 + 0.3, "stand-tall", "back-out", "angry")]
        self.react(who, acts)
        self.veins(max(0.0, t - 0.5), T + 0.4, (x, 0, z), 7 * k)
        for i, (u, _) in enumerate(beats):
            q, big = t + T * u, (0.75, 0.9, 1.2)[i] * power
            self.debris(q, (x, 0, z), 26 + 10 * i, (0.10 * k, 0.45 * k), (5 * k, 11 * k), 1.0, 62, (1.2, 2.0), radius=1.4 * k)
            self.dust(q, (x, 0.2, z), 5 * k * big, 16, (4 * k, 10 * k), 1.5)
            self.ring(q, (x, 0.3, z), 7 * k * big, 0.6, p)
            self.light(q, 0.9, (x, 2, z), 9 * big, 9 * k, p.main, [[0, 9 * big], [0.9, 0]])
            self.shake(q, 0.8 * big, 0.45)
        self.crater(t + T * 0.10, (x, 0, z), 4.6 * k, max(1.2, self.seconds - t - T * 0.10 - 0.1), height=0.9 * k, palette=p)
        return t + T * 0.74 + 0.5

    def pounds(self, who, at, palette=None, power=1.0) -> tuple:
        """THE GIANT STRIKES THE GROUND with both fists, so that everything near leaves it: 0.6 s to lift them, a stop, and down exactly at `at`. Gives back the place he strikes; `s.scattered(names, at, place)` throws whoever stands there."""
        t, p = self.time(at), self.palette(palette or self.pal)
        a = self._stand_in(who)
        k = float(a.get("scale") or 1.0)
        P = self._place_at(who, t)
        y = math.radians(float((a.get("rotation") or [0, 180, 0])[1]))
        C = (round(float(P[0]) - math.sin(y) * 2.6 * k, 2), 0.0, round(float(P[2]) - math.cos(y) * 2.6 * k, 2))
        self.react(who, [(t - 0.75, "raise", "ease-in-out", "angry"), (t - 0.30, "both-up", "back-out", "shout"), (t - 0.14, "both-up", "smooth", "shout"), (t, "slam", "ease-in", "shout"), (t + 0.7, "slam", "smooth", "shout"), (t + 1.3, "low", "ease-in-out", "angry")])
        self.star(t, (C[0], 0.4 * k, C[2]), 9 * k, 0.35, p)
        self.flash(t, 0.10, 0.35)
        for i in range(2):
            self.ring(t + 0.10 * i, (C[0], 0.3, C[2]), (20 + 8 * i) * k, 0.8, p)
        self.crater_pit(t, C, 4.2 * k, palette=p, glow=0.4)
        self.upheaval(t + 0.03, C, 10 * k)
        self.debris(t, C, 50, (0.10 * k, 0.5 * k), (5 * k, 12 * k), 0.9, 62, (1.3, 2.2), radius=k)
        self.dust(t, C, 9 * k, 26, (5 * k, 13 * k), 1.8)
        self.shake(t, 2.0 * power, 1.0)
        self.punch(t + 0.01, 0.9, 0.35)
        return C

    def _until_the_end(self, t, keys) -> list:
        """What is still going on when the scene ends stops there, on its way."""
        end = round(self.seconds - t - 0.01, 3)
        if keys[-1][0] <= end:
            return keys
        i = next(i for i, q in enumerate(keys) if q[0] > end)
        (a, u), (b, v) = keys[i - 1][:2], keys[i][:2]
        k = (end - a) / (b - a)
        return [*keys[:i], (end, tuple(float(x + (y - x) * k) for x, y in zip(u, v)), "linear")]

    def _panic(self) -> dict:
        from .heist import _bodies as theirs
        return theirs()

    def _pose_then(self, n, t):
        """The pose they are in at that time."""
        rows = [q for q in self.__dict__.get("_fans", {}).get(n, []) if q[0] <= t]
        return rows[-1][1] if rows else "ready"
