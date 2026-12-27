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
    "city-dusk": {**_R, "windows": 0.75, "sky": {"top": "#14203C", "horizon": "#D08482", "ground": "#1C1D24", "glow": 0.25, "clouds": {"cover": 0.46, "color": "#3A3E5C", "light": "#D9A08E", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [-0.55, 0.30, -0.62], "color": "#F0B5A8", "strength": 0.75, "shadow": True, "radius": 60, "follow": True},
                  "fill": {"sky": "#6078A6", "ground": "#2E2E36"}, "rim": {"dir": [-0.5, 0.3, -0.8], "color": "#D99AA0", "strength": 0.55}, "fog": {"color": "#6E6A84", "density": 0.0026}, "floor": {"kind": "asphalt", "color": "#3C3B3E", "color2": "#D9A92E", "tile": 0, "gloss": 0.52, "reflect": 0.16, "blur": 0.03}},
    "city-night": {**_R, "windows": 1.0, "bloom": {"strength": 0.20, "threshold": 0.9, "spread": 0.75}, "sky": {"top": "#070B16", "horizon": "#2B2A36", "ground": "#0C0B0E", "glow": 0.3, "stars": 0.15, "clouds": {"cover": 0.4, "color": "#14161F", "light": "#3B3640", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [0.35, 0.8, 0.45], "color": "#93A8D6", "strength": 0.34, "shadow": True, "radius": 60, "follow": True},
                   "fill": {"sky": "#273049", "ground": "#1A1614"}, "rim": {"dir": [-0.4, 0.4, -1], "color": "#7E93C8", "strength": 0.35}, "fog": {"color": "#201D24", "density": 0.0034}, "floor": {"kind": "asphalt", "color": "#2E2E31", "color2": "#C79A2C", "tile": 0, "gloss": 0.7, "reflect": 0.28, "blur": 0.035}},
    "bank": {**_R, "sky": {"top": "#17181A", "horizon": "#26272A", "ground": "#141414"}, "key": {"dir": [0.30, 0.85, 0.45], "color": "#FFF1DC", "strength": 0.95, "shadow": True, "radius": 40}, "fill": {"sky": "#6A7180", "ground": "#3C3834"}, "fog": {"color": "#1C1D20", "density": 0.004},
             "floor": {"kind": "concrete", "color": "#6E6C68", "color2": "#5A5855", "tile": 8, "gloss": 0.5, "reflect": 0.16, "blur": 0.02}},
}
# kind: flash (studs), light, smoke, shake, shots a second, the case it throws out
GUNS = {"pistol": (1.5, 1.3, 0.55, 0.12, 5.0, (0.055, 0.12)), "smg": (1.8, 1.4, 0.5, 0.12, 13.0, (0.055, 0.12)), "rifle": (2.8, 1.9, 0.8, 0.2, 10.0, (0.055, 0.24)), "shotgun": (4.4, 2.4, 1.5, 0.45, 1.1, (0.12, 0.38)), "sniper": (6.4, 2.6, 1.9, 0.7, 0.8, (0.11, 0.55)),
        "minigun": (4.4, 2.2, 0.9, 0.28, 30.0, (0.07, 0.30)), "silenced": (0.6, 0.4, 0.45, 0.05, 6.0, (0.055, 0.12))}
# its flash: how long, how high, seen from the front (in flashes), how wide it opens, how long it stays; its smoke: pieces, last size, life, how thick, how fast it leaves
SHOT = {"pistol": ((1.40, 1.05, 0.62, 0.50, 0.040), (54, 1.7, 0.75, 0.085, 10)), "smg": ((1.50, 1.05, 0.85, 0.48, 0.034), (34, 2.0, 0.8, 0.065, 12)), "rifle": ((1.60, 1.05, 0.58, 0.44, 0.036), (40, 2.6, 0.95, 0.06, 17)), "shotgun": ((1.55, 1.10, 0.75, 0.62, 0.050), (110, 4.6, 1.6, 0.13, 25)),
        "sniper": ((1.75, 1.15, 0.65, 0.58, 0.058), (130, 5.2, 1.8, 0.13, 30)), "minigun": ((1.55, 1.0, 0.75, 0.46, 0.025), (24, 3.2, 1.0, 0.05, 21)), "silenced": ((1.2, 0.8, 0.6, 0.4, 0.03), (40, 1.6, 0.9, 0.06, 8))}
POWDER = ["#1E0400", "#9A2503", "#FF6A10", "#FFB03C", "#FFE29A", "#FFFFFF"]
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

    def gunfire(self, at, gun, kind="rifle", shots=1, rate=None, target=None, made=None, normal=None, flash=1.0, smoke=1.0, cases=True, tracers=True, kick=True, floor=0.0, light=1.0, brake=None, flash_art=None, wind=(0.7, 0.1, 0.2)) -> list:
        """A GUN IS FIRED, as a camera sees it: a flash that is another one every shot and gone after two pictures, its light on everything round it, sparks, thin grey smoke that shoots out, slows down and hangs, the empty case that flies out of the side and rings on the
        floor, a tracer, the kick of the gun, and a last thread of smoke out of the barrel. `gun` = what `s.gun(...)` gave, or a place whose front (-Z) is the way it shoots, or (place, (x, y, z)) of the muzzle. `kind`: "pistol", "smg", "rifle", "shotgun", "sniper", "minigun", "silenced"
        ("light", "medium", "heavy" work too). `shots` at `rate` a second. `target` = where they land, `made` = what stands there ("concrete", "metal", "wood", "glass", "dirt", "water"): every shot leaves its hole.
        `brake` = two more tongues of gas out of the sides and dust off the road (a sniper does it by itself). `flash_art` = a sheet of their own for the flash (2 x 2 shots, muzzle at the left). `flash`, `smoke`, `light` 1 = as it is, 0.5 half, 2 double. Gives back the moments of the shots."""
        kind = WORDS.get(kind, kind)
        if kind not in GUNS:
            raise FlameError(f"There is no gun '{kind}'.", "unknown-kind", fix="Use one of " + ", ".join([*GUNS, *WORDS]))
        F, L, S, Q, fast, brass = GUNS[kind]
        (long, high, front, wide, stay), _ = SHOT[kind]
        F, t0, rate = F * flash, self.time(at), float(rate or fast)
        if isinstance(gun, dict):
            host, tip, port = gun["binding"], gun["muzzle"], gun.get("port")
        else:
            w = self._where(gun)
            host, tip, port = w["binding"], tuple(w.get("offset", (0, 0, 0))), None
        r = stream(self.seed + len(self.layers), "gunfire")
        spot = lambda d=0.0, up=0.0: (host, (tip[0], tip[1] + up, tip[2] - d))
        when = [round(t0 + (i + 0.025 * float(r.uniform(-1, 1)) * (i > 0)) / rate, 4) for i in range(int(shots))]  # a gun runs like a clock
        sheets = [flash_art or self.flipbook("gun-jet", 1024, 2, 0.1, POWDER, seed=n, wide=wide) for n in ((3, 12) if len(when) > 2 else (3,))]
        star = self.flipbook("gun-star", 1024, 2, 0.1, POWDER, seed=4)
        T = min(stay, 0.6 / rate)
        few = max(1, math.ceil(len(when) / 12))  # a long burst repeats itself in the parts nobody can count
        brake = kind == "sniper" if brake is None else brake
        for i, t in enumerate(when):
            v, k = int(r.integers(0, 4)), float(r.uniform(0.85, 1.12))
            size = [F * long * k, F * high * k * float(r.uniform(0.9, 1.1))]
            at_ = lambda q: [round(size[0] * q, 3), round(size[1] * q, 3)]
            self.add("card", t, T, spot(size[0] * 0.5), "muzzle-flash", asset=sheets[i % len(sheets)], axial=True, pick=True, rotation=[0, 90, 0], play=[[0, (v + 0.5) / 4, "constant"], [round(T * 0.5, 4), ((v + 1) % 4 + 0.5) / 4, "constant"]], size=[[0, [at_(1)[0], at_(0.85)[1]]], [T * 0.4, at_(1)], [T, [at_(1)[0], at_(1.1)[1]]]], opacity=[[0, 1], [T * 0.45, 1], [T, 0.45]], brightness=3.0, blend="additive", zOffset=0.15, importance=9)
            self.add("card", t, T * 0.85, spot(F * 0.02), "muzzle-front", asset=star, faceCamera=True, pick=True, play=[[0, (int(r.integers(0, 4)) + 0.5) / 4, "constant"]], size=[round(F * front * float(r.choice([0.6, 0.85, 1.0, 1.15])), 3)] * 2, spin=float(r.uniform(-180, 180)), opacity=[[0, 0.95], [T * 0.85, 0.4]], brightness=2.6, blend="additive", zOffset=0.2, importance=8)
            self.add("card", t, T, spot(F * 0.4), "muzzle-glow", asset=self.glow_art, faceCamera=True, size=[round(F * 2.6, 3)] * 2, opacity=[[0, 0.42], [T, 0.2]], color="#FFB45E", brightness=1.0 * light, importance=5)
            self.add("light", t, round(T * 1.2, 4), spot(F * 0.5), "muzzle-light", brightness=[[0, round(3.2 * L * light, 3)], [T * 0.5, round(2.4 * L * light, 3)], [T * 1.2, 0]], range=round(min(48, 11 + 5 * F), 1), color="#FFB968", importance=7)
            if i % few == 0:
                self.add("burst", t, None, spot(0.1), "powder", asset=self.streak_art, count=round((5 + 4 * F) * (0.3 if kind == "silenced" else 1)), lifetimeSeconds=[0.04, 0.14], speed=[25, 90], spreadDegrees=[13, 13], rotation=[-90, 0, 0], drag=5, size=[[0, 0.045 * F**0.4], [1, 0.015]], squash=2.4, orientation="VelocityParallel", color=[[0, "#FFF2CC"], [1, "#FF9A3A"]], brightness=3.4, lightEmission=1, lightInfluence=0, importance=4)
                self._gun_smoke(t, spot(0.05), kind, smoke, flash, when, wind, light)
            if brake:
                self._brake(t, host, tip, F, sheets[i % len(sheets)], smoke, r, floor)
            if tracers and kind != "silenced" and (i % 3 == 0 or rate < 4):
                self._tracer(t, host, tip, target, 2 if kind != "sniper" else 3)
            if cases and port:
                late = 0.40 if kind == "shotgun" else 0.05 if kind == "sniper" else 0.02  # a shotgun has to be pumped first
                self.add("debris", t + late, None, (host, port), "case", asset=self._case(brass), material="Metal", count=1, sizeRange=[brass[1], brass[1]], keepShape=True, originRadius=0.02, speed=[9, 13], spreadDegrees=16, direction=[0.86, 0.60, 0.22], outward=0, gravity=60, drag=0.1, floor=self._down(host, port, floor, t), spin=[700, 1500], lifetimeSeconds=[1.6, 2.2], fadeFraction=0.05, tint=["#8C6632"], ending="shrink", importance=5)
            if target is not None:
                self._lands(t, i, len(when), host, target, made, normal, kind, r)
        self.shake(t0, Q, 0.12 + (shots - 1) / rate)
        end = when[-1]
        if smoke > 0:  # what is left in the barrel: a thin thread
            self.smoke(end + 0.05, 1.3 + 0.12 * F, spot(), "gun-wisp", 0.8 + 0.16 * F, opacity=min(0.30, 0.12 + 0.012 * min(shots, 10)), count=70, wind=tuple(0.7 * x for x in wind))
        if kick and isinstance(gun, dict) and gun.get("kick", True):
            self._kicks(host, when, {"pistol": (0.18, 13), "smg": (0.10, 3), "rifle": (0.16, 3.2), "shotgun": (0.42, 11), "sniper": (0.62, 9), "minigun": (0.05, 0.8), "silenced": (0.10, 6)}[kind], rate, r)
        return when

    def _down(self, host, port, floor, t) -> float:
        """How far below a spot of something the floor lies at a moment."""
        try:
            return round(floor - (self._place_at(host, t)[1] + port[1]) + 0.05 + port[1] - port[1], 3)
        except Exception:
            return round(floor - port[1], 3)

    def _gun_smoke(self, t, spot, kind, much, F, when, wind, light=1.0) -> None:
        """The cloud of one shot: there at once, one torn piece; it stops in the air within a few studs, drifts and thins out. Every flash that comes after it lights it from inside."""
        if much <= 0:
            return
        n, wide, life, op, fast = SHOT[kind][1]
        life *= float(much) ** 0.3
        keys = []
        for w, after in zip(when, [*when[1:], 1e9]):
            if -1e-6 <= w - t < life:
                keys += [[round(w - t + 0.001 * bool(keys), 4), 5.0 * light, "constant"], [round(w - t + min(0.045, 0.6 * (after - w)), 4), 0]]
        i = self.smoke(t, 0.04, spot, "gun", wide, power=1.0, opacity=round(min(0.6, op * much), 3), count=n, wind=wind, lamps=[self.lamp(spot, color="#FFA850", power=keys, reach=round(1.6 * wide + 2, 1), cone=180)])
        l = next(q for q in self.layers if q["id"] == i)
        l |= {"lifeSeconds": round(life, 3), "launch": [0, round(-0.05 * fast, 2), -fast], "spread": round(0.05 * wide, 3), "sunlit": 0.55}

    def _brake(self, t, host, tip, F, sheet, smoke, r, floor) -> None:
        """The muzzle brake of a heavy gun: two tongues of gas out of its sides with their smoke, and the dust the blast lifts off the ground."""
        for yaw in (-28, 208):
            L, c, z = F * 0.55 * float(r.uniform(0.9, 1.1)), math.cos(math.radians(yaw)), -math.sin(math.radians(yaw))
            at = lambda d: (host, (round(tip[0] + c * d, 3), tip[1], round(tip[2] + 0.35 + z * d, 3)))
            self.add("card", t, 0.055, at(L / 2), "brake-gas", asset=sheet, axial=True, rotation=[0, yaw, 0], size=[[0, [L * 0.8, L * 0.5]], [0.017, [L, L * 0.66]], [0.055, [L * 1.1, L * 0.72]]], play=[[0, (int(r.integers(0, 4)) + 0.5) / 4, "constant"]], opacity=[[0, 1], [0.02, 0.9], [0.055, 0.3]], brightness=2.6, blend="additive", importance=7)
            if smoke > 0:
                i = self.smoke(t, 0.05, at(0.4), "gun", 0.5 * F, opacity=round(min(0.5, 0.07 * smoke), 3), count=50, way=(c, 0.02, z))
                next(q for q in self.layers if q["id"] == i)["lifeSeconds"] = 1.6
        if smoke > 0 and hasattr(self, "_place_at"):
            x, y, z = self._place_at(host, t)
            if y - floor < 9:
                self.smoke(t + 0.03, 1.8, (x, floor + 0.1, z), "ring", 2.6 * F, color="#A8998A", opacity=round(0.035 * min(1.5, smoke), 3), count=60)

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
            wide = (0.05 if kind == "shotgun" else 0.012 + 0.010 * min(i, 8)) * min(far, 45)
            x, y = (r.normal(0, 1, 2) * wide * 0.6) if n > 1 or kind == "shotgun" else (0, 0)
            self.bullet_hit(t + min(0.09, far / 1800), tuple(b + side * x + over * y), tuple(w), made or "concrete", {"pistol": 0.8, "smg": 0.8, "silenced": 0.8, "sniper": 1.9, "minigun": 1.3, "shotgun": 0.6}.get(kind, 1.0), full=j < 3, dust=0.8 if n < 3 else max(0.22, 1.5 / n))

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
            self.smoke(t, 0.06, off(0.15), "gun", 2.0 * S * much**0.5, color=grey, opacity=round(min(0.4, 0.17 * much * dust), 3), count=round(16 + 8 * much), way=n)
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
    def burning(self, at, seconds, where, size=5.0, smoke=1.0, light=1.0, spread=0.55, high=1.0, seed=1, wind=(0.6, 0, 0), ends=True) -> None:
        """SOMETHING BURNS, for real: tongues of simulated flame that never repeat side by side, black smoke that climbs and leans with the wind, embers, light that flickers on everything near. `size` = how wide the fire is in studs, `where` = its foot; it goes along when that moves. `ends=False` when a blast takes its place."""
        t, T = self.time(at), float(seconds)
        T = min(T, self.seconds - t - 0.02)
        r, w = stream(self.seed + seed + len(self.layers), "burning"), self._where(where)
        o = w.get("offset", [0, 0, 0])
        n = 2 + round(min(4, size / 3))
        up, down = min(0.5, T * 0.25), min(0.6, T * 0.25) if ends else 0.02
        for i in range(n):
            k = float(r.uniform(0.62, 1.0)) if i else 1.0
            H = size * 1.25 * k * high
            x, z = (float(q) * size * spread * (0.5 if i else 0) for q in r.uniform(-1, 1, 2))
            loops, q = T / float(r.uniform(0.75, 1.0)), float(r.random())
            self.add("card", t, T, (w["binding"], (round(o[0] + x, 3), round(o[1] + H * 0.46, 3), round(o[2] + z, 3))), "real-flame", asset=self.fire_sheet("flame", 3 + i % 2, 1.0), faceCamera=True, blend="alpha", play=[[0, round(1.001 + q, 3), "linear"], [T, round(1.001 + q + loops, 3)]],
                     size=[[0, [H * 0.5, H * 0.4]], [up, [H, H]], [T - down, [H, H]], [T, [H * 0.7, H * 0.4]]], opacity=[[0, 0], [up * 0.5, 1], [T - down, 1], [T, 0 if ends else 1]], brightness=1.55, zOffset=round(float(r.uniform(-0.2, 0.4)) * size * 0.3, 2), importance=8 - min(3, i))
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
        # one large fire of 36 moments that boils, tears and turns to soot, and a smaller one that bursts out beside it
        from . import blaze
        big, side = "fuel" if fuel else "tnt", float(r.choice([-1, 1]))
        for i, (k, late, dx, dz, seed) in enumerate(((1.0, 0.0, 0, 0, 3), (0.62, 0.035, 0.42, -0.10, 4))[: 2 if fuel else 1]):
            info, L, k = blaze.big_info(big, seed), T * (1.0 - 0.12 * i), S * k
            U = k / (0.80 * info[14]["wide"])  # studs to half a box
            foot = floor if low else y - 0.42 * U
            for part in range(4):
                q = info[9 * part:9 * part + 9] + info[9 * part + 9:9 * part + 10]
                t0, t1 = q[0]["at"] * L * (part > 0), q[-1]["at"] * L if part < 3 else L
                if t1 - t0 < 1e-3:
                    continue
                X = lambda m: x + side * dx * S * min(1.0, 0.4 + m["at"] * 2.5)
                size = [[round(max(0.0, m["at"] * L - t0) if n else 0, 4), [round(m["wide"] * U, 3)] * 2, "linear"] for n, m in enumerate(q)]
                way = [[a[0], [round(X(m) - x, 3), round(m["high"] * U + (0.30 * S * m["at"] ** 1.5 if fuel else 0), 3), round(dz * S, 3)], "linear"] for a, m in zip(size, q)]
                life, m0 = t1 - t0, part / 4
                play = [[a[0], (min(n, 8) + 0.5) / 9, "constant"] for n, a in enumerate(size) if n < 9]
                last = [[0, 1], [round(life * 0.35, 4), 0.95], [round(life, 4), 0]] if part == 3 else 1
                self.add("card", t + late * T + t0, life, (round(x, 3), round(foot, 3), round(z, 3)), "real-fireball", asset=self.asset("real-fire", 1024, kind=big, seed=seed, part=part, grid=3, lifetimeSeconds=round(life, 3)), faceCamera=True, blend="alpha", play=play, size=size, move=way, opacity=last,
                         brightness=[[0, round((2.2 if not part else 1.45) * min(1.6, power), 3)], [round(min(0.10, life * 0.6), 4), 1.5], [round(life, 4), 1.4 if part < 2 else 1.1]] if fuel else [[0, 2.0 if not part else 1.1], [round(life, 4), 1.1]], zOffset=round(i * 0.12 * S - behind, 2), importance=9 - i)
        # light: two white pictures, then the fire itself
        self.glow(t, 0.10, (x, y, z), S * 2.6, "#FFF1D6", 2.4 * power, 1.0, behind=S * 0.1)
        self.glow(t + 0.02, T * 0.55, (x, y + S * 0.1, z), S * 2.8, "#FF8A35", 0.6 * power, 0.45, behind=S * 0.3)
        self.light(t, T * 1.1, (x, y + S * 0.35, z), 8, min(60, S * 3.4), "#FFA050", [[0, 6.0 * power], [0.06, 5.0 * power], [T * 0.28, 2.4 * power], [T * 0.55, 0.9 * power], [T * 0.9, 0.2 * power], [T * 1.1, 0]])
        self.flash(t, 0.22 * power, 0.08, "#FFF3DC")
        # smoke with a body: the mushroom, and the column that stays
        if smoke > 0 and floor is not None and self.seconds - t > 0.8:
            c, d = ("#4A4543", "#0E0D0D") if fuel else ("#8E8880", "#2C2A28")
            if fuel:  # it grows out of the fire where that goes out, not beside it
                self.smoke(t + 0.22 * T, 4.2, (x, floor + S * 0.10, z), "column", S * 2.0, color="#2E2A28", shade="#0B0A0A", power=1.0, glow=0.9, count=150, floor=floor, soaks=0.3, opacity=round(min(0.9, 0.62 * smoke), 3))
            else:
                self.smoke(t + 0.08 * T, None, (x, floor, z), "burst", S * 2.3, color=c, shade=d, power=1.0, glow=1.2, count=120, floor=floor, soaks=0.55, opacity=round(min(0.95, 0.85 * smoke), 3))
            if fuel:
                self.smoke(t + 0.45 * T, min(2.6, self.seconds - t - 0.45 * T - 0.1), (x, floor + S * 0.2, z), "soot", S * 0.72, opacity=round(min(0.85, 0.75 * smoke), 3), count=100, wind=(1.2, 0, 0))
        if low:
            self.smoke(t + 0.02, 1.5 if fuel else None, (x, floor, z), "ring", S * (2.5 if fuel else 3.8), color=mix("#A79C8E", "#5E5954", 0.6 if fuel else 0), power=1.0 + 0.2 * power, count=70 if fuel else 90, floor=floor, opacity=0.10 if fuel else 0.5)
        # what flies
        rock = list(debris or (["#1E1D1D", "#3A3634", "#5A544E"] if fuel else ["#8A857D", "#6A655E", "#4A4642"]))
        if shards:
            self.debris(t, (x, y, z), round(24 + 16 * power), (0.10 * S**0.5 * 0.5, 0.42 * S**0.5 * 0.6), (S * 1.6, S * 4.6), 0.75, 62, (1.3, 2.4), floor=floor, radius=S * 0.12, colors=rock, spread=80, kind="splinter" if fuel else "mixed", material="Metal" if fuel else "Slate")
            for i in range(4 if fuel else 6):  # some of it burns and draws a line of smoke through the air
                a, up, v = 2 * math.pi * (i + float(r.uniform(-0.3, 0.3))) / 6, float(r.uniform(0.5, 1.25)), S * float(r.uniform(1.6, 2.8))
                far = self._throw((x, y + S * 0.1, z), (math.cos(a) * math.cos(up) * v, math.sin(up) * v, math.sin(a) * math.cos(up) * v), t, 40.0, floor or 0.0)
                n = self.smoke(t + 0.02, far[1] * 0.85, far[0], "streak", 0.12 * S + 0.8, color="#3A3532" if fuel else "#A29A90", opacity=0.26, count=90)
                n = next(l for l in self.layers if l["id"] == n)
                n["spread"], n["scatter"], n["pieceSize"] = round(n["spread"] * 2.4, 3), 0.9, [round(n["pieceSize"][0] * 0.8, 3), round(n["pieceSize"][1] * 1.3, 3)]  # torn, not a string of balls
        self.sparks(t, (x, y + S * 0.05, z), round(50 + 40 * power), (S * 1.6, S * 5.0), (0.35, 1.3), 0.10 + 0.006 * S, ["#FFF0C4", "#FFB347", "#FF7A22"], 34, None, (180, 180), 1.8, 3.6)
        if scorch and floor is not None and low:
            stay = self.seconds - t - 0.02
            self.add("card", t + 0.05, stay - 0.05, (x, floor + 0.05, z), "scorch", asset=self.paint("scorch", 1024, ["#000000", "#5A1604", "#FF6A1C", "#FFC062"], seed=2, glow=0.15), size=[[0, [S * 0.8] * 2, "expo-out"], [0.2, [S * 1.9] * 2], [stay - 0.05, [S * 1.9] * 2]], opacity=[[0, 0], [0.12, 0.95], [stay - 0.05, 0.95]], brightness=[[0, 1.6], [1.6, 1.0]], blend="alpha", lit=0.8, rotation=[0, round(float(r.uniform(0, 360)), 1), 0], importance=5)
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
