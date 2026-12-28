"""Petrol: a line of it that burns along the ground, fire under pressure out of a pipe, and a whole petrol station that goes up pump by pump until its roof comes down. The station built here is Flame's own, for the preview and the film; in the game the buyer's own stands
in its place and the same is done to a copy of it (`VFX/Wreck.luau`)."""
from __future__ import annotations

import math

import numpy as np

from .rng import stream
from .sculpt import Model
from .wrecks import flies

ROOF, WIDE, DEEP = 15.5, 44.0, 26.0  # studs: the underside of the roof, its width and depth
PILLARS = ((-13.0, 8.0), (13.0, 8.0), (-13.0, -8.0), (13.0, -8.0))
PUMPS = ((-13.0, 2.6), (-13.0, -2.6), (13.0, 2.6), (13.0, -2.6))
SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def _digits(m, text, x, y, z, h):
    """Lit digits out of bars, as a price sign has them."""
    w, b = h * 0.5, h * 0.11
    at = {"a": (0, h / 2, w, b), "d": (0, -h / 2, w, b), "g": (0, 0, w, b), "f": (-w / 2, h / 4, b, h / 2), "b": (w / 2, h / 4, b, h / 2), "e": (-w / 2, -h / 4, b, h / 2), "c": (w / 2, -h / 4, b, h / 2)}
    for i, q in enumerate(text):
        for s in SEGMENTS.get(q, ""):
            dx, dy, sx, sy = at[s]
            m.box((sx, sy, 0.06), (x + i * w * 1.7 + dx, y + dy, z))


def pump(color: str) -> Model:
    """A petrol pump, 7 studs high, a hose and a screen on both sides (+X and -X)."""
    m = Model(7)
    m.part("foot", "#55575B").box((2.5, 0.35, 3.7), (0, 0.17, 0))
    m.part("body", "#D9DADC").box((1.9, 4.3, 3.2), (0, 2.5, 0)).box((1.5, 0.5, 2.9), (0, 4.9, 0))
    m.part("paint", color).box((1.98, 1.15, 3.28), (0, 1.15, 0)).box((2.1, 1.35, 3.4), (0, 5.8, 0))
    m.part("trim", "#8E9196").box((2.0, 0.09, 3.3), (0, 1.80, 0)).box((2.0, 0.09, 3.3), (0, 4.62, 0)).box((2.16, 0.10, 3.46), (0, 6.5, 0))
    m.part("dark", "#15171A")
    for x in (-1, 1):
        m.box((0.06, 1.15, 1.5), (x * 0.97, 3.85, 0.55)).box((0.06, 1.9, 0.62), (x * 0.97, 3.1, -1.05))
        m.box((0.42, 0.75, 0.22), (x * 1.08, 3.2, -1.05)).box((0.55, 0.16, 0.16), (x * 1.2, 2.85, -1.05))
        m.tube([(x * 1.15, 2.8, -1.05), (x * 1.45, 1.5, -0.9), (x * 1.6, 0.75, -0.2), (x * 1.5, 1.3, 0.8), (x * 1.2, 3.0, 1.45), (x * 0.95, 4.7, 1.5)], 0.09, 8)
    m.part("glow-screen", "#BFE3D6")
    for x in (-1, 1):
        m.box((0.05, 0.42, 1.15), (x * 1.0, 4.12, 0.55)).box((0.05, 0.28, 1.15), (x * 1.0, 3.6, 0.55))
    return m


