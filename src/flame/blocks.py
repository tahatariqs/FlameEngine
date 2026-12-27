"""Effects out of blocks, for a game that is built of them (style "voxel"): fire, smoke, dust, shock waves and stones are loose cubes there, and not soft pictures. The ordinary calls (`s.breath`, `s.explosion`, `s.dust`,
`s.ring`, `s.debris`, ...) turn into these by themselves; `s.cubes` and `s.hoop` are for your own ideas."""
from __future__ import annotations

import math

SOFT = ("fire-puff", "smoke-puff", "torn-fog", "cloud-puff", "ink-puff", "fluid-puff")  # painted clouds: what a loose cube stands for
MOST = 30  # cubes of one cloud; every one of them is a part in the game


class Blocks:
    """Mixed into `flame.kit.Scene`."""

    def cubes(self, at, where, colors=None, count=30, size=(0.5, 1.6), speed=(24, 60), up=0.7, gravity=60, life=(0.7, 1.2), radius=3, glow=True, spread=70, direction=None, over=0.0, drag=0.25, floor=0.0, name="cubes") -> str:
        """Loose blocks that fly, tumble and shrink away. Glowing ones are the fire of a blocky game, dull ones its smoke, dust and ground. `over` = seconds in which they come one after another, for a stream. A gravity below 0 lets them rise. `floor` = the height they land on."""
        t, p = self.time(at), self.pal
        life = [min(q, max(0.06, self.seconds - t - over - 0.01)) for q in life]
        off = self._where(where).get("offset", [0, 0, 0])
        ground = gravity > 0 and off[1] >= floor - 0.01
        return self.add("debris", t, None, where, name, shape="Block", material="Neon" if glow else "Plastic", count=max(1, min(80, int(count))), sizeRange=[round(size[0], 3), round(size[1], 3)], originRadius=round(radius, 3), speed=[round(q, 2) for q in speed],
                        spreadDegrees=spread, outward=round(max(0.0, 1 - up * 0.7), 3), direction=[round(float(q), 4) for q in direction or (0, 1, 0)], gravity=round(gravity, 2), drag=drag, staggerSeconds=round(over, 3), floor=round(floor - off[1], 3) if ground else None,
                        spin=[90, 480], lifetimeSeconds=[round(q, 3) for q in life], fadeFraction=0.4, ending="shrink", tint=list(self._colours(colors, "ramp") or [p.hot, p.main, p.dark])[:6], importance=7, low={"count": max(3, min(80, int(count)) * 2 // 5)})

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
                m.box((0.075, 0.034, 0.034) if i % 4 else (0.06, 0.07, 0.07), (0, 0, 0))
            self._hoop_is = self._as_built(self.sculpt(f"{self.id}-block-hoop", m))
        return self._hoop_is

    def _cube_jet(self, t, T, a, b, width, p, power) -> None:
        """A breath out of cubes: a white and yellow heart, orange round it, red at the outside, and what splashes where it lands."""
        A, B = self._spot(a), self._spot(b)
        d = [y - x for x, y in zip(A, B)]
        L = math.sqrt(sum(q * q for q in d)) or 1.0
        d = [q / L for q in d]
        aside = math.degrees(math.atan2(width * 0.5, L))
        lap = 0.28  # seconds from the mouth to them
        n = lambda k: int(min(80, k * max(0.5, T) * power))
        for cols, count, size, fan, fast, rise in (([mix_white(p.hot, 0.7), p.hot], 76, (0.13, 0.32), 0.5, 1.12, 0), ([p.hot, p.main], 80, (0.17, 0.42), 0.9, 1.0, -8), ([p.main, mix_white(p.dark, 0.0)], 66, (0.20, 0.50), 1.3, 0.84, -16)):
            v = L / lap * fast
            self.cubes(t, a, cols, n(count), (width * size[0], width * size[1]), (v * 0.85, v * 1.1), 0, rise, (lap * 1.05, lap * 1.45), width * 0.05, True, max(2.0, aside * fan), d, T, 0.05, name="breath")
        self.cubes(t + lap, b, [p.hot, p.main, p.dark], n(50), (width * 0.10, width * 0.32), (width * 1.0, width * 2.8), 0.8, 44, (0.35, 0.7), width * 0.2, True, 75, None, max(0.1, T - 0.1), name="breath-splash")
        self.cubes(t + lap * 0.8, _over(B, width * 1.7), ["#4A4648", "#6A6466", "#2C2A2C"], n(14), (width * 0.10, width * 0.26), (width * 0.4, width * 1.0), 1, -22, (0.5, 0.9), width * 0.5, False, 40, None, T, 1.2, name="breath-smoke")

    def _cube_smoke(self, t, T, where, kind, S, color, shade, n) -> str:
        """A cloud of loose blocks: it climbs, or rolls out along the ground."""
        from .kit import mix
        cols = [color, mix(color, shade, 0.4), mix(color, shade, 0.75)]
        if kind in ("ring", "gust"):
            self.cubes(t, where, cols, 46, (S * 0.035, S * 0.10), (S * 0.5, S * 1.0), 0.05, -S * 0.12, (min(T, 0.7), min(T, 1.2)), S * 0.08, False, 88, None, 0.0, 1.8, name="block-dust")
            return self.layers[-1]["id"]
        for q, (count, big, fast, wide) in enumerate(((44, 1.0, 1.0, 26), (30, 0.7, 0.55, 60))):
            self.cubes(t + 0.05 * q, where, cols[q:], count, (S * 0.05 * big, S * 0.15 * big), (S * 0.35 * fast, S * 0.9 * fast), 1.0, -S * 0.10, (min(T, 0.9), min(T, 1.7)), S * 0.14, False, wide, None, min(0.5, T * 0.2), 1.6, name="block-smoke")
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
            l.update({"kind": "debris", "shape": "Block", "material": "Plastic" if smoke else "Neon", "count": int(min(MOST, max(8, 1.8 * l["count"]))), "sizeRange": [round(max(0.05, big * 0.07), 3), round(min(50, max(0.1, big * (0.15 if smoke else 0.22))), 3)],
                      "originRadius": round(max(box) * 0.4 or big * 0.12, 3), "speed": [round(abs(float(q)), 2) for q in speed], "spreadDegrees": 88 if flat else min(90, max(fan)), "outward": 0.95 if flat else 0.5, "direction": [0, 1, 0],
                      "gravity": round(max(-60, min(30, -2.5 * lift - (2 if smoke else 4))), 2), "drag": 2.2, "spin": [40, 260], "fadeFraction": 0.5, "ending": "shrink", "tint": ramp})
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
