"""The newest powers of Flame FX, as blocks: simulated fluids (`fluid`, `fire`, `smoke`, `ink`, `suck_in`), swarms that become things (`swarm`,
`dissolve`, `assemble`), tears in the sky (`rift`), ink cuts (`ink_slash`, `slash_storm`, `screen_cut`), drawn impact frames (`ink_frame`), ribbons
of light (`light_ribbons`) and living ground (`roots`). `Scene` has them all. Each is built from moving paintings and simulations, never from flat bars.
"""
from __future__ import annotations

import math

from .rng import stream


class Powers:
    def element(self, name: str, palette=None):
        """What a power is made of: "fire", "water", "blood", "lightning", "ice", "shadow", "wind", "light", "poison" or "blossom" (or any words that
        name one). The element knows how to `cut(at, where, size, angle)`, `hit(at, where)`, `charge(at, seconds, who)`, `throw(at, a, b)`,
        `trail(at, path)` and `finish(at, where)`, all in its own moving art. `palette` recolours it: `s.element("fire", "violet")`."""
        from .elements import Element
        return Element(self, name, palette)

    # ==== fluids ======================================================================================================
    def fluid(self, kind="burst", palette=None, size=1024, grid=4, seconds=0.9, seed=3, look="auto", steps=0, wild=1.0, power=1.0) -> str:
        """A real fluid simulation as a moving picture (a flipbook for `add`, `card` or a stream): "burst" an explosion that rolls and tears open,
        "flame" a standing fire, "smoke" a puff that curls up, "ink" a drop of ink or blood that blooms in water, "swirl" threads dragged round
        into a middle, "jet" a blast to one side. `look`: fire, flame, smoke, ink or glow. `steps` 3 to 5 gives the flat painted shades of anime.
        It takes seconds, needs no Blender, and is kept after the first time."""
        ramp = self._ramp(palette)
        p = {"grid": grid, "lifetimeSeconds": seconds, "kind": kind, "look": look, "steps": steps, "wild": wild, "power": power, "seed": seed}
        return self.asset("fluid-flipbook", size, palette=[c.upper() for c in ramp], **p)

    def _ramp(self, palette) -> list:
        p = self.pal if palette is None else palette
        return list(p) if isinstance(p, (list, tuple)) else list(self.palette(p).ramp)

    # ==== swarms ======================================================================================================
    def swarm(self, at, seconds, where, stops, count=1400, palette=None, size=(0.05, 0.24), power=1.0, alive=0.10, stretch=0.030, appear=0.4, vanish=0.6, turn=(0, 0, 0), travel=None, colors=None, grain=9.0, light=True, name="swarm", low=None, **k) -> str:
        """Thousands of glowing flecks that ARE things: they gather into a dragon, a sword, a body, a word, fly apart, wind into ropes and become the
        next thing. stops = [(seconds from `at`, shape, how)]; shape = one of "ball", "shell", "ring", "galaxy", "helix", "funnel", "sword", "wings",
        "eye", "lotus", "dragon", "burst", "dust", "words:TEXT", "body:NAME" (a victim or "caster"), something of `flame.points` with your own
        measures, a sculpted Model, or an array of places. `how` (optional) = {"seconds": travel time, "stagger": 0..0.9 how much they trickle,
        "order": "rise" | "fall" | "out" | "in" | "head" | "tail" | "random", "ease", "bundle": 0..1 pulls them into `ropes` ropes that wind `turns`
        times at `coil` studs, "stir": studs of curling, "bow": studs of arc}. `travel` moves a dragon or a stream along its path:
        [[seconds, studs, ease]]. `alive` = studs they tremble at rest. Three swarms of different sizes and colours look richer than one."""
        from . import points
        p, t, n = self.palette(palette or self.pal), self.time(at), int(count)
        r = stream(self.seed, "swarm", name, str(len(self.layers)))
        mix, forms, keys, last = r.permutation(n), {}, [], None
        for i, stop in enumerate(stops):
            how = dict(stop[2]) if len(stop) > 2 else {}
            made = points.written(stop[1], n, r, mix)
            title = stop[1].partition(":")[0] if isinstance(stop[1], str) else made["kind"]
            twin = next((q for q, v in forms.items() if v == made), None)
            key = twin or (title if title not in forms else f"{title}-{i}")
            forms[key] = made
            wild = made["kind"] == "scatter"
            how = {"seconds": 0.7 if wild else 1.0, "stagger": 0.08 if wild else 0.45, "ease": "expo-out" if wild else "ease-in-out", "stir": 1.0 if wild else 2.0, **how}
            keys.append({"at": round(float(stop[0]), 4), "form": key, **how})
            last = made
        if not keys:
            raise ValueError("A swarm needs at least one stop: [(0, 'burst'), (0.8, 'dragon')].")
        look = {"color": p.main, "hotColor": p.hot, "tint": list(colors) if colors else None, "brightness": round(2.2 * power, 3)}
        made = self.add("swarm", t, seconds, where, name, count=n, forms=forms, shapeKeys=keys, sizeRange=list(size), alive=alive, stretch=stretch, appear=appear, vanish=vanish, grain=grain, travel=travel, rotation=list(turn) if any(turn) else None,
                        low=low if low is not None else {"count": max(60, n // 6)}, **{a: b for a, b in look.items() if b is not None}, **k)
        if light and last["kind"] != "body":
            self.light(t, seconds, where, 3.5 * power, 55, p.main, [[0, 0], [min(0.4, seconds * 0.3), 3.5 * power], [seconds * 0.8, 3 * power], [seconds, 0]])
        return made

    # ==== moving pictures =============================================================================================
    def film(self, at, seconds, where, art, size=20, angle=0.0, face=True, turn=(0, 0, 0), brightness=1.0, blend="alpha", loops=1.0, begin=0.0, opacity=None, grow=1.12, front=0.0, move=None, name="film", **k) -> str:
        """An animated painting in the world, as big as you like: any flipbook of `fluid` or `flipbook` plays on it once (or `loops` times, or from `begin`, 0..1). It faces
        the camera, or lies in the scene with `face=False` and `turn`. `front` pulls it toward the viewer. `size` in studs, (wide, high), or keys [(seconds from `at`, size, ease)]
        for one that grows and shrinks as you say. For slashes, explosions, ink, portals."""
        T = seconds
        two = lambda v: [round(float(v), 3)] * 2 if isinstance(v, (int, float)) else [round(float(q), 3) for q in v]
        if isinstance(size, (list, tuple)) and isinstance(size[0], (list, tuple)):
            return self._film(at, T, where, name, art, face, turn, blend, [[k[0], two(k[1]), *k[2:3]] for k in size], angle, brightness, opacity, front, loops, begin, move, k)
        w, h = two(size)
        return self._film(at, T, where, name, art, face, turn, blend, [[0, [w, h], "ease-out"], [T, [round(w * grow, 3), round(h * grow, 3)]]], angle, brightness, opacity, front, loops, begin, move, k)

    def _film(self, at, T, where, name, art, face, turn, blend, size, angle, brightness, opacity, front, loops, begin, move, k) -> str:
        return self.add("card", at, T, where, name, asset=art, faceCamera=face or None, rotation=list(turn) if any(turn) else None, blend=blend, size=size,
                        spin=angle, brightness=brightness, opacity=opacity or [[0, 1], [T - min(0.05, T * 0.2), 1], [T, 0]], zOffset=front or None, play=None if loops == 1 and not begin else [[0, begin, "linear"], [T, loops]], move=move, **k)

    # ==== fluids as blocks ============================================================================================
    def fire(self, at, seconds, where, size=8, palette="ember", power=1.0, wide=1.0, lean=0.0, steps=0, seed=3, behind=0.0) -> None:
        """A fire that stands and burns: three simulated flames over each other that never move alike, embers, and light that flickers on
        everything near. `where` is its foot, `size` its height. For a camp fire, a burning house, a torch, a wall of fire (several in a row),
        fire on somebody's back or blade (give the name of the place). `behind` puts it so many studs further from the camera, wherever that
        stands: behind the person it belongs to, so that it never covers a face."""
        from .kit import mix
        p, t, T, S = self.palette(palette), self.time(at), seconds, size
        ramp = [mix(p.dark, "#000000", 0.45), p.dark, p.main, mix(p.main, p.hot, 0.55), p.hot, "#FFFFFF"]
        see = [[0, 0], [min(0.18, T * 0.25), 1], [T - min(0.3, T * 0.3), 1], [T, 0]]
        for i, (k, w, loops, dx, br, blend, z) in enumerate(((1.12, 1.0, 1.15, 0.0, 1.3, "alpha", -0.06), (0.86, 0.8, 1.45, 0.09, 0.75, "additive", 0.05), (0.62, 0.62, 1.8, -0.10, 0.7, "additive", 0.10))):
            art = self.fluid("flame", ramp, 1024, 4, 0.8, seed=seed + i % 2, steps=steps)
            H, q = S * k * 1.24, 0.31 * i
            self.add("card", t, T, _up_by(where, (dx * S, H * 0.42, 0)), "fire", asset=art, faceCamera=True, blend=blend, size=[[0, [H * w * wide * 0.8, H * 0.5], "back-out"], [min(0.3, T * 0.4), [H * w * wide, H]], [T, [H * w * wide, H * 0.9]]], spin=-lean * (1 - 0.2 * i), play=[[0, q, "linear"], [T, round(q + T * loops, 3)]],
                     brightness=br * power, opacity=see if blend == "alpha" else [[a, b * 0.8] for a, b in see], color=[[0, "#FFFFFF"], [T - min(0.4, T * 0.4), "#FFFFFF"], [T - min(0.12, T * 0.12), p.main], [T, p.dark]],  # it burns down through its own colours: white that only fades is a grey hole
                     zOffset=round(max(-20, min(4, z * S - behind)), 2), importance=8 - i, low=False if i == 2 else None)
        self.glow(t, T, _up_by(where, (0, S * 0.45, 0)), S * 2.6 * wide, p.main, 0.7 * power, 0.5, behind=S * 0.2 + behind)
        self.embers(t, T, where, round(14 + S * 1.5), (S * 0.5 * wide, 0.2, S * 0.4), max(0.08, S * 0.025), [p.hot, p.main], rise=S * 0.9)
        n = max(2, int(T * 7))
        r = stream(self.seed + seed, "fire-light")
        self.light(t, T, _up_by(where, (0, S * 0.5, 0)), 4 * power, min(60, S * 4.5), p.main, [[0, 0], *[[round(0.1 + (T - 0.3) * i / n, 3), round(power * r.uniform(2.6, 4.6), 2)] for i in range(n)], [T, 0]] if T > 0.6 else None)

    def ink_cloud(self, at, where, size=16, seconds=1.8, palette="blood", power=1.0, count=2, drift=(0, 1.0, 0), seed=5, begin=0.22) -> None:
        """A drop of ink, blood or shadow that blooms in the air as it does in water: threads, mushrooms and curls that keep unrolling. For poison,
        a curse, blood that hangs in the air, a demon that dissolves. `begin` (0..1) is how
        far it has unrolled when it appears: 0 shows the drop itself."""
        for i in range(count):
            art = self.fluid("ink", palette, 1024, 4, seconds, seed=seed + i)
            S = size * (1 - 0.18 * i)
            self.film(self.time(at) + 0.12 * i, seconds, where, art, S, angle=137 * i, brightness=1.25 * power, grow=1.45, begin=begin, front=0.6 * i, opacity=[[0, 0], [0.06 + begin, 1], [seconds * 0.7, 0.95], [seconds, 0]], move=[[0, [0, 0, 0], "ease-out"], [seconds, [round(q * (1 + 0.4 * i), 3) for q in drift]]], name="ink-cloud", importance=7 - i)

    def whirlpool(self, at, seconds, where, size=24, palette=None, power=1.0, turn=(0, 0, 0), spins=1.0, face=False, seed=6) -> None:
        """Glowing threads that are dragged round and round into a middle, simulated: the mouth of a portal, a charge under somebody's feet, the
        ground being drunk. Flat on the floor, or facing you with `face=True`, or stood up with `turn=(90, 0, 0)`."""
        T = seconds
        for i, (k, q, br) in enumerate(((1.0, 0.0, 1.6), (0.72, 0.4, 1.3))):
            art = self.fluid("swirl", palette, 1024, 4, 1.0, seed=seed + i)
            S = size * k
            self.add("card", at, T, _up_by(where, (0, 0.10 + 0.08 * i, 0)), "whirlpool", asset=art, faceCamera=face or None, rotation=list(turn) if any(turn) else None, blend="additive", size=[[0, [S * 0.2, S * 0.2], "back-out"], [min(0.45, T * 0.4), [S, S]], [T - min(0.3, T * 0.3), [S * 1.04, S * 1.04], "ease-in"], [T, [S * 0.1, S * 0.1]]],
                     spin=[[0, 90 * i, "linear"], [T, 90 * i + 150 * spins * T]], play=[[0, q, "linear"], [T, round(q + T * 0.9, 3)]], brightness=br * power, opacity=[[0, 0], [0.12, 1], [T - 0.1, 1], [T, 0]], importance=7 - i)
        self.light(at, T, _up_by(where, (0, 2, 0)), 4 * power, min(60, size * 2), self.palette(palette or self.pal).main)

    def breath(self, at, seconds, a, b, width=7, palette="ember", power=1.0, seed=7) -> None:
        """A roaring stream of simulated fire, frost, poison or shadow from `a` toward `b`: a dragon's breath, a flame thrower, a shout. It billows
        and grows thick along its way, unlike `ray`, which is a hard beam."""
        from .kit import mix
        p, t, T = self.palette(palette), self.time(at), seconds
        A, B = self._spot(a), self._spot(b)
        d = [y - x for x, y in zip(A, B)]
        L = math.sqrt(sum(q * q for q in d)) or 1.0
        d = [q / L for q in d]
        if self.style_name == "voxel":
            self._cube_jet(t, T, a, b, width, p, power)
            for q in (0.2, 0.65):
                self.light(t, T, tuple(x + y * L * q for x, y in zip(A, d)), 6 * power, min(60, L), p.main, [[0, 0], [0.12 + 0.2 * q, 6 * power], [T - 0.2, 5 * power], [T, 0]] if T > 0.6 else None)
            return self.shake(t, 0.5 * power, T)
        ramp = [mix(p.dark, "#000000", 0.55), p.dark, mix(p.main, p.dark, 0.3), p.main, mix(p.main, p.hot, 0.6), p.hot, "#FFFFFF"]
        life = 0.55  # its front is at `b` 0.28 s after `at`, as with the cubes
        for i, (k, rate, br, late) in enumerate(((1.0, 26, 1.15, 1.0), (0.62, 30, 1.5, 0.8))):
            art = self.fluid("burst", ramp if i == 0 else [p.main, mix(p.main, p.hot, 0.5), p.hot, mix(p.hot, "#FFFFFF", 0.5), "#FFFFFF", "#FFFFFF", "#FFFFFF"], 1024, 4, life, seed=seed + i, power=0.8)
            self.add("stream", t, T, a, "breath", asset=art, rate=[[0, rate * 1.3], [T, rate]], lifetimeSeconds=[life * late * 0.85, life * late], speed=[L / life * 2.2, L / life * 2.6], rotation=_facing(d), spreadDegrees=[7, 7], drag=2.6, acceleration=[0, L * 0.12, 0], size=[[0, width * 0.22 * k], [0.35, width * 0.95 * k], [1, width * 1.9 * k]], rotationDegrees=[-180, 180], rotationSpeed=[-70, 70],
                     opacity=1, color="#FFFFFF", brightness=br * power, lightEmission=0.15 + 0.4 * i, lightInfluence=0, zOffset=round(i - width * 0.3, 2), space="world", importance=9 - i)  # behind whoever it hits: they are seen in it
        self.add("stream", t, T, a, "breath-sparks", asset=self.streak_art, rate=80, lifetimeSeconds=[0.4, 0.9], speed=[L, L * 2.6], rotation=_facing(d), spreadDegrees=[13, 13], drag=1.2, acceleration=[0, -8, 0], size=[[0, width * 0.03], [0.3, width * 0.05], [1, 0]], squash=1.8, orientation="VelocityParallel", color=[[0, "#FFFFFF"], [0.4, p.hot], [1, p.main]], opacity=[[0, 1], [0.7, 0.8], [1, 0]], brightness=3 * power, lightEmission=1, lightInfluence=0,
                 importance=5, low=False)
        for q in (0.2, 0.65):
            self.light(t, T, tuple(x + y * L * q for x, y in zip(A, d)), 6 * power, min(60, L), p.main, [[0, 0], [0.12 + 0.2 * q, 6 * power], [T - 0.2, 5 * power], [T, 0]] if T > 0.6 else None)
        self.shake(t, 0.5 * power, T)

    # ==== tears, ribbons, roots =======================================================================================
    def _tear(self, tall: float, eye: float, seed: int, lying: int = 0) -> dict:
        """Three meshes that share one jagged outline, one stud wide and `tall` studs high: what you see through it, the middle of that for an eye, the edge."""
        import numpy as np

        from .sculpt import Model
        r, n = stream(seed, "tear"), 41
        y = np.linspace(-1, 1, n)
        def side():
            jag = np.interp(np.arange(n), np.arange(0, n, 2), r.choice([-1, -0.6, 0.2, 1.0], (n + 1) // 2)) * 0.13 + r.uniform(-1, 1, n) * 0.05
            return np.maximum(0.5 * (1 - np.abs(y) ** 1.7) ** 0.85 * (1 + jag * 2.2), 0.0) + np.where(np.abs(y) > 0.999, 0, 0.004)
        a, b, lean = side(), side(), np.interp(y, [-1, -0.4, 0.1, 0.5, 1], r.uniform(-0.10, 0.10, 5))
        c = np.linspace(-1, 1, 9)
        def lens(keep, across, up):
            X = np.stack([np.where(c < 0, c * q[0], c * q[1]) + q[2] for q in zip(a[keep], b[keep], lean[keep])])
            Y, Z = np.repeat(y[keep][:, None] * tall / 2, 9, 1), -0.10 * (1 - c[None] ** 2) * np.minimum(1, (a + b)[keep])[:, None]
            m = Model(seed)
            uv = (0.5 + X / across, 0.5 - Y / up) if not (lying and keep is not whole) else (0.5 - lying * Y / up, 0.5 - lying * X / across)  # the slit of an eye stands across a tear that lies
            m.sheet(np.stack([X, Y, Z], 2), np.stack(uv, 2))
            return m
        whole = np.ones(n, bool)
        out = np.concatenate([np.stack([b + lean, y * tall / 2], 1), np.stack([lean - a, y * tall / 2], 1)[::-1][1:]])
        out = np.concatenate([out, out[:1]])
        way = np.gradient(out, axis=0)
        way = np.stack([way[:, 1], -way[:, 0]], 1) / np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]
        far = 0.30 * (1 - 0.55 * np.abs(out[:, 1]) / (tall / 2)) + 0.03
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
        u /= u[-1]
        def edge(k):
            rows = np.stack([np.concatenate([out + way * (far * k * q)[:, None] - way * 0.012, np.full((len(out), 1), 0.02 + 0.06 * q)], 1) for q in np.linspace(0, 1, 5)], 1)
            return Model(seed).sheet(rows, np.stack(np.meshgrid(u, np.linspace(1, 0, 5), indexing="ij"), 2))
        key = f"{round(tall * 100)}-{seed}"
        return {"hole": self.sculpt(f"tear-{key}", lens(whole, max(1.0, tall), max(1.0, tall))), "eye": self.sculpt(f"tear-eye-{key}-{round(eye * 100)}{'-lying' * abs(lying)}", lens(np.abs(y) * tall / 2 <= eye / 2, eye, eye)), "rim": self.sculpt(f"tear-rim-{key}", edge(1.0)), "torn": self.sculpt(f"tear-torn-{key}", edge(2.6)), "line": out}

    def sun(self, at, seconds, where, size=24, palette="ember", power=1.0, split=None, angle=0.0, behind=0.0, falls=None) -> None:
        """A boiling sun that hangs in the air: hot cells that tear open and close, tongues of fire all round it, light on everything near. `size` is its width with its flames, or keys
        [(seconds from `at`, width, ease)] for one that is fed and grows with every blow. `split` = the moment one cut goes through it at `angle`: its halves slide apart, and it dies.
        `falls` = the height of the ground, for halves that drop out of the sky, land left and right and go on burning there, half sunk, until `seconds` are over: an ending one remembers.
        For fire gods, a charged fireball as big as a house, a star that is held in a hand, and in "frost", "violet" or "void" for a moon, a curse or a dead star."""
        from .kit import mix
        p, t, T = self.palette(palette), self.time(at), seconds
        keys = [[0, 0.1 * size, "back-out"], [min(0.35, T * 0.4), size], [T, size * 1.05]] if isinstance(size, (int, float)) else [list(k) for k in size]
        big = max(k[1] for k in keys)
        ramp = [mix(p.dark, "#000000", 0.45), p.dark, p.main, mix(p.main, p.hot, 0.45), p.hot, "#FFFFFF"]
        lit = T if falls is None or split is None else self.time(split) - t + 0.3  # what falls takes its light along
        self.glow(t, lit, where, 1, p.main, 0.9 * power, 0.75, [[min(k[0], lit), [k[1] * 1.7] * 2, *k[2:3]] for i, k in enumerate(keys) if not i or keys[i - 1][0] < lit - 0.01], behind=2 + behind)
        self.light(t, T, where, 1, min(60, big * 2.4), mix(p.main, p.hot, 0.4), [[k[0], round(9 * power * k[1] / big, 2), *k[2:3]] for k in keys])
        cut = None if split is None else self.time(split) - t
        if cut is None or cut > 0.05:
            stop = T if cut is None else cut
            whole = [k for k in keys if k[0] < stop - 0.01]
            whole.append([stop, whole[-1][1] if cut is not None else keys[-1][1]])
            self.film(t, stop, where, self.flipbook("sun-ball", 1024, 4, 1.4, ramp, loop=True), big, brightness=1.05 * power, loops=max(1.0, stop / 1.4), front=-behind, name="sun")
            self.layers[-1]["size"] = [[round(k[0], 3), [round(k[1], 3)] * 2, *k[2:3]] for k in whole]
            self.layers[-1]["opacity"] = [[0, 0], [min(0.06, stop * 0.3), 1], [stop, 1]] if cut is not None else [[0, 0], [0.06, 1], [T - min(0.25, T * 0.2), 1], [T, 0]]
        if cut is not None:
            left, S, a = T - cut, whole[-1][1], math.radians(angle)
            n = (-math.sin(a), math.cos(a))
            for part in (1, -1):
                half = self.flipbook("sun-ball", 1024, 4, 1.4, ramp, loop=True, part=float(part))
                if falls is not None and left > 1.0:
                    x0, y0, z0 = self._spot(where)
                    side, land = math.copysign(1.0, n[0] * part or part), min(1.05, left * 0.45)
                    end = (side * S * 0.56, falls + S * 0.10 - y0, S * 0.05)
                    self.film(t + cut, left, where, half, S, angle, brightness=1.15 * power, loops=max(1.0, left / 1.4), front=-behind, name="sun-half", opacity=[[0, 1], [left - 0.3, 1], [left, 0]],
                              move=[[0, (0, 0, 0), "expo-out"], [min(0.30, land * 0.4), tuple(round(q * S * 0.12 * part, 3) for q in (*n, 0)), "ease-in"], [land, tuple(round(q, 3) for q in end), "ease-out"], [land + 0.12, (round(end[0], 3), round(end[1] + S * 0.025, 3), round(end[2], 3)), "ease-in"], [land + 0.24, tuple(round(q, 3) for q in end)]])
                    self.layers[-1]["spin"] = [[0, round(angle, 2)], [min(0.30, land * 0.4), round(angle, 2), "ease-in"], [land, round(angle - side * 28, 2)], [left, round(angle - side * 30, 2)]]
                    self.layers[-1]["size"] = [[0, [S, S]], [land, [S * 0.86] * 2], [left, [S * 0.80] * 2]]
                    foot = (round(x0 + end[0], 3), falls, round(z0 + end[2] + S * 0.12, 3))
                    self.shake(t + cut + land, 1.1 * power, 0.5)
                    self.dust(t + cut + land, foot, S * 0.25, 10, (S * 0.3, S * 1.0), 1.2)
                    self.embers(t + cut + land, max(0.4, left - land - 0.1), foot, 40, (S * 0.6, 1, S * 0.3), 0.36, [p.hot, p.main])
                    self.light(t + cut + land, max(0.3, left - land), (foot[0], falls + S * 0.2, foot[2] + 4), 7 * power, 60, p.main)
                    continue
                self.film(t + cut, left, where, half, S, angle, brightness=1.35 * power, loops=max(1.0, left / 1.4), front=-behind, grow=1.0, name="sun-half",
                          opacity=[[0, 1], [left * 0.6, 1], [left, 0]], move=[[0, (0, 0, 0), "expo-out"], [min(0.35, left * 0.5), tuple(round(q * S * 0.13 * part, 3) for q in (*n, 0))], [left, tuple(round(q * S * 0.24 * part - (S * 0.05 if i == 1 else 0), 3) for i, q in enumerate((*n, 0)))]])

    def rift(self, at, seconds, where, size=50, wide=0.42, angle=0.0, turn=(0, 0, 0), inside="eye", palette=None, deep=None, power=1.0, open=0.55, close=0.35, look=((0.45, 0.10, 0.05), (0.62, -0.12, 0.0), (0.8, 0.0, -0.04)), seed=1, gaze=1.28) -> None:
        """The sky (or a wall, or the air in front of somebody) tears open: a white line cracks through it, the wound gapes with a jerk, its edge
        burns, and behind it is another place with depth: `inside` = "eye" (something looks out and looks around), "nebula", "void" or "fire".
        Lightning crawls on the edge, dust and light are dragged in, and it slams shut to a line and a star. `size` = its height in studs, `wide`
        its width as a share of that, `angle` leans it on the screen (90 = lying), `turn` faces it. For a sky: size 90 and more, high up, with
        `angle` 70 to 110. `look` moves the eye: [(share of the time, right, up)]. `gaze` = how big the
        eye is in the wound: 1.28 = the whole round iris is seen, 2 = so big that the edges of the wound close over it like lids."""
        from .kit import join, mix
        if inside not in ("eye", "nebula", "void", "fire"):
            raise ValueError('rift(inside=...) is "eye", "nebula", "void" or "fire".')
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        q = self.palette(deep) if deep is not None else p
        W, tall = size * wide, 1 / wide
        lying = 0 if abs(math.sin(math.radians(angle))) < 0.7 else int(math.copysign(1, math.sin(math.radians(angle))))
        made = self._tear(round(tall, 2), round(min(tall * 0.92, gaze), 2), self.seed % 7 + seed, lying)
        c, crack = T - close, open * 0.45
        def gape(k=1.0, thin=0.012):
            v = lambda x, h: [round(W * x * k, 3), round(W * h, 3), round(W, 3)]
            return join([[0, v(thin, 0.02), "expo-out"], [crack, v(thin * 2, 1.0), "expo-out"], [open, v(1.16, 1.03), "ease-in-out"], [open + 0.16, v(0.95, 1.0), "ease-in-out"], [open + 0.34, v(1.02, 1.0)]],
                        [[(open + c) / 2, v(1.07, 1.01)], [c, v(1.0, 1.0), "ease-in"], [c + close * 0.35, v(1.12, 1.01), "ease-in"], [T - 0.05, v(0.02, 1.0), "ease-in"], [T, v(0.004, 0.5)]])
        seen = [[0, 1], [T - 0.03, 1], [T, 0]]
        spin = {"rotation": [turn[0], turn[1], turn[2] + angle]}
        R = _turned(spin["rotation"])
        at_ = lambda x, y, z=0.0: _up_by(where, tuple(sum(R[i][j] * v for j, v in enumerate((x, y, z))) for i in range(3)))
        self.glow(t + crack, T - crack, at_(0, 0, -2), size * 1.5, q.main, 1.0 * power, 0.55, [[0, [W * 0.6, size * 0.7]], [open - crack, [W * 4.4, size * 1.7]], [T - crack - close, [W * 4.2, size * 1.6]], [T - crack, [W * 0.4, size]]], behind=min(18, size * 0.2))
        self.add("shape", t, T, where, "rift-dark", asset=made["hole"], material="Neon", color=mix(q.dark, "#000000", 0.88), brightness=0.02, size=gape(), opacity=seen, importance=10, **spin)
        sky = list(self.palette("ember" if inside == "fire" else q).ramp)
        for i, (stars, gulf, slide, br, zoom) in enumerate(((1.0, 0.75, (0.030, 0.012), 1.0, 1.0), (0.5, 1.25, (-0.055, 0.034), 0.8, 1.0))):
            if inside == "void" and i:
                break
            art = self.paint("rift-deep", 1024, sky, seed=seed + 3 + i, stars=stars, gulf=gulf + (0.9 if inside == "void" else 0.35 if inside == "eye" else 0))
            fast = 3.0 if inside == "fire" else 1.0
            self.add("shape", t, T, at_(0, 0, 0.10 + 0.10 * i), "rift-deep", asset=made["hole"], skin=art, blend="additive", material="Neon", color="#FFFFFF", size=gape(), scroll=[[0, [0.31 * i, 0], "linear"], [T, [round(0.31 * i + slide[0] * T * fast, 4), round(slide[1] * T * fast * (2 if inside == "fire" else 1), 4)]]],
                     brightness=[[0, 5 * br * power], [open, 1.5 * br * power], [c, 1.2 * br * power], [T, 5 * br * power]], opacity=seen, importance=9 - 2 * i, **spin)
        if inside == "eye":
            art = self.paint("rift-eye", 1024, list(q.ramp), seed=seed, slit=0.13, heat=0.70)
            ways = [[0, [0, 0.16], "expo-out"], [round(open + 0.1, 3), [0, 0], "smooth"]]
            for x, right, up in look:
                z = open + 0.15 + (c - open - 0.15) * x
                ways += [[round(max(ways[-1][0] + 0.02, z - 0.10), 3), list(ways[-1][1]), "expo-out"], [round(max(ways[-1][0] + 0.12, z), 3), [-right, up], "smooth"]]
            self.add("shape", t + crack, T - crack, at_(0, 0, 0.32), "rift-eye", asset=made["eye"], skin=art, blend="alpha", material="Neon", color="#FFFFFF", size=[[max(0, round(k[0] - crack, 4)), *k[1:]] for k in gape() if k[0] >= crack], scroll=[[max(0, round(k[0] - crack, 3)), *k[1:]] for k in ways if k[0] >= crack] or None, brightness=[[0, 0.3], [open - crack, 1.1 * power], [T - crack, 1.3 * power]], opacity=[[0, 0], [0.15, 1], [T - crack - 0.05, 1], [T - crack, 0]], importance=10, **spin)
        rim, torn = self.paint("tear-rim", 1024, list(p.ramp), seed=seed), self.paint("tear-rim", 1024, [mix(p.dark, "#000000", 0.7), p.dark, p.main, p.hot], seed=seed + 5, hooks=13, heat=0.72)
        for i, (part, art, br, slide, low) in enumerate((("rim", rim, 2.4, 0.045, None), ("torn", torn, 1.5, -0.03, False))):
            self.add("shape", t, T, at_(0, 0, 0.5 - 0.6 * i), "rift-edge", asset=made[part], skin=art, blend="additive", material="Neon", color="#FFFFFF", size=gape(1.0, 0.05), scroll=[[0, [0.3 * i, 0], "linear"], [T, [round(0.3 * i + slide * T, 3), 0]]], brightness=[[0, 8 * power], [open, br * 1.5 * power], [open + 0.4, br * power], [c, br * power], [T, 8 * power]], opacity=seen, importance=9 - 3 * i, low=low, **spin)
        r = stream(self.seed, "rift", str(t))
        k = size / 50
        for i in range(3):  # the line that cracks through first, and what is left of it at the end
            a, b = at_(r.uniform(-0.4, 0.4) * k, -size * 0.5, 0.6), at_(0, size * 0.5, 0.6)
            to = [round(y - x, 3) for x, y in zip(self._spot(a), self._spot(b))]
            for t1, d, show in ((t, open, [[0, 0, "expo-out"], [crack, 1]]), (t + T - 0.10, 0.24, 1)):
                self.add("bolt", t1, d, a, "rift-crack", to=to, segments=26, roughness=0.10, bow=0.02 * (i - 1), branches=3, branchLength=0.22, branchDepth=1, variants=6, restrikeRate=18 - 3 * i, width=[[0, 0.7 * k * (1 - 0.25 * i)], [d, 0.12 * k]], haloWidth=7, haloOpacity=0.6, color="#FFFFFF", haloColor=p.main if i < 2 else p.accent, reveal=show, opacity=[[0, 1], [d * 0.8, 1], [d, 0]], importance=8 - i, low=None if i == 0 else False)
        n = len(made["line"])
        for i in range(6):  # and lightning that keeps crawling along the wound
            j = int(r.integers(0, n - 1))
            m = (j + int(r.integers(5, 11))) % n
            A, B = (made["line"][q_] * W for q_ in (j, m))
            a, b = at_(*A, 0.8), at_(*B, 0.8)
            self.add("bolt", t + open, max(0.1, c - open), a, "rift-bolts", to=[round(y - x, 3) for x, y in zip(self._spot(a), self._spot(b))], segments=16, roughness=0.3, bow=float(round(r.uniform(-0.3, 0.3), 2)), branches=2, branchLength=0.3, branchDepth=1, variants=8, restrikeRate=9 + i, width=round(0.20 * k * r.uniform(0.7, 1.3), 3), haloWidth=6, haloOpacity=0.5, color="#FFFFFF", haloColor=p.main if i % 2 else p.accent, opacity=_blinks(c - open, 9, 0.0, seed + i), importance=5, low=None if i < 2 else False)
        for d, big in ((open * 0.9, 1.0),):
            self.rays(t + d, where, 46, 0.35 * size, (size * 1.6, size * 4.5), (0.14, 0.36), p.hot, 3 * power)
            self.sparks(t + d, where, 70, (size * 0.6, size * 2.6), (0.3, 0.9), max(0.14, 0.010 * size), [p.hot, "#FFFFFF", p.main], 8)
        self.pull(t + open, max(0.2, c - open), where, size * 0.95, 60 * power, p.hot, max(0.2, size * 0.012))
        for y in (-0.3, 0.3):
            self.light(t, T, at_(0, y * size, 5), 6 * power, 60, q.main, [[0, 0], [crack, 3 * power], [open, 9 * power], [c, 5 * power], [T - 0.04, 10 * power], [T, 0]])
        self.star(t + T - 0.06, where, size * 0.9, 0.45, p, spin=angle)
        self.ring(t + T - 0.04, where, size * 1.5, 0.5, p, flat=False)
        self.shake(t + crack, 1.0 * power, 0.6)
        self.shake(t + T - 0.1, 0.9 * power, 0.4)

    def light_ribbons(self, at, seconds, where, radius=6, count=7, height=None, turns=1.6, palette=None, colors=None, width=1.3, power=1.0, tail=0.9, into=0.0, seed=1) -> None:
        """Silk-fine ribbons of light that wind round somebody or something on tilted paths of their own, each with threads and beads of light running
        in it: a power that gathers, a soul, a blessing, the breath before a blow. `height` = how far up they travel (a body: 7), `into` = 0..1 how
        far they are drawn into the middle at the end, `tail` = seconds of ribbon behind each head."""
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        r, high = stream(self.seed + seed, "ribbons"), radius * 1.1 if height is None else height
        tones = list(colors) if colors else [None, p.accent, None]
        n = max(10, min(40, round(T * turns * 14)))
        b = self._where(where)
        o = b.get("offset", [0, 0, 0])
        home = b["binding"] if any(q["id"] == b["binding"] for q in self.bindings) else "root"
        for i in range(count):
            art = self.paint("light-ribbon", 512, list(p.ramp), seed=seed + i % 3, threads=5 + i % 3)
            late = 0.35 * T * 0.3 * i / max(1, count - 1)
            d = T - late - 0.02
            tilt, yaw, first = r.uniform(0.45, 1.0) * (-1) ** i, r.uniform(0, 6.28), r.uniform(0, 6.28)
            way, k, base = (1 if i % 3 else -1), r.uniform(0.65, 1.25), r.uniform(0, 1)
            keys = []
            for j in range(n + 1):
                q = j / n
                a = first + way * turns * 6.283 * (q ** 1.12) * (1.15 - 0.3 * k)
                R = radius * k * (0.55 + 0.45 * math.sin(math.pi * min(1, q * 1.4 + 0.15))) * (1 - into * q ** 3) * (1 + 0.12 * math.sin(a * 1.3 + first))
                x, z = math.cos(a) * R, math.sin(a) * R
                y = high * (0.20 + 0.35 * base + 0.45 * q) + math.sin(a + yaw) * R * tilt * 0.75
                keys.append((round(q * d, 4), (round(o[0] + x, 3), round(o[1] + max(0.2 - o[1] if b["binding"] == "root" else -99, y), 3), round(o[2] + z, 3)), "linear"))
            head = self.point(self._name("ribbon"), (0, 0, 0), parent=home)
            self.move(head, t + late, keys)
            w = width * (0.7 + 0.8 * r.random())
            life = round(max(0.12, min(tail * (0.8 + 0.5 * r.random()), self.seconds - 0.05 - t - T)), 3)
            self.add("river", t + late, d, head, "ribbon", asset=art, width=[[0, 0], [min(0.25, d * 0.3), round(w, 3)], [d, round(w * 0.5, 3)]], lifeSeconds=life, widthScale=[[0, 0.35], [0.18, 1], [1, 0.1]], opacity=[[0, 1], [0.7, 0.9], [1, 0]], tile=round(max(4, radius * 2.2), 2), flow=round(radius * 2, 2), pieces=24, brightness=3.2 * power, blend="additive", color=[[0, tones[i % len(tones)] or "#FFFFFF"], [1, tones[i % len(tones)] or "#FFFFFF"]], importance=8 - i % 4,
                     low=None if i < 3 else False)
        self.motes(t, T, where, 24, (radius * 1.6, max(2, high), radius * 1.6), 3, (0.6, 1.3), max(0.10, radius * 0.03), [p.hot, "#FFFFFF", p.main])
        self.light(t, T, where, 4 * power, min(60, radius * 5), p.main)

    def roots(self, at, seconds, where, radius=16, height=14, count=15, palette=None, power=1.0, thick=1.0, grow=0.5, curl=1.0, reach=None, seed=1) -> None:
        """The ground splits and black thorned roots with burning edges burst out of it, bend over somebody and stay there: living wood, tentacles, veins of
        a curse, a cage. `radius` = how far out they break through, `height` how high they stand, `curl` how much they bend back in (negative =
        outward), `reach` = a place they all bend to, such as a victim that they hold."""
        from .kit import _up as up
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        r, C = stream(self.seed + seed, "roots"), self._spot(where)
        arts = [self.paint("thorn-root", 1024, self._bark(p), seed=seed + i) for i in range(2)]
        aim = self._spot(reach) if reach is not None else None
        for i in range(count):
            a = 6.283 * (i + r.uniform(-0.3, 0.3)) / count
            k, late = r.uniform(0.6, 1.15), 0.16 * r.random() + 0.05 * (i % 3)
            foot = (C[0] + math.cos(a) * radius * r.uniform(0.75, 1.1), C[1] - 0.4, C[2] + math.sin(a) * radius * r.uniform(0.75, 1.1))
            tip = aim if aim and i % 4 != 3 else (C[0] + math.cos(a) * radius * (1 - 0.75 * curl * k), C[1] + height * k, C[2] + math.sin(a) * radius * (1 - 0.75 * curl * k))
            tip = tuple(q + r.uniform(-1, 1) * (0.6 if aim else 1.4) for q in tip)
            to = [round(y - x, 3) for x, y in zip(foot, tip)]
            long, w = math.dist(foot, tip), round(1.9 * thick * (height / 14) ** 0.5 * k * (1.25, 0.7, 0.42)[i % 3], 3)
            d = T - late
            grown = [[0, 0, "back-out"], [min(grow * k, d * 0.45), 1], [d - 0.35, 1, "ease-in"], [d, 0]]
            self.add("strand", t + late, d, foot, "root", to=to, asset=arts[i % 2], width=w, taper=[1.25, 0.10], tile=round(w * 7, 2), sag=round(-long * r.uniform(0.22, 0.42) * (1 if curl >= 0 else -0.6), 3), bow=round(long * r.uniform(-0.16, 0.16), 3), sway=round(long * 0.012, 3), swayRate=1.1, reveal=grown, pieces=14, brightness=1.25 * power, blend="alpha", importance=9 - i % 4, low=None if i % 2 == 0 else {"pieces": 8})
            if i % 3 == 0:
                thread = self.paint("light-ribbon", 512, list(p.ramp), seed=seed + i % 3)
                self.add("strand", t + late + 0.1, d - 0.1, foot, "root-light", to=to, asset=thread, width=round(w * 1.1, 3), taper=[1.1, 0.2], tile=round(w * 9, 2), flow=round(long * 0.9, 2), sag=self.layers[-1]["sag"], bow=self.layers[-1]["bow"], reveal=grown[:1] + [[max(0.02, q[0] - 0.1), *q[1:]] for q in grown[1:]], pieces=14, brightness=1.1 * power, blend="additive", importance=5, zOffset=0.3, low=False)
            self.dust(t + late, (foot[0], C[1] + 0.4, foot[2]), 3.5 + 0.12 * radius, 4, (5, 14), 0.8)
            self.sparks(t + late, (foot[0], C[1] + 0.4, foot[2]), 6, (10, 34), (0.3, 0.8), 0.16, [p.hot, "#FFFFFF"], 40, spread=(50, 50), direction=(0, 1, 0))
        self.debris(t + 0.04, up(C, 0.5), round(16 + radius * 0.8), (0.25, 1.5), (18, 46), 0.9, radius=radius, colors=p.rock)
        self.veins(t, T, C, radius * 3.2, p, 1.1 * power, accent=False, grow=0.3)
        self.light(t, T, up(C, height * 0.4), 5 * power, min(60, radius * 3), p.main)
        self.embers(t, T, C, 30, (radius * 2, 1, radius * 2), 0.22, [p.hot, p.main], rise=6)
        self.shake(t, 0.9 * power, 0.6)

    def dissolve(self, at, who="caster", seconds=1.8, way="up", palette=None, count=1300, into=None, power=1.0) -> None:
        """Somebody comes apart into glowing flecks: a body of light stands for a blink where they are, then trickles away. `way` = "up", "burst", or give
        `into` a shape of a swarm ("sword", "dragon", "words:GONE") they turn into. A `victim` is gone from then on; in the game,
        hide your real character at that moment. The other way round is `assemble`."""
        from . import points
        for a in self.actors:
            if a["binding"] == who:
                a["visible"][1] = min(a["visible"][1], self.time(at) + 0.10)
        end = into or ("burst" if way == "burst" else points.dust(9.0, -7.0))
        self.swarm(at, seconds, who, [(0, f"body:{who}", {"seconds": 0.02}), (min(0.16, seconds * 0.12), end, {"seconds": round(seconds * (0.5 if way == "burst" else 0.62), 3), "stagger": 0.1 if way == "burst" else 0.65, "order": "rise" if way != "burst" else "random", "stir": 3.0})], count, palette, (0.05, 0.20), 1.3 * power, appear=0.02, vanish=0.5, name="dissolve")
        self.glow(at, min(0.5, seconds), who, 12, self.palette(palette or self.pal).main, 1.6 * power, 0.7)

    def assemble(self, at, who="caster", seconds=1.4, start="galaxy", palette=None, count=1300, power=1.0) -> None:
        """Somebody forms out of light: flecks fly in from a shape (`start`: "galaxy", "ring", "funnel", "dust", "burst" ...), wind up into the body and flare.
        A `victim` is not there before; in the game, show your real character when it ends. The caster is there all along and only charges."""
        t, p = self.time(at), self.palette(palette or self.pal)
        for a in self.actors:
            if a["binding"] == who:
                a["visible"][0] = max(a["visible"][0], t + seconds - 0.05)
        self.swarm(t, seconds + 0.35, who, [(0, start, {"seconds": 0.02}), (0.05, f"body:{who}", {"seconds": round(seconds * 0.8, 3), "stagger": 0.6, "order": "rise", "bundle": 0.5, "ropes": 5, "turns": 1.2, "coil": 2.5})], count, p, (0.05, 0.20), 1.4 * power, appear=0.15, vanish=0.3, name="assemble")
        self.star(t + seconds, who, 11, 0.24, p, power=1.4)  # small and short: their face is the news
        self.ring(t + seconds, (who, (0, 0.2 if who == "caster" else -2.8, 0)), 26, 0.45, p)

    # ==== ink =========================================================================================================
    @staticmethod
    def _inked(p) -> list:
        """Black that stays black, then the palette: what a brush loaded with ink and light leaves."""
        from .kit import mix
        return ["#000000", mix(p.dark, "#000000", 0.25), p.main, mix(p.main, p.hot, 0.6), "#FFFFFF"]

    def ink_slash(self, at, where, size=30, angle=0.0, seconds=0.55, palette=None, power=1.0, flip=False, bend=0.62, thick=0.24, shards=True, front=2.0, turn=None, torn=None) -> None:
        """A sword cut as an animator inks it: a white-hot crescent with a coloured rim races along its arc over black strokes that run dry, throws
        black splinters and drops, and is eaten away from behind. `angle` turns it on the screen (0 = an arch, 90 = upright, 180 = a bowl), `flip`
        lets it run the other way, `turn` lays it in the scene instead of facing the camera. Lay two or three over each other at odd angles.
        `torn` = the cut is made of something that burns or sprays, and tears tongues out behind it: 1 = pointed like fire, 0 = round like blood."""
        p, t, S = self.palette(palette or self.pal), self.time(at), size
        r = stream(self.seed, "ink-slash", str(len(self.layers)))
        self._hurts(t, where, S * 0.55, 0.7 * power)
        n = int(r.integers(1, 3))
        art = self.flipbook("ink-slash", 1024, 4, seconds, self._inked(p), seed=n, bend=bend, thick=thick, flip=int(flip)) if torn is None else self.flipbook("torn-slash", 2048 if S > 26 else 1024, 4, seconds, self._inked(p), seed=n, bend=bend, thick=thick, flip=int(flip), sharp=torn)
        a, w = math.radians(angle), -1 if flip else 1
        k = S * (0.20 if torn is None else 0.12)
        seat = _up_by(where, (math.sin(a) * k, -math.cos(a) * k, 0)) if turn is None else where  # the painted arc lies above the middle of its picture; the cut goes through the place you named
        self.add("card", t, seconds, seat, "ink-slash", asset=art, faceCamera=True if turn is None else None, rotation=list(turn) if turn is not None else None, blend="alpha", size=[[0, [S * 0.94, S * 0.94], "expo-out"], [seconds, [S * 1.12, S * 1.12]]], spin=[[0, angle - 9 * w, "expo-out"], [seconds * 0.4, angle], [seconds, angle + 3]],
                 brightness=[[0, 2.6 * power], [seconds * 0.35, 1.5 * power], [seconds, 1.0]], opacity=1, zOffset=front, importance=9, flash=True)
        mid = where
        self.glow(t, seconds * 0.7, mid, S * 1.0, p.main, 0.8 * power, 0.5, [[0, [S * 0.7, S * 0.7]], [0.06, [S * 1.35, S * 1.35]], [seconds * 0.7, [S * 1.1, S * 1.1]]], behind=3)
        self.light(t, seconds, mid, 8 * power, min(60, S * 2), p.main)
        if shards:
            leaf = self.paint("ink-leaf", 256, self._inked(p))
            for n, big, fast in ((int(10 * power) + 4, 0.085, 1.5), (int(16 * power) + 6, 0.040, 2.6)):
                self.add("burst", t + 0.03, None, mid, "ink-splinters", asset=leaf, count=n, lifetimeSeconds=[seconds * 0.5, seconds * 1.1], speed=[S * fast * 0.4, S * fast], spreadDegrees=[180, 180], drag=4.5, acceleration=[0, -S * 0.5, 0], size=[[0, S * big * 0.7], [0.2, S * big], [1, 0]], squash=0.9, orientation="VelocityParallel", rotationDegrees=[0, 0],
                         opacity=[[0, 1], [0.8, 1], [1, 0]], color="#FFFFFF", brightness=1.6, lightEmission=0, lightInfluence=0, emitter={"shape": "Sphere", "size": [S * 0.6, S * 0.35, S * 0.3]}, zOffset=1, importance=6)
            self.sparks(t, mid, int(26 * power) + 8, (S * 1.2, S * 3.6), (0.18, 0.5), max(0.12, S * 0.012), [p.hot, "#FFFFFF", p.main], S * 0.8)

    def slash_storm(self, at, seconds, where, size=30, count=9, palette=None, power=1.0, spread=0.35, end=True, seed=1) -> None:
        """Cut after cut on somebody, faster and faster: ink slashes at every angle that cross through one middle, each with its own small shake, and
        at the end one great cut with a drawn impact frame."""
        r, t = stream(self.seed + seed, "slash-storm"), self.time(at)
        side, last = 1, seconds * (0.82 if end else 1.0)
        for i in range(count):
            q = i / max(1, count - 1)
            d = last * (1 - (1 - q) ** 1.35) if count > 1 else 0.0
            k = 0.72 + 0.45 * r.random()
            spot = _up_by(where, (r.uniform(-1, 1) * size * spread * 0.5, r.uniform(-1, 1) * size * spread * 0.4, r.uniform(-1, 1) * 2))
            side = -side
            self.ink_slash(t + d, spot, size * k, r.uniform(-65, 65) + (180 if side > 0 else 0), 0.42, palette, 0.7 * power, shards=i % 2 == 0, bend=round(r.uniform(0.35, 0.8), 1), thick=0.20)
            self.shake(t + d, 0.35 * power, 0.2)
        if end:
            z = t + seconds * 0.9
            self.ink_frame(z, where, 0.13, palette=palette)
            self.ink_slash(z + 0.05, where, size * 1.55, r.uniform(-30, 30), 0.7, palette, 1.4 * power, bend=0.4)
            self.shake(z, 1.2 * power, 0.5)
            self.punch(z, 0.7 * power, 0.25)

    def screen_cut(self, at, where, seconds=0.5, angle=82.0, width=0.30, palette=None, power=1.0, behind=0.0) -> None:
        """The whole picture is cut: a band of colour with a white heart tears across the screen from edge to edge through `where`, burns and closes
        to a hair. `width` is its share of the picture's height. `behind` (studs) stands it up behind the people instead, so that they are dark
        shapes in front of it. Save it for the one blow that decides."""
        p, t = self.palette(palette or self.pal), self.time(at)
        art = self.flipbook("cut-band", 1024, 4, seconds, self._inked(p), seed=2, wide=0.22, bow=0.42, stretch=2.4)
        self._hurts(t, where, 14, 1.3 * power)
        lid = self.add("card", t, seconds, where, "screen-cut", asset=art, faceCamera=True, blend="alpha", size=[[0, [4, 2.8], "expo-out"], [0.07, [7.6, 2.8]], [seconds, [8.0, 2.8]]], spin=angle, brightness=[[0, 3.0 * power], [seconds, 1.4 * power]], opacity=1, zOffset=-min(20, behind) if behind else None, importance=10, flash=True)
        self._in_view(lid, where, t, width / 0.62, None if behind else 0.2)
        self.light(t, seconds, where, 14 * power, 60, p.main)
        self.shake(t, 1.1 * power, 0.45)
        self.punch(t, 0.7 * power, 0.22)

    def ink_frame(self, at, where, seconds=0.13, style="burst", palette=None, behind=7.0, floor=0.0, hold=True, deep=None) -> None:
        """Drawn impact frames: for a few frames the world is gone and there is only ink. "burst" = black lines on white that run at the blow, then
        the same turned inside out; "swirl" = hard bands going down a drain. `where` is the blow: the people in front of it stand there as cut-out
        shapes, and the ink runs on over the ground (`floor` = its height, None = there is none). `deep` = the sheet stands that many times as far
        away as the blow (2.5), for somebody who runs on behind it. Every frame is drawn anew, so it buzzes. One or
        two in a whole film, on the hits that matter."""
        p, t, T = self.palette(palette or self.pal), self.time(at), seconds
        ink = ["#050506", "#050506", p.main, "#F4F2EE", "#FFFFFF"]
        if style == "swirl":
            arts = [self.flipbook("ink-swirl", 1024, 2, T, ink, seed=3)]
        elif style == "burst":
            arts = [self.flipbook("ink-burst", 1024, 2, T / 2, ink, seed=q, flip=q, hole=0.13) for q in (0, 1)]
        else:
            raise ValueError("ink_frame knows the styles 'burst' and 'swirl'.")
        L, foot = T / len(arts), self._spot(where)
        for i, a in enumerate(arts):
            look = dict(asset=a, blend="alpha", spin=17 * i, brightness=1.25, opacity=1, importance=10, flash=True, size=[[0, [1, 1], "linear"], [L, [1.07, 1.07]]])
            self._in_view(self.add("card", t + L * i, L, where, "ink-frame", faceCamera=True, zOffset=0 if deep else -min(20, behind), **look), where, t, 2.4, deep)
            if floor is not None:
                self._in_view(self.add("card", t + L * i, L, (foot[0], floor + 0.08, foot[2]), "ink-ground", **look), where, t, 3.4)
        self.add("post", t, T, None, "ink-look", saturation=[[0, -0.35], [T, -0.35]], contrast=[[0, 0.5], [T, 0.5]], flash=True, importance=7)
        if hold:
            self.shake(t, 0.6, T + 0.15)

    def _in_view(self, lid, where, t, share, near=None) -> None:
        """Remember a layer whose size counts in heights of the picture: how far the camera is gets known when every shot is there."""
        self.__dict__.setdefault("_views", []).append((lid, where, t, share, near))

    def _fit_view(self) -> None:
        from .curves import compile_curve, sample
        cam = next((q for q in self.layers if q["id"] == "camera"), None)
        curve = lambda v, n: compile_curve([{"t": k[0], "v": k[1] if isinstance(k[1], list) else [k[1]], "ease": k[2] if len(k) > 2 else "smooth"} for k in (v if isinstance(v, list) and isinstance(v[0], list) else [[0, v]])], n)
        for lid, where, t, share, near in self.__dict__.pop("_views", []):
            l, at = next(q for q in self.layers if q["id"] == lid), self._spot(where)
            k, long, eye = 0.0, l.get("durationSeconds", 0.1), None
            for u in (t, t + long * 0.5, t + long * 0.95):  # the camera may cut or turn while it is up: the widest of its views counts
                if self.view and not cam:
                    eye_, aim, fov = self.view(u)
                else:
                    eye_, fov = (sample(curve(cam["position"], 3), u), sample(curve(cam["fov"], 1), u)[0]) if cam else ((at[0], at[1] + 3, at[2] + 28), 60)
                    aim = sample(curve(cam["lookAt"], 3), u) if cam and "lookAt" in cam else None
                eye = eye or eye_
                far, high, off = math.dist(eye_, at), math.tan(math.radians(fov) / 2), 0.0
                if aim is not None and near is None:  # and whatever is not in the middle of the picture needs a wider sheet
                    look = [q - e for q, e in zip(aim, eye_)]
                    n = math.sqrt(sum(q * q for q in look)) or 1.0
                    ahead = sum((p - e) * q / n for p, e, q in zip(at, eye_, look))
                    side = math.sqrt(max(0.0, far * far - ahead * ahead))
                    off = min(1.6, side / max(0.1, ahead) / high) if ahead > 0 else 1.6
                k = max(k, 2 * (far * (near or 1) + (abs(l.get("zOffset", 0)) if near is None else 0)) * high * (share + off))
            l["size"] = [[q[0], [round(x * k, 2) for x in q[1]], *q[2:]] for q in l["size"]]
            if near is not None:
                l |= {"binding": "root", "offset": [round(a + (b - a) * near, 3) for a, b in zip(eye, at)]}


def _turned(turn) -> list:
    from .xform import euler_yxz
    return [[float(q) for q in row] for row in euler_yxz(turn)]


def _blinks(seconds, rate, low, seed):
    from .kit import flicker
    return flicker(max(0.1, seconds), rate, low, seed)


def _facing(d) -> list:
    """The turn that points a layer's up, along which particles fly, at a direction."""
    return [round(math.degrees(math.acos(max(-1.0, min(1.0, d[1])))), 3), round(math.degrees(math.atan2(d[0], d[2])), 3), 0]


def _up_by(where, d):
    if isinstance(where, str):
        return (where, tuple(round(x, 3) for x in d))
    if len(where) == 2 and isinstance(where[0], str):
        return (where[0], tuple(round(x + y, 3) for x, y in zip(where[1], d)))
    return tuple(round(x + y, 3) for x, y in zip(where, d))
