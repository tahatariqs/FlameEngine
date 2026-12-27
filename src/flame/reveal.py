"""Something wonderful comes out: an egg hatches, a chest springs open, a prize rises into the light. The good moments of a game, with nobody hurt: it knocks, light leaks out, a hush, it opens, everybody round it jumps.
Written for eggs, crates, pets and rare drops; every deed is one line and works in any scene."""
from __future__ import annotations

import math
import re

import numpy as np

from .core import FlameError
from .people import mix

RARITY = {"common": "#C4D0DA", "uncommon": "#46D468", "rare": "#2E90FF", "epic": "#A63CFF", "legendary": "#FFB21A", "mythic": "#FF2E56", "divine": "#FFE9A0", "secret": "#FF5AD8"}  # what players know from other games
SAME = {"mythical": "mythic", "godly": "divine", "heavenly": "divine", "golden": "legendary", "gold": "legendary", "exotic": "secret", "ultra": "mythic", "super": "epic"}


def rarity(words: str) -> str | None:
    """The rarity somebody spoke of: "a legendary egg" is "legendary"."""
    low = re.findall(r"[a-z]+", words.lower())
    return next((w for q in low for w in [SAME.get(q, q)] if w in RARITY), None)


# Flame's own letters, five cells wide and seven high: each row is five bits
FONT = {q: [int(v, 16) for v in w.split()] for q, w in {
    "A": "E 11 11 1F 11 11 11", "B": "1E 11 11 1E 11 11 1E", "C": "F 10 10 10 10 10 F", "D": "1E 11 11 11 11 11 1E", "E": "1F 10 10 1E 10 10 1F", "F": "1F 10 10 1E 10 10 10", "G": "F 10 10 13 11 11 F", "H": "11 11 11 1F 11 11 11", "I": "1F 4 4 4 4 4 1F",
    "J": "7 1 1 1 1 11 E", "K": "11 12 14 18 14 12 11", "L": "10 10 10 10 10 10 1F", "M": "11 1B 15 15 11 11 11", "N": "11 19 19 15 13 13 11", "O": "E 11 11 11 11 11 E", "P": "1E 11 11 1E 10 10 10", "Q": "E 11 11 11 15 12 D", "R": "1E 11 11 1E 14 12 11",
    "S": "F 10 10 E 1 1 1E", "T": "1F 4 4 4 4 4 4", "U": "11 11 11 11 11 11 E", "V": "11 11 11 11 11 A 4", "W": "11 11 11 15 15 1B 11", "X": "11 11 A 4 A 11 11", "Y": "11 11 A 4 4 4 4", "Z": "1F 1 2 4 8 10 1F", "0": "E 11 13 15 19 11 E", "1": "4 C 4 4 4 4 1F",
    "2": "1E 1 1 E 10 10 1F", "3": "1E 1 1 E 1 1 1E", "4": "11 11 11 1F 1 1 1", "5": "1F 10 10 1E 1 1 1E", "6": "E 10 10 1E 11 11 E", "7": "1F 1 2 4 4 4 4", "8": "E 11 11 E 11 11 E", "9": "E 11 11 F 1 1 E", "!": "4 4 4 4 4 0 4", "?": "E 11 1 6 4 0 4",
    "+": "0 4 4 1F 4 4 0", "-": "0 0 0 1F 0 0 0", ".": "0 0 0 0 0 0 4", ",": "0 0 0 0 0 4 8", "'": "4 4 0 0 0 0 0", ":": "0 4 0 0 0 4 0", "/": "1 1 2 4 8 10 10", "%": "19 19 2 4 8 13 13", "#": "A A 1F A 1F A A", "$": "4 F 14 E 5 1E 4", "&": "8 14 14 8 15 12 D"}.items()}


def _letter(q: str, grow=0.0, deep=1.6):
    """One letter as a solid, one stud to a cell, its middle in the middle. `grow` = cells it is fatter on every side: the dark edge behind a bright letter."""
    from .sculpt import Model
    m, runs = Model(1).part("letter", "#FFFFFF"), {}
    for y, row in enumerate(FONT[q]):
        x = 0
        while x < 5:
            e = x
            while e < 5 and row >> (4 - e) & 1:
                e += 1
            if e > x:
                runs.setdefault((x, e), []).append(y)
            x = max(e, x + 1)
    for (a, b), ys in runs.items():
        while ys:  # rows that are alike become one block
            n = next((i for i in range(1, len(ys)) if ys[i] != ys[i - 1] + 1), len(ys))
            top, low, ys = ys[0], ys[n - 1] + 1, ys[n:]
            m.box((b - a + 2 * grow, low - top + 2 * grow, deep), ((a + b) / 2 - 2.5, 3.5 - (top + low) / 2, 0))
    return m


