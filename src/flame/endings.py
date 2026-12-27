"""What lies on the ground and how things go. Mixed into `flame.kit.Scene` and run on every scene when it is saved, so no scene has to think of it:
where the ground opens, nothing stays hanging in the air over the hole, and nothing solid simply fades out where it stands."""
from __future__ import annotations

import copy
import math

import numpy as np

from .choreo import pit_depth
from .xform import euler_yxz

SOLID = {"Glass", "ClearGlass", "Ice", "Slate", "Basalt", "Rock", "Granite", "Metal", "SmoothPlastic", "Plastic", "DiamondPlate", "CrackedLava", "Wood", "WoodPlanks", "Concrete", "Plaster"}
CRACKS = ("veins", "scar", "crack", "scorch")  # marks of a blow: once there is a crater they have done their work
AFTER = 1.0  # seconds such a mark may still burn round a crater


def is_track(v) -> bool:
    return isinstance(v, list) and len(v) > 0 and all(isinstance(q, list) and len(q) >= 2 and isinstance(q[0], (int, float)) for q in v)


def at(track, x: float):
    """What raw keys are worth at a moment: numbers, lists of numbers or colours."""
    from .kit import mix
    if not is_track(track):
        return track
    if x <= track[0][0]:
        return track[0][1]
    for a, b in zip(track, track[1:]):
        if x <= b[0]:
            k = (x - a[0]) / max(1e-6, b[0] - a[0])
            if isinstance(a[1], str):
                return mix(a[1], b[1], k)
            return [round(p + (q - p) * k, 4) for p, q in zip(a[1], b[1])] if isinstance(a[1], (list, tuple)) else round(a[1] + (b[1] - a[1]) * k, 4)
    return track[-1][1]


def window(track, a: float, b: float):
    """The part of a key list between two moments, with its own clock."""
    if not is_track(track):
        return track
    if b - a < 1e-3:
        return [[0, at(track, a)]]
    return [[0, at(track, a), *next((q[2:] for q in reversed(track) if q[0] <= a), [])], *([round(q[0] - a, 4), *q[1:]] for q in track if a + 2e-3 < q[0] < b - 2e-3), [round(b - a, 4), at(track, b)]]


def wide(size) -> float:
    """The widest a flat picture ever gets."""
    big = lambda v: max(v) if isinstance(v, (list, tuple)) else v
    return max(big(q[1]) for q in size) if is_track(size) else big(size)


def fading(l: dict) -> float | None:
    """The moment from which a layer only gets fainter until it is gone, or None."""
    o = l.get("opacity")
    if not is_track(o) or len(o) < 2 or o[-1][1] > 0.02 or o[-1][0] < l.get("durationSeconds", 0) - 0.05:
        return None
    i = len(o) - 1
    while i > 0 and o[i - 1][1] > o[i][1]:
        i -= 1
    return o[i][0]


def flat(l: dict) -> bool:
    r = l.get("rotation", [0, 0, 0])
    return l["kind"] == "card" and not l.get("faceCamera") and abs(r[0]) < 8 and abs(r[2]) < 8


def solid(l: dict) -> bool:
    return l["kind"] == "shape" and l.get("material", "SmoothPlastic") in SOLID and not l.get("skin") and l.get("blend", "alpha") == "alpha" and not l.get("faceCamera")


