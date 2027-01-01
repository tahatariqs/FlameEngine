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
    "city-dusk": {**_R, "windows": 0.75, "sky": {"top": "#16233F", "horizon": "#CBA08A", "ground": "#1C1D24", "glow": 0.25, "clouds": {"cover": 0.46, "color": "#4A4C62", "light": "#DDB49A", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [-0.55, 0.30, -0.62], "color": "#F6B98C", "strength": 1.05, "shadow": True, "radius": 60, "follow": True},
                  "fill": {"sky": "#4A6088", "ground": "#1E1F24"}, "rim": {"dir": [-0.5, 0.3, -0.8], "color": "#E0A080", "strength": 0.55}, "fog": {"color": "#58606E", "density": 0.0014}, "floor": {"kind": "asphalt", "color": "#3C3B3E", "color2": "#D9A92E", "tile": 0, "gloss": 0.52, "reflect": 0.16, "blur": 0.03}},
    "city-golden": {**_R, "windows": 0.3, "sky": {"top": "#3A6D9E", "horizon": "#EED2A8", "ground": "#3A3734", "glow": 0.5, "clouds": {"cover": 0.45, "color": "#98A0AA", "light": "#FFE3C2", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [-0.30, 0.36, -0.88], "color": "#FFD9AC", "strength": 2.6, "shadow": True, "radius": 60, "follow": True},
                    "fill": {"sky": "#64809A", "ground": "#322E2A"}, "rim": {"dir": [-0.4, 0.4, -0.8], "color": "#FFD9B0", "strength": 0.35}, "env": 0.75, "fog": {"color": "#C4BBA9", "density": 0.0013}, "floor": {"kind": "asphalt", "color": "#444345", "color2": "#D9A92E", "tile": 0, "gloss": 0.34, "reflect": 0.02, "blur": 0.03}},
    "city-night": {**_R, "windows": 1.0, "bloom": {"strength": 0.20, "threshold": 0.9, "spread": 0.75}, "sky": {"top": "#070B16", "horizon": "#2B2A36", "ground": "#0C0B0E", "glow": 0.3, "stars": 0.15, "clouds": {"cover": 0.4, "color": "#14161F", "light": "#3B3640", "speed": 0.01, "scale": 0.8}}, "key": {"dir": [0.35, 0.8, 0.45], "color": "#93A8D6", "strength": 0.34, "shadow": True, "radius": 60, "follow": True},
                   "fill": {"sky": "#273049", "ground": "#1A1614"}, "rim": {"dir": [-0.4, 0.4, -1], "color": "#7E93C8", "strength": 0.35}, "fog": {"color": "#201D24", "density": 0.0034}, "floor": {"kind": "asphalt", "color": "#2E2E31", "color2": "#C79A2C", "tile": 0, "gloss": 0.7, "reflect": 0.28, "blur": 0.035}},
    "bank": {**_R, "sky": {"top": "#17181A", "horizon": "#26272A", "ground": "#141414"}, "key": {"dir": [0.30, 0.85, 0.45], "color": "#FFF1DC", "strength": 0.55, "shadow": True, "radius": 40}, "fill": {"sky": "#4C5360", "ground": "#2A2725"}, "fog": {"color": "#1C1D20", "density": 0.004},
             "floor": {"kind": "concrete", "color": "#77736C", "color2": "#5E5B56", "tile": 5, "gloss": 0.8, "reflect": 0.34, "blur": 0.012}},
}
# kind: flash (studs), light, smoke, shake, shots a second, the case it throws out
GUNS = {"pistol": (1.5, 2.0, 0.55, 0.12, 5.0, (0.055, 0.12)), "smg": (1.8, 1.4, 0.5, 0.12, 13.0, (0.055, 0.12)), "rifle": (2.8, 1.9, 0.8, 0.2, 10.0, (0.055, 0.24)), "shotgun": (4.4, 2.4, 1.5, 0.45, 1.1, (0.12, 0.38)), "sniper": (6.4, 2.0, 1.9, 0.7, 0.8, (0.11, 0.55)),
        "minigun": (4.4, 2.2, 0.9, 0.28, 30.0, (0.07, 0.30)), "silenced": (0.6, 0.4, 0.45, 0.05, 6.0, (0.055, 0.12))}
# its flash: the shape of `gun-gas`, prongs of its flash hider, how long the picture is in studs, seen from the front, up out of the top
SHOT = {"pistol": (0, 0, 1.75, 0.42, 0.35), "smg": (1, 3, 2.1, 0.42, 0), "rifle": (1, 5, 3.3, 0.46, 0), "shotgun": (0, 0, 4.8, 0.40, 0), "sniper": (2, 0, 6.0, 0.42, 0), "minigun": (1, 4, 4.0, 0.36, 0), "silenced": (0, 0, 0.8, 0.4, 0)}
WORDS = {"light": "pistol", "medium": "rifle", "heavy": "sniper", "ak": "rifle", "handgun": "pistol", "lmg": "minigun"}
# the gas of one shot as a cloud that rolls over and tears open: studs from the muzzle to its front, seconds, how thick
PUFF = {"pistol": (1.3, 0.62, 0.50), "smg": (2.0, 0.65, 0.45), "rifle": (2.7, 1.0, 0.45), "shotgun": (5.6, 1.4, 0.90), "sniper": (7.0, 1.7, 0.94), "minigun": (3.3, 0.75, 0.40), "silenced": (1.5, 0.85, 0.65)}
# made of: dust, chips, what the hole is painted as, sparks, how much dust
MADE = {"concrete": ("#B9B2A6", ["#8F8A82", "#6F6B65", "#A8A29A"], 0, 2, 1.25), "plaster": ("#E4E0D8", ["#D8D4CB", "#B8B2A8"], 0, 0, 1.2), "brick": ("#B47A62", ["#8E4A36", "#6E3828", "#A8604A"], 4, 1, 1.2), "metal": ("#8A8C90", [], 1, 46, 0.25), "wood": ("#B9966A", ["#A87C4C", "#7C5833", "#C79C68"], 3, 0, 0.6),
        "dirt": ("#8A6B4A", ["#5C452E", "#6E5438"], None, 0, 1.7), "sand": ("#D3BC92", ["#C2A878"], None, 0, 1.8), "glass": ("#E6F0F2", [], 2, 0, 0.12), "water": ("#E8F2F6", [], None, 0, 1.2), "asphalt": ("#77736E", ["#3A3A3C", "#55534F"], 0, 5, 1.0)}


def _round3(p) -> list:
    return [round(float(v), 3) for v in p]


class Real:
    """Mixed into `flame.kit.Scene`."""

    def fire_sheet(self, kind="fireball", seed=3, seconds=1.0) -> str:
        """REAL FIRE AS A MOVING PICTURE, simulated in three dimensions: "fireball" (burning fuel), "blast" (high explosive), "flame" (stands and licks up, repeats), "jet" (under pressure, repeats), "muzzle", "muzzle-star", "muzzle-front" (sixteen different gun
        flashes), "dirt" (earth thrown up; nearly white, give it the colour of the ground). For a card, a burst or a stream of your own."""
        return self.asset("real-fire", 1024, kind=kind, seed=seed, lifetimeSeconds=round(float(seconds), 3))

    # -- a place to look at it ------------------------------------------------------------------------------------------------
    def street(self, when="day", half=17.0, seed=1, lamps=True, far=260.0, walls=True, sun=None, colors=None, palms=True) -> None:
        """A CITY STREET for the preview when nobody gave the game's own map: asphalt with worn lines along Z, pavements, shops, house fronts with lit windows, palms (`palms=False` for a cold town), street lamps, towers far behind. `when`: "day", "golden" (the last hour of sun, warm and long shadows), "dusk" (blue, the lamps are on) or "night". `half` = half the width of the road.
        `sun` = the way to the sun as (x, y, z), low and behind the smoke is best; what looks the other way is in shade. `colors` = of the houses, pastels for a warm coast town. Nothing of it ships."""
        self._place = True
        self.world(f"city-{when}", floor={"tile": half, "y": 0.0}, **({"key": {"dir": list(sun)}} if sun else {}))
        r = stream(self.seed + seed, "street")
        side = 9.0
        self._fronts = half + side if walls else None  # where the shop windows are, for `s.car_explodes`
        if walls:  # the street ends somewhere: towers in the haze instead of a bare horizon
            for i in range(26):
                w, h, i = float(r.uniform(34, 62)), float(r.uniform(60, 190)) * (1.0 if abs(i % 13 - 6) > 1 else 0.7), i if i < 13 else i - 26
                self.prop(at=((i % 13 - 6) * 58 + float(r.uniform(-12, 12)), h / 2, (-far - 120 if i >= 0 else 250) + float(r.uniform(-90, 0) if i >= 0 else r.uniform(0, 90))), scale=(w, h, 40), color=str(r.choice(["#8E949C", "#A39C92", "#B7B1A6", "#7E868F"])), material="Facade")
        for x in (-1, 1):
            self.prop(at=(x * (half + side / 2), 0.2, -far * 0.3), scale=(side, 0.7, far * 1.6), color="#8C8A85", material="Concrete")
            self.prop(at=(x * (half + 0.3), 0.22, -far * 0.3), scale=(0.7, 0.8, far * 1.6), color="#A5A29C", material="Concrete")
            z = 130.0
            while walls and z > -far:
                w, h, d = float(r.uniform(26, 46)), float(r.choice([26, 32, 42, 58, 78])) * float(r.uniform(0.9, 1.1)), 30.0
                c = str(r.choice(["#A08A74", "#8D8F94", "#B4A48C", "#7C5B4C", "#6E7278", "#94765F", "#C2B8A6"] if colors is None else list(colors)))
                self.prop(at=(x * (half + side + d / 2 + float(r.uniform(0, 1.2))), h / 2, z - w / 2), scale=(d, h, w), color=c, material="BrickFacade" if r.random() < 0.4 else "Facade")
                self.prop(at=(x * (half + side + d / 2), h + 0.6, z - w / 2), scale=(d + 1.4, 1.2, w + 0.2), color="#5E5B57", material="Concrete")
                n, awn = max(1, int(w // 13)), ["#7A2E28", "#2F4A3E", "#38465C", "#B08A4A", "#8C8A84"]
                for q in range(n):  # blinds over some of the shops, leaning out over the pavement
                    if r.random() < 0.55:
                        self.prop(at=(x * (half + side - 1.5), 8.2, z - w * (q + 0.5) / n), scale=(3.6, 0.16, w / n * 0.72), turn=(0, 0, x * 20), color=str(r.choice(awn)), material="Fabric")
                if h > 30 and r.random() < 0.6:  # what stands on a roof
                    self.prop(at=(x * (half + side + 7), h + 3.2, z - w * float(r.uniform(0.3, 0.7))), scale=(6, 4.5, 7), color="#8A877F", material="Concrete")
                z -= w + 0.4
            if palms:
                for q in range(6, int(min(far, 210)), 34):
                    self._palm((x * (half + 3.4), 0.5, -q - 13 + (17 if x > 0 else 0) + float(r.uniform(-3, 3))), float(r.uniform(22, 30)), r)
            if lamps:
                for i, q in enumerate(range(8, int(min(far, 170)), 44)):
                    at = (x * (half + 1.6), -q + (22 if x > 0 else 0))
                    self.prop(at=(at[0], 9, at[1]), scale=(0.35, 18, 0.35), color="#2A2C30", material="Metal")
                    self.prop(at=(at[0] - x * 2.2, 18, at[1]), scale=(4.6, 0.25, 0.3), color="#2A2C30", material="Metal")
                    self.prop(at=(at[0] - x * 4.2, 17.8, at[1]), scale=(1.5, 0.18, 0.6), color="#FFE2B0", **({"glow": 3.0} if when != "day" else {}))
                    if when != "day" and i < 3:
                        self.set.setdefault("lamps", []).append({"at": [at[0] - x * 4.2, 16.6, at[1]], "range": 46, "color": "#FFC98A", "strength": {"night": 1.5, "golden": 0.2}.get(when, 0.8)})

    def _palm(self, at, high, r) -> None:
        """A street palm of the preview: a ringed trunk with a lean, a skirt of dry leaves, a crown that hangs."""
        x, y, z = at
        lean, way, n = float(r.uniform(0.02, 0.09)) * high, float(r.uniform(0, 2 * math.pi)), 13  # many short pieces: one sees a tapering trunk, not a stack of drums
        spine = lambda q: (x + math.cos(way) * lean * q * q, y + high * q, z + math.sin(way) * lean * q * q)
        for i in range(n):
            a, b = spine(i / n), spine((i + 1) / n)
            wide = 1.30 - 0.52 * (i / n) + 0.55 * math.exp(-4.0 * i / n * 3) + (0.05 if i % 2 else 0)
            self.prop(at=tuple((p + q) / 2 for p, q in zip(a, b)), scale=(wide, high / n * 1.04, wide), color="#75685A", material="Bark", shape="Cylinder", turn=(math.degrees((b[2] - a[2]) / (high / n)), 0, -math.degrees((b[0] - a[0]) / (high / n))), sways=[*_round3(at), round(0.10 * ((i + 0.5) / n) ** 2, 4)])
        cx, cy, cz = spine(1.0)
        self.prop(at=(cx, cy - 0.9, cz), scale=(2.1, 2.6, 2.1), color="#6E5B3C", material="Leaves", shape="Ball", sways=[*_round3(at), 0.10])
        for i in range(26):
            yaw, up = 2 * math.pi * i / 26 + float(r.uniform(-0.15, 0.15)), float(r.uniform(-0.25, 0.95))
            long, p, give = float(r.uniform(1.5, 1.95)), [cx, cy + 0.2, cz], 0.75 + 0.5 * ((i * 0.618) % 1)
            c = str(r.choice(["#3E5628", "#4A6430", "#364B26"])) if up > -0.1 else "#8A7A48"
            for k in range(6):
                a = up - 0.33 * k
                d = (math.sin(yaw) * math.cos(a), math.sin(a), math.cos(yaw) * math.cos(a))
                self.prop(at=tuple(p[j] + d[j] * long / 2 for j in range(3)), scale=((0.5, 1.7, 2.1, 2.0, 1.6, 0.8)[k], 0.04, long * 1.04), color=c, material="Frond", turn=(-math.degrees(a), math.degrees(yaw), 0), sways=[*_round3(at), 0.10, *_round3((cx, cy, cz)), round((0.8 + 0.07 * k) * give, 3)])
                p = [p[j] + d[j] * long for j in range(3)]

    def vault(self, wide=46.0, high=20.0, deep=60.0, hole=None, z=-22.0) -> None:
        """THE VAULT OF A BANK for the preview: a stone back wall at `z` with a steel frame, walls of deposit boxes, a polished floor, a ceiling with lamps. `hole` = (width, height) of an opening in the back wall, for a vault door."""
        self._place = True
        self.world("bank")
        wall = lambda at, size, c="#77746E": self.prop(at=at, scale=size, color=c, material="Concrete")
        w, h = hole or (0, 0)
        if hole:
            for x in (-1, 1):
                wall((x * (wide / 2 + w / 2) / 2, high / 2, z - 1.5), ((wide - w) / 2, high, 3))
            wall((0, (high + h) / 2, z - 1.5), (w, high - h, 3))
            wall((0, high / 2, z - 26), (wide, high, 1), "#3A3A3C")
            self.prop(at=(0, 0.02, z - 14), scale=(wide, 0.1, 24), color="#4A4A4C", material="Concrete")
            for x in (-1, 1):  # what is worth it: more boxes in there
                self.prop(at=(x * (w / 2 + 2.6), high / 2, z - 14), scale=(0.6, high, 22), color="#A8A9AC", material="Lockers")
            self.set.setdefault("lamps", []).append({"at": [0, high * 0.62, z - 12], "range": 30, "color": "#DDE8FF", "strength": 1.1})
        else:
            wall((0, high / 2, z - 1.5), (wide, high, 3))
        for x in (-1, 1):
            wall((x * (wide / 2 + 0.5), high / 2, z + deep / 2), (1, high, deep + 6), "#6E6B66")
            self.prop(at=(x * (wide / 2 - 0.35), 7.6, z + deep / 2 + 1.5), scale=(0.7, 13.75, deep), color="#A8A9AC", material="Lockers")
            self.prop(at=(x * (wide / 2 - 0.45), 0.35, z + deep / 2 + 1.5), scale=(1.1, 0.7, deep), color="#3B3C40", material="Metal")
            self.prop(at=(x * (wide / 2 - 0.45), 14.8, z + deep / 2 + 1.5), scale=(1.1, 0.6, deep), color="#3B3C40", material="Metal")
            self.prop(at=(x * (wide / 2 - 0.5), high / 2, z + 0.5), scale=(1.4, high, 1.4), color="#4A4B50", material="Metal")
            self.prop(at=(x * (wide / 2 + (w or 0) / 2 + 2) / 2, 0.4, z + 0.12), scale=((wide - (w or 0)) / 2 - 2, 0.8, 0.3), color="#2E2F33", material="Metal")
        wall((0, high + 0.5, z + deep / 2 - 12), (wide + 2, 1, deep + 30), "#55534F")
        for q in (6, 26):
            for x in (-0.26, 0.26):
                self.prop(at=(x * wide, high - 0.12, z + q), scale=(7, 0.2, 1.0), color="#FFF3DE", glow=2.2)
                self.set.setdefault("lamps", []).append({"at": [x * wide, high - 1.6, z + q], "range": 44, "color": "#FFF0DA", "strength": 1.25})

    # -- guns -----------------------------------------------------------------------------------------------------------------
    def _case(self, size) -> str:
        from .sculpt import Model
        r, L = size[0] / 2, size[1]
        m = Model(3)
        m.part("brass", "#C9973A").revolve([(0, -L / 2), (r, -L / 2), (r, -L * 0.42), (r * 0.86, -L * 0.40), (r * 0.86, -L * 0.36), (r, -L * 0.33), (r, L * 0.28), (r * 0.74, L * 0.36), (r * 0.74, L / 2), (0, L / 2)], around=12, smooth=False)
        m.part("mouth", "#15110C").revolve([(0, L * 0.5 - 0.002), (r * 0.62, L * 0.5 - 0.002), (r * 0.62, L * 0.5 + 0.004), (0, L * 0.5 + 0.004)], around=12, smooth=False)  # it is empty: a dark mouth
        return self.sculpt(f"case-{round(size[0] * 100)}-{round(L * 100)}", m)

    def _sheet_metal(self) -> list:
        """Torn pieces of sheet metal: bent, with rags at the edge."""
        from .sculpt import Model
        out = []
        for i, wide in enumerate((0.55, 0.30, 0.80)):
            r, m = stream(40 + i, "scrap"), Model(40 + i)
            m.part("tin", "#FFFFFF")
            for k in range(3):
                a = float(r.uniform(-0.7, 0.7))
                m.feather((float(r.uniform(-0.1, 0.1)), float(r.uniform(-0.08, 0.08)), -0.5 + 0.22 * k), (math.sin(a), float(r.uniform(-0.35, 0.35)), math.cos(a)), (float(r.uniform(-0.5, 0.5)), 1, 0), float(r.uniform(0.5, 0.8)), wide * float(r.uniform(0.6, 1.1)))
            out.append(self.sculpt(f"scrap-{i + 1}", m))
        return out

    def gunfire(self, at, gun, kind="rifle", shots=1, rate=None, target=None, made=None, normal=None, flash=1.0, smoke=1.0, cases=True, tracers=True, kick=True, floor=0.0, light=1.0, brake=None, flash_art=None, wind=(0.7, 0.1, 0.2), held=True, hits=True, lasts=1.0) -> list:
        """A GUN IS FIRED, as a camera sees it: a flash that is another one every shot and gone after two pictures, its light on everything round it, sparks, thin grey smoke that shoots out, slows down and hangs, the empty case that flies out of the side and rings on the
        floor, a tracer, the kick of the gun, and a last thread of smoke out of the barrel. `gun` = what `s.gun(...)` gave, or a place whose front (-Z) is the way it shoots, or (place, (x, y, z)) of the muzzle. `kind`: "pistol", "smg", "rifle", "shotgun", "sniper", "minigun", "silenced"
        ("light", "medium", "heavy" work too). `shots` at `rate` a second. `target` = where they land, `made` = what stands there ("concrete", "metal", "wood", "glass", "dirt", "water"): every shot leaves its hole.
        `brake` = two more tongues of gas out of the sides and dust off the road (a sniper does it by itself). `flash_art` = a sheet of their own for the flash (2 x 2 shots, muzzle at the left). `flash`, `smoke`, `light` 1 = as it is, 0.5 half, 2 double. `lasts` = how long the smoke hangs in the air: 1 about a second or two, 2 twice as long. `held` = a person holds the gun and takes the kick (`s.shooter` for another look; False = only the gun). `hits=False` = this shot is aimed at `target` but leaves no mark (the next shot of the film shows it). Gives back the moments of the shots."""
        kind = WORDS.get(kind, kind)
        if kind not in GUNS:
            raise FlameError(f"There is no gun '{kind}'.", "unknown-kind", fix="Use one of " + ", ".join([*GUNS, *WORDS]))
        F, L, S, Q, fast, brass = GUNS[kind]
        shape, prongs, long, front, top = SHOT[kind]
        F, t0, rate = F * flash, self.time(at), float(rate or fast)
        long *= flash
        if isinstance(gun, dict):
            host, tip, port = gun["binding"], gun["muzzle"], gun.get("port")
        else:
            w = self._where(gun)
            host, tip, port = w["binding"], tuple(w.get("offset", (0, 0, 0))), None
        if held and isinstance(gun, dict) and not gun.get("hands") and gun.get("kick", True) and host not in getattr(self, "_moved", ()):
            self.shooter(gun, kind, floor)
        r = stream(self.seed + len(self.layers), "gunfire")
        nose = gun["slide"] if isinstance(gun, dict) and gun.get("slide") and gun.get("nose") else host  # a barrel end that goes back with the slide takes its flash along
        spot = lambda d=0.0, up=0.0: (nose, (tip[0], tip[1] + up, tip[2] - d))
        when = [round(t0 + i / rate, 4) for i in range(int(shots))]  # a gun runs like a clock
        gas = lambda n, k=shape, size=1024: self.flipbook("gun-gas", size, 2, 0.1, "ember", seed=n, kind=float(k), prongs=float(prongs if k == shape else 0))
        two = len(when) > 2
        fired = self.__dict__.setdefault("_fired", {})
        first = fired.get(kind, 0)  # shots of the same gun before this call: they go on where those ended
        fired[kind] = first + len(when)
        sheets = [flash_art] if flash_art else [gas(n) for n in ((3, 12, 7, 9) if len(when) > 4 or first > 3 else (3, 12) if two or first or kind == "sniper" else (3,))] if flash_art is None else []
        ahead = [gas(n, 4, 512) for n in ((4, 9) if two else (4,))]
        few = max(1, math.ceil(len(when) / 12))  # a long burst repeats itself in the parts nobody can count
        brake = kind == "sniper" if brake is None else brake
        for i, t in enumerate(when):
            k = float(r.uniform(0.86, 1.12)) * (float(r.uniform(0.40, 0.6)) if two and i and kind in ("rifle", "smg", "minigun") and r.random() < 0.22 else 1.0)  # now and then hardly any flash, as with a real flash hider
            if sheets:
                self._gas(t, spot, sheets[(first + i) % len(sheets)], ahead[(first + i) % len(ahead)], (first + i) // len(sheets) % 2, long * k, front, flash_art is None, 1.0 / rate, r)
                if top:
                    self._jet(t, (nose, tip), gas(5, 3, 512), i % 2, top * long / 2, (0.0, 1.0, 0.12), r)
                self.add("card", t, 0.05, spot(long * 0.25), "muzzle-glow", asset=self.glow_art, faceCamera=True, size=[round(long * 2.2, 3)] * 2, opacity=[[0, 0.30], [0.05, 0.06]], color="#FF9A48", brightness=0.9 * light, importance=5)
            self.add("light", t, 0.1, (host, (round(tip[0] + 0.3 + 0.10 * long, 3), round(tip[1] + 0.2, 3), round(tip[2] - 0.15 * long, 3))), "muzzle-light", brightness=[[0, round(6.4 * L * light, 3)], [0.034, round(3.4 * L * light, 3)], [0.05, round(1.3 * L * light, 3)], [0.1, 0]], range=round(min(34, 13 + 3.2 * F), 1), color="#FFB066", shadows=True, importance=7)
            if i % few == 0 or i == 0:
                self.add("burst", t, None, spot(0.1), "powder", asset=self._spark_art, count=round((7 + 5 * F) * (0.3 if kind == "silenced" else 1)), lifetimeSeconds=[0.02, 0.12], speed=[14, 120], spreadDegrees=[24, 24], rotation=[-90, 0, 0], drag=5, size=[[0, 0.34 * F**0.4], [1, 0.10]], squash=0.22, orientation="VelocityParallel", color=[[0, "#FFF2CC"], [1, "#FF9A3A"]], brightness=3.4, lightEmission=1, lightInfluence=0, importance=4)
                if rate < 6 or i % 2 == 0 or i == len(when) - 1:  # a burst: every second shot its cloud, they overlap
                    self._gun_smoke(t, spot, kind, smoke, lasts, wind)
            if brake:
                self._brake(t, host, tip, long, gas(5, 3) if flash_art is None else flash_art or None, i % 2, smoke, r, floor, wind)
            if tracers and kind != "silenced" and (i % 3 == 0 or rate < 4):
                self._tracer(t, host, tip, target, 2 if kind != "sniper" else 3)
            if cases and port:
                late = 0.40 if kind == "shotgun" else 0.05 if kind == "sniper" else 0.02  # a shotgun has to be pumped first
                self.add("debris", t + late, None, (host, port), "case", asset=self._case(brass), material="Metal", count=1, sizeRange=[brass[1], brass[1]], keepShape=True, originRadius=0.02, speed=[9, 13], spreadDegrees=16, direction=[0.86, 0.60, 0.22], outward=0, gravity=60, drag=0.1, floor=self._down(host, port, floor, t), spin=[700, 1500], lifetimeSeconds=[4.5, 5.5], fadeFraction=0.04, tint=["#7C6238"], ending="shrink", importance=5)
            if target is not None and hits:
                self._lands(t, i, len(when), host, target, made, normal, kind, r)
        if rate < 5:  # every shot is a kick of its own, by calibre; a burst is one long rattle
            for t in when:
                self.shake(t, Q * 2.2, 0.26 if Q < 0.3 else 0.42)
        else:
            self.shake(t0, Q * 1.8, 0.14 + (shots - 1) / rate)
        end = when[-1]
        old = self.__dict__.setdefault("_wisps", {}).pop(host, None)
        for q in self.layers if old else ():  # the next shot blows it away
            if q["id"] == old[1]:
                q["lifeSeconds"] = round(min(q["lifeSeconds"], max(0.25, when[0] - old[0] - 0.22)), 3)
                q["durationSeconds"] = round(max(0.05, min(q["durationSeconds"], when[0] - old[0] - 0.22 - q["lifeSeconds"] * 0.5)), 3)
        if old and when[0] - old[0] < 1.6:  # it is fired again: only the last shot leaves a thread
            self.layers[:] = [q for q in self.layers if q["id"] != old[1]]
        if smoke > 0:  # what is left in the barrel: a thin thread
            self._wisps[host] = end, self.smoke(end + 0.22, (0.6 + 0.12 * F) * float(lasts), spot(), "gun-wisp", max(0.24, 0.18 + 0.035 * F), opacity=round(min(0.045, 0.020 + 0.0025 * min(shots, 10)) * min(1.5, smoke) * 0.6, 3), count=300, wind=tuple(0.5 * x for x in wind))
        if kick and isinstance(gun, dict) and gun.get("kick", True):
            self._kicks(host, when, {"pistol": (0.18, 13), "smg": (0.10, 3), "rifle": (0.16, 3.2), "shotgun": (0.42, 11), "sniper": (0.62, 9), "minigun": (0.05, 0.8), "silenced": (0.10, 6)}[kind], rate, r)
            self._braced(gun, when, min(0.32, 0.8 / rate))
        if isinstance(gun, dict) and gun.get("slide") and (gun["slide"] not in getattr(self, "_moved", ()) or gun["slide"] in self.__dict__.setdefault("_kicked", set())):  # it flies back and shuts again within three pictures
            back, T = gun["back"], min(0.115, 0.9 / rate)
            late = 0.40 if kind == "shotgun" else 0.0
            keys = [(0, (0, 0, 0), "constant")]
            for t in when:
                q = t - when[0] + late
                keys += [(round(q + 0.012, 4), (0, 0, 0), "ease-out"), (round(q + 0.36 * T, 4), (0, 0, back), "linear"), (round(q + 0.55 * T, 4), (0, 0, back * 0.96), "ease-in"), (round(q + T, 4), (0, 0, 0), "constant")]
            self.__dict__.setdefault("_kicked", set()).add(gun["slide"])
            self.move(gun["slide"], when[0], keys)
        return when

    def _down(self, host, port, floor, t) -> float:
        """How far below a spot of something the floor lies at a moment."""
        try:
            return round(floor - (self._place_at(host, t)[1] + port[1]) + 0.05 + port[1] - port[1], 3)
        except Exception:
            return round(floor - port[1], 3)

    def _gun_smoke(self, t, spot, kind, much, lasts=1.0, wind=(0.7, 0.1, 0.2)) -> None:
        """The cloud of one shot; every flash that comes after it lights it."""
        if much <= 0:
            return
        long, life, op = PUFF[kind]
        k = float(stream(self.seed + len(self.layers), "puff").uniform(0.88, 1.14))
        self._puff(t, spot(), [0, 90, 0], long * k * float(much) ** 0.35, life * float(much) ** 0.25 * float(lasts) * (0.9 + 0.2 * k), min(0.95, op * float(much) ** 0.5), "#A9ABAE", up=0.10, wind=wind)
        if long > 4.5:  # a big charge: a dense heart in the thin cloud
            self._puff(t, spot(), [0, 90, 0], long * k * 0.62 * float(much) ** 0.35, life * 0.85 * float(lasts), min(0.95, op * float(much) ** 0.5), "#9C9EA2", up=0.06, wide=0.8, wind=wind)

    def _puff(self, t, at, turn, long, life, opacity, color, up=0.0, wide=1.0, bright=1.0, kind="shot", wind=(0, 0, 0)) -> None:
        """Gas or dust that is blown out of one spot toward the X of `turn`: 36 moments of a lit volume, laid into the world where it was born. It stops in the air, rolls over and opens until only strands are left; it does not fade as a whole. All four sheets begin together, so that what threw it out may move on."""
        from . import blaze
        self.__dict__.setdefault("_puffs", 0)
        self._puffs += 1
        seed = blaze.BIG[kind][self._puffs % len(blaze.BIG[kind])]
        info, life = blaze.big_info(kind, seed), round(min(float(life), self.seconds - t - 0.01), 3)
        if life < 0.1:
            return
        host, tip = at
        from .xform import euler_yxz
        M = np.array(euler_yxz(turn))
        X, blown = M[:, 0], M.T @ (np.array(wind, float) * life)
        spot = (host, tuple(round(float(tip[i] + X[i] * long * 0.485), 3) for i in range(3)))
        grow = 1.25
        opens = ((0.0, 0.34, 0.22), (0.05, 0.66, 0.48), (0.14, 0.90, 0.80), (0.30, 1.0, 1.0), (1.0, grow, grow + 0.12))  # it shoots out long and thin and opens afterwards: (share of its life, how far, how high)
        size = [[round(q * life, 4), [round(long * a, 3), round(long * wide * b, 3)], "linear"] for q, a, b in opens]
        way = [[round(q * life, 4), [round(long * (a - 1) * 0.485 + (long * 0.03 + float(blown[0])) * q, 3), round((long * up + float(blown[1])) * q, 3), round(float(blown[2]) * q, 3)], "linear"] for q, a, _ in opens]
        first = 1  # the first nine moments are one round fist: it begins with the torn cloud, small, and that opens
        zero = info[9 * first]["at"]
        info = [{**m, "at": max(0.0, (m["at"] - zero) / (1 - zero))} for m in info]
        for part in range(first, 4):
            q = info[9 * part:9 * part + 9]
            t0, t1 = q[0]["at"] * life * (part > first), info[9 * part + 9]["at"] * life if part < 3 else life
            if t1 - t0 < 0.004:
                continue
            seen = ([[0, 0, "constant"]] if part > first else []) + [[round(t0, 4), round(opacity, 3), "constant"], [round(t1, 4), 0, "constant"]]
            play = [[round(m["at"] * life, 4) if part > first or n else 0, (n + 0.5) / 9, "constant"] for n, m in enumerate(q)]
            if part > first:
                play = [[0, 0.5 / 9, "constant"], *play]
            self.add("card", t, life, spot, "gas", space="world", asset=self.asset("real-fire", 1024, kind=kind, seed=seed, part=part, grid=3, lifetimeSeconds=1), axial=True, rotation=list(turn), blend="alpha", play=play, size=size, move=way, opacity=seen, color=color, brightness=round(bright, 3), lit=0.92, zOffset=-0.45 if kind == "shot" else 0.05, importance=7)  # the gas of a gun goes behind the gun and behind its flash: a barrel is never seen through
            if kind == "shot":  # looked at along the barrel, over the shoulder of whoever shoots, that picture is a line: there one sees the same cloud from its end
                self.add("card", t, life, spot, "gas-end", space="world", asset=self.asset("real-fire", 1024, kind="puff", seed=3, part=part, grid=3, lifetimeSeconds=1), faceCamera=True, spin=round(float(self._puffs * 137.5 % 360) if self._puffs % 2 else 0.0, 1), blend="alpha", play=play, size=[[a, [q[1]] * 2, *z] for a, q, *z in size], move=way, opacity=[[a, round(b * 0.62, 3), *z] for a, b, *z in seen], color=color, brightness=round(bright, 3), lit=0.92, zOffset=-0.3, importance=6)

    def _gas(self, t, spot, sheet, ahead, pick, long, front, own, gap, r) -> None:
        """The flash itself: one white-hot picture and one torn, orange one, each exactly a picture of film long, then nothing."""
        F = min(1 / 30, 0.4 * gap)
        for n in (0, 1) if own else (0,):
            L, tall = long * (1 if not n else 0.42), float(r.uniform(0.82, 1.15))  # the second picture is only what is left at the muzzle
            still = [[0, (2 * pick + n + 0.5) / 4 if own else (int(r.integers(0, 4)) + 0.5) / 4, "constant"]]
            grows = ((0.0, 0.84, 0.80, 3.2, "#FFFFFF"), (F / 2, 1.08, 1.10, 2.7, "#FFE3BE")) if own and not n else ((0.0, 1.0, 1.0, 2.3 if n else 1.9, "#FFC48A" if n else "#FFFFFF"),)  # at 60 pictures a second it is another one in each: small and white, then larger and warmer; what is left at the muzzle is small, orange and still brighter than any wall
            for late, k, wide, power, c in grows:
                q = L * k
                self.add("card", t + n * F + late, F / len(grows) if own else 0.04, spot(q * 0.485), "muzzle-flash", asset=sheet, axial=True, pick=True, rotation=[0, 90, 0], play=still, size=[round(q, 3), round(L * tall * wide, 3)], opacity=1.0 if not n else 0.8, color=c, brightness=power, blend="additive", zOffset=0.12, importance=9)
            f = long * front * (1 if not n else 0.5)
            self.add("card", t + n * F, F, spot(long * 0.06), "muzzle-front", asset=ahead, faceCamera=True, pick=True, play=[[0, (2 * pick + n + 0.5) / 4, "constant"]], size=[round(f, 3)] * 2, spin=round(float(r.uniform(-180, 180)), 1), opacity=0.8 if not n else 0.35, brightness=1.6, blend="additive", zOffset=0.16, importance=8)

        if own and long > 4.0 and gap > 0.2:  # a heavy charge goes out dark red inside its own smoke, it is not switched off
            q = long * 0.62
            self.add("card", t + 2 * F, 1.4 * F, spot(q * 0.66), "muzzle-flash-out", asset=sheet, axial=True, pick=True, rotation=[0, 90, 0], play=[[0, (2 * pick + 1.5) / 4, "constant"]], size=[[0, [round(q, 3), round(q * 0.9, 3)]], [round(1.4 * F, 4), [round(q * 1.1, 3), round(q, 3)]]], opacity=[[0, 0.75], [round(1.4 * F, 4), 0.25]], color="#FF9A58", brightness=0.5, blend="additive", zOffset=0.05, importance=6)

    def _jet(self, t, at, sheet, pick, long, way, r) -> None:
        """A tongue of the same gas that leaves another way than the shot: out of the side of a brake, or up."""
        from .xform import euler_of
        host, tip = at
        x = np.array(way, float) / math.dist(way, (0, 0, 0))
        z = np.cross(x, (0, 1, 0)) if abs(x[1]) < 0.9 else np.array([0, 0, 1.0]) - x * x[2]
        z /= np.linalg.norm(z)
        turn = [round(float(v), 2) for v in euler_of(np.stack([x, np.cross(z, x), z], 1))]
        for n in (0, 1):
            L = long * float(r.uniform(0.9, 1.1)) * (1 if not n else 0.45)
            self.add("card", t + n / 30, 1 / 30, (host, tuple(round(tip[i] + x[i] * L * 0.485, 3) for i in range(3))), "side-gas", asset=sheet, axial=True, pick=True, rotation=turn, play=[[0, (2 * pick + n + 0.5) / 4, "constant"]], size=[round(L, 3)] * 2, opacity=1.0 if not n else 0.7, color="#FFFFFF" if not n else "#FFC48A", brightness=1.7, blend="additive", zOffset=0.1, importance=8)

    def _brake(self, t, host, tip, long, sheet, pick, smoke, r, floor, wind=(0.7, 0.1, 0.2)) -> None:
        """The muzzle brake of a heavy gun: two tongues of gas out of its sides with their smoke, and the dust the blast lifts off the ground."""
        F = long * 0.8
        for side in (1, -1):
            big = float(r.uniform(0.80, 1.15)) * (1.0 if side > 0 else 0.74)  # never twins; the brake throws them back toward the shooter
            way = (side * 0.84, float(r.uniform(0.02, 0.22)), float(r.uniform(0.38, 0.62)))
            if sheet:
                self._jet(t, (host, (tip[0] + side * 0.12, tip[1], tip[2] + 0.25)), sheet, pick, long * 0.52 * big, way, r)
            if smoke > 0:
                self._puff(t, (host, (round(tip[0] + side * 0.12, 3), tip[1], round(tip[2] + 0.25, 3))), [0, round(math.degrees(math.atan2(-way[2], way[0])), 1), 0], 0.62 * F * big, 0.55 + 0.15 * big, min(0.9, 0.65 * smoke**0.5), "#A9ABAE", up=0.10, wide=float(r.uniform(0.62, 0.85)), wind=wind)
        if smoke > 0 and hasattr(self, "_place_at"):
            x, y, z = self._place_at(host, t)
            if y - floor < 2.6:  # only a gun that lies low lifts dust off the road
                self.smoke(t + 0.03, 1.8, (x, floor + 0.1, z), "ring", 3.4 * F, color="#A8998A", soaks=0.35, opacity=round(0.02 * min(1.5, smoke), 3), count=50)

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
        kicked = self.__dict__.setdefault("_kicked", set())
        if b is None or host in getattr(self, "_moved", ()) and host not in kicked:
            return
        kicked.add(host)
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

    def _skin_hit(self, a, b, t, host):
        """The first model of the scene on the way of a shot, a little past its target too."""
        a, b = np.array(a, float), np.array(b, float)
        end, best = b + (b - a) / max(float(np.linalg.norm(b - a)), 1e-6) * 12.0, None
        for name, m in self.__dict__.get("_given", {}).items():
            if name == host or "muzzle" in m or m.get("gun"):
                continue
            c = np.array(self._place_at(name, t), float)
            if max(np.linalg.norm(np.clip(b - c, m["low"], m["high"]) - (b - c)), 0) > 6:
                continue
            got = self.surface(name, a, end, t)
            if got:
                far = float(np.linalg.norm(np.array(got[0][1]) + c - a))
                if best is None or far < best[0]:
                    best = (far, got)
        return best and best[1]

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
        aimed = normal is None and self._skin_hit(a, tuple(b), t, host)  # somebody aims at a car: a round that would pass beside it hits it a little further in, or its hole hangs in the air
        for j in range(8 if kind == "shotgun" else 1):
            wide = (0.05 if kind == "shotgun" else 0.012 + 0.010 * min(i, 8)) * min(far, 45)
            x, y = (r.normal(0, 1, 2) * wide * 0.6) if n > 1 or kind == "shotgun" else (0, 0)
            spot, out = tuple(b + side * x + over * y), tuple(w)
            on = None if normal is not None else self._skin_hit(a, spot, t, host) or aimed and next((g for q in (0.6, 0.3) if (g := self._skin_hit(a, tuple(b + (side * x + over * y) * q), t, host))), aimed)
            if on:  # a car stands there: the shot sits on its sheet metal, whichever way that bends
                spot, out = on
            self.bullet_hit(t + min(0.09, far / 1800), spot, out, made or "concrete", {"pistol": 0.8, "smg": 0.8, "silenced": 0.8, "sniper": 1.9, "minigun": 1.3, "shotgun": 0.6}.get(kind, 1.0), full=j < 3, dust=0.8 if n < 3 else max(0.22, 1.5 / n))

    def bullet_hit(self, at, where, normal=(0, 0, 1), made="concrete", size=1.0, hole=True, full=True, dust=1.0, color=None) -> None:
        """A BULLET HITS SOMETHING, by what it is made of: "concrete", "brick", "plaster", "asphalt" spit dust and chips; "metal" throws sparks that skip; "wood" splinters; "glass" cracks like a web and drops bits; "dirt" and "sand" jump up in a fountain; "water" splashes. It leaves the hole
        that belongs to it (`hole=False` for none). `normal` = the way the surface looks. `size` 0.8 a pistol, 1 a rifle, 2 a heavy gun. `dust` 0 to 2 = how much of it, `color` = the colour of your own wall, so that the dust fits it."""
        from .kit import _aim, _round, mix, np_unit
        if made not in MADE:
            raise FlameError(f"There is no surface '{made}'.", "unknown-kind", fix="Use one of " + ", ".join(MADE))
        grey, chips, art, hot, much = MADE[made]
        t, S, n = self.time(at), float(size), np_unit(normal)
        w = self._where(where)
        o = w.get("offset", [0, 0, 0])
        off = lambda k: (w["binding"], tuple(round(o[i] + n[i] * k, 3) for i in range(3)))
        r = stream(self.seed + len(self.layers), "bullet")
        grey = mix(color, "#CFCAC2", 0.35) if color else mix(grey, "#8F8A84", 0.0 if made in ("dirt", "sand", "glass", "water", "metal") else 0.45)  # dust is paler than what it came from
        H = 0.85 * (3.0 if made in ("dirt", "sand") else 4.2 if made == "water" else 2.5) * S * (0.6 + 0.4 * much)
        x = np.array(n, float)
        z = np.cross(x, (0, 1, 0)) if abs(x[1]) < 0.9 else np.array([0, 0, 1.0])
        z /= np.linalg.norm(z)
        from .xform import euler_of
        face = [round(float(v), 2) for v in euler_of(np.stack([x, np.cross(z, x), z], 1))]
        if much > 0.3 and made in ("dirt", "sand", "water"):  # a fountain
            for i in range(2 if full else 1):  # seen from the side it is a fountain
                T, k = float(r.uniform(0.34, 0.5)) * S**0.3 * (0.8 + 0.3 * much), 1.0 if not i else 0.72
                self.add("card", t + 0.012 * i, T, off(H * k * 0.47), "bullet-dust", asset=self.fire_sheet("dirt", 3 + (len(self.layers) + i) % 2, T), axial=True, rotation=face, spin=-90 if not i else 90, size=[[0, [H * k * 0.7] * 2, "expo-out"], [T * 0.4, [H * k] * 2], [T, [H * k * 1.12] * 2]] if not i else [[0, [H * k * 0.7] * 2, "expo-out"], [T, [H * k * 1.1] * 2]], opacity=[[0, min(1.0, 0.95 * dust**0.5)], [T * 0.5, min(1.0, 0.40 * dust**0.5)], [T, 0]], color=mix(grey, "#FFFFFF", 0.12 if i else 0.0), brightness=1.0, blend="alpha", lit=0.9, zOffset=0.1, importance=7) if not i else None
            i = self.smoke(t, 0.05, off(0.10), "gun", 1.7 * S**0.8 * much**0.5, color=grey, soaks=0.6, opacity=round(min(0.3, 0.085 * much * dust), 3), count=round(110 + 30 * much), way=n)  # many thin pieces: a jet that tears, not a row of balls
            next(q for q in self.layers if q["id"] == i).update({"lifeSeconds": round(1.05 * S**0.25, 3), "launch": [round(float(q) * 17 * S**0.4, 3) for q in n], "scatter": 0.42, "spread": 0.05, "pieceSize": [round(0.10 * S**0.7, 3), round(1.05 * S**0.6 * much**0.5, 3)], "shadow": 0.08})
        elif much > 0.3:  # a jet of fine dust that rolls over, opens and sinks; bare steel gives none
            self._puff(t, off(0.04), face, 2.7 * S * much**0.5 * min(1.25, max(0.4, dust) ** 0.35), 0.75 * S**0.3, min(0.95, 0.80 * dust**0.5), mix(grey, "#FFFFFF", 0.06), up=-0.05, wide=float(r.uniform(0.85, 1.1)), bright=1.35, kind="hit")
            if full:  # the first grit stands closer to the wall
                self._puff(t, off(0.02), face, 1.5 * S**0.7 * much**0.5, 0.42 * S**0.3, min(0.95, 0.8 * dust**0.5), grey, up=-0.06, wide=1.25, bright=1.25, kind="hit")
        if chips and full:
            self.debris(t, off(0.1), round(12 + 13 * S), (0.02, 0.035 + 0.03 * S), (24, 90), 0.45, 75, (0.6, 1.1), floor=0.0, radius=0.08, colors=chips, spread=62, kind="splinter" if made == "wood" else "mixed", material="Wood" if made == "wood" else "Slate", direction=n)
            if S > 1.2 and made != "wood":  # a heavy round breaks the wall: lumps that tumble down in front of it and stay lying there
                self.debris(t, off(0.12), round(7 * S), (0.05 * S, 0.13 * S), (5, 13 * S), 0.35, 62, (2.6, 4.4), floor=0.0, radius=0.16 * S, colors=chips, spread=58, kind="mixed", direction=n)
            # most of what a bullet throws is too small and too fast to be seen as stones: hairs of grit, gone after a few pictures
            self.add("burst", t, None, off(0.05), "grit", asset=self._spark_art, count=round(26 + 22 * S), lifetimeSeconds=[0.06, 0.30], speed=[26, 105], spreadDegrees=[58, 58], rotation=_round(_aim(n)), acceleration=[0, -40, 0], drag=3.2, size=[[0, 0.30 * S**0.5], [0.4, 0.42 * S**0.5], [1, 0.10]], squash=0.35, orientation="VelocityParallel", opacity=[[0, 0.95], [0.5, 0.7], [1, 0]], color=mix(grey, "#FFFFFF", 0.05), brightness=0.42, lightEmission=0, lightInfluence=1, importance=5)
        if hot:
            m = hot if full else hot // 2
            self.hot_sparks(t, off(0.05), round(m * S), (20, 78) if made == "metal" else (40, 95), (0.08, 0.50) if made == "metal" else (0.04, 0.14), 0.055 * S**0.5, ["#FFE9B8", "#FFB04A"], 46, n, (74, 74), 1.6, 3.6)
        if made == "metal":
            self.glow(t, 0.07, off(0.1), 1.6 * S, "#FFC98A", 1.5, 0.9)
            self.light(t, 0.08, off(0.4), 1.4 * S, 9, "#FFB968")
        if made == "glass":
            self.debris(t, off(0.05), round(12 * S), (0.05, 0.22 * S), (4, 16), 0.3, 60, (0.8, 1.3), floor=0.0, radius=0.35 * S, colors=["#DDEBEE", "#B8D2D8"], spread=70, kind="plate", material="ClearGlass", direction=n)
        if hole and art is not None:
            z2 = {0: 0.95, 1: 0.34, 2: 3.2, 3: 0.95, 4: 1.0}[art] * S**1.25
            stay = self.seconds - t - 0.03
            self._holes = getattr(self, "_holes", -1) + 1  # no two beside each other break the same way
            self.add("card", t, stay, off(0.03), "bullet-hole", asset=self.paint("bullet-hole", 256, seed=1 + (self._holes * 4 + self.seed) % 9, made=float(art)), rotation=self._facing(n), spin=0 if art == 3 else round(float(r.uniform(-24, 24) if art in (0, 4) else r.uniform(0, 360)), 1), size=[round(z2 * float(r.uniform(0.78, 1.15)), 3), round(z2 * float(r.uniform(0.78, 1.15)), 3)], opacity=1, color=mix(color or grey, "#FFFFFF", 0.45) if art == 0 else "#FFFFFF", brightness=1.0, blend="alpha", lit=1.0, importance=6)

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
            self.add("card", t, T, (w["binding"], (round(o[0] + x, 3), round(o[1] + H * 0.46, 3), round(o[2] + z, 3))), "real-flame", asset=self.fire_sheet("flame", 3 + i % 2, 1.0), faceCamera=True, blend="alpha", move=[[0, [0, round(-0.27 * H, 3), 0]], [up, [0, 0, 0]], [T - down, [0, 0, 0]], [T, [0, round(-0.27 * H, 3), 0]]], play=[[0, round(1.001 + q, 3), "linear"], [T, round(1.001 + q + loops, 3)]],
                     size=[[0, [H * 0.5, H * 0.4]], [up, [H, H]], [T - down, [H, H]], [T, [H * 0.7, H * 0.4]]], opacity=[[0, 0], [up * 0.5, 1], [T - down, 1], [T, 0 if ends else 1]], brightness=1.55, zOffset=round(float(r.uniform(-0.2, 0.4)) * size * 0.3, 2), importance=8 - min(3, i))
        if smoke > 0:
            self.smoke(t + 0.1, T, (w["binding"], (o[0], o[1] + size * 0.55 * high, o[2])), "soot", size * 1.6, color="#4A423C", shade="#0B0A0A", soaks=0.5, opacity=(op := min(0.95, 0.60 * smoke)) if ends else [[0, op := min(0.95, 0.60 * smoke)], [max(0.01, T - 0.14), op], [max(0.02, T - 0.08), 0]], wind=wind, count=round((90 + 50 * min(2, T / 3)) * min(1.6, max(1.0, smoke))))
        self.add("light", t, T, (w["binding"], (o[0], o[1] + size * 0.6, o[2])), "fire-light", color="#FF9A45", range=round(min(60, 9 + 3.0 * size), 1), brightness=self._flicker(T, 1.9 * light, r), shadows=True, importance=6)
        self.add("stream", t, T, (w["binding"], (o[0], o[1] + size * 0.4, o[2])), "fire-embers", asset=self.streak_art, rate=round(6 + 2.5 * size), lifetimeSeconds=[0.6, 1.5], speed=[3, 12], spreadDegrees=[34, 34], acceleration=[1.5, 7, 0], drag=0.6, size=[[0, 0.09], [1, 0.02]], squash=1.2, orientation="VelocityParallel", color=[[0, "#FFE2A8"], [0.4, "#FF9A3A"], [1, "#C23A10"]], brightness=3.0, lightEmission=1,
                 lightInfluence=0, space="world", opacity=[[0, 0], [0.1, 1], [0.8, 0.8], [1, 0]], emitter={"shape": "Box", "size": [round(size * 0.6, 2), 0.5, round(size * 0.6, 2)]}, importance=3)

    @staticmethod
    def _flicker(T, top, r) -> list:
        n = max(3, int(T / 0.09))
        n = min(n, 60)
        keys = [[0, 0]] + [[round(0.12 + (T - 0.24) * i / n, 3), round(top * float(r.uniform(0.62, 1.0)), 3)] for i in range(n + 1)]
        return [*keys, [T, 0]]

    _spark_art = property(lambda s: s.paint("spark-line", 256, ["#FFFFFF", "#FFFFFF", "#FFFFFF"]))

    def hot_sparks(self, at, where, count=60, speed=(18, 60), life=(0.35, 0.9), size=0.10, colors=("#FFE9B8", "#FFA23A"), gravity=40, direction=None, spread=(180, 180), drag=1.6, power=3.2) -> None:
        """SPARKS AS A LENS SEES THEM: hairs of light as long as they flew while the picture was taken, not chips: metal on metal, a bullet on steel, an explosion. `size` = how thick, their length follows. `direction` = where to, `spread` in degrees. For the drawn side there is s.sparks."""
        from .kit import _aim, _round, mix
        turn = {"rotation": _round(_aim(direction))} if direction else {}
        n = max(1, count // len(colors))
        long = size * 13
        kinds = ((0.14, 1.7, 1.0, 1.0, 1.25), (0.36, 0.85, 0.75, 0.9, 0.9), (0.50, 0.36, 0.5, 1.15, 0.6)) if count >= 24 else ((1.0, 1.0, 1.0, 1.0, 1.0),)  # share, length, speed, life, light
        for i, c in enumerate(colors):
            for share, L, v, T, b in kinds:
                m = max(1, round(share * (n if i else count - n * (len(colors) - 1))))
                self.add("burst", at, None, where, "sparks", asset=self._spark_art, count=m, lifetimeSeconds=[round(q * T, 3) for q in life], speed=[round(speed[0] * v * 0.6, 2), round(speed[1] * v, 2)], spreadDegrees=list(spread), drag=drag, acceleration=[0, -gravity, 0],
                         size=[[0, long * L * 0.35], [0.12, long * L], [0.5, long * L * 0.6], [1, long * L * 0.12]], squash=0.75, orientation="VelocityParallel", opacity=[[0, 1], [0.7, 0.9], [1, 0]], color=[[0, mix(c, "#FFFFFF", 0.5)], [0.15, c], [0.6, mix(c, "#FF7A22", 0.6)], [1, "#B83408"]], brightness=round(power * b, 2), lightEmission=1, lightInfluence=0, importance=5, **turn)

    def real_explosion(self, at, where, size=16.0, kind="fuel", power=1.0, floor=0.0, smoke=1.0, debris=None, scorch=True, fires=2, shards=True, behind=0.0, seconds=None, dust=1.0) -> None:
        """A REAL EXPLOSION. `kind`: "fuel" a car, a tank, a barrel: a ball of burning petrol that boils, goes from white over orange to black and climbs; "tnt" dynamite, C4, a shell: one white flash, then grey and black dust that is thrown out hard and hangs; "grenade" a small sharp one, mostly dust and
        sparks. `size` = how wide the fire gets in studs. The blow runs over the ground as dust, pieces fly out with smoke behind them, embers rain, the ground is burnt and here and there (`fires`) goes on burning. `debris` = colours of what flies; `dust` under 1 keeps the ring over the ground small, in a room for example."""
        from .kit import mix
        t, S, (x, y, z) = self.time(at), float(size), self._spot(where)
        r = stream(self.seed + len(self.layers), "blast")
        fuel = kind == "fuel"
        low = floor is not None and y - floor < S * 0.8
        T = float(seconds or (1.5 + 0.075 * S if fuel else 0.65 + 0.035 * S))
        # one large fire of 36 moments that boils, rolls upward and turns to soot, and a smaller one that bursts out beside it
        from . import blaze
        warm = lambda q: mix("#FFF4E2", "#FFE9D2", min(1.0, q / 0.3))  # the pictures carry their own colours, from a blinding core to an orange skin
        big, side = "fuel" if fuel else "tnt", float(r.choice([-1, 1]))
        for i, (k, late, dx, dy, dz, turned, seed) in enumerate(((1.0, 0.0, 0, 0, 0, 0, 3), (0.70, 0.020, 0.33, 0, -0.10, 24, 5), (0.56, 0.040, -0.36, 0, 0.08, -31, 5), (0.44, 0.075, 0.10, 0.20, -0.14, -80, 5), (0.40, 0.03, -0.24, 0.02, 0.18, 0, 3), (0.34, 0.06, 0.22, 0.0, 0.22, 0, 3))[: 3 if fuel and S < 14 else 6 if fuel and low else 4 if fuel else 1]):  # one body with lumps of every size, never two balls side by side
            # petrol: the pictures are the flames, quick and gone; what is left of them is smoke with a body (below), so soot is never a flat patch
            info, L, k = blaze.big_info(big, seed), T * (0.72 if fuel else 1.0) * (1.0 - 0.07 * i), S * k
            if fuel:  # it has most of its size after three or four pictures, and only then it boils
                info = [{**m, "q": m["at"], "at": m["at"] * 0.5 if m["at"] < 0.2 else 0.1 + (m["at"] - 0.2) * 1.125} for m in info]
            gone = (lambda q: 1.0 - min(1.0, max(0.0, (q - 0.40) / 0.22)) ** 1.5) if fuel else (lambda q: 1.0)
            U = k / (0.80 * info[14]["wide"])  # studs to half a box
            foot = floor if low else y - 0.42 * U
            for part in range(4):
                q = info[9 * part:9 * part + 9] + info[9 * part + 9:9 * part + 10]
                t0, t1 = q[0]["at"] * L * (part > 0), q[-1]["at"] * L if part < 3 else L
                if t1 - t0 < 1e-3 or gone(q[0].get("q", 0)) <= 0:
                    continue
                open_ = lambda m: min(1.0, 0.4 + m["at"] * 2.5)
                X = lambda m: x + side * dx * S * open_(m)
                size = [[round(max(0.0, m["at"] * L - t0) if n else 0, 4), [round(m["wide"] * U, 3)] * 2, "linear"] for n, m in enumerate(q)]
                way = [[a[0], [round(X(m) - x, 3), round(m["high"] * U + dy * S * open_(m) + (0.25 * S * m["at"] ** 1.15 if fuel and not low else 0), 3), round(dz * S, 3)], "linear"] for a, m in zip(size, q)]
                life = t1 - t0
                play = [[a[0], (min(n, 8) + 0.5) / 9, "constant"] for n, a in enumerate(size) if n < 9]
                last = [[a[0], round(gone(m["q"]), 3), "linear"] for a, m in zip(size, q)] if fuel and part else [[0, 1], [round(life * 0.35, 4), 0.95], [round(life, 4), 0]] if part == 3 else 1
                self.add("card", t + late * T + t0, life, (round(x, 3), round(foot, 3), round(z, 3)), "real-fireball", asset=self.asset("real-fire", 1024, kind=big, seed=seed, part=part, grid=3, lifetimeSeconds=1), faceCamera=True, **({"spin": side * turned} if turned else {}), blend="alpha", play=play, size=size, move=way, opacity=last, color=[[0, warm(late * T + t0)], [round(life, 4), warm(late * T + t1)]] if fuel else "#FFEBD2" if not part else "#A89C8E",
                         brightness=[[0, round((3.6, 2.7, 1.8, 0.95)[part] * min(1.3, power), 3)], [round(life, 4), (2.7, 1.8, 0.95, 0.5)[part]]] if fuel else [[0, 2.0 if not part else 1.1], [round(life, 4), 1.1]], zOffset=round(max(-20.0, min(20.0, i * 0.05 * S - behind)), 2), importance=9 - min(i, 4))
        # light: two white pictures, then the fire itself
        up = max(y, floor + 0.62 * S) if low else y  # a glow that reached into the ground would end there in a straight line
        self.glow(t, 0.10, (x, max(y, floor + 0.42 * S) if low else y, z), S * (1.5 if low else 2.6), "#FFF1D6", 2.4 * power, 1.0, behind=S * 0.1)
        self.glow(t + 0.02, T * 0.55, (x, up + (0 if low else S * 0.1), z), S * (1.6 if low else 2.4), "#FF8A35", 0.35 * power, 0.20, behind=S * 0.3)
        K = min(1.0, T / 2.0)  # however long the fire boils, the walls of a street are bright for two or three pictures and have their own colour again after a good second
        self.light(t, 1.6 * K, (x, y + S * 0.35, z), 8, min(60, S * 3.4), "#FFA050", [[0, 6.0 * power], [0.06, 5.0 * power], [0.20 * K, 4.6 * power], [0.34 * K, 3.6 * power], [0.45 * K, 3.9 * power], [0.62 * K, 2.3 * power], [0.80 * K, 1.8 * power], [1.2 * K, 0.5 * power], [1.6 * K, 0]], shadows=True)
        if low:  # it stands on the ground: the road under it is the brightest thing after the fire
            self.light(t, 1.8 * K, (x, floor + 0.10 * S + 0.5, z), 6, min(60, S * 1.6), "#FF8E3C", [[0, 5.0 * power], [0.3 * K, 3.8 * power], [0.8 * K, 2.2 * power], [1.2 * K, 0.8 * power], [1.8 * K, 0]])
        self.flash(t, 0.22 * power, 0.08, "#FFF3DC")
        # smoke with a body: the mushroom, and the column that stays
        if smoke > 0 and floor is not None and self.seconds - t > 0.8:
            c, d = ("#4A4543", "#0E0D0D") if fuel else ("#8E8880", "#2C2A28")
            if fuel:  # it grows out of the fire where that goes out, not beside it
                full = round(min(0.98, 0.9 * smoke), 3)
                n = self.smoke(t + 0.03, None, (x, floor + S * 0.04, z), "burst", S * 2.15, color="#2A2624", shade="#0A0909", glow=[[0, 6.0], [0.22 * T, 6.0], [0.36 * T, 3.4], [0.50 * T, 1.2], [0.70 * T, 0]], count=150, floor=floor, soaks=0.3, opacity=[[0, 0], [0.10 * T, 0.02 * full], [0.20 * T, 0.10 * full], [0.28 * T, 0.40 * full], [0.40 * T, full], [0.7 * T, full], [3.3, 0]])
                next(l for l in self.layers if l["id"] == n)["heatSeconds"] = round(0.5 * T, 3)
                self.smoke(t + 0.24 * T, 4.4, (x, floor + S * 0.10, z), "column", S * 2.0, color="#3C3632", shade="#0A0909", glow=[[0, 1.1], [0.5, 0.5], [1.2, 0]], count=150, floor=floor, soaks=0.45, opacity=[[0, 0], [0.35, round(0.3 * smoke, 3)], [0.9, round(min(0.98, 0.82 * smoke), 3)], [3.6, round(min(0.98, 0.82 * smoke), 3)], [4.35, 0]])
            else:
                self.smoke(t + 0.08 * T, None, (x, floor, z), "burst", S * 2.3, color=c, shade=d, power=1.0, glow=1.2, count=120, floor=floor, soaks=0.38, opacity=round(min(0.95, 0.85 * smoke), 3))
            if fuel:
                self.smoke(t + 0.45 * T, min(2.6, self.seconds - t - 0.45 * T - 0.1), (x, floor + S * 0.2, z), "soot", S * 0.72, opacity=round(min(0.85, 0.75 * smoke), 3), count=100, wind=(1.2, 0, 0))
        if low and dust > 0:
            self.smoke(t + 0.02, 1.5 if fuel else None, (x, floor, z), "ring", S * (2.9 if fuel else 3.8 if kind == "tnt" else 2.7) * min(1.0, 0.35 + 0.65 * dust), color=mix("#A79C8E", "#5E5954", 0.6 if fuel else 0), count=70 if fuel else 90, floor=floor, soaks=0.45, opacity=(0.04 if fuel else 0.4) * min(1.0, dust))
        # what flies
        rock = list(debris or (["#1E1D1D", "#3A3634", "#5A544E"] if fuel else ["#8A857D", "#6A655E", "#4A4642"]))
        if shards:
            self.debris(t + 0.035, (x, y, z), round(30 + 20 * power), (0.05 * S**0.5, (0.25 if fuel else 0.17) * S**0.5), (S * 1.4, S * 4.4), 0.7, 105 if fuel else 75, (2.6, 4.2), floor=floor, radius=S * 0.12, colors=rock, spread=80, kind="scrap" if fuel else "mixed", material="Metal" if fuel else "Slate")
            for i in range(4 if fuel else 6):  # some of it burns and draws a line of smoke through the air
                a, up, v = 2 * math.pi * (i + float(r.uniform(-0.3, 0.3))) / 6, float(r.uniform(0.5, 1.25)), S * float(r.uniform(1.6, 2.8))
                far = self._throw((x, y + S * 0.1, z), (math.cos(a) * math.cos(up) * v, math.sin(up) * v, math.sin(a) * math.cos(up) * v), t, 40.0, floor or 0.0)
                n = self.smoke(t + 0.02, far[1] * 0.85, far[0], "streak", 0.12 * S + 0.8, color="#3A3532" if fuel else "#A29A90", opacity=0.15 if fuel else 0.26, count=90)
                n = next(l for l in self.layers if l["id"] == n)
                n["count"], n["spread"], n["scatter"] = 170, round(n["spread"] * 0.3, 3), 0.25  # one torn line, not a string of balls
        self.hot_sparks(t, (x, y + S * 0.05, z), round(50 + 40 * power), (S * 1.6, S * 5.0), (0.35, 1.3), 0.10 + 0.006 * S, ["#FFF0C4", "#FFB347", "#FF7A22"], 34, None, (180, 180), 1.8, 3.6)
        if scorch and floor is not None and low:
            stay = self.seconds - t - 0.02
            self.add("card", t + 0.05, stay - 0.05, (x, floor + 0.05, z), "scorch", asset=self.paint("scorch", 1024, ["#000000", "#5A1604", "#FF6A1C", "#FFC062"], seed=2, glow=0.15, torn=1.0), size=[[0, [S * 0.6] * 2, "expo-out"], [0.2, [S * 2.35] * 2], [stay - 0.05, [S * 2.35] * 2]], opacity=[[0, 0], [0.12, 1.0], [stay - 0.05, 1.0]], brightness=[[0, 1.6], [1.6, 0.2]], blend="alpha", lit=0.8, rotation=[0, round(float(r.uniform(0, 360)), 1), 0], importance=5)
        for i in range(int(fires) if low and self.seconds - t > 1.0 else 0):
            a, d = float(r.uniform(0, 2 * math.pi)), S * float(r.uniform(0.35, 0.75))
            self.burning(t + 0.25 + 0.1 * i, self.seconds - t - 0.4, (x + math.cos(a) * d, floor, z + math.sin(a) * d), S * float(r.uniform(0.10, 0.17)), smoke=0.0, light=0.5, seed=i)
        self.shake(t, (0.9 if fuel else 1.2) * power * min(1.6, S / 14), 0.7)
        if getattr(self, "_place", False):  # the palms of Flame's own street are bent by it
            self.set.setdefault("gusts", []).append({"at": round(t, 4), "from": _round3((x, y, z)), "power": round(min(1.4, power * min(1.2, S / 20)), 3), "reach": round(S * 1.3, 1)})
        self._jolts(t, (x, y, z), S, power)

    def _throw(self, frm, v, at, gravity, floor) -> tuple[str, float]:
        """Something small that flies in one arc: (its place, how long until it lies)."""
        name = self.point(self._name("flung"))
        x, y, z = frm
        T = (v[1] + math.sqrt(max(0.0, v[1] ** 2 + 2 * gravity * (y - floor)))) / gravity
        T = max(0.15, min(T, self.seconds - at - 0.05))
        keys = [(round(T * i / 10, 4), (round(x + v[0] * q, 3), round(max(floor, y + v[1] * q - gravity * q * q / 2), 3), round(z + v[2] * q, 3)), "linear") for i in range(11) for q in [T * i / 10]]
        self.move(name, at, keys)
        return name, T
