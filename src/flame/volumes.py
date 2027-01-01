"""Smoke, dust, fog and beams of light with a real body. A mixin of `kit.Scene`; the pictures and flows come from `gas3d`, the moving and the light from `volume`."""
from __future__ import annotations

import math

# What leaves something that moves: colour, dark side, piece size at birth and at the end, life, launch (its own frame: +Z is backwards), slowing, lift, curl, how thick, how hot for how long
TRAILS = {
    "plume": ("#8D8993", "#23222C", (1.4, 9.0), 3.0, (0, 3.5, 0), 1.0, 5.0, 1.1, 0.55, 0.0, "smoke that climbs and curls: after a blast, out of a barrel, off a body"),
    "tire": ("#F2F3F5", "#69707E", (1.4, 9.0), 3.6, (0, 1.4, 11), 1.9, 1.5, 1.5, 0.62, 0.0, "tyre smoke: a burnout, a drift, a hard stop"),
    "exhaust": ("#B9BEC8", "#4A505C", (0.35, 2.6), 1.1, (0, 0.6, 5), 2.4, 1.2, 0.3, 0.32, 0.0, "a car that idles, a chimney far away, breath in the cold"),
    "dust": ("#C9B596", "#7B6A55", (1.2, 8.0), 2.6, (0, 1.6, 4), 2.2, 0.8, 0.9, 0.46, 0.0, "a wheel or feet on dry ground, something that is dragged"),
    "rocket": ("#D9DCE2", "#5A5F6C", (1.6, 8.0), 2.8, (0, 0, 26), 2.6, 0.6, 1.1, 0.62, 0.22, "a rocket, a meteor, a thruster: white-hot at its mouth, then smoke"),
    "fire": ("#4A4650", "#141318", (1.2, 7.0), 3.0, (0, 6, 0), 0.9, 8.0, 1.0, 0.62, 0.34, "something that burns: glowing at its foot, black above"),
    "soot": ("#3A3634", "#0C0B0B", (1.6, 9.0), 3.6, (0, 7, 0), 0.7, 6.5, 1.2, 0.74, 0.10, "the black smoke of burning petrol, rubber or a car: thick, it climbs and leans with the wind"),
    "gun": ("#C9C8C8", "#6E6E75", (0.5, 3.6), 1.1, (0, -0.8, -17), 4.6, 0.7, 0.9, 0.14, 0.0, "one shot of a gun: there at once as one torn cloud, stops in the air, thins out (`way` = where to, else toward -Z)"),
    "gun-wisp": ("#CFCFCE", "#A4A4A8", (0.10, 0.70), 1.25, (0, 1.5, -0.5), 1.4, 2.6, 0.55, 0.26, 0.0, "the thread that curls out of a hot barrel, a cigarette, something just put out"),
    "streak": ("#8A847E", "#2A2826", (0.6, 2.4), 1.5, (0, 0.3, 0), 1.0, 0.6, 0.35, 0.6, 0.06, "the line a burning piece draws through the air"),
    "magic": (None, None, (0.8, 5.0), 2.0, (0, 1, 3), 1.8, 1.4, 1.2, 0.60, 0.5, "smoke in the colour of the move, glowing where it is young"),
}