def roof(color: str) -> Model:
    """The roof over the pumps: a flat box with a painted edge. Its underside at y = 0."""
    m = Model(8)
    m.part("deck", "#E3E3E1").box((WIDE - 0.4, 0.5, DEEP - 0.4), (0, 0.25, 0))
    m.part("top", "#6E6F71").box((WIDE - 1.0, 0.3, DEEP - 1.0), (0, 2.1, 0))
    m.part("edge", "#F0F0EE")
    for z in (-1, 1):
        m.box((WIDE, 2.6, 0.4), (0, 1.3, z * DEEP / 2))
    for x in (-1, 1):
        m.box((0.4, 2.6, DEEP), (x * WIDE / 2, 1.3, 0))
    m.part("band", color)
    for z in (-1, 1):
        m.box((WIDE + 0.1, 1.05, 0.5), (0, 0.95, z * DEEP / 2))
    for x in (-1, 1):
        m.box((0.5, 1.05, DEEP + 0.1), (x * WIDE / 2, 0.95, 0))
    m.part("seams", "#B9BABB")
    for i in range(1, 10):
        m.box((0.06, 0.03, DEEP - 1), (-WIDE / 2 + i * WIDE / 10, -0.01, 0))
    m.part("frame", "#A9ABAE")
    for x in (-13, -4.4, 4.4, 13):
        for z in (-6, 6):
            m.box((3.4, 0.12, 1.7), (x, -0.05, z))
    m.part("glow-lamps", "#FFF6E0")
    for x in (-13, -4.4, 4.4, 13):
        for z in (-6, 6):
            m.box((3.0, 0.08, 1.3), (x, -0.12, z))
    return m


def price_sign(color: str) -> Model:
    m = Model(9)
    m.part("post", "#7C7E82").box((0.7, 22, 0.7), (-2.6, 11, 0)).box((0.7, 22, 0.7), (2.6, 11, 0))
    m.part("board", "#1D1F23").box((8.4, 11.6, 1.1), (0, 18.4, 0))
    m.part("rim", "#D8D9DA").box((8.8, 0.4, 1.4), (0, 24.3, 0)).box((8.8, 0.4, 1.4), (0, 12.5, 0)).box((0.4, 12, 1.4), (-4.3, 18.4, 0)).box((0.4, 12, 1.4), (4.3, 18.4, 0))
    m.part("paint", color)
    for z in (-0.6, 0.6):
        m.box((8.2, 3.2, 0.1), (0, 22.4, z))
    m.part("mark", "#FFFFFF")
    for z in (-0.68, 0.68):
        for k in range(3):
            m.box((4.6 - k * 1.2, 0.42, 0.06), (0, 21.7 + k * 0.75, z))
    m.part("glow-digits", "#FFB84A")
    for k, text in enumerate(("389", "419", "455")):
        _digits(m, text, -1.2, 19.4 - k * 2.4, 0.62, 1.5)
    return m


