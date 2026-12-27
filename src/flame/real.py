"""The realistic side of Flame: guns, bullets, fire, explosions, burning cars and blown doors as a camera sees them, for games that look like a film and not like a drawing. The pictures are simulated in three dimensions
(`flame.blaze`), the smoke is the volumetric one of `flame.volumes`. No stars, no rings of light, no colours of magic."""
from __future__ import annotations

import math

import numpy as np

from .core import FlameError
from .rng import stream

_R = {"bloom": {"strength": 0.13, "threshold": 1.0, "spread": 0.7}, "vignette": 0.22, "far": 1600, "env": 0.9}
WORLDS = {
    "city-day": {**_R, "sky": {"top": "#3F78B8", "horizon": "#C3D2DC", "ground": "#5C5B58", "clouds": {"cover": 0.40, "color": "#A9B8C6", "light": "#FFFFFF", "speed": 0.01, "scale": 0.7}}, "key": {"dir": [-0.20, 0.80, -0.34], "color": "#FFEBCB", "strength": 1.85, "shadow": True, "radius": 60, "follow": True},
                 "fill": {"sky": "#A6BEDC", "ground": "#7A7266"}, "fog": {"color": "#B9C6CF", "density": 0.0011}, "floor": {"kind": "asphalt", "color": "#4C4C4E", "color2": "#D9A92E", "tile": 0, "gloss": 0.25, "reflect": 0.0}},
    "city-dusk": {**_R, "windows": 0.8, "sky": {"top": "#27406E", "horizon": "#F0A266", "ground": "#2A2628", "glow": 0.35, "clouds": {"cover": 0.46, "color": "#5A5572", "light": "#FFB987", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [-0.55, 0.30, -0.62], "color": "#FFB074", "strength": 1.35, "shadow": True, "radius": 60, "follow": True},
                  "fill": {"sky": "#5D6C96", "ground": "#3A3230"}, "rim": {"dir": [-0.5, 0.3, -0.8], "color": "#FFB27A", "strength": 0.7}, "fog": {"color": "#B98468", "density": 0.0020}, "floor": {"kind": "asphalt", "color": "#3C3B3E", "color2": "#D9A92E", "tile": 0, "gloss": 0.45, "reflect": 0.10, "blur": 0.03}},
    "city-night": {**_R, "windows": 1.0, "bloom": {"strength": 0.20, "threshold": 0.9, "spread": 0.75}, "sky": {"top": "#070B16", "horizon": "#2B2A36", "ground": "#0C0B0E", "glow": 0.3, "stars": 0.15, "clouds": {"cover": 0.4, "color": "#14161F", "light": "#3B3640", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [0.35, 0.8, 0.45], "color": "#93A8D6", "strength": 0.34, "shadow": True, "radius": 60, "follow": True},
                   "fill": {"sky": "#273049", "ground": "#1A1614"}, "rim": {"dir": [-0.4, 0.4, -1], "color": "#7E93C8", "strength": 0.35}, "fog": {"color": "#201D24", "density": 0.0034}, "floor": {"kind": "asphalt", "color": "#2E2E31", "color2": "#C79A2C", "tile": 0, "gloss": 0.7, "reflect": 0.28, "blur": 0.035}},
    "bank": {**_R, "sky": {"top": "#17181A", "horizon": "#26272A", "ground": "#141414"}, "key": {"dir": [0.30, 0.85, 0.45], "color": "#FFF1DC", "strength": 0.95, "shadow": True, "radius": 40}, "fill": {"sky": "#6A7180", "ground": "#3C3834"}, "fog": {"color": "#1C1D20", "density": 0.004},
             "floor": {"kind": "concrete", "color": "#6E6C68", "color2": "#5A5855", "tile": 8, "gloss": 0.5, "reflect": 0.16, "blur": 0.02}},
}
# kind: flash (studs), sheet, light, smoke, shake, shots a second, the case it throws out
GUNS = {"pistol": (1.4, "muzzle", 1.6, 0.55, 0.12, 5.0, (0.055, 0.12)), "smg": (1.9, "muzzle", 1.7, 0.5, 0.12, 13.0, (0.055, 0.12)), "rifle": (2.4, "muzzle-star", 2.4, 0.8, 0.2, 10.0, (0.055, 0.24)), "shotgun": (4.2, "muzzle", 3.2, 1.5, 0.45, 1.1, (0.12, 0.38)), "sniper": (5.6, "muzzle-star", 4.0, 1.9, 0.7, 0.8, (0.11, 0.55)),
        "minigun": (4.4, "muzzle-star", 3.0, 0.9, 0.28, 30.0, (0.07, 0.30)), "silenced": (0.7, "muzzle", 0.5, 0.45, 0.05, 6.0, (0.055, 0.12))}
WORDS = {"light": "pistol", "medium": "rifle", "heavy": "sniper", "ak": "rifle", "handgun": "pistol", "lmg": "minigun"}
# made of: dust, chips, what the hole is painted as, sparks, how much dust
MADE = {"concrete": ("#B9B2A6", ["#8F8A82", "#6F6B65", "#A8A29A"], 0, 6, 1.0), "plaster": ("#E4E0D8", ["#D8D4CB", "#B8B2A8"], 0, 0, 1.2), "brick": ("#B47A62", ["#8E4A36", "#6E3828", "#A8604A"], 0, 5, 1.0), "metal": ("#8A8C90", [], 1, 46, 0.25), "wood": ("#B9966A", ["#A87C4C", "#7C5833", "#C79C68"], 3, 0, 0.6),
        "dirt": ("#8A6B4A", ["#5C452E", "#6E5438"], None, 0, 1.7), "sand": ("#D3BC92", ["#C2A878"], None, 0, 1.8), "glass": ("#E6F0F2", [], 2, 0, 0.12), "water": ("#E8F2F6", [], None, 0, 1.2), "asphalt": ("#77736E", ["#3A3A3C", "#55534F"], 0, 14, 0.9)}


class Real:
    """Mixed into `flame.kit.Scene`."""

    def fire_sheet(self, kind="fireball", seed=3, seconds=1.0) -> str:
        """REAL FIRE AS A MOVING PICTURE, simulated in three dimensions: "fireball" (burning fuel), "blast" (high explosive), "flame" (stands and licks up, repeats), "jet" (under pressure, repeats), "muzzle", "muzzle-star", "muzzle-front" (sixteen different gun
        flashes), "dirt" (earth thrown up; nearly white, give it the colour of the ground). For a card, a burst or a stream of your own."""
        return self.asset("real-fire", 1024, kind=kind, seed=seed, lifetimeSeconds=round(float(seconds), 3))

    # -- a place to look at it ------------------------------------------------------------------------------------------------
    def street(self, when="day", half=17.0, seed=1, lamps=True, far=260.0, walls=True, sun=None) -> None:
        """A CITY STREET for the preview when nobody gave the game's own map: asphalt with worn lines along Z, pavements, house fronts with lit windows, street lamps. `when`: "day", "dusk" or "night". `half` = half the width of the road.
        `sun` = the way to the sun as (x, y, z), low and behind the smoke is best; what looks the other way is in shade. Nothing of it ships."""
        self._place = True
        self.world(f"city-{when}", floor={"tile": half, "y": 0.0}, **({"key": {"dir": list(sun)}} if sun else {}))
        r = stream(self.seed + seed, "street")
        side = 9.0
        for x in (-1, 1):
            self.prop(at=(x * (half + side / 2), 0.2, -far * 0.3), scale=(side, 0.7, far * 1.6), color="#8C8A85", material="Concrete")
            self.prop(at=(x * (half + 0.3), 0.22, -far * 0.3), scale=(0.7, 0.8, far * 1.6), color="#A5A29C", material="Concrete")
            z = 40.0
            while walls and z > -far:
                w, h, d = float(r.uniform(26, 46)), float(r.choice([26, 32, 42, 58, 78])) * float(r.uniform(0.9, 1.1)), 30.0
                c = str(r.choice(["#A08A74", "#8D8F94", "#B4A48C", "#7C5B4C", "#6E7278", "#94765F", "#C2B8A6"]))
                self.prop(at=(x * (half + side + d / 2 + float(r.uniform(0, 1.2))), h / 2, z - w / 2), scale=(d, h, w), color=c, material="BrickFacade" if r.random() < 0.4 else "Facade")
                self.prop(at=(x * (half + side + d / 2), h + 0.6, z - w / 2), scale=(d + 1.4, 1.2, w + 0.2), color="#5E5B57", material="Concrete")
                self.prop(at=(x * (half + side - 0.4 + 0.2), 9.4, z - w / 2), scale=(1.6, 0.5, w * 0.86), color=str(r.choice(["#5A2A26", "#2C3A34", "#30343C", "#6A5A3E"])), material="Concrete")
                z -= w + 0.4
            if lamps:
                for i, q in enumerate(range(8, int(min(far, 170)), 44)):
                    at = (x * (half + 1.6), -q + (22 if x > 0 else 0))
                    self.prop(at=(at[0], 9, at[1]), scale=(0.35, 18, 0.35), color="#2A2C30", material="Metal")
                    self.prop(at=(at[0] - x * 2.2, 18, at[1]), scale=(4.6, 0.25, 0.3), color="#2A2C30", material="Metal")
                    self.prop(at=(at[0] - x * 4.2, 17.8, at[1]), scale=(1.5, 0.18, 0.6), color="#FFE2B0", **({"glow": 3.0} if when != "day" else {}))
                    if when != "day" and i < 3:
                        self.set.setdefault("lamps", []).append({"at": [at[0] - x * 4.2, 16.6, at[1]], "range": 46, "color": "#FFC98A", "strength": 1.5 if when == "night" else 0.8})

    def vault(self, wide=46.0, high=20.0, deep=60.0, hole=None, z=-22.0) -> None:
        """A BARE CONCRETE ROOM for the preview: a back wall at `z`, side walls, a ceiling with lamps. `hole` = (width, height) of an opening in the back wall, for a vault door."""
        self._place = True
        self.world("bank")
        wall = lambda at, size, c="#77746E": self.prop(at=at, scale=size, color=c, material="Concrete")
        w, h = hole or (0, 0)
        if hole:
            for x in (-1, 1):
                wall((x * (wide / 2 + w / 2) / 2, high / 2, z - 1.5), ((wide - w) / 2, high, 3))
            wall((0, (high + h) / 2, z - 1.5), (w, high - h, 3))
            wall((0, high / 2, z - 26), (wide, high, 1), "#3A3A3C")
        else:
            wall((0, high / 2, z - 1.5), (wide, high, 3))
        for x in (-1, 1):
            wall((x * (wide / 2 + 0.5), high / 2, z + deep / 2), (1, high, deep + 6), "#6E6B66")
        wall((0, high + 0.5, z + deep / 2 - 12), (wide + 2, 1, deep + 30), "#55534F")
        for q in (6, 26):
            for x in (-0.26, 0.26):
                self.prop(at=(x * wide, high - 0.12, z + q), scale=(7, 0.2, 1.0), color="#FFF3DE", glow=2.2)
                self.set.setdefault("lamps", []).append({"at": [x * wide, high - 1.6, z + q], "range": 40, "color": "#FFE9C8", "strength": 1.0})

    # -- guns -----------------------------------------------------------------------------------------------------------------
    def _case(self, size) -> str:
        from .sculpt import Model
        r, L = size[0] / 2, size[1]
        m = Model(3)
        m.part("brass", "#C9973A").revolve([(0, -L / 2), (r, -L / 2), (r, -L * 0.42), (r * 0.86, -L * 0.40), (r * 0.86, -L * 0.36), (r, -L * 0.33), (r, L * 0.28), (r * 0.74, L * 0.36), (r * 0.74, L / 2), (0, L / 2)], around=12, smooth=False)
        return self.sculpt(f"case-{round(size[0] * 100)}-{round(L * 100)}", m)

    def gunfire(self, at, gun, kind="rifle", shots=1, rate=None, target=None, made=None, normal=None, flash=1.0, smoke=1.0, cases=True, tracers=True, kick=True, floor=0.0, light=1.0) -> list:
        """A GUN IS FIRED, as a camera sees it: a flash that is another one every shot and gone after two pictures, its light on everything round it, sparks, thin grey smoke that shoots out, slows down and hangs, the empty case that flies out of the side and rings on the
        floor, a tracer, the kick of the gun, and a last thread of smoke out of the barrel. `gun` = what `s.gun(...)` gave, or a place whose front (-Z) is the way it shoots, or (place, (x, y, z)) of the muzzle. `kind`: "pistol", "smg", "rifle", "shotgun", "sniper", "minigun", "silenced"
        ("light", "medium", "heavy" work too). `shots` at `rate` a second. `target` = where they land, `made` = what stands there ("concrete", "metal", "wood", "glass", "dirt", "water"): every shot leaves its hole. Gives back the moments of the shots."""
        kind = WORDS.get(kind, kind)
        if kind not in GUNS:
            raise FlameError(f"There is no gun '{kind}'.", "unknown-kind", fix="Use one of " + ", ".join([*GUNS, *WORDS]))
        F, sheet, L, S, Q, fast, brass = GUNS[kind]
        F, t0, rate = F * flash, self.time(at), float(rate or fast)
        if isinstance(gun, dict):
            host, tip, port = gun["binding"], gun["muzzle"], gun.get("port")
        else:
            w = self._where(gun)
            host, tip, port = w["binding"], tuple(w.get("offset", (0, 0, 0))), None
        r = stream(self.seed + len(self.layers), "gunfire")
        spot = lambda d=0.0, up=0.0: (host, (tip[0], tip[1] + up, tip[2] - d))
        when = [round(t0 + i / rate * (1 + 0.06 * float(r.uniform(-1, 1)) * (i > 0)), 4) for i in range(int(shots))]
        fire, front = self.fire_sheet(sheet, 3, 0.1), self.fire_sheet("muzzle-front", 3, 0.1)
        T = min(0.055, 0.7 / rate)
        few = max(1, math.ceil(len(when) / 12))  # a long burst repeats itself in the parts nobody can count
        for i, t in enumerate(when):
            cell, k = [[0, (int(r.integers(0, 16)) + 0.5) / 16, "constant"]], float(r.uniform(0.82, 1.18))
            size = [round(F * 1.25 * k, 3), round(F * 1.25 * k * float(r.uniform(0.85, 1.1)), 3)]
            self.add("card", t, T, spot(F * 0.48 * k), "muzzle-flash", asset=fire, axial=True, pick=True, rotation=[0, 90, 0], play=cell, size=[[0, [size[0] * 0.8, size[1] * 0.8]], [T * 0.4, size], [T, size]], opacity=[[0, 1], [T * 0.75, 1], [T, 0.4]], brightness=3.2, blend="alpha", zOffset=0.15, importance=9)
            self.add("card", t, T, spot(F * 0.10), "muzzle-front", asset=front, faceCamera=True, pick=True, play=[[0, (int(r.integers(0, 16)) + 0.5) / 16, "constant"]], size=[round(F * 0.8 * k, 3)] * 2, spin=float(r.uniform(-180, 180)), opacity=[[0, 0.85], [T, 0.4]], brightness=2.6, blend="alpha", zOffset=0.2, importance=8)
            self.add("card", t, T * 1.5, spot(F * 0.3), "muzzle-glow", asset=self.glow_art, faceCamera=True, size=[round(F * 3.0, 3)] * 2, opacity=[[0, 0.55], [T, 0.4], [T * 1.5, 0]], color="#FFB45E", brightness=1.0 * light, importance=5)
            self.add("light", t, T * 1.6, spot(F * 0.4), "muzzle-light", brightness=[[0, 3.2 * L * light], [T, 2.4 * L * light], [T * 1.6, 0]], range=round(min(60, 12 + 7 * F), 1), color="#FFB968", importance=7)
            if i % few == 0:
                self.add("burst", t, None, spot(0.1), "powder", asset=self.streak_art, count=round((5 + 5 * F) * (0.3 if kind == "silenced" else 1)), lifetimeSeconds=[0.05, 0.16], speed=[25, 90], spreadDegrees=[16, 16], rotation=[-90, 0, 0], drag=5, size=[[0, 0.07 * F**0.4], [1, 0.02]], squash=2.4, orientation="VelocityParallel", color=[[0, "#FFF2CC"], [1, "#FF9A3A"]], brightness=3.4, lightEmission=1, lightInfluence=0, importance=4)
                self._gun_smoke(t, spot(F * 0.25), S * smoke, F)
            if tracers and kind != "silenced" and (i % 3 == 0 or rate < 4):
                self._tracer(t, host, tip, target, 2 if kind != "sniper" else 3)
            if cases and port and kind != "shotgun" or cases and port and rate < 4:
                late = 0.02 if rate > 4 else 0.45
                self.add("debris", t + late, None, (host, port), "case", asset=self._case(brass), material="Metal", count=1, sizeRange=[brass[1], brass[1]], keepShape=True, originRadius=0.02, speed=[9, 13], spreadDegrees=16, direction=[0.86, 0.60, 0.22], outward=0, gravity=60, drag=0.1, floor=self._down(host, port, floor, t), spin=[700, 1500], lifetimeSeconds=[1.6, 2.2], fadeFraction=0.05, tint=["#D9A94A"], ending="shrink", importance=5)
            if target is not None:
                self._lands(t, i, len(when), host, target, made, normal, kind, r)
        self.shake(t0, Q, 0.12 + (shots - 1) / rate)
        end = when[-1]
        if smoke > 0:  # what is left in the barrel
            self.smoke(end + 0.06, 1.1, spot(), "gun-wisp", 1.0 + 0.5 * F, opacity=min(0.42, 0.18 + 0.03 * shots + 0.05 * F), count=46)
        if kick and isinstance(gun, dict) and gun.get("kick", True):
            self._kicks(host, when, {"pistol": (0.18, 13), "smg": (0.10, 3), "rifle": (0.16, 3.2), "shotgun": (0.42, 11), "sniper": (0.62, 9), "minigun": (0.05, 0.8), "silenced": (0.10, 6)}[kind], rate, r)
        return when

    def _down(self, host, port, floor, t) -> float:
        """How far below a spot of something the floor lies at a moment."""
        try:
            return round(floor - (self._place_at(host, t)[1] + port[1]) + 0.05 + port[1] - port[1], 3)
        except Exception:
            return round(floor - port[1], 3)

    def _gun_smoke(self, t, spot, S, F) -> None:
        """The puff of one shot: it shoots out, stops in the air within a stud or two and drifts apart."""
        if S > 0:
            self.smoke(t, round(0.05 + 0.06 * S, 3), spot, "gun", round(1.2 + 0.66 * F, 2), power=0.8 + 0.12 * F, opacity=round(min(0.20, 0.07 * S + 0.05), 3), count=round(min(90, 34 + 26 * S)))

    def _tracer(self, t, host, tip, target, wide) -> None:
        far = 260.0
        if target is not None:
            a = self._place_at(host, t)
            b = self._place_at(target, t) if isinstance(target, str) else target
            far = max(6.0, math.dist(a, b))
        T = min(0.12, max(0.034, far / 1400))
        self.add("strand", t, T, (host, tip), "tracer", to=[0, 0, round(-far, 2)], asset=self.streak_art, width=[[0, 0.05 * wide], [T, 0.05 * wide]], tile=round(min(46.0, far * 0.7), 2), flow=0, phase=0, reveal=1, opacity=[[0, 0.75], [T, 0.75]], color="#FFD79A", brightness=3.0, blend="additive", pieces=2, importance=4, low=False)

    def _kicks(self, host, when, how, rate, r) -> None:
        back, up = how
        b = next((q for q in self.bindings if q["id"] == host), None)
        if b is None or host in getattr(self, "_moved", ()):
            return
        at, turn, home = [], [], (0.0, 0.0, 0.0)  # a movement counts from where the thing hangs
        rest = min(0.32, 0.8 / rate)
        for i, t in enumerate(when):
            q = t - when[0]
            k = float(r.uniform(0.75, 1.15))
            climb = up * 0.18 * min(i, 6)
            at += [(round(q, 4), home if not i else (home[0], home[1], home[2] + back * 0.15), "expo-out"), (round(q + 0.03, 4), (home[0], home[1] + back * 0.12, home[2] + back * k), "ease-out"), (round(q + rest, 4), (home[0], home[1], home[2] + back * 0.10 * (i < len(when) - 1)), "ease-in-out")]
            turn += [(round(q, 4), (climb, 0, 0), "expo-out"), (round(q + 0.045, 4), (climb + up * k, float(r.uniform(-0.2, 0.2)) * up, float(r.uniform(-0.3, 0.3)) * up), "ease-out"), (round(q + rest, 4), (climb + up * 0.12 if i < len(when) - 1 else 0, 0, 0), "ease-in-out")]
        keep = lambda ks: [k for i, k in enumerate(ks) if i + 1 == len(ks) or k[0] < ks[i + 1][0] - 1e-3]
        clean, last = [], -1.0
        for k in keep(at):
            if k[0] > last + 1e-3:
                clean.append(k)
                last = k[0]
        spin, last = [], -1.0
        for k in keep(turn):
            if k[0] > last + 1e-3:
                spin.append(k)
                last = k[0]
        self.move(host, when[0], clean, turn=spin)

    def _lands(self, t, i, n, host, target, made, normal, kind, r) -> None:
        a = self._place_at(host, t)
        b = np.array(self._place_at(target, t) if isinstance(target, str) else target, float)
        d = np.array(a) - b
        far = float(np.linalg.norm(d))
        w = np.array(normal, float) if normal is not None else d * (1, 0, 1)
        w = w / max(float(np.linalg.norm(w)), 1e-6)
        side = np.cross(w, (0, 1, 0)) if abs(w[1]) < 0.9 else np.array([1.0, 0, 0])
        side /= max(float(np.linalg.norm(side)), 1e-6)
        over = np.cross(side, w)
        for j in range(8 if kind == "shotgun" else 1):
            wide = (0.05 if kind == "shotgun" else 0.012 + 0.010 * min(i, 8)) * far
            x, y = (r.normal(0, 1, 2) * wide * 0.6) if n > 1 or kind == "shotgun" else (0, 0)
            self.bullet_hit(t + min(0.09, far / 1800), tuple(b + side * x + over * y), tuple(w), made or "concrete", {"pistol": 0.8, "smg": 0.8, "silenced": 0.8, "sniper": 1.9, "minigun": 1.3, "shotgun": 0.6}.get(kind, 1.0), full=j < 3, dust=1.0 if n < 3 else max(0.35, 2 / n))

    def bullet_hit(self, at, where, normal=(0, 0, 1), made="concrete", size=1.0, hole=True, full=True, dust=1.0) -> None:
        """A BULLET HITS SOMETHING, by what it is made of: "concrete", "brick", "plaster", "asphalt" spit dust and chips; "metal" throws sparks that skip; "wood" splinters; "glass" cracks like a web and drops bits; "dirt" and "sand" jump up in a fountain; "water" splashes. It leaves the hole
        that belongs to it (`hole=False` for none). `normal` = the way the surface looks. `size` 0.8 a pistol, 1 a rifle, 2 a heavy gun."""
        from .kit import mix, np_unit
        if made not in MADE:
            raise FlameError(f"There is no surface '{made}'.", "unknown-kind", fix="Use one of " + ", ".join(MADE))
        grey, chips, art, hot, much = MADE[made]
        t, S, n = self.time(at), float(size), np_unit(normal)
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        off = lambda k: (w["binding"], tuple(round(o[i] + n[i] * k, 3) for i in range(3)))
        r = stream(self.seed + len(self.layers), "bullet")
        H = (3.0 if made in ("dirt", "sand") else 4.2 if made == "water" else 2.5) * S * (0.6 + 0.4 * much)
        x = np.array(n, float)
        z = np.cross(x, (0, 1, 0)) if abs(x[1]) < 0.9 else np.array([0, 0, 1.0])
        z /= np.linalg.norm(z)
        from .xform import euler_of
        face = [round(float(v), 2) for v in euler_of(np.stack([x, np.cross(z, x), z], 1))]
        if much > 0.2:
            for i in range(2 if full else 1):  # seen from the side it is a fountain
                T, k = float(r.uniform(0.55, 0.8)) * S**0.3 * (0.8 + 0.3 * much), 1.0 if not i else 0.72
                self.add("card", t + 0.012 * i, T, off(H * k * 0.47), "bullet-dust", asset=self.fire_sheet("dirt", 3 + (len(self.layers) + i) % 2, T), axial=True, rotation=face, spin=-90 if not i else 90, size=[[0, [H * k * 0.7] * 2, "expo-out"], [T * 0.4, [H * k] * 2], [T, [H * k * 1.12] * 2]] if not i else [[0, [H * k * 0.7] * 2, "expo-out"], [T, [H * k * 1.1] * 2]], opacity=[[0, 0.95 * dust**0.5], [T * 0.5, 0.75 * dust**0.5], [T, 0]], color=mix(grey, "#FFFFFF", 0.12 if i else 0.0), brightness=1.0, blend="alpha", lit=0.9, zOffset=0.1, importance=7) if not i else None
            self.smoke(t, 0.06, off(0.15), "gun", 2.0 * S * much**0.5, color=grey, opacity=round(min(0.5, 0.30 * much * dust), 3), count=round(16 + 8 * much), way=n)
        if chips and full:
            self.debris(t, off(0.1), round(7 + 6 * S), (0.05 * S, 0.17 * S), (9, 26), 0.6, 60, (0.7, 1.2), floor=0.0, radius=0.1, colors=chips, spread=55, kind="splinter" if made == "wood" else "gravel", material="Wood" if made == "wood" else "Slate", direction=n)
        if hot:
            m = hot if full else hot // 2
            self.sparks(t, off(0.05), round(m * S), (14, 62), (0.10, 0.42), 0.085 * S**0.5, ["#FFE9B8", "#FFB04A"], 46, n, (74, 74), 1.6, 3.6)
        if made == "metal":
            self.glow(t, 0.07, off(0.1), 1.6 * S, "#FFC98A", 1.5, 0.9)
            self.light(t, 0.08, off(0.4), 1.4 * S, 9, "#FFB968")
        if made == "glass":
            self.debris(t, off(0.05), round(12 * S), (0.05, 0.22 * S), (4, 16), 0.3, 60, (0.8, 1.3), floor=0.0, radius=0.35 * S, colors=["#DDEBEE", "#B8D2D8"], spread=70, kind="plate", material="Glass", direction=n)
        if hole and art is not None:
            z2 = {0: 1.15, 1: 0.62, 2: 3.2, 3: 0.95}[art] * S
            stay = self.seconds - t - 0.02
            self.add("card", t, stay, off(0.03), "bullet-hole", asset=self.paint("bullet-hole", 256, seed=1 + len(self.layers) % 3, made=float(art)), rotation=self._facing(n), spin=round(float(r.uniform(0, 360)), 1) if art != 3 else 0, size=[round(z2, 3)] * 2, opacity=1, color="#FFFFFF", brightness=1.0, blend="alpha", lit=1.0, importance=6)

    # -- fire and explosions --------------------------------------------------------------------------------------------------
    def burning(self, at, seconds, where, size=5.0, smoke=1.0, light=1.0, spread=0.55, high=1.0, seed=1, wind=(0.6, 0, 0)) -> None:
        """SOMETHING BURNS, for real: tongues of simulated flame that never repeat side by side, black smoke that climbs and leans with the wind, embers, light that flickers on everything near. `size` = how wide the fire is in studs, `where` = its foot; it goes along when that moves."""
        t, T = self.time(at), float(seconds)
        T = min(T, self.seconds - t - 0.02)
        r, w = stream(self.seed + seed + len(self.layers), "burning"), self._where(where)
        o = w.get("offset", [0, 0, 0])
        n = 2 + round(min(4, size / 3))
        up, down = min(0.5, T * 0.25), min(0.6, T * 0.25)
        for i in range(n):
            k = float(r.uniform(0.62, 1.0)) if i else 1.0
            H = size * 1.25 * k * high
            x, z = (float(q) * size * spread * (0.5 if i else 0) for q in r.uniform(-1, 1, 2))
            loops, q = T / float(r.uniform(0.75, 1.0)), float(r.random())
            self.add("card", t, T, (w["binding"], (round(o[0] + x, 3), round(o[1] + H * 0.46, 3), round(o[2] + z, 3))), "real-flame", asset=self.fire_sheet("flame", 3 + i % 2, 1.0), faceCamera=True, blend="alpha", play=[[0, round(1.001 + q, 3), "linear"], [T, round(1.001 + q + loops, 3)]],
                     size=[[0, [H * 0.5, H * 0.4]], [up, [H, H]], [T - down, [H, H]], [T, [H * 0.7, H * 0.4]]], opacity=[[0, 0], [up * 0.5, 1], [T - down, 1], [T, 0]], brightness=1.55, zOffset=round(float(r.uniform(-0.2, 0.4)) * size * 0.3, 2), importance=8 - min(3, i))
        if smoke > 0:
            self.smoke(t + 0.1, T, (w["binding"], (o[0], o[1] + size * 0.85 * high, o[2])), "soot", size * 1.5, opacity=min(0.85, 0.62 * smoke), wind=wind, count=round(70 + 40 * min(2, T / 3)))
        self.add("light", t, T, (w["binding"], (o[0], o[1] + size * 0.6, o[2])), "fire-light", color="#FF9A45", range=round(min(60, 14 + 4.5 * size), 1), brightness=self._flicker(T, 1.9 * light, r), importance=6)
        self.add("stream", t, T, (w["binding"], (o[0], o[1] + size * 0.4, o[2])), "fire-embers", asset=self.streak_art, rate=round(6 + 2.5 * size), lifetimeSeconds=[0.6, 1.5], speed=[3, 12], spreadDegrees=[34, 34], acceleration=[1.5, 7, 0], drag=0.6, size=[[0, 0.09], [1, 0.02]], squash=1.2, orientation="VelocityParallel", color=[[0, "#FFE2A8"], [0.4, "#FF9A3A"], [1, "#C23A10"]], brightness=3.0, lightEmission=1,
                 lightInfluence=0, space="world", opacity=[[0, 0], [0.1, 1], [0.8, 0.8], [1, 0]], emitter={"shape": "Box", "size": [round(size * 0.6, 2), 0.5, round(size * 0.6, 2)]}, importance=3)

    @staticmethod
    def _flicker(T, top, r) -> list:
        n = max(3, int(T / 0.09))
        n = min(n, 60)
        keys = [[0, 0]] + [[round(0.12 + (T - 0.24) * i / n, 3), round(top * float(r.uniform(0.62, 1.0)), 3)] for i in range(n + 1)]
        return [*keys, [T, 0]]

    def real_explosion(self, at, where, size=16.0, kind="fuel", power=1.0, floor=0.0, smoke=1.0, debris=None, scorch=True, fires=2, shards=True, behind=0.0, seconds=None) -> None:
        """A REAL EXPLOSION. `kind`: "fuel" a car, a tank, a barrel: a ball of burning petrol that boils, goes from white over orange to black and climbs; "tnt" dynamite, C4, a shell: one white flash, then grey and black dust that is thrown out hard and hangs; "grenade" a small sharp one, mostly dust and
        sparks. `size` = how wide the fire gets in studs. The blow runs over the ground as dust, pieces fly out with smoke behind them, embers rain, the ground is burnt and here and there (`fires`) goes on burning. `debris` = colours of what flies."""
        from .kit import mix
        t, S, (x, y, z) = self.time(at), float(size), self._spot(where)
        r = stream(self.seed + len(self.layers), "blast")
        fuel = kind == "fuel"
        low = floor is not None and y - floor < S * 0.8
        T = float(seconds or (1.25 + 0.06 * S if fuel else 0.65 + 0.035 * S))
        # one large picture that boils, and smaller ones round it that are thrown out
        main = self.fire_sheet("fireball" if fuel else "blast", 3, T)
        for i, (k, late, dx, dy, dz) in enumerate(((1.0, 0.0, 0, 0.10, 0), (0.78, 0.03, -0.24, 0.02, 0.10), (0.72, 0.05, 0.27, 0.06, -0.08), (0.60, 0.09, 0.05, 0.34, 0.06))[: 4 if fuel else 3]):
            L, W = T * (1.0 - 0.10 * i), S * (1.95 if fuel else 2.3) * k
            sheet = main if i % 2 == 0 or not fuel else self.fire_sheet("fireball", 4, T)
            cy = max(y, floor + W * (0.36, 0.26, 0.28, 0.42)[i]) if low else y  # its foot stands on the ground and is not cut off by it
            run = [[0, 0.07, "linear"], [0.07, 0.26, "linear"], [L * 0.62, 0.60, "linear"], [L, 1.0]] if fuel else [[0, 0.0, "linear"], [L * 0.2, 0.28], [L, 1.0]]  # white for a moment, then it boils
            self.add("card", t + late * T, L, (round(x, 3), round(cy, 3), round(z, 3)), "real-fireball", asset=sheet, faceCamera=True, blend="alpha", spin=[0, 90, -90, 180][i] if not low or i else 0, play=run, size=[[0, [W * 0.55] * 2, "expo-out"], [L * 0.35, [W * 1.0] * 2], [L, [W * 1.22] * 2]],
                     move=[[0, [0, 0 if not low else round(-W * 0.14, 3), 0], "expo-out"], [L * 0.35, [round(dx * S, 3), round(dy * S, 3), round(dz * S, 3)], "ease-in-out"], [L, [round(dx * S * 1.35, 3), round(S * (0.30 if fuel else 0.12) + dy * S, 3), round(dz * S, 3)]]], opacity=[[0, 1], [L * (0.72 if fuel else 0.42), 1], [L, 0]], color=[[0, "#FFFFFF"], [L * 0.12, "#FFD2B4"], [L * 0.6, "#FFDCC8"], [L, "#FFFFFF"]], brightness=[[0, 2.2 * power], [0.10, 1.35], [L * 0.6, 1.1], [L, 1.0]], zOffset=round(-i * 0.4 - behind, 2), importance=10 - i)
        n = 7 if fuel else 9
        self.add("burst", t + 0.01, None, (x, y + S * 0.08, z), "fire-lumps", asset=self.fire_sheet("fireball" if fuel else "blast", 4 if fuel else 3, T * 0.7), count=n, lifetimeSeconds=[T * 0.45, T * 0.8], speed=[S * 0.9, S * 2.2], spreadDegrees=[75, 75] if low else [180, 180], drag=4.5, acceleration=[0, S * 0.25 if fuel else 0, 0], size=[[0, S * 0.22], [0.25, S * 0.50], [1, S * 0.72]],
                 rotationDegrees=[-180, 180], rotationSpeed=[-20, 20], opacity=[[0, 1], [0.75, 0.9], [1, 0]], color="#FFFFFF", brightness=1.5, lightEmission=0, lightInfluence=0.15, zOffset=round(-behind, 2), importance=8)
        # light: two white pictures, then the fire itself
        self.glow(t, 0.10, (x, y, z), S * 2.6, "#FFF1D6", 2.4 * power, 1.0, behind=S * 0.1)
        self.glow(t + 0.02, T * 0.55, (x, y + S * 0.1, z), S * 3.4, "#FF8A35", 0.9 * power, 0.5, behind=S * 0.3)
        self.light(t, T * 1.1, (x, y + S * 0.35, z), 8, min(60, S * 3.4), "#FFA050", [[0, 9.0 * power], [0.06, 8.0 * power], [T * 0.35, 4.2 * power], [T * 0.7, 1.4 * power], [T * 1.1, 0]])
        self.flash(t, 0.22 * power, 0.08, "#FFF3DC")
        # smoke with a body: the mushroom, and the column that stays
        if smoke > 0 and floor is not None and self.seconds - t > 0.8:
            c, d = ("#4A4543", "#0E0D0D") if fuel else ("#8E8880", "#2C2A28")
            self.smoke(t + (0.22 if fuel else 0.08) * T, 2.8 if fuel else None, (x, floor + (S * 0.15 if fuel else 0), z), "burst", S * (1.9 if fuel else 2.3), color=c, shade=d, power=1.0, glow=3.8 if fuel else 1.2, count=120, floor=floor, soaks=0.55, opacity=round(min(0.95, (0.70 if fuel else 0.85) * smoke), 3))
            if fuel:
                self.smoke(t + 0.45 * T, min(2.6, self.seconds - t - 0.45 * T - 0.1), (x, floor + S * 0.2, z), "soot", S * 0.72, opacity=round(min(0.85, 0.75 * smoke), 3), count=100, wind=(1.2, 0, 0))
        if low:
            self.smoke(t + 0.02, 1.5 if fuel else None, (x, floor, z), "ring", S * (2.5 if fuel else 3.8), color=mix("#A79C8E", "#5E5954", 0.6 if fuel else 0), power=1.0 + 0.2 * power, count=70 if fuel else 90, floor=floor, opacity=0.22 if fuel else 0.55)
        # what flies
        rock = list(debris or (["#1E1D1D", "#3A3634", "#5A544E"] if fuel else ["#8A857D", "#6A655E", "#4A4642"]))
        if shards:
            self.debris(t, (x, y, z), round(24 + 16 * power), (0.10 * S**0.5 * 0.5, 0.42 * S**0.5 * 0.6), (S * 1.6, S * 4.6), 0.75, 62, (1.3, 2.4), floor=floor, radius=S * 0.12, colors=rock, spread=80, kind="splinter" if fuel else "mixed", material="Metal" if fuel else "Slate")
            for i in range(5 if fuel else 7):  # some of it burns and draws a line of smoke through the air
                a, up, v = 2 * math.pi * (i + float(r.uniform(-0.3, 0.3))) / 6, float(r.uniform(0.5, 1.25)), S * float(r.uniform(1.6, 2.8))
                far = self._throw((x, y + S * 0.1, z), (math.cos(a) * math.cos(up) * v, math.sin(up) * v, math.sin(a) * math.cos(up) * v), t, 40.0, floor or 0.0)
                self.smoke(t + 0.02, far[1] * 0.85, far[0], "streak", 0.10 * S + 0.8, color="#6A6460" if fuel else "#A29A90", opacity=0.45, count=90)
                if fuel:
                    self.add("card", t + 0.02, far[1] * 0.9, far[0], "burning-piece", asset=self.fire_sheet("flame", 3, 1.0), faceCamera=True, blend="alpha", play=[[0, 1.001 + 0.13 * i, "linear"], [far[1] * 0.9, 1.001 + 0.13 * i + 1.6 * far[1]]], size=round(0.13 * S, 2), opacity=[[0, 1], [far[1] * 0.6, 1], [far[1] * 0.9, 0]], brightness=1.7, importance=4)
        self.sparks(t, (x, y + S * 0.05, z), round(50 + 40 * power), (S * 1.6, S * 5.0), (0.35, 1.3), 0.10 + 0.006 * S, ["#FFF0C4", "#FFB347", "#FF7A22"], 34, None, (180, 180), 1.8, 3.6)
        if scorch and floor is not None and low:
            stay = self.seconds - t - 0.02
            self.add("card", t + 0.05, stay - 0.05, (x, floor + 0.05, z), "scorch", asset=self.paint("scorch", 1024, ["#000000", "#5A1604", "#FF6A1C", "#FFC062"], seed=2, glow=0.35), size=[[0, [S * 0.8] * 2, "expo-out"], [0.2, [S * 1.9] * 2], [stay - 0.05, [S * 1.9] * 2]], opacity=[[0, 0], [0.12, 0.95], [stay - 0.05, 0.95]], brightness=[[0, 1.6], [1.6, 1.0]], blend="alpha", rotation=[0, round(float(r.uniform(0, 360)), 1), 0], importance=5)
        for i in range(int(fires) if low and self.seconds - t > 1.0 else 0):
            a, d = float(r.uniform(0, 2 * math.pi)), S * float(r.uniform(0.35, 0.75))
            self.burning(t + 0.25 + 0.1 * i, self.seconds - t - 0.4, (x + math.cos(a) * d, floor, z + math.sin(a) * d), S * float(r.uniform(0.10, 0.17)), smoke=0.0, light=0.5, seed=i)
        self.shake(t, (0.9 if fuel else 1.2) * power * min(1.6, S / 14), 0.7)

    def _throw(self, frm, v, at, gravity, floor) -> tuple[str, float]:
        """Something small that flies in one arc: (its place, how long until it lies)."""
        name = self.point(self._name("flung"))
        x, y, z = frm
        T = (v[1] + math.sqrt(max(0.0, v[1] ** 2 + 2 * gravity * (y - floor)))) / gravity
        T = max(0.15, min(T, self.seconds - at - 0.05))
        keys = [(round(T * i / 10, 4), (round(x + v[0] * q, 3), round(max(floor, y + v[1] * q - gravity * q * q / 2), 3), round(z + v[2] * q, 3)), "linear") for i in range(11) for q in [T * i / 10]]
        self.move(name, at, keys)
        return name, T
