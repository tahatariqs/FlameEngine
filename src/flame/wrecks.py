"""Things of the game that do not come out of an explosion as they went in: a car that chars, bends, loses its doors and burns on, a vault door that is blown out of its frame. The preview does it to the buyer's model; in the game `VFX/Wreck.luau`
does it to a copy of the real one, so nothing of the game's own is touched."""
from __future__ import annotations

import math

import numpy as np

from .core import FlameError
from .model import LOOSE
from .rng import stream

G = 38.0  # studs a second squared, for things as big as a car: a car is 15 studs, so this is what a film of a real one shows


def flies(box, v, spin, floor=0.0, seconds=6.0, thin=None, rolls=False):
    """Where a loose part goes: (keys of its way, keys of its turning), both counted from where it hung. `box` = (low, high) in the frame of the whole, `v` studs a second, `spin` whole turns about x, y, z before it lies down flat on its thin side."""
    lo, hi = np.array(box[0], float), np.array(box[1], float)
    c, s = (lo + hi) / 2, hi - lo
    thin = int(np.argmin(s)) if thin is None else thin
    lies = {0: (0, 0, 90.0), 1: (0, 0, 0), 2: (90.0, 0, 0)}[thin]
    rest = floor + s[thin] / 2 + 0.03
    p, u, t = c.copy(), np.array(v, float), 0.0
    way, dt, hits, touch = [(0.0, (0, 0, 0))], 1 / 60, 0, None
    high = floor + (max(s) * 0.30 if not rolls else s[1] / 2)
    n = 0
    while t < seconds:
        t += dt
        n += 1
        u[1] -= G * dt
        u *= 1 - 0.10 * dt
        p = p + u * dt
        if u[1] < 0 and p[1] < (high if hits == 0 or rolls else rest):
            touch = touch or t
            hits += 1
            p[1] = high if rolls else max(rest, p[1])
            u[1] = -u[1] * (0.34 if hits < 4 else 0)
            u[[0, 2]] *= 0.93 if rolls else 0.62
            if hits >= 4:
                u[1] = 0
        if hits >= 4:
            p[1] = high if rolls else rest
            u[1] = G * dt
            u[[0, 2]] *= 1 - (0.35 if rolls else 5.0) * dt
        if n % 5 == 0:
            way.append((round(t, 4), tuple(round(float(q), 3) for q in p - c)))
        if hits > 6 and np.hypot(u[0], u[2]) < 0.4:
            break
    touch = touch or t
    end = way[-1][0]
    if rolls:
        r = s[1] / 2
        yaw = math.degrees(math.atan2(-v[0], -v[2]))  # it turns into the way it runs
        turn = [(q, (round(-math.degrees(math.hypot(w[0], w[2]) / r), 1), round(yaw * min(1.0, q / 0.25), 2), 0)) for q, w in way]
        last = turn[-1][1]
        turn += [(round(end + 0.5, 3), (last[0], last[1], 88.0))]
        way += [(round(end + 0.5, 3), (way[-1][1][0], round(float(rest - c[1]), 3), way[-1][1][2]))]
        return way, turn
    total = [360 * spin[i] + lies[i] for i in range(3)]
    share = lambda q: 0.80 * q / touch if q <= touch else 1 - 0.20 * (1 - min(1.0, (q - touch) / max(0.25, min(0.9, end - touch)))) ** 2
    turn = [(q, tuple(round(a * share(q), 2) for a in total)) for q, _ in way]
    turn[-1] = (turn[-1][0], tuple(round(a, 2) for a in total))
    return way, turn