class Volumes:
    def lamp(self, where=None, toward=(0, 0, -1), to=None, color="#FFF0CF", power=2.0, reach=60, cone=26, bars=0) -> dict:
        """A light that smoke and fog can stand in, for `lamps=` of `smoke` and `fog`. `toward` turns with whatever `where` belongs to; `to` = a named place it always looks at.
        `cone` in degrees, 180 shines all round. `bars` 6 to 14 breaks it up as leaves or boards would: god rays. `power` may be keys [[seconds, power], ...]."""
        w = self._where(where)
        return {"binding": w["binding"], **({"offset": w["offset"]} if "offset" in w else {}), "toward": [round(float(x), 4) for x in toward], **({"to": to} if to else {}), "color": color, "power": power, "range": float(reach), "cone": float(cone), **({"bars": bars} if bars else {})}

    def _tail(self, end: float) -> None:
        """Smoke needs time to drift away after its source stops. Where the scene is too short for it, the scene grows, and the film still ends where it did."""
        if end > self.seconds - 0.02:
            self._film_out = getattr(self, "_film_out", self.seconds)
            self.seconds = round(end + 0.05, 3)

    def smoke(self, at, seconds, where, kind="plume", size=None, color=None, shade=None, power=1.0, opacity=None, glow=None, palette=None, lamps=(), wind=(0, 0, 0), floor=0.0, count=None, amount=None, thick=None, turn=0.0, variant=None, rise=None, soaks=None, way=None) -> str:
        """REAL VOLUMETRIC SMOKE: simulated clouds with a bright side, a dark belly and an edge that glows against the light; lamps and fires light it from inside.
        It leaves something that moves (`where` = that thing; it stays behind in the air and curls):
          "plume" climbs and curls: after a blast, off a body   "tire" burnout and drift smoke   "dust" wheels or feet on dry ground   "exhaust"   "rocket" hot, then white   "fire" black smoke over flames   "magic" in the palette, glowing
        or it is one simulated event at `where`, on the floor:
          "burst" an explosion's mushroom   "ring" dust rolling outward from a landing   "column" a plume that climbs   "gust" a blast along the floor (toward -Z, turn it with `turn`)   "vortex" smoke wound round a middle
        `size` = how wide it gets in studs (an event 24 to 60, a trail 3 to 14). `amount` = keys [[seconds, 0..1]] of how much comes. `glow` = heat inside, 0 to 6. `lamps` = [s.lamp(...)]. `soaks` 0 to 1 = how much it takes the colour of the lights round it (1; less keeps the smoke of a fire black instead of pink). `count` pieces, each one Beam in the game
        (two where light stands in it)."""
        from . import gas3d
        from .core import FlameError
        from .kit import mix
        t, T = self.time(at), float(seconds or 0)
        p = self.palette(palette or self.pal)
        if isinstance(kind, (int, float)):
            kind, size = "plume", kind
        if kind not in TRAILS and kind not in gas3d.FLOWS:
            raise FlameError(f"There is no smoke '{kind}'.", "unknown-kind", fix="Use one of " + ", ".join([*TRAILS, *gas3d.FLOWS]))
        lamps = [dict(q) for q in lamps]
        art = lambda k, torn: self.asset("cloud-pieces", 1024, thick=k, torn=torn)
        if kind in TRAILS and self.style_name == "voxel" and not isinstance(where, str) and TRAILS[kind][8] > 0.5:  # it stands in one place: a column of blocks
            b, c = TRAILS[kind][2][1], color or TRAILS[kind][0] or "#6A6670"
            return self._cube_smoke(t, max(0.1, min(T, self.seconds - t - 0.02)), where, "column", 24 * float(size or b) / b, c, shade or mix(c, "#0A0C12", 0.72), 90)
        if kind in TRAILS:
            c, dark, (a, b), life, launch, drag, lift, swirl, op, heat, _ = TRAILS[kind]
            k, n = float(size or b) / b, int(count or 90)
            c, dark = color or c or mix(p.main, "#FFFFFF", 0.25), shade or (mix(color, "#000000", 0.6) if color else dark) or mix(p.dark, "#000000", 0.3)
            rise, life = lift if rise is None else rise / k**0.5, life * k**0.35
            T = max(0.1, min(T, self.seconds - t - 0.05))
            burst = kind == "gun"  # all of it at once
            if T < 0.75 * life and not burst:  # `count` fills a cloud that is fed as long as it lives; a short one gets its pieces in the time it has
                n = min(400, round(n * 0.75 * life / T))
            self._tail(t + T + life)
            hot = glow if glow is not None else (3.0 if heat else 0.0)
            if way is not None:  # thrown another way than its own
                fast, L = max(math.dist(launch, (0, 0, 0)), 1e-6), math.dist(way, (0, 0, 0)) or 1.0
                launch = [fast * x / L for x in way]
            return self.add("volume", t, T, where, f"smoke-{kind}", mode="trail", asset=art(*((0.8, 0.2) if op > 0.5 else (0.2, 1.0) if kind.startswith("gun") else (0.35, 0.75)) if thick is None else (thick, 0.2)), count=n, lifeSeconds=round(life, 3), pieceSize=[round(max(0.05, a * k), 3), round(b * k, 3)], launch=[round(x * k**0.5 * power, 3) for x in launch], scatter=0.75 if kind in ("tire", "dust") else 0.07 if kind == "gun-wisp" else 0.4 if burst else 0.45, shadow=0.10 if kind == "gun-wisp" else 0.28 if burst else 0.34 if kind in ("tire", "exhaust") else 0.5, spread=round((0.2 if burst else 0.03 if kind == "gun-wisp" else 0.35) * k, 3), **({"burst": True, "swell": 9.0, "thins": 0.12} if burst else {}),
                            drag=drag, rise=round(rise * k**0.5, 3), wind=list(wind), swirl=round(swirl * k, 3), grain=round(13 * k, 2), floor=floor, opacity=opacity if opacity is not None else op, rate=amount or ([[0, 1], [T, 0.75]] if burst else [[0, 0], [min(0.15, T * 0.3), 1], [max(T * 0.6, T - 0.4), 1], [T, 0]]), color=c, shadeColor=dark,
                            **({"heatSeconds": heat, "glow": hot, "glowColor": p.main if kind == "magic" else "#FF8A2A"} if hot and heat else {}), **({"lamps": lamps} if lamps else {}), **({} if soaks is None else {"sunlit": soaks}), importance=7, low={"count": max(16, int(n * 0.35)), "pieceSize": [round(max(0.05, a * k * 1.3), 3), round(b * k * 1.3, 3)]})
        S, n = float(size or 24), int(count or {"burst": 120, "ring": 110, "column": 90, "gust": 100, "vortex": 90}[kind])
        natural = gas3d.FLOWS[kind][0]
        T = min(T or natural, self.seconds - t - 0.01)
        blocky = self.style_name == "voxel" and kind != "vortex"
        way = None if blocky else self.asset("smoke-flow", kind=kind, count=n, variant=int(variant if variant is not None else self.rng.integers(0, 3)), power=float(power))
        c = color or {"burst": "#8C8790", "column": "#6A6670", "ring": "#C9BBA6", "gust": "#D6D8DE", "vortex": mix(p.main, "#FFFFFF", 0.2)}[kind]
        if blocky:
            return self._cube_smoke(t, T, where, kind, S, c, shade or mix(c, "#0A0C12", 0.72), n)
        hot = glow if glow is not None else {"burst": 3.2, "column": 2.0}.get(kind, 0.0)
        small, large = {"burst": (0.10, 0.30), "column": (0.07, 0.24), "ring": (0.07, 0.22), "gust": (0.07, 0.24), "vortex": (0.07, 0.18)}[kind]
        return self.add("volume", t, T, where, f"smoke-{kind}", mode="flow", flow=way, asset=art(0.8 if thick is None else thick, 0.2), count=n, pieceSize=[round(small * S, 3), round(large * S, 3)], reach=round(S / 2, 3), rotation=[0, turn, 0], swirl=round(0.02 * S, 3), grain=round(0.5 * S, 2), floor=floor, wind=list(wind),
                        opacity=opacity if opacity is not None else 0.8, color=c, shadeColor=shade or mix(c, "#0A0C12", 0.72), thins=0.45, heatSeconds=1.0 if hot else 0, **({"glow": hot, "glowColor": "#FF8A2A" if kind in ("burst", "column") and palette is None else p.main} if hot else {}), **({"lamps": lamps} if lamps else {}),
                        **({} if soaks is None else {"sunlit": soaks}), importance=7, low={"count": max(20, int(n * 0.4)), "pieceSize": [round(small * S * 1.3, 3), round(large * S * 1.3, 3)]})

    def fog(self, at, seconds, where=None, area=(110, 9, 110), color="#AEBBD0", shade=None, density=0.24, lamps=(), drift=(2.2, 0, 0.8), count=70, follow=False) -> str:
        """REAL FOG with a body: banks that lie on the floor, slide by, hide what is far and light up where a lamp shines (`lamps` = [s.lamp(...)]). `area` = how wide, high, deep.
        `follow=True` keeps it round the camera of whoever plays, for a whole foggy place."""
        from .kit import fade, mix
        t, T = self.time(at), float(seconds)
        wide = (area[0] * area[2]) ** 0.5
        big = wide / count**0.5 * 2.1
        return self.add("volume", t, T, where, "fog", mode="fog", asset=self.asset("cloud-pieces", 1024, thick=0.2, torn=1.0), count=int(count), pieceSize=[round(big * 1.0, 2), round(big * 1.9, 2)], area=[float(x) for x in area], follow=bool(follow), wind=list(drift), swirl=1.2, grain=26, floor=0.0, shadow=0.25, color=color,
                        shadeColor=shade or mix(color, "#101828", 0.6), opacity=fade(T, 0.5, 0.6, density), **({"lamps": [dict(q) for q in lamps]} if lamps else {}), importance=4, low={"count": max(16, int(count * 0.35)), "pieceSize": [round(big * 1.4, 2), round(big * 2.5, 2)]})

    def light_beam(self, at, seconds, where, toward=(0, 0, -1), to=None, cone=26, reach=60, color="#FFF0CF", power=1.0, bars=0, dust=0.5, count=40, air=1.0) -> dict:
        """VOLUMETRIC LIGHT: a beam you can see in the air, with dust that drifts through it. A headlight, a torch, a searchlight, a lighthouse, a stage, light through a window (`bars` 5 to 12 splits it into
        god rays). `toward` turns with what `where` belongs to, `to` = a named place to look at. Gives back the lamp: hand it to `smoke(lamps=[...])` and `fog(lamps=[...])` and they light up in it too. `air` = how much of the beam stands in clear air: 1 a show, 0.2 a real
        lamp on a clear evening (smoke that drifts through it lights up all the same)."""
        t, T = self.time(at), float(seconds)
        up = min(0.12, T * 0.2)
        keys = [[0, 0], [up, 1], [max(up + 0.01, T - 0.15), 1], [T, 0]]
        q = self.lamp(where, toward, to, color, [[k, round(1.7 * v * power, 3)] for k, v in keys], reach, cone, bars)
        from .kit import mix
        away, wide = [round(float(x) * reach / (sum(v * v for v in toward) ** 0.5 or 1), 3) for x in toward], 2 * reach * math.tan(math.radians(min(cone, 120) / 2))
        for i, (k, o) in enumerate(((1.12, 0.62), (0.5, 0.42))):  # the beam itself; the dust below gives it its unevenness
            self.add("strand", t, T, where, "beam-of-light", to=to or away, asset=self.paint("light-cone", 1024, ["#000000", mix(color, "#000000", 0.45), color, mix(color, "#FFFFFF", 0.6)], bars=float(bars), streaks=(0.35, 0.8)[i]), width=round(wide * k, 3), taper=[round(0.02 / k, 3), 1.0], tile=round(reach * 1.002, 3), pieces=6, opacity=[[x, round(v * o, 3)] for x, v in keys],
                     color="#FFFFFF", brightness=round(0.85 * power * air, 3), blend="additive", importance=7 - i, low=None if not i else False)
        self.add("volume", t, T, where, "light-beam", mode="beam", asset=self.asset("cloud-pieces", 512, haze=1), count=int(count), pieceSize=[round(0.02 * reach, 3), 2.4], swirl=round(0.008 * reach, 3), grain=round(0.3 * reach, 2), body=0, shadow=0, opacity=round(min(1.0, 0.35 + 0.5 * dust) * min(1.0, air), 3), lamps=[q], importance=6,
                 low={"count": max(12, int(count * 0.4))})
        return q

    def god_rays(self, at, seconds, where=(0, 0, 0), wide=46, high=42, slant=(0.45, 0, 0.12), color="#FFE9BE", power=1.0, count=8, motes=True) -> dict:
        """SUN THAT FALLS THROUGH: a row of slanted shafts of uneven width from above onto `where`, slowly shifting, with a bright patch where each one lands and dust glittering in them. A forest, a temple, a broken
        roof, a hall window, a holy moment. `slant` = how far they lean per stud of height. Gives back a lamp for `smoke(lamps=[...])` and `fog(lamps=[...])`, whose clouds then show the same stripes."""
        from .kit import mix
        from .rng import stream
        t, T, (x, y, z) = self.time(at), float(seconds), self._spot(where)
        r = stream(self.seed, "god-rays", str(len(self.layers)))
        up, out = min(0.7, T * 0.3), min(0.7, T * 0.3)
        for i in range(int(count)):
            w = round(wide * float(r.uniform(0.05, 0.16)), 2)
            a, b = x + wide * ((i + 0.5 + r.uniform(-0.35, 0.35)) / count - 0.5), z + wide * float(r.uniform(-0.3, 0.3))
            art = self.paint("light-cone", 1024, ["#000000", mix(color, "#000000", 0.45), color, mix(color, "#FFFFFF", 0.6)], fall=0.0, streaks=0.7, seed=3 + i % 3)
            low, n = 0.35 + 0.4 * float(r.random()), max(3, int(T / 0.9))
            keys = [[0, 0], *[[round(up + (T - up - out) * j / n, 3), round(float(r.uniform(low, 0.85)), 3)] for j in range(n + 1)], [T, 0]]
            top = (a + slant[0] * high, y + high, b + slant[2] * high)
            self.add("strand", t, T, top, "god-ray", to=[round(a - top[0], 3), round(y - top[1], 3), round(b - top[2], 3)], asset=art, width=w, taper=[0.8, 1.15], tile=round(math.dist(top, (a, y, b)) * 1.002, 3), pieces=4, opacity=keys, color="#FFFFFF", brightness=round(0.8 * power, 3), blend="additive", importance=6, low=None if i % 2 else False)
            self.add("card", t, T, (a, y + 0.07, b), "god-ray-foot", asset=self.paint("floor-pool", 512, ["#000000", mix(color, "#000000", 0.5), color, "#FFFFFF"]), size=[round(w * 1.5, 2), round(w * 1.2, 2)], opacity=[[q, round(v * 0.6, 3)] for q, v in keys], brightness=round(0.8 * power, 3), importance=4)
        if motes:
            self.motes(t, T, (x, y + high * 0.3, z), 70, (wide * 0.9, high * 0.5, wide * 0.6), rise=0.4, colors=[color, "#FFFFFF"])
        far = 5 * high
        return self.lamp((x + slant[0] * far, y + far, z + slant[2] * far), (-slant[0], -1, -slant[2]), None, color, [[0, 0], [up, 1.8 * power], [T - out, 1.8 * power], [T, 0]], far * 1.6, math.degrees(2 * math.atan(wide * 0.6 / far)), 60)

    def headlights(self, at, seconds, car, front=(0, 2.0, -7.0), apart=4.4, reach=70, color="#FFEFCB", power=1.0, dip=0.07, air=None) -> list[dict]:
        """The two beams of a car (or a ship, a mech): glare at the lamps, light standing in the air and on the road. Gives back the lamps for `smoke(lamps=...)` and `fog(lamps=...)`. `air` = how much of the beams stands in the clear air: 1 for a show, 0.22 on a realistic street
        (that is what `s.street()` makes it), more in fog."""
        air = (0.22 if getattr(self, "_place", False) else 1.0) if air is None else air
        t = self.time(at)
        if t < 0:  # they were on before the film began
            at, seconds = 0.0, seconds + t
        seconds = max(0.05, min(seconds, self.seconds - max(t, 0.0)))
        if isinstance(car, dict):  # s.stand_in_car(), or the facts of a car of your own in the same words
            car, front, apart = car["binding"], car["front"], car["apart"]
        out, (x, y, z), first = [], front, len(self.layers)
        for side in (-1, 1):
            spot = (car, (x + side * apart / 2, y, z))
            out.append(self.light_beam(at, seconds, spot, (0.03 * side, -dip, -1), None, 24, reach, color, 0.8 * power, count=34, air=air))
            self.glow(at, seconds, spot, 5.5, color, 1.6 * power, 0.9)
        self.add("card", at, seconds, (car, (x, 0.12 - (0 if y else 0), z - reach * 0.24)), "road-light", asset=self.paint("floor-pool", 512, ["#000000", "#6A5A3C", color, "#FFFFFF"]), size=[apart * 3.4, reach * 0.5], opacity=[[0, 0], [min(0.12, seconds * 0.2), 0.75], [seconds - 0.1, 0.75], [seconds, 0]], brightness=0.8 * power, importance=5)
        if air < 0.5:  # what it shines on is what one sees of a real lamp
            self.add("light", at, seconds, (car, (x, y + 0.6, z - 9)), "road-shine", color=color, range=26, brightness=round(1.5 * power, 3), importance=5)
        if self.time(at) < 0.02:  # they were on before the film began
            for l in self.layers[first:]:
                o = l.get("opacity")
                if isinstance(o, list) and len(o) > 1 and o[0][1] < o[1][1]:
                    l["opacity"] = [[0, o[1][1]], *o[1:]]
        return out

    def taillights(self, at, seconds, car, color="#FF2410", power=1.0, brake=()) -> None:
        """THE RED LAMPS AT THE BACK OF A CAR: two small glares that sit on its sheet metal, red light on the road behind it. `brake` = the moments at which the driver brakes (each 0.6 s): twice as bright. With `headlights` a car at night is alive, and
        everybody sees where it stands."""
        name, (W, H, L) = car["binding"], car.get("size", (6.0, 4.6, 16.0))
        x0, y0, z0 = car.get("tail", (0, 0.55 * H, L / 2))
        home = self._place_at(name, self.time(at))
        shape = [[0, power], *[q for b in brake for q in ([b - 0.02, power], [b, 2.2 * power], [b + 0.6, 2.2 * power], [b + 0.64, power])], [seconds, power]]
        for side in (-1, 1):
            spot = (x0 + side * W * 0.36, H * 0.46, z0)
            on = name in self.__dict__.get("_given", {}) and self.surface(name, [home[0] + spot[0], home[1] + spot[1], home[2] + spot[2] + 6], [home[0] + spot[0], home[1] + spot[1], home[2]], at)
            o = on[0][1] if on else spot
            self.glow(at, seconds, (name, (o[0], o[1], o[2] + 0.12)), W * 0.30, color, [[q[0], 1.5 * q[1]] for q in shape] if brake else 1.5 * power, 0.9)
        self.light(at, seconds, (name, (x0, 1.6, z0 + 2.6)), 1.8 * power, 15, color, [[q[0], 1.8 * q[1]] for q in shape] if brake else None)

    def burnout(self, at, seconds, car, wheels=((-2.6, 0.3, 5.0), (2.6, 0.3, 5.0)), size=11.0, color="#F2F3F5", power=1.0, lamps=(), marks=True) -> None:
        """TYRES THAT SPIN: thick volumetric smoke that boils out behind the driven wheels, fills the air, stays where it was made and hides the car; crumbs of rubber, and black marks where it drives.
        `car` = what `s.stand_in_car()` gave, or the place your car rides on (front toward -Z) with `wheels` = where its driven wheels touch the ground. For a drift call it with the same `car` while `s.move` carries it sideways."""
        t, T = self.time(at), float(seconds)
        if isinstance(car, dict):
            car, wheels = car["binding"], car["wheels"]
        for w in wheels:
            self.smoke(t, T, (car, w), "tire", size, color, power=power, lamps=lamps, soaks=0.55, count=round(min(150, max(80, 30 * T))))  # enough that a car that drives off drags a whole wall behind it
            self.add("stream", t, T, (car, w), "rubber", asset=self.fleck_art, rate=26 * power, lifetimeSeconds=[0.35, 0.8], speed=[12, 30], spreadDegrees=[26, 16], rotation=[-62, 180, 0], acceleration=[0, -60, 0], size=[[0, 0.16], [1, 0.08]], color="#15161A", lightEmission=0, lightInfluence=0.4, opacity=[[0, 1], [0.8, 1], [1, 0]], space="world", importance=3)
            if marks:
                self.skid(t, T, (car, (w[0], 0.05, w[2])), 1.2)

    def skid(self, at, seconds, where, wide=1.1, stay=6.0) -> None:
        """The black mark a sliding tyre (or a blade, or a heel) leaves on the ground while `where` moves."""
        t = self.time(at)
        T = max(0.2, min(float(seconds), self.seconds - t - 0.6))
        stay = min(stay, self.seconds - t - T - 0.01)
        self.add("river", t, T, where, "skid", asset=self.paint("skid", 512, ["#08090B", "#0C0D10", "#101114"]), width=wide, lifeSeconds=round(stay, 3), widthScale=1, tile=9, opacity=[[0, 0.85], [0.7, 0.7], [1, 0]], color="#08090B", blend="alpha", lit=1, pieces=14, importance=3)