def _bodies() -> dict:
    from .kit import pose
    return {
        "watch": pose(waist=(-6, 0, 0), neck=(10, 0, 0), left=(20, 0, -12), left_elbow=30, right=(20, 0, 12), right_elbow=30, hips=(6, -6), knees=(-6, -6)),
        "lean-in": pose(waist=(-20, 0, 0), neck=(18, 0, 0), left=(46, 0, -14), left_elbow=70, right=(46, 0, 14), right_elbow=70, hips=(24, -4), knees=(-26, -14), down=0.12),
        "dazzled": pose(waist=(14, 0, 0), neck=(-6, 0, 0), left=(130, 0, 20), left_elbow=70, right=(60, 0, 40), right_elbow=30, hips=(-14, 22), knees=(-20, -30), down=0.12),
        "hooray-1": pose(waist=(10, 0, 0), neck=(16, 0, 0), left=(176, 0, -26), left_elbow=8, right=(176, 0, 26), right_elbow=8, hips=(16, -20), knees=(-60, -70)),
        "hooray-2": pose(waist=(-10, 0, 0), neck=(12, 0, 0), left=(140, 0, -40), left_elbow=60, right=(140, 0, 40), right_elbow=60, hips=(34, 30), knees=(-56, -54), down=0.3),
    }