class Wrecks:
    """Mixed into `flame.kit.Scene`."""

    def _loose_parts(self, name) -> dict:
        """{part: (words, low, high)} of a model that stands in the scene, by what its parts are called."""
        out = {}
        if name in getattr(self, "_given", {}):
            for k, words in LOOSE.items():
                got = self._part_box(name, [w.replace("_", "[_ .-]?") for w in words])
                if got:
                    out[k] = (words, np.min([a for _, a, _ in got], 0), np.max([b for _, _, b in got], 0))
        return out

    def wreck(self, at, what, loose=(), seconds=None, burnt=((0, 0.0), (0.12, 0.75), (1.2, 1.0)), heat=((0, 8.0), (1.5, 4.0), (6, 1.2)), move=None, turn=None, dent=1.0, swap=None, shatter=True) -> str:
        """SOMETHING OF THE GAME IS WRECKED: from here on `what` (the place a car, a barrel, a door stands in) is charred, dented and without glass, and stays so. `loose` = [{"names": [words its parts are called by], "move": keys, "turn": keys}] fly off. `burnt` 0 to 1 and `heat` (embers in
        the black) over time. In the game it happens to a copy of the real model. Sheet metal cannot be bent there by a script, so give `swap="wreck"` when the game has a wrecked model of its own: it takes the place of the body."""
        if swap and swap not in {b["id"] for b in self.bindings}:
            self.point(swap, (0, 0, 0), kind="prop", label="Your wrecked model, kept in ReplicatedStorage")
        plain = lambda v: [list(k) for k in v] if isinstance(v, (list, tuple)) else v
        return self.add("wreck", at, seconds, what, "wreck", burnt=plain(burnt), heat=plain(heat), dent=dent, shatter=shatter, loose=list(loose), importance=10, **({"move": plain(move)} if move else {}), **({"turn": plain(turn)} if turn else {}), **({"swap": swap} if swap else {}))

    def car_explodes(self, at, car, power=1.0, kind="fuel", size=None, burns=True, seed=1, swap=None, fuse=0.0, floor=0.0) -> dict:
        """A CAR BLOWS UP AND THE CAR ITSELF CHANGES: a ball of burning petrol out of the tank, the blow lifts it off the road, hood, trunk, doors and two wheels fly off, tumble and lie there, one wheel rolls away, the glass is gone, the paint chars to black and rust with embers in it,
        the roof hangs in, and the wreck stays and burns on under a column of black smoke. `car` = what `s.car("cars/sedan.glb")` or `s.stand_in_car()` gave. `fuse` = seconds of fire under it before. Gives back {"up": the moment it hangs highest, "down": the moment it slams back}."""
        t, name = self.time(at), car["binding"]
        W, H, L = car.get("size", (6.0, 4.6, 16.0))
        S = float(size or L * 1.75)
        r = stream(self.seed + seed, "car-explodes")
        x, y, z = self._place_at(name, t)
        if fuse > 0:
            tail = car.get("tail", (0, 0, L / 2))
            self.burning(max(0, t - fuse), min(fuse, t) + 0.03, (name, (tail[0] * 0.94, 0.2, tail[2] * 0.94)), W * 0.72, smoke=0.8, seed=seed, ends=False)
        parts = self._loose_parts(name)
        k = float(power) ** 0.5
        nose = np.array(car.get("hood", (0, 0, -1)), float) - car.get("tail", (0, 0, 1))  # it may stand in any direction
        nose = nose * (1, 0, 1) / max(math.hypot(nose[0], nose[2]), 1e-6)
        along = lambda dx, dz: np.array([-nose[2] * dx - nose[0] * dz, 0, nose[0] * dx - nose[2] * dz])  # right and back of the car, in the world
        ways = {"hood": ((0.08, 1.0, -0.42), 27, (-2, 0, 0)), "trunk": ((-0.15, 0.9, 0.62), 25, (2, 0, 1)), "door-fl": ((-1.0, 0.62, -0.35), 21, (0, 1, 1)), "door-fr": ((1.0, 0.70, -0.20), 23, (0, -1, -1)), "door-rl": ((-1.0, 0.50, 0.30), 19, (1, 0, 1)), "door-rr": ((1.0, 0.55, 0.42), 20, (-1, 0, -1)),
                "bumper": ((0.2, 0.45, -1.0), 17, (1, 1, 0)), "wheel-fl": ((-0.85, 0.35, -1.0), 17, None), "wheel-rr": ((0.9, 1.1, 0.7), 24, (1, 0, 1))}
        keeps = {"door-rl"} if len([q for q in parts if q.startswith("door")]) > 2 else set()  # one door hangs on
        loose, landed = [], []
        for q, (d, v, spin) in ways.items():
            if q not in parts or q in keeps:
                continue
            words, lo, hi = parts[q]
            d = (np.array([0, d[1], 0]) + along(d[0], d[2])) / np.linalg.norm(d)
            way, turn = flies((lo, hi), d * v * k * float(r.uniform(0.92, 1.1)), spin or (0, 0, 0), floor - y, min(7.0, self.seconds - t - 0.05), rolls=spin is None)
            loose.append({"names": words, "move": [list(w) + ["linear"] for w in way], "turn": [list(w) + ["linear"] for w in turn]})
            c = (np.array(lo) + hi) / 2
            landed.append((q, c, way))
        tyre = car.get("tyre", 1.0)
        off = {q for q in ("wheel-fl", "wheel-rr") if q in parts}
        up, T = 2.6 * k * (15.5 / L) ** 0.5, 2 * math.sqrt(2 * 2.6 * k / G) + 0.10
        low = -tyre * (0.60 if off else 0.18)
        lean = (-2.4 if off else 0.6, 0, 3.0 if off else 1.0)  # it goes down on the corner that has no wheel
        last = lambda a, b, e="ease-in-out": [round(a, 3), [round(float(v), 3) for v in b], e]
        self.wreck(t, name, loose, dent=round(min(1.6, 1.0 * k), 2), swap=swap, burnt=[[0, 0.0], [0.07, 0.16], [0.17, 0.62], [0.7, 0.85], [3.0, 1.0]], heat=[[0, 0.0], [0.3, 0.1], [0.9, 1.6], [2.0, 2.4], [5.0, 1.8], [8.0, 1.2]],
                   move=[last(0, (0, 0, 0), "ease-out"), last(T * 0.48, (0.25, up, 0.3), "ease-in"), last(T, (0.4, low, 0.5), "ease-out"), last(T + 0.10, (0.42, low + 0.28, 0.5), "ease-in"), last(T + 0.22, (0.42, low, 0.5))],
                   turn=[last(0, (0, 0, 0), "ease-out"), last(T * 0.55, (-9 * k, 1.5, 6 * k), "ease-in-out"), last(T, lean, "ease-out"), last(T + 0.10, (lean[0] - 1.4, 0, lean[2] + 1.6), "ease-in-out"), last(T + 0.24, lean)])
        for q, c, way in landed:  # what flies drags smoke, and strikes dust and sparks out of the road where it lands
            hit = next((i for i in range(2, len(way) - 1) if way[i - 1][1][1] > way[i][1][1] <= way[i + 1][1][1]), None)
            spot = self.point(self._name("part"), tuple(np.array([x, y, z]) + c))
            self.move(spot, t, [(w[0], w[1], "linear") for w in way])
            if not q.startswith("wheel-fl"):
                self.smoke(t + 0.03, min(1.5, way[-1][0]), spot, "streak", 1.7, color="#2E2A28", opacity=0.26, count=170)
            if hit and t + way[hit][0] < self.seconds - 0.4:
                h, at_ = t + way[hit][0], np.array([x, y, z]) + c + way[hit][1]
                self.hot_sparks(h, (float(at_[0]), floor + 0.15, float(at_[2])), 16, (8, 30), (0.15, 0.5), 0.08, ["#FFE9B8", "#FFA23A"], 40, (0, 1, 0), (80, 80), 1.5, 3.2)
                self.smoke(h, 0.06, (float(at_[0]), floor + 0.1, float(at_[2])), "gun", 3.4, color="#8A837A", opacity=0.12, count=20)
        self.real_explosion(t, tuple(np.array([x, floor + H * 0.45, z]) + along(0, L * 0.12)), S, kind, power, floor=floor, fires=0)
        land = t + T
        if land < self.seconds - 0.3:  # it slams back onto the road
            self.smoke(land, None, (x, floor, z), "ring", L * 1.25, color="#847C73", power=0.8, count=50, floor=floor, opacity=0.11)
            self.hot_sparks(land, (x, floor + 0.2, z), 40, (10, 40), (0.2, 0.6), 0.10, ["#FFE9B8", "#FFA23A"], 40, (0, 1, 0), (85, 85), 1.5, 3.4)
            self.shake(land, 0.5 * k, 0.3)
        if burns and self.seconds - land > 0.6:
            stay = self.seconds - land
            # one uneven fire, not a row of equal ones: out of the cabin with the column over it, low in the engine, a tyre, and the petrol on the road
            spot = lambda dx, dy, dz: tuple(np.array([x + 0.4, floor + dy, z + 0.5]) + along(dx * W, dz * L))
            low = tyre * 0.4
            for i, (dx, dy, dz, wide, high, light) in enumerate(((0.04, 0.34 * H - low, 0.10, 0.95, 1.25, 1.5), (-0.20, 0.44 * H - low, -0.06, 0.55, 1.05, 0.0), (0.06, 0.50 * H - low, -0.35, 0.60, 0.62, 0.5), (0.52, 0.05, 0.30, 0.42, 0.75, 0.0), (0.62, 0.0, 0.40, 0.75, 0.34, 0.0))):
                self.burning(land - 0.25 + 0.07 * i, stay + 0.2, spot(dx, dy, dz), W * wide, smoke=1.35 if i == 0 else 0.0, light=light, spread=0.4, high=high, seed=seed + i, wind=(2.2, 0, 0.5))
        return {"up": round(t + T * 0.48, 3), "down": round(land, 3)}

    def rocked(self, what, at, away, power=1.0) -> None:
        """Something heavy that stands near a blast feels it: a parked car, a stall, a dumpster is shoved a hand wide away from `away` = where the blow came from, leans, and rocks on its springs until it is still. `what` = its place."""
        a, b = np.array(self._place_at(what, self.time(at)), float), np.array(self._place_at(away, self.time(at)) if isinstance(away, str) else away, float)
        d = (a - b) * (1, 0, 1)
        far = float(np.linalg.norm(d)) or 1.0
        d, k = d / far, float(power) * min(1.4, 18 / max(far, 6.0))
        at_ = lambda t, m, up=0.0, e="ease-in-out": (t, (round(float(d[0]) * m * k, 3), round(up * k, 3), round(float(d[2]) * m * k, 3)), e)
        tilt = lambda t, g, e="ease-in-out": (t, (round(float(d[2]) * g * k, 2), 0, round(-float(d[0]) * g * k, 2)), e)
        self.move(what, at, [at_(0, 0), at_(0.12, 0.45, 0.28, "expo-out"), at_(0.42, 0.6, 0, "ease-in"), at_(0.60, 0.6, 0.06, "ease-out"), at_(0.80, 0.6, 0, "ease-in")], turn=[tilt(0, 0), tilt(0.12, 6.5, "expo-out"), tilt(0.42, -2.6), tilt(0.64, 1.3), tilt(0.86, -0.5), tilt(1.05, 0)])

    def gone(self, at, what) -> str:
        """Something of the game is used up: from here on it is not there any more (a charge that went off, a bottle that broke)."""
        return self.add("wreck", at, None, what, "gone", gone=True, importance=10)

    def face(self, model, part=None, out=0.0) -> tuple:
        """The middle of the front (+Z side) of a model that stands in the scene, or of one of its parts: where a charge sticks, a sign hangs, a bullet hits. `out` = studs in front of it."""
        got = [("", *map(np.array, self._leaves[model]))] if model in getattr(self, "_leaves", {}) else self._part_box(model, part or ".")
        if not got:
            raise FlameError(f"No part of '{model}' is called like '{part}'.", "unknown-part")
        lo, hi = np.min([a for _, a, _ in got], 0), np.max([b for _, _, b in got], 0)
        x, y, z = self._place_at(model, 0)
        return (round(x + float(lo[0] + hi[0]) / 2, 3), round(y + float(lo[1] + hi[1]) / 2, 3), round(z + float(hi[2]) + out, 3))

    def lit_charge(self, at, seconds, where, size=1.0) -> None:
        """A burning fuse or a lit charge: spitting sparks, a point of light, a thread of smoke. `where` = its end; let that place move along the cord with `s.move`."""
        t, T, z = self.time(at), float(seconds), float(size)
        self.add("stream", t, T, where, "fuse-sparks", asset=self.streak_art, rate=90, lifetimeSeconds=[0.08, 0.30], speed=[4 * z, 15 * z], spreadDegrees=[180, 180], acceleration=[0, -30, 0], drag=2, size=[[0, 0.06 * z], [1, 0.015]], squash=1.8, orientation="VelocityParallel", color=[[0, "#FFF6D8"], [0.5, "#FFC45A"], [1, "#FF6A1C"]], brightness=3.4, lightEmission=1, lightInfluence=0, importance=6)
        self.add("card", t, T, where, "fuse-glow", asset=self.glow_art, faceCamera=True, size=[round(1.1 * z, 3)] * 2, opacity=0.8, color="#FFB45E", brightness=1.6, importance=5)
        self.add("light", t, T, where, "fuse-light", color="#FFB45E", range=round(9 * z, 1), brightness=self._flicker(T, 1.2 * z, stream(self.seed, "fuse")), importance=5)
        self.smoke(t, T, where, "gun-wisp", 1.6 * z, opacity=0.3, count=40)

    def door_blown(self, at, door, leaf=("door", "leaf", "piston", "cable", "hose", "bolt", "handle", "spring", "hasp", "wheel"), charge=None, size=15.0, power=1.0, floor=0.0, way="out", swap=None, seed=1) -> dict:
        """A HEAVY DOOR IS BLOWN OUT OF ITS FRAME: a bank vault, a safe, an armoured gate. One white flash, grey and black dust thrown into the room, the leaf breaks its bolts, comes flying, slams down flat and slides, sparks and bits of concrete, the frame is scorched and glows, smoke rolls out of the hole.
        `door` = the place of the model (`s.model("vault.glb", ...)`), `leaf` = words the names of the part that flies are made of; everything else stays as the frame. `charge` = the place of the dynamite or C4 that is used up. The front of the door looks toward +Z of its place. `way`: "out" to
        whoever stands in front of it, "in" into the vault. Gives back {"down": the moment it slams on the floor, "lies": (x, y, z)}."""
        t, k, words = self.time(at), float(power) ** 0.5, [leaf] if isinstance(leaf, str) else list(leaf)
        x, y, z = self._place_at(door, t)
        got = self._part_box(door, [w.replace("_", "[_ .-]?") for w in words]) if door in getattr(self, "_given", {}) else []
        if door in getattr(self, "_given", {}) and not got:
            raise FlameError(f"No part of '{door}' is called like {', '.join(words)}.", "unknown-part", fix="Name the leaf with leaf=(...). Its parts: " + ", ".join(sorted({q[0].split('/')[-1] for q in self._part_box(door, ".")})[:20]))
        lo, hi = (np.min([a for _, a, _ in got], 0), np.max([b for _, _, b in got], 0)) if got else map(np.array, getattr(self, "_leaves", {}).get(door, ((-4.0, 0, -0.5), (4.0, 10, 0.5))))
        c, s = (lo + hi) / 2, hi - lo
        sign = 1 if way == "out" else -1
        path, turn = flies((lo, hi), np.array([1.6, 6.5, 25.0 * sign]) * k, (0, 0, 0), floor - y, min(5.0, self.seconds - t - 0.05), thin=2)
        turn = [(q, (a[0] * sign, 5.0 * min(1.0, q), 7.0 * math.sin(min(1.0, q / max(path[-1][0], 0.1)) * math.pi))) for q, a in turn]
        self.wreck(t, door, [{"names": words, "move": [[a, list(b), "linear"] for a, b in path], "turn": [[a, [round(v, 2) for v in b], "linear"] for a, b in turn]}], burnt=[[0, 0.0], [0.05, 0.34], [1.5, 0.42]], heat=0, dent=0.22, swap=swap, shatter=False)
        if charge:
            self.gone(t, charge)
        mid = (x + float(c[0]), y + float(c[1]), z + float(hi[2]) + 0.6)
        self.real_explosion(t, mid, size, "tnt", power, floor=floor, smoke=0.6, dust=0.4, fires=0, scorch=False, behind=-float(s[2]) - 2.5, debris=["#8A857D", "#5C5852", "#3A3A3C"])
        self.smoke(t + 0.05, 0.5, mid, "gust", size * 1.9, color="#A39C92", power=1.0, turn=180 if way == "out" else 0, count=80, floor=floor, opacity=0.26, soaks=0.4)
        hit = next((i for i in range(2, len(path) - 1) if path[i - 1][1][1] > path[i][1][1] <= path[i + 1][1][1]), len(path) - 1)
        down = t + path[hit][0]
        spot = np.array([x, y, z]) + c + path[hit][1]
        end = np.array([x, y, z]) + c + path[-1][1]
        if down < self.seconds - 0.2:  # tons of steel land on a floor
            self.shake(down, 0.9 * k, 0.35)
            self.smoke(down, None, (float(spot[0]), floor, float(spot[2])), "ring", max(s[0], s[1]) * 1.9, color="#A9A196", power=0.9, count=60, floor=floor, opacity=0.24, soaks=0.4)
            self.hot_sparks(down, (float(spot[0]), floor + 0.2, float(spot[2])), 60, (12, 48), (0.2, 0.7), 0.11, ["#FFE9B8", "#FFA23A"], 42, (0, 1, 0), (85, 85), 1.5, 3.4)
            self.debris(down, (float(spot[0]), floor + 0.2, float(spot[2])), 18, (0.12, 0.5), (8, 24), 0.7, 60, (1.2, 2.0), floor=floor, radius=max(s[0], s[1]) * 0.4, colors=["#8A857D", "#5C5852"], spread=70, kind="mixed", material="Slate")
        stay = self.seconds - t - 0.5
        if stay > 0.6:  # the hole smokes and its edge still burns here and there
            deep = (x + float(c[0]), y + float(c[1]) - 0.1 * float(s[1]), z + float(c[2]) - 1.0)
            self.smoke(t + 0.45, stay, deep, "plume", float(s[0]) * 0.75, color="#77716A", opacity=0.42, count=90, wind=(0, 0, 5.0 * sign), floor=floor)
            r = stream(self.seed + seed, "door-blown")
            for i in range(3):
                a = float(r.uniform(0, 2 * math.pi))
                self.burning(t + 0.35 + 0.1 * i, stay, (x + float(c[0]) + math.cos(a) * float(s[0]) * 0.52, y + float(c[1]) + math.sin(a) * float(s[1]) * 0.52, z + float(hi[2])), 1.1, smoke=0.0, light=0.35, seed=seed + i)
            self.light(t + 0.4, stay, deep, 1.6, round(float(s[0]) * 2.6, 1), "#FF8A3C", [[0, 1.8], [0.8, 1.0], [stay, 0.5]])
        return {"down": round(down, 3), "lies": tuple(round(float(v), 2) for v in end)}
