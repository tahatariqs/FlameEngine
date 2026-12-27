"""Whole deeds, as people ask for them: a wave that towers and breaks, somebody dragged into the ground, somebody frozen who bursts into pieces, somebody
who comes apart into what the power is made of, and the light that lets a face be seen."""
from __future__ import annotations

import math

from . import classic
from .curves import EASES, ease
from .rng import stream

# A breaking wave from the side, as (forward, up) in heights of the wave: the trough in front, the hollow face, the tip of the lip (the eighth), the crest, the long back.
SWELL = [(1.10, 0.0), (0.80, 0.02), (0.55, 0.05), (0.34, 0.10), (0.18, 0.14), (0.04, 0.17), (-0.08, 0.185), (-0.18, 0.19), (-0.28, 0.185), (-0.42, 0.17), (-0.62, 0.14), (-0.90, 0.09), (-1.25, 0.04), (-1.75, 0.0)]
WALL = [(0.95, 0.0), (0.52, 0.04), (0.24, 0.15), (0.08, 0.33), (0.01, 0.52), (0.02, 0.66), (0.09, 0.75), (0.17, 0.79), (0.10, 0.815), (0.00, 0.80), (-0.18, 0.71), (-0.50, 0.47), (-1.00, 0.19), (-1.75, 0.0)]
CURL = [(0.98, 0.0), (0.46, 0.03), (0.08, 0.16), (-0.12, 0.40), (-0.07, 0.67), (0.17, 0.87), (0.46, 0.87), (0.70, 0.62), (0.62, 0.92), (0.32, 1.06), (-0.06, 1.00), (-0.46, 0.70), (-1.00, 0.29), (-1.75, 0.0)]
FALL = [(1.32, 0.0), (0.86, 0.02), (0.44, 0.07), (0.24, 0.24), (0.31, 0.46), (0.60, 0.58), (0.96, 0.46), (1.20, 0.08), (1.17, 0.44), (0.88, 0.70), (0.42, 0.76), (-0.12, 0.58), (-0.80, 0.24), (-1.65, 0.0)]
SPENT = [(1.60, 0.0), (1.25, 0.03), (0.95, 0.06), (0.70, 0.09), (0.48, 0.10), (0.28, 0.12), (0.10, 0.12), (-0.05, 0.11), (-0.20, 0.11), (-0.40, 0.09), (-0.65, 0.07), (-0.95, 0.05), (-1.30, 0.02), (-1.75, 0.0)]
BODY = {"torso": [((2.0, 1.6, 1.0), (0, 0.2, 0)), ((2.0, 0.5, 1.0), (0, -0.85, 0))], "head": [((1.2, 1.2, 1.2), (0, 1.65, 0))], "arms": [((1.0, 2.2, 1.0), (-1.5, -0.1, 0)), ((1.0, 2.2, 1.0), (1.5, -0.1, 0))],
        "legs": [((0.98, 2.0, 1.0), (-0.5, -2.1, 0)), ((0.98, 2.0, 1.0), (0.5, -2.1, 0))]}  # somebody who stands, round the middle of the body


def _tilt(view, right) -> tuple:
    """The turn (degrees, x then y then z) that lets somebody fall over backward, away from the lens."""
    return (round(-58.0 * (-float(view[2])), 1), 0, round(-58.0 * float(view[0]), 1))


