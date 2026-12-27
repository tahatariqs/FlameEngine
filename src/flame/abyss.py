"""Darkness with a body, and holes that really go down. A shadow on the floor drawn as a picture is a sticker: people see it at once. These two are what to use instead: `dark_matter`,
something black and thick that comes up out of the floor in any shape, and `void`, an opening one looks down into, with mist, light and stars at several depths."""
from __future__ import annotations

import json
import math

from . import darkmatter
from .core import FlameError


def _r(v) -> list:
    return [round(float(q), 3) for q in v]


class Abyss:
    """Mixed into `flame.kit.Scene`."""

    def void(self, at, seconds, where, size=16, palette=None, power=1.0, depth=None, close=0.35, rim=1.0, quiet=False) -> None:
        """A HOLE INTO NOTHING, in the floor: it whips open with a torn, burning rim, and under it there is a real space: ledges of torn light that get darker the deeper they are, mist that turns,
        sparks that sink into it, and far down a night with stars. The camera moves and everything in it shifts, because it all lies at its own depth. At the end it snaps shut.
        Whoever stands on it can fall, be pulled through (`drag_under`) or climb out (`s.move` upward); `dark_matter` can come out of it. FILM IT FROM ABOVE (eye at least `size` high), or
        nobody sees that it is a hole. `size` = width in studs, `rim` = how strong its edge burns, `quiet` = no dust and shake, for a hole that belongs to something bigger."""
        from .kit import mix
        p, t, T, (x, y, z) = self.palette(palette or self.pal), self.time(at), seconds, self._spot(where)
        D, open_ = depth or size * 1.1, min(0.32, T * 0.3)
        R, far = size * 0.44, D * 2.6
        black = [mix(p.dark, "#000000", 0.95), mix(p.dark, "#000000", 0.8), mix(p.dark, "#000000", 0.45), p.dark, p.main, p.hot]
        night = [mix(p.dark, "#000000", 0.965), mix(p.dark, "#000000", 0.80), mix(p.dark, "#000000", 0.40), mix(p.dark, p.main, 0.35), mix(p.main, "#FFFFFF", 0.55)]
        wide = lambda k: [[0, [size * k * 0.05] * 2, "back-out"], [open_, [size * k] * 2], [T - close, [size * k * 1.03] * 2, "ease-in"], [T, [size * k * 0.02] * 2]]
        if self.set.get("floor") is not None:  # the stage floor is really opened; in a game the runtime is handed the floor part to open
            self.set["floor"].setdefault("holes", []).append({"at": [round(x, 3), round(z, 3)], "radius": [[round(t, 3), 0], [round(t + 0.25 * open_, 3), round(R * 0.72, 3)], [round(t + 0.6 * open_, 3), round(R * 1.06, 3)], [round(t + open_, 3), R], [round(t + T - close, 3), size * 0.45], [round(t + T, 3), 0]]})
        before = len(self.layers)
        # the night under it: a dome upside down, so wide that its wall is never seen
        for name, k, ex in (("void-black", 1.04, dict(color=night[0], blend="alpha")), ("void-night", 1.0, dict(color="#FFFFFF", blend="alpha", skin=self.paint("nebula-sky", 1024, night, seed=4, cover=0.62, stars=1.6, low=0.95), spin=[[0, 0, "linear"], [T, 9 * T]]))):
            self.add("shape", t, T, (x, y - 0.6, z), name, asset=self.asset("dome", tiles=2, below=0), material="Neon", size=[size * 5.0 * k, far * 2 * k, size * 5.0 * k], rotation=[180, 0, 0], opacity=[[0, 1], [T, 1]], brightness=1.5 * power if ex.get("skin") else 0.4, importance=9, **ex)
        for i, (k, deep, br, o) in enumerate(((1.42, 0.0, 1.0, 1.0), (1.22, 0.0, 1.7, 1.0), (1.16, 0.14, 0.95, 0.95), (1.24, 0.34, 0.60, 0.85), (1.40, 0.62, 0.36, 0.75), (1.7, 1.0, 0.22, 0.6))):
            # its rim, then the same torn edge again and again, deeper, wider and darker: a throat of ledges
            glow = i > 0
            art = self.paint("torn-ring", 1024, p if i == 1 else black[1:], seed=5 + 6 * i, inner=0.62, outer=0.95, swirl=2.6, cover=0.62 + 0.04 * i)
            s = 1 if i % 2 == 0 else -1
            self.add("card", t, T, (x, y + (0.10 + 0.06 * i if i < 2 else -D * deep), z), "void-rim" if i < 2 else "void-ledge", asset=art, blend="additive" if glow else "alpha", size=wide(k), spin=[[0, 70 * i, "linear"], [T, 70 * i + s * (160 - 24 * i) * T]],
                     opacity=[[0, o], [T, o]], brightness=round(br * power * (rim if i < 2 else 1), 3), importance=8 - i, low=False if i in (3, 5) else None)
        for i, (deep, k, o, br) in enumerate(((0.60, 1.7, 0.7, 1.2), (1.15, 2.4, 1.0, 2.2), (1.9, 3.4, 1.0, 3.4))):  # mist and stars at three depths, each slower than the one above it
            self.add("card", t, T, (x, y - D * deep, z), "void-deep", asset=self.paint("void-deep", 1024, ["#000000", mix(p.dark, "#000000", 0.5), p.dark, mix(p.dark, p.main, 0.6), p.main, p.hot, "#FFFFFF"], seed=3 + i, mist=1.0, stars=(0.6, 1.0, 1.4)[i], middle=(0.30, 0.2, 0.12)[i]), blend="additive", size=[size * k] * 2, spin=[[0, 120 * i, "linear"], [T, 120 * i + (34 - 11 * i) * T]],
                     opacity=[[0, 0], [open_, o], [T, o]], brightness=round(br * power, 3), importance=(4, 6, 7)[i], low=False if i == 0 else None)
        self.motes(t, max(0.2, T - 0.5), (x, y - D * 0.7, z), 46, (R * 1.8, D * 1.2, R * 1.8), rise=-D * 0.35, life=(0.8, 1.6), size=0.24, colors=[p.hot, "#FFFFFF"], power=2.2 * power)
        self.light(t, T, (x, y + 2.0, z), 7 * power, min(60, size * 2.2), p.main, [[0, 0], [open_, 8 * power], [T - close, 6 * power], [T, 0]])
        self.light(t, T, (x, y - D * 0.5, z), 5 * power, min(60, size * 1.6), p.main, [[0, 0], [open_, 6 * power], [T - close, 5 * power], [T, 0]])
        self._ground_opens(t, (x, y, z), R, D, before, until=t + T)
        if not quiet:
            self.dust(t, (x, y + 0.2, z), size * 0.35, 12, (size * 0.4, size * 1.6), 0.9)
            self.debris(t + 0.02, (x, y + 0.3, z), 22, (0.2, 1.1), (14, 40), 0.8, radius=size * 0.42, colors=p.rock)
            self.shake(t, 0.7 * power, 0.4)
        if self.seconds - t - T > 0.12:  # it shuts
            self.star(t + T - 0.06, (x, y + 0.6, z), size * 1.1, 0.24, p, power=2.6 * power)
            self.ring(t + T - 0.02, (x, y + 0.2, z), size * 2.6, 0.45, p)
            self.shake(t + T - 0.03, 0.7 * power, 0.3)

    def drawn_in(self, who, at, to, seconds=1.4, mouth=0.0, palette=None, power=1.0, turns=0.8) -> float:
        """DRAWN INTO IT LIKE GLASS THREAD: what a black hole does to a body. The limb nearest to `to` goes first: it glows, is pulled long and thin, whirls outward and round the hole and melts into its ring of light, then the next one, their head last,
        and every one of them leaves a burning thread that runs on for a moment. `to` = the middle of the hole (or of a portal, a mouth, an eye), `mouth` = the radius of its ring (half the `size` of a `black_hole`); 0 = they fall into the point. `turns` = how often it takes them round. Let them lose the ground and struggle before it (`s.sucked_in(..., gone=False)` or `s.move`), and
        stand close to them: that is the picture. Gives back when the last of them is gone. In the game hide your real character at `at`."""
        import numpy as np

        from . import motion
        from .rng import stream
        from .sculpt import Model
        from .xform import euler_of
        p, t, T, G = self.palette(palette or self.pal), self.time(at), max(0.5, float(seconds)), np.array(self._spot(to), float)
        pieces, C = self._pieces(who, t)
        a = self._stand_in(who)
        a["visible"][1] = min(a["visible"][1], round(t + 0.03, 3))
        r, limbs = stream(self.seed, "drawn-in", who, str(round(t, 3))), {}
        for j, (P, R, size, tone, _, _) in zip(list(motion.forward({})[1]), pieces):
            limbs[j] = [j, np.array(P, float), np.array(R, float), np.array(size, float), tone, []]
        for P, R, size, tone, _, cloth in pieces[len(limbs):]:   # what they wear goes with the limb it sits on
            j = min(limbs, key=lambda q: float(np.linalg.norm(limbs[q][1] - P)) + float(np.abs(limbs[q][2] - R).sum()))
            limbs[j][5].append((np.array(P, float), np.array(R, float), np.array(size, float), tone, cloth))
        rows = [q for j, q in limbs.items() if not j.endswith(("Wrist", "Ankle"))]
        for j, end in (("LeftElbow", "LeftWrist"), ("RightElbow", "RightWrist"), ("LeftKnee", "LeftAnkle"), ("RightKnee", "RightAnkle")):
            limbs[j][5] += [(*limbs[end][1:5], None), *limbs[end][5]]
        far = lambda q: 9e9 if q[0] == "Neck" else float(np.linalg.norm(q[1] - G))
        rows.sort(key=far)
        way = G - C
        side = np.cross(way, (0, 1, 0))
        side = side / (np.linalg.norm(side) or 1.0)
        up = np.cross(side, way)
        up = up / (np.linalg.norm(up) or 1.0)
        D = float(np.linalg.norm(way))
        ahead_ = way / (D or 1.0)
        D, R1 = D - mouth * 0.55, mouth or max(5.0, D * 0.4)
        art = self.paint("torn-ribbon", 1024, p, seed=12, cover=0.7, strands=12, hot=0.8)
        n, went = len(rows), t
        for i, (j, P, R, size, tone, worn) in enumerate(rows):
            wait = T * 0.45 * i / max(1, n - 1)          # how long it still belongs to the body
            L = T * 0.55 + 0.08 * T * (j == "Neck")  # how long it takes to go
            L = min(L, T * 1.05 - wait)
            o = P - C
            x0, y0 = float(o @ side), float(o @ up)
            r0, a0, z0 = math.hypot(x0, y0), math.atan2(y0, x0), float(o @ ahead_)
            wide, round_ = R1 * r.uniform(0.94, 1.08), 2 * math.pi * turns * r.uniform(0.85, 1.15)

            def line(k):   # outward and round it with its storm, faster and faster, and at the end it is one with the ring (or falls into the point)
                q = r0 + (wide - r0) * math.sin(math.pi / 2 * min(1.0, k * 1.25)) if mouth else (r0 + (wide - r0) * math.sin(math.pi * k ** 0.7)) * (1 - k ** 3)
                g = a0 - round_ * k ** 1.4
                return C + side * (q * math.cos(g)) + up * (q * math.sin(g)) + ahead_ * (z0 + (D - z0) * k ** 1.3)
            keys, way_ = [(0, (0, 0, 0), "linear")], []
            R0 = R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # the long side of a limb is its own Y, that of a thread its Z
            e0 = [float(q) for q in euler_of(R0)]
            way_.append((0, tuple(e0), "ease-in-out"))
            if wait > 0.05:   # it is pulled at, and gives a little
                give = (G - C) / (np.linalg.norm(G - C) or 1.0) * 0.8 * i / n
                keys.append((round(wait, 3), tuple(give), "ease-in"))
                way_.append((round(wait, 3), (e0[0] + r.uniform(-10, 10), e0[1] + r.uniform(-10, 10), e0[2] + r.uniform(-14, 14)), "ease-in"))
            for k in [q / 24 for q in range(1, 25)]:
                Q, ahead = line(k), line(min(1.0, k + 0.02)) - line(k - 0.02)
                e, _ = self._aimed((0, 0, 0), ahead)
                e = [round(q0 + ((q1 - q0 + 180) % 360 - 180), 2) for q0, q1 in zip(way_[-1][1], e)]
                u = round(wait + L * k ** 0.70, 3)
                keys.append((u, tuple(Q - P), "linear"))
                way_.append((u, tuple(e), "linear"))
            w, h, d = (float(q) for q in size)
            name, whole = f"{who}-drawn-{j.lower()}", wait + L
            u = lambda k: round(wait + L * k ** 0.70, 3)
            self.point(name, tuple(float(q) for q in P), kind="prop")
            m, X = Model(3 + i), np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
            box = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
            for Q, R1_, z, c, tri in [(P, R, size, tone, None), *worn]:
                m.part(c.lstrip("#").lower(), c)
                corner = ((box * z) @ R1_.T + (Q - P)) @ R @ X if tri is None else None
                for f in (((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) if tri is None else ()):
                    self._face(m, corner[list(f)], ((Q - P) @ R @ X))
                for q in (() if tri is None else (tri + (Q - P)) @ R @ X):
                    m._sink.poly(q, [(0.5, 0.5)] * 3)
            long = max(0.5, h, *(float(np.ptp(((tri + (Q - P)) @ R @ X)[..., 2])) for Q, _, _, _, tri in worn if tri is not None))
            far_ = lambda k: round(min(k, 6.0 / long), 3)   # a cape or a crest makes no thread longer than the others
            self._drawn = getattr(self, "_drawn", 0) + 1
            limb = self.sculpt(f"{self.id}-{who}-limb-{self._drawn}", m)
            self.add("shape", t, whole, (name, (0, 0, 0)), f"{name}-body", asset=limb, material="SmoothPlastic", color="#FFFFFF", importance=9,
                     size=[[0, [1, 1, 1]], *([[round(wait, 3), [0.94, 0.94, 1.12], "ease-in"]] if wait > 0.05 else []), [u(0.05), [0.6, 0.6, far_(1.9)]], [u(0.16), [0.26, 0.26, far_(3.0)]], [u(0.40), [0.07, 0.07, far_(3.6)]], [whole, [0.02, 0.02, 1.0]]],
                     brightness=[[0, 1], [max(0.02, wait), 1.1], [u(0.16), 3.2 * power], [whole, 5 * power]], edgeGlow=[[0, 0], [max(0.02, wait), 1.0 * power], [u(0.16), 6 * power], [whole, 6 * power]], edgeColor=p.hot, edgeWidth=0.07, opacity=[[0, 1], [whole, 1]])
            self.add("path", t, whole, name, f"{name}-path", keys=[[q[0], _r(q[1]), *q[2:]] for q in keys], turn=[[q[0], _r(q[1]), *q[2:]] for q in way_], face=False, importance=9)
            stay = min(0.5, self.seconds - t - whole - 0.02)   # the thread it leaves
            self.point(f"{name}-edge", (0, round(max(0.5, w * 0.7), 3), 0), parent=name)
            self.add("trail", t + wait, L, name, "drawn-thread", to=f"{name}-edge", asset=art, trailSeconds=round(max(0.2, 0.55 * L + max(0.0, stay) * 0.3), 3), color=[[0, "#FFFFFF"], [0.6, p.hot], [1, p.main]], opacity=[[0, 1], [0.6, 0.9], [1, 0]], widthScale=[[0, 0.5], [0.25, 1.7], [0.7, 1.0], [1, 0.15]], blend="additive", brightness=2.6 * power, faceCamera=True, importance=8)
            self.star(t + wait, tuple(float(q) for q in P), 2.6 * power if j != "Neck" else 6 * power, 0.22, p, power=1.6, light=False)
            went = max(went, t + whole)
        c = tuple(float(q) for q in C)
        self.light(t, T, c, 5 * power, 26, p.hot, [[0, 0], [0.1, 6 * power], [T * 0.7, 5 * power], [T, 0]])
        self.sparks(t + 0.02, c, 30, (6, 26), (0.3, 0.7), 0.14, [p.hot, "#FFFFFF"], 0)
        return went

    def _ink(self, p) -> list:
        from .kit import mix
        return [mix(p.dark, "#000000", 0.90), mix(p.dark, p.main, 0.35), mix(p.main, p.hot, 0.55), mix(p.hot, "#FFFFFF", 0.35)]

    def _creep(self, t, way, a, b, shape, S, p, glow, variant) -> None:
        """Dark matter on its way over the floor, low, heads first."""
        (ax, _, az), (x, y, z) = self._place_at(a, t) if isinstance(a, str) and a not in ("root", "caster") else self._spot(a), b
        q = {"shape": shape if shape in ("dragon", "hydra") else "pool", "variant": int(variant), "lift": 0.0, "skirt": 0.30}
        ink, up, loop, end = self._ink(p), darkmatter.RISE, darkmatter.LOOP, way + 0.22
        name = self.point(self._name("dark-way"), (ax, y, az))
        self.move(name, t, [(0, (0, 0, 0)), (way * 0.22, (0, 0, 0)), (way, (x - ax, 0, z - az), "ease-in-out")])
        rise = min(0.45, way * 0.4)
        self.add("liquid", t, end, (name, (0, 0, 0)), "dark-creep", asset=self.asset("dark-matter", tint=",".join(ink), **q), size=round(S * 0.85, 3), rotation=[0, round(math.degrees(math.atan2(-(x - ax), -(z - az))), 1), 0],
                 time=[[0, 0, "linear"], [round(rise, 3), up, "linear"], [round(way, 3), round(up + min(loop - 0.05, 1.8 * (way - rise)), 3), "constant"], [round(way + 0.001, 3), up * 0.9, "ease-in"], [round(end, 3), 0.05]], deepColor=ink[0], midColor=ink[1], lightColor=ink[2], foamColor=ink[3], glow=round(glow, 2), glowColor=p.main, foam=1.0, opacity=[[0, 1], [end, 1]], importance=8)
        n = max(4, int(math.hypot(x - ax, z - az) / 8))
        for i in range(n):  # what it throws up on its way
            u = 0.22 + 0.72 * i / (n - 1)
            k = ((u - 0.22) / 0.78) ** 2 * (3 - 2 * (u - 0.22) / 0.78)
            at = (ax + (x - ax) * k, y + 0.2, az + (z - az) * k)
            self.dust(t + way * u, at, S * 0.25, 5, (S * 0.4, S), 0.8)
            self.debris(t + way * u, at, 5, (0.2, 0.7), (8, 22), 0.7, radius=S * 0.15, colors=p.rock)
        self.light(t, end, (name, (0, 4, 0)), 5, min(60, S * 1.5), p.main, [[0, 0], [0.2, 6], [way, 6], [end, 0]])

    def dark_matter(self, at, seconds, where, shape="dragon", size=16, palette=None, toward=None, turn=None, hole=None, lines=None, lift=1.0, come=None, rise=0.75, sink=0.45, glow=1.0, power=1.0, variant=1) -> str:
        """DARK MATTER: something black, thick and alive comes up out of the floor at `where`, as a real 3D body with stars deep inside it, burning edges and drips that fall off; it moves until it
        sinks back. This is what a "shadow" is made of here. Never draw a shadow creature as a picture on the floor. shape:
          "dragon" a neck with a horned head and open jaws    "hydra" three of them    "snake" coils with a raised head    "hand" a giant hand that opens and closes
          "man" a dark twin, 5 studs high at size 6            "spikes" a crown of spires    "pool" a boiling pool that throws up arms (good under somebody, or as the start of anything)
          "strokes" your own: lines=[[(x, y, z, thickness), ...], ...] in a space of size 1 (x and z from -0.5 to 0.5, y up from 0, front is -z)
        `size` = its width in studs (a dragon of size 20 is about 14 high). `toward` = whom or what it looks at. `hole` = it stands in a `void` in the floor (dragon, hydra, hand and strokes do).
        `come` = (place, seconds): it starts there and races over the floor to `where` before it rears up, a living shadow, low and long, with its jaws open.
        `lift` 0.1 to 0.4 = its heads creep low over the floor like a living shadow, 1 = they rear up. `glow` = how strongly its edges burn. Light it: on a dark floor use a bright `sky`."""
        if shape not in darkmatter.SHAPES:
            raise FlameError(f"There is no dark matter '{shape}'.", "unknown-kind", fix="Use one of " + ", ".join(darkmatter.SHAPES) + ".")
        if shape == "strokes" and not lines:
            raise FlameError("dark_matter('strokes') needs lines.", "missing-lines", fix="lines=[[(0, 0, 0, 0.05), (0.1, 0.3, 0, 0.04), (0, 0.6, -0.1, 0.02)]]: points of (x, y, z, thickness) in a space of size 1.")
        p, t, S = self.palette(palette or self.pal), self.time(at), float(size)
        T = min(float(seconds), self.seconds - t - 0.02)
        x, y, z = self._place_at(where, t) if isinstance(where, str) and where not in ("root", "caster") else self._spot(where)
        if isinstance(where, str):
            y = 0.0
        yaw = float(turn or 0.0)
        if toward is not None:
            b = self._place_at(toward, t) if isinstance(toward, str) and toward not in ("root", "caster") else self._spot(toward)
            yaw = math.degrees(math.atan2(-(b[0] - x), -(b[2] - z)))
        hole = shape in ("dragon", "hydra", "hand", "strokes") if hole is None else hole
        if come:
            way = min(float(come[1]), T * 0.6)
            self._creep(t, way, come[0], (x, y, z), shape, S, p, glow, variant)
            t, T = t + way - 0.12, T - way + 0.12
        rise, sink = min(rise, T * 0.45), min(sink, T * 0.3)
        q = {"shape": shape, "variant": int(variant), "lift": round(float(lift), 1), "skirt": 0.0 if hole else 0.40}
        if lines:
            q["lines"] = json.dumps([[[round(float(v), 3) for v in k] for k in line] for line in lines])
        ink = self._ink(p)
        late = 0.12 if hole else 0.0
        U, up, loop = T - late, darkmatter.RISE, darkmatter.LOOP
        keys, s, stay = [[0, 0, "linear"], [round(rise, 3), up, "linear"]], rise, U - sink
        while stay - s > 0.02:  # the same loop as often as it takes
            n = min(loop, stay - s)
            keys += [[round(s + n - 0.002, 3), round(up + n - 0.045, 3), "constant"]]
            s += n
            keys += [[round(s, 3), up, "linear"]]
        keys += [[round(U, 3), 0.05]]
        if hole:
            self.void(t, T, (x, y, z), S * 0.95, p, power, quiet=True)
        id = self.add("liquid", t + late, U, (round(x, 3), round(y, 3), round(z, 3)), f"dark-{shape}", asset=self.asset("dark-matter", tint=",".join(ink), **q), size=round(S, 3), rotation=[0, round(yaw, 1), 0], time=keys, deepColor=ink[0], midColor=ink[1], lightColor=ink[2], foamColor=ink[3],
                      glow=round(glow, 2), glowColor=p.main, foam=1.0, opacity=[[0, 1], [U, 1]], importance=9)
        for i, k in enumerate((-1, 1)):  # its edges need something to shine against
            self.light(t, T, (x + 0.55 * S * k, y + 0.45 * S, z + 0.25 * S), 4 * power, min(60, S * 1.6), p.main, [[0, 0], [rise, 5 * power], [T - sink, 4 * power], [T, 0]])
        self.dust(t, (x, y + 0.2, z), S * 0.4, 12, (S * 0.5, S * 1.4), 1.0)
        self.debris(t + 0.03, (x, y + 0.3, z), 26, (0.2, 1.2), (16, 44), 0.9, radius=S * 0.34, colors=p.rock)
        self.motes(t + 0.1, max(0.2, T - 0.6), (x, y + 0.35 * S, z), 34, (S * 0.9, S * 0.7, S * 0.9), rise=4, size=0.26, colors=[p.main, p.hot])
        self.shake(t, 0.8 * power, 0.5)
        return id
