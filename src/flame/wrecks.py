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
        if name in getattr(self, "_models", {}):
            for k, words in LOOSE.items():
                got = self._part_box(name, [w.replace("_", "[_ .-]?") for w in words])
                if got:
                    out[k] = (words, np.min([a for _, a, _ in got], 0), np.max([b for _, _, b in got], 0))
        return out

    def wreck(self, at, what, loose=(), seconds=None, burnt=((0, 0.0), (0.12, 0.75), (1.2, 1.0)), heat=((0, 8.0), (1.5, 4.0), (6, 1.2)), move=None, turn=None, dent=1.0, swap=None, shatter=True) -> str:
        """SOMETHING OF THE GAME IS WRECKED: from here on `what` (the place a car, a barrel, a door stands in) is charred, dented and without glass, and stays so. `loose` = [{"names": [words its parts are called by], "move": keys, "turn": keys}] fly off. `burnt` 0 to 1 and `heat` (embers in
        the black) over time. In the game it happens to a copy of the real model. Sheet metal cannot be bent there by a script, so give `swap="wreck"` when the game has a wrecked model of its own (`flame wreck car.glb` makes one out of the car): it takes the place of the body."""
        if swap and swap not in {b["id"] for b in self.bindings}:
            self.point(swap, (0, 0, 0), kind="prop", label="Your wrecked model, kept in ReplicatedStorage")
        plain = lambda v: [list(k) for k in v] if isinstance(v, (list, tuple)) else v
        return self.add("wreck", at, seconds, what, "wreck", burnt=plain(burnt), heat=plain(heat), dent=dent, shatter=shatter, loose=list(loose), importance=10, **({"move": plain(move)} if move else {}), **({"turn": plain(turn)} if turn else {}), **({"swap": swap} if swap else {}))

    def car_explodes(self, at, car, power=1.0, kind="fuel", size=None, burns=True, seed=1, swap=None, fuse=0.0, floor=0.0) -> dict:
        """A CAR BLOWS UP AND THE CAR ITSELF CHANGES: a ball of burning petrol out of the tank, the blow lifts it off the road, hood, trunk, doors and two wheels fly off, tumble and lie there, one wheel rolls away, the glass is gone, the paint chars to black and rust with embers in it,
        the roof hangs in, and the wreck stays and burns on under a column of black smoke. `car` = what `s.car("cars/sedan.glb")` or `s.stand_in_car()` gave. `fuse` = seconds of fire under it before. Gives back {"up": the moment it hangs highest, "down": the moment it slams back}."""
        t, name = self.time(at), car["binding"]
        W, H, L = car.get("size", (6.0, 4.6, 16.0))
        S = float(size or L * 1.15)
        r = stream(self.seed + seed, "car-explodes")
        x, y, z = self._place_at(name, t)
        if fuse > 0:
            self.burning(max(0, t - fuse), fuse + 0.05, (name, (0, 0.2, L * 0.30)), W * 0.75, smoke=0.8, seed=seed)
        parts = self._loose_parts(name)
        k = float(power) ** 0.5
        ways = {"hood": ((0.08, 1.0, -0.42), 27, (-2, 0, 0)), "trunk": ((-0.15, 0.9, 0.62), 25, (2, 0, 1)), "door-fl": ((-1.0, 0.62, -0.35), 21, (0, 1, 1)), "door-fr": ((1.0, 0.70, -0.20), 23, (0, -1, -1)), "door-rl": ((-1.0, 0.50, 0.30), 19, (1, 0, 1)), "door-rr": ((1.0, 0.55, 0.42), 20, (-1, 0, -1)),
                "bumper": ((0.2, 0.45, -1.0), 17, (1, 1, 0)), "wheel-fl": ((-0.85, 0.35, -1.0), 17, None), "wheel-rr": ((0.9, 1.1, 0.7), 24, (1, 0, 1))}
        keeps = {"door-rl"} if len([q for q in parts if q.startswith("door")]) > 2 else set()  # one door hangs on
        loose, landed = [], []
        for q, (d, v, spin) in ways.items():
            if q not in parts or q in keeps:
                continue
            words, lo, hi = parts[q]
            d = np.array(d) / np.linalg.norm(d)
            way, turn = flies((lo, hi), d * v * k * float(r.uniform(0.92, 1.1)), spin or (0, 0, 0), floor - y, min(7.0, self.seconds - t - 0.05), rolls=spin is None)
            loose.append({"names": words, "move": [list(w) + ["linear"] for w in way], "turn": [list(w) + ["linear"] for w in turn]})
            c = (np.array(lo) + hi) / 2
            landed.append((q, c, way))
        tyre = car.get("tyre", 1.0)
        off = {q for q in ("wheel-fl", "wheel-rr") if q in parts}
        up, T = 2.6 * k * (15.5 / L) ** 0.5, 2 * math.sqrt(2 * 2.6 * k / G) + 0.10
        low = -tyre * (0.55 if off else 0.18)
        lean = (2.2 if off else 0.6, 0, -3.2 if off else 1.0)
        last = lambda a, b, e="ease-in-out": [round(a, 3), [round(float(v), 3) for v in b], e]
        self.wreck(t, name, loose, dent=round(min(1.6, 1.0 * k), 2), swap=swap, burnt=[[0, 0.0], [0.05, 0.55], [0.45, 0.85], [2.2, 1.0]], heat=[[0, 1.6], [0.8, 2.6], [3.0, 2.0], [8.0, 1.0]],
                   move=[last(0, (0, 0, 0), "ease-out"), last(T * 0.48, (0.25, up, 0.3), "ease-in"), last(T, (0.4, low, 0.5), "ease-out"), last(T + 0.10, (0.42, low + 0.28, 0.5), "ease-in"), last(T + 0.22, (0.42, low, 0.5))],
                   turn=[last(0, (0, 0, 0), "ease-out"), last(T * 0.55, (-9 * k, 1.5, 6 * k), "ease-in-out"), last(T, lean, "ease-out"), last(T + 0.10, (lean[0] - 1.4, 0, lean[2] + 1.6), "ease-in-out"), last(T + 0.24, lean)])
        for q, c, way in landed:  # what flies drags smoke, and strikes dust and sparks out of the road where it lands
            hit = next((i for i in range(2, len(way) - 1) if way[i - 1][1][1] > way[i][1][1] <= way[i + 1][1][1]), None)
            spot = self.point(self._name("part"), tuple(np.array([x, y, z]) + c))
            self.move(spot, t, [(w[0], w[1], "linear") for w in way])
            if not q.startswith("wheel-fl"):
                self.smoke(t + 0.03, min(1.5, way[-1][0]), spot, "streak", 1.7, color="#3A3634", opacity=0.42, count=90)
            if hit and t + way[hit][0] < self.seconds - 0.4:
                h, at_ = t + way[hit][0], np.array([x, y, z]) + c + way[hit][1]
                self.sparks(h, (float(at_[0]), floor + 0.15, float(at_[2])), 16, (8, 30), (0.15, 0.5), 0.08, ["#FFE9B8", "#FFA23A"], 40, (0, 1, 0), (80, 80), 1.5, 3.2)
                self.smoke(h, 0.06, (float(at_[0]), floor + 0.1, float(at_[2])), "gun", 3.4, color="#9A938A", opacity=0.34, count=20)
        self.real_explosion(t, (x, floor + H * 0.45, z + L * 0.12), S, kind, power, floor=floor, fires=2)
        land = t + T
        if land < self.seconds - 0.3:  # it slams back onto the road
            self.smoke(land, None, (x, floor, z), "ring", L * 1.25, color="#847C73", power=0.8, count=50, floor=floor, opacity=0.24)
            self.sparks(land, (x, floor + 0.2, z), 40, (10, 40), (0.2, 0.6), 0.10, ["#FFE9B8", "#FFA23A"], 40, (0, 1, 0), (85, 85), 1.5, 3.4)
            self.shake(land, 0.5 * k, 0.3)
        if burns and self.seconds - land > 0.6:
            stay = self.seconds - land
            for i, (dx, dy, dz, w) in enumerate(((0, 0.42, 0.06, 0.66), (0.02, 0.50, -0.33, 0.50), (-0.05, 0.46, 0.36, 0.44))):
                self.burning(land - 0.25 + 0.12 * i, stay + 0.2, (x + 0.4 + dx * W, floor + dy * H - tyre * 0.4, z + 0.5 + dz * L), W * w, smoke=1.0 if i == 0 else 0.0, light=1.0 if i == 0 else 0.35, spread=0.35, seed=seed + i, wind=(1.6, 0, 0.4))
        return {"up": round(t + T * 0.48, 3), "down": round(land, 3)}
