"""Things of the game that do not come out of an explosion as they went in: a car that chars, bends, loses its doors and burns on, a vault door that is blown out of its frame. The preview does it to the buyer's model; in the game `VFX/Wreck.luau`
does it to a copy of the real one, so nothing of the game's own is touched."""
from __future__ import annotations

import math
import re

import numpy as np

from .core import FlameError
from .model import LOOSE
from .rng import stream

G = 54.0  # studs a second squared, for things as big as a car: a car is 15 studs, so this is what a film of a real one shows
SLAM = 0.13  # from the tail that strikes to the nose that slams down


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
            u[1] = -u[1] * ((0.34 if rolls else 0.17) if hits < 4 else 0)  # sheet metal slams, it does not bounce like a ball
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
    share = lambda q: 0.80 * q / touch if q <= touch else 1 - 0.20 * (1 - min(1.0, (q - touch) / max(0.16, min(0.34, end - touch)))) ** 2
    turn = [(q, tuple(round(a * share(q), 2) for a in total)) for q, _ in way]
    turn[-1] = (turn[-1][0], tuple(round(a, 2) for a in total))
    return way, turn



def _n3(q) -> list:
    return [round(float(v), 3) for v in q]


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

    def wreck(self, at, what, loose=(), seconds=None, burnt=((0, 0.0), (0.12, 0.75), (1.2, 1.0)), heat=((0, 8.0), (1.5, 4.0), (6, 1.2)), move=None, turn=None, dent=1.0, swap=None, shatter=True, crush=None) -> str:
        """SOMETHING OF THE GAME IS WRECKED: from here on `what` (the place a car, a barrel, a door stands in) is charred, dented and without glass, and stays so. `loose` = [{"names": [words its parts are called by], "move": keys, "turn": keys}] fly off. `burnt` 0 to 1 and `heat` (embers in
        the black) over time. In the game it happens to a copy of the real model. Sheet metal cannot be bent there by a script, so give `swap="wreck"` when the game has a wrecked model of its own: it takes the place of the body.
        `crush` = [x, y, z, deep, skew]: it ran into something, the side that struck is pushed in that way by this share of its length and folds; `s.car_crash` does all of a crash."""
        if swap and swap not in {b["id"] for b in self.bindings}:
            self.point(swap, (0, 0, 0), kind="prop", label="Your wrecked model, kept in ReplicatedStorage")
        plain = lambda v: [list(k) for k in v] if isinstance(v, (list, tuple)) else v
        for l in self.layers:  # the sheet metal they sat in bends, tears and flies: no hole stays behind in the air
            if l.get("binding") == what and l["id"].startswith("bullet-hole") and self.time(l["startMarker"]) + l.get("offsetSeconds", 0.0) < self.time(at):
                l["durationSeconds"] = round(max(0.05, self.time(at) - self.time(l["startMarker"]) - l.get("offsetSeconds", 0.0)), 4)
                for q in ("size", "opacity"):
                    if isinstance(l.get(q), list) and l[q] and isinstance(l[q][0], list):
                        l[q] = [x for x in l[q] if x[0] < l["durationSeconds"] - 0.01] or l[q][:1]
        return self.add("wreck", at, seconds, what, "wreck", burnt=plain(burnt), heat=plain(heat), dent=dent, shatter=shatter, loose=list(loose), importance=10, **({"move": plain(move)} if move else {}), **({"turn": plain(turn)} if turn else {}), **({"swap": swap} if swap else {}), **({"crush": [round(float(v), 4) for v in crush]} if crush else {}))

    def car_explodes(self, at, car, power=1.0, kind="fuel", size=None, burns=True, seed=1, swap=None, fuse=0.0, floor=0.0, near=True, dent=1.0) -> dict:
        """A CAR BLOWS UP AND THE CAR ITSELF CHANGES: a ball of burning petrol out of the tank, the blow lifts it off the road, hood, trunk, doors and two wheels fly off, tumble and lie there, one wheel rolls away, the glass is gone, the paint chars to black and rust with embers in it,
        the roof hangs in, and the wreck stays and burns on under a column of black smoke. `car` = what `s.car("cars/sedan.glb")` or `s.stand_in_car()` gave. `fuse` = seconds of fire under it before. Other cars that stand near by themselves rock on their springs, lose their glass and are singed (`near=False` for not). `dent` 0 to 1.6 = how much the sheet metal is bent. Gives back {"up": the moment it hangs highest, "down": the moment it slams back}."""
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
        ways = {"hood": ((0.08, 1.0, -0.50), 22, (-2, 1, 1)), "trunk": ((-0.15, 0.9, 0.62), 21, (2, 1, 1)), "door-fl": ((-1.0, 0.62, -0.35), 21, (0, 1, 1)), "door-fr": ((1.0, 0.70, -0.20), 23, (0, -1, -1)), "door-rl": ((-1.0, 0.50, 0.30), 19, (1, 0, 1)), "door-rr": ((1.0, 0.55, 0.42), 20, (-1, 0, -1)),
                "bumper": ((0.2, 0.45, -1.0), 17, (1, 1, 0)), "wheel-fl": ((-0.85, 0.42, -1.0), 25, None)}
        keeps = {"door-rl", "door-fr"} if len([q for q in parts if q.startswith("door")]) > 2 else set()  # some doors hang on: one must still see which car it was
        loose, landed = [], []
        for q, (d, v, spin) in ways.items():
            if q not in parts or q in keeps:
                continue
            words, lo, hi = parts[q]
            d = np.array(d) + (0 if seed == 1 else r.uniform(-0.22, 0.22, 3)) * np.array((1, 0.7, 1))  # another seed, another explosion
            d = (np.array([0, d[1], 0]) + along(d[0], d[2])) / np.linalg.norm(d)
            way, turn = flies((lo, hi), d * v * k * float(r.uniform(0.92, 1.1)), spin or (0, 0, 0), floor - y, min(7.0, self.seconds - t - 0.05), rolls=spin is None)
            loose.append({"names": words, "move": [list(w) + ["linear"] for w in way], "turn": [list(w) + ["linear"] for w in turn]})
            c = (np.array(lo) + hi) / 2
            landed.append((q, c, way))
        tyre = car.get("tyre", 1.0)
        off = "wheel-fl" in parts
        up, fall = 2.9 * k * (15.5 / L) ** 0.5, 62.0  # what weighs a ton and a half comes down hard: one parabola, no hanging in the air
        rise = math.sqrt(2 * up * fall)
        T = 2 * rise / fall
        low = -tyre * (0.22 if off else 0.16)  # the tyres burn off, the rims stand on the road
        lean = (-3.6 if off else 0.6, 0, 4.4 if off else 1.0)  # it goes down on the corner that has no wheel
        lies = self._lies(name, loose, along, -0.08 * L)
        if lies:
            low, lean = lies
        tilt = min(15.0, 11 * k)  # the nose goes up, the tail strikes first
        drop = math.sin(math.radians(tilt)) * L * 0.42
        self.wreck(t, name, loose, dent=round(min(1.6, dent * min(k, 1.25)), 2), swap=swap, burnt=[[0, 0.0], [0.07, 0.12], [0.22, 0.34], [0.5, 0.56], [1.1, 0.80], [3.0, 1.0]], heat=[[0, 0.0], [0.3, 0.1], [0.9, 1.6], [2.0, 2.4], [5.0, 1.8], [8.0, 1.2]],
                   **self._thrown(T, rise, fall, low, drop, tilt, lean, k, along))
        for q, c, way in landed:  # what flies drags smoke, and strikes dust and sparks out of the road where it lands
            hit = next((i for i in range(2, len(way) - 1) if way[i - 1][1][1] > way[i][1][1] <= way[i + 1][1][1]), None)
            spot = self.point(self._name("part"), tuple(np.array([x, y, z]) + c))
            self.move(spot, t, [(w[0], w[1], "linear") for w in way])
            if not q.startswith("wheel-fl"):
                self.smoke(t + 0.03, min(1.5, way[-1][0]), spot, "streak", 1.7, color="#2E2A28", opacity=0.13, count=240)
            if hit and t + way[hit][0] < self.seconds - 0.4:
                h, at_ = t + way[hit][0], np.array([x, y, z]) + c + way[hit][1]
                self.hot_sparks(h, (float(at_[0]), floor + 0.15, float(at_[2])), 16, (8, 30), (0.15, 0.5), 0.08, ["#FFE9B8", "#FFA23A"], 40, (0, 1, 0), (80, 80), 1.5, 3.2)
                self.smoke(h, 0.06, (float(at_[0]), floor + 0.1, float(at_[2])), "gun", 3.0, color="#6E6862", opacity=0.05, count=20)
        self.real_explosion(max(0.0, t - 0.02), tuple(np.array([x, floor + H * 0.45, z]) + along(0, L * 0.12)), S, kind, power, floor=floor, fires=0)
        for other in [q for q in getattr(self, "_given", {}) if near and q != name]:
            o = np.array(self._place_at(other, t), float)
            far = float(np.hypot(*(o - (x, y, z))[[0, 2]]))
            if far < S * 1.25 and any(q.startswith("wheel") for q in self._loose_parts(other)):
                self._singed(t + min(0.12, far / 400), other, (x, floor, z), min(1.0, S * 0.45 / max(far, 1.0)))
        land = t + T
        if burns and land - t > 0.35:  # it never goes out: in the air it burns already, under the ball
            self.burning(t + 0.10, min(land - t + 0.25, self.seconds - t - 0.15), (name, (0, 0.30 * H, 0)), W * 0.95, smoke=0.0, light=1.2, high=1.3, seed=seed + 5)
        if land < self.seconds - 0.3:  # it slams back onto the road
            self.smoke(land + SLAM, 1.5, (x, floor, z), "ring", L * 1.9, color="#5F5A55", count=60, floor=floor, opacity=[[0, 0.07], [0.5, 0.045], [1.4, 0]])
            for h, dz, n in ((land, 0.46, 45), (land + SLAM, -0.46, 80)):  # iron on asphalt at the end that strikes
                p = np.array([x + 0.4, floor + 0.15, z + 0.5]) + along(0, dz * L)
                self.hot_sparks(h, tuple(p), n, (12, 46), (0.2, 0.7), 0.07, ["#FFC878", "#FF8A2A"], 46, (0, 1, 0), (88, 88), 1.5, 3.6)
            self.debris(land + SLAM, (x + 0.4, floor + 0.6, z + 0.5), 26, (0.06, 0.24), (6, 24), 0.6, 105, (1.5, 2.6), floor=floor, radius=W * 0.5, colors=["#1E1D1D", "#4A4541", "#8FA6A8"], spread=80, kind="scrap", material="Metal")
            # what lies there afterwards: crumbs of glass and small scrap round the wreck until the end
            rest = self.seconds - land - 0.05
            for n, size, fast, cs, stuff, sort in ((80, (0.03, 0.09), (5, 26), ["#CFE4E6", "#9FC0C4", "#E8F2F0"], "Glass", "gravel"), (34, (0.10, 0.42), (6, 30), ["#1E1D1D", "#3A3634", "#5A544E", "#7A746C"], "Metal", "scrap")):
                self.debris(t + 0.05, (x, floor + H * 0.5, z), n, size, fast, 0.45, 95, (rest, rest + 0.04), floor=floor, radius=W * 0.5, colors=cs, spread=84, kind=sort, material=stuff)
            self._street_feels(t, (x, floor, z), S, k)
            self.shake(land, 0.25 * k, 0.12)
            self.shake(land + SLAM, 0.7 * k, 0.35)
        if burns and self.seconds - land > 0.6:
            stay = self.seconds - land
            # one uneven fire, not a row of equal ones: out of the cabin with the column over it, low in the engine, a tyre, and the petrol on the road
            spot = lambda dx, dy, dz: tuple(np.array([x + 0.4, floor + dy, z + 0.5]) + along(dx * W, dz * L))
            low = tyre * 0.4
            for i, (dx, dy, dz, wide, high, light) in enumerate(((0.04, 0.42 * H - low, 0.10, 0.95, 1.2, 1.5), (-0.20, 0.44 * H - low, -0.06, 0.55, 1.05, 0.0), (0.06, 0.50 * H - low, -0.35, 0.60, 0.62, 0.5), (0.52, 0.05, 0.30, 0.42, 0.75, 0.0), (0.62, 0.0, 0.40, 0.75, 0.34, 0.0), (0.95, 0.0, 0.24, 0.62, 0.26, 0.0), (1.30, 0.0, 0.10, 0.44, 0.18, 0.0))):  # the last three: petrol that runs out over the road and burns
                self.burning(land + SLAM + 0.06 * i, stay, spot(dx, dy, dz), W * wide, smoke=1.35 if i == 0 else 0.0, light=light, spread=0.4, high=high, seed=seed + i, wind=(2.2, 0, 0.5))
            self.burning(land + 0.05, min(2.4, stay), spot(0.0, 0.34 * H - low, 0.06), W * 1.25, smoke=0.0, light=1.6, spread=0.5, high=1.7, seed=seed + 7, wind=(2.2, 0, 0.5))  # right after the blast the whole wreck stands in flames; they sink to what stays
            for side in (-1, 1):  # what burns inside shines out of its doors on the road, the sills and whatever stands near
                self.add("light", land, stay, spot(side * 0.95, 2.4, 0.05), "wreck-light", color="#FF8A38", range=round(1.05 * L, 1), brightness=self._flicker(stay, 2.6, r), shadows=True, importance=5)
        return {"up": round(t + T * 0.5, 3), "down": round(land + SLAM, 3)}

    def _lies(self, name, loose, along, ahead) -> tuple | None:
        """(how low, how it leans) of a wreck that stands with real weight on what is left under it: burnt rims, the bare hub of a lost wheel, the sill."""
        from . import model
        from .xform import euler_yxz
        m = getattr(self, "_given", {}).get(name)
        if not m:
            return None
        words = ["|".join(re.escape(w).replace("_", "[_ .-]?") for w in q["names"]) for q in loose]
        gone = [*([m["without"]] if isinstance(m.get("without"), str) else m.get("without") or []), *words]
        body = model.groups(m["folder"], m.get("only"), [*gone, model.WHEEL])
        info, _ = model.load(m["folder"])
        rims = model.groups(m["folder"], model.WHEEL, gone, ["tyres"]) if model.chosen(info, model.WHEEL, gone) else []
        P = np.vstack([v[:, :3] for _, v in [*body, *rims]]) @ euler_yxz(m["turn"]).T * m["scale"] - m["base"]
        weight = (P.min(0) + P.max(0)) / 2 + along(0, ahead)  # the engine is in front
        got = model.rests(P.astype(float), weight)
        if not got or max(abs(got[0]), abs(got[1])) > 14:
            return None
        nx, _, nz = -along(0, 1)
        x, z, low = got
        return round(low - 0.04, 3), (round(float(-nz * x + nx * z), 2), 0, round(float(nx * x + nz * z), 2))

    @staticmethod
    def _thrown(T, rise, fall, low, drop, tilt, lean, k, along) -> dict:
        """The way of a car that a blast throws up: {"move", "turn"} of `wreck`. Its nose goes up, the tail strikes first, the nose slams down, all of it jumps once more, slides on and lies."""
        move, turn = [], []
        key = lambda a, x, y, z, nose, roll, yaw=0.0: (move.append([round(a, 3), _n3(along(x, z) + (0, y, 0)), "linear"]), turn.append([round(a, 3), _n3(along(nose, 0) - along(0, 1) * roll + (0, yaw, 0)), "linear"]))
        n = 9
        for i in range(n + 1):
            q = i / n
            key(T * q, 0.45 * q, rise * T * q - fall * (T * q) ** 2 / 2 + (low + drop) * q, 0.7 * q, tilt * math.sin(math.pi * min(1.0, 0.12 + 0.62 * q)) * min(1.0, q * 5), 8 * k * math.sin(math.pi * q * 0.85), 2.5 * q)
        key(T + SLAM * 0.55, 0.48, low + drop * 0.50, 0.8, tilt * 0.52, lean[2] * 0.6, 2.6)
        key(T + SLAM, 0.50, low - 0.12, 0.85, lean[0], lean[2], 2.7)
        for h, long, at in ((0.62 * k, 0.29, 0.0), (0.14 * k, 0.15, 0.29)):  # the jump after it, and a small one
            for q in (0.25, 0.5, 0.75, 1.0):
                far = 1 - math.exp(-3.2 * (at + long * q))
                key(T + SLAM + at + long * q, 0.50 + 0.25 * far, low + h * 4 * q * (1 - q), 0.85 + 0.9 * far, lean[0] + 3.2 * k * h * 4 * q * (1 - q), lean[2] - 2.6 * k * h * 4 * q * (1 - q), 2.7 + 1.6 * far)
        return {"move": move, "turn": turn}

    def _jolts(self, t, where, S, power=1.0) -> None:
        """What lies there wrecked already feels the next blast: it is thrown up a little on the side of the blow and drops back."""
        for l in self.layers:
            if l["kind"] != "wreck" or l.get("gone") or not isinstance(l.get("binding"), str):
                continue
            a = self.time(l["startMarker"]) + l.get("offsetSeconds", 0.0)
            was = {q: [list(v) for v in l[q]] if l.get(q) and isinstance(l[q][0], (list, tuple)) else [[0, l.get(q) or [0, 0, 0]]] for q in ("move", "turn")}
            at = t - a
            if at < max(was["move"][-1][0], was["turn"][-1][0]) + 0.05 or l.get("durationSeconds") and at > l["durationSeconds"] - 0.6:
                continue
            here = np.array(self._place_at(l["binding"], t), float) + was["move"][-1][1]
            d = (here - np.array(where, float)) * (1, 0, 1)
            far = float(np.linalg.norm(d))
            k = float(power) * min(1.0, S / 12) * min(1.0, 0.75 * S / max(far, 1.0)) ** 1.5
            if k < 0.12:
                continue
            d = d / far if far > 0.5 else np.array([0.0, 0, 0])
            p0, r0 = np.array(was["move"][-1][1], float), np.array(was["turn"][-1][1], float)
            axis = np.array([d[2], 0, -d[0]]) if far > 0.5 else np.array([0.8, 0, 0.6])
            for q, h, tilt, slide in ((0, 0, 0, 0), (0.05, 0.62, 0.7, 0.3), (0.13, 1.0, 1.0, 0.6), (0.22, 0.62, 0.72, 0.8), (0.29, 0.0, 0.1, 0.9), (0.36, 0.16, -0.25, 0.95), (0.44, 0.0, 0.0, 1.0)):
                was["move"].append([round(at + q, 4), _n3(p0 + (0, 1.25 * k * h, 0) + d * 0.9 * k * slide), "linear"])
                was["turn"].append([round(at + q, 4), _n3(r0 + axis * 7.5 * k * tilt), "linear"])
            l["move"], l["turn"] = was["move"], was["turn"]

    def _street_feels(self, t, where, S, k=1.0) -> None:
        """Flame's own street answers a blast: shop windows near it burst onto the pavement, dust is shaken off the fronts."""
        front = getattr(self, "_fronts", None)
        if not front:
            return
        self.smoke(t + 0.03, 1.3, tuple(where), "ring", min(3.4 * S, front * 2.3), color="#A89C8C", count=90, floor=where[1], opacity=[[0, 0.0], [0.06, 0.16], [0.35, 0.10], [1.3, 0]], soaks=0.2)  # the dust of the whole road jumps
        for side in (-1, 1):
            far = abs(side * front - where[0])
            if far > S * 1.6:
                continue
            late, much = far / 420, min(1.0, S * 0.8 / max(far, 1.0))
            for dz in (-0.55, 0.05, 0.6):
                p = (side * (front - 0.4), where[1] + 4.5, where[2] + dz * S)
                self.debris(t + late + abs(dz) * 0.05, p, round(60 * much * k), (0.04, 0.16), (4, 26), 0.1, 80, (6.0, 9.0), floor=where[1] + 0.3, radius=3.6, colors=["#CFE4E6", "#9FC0C4", "#E8F2F0"], material="Glass", kind="gravel", direction=(-side, 0.1, 0), spread=60)
                self.smoke(t + late, 0.05, (p[0], p[1] + 3, p[2]), "gun", 7.0, color="#B9AEA0", opacity=round(0.11 * much, 3), count=50, way=(-side, -0.2, 0))

    def car_crash(self, at, car, speed=62.0, deep=0.17, skew=0.35, into="wall", fire=False, floor=0.0, seed=1, drives=True) -> dict:
        """A CAR RUNS INTO SOMETHING AND ITS NOSE CRUMPLES: it comes with `speed` studs a second to the place where `s.car(...)` stands with its nose at a wall, a pole or another car, the front is pushed in and folds, the tail is thrown up and drops, glass and pieces of plastic fly, sparks, the bonnet
        springs open, the bumper falls off, white steam roars out of the radiator, water and oil run out. `deep` = how much of its length is gone (0.08 a bump, 0.25 a wreck), `skew` = deeper on one side (-1 to 1). `into`: "wall" or "pole" (dust and grit of it), "car" (two of them: call it for both, `drives=False` for
        the one that stands). `fire=True`: then the engine burns. For a model from a file; the stand-in keeps its shape. Gives back {"hit", "rest": the moment it lies still}."""
        from .xform import euler_yxz
        t, name = self.time(at), car["binding"]
        W, H, L = car.get("size", (6.0, 4.6, 16.0))
        x, y, z = self._place_at(name, t)
        v = float(speed)
        k = min(1.5, v / 60)
        nose = np.array(car.get("hood", (0, 0, -1)), float) - car.get("tail", (0, 0, 1))
        nose = nose * (1, 0, 1) / max(math.hypot(nose[0], nose[2]), 1e-6)
        right = np.array([-nose[2], 0, nose[0]])
        front = nose * L / 2
        n3 = lambda q: [round(float(c), 3) for c in q]
        gain = nose * deep * L  # what the nose gave up the rest of the car drives on
        turn_ = 9.0 * skew * k
        # brakes too late: a short scream of the tyres, the nose dives
        if drives and t > 0.05:
            way = [(0.0, n3(-nose * v * t), "linear"), (t, (0, 0, 0))]
            self.move(name, 0, way, turn=[(0, (0, 0, 0)), (max(0.0, t - 0.35), (0, 0, 0)), (t - 0.02, n3(right * -1.6)), (t, (0, 0, 0))])
            if t > 0.4:
                for q in (-1, 1):
                    self.smoke(t - 0.34, 0.34, (name, n3(-nose * L * 0.30 + right * q * W * 0.4 + (0, 0.3, 0))), "tire", 3.4, color="#B8B4AE", opacity=0.35, count=50)
        # the body: on by what the nose lost, the tail up, back down, a last rock on the springs
        pitch = lambda a, e: np.array(right) * -a + (0, turn_ * e, 0)
        keys = [(0.0, 0.85, 0, 0.0), (0.05, 1.0, 1.5, 0.05), (0.17, 1.06, 7.0 * k, 0.45), (0.30, 0.98, 8.0 * k, 0.8), (0.52, 0.90, 0.0, 1.0), (0.64, 0.89, -1.6 * k, 1.0), (0.80, 0.88, 0.8 * k, 1.0), (1.00, 0.88, 0, 1.0)]
        body_at = lambda g, a, e: (gain * g + (0, L * 0.42 * math.sin(math.radians(max(0.0, a))) * 0.9, 0), pitch(a, e))
        move = [[q, n3(body_at(g, a, e)[0]), "linear"] for q, g, a, e in keys]
        turn = [[q, n3(body_at(g, a, e)[1]), "linear"] for q, g, a, e in keys]
        parts, loose = self._loose_parts(name), []
        goes = min(5.0, self.seconds - t - 0.05)
        for q, (words, lo, hi) in parts.items():
            c, own_m, own_t = (np.array(lo) + hi) / 2, [], []
            if q == "bumper":
                fly, spin = flies((lo, hi), (nose * -4 + right * 9 * (1 if skew >= 0 else -1) + (0, 7, 0)) * k, (1, 1, 0), floor - y, goes)
                loose.append({"names": words, "move": [list(w) + ["linear"] for w in fly], "turn": [list(w) + ["linear"] for w in spin]})
                continue
            if q == "hood":  # its catch breaks, it springs up about its rear edge and stays bent open
                rear = c - nose * float(np.abs(nose) @ ((np.array(hi) - lo) / 2))
                for (a, g, tail, e), up in zip(keys, (0, 6, 34, 52, 58, 46, 52, 50)):
                    R = euler_yxz(pitch(tail, e))
                    lift = euler_yxz(right * up)
                    p = rear - nose * deep * L * 0.15 + lift @ (c - rear) * (1 - 0.35 * min(1, a / 0.05))
                    own_m.append([a, n3(body_at(g, tail, e)[0] + R @ p - c), "linear"])
                    own_t.append([a, n3(pitch(tail, e) + right * up), "linear"])
                loose.append({"names": words, "move": own_m, "turn": own_t})
            elif q.startswith("wheel"):  # wheels do not fold: the front ones are pushed back under the car
                ahead = float((c * (1, 0, 1)) @ nose) > 0
                for a, g, tail, e in keys:
                    R, back = euler_yxz(pitch(tail, e)), -nose * deep * L * (0.62 if ahead else 0)
                    own_m.append([a, n3(body_at(g, tail, e)[0] + R @ (c + back) - c), "linear"])
                    own_t.append([a, n3(pitch(tail, e) + (0, (16 if c @ right * skew > 0 else -7) * (1 if ahead else 0), 0)), "linear"])
                loose.append({"names": words, "move": own_m, "turn": own_t})
        self.wreck(t, name, loose, burnt=[[0, 0.0], [0.1, 0.03]] if not fire else [[0, 0.0], [3.0, 0.06], [8.0, 0.35]], heat=0, move=move, turn=turn, dent=round(0.10 * k, 3), crush=[*n3(-nose), min(0.45, deep), skew], shatter=deep >= 0.12)
        spot = np.array([x, floor + H * 0.42, z]) + front
        # what the blow throws
        self.shake(t, 0.9 * k, 0.45)
        self.debris(t + 0.01, n3(spot + (0, H * 0.35, 0)), round(70 * k), size=(0.07, 0.26), speed=(12, 46 * k), up=0.35, colors=["#CFE4E6", "#9FC0C4", "#E8F2F0"], material="ClearGlass", kind="plate", gravity=85, life=(2.4, 4.2), radius=W * 0.35, floor=floor)
        self.debris(t + 0.02, n3(spot), round(34 * k), size=(0.12, 0.62), speed=(8, 34 * k), up=0.4, colors=["#1C1D20", "#3A3C40", "#8E9196", "#B02318"], material="SmoothPlastic", kind="scrap", gravity=85, life=(2.6, 4.6), radius=W * 0.35, floor=floor)
        self.hot_sparks(t, n3(spot - (0, H * 0.15, 0)), round(70 * k), (14, 60), (0.15, 0.55), 0.09, ["#FFF0C4", "#FFB347"], 42, n3(-nose + (0, 0.5, 0)), (75, 75), 1.6, 3.4)
        self.light(t, 0.10, n3(spot + (0, 1, 0)), 3, 18, "#FFC98A", [[0, 3.0], [0.1, 0]])
        if into != "car":
            self.smoke(t, None, n3(spot + nose * 0.2), "burst", L * 0.75 if into == "wall" else L * 0.45, color="#B4ADA2", power=0.9 * k, count=70, floor=floor, opacity=0.26, soaks=0.5)
            self.debris(t + 0.01, n3(spot + nose * 0.2), 34 if into == "wall" else 14, size=(0.1, 0.6), speed=(8, 30), up=0.4, colors=["#A8A29A", "#8A857D", "#6F6B65"], material="Concrete", kind="mixed", gravity=80, life=(2.4, 4.4), radius=W * 0.3, floor=floor)
        self.smoke(t + 0.02, None, n3(np.array([x, floor, z]) + front * 0.8), "ring", L * 0.8, color="#8F887E", power=0.7 * k, count=40, floor=floor, opacity=0.13, soaks=0.45)
        # afterwards: steam out of the radiator, hard at first; what runs out of it
        stay, rest = self.seconds - t - 0.15, t + 1.0
        if stay > 0.5:
            grill = n3(np.array([x, floor + H * 0.52, z]) + front - nose * deep * L * 0.35)
            self.smoke(t + 0.10, min(1.1, stay), grill, "gust", 7.5, color="#E9E9E7", power=0.5, count=60, floor=floor, opacity=0.24, soaks=0.3)
            self.smoke(t + 0.18, stay, grill, "exhaust" if fire else "plume", W * 0.62, color="#DEDEDB", opacity=0.34, count=130, wind=(1.6, 0, 0.3))
            wet = n3(np.array([x, floor + 0.05, z]) + front * 0.75 + right * 0.8)
            self.add("card", t + 0.5, stay - 0.36, tuple(wet), "leak", asset=self.paint("scorch", 1024, ["#000000", "#0B0C0E", "#15171A", "#1E2125"], seed=5, glow=0.0), size=[[0, [1.0, 1.0], "ease-out"], [min(3.0, stay - 0.4), [W * 1.35, W * 1.1]]], opacity=[[0, 0], [0.3, 0.8]], blend="alpha", lit=0.9, rotation=[0, 40, 0], importance=3)
        if fire and stay > 1.6:
            hood = n3(np.array([x, floor + H * 0.50, z]) + front * 0.62)
            self.smoke(t + 0.5, 1.2, hood, "soot", W * 0.6, opacity=0.5, count=50, wind=(1.6, 0, 0.3))
            self.burning(t + 1.1, self.seconds - t - 1.15, hood, W * 0.66, smoke=0.9, light=1.0, spread=0.45, high=0.8, seed=seed, wind=(2.0, 0, 0.4))
            self.burning(t + 1.6, self.seconds - t - 1.65, n3(np.array([x, floor, z]) + front * 0.8), W * 0.42, smoke=0.0, light=0.0, seed=seed + 1)
        return {"hit": round(t, 3), "rest": round(rest, 3)}

    def _singed(self, t, what, away, k) -> None:
        """A car that stands beside a blast: it rocks, its windows burst away from the blow, its paint is singed."""
        if any(l["kind"] == "wreck" and l.get("binding") == what for l in self.layers):
            return
        self.rocked(what, t, away, 1.0 + 0.9 * k)
        m = self._given[what]
        lo, hi = np.array(m["low"]), np.array(m["high"])
        c = np.array(self._place_at(what, t), float) + (lo + hi) / 2 + (0, 0.22 * (hi - lo)[1], 0)
        d = (c - np.array(away, float)) * (1, 0, 1)
        d /= max(float(np.linalg.norm(d)), 1e-6)
        self.wreck(t + 0.03, what, burnt=((0, 0.0), (0.12, round(0.20 + 0.16 * k, 3))), heat=((0, 0.0),), dent=round(0.25 * k, 3))
        self.debris(t + 0.03, tuple(c), round(46 + 40 * k), size=(0.06, 0.26), speed=(8, 34), up=0.35, colors=["#CFE4E6", "#9FC0C4", "#E8F2F0"], material="ClearGlass", kind="plate", gravity=60, life=(2.4, 3.8), radius=float((hi - lo).min()) * 0.4, direction=tuple(d + (0, 0.35, 0)), spread=70)

    def rocked(self, what, at, away, power=1.0) -> None:
        """Something heavy that stands near a blast feels it: a parked car, a stall, a dumpster is shoved a hand wide away from `away` = where the blow came from, leans, and rocks on its springs until it is still. `what` = its place."""
        if what in self.__dict__.setdefault("_rocks", {}) and abs(self._rocks[what] - self.time(at)) < 0.5:
            return  # `s.car_explodes` did it already
        self._rocks[what] = self.time(at)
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