class Station:
    """Mixed into `flame.kit.Scene`."""

    def stand_in_station(self, where=(0, 0, 0), color="#B8322A", when="golden", place=True) -> dict:
        """A PETROL STATION TO JUDGE THE EFFECT ON when they gave no model: a roof with lamps on four pillars, four pumps, a price sign and a shop with large windows, its front toward +Z, 44 studs wide. `place` = also a city around it with the road in front (`when` as in `s.street`).
        Gives back what `s.station_explodes` needs: {"roof", "pillars", "pumps", "windows", "tank", "high"}; with their own station write that yourself out of the places of its parts."""
        x, y, z = (float(v) for v in where)
        stands = lambda name, at, label: self.point(name, (round(x + at[0], 3), round(y + at[1], 3), round(z + at[2], 3)), kind="prop", label=label)
        if place:
            self._place = True
            self.world(f"city-{when}", floor={"kind": "asphalt", "tile": 0, "y": 0.0})
            r = stream(self.seed, "station-place")
            for i in range(9):  # houses far behind and on both sides, nothing over the station itself
                w, h = float(r.uniform(28, 44)), float(r.choice([24, 30, 38, 54]))
                self.prop(at=(x - 150 + i * 37, h / 2, z - 92 - float(r.uniform(0, 14))), scale=(w, h, 30), color=str(r.choice(["#D8CDBB", "#CFB9AC", "#A9BDB8", "#DCD0B0", "#C7D0D2"])), material="Facade")
            self.prop(at=(x, 0.15, z - 18), scale=(92, 0.3, 74), color="#9B9892", material="Concrete")
            for q in (-1, 1):
                self.prop(at=(x + q * 46.4, 0.4, z - 18), scale=(0.8, 0.9, 74), color="#B0ADA6", material="Concrete")
            self.prop(at=(x, 0.03, z + 41.5), scale=(420, 0.05, 0.5), color="#D8B24A", material="Concrete")
        # the shop
        self.prop(at=(x, 6.4, z - 37), scale=(48, 12.8, 14), color="#D9D6CE", material="Concrete")
        self.prop(at=(x, 12.2, z - 29.8), scale=(48.6, 1.9, 1.0), color=color, material="SmoothPlastic")
        self.prop(at=(x, 0.7, z - 29.9), scale=(48.2, 1.4, 0.5), color="#5E6064", material="Concrete")
        for i in range(6):
            self.prop(at=(x - 18.5 + i * 7.4, 6.0, z - 29.94), scale=(6.6, 8.6, 0.1), color="#E9D9B4" if when != "day" else "#5E6C70", **({"glow": 0.8} if when != "day" else {}), material="SmoothPlastic")
            for k in range(3):  # shelves behind the glass
                self.prop(at=(x - 18.5 + i * 7.4, 3.0 + k * 1.9, z - 29.86), scale=(5.9, 1.0, 0.06), color=["#7A5A44", "#4E6470", "#8C7B4A", "#6B3F3A"][(i + k) % 4], material="SmoothPlastic")
        glass = stands("shop-glass", (0, 0, -29.6), "The windows of the shop")
        m = Model(10)
        m.part("bars", "#3A3C40")
        for i in range(7):
            m.box((0.22, 8.8, 0.25), (-22.2 + i * 7.4, 6.0, 0))
        self.prop(self.sculpt("stand-in-shop-bars", m), color=None, binding=glass, material="Metal")
        # the roof, its pillars, the pumps
        top = stands("station-roof", (0, ROOF, 0), "The roof of the station")
        self.prop(self.sculpt("stand-in-station-roof", roof(color)), color=None, binding=top, material="Metal")
        posts = []
        for i, (px, pz) in enumerate(PILLARS):
            n = stands(f"station-pillar-{i + 1}", (px, 0, pz), "A pillar of the roof")
            self.prop(at=(0, ROOF / 2, 0), scale=(1.15, ROOF, 1.15), color="#E6E6E3", material="Metal", binding=n)
            posts.append(n)
        for px in (-13, 13):
            self.prop(at=(x + px, 0.45, z), scale=(3.6, 0.6, 21), color="#BDB9B0", material="Concrete")
        pumps, art = [], self.sculpt("stand-in-pump", pump(color))
        for i, (px, pz) in enumerate(PUMPS):
            n = stands(f"pump-{i + 1}", (px, 0.72, pz), "A petrol pump")
            self.prop(art, color=None, binding=n, material="SmoothPlastic")
            pumps.append(n)
        self.prop(self.sculpt("stand-in-price-sign", price_sign(color)), at=(x - 33, 0.3, z + 13), turn=(0, 14, 0), color=None, material="Metal")
        return {"roof": top, "pillars": posts, "pumps": pumps, "windows": glass, "tank": (x, y, z + 2.0), "high": ROOF, "size": (WIDE, DEEP)}

    def fire_run(self, at, path, seconds=1.0, stays=3.0, wide=2.6, light=1.0, seed=1) -> float:
        """SPILT PETROL BURNS ALONG THE GROUND: low flames run along `path` = [(x, y, z), ...] in `seconds` and burn on behind for `stays`: a trail to a barrel, a car that leaks, from pump to pump. Gives back the moment it arrives."""
        t, T = self.time(at), float(seconds)
        P = np.array(path, float)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        total, r = float(L[-1]), stream(self.seed + seed, "fire-run")
        n = int(min(24, max(3, round(total / (wide * 0.45)))))
        spot = lambda d: np.array([np.interp(d, L, P[:, k]) for k in range(3)])
        for i in range(n):
            d = total * i / (n - 1)
            a = t + T * (i / (n - 1)) ** 0.85
            life = min(stays * float(r.uniform(0.75, 1.1)), self.seconds - a - 0.03)
            if life < 0.25:
                continue
            H, p = wide * float(r.choice([0.55, 0.7, 0.8, 1.25], p=[0.3, 0.3, 0.25, 0.15])), spot(d) + (float(r.uniform(-0.38, 0.38)) * wide, 0, float(r.uniform(-0.38, 0.38)) * wide)
            q, loops = float(r.random()), life / float(r.uniform(0.7, 0.95))
            self.add("card", a, life, tuple(round(float(v), 3) for v in p + (0, H * 0.40, 0)), "run-flame", asset=self.fire_sheet("flame", 3 + i % 2, 1.0), faceCamera=True, blend="alpha", play=[[0, round(1.001 + q, 3), "linear"], [life, round(1.001 + q + loops, 3)]], size=[[0, [wide * 0.5, H * 0.2]], [0.10, [wide * 2.7, H * 1.2], "ease-out"], [0.3, [wide * 2.6, H]], [life * 0.6, [wide * 2.9, H * 0.8]], [life, [wide * 2.4, H * 0.3]]],
                     opacity=[[0, 0], [0.05, 1], [life * 0.8, 1], [life, 0]], brightness=1.6, importance=5)
        head = self.point(self._name("run-head"), tuple(float(v) for v in P[0]))
        way = [(round(T * q, 3), tuple(round(float(v), 3) for v in spot(total * q ** (1 / 0.85)) - P[0]), "linear") for q in np.linspace(0, 1, 9)]
        self.move(head, t, way)
        self.skid(t, T, head, wide=wide * 0.8, stay=stays)  # the wet dark line it burns on
        self.add("light", t, min(T + stays, self.seconds - t - 0.02), (head, (0, 1.5, 0)), "run-light", color="#FF9A45", range=round(10 + 5 * wide, 1), brightness=self._flicker(min(T + stays, self.seconds - t - 0.02), 1.7 * light, r), importance=5)
        self.add("stream", t, T, (head, (0, 0.3, 0)), "run-sparks", asset=self._spark_art, rate=70, lifetimeSeconds=[0.15, 0.45], speed=[4, 14], spreadDegrees=[70, 70], acceleration=[0, 6, 0], drag=1.4, size=[[0, 0.7], [1, 0.1]], squash=0.4, orientation="VelocityParallel", color=[[0, "#FFF0C8"], [1, "#FF7A22"]], brightness=3.0, lightEmission=1, lightInfluence=0, space="world", importance=4)
        return round(t + T, 3)

    def fire_jet(self, at, seconds, where, high=16.0, wide=None, lean=0.0, smoke=0.6, light=1.0, seed=1) -> None:
        """FIRE UNDER PRESSURE: a roaring tongue that stands straight up out of a broken pipe, a torn pump, a manhole, a gas main. `high` in studs, `lean` in degrees to the right of the picture. It comes with a jerk, trembles and dies down at the end."""
        t = self.time(at)
        T, W, r = min(float(seconds), self.seconds - t - 0.03), float(wide or high * 0.5), stream(self.seed + seed, "fire-jet")
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        for i, (k, broad, dx) in enumerate(((1.0, 1.0, 0.0), (0.78, 0.80, 0.10), (0.62, 0.72, -0.12), (0.40, 0.5, 0.02))):
            q, size = float(r.random()), [[0, [W * 0.3, high * 0.12], "expo-out"], [0.12, [W * broad, high * 1.15 * k]]]
            size += [[round(0.12 + (T * 0.85 - 0.12) * m, 3), [round(W * broad * float(r.uniform(0.86, 1.12)), 3), round(high * k * float(r.uniform(0.82, 1.08)), 3)], "ease-in-out"] for m in np.linspace(0.1, 1, max(3, min(14, int(T * 6))))]
            size.append([T, [W * 0.4, high * 0.12]])
            tilt = math.tan(math.radians(lean))
            rise = [[a[0], [round(a[1][1] * 0.46 * tilt, 3), round(a[1][1] * 0.46, 3), 0], *a[2:]] for a in size]
            self.add("card", t, T, (w["binding"], (round(o[0] + dx * W, 3), o[1], o[2])), "fire-jet", asset=self.fire_sheet("flame", 3 + i % 2, 1.0), faceCamera=True, blend="alpha" if i < 3 else "additive", play=[[0, round(1.001 + q, 3), "linear"], [T, round(1.001 + q + T / (0.42 + 0.05 * i), 3)]],
                     size=size, move=rise, opacity=[[0, 0], [0.03, 1], [T * 0.92, 1], [T, 0]], brightness=(1.75, 1.9, 2.0, 1.2)[i], zOffset=round(0.05 * high * i, 2), importance=8 - i)
        self.add("light", t, T, (w["binding"], (o[0], o[1] + high * 0.5, o[2])), "jet-light", color="#FFA04E", range=round(min(60, 18 + high * 1.8), 1), brightness=self._flicker(T, 2.6 * light, r), importance=6)
        if smoke > 0:
            self.smoke(t + 0.15, max(0.3, T - 0.2), (w["binding"], (o[0], o[1] + high * 0.8, o[2])), "soot", W * 1.6, color="#1D1A19", shade="#050505", opacity=round(min(0.95, 0.8 * smoke), 3), count=90, wind=(0.6, 0, 0))

    def station_explodes(self, at, station, power=1.0, every=0.85, floor=0.0, first=0, seed=1) -> dict:
        """A PETROL STATION GOES UP: one pump bursts, burning petrol runs over the ground to the next, that one goes, the flames stand out of the torn pipes, then the tank under it all: the ground opens in a ball of fire as wide as the roof, the roof is thrown up, breaks its front pillars and comes down on its edge,
        the windows of the shop burst, and it burns on under a black column. `station` = what `s.stand_in_station()` gave, or of their own: {"pumps": [places], "roof": place, "pillars": [places], "windows": place, "tank": (x, y, z)}; only "pumps" is needed. `every` = seconds from pump to pump.
        Gives back {"pumps": [moments], "tank": the large one, "down": the moment the roof strikes}."""
        t, k, r = self.time(at), float(power) ** 0.5, stream(self.seed + seed, "station")
        pumps = list(station["pumps"])
        pumps = pumps[first:] + pumps[:first]
        spots = [np.array(self._place_at(p, t), float) for p in pumps]
        moments, now = [], t
        some = min(len(pumps), 3)
        for i in range(some):
            x, y, z = spots[i]
            moments.append(round(now, 3))
            S = (11.0 if i == 0 else 13.5) * k
            self.real_explosion(now, (x, floor + 2.6, z), S, "fuel", 0.9 * power, floor=floor, smoke=0.55, fires=0, scorch=i == 0, dust=0.4)
            self._thrown_pump(now, pumps[i], spots[i], floor, i, k)
            if i + 1 < some:
                b = spots[i + 1]
                mid = (np.array([x, floor, z]) + (b[0], floor, b[2])) / 2 + (0, 0, 2.2 + float(r.uniform(0, 2)))
                near = float(np.linalg.norm(b - spots[i])) < 8
                wait = every * (0.55 if near else 1.0)
                self.fire_run(now + 0.10, [(x, floor, z + 1.2), tuple(mid), (b[0], floor, b[2] + 1.0)], wait - 0.12, 2.6, 2.2, seed=i)
                now += wait
        big = round(now + every * 1.15, 3)
        for i in range(some):
            x, y, z = spots[i]
            self.fire_jet(moments[i] + 0.12, big - moments[i] - 0.05 if i else big - moments[i], (x, floor + 0.5, z), 9.5 + 3 * i, smoke=0.35, light=0.6, seed=i)
        # the ground trembles before it opens
        tank = station.get("tank") or tuple(np.mean(spots, 0) * (1, 0, 1) + (0, floor, 0))
        self.shake(big - 0.42, 0.35, 0.4)
        self.smoke(big - 0.40, 0.4, (tank[0], floor + 0.1, tank[2]), "dust", 7.0, color="#8A8178", opacity=0.35, count=40)
        for p in pumps[some:]:
            self._thrown_pump(big + 0.04, p, np.array(self._place_at(p, t), float), floor, 3, k)
        self.real_explosion(big, (tank[0], floor + 4.0, tank[2]), 40.0 * k, "fuel", 1.45 * power, floor=floor, fires=2, debris=["#1E1D1D", "#5A544E", "#8A857D"])
        self.light(big, 1.5, (tank[0], floor + 6.0, tank[2] + 3.0), 6, 60, "#FFB066", [[0, 6.0], [0.10, 5.0], [0.6, 2.6], [1.1, 0.8], [1.5, 0]])  # under the roof: its underside is lit until it falls
        out = {"pumps": moments, "tank": big, "down": None}
        if station.get("windows"):
            glass = station["windows"]
            gx, gy, gz = self._place_at(glass, t)
            self.debris(big + 0.07, (gx, gy + 6, gz + 0.6), 80, size=(0.12, 0.5), speed=(10, 34), up=0.3, colors=["#CFE4E6", "#9FC0C4", "#E8F2F0"], material="ClearGlass", kind="plate", gravity=80, life=(2.6, 4.2), radius=14, floor=floor)
            self.wreck(big + 0.05, glass, burnt=[[0, 0], [0.4, 0.7], [2, 0.95]], heat=0, dent=0.5)
        if station.get("roof"):
            out["down"] = self._roof_falls(big, station, floor, k)
        # what goes on burning: the pumps' stumps, the ground over the tank
        stay = self.seconds - big - 0.9
        if stay > 0.5:
            for i, (dx, dz, wide, smoke) in enumerate(((-6.0, 3.0, 9.0, 1.0), (8.5, 6.0, 5.0, 0.0), (1.5, -5.0, 6.0, 0.0))):
                self.burning(big + 0.7 + 0.12 * i, stay, (tank[0] + dx, floor, tank[2] + dz), wide * k, smoke=smoke, light=1.2 if not i else 0.0, high=1.05, seed=seed + i, wind=(2.4, 0, 0.4))
            for i in range(some):
                self.fire_jet(big + 0.5, stay, (spots[i][0], floor + 0.4, spots[i][2]), 6.5 + 1.5 * i, smoke=0.0, light=0.0, seed=7 + i)
        return out

    def _thrown_pump(self, t, place, spot, floor, i, k) -> None:
        way, turn = flies(((-1.0, 0, -1.7), (1.0, 6.6, 1.7)), np.array([(-7, 9, 5, -8)[i % 4], (26, 20, 24, 30)[i % 4], (9, 13, -7, 6)[i % 4]]) * k, ((1, 0, 1), (-1, 0, 1), (1, 1, 0), (0, 0, -2))[i % 4], floor - float(spot[1]), min(5.0, self.seconds - t - 0.05))
        # `flies` turns a part about its own middle, `wreck` the whole about its place
        from .xform import euler_yxz
        c = np.array([0, 3.3, 0])
        move = [[a, [round(float(v), 3) for v in np.array(b) + c - euler_yxz(e) @ c], "linear"] for (a, b), (_, e) in zip(way, turn)]
        self.wreck(t, place, burnt=[[0, 0.1], [0.1, 0.6], [0.8, 0.95]], heat=[[0, 2.0], [1.5, 2.6], [5, 0.8]], move=move, turn=[[a, [round(float(v), 2) for v in e], "linear"] for a, e in turn], dent=0.9)
        fly = self.point(self._name("pump-smoke"), tuple(float(v) for v in spot + c))
        self.move(fly, t, [(a, tuple(b), "linear") for a, b in way])
        self.smoke(t + 0.03, min(1.6, way[-1][0]), fly, "streak", 2.0, color="#2A2624", opacity=0.3, count=150)

    def _roof_falls(self, big, station, floor, k) -> float:
        """Thrown up by the blast, back down on its two rear pillars, over them on its front edge."""
        from .xform import euler_yxz
        wide, deep = station.get("size", (WIDE, DEEP))
        x, y, z = self._place_at(station["roof"], big)
        H = y - floor
        hinge = np.array([0, 0, -deep * 0.31])
        reach = deep / 2 + deep * 0.31
        lies = math.degrees(math.asin(min(0.95, (H - 0.2) / reach)))
        T = 1.25
        # it is pushed up and leans back, hangs, then its front comes down faster and faster, strikes, springs once
        keys = [(0.0, 0, 0, 0), (0.05, 1.4 * k, -2.5, 0.6), (0.26, 4.2 * k, -6.0, 2.2), (0.46, 4.4 * k, -3.5, 3.4), (0.70, 1.7 * k, 6.0, 4.2)]
        keys += [(0.70 + (T - 0.70) * q, 1.7 * k * (1 - q) ** 2, 6.0 + (lies - 6.0) * q ** 1.9, 4.2 - 1.6 * q) for q in (0.25, 0.5, 0.75, 1.0)]
        keys += [(T + 0.13, 0, lies - 2.6, 2.9), (T + 0.27, 0, lies, 2.6), (T + 0.36, 0, lies - 0.6, 2.6), (T + 0.45, 0, lies, 2.6)]
        move, turn = [], []
        for a, up, pitch, roll in keys:
            R = euler_yxz((pitch, 0, roll))
            move.append([round(a, 3), [round(float(v), 3) for v in hinge - R @ hinge + (0, up, 0)], "linear"])
            turn.append([round(a, 3), [round(pitch, 2), 0, round(roll, 2)], "linear"])
        self.wreck(big, station["roof"], burnt=[[0, 0.0], [0.15, 0.25], [0.8, 0.6], [2.5, 0.92]], heat=[[0, 0], [0.8, 0.8], [2.0, 1.6], [6, 1.0]], move=move, turn=turn, dent=0.55)
        for i, p in enumerate(station.get("pillars", ())):
            px, _, pz = np.array(self._place_at(p, big), float) - (x, 0, z)
            front = pz > 0
            if front:  # knocked out from under it, falls outward
                side = 1 if px > 0 else -1
                a = [(0.0, 0), (0.10, 6), (0.40, 26), (0.70, 58), (0.92, 88), (1.02, 84), (1.12, 88)]
                self.wreck(big, p, burnt=[[0, 0], [0.3, 0.6], [2, 0.95]], heat=0.6, dent=0.0, turn=[[q, [0, 0, -side * v], "linear"] for q, v in a], move=[[0, [0, 0, 0], "linear"], [0.4, [side * 2.4, 0.9, 2.5], "linear"], [0.92, [side * 4.5, 0.6, 4.5], "linear"], [1.12, [side * 4.7, 0.6, 4.7], "linear"]])
            else:
                self.wreck(big, p, burnt=[[0, 0], [0.3, 0.5], [2, 0.92]], heat=0.8, dent=0.0, turn=[[0, [0, 0, 0], "linear"], [0.5, [2.0, 0, 1.2], "linear"], [T, [5.0, 0, 1.6], "ease-out"]], move=[[0, [0, 0, 0]]])
        down = round(big + T, 3)
        if down < self.seconds - 0.2:
            edge = z + hinge[2] + reach * math.cos(math.radians(lies))
            self.shake(down, 0.9 * k, 0.4)
            for q in (-0.3, 0.3):
                self.smoke(down, None, (x + q * wide, floor, edge), "ring", wide * 0.62, color="#857C72", power=1.0, count=50, floor=floor, opacity=0.24, soaks=0.45)
            self.hot_sparks(down, (x, floor + 0.3, edge), 90, (14, 52), (0.25, 0.9), 0.12, ["#FFE9B8", "#FFA23A"], 40, (0, 1, 0), (85, 85), 1.4, 3.4)
            self.debris(down, (x, floor + 0.3, edge), 40, size=(0.2, 0.9), speed=(8, 30), up=0.7, colors=["#D9D9D6", "#8E9196", "#3A3634"], material="Metal", kind="scrap", gravity=70, life=(1.8, 3.0), radius=wide * 0.35, floor=floor)
        return down
