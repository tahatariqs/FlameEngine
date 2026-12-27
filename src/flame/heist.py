"""Small stories with somebody in them who had it coming: they sneak up, lift a treasure over their head, stop dead when its keeper wakes, run with their arms in the air, and are left standing as a black figure that falls to dust.
Written for "steal the egg" games; every deed is one line and works in any scene."""
from __future__ import annotations

import math
import re

import numpy as np

from .core import FlameError

HOLD = 5.35  # studs from the ground to what is held up over the head
OVER = dict(left=(172, 0, -12), left_elbow=8, right=(172, 0, 12), right_elbow=8)


def _bodies() -> dict:
    from .kit import pose
    return {
        "sneak-1": pose(waist=(-24, 8, 0), neck=(16, -8, 0), left=(70, 0, -8), left_elbow=80, right=(40, 0, 10), right_elbow=95, hips=(48, -14), knees=(-70, -20)),
        "sneak-2": pose(waist=(-24, -8, 0), neck=(16, 8, 0), left=(40, 0, -10), left_elbow=95, right=(70, 0, 8), right_elbow=80, hips=(-14, 48), knees=(-20, -70)),
        "grab": pose(waist=(-14, 0, 0), neck=(-4, 0, 0), left=(74, 0, -20), left_elbow=20, right=(74, 0, 20), right_elbow=20, hips=(30, 26), knees=(-50, -46)),
        "bend": pose(waist=(-18, 0, 0), neck=(-6, 0, 0), left=(66, 0, -20), left_elbow=30, right=(66, 0, 20), right_elbow=30, hips=(40, 36), knees=(-64, -60)),
        "hold": pose(waist=(4, 0, 0), neck=(20, 0, 0), hips=(4, -4), knees=(-2, -2), **OVER),
        "hold-look": pose(waist=(10, 0, 0), neck=(34, 0, 0), hips=(8, -8), knees=(-6, -6), **OVER),
        "carry-1": pose(waist=(4, 5, 0), neck=(-2, 0, 0), hips=(34, -26), knees=(-20, -30), **OVER), "carry-2": pose(waist=(4, -5, 0), neck=(-2, 0, 0), hips=(-26, 34), knees=(-30, -20), **OVER),
        "fright": pose(waist=(14, 0, 0), neck=(24, 0, 0), left=(150, 0, -50), left_elbow=20, right=(150, 0, 50), right_elbow=20, hips=(30, -20), knees=(-40, -30)),
        "cower": pose(waist=(-24, 0, 0), neck=(10, 0, 0), left=(120, 0, 16), left_elbow=90, right=(120, 0, -16), right_elbow=90, hips=(50, 30), knees=(-80, -60)),
        "panic-1": pose(waist=(-10, 10, 0), neck=(6, -8, 0), left=(165, 0, -24), left_elbow=20, right=(150, 0, 34), right_elbow=30, hips=(74, -44), knees=(-60, -70), stance=4),
        "panic-2": pose(waist=(-10, -10, 0), neck=(6, 8, 0), left=(150, 0, -34), left_elbow=30, right=(165, 0, 24), right_elbow=20, hips=(-44, 74), knees=(-70, -60), stance=4),
        "burnt": pose(waist=(28, 0, 0), neck=(28, 0, 0), left=(105, 0, -84), left_elbow=14, right=(105, 0, 84), right_elbow=14, hips=(-22, 30), knees=(-30, -18), down=0.25),
        "burnt-1": pose(waist=(-16, 24, 0), neck=(-22, -14, 0), left=(165, 0, -30), left_elbow=40, right=(60, 0, 70), right_elbow=95, hips=(34, -22), knees=(-46, -20), down=0.30),
        "burnt-2": pose(waist=(6, -26, 0), neck=(26, 16, 0), left=(60, 0, -70), left_elbow=95, right=(165, 0, 30), right_elbow=40, hips=(-22, 34), knees=(-20, -46), down=0.30),
        "toast": pose(waist=(4, 0, 0), neck=(-4, 0, 0), left=(16, 0, -46), left_elbow=34, right=(16, 0, 46), right_elbow=34, hips=(8, -8), knees=(-4, -4)),
    }