class Reveal:
    """Mixed into `flame.kit.Scene`."""

    # -- what they wait for -----------------------------------------------------------------------------------------------
    def _shell_of(self, what) -> tuple:
        """The mesh of a treasure (theirs or one of Flame), its scale, material and box: (asset, scale, material, low corner, high corner)."""
        one = next(({"asset": q["asset"], "scale": q.get("scale", 1), "material": q.get("material", "SmoothPlastic")} for q in self.props if q.get("binding") == what and q.get("asset")), None)
        one = one or next(({"asset": q["asset"], "scale": q["size"] if isinstance(q["size"], (int, float)) else 1.0, "material": q.get("material", "SmoothPlastic")} for q in self.layers if q["id"] == f"{what}-body"), None)
        if one is None:
            raise FlameError(f"'{what}' is nothing that can open.", "unknown-treasure", fix='Make it first: egg = s.treasure("dragon egg", (0, 0, -20)), or egg = s.theirs("DragonEgg", (0, 0, -20)).')
        w, h, d = (float(v) * one["scale"] for v in self._box(next(a for a in self.assets.values() if a["id"] == one["asset"])))
        return one["asset"], one["scale"], one["material"], (w, h, d)

    def rattles(self, what, moments, palette=None, power=1.0) -> float:
        """IT KNOCKS FROM INSIDE: at every one of `moments` the thing jumps, tips to one side and settles, chips fly and light shoots out of it, each time more. Then `s.hatches` or `s.opens`. Returns the end of the last one."""
        p, (_, _, _, (w, h, _)) = self.palette(palette or self.pal), self._shell_of(what)
        times = [self.time(m) for m in moments]
        for i, t in enumerate(times):
            k = (0.45 + 0.55 * (i + 1) / len(times)) * power
            room = (times[i + 1] - t if i + 1 < len(times) else 0.5) - 0.01
            q, u = (1, -1)[i % 2], min(0.42, room)
            self.move(what, t, [(0, (0, 0, 0)), (u * 0.22, (0, 0.55 * k, 0), "ease-out"), (u * 0.5, (0, 0, 0), "ease-in"), (u, (0, 0, 0))],
                      turn=[(0, (0, 0, 0)), (u * 0.2, (4 * k, 0, 15 * k * q), "expo-out"), (u * 0.5, (0, 0, -8 * k * q), "ease-in-out"), (u * 0.75, (0, 0, 4 * k * q), "ease-in-out"), (u, (0, 0, 0), "ease-in-out")], hover={})
            mid = (what, (0, h * 0.55, 0))
            self.star(t + 0.03, mid, h * (0.9 + 1.0 * k), 0.24, p, light=False)
            self.rays(t + 0.03, mid, int(8 + 16 * k), h * 0.5, (h * 4, h * 10), color=p.hot)
            self.glow(t, max(0.3, u), mid, h * (1.4 + 1.2 * k), p.main, 0.7 + 0.6 * k, 0.8, behind=w * 0.6)
            self.light(t, max(0.3, u), mid, 5 * k, min(60, h * 8), p.main, [[0, 0], [0.04, 7 * k], [max(0.3, u), 0]])
            self.dust(t + u * 0.5, (what, (0, 0, 0)), h * 1.1, 6, (3, 9), 0.5)
            self.shake(t, 0.18 + 0.3 * k, 0.2)
        return times[-1] + 0.42

    def _gone(self, what, t) -> None:
        for q in self.props:
            if q.get("binding") == what:
                q["visible"] = [0, round(t, 4)]
        for q in self.layers:
            if q["id"] == f"{what}-body":
                q["durationSeconds"] = round(t, 4)

    def hatches(self, what, at, since=None, palette=None, power=1.0) -> float:
        """IT BREAKS OPEN AND SOMETHING COMES OUT: from `since` on (else 0.9 s before) light burns in the cracks of the thing `what`, at `at` its shell flies apart in pieces that fit together, a pillar of light stands in its
        place, rings and flecks race out. Whoever comes out appears at the same moment: `s.dragon("pet", place, face, at=hatch, baby=True)`, or `s.rises` for a prize. In the game their own model is hidden from `since` on.
        `s.shell_cap(d, egg, hatch, roar)` leaves a piece of the shell on its head."""
        t, p = self.time(at), self.palette(palette or self.pal)
        a, scale, stuff, (w, h, d) = self._shell_of(what)
        P = np.array(self._place_at(what, t), float)
        t0 = max(0.0, self.time(since) if since is not None else t - 0.9)
        mid = (float(P[0]), float(P[1]) + h * 0.5, float(P[2]))
        self._gone(what, t0)
        for i, (part, color, share) in enumerate(self._by_colour(a)):  # every colour of it breaks by itself, so that it looks the same before and after
            self.shatter(t, part, (what, (0, 0, 0)), scale=scale, pieces=22 if i == 0 else 4, since=t0, power=0.9, seconds=1.8, glow=p.hot, color=color, material=stuff, name=f"{what}-shell", bare=i > 0)
            if i:  # spots and scales go along with the shell; a glowing edge on every one of them would be a tangle
                for k in ("edgeGlow", "edgeColor", "edgeWidth"):
                    self.layers[-1].pop(k, None)
                self.layers[-1]["seamGlow"] = 0.05
        for b in self.bindings:
            if b["id"] == what:
                b["label"] = f"Your own {self.__dict__.get('_whose', {}).get(what, what)}: hide it at {t0:.2f} s, from then on the effect draws its cracking shell"
        S = h * 6 * power
        self.pillar(t, 1.25, (P[0], P[1], P[2]), S * 0.34, S * 2.4, p, power)
        self.flash(t, 0.10, 0.55)
        self.star(t, mid, S * 1.4, 0.35, p)
        for i, (k, late) in enumerate(((0.8, 0.0), (1.2, 0.07))):
            self.ring(t + late, (P[0], P[1] + 0.15, P[2]), S * 1.6 * k, 0.6, p, power=1.8 - 0.5 * i)
        self.sparks(t, mid, int(70 * power), (S * 0.8, S * 2.6), (0.5, 1.2), 0.22, ["#FFFFFF", p.hot, p.main], 30)
        self.confetti(t + 0.02, mid, 70, [p.main, p.hot, "#FFFFFF", *p.flecks[:3]], S * 1.1)
        self.dust(t + 0.02, (P[0], P[1], P[2]), S * 0.9, 12, (S * 0.5, S * 1.1), 0.9)
        self.light(t, 2.2, mid, 10 * power, 60, p.main, [[0, 0], [0.03, 14 * power], [0.6, 7 * power], [2.2, 0]])
        self.shake(t, 1.1 * power, 0.55)
        self.punch(t + 0.01, 0.6 * power, 0.3)
        return t

    def shell_cap(self, beast, what, at, until) -> None:
        """The top of the shell `what` sits askew on the head of a young `beast` (what `s.dragon` gave back), until it is roared off."""
        from .sculpt import Model
        col = self._tone(what)
        m, blocky = Model(3).part("shell", col), self.style_name == "voxel"
        if blocky:
            m.box((1, 0.2, 1), (0, 0.42, 0)).box((0.72, 0.18, 0.72), (0, 0.6, 0))
            for i, (x, z) in enumerate(((-0.42, -0.42), (0.0, -0.42), (0.42, -0.42), (0.42, 0.0), (0.42, 0.42), (0.0, 0.42), (-0.42, 0.42), (-0.42, 0.0))):
                m.box((0.2, (0.30, 0.14)[i % 2], 0.2), (x, 0.32 - (0.15, 0.07)[i % 2], z))
        else:
            n, rim = 20, []
            for i in range(n + 1):
                b, jag = 2 * math.pi * i / n, (0.0, 0.17)[i % 2]
                rim.append([(math.sin(b) * 0.5 * math.cos(q), 0.04 + (jag if k == 0 else 0) + 0.52 * math.sin(q), math.cos(b) * 0.5 * math.cos(q)) for k, q in enumerate(np.linspace(0, math.pi / 2 * 0.98, 7))])
            m.sheet(rim)
        art = self._as_built(self.sculpt(f"{self.id}-{beast.name}-cap", m))
        k, n, t, off = beast._k("head"), beast.name, self.time(at), min(self.time(until), self.seconds)
        self.add("shape", t, off - t, (f"{n}-head", (0, 4.4 * k, 2.4 * k)), f"{n}-cap", asset=art, material="Plastic" if blocky else "SmoothPlastic", color="#FFFFFF", size=round(11.5 * k, 3), rotation=[-6, 20, 11], importance=9)
        if off < self.seconds - 0.4:
            self.debris(off, beast.at("head", (0, 7, 2), off), 14, (1.2 * k, 3.6 * k), (10, 26), 1.0, 44, (0.7, 1.2), radius=2 * k, colors=[col], material="SmoothPlastic")

    def _by_colour(self, asset) -> list:
        """The parts of a sculpted mesh, one mesh for each of its colours, the largest first: (mesh, colour, share of it)."""
        from .sculpt import Model
        whole = self.__dict__.get("_models", {}).get(asset)
        if whole is None:
            return [(asset, self.pal.main, 1.0)]
        out = []
        for name, part in whole.parts.items():
            m = Model(1)
            m.parts = {"shell": part}
            P = np.array(part.V, float)
            out.append((m, "#" + "".join(f"{round(max(0, min(1, v)) * 255):02X}" for v in part.color), float(np.prod(np.ptp(P, axis=0) + 0.05)) * len(P) ** 0.5))
        out.sort(key=lambda q: -q[2])
        most = sum(q[2] for q in out)
        return [(self._as_built(self.sculpt(f"{asset}-c{i}", m)), c, w / most) for i, (m, c, w) in enumerate(out[:4])]

    def _tone(self, what) -> str:
        """The colour most of a thing is made of."""
        return self._by_colour(self._shell_of(what)[0])[0][1]

    # -- light and colour -------------------------------------------------------------------------------------------------
    def pillar(self, at, seconds, where, wide=10, high=60, palette=None, power=1.0) -> None:
        """A PILLAR OF LIGHT that shoots up into the sky and thins out again: a rare drop, a level gained, a prize that is seen from the other side of the map. In a game of blocks it is square shafts that turn in one another; everywhere else it is torn, streaming light with ropes of it winding up round it."""
        from .sculpt import Model
        t, T, p, blocky = self.time(at), seconds, self.palette(palette or self.pal), self.style_name == "voxel"
        from .kit import _up
        if self.style_name == "anime":   # solid tubes of light look like plastic
            up, rise = [0, round(high, 2), 0], min(0.16, T * 0.2)
            dark = mix(p.dark, "#000000", 0.35)
            for i, (k, see, br, run) in enumerate(((1.9, 0.75, 0.9, 1.3), (1.0, 0.95, 1.5, 2.4), (0.42, 1.0, 2.4, 3.6))):   # sheets that always face the camera, each faster than the one behind it
                a, w = self.paint("light-fall", 1024, ["#000000", dark, p.main, p.hot, "#FFFFFF"], seed=7 + 4 * i, rays=(8, 5, 3)[i], core=(0.4, 0.8, 1.2)[i]), wide * k
                self.add("strand", t + 0.02 * i, T - 0.02 * i, where, "light-pillar", to=up, asset=a, width=[[0, w * 0.2, "expo-out"], [rise, w * 1.35], [rise * 2, w], [T * 0.6, w * 0.85, "ease-in"], [T - 0.02 * i, w * 0.03]], taper=[1.0, 0.75], point=[0.0, 0.3], tile=round(high * 0.8, 2), flow=round(min(190.0, high * run), 2), sway=0.1, swayRate=2.0, pieces=8,
                         reveal=[[0, 0, "expo-out"], [rise, 1], [T - 0.02 * i, 1]], opacity=[[0, see], [T * 0.7, see * 0.85], [T - 0.02 * i, 0]], color="#FFFFFF", brightness=br * power, blend="additive", zOffset=(-1.5, 0, 1.0)[i], importance=9 - i, low=False if i == 0 else None)
            self.helix(t, T, where, round(wide * 0.55, 2), round(high * 0.6, 2), 2.6, power=1.2 * power, palette=p)
            self.pool(t, T, _up(where, 0.05), wide * 2.6, p, 1.7 * power)
            self.embers(t + 0.05, max(0.2, T - 0.1), where, 60, (wide * 1.4, 1, wide * 1.4), 0.3, [p.hot, p.main, "#FFFFFF"], rise=26)
            self.light(t, T, _up(where, 5), 10 * power, min(60, wide * 5), p.main, [[0, 0], [rise, 12 * power], [T * 0.6, 7 * power], [T, 0]])
            return
        art = self.__dict__.get("_pillar_is")
        if not art:
            m = Model(2).part("shaft", "#FFFFFF")
            m.box((1, 1, 1), (0, 0.5, 0)) if blocky else m.revolve([(0.5, 0.0), (0.5, 1.0)], around=28)
            art = self._pillar_is = self._as_built(self.sculpt(f"{self.id}-pillar", m))
        for i, (w, h, see, late, turn) in enumerate(((0.24, 1.0, 0.85, 0.0, 40), (0.60, 0.80, 0.42, 0.03, -55), (1.0, 0.58, 0.28, 0.06, 70))):
            k = lambda a, b: [round(wide * w * a, 3), round(high * h * b, 3), round(wide * w * a, 3)]
            L = T - late
            self.add("shape", t + late, L, where, "light-pillar", asset=art, material="Neon", color=("#FFFFFF", p.hot, p.main)[i], brightness=1.2 * power if i == 0 else power, blend="alpha", size=[[0, k(0.3, 0.05), "expo-out"], [0.14, k(1.25, 1.0), "ease-out"], [L * 0.45, k(0.9, 1.0)], [L, k(0.03, 1.0), "ease-in"]],
                     opacity=[[0, see], [L * 0.6, see * 0.8], [L, 0]], spin=[[0, 0], [L, turn * L]], importance=9 - i, low=False if i == 2 else None)

    def halo(self, at, seconds, where, size=16, palette=None, power=1.0, count=12) -> None:
        """RAYS OF LIGHT THAT TURN behind a prize, two fans against each other, always towards the camera: everybody knows that this one is worth something. In an anime look it is a torn, burning corona instead of cut-out rays."""
        from .sculpt import Model
        t, T, p = self.time(at), seconds, self.palette(palette or self.pal)
        if self.style_name == "anime":
            grow = lambda k: [[0, [size * k * 0.1] * 2, "expo-out"], [min(0.2, T * 0.2), [size * k * 1.15] * 2], [min(0.4, T * 0.35), [size * k] * 2], [T - min(0.3, T * 0.3), [size * k * 1.06] * 2, "ease-in"], [T, [size * k * 0.05] * 2]]
            for i, (k, turn, br, vals) in enumerate(((1.5, 46, 1.2, {"cover": 0.55, "arcs": 5, "inner": 0.50}), (2.2, -30, 0.8, {"cover": 0.34, "arcs": 8, "inner": 0.42}))):
                self.add("card", t, T, where, "halo", asset=self.paint("torn-ring", 1024, p, seed=8 + 5 * i, **vals), faceCamera=True, size=grow(k), spin=[[0, 0, "linear"], [T, turn * T]], opacity=[[0, 0], [0.1, 1], [T, 1]], brightness=br * power, zOffset=-0.4 * i, importance=7 - i)
            self.add("card", t, T, where, "halo-rim", asset=self.paint("photon-ring", 1024, p, width=0.013), faceCamera=True, size=grow(0.95), spin=[[0, 0, "linear"], [T, 60 * T]], opacity=[[0, 0], [0.1, 1], [T, 1]], brightness=3.0 * power, zOffset=0.2, importance=7)
            self.glow(t, T, where, size * 1.7, p.main, 0.8 * power, 0.6, behind=size * 0.1)
            self.motes(t, T, where, 40, (size, size, 3), 3)
            return
        for i, (k, w, see, turn) in enumerate(((1.0, 0.085, 0.62, 48), (0.74, 0.055, 0.85, -70))):
            m = Model(4 + i).part("rays", "#FFFFFF")
            for j in range(count):
                b, r0, r1 = 2 * math.pi * (j + 0.5 * i) / count, 0.06, (0.5, 0.36)[j % 2]
                u, v = np.array((math.cos(b), math.sin(b), 0.0)), np.array((-math.sin(b), math.cos(b), 0.0))
                m.sheet([[u * r0 - v * w * 0.10, u * r0 + v * w * 0.10], [u * r1 - v * w * 0.5, u * r1 + v * w * 0.5]], smooth=False)
            a = self._as_built(self.sculpt(f"{self.id}-halo-{i}", m))
            self.add("shape", t, T, where, "halo", asset=a, material="Neon", color=(mix(p.main, p.hot, 0.55), mix(p.hot, "#FFFFFF", 0.5))[i], brightness=1.25 * power, blend="alpha", faceCamera=True, size=[[0, size * k * 0.1, "back-out"], [min(0.35, T * 0.3), size * k * 2], [T - 0.25, size * k * 2.1], [T, 0.05, "ease-in"]],
                     opacity=[[0, 0], [0.12, see], [T - 0.3, see * 0.8], [T, 0]], spin=[[0, 0], [T, turn * T]], importance=6 - i)
        self.glow(t, T, where, size * 1.7, p.main, 0.9 * power, 0.6, behind=size * 0.1)

    def confetti(self, at, where, count=70, colors=None, reach=26, seconds=2.6) -> None:
        """Small bright pieces of paper thrown high that rock down slowly: something to celebrate."""
        from .sculpt import Model
        t, T = self.time(at), min(seconds, self.seconds - self.time(at) - 0.05)
        cols = list(dict.fromkeys(self._colours(colors, "flecks") if colors else ["#FF4D6A", "#FFC22E", "#46D468", "#2E90FF", "#A63CFF", "#FFFFFF"]))[:6]
        a = self._as_built(self.sculpt(f"{self.id}-confetti", Model(6).part("paper", "#FFFFFF").box((1.0, 0.06, 0.62))))
        self.add("debris", t, None, where, "confetti", asset=a, keepShape=True, material="SmoothPlastic", count=min(80, count), sizeRange=[0.28, 0.6], originRadius=1.0, speed=[reach * 0.9, reach * 2.3], spreadDegrees=46, outward=0.4, direction=[0, 1, 0], gravity=max(7.0, reach * 0.42), drag=1.7, spin=[160, 620],
                 lifetimeSeconds=[round(T * 0.6, 3), round(T, 3)], fadeFraction=0.2, ending="shrink", tint=cols, importance=6, low={"count": max(8, count // 3)})

    def letters(self, at, seconds, where, text, high=4.0, turn=0.0, palette=None, color=None, edge=None, name="letters") -> float:
        """WORDS THAT STAND IN THE WORLD, solid and thick with a dark edge: "LEVEL UP!", "+500", "WINNER". The letters jump out one after another, a wave runs through them, then they shrink away. `high` = studs of one letter,
        `turn` = where they look (0 = towards +Z, where the camera of a first scene stands). Gives back how wide they are. They are 3D, so they fit a game of cubes and studs as well as any other."""
        t, T, p, text = self.time(at), seconds, self.palette(palette or self.pal), str(text).upper()
        bad = sorted({q for q in text if q != " " and q not in FONT})
        if bad or not text.strip():
            raise FlameError(f"These letters cannot be written: {' '.join(bad) or 'none were given'}.", "bad-letters", fix="Use A to Z, 0 to 9 and " + " ".join(q for q in FONT if not q.isalnum()) + ".")
        cell, art = high / 7, self.__dict__.setdefault("_letters", {})
        steps = [4.0 if q in " " else 6.3 for q in text]
        wide, x, c, d = (sum(steps) - 1.3) * cell, 0.0, math.cos(math.radians(turn)), math.sin(math.radians(turn))
        put = lambda u, w: (round(where[0] + u * c + w * d, 3), round(where[1], 3), round(where[2] - u * d + w * c, 3))
        gap = min(0.05, T * 0.25 / len(text))
        for i, (q, step) in enumerate(zip(text, steps)):
            u, x = (x + 2.5) * cell - wide / 2, x + step
            if q == " ":
                continue
            for back in (False, True):
                a = art.get((q, back))
                if not a:
                    a = art[q, back] = self._as_built(self.sculpt(f"{self.id}-letter-{ord(q)}{'-edge' if back else ''}", _letter(q, 0.42 if back else 0.0, 1.2 if back else 1.6)))
                L, k = T - gap * i, (lambda s: [round(cell * s, 4)] * 3)
                wave = 0.75 + 0.07 * i
                hop = [[0, [0, -high * 0.5, 0]], [0.20, [0, high * 0.16, 0], "expo-out"], [0.32, [0, 0, 0], "ease-in-out"]] + ([[wave, [0, 0, 0]], [wave + 0.12, [0, high * 0.20, 0], "ease-out"], [wave + 0.27, [0, 0, 0], "ease-in"]] if wave + 0.3 < L - 0.3 else [])
                self.add("shape", round(t + gap * i, 4), round(L, 4), put(u, -0.45 * cell if back else 0.0), name, asset=a, material="SmoothPlastic" if back else "Neon", color=(edge or mix(p.main, "#000000", 0.78)) if back else (color or [[0, "#FFFFFF"], [0.35, p.hot]]), brightness=1.0, blend="alpha",
                         rotation=[0, turn, 0], size=[[0, k(0.05)], [0.16, k(1.25), "expo-out"], [0.30, k(1.0), "ease-in-out"], [round(L - 0.22, 3), k(1.0)], [round(L, 3), k(0.02), "ease-in"]], move=hop, importance=9)
        return round(wide, 3)

    # -- a prize ----------------------------------------------------------------------------------------------------------
    def opens(self, what, at, palette=None, power=1.0) -> float:
        """A CHEST SPRINGS OPEN: the lid of a chest Flame made is thrown back; one of their own models stays as it is and light shoots out of its top. Then `s.rises` lets the prize come out."""
        t, p = self.time(at), self.palette(palette or self.pal)
        _, scale, stuff, (w, h, d) = self._shell_of(what)
        lid = f"{what}-lid"
        if any(b["id"] == lid for b in self.bindings):
            self.move(lid, t, [(0, (0, 0, 0)), (1.2, (0, 0, 0))], turn=[(0, (0, 0, 0)), (0.14, (-122, 0, 0), "expo-out"), (0.30, (-100, 0, 0), "ease-in-out"), (0.5, (-108, 0, 0), "ease-in-out")], hover={})
        P = np.array(self._place_at(what, t), float)
        top = (float(P[0]), float(P[1]) + h * 0.7, float(P[2]))
        self.pillar(t, 2.2, top, w * 1.0, w * 12, p, 0.9 * power)
        self.star(t, top, w * 5, 0.3, p)
        self.flash(t, 0.08, 0.4)
        self.ring(t, (P[0], P[1] + 0.15, P[2]), w * 8, 0.6, p, power=1.8)
        self.sparks(t, top, int(60 * power), (w * 3, w * 10), (0.5, 1.2), 0.2, ["#FFFFFF", p.hot, p.main], 34, (0, 1, 0), (50, 50))
        self.confetti(t + 0.02, top, 60, [p.main, p.hot, "#FFFFFF", *p.flecks[:3]], w * 5)
        self.light(t, 2.4, top, 9 * power, 60, p.main, [[0, 0], [0.04, 12 * power], [0.7, 6 * power], [2.4, 0]])
        self.shake(t, 0.8 * power, 0.4)
        return t + 0.3

    def rises(self, what, at, up=7.0, seconds=None, palette=None, power=1.0) -> float:
        """THE PRIZE COMES UP INTO THE LIGHT: a thing with a place of its own (`s.theirs("GoldenSword", ...)`, `s.treasure("gem", ...)`) appears out of the light at `at`, rises `up` studs, turns slowly before a halo and hangs there."""
        t, p = self.time(at), self.palette(palette or self.pal)
        T = seconds or self.seconds - t
        _, _, _, (w, h, d) = self._shell_of(what)
        for q in self.props:
            if q.get("binding") == what:
                q["visible"] = [round(t, 4), self.seconds + 1]
        for q in self.layers:
            if q["id"] == f"{what}-body":
                q["offsetSeconds"], q["durationSeconds"] = round(t, 4), round(max(0.1, T), 4)
        n = max(2, round(T / 0.9))
        keys = [(0, (0, 0, 0)), (0.55, (0, up * 1.08, 0), "back-out"), *((0.55 + (T - 0.55) * (i + 1) / n, (0, up + (0.35 if i % 2 else 0.0), 0), "ease-in-out") for i in range(n))]
        self.move(what, t, keys, turn=[(0, (0, -240, 0)), (0.7, (0, 0, 0), "ease-out"), (T, (0, 70 * (T - 0.7), 0), "linear")], hover={})
        self.halo(t + 0.15, T - 0.2, (what, (0, h * 0.5, 0)), max(10.0, 3.2 * max(w, h)), p, power)
        self.embers(t + 0.3, max(0.5, T - 0.4), (what, (0, 0, 0)), 24, (w * 2, h, d * 2), 0.18, [p.hot, "#FFFFFF"], rise=3)
        return t + 0.7

    # -- those who see it -------------------------------------------------------------------------------------------------
    def crowd(self, around, count=5, radius=11, arc=200, outfits=("street", "ninja", "king", "knight", "mage", "samurai", "robot"), facing=0.0) -> list[str]:
        """PLAYERS WHO STAND ROUND IT and look: `names = s.crowd(egg, 5)`, on an arc of `arc` degrees behind it, its opening towards `facing` (0 = +Z, where the camera is). `s.gasp(names, t)` lets them start back, `s.cheers(names, t)` jump for joy."""
        E, names, B = np.array(self._place_at(around, 0) if isinstance(around, str) else around, float), [], _bodies()
        for i in range(count):
            b = math.radians(facing + 180 - arc / 2 + arc * (i + 0.5) / count)
            r = radius * (1.0 + 0.16 * (i % 2))
            at = (float(E[0] + math.sin(b) * r), float(E[1] + 3), float(E[2] + math.cos(b) * r))
            n = self._name("fan")
            self.victim(n, at, pose=B["watch"], outfit=outfits[i % len(outfits)], floats=0, turn=(0, math.degrees(math.atan2(at[0] - E[0], at[2] - E[2])), 0))
            self.__dict__.setdefault("_fans", {})[n] = [(0, B["watch"], "smooth", "ready")]
            names.append(n)
        return names

    def _feels(self, n, rows) -> None:
        mine = self.__dict__.setdefault("_fans", {}).setdefault(n, [])
        first = rows[0][0]
        mine[:] = [q for q in mine if q[0] < first - 1e-3] + rows
        self.react(n, mine)

    def leans_in(self, names, at) -> None:
        """They bend forward: what is that?"""
        for i, n in enumerate(names):
            self._feels(n, [(self.time(at) + 0.07 * i, _bodies()["watch"], "smooth", "ready"), (self.time(at) + 0.07 * i + 0.35, _bodies()["lean-in"], "back-out", "wide")])

    def gasp(self, names, at) -> None:
        """The light hits them: an arm before their eyes, half a step back."""
        for i, n in enumerate(names):
            t = self.time(at) + 0.02 * (i % 3)
            self._feels(n, [(t, _bodies()["lean-in"], "smooth", "wide"), (t + 0.10, _bodies()["dazzled"], "expo-out", "shout")])

    def cheers(self, names, at, seconds=2.4) -> None:
        """They jump for joy, each in their own time."""
        t0, B = self.time(at), _bodies()
        for i, n in enumerate(names):
            t, d, rows = t0 + 0.11 * (i * 2 % 5), 0.50 + 0.04 * (i % 3), []
            hops = max(1, int((seconds - 0.4) / 0.54))
            keys = [(0, (0, 0, 0))]
            for j in range(hops):
                u = t + d * j
                rows += [(u, B["hooray-2"], "ease-in-out", "grin"), (u + d * 0.42, B["hooray-1"], "ease-out", "shout")]
                keys += [(d * (j + 0.08), (0, 0, 0)), (d * (j + 0.5), (0, 1.9 - 0.3 * (i % 2), 0), "ease-out"), (d * (j + 0.92), (0, 0, 0), "ease-in")]
            rows.append((t + d * hops, B["watch"], "ease-in-out", "grin"))
            self._feels(n, rows)
            self.move(n, t, keys, hover={})
