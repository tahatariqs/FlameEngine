"""Getting in: steel that is cut open with a flame, a stick of thermite or a laser, and a shop window that is smashed."""
from __future__ import annotations

import math

import numpy as np

from .core import FlameError
from .rng import stream
from .sculpt import Model

# how it cuts: (the bead at its head in studs, sparks a second, how fast they fly, smoke, colour of the head, seconds until the seam is dark)
CUTS = {"thermite": (1.5, 260, (10, 40), 1.0, "#FFF6E2", 7.0), "torch": (0.55, 120, (8, 30), 0.35, "#EAF3FF", 4.0), "laser": (0.34, 60, (6, 24), 0.22, "#FF4A3A", 2.6)}


class Breach:
    """Mixed into `flame.kit.Scene`."""

    def cut_open(self, at, seconds, where, normal=(0, 0, 1), size=5.0, path=None, way="thermite", falls=True, thick=0.35, floor=0.0, beam=None, steel="#6A6E74", seed=1) -> dict:
        """STEEL IS CUT OPEN: a white-hot point runs along a line on a safe, a vault or a door, throws a shower of sparks that bounce on the floor, and leaves a seam that glows yellow, orange, red and goes dark; at the end the piece falls out and lies there with a glowing edge.
        `where` = the middle of the cut on the surface, `normal` = the way the surface looks. `size` = how wide the round hole is, or `path` = [(right, up), ...] of your own line, closed if it ends where it began. `way`: "thermite" (slow, blinding, a lot of smoke), "torch" (a cutting flame), "laser" (a thin red line; `beam` =
        the place it comes from). Gives back {"done", "lies"}: the moment the line closes and the moment the piece lies on the floor."""
        from .kit import _aim, np_unit
        from .xform import euler_of
        if way not in CUTS:
            raise FlameError(f"There is no way to cut called '{way}'.", "unknown-kind", fix="Use one of " + ", ".join(CUTS))
        wide, rate, fast, smoky, white, cools = CUTS[way]
        t, T, r = self.time(at), float(seconds), stream(self.seed + seed, "cut-open")
        n = np.array(np_unit(normal), float)
        right = np.cross((0, 1, 0), n) if abs(n[1]) < 0.9 else np.array([1.0, 0, 0])
        right /= np.linalg.norm(right)
        up = np.cross(n, right)
        w = self._where(where)
        o = np.array(w.get("offset", [0, 0, 0]), float)
        flat = [(math.sin(q) * size / 2, math.cos(q) * size / 2) for q in np.linspace(0, 2 * math.pi, 49)] if path is None else [tuple(map(float, q)) for q in path]
        P = np.array([o + right * a + up * b + n * 0.05 for a, b in flat])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        total, closed = float(L[-1]), float(np.linalg.norm(P[0] - P[-1])) < 0.05 * float(L[-1])
        spot = lambda d: np.array([np.interp(d, L, P[:, k]) for k in range(3)])
        three = lambda v: tuple(round(float(q), 3) for q in v)
        done = min(t + T, self.seconds - 0.1)
        # the seam: short pieces of glowing metal that cool one after the other
        count = int(min(40, max(8, round(total / max(0.42, wide * 0.55)))))
        step = total / count
        for i in range(count):
            d = (i + 0.5) * step
            a, life = t + T * (i + 0.2) / count, self.seconds - (t + T * (i + 0.2) / count) - 0.02
            if life < 0.1:
                break
            along = spot(min(total, d + 0.05)) - spot(max(0, d - 0.05))
            along /= max(np.linalg.norm(along), 1e-9)
            face = [round(float(v), 2) for v in euler_of(np.stack([along, n, np.cross(along, n)], 1))]
            k, c = wide * float(r.uniform(0.75, 1.15)), cools * float(r.uniform(0.85, 1.15))
            keys = lambda *q: [[round(m * c, 3), v] for m, v in q if m * c < life]
            self.add("card", a, life, (w["binding"], three(spot(d))), "seam", asset=self.glow_art, rotation=face, size=[round(step * 4.2, 3), round(k * 0.62, 3)], blend="alpha", color=keys((0, "#FFFDF2"), (0.06, "#FFE9A8"), (0.2, "#FFB03C"), (0.45, "#F0541A"), (0.75, "#8A1E0A"), (1.0, "#1A0E0B")), brightness=keys((0, 3.4), (0.2, 2.6), (0.5, 1.7), (1.0, 0.7)), importance=5)
            if way == "thermite" and i % 3 == 0:  # molten iron runs down out of it
                drop = float(r.uniform(0.6, 1.7)) * wide
                self.add("card", a + 0.15, max(0.2, life - 0.16), (w["binding"], three(spot(d) - up * drop * 0.5 + n * 0.02)), "run", asset=self.glow_art, rotation=[round(float(v), 2) for v in euler_of(np.stack([up, n, np.cross(up, n)], 1))], size=[[0, [0.1, 0.2]], [0.7, [round(drop * 1.7, 3), round(0.22 * wide, 3)], "ease-out"]] if life > 1 else [drop, 0.2 * wide], blend="alpha",
                         color=keys((0, "#FFF2C8"), (0.25, "#FF9A32"), (0.6, "#C2340E"), (1.0, "#1A0E0B")), brightness=keys((0, 3.0), (0.5, 1.6), (1.0, 0.7)), importance=3)
        # its head
        head = self.point(self._name("cut"), three(self._spot((w["binding"], three(P[0])))) if w["binding"] != "world" else three(P[0]))
        self.move(head, t, [(round((done - t) * q, 3), three(spot(total * q) - P[0]), "linear") for q in np.linspace(0, 1, 25)])
        T = done - t
        self.glow(t, T, (head, three(n * 0.15)), wide * 1.5, white, 3.2, 1.0)
        self.glow(t, T, (head, three(n * 0.3)), wide * 4.6, "#FFC27A" if way != "laser" else "#FF5A3C", 0.9, 0.5)
        flick = self._flicker(T, {"thermite": 4.0, "torch": 2.2, "laser": 1.4}[way], r)
        self.add("light", t, T, (head, three(n * 1.6)), "cut-light", color="#FFE2B8" if way != "laser" else "#FF6A4A", range={"thermite": 34, "torch": 22, "laser": 16}[way], brightness=flick, importance=8)
        out = tuple(float(v) for v in n + up * 0.25)
        for i, (share, color, life) in enumerate(((0.55, "#FFF0C4", (0.25, 0.75)), (0.45, "#FFA23A", (0.35, 1.1)))):
            self.add("stream", t, T, (head, three(n * 0.1)), "cut-sparks", asset=self._spark_art, rate=round(rate * share), lifetimeSeconds=list(life), speed=list(fast), spreadDegrees=[62, 62], rotation=[round(float(v), 2) for v in _aim(out)], acceleration=[0, -46, 0], drag=0.8, size=[[0, 0.7], [0.15, 1.15], [1, 0.2]], squash=0.35, orientation="VelocityParallel",
                     color=[[0, "#FFFFFF"], [0.2, color], [1, "#D2420E"]], opacity=[[0, 1], [0.75, 0.9], [1, 0]], brightness=3.6, lightEmission=1, lightInfluence=0, space="world", importance=7 - i)
        low = self._spot((w["binding"], three(o)))
        if floor is not None and low[1] - floor < 14:  # they strike the floor and skip
            ground = (round(low[0] + n[0] * 3.2, 3), floor + 0.08, round(low[2] + n[2] * 3.2, 3))
            self.add("stream", t + 0.35, max(0.1, T - 0.2), ground, "skips", asset=self._spark_art, rate=round(rate * 0.34), lifetimeSeconds=[0.12, 0.45], speed=[4, 15], spreadDegrees=[78, 78], acceleration=[0, -46, 0], drag=1.0, size=[[0, 0.5], [1, 0.1]], squash=0.35, orientation="VelocityParallel", color=[[0, "#FFE2A0"], [1, "#D2420E"]], brightness=2.8, lightEmission=1, lightInfluence=0,
                     space="world", emitter={"shape": "Box", "size": [round(size * 1.4, 2), 0.1, round(size * 1.4, 2)]}, importance=4)
        self.smoke(t + 0.1, T + 0.4, (head, three(n * 0.5 + up * wide * 1.6)), "plume", 2.0 + 2.6 * smoky, color="#F1EEE8", shade="#8C877F", opacity=round(0.12 + 0.16 * smoky, 3), count=round(60 + 80 * smoky), wind=three(n * 1.2))
        if way == "laser" and beam is not None:
            self.beam_line(t, T, beam, head)
        end = {"done": round(done, 3), "lies": None}
        if closed and falls and done < self.seconds - 0.5:
            end["lies"] = self._falls_out(done + 0.12, w["binding"], o, n, right, up, flat, thick, floor, steel, size, r)
        return end

    def beam_line(self, at, seconds, frm, to, color="#FF3A2A", wide=0.07) -> None:
        """A thin ray of light from place to place: a cutting laser, a laser sight, an alarm beam. `frm` and `to` = places or points; it follows them."""
        a = frm if isinstance(frm, str) else self.point(self._name("ray"), tuple(frm))
        b = to if isinstance(to, str) else self.point(self._name("ray"), tuple(to))
        self.add("bolt", at, seconds, a, "ray", to=b, segments=2, roughness=0, scales=1, branches=0, variants=1, restrikeRate=0, width=round(wide, 3), haloWidth=round(wide * 9, 3), haloOpacity=0.35, color="#FFD9CE", haloColor=color, importance=6)

    def _falls_out(self, t, binding, o, n, right, up, flat, thick, floor, steel, size, r) -> float:
        from .xform import euler_of
        A = np.array(flat[:-1] if len(flat) > 3 and np.hypot(*(np.array(flat[0]) - flat[-1])) < 1e-6 else flat, float)
        mid = (A.min(0) + A.max(0)) / 2
        A = A - mid
        m, dark = Model(21), Model(22)
        plate = lambda q, k, a, b: q.revolve([(0, a), (k, a), (k, b), (0, b)], 40, False)
        round_ = len(A) >= 40
        wide, high = A.max(0) - A.min(0)
        with m.place((0, 0, 0), (90, 0, 0)):  # its front toward +Z
            m.part("plate", steel)
            plate(m, size / 2 * 0.97, -thick, 0) if round_ else m.box((wide * 0.97, thick, high * 0.97), (0, -thick / 2, 0))
        rim = Model(23)
        with rim.place((0, 0, 0), (90, 0, 0)):
            rim.part("rim", "#FFFFFF")
            plate(rim, size / 2 * 0.985, -thick * 0.80, -thick * 0.15) if round_ else rim.box((wide * 0.985, thick * 0.6, high * 0.985), (0, -thick * 0.5, 0))
        with dark.place((0, 0, 0), (90, 0, 0)):
            dark.part("hole", "#050506")
            plate(dark, size / 2 * 0.96, 0, 0.02) if round_ else dark.box((wide * 0.96, 0.02, high * 0.96), (0, 0.01, 0))
        R = np.stack([right, up, n], 1)
        world = np.array(self._spot((binding, tuple(float(v) for v in o + right * mid[0] + up * mid[1]))), float)
        # it leans out over its lower edge, falls, strikes and lies on its back
        half = high / 2
        foot = world - up * half
        drop = max(0.0, float(foot[1] - floor))
        T1, T2 = 0.42, math.sqrt(2 * max(0.05, drop) / 48.0)
        place = self.point(self._name("plate"), tuple(round(float(v), 3) for v in world))
        from .xform import axis_angle
        lay = lambda deg: axis_angle(right, math.radians(deg))
        rows = []
        for q in (0, 0.35, 0.7, 1.0):
            a = 58 * q**2.2
            rows.append((T1 * q, foot + lay(a) @ (up * half) - world, lay(a)))
        for q in (0.35, 0.7, 1.0):
            a = 58 + 32 * q
            c = foot + lay(58) @ (up * half) - up * ((drop + math.cos(math.radians(58)) * half - thick * 0.6) * q * q) + n * 1.6 * q
            rows.append((T1 + T2 * q, c - world, lay(a)))
        base = rows[-1][1]
        rows += [(T1 + T2 + 0.09, base + (0, 0.35, 0), lay(84)), (T1 + T2 + 0.20, base, lay(90)), (T1 + T2 + 0.27, base + (0, 0.08, 0), lay(88.5)), (T1 + T2 + 0.34, base, lay(90))]
        stay = self.seconds - t - 0.02
        v3 = lambda q: [round(float(c), 3) for c in q]
        self.move(place, t, [(round(a, 3), tuple(v3(p)), "linear") for a, p, _ in rows], turn=[(round(a, 3), tuple(v3(euler_of(M @ R))), "linear") for a, _, M in rows])
        self.add("shape", t, stay, place, "plate", asset=self.sculpt("cut-plate", m), size=1, material="Metal", importance=8)
        cool = [(0, "#FFB24A"), (0.8, "#F2661E"), (2.2, "#A82A0C"), (4.5, "#3A130B"), (7.0, "#17100E")]
        self.add("shape", t, stay, place, "hot-edge", asset=self.sculpt("cut-rim", rim), size=1, material="Neon", color=[[q, c] for q, c in cool if q < stay], brightness=[[q, v] for q, v in ((0, 2.4), (0.8, 1.7), (2.2, 1.1), (4.5, 0.5)) if q < stay], importance=6)
        self.add("shape", t, stay, (binding, tuple(v3(o + right * mid[0] + up * mid[1] + n * 0.02))), "hole", asset=self.sculpt("cut-hole", dark), size=1, rotation=v3(euler_of(R)), material="SmoothPlastic", importance=8)
        hit = t + T1 + T2
        if hit < self.seconds - 0.1:
            at = np.array(world) + base
            self.shake(hit, 0.3, 0.2)
            self.smoke(hit, None, (float(at[0]), floor, float(at[2])), "ring", size * 1.8, color="#A9A39A", power=0.6, count=36, floor=floor, opacity=0.14, soaks=0.45)
            self.hot_sparks(hit, (float(at[0]), floor + 0.1, float(at[2])), 46, (8, 34), (0.15, 0.55), 0.08, ["#FFE9B8", "#FF9A3A"], 44, (0, 1, 0), (84, 84), 1.4, 3.2)
        self.smoke(t, min(2.6, max(0.3, stay - 0.1)), (binding, tuple(v3(o + n * 0.4))), "gust", size * 1.1, color="#CFCBC4", power=0.5, count=46, opacity=0.2)
        return round(hit, 3)

    def window_breaks(self, at, where, size=(8.0, 9.0), normal=(0, 0, 1), since=0.0, hit=(0.0, 0.0), power=1.0, pieces=34, floor=0.0, stays=True, tint="#BFD9DC", seed=1) -> dict:
        """A SHOP WINDOW IS SMASHED: it stands there as a clear pane, a web of cracks jumps across it, a blink later it comes down like a curtain: large splinters first tilt and drop, thousands of small bits spray away from the blow and lie glittering on the ground. `where` = the middle of the pane, `size` = (width, height),
        `normal` = the way the bits fly (away from whoever smashes it), `hit` = (right, up) of the blow from the middle. `since` = from when the pane stands there; `since=None` when their map has the window: hide it at `at`. Gives back {"breaks", "down"}."""
        from .kit import np_unit
        from .xform import euler_of
        t, k = self.time(at), float(power) ** 0.5
        n = np.array(np_unit(normal), float)
        right = np.cross((0, 1, 0), n)
        right /= max(np.linalg.norm(right), 1e-9)
        up, (W, H) = np.array([0, 1.0, 0]), map(float, size)
        w = self._where(where)
        o = np.array(w.get("offset", [0, 0, 0]), float)
        three = lambda v: tuple(round(float(q), 3) for q in v)
        place = lambda v: (w["binding"], three(o + v))
        blow, face = right * hit[0] + up * hit[1], [round(float(v), 2) for v in euler_of(np.stack([right, up, n], 1))]
        pane = Model(31)
        pane.part("glass", tint).box((W, H, 0.10), (0, 0, 0))
        wait = 0.10  # the web is seen for three pictures before it gives way
        first = self.time(since) if since is not None else max(0.0, t - 0.001)
        if since is not None and t - first > 0.05:
            self.add("shape", first, t - first, place((0, 0, 0)), "pane", asset=self.sculpt(f"{self.id}-pane", pane), size=1, rotation=face, material="ClearGlass", importance=7)
        S = max(W, H)
        self.glow(t, 0.06, place(blow + n * 0.1), S * 0.16, "#F4FBFC", 1.2, 0.7)
        T = min(2.6, self.seconds - t - wait - 0.06)
        if T > 0.2:
            self.shatter(t + wait, pane, place((0, 0, 0)), turn=face, since=t, clean=True, pieces=pieces, speed=(2.0 * k, 9.0 * k), gravity=52, seconds=T, color=tint, glow="#CFE3E6", material="ClearGlass", name="window", bare=True)
        low = self._spot((w["binding"], three(o)))[1] - H / 2
        for i, (count, small, speed, spread, wide) in enumerate(((80, (0.05, 0.20), (14 * k, 44 * k), 38, 0.10), (80, (0.06, 0.28), (3, 15 * k), 60, 0.42), (60, (0.10, 0.45), (1, 8), 70, 0.46))):
            self.debris(t + (0.0 if not i else wait + 0.03 * i), place(blow * (1 if not i else 0.3) + n * 0.1), count, size=small, speed=speed, up=0.12, gravity=62, life=(max(0.5, min(5.0, self.seconds - t - 0.2)) * 0.8, max(0.6, min(6.0, self.seconds - t - 0.12))) if stays else (1.2, 2.2), floor=floor if low - floor < 40 else None, radius=S * wide, colors=["#F2FAFB", "#D4E6EA", "#FFFFFF"], spread=spread, kind="plate", material="ClearGlass", direction=tuple(float(v) for v in n))
        self.hot_sparks(t + wait, place(n * 0.2), 40, (4, 26 * k), (0.2, 0.7), 0.035, ["#FFFFFF", "#DCEFF2"], 50, tuple(float(v) for v in n), (70, 70), 1.0, 1.6)  # edges that catch the light
        self.shake(t, 0.25 * k, 0.2)
        return {"breaks": round(t, 3), "down": round(t + wait + math.sqrt(2 * max(0.2, low + H / 2 - floor) / 52), 3)}