# What people win, and the words they say for it
PRIZES = {"sword": r"swords?|blades?|katanas?|daggers?|knife|knives|weapons?", "fish": r"fish\w*|shark", "trophy": r"troph\w+|cup|win\w*|won|champion\w*|first place", "crown": r"crowns?|kings?|queens?|vip", "coin": r"coins?|pickups?|picks? up",
          "gold": r"gold|money|cash|robbery|bars", "gem": r"gems?|diamonds?|crystals?|rub(?:y|ies)|jewels?"}


def prize_in(words: str, other="gem") -> str:
    """The prize somebody spoke of: "legendary sword drop" is a sword."""
    return next((k for k, w in PRIZES.items() if re.search(rf"\b(?:{w})\b", words.lower())), other)


class Heist:
    """Mixed into `flame.kit.Scene`."""

    # -- the treasure -----------------------------------------------------------------------------------------------------
    def treasure(self, what="egg", where=(0, 0, -20), size=1.0, color=None, name=None) -> str:
        """THE THING THEY ARE AFTER: "egg", "chest", or a prize: "gem", "gold", "sword", "coin", "trophy", "crown", "fish". When the buyer's map (`flame game`) has a model of that name, such as DragonEgg, it is that one; else Flame builds one in the style of the game. `what` may also be the name of
        their model. Gives back a place that `s.steals`, `s.move` and lights can use. `where` = the ground under it."""
        from .theirs import load, same
        name = name or what.lower().split()[-1]
        words = what.split()
        names = {q[0] or q[1] for q in load(self.root)} - {None, ""}
        said = re.findall(r"[a-z]{4,}", f"{what} {self.prompt}".lower())  # "a legendary egg hatches and a baby dragon comes out": their DragonEgg, not their CommonEgg
        fits = sorted((n for n in names if words[-1].lower() in n.lower()), key=lambda n: (not same(n, what), -sum(w in n.lower() for w in {*said} - {words[-1].lower()}), "common" in n.lower(), len(n), n))
        if fits:
            return self.theirs(fits[0], where, size=size, id=name)
        kind = next((k for k in ("egg", "chest", *PRIZES) if k in what.lower()), None) or prize_in(what, "egg")
        self.point(name, where, kind="prop", label=f"The {kind}: give your own model this place")
        a = self.sculpt(f"{self.id}-{name}", self._treasure(kind, color or {"chest": "#8A5024", "gold": "#FFC21E"}.get(kind, self.pal.main)))
        if self.style_name == "voxel" and kind in ("egg", "chest", "gold", "sword"):  # these are cubes already
            self._as_built(a)
        look = dict(material="Plastic" if self.style_name == "voxel" else "SmoothPlastic", color="#FFFFFF", size=size, importance=10)
        self.add("shape", 0, None, name, f"{name}-body", asset=a, **look)
        if kind == "chest":  # its lid hangs on a hinge at the back: `s.opens`
            self.point(f"{name}-lid", (0, 2.25 * size, -1.5 * size), kind="prop", parent=name)
            b = self.sculpt(f"{self.id}-{name}-lid", self._treasure("lid", color or "#8A5024"))
            if self.style_name == "voxel":
                self._as_built(b)
            self.add("shape", 0, None, f"{name}-lid", f"{name}-lid", asset=b, **look)
        return name

    def _treasure(self, kind, color):
        from .kit import mix
        from .sculpt import Model
        m, blocky, gold = Model(60), self.style_name == "voxel", "#FFCC1A"
        if kind == "egg" and blocky:
            m.part("shell", color)
            for w, y in ((2.8, 0.75), (3.8, 2.25), (3.2, 3.75), (2.2, 5.25)):
                m.box((w, 1.5, w), (0, y, 0))
            m.part("spots", gold).box((0.9, 0.7, 0.2), (0.7, 2.5, 1.9)).box((0.7, 0.7, 0.2), (-0.8, 3.8, 1.6)).box((0.2, 0.8, 0.9), (1.9, 1.9, -0.5)).box((0.2, 0.7, 0.8), (-1.9, 2.6, 0.6)).box((0.8, 0.7, 0.2), (-0.6, 2.0, -1.9))
        elif kind == "egg":
            a = np.linspace(-math.pi / 2, math.pi / 2, 19)
            m.part("shell", color).revolve([(max(0.0, 2.0 * math.cos(q) * (1 - 0.16 * math.sin(q))), 3.0 + 3.0 * math.sin(q)) for q in a], around=28)
            m.part("scales", mix(color, "#000000", 0.4))
            for row, (y, r, n) in enumerate(((1.0, 1.62, 9), (2.0, 2.0, 10), (3.0, 2.0, 10), (4.0, 1.72, 9), (4.9, 1.2, 7))):
                for i in range(n):
                    b = 2 * math.pi * (i + 0.5 * (row % 2)) / n
                    d = np.array((math.sin(b), 0, math.cos(b)))
                    m.feather(tuple(d * r * 1.01 + (0, y - 0.3, 0)), (float(d[0] * 0.12), 1, float(d[2] * 0.12)), tuple(d), length=0.95, width=0.75, curl=0.2)
        elif kind == "chest":
            m.part("wood", color).box((4.4, 0.4, 3), (0, 0.2, 0)).box((4.4, 2.2, 0.35), (0, 1.1, 1.32)).box((4.4, 2.2, 0.35), (0, 1.1, -1.32)).box((0.35, 2.2, 3), (2.02, 1.1, 0)).box((0.35, 2.2, 3), (-2.02, 1.1, 0)).part("gold", gold)
            for x in (-1.8, 0, 1.8):
                m.box((0.5, 2.1, 0.2), (x, 1.05, 1.52)).box((0.5, 2.1, 0.2), (x, 1.05, -1.52))
            m.box((4.6, 0.3, 0.42), (0, 2.12, 1.4)).box((4.6, 0.3, 0.42), (0, 2.12, -1.4)).part("glow-gold", "#FFE9A0").box((3.6, 0.5, 2.2), (0, 1.5, 0))
        elif kind == "lid":  # from its hinge: forward is +Z
            m.part("wood", color).box((4.4, 0.8, 3), (0, 0.4, 1.5)).box((4.4, 0.5, 2.2), (0, 1.0, 1.5)).part("gold", gold)
            for x in (-1.8, 0, 1.8):
                m.box((0.5, 0.9, 3.2), (x, 0.42, 1.5)).box((0.5, 0.3, 2.3), (x, 1.2, 1.5))
            m.box((0.9, 1.0, 0.3), (0, -0.1, 3.15))
        elif kind in PRIZES and kind != "gold":
            self._prize(m, kind, color)
        else:
            m.part("gold", gold)
            r = np.random.default_rng(4)
            for y, n, w in ((0.3, 9, 2.0), (0.9, 6, 1.3), (1.5, 3, 0.7), (2.0, 1, 0)):
                for i in range(n):
                    b = 2 * math.pi * i / n
                    with m.place(at=(math.sin(b) * w, y, math.cos(b) * w), turn=(0, float(r.uniform(0, 90)), 0)):
                        m.box((1.7, 0.6, 0.9), (0, 0, 0))
        return m

    def _prize(self, m, kind, color) -> None:
        """What people win: its light, middle and dark sides are painted on, so it reads as solid even inside a glare."""
        from .kit import mix
        light, dark, gold, deep = mix(color, "#FFFFFF", 0.5), mix(color, "#000000", 0.35), "#FFC21E", "#A86A0C"
        if kind == "gem":
            top, mid, low = [], [], []
            for i in range(8):
                b = 2 * math.pi * (i + 0.5) / 8
                top.append((1.15 * math.sin(b), 3.4, 1.15 * math.cos(b)))
                mid.append((1.95 * math.sin(b), 2.45, 1.95 * math.cos(b)))
                low.append((0.0, 0.0, 0.0))
            tones = (mix(color, "#FFFFFF", 0.62), color, mix(color, "#FFFFFF", 0.28), mix(color, "#000000", 0.22))
            for k in range(4):
                m.part(f"facet-{k}", tones[k])
                for i in range(8):
                    j = (i + 1) % 8
                    if (2 * i + i // 4) % 4 == k:
                        m.sheet([[mid[i], mid[j]], [top[i], top[j]]], smooth=False)
                    if (3 * i + 1 + i // 4) % 4 == k:
                        m.sheet([[low[i], low[j]], [mid[i], mid[j]]], smooth=False)
            m.part("table", mix(color, "#FFFFFF", 0.8))
            for i in range(8):
                m.sheet([[(0, 3.4, 0), (0, 3.4, 0)], [top[i], top[(i + 1) % 8]]], smooth=False)
        elif kind == "sword":  # it stands on its point
            m.part("blade", "#E8F0FA").plate([(-0.42, 1.2), (0, 0), (0.42, 1.2), (0.42, 5.2), (-0.42, 5.2)], 0.26, 0.10).part("groove", color).box((0.20, 3.7, 0.34), (0, 3.2, 0))
            m.part("guard", gold).box((2.3, 0.42, 0.62), (0, 5.35, 0)).box((0.42, 0.75, 0.66), (-1.1, 5.2, 0)).box((0.42, 0.75, 0.66), (1.1, 5.2, 0)).box((0.62, 0.5, 0.62), (0, 7.05, 0)).part("grip", dark).box((0.34, 1.4, 0.34), (0, 6.2, 0)).part("stone", light).box((0.4, 0.4, 0.72), (0, 5.36, 0))
        elif kind == "coin":
            disc = lambda r, w: [[(r * math.sin(2 * math.pi * i / 28), 2.0 + r * math.cos(2 * math.pi * i / 28)) for i in range(28)], w]
            m.part("rim", deep).plate(*disc(1.95, 0.42), 0.06).part("coin", gold).plate(*disc(1.72, 0.50), 0.05).part("star", "#FFF0A8")
            m.plate([((1.05 if i % 2 == 0 else 0.45) * math.sin(math.pi * i / 5), 2.0 + (1.05 if i % 2 == 0 else 0.45) * math.cos(math.pi * i / 5)) for i in range(10)], 0.66, 0.05)
        elif kind == "trophy":
            m.part("foot", "#3A2A22").box((2.0, 0.6, 2.0), (0, 0.3, 0)).part("cup", gold).revolve([(0, 0.6), (0.75, 0.6), (0.3, 1.0), (0.26, 1.7), (0.7, 2.1), (1.35, 2.9), (1.5, 4.2), (1.62, 4.3), (1.5, 4.4), (1.3, 4.2), (1.1, 3.0), (0, 2.4)], around=20)
            for side in (-1, 1):
                m.tube([(side * 1.35, 3.9, 0), (side * 2.1, 3.9, 0), (side * 2.2, 3.2, 0), (side * 1.8, 2.7, 0), (side * 1.15, 2.6, 0)], 0.15, 8, smooth_path=3)
            m.part("badge", light).box((0.7, 0.7, 0.3), (0, 3.4, 1.35))
        elif kind == "crown":
            m.part("band", gold)
            for i in range(8):
                b = 2 * math.pi * i / 8
                with m.place(at=(1.5 * math.sin(b), 0, 1.5 * math.cos(b)), turn=(0, math.degrees(b), 0)):
                    m.plate([(-0.66, 0), (0.66, 0), (0.66, 1.0), (0, 2.3 if i % 2 == 0 else 1.7), (-0.66, 1.0)], 0.24, 0.05)
            m.part("stones", color)
            for i in range(8):
                b = 2 * math.pi * i / 8
                with m.place(at=(1.62 * math.sin(b), 0.62, 1.62 * math.cos(b)), turn=(0, math.degrees(b), 0)):
                    m.box((0.46, 0.46, 0.24))
        elif kind == "fish":  # it looks along +X
            m.part("body", color).tube([(-1.9, 2.0, 0), (-1.2, 2.0, 0), (0, 2.05, 0), (1.1, 2.0, 0), (1.75, 1.95, 0)], [0.16, 0.55, 1.0, 0.78, 0.18], 14, squash=0.55, smooth_path=3).part("fins", gold)
            m.plate([(-1.7, 2.0), (-3.0, 3.1), (-2.6, 2.0), (-3.0, 0.9)], 0.16, 0.03).plate([(-0.7, 2.7), (0.5, 2.8), (0.1, 3.7), (-1.0, 3.5)], 0.14, 0.03).plate([(-0.4, 1.3), (0.4, 1.2), (-0.3, 0.5)], 0.14, 0.03)
            m.part("whites", "#FFFFFF").box((0.36, 0.36, 1.02), (1.05, 2.25, 0)).part("eyes", "#101018").box((0.20, 0.24, 1.08), (1.12, 2.25, 0))

    # -- what the thief does ----------------------------------------------------------------------------------------------
    def _plays(self, who, rows) -> None:
        """More poses for somebody: what they did before stays."""
        B = _bodies()
        mine = self.__dict__.setdefault("_parts_of", {}).setdefault(who, [])
        first = min(q[0] for q in rows)
        mine[:] = [q for q in mine if q[0] < first - 1e-3] + [(t, B.get(p, p) if isinstance(p, str) else p, ease, mood) for t, p, ease, mood in rows]
        self.react(who, mine)

    def _walks(self, who, at, rows, lift=()) -> None:
        """Places on the ground, one after another: [(time, (x, y, z), ease)]; they look where they go. `lift` = things they carry over their head."""
        home = next(b for b in self.bindings if b["id"] == who)["offset"]
        keys, turn = [], []
        for i, (t, p, ease) in enumerate(rows):
            keys.append((t - at, tuple(float(a - b) for a, b in zip(p, home)), ease))
            if i and math.hypot(p[0] - rows[i - 1][1][0], p[2] - rows[i - 1][1][2]) > 0.3:
                y = math.degrees(math.atan2(rows[i - 1][1][0] - p[0], rows[i - 1][1][2] - p[2]))
                y = self._near_turn(who, y)
                turn.append((rows[i - 1][0] - at + 0.16, (0, y, 0), "ease-out"))
                turn.append((t - at, (0, y, 0), "linear"))
        if turn:
            stands = self._stands_turned(who)
            turn = [(q, (0, round(v[1] - stands, 2), 0), e) for q, v, e in turn]
            before = self.__dict__.setdefault("_look_way", {}).get((who, "was"), turn[0][1])
            turn = [(0, before, "linear"), *turn]
            self._look_way[(who, "was")] = turn[-1][1]
        self.move(who, at, keys, turn=turn or None, hover={})
        for name in lift:
            base = next(b for b in self.bindings if b["id"] == name)["offset"]
            self.move(name, at, [(t - at, tuple(float(q) for q in (p[0] - base[0], p[1] - 3 + HOLD + (0.25 if i % 2 else 0) - base[1], p[2] - base[2])), ease) for i, (t, p, ease) in enumerate(rows)])

    def _stands_turned(self, who) -> float:
        """How somebody was turned when they were put there; what `move` turns comes on top of it."""
        return float(next((a["rotation"][1] for a in self.actors if a["binding"] == who and a.get("rotation")), 0.0))

    def _near_turn(self, who, y) -> float:
        """The same direction, the short way round from where they look now."""
        q = self.__dict__.setdefault("_look_way", {})
        last = q.get(who, y)
        q[who] = last + (y - last + 180) % 360 - 180
        return round(q[who], 2)

    def steals(self, who, what, grab, begin=0.0, frm=None) -> float:
        """SOMEBODY STEALS IT: they tiptoe from `frm` (else from where they stand) to the thing `what`, a place such as `s.treasure` gives, take hold of it at `grab`, it sticks and wobbles, then they have it over their head and grin. Returns when
        they have it, 0.5 s after `grab`. Then `s.carries`, `s.caught`, `s.flees`."""
        a, g = self.time(begin), self.time(grab)
        E = np.array(self._place_at(what, a), float)
        P = np.array(frm or self._place_at(who, a), float)
        P[1] = E[1] + 3
        d = np.array((P[0] - E[0], 0, P[2] - E[2]))
        d = d / (np.linalg.norm(d) or 1.0)
        by = np.array((E[0], E[1] + 3, E[2])) + d * 3.6
        if g - a < 0.6:
            raise FlameError(f"'{who}' has no time to sneak up.", "too-short", fix="Leave at least 0.6 s between `begin` and `grab`.")
        n = max(2, round((g - 0.18 - a) / 0.35))
        rows = [(a + (g - 0.18 - a) * i / n, tuple(P + (by - P) * i / n - (0, 0.28 if i < n else 0, 0)), "linear") for i in range(n + 1)]
        self._walks(who, a, rows)
        self._plays(who, [(t, f"sneak-{i % 2 + 1}", "ease-in-out", "focus") for i, (t, _, _) in enumerate(rows[:-1])] + [(g - 0.15, "ready", "ease-in-out", "grin"), (g, "grab", "back-out", "grin"), (g + 0.23, "bend", "ease-in-out", "grin"), (g + 0.5, "hold", "back-out", "grin")])
        up = by - E
        keys = [(0, (0, 0, 0)), (0.08, (0, 0.3, 0.1)), (0.14, (0, 0, 0)), (0.20, (0, 0.35, 0.1)), (0.23, (0, 0.1, 0)), (0.36, (float(up[0]) * 0.35, HOLD * 0.42, float(up[2]) * 0.35), "ease-in"), (0.5, (float(up[0]), HOLD, float(up[2])), "back-out")]
        self.move(what, g, keys)
        return g + 0.5

    def carries(self, who, what, at, to, seconds=1.2) -> float:
        """They walk off with it over their head, to a place on the ground."""
        t = self.time(at)
        A, B = np.array(self._place_at(who, t), float), np.array((to[0], to[1] + 3, to[2]), float)
        n = max(2, round(seconds / 0.25))
        rows = [(t + seconds * i / n, tuple(A + (B - A) * i / n), "linear") for i in range(n + 1)]
        self._walks(who, t, rows, (what,))
        self._plays(who, [(q, f"carry-{i % 2 + 1}", "ease-in-out", "grin") for i, (q, _, _) in enumerate(rows[:-1])] + [(t + seconds, "hold", "ease-out", "grin")])
        return t + seconds

    def caught(self, who, what, at, by, drop=None, roar=None) -> float:
        """A shadow falls on them: they stop, look round and up at `by` (a place, such as the head of a beast) with wide eyes, and at `roar` (else 0.5 s later) the thing flies out of their hands, turns over once and lands at `drop` (else where it stood). They cower.
        Returns when they can run, 0.75 s after the roar."""
        t = self.time(at)
        r = self.time(roar) if roar is not None else t + 0.5
        A, B = np.array(self._place_at(who, t), float), np.array(by, float)
        y = self._near_turn(who, math.degrees(math.atan2(A[0] - B[0], A[2] - B[2])))
        rel = (0, round(y - self._stands_turned(who), 2), 0)
        was = self.__dict__["_look_way"].get((who, "was"), rel)
        self._look_way[(who, "was")] = rel
        home = next(b for b in self.bindings if b["id"] == who)["offset"]
        here, back = A - home, (A - B) * (1, 0, 1)
        back = back / (np.linalg.norm(back) or 1.0) * 2.4
        k = lambda v: tuple(float(q) for q in v)
        self.move(who, t, [(0, k(here)), (r + 0.1 - t, k(here)), (r + 0.32 - t, k(here + back), "ease-out"), (r + 0.75 - t, k(here + back * 1.1))], turn=[(0, was, "linear"), (0.26, rel, "back-out"), (r + 0.75 - t, rel, "linear")], hover={})
        self._plays(who, [(t, "hold", "smooth", "wide"), (t + 0.26, "hold-look", "back-out", "wide"), (r, "hold-look", "smooth", "wide"), (r + 0.12, "fright", "expo-out", "shout"), (r + 0.35, "cower", "back-out", "closed"), (r + 0.75, "flinch", "ease-in-out", "wide")])
        base = np.array(next(b for b in self.bindings if b["id"] == what)["offset"], float)
        now = np.array(self._place_at(what, r), float)
        end = np.array(drop, float) if drop is not None else base
        self.move(what, r + 0.1, [(0, k(now - base)), (0.30, k((now + end) / 2 - base + (0, 7, 0)), "ease-out"), (0.72, k(end - base), "ease-in"), (0.86, k(end - base + (0, 0.7, 0)), "ease-out"), (1.0, k(end - base), "ease-in")],
                  turn=[(0, (0, 0, 0), "linear"), (0.72, (-360, 0, 0), "linear"), (0.86, (-360, 0, 9), "ease-out"), (1.05, (-360, 0, -6), "ease-in-out"), (1.25, (-360, 0, 0), "ease-in-out")])
        self.dust(r + 0.82, k(end), 9, 8, (6, 16), 0.7)
        return r + 0.75

    def flees(self, who, at, to, seconds=1.4) -> float:
        """They run for their life, arms in the air."""
        t = self.time(at)
        A, B = np.array(self._place_at(who, t), float), np.array((to[0], to[1] + 3, to[2]), float)
        n = max(2, round(seconds / 0.17))
        rows = [(t + seconds * i / n, tuple(A + (B - A) * i / n), "linear") for i in range(n + 1)]
        self._walks(who, t, rows)
        self._plays(who, [(q, f"panic-{i % 2 + 1}", "ease-in-out", "shout") for i, (q, _, _) in enumerate(rows)])
        return t + seconds

    def burnt(self, who, at, crumble=None, blast=None, deep=0.0) -> float:
        """THE FIRE HAS THEM: at `at` it jolts them, they stagger on and beat about with their arms; at `blast` (0.45 s later) they are gone in it and a black figure stands in their place, smoking, embers in its cracks, two white eyes that look about. At `crumble` it falls to ash. Put
        `power.finish` or `s.explosion` at `blast`. `deep` = the depth of the crater that opens under them. Returns `crumble`."""
        t = self.time(at)
        b = self.time(blast) if blast is not None else t + 0.45
        c = self.time(crumble) if crumble is not None else b + 2.0
        n = max(1, round((b - t - 0.08) / 0.13))
        self._plays(who, [(t, "panic-1", "smooth", "shout"), (t + 0.07, "burnt", "expo-out", "shout"), *((t + 0.07 + (b - t - 0.07) * (i + 1) / n, f"burnt-{i % 2 + 1}", "ease-in-out", "shout") for i in range(n))])
        P = np.array(self._place_at(who, t), float)
        y = self.__dict__.setdefault("_look_way", {}).get(who, 180.0)
        home, w = next(q for q in self.bindings if q["id"] == who)["offset"], math.radians(y)
        on = np.array((-math.sin(w), 0.0, -math.cos(w)))  # the way they were running
        self.move(who, t, [(0, tuple(P - home)), (0.10, tuple(P - home + on * 0.9), "expo-out"), (b - t, tuple(P - home + on * 2.0), "linear")], hover={})
        for a in self.actors:
            if a["binding"] == who:
                a["visible"] = [a["visible"][0], round(b + 0.03, 3), *a["visible"][2:]]
        ash, body = "#17130F", _bodies()
        look = {**body["toast"], "Neck": [-4, -42, 0]}
        eye = [dict(joint="Neck", size=(0.3, 0.42, 0.12), offset=(q * 0.28, 0.12, -0.62), color="#FFFFFF", glow=1.6) for q in (-1, 1)]
        glow = [dict(joint=j, size=(0.3, 0.3, 0.1), offset=o, color="#FF7A14", glow=2.0) for j, o in (("Waist", (0.6, 0.5, -0.54)), ("Waist", (-0.5, -0.1, -0.54)), ("Waist", (0.2, -0.4, -0.54)), ("LeftKnee", (0.1, 0.2, -0.54)), ("RightHip", (-0.2, -0.3, -0.54)))]
        G = (float(P[0]), float(P[1]) - deep, float(P[2]))   # their middle
        n = f"{who}-burnt"
        self.victim(n, G, c + 0.02 - b, start=b, pose=body["toast"], color=ash, floats=0, turn=(0, y, 0), wears=eye + glow, **{k: ash for k in ("head", "torso", "arms", "hands", "legs", "feet")})
        mid = b + 0.62 * (c - b)
        self.react(n, [(b, body["toast"]), (mid, body["toast"]), (min(c - 0.1, mid + 0.2), look, "ease-in-out"), (c - 0.05, look)])
        F, foot, blocky = (G[0], G[1] + 1.6, G[2]), (G[0], G[1] - 1.6, G[2]), self.style_name == "voxel"
        if blocky:
            self.cubes(b + 0.6, F, ["#3A3632", "#24211F", "#6A625A"], 40, (0.35, 0.95), (3, 7), 1.0, -9, (0.6, 1.0), 0.8, False, 24, None, max(0.1, c - b - 1.2), name="smoulder")
            self.cubes(c + 0.02, foot, [ash, "#2A2420", "#0C0A08"], 60, (0.35, 1.1), (8, 26), 0.6, 46, (1.0, 1.6), 1.6, False, floor=G[1] - 2.9, name="ash")
        else:
            self.smoke(b + 0.4, max(0.3, c - b - 0.4), F, "plume", 4, color="#4A4542", opacity=0.5, count=30)
            self.debris(c + 0.02, foot, 60, (0.2, 0.7), (6, 20), 0.6, 46, (1.0, 1.6), G[1] - 2.9, 1.4, colors=[ash, "#2A2420", "#0C0A08"])
            self.dust(c, foot, 8, 10, (4, 12), 1.0, color="#3A3430")
        self.shake(c, 0.4, 0.3)
        return c