class Endings:
    """Mixed into `flame.kit.Scene`."""

    @staticmethod
    def _icy(p) -> bool:
        """Is this the colour of ice? Then what is made of it melts."""
        r, g, b = (int(p.main[i:i + 2], 16) for i in (1, 3, 5))
        return b > 225 and g > 180 and 70 < r < 215

    def _tinted(self, colors, p):
        """The palette a list of colours stands for: its middle one, else the scene's own."""
        return self.palette(colors[len(colors) // 2]) if colors else p

    def _melting(self, size, T, out, icy) -> list:
        """The last keys of something that stands on the ground. Ice slumps, runs out wide and is gone; everything else draws back into the ground."""
        w, h, d = size
        if icy:
            return [[T - out, [w, h, d], "ease-in"], [T - out * 0.45, [w * 1.10, h * 0.42, d * 1.10], "ease-in-out"], [T - out * 0.12, [w * 1.22, h * 0.05, d * 1.22]], [T, [w * 0.7, h * 0.01, d * 0.7]]]
        return [[T - out, [w, h, d], "back-in"], [T, [w * 0.3, h * 0.01, d * 0.3]]]

    def puddle(self, at, seconds, where, size=8, palette="frost") -> None:
        """The water that melting ice leaves: it runs out from under it, shines, and dries up toward its middle."""
        p, T = self.palette(palette), float(seconds)
        from .kit import mix
        art = self.flipbook("liquid-lake", 512, 4, 2.4, [mix(p.dark, "#000000", 0.6), mix(p.dark, "#000000", 0.2), mix(p.dark, p.main, 0.5), p.hot], loop=True, rings=2.0)
        self.add("card", at, T, _over(where, 0.05), "puddle", asset=art, blend="alpha", size=[[0, [size * 0.35] * 2, "ease-out"], [T * 0.55, [size] * 2, "ease-in"], [T, [size * 0.45] * 2]], opacity=[[0, 0], [T * 0.25, 0.9], [T * 0.75, 0.85], [T, 0]], brightness=1.5, importance=5)

    # ---- where the ground opens --------------------------------------------------------------------------------------
    def _ground_opens(self, t, where, r, depth, before, line=None, until=None) -> None:
        """A block says that it opened the ground: every layer from `before` on belongs to the hole itself."""
        self.__dict__.setdefault("_pits", []).append({"t": t, "until": until, "at": self._spot(where), "r": r, "depth": depth, "own": {l["id"] for l in self.layers[before:]}, "line": line})

    def _still_place(self, l) -> list | None:
        """Where a layer stands, if it stands still in the world."""
        b, o = l.get("binding", "root"), l.get("offset", [0, 0, 0])
        if b == "root":
            return list(o)
        q = next((q for q in self.bindings if q["id"] == b), None)
        if not q or q.get("parent") != "root" or q.get("rotation") or any(m["kind"] == "path" and m.get("binding") == b for m in self.layers):
            return None
        return [x + y for x, y in zip(q.get("offset", [0, 0, 0]), o)]

    @staticmethod
    def _inside(h, x, z) -> float:
        """How far inside a hole a place is: 0 in its middle, 1 at its rim."""
        if h["line"]:
            (ax, _, az), (bx, _, bz), half = h["line"]
            L = (bx - ax) ** 2 + (bz - az) ** 2
            u = ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / max(L, 1e-6)
            if not 0 < u < 1:
                return 9.0
            return math.hypot(x - ax - u * (bx - ax), z - az - u * (bz - az)) / max(half * math.sqrt(4 * u * (1 - u)), 1e-6)
        return math.hypot(x - h["at"][0], z - h["at"][2]) / max(h["r"], 1e-6)

    def _span(self, l) -> tuple:
        t = self.time(l.get("startMarker", "start")) + l.get("offsetSeconds", 0)
        return t, t + l.get("durationSeconds", 0)

    def _over_holes(self) -> None:
        for h in self.__dict__.get("_pits", []):
            for l in list(self.layers):
                if l["id"] in h["own"] or l.get("sunken") or l["kind"] not in ("card", "shape"):
                    continue
                t0, t1 = self._span(l)
                if t1 < h["t"] + 0.25 or (h["until"] is not None and t0 > h["until"] - 0.1):
                    continue
                p = self._still_place(l)
                if p is None or not -4.0 < p[1] - h["at"][1] < 1.2:
                    continue
                if flat(l):
                    self._card_over(l, h, p, t0, t1)
                elif solid(l):
                    self._shape_over(l, h, p, t0, t1)
        for h in self.__dict__.get("_torn", []):  # plates that reared up and lie broken: the drawing on the old floor is not whole on top of them
            for l in list(self.layers):
                if l["kind"] != "card" or l.get("sunken") or not flat(l) or not any(l["id"].startswith(k) for k in CRACKS):
                    continue
                (t0, t1), p = self._span(l), self._still_place(l)
                if p is None or t1 < h["t"] + 0.1 or abs(p[1] - h["at"][1]) > 1.2 or math.hypot(p[0] - h["at"][0], p[2] - h["at"][2]) > h["r"]:
                    continue
                if t0 < h["t"] - 0.02:
                    self._blown(l, h["t"] - t0)
                else:
                    self._hurry(l, 0.55)

    def _card_over(self, l, h, p, t0, t1) -> None:
        """A picture that lies on the floor where the floor is gone. What reaches beyond the hole goes on round it and is broken off at the rim; the rest goes with the ground."""
        R, r = wide(l["size"]) / 2, h["r"]
        d = math.hypot(p[0] - h["at"][0], p[2] - h["at"][2])
        if h["line"]:
            if t0 < h["t"] - 0.02 and self._inside(h, p[0], p[2]) < 1:
                self._blown(l, h["t"] - t0)
            return
        if d > R + r * 0.9 or t1 - max(t0, h["t"]) < 0.5 and any(k in l["id"] for k in ("ring", "wave", "ripple")):
            return
        c = h["t"] - t0
        mark = any(l["id"].startswith(k) for k in CRACKS)
        if R + 1e-6 < d + r * 1.25 or not l.get("asset"):  # it lies all, or nearly all, where the ground opened
            if c > 0.02:
                self._blown(l, c)
            elif d < r:  # drawn after the blow, on the ground that is left: a step of the hole
                o = l.get("offset", [0, 0, 0])
                l["offset"] = [o[0], round(o[1] - h["depth"] * pit_depth(d / r if R < 0.5 * r else min(0.99, (R + d) / r)) + 0.1, 3), o[2]]
                l["sunken"] = round(h["depth"], 3)
            return
        if c > 0.02:  # the picture as it was goes, and what is left of it round the hole stays
            rest = copy.deepcopy(l)
            rest["id"] = self._name(f"{l['id']}-round")
            rest["offsetSeconds"] = round(rest.get("offsetSeconds", 0) + c, 4)
            D = l["durationSeconds"]
            for k, v in l.items():
                if is_track(v) and k != "path":
                    rest[k] = window(v, c, D)
            rest["durationSeconds"] = round(D - c, 4)
            if l["id"] in self.low:
                self.low[rest["id"]] = dict(self.low[l["id"]])
            self._cut_off(l, c)
            self.layers.insert(self.layers.index(l) + 1, rest)
            l = rest
        self._hollow(l, h, p, R)
        if mark:
            self._hurry(l)

    def _hurry(self, l, most=AFTER) -> None:
        """A mark on broken ground cools and is gone in `most` seconds."""
        if l["durationSeconds"] > most:
            q = most / l["durationSeconds"]
            for k, v in l.items():
                if is_track(v) and k != "path":
                    l[k] = [[round(x[0] * q, 4), *x[1:]] for x in v]
            l["durationSeconds"] = most

    def _hollow(self, l, h, p, R) -> None:
        """The same picture with a torn hole in it where the ground is open."""
        whole = next((a for a in self.assets.values() if a["id"] == l["asset"]), None)
        if whole is None:
            return
        M = euler_yxz([float(x) for x in l.get("rotation", [0, 0, 0])])
        a = math.radians(at(l["spin"], l["durationSeconds"])) if "spin" in l else 0.0
        X, Z = M[:, 0] * math.cos(a) - M[:, 2] * math.sin(a), M[:, 0] * math.sin(a) + M[:, 2] * math.cos(a)
        to = np.array([h["at"][0] - p[0], 0.0, h["at"][2] - p[2]])
        place = [round(0.5 + float(to @ X) / (2 * R), 2), round(0.5 + float(to @ Z) / (2 * R), 2), round(min(0.49, h["r"] * 1.06 / (2 * R)), 2)]
        key = f"hollow {whole['id']} {place}"
        if key not in self.assets:
            self.assets[key] = {**copy.deepcopy(whole), "id": self._name(f"{whole['id']}-rim"), "hollow": place}
        l["asset"] = self.assets[key]["id"]

    def _cut_off(self, l, c) -> None:
        for k, v in list(l.items()):
            if is_track(v) and k != "path":
                l[k] = window(v, 0, c)
        l["durationSeconds"] = round(c, 4)

    def _blown(self, l, c, out=0.14) -> None:
        """It is thrown apart by the blow: in a few frames it springs wider and is gone."""
        self._cut_off(l, c)
        big = lambda v: [round(x * 1.18, 4) for x in v] if isinstance(v, (list, tuple)) else round(v * 1.18, 4)
        for k in ("size", "opacity"):
            v = l.get(k, 1)
            v = v if is_track(v) else [[0, v]] + ([[round(c, 4), v]] if c > 1e-3 else [])
            l[k] = [*v[:-1], [*v[-1][:2], "ease-out"], [round(c + out, 4), big(v[-1][1]) if k == "size" else 0]] if len(v) > 1 else [[0, v[0][1]], [round(c + out, 4), big(v[0][1]) if k == "size" else 0]]
        l["durationSeconds"] = round(c + out, 4)

    def _footprint(self, l) -> float:
        """How wide something stands on the ground, in studs."""
        s = l["size"]
        s = np.max([np.broadcast_to(np.array(q[1], float), (3,)) for q in s], axis=0) if is_track(s) else np.broadcast_to(np.array(s, float), (3,))
        whole = next((a for a in self.assets.values() if a["id"] == l.get("asset")), None)
        if not whole:
            return float(max(s[0], s[2]))
        box = self._box(whole)
        return float(max(s[0] * box[0], s[2] * box[2]))

    def _shape_over(self, l, h, p, t0, t1) -> None:
        """Something solid that stands where the ground opened. If it stood there before, it falls in with the ground; if it comes with the blow or after, it stands on the steps of the hole."""
        move = l.get("move")
        end = at(move, l["durationSeconds"]) if move else [0, 0, 0]
        q = self._inside(h, p[0] + end[0], p[2] + end[2])
        low = h["depth"] * (pit_depth(q) if not h["line"] else 1.0 if q < 0.9 else 0.0)
        if low <= 0 or self._footprint(l) > 1.6 * h["r"]:
            return
        c, D = h["t"] - t0, l["durationSeconds"]
        if c < 0.05:
            o = l.get("offset", [0, 0, 0])
            l["offset"], l["sunken"] = [o[0], round(o[1] - low, 3), o[2]], round(h["depth"], 3)
            return
        fall = min(math.sqrt(2 * low / 140.0) + 0.05, D - c - 0.02)
        keys = window(move, 0, c) if is_track(move) else [[0, [0, 0, 0]], [round(c, 4), [0, 0, 0]]]
        here = keys[-1][1]
        l["move"] = [*keys[:-1], [round(c, 4), here, "ease-in"], [round(c + fall, 4), [here[0], round(here[1] - low, 3), here[2]]], [round(D, 4), [here[0], round(here[1] - low, 3), here[2]]]]

    # ---- how things go -----------------------------------------------------------------------------------------------
    def _loose(self) -> None:
        """What breaks lands on the ground, and falls into a hole that is there or opens later."""
        floor = self.set.get("floor") if "water" not in self.set else None
        for l in self.layers:
            if l["kind"] not in ("debris", "fracture") or l.get("gravity", 1) <= 0:
                continue
            t = self._span(l)[0]
            p = self._still_place(l)
            if p is None and l["kind"] == "fracture" and l.get("binding") in {a.get("binding") for a in self.actors}:
                p = [x + y for x, y in zip(self._place_at(l["binding"], t), l.get("offset", [0, 0, 0]))]
            if p is None:
                continue
            if l["kind"] == "fracture" and l.get("floor") is None and floor is not None and p[1] >= 0:
                l["floor"] = round(0.1 - p[1], 3)
            if l.get("floor") is None or "hole" in l:
                continue
            near = [h for h in self.__dict__.get("_pits", []) if not h["line"] and (h["until"] is None or t < h["until"] - 0.2)]
            for h in sorted(near, key=lambda h: self._inside(h, p[0], p[2]))[:1]:
                l["hole"] = [round(h["at"][0] - p[0], 3), round(h["at"][2] - p[2], 3), round(h["r"], 3), round(h["depth"], 3), round(max(0.0, h["t"] - t), 3)]

    def _goes(self) -> None:
        """Nothing solid only turns see-through: it shrinks as it goes, and what stands on the ground goes down into it. A picture on the floor draws together while it fades."""
        for l in self.layers:
            f, D = fading(l) if l["kind"] in ("card", "shape") else None, l.get("durationSeconds", 0)
            if f is None or D - f < 0.12 or D < 0.6 or l.get("flash"):
                continue
            size, last = l["size"], at(l["size"], D)
            then = at(size, f)
            big = lambda v: max(v) if isinstance(v, (list, tuple)) else v
            if big(last) < 0.85 * big(then) or big(then) <= 0:
                continue
            if solid(l):
                k = [0.35] * 3
            elif flat(l) and (l.get("offset") or [0, 0, 0])[1] < 1.5 and big(last) < 1.12 * big(at(size, D * 0.5)):
                k = 0.72
            else:
                continue
            f = max(f, D - 0.8)
            then = at(size, f)
            to = [round(x * (k[i] if isinstance(k, list) else k), 4) for i, x in enumerate(then)] if isinstance(then, (list, tuple)) else round(then * (k[0] if isinstance(k, list) else k), 4)
            before = window(size, 0, f) if is_track(size) and f > 1e-3 else [[0, then], [round(f, 4), then]] if f > 1e-3 else [[0, then]]
            l["size"] = [*before[:-1], [before[-1][0], then, "ease-in"], [round(D, 4), to]]

    def _drains(self) -> None:
        """A simulated liquid over an open crater has no floor to run out on: it falls in."""
        by = {a["id"]: a for a in self.assets.values()}
        for l in self.layers:
            a = by.get(l.get("asset")) if l["kind"] == "liquid" else None
            c = self._still_place(l) if a and a["recipe"] == "liquid-flow" and a["params"].get("floor", 1) else None
            if c is None:
                continue
            t0, t1 = self._span(l)
            for h in self.__dict__.get("_pits", []):
                if h["t"] < t0 + 0.5 * (t1 - t0) and (h["until"] is None or h["until"] > t0) and self._inside(h, c[0], c[2]) < 0.9 and abs(c[1] - h["at"][1]) < 1.5:
                    q = {k: v for k, v in a["params"].items()}
                    l["asset"] = self.asset("liquid-flow", **{**q, "floor": 0})
                    break

    def _tidy_ground(self) -> None:
        if self.__dict__.get("_tidied"):
            return
        self._tidied = True
        self._over_holes()
        self._drains()
        self._loose()
        self._goes()


def _over(where, dy):
    from .kit import _up
    return _up(where, dy)


def stickers(data: dict) -> list[str]:
    """Big flat pictures that somebody drew for this effect and that simply lie on the floor or stand in the air: seen from anywhere but the front they are paper. Flame's own light, rings and cracks
    are meant to be flat and don't count."""
    own = {a["id"] for a in data.get("assets", []) if str(a.get("source", "")).startswith("art/")}
    big = lambda v: max((max(k[1]) if isinstance(k[1], (list, tuple)) else k[1] for k in v)) if isinstance(v, (list, tuple)) and v and isinstance(v[0], (list, tuple)) else max(v) if isinstance(v, (list, tuple)) else v
    out, seen = [], set()
    for l in data["layers"]:
        a, D = l.get("asset"), l.get("durationSeconds", 0)
        if l["kind"] != "card" or a not in own or a in seen or l.get("blend", "alpha") == "additive":
            continue
        S = big(l.get("size", 0))
        if flat(l) and S >= 8 and D >= 0.35 or not flat(l) and S >= 14 and D >= 1.2:
            seen.add(a)
            out.append(f"{l['id']} is one picture, {S:g} studs wide, {'on the floor' if flat(l) else 'in the air'} for {D:.1f} s")
    return out


def hanging(data: dict) -> list[str]:
    """What is wrong with the ground and the endings of a finished effect, for `flame check` and for tests: pictures over a hole, solid things standing on nothing or only fading."""
    marks = {m["id"]: m["time"] for m in data.get("markers", [])}
    holes = (data.get("preview", {}).get("set", {}).get("floor") or {}).get("holes", [])
    rims = {a["id"] for a in data.get("assets", []) if a.get("hollow")}
    out = []
    for l in data["layers"]:
        if l["kind"] not in ("card", "shape") or l.get("flash"):
            continue
        t0 = marks.get(l.get("startMarker", "start"), 0) + l.get("offsetSeconds", 0)
        D, f = l.get("durationSeconds", 0), fading(l)
        if solid(l) and f is not None and D > 0.6 and D - f > 0.12:
            big = lambda v: max(v) if isinstance(v, (list, tuple)) else v
            if big(at(l["size"], D)) > 0.9 * big(at(l["size"], f)):
                out.append(f"{l['id']} is solid and only fades out: let it shrink, melt or sink")
        o = l.get("offset", [0, 0, 0])
        if l.get("binding", "root") != "root" or l.get("sunken") or l.get("asset") in rims or not (flat(l) or solid(l)):
            continue
        for h in holes:
            opens = next((k[0] for k in h["radius"] if k[1] > 0.5), None)
            shut = next((k[0] for k in reversed(h["radius"]) if k[1] > 0.5), 0)
            over = min(t0 + D, shut) - max(t0, opens or 0)
            r = max(k[1] for k in h["radius"]) * 0.93
            m = at(l["move"], D) if "move" in l else [0, 0, 0]
            if opens is None or over < 0.5 or abs(o[1] + m[1]) > 1.2 or math.hypot(o[0] + m[0] - h["at"][0], o[2] + m[2] - h["at"][1]) > 0.7 * r or any(k in l["id"] for k in ("crater", "gate", "upheaval", "chasm", "void-")):
                continue
            out.append(f"{l['id']} hangs over the open crater for {over:.1f} s")
            break
    return out
