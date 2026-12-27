"""Effects out of blocks, for a game that is built of them (style "voxel"): fire, smoke, dust, shock waves and stones are loose cubes there, and not soft pictures. The ordinary calls (`s.breath`, `s.explosion`, `s.dust`,
`s.ring`, `s.debris`, ...) turn into these by themselves; `s.cubes` and `s.hoop` are for your own ideas."""
from __future__ import annotations

import math

SOFT = ("fire-puff", "smoke-puff", "torn-fog", "cloud-puff", "ink-puff", "fluid-puff")  # painted clouds: what a loose cube stands for
LAP = 0.28  # seconds a breath needs from the mouth to its end
MOST = 30  # cubes of one cloud; every one of them is a part in the game


class Blocks:
    """Mixed into `flame.kit.Scene`."""

    def cubes(self, at, where, colors=None, count=30, size=(0.5, 1.6), speed=(24, 60), up=0.7, gravity=60, life=(0.7, 1.2), radius=3, glow=True, spread=70, direction=None, over=0.0, drag=0.25, floor=0.0, name="cubes", lumps=False) -> str:
        """Loose blocks that fly, tumble and shrink away. Glowing ones are the fire of a blocky game, dull ones its smoke, dust and ground. `over` = seconds in which they come one after another, for a stream. A gravity below 0 lets them rise. `floor` = the height they land on. `lumps`
        = every piece is a small cloud built of cubes and not one large box: for smoke and fire bigger than two studs."""
        t, p = self.time(at), self.pal
        life = [min(q, max(0.06, self.seconds - t - over - 0.01)) for q in life]
        off = self._where(where).get("offset", [0, 0, 0])
        ground = gravity > 0 and off[1] >= floor - 0.01
        return self.add("debris", t, None, where, name, **(dict(asset=self._lumps()[0], variants=self._lumps()[1:]) if lumps else dict(shape="Block")), material="Neon" if glow else "Plastic", count=max(1, min(80, int(count))), sizeRange=[round(size[0], 3), round(size[1], 3)], originRadius=round(radius, 3), speed=[round(q, 2) for q in speed],
                        spreadDegrees=spread, outward=round(max(0.0, 1 - up * 0.7), 3), direction=[round(float(q), 4) for q in direction or (0, 1, 0)], gravity=round(gravity, 2), drag=drag, staggerSeconds=round(over, 3), floor=round(floor - off[1], 3) if ground else None,
                        spin=[15, 90] if lumps else [90, 480], lifetimeSeconds=[round(q, 3) for q in life], fadeFraction=0.4, ending="shrink", tint=list(self._colours(colors, "ramp") or [p.hot, p.main, p.dark])[:6], importance=7, low={"count": max(3, min(80, int(count)) * 2 // 5)})

    def hoop(self, at, where, size=30, seconds=0.5, color=None, way=(0, 1, 0), power=1.7, start=0.1) -> None:
        """A shock wave made of blocks that races outward: flat on the floor, or facing `way`."""
        a = self._hoop_art()
        n = math.sqrt(sum(q * q for q in way)) or 1.0
        x, y, z = (float(q) / n for q in way)
        turn = [round(math.degrees(math.acos(max(-1.0, min(1.0, y)))), 3), round(math.degrees(math.atan2(x, z)), 3), 0]
        R, T = size / 2, seconds
        k = lambda q, h: [round(R * q, 3), round(R * h, 3), round(R * q, 3)]
        self.add("shape", at, T, where, "hoop", asset=a, material="Neon", color=color or self.pal.main, brightness=[[0, power], [T, power * 0.5]], rotation=turn, size=[[0, k(start, start), "expo-out"], [T * 0.7, k(0.94, 0.5)], [T, k(1, 0.08)]],
                 opacity=[[0, 1], [T * 0.72, 1], [T, 0]], importance=6)

    def _hoop_art(self) -> str:
        if not self.__dict__.get("_hoop_is"):
            from .sculpt import Model
            m = Model(5).part("ring", "#FFFFFF")
            for i in m.around(48, 1.0):
                m.box((0.105, 0.05, 0.05) if i % 3 else (0.09, 0.10, 0.10), (0, 0, 0))
            self._hoop_is = self._as_built(self.sculpt(f"{self.id}-block-hoop", m))
        return self._hoop_is

    def _lumps(self) -> list[str]:
        """Three little clouds out of cubes, one stud across: the puffs of a blocky fire or smoke."""
        if not self.__dict__.get("_lumps_are"):
            from .rng import stream
            from .sculpt import Model
            out = []
            for i in range(3):
                r, m = stream(11 + i, "lump"), Model(i).part("puff", "#FFFFFF")
                balls = [(0.0, 0.0, 0.0, 2.3)] + [(r.uniform(-1.9, 1.9), r.uniform(-1.6, 1.6), r.uniform(-1.9, 1.9), r.uniform(1.1, 1.7)) for _ in range(5)]
                R = range(-3, 4)
                full = {(x, y, z) for x in R for y in R for z in R if any((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2 < k * k * r.uniform(0.75, 1.2) for a, b, c, k in balls)}
                for p in sorted(full):
                    if any((p[0] + a, p[1] + b, p[2] + c) not in full for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                        m.box((1 / 7,) * 3, tuple(q / 7 for q in p))
                out.append(self._as_built(self.sculpt(f"{self.id}-puff-{i}", m)))
            self._lumps_are = out
        return self._lumps_are

    def _jet_core(self) -> str:
        """The white heart of a breath: a stepped beam that widens, one stud long, along +Y."""
        if not self.__dict__.get("_core_is"):
            from .rng import stream
            from .sculpt import Model
            r, m = stream(5, "jet-core"), Model(5).part("glow-core", "#FFFFFF")
            for i in range(14):
                w = 0.34 + 0.66 * (i / 13) ** 0.8 + r.uniform(-0.07, 0.07)
                m.box((w, 1 / 13.5, w), (r.uniform(-0.05, 0.05), (i + 0.5) / 14, r.uniform(-0.05, 0.05)))
            self._core_is = self._as_built(self.sculpt(f"{self.id}-jet-core", m))
        return self._core_is

    def _cube_jet(self, t, T, a, b, width, p, power) -> None:
        """A breath out of cubes, one unbroken stream: a white heart, and clouds of cubes that leave the mouth yellow, swell and redden on their way, reach the end `LAP` seconds later and part round whoever stands there."""
        from .kit import mix
        from .rng import stream
        A, B = self._spot(a), self._spot(b)
        d = [y - x for x, y in zip(A, B)]
        L = math.sqrt(sum(q * q for q in d)) or 1.0
        d = [q / L for q in d]
        flat = math.hypot(d[0], d[2]) or 1.0
        on, side = (d[0] / flat, 0.0, d[2] / flat), (d[2] / flat, 0.0, -d[0] / flat)
        rng, lap, art = stream(self.seed, "cube-jet", str(t)), LAP, self._lumps()
        white, turn = mix_white(p.hot, 0.65), [round(math.degrees(math.acos(max(-1.0, min(1.0, d[1])))), 3), round(math.degrees(math.atan2(d[0], d[2])), 3), 0]
        k = lambda w, l: [round(width * w, 3), round(max(0.05, L * l), 3), round(width * w, 3)]
        beat = [[round(q, 3), k(rng.uniform(0.24, 0.34), rng.uniform(0.80, 0.90)), "linear"] for q in _steps(lap, T - 0.12, 0.09)]
        self.add("shape", t, T, a, "breath-core", asset=self._jet_core(), material="Neon", color=mix(white, p.hot, 0.25), brightness=1.0 * power, rotation=turn, size=[[0, k(0.2, 0.02), "linear"], [lap * 0.85, k(0.28, 0.82), "linear"], *beat, [T, k(0.05, 0.86)]], importance=9)
        last = max(0.05, T - lap)
        n = max(8, min(44, round(last / 0.022)))
        for i in range(n):
            s0, turnto = last * i / n, 2.4 * i  # round and round the heart, so that it shows between them
            out, up, big = math.cos(turnto) * rng.uniform(0.30, 0.50) * width, math.sin(turnto) * rng.uniform(0.26, 0.44) * width, width * rng.uniform(0.42, 0.62)
            up, q, rest = max(up, -0.22 * width), 1 if out > 0 else -1, rng.uniform(0.18, 0.32)
            V = lambda f, o, u, g=0.0: [round(d[j] * L * f + side[j] * o + (u if j == 1 else 0.0) + on[j] * g, 3) for j in range(3)]
            S = lambda v: [round(big * v, 3)] * 3
            self.add("shape", round(t + s0, 4), round(lap + rest, 4), a, "breath-fire", asset=art[i % 3], material="Neon", color=[[0, white], [lap * 0.3, mix(p.hot, p.main, 0.2 * (i % 3))], [lap * 0.95, mix(p.hot, p.main, (0.35, 0.75, 1.0)[i % 3])], [lap + rest * 0.45, mix(p.main, p.dark, (0.0, 0.25, 0.5)[i % 3])], [lap + rest, p.dark]], brightness=1.0 * power,
                     rotation=[0, turn[1], 0], move=[[0, [0, 0, 0], "linear"], [lap, V(1, out, up), "linear"], [round(lap + rest, 4), V(1, out * 2.1, up + width * 0.30, width * 0.8), "ease-out"]], size=[[0, S(0.45), "linear"], [lap * 0.5, S(0.95), "linear"], [lap, S(1.0)], [round(lap + rest, 4), S(0.10), "ease-in"]],
                     spin=[[0, 90.0 * (i % 4)], [lap + rest, 90.0 * (i % 4) + q * 60]], importance=8 if i % 3 == 0 else 6, low=None if i % 3 == 0 else False)
        v = L / lap
        self.cubes(t + 0.03, a, [p.hot, p.main, p.dark], min(46, int(40 * max(0.5, T))), (width * 0.05, width * 0.13), (v * 0.6, v * 0.95), 0, -14, (lap * 0.8, lap * 1.2), width * 0.12, True, max(3.0, math.degrees(math.atan2(width * 0.75, L))), d, last, 0.05, name="breath-sparks")
        self.cubes(t + lap, b, [white, p.hot, p.main, p.dark], min(46, int(38 * max(0.6, T))), (width * 0.05, width * 0.16), (width * 1.2, width * 3.4), 0.8, 48, (0.35, 0.75), width * 0.2, True, 78, None, max(0.1, T - lap - 0.1), name="breath-splash")
        self.cubes(t + lap * 1.3, _over(B, width * 0.9), ["#4A4648", "#6A6466", "#2C2A2C"], 9, (width * 0.22, width * 0.42), (width * 0.4, width * 1.0), 1, -24, (0.6, 1.0), width * 0.5, False, 40, None, T, 1.2, name="breath-smoke", lumps=True)

    def _cube_smoke(self, t, T, where, kind, S, color, shade, n) -> str:
        """A cloud of loose blocks: it climbs, or rolls out along the ground."""
        from .kit import mix
        cols = [mix(color, "#FFFFFF", 0.30), mix(color, "#FFFFFF", 0.12), mix(color, shade, 0.25)]  # lighter than painted smoke: cubes have dark sides of their own
        if kind in ("ring", "gust"):
            self.cubes(t, where, cols, 46, (S * 0.035, S * 0.10), (S * 0.5, S * 1.0), 0.05, -S * 0.12, (min(T, 0.7), min(T, 1.2)), S * 0.08, False, 88, None, 0.0, 1.8, name="block-dust", lumps=S > 14)
            return self.layers[-1]["id"]
        if T > 2.6:  # it goes on climbing for as long as it burns
            for q in range(3):
                self.cubes(t + T / 3 * q * 0.8, where, [mix(c, "#1A1A20", 0.45 - 0.15 * q) for c in cols], 78, (S * 0.10, S * 0.26), (S * 0.28, S * 0.60), 1.0, -S * 0.08, (1.3, 2.1), S * 0.17, False, 18, None, max(0.1, T * 0.42), 1.0, name="block-smoke", lumps=True)
            return self.layers[-1]["id"]
        for q, (count, big, fast, wide) in enumerate(((44, 1.0, 1.0, 26), (30, 0.7, 0.55, 60))):
            self.cubes(t + 0.05 * q, where, cols[q:], count, (S * 0.06 * big, S * 0.17 * big), (S * 0.25 * fast, S * 0.70 * fast), 1.0, -S * 0.10, (min(T, 0.9), min(T, 1.7)), S * 0.14, False, wide, None, min(0.5, T * 0.2), 1.6, name="block-smoke", lumps=True)
        return self.layers[-1]["id"]

    def _blocky(self) -> None:
        """Every painted cloud of a scene becomes loose cubes in the colours it was painted in."""
        by, gone = {a["id"]: (k, a) for k, a in self.assets.items()}, set()
        for l in self.layers:
            key, a = by.get(l.get("asset"), (None, None)) if l["kind"] == "burst" else (None, None)
            if a is None or not (a["recipe"] == "fluid-flipbook" or any(k in str(a.get("source")) for k in SOFT)):
                continue
            gone.add(key)
            size = l["size"]
            big = max(max(q[1]) if isinstance(q[1], list) else q[1] for q in size) if isinstance(size, list) else size
            mist = "mist" in l["id"]  # a soft light in the air: only a few small sparks of it stay
            big *= 0.3 if mist else 1.0
            smoke = any(k in l["id"] for k in ("smoke", "dust", "fume", "steam", "haze", "fog"))
            ramp = list(a.get("palette") or self.pal.ramp)
            ramp = ramp[1:-1][:4] if smoke else ramp[-4:]
            if "dust" in l["id"]:  # dust is light, in a hint of their ground
                g = ((self.game or {}).get("ground") or {}).get("color", "#8A7A60")
                big *= 0.55  # it hangs before the camera: large pieces would be a wall
                ramp = [mix_white(g, 0.35), mix_white(g, 0.55), mix_white(g, 0.75)]
            speed, fan = l.get("speed", [10, 30]), l.get("spreadDegrees", [180, 180])
            lift, box, flat = (l.get("acceleration") or [0, 0, 0])[1], (l.get("emitter") or {}).get("size") or [0], min(fan) < 40 <= max(fan)
            for k in ("size", "acceleration", "emitter", "squash", "orientation", "rotationDegrees", "rotationSpeed", "opacity", "color", "brightness", "lightEmission", "lightInfluence", "zOffset", "asset", "space", "blend", "flash"):
                l.pop(k, None)
            full = big * (0.15 if smoke else 0.22)
            piece = {"asset": self._lumps()[0], "variants": self._lumps()[1:]} if full > 1.6 else {"shape": "Block"}
            l.update({"kind": "debris", **piece, "material": "Plastic" if smoke else "Neon", "count": int(min(MOST, max(8, 1.8 * l["count"]))), "sizeRange": [round(max(0.05, big * 0.07), 3), round(min(5.5, max(0.1, full)), 3)],
                      "originRadius": round(max(box) * 0.4 or big * 0.12, 3), "speed": [round(abs(float(q)), 2) for q in speed], "spreadDegrees": 88 if flat else min(90, max(fan)), "outward": 0.95 if flat else 0.5, "direction": [0, 1, 0],
                      "gravity": round(max(-60, min(30, -2.5 * lift - (2 if smoke else 4))), 2), "drag": 2.2, "spin": [10, 80] if "asset" in piece else [40, 260], "fadeFraction": 0.5, "ending": "shrink", "tint": ramp})
            if self.low.get(l["id"], {}).get("enabled") is not False:
                self.low[l["id"]] = {"count": max(3, l["count"] * 2 // 5)}
        used = {v for l in self.layers for v in _names(l)}
        for k in gone:
            if self.assets[k]["id"] not in used:
                del self.assets[k]


def _names(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for q in v.values():
            yield from _names(q)
    elif isinstance(v, list):
        for q in v:
            yield from _names(q)


def mix_white(c, k):
    from .kit import mix
    return mix(c, "#FFFFFF", k)


def _over(p, up):
    return (p[0], p[1] + up, p[2])


def _steps(a, b, d) -> list:
    """Moments from `a` to `b`, about `d` apart."""
    n = max(1, round((b - a) / d))
    return [a + (b - a) * (i + 1) / n for i in range(n)] if b > a else []