class Feats:
    """Mixed into `flame.kit.Scene`."""

    def _deep(self, p, black=False) -> list:
        """Colours of a thick liquid of this palette, from its depth to its foam."""
        from .kit import mix
        return ["#000000", "#07030F", mix(p.dark, "#000000", 0.5), p.main, p.hot] if black else [mix(p.dark, "#000000", 0.72), mix(p.dark, "#000000", 0.35), mix(p.dark, p.main, 0.62), mix(p.main, p.hot, 0.45), p.hot, "#FFFFFF"]

    @staticmethod
    def _bark(p) -> list:
        """Black roots of this palette: only their edge and their cracks burn."""
        from .kit import mix
        return ["#000000", mix(p.dark, "#000000", 0.88), mix(p.dark, "#000000", 0.66), mix(p.dark, "#000000", 0.30), p.main, p.hot]

    def liquid(self, at, where, kind="burst", size=16, seconds=None, palette=None, toward=None, until=None, who=None, power=1.0, lean=0.0, thick=0.0, glow=None, turn=None, variant=None, puddle=True, detail=None, air=False) -> str:
        """REAL 3D LIQUID, simulated: it is thrown, tears into sheets and threads, falls, hits the floor and runs out. Water, blood, lava, slime, poison, milk: only the palette
        differs. Needs no Blender; a run takes under a minute, once, and is kept for every size and colour. kind:
          "burst"  something is hit and it flies to all sides   (`where` = the middle of the blow)
          "crown"  something falls in: a torn ring and a column  (`where` = on the floor)
          "pillar" a geyser out of the floor                     (on the floor)
          "jet"    a hard stream from `where` at `toward`; `who` = the one it splashes against
          "pour"   it falls from above onto `where`
          "orb"    streams fly in and hold together as a trembling ball at `where`; at `until` it bursts
          "whirl"  a spinning wall that climbs round whoever stands at `where`; at `until` it is flung out
          "wave"   a wall that rushes over `where` toward `toward`, curls and breaks
          "slash"  a crescent thrown from `where` toward `toward`
        `size` = roughly how wide it gets, in studs: 8 a splash on a sword, 16 a hit, 40 fills the picture. `air` = it never meets the floor. `thick` 0.3 blood, 0.7 lava or slime. `glow` 2 to 4 for lava and magic."""
        from . import flow3d
        from .core import FlameError
        from .kit import mix
        if kind not in flow3d.KINDS:
            raise FlameError(f"There is no liquid '{kind}'.", "unknown-kind", fix="Use one of " + ", ".join(flow3d.KINDS))
        p, t, S = self.palette(palette or self.pal), self.time(at), float(size)
        name = where if isinstance(where, str) and where not in ("root", "caster") else None
        x, y, z = self._place_at(name, t) if name else self._spot(where)
        q, sea = {"kind": kind, "variant": int(variant if variant is not None else self.rng.integers(0, 3)), "detail": int(detail or (64 if S < 24 else 112 if kind == "burst" else 80))}, "water" in self.set
        way = None
        if toward is not None:
            b = self._place_at(toward, t) if isinstance(toward, str) and toward not in ("root", "caster") else self._spot(toward)
            way = (b[0] - x, b[2] - z)
            far = math.hypot(*way)
            if kind == "jet":
                S = max(3.0, far / 2.72)
                q |= {"aim": round(max(0.05, b[1] / S), 1)}
        yaw = float(turn) if turn is not None else math.degrees(math.atan2(-way[0], -way[1])) if way and far > 0.1 else 0.0
        ground, base = 0.0, flow3d.HIGH[kind]
        if kind == "pour":
            ground = y
        elif base:  # it begins in the air: the floor of the simulation has to be the floor of the scene
            up = y / S
            if air or up > base + 0.45 or sea and up > 0.1:
                q["floor"], ground = 0, y - base * S
            else:
                q["high"] = round(max(0.15, up), 1) if up > 0.15 else 0.15
                ground = max(0.0, y - q["high"] * S)
        else:
            ground = y
        if sea and ground < 0.5:
            q["floor"] = 0  # it falls back into the sea
        if who and kind in ("jet", "whirl", "wave"):
            c = self._place_at(who, t) if who != "caster" else self._feet()
            a = math.radians(yaw)
            dx, dz = c[0] - x, c[2] - z
            if kind == "jet":  # the space reaches 1.72 behind its middle
                dx, dz = dx + math.sin(a) * 1.72 * S, dz + math.cos(a) * 1.72 * S
            q |= {"personX": round((dx * math.cos(a) - dz * math.sin(a)) / S, 2), "personZ": round((dx * math.sin(a) + dz * math.cos(a)) / S, 2), "personRadius": round(1.5 / S, 2), "personHeight": round(5.4 / S, 2)}
        if kind == "jet":
            x, z = x - math.sin(math.radians(yaw)) * 1.72 * S, z - math.cos(math.radians(yaw)) * 1.72 * S
        if kind == "slash":
            x, z = x - math.sin(math.radians(yaw)) * 0.95 * S, z - math.cos(math.radians(yaw)) * 0.95 * S
        span, free = flow3d.KINDS[kind][0], flow3d.KINDS[kind][5]
        if until is not None and free:
            q["loose"] = round(max(0.3, self.time(until) - t), 2)
            span = span + max(0.0, q["loose"] - free)
        if power != 1.0:
            q["power"] = round(power, 1)
        if lean:
            q["lean"] = round(lean, 1)
        if thick and thick < 0.6:  # the bigger the splash, the thinner it seems: a huge crown of blood tears into sheets and threads, only a small one holds together in drops and lobes
            thick = max(0.1, thick * min(1.0, 14.0 / S))
        if thick:
            q["thick"] = round(thick, 1)
        T = min(seconds or span, self.seconds - t - 0.02)
        pace = span / (seconds or span)
        deep = [mix(p.dark, "#000000", 0.62), mix(p.dark, p.main, 0.36 if thick else 0.42), mix(p.main, p.dark, 0.18) if thick else mix(p.main, p.hot, 0.25), mix(p.main, p.hot, 0.4) if thick else mix(p.hot, "#FFFFFF", 0.6)]
        a = self.asset("liquid-flow", tint=",".join(deep), **q)
        shine = glow if glow is not None else 0.10 if thick else 0.24
        id = self.add("liquid", t, T, (round(x, 3), round(ground, 3), round(z, 3)), f"{kind}-liquid", asset=a, size=round(S, 3), rotation=[0, round(yaw, 1), 0], time=[[0, 0, "linear"], [T, round(T * pace, 3)]], deepColor=deep[0], midColor=deep[1], lightColor=deep[2], foamColor=deep[3], glow=shine, glowColor=p.main, foam=0.55 if thick else 1.0,
                      opacity=[[0, 1], [T, 1]], importance=9)
        lands = {"burst": 0.35, "crown": 0.5, "pillar": 0.9, "jet": 0.6, "pour": 0.55, "orb": 0.75, "whirl": 0.8, "wave": 0.6}.get(kind)
        if puddle and lands and ground < 0.6 and q.get("floor", 1) and self.seconds - t - T * lands > 0.8:
            d = min(self.seconds - t - T * lands - 0.02, T * (1 - lands) + 2.0)
            self.puddle(t + T * lands, d, (x, ground, z) if kind != "jet" else tuple(b[:1]) + (0, b[2]), S * (1.5 if kind != "jet" else 0.8), p)
        return id

    def ball(self, at, hold, to, hit, size=16, fly=0.7, palette=None, power=1.0, arc=0.16, thick=0.0, glow=None, who=None, bursts=True, liquid=True, press=0.0) -> float:
        """A BIG BALL OF LIQUID that somebody makes, holds and throws: real simulated water (blood, lava, slime: the palette) that streams together at `hold` from the moment `at`,
        trembles there, sinks back one breath before it goes, flies in an arc and bursts on `to` exactly at `hit`. `size` = its width in studs: 3 in one hand, 9 over the head, 20 a house.
        `fly` = seconds in the air, `arc` = how high it is thrown, as a share of the way. `who` = the one it hits: they are lit, so that everybody sees them in it. `press` = 0.13: it stands
        still on them for that long after the hit, then it bursts; give `send_flying` the same `press`. `power.ball(...)` of an element adds its streams, its wake and its blow. Returns the moment it leaves the hand: put the throwing pose, a shake and a cut there."""
        from . import flow3d
        from .kit import mix, np_unit
        p, t, h = self.palette(palette or self.pal), self.time(at), self.time(hit)
        go, T = h - fly, h + press - t
        if go - t < 0.5:
            from .core import FlameError
            raise FlameError("The ball has no time to form.", "too-short", fix="Leave at least half a second between `at` and the throw (`hit` minus `fly`); 1.5 to 2.5 seconds look best.")
        A = self._place_at(hold, t) if isinstance(hold, str) and hold not in ("root", "caster") else self._spot(hold)
        B = self._place_at(to, h) if isinstance(to, str) and to not in ("root", "caster") else self._spot(to)
        if who:  # its skin touches their chest at the hit, to the inch: a gap, or a ball over their head, and nobody believes the blow
            c, R = self._place_at(who, h), size * (0.52 if liquid else 0.56)  # the bright ring of a sun is what counts, not its flames
            c = (c[0], c[1] + 0.6, c[2])
            q = np_unit((A[0] - c[0], 0.0, A[2] - c[2])) if math.hypot(A[0] - c[0], A[2] - c[2]) > 0.1 else (0.0, 0.0, 1.0)
            if math.dist(B, c) < size + 6:
                y = max(c[1], R * (0.9 if liquid else 1.0))  # a big one rolls along the ground, it does not sink into it
                away = math.sqrt(max(R * R - (y - c[1]) ** 2, (0.3 * R) ** 2)) - min(0.6, 0.2 * R)
                B = (c[0] + q[0] * away, y, c[2] + q[2] * away)
            deep = tuple(b - v * 1.3 for b, v in zip(B, q))
        far, L = [b - a for a, b in zip(A, B)], math.dist(A, B) or 1.0
        body = self.point(self._name("ball"), (round(A[0], 3), round(A[1], 3), round(A[2], 3)))
        if liquid:
            S = size / 0.62  # the drop itself is about 0.62 of the space it is simulated in
            self.liquid(t, A, "orb", S, min(T, self.seconds - t - 0.03), p, until=t + min(T, 3.0), power=power, thick=thick, glow=glow, puddle=False, air=True)
            form, free = 1.15, min(T, 3.0) - 0.04  # after it has formed it goes on trembling, slowly, until it bursts
            self.layers[-1] |= {"binding": body, "offset": [0, round(-flow3d.HIGH["orb"] * S, 3), 0], "time": [[0, 0, "linear"], [round(min(form, (go - t) * 0.8), 3), form, "linear"], [round(min(T, self.seconds - t - 0.03), 3), round(max(form + 0.05, free), 3)]]}
        back = (-far[0] / L * size * 0.18, -size * 0.06, -far[2] / L * size * 0.18)
        keys = [(0, (0, 0, 0))]
        for i in range(1, 5):  # it is heavy: it rides up and down in the hold
            keys.append((round((go - t - 0.28) * i / 5, 3), (0, round(size * (0.05 if i % 2 else -0.02), 3), 0), "ease-in-out"))
        keys += [(round(go - t - 0.02, 3), back, "ease-in-out")]
        n = 10
        for i in range(1, n + 1):
            q = i / n
            k = q ** 1.15  # it is thrown: the moment the arms go it is on its way, and it only gets faster
            keys.append((round(go - t + fly * q, 3), tuple(round(back[j] * (1 - q) + far[j] * k + (4 * arc * L * k * (1 - k) if j == 1 else 0), 3) for j in range(3)), "linear"))
        if press:  # it has them: for a few frames it stands still on them, squashed, then it goes off
            for q in (min(0.034, press * 0.5), press):  # in with it at once, then dead still
                keys.append((round(T - press + q, 3), tuple(round((deep if who else B)[j] - A[j], 3) for j in range(3)), "expo-out"))
        self.move(body, t, keys)
        self._ball = {"body": body, "hit": h, "size": size, "end": keys[-1][1] and tuple(A[j] + keys[-1][1][j] for j in range(3)), "way": [(round(t + k[0], 4), tuple(A[j] + k[1][j] for j in range(3))) for k in keys]}
        self.light(t, T, body, 4, min(60, size * 3.2), mix(p.main, "#FFFFFF", 0.7), [[0, 0], [min(0.8, (go - t) * 0.6), 3.5 * power], [T, 5 * power]])
        for x, y, z, k in ((0.62, 0.72, 0.62, 5.0), (-0.78, -0.10, 0.55, 3.2), (0.5, -0.45, -0.75, 4.2)):  # and lights run round it, or a big ball is a flat disc
            self.light(t + 0.3, T - 0.32, (body, (x * size, y * size, z * size)), 5, min(60, size * 1.5), mix(p.main, "#FFFFFF", 0.7), [[0, 0], [0.4, k * power], [T - 0.32, k * 1.3 * power]])
        self.glow(t + 0.1, T - 0.12, body, size * 1.9, p.main, 0.9 * power, 0.55, behind=size * 0.8)  # it lights the air behind itself: the edge of the water stands bright before the night
        if liquid and size >= 8:  # a drop this big is one flat colour in the middle: dark in its heart, currents that turn in it, a bright skin round it
            S2, grow = T - press - 0.02, min(1.2, (go - t) * 0.7)
            q = lambda k: [[0, [size * k * 0.3] * 2, "ease-out"], [round(grow, 3), [size * k] * 2], [round(S2, 3), [size * k] * 2]]
            seen_ = lambda v: [[0, 0], [round(grow * 0.6, 3), 0], [round(grow, 3), v], [round(S2 - 0.08, 3), v], [round(S2, 3), 0]]
            self.add("card", t, S2, body, "ball-heart", asset=self.glow_art, faceCamera=True, size=q(1.05), color=mix(p.dark, "#000000", 0.35), blend="alpha", opacity=seen_(0.62), brightness=1.0, zOffset=round(size * 0.52, 2), importance=7)
            for i, (k, a, b, turn, br) in enumerate(((1.16, 0.70, 0.97, 80, 1.5), (0.86, 0.30, 0.90, -130, 0.9))):
                art = self.paint("torn-ring", 1024, p, seed=8 + 5 * i, inner=a, outer=b, swirl=2.2, cover=0.55)
                self.add("card", t, S2, body, "ball-skin", asset=art, faceCamera=True, blend="additive", size=q(k), spin=[[0, 0, "linear"], [round(S2, 3), round(turn * S2)]], opacity=seen_(0.85), brightness=br * power, zOffset=round(size * 0.54 + 0.1 * i, 2), importance=7 - i)
        if who:  # nobody may miss who is hit
            self.portrait(max(0, h - 0.5), min(0.7 + press, self.seconds - h + 0.4), who, color=p.hot, power=2.2)
        if bursts:
            ground = B[1] < size
            self.liquid(h + press - 0.02, B, "burst", size * 2.3, None, p, power=1.15 * power, thick=thick, glow=glow)
            if ground:
                self.liquid(h + press + 0.06, (B[0], 0.0, B[2]), "crown", size * 1.9, None, p, power=1.1 * power, thick=thick, glow=glow, who=who)
        return go

    def great_wave(self, at, seconds, a, b, height=30, width=64, breaks=None, palette=None, power=1.0, floor=0.0) -> float:
        """A giant wave: the water swells at `a`, rears up into a wall, rolls toward `b`, its lip curls over with claws of foam and comes down on `b` at the moment
        `breaks` (default: 0.72 of the way), then runs out flat. A moving surface that changes shape, with streaks racing up its face, spray off its lip and foam at its foot. For
        tsunamis, a sea that strikes, and in other palettes a wave of lava, blood, sand or shadow. Let it cross the picture from one side to the other, or come at the camera: from behind
        nobody sees it curl. Whoever stands at `b` needs `s.move`: they are swept along. Returns the moment it breaks."""
        p, t, T, H = self.palette(palette or self.pal), self.time(at), seconds, float(height)
        hit = self.time(breaks) if breaks is not None else t + 0.72 * T
        B = hit - t
        A, E = self._spot(a), self._spot(b)
        far = math.hypot(E[0] - A[0], E[2] - A[2]) or 1.0
        d = ((E[0] - A[0]) / far, (E[2] - A[2]) / far)
        n = (-d[1], d[0])
        r = stream(self.seed, "wave", str(len(self.layers)))
        rough = [[r.uniform(-1, 1) for _ in range(6)] for _ in range(3)]
        rails = [-1.0, -0.62, -0.22, 0.22, 0.62, 1.0]

        def grid(shape, other, k, along, tall, lift=0.0):
            """The whole surface at one moment: six cuts through it from side to side. Its ends are lower, later and less far curled."""
            out = []
            for j, s in enumerate(rails):
                edge = abs(s) ** 2.2
                own = min(1.0, max(0.0, k - 0.9 * edge + 0.10 * rough[0][j]))
                h = H * tall * (1.0 - 0.86 * edge) * (1 + 0.09 * rough[1][j])
                lag = -0.55 * H * edge + 0.10 * H * rough[2][j]
                line = []
                for (f0, u0), (f1, u1) in zip(other, shape):
                    f, u = f0 + (f1 - f0) * own, u0 + (u1 - u0) * own
                    x = along - 0.70 * H * tall + f * H * (0.55 + 0.45 * tall) + lag
                    line.append([round(A[0] + d[0] * x + n[0] * s * width / 2, 3), round(floor + lift + u * h, 3), round(A[2] + d[1] * x + n[1] * s * width / 2, 3)])
                out.append(line)
            return out
        left = min(T, self.seconds - t - 0.01) - B
        stages = [(0.0, SWELL, SWELL, 1.0, 0.0, 0.05), (0.30 * B, SWELL, SWELL, 1.0, 0.16 * far, 0.95), (0.60 * B, WALL, SWELL, 1.0, 0.45 * far, 1.0), (0.84 * B, CURL, WALL, 1.05, 0.78 * far, 1.06), (B, FALL, CURL, 1.05, far, 1.0),
                  (B + min(0.42, left * 0.45), SPENT, FALL, 1.15, far + 0.30 * H, 0.95), (B + left * 0.9, SPENT, SPENT, 1.0, far + 0.62 * H, 0.30)]
        poses, keys = {}, []
        for i, (when, shape, other, k, along, tall) in enumerate(stages):
            poses[f"w{i}"] = grid(shape, other, k, along, tall, 0.0 if i < 6 else -0.12 * H)  # at the end it sinks into the water, or into the floor
            keys.append([round(when, 4), f"w{i}"])

        ramp, end = self._deep(p), B + left
        run = [[0, 0, "linear"], [end, round(-0.85 * end, 3)]]
        ripple = [{"amount": 0.030 * H, "along": 2.0, "across": 3.0, "speed": 1.1, "sharp": 0.4, "direction": [0.2, 0.7, 0.3]}, {"amount": 0.016 * H, "along": 6.0, "across": 5.0, "speed": 1.7, "sharp": 0.3, "direction": [0.3, 0.6, 0.3]}]
        gone = min(0.34, left * 0.4)  # a wave that has broken is foam and spray; the sheet itself must not lie about like a cloth
        seen = [[0, 1], [B + 0.10, 1], [B + 0.10 + gone, 0], [end, 0]]
        shared = dict(segments=72, across=26, pose=keys, folds=ripple, shapePhase=[[0, 0, "linear"], [end, round(end * 1.2, 3)]])
        self.add("surface", t, end, (0, 0, 0), "great-wave", asset=self.paint("water-fall", 1024, ramp, seed=4, torn=0.0, turned=1.0, rep=2.0), poses=poses, flow=run, brightness=1.15 * power, opacity=seen, importance=10, **shared)
        # the lip: claws of foam that reach out of the tip of the curl
        claws = {}
        for key, rows in poses.items():
            claws[key] = []
            for row in rows:
                (x0, y0, z0), tip = row[8], row[7]
                w = [q - o for q, o in zip(tip, (x0, y0, z0))]
                back = [(o + (q - o) * 0.15) for q, o in zip(tip, (x0, y0, z0))]
                L = math.sqrt(sum(q * q for q in w)) or 1.0
                over = 0.20 * H * min(1.0, L / (0.12 * H)) * (1 - 0.85 * abs(rails[rows.index(row)]) ** 2.2)
                out = [d[0] * 0.8, -0.35, d[1] * 0.8]
                claws[key].append([[round(o, 3) for o in back], [round(q, 3) for q in tip], [round(q + v / L * over * 0.55 + g * over * 0.4, 3) for q, v, g in zip(tip, w, out)], [round(q + v / L * over + g * over, 3) for q, v, g in zip(tip, w, out)]])
        self.add("surface", t, end, (0, 0, 0), "wave-lip", asset=self.paint("wave-lip", 1024, ramp, seed=6, turned=1.0, claws=9.0), poses=claws, brightness=1.35 * power, opacity=[[0, 0], [0.30 * B, 0], [0.5 * B, 1], [B, 1], [B + left * 0.3, 0], [end, 0]], importance=9, **{**shared, "segments": 16, "folds": []})
        # spray off the lip, foam at the foot
        fog = self.paint("torn-fog", 512, ["#000000", ramp[2], ramp[4], "#FFFFFF"], seed=31, cover=0.5)
        from .strands import DROP
        drop = self.paint(DROP, 128, ramp)
        for j, name in ((1, "wave-spray-a"), (2, "wave-spray-b"), (3, "wave-spray-c"), (4, "wave-spray-d")):
            for part, at_, what in (("tip", 7, "drops"), ("foot", 1, "foam")):
                spot = self.point(self._name(f"{name}-{part}"), tuple(poses["w0"][j][at_]))
                o = poses["w0"][j][at_]
                self.move(spot, t, [(q[0], tuple(round(v - w, 3) for v, w in zip(poses[q[1]][j][at_], o)), "linear") for q in keys])
                if what == "drops":
                    self.add("stream", t + 0.42 * B, 0.62 * B, spot, "wave-drops", asset=drop, rate=[[0, 10], [0.3 * B, 70 * power], [0.62 * B, 90 * power]], lifetimeSeconds=[0.5, 1.3], speed=[0.2 * H, 1.1 * H], spreadDegrees=[80, 80], acceleration=[round(d[0] * H * 0.3, 2), -1.9 * H, round(d[1] * H * 0.3, 2)], drag=1.2,
                             size=[[0, 0.018 * H], [0.5, 0.013 * H], [1, 0]], orientation="VelocityParallel", squash=1.2, color="#FFFFFF", brightness=1.5, lightInfluence=0, emitter={"shape": "Sphere", "size": [width * 0.16, H * 0.05, width * 0.16], "partial": 1}, space="world", importance=6, low=False if j in (1, 4) else None)
                    self.add("stream", t + 0.45 * B, 0.60 * B, spot, "wave-mist", asset=fog, rate=16, lifetimeSeconds=[0.5, 1.0], speed=[0.05 * H, 0.35 * H], spreadDegrees=[90, 90], drag=1.5, size=[[0, 0.05 * H], [1, 0.26 * H]], rotationDegrees=[-180, 180], rotationSpeed=[-60, 60], opacity=[[0, 0], [0.2, 0.55], [1, 0]], color="#FFFFFF", brightness=1.1,
                             lightInfluence=0, emitter={"shape": "Sphere", "size": [width * 0.16, 1, width * 0.16], "partial": 1}, space="world", importance=4, low=False)
                else:
                    self.add("stream", t + 0.2 * B, end - 0.35 * B, spot, "wave-foam", asset=fog, rate=[[0, 6], [0.5 * B, 26], [end - 0.35 * B, 5]], lifetimeSeconds=[0.6, 1.2], speed=[0.05 * H, 0.45 * H], spreadDegrees=[70, 70], drag=1.8, acceleration=[0, -0.4 * H, 0], size=[[0, 0.08 * H], [0.4, 0.24 * H], [1, 0.34 * H]], rotationDegrees=[-180, 180], rotationSpeed=[-50, 50],
                             opacity=[[0, 0], [0.15, 0.8], [0.7, 0.5], [1, 0]], color="#FFFFFF", brightness=1.15, lightInfluence=0, emitter={"shape": "Box", "size": [width * 0.18, 1, width * 0.18], "partial": 1}, space="world", importance=6, low=None if j == 2 else False)
        for i in range(5):
            self.shake(t + B * (0.15 + 0.17 * i), (0.15 + 0.16 * i) * power, B * 0.2)
        mid = lambda k, up: (round(A[0] + d[0] * far * k, 2), round(floor + up, 2), round(A[2] + d[1] * far * k, 2))
        self.light(t + 0.4 * B, B * 0.75, mid(1.0, H * 0.45), 7 * power, 60, p.hot, [[0, 0], [0.4 * B, 7 * power], [0.75 * B, 3 * power]])
        # it comes down: the biggest thing it does
        for i, s in enumerate((0.0, -0.30, 0.30)):
            q = (E[0] + n[0] * s * width + d[0] * 0.2 * H, floor, E[2] + n[1] * s * width + d[1] * 0.2 * H)
            self.splash(hit + 0.05 * i, q, H * (1.9 - 0.35 * (i > 0)), H * (0.95 - 0.2 * (i > 0)), min(1.5, self.seconds - hit - 0.1), 1.1 * power, p, sheets=2 if not i else 1, wet=None if p in [self.palette(q) for q in ("sea", "frost", "void")] else ramp)
        self.shake(hit, 1.8 * power, 0.9)
        self.ripple(hit + 0.05, (E[0], floor + 0.1, E[2]), width * 1.5, palette=p)
        return hit

    def shaft(self, at, seconds, a, b, wide=14, palette=None, power=1.0, lift=True) -> None:
        """Light that falls from one place onto another and widens on its way: the look of a giant eye, a UFO, a god, a gate in the sky, a spotlight. Rays run down in it, dust
        glitters, and with `lift` flecks are drawn up from `b` to `a`. For a hard beam that hurts take `ray`, for light from straight above `beam`. What it finds can be carried up with `s.move`."""
        from .kit import _aim, mix
        p, t, T, A, B = self.palette(palette or self.pal), self.time(at), seconds, self._spot(a), self._spot(b)
        d = [y - x for x, y in zip(A, B)]
        L = math.sqrt(sum(q * q for q in d)) or 1.0
        back = [-q / L for q in d]
        open_, out = min(0.22, T * 0.3), min(0.3, T * 0.3)
        gone = [[0, 0], [open_, 1], [T - out, 1], [T, 0]]
        for i, (k, o, br, run, back_) in enumerate(((1.0, 0.70, 0.85, 0.16, -2.5), (0.52, 0.75, 1.15, 0.30, -1.5))):  # sheets of light that always face the camera and have no edge; they stand behind whoever is in them
            art = self.paint("light-fall", 1024, ["#000000", mix(p.dark, "#000000", 0.35), p.main, p.hot, "#FFFFFF"], seed=7 + 4 * i, rays=(7, 4)[i], core=(0.55, 1.0)[i])
            where, to = self._ends(A, b if isinstance(b, str) else B)  # it follows somebody who moves
            self.add("strand", t, T, where, "shaft", to=to, asset=art, width=[[0, wide * k * 0.08, "expo-out"], [open_, wide * k * 1.2], [open_ + 0.2, wide * k], [T - out, wide * k, "ease-in"], [T, wide * k * 0.03]], taper=[0.12, 1.6], tile=round(L * (1.0, 0.6)[i], 2), flow=round(L * run, 2), pieces=10,
                     opacity=[[q, v * o] for q, v in gone], color="#FFFFFF", brightness=br * power, blend="additive", zOffset=back_, importance=9 - i)
        self.star(t, A, wide * 1.6, 0.5, p, power=2.4 * power)
        self.pool(t, T, (B[0], B[1] + 0.08, B[2]), wide * 1.5, p, 1.6 * power, 0.9)
        self.motes(t, T, tuple(round(b + q * L * 0.18, 2) for b, q in zip(B, back)), 60, (wide * 0.8, L * 0.35, wide * 0.8), rise=3, colors=[p.hot, "#FFFFFF"])
        if lift:
            self.add("stream", t, max(0.1, T - 0.2), B, "shaft-lift", asset=self.streak_art, rate=34 * power, lifetimeSeconds=[0.6, 1.2], speed=[L * 0.25, L * 0.6], spreadDegrees=[7, 7], rotation=[round(float(q), 3) for q in _aim(back)], size=[[0, 0], [0.2, 0.38], [1, 0.1]], squash=1.2, orientation="VelocityParallel", opacity=[[0, 0], [0.2, 1], [1, 0]], color=[[0, "#FFFFFF"], [1, p.hot]], brightness=2.6 * power,
                     lightEmission=1, lightInfluence=0, emitter={"shape": "Cylinder", "size": [wide * 0.8, 1, wide * 0.8]}, space="world", importance=6)
        self.light(t, T, (B[0], B[1] + 6, B[2]), 9 * power, min(60, wide * 3), p.hot)

    def ground_portal(self, at, seconds, where, size=16, palette=None, power=1.0, depth=None, close=0.35) -> None:
        """A dark gate in the floor: a black disk with a burning, torn rim whips open, light and threads turn down into it, and at the end it snaps shut. Whoever stands on it can be
        pulled through (`drag_under`), climb out (`s.move` upward) or fall. Look at it from above, or nobody sees that it is a hole."""
        from .kit import mix
        p, t, T, (x, y, z) = self.palette(palette or self.pal), self.time(at), seconds, self._spot(where)
        D, open_ = depth or size * 0.9, min(0.32, T * 0.3)
        black = [mix(p.dark, "#000000", 0.95), mix(p.dark, "#000000", 0.8), mix(p.dark, "#000000", 0.45), p.dark, p.main, p.hot]
        wide = lambda k: [[0, [size * k * 0.05] * 2, "back-out"], [open_, [size * k] * 2], [T - close, [size * k * 1.03] * 2, "ease-in"], [T, [size * k * 0.02] * 2]]
        tall = lambda k, h: [[0, [size * k * 0.05, h * 0.2, size * k * 0.05], "back-out"], [open_, [size * k, h, size * k]], [T - close, [size * k * 1.03, h, size * k * 1.03], "ease-in"], [T, [size * k * 0.02, h * 0.3, size * k * 0.02]]]
        if self.set.get("floor") is not None:  # the stage floor is really opened; in a game the runtime is handed the floor part to open
            self.set["floor"].setdefault("holes", []).append({"at": [round(x, 3), round(z, 3)], "radius": [[round(t, 3), 0], [round(t + open_, 3), size * 0.44], [round(t + T - close, 3), size * 0.45], [round(t + T, 3), 0]]})
        before = len(self.layers)
        self.add("shape", t, T, (x, y - D, z), "gate-throat", asset=self.asset("flare-ring", base=0.16, curve=0.6, uneven=0.0, tiles=2, around=72), skin=self.paint("water-fall", 1024, black, seed=9, torn=0.0, lean=2.0), blend="alpha", material="Neon", color="#FFFFFF", size=tall(1.0, D), spin=[[0, 0, "linear"], [T, 130 * T]],
                 scroll=[[0, [0, 0], "linear"], [T, [0, round(0.8 * T, 3)]]], opacity=[[0, 1], [T, 1]], brightness=1.3 * power, importance=8)
        self.add("card", t, T, (x, y - D * 0.96, z), "gate-deep", asset=self.glow_art, size=wide(0.5), color=p.main, opacity=[[0, 0.8], [T, 0.8]], brightness=1.6 * power, importance=5)
        for i, (k, s, br) in enumerate(((1.42, 1, 1.0), (1.22, -1, 1.7))):  # its rim: strokes that turn against each other
            art = self.paint("torn-ring", 1024, p if i else black[1:], seed=5 + 6 * i, inner=0.62, outer=0.95, swirl=2.6, cover=0.62)
            self.add("card", t, T, (x, y + 0.10 + 0.06 * i, z), "gate-rim", asset=art, blend="additive" if i else "alpha", size=wide(k), spin=[[0, 70 * i, "linear"], [T, 70 * i + s * 160 * T]], opacity=[[0, 1], [T, 1]], brightness=br * power, importance=8 - i)
        self.whirlpool(t, T, (x, y - 0.45 * D, z), size * 0.92, p, 0.8 * power)  # down in the throat, never over the people who stand in it
        self.pull(t, max(0.2, T - close), (x, y - 1, z), size * 1.5, 46 * power, p.hot)
        self.light(t, T, (x, y + 2.0, z), 7 * power, min(60, size * 2.2), p.main, [[0, 0], [open_, 8 * power], [T - close, 6 * power], [T, 0]])
        self._ground_opens(t, (x, y, z), size * 0.44, D, before, until=t + T)
        self.dust(t, (x, y + 0.2, z), size * 0.35, 12, (size * 0.4, size * 1.6), 0.9)
        self.debris(t + 0.02, (x, y + 0.3, z), 22, (0.2, 1.1), (14, 40), 0.8, radius=size * 0.42, colors=p.rock)
        self.shake(t, 0.7 * power, 0.4)
        if self.seconds - t - T > 0.12:  # it shuts
            self.star(t + T - 0.06, (x, y + 0.6, z), size * 1.1, 0.24, p, power=2.6 * power)
            self.ring(t + T - 0.02, (x, y + 0.2, z), size * 2.6, 0.45, p)
            self.shake(t + T - 0.03, 0.7 * power, 0.3)

    def drag_under(self, who, at, seconds, size=16, palette=None, power=1.0, pulls=3, arms=7, close=0.35, rock=None) -> None:
        """Somebody is taken by the ground: a dark gate opens under them, roots shoot out of it, wind round legs, waist and neck, and tear them down in jerks (`pulls`), one last reach of the arms,
        gone, and the gate snaps shut. For shadows, demons, curses, graves, quicksand. `at` is when the gate opens, `seconds` until it is shut. Film it from above and close,
        for example `s.cut(at + 0.05, (x - 11, 13, z + 13), (x, 1.5, z), 46)`, and keep the camera there until it is over."""
        p, t, T, a = self.palette(palette or self.pal), self.time(at), seconds, self._stand_in(who)
        c = self._place_at(who, t)
        feet = (c[0], c[1] - 3.0, c[2])
        self.ground_portal(t, T, feet, size, p, power, close=close)
        bark, vein = [self.paint("thorn-root", 1024, self._bark(p), seed=11 + i) for i in range(2)], self.paint("light-ribbon", 512, list(p.ramp), seed=5)
        r, grab, gone = stream(self.seed, "drag", who, str(round(t, 3))), 0.26 * T, T - close - 0.02
        for i in range(arms):
            q = 6.283 * (i + r.uniform(-0.2, 0.2)) / arms
            foot = (feet[0] + math.cos(q) * size * 0.56, feet[1] - 2.8, feet[2] + math.sin(q) * size * 0.56)  # they come from behind the wall of the hole: no end is ever seen
            hold = (who, ((0.5 * math.cos(q), (-2.2, 0.0, 0.7, -1.0)[i % 4], 0.5 * math.sin(q))))
            late, w = 0.10 * T + 0.025 * i, (1.5, 1.05, 0.8)[i % 3] * size / 16
            where, to = self._ends(foot, hold)
            L = gone - late
            line = dict(to=to, taper=[1.4, 0.45], point=[0.12, 0.0], sag=[[0, round(-5.5 * size / 16, 2)], [grab - late + 0.1, round(-3.2 * size / 16, 2)], [L, -0.4]], bow=round(r.uniform(-2.4, 2.4), 2), sway=0.25, swayRate=1.6, pieces=14, reveal=[[0, 0, "expo-out"], [max(0.05, grab - late), 1], [L, 1]], pluck=[[0, 0], [grab - late, 1.6], [grab - late + 0.4, 0.1], [L, 0.1]])
            self.add("strand", t + late, L, where, "drag-root", asset=bark[i % 2], width=round(w, 2), tile=round(w * 6, 2), flow=-3.0, opacity=[[0, 1], [L, 1]], brightness=1.5 * power, lit=0.25, blend="alpha", importance=9, **line)
            if i % 3 == 0:
                self.add("strand", t + late, L, where, "drag-light", asset=vein, width=round(w * 0.9, 2), tile=round(w * 9, 2), flow=-22.0, opacity=[[0, 1], [L, 1]], color="#FFFFFF", brightness=1.5 * power, blend="additive", zOffset=0.1, importance=6, low=False, **line)
        self.wrap(who, t + grab, gone - grab, p, 2.1, crush=t + grab + 0.30 * (gone - grab), power=power, coils=4, art="root")
        # up with a start, then down in jerks, each deeper, each let go a little
        keys, turn = [(0, (0, 0, 0)), (grab, (0, 0, 0), "expo-out"), (grab + 0.10, (0, 1.6, 0.4), "ease-in-out")], [(0, (0, 0, 0)), (grab, (0, 0, 0)), (grab + 0.10, (-14, 0, 6), "ease-in-out")]
        room = gone - grab - 0.22
        last = room * (0.44 if pulls > 1 else 1.0)  # the last pull is the one people remember: it gets the most time
        for i in range(pulls):
            q = grab + 0.22 + ((room - last) * i / max(1, pulls - 1) if i < pulls - 1 else room - last)
            span = last if i == pulls - 1 else (room - last) / (pulls - 1)
            deep = -1.0 - 3.6 * (i + 1) / pulls if i < pulls - 1 else -size * 0.85
            keys += [(q, (0, keys[-1][1][1] + 0.25, 0), "expo-out"), (q + min(0.13, span * 0.5) if i < pulls - 1 else gone, (0, deep, 0), "ease-in-out")]
            if i == pulls - 1 and span > 0.24:  # the last of them is two hands that reach over the rim, and lose it
                keys[-1:] = [(q + span * 0.30, (0, -4.6, 0), "linear"), (q + span * 0.74, (0, -5.5, 0), "ease-in"), keys[-1]]
            turn += [(q, (6 - 4 * i, 8 * (-1) ** i, 0), "expo-out"), (q + min(0.13, span * 0.5) if i < pulls - 1 else gone, (-12, 14 * (-1) ** i, (-9, 9)[i % 2]), "ease-in-out")]
            self.shake(t + q, (0.5 + 0.35 * i) * power, 0.25)
            self.dust(t + q, (feet[0], feet[1] + 0.2, feet[2]), size * 0.3, 7, (8, 22), 0.6)
            self.light(t + q, 0.28, (feet[0], feet[1] + 3, feet[2]), (8 + 4 * i) * power, 40, p.hot)
        o = [x - y for x, y in zip(c, self._spot(who))]
        self.move(who, t, [(k[0], tuple(round(v + w, 3) for v, w in zip(k[1], o)), *k[2:]) for k in keys], turn=turn)
        self.react(who, [(max(0.0, t - 0.3), "ready"), (t + 0.10 * T, "brace", "back-out"), (t + grab + 0.06, "struggle", "expo-out"), (t + grab + 0.24 + room - last, "both-up", "expo-out")])
        a["visible"][1] = min(a["visible"][1], t + gone + 0.02)

    def shatter_body(self, who, at, palette="frost", power=1.0, mixed=0.35, way=None) -> None:
        """Somebody made of ice, stone or glass bursts: head, body, arms and legs crack into chunks that still have the colours of their clothes, fly, bounce and lie there. The stand-in is gone
        from then on (in the game, hide your real character at that moment). `encase` does it by itself when its ice breaks; `mixed` = how much of the palette is in the chunks."""
        from .kit import mix
        from .sculpt import Model
        p, t, a = self.palette(palette), self.time(at), self._stand_in(who)
        L = min(1.9, self.seconds - t - 0.04)
        if L < 0.15:
            return
        tint = {k: classic.tone(a, j) for k, j in (("torso", "Waist"), ("head", "Neck"), ("arms", "LeftElbow"), ("legs", "LeftKnee"))}
        ground = self._place_at(who, t)[1] - (0.0 if a.get("standing") else 0.0)
        for i, (part, boxes) in enumerate(BODY.items()):
            m = Model(3 + i).part("chunk", "#FFFFFF")
            for size, at_ in boxes:
                m.box(size, at_)
            broken = self.asset("broken-mesh", of=self.sculpt(f"body-{part}", m), cells=(9, 4, 9, 9)[i], clean=1)
            self.add("fracture", t, None, who, "body-breaks", asset=broken, scale=1, material="Ice" if palette == "frost" else "Slate", color=mix(tint[part], p.hot, mixed), seamColor=p.core, seamGlow=[[0, 3.0], [0.3, 0.8], [L, 0.1]], holdSeconds=0, crackSeconds=0, secondaryDelaySeconds=0, staggerSeconds=0.03, separate=round(9 * power, 2), speed=[round(5 * power, 2), round(17 * power, 2)], spreadDegrees=60,
                     crackDirection=[round(v, 2) for v in (way or (0, 9 * power, 0))], spin=[120, 760], gravity=52, drag=0.25, lifetimeSeconds=[round(L * 0.75, 3), round(L, 3)], fadeFraction=0.2, floor=round(-ground + 0.15, 3), edgeColor=p.core, edgeGlow=[[0, 5 * power], [0.3, 0.9], [L, 0.2]], edgeWidth=0.05, importance=9, low=None if i < 2 else False)
        a["visible"][1] = min(a["visible"][1], t + 0.005)

    def _pieces(self, who, t) -> tuple:
        """What somebody is made of at a moment, in the pose they are in: [(place, turn, size, colour, glow, None or the triangles of a piece of clothing)] in studs of the world,
        and the middle of their body. The body is Flame's own blocks, never a rig that was brought along: these pieces go into the game."""
        import numpy as np

        from . import motion, people
        from .xform import CF, euler_yxz
        a, now = self._stand_in(who), {}
        now = a.get("pose", {})
        for q in a.get("acts", []):
            if t < q[0] - 1e-6:
                break
            now = q[1]
        c = np.array(self._place_at(who, t), float)
        turn = [0.0, 0.0, 0.0]
        for l in self.layers:
            if l["kind"] == "path" and l["binding"] == who and l.get("turn"):
                from .curves import compile_curve, sample
                turn = sample(compile_curve([{"t": q[0], "v": q[1], "ease": q[2] if len(q) > 2 else "smooth"} for q in l["turn"]], 3), max(0.0, t - self.time(l["startMarker"]) - l.get("offsetSeconds", 0)))
        root = CF(c, euler_yxz(turn)) * CF(a.get("offset", (0, 0, 0)), euler_yxz(a.get("rotation", (0, 0, 0))))
        k, glow = a.get("scale", 1.0), a.get("glow", 0)
        P = {j: root * CF((np.asarray(f.p) + (0, 3 if a.get("standing", True) else 0, 0)) * k, f.r) for j, f in motion.forward({j: CF((0, 0, 0), euler_yxz(r)) for j, r in now.items() if j != "Root"})[1].items()}
        out = []
        for j, f in P.items():
            out.append((np.asarray(f.p), np.asarray(f.r), np.asarray(motion.SIZES[j], float) * k, classic.tone(a, j), 0.0 if isinstance(glow, (dict, list)) else float(glow or 0), None))
        mood = next((q[1] for q in reversed(a.get("moods", [])) if q[0] <= t), a.get("mood")) if a.get("mood") else None
        for x in people.pieces(a, mood, "block"):
            f = P[x["joint"]] * CF(np.array(x.get("offset", (0, 0, 0)), float) * k, euler_yxz(x.get("rotation", (0, 0, 0))))
            light, tri = x.get("glow", 0), None
            if x.get("eye"):
                light = a.get("eyeGlow", 0)
            if "key" in x:
                V, _, T = people.shape(x["key"][1])
                tri = (np.asarray(V)[np.asarray(T)] * k * x.get("scale", 1)) @ np.asarray(f.r).T
            out.append((np.asarray(f.p), np.asarray(f.r), np.array(x.get("size", (1, 1, 1)), float) * k, x["color"], float(light if not isinstance(light, list) else 0), tri))
        return out, c

    def cut_body(self, who, at, open=0.0, angle=28, eye=None, palette=None, power=1.0, lasts=1.6, high=0.5, slide=1.0) -> None:
        """Somebody is cut in two, so that it can be seen: at `at` one thin white line runs through their body, for `open` seconds nothing happens at all (the pause every sword film lives from),
        then the upper half slides down along the cut, its inside burning in the colour of the power, and both halves fall. The pose, clothes and colours are theirs. `angle` = slope of the cut
        in the picture, `eye` = where the camera stands (default: in front, on the +Z side), `lasts` = seconds until the halves are gone. Give it a close shot of its own: at most
        14 studs away, 40 to 50 degrees, and nothing bright before the body. `power.sever` does it and lets the element pour out of the cut. The stand-in is gone from then on (in the game,
        hide your real character at that moment)."""
        import numpy as np

        from .kit import mix
        from .sculpt import Model
        p, t, a = self.palette(palette or self.pal), self.time(at), self._stand_in(who)
        blocks, c = self._pieces(who, t)
        view = c - np.array(eye if eye is not None else (c[0], c[1] + 1, c[2] + 14), float)
        view /= np.linalg.norm(view)
        right = np.cross(view, (0, 1, 0))
        right /= np.linalg.norm(right)
        up = np.cross(right, view)
        q = math.radians(angle)
        line, n = right * math.cos(q) + up * math.sin(q), up * math.cos(q) - right * math.sin(q)
        # tilted a little toward the lens, so that the glowing face of the lower half is seen
        n = n * math.cos(0.55) - view * math.sin(0.55)
        mid = np.array((0, high, 0), float)
        halves = {1: Model(5), -1: Model(6)}
        for spot, r, size, color, glow, cloth in blocks:
            if cloth is not None:  # hair, a coat, a face: thin, so it needs no inside of its own
                P = cloth + (spot - c)
                for side, m in halves.items():
                    d = (P - mid) @ n * side
                    whole, part = (d >= 0).all(1), (d >= 0).any(1)
                    m.part(("glow-" if glow > 0.3 else "") + color.lstrip("#").lower(), color)
                    for tri in P[whole]:
                        m._sink.poly(tri, [(0.5, 0.5)] * 3)
                    for tri, e in zip(P[part & ~whole], d[part & ~whole]):
                        out = []
                        for i in range(3):
                            j = (i + 1) % 3
                            if e[i] >= 0:
                                out.append(tri[i])
                            if (e[i] >= 0) != (e[j] >= 0):
                                out.append(tri[i] + (tri[j] - tri[i]) * e[i] / (e[i] - e[j]))
                        m._sink.poly(np.array(out), [(0.5, 0.5)] * len(out))
                continue
            corner = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * size @ r.T + (spot - c)
            sides = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            for side, m in halves.items():
                faces, cap = [], []
                for f in sides:
                    poly, out = corner[list(f)], []
                    d = ((poly - mid) @ n) * side
                    for i in range(4):
                        j = (i + 1) % 4
                        if d[i] >= 0:
                            out.append(poly[i])
                        if (d[i] >= 0) != (d[j] >= 0):
                            x = poly[i] + (poly[j] - poly[i]) * d[i] / (d[i] - d[j])
                            out.append(x)
                            cap.append(x)
                    if len(out) > 2:
                        faces.append(np.array(out))
                m.part(("glow-" if glow > 0.3 else "") + color.lstrip("#").lower(), color)
                for f in faces:
                    self._face(m, f, (spot - c))
                if len(cap) > 2:
                    P = np.array([x for i, x in enumerate(cap) if all(np.linalg.norm(x - y) > 1e-6 for y in cap[:i])])  # every edge belongs to two sides
                    if len(P) < 3:
                        continue
                    o = P.mean(0)
                    w = np.arctan2((P - o) @ np.cross(n, line), (P - o) @ line)
                    P = P[np.argsort(w)]
                    for deep, (layer, color) in enumerate((("glow-inside", mix(p.main, p.hot, 0.45)), ("inside", mix(p.dark, p.main, 0.62)), ("inside-deep", mix(p.dark, p.main, 0.22)))):  # the edge burns, the middle has gone dark: one flat bright sheet looks like a board
                        m.part(layer, color)
                        self._face(m, o + (P - o) * (1.02, 0.80, 0.46)[deep] - n * side * (0.012 + 0.014 * deep), o + n * side)
        self._cuts = getattr(self, "_cuts", 0) + 1
        end = min(self.seconds - 0.03, t + open + lasts)
        T, o = end - t, max(0.0, open)
        a["visible"][1] = min(a["visible"][1], t)
        down = line if line[1] < 0 else -line
        ground = self._floor_under(who, c)
        fall = min(0.62, max(0.25, T - o - 0.45))
        for side, m in halves.items():
            art = self.sculpt(f"{self.id}-{who}-half-{self._cuts}{'a' if side > 0 else 'b'}", m)
            name = self._name("half")
            self.preview.setdefault("halves", {})[art] = {"who": who, "t": round(t, 4), "at": [round(float(v), 4) for v in c], "middle": [round(float(v), 4) for v in mid], "normal": [round(float(v), 6) for v in n * side]}  # films cut the real clothes along the same plane
            if side > 0:  # it slides off along the cut, tips over and drops
                keys = [(0, (0, 0, 0)), (o, (0, 0, 0), "ease-in"), (o + 0.30, down * 0.9 * slide + n * 0.05), (o + 0.30 + fall * 0.5, down * 2.3 * slide + (0, -0.5, 0) - view * 0.4, "ease-in"), (o + 0.30 + fall, down * 3.2 * slide + (0, ground - c[1] + 0.9 - 3.2 * slide * down[1], 0) - view * 0.7)]
                turn = [(0, (0, 0, 0)), (o + 0.05, (0, 0, 0), "ease-in"), (o + 0.30, (0, 0, -9 * np.sign(down @ right))), (o + 0.30 + fall, (0, 0, -78 * np.sign(down @ right)), "ease-in")]
            else:  # the legs stand a moment longer than one thinks, then they give way
                keys = [(0, (0, 0, 0)), (o + 0.30 + fall * 0.55, (0, 0, 0), "ease-in"), (min(T, o + 0.42 + fall * 1.3), tuple(view * 1.2 + (0, -1.6, 0)))]
                tip = _tilt(view, right)
                turn = [(0, (0, 0, 0)), (o + 0.30 + fall * 0.5, (0, 0, 0), "ease-in"), (min(T, o + 0.42 + fall * 1.3), tip)]
            clean = [(round(min(k[0], T), 3), tuple(round(float(v), 3) for v in k[1]), *k[2:]) for k in keys]
            self.thing(name, art, t, T, tuple(round(float(v), 3) for v in c), clean, [(round(min(k[0], T), 3), *k[1:]) for k in turn], material="SmoothPlastic", color="#FFFFFF", grow=0, out=min(0.3, T * 0.3))
        # the line: through in a blink, a hair of light that stays during the pause, and wide open when they part
        far, reach = line * 3.4, c + mid - view * 1.3
        A, B = reach - far, reach + far
        thin = [[0, 0.30 * power], [0.10, 0.06], [max(0.11, o), 0.05], [o + 0.12, 0.5 * power, "ease-out"], [o + 0.5, 0.02]]
        self.add("bolt", t, min(T, o + 0.5), tuple(round(float(v), 3) for v in A), "cut-hair", to=[round(float(v), 3) for v in B - A], segments=3, roughness=0, branches=0, variants=1, restrikeRate=0, width=[k for i, k in enumerate(thin) if not i or k[0] > thin[i - 1][0]], haloWidth=9, haloOpacity=0.6,
                 color="#FFFFFF", haloColor=p.main, reveal=[[0, 0, "expo-out"], [0.07, 1]], opacity=[[0, 1], [max(0.08, o), 0.9], [o + 0.5, 0]], importance=9)
        self.star(t, tuple(round(float(v), 3) for v in B), 5 * power, 0.22, p)
        spot = tuple(round(float(v), 3) for v in reach)
        self.star(t + o, spot, 11 * power, 0.3, p, power=2.2 * power)
        self.shake(t, 0.25 * power, 0.12)
        self.shake(t + o, 0.7 * power, 0.35)
        self.light(t + o, min(1.0, T - o), spot, 9 * power, 26, p.main)
        if o > 0.05:
            self.light(t, o, spot, 2.2 * power, 14, p.hot)

    @staticmethod
    def _face(m, P, inside) -> None:
        """One flat polygon of a solid, wound so that it looks away from `inside`."""
        import numpy as np
        k = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(k) < 1e-9:
            return
        if k @ (P.mean(0) - np.asarray(inside, float)) < 0:
            P = P[::-1]
        m._sink.poly(P, [(0.5, 0.5)] * len(P))

    def _floor_under(self, who, c) -> float:
        """How high the ground is under somebody: their own feet if they stood there from the start, else 0."""
        return min(float(c[1]) - 3.0, max(0.0, float(self._spot(who)[1]) - 3.0))

    def send_flying(self, who, at, way=None, far=33, high=5.5, seconds=0.84, power=1.0, palette=None, element=None, side=1, press=0.0) -> tuple:
        """SOMEBODY IS HIT AND EVERYBODY SEES IT. At `at` they fold round the blow and are carried out of it in front of the burst, thrown open like a doll; folded round it at first, then open;
        they come down hard, bounce, skid and lie there. With the wake they drag, light on their edges, and the stone (or water) they break when they land. Without it a finish is a
        fire that somebody disappears in. `way` = (x, z) they fly along (else away from the caster), `far` = studs, `high` = how high they go, `seconds` = until they land. `press` = 0.13: the hit is held.
        At `at` it touches them and their body snaps round it, everything stands still for that long, and only then they are torn away. Until `at` their feet stay where they are. `element` gives the wake and
        the landing its look (`power.send_flying(...)` does that). Film it with `s.flying_shot(who, at)`. Returns (when they land, where)."""
        a, t = self._stand_in(who), self.time(at)
        c = self._place_at(who, max(0.0, t - 0.01))
        home = self._spot(who)
        me = self._spot("caster") if self.caster_at is not None else (c[0], 0, c[2] + 10)
        d = way or (c[0] - me[0], c[2] - me[2])
        n = math.hypot(*d) or 1.0
        d, p, T = (d[0] / n, d[1] / n), self.palette(palette or (element.pal if element else self.pal)), float(seconds)
        sea, lie = "water" in self.set, 0.95  # on top of what they broke, not in it
        # how far and how high at which moment: torn away, then hanging, then falling
        way_ = [(0.0, 0.0, 0.0), (0.05, 0.22, 0.13), (0.16, 0.42, 0.48), (0.28, 0.56, 0.86), (0.42, 0.68, 1.0), (0.60, 0.79, 0.86), (0.80, 0.90, 0.50), (1.0, 1.0, 0.0)]
        base = [c[i] - home[i] + ((d[0] * 1.2, 0.0, d[1] * 1.2)[i] if press else 0) for i in range(3)]
        down = lie - home[1] if not sea else -home[1] - 0.6
        at_ = lambda f, h: (round(base[0] + d[0] * far * f, 3), round((base[1] + (down - base[1]) * f ** 2) + high * h, 3), round(base[2] + d[1] * far * f, 3))
        keys = [(round(q * T, 3), at_(f, h), "ease-out" if i == 1 else "linear" if i else "linear") for i, (q, f, h) in enumerate(way_)]
        rest = [] if sea else [(T + 0.12, at_(1.07, 0.30), "ease-out"), (T + 0.25, at_(1.13, 0.0), "ease-in"), (T + 0.72, at_(1.25, 0.0), "expo-out")]  # up once more, down, and they skid
        if sea:
            rest = [(T + 0.16, tuple(q + (0.7 if i == 1 else 0) for i, q in enumerate(at_(1.03, 0.0))), "ease-out"), (T + 0.8, tuple(q - (6 if i == 1 else 0) for i, q in enumerate(at_(1.06, 0.0))), "ease-in")]  # the sea carries them for a moment, then it has them
        turn = [(0, (0, 0, 0)), (0.08 * T, (-38, 30 * side, 6 * side), "expo-out"), (0.30 * T, (-92, 66 * side, 8 * side), "linear"), (0.55 * T, (-215, 78 * side, 4 * side), "linear"), (0.78 * T, (-345, 76 * side, 0), "linear"), (T, (-456, 72 * side, 0), "linear"), (T + 0.26, (-449, 66 * side, 0), "ease-out")]  # once over backwards, side on, so that it reads like a wheel and never hangs in the air
        if self.seconds - t < T * 0.6:
            from .core import FlameError
            raise FlameError("They have no time to fall.", "too-short", fix=f"Leave at least {T:.1f} s of the scene after the blow, or give `seconds=`.")
        blow, t = t, t + press  # from here on `t` is the moment they are torn away
        if press:
            shove = 2.6 if getattr(element, "wet", False) else 1.7  # a body of water gives way and closes round them: they must still be seen before it
            still = lambda k: tuple(round(c[i] - home[i] + (d[0], 0, d[1])[i] * k, 3) for i in range(3))
            shift = lambda ks: [(round(k[0] + press, 4), *k[1:]) for k in ks]
            self.move(who, blow, [(0, still(0)), (0.034, still(shove), "expo-out"), (press, still(shove + 0.05), "linear"), *shift([*keys[1:], *rest])], turn=[(0, (0, 0, 0)), (0.034, (-12, 0, 5 * side), "expo-out"), (press, (-15, 0, 6 * side), "linear"), *shift(turn[1:])], hover={})
            front = (c[0] - d[0] * 0.9, c[1] + 0.6, c[2] - d[1] * 0.9)
            p_ = self.palette(palette or (element.pal if element else self.pal))
            self.star(blow, front, 11, 0.15, p_, power=2.6 * power)
            self.sparks(blow, front, int(50 * power), (30, 90), (0.10, 0.30), 0.16)
            self.shake(blow, 1.1 * power, 0.22)
            self.star(t - 0.02, front, 13, 0.14, p_, power=2.4 * power)  # and it goes off ON them, not somewhere beside them
            self.ring(t - 0.01, front, 13, 0.3, p_, flat=False)
            if element:
                element.bits(t - 0.02, None, front, 2.4, 1.4 * power, 0.7, burst=70)
            if not sea:
                self.dust(blow, (c[0] + d[0] * 1.5, 0.0, c[2] + d[1] * 1.5), 2.0, 7, (10, 26), 0.6)
        else:
            self.move(who, t, keys + rest, turn=turn, hover={})
        was = [k for k in a.get("acts") or [[0.0, a["pose"]]] if k[0] < blow - 0.03]
        moods = [k for k in a.get("moods") or [] if k[0] < blow - 0.05]
        # they do nothing at all until it touches them: a body that folds up before the blow has not been hit, it has jumped
        acts = [*was, [round(blow - 0.004, 3), was[-1][1] if was else a["pose"]]]
        self.react(who, [(blow + 0.034, "struck", "expo-out"), (t + 0.10 * T, "struck"), (t + 0.30 * T, "flung", "back-out"), (t + 0.62 * T, "crushed", "ease-in-out"), (t + 0.86 * T, "flung", "ease-in-out"), (t + T, "crushed", "ease-in"), (t + T + 0.22, "sprawled", "back-out")])
        a["acts"], a["moods"] = acts + a["acts"], moods + a["moods"]
        land = tuple(round(home[i] + at_(1.0, 0.0)[i], 3) for i in range(3))
        flight = [(k[0], tuple(home[i] + k[1][i] for i in range(3))) for k in keys + rest]
        self._flown = {**self.__dict__.get("_flown", {}), who: {"who": who, "hit": blow, "t": t, "T": T, "flight": flight, "d": d, "side": side}}
        # light that travels with them: from the burst on their back, cool or warm from the camera's side, so that they never are a black speck
        s_ = min(T + 1.1, self.seconds - t - 0.02)
        self.light(t, s_, (who, (-d[0] * 5, 2.5, -d[1] * 5)), 14 * power, 22, p.hot, [[0, 14 * power], [0.5 * T, 10 * power], [s_, 0]])
        self.light(t, min(T, s_), (who, (d[1] * 4.5 * side, 4.0, -d[0] * 4.5 * side)), 7, 13, p.main, [[0, 7], [T * 0.7, 6], [min(T, s_), 0]])
        self.light(t, s_, (who, (d[0] * 5 - d[1] * 4, 4.5, d[1] * 5 + d[0] * 4)), 4.0, 15, "#FFF4E8", [[0, 3.2], [min(T, s_ * 0.8), 4.0], [s_, 3.0]])
        if element:
            dense = [(q, tuple(self._between(flight, q))) for q in (T * i / 14 for i in range(15))]
            element.trail(t + 0.04, dense[:10], power, 3.4, 0.28)
            for x in (-1, 1):
                element.trail(t + 0.07, [(q, (v[0] - d[1] * 1.3 * x, v[1] - 0.5 * x, v[2] + d[0] * 1.3 * x)) for q, v in dense[:9]], power, 1.3, 0.3)
            element.bits(t + 0.05, T * 0.7, who, 2.2, 1.0 * power, 0.7)
        h, ground = t + T, (land[0], 0.0, land[2])
        if h < self.seconds - 0.25:
            if sea:
                self.splash(h - 0.08, ground, 12, 5, 0.9, power, palette=p if element and element.wet else None)
                self.ripple(h + 0.03, ground, 24, 1.8, 0.8)
            else:
                self.dust(h, ground, 4, 12, (8, 26), 1.3)
                self.debris(h, ground, 16, (0.2, 0.9), (14, 34), 0.75, radius=2.5)
                self.crater_pit(h, ground, 5.5, palette=p, glow=0.2)  # a dent beside the wound of the blow, never a second one
                self.dust(h + 0.26, tuple(g + q * far * 0.18 for g, q in zip(ground, (d[0], 0, d[1]))), 2.5, 7, (5, 14), 1.0)
            self.shake(h, 0.7 * power, 0.35)
        return h, land

    @staticmethod
    def _between(keys, q):
        for (a, u), (b, v) in zip(keys, keys[1:]):
            if q <= b:
                k = (q - a) / ((b - a) or 1)
                return tuple(x + (y - x) * k for x, y in zip(u, v))
        return keys[-1][1]

    def _keep_in_sight(self) -> None:
        """Whoever is thrown out of a blow stays a dark, sharp shape before its light: every glow and star the blow puts over the whole picture stands behind them, and the flash is weaker while they leave."""
        from .kit import mix
        for f in self.__dict__.get("_flown", {}).values():
            for l in self.layers:
                t = self.marks[l["startMarker"]] + l.get("offsetSeconds", 0.0)
                if not f["hit"] - 0.04 <= t <= f["t"] + 0.3 or l["id"] in self.__dict__.get("_softened", ()):
                    continue
                if l["kind"] == "card" and l.get("faceCamera") and l["id"].startswith(("glow", "star")) and isinstance(l.get("binding"), str) and l["binding"] != f["who"]:
                    v = l.get("size", [1, 1])
                    big = max(k[1][0] for k in v) if isinstance(v[0], list) else v[0]
                    if big > 14:
                        l["zOffset"] = round(min(l.get("zOffset", 0.0), -min(18.0, 3.0 + 0.2 * big)), 2)
                elif l["kind"] == "post" and t > f["hit"] + 0.02:
                    for name, one in (("exposure", 1.0), ("zoom", 0.0), ("brightness", 0.0)):
                        if isinstance(l.get(name), list):
                            l[name] = [[k[0], round(one + (k[1] - one) * 0.3, 4), *k[2:]] if k[1] > one else k for k in l[name]]
                    if isinstance(l.get("tint"), list):  # one colour over everything would take their own colours away
                        l["tint"] = [[k[0], mix(k[1], "#FFFFFF", 0.65), *k[2:]] for k in l["tint"]]
                    self.__dict__.setdefault("_softened", set()).add(l["id"])

    def flying_shot(self, who, at=None, until=None, side=None, lead=0.0, fov=58, near=9.5) -> float:
        """The camera for `send_flying` (call that first): one long shot of the whole blow. With `lead` seconds it is there before it, square to the line it comes along, so that everybody sees it touch them;
        then it runs after them while they shoot across the picture, gets ahead and looks back, low, until they lie there with the burst behind them. Returns the time it ends (`until`, else when they lie still or are under water): cut there to
        the widest picture you have, with the one who did it."""
        f = self.__dict__.get("_flown", {}).get(who)
        if not f:
            from .core import FlameError
            raise FlameError(f"Nobody sent '{who}' flying.", "not-flying", fix=f's.send_flying("{who}", hit) first, then s.flying_shot("{who}").')
        hit, t, T, d, side = f["hit"], f["t"], f["T"], f["d"], side or f["side"]
        end = min(self.seconds, self.time(until) if until is not None else t + T + (0.22 if "water" in self.set else 0.36))
        across = (-d[1] * side, d[0] * side)
        big = self.__dict__.get("_ball") or {}
        big = big["size"] if big and abs(big["hit"] - hit) < 0.05 else 0.0
        wide, v0 = 11.0 + 0.30 * big, f["flight"][0][1]
        def view(q):
            """Beside them all the way: they are thrown ACROSS the picture, from its middle towards its edge, and the camera only runs after them. It gets ahead of them little by little and looks back, so that they
            come nearer with the burst behind them. A camera that stays level with them would take the speed out of it: they would seem to hang in the air."""
            q = max(0.0, q)
            v, k = self._between(f["flight"], q), min(1.0, q / (0.8 * T))
            k = k * k * (3 - 2 * k)
            gone = (v[0] - v0[0]) * d[0] + (v[2] - v0[2]) * d[1]
            ahead = min(gone, 6.6 * (1 - math.exp(-gone / 6.0)) + 1.0 * k)  # how far in front of the middle of the picture they are
            to = (v[0] - d[0] * (ahead + 0.26 * big * (1 - k)), v0[1] + (v[1] - v0[1]) * 0.8 + 0.16 * big * (1 - k), v[2] - d[1] * (ahead + 0.26 * big * (1 - k)))
            back, off, up = 0.6 + near * (1 - (1 - min(1.0, q / (0.28 * T))) ** 2), wide + (13.0 - wide) * k, 2.6 + 2.0 * math.sin(math.pi * min(1.0, q / (0.5 * T))) - 0.4 * k  # over the stones that the blow throws up, then low again
            return (to[0] + d[0] * back + across[0] * off, up, to[2] + d[1] * back + across[1] * off), tuple(round(x, 3) for x in to)
        if lead:
            e, l = view(0)
            self.cut(hit - lead, tuple(l[i] + (e[i] - l[i]) * (1.12 if i != 1 else 1.0) for i in range(3)), l, fov + 2, 4 * side)
            self.shot(hit - 0.01, e, l, fov, 2 * side, "ease-out")
            if t - hit > 0.03:  # held with it
                self.shot(t, tuple(l[i] + (e[i] - l[i]) * (0.94 if i != 1 else 1.0) for i in range(3)), l, fov - 3, 2 * side, "ease-out")
        else:
            self.cut(hit, *view(0), fov, 2 * side)
        marks = [q * T for q in (0.05, 0.1, 0.16, 0.23, 0.32, 0.46, 0.62, 0.8, 1.0)]  # they are torn away faster than anybody can follow, but never out of the picture
        for q in [m for m in marks if t + m < end - 0.12] + [end - t - 0.02]:
            e, l = view(q)
            self.shot(t + q, e, l, fov + 6 * min(1.0, q / (0.3 * T)) - 3 * max(0.0, q / T - 0.6), side * (2 - 8 * q / T), "linear")
        return end

    def left_behind(self, who, at, where=None, what=None, until=None, size=1.3) -> tuple:
        """All that is left of somebody: something they wore is thrown out of the blow, turns over in the air, rings on the stone, bounces and lies still, or their blade comes down point first and stays
        standing in the ground. It tells what became of them without a body, and it is a last picture: low camera 5 studs before it, the winner behind it. `where` = where it lands (else before
        the caster's feet, in the picture of `last_face`), `what` = "crown", "horn", "beads", "hood", "scarf", "bow", "plate", "collar" or a weapon such as "katana" (else what tells most about them). Lands 1.1 s after `at`. Returns the place."""
        import numpy as np
        from . import people
        from .outfits import REACH, weapon
        from .sculpt import Model
        a, t = self._stand_in(who), self.time(at)
        has = [x for x in a.get("wears", []) if x.get("mesh")]
        arms = [k for k in ("greatsword", "katana", "scythe", "spear", "staff", "dagger")]
        if what is None:
            armed = any(x["mesh"] in ("blade", "sword", "sickle") for x in has)
            what = next((m for m in ("crown", "horn") if any(x["mesh"] == m for x in has)), None) or ("katana" if armed else next((m for m in ("beads", "scarf", "hood", "bow", "plate", "collar") if any(x["mesh"] == m for x in has)), "scarf"))
        c, me = self._place_at(who, t), self._spot("caster")
        P = tuple(where) if where is not None else (me[0] + math.copysign(0.8, c[0] - me[0]), 0.0, me[2] + 4.0) if self.caster_at is not None else (c[0] * 0.4 + 2.0, 0.0, c[2] * 0.4)
        m, stuck = Model(3), what in arms
        def put(x, k):
            m.part(f"p{k}", x["color"])
            o = np.array(x.get("offset", (0, 0, 0)), float)
            if "mesh" in x:
                V, _, T = people.shape(people._key("mesh", x["mesh"], **{q: v for q, v in x.items() if q not in people.KEEP})[1])
            else:
                V, _, T = None, None, None
            return o, V, T
        if stuck:
            with m.place(turn=(-90, 0, 0)):
                for k, x in enumerate(weapon(what, next((q["color"] for q in has if q.get("tag") == "hilt"), None))):
                    o, V, T = put(x, k)
                    o = o + (0, 0.45, 0)
                    if V is None:
                        m.box(x["size"], at=tuple(o))
                    else:
                        for q in T:
                            m._sink.poly(V[q] + o, [(0.5, 0.5)] * len(q))
            deep = REACH.get(what, 4.8) * 0.72
        else:
            x = next((q for q in has if q["mesh"] == what), {"mesh": what, "color": a["colors"].get("all") or self.pal.main})
            _, V, T = put(x, 0)
            V = V - (V.min(axis=0) + V.max(axis=0)) / 2
            size = size * max(1.0, 1.15 / float(np.ptp(V, axis=0).max()))
            for q in T:
                m._sink.poly(V[q], [(0.5, 0.5)] * len(q))
            deep = float(np.ptp(V[:, 1])) / 2 * size + 0.04
        asset = self.sculpt(f"{self.id}-left-{what}", m)
        L = min(self.seconds - 0.02, self.time(until) if until is not None else self.seconds - 0.02) - t
        Q = (round(P[0], 3), round(P[1] + deep, 3), round(P[2], 3))
        up = [round(c[0] - Q[0], 3), max(1.0, c[1] - Q[1]), round(c[2] - Q[2], 3)]
        mid = [round(up[0] * 0.45, 3), 13.0, round(up[2] * 0.45, 3)]
        lands = [[1.10, [0, 0, 0]]] if stuck else [[1.10, [0.0, 0.05, 0.0], "ease-out"], [1.32, [0.25, 1.5, 0.2], "ease-in"], [1.54, [0.1, 0.03, 0.1], "ease-out"], [1.66, [0.05, 0.3, 0], "ease-in"], [1.78, [0, 0, 0]]]
        hot = next((q.get("color") for q in has if q["mesh"] == what), "#C9D6EE")
        metal = stuck or what in ("crown", "plate")
        self.add("shape", t, L, Q, "left-of", asset=asset, material="Metal" if metal else "SmoothPlastic", color="#FFFFFF", size=[size if not stuck else 1.15] * 3, spinAxis=[1, 0.12, 0] if stuck else [0.45, 0.9, 0.1], edgeColor=self.pal.hot, edgeGlow=0.16, edgeWidth=0.007, importance=10,
                 move=[[0, up, "ease-out"], [0.55, mid, "ease-in"], *lands, *([[L, [0, 0, 0]]] if L > 1.8 else [])], spin=[[0, 0, "linear"], [1.10, 706 if stuck else 700, "ease-out"], [1.24 if stuck else 1.9, 726 if stuck else 1060, "ease-out"], [max(L, 1.95), 720 if stuck else 1080]])
        for late, k in ((1.10, 1.0), *(() if stuck else ((1.54, 0.6), (1.78, 0.35)))):
            if t + late < self.seconds - 0.1:
                if metal:
                    self.clang(t + late, (Q[0], P[1] + 0.3, Q[2]), power=0.55 * k)
                self.dust(t + late, (Q[0], P[1] + 0.2, Q[2]), 2.4 * k, 6, (4, 12), 0.5)
                self.shake(t + late, 0.35 * k, 0.2)
        if L > 1.3:
            self.light(t + 1.0, L - 1.0, (Q[0] + 1.8, P[1] + 3.4, Q[2] - 2.6), 5, 13, hot if metal else "#FFE9D0")
        return P

    def giant_hand(self, who, at, seconds, size=13, grab=0.45, let=None, palette=None, power=1.0, face=None, down=False, solid=False) -> str:
        """A huge clawed hand breaks out of the ground behind somebody, stands open over them for a moment and shuts round them `grab` seconds after `at`; it holds them until the end, trembling, or opens again at
        the moment `let`. `down` = it sinks into the ground at the end and takes them along. For shadows, demons, stone, water, blood: black with burning edges, or `solid` in the thick colours of the palette.
        `size` = how wide the palm is, `face` = the direction (x, z) the palm looks (else toward the caster). Film it from the front and low, the fingers against the sky. Returns its place, for lights and moves."""
        from .kit import mix
        from .sculpt import Model
        p, t, S = self.palette(palette or self.pal), self.time(at), float(size)
        T = min(seconds, self.seconds - 0.03 - t)
        c, me = self._place_at(who, t), self._spot("caster")
        fx, fz = face if face is not None else (me[0] - c[0], me[2] - c[2])
        n = math.hypot(fx, fz) or 1.0
        fx, fz = fx / n, fz / n
        W = lambda x, y, z: (x * fz + z * fx, y, -x * fx + z * fz)  # across, up, forward out of the palm
        way = lambda pts: [W(*(S * v for v in q)) for q in pts]
        name, floor = self._name("giant-hand"), c[1] - 3.0
        close = 0.28 * S - 1.2  # the palm stands right behind their back, whatever its size
        place = self.point(name, tuple(round(u + v, 3) for u, v in zip(c, W(0, 0, close))))
        skin = self.paint("thorn-root", 1024, self._deep(p) if solid else self._bark(p), seed=23)
        shut, sink = min(grab, T * 0.5), min(0.75, T * 0.35)
        deep = -1.9 * S - (c[1] - floor)
        rise = [(0, (0, deep, 0), "expo-out"), (shut * 0.62, (0, 0.20 * S, 0), "ease-in-out"), (shut, (0, 0.14 * S, 0), "linear")]
        for i in range(max(1, int((T - shut - sink - 0.02) / 0.12))):  # it trembles with the force it uses
            rise.append((shut + 0.12 * (i + 1), (round(0.05 * (-1) ** i, 3), round(0.14 * S + 0.06 * (i % 3 - 1), 3), 0), "linear"))
        rise += [(T - sink, (0, 0.14 * S, 0), "ease-in"), (T, (0, deep, 0))] if down or let is None or self.time(let) - t < T - 0.4 else [(T, (0, 0.14 * S, 0))]
        self.move(place, t, rise)
        opens = None if let is None else self.time(let) - t
        def bend(half, wide, fist, late):  # the angle of a joint over time: thrown open, shut with a snap, a little deeper while it squeezes
            keys = [(0, half, "expo-out"), (shut * 0.62, wide, "expo-in"), (shut + late, fist + 4, "ease-out"), (min(T, shut + late + 0.10), fist, "ease-in-out")]
            if opens is not None:
                keys = [q for q in keys if q[0] < opens - 0.01] + [(opens, fist, "expo-out"), (min(T, opens + 0.22), wide, "linear")]
            else:
                keys.append((T, fist + 6, "linear"))
            def value(x):
                i = next((i for i in range(len(keys) - 1) if x <= keys[i + 1][0]), None)
                if i is None:
                    return keys[-1][1]
                (t0, a, e), (t1, b, _) = keys[i], keys[i + 1]
                return a + (b - a) * ease(EASES.index(e), 0.0 if t1 <= t0 else min(1.0, max(0.0, (x - t0) / (t1 - t0))))
            return value
        def joint(value, extra=None):  # keys close together where it moves fast, so that the outer half of the finger never leaves the inner one
            fast = [0.0, *(shut * 0.62 * k / 5 for k in range(1, 6)), *(shut * (0.62 + 0.38 * k / 6) for k in range(1, 7)), *(shut + 0.04 * k for k in range(1, 7))]
            if opens is not None:
                fast = [x for x in fast if x < opens] + [opens + 0.22 * k / 6 for k in range(7)]
            when = sorted({round(min(T, x), 3) for x in fast} | {round(T, 3)})
            return [(x, value(x) + (extra(x) if extra else 0.0)) for x in when]
        look = dict(material="Slate", color="#FFFFFF", skin=skin, edgeColor=p.main, edgeGlow=1.5 * power, edgeWidth=0.05, importance=10)
        m = Model(5).part("arm", "#FFFFFF")
        m.tube(way([(0.02, -2.6, -0.62), (-0.03, -1.6, -0.56), (0.02, -0.95, -0.50), (0, -0.62, -0.46)]), [0.27 * S, 0.24 * S, 0.19 * S, 0.20 * S], 16, smooth_path=6)
        with m.place(W(0, 0, -0.46 * S), (0, math.degrees(math.atan2(fx, fz)), 0), (1, 1, 0.36)):  # the palm is wide and flat
            m.tube([(0, y * S, 0) for y in (-0.70, -0.48, -0.20, 0.06, 0.22, 0.28)], [q * S for q in (0.17, 0.30, 0.42, 0.50, 0.47, 0.30)], 18, smooth_path=4)
        for i in range(7):  # thorns down the forearm
            y, q = -0.8 - 0.22 * i, (i % 2 * 2 - 1)
            a = W(0.20 * S * q, y * S, -0.52 * S)
            m.spike(a, tuple(u + v for u, v in zip(a, W(0.26 * S * q, 0.24 * S, -0.10 * S))), 0.05 * S, 5)
        self.add("shape", t, T, place, "giant-palm", asset=self.sculpt(f"{self.id}-{name}-palm", m), size=[1, 1, 1], **look)
        ahead = 0.24 + 2.4 / S  # how far a shut finger reaches out from the palm: a body fits between them, and nothing more
        for i in range(5):
            if i < 4:                                                                  # up out of the palm, over them, and down before them with the claw
                k = (0.94, 1.04, 1.02, 0.88)[i]
                base, axis, up = W(S * (-0.39 + 0.26 * i), S * (0.12 + 0.05 * (i in (1, 2))), -0.42 * S), W(1, 0, 0), lambda v: W(0, v, 0)
                inner, outer = bend(24, -30 - 4 * i, 78, 0.03 * i), bend(40, 30, 104, 0.03 * i)
                turn = lambda a, v: W(0, math.cos(math.radians(a)) * v, math.sin(math.radians(a)) * v)
                near, far, fat = ahead * k, 0.62 * k, 0.118
            else:                                                                     # the thumb: round from the side and across their legs
                base, axis, up = W(-0.46 * S, -0.30 * S, -0.40 * S), W(0, 1, 0), lambda v: W(0, 0, v)
                inner, outer = bend(-20, -72, -4, 0.05), bend(20, 14, 98, 0.05)
                turn = lambda a, v: W(math.sin(math.radians(a)) * v, 0, math.cos(math.radians(a)) * v)
                near, far, fat = ahead + 0.19, 0.66, 0.112
            back = W(0, 0, -1) if i < 4 else W(-1, 0, 0)
            line = lambda pts: [tuple(S * (u * q[0] + v * q[1]) for u, v in zip(up(1), back)) for q in pts]
            m = Model(7 + i).part("finger", "#FFFFFF")
            m.tube(line([(-0.10, 0), (0.06, 0.015), (near * 0.5, 0.035), (near * 0.92, 0.02), (near + 0.07, 0), (near + 0.10, 0)]), [S * fat * v for v in (0.8, 1.0, 0.82, 1.0, 0.72, 0.02)], 16, smooth_path=16)
            m.spike(line([(near * 0.96, 0.05)])[0], line([(near + 0.06, 0.26)])[0], 0.05 * S, 5)
            tip = Model(17 + i).part("finger", "#FFFFFF")
            tip.tube(line([(-0.10, 0), (-0.07, 0), (0.05, 0.02), (far * 0.40, 0.045), (far * 0.62, 0.035), (far * 0.80, 0), (far, -0.075)]), [S * fat * v for v in (0.02, 0.72, 0.96, 0.72, 0.80, 0.46, 0.03)], 16, smooth_path=18)
            first = joint(inner)
            at_rest, knuckle = turn(0.0, near * S), [(x, turn(a, near * S)) for x, a in first]
            self.add("shape", t, T, place, "giant-finger", offset=[round(v, 3) for v in base], asset=self.sculpt(f"{self.id}-{name}-finger-{i}", m), size=[1, 1, 1], spinAxis=[round(v, 4) for v in axis],
                     spin=[[x, round(a, 2), "linear"] for x, a in first], **look)
            self.add("shape", t, T, place, "giant-claw", offset=[round(u + v, 3) for u, v in zip(base, at_rest)], asset=self.sculpt(f"{self.id}-{name}-claw-{i}", tip), size=[1, 1, 1], spinAxis=[round(v, 4) for v in axis],
                     spin=[[x, round(a, 2), "linear"] for x, a in joint(inner, outer)], move=[[x, [round(u - v, 3) for u, v in zip(q, at_rest)], "linear"] for x, q in knuckle], **look)
        ground = (c[0] - fx * 0.5 * S, floor, c[2] - fz * 0.5 * S)
        self.debris(t + 0.03, ground, int(26 * power), (0.3, 1.5), (22, 60), 0.85, radius=0.35 * S)
        self.dust(t + 0.02, ground, 0.5 * S, 10, (10, 30), 0.9)
        self.shake(t + 0.03, 0.9 * power, 0.35)
        self.shake(t + shut, 1.1 * power, 0.35)
        self.ring(t + shut, (c[0], c[1], c[2]), 2.4 * S, 0.35, p, flat=False)
        self.light(t, T, (place, W(0.9 * S, 0.7 * S, -1.1 * S)), 4.5 * power, 3.0 * S, p.main)  # from behind: its outline is what is seen
        self.light(t, T, (place, W(-0.6 * S, 0.2 * S, 1.1 * S)), 2.6, 2.2 * S, mix(p.hot, "#FFFFFF", 0.4))
        self.flinch(who, t + shut, 1.4, (-fx, 0.3, -fz))
        self.react(who, [(max(0.0, t - 0.2), "ready"), (t + shut * 0.5, "lean-back", "back-out", "wide"), (t + shut, "crushed", "expo-out"), (t + shut + 0.3, "struggle", "back-out", "shout"), (t + max(shut + 0.7, T * 0.8), "crushed", "ease-in-out", "shout")])
        if down:
            self.move(who, t, [(0, (0, 0, 0)), (T - sink, (0, 0.3, 0), "ease-in"), (T, (0, deep, 0))])
            a = self._stand_in(who)
            a["visible"][1] = min(a["visible"][1], t + T)
        return place

    def portrait(self, at, seconds, who="caster", color=None, power=1.0, side=1, turned=False) -> None:
        """Light for a face: a warm key from the front and the power's own colour along the edge behind them. For every shot where somebody fills the picture: dark clothes before a dark sky are a
        black hole in the film. `side` = 1 or -1, where the key stands. `turned` = they have turned round (pose "turn-away") and look the other way."""
        p, T = self.pal, seconds
        fade = lambda k: [[0, 0], [min(0.12, T * 0.3), k * power], [max(T * 0.7, T - 0.2), k * power], [T, 0]]
        up = 3.0 if who == "caster" else 0.0
        turn = 0.0 if who == "caster" else math.radians(next((a["rotation"][1] for a in self.actors if a.get("binding") == who and a.get("rotation")), 0.0))
        turn += math.pi if turned else 0.0
        def spot(x, y, z):
            return (who, (round(x * math.cos(turn) + z * math.sin(turn), 2), round(up + y, 2), round(-x * math.sin(turn) + z * math.cos(turn), 2)))
        self.light(at, T, spot(3.6 * side, 2.6, -6.5), 3.2 * power, 15, "#FFF0DC", fade(3.2))
        self.light(at, T, spot(-3.4 * side, 3.4, 3.6), 7.0 * power, 13, color or p.main, fade(7.0))
        self.light(at, T, spot(3.8 * side, 1.0, 3.2), 4.0 * power, 12, color or p.hot, fade(4.0))


__all__ = ["Feats"]
