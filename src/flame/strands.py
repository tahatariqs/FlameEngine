"""Blocks whose picture runs along something: living threads between two places (`cord`, `web`) and fire that streams where a blade went
(`fire_river`, `blade_fire`). Nothing here is a flat bar: every thread is a few layers of moving paint that slide at different speeds, twist round
each other, sag, tremble when plucked and whip back when cut. `Scene` has them all.
"""
from __future__ import annotations

import math
import random


def _mix3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


class Strands:
    def _ends(self, a, b) -> tuple:
        """(where, to) of a layer between two places, each a point of the scene, the name of a place, or (name, offset)."""
        loose = lambda q: not isinstance(q, str) and not (len(q) == 2 and isinstance(q[0], str))
        if loose(a) and loose(b):
            return a, [round(y - x, 3) for x, y in zip(a, b)]
        if isinstance(b, str):
            return a, b
        host, off = ("root", b) if loose(b) else b
        key = ("end", host, tuple(round(float(x), 3) for x in off))
        made = self.__dict__.setdefault("_strand_ends", {})
        if key not in made:
            made[key] = self.point(self._name("strand-end"), off, parent=host)
            self.bindings[-1].pop("allowDrive")
        return a, made[key]

    def cord(self, at, seconds, a, b, width=1.0, palette="blood", power=1.0, grow=0.12, fade=0.18, sag=0.0, sway=0.16, cut=None, cut_at=0.5, burn=None, pluck=(), lace=1.0, seed=0, plain=False, low=None) -> None:
        """One living thread from a to b: a wet twisted core, finer strings and drops that hang round it, light that shoots along it. a and b are
        places of the scene or names of places that move (a hand, somebody caught in it), and the thread follows them. `grow` = seconds it needs to
        shoot across, `sag` = studs it hangs through, `cut` = the time it is cut (at `cut_at` of its length: both halves whip back), `burn` = (time,
        seconds) a fire eats it from a to b, `pluck` = times something strikes it and it shivers, `lace` = how much hangs round it, `plain` = a
        lighter one for a scene with very many."""
        p, t0, T = self.palette(palette), self.time(at), seconds
        shiver, gone, shut = [[0, 0]], None, None
        if cut is not None:
            gone = max(0.02, self.time(cut) - t0)
            T = min(T, gone + 0.55)
        elif burn is not None:  # it is eaten from its far end back, so the thread is laid the other way round
            shut = max(0.02, self.time(burn[0]) - t0)
            T, a, b, grow = min(T, shut + burn[1]), b, a, 0
        where, to = self._ends(a, b)
        for q in sorted(self.time(x) - t0 for x in ([pluck] if isinstance(pluck, (int, float, str)) else pluck)):
            if shiver[-1][0] + 0.01 < q < T - 0.05:
                shiver += [[q, 0, "linear"], [q + 0.03, 0.45 * width], [min(T, q + 0.5), 0, "linear"]]
        reveal = [[0, 1], [shut, 1, "linear"], [shut + burn[1], max(0.0, 1 - 0.98 * (T - shut) / burn[1])]] if shut is not None else [[0, 0.02, "expo-out"], [max(0.02, grow), 1]] if grow else None
        shared = {"to": to, "sag": sag, "swayRate": 0.35, "reveal": reveal, "cutAt": cut_at, "importance": 7, "loose": [[0, 0], [gone, 0, "ease-out"], [min(T, gone + 0.42), 1]] if gone is not None else None, "pluck": shiver if len(shiver) > 1 else None}
        shared, stays = {k: v for k, v in shared.items() if v is not None}, gone is not None or shut is not None or fade <= 0
        see = lambda top, up=0.03: [[0, 0 if grow else top], [min(up, T * 0.3), top], *([[T - fade, top, "ease-in"]] if not stays and T - fade > up + 0.02 else []), [T, top if stays else 0]]
        q, w, ramp = 0.618 * (seed + 1), width, self._wet(p)
        rope, light = self.paint("blood-cord", 512, ramp), self.paint("blood-pulse", 512, p)
        if lace > 0:
            self.add("strand", t0, T, where, "web-lace", asset=self.paint("blood-lace", 1024, ramp), width=2.3 * w * lace, taper=[1, 0.9], flare=0.25, tile=9 * w, flow=1.6, phase=round(q, 3), sway=sway * 1.5, pieces=4 if plain else 6, opacity=see(1), brightness=1.15, lit=0.25, zOffset=-0.05, low=low, **shared)
        for k, (size, r, turns, flow, tile) in enumerate(((0.46, 0.13, 2.0, 3.4, 5.5), (0.30, 0.20, 2.0, -2.2, 3.8))[:1 if plain else 2]):
            self.add("strand", t0, T, where, "web-cord", asset=rope, width=size * w, taper=[1, 0.85], flare=0.9, tile=tile * w, flow=flow, phase=round(q + 0.5 * k, 3), sway=sway, spiral=[round(r * w, 3), turns, 0.35], pieces=5 if plain else 8, opacity=see(1), brightness=1.2, lit=0.35, low=None if not k else False, **shared)
        self.add("strand", t0, T, where, "web-light", asset=light, width=0.95 * w, tile=16 * max(1, w), flow=30, phase=round(q * 1.7, 3), sway=sway, pieces=4 if plain else 6, opacity=see(min(1.0, 0.85 * power)), color="#FFFFFF", brightness=2.4 * power, blend="additive", zOffset=0.12, low=False, **shared)

    @staticmethod
    def _wet(p) -> list:
        """A ramp that ends in nearly black instead of nothing: what is thick and wet has a dark side."""
        from .kit import mix
        return [p.ramp[0] if p.ramp[0] != "#000000" else mix(p.dark, "#000000", 0.75), *p.ramp[1:]]

    def web(self, at, seconds, lines, width=1.0, palette="blood", power=1.0, grow=0.12, wave=0.03, sag=0.35, cross=3, cut=(), pluck=(), knots=True, drip=1.0, seed=1) -> None:
        """A web of living threads, wet and always moving: lines = [(a, b)], each end a place of the scene or the name of one that moves. They shoot
        across one after another, thinner strings are spun between neighbours (`cross` of them per pair, only between threads whose ends stand still),
        roots bite into whatever they are tied to, drops fall. `cut` = [(number of the line, time)] or one time for all of them. `pluck` = times the
        whole web is struck. A line may bring its own way: (a, b, {"at", "until", "cut", "cut_at", "burn": (time, seconds), "width", "grow"}). Make it
        feel dangerous: many lines at slopes that cross in depth, some close to the lens, the light behind them."""
        from .rng import stream
        rng, p, t0 = stream(self.seed + seed, "web"), self.palette(palette), self.time(at)
        cuts = {i: cut for i in range(len(lines))} if isinstance(cut, (int, float, str)) else dict(cut)
        fixed, still, ends, many = lambda q: not isinstance(q, str) and not (len(q) == 2 and isinstance(q[0], str)), [], [], len(lines) > 9
        for i, line in enumerate(lines):
            a, b, own = *line[:2], dict(line[2]) if len(line) > 2 else {}
            t, both = self.time(own["at"]) if "at" in own else t0 + wave * i, fixed(a) and fixed(b)
            z = min(t0 + seconds, self.time(own["until"]) if "until" in own else 1e9)
            if z - t < 0.05:
                continue
            big, g, c, burn = own.get("width", width * rng.uniform(0.75, 1.3)), own.get("grow", grow), own.get("cut", cuts.get(i)), own.get("burn")
            low, c = sag * rng.uniform(0.5, 1.4) * (math.dist(a, b) / 14 if both else 1), None if c is None else self.time(c)
            self.cord(t, z - t, a, b, big, palette, power, g, own.get("fade", 0 if z >= self.seconds - 0.05 else 0.18), round(low, 3), cut=c, cut_at=own.get("cut_at", round(rng.uniform(0.35, 0.65), 2)), burn=burn, pluck=pluck, seed=i, plain=many, low=None if i < 6 else False)
            stop = min(z, *(x for x in (c, None if burn is None else self.time(burn[0])) if x is not None), 1e9)
            if both and stop - t > 0.2:
                still.append((a, b, low, t + g, stop, big))
            stay = own.get("fade", 1) <= 0 or z >= self.seconds - 0.05
            for q, d in ((a, t), (b, t + g)):
                if fixed(q) and all(math.dist(q, e[0]) > 0.6 for e in ends) and min(z, stop + 0.4) - d > 0.12:
                    ends.append((q, d, big, min(z, stop + 0.4), stay and stop >= z))
        spot = lambda a, b, low, u: tuple(x - (low * 4 * u * (1 - u) if k == 1 else 0) for k, x in enumerate(_mix3(a, b, u)))
        hang = self.paint("blood-lace", 1024, self._wet(p)) if still and cross else None
        for (a, b, la, da, za, w), (c, e, lc, dc, zc, _) in zip(still, still[1:]) if cross else ():
            for k in range(cross if len(still) < 9 else max(1, cross - 1)):
                u, v = (min(0.92, max(0.08, (k + 0.5) / cross + rng.uniform(-0.14, 0.14))) for _ in range(2))
                x, y, t, z = spot(a, b, la, u), spot(c, e, lc, v), max(da, dc) + 0.03 * k, min(za, zc)
                if not 0.8 < math.dist(x, y) < 22 or z - t < 0.15:
                    continue
                T, torn = min(z + 0.35, t0 + seconds) - t, z < t0 + seconds - 0.05
                self.add("strand", t, T, x, "web-cross", to=[round(q - r, 3) for q, r in zip(y, x)], asset=hang, width=round(w * rng.uniform(0.7, 1.4), 2), taper=[1.3, 1.3], flare=0.5, tile=round(7 * w, 2), flow=round(rng.uniform(-1.5, 1.5), 2), phase=round(rng.uniform(0, 1), 3), sag=round(sag * rng.uniform(0.6, 2.2), 2), sway=0.2, swayRate=0.4,
                         pieces=4, reveal=[[0, 0.02, "ease-out"], [min(0.12, T * 0.4), 1]], opacity=1, brightness=1.1, lit=0.25, importance=4, low=False, **({"loose": [[0, 0], [max(0.02, z - t), 0, "expo-out"], [T, 1]]} if torn and T - (z - t) > 0.05 else {}))
        art = self.paint("blood-knot", 512, self._wet(p)) if knots and ends else None
        for q, t, big, z, stay in ends[:30] if knots else ():
            T, size = z - t, 2.0 * big + 0.4
            self.add("card", t, T, q, "web-knot", asset=art, faceCamera=True, size=[[0, [size * 0.2] * 2, "back-out"], [min(0.22, T * 0.5), [size] * 2], [T, [size * 1.08] * 2]], spin=[[0, round(rng.uniform(-90, 90))], [T, 12]], opacity=[[0, 0], [0.04, 1], [T - 0.05, 1, "ease-in"], [T, 1 if stay else 0]], brightness=1.1, blend="alpha", zOffset=0.15, importance=5, low=False)
        for a, b, low, t, z, w in still[:6] if drip > 0 else ():
            n, lap = self.point(self._name("web-drip"), (0, 0, 0)), max(0.13, (z - t) / 24)
            keys = [(round(k * lap, 3), spot(a, b, low, rng.uniform(0.1, 0.9)), "constant") for k in range(max(2, min(40, int((z - t) / lap) + 1)))]
            self.move(n, t, keys)
            self.add("stream", t, max(0.1, z - t), n, "web-drops", asset=self.paint(DROP, 128, p), rate=round(7 * drip), lifetimeSeconds=[0.5, 0.9], speed=[0, 0.6], spreadDegrees=[180, 180], acceleration=[0, -34, 0], space="world", size=[[0, 0.05], [0.15, round(0.24 * w, 3)], [1, round(0.16 * w, 3)]], squash=[[0, 0], [1, 1.4]], orientation="VelocityParallel",
                     opacity=[[0, 1], [0.85, 1], [1, 0]], color="#FFFFFF", brightness=1.3, lightEmission=0.1, lightInfluence=0.3, importance=3, low=False)

    def spider_web(self, at, seconds, where, size=30, spokes=9, rings=4, palette="blood", width=1.0, power=1.0, turn=(0, 0, 0), cut=None, pluck=(), floor=0.0, seed=1, close=None) -> list:
        """A whole spider's web of living threads, spun before your eyes: spokes shoot out from the middle, then ring after ring is laid between them. It stands facing the
        viewer behind `where` (`turn` tips it), hangs a little, shivers at every `pluck`, and tears to pieces at `cut`. `close` = (moment, seconds): the web
        shuts like a fist round whoever hangs in it, its spokes are hauled in until it is a knot. Hang somebody in its middle and add `wrap`. Returns the outer ends of the spokes, for more threads."""
        from .rng import stream
        from .xform import euler_yxz
        rng, p, t0, c, M = stream(self.seed + seed, "spider-web"), self.palette(palette), self.time(at), self._spot(where), euler_yxz(turn)
        gone = None if cut is None else self.time(cut) - t0
        T = seconds if gone is None else min(seconds, gone + 0.55)
        ends, angles, thick, snap = [], [2 * math.pi * (i + float(rng.uniform(-0.22, 0.22))) / spokes for i in range(spokes)], [], []
        far = [size * 0.5 * float(rng.uniform(0.86, 1.25)) for _ in angles]
        out = lambda i, f: tuple(round(q + float(d), 3) for q, d in zip(c, M @ (math.cos(angles[i % spokes]) * far[i % spokes] * f, math.sin(angles[i % spokes]) * far[i % spokes] * f, -1.2 * f * f)))
        for i in range(spokes):
            f = 1.0
            while out(i, f)[1] < floor + 0.15 and f > 0.2:  # a spoke that would go through the ground is tied to it
                f -= 0.05
            far[i] *= f
            ends.append(out(i, 1.0))
            thick.append(rng.uniform(0.8, 1.25)), snap.append(round(float(rng.uniform(0.3, 0.7)), 2))
        if close is not None:
            shut, over = self.time(close[0]) - t0, close[1]
            for i, e in enumerate(ends):
                name = self.point(self._name("web-end"), e)
                self.move(name, t0, [(0, (0, 0, 0)), (round(shut + 0.012 * i, 4), (0, 0, 0)), (round(shut + over * 0.35, 4), tuple(round((q - o) * -0.10, 3) for q, o in zip(e, c)), "ease-in"), (round(shut + over, 4), tuple(round((q - o) * -0.80, 3) for q, o in zip(e, c)), "ease-in")])
                ends[i] = name
        for i in range(spokes):
            self.cord(t0 + 0.025 * i, T - 0.025 * i if gone is None else seconds - 0.025 * i, tuple(c), ends[i], width * float(thick[i]), palette, power, 0.13, 0 if t0 + seconds >= self.seconds - 0.05 else 0.18, round(size * 0.012, 3), cut=None if gone is None else t0 + gone, cut_at=float(snap[i]), pluck=pluck, seed=i, plain=True, low=None if i % 2 == 0 else False)
        rope = self.paint("blood-cord", 512, self._wet(p))
        if close is not None:  # the rings snap one after another while the spokes are hauled in
            gone = shut + 0.02 if gone is None else min(gone, shut + 0.02)
            T = min(T, gone + 0.45)
        for k in range(1, rings + 1):
            f = (k / (rings + 0.55)) ** 0.92
            for i in range(spokes):
                a, b = out(i, f * float(rng.uniform(0.94, 1.06))), out(i + 1, f * float(rng.uniform(0.94, 1.06)))
                d = 0.16 + 0.10 * (k - 1) + 0.016 * i
                if T - d < 0.2:
                    continue
                loose = {} if gone is None else {"cutAt": round(float(rng.uniform(0.2, 0.8)), 2), "loose": [[0, 0], [max(0.02, gone - d), 0, "expo-out"], [T - d, 1]]}
                hits = [[0, 0]]
                for q in sorted(self.time(x) - t0 - d for x in ([pluck] if isinstance(pluck, (int, float, str)) else pluck)):
                    if hits[-1][0] + 0.01 < q < T - d - 0.55:
                        hits += [[q, 0, "linear"], [q + 0.03, 0.35], [q + 0.5, 0, "linear"]]
                self.add("strand", t0 + d, T - d, a, "web-ring", to=[round(y - x, 3) for x, y in zip(a, b)], asset=rope, width=round(width * float(rng.uniform(0.26, 0.42)), 3), taper=[1.15, 1.15], flare=0.6, tile=round(4 * width, 2), flow=round(float(rng.uniform(-1.5, 1.5)), 2), phase=round(float(rng.uniform(0, 1)), 3),
                         sag=round(math.dist(a, b) * float(rng.uniform(0.07, 0.15)), 3), sway=0.12, swayRate=0.4, pieces=4, reveal=[[0, 0.02, "ease-out"], [0.07, 1]], opacity=[[0, 1], [T - d, 1]] if gone is not None or t0 + seconds >= self.seconds - 0.05 else [[0, 1], [T - d - 0.18, 1], [T - d, 0]], brightness=1.25, lit=0.35, importance=5, low=False if i % 2 else None, **({"pluck": hits} if len(hits) > 1 else {}), **loose)
        return ends

    def cocoon(self, who, at, seconds, crush=None, size=(5.6, 8.4, 5.2), palette="blood", power=1.0, beats=2, squash=None, silk=None) -> None:
        """Threads close over somebody until nothing of them is to be seen: a wound, wet bundle grows from their feet over their head in a quarter of a second, is pulled tight at `crush` (a
        moment) and throbs `beats` times. For webs, spiders, silk, mummies, roots, chains. `wrap` with `crush` makes one by itself. `size` = width, height, depth when it closes. `squash` (a moment)
        = the hand that holds the threads closes: in a quarter of a second it is pressed to less than half its width and what is inside squirts out between the threads. Give that a close shot
        of its own, half a second, and land the big blow at its end. It is paler than the threads round it, or nobody sees it in its web; `silk` = its own colour."""
        import numpy as np

        from .kit import mix
        from .sculpt import Model
        p, t, T = self.palette(palette), self.time(at), seconds
        if getattr(self, "_cocoon", None) is None:
            m, n, k = Model(5).part("cocoon"), 97, 61
            u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij")
            a, body = -u * 2 * math.pi, np.clip(np.sin(math.pi * np.clip(v, 0, 1) ** 0.92), 0, 1) ** 0.55
            rope = sum(h * (1 - np.abs(((c * v + d * u + q) % 1) * 2 - 1)) ** 0.6 for h, c, d, q in ((0.085, 5, 1, 0.0), (0.075, 4, -2, 0.4), (0.055, 8, 1, 0.7)))  # three ropes that go round it, each a real ridge
            r = 0.40 * body * (1 + rope * np.minimum(1, body * 2)) * (1 + 0.05 * np.sin(2 * a + 5 * v))
            m.sheet(np.stack([r * np.cos(a), v - 0.5, r * np.sin(a)], 2), uv=np.stack([u * 2, v], 2), both=False)
            self._cocoon = self.sculpt("wound-cocoon", m)
        pale = silk or mix(p.hot, "#FFFFFF", 0.55)
        skin = self.paint("wound-thread", 1024, [mix(p.dark, "#000000", 0.45), mix(p.dark, p.main, 0.55), mix(p.main, pale, 0.45), mix(pale, p.hot, 0.25), pale, "#FFFFFF"], seed=3)
        shut, up, (w, h, d) = min(0.26, T * 0.4), 3.0 if who == "caster" else 0.0, size
        tight = None if crush is None else max(shut, self.time(crush) - t)
        keys = [[0, [w * 0.86, h * 0.10, d * 0.86], "ease-out"], [shut, [w, h, d], "ease-in-out"]]
        low = [[0, [0, -h * 0.45, 0], "ease-out"], [shut, [0, 0, 0]]]
        full = [w, h, d]
        if tight is not None and tight + 0.06 < T:
            full = [w * 0.86, h * 0.84, d * 0.84]
            keys += [[tight, [w * 1.03, h, d * 1.03], "expo-out"], [min(T, tight + 0.07), full, "ease-in-out"]]
            left = T - tight - 0.07
            for i in range(beats):  # something in it still fights
                q = tight + 0.07 + left * (i + 0.45) / beats
                if q + 0.10 < T:
                    keys += [[q, full, "expo-out"], [q + 0.04, [full[0] * 1.10, full[1] * 1.02, full[2] * 1.08], "ease-out"], [q + 0.10, full, "linear"]]
                    self.shake(t + q, 0.25 * power, 0.12)
        if squash is not None:
            q = max((tight or shut) + 0.08, self.time(squash) - t)
            keys = [k for k in keys if k[0] < q - 0.02]
            now = keys[-1][1]
            thin = [w * 0.34, h * 0.92, d * 0.34]
            keys = [*keys, [q, now, "ease-in"], [q + 0.05, [now[0] * 0.70, now[1] * 1.06, now[2] * 0.70], "linear"], [q + 0.09, [now[0] * 0.74, now[1] * 1.03, now[2] * 0.74], "expo-in"], [q + 0.24, thin, "linear"]]
            for a in self.actors:  # nobody comes out of that, and no arm may stick out of it
                if a.get("binding") == who and "visible" in a:
                    a["visible"][1] = min(a["visible"][1], t + (tight or shut) + 0.05)
            wet = self.element("shadow" if p.dark == self.palette("violet").dark else "blood")
            for i, (e, big) in enumerate(((0.03, 0.55), (0.14, 0.8), (0.21, 1.2))):
                wet.jets(t + q + e, (who, (0, up + (0.6, -0.8, 0.3)[i], 0)), 7.5 * big * power, 6 + 2 * i, 0.42, seed=20 + i)
                self.shake(t + q + e, (0.4 + 0.3 * i) * power, 0.14)
        if keys[-1][0] < T - 1e-3:
            keys.append([T, keys[-1][1] if squash is not None else full])
        self.add("shape", t, T, (who, (0, up, 0)), "cocoon", asset=self._cocoon, skin=skin, material="SmoothPlastic", color="#FFFFFF", size=keys, move=low, spin=[[0, -40, "ease-out"], [shut, 0], [T, 6]], edgeColor=p.hot, importance=9)
        self.light(t, T, (who, (-3.5, up + 2.5, 4.5)), 4.0 * power, 16, mix(p.hot, "#FFFFFF", 0.4))
        self.light(t, T, (who, (2.5, up - 1.0, -4.0)), 6.0 * power, 18, p.main)

    def wrap(self, who, at, seconds, palette="blood", width=0.8, crush=None, power=1.0, coils=5, art="thread", squash=None, silk=None) -> None:
        """Threads wind round somebody from the feet to the neck, coil over coil, and pull tight, but leave the face free, because the fear in it is half the picture; at `crush` (a moment) they bite in: they have closed to a `cocoon`, and nobody inside is to be seen any more. Roots fold the body up instead. Works on a
        victim or on "caster". `art="root"` makes them roots or tentacles (give `width` about 2). For webs, ropes, chains of light, vines, snakes. The next blow (`power.finish`) should come 0.15 to 0.3 s after `crush`,
        or after `squash`, a second moment, in which the bundle is pressed flat and squirts."""
        p, t, T = self.palette(palette), self.time(at), seconds
        rope, light, squeeze = self.paint("blood-cord", 512, self._wet(p)), self.paint("blood-pulse", 512, p), None if crush is None else self.time(crush) - t
        if art == "root":
            rope = self.paint("thorn-root", 1024, self._bark(p), seed=11)
        up = 3.0 if who == "caster" else 0.0
        flat = None if squash is None else self.time(squash) + 0.14 - t
        for i in range(coils):
            d = min(T * 0.5, 0.09 * i)
            for tight in ((False,) if squeeze is None else (False, True) if flat is None else (False, True, 2)):  # 2: pressed flat
                a, b = (d, T if squeeze is None else squeeze + 0.03) if not tight else (squeeze, T if flat is None else flat + 0.02) if tight is True else (flat, T)
                if b - a < 0.05:
                    continue
                r, side = (1.95 - 0.13 * i) * (1.0 if not tight else 0.60 if tight is True else 0.36), 1 if i % 2 else -1
                low, high = (-2.7 + 0.25 * i, 1.15 - 0.1 * i) if not tight else (-1.9 + 0.2 * i, 1.7 - 0.2 * i)
                foot, head = (who, (0.25 * side, up + low, 0.1)), (who, (-0.25 * side, up + high, -0.1))
                where, to = self._ends(foot, head)
                shared = dict(to=to, spiral=[round(r, 3), side * (2.1 + 0.3 * i), 0.0], phase=round(0.21 * i, 3), pieces=24, importance=7, reveal=[[0, 0.02, "ease-out"], [min(0.30, (b - a) * 0.7), 1]] if not tight else None, opacity=[[0, 1], [b - a, 1]])
                shared = {k: v for k, v in shared.items() if v is not None}
                self.add("strand", t + a, b - a, where, "wrap", asset=rope, width=round(width * (0.62 - 0.05 * i) * (1.25 if tight else 1), 3), tile=3.0 if art == "thread" else round(width * 4, 2), flow=2.0, sway=0.05, brightness=1.3, lit=0.35, **shared)
                if i < (3 if art == "thread" else 1):
                    self.add("strand", t + a, b - a, where, "wrap-light", asset=light, width=round(width * 0.9, 3), tile=9, flow=26, color="#FFFFFF", brightness=(2.2 if not tight else 3.4) * power, blend="additive", zOffset=0.1, low=False, **shared)
        if squeeze is not None:
            self.shake(t + squeeze, 0.6 * power, 0.3)
            self.light(t + squeeze, T - squeeze, who, 8 * power, 34, p.main)
            hidden = art == "thread" and T - squeeze > 0.12
            if hidden and not any(q["binding"] == who and q["id"].startswith("cocoon") for q in self.layers):
                early = min(0.24, squeeze)
                self.cocoon(who, t + squeeze - early, T - squeeze + early, crush, palette=palette, power=power, squash=squash, silk=silk)
            person = next((a for a in self.actors if a.get("binding") == who), None)
            if person is not None:
                person.setdefault("acts", []).append([round(t + squeeze, 3), {j: v for j, v in _poses()["bound" if hidden else "crushed"].items() if j != "Root"}, "expo-in"])
                person["acts"].sort(key=lambda q: q[0])

    def _fire(self, palette, art="fire-river", eats=(0.10, 0.34, 0.58, 0.80), seed=3, dark=False, **k) -> list:
        """The pictures of a stream of fire from new to dying."""
        from .kit import mix
        p = self.palette(palette)
        ramp = [mix(p.dark, "#000000", 0.55), mix(p.dark, "#000000", 0.1), mix(p.main, p.dark, 0.25), mix(p.main, p.hot, 0.45), mix(p.hot, "#FFFFFF", 0.35), "#FFFFFF"]
        if dark:
            ramp = [mix(p.dark, "#000000", 0.75), mix(p.dark, "#000000", 0.5), mix(p.dark, "#000000", 0.2), p.dark, mix(p.dark, p.main, 0.6), p.main]
        return [self.paint(art, 512, ramp, seed=seed, eat=e, **k) for e in eats]

    def fire_river(self, at, path, power=1.0, palette="ember", width=3.0, burns=0.55, rise=2.5, embers=1.0, light=1.0, behind=0.0, tip=None) -> None:
        """Fire that streams where something hot went: a burning blade, a kick, a dragon's flight, a fuse. It lies in the world, keeps flowing, throws
        tongues to both sides, tears open and rises as it dies, and it lights what is near. path = [(seconds from `at`, place)], or the
        [(seconds, inner place, outer place)] of a blade, as `swing` takes them. `burns` = seconds every place burns, `width` in studs, `tip` = its last
        seconds run out to a point (left out: about a width and a half of it). `behind` = so many studs
        further from the camera than it is, so that whoever swings it stands in front of their own fire and not inside it."""
        from .kit import _soften, _thin, mix
        back = lambda z: round(z - behind, 2)
        p, t0, T = self.palette(palette), self.time(at), max(0.05, path[-1][0] - path[0][0])
        T = max(0.05, min(T, self.seconds - 0.09 - t0))  # what is still swung in the last picture ends with it
        q = _thin(_soften([(k[0], tuple(k[1]) if len(k) == 2 else _mix3(k[1], k[2], 0.62)) for k in path]), 60)
        head, far = self.point(self._name("river"), (0, 0, 0)), sum(math.dist(a[1], b[1]) for a, b in zip(q, q[1:]))
        self.move(head, t0, [(round(k[0] - path[0][0], 4), k[1], "linear") for k in q])
        speed, w = far / T, width * (0.75 + 0.25 * power)
        n = max(8, min(24, round(burns / max(T, burns) * far / (w * 0.8)) + 6, round(burns * 40)))
        T = max(0.05, min(T, self.seconds - 0.08 - t0))  # a blade that still burns when the film ends: its fire ends with it
        late = self.seconds - 0.02 - t0 - T
        life = lambda k: round(max(0.06, min(burns * k, late)), 3)
        # its head comes in as a point, however fast it goes: the newest stretch, a good width long, is the thinnest
        point = min(0.4 * T, 1.5 * w / speed)
        head_in = lambda L, *keys: [[0, 0.03], [round(min(0.3, 0.45 * point / L), 4), 0.55 * keys[0][1]], [round(min(0.5, point / L), 4), keys[0][1]], *[q for q in keys[1:] if q[0] > min(0.5, point / L) + 0.02]]
        tip = tip or round(point, 3)
        new, old = self._fire(palette), self._fire(palette, eats=(0.05, 0.4), seed=8, dark=True, fat=0.5)
        base = {"tile": round(w * 2.6, 2), "pieces": n, "blend": "alpha", "importance": 9, **({"tipSeconds": tip} if tip else {})}
        self.add("river", t0, T, head, "fire-back", asset=old[0], wear=old[1:], width=round(w * 1.35, 2), lifeSeconds=life(1.15), widthScale=head_in(life(1.15), (0.2, 1), (1, 1.15)), opacity=[[0, 0.92], [0.55, 0.85], [1, 0]], drift=[0, rise * 1.1, 0], sway=w * 0.10, flow=-w * 1.4, brightness=0.9, zOffset=back(-min(3.0, w * 0.4)), low=False, **{**base, "tile": round(w * 3.6, 2)})
        self.add("river", t0, T, head, "fire-body", asset=new[0], wear=new[1:], width=round(w, 2), lifeSeconds=life(1), widthScale=head_in(life(1), (0.14, 0.95), (0.6, 1.08), (1, 0.8)), opacity=[[0, 1], [0.86, 1], [1, 0]], drift=[0, rise, 0], sway=w * 0.12, flow=-w * 2.2, brightness=1.35, zOffset=back(0), **base)
        self.add("river", t0, T, head, "fire-heart", asset=self.paint("fire-heart", 512, p), width=round(w * 0.62, 2), lifeSeconds=life(0.42), widthScale=head_in(life(0.42), (0.2, 1), (1, 0.25)), opacity=[[0, 1], [0.5, 0.7], [1, 0]], drift=[0, rise * 0.6, 0], sway=w * 0.05, flow=-w * 4, brightness=2.2 * power, zOffset=back(min(1.5, w * 0.2)), **{**base, "tile": round(w * 3, 2), "blend": "additive", "importance": 7})
        rate = lambda per, most: round(min(most, max(12, speed * per * power)))
        self.add("stream", t0, T, head, "fire-licks", asset=self._licks(palette, 4, True), rate=rate(0.9, 150), lifetimeSeconds=[burns * 0.35, burns * 0.9], speed=[1, 6], spreadDegrees=[180, 180], acceleration=[0, 10, 0], drag=2, space="world", emitter={"shape": "Sphere", "size": [w * 0.7] * 3, "partial": 1},
                 size=[[0, w * 0.16], [0.35, w * 0.36], [1, w * 0.12]], squash=0.6, rotationDegrees=[-60, 60], opacity=[[0, 1], [0.7, 1], [1, 0]], color="#FFFFFF", brightness=1.3, lightEmission=0.4, lightInfluence=0, zOffset=back(0.3), importance=6, low=False)
        if embers > 0:
            self.add("stream", t0, T, head, "fire-embers", asset=self.fleck_art, rate=rate(2.2 * embers, 220), lifetimeSeconds=[burns * 0.8, burns * 2.2], speed=[3, 14], spreadDegrees=[180, 180], acceleration=[0, 5, 0], drag=2.2, space="world", emitter={"shape": "Sphere", "size": [w * 0.5] * 3, "partial": 1},
                     size=[[0, 0.26], [0.7, 0.16], [1, 0]], color=[[0, "#FFFFFF"], [0.25, p.hot], [1, p.main]], brightness=3.4, lightEmission=1, lightInfluence=0, importance=5)
        if light > 0:
            L = T + life(0.8)
            lit = [[0, 2 * power * light], [T, 4.5 * power * light], [L, 0]]
            self.add("light", t0, L, head, "fire-light", color=mix(p.main, p.hot, 0.35), brightness=lit, range=round(min(60, 18 + 5 * w)))
            self.add("card", t0, L, head, "fire-glow", asset=self.glow_art, faceCamera=True, size=[[0, [w * 2.4] * 2], [T, [w * 3.6] * 2], [L, [w * 2] * 2]], opacity=[[0, 0], [0.05, 0.42], [T, 0.42], [L, 0]], color=p.main, brightness=0.9, zOffset=-1.2, importance=4)

    def explosion(self, at, where, size=14, power=1.0, palette="ember", smoke="#1A1014", seconds=None, jets=7, floor=None, seed=1, cloud=True, behind=0.0) -> None:
        """An explosion as animators paint one: two pictures of white light, billows of fire in flat tones that swell fast and roll slowly, dark smoke
        lit from below that swallows them, and fingers of fire that shoot out, bend down and burn away. `size` = studs across when the fire is
        biggest, `floor` = height of the ground, over which dust runs outward. On the ground it leaves a real simulated cloud that glows, rolls up and thins
        out (`cloud=False` leaves only the drawn smoke). `behind` = studs the clouds stay further from the camera: somebody who stands or leaps in front of
        it is seen before the fire and not swallowed by its smoke."""
        from .kit import mix
        from .rng import stream
        rng, p, t, S = stream(self.seed + seed, "explosion", self._name("explosion")), self.palette(palette), self.time(at), size
        T, (x, y, z) = seconds or 0.8 + 0.28 * math.sqrt(S / 6), self._spot(where)
        fire = [mix(p.dark, "#000000", 0.88), mix(p.dark, "#000000", 0.66), mix(p.dark, "#000000", 0.12), mix(p.main, p.dark, 0.18), mix(p.main, p.hot, 0.45), mix(p.hot, "#FFFFFF", 0.35)]
        dark = [mix(smoke, "#000000", 0.55), smoke, mix(smoke, p.dark, 0.35), mix(smoke, p.dark, 0.8), mix(p.dark, p.main, 0.6), p.main]
        puffs, fume = [self.flipbook("fire-puff", 1024, 4, 1.0, fire, seed=q) for q in (3, 11)], self.flipbook("smoke-puff", 1024, 4, 1.0, dark, seed=7)
        low = floor is not None and y - floor < S
        if low and cloud and self.seconds - t > 1.2:
            self.smoke(t + 0.10 * T, None, (x, floor, z), "burst", max(S * 0.7, S * 2.1 - 1.6 * behind), power=1.0, glow=3.6 * min(power, 1.4), palette=p, color=mix(smoke, "#A8A4AE", 0.36), shade=mix(smoke, "#000000", 0.55), count=90, floor=floor, soaks=0.45)
        up, seat = ([180, 78], max(y, floor + S * 0.20)) if floor is not None and y - floor < S * 0.4 else ([180, 180], y)  # billows rise from the ground: one that stands half in it has a straight lower edge
        for n, late, big, fast, life, art, front in ((9, 0.07, 0.62, 2.3, 1.0, fume, -0.22), (7, 0.16, 0.46, 1.5, 0.95, fume, -0.08), (7, 0.0, 0.66, 1.9, 0.50, puffs[0], 0.02), (9, 0.03, 0.46, 2.7, 0.62, puffs[1], 0.08), (5, 0.0, 0.70, 0.7, 0.66, puffs[1], 0.18)):
            hot = art != fume
            self.add("burst", t + late * T, None, (x, seat, z), "explosion-fire" if hot else "explosion-smoke", asset=art, count=n, lifetimeSeconds=[T * life * 0.78, T * life], speed=[S * fast * 0.45, S * fast], spreadDegrees=up, drag=5.2, acceleration=[0, S * (0.10 if hot else 0.22), 0], size=[[0, S * big * 0.30], [0.10, S * big * 0.86], [1, S * big * 1.25]],
                     rotationDegrees=[-180, 180] if hot else [-22, 22], rotationSpeed=[-26, 26] if hot else [-9, 9], opacity=1, color="#FFFFFF", brightness=(1.12 if hot else 1.0) * (0.85 + 0.15 * power), lightEmission=0, lightInfluence=0, zOffset=round(max(-40.0, min(20, S * abs(front)) * (1 if front > 0 else -1) - behind), 2), importance=9 if hot else 7)
        for i in range(jets):
            a, lift, far, L = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / max(1, jets), rng.uniform(0.15, 1.1), S * rng.uniform(0.75, 1.25), T * rng.uniform(0.34, 0.5)
            path = [(round(L * k / 8, 4), tuple(round(v, 3) for v in (x + math.cos(a) * far * q * math.cos(lift), max(y + math.sin(lift) * far * q - 0.42 * far * q * q, (floor or -1e9) + 0.3), z + math.sin(a) * far * q * math.cos(lift))), "linear") for k in range(9) for q in [1 - (1 - k / 8) ** 2.2]]
            head = self.point(self._name("jet"), (0, 0, 0))
            self.move(head, t, path)
            arts = self._fire(palette)
            self.add("river", t, L, head, "explosion-jet", asset=arts[0], wear=arts[1:], width=round(S * rng.uniform(0.12, 0.2), 2), lifeSeconds=round(T * 0.38, 3), widthScale=[[0, 0.22], [0.25, 0.9], [1, 0.7]], opacity=[[0, 1], [0.8, 1], [1, 0]], drift=[0, round(-S * 0.12, 2), 0], sway=round(S * 0.02, 3), tile=round(S * 0.42, 2), flow=0, pieces=9, brightness=1.25, zOffset=0.4,
                     importance=6, low=False)
        lit = T * 0.55
        self.star(t, (x, y, z), S * 1.5, 0.15, p, power=2.6, light=False)
        self.glow(t, 0.20, (x, y, z), S * 0.95, "#FFFFFF", 2.6 * power, 1.0, behind=-S * 0.35)  # the white heart: gone after a few pictures
        self.glow(t, T * 0.42, (x, y, z), S * 0.75, mix(p.hot, "#FFFFFF", 0.4), 1.6 * power, 0.9, behind=-S * 0.3)
        self.glow(t, lit, (x, y, z), S * 2.6, p.main, 0.9 * power, 0.6, behind=S * 0.3)
        self.ring(t + 0.02, (x, y, z), S * 2.1, 0.24, p, power=1.3, flat=False)  # the wave of the blow, in the air and over the ground
        self.light(t, T, (x, y + S * 0.1, z), 7, min(60, S * 2.6), mix(p.main, p.hot, 0.3), [[0, 0], [0.04, 7.5 * power], [T * 0.45, 3.5 * power], [T, 0]])
        self.sparks(t, (x, y, z), round(40 + 30 * power), (S * 0.9, S * 3.0), (0.4, 1.2), max(0.14, S * 0.016), [p.hot, p.main, "#FFFFFF"], 30)
        if floor is not None:
            self.ring(t + 0.03, (x, floor + 0.25, z), S * 3.4, 0.42, p, power=1.6)
            self.puff(t + 0.05, (x, floor + 0.2, z), S * 0.24, 12, (S * 1.4, S * 2.6), T * 0.6, mix("#5A4A44", smoke, 0.45), 0.7, reach=1.0)

    def standoff(self, at, seconds, where, way, a="ember", b="#C8203A", power=1.0, path=None) -> None:
        """Two powers that push against each other and neither gives way: blade against shield, beam against beam. Fire of colour `a` streams back over the one who
        pushes, `b` over the one who holds, wider and wilder the longer it lasts, with a white seam and flying sparks where they meet. `way` = from a to b,
        `path` = [(seconds, place), ...] if the place wanders. Both stay visible: everything burns behind them."""
        from .kit import _aim, _round, mix
        t, T, k = self.time(at), min(seconds, self.seconds - self.time(at) - 0.04), power
        if T < 0.2:
            return
        spot, n = self.point(self._name("standoff"), (0, 0, 0)), math.hypot(way[0], way[2]) or 1.0
        along = (way[0] / n, 0.0, way[2] / n)
        keys = [(max(0.0, round(x - t, 4)), tuple(q), "linear") for x, q in path or () if x < t + T] or [(0.0, tuple(where), "constant")]
        self.move(spot, t, keys if len(keys) > 1 else [keys[0], (T, keys[0][1], "constant")])
        for i, (paint, s) in enumerate(((a, -1), (b, 1))):
            p, back = self.palette(paint), (along[0] * s, 0.62, along[2] * s)
            low = min(-0.6, -keys[0][1][1])  # the big flames stand on the ground: a wall of fire that begins in the air is a picture of a fire
            ramp = [mix(p.dark, "#000000", 0.55), p.dark, mix(p.dark, p.main, 0.55), p.main, mix(p.main, p.hot, 0.6), mix(p.hot, "#FFFFFF", 0.35)]
            dies = max(T, min(T + 0.34, self.seconds - t - 0.02))  # when it is over the fire sinks down, it is not switched off
            begun = t < 0.05  # it goes on from the picture before
            for j, (out, tall, far, wide) in enumerate(((3.0, 5.2, 2.0, 1.0), (5.4, 7.6, 3.2, 1.05), (7.8, 6.0, 2.2, 1.1), (10.4, 8.4, 3.6, 1.0), (13.2, 5.6, 2.4, 1.2))):  # simulated fire, higher the longer they push. Many of a size at which the painting stays sharp, not a few huge ones
                foot = (spot, (along[0] * s * out, low + tall * k * 0.36, along[2] * s * out))
                for blend, z, br, loops in (("alpha", 1.0, 1.0, 1.2), ("additive", 0.74, 0.30, 1.55)):
                    H, q = tall * k * z, 0.23 * j + 0.4 * (z < 1) + 0.13 * i
                    if z < 1 and j % 2:
                        continue
                    self.add("card", t, dies, foot, "standoff-fire", asset=self.fluid("flame", ramp, 1024, 4, 0.8, seed=3 + (i + j) % 2), faceCamera=True, blend=blend, size=[[0, [H * wide * 0.75, H * 0.72]], [T, [H * wide * 1.05, H * 1.12]], *([[dies, [H * wide * 0.9, H * 0.5]]] if dies > T + 0.05 else [])], play=[[0, q, "linear"], [dies, round(q + dies * loops, 3)]],
                             spin=-7 * s, brightness=br, opacity=[[0, 1 if begun else 0], [0.12, 1], [T, 1], *([[dies, 0]] if dies > T + 0.05 else [])], zOffset=-far, importance=8 - j, low=False if j > 2 or z < 1 else None)
            for wisp, rate, big, fast, life, far, out, up in ((False, 9, 2.0, 16, 0.36, 4.0, 2.2, -1.2), (True, 40, 2.0, 30, 0.50, 2.5, 1.6, -0.6)):  # and what the push tears off it
                self.add("stream", t, T, spot, "standoff-lick", asset=self._licks(paint, 4 + i, wisp), rate=[[0, round(rate * 0.5 * k)], [T, round(rate * 1.7 * k)]], lifetimeSeconds=[life * 0.6, life], speed=[fast * 0.45, fast], rotation=_round(_aim(back)), spreadDegrees=[46, 46], acceleration=[0, 16, 0], drag=1.2, space="world",
                         offset=[along[0] * s * out, up, along[2] * s * out], size=[[0, big * 0.5 * k], [0.35, big * k], [1, big * 0.35 * k]], squash=0.35, rotationDegrees=[-35, 35], opacity=[[0, 0.95], [0.7, 0.9], [1, 0]], color="#FFFFFF", brightness=1.3, lightEmission=0.35, lightInfluence=0, zOffset=-far, importance=6, low=None if wisp else False)
            self.add("stream", t, T, spot, "standoff-embers", asset=self.fleck_art, rate=[[0, 30], [T, round(90 * k)]], lifetimeSeconds=[0.4, 1.0], speed=[8, 34], rotation=_round(_aim(back)), spreadDegrees=[60, 60], acceleration=[0, 6, 0], drag=1.6, space="world", size=[[0, 0.3], [0.7, 0.18], [1, 0]], color=[[0, "#FFFFFF"], [0.2, p.hot], [1, p.main]],
                     brightness=3.0, lightEmission=1, lightInfluence=0, zOffset=-1.0, importance=5)
            q = tuple(w + d * s * 5.5 for w, d in zip(where, along))
            self.glow(t, T, (q[0], q[1] + 0.5, q[2]), 15 * k, p.main, 0.9, 0.55, behind=5.0)
            self.light(t, T, (q[0], q[1] + 1.0, q[2]), 2.0 * k, 22, mix(p.main, p.hot, 0.25))
        x, i = 0.02, 0
        while x < T - 0.1:  # the seam: it flares up again and again, harder every time
            g = k * (0.8 + 0.7 * x / T)
            self.star(t + x, spot, 5.2 * g, 0.13, power=2.6, light=i % 3 == 0)
            self.sparks(t + x, spot, round(16 * g), (18, 52), (0.2, 0.55), 0.17, ["#FFFFFF", self.palette(a).hot, self.palette(b).main], 34, (0, 1, 0), (120, 120), 1.4, 3.0)
            x, i = x + 0.12 + 0.05 * (i * 5 % 3), i + 1

    def ruin(self, where, normal=(0, 1, 0), size=10, color="#8A7A6A", floor=0.0, seed=1, made="stone") -> None:
        """A hole that is there already: what `dent` and a slam leave behind, cracks, a crest of broken plates and the rubble below, still and cold.
        For the shots after the one in which it broke."""
        from .kit import mix, np_unit
        T, turn, n, w = self.seconds - 0.01, self._facing(normal), np_unit(normal), self._where(where)
        o, r = w.get("offset", [0, 0, 0]), random.Random(seed)
        off = lambda k: (w["binding"], tuple(o[i] + n[i] * k for i in range(3)))
        k = size * 0.60
        self.add("card", 0.0, T, off(0.05), "scar-cracks", asset=self.paint("wall-crater", 1024, seed=1), rotation=turn, size=[size, size], opacity=1, color="#FFFFFF", brightness=1.0, blend="alpha", importance=8)
        self.add("shape", 0.0, T, off(-0.05), "scar-crest", asset=self._crest(made), material="Slate" if made not in ("wood", "carpet", "cloth") else "SmoothPlastic", color=mix(color, "#FFFFFF", 0.06), rotation=turn, size=[k, k, k], importance=7)
        side = (n[2], 0.0, -n[0]) if abs(n[1]) < 0.5 else (1.0, 0.0, 0.0)
        for i in range(7):
            u, far, z = r.uniform(-0.5, 0.5) * size, r.uniform(0.8, 3.4) if abs(n[1]) < 0.5 else r.uniform(-0.5, 0.5) * size, r.uniform(0.25, 0.8)
            fwd = n if abs(n[1]) < 0.5 else (0.0, 0.0, 1.0)
            self.add("shape", 0.0, T, (w["binding"], (o[0] + side[0] * u + fwd[0] * far, floor + z * 0.22, o[2] + side[2] * u + fwd[2] * far)), "scar-stone", asset=self.asset("boulder", seed=(5, 9, 14)[i % 3]), material="Slate", color=mix(color, "#000000" if i % 2 else "#FFFFFF", 0.2), rotation=[r.randrange(360), r.randrange(360), 0] if made not in ("wood", "carpet", "cloth") else [0, r.randrange(360), r.randrange(-12, 12)], size=[z, z * 0.8, z] if made not in ("wood", "carpet", "cloth") else [z * 0.5, z * 0.22, z * 3.2], importance=3)

    def _spot(self, where) -> tuple:
        """A place as plain numbers; something that moves counts as where it starts."""
        if isinstance(where, str) or len(where) == 2 and isinstance(where[0], str):
            name, off = (where, (0, 0, 0)) if isinstance(where, str) else where
            b = next((b for b in self.bindings if b["id"] == name), {})
            return tuple(q + o for q, o in zip(b.get("offset") or (self.caster_at if name == "caster" else None) or (0, 0, 0), off))
        return tuple(float(q) for q in where)

    def blade_fire(self, at, path, power=1.0, palette="ember", size=1.6, root=0.0, light=1.0) -> None:
        """A weapon that burns, as one body of fire and not as a row of little flames: it runs up the blade from the guard, wraps round it and streams
        off the tip. path = [(seconds from `at`, inner place, outer place)], one entry for every picture in which it moves. `size` = studs of fire
        round the blade, `root` = how far before the inner place it begins, in shares of the way to the outer one."""
        from .kit import mix
        p, t0, z = self.palette(palette), self.time(at), size * (0.5 + 0.5 * power)
        new, old, heart = self._fire(palette, eats=(0.22,), tongues=6), self._fire(palette, eats=(0.12,), seed=8, dark=True, fat=0.5), self.paint("fire-heart", 512, p)
        for n in range(0, len(path), 60):
            run = path[n:n + 61]
            t, T = t0 + run[0][0] - path[0][0], max(0.05, run[-1][0] - run[0][0] + (1 / 24 if n + 61 >= len(path) else 0))
            T = min(T, self.seconds - 0.02 - t)
            if T < 0.04:
                continue
            a, b, m = (self.point(self._name(f"blaze-{k}"), (0, 0, 0)) for k in ("root", "tip", "middle"))
            over = lambda k, x: tuple(i + (o - i) * x for i, o in zip(k[1], k[2]))
            for name, x in ((a, -root), (b, 1.3), (m, 0.5)):
                keys = [(round(max(0.0, k[0] - run[0][0] - 0.004), 4), tuple(round(v, 3) for v in over(k, x)), "constant") for k in run]  # a hair early: rounded up, a picture would still show the place of the one before
                keys = [k for i, k in enumerate(keys) if not i or k[1] != keys[i - 1][1]]
                self.move(name, t, keys if len(keys) > 1 else [keys[0], (T, keys[0][1], "constant")])
            see = 1  # it burns from the first picture on: a blade that is bare for one picture after every cut flickers
            self.add("strand", t, T, a, "blaze-back", to=b, asset=old[0], width=round(z * 1.75, 2), taper=[0.7, 1.1], point=[0.2, 0.3], tile=round(z * 3.4, 2), flow=round(z * 4.5, 2), sway=z * 0.10, swayRate=2.2, pieces=6, opacity=see, brightness=0.95, zOffset=-0.25, importance=6, low=False)
            self.add("strand", t, T, a, "blaze-body", to=b, asset=new[0], width=round(z * 1.25, 2), taper=[0.6, 1.15], point=[0.16, 0.42], tile=round(z * 2.6, 2), flow=round(z * 7.5, 2), sway=z * 0.07, swayRate=2.8, pieces=6, opacity=see, brightness=1.35, zOffset=0.1, importance=9)
            self.add("strand", t, T, a, "blaze-heart", to=b, asset=heart, width=round(z * 0.7, 2), point=[0.1, 0.4], tile=round(z * 3, 2), flow=round(z * 12, 2), pieces=5, opacity=see, brightness=1.9 * power, blend="additive", zOffset=0.2, importance=7)
            for where, k in ((m, 0.8), (b, 1.0)):
                self.add("stream", t, T, where, "blaze-wisps", asset=self._licks(palette, 4, True), rate=round(18 * power * k), lifetimeSeconds=[0.18, 0.5], speed=[0.5, 4], spreadDegrees=[60, 60], acceleration=[0, 13, 0], drag=1.0, space="world", size=[[0, z * 0.35 * k], [0.4, z * 0.75 * k], [1, z * 0.25 * k]], squash=0.6,
                         rotationDegrees=[-40, 40], opacity=[[0, 1], [0.7, 1], [1, 0]], color="#FFFFFF", brightness=1.25, lightEmission=0.4, lightInfluence=0, zOffset=0.2, importance=5, low=False)
            self.add("stream", t, T, m, "blaze-embers", asset=self.fleck_art, rate=round(26 * power), lifetimeSeconds=[0.4, 1.1], speed=[1, 6], spreadDegrees=[60, 60], acceleration=[0, 8, 0], drag=1.2, space="world", size=[[0, 0.18], [0.7, 0.12], [1, 0]], color=[[0, "#FFFFFF"], [0.25, p.hot], [1, p.main]], brightness=3.2, lightEmission=1, lightInfluence=0, importance=3, low=False)
            beat = [[0, 2.2 * power * light], *[[round(T * q, 3), (2.8 if j % 2 else 2.0) * power * light] for j, q in enumerate((0.2, 0.36, 0.55, 0.7, 0.86))], [T, 2.2 * power * light]]
            self.add("light", t, T, m, "blaze-light", color=mix(p.main, p.hot, 0.4), brightness=beat, range=round(16 + 5 * power))
            self.add("card", t, T, m, "blaze-glow", asset=self.glow_art, faceCamera=True, size=[z * 3.2, z * 3.2], opacity=0.34, color=p.main, brightness=0.8, zOffset=-0.8, importance=3)


DROP = """
// One falling drop: round below, drawn out above, with a wet light on it.
vec4 paint(vec2 uv, vec2 p){
  float w=.42*smoothstep(-1.,.35,-p.y*1.+.1)+.02; float d=length(vec2(p.x,(p.y+.35)*(p.y>-.35?.45:1.)))-.40; float a=smoothstep(.03,-.03,d); float s=smoothstep(.14,.04,length(p-vec2(-.12,-.24)));
  return vec4(ramp(clamp(.42+.25*(-p.y-.2)-.25*smoothstep(-.18,.0,d)+.55*s,0.,1.)),a); }
"""


def _poses():
    from .kit import POSES
    return POSES
