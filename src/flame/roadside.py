"""What else happens in the street of a realistic game: a broken hydrant, the wind under a helicopter, nitro and backfires, police lights, metal that scrapes over asphalt, a crash, money in the air."""
from __future__ import annotations

import math

import numpy as np

from .rng import stream


class Roadside:
    """Mixed into `flame.kit.Scene`."""

    def hydrant(self, at, seconds, where, high=17.0, floor=0.0, power=1.0) -> None:
        """A BROKEN FIRE HYDRANT, a burst water main: a hard white column that shoots up, breaks into drops and falls back, mist that drifts off, water that hits the road all round and spreads there. `where` = the hole, `high` = how high it gets in studs."""
        t, T = self.time(at), float(seconds)
        T = min(T, self.seconds - t - 0.05)
        x, y, z = self._spot(where)
        v = math.sqrt(2 * 60.0 * high)
        on = [[0, 0], [min(0.12, T * 0.1), 1], [max(0.2, T - 0.25), 1], [T, 0]]
        i = self.smoke(t, T, (x, y, z), "plume", high * 0.36, color="#FFFFFF", shade="#B4CBD8", opacity=0.13, count=round(110 * power), wind=(0.8, 0, 0.3), floor=floor, soaks=0.6, amount=on)
        self._layer(i).update(launch=[0, round(v * 1.05, 2), 0], drag=2.5, rise=round(-high * 0.75, 2), lifeSeconds=1.5, scatter=0.13, spread=0.22, pieceSize=[round(high * 0.05, 2), round(high * 0.36, 2)], swirl=0.5)
        for n, (big, off) in enumerate(((1.0, 0.0), (0.84, 0.37))):  # two of them, one behind the other, never at the same moment
            sheet = self.flipbook("water-main", 2048, 4, 0.8, ["#5E7482", "#A9BCC6", "#E6EFF3", "#FFFFFF"], loop=True, seed=3 + 5 * n, wide=1.0 + 0.3 * n)
            S = high * 1.16 * big
            self.add("card", t, T, (x, y + S * 0.5 - 0.1, z), "hydrant-jet", asset=sheet, faceCamera=True, size=[[0, [S * 0.5, S * 0.15]], [0.45, [S, S], "ease-out"], [round(T - 0.35, 3), [S, S]], [round(T, 3), [S * 0.7, S * 0.1]]], move=[[0, [0, -S * 0.42, 0]], [0.45, [0, 0, 0], "ease-out"], [round(T - 0.35, 3), [0, 0, 0]], [round(T, 3), [0, -S * 0.45, 0]]],
                     play=[[0, off, "linear"], [round(T, 3), round(off + T / 0.8, 3)]], blend="alpha", lit=0.5, brightness=1.15, opacity=0.95 if not n else 0.7, zOffset=-0.5 * n, importance=9 - n)
        water = ["#FFFFFF", "#E3EEF3", "#B9CDD8"]
        for n, (rate, fast, wide, size, out) in enumerate(((150, (0.86, 1.02), 3.5, 0.17, 0.0), (140, (0.62, 0.95), 10, 0.12, 0.0), (120, (0.35, 0.8), 24, 0.08, 0.0))):
            fall = 2 * v * fast[1] / 60.0
            self.add("stream", t, T, (x, y, z), "hydrant-water", asset=self.streak_art, rate=round(rate * power), lifetimeSeconds=[round(fall * 0.8, 2), round(fall * 1.05, 2)], speed=[round(v * fast[0], 1), round(v * fast[1], 1)], spreadDegrees=[wide, wide], acceleration=[2.0, -60, 0.8], drag=0.12, size=[[0, size * 0.8], [0.4, size], [1, size * 1.2]], squash=round(2.6 - 0.6 * n, 2),
                     orientation="VelocityParallel", color=water[n], brightness=1.0, lightEmission=0, lightInfluence=1, space="world", opacity=[[0, 0.75], [0.7, 0.6], [1, 0]], emitter={"shape": "Sphere", "size": [0.3, 0.1, 0.3]}, importance=8 - n)
        # it comes down: a crown of small drops off the road, spray over the ground, a dark wet place that grows
        wide = high * 0.55
        self.add("stream", t + 0.7, max(0.2, T - 0.5), (x, floor + 0.1, z), "hydrant-drops", asset=self.streak_art, rate=round(260 * power), lifetimeSeconds=[0.16, 0.34], speed=[5, 13], spreadDegrees=[38, 38], acceleration=[0, -60, 0], drag=0.5, size=[[0, 0.07], [1, 0.03]], squash=1.4, orientation="VelocityParallel", color="#EAF3F7",
                 lightEmission=0, lightInfluence=1, space="world", opacity=[[0, 0.8], [1, 0]], emitter={"shape": "Box", "size": [round(wide * 1.6, 2), 0.1, round(wide * 1.6, 2)]}, importance=6)
        i = self.smoke(t + 0.8, max(0.3, T - 0.8), (x, floor + 0.4, z), "dust", high * 0.42, color="#FFFFFF", shade="#C6DAE6", opacity=0.085, count=70, wind=(1.8, 0, 0.6), floor=floor, soaks=0.22)
        self._layer(i).update(launch=[0, 1.2, 0], scatter=2.0, spread=round(wide * 0.8, 2))
        stay = self.seconds - t - 0.45
        if stay > 0.4:
            grows = min(stay, T + 0.5)
            for k, (dx, dz, turn) in enumerate(((0, 0, 20), (0.35, 0.25, 130), (-0.3, 0.35, 250))):
                self.add("card", t + 0.4 + 0.2 * k, stay - 0.2 * k, (x + dx * wide, floor + 0.045 + 0.006 * k, z + dz * wide), "puddle", asset=self.paint("puddle", 1024, ["#000000", "#10161C", "#26323C", "#8FA6B4"], seed=3 + k), size=[[0, [wide * 0.5] * 2, "ease-out"], [round(grows, 3), [round(wide * 3.4, 2)] * 2], [round(max(grows + 0.01, stay - 0.2 * k), 3), [round(wide * 3.5, 2)] * 2]],
                         opacity=[[0, 0], [0.5, 0.75], [round(stay - 0.2 * k, 3), 0.75]], rotation=[0, turn, 0], blend="alpha", lit=0.6, importance=5)
        self.shake(t, 0.35, 0.3)

    def _layer(self, id) -> dict:
        return next(q for q in self.layers if q["id"] == id)

    def rotor_wash(self, at, seconds, where, size=34.0, color="#B5A58C", power=1.0, floor=0.0, bits=True) -> None:
        """THE WIND UNDER A HELICOPTER (a jet that lands, a drone, a portal that opens): dust is pushed out over the ground on all sides, rolls up at the edge and is torn on; grit, leaves and paper race along the road. `where` = the spot under the rotor, it may be a moving place; `size` = how wide it blows. Call it again higher up with less `power` as it comes down."""
        t, T = self.time(at), min(float(seconds), self.seconds - self.time(at) - 0.05)
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        r = stream(self.seed + len(self.layers), "rotor")
        n, R = 9, size * 0.20
        on = [[0, 0], [min(0.9, T * 0.35), 1], [max(T * 0.6, T - 0.8), 1], [T, 0]]
        for i in range(n):
            a = 2 * math.pi * i / n + float(r.uniform(-0.12, 0.12))
            out = (math.cos(a), 0.06, math.sin(a))
            spot = (w["binding"], (round(o[0] + out[0] * R, 3), round(floor + 0.5 if w["binding"] in ("root", "ground") else o[1] + 0.5, 3), round(o[2] + out[2] * R, 3)))
            k = self.smoke(t, T, spot, "dust", size * 0.30, color=color, opacity=round(min(0.7, 0.42 * power), 3), count=60, floor=floor, soaks=0.4, amount=on, way=out, rise=1.0)
            self._layer(k).update(launch=[round(out[0] * size * 1.25 * power, 2), 1.4, round(out[2] * size * 1.25 * power, 2)], drag=1.5, lifeSeconds=round(float(r.uniform(1.5, 2.1)), 2), pieceSize=[round(size * 0.05, 2), round(size * 0.24, 2)], scatter=0.5, spread=round(size * 0.05, 2), swirl=round(size * 0.045, 2))
        if bits:
            for hue, rate, big, squash in (("#6E604A", 90, 0.07, 2.6), ("#D8D2C4", 9, 0.26, 1.3), ("#7A6A2C", 16, 0.20, 1.2)):  # grit, paper, leaves
                self.add("stream", t + 0.2, T - 0.2, (w["binding"], (o[0], (floor if w["binding"] in ("root", "ground") else o[1]) + 0.3, o[2])), "blown-bits", asset=self.fleck_art, rate=round(rate * power), lifetimeSeconds=[0.7, 1.5], speed=[round(size * 0.7), round(size * 1.7)], spreadDegrees=[5, 180], rotation=[0, 0, -90], acceleration=[0, 3, 0], drag=0.8, size=big, squash=squash,
                         orientation="VelocityParallel", color=hue, lightEmission=0, lightInfluence=1, space="world", opacity=[[0, 0], [0.15, 0.9], [0.8, 0.9], [1, 0]], importance=4)

    def nitro(self, at, seconds, car, color="#4E8DFF", power=1.0, long=5.0) -> None:
        """NITRO: a hard blue-white flame stands out of every exhaust, flickers, turns orange where it tears, lights the road behind the car; a kick of the camera as it opens. `car` = what `s.car` or `s.stand_in_car` gave, or a list of places (their flames go toward +Z)."""
        from .kit import mix
        t, T = self.time(at), min(float(seconds), self.seconds - self.time(at) - 0.02)
        pipes = self._pipes(car)
        for n, (b, (x, y, z)) in enumerate(pipes):
            blue = self.flipbook("jet-flame", 1024, 4, 0.35, [mix(color, "#0A0A30", 0.55), color, mix(color, "#FFFFFF", 0.55), "#FFFFFF"], loop=True, seed=3)
            for k, (sheet, wide, far, glow) in enumerate(((blue, 1.5, 1.0, 2.6), (self.fire_sheet("jet", 3, 0.45), 1.3, 1.25, 0.55))):  # the flame, and the orange it tears into
                L, m = long * far * power, max(4, min(50, int(T / 0.05)))
                beat = [[round(T * i / m, 3), round((1.0 if not k else 0.5) * (0.80 + 0.20 * math.sin(T * i / m * 71 + n * 2 + k * 1.7)), 3)] for i in range(m)] + [[round(T, 3), 0]]
                self.add("card", t, T, (b, (x, y, round(z + L * (0.48 if not k else 0.75), 3))), "nitro", asset=sheet, axial=True, rotation=[0, -90, 0], size=[[0, [L * 0.4, 0.5 * wide]], [min(0.08, T * 0.2), [L * 1.25, 1.25 * wide], "expo-out"], [min(0.25, T * 0.5), [L, wide]], [T, [L * 0.85, wide * 0.8]]], brightness=round(glow * power, 2),
                         blend="additive", opacity=beat, play=[[0, 0.13 * n, "linear"], [T, round(0.13 * n + T / 0.35, 3)]], importance=9 - k)
            self.glow(t, T, (b, (x, y, z + 0.6)), 3.0, mix(color, "#FFFFFF", 0.35), 1.6 * power, 0.6)
        b, (x, y, z) = pipes[0]
        self.light(t, T, (b, (0, y + 0.8, z + long * 0.5)), 3, 26, mix(color, "#FFFFFF", 0.25), [[0, 5 * power], [0.1, 3.2 * power], [T * 0.9, 2.8 * power], [T, 0]])
        self.shake(t, 0.5 * power, 0.3)

    def backfire(self, at, car, shots=3, every=0.16, power=1.4) -> None:
        """BACKFIRES: burning petrol bangs out of the exhaust when somebody lifts off the gas or changes gear: every bang another flame, a spark or two, a puff of black."""
        t0, r = self.time(at), stream(self.seed + len(self.layers), "backfire")
        pipes = self._pipes(car)
        for i in range(int(shots)):
            t = t0 + every * i * float(r.uniform(0.8, 1.25))
            b, (x, y, z) = pipes[i % len(pipes)]
            k = power * float(r.uniform(0.7, 1.15))
            sheet = self.flipbook("gun-gas", 512, 2, 0.1, "ember", seed=5 + i % 3, kind=float(i % 2), prongs=0.0)
            self._jet(t, (b, (x, y, z)), sheet, i % 2, 3.4 * k, (0.0, 0.05, 1.0), r)
            self.glow(t, 0.08, (b, (x, y, z + 1.2)), 4.5 * k, "#FF9A48", 1.4, 0.7)
            self.light(t, 0.09, (b, (x, y + 0.6, z + 2)), 3, 20, "#FFA050", [[0, 5.0 * k], [0.04, 3.0 * k], [0.09, 0]])
            self.hot_sparks(t, (b, (x, y, z + 0.4)), round(9 * k), (14, 40), (0.12, 0.4), 0.07, ["#FFF0C0", "#FFA040"], 40, (0, 0.1, 1), (16, 16), 2.0, 3.0)
            self.smoke(t + 0.02, 0.05, (b, (x, y, z + 0.6)), "gun", 1.7 * k, color="#5A5654", opacity=0.12, count=26, way=(0, 0.1, 1))

    def _pipes(self, car) -> list:
        places = car["exhaust"] if isinstance(car, dict) else list(car) if isinstance(car, list) else [car]
        out = []
        for p in places:
            w = p if isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], str) else (car["binding"], p) if isinstance(car, dict) else None
            w = self._where(w if w is not None else p)
            out.append((w["binding"], tuple(float(v) for v in w.get("offset", (0, 0, 0)))))
        return out

    def police_lights(self, at, seconds, car, colors=("#FF1E1E", "#2450FF"), power=1.0, rate=2.2, reach=52, bar=True) -> list[dict]:
        """POLICE LIGHTS on a roof: red and blue strobes that take turns with their double blink, glare in the lens, colour that sweeps over the road and the house fronts. Gives back the lamps: hand them to `s.smoke(lamps=...)` and `s.fog(lamps=...)` and the air flashes with them. `bar=False` when the model has its own light bar."""
        t, T = self.time(at), min(float(seconds), self.seconds - self.time(at) - 0.02)
        W, H, L = car.get("size", (6.0, 4.6, 16.0)) if isinstance(car, dict) else (6.0, 4.6, 16.0)
        name = car["binding"] if isinstance(car, dict) else car
        top, out = H + 0.22, []
        if bar:
            self.prop(at=(0, H + 0.08, 0.02 * L), scale=(W * 0.62, 0.22, 0.9), color="#16181C", material="Metal", binding=name)
        beat = 1.0 / rate
        blink = ((0.0, 0), (0.02, 1), (0.08, 1), (0.10, 0.05), (0.14, 0.05), (0.16, 1), (0.21, 1), (0.25, 0))  # two short ones, then it is the other side's turn
        for side, hue in zip((-1, 1), colors):
            late = 0 if side < 0 else beat / 2

            def keys(shape, start, length, step):
                out = [[0, 0]]
                for i in range(int(length / step) + 1):
                    out += [[round(i * step + late + q, 3), v] for q, v in shape if out[-1][0] + 0.004 < i * step + late + q < length - 0.01]
                return [*out, [round(length, 3), 0]]
            spot = (name, (round(side * W * 0.18, 3), top, round(0.02 * L, 3)))
            if bar:
                self.prop(at=(side * W * 0.18, top, 0.02 * L), scale=(W * 0.24, 0.30, 0.7), color=hue, material="Glass", binding=name)
            for n in range(math.ceil(T / (7 * beat) - 1e-6)):  # a layer holds seven turns
                a = n * 7 * beat
                D = min(7 * beat, T - a)
                if D < 0.1:
                    break
                k = keys(blink, a, D, beat)
                own = 1.5 if int(hue[1:3], 16) > int(hue[5:7], 16) else 1.0  # red is easily lost beside blue and under warm street lamps
                times = lambda f: [[q, round(v * f * own, 3)] for q, v in k]
                self.add("card", t + a, D, spot, "police-glare", asset=self.glow_art, faceCamera=True, size=[5.2, 5.2], opacity=[[q, round(v * 0.95, 3)] for q, v in k], color=hue, brightness=2.6 * power, importance=8)
                self.add("card", t + a, D, spot, "police-core", asset=self.glow_art, faceCamera=True, size=[1.7, 1.3], opacity=k, color="#FFFFFF", brightness=2.6 * power, importance=7)
                self.add("light", t + a, D, (name, (round(side * W * 0.55, 3), top + 1.6, 0)), "police-light", color=hue, range=min(60, reach), brightness=times(4.2 * power), importance=8)
            slow = keys(((0.0, 0), (0.03, 1), (0.20, 1), (0.25, 0)), 0, T, beat * max(1, math.ceil(T / beat / 14)))
            out.append(self.lamp(spot, (side, 0.05, 0), None, hue, [[q, round(v * 2.6 * power, 2)] for q, v in slow], reach, 170))
        return out

    def scrape(self, at, seconds, where, way=(0, 0.25, 1), power=1.0, floor=0.0) -> None:
        """METAL OVER ASPHALT: a car without its tyre, a crash along a wall, a blade dragged behind: a dense fan of sparks that jump and bounce, white at the root and orange at the tips, a flickering light, a little smoke. `where` = the spot that scrapes, best on what moves; `way` = where the sparks go, away from the drive."""
        t, T = self.time(at), min(float(seconds), self.seconds - self.time(at) - 0.02)
        L = math.dist(way, (0, 0, 0)) or 1.0
        d = [v / L for v in way]
        turn = [round(math.degrees(math.acos(max(-1, min(1, d[1])))), 2), round(math.degrees(math.atan2(d[0], d[2])), 2), 0]
        r = stream(self.seed + len(self.layers), "scrape")
        beat = [[round(T * i / 14, 3), round(float(r.uniform(0.45, 1.0)) if 0 < i < 14 else 0.4, 3)] for i in range(15)]
        for rate, fast, life, size, spread, hue in ((390, (30, 85), (0.10, 0.45), 0.075, 13, [[0, "#FFFFFF"], [0.25, "#FFE0A0"], [0.7, "#FF9A30"], [1, "#C8400C"]]), (170, (16, 60), (0.35, 1.0), 0.055, 26, [[0, "#FFF0C8"], [0.4, "#FFAA40"], [1, "#B8360A"]])):
            self.add("stream", t, T, where, "scrape-sparks", asset=self._spark_art, rate=round(rate * power), lifetimeSeconds=list(life), speed=list(fast), spreadDegrees=[spread, spread], rotation=turn, acceleration=[0, -46, 0], drag=1.1, size=[[0, size * 16], [1, size * 5]], squash=0.4, orientation="VelocityParallel", color=hue, brightness=3.6, lightEmission=1, lightInfluence=0, space="world", importance=8)
        self.add("card", t, T, where, "scrape-glow", asset=self.glow_art, faceCamera=True, size=[2.6, 2.0], opacity=beat, color="#FFC070", brightness=1.8 * power, importance=6)
        self.add("light", t, T, where, "scrape-light", color="#FFA850", range=18, brightness=[[q, round(v * 3.4 * power, 2)] for q, v in beat], importance=7)
        self.smoke(t, T, where, "dust", 2.6, color="#A9A49C", opacity=0.10, count=40, floor=floor, soaks=0.5)

    def money(self, at, where, count=60, power=1.0, floor=0.0, color="#5E8A5C", life=None) -> None:
        """BANK NOTES IN THE AIR: a till, a bag or a cash machine bursts, they shoot up, brake at once, turn over and sail down, and lie there."""
        from .sculpt import Model
        from .kit import mix
        m, bow = Model(3), lambda x, z: 0.10 * x * x + 0.05 * x * z  # paper is never quite flat

        def print_(part, tint, x0, x1, z0, z1, off):
            for side in (1, -1):
                m.part(part, tint).sheet([[(x, bow(x, z) + side * off, z) for x in np.linspace(x0, x1, 5)] for z in (z0, z1)])
        print_("paper", mix(color, "#F2F0DC", 0.72), -0.62, 0.62, -0.27, 0.27, 0.0)
        print_("print", color, -0.56, 0.56, -0.215, 0.215, 0.006)
        print_("field", mix(color, "#F2F0DC", 0.5), -0.17, 0.17, -0.18, 0.18, 0.012)
        print_("face", mix(color, "#12301C", 0.6), -0.08, 0.08, -0.13, 0.13, 0.018)
        for k in (-1, 1):
            print_("mark", mix(color, "#F2F0DC", 0.7), 0.40 * k - 0.07, 0.40 * k + 0.07, -0.08, 0.08, 0.012)
        note, *more = self.small(m)
        below = self._spot(where)[1]
        kinds = (((18, 42), 34), ((8, 26), 60))
        left = round(max(0.6, self.seconds - self.time(at) - 0.03), 3)
        parts = max(2, math.ceil(count / 80))  # one layer holds 80
        for n in range(parts):
            fast, wide = kinds[n % 2]
            self.add("debris", at, None, where, "bank-notes", asset=note, variants=more, **self.small_look(m), count=max(1, count // parts), sizeRange=[0.85, 1.0], originRadius=0.5, speed=[fast[0] * power, fast[1] * power], spreadDegrees=wide - 3 * (n // 2), direction=[0, 1, 0], outward=0.4, gravity=14, drag=2.6, floor=round(floor - below + 0.03, 3), spin=[160, 520], lifetimeSeconds=list(life or (0.97 * left, left)), fadeFraction=0.05, importance=7 - n % 2)
