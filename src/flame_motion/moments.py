"""What there is to see and hear in a finished shot: where every blow lands, which way and how hard, every foot that comes down, every slide,
every swing with the road its tip takes. Found in the movement itself, so that an effect or a sound hung on it always fits the body.

`moments(shot)` gives plain dicts, sorted by time, in studs and seconds of the scene (Roblox axes: up is Y, forward is -Z):

    kind    hit, slap, blocked, clash, wall, stab, stuck, scrape, clinch, throw, catch, press, unfold, ...: what the shot was told to do
            step, land, fall, slide, swing: what the movement does by itself
            thread: a taut line and where its ends are all the time;  string, snap, fuse: it is shot out, it parts, it burns away;  burn: a blade, hand or foot on fire;  stroke: a sweep that hangs in the air
    t, until    when, and for something that lasts how long
    at          where: the place they touch
    way         which way the blow or the body went, normal = straight out of the surface it met
    power       0.2 a step, 1 a clean blow, 2 as hard as it gets;  speed = studs a second just before
    who, on     whose it was, who took it;  with = the hand, foot or blade;  surface = colour of the set there, made = what it is made of, if the set says so
    path        for a swing or a slide: [(seconds, inner place, outer place), ...], close enough together to draw a trail through
    burning     how strongly the blade or limb is on fire that did it
"""
from __future__ import annotations

import math

import numpy as np

from flame.motion import R15, forward
from flame.xform import CF, euler_yxz, slerp_matrix, unit

from . import split
from .kit import BLUNT
from .solid import AT, HALF, JOINTS

HEARD = set("hit slap press blocked clash wall slam breach step land stomp fall slide scrape stab stuck clatter clinch hook catch throw strain unfold burn ignite sever ashes split wound engine skid crash steam charge cut launch fly string snap fuse blast stroke impact swing".split())  # what Flame Audio knows by name
ENDS = {"right-hand": "RightWrist", "left-hand": "LeftWrist", "right-foot": "RightAnkle", "left-foot": "LeftAnkle"}
FAST = {"hand": 21.0, "foot": 23.0, "blade": 30.0}  # studs a second past the body from which on a swing leaves a trace
MET = {"hit", "slap", "blocked", "clinch", "hook", "catch", "throw", "press"}
KICKS = {"kick", "round", "front", "side", "low", "spin", "lunge-kick", "sweep", "knee", "axe-kick", "spin-kick", "stomp"}
BLADED = {"cut", "thrust", "stab", "down", "up", "across", "back"}
SET = {"stab", "stuck", "scrape", "wall"}
BLOWS = ("hit", "clash", "cut", "press", "blocked", "parry", "sever", "stab", "slam")


def _v(p) -> list[float]:
    return [round(float(x), 3) for x in p]


class _Look(str):
    """The colour of a surface, and what it is made of when the set says so: f.box(..., made="carpet")."""

    made = None


def _look(p: dict) -> _Look:
    c = _Look(p["color"])
    c.made = p.get("made")
    return c


class _Set:
    """The surfaces of the set, to ask what is where."""

    def __init__(self, shot):
        ps = [p for p in shot.fight.props if p.get("tag") not in shot.without]
        self.C = np.array([p["position"] for p in ps], float).reshape(-1, 3)
        self.R = np.array([euler_yxz(p["rotation"]) for p in ps]).reshape(-1, 3, 3)
        self.H = np.array([p["size"] for p in ps], float).reshape(-1, 3) / 2
        self.color = [_look(p) for p in ps]

    def floor(self, p) -> tuple[float, str | None]:
        """How high the ground is under a place, and its colour."""
        best = (0.0, None)
        if len(self.C):
            q = np.einsum("wji,wj->wi", self.R, p - self.C)
            top = self.C[:, 1] + self.H[:, 1]
            under = (np.abs(q[:, 0]) <= self.H[:, 0]) & (np.abs(q[:, 2]) <= self.H[:, 2]) & (top <= p[1] + 0.5)
            if under.any():
                k = int(np.where(under, top, -1e9).argmax())
                best = (float(top[k]), self.color[k])
        return best

    def wall(self, p, way=None, high: float = 0.0):
        """The nearest upright surface: (place on it, straight out of it, how far, colour, how much of it there is from that place to its nearest edge).
        way = where somebody flies: only a side that stands against the flight counts, never the narrow side of a house that happens to be near.
        high = how much room is wanted round the place: it moves in from the edge as far as the surface allows, so that no crater hangs in the air."""
        if not len(self.C):
            return None
        q = np.einsum("wji,wj->wi", self.R, p - self.C)
        best, D = None, np.abs(q) - self.H
        away = np.linalg.norm(np.maximum(D, 0), axis=1) + np.minimum(D.max(1), 0) + np.where(self.H[:, 1] > 0.9, 0, 1e9)
        for k in np.argsort(away)[:16]:
            if away[k] > 1e8:
                break
            R, h, d, far = self.R[k], self.H[k], D[k], float(away[k])
            for ax in ((0, 1, 2) if way is not None else (int(d.argmax()),)):
                sign = float(np.sign(q[k][ax]) or 1.0) if way is None else -float(np.sign(R[:, ax] @ way) or 1.0)
                n = R[:, ax] * sign
                if abs(n[1]) > 0.5 or way is not None and n @ way > -0.5 * np.linalg.norm(way):
                    continue
                size = np.delete(h, ax)
                # a flight ends on something as big as a body; a door frame or a post in front of the wall does not take it
                worst = far if way is None else far + abs(q[k][ax] * sign - h[ax]) + min(1.5, max(0.0, high - float(size.min())))
                if best is None or worst < best[0]:
                    best = worst, k, ax, sign, n, far
        if best is None:
            return None
        _, k, ax, sign, n, far = best
        on = np.clip(q[k], -self.H[k], self.H[k])
        on[ax] = sign * self.H[k][ax]
        for i in range(3):
            if i != ax and high:
                room = max(0.0, self.H[k][i] - high)
                on[i] = np.clip(on[i], -room, room)
        edge = min(float(self.H[k][i] - abs(on[i])) for i in range(3) if i != ax)
        at = self.C[k] + self.R[k] @ on
        if high:  # a door leaf or a poster on the wall is part of it: the hole goes through it and is not hidden behind it
            out = (self.C - at) @ n + np.abs(np.einsum("wji,j->wi", self.R, n) * self.H).sum(1)
            beside = np.maximum(np.abs(np.einsum("wji,wj->wi", self.R, at - self.C)) - self.H, 0).max(1)
            on_it = (out > 0) & (out <= 0.5) & (beside < 1.5)
            at = at + n * (float(out[on_it].max()) if on_it.any() else 0.0)
        return at, n, far, self.color[k], edge


def _nearest(P: dict, p) -> tuple[np.ndarray, float, np.ndarray]:
    """The place on a body closest to p: (place, how far, straight out of the body)."""
    best = (None, 1e9, None)
    for j in JOINTS:
        q, h = P[j].r.T @ (p - P[j].p), HALF[AT[j]]
        c = np.clip(q, -h, h)
        d = float(np.linalg.norm(q - c))
        if d < best[1]:
            if d < 1e-6:  # inside: out through the nearest side
                k = int((np.abs(q) - h).argmax())
                c[k] = math.copysign(h[k], q[k])
                n = P[j].r[:, k] * math.copysign(1, q[k])
            else:
                n = unit(P[j].r @ (q - c))
            best = (P[j].at(c), d, n)
    return best


def _between(shot, a, i: int, x: float) -> tuple[dict, float]:
    """A body on its way from drawing i to the next one, and the time."""
    k = min(i + 1, len(shot.ts) - 1)
    t = shot.ts[i] + (shot.ts[k] - shot.ts[i]) * x
    if x <= 0 or k == i:
        return shot.frames(a, i), t
    if x >= 1:
        return shot.frames(a, k), t
    A, B, f, g = a.rows[i], a.rows[k], a.roots[i], a.roots[k]
    none = CF()
    P = {j: CF(A.get(j, none).p * (1 - x) + B.get(j, none).p * x, slerp_matrix(A.get(j, none).r, B.get(j, none).r, x)) for j in R15}
    return forward(P, root=CF(f.p * (1 - x) + g.p * x, slerp_matrix(f.r, g.r, x)))[1], t


def _tip(a, P: dict, what: str, t: float) -> tuple[np.ndarray, np.ndarray] | None:
    """The inner and the outer edge of what swings."""
    from .fight import blade
    from .kit import WEAPONS
    if what == "blade":
        w, k = a.held(t)
        if not w:
            return None
        f, z = blade(a, P), max(x + s[2] / 2 for s, x, _ in WEAPONS[w][0]) * k
        return f.at((0, 0, -max(0.6, z * 0.45))), f.at((0, 0, -z))
    f = P[ENDS[what]]
    if "foot" in what:  # from the shin to the toes
        return f.at((0, 0.8, 0.0)), f.at((0, -0.15, -0.55))
    return f.at((0, 0.45, 0)), f.at((0, -0.36, 0))


def _swings(shot, a) -> list[dict]:
    out = []
    ts = shot.ts
    for what in (*ENDS, "blade"):
        kind = what.split("-")[-1]
        row = []
        for i, t in enumerate(ts):
            q = _tip(a, shot.frames(a, i), what, t)
            row.append(None if q is None or i in a.whole or any(x <= t + 1e-6 < y for x, y in a.gone) else q[1] - shot.frames(a, i)["Root"].p)
        speed = [0.0 if row[i] is None or row[i + 1] is None else float(np.linalg.norm(row[i + 1] - row[i])) / (ts[i + 1] - ts[i]) for i in range(len(ts) - 1)]
        i = 0
        while i < len(speed):
            if speed[i] < FAST[kind]:
                i += 1
                continue
            k = i
            while k + 1 < len(speed) and speed[k + 1] >= FAST[kind] * 0.7:
                k += 1
            path = []
            for d in range(i, k + 1):
                n = max(2, min(12, math.ceil(speed[d] * (ts[d + 1] - ts[d]) / 0.8)))
                for x in range(n + (d == k)):
                    P, t = _between(shot, a, d, x / n)
                    q = _tip(a, P, what, t)
                    if q:
                        path.append((round(t, 4), _v(q[0]), _v(q[1])))
            top = max(speed[i:k + 1])
            j = i + int(np.argmax(speed[i:k + 1]))
            if len(path) > 2:
                P = [np.array(q[2]) for q in path]
                out.append({"kind": "swing", "t": ts[i], "until": ts[k + 1], "peak": ts[j + 1], "who": a.who.id, "with": what, "speed": round(top, 1), "power": round(min(2.0, top / (FAST[kind] * 2)), 2), "at": _v(P[len(P) // 2]), "way": _v(unit(P[-1] - P[0])) if np.linalg.norm(P[-1] - P[0]) > 1e-3 else [0, 0, -1], "path": path})
            i = k + 1
    return out


def _wound_up(shot, a, swings: list[dict]) -> None:
    """Marks the swings that only draw back for a blow with "wind": what is drawn behind them would stand before the one who strikes, on the wrong side."""
    when = sorted(h["t"] for h in shot.hits if h.get("who") == a.who.id and (h.get("way") or h["id"].startswith(BLOWS)))
    for what in {q["with"] for q in swings}:
        own = sorted((q for q in swings if q["with"] == what), key=lambda q: q["t"])
        real = [max((q for q in own if q["t"] - 0.02 <= t <= q["until"] + 0.1), key=lambda q: q["t"], default=None) for t in when]
        for q in own:
            if not any(q is r for r in real) and any(r is not None and q["t"] < r["t"] and t - q["until"] < 0.45 for r, t in zip(real, when)):
                q["wind"] = True
        if what != "blade":
            continue
        for q in own:  # drawn back, or only carried round, right beside somebody: an arc there looks like a blow that does nothing
            if not any(q is r for r in real) and any(o is not a and not o.absent(q["t"]) and min(np.linalg.norm(shot.frames(o, shot.drawing(q["t"]))["Waist"].p - np.array(k[2])) for k in q["path"]) < 7 for o in shot.acts.values()):
                q["wind"] = True
        for r, t in zip(real, when):  # a swift hand draws back and strikes in one go: only what turns the way of the blow belongs to it
            if r is None or len(r["path"]) < 6:
                continue
            P = r["path"]
            d = [unit(np.subtract(k[2], k[1])) for k in P]
            w = [np.cross(x, y) for x, y in zip(d, d[1:])]
            at = max((i for i in range(len(w)) if P[i][0] < t + 0.01), default=0)
            most = max(range(max(0, at - 7), at + 1), key=lambda i: float(np.linalg.norm(w[i])))
            i = k = most
            while i > 0 and float(w[i - 1] @ w[most]) > 0:
                i -= 1
            while k + 1 < len(w) and float(w[k + 1] @ w[most]) > 0:
                k += 1
            if k + 2 - i >= 3 and (i > 0 or k + 2 < len(P)):
                r["path"] = P[i:k + 2]
                r["t"], r["until"] = P[i][0], P[k + 1][0]
                r["at"], r["peak"] = r["path"][len(r["path"]) // 2][2], min(max(r["peak"], r["t"]), r["until"])
                far = np.subtract(P[k + 1][2], P[i][2])
                r["way"] = _v(unit(far)) if np.linalg.norm(far) > 1e-3 else r["way"]


def _feet(shot, a, S: _Set) -> list[dict]:
    """Feet that come down, feet that slide, a body that meets the floor."""
    out, ts = [], shot.ts
    here = [i not in a.whole and not any(x <= t + 1e-6 < y for x, y in a.gone) for i, t in enumerate(ts)]  # what lies there in two halves takes no steps
    for foot in ("left-foot", "right-foot"):
        F = [shot.frames(a, i)[ENDS[foot]] for i in range(len(ts))]
        h = HALF[AT[ENDS[foot]]]
        low = [f.p[1] - float(np.abs(f.r[1]) @ h) for f in F]
        g = [S.floor(f.p)[0] for f in F]
        on = [low[i] - g[i] < 0.13 for i in range(len(ts))]
        slide = None
        for i in range(1, len(ts)):
            if not here[i] or not here[i - 1]:
                slide = None
                continue
            dt = ts[i] - ts[i - 1]
            v = (F[i].p - F[i - 1].p) / dt
            if on[i] and not on[i - 1]:
                back = max(0, i - 2)
                fall = max(0.0, (max(low[back:i]) - low[i])) / max(dt, ts[i] - ts[back])
                hip = max(0.0, -(shot.frames(a, i)["Root"].p[1] - shot.frames(a, i - 1)["Root"].p[1]) / dt)
                if fall > 2.0:
                    c = S.floor(F[i].p)
                    drop = hip > 7 and not on[i - 1]
                    out.append({"kind": "land" if drop else "step", "t": ts[i], "who": a.who.id, "with": foot, "at": _v((F[i].p[0], c[0], F[i].p[2])), "normal": [0, 1, 0], "way": _v(unit(v * [1, 0, 1])) if np.hypot(v[0], v[2]) > 1 else [0, 0, 0],
                                "speed": round(float(np.linalg.norm(v)), 1), "power": round(float(min(2.0, 0.2 + fall / 30 + (hip / 16 if drop else 0) + float(np.hypot(v[0], v[2])) / 90)), 2), "surface": c[1]})
            fast = float(np.hypot(v[0], v[2])) if on[i] and on[i - 1] else 0.0
            if fast > 6.0:
                if slide is None:
                    slide = {"kind": "slide", "t": ts[i - 1], "who": a.who.id, "with": foot, "speed": 0.0, "path": [(ts[i - 1], _v((F[i - 1].p[0], g[i - 1], F[i - 1].p[2])))], "surface": S.floor(F[i].p)[1], "normal": [0, 1, 0]}
                slide["path"].append((ts[i], _v((F[i].p[0], g[i], F[i].p[2]))))
                slide["speed"] = max(slide["speed"], round(fast, 1))
            if slide and (fast <= 6.0 or i == len(ts) - 1):
                p, q = np.array(slide["path"][0][1]), np.array(slide["path"][-1][1])
                if np.linalg.norm(q - p) > 0.8:
                    out.append({**slide, "until": slide["path"][-1][0], "at": _v(p), "way": _v(unit(q - p)), "power": round(min(2.0, 0.3 + slide["speed"] / 20), 2)})
                slide = None
    low = []
    for i in range(len(ts)):
        P = shot.frames(a, i)
        low.append(min(P[j].p[1] - float(np.abs(P[j].r[1]) @ HALF[AT[j]]) for j in ("Root", "Waist", "Neck")) - S.floor(P["Waist"].p)[0])
    for i in range(1, len(ts)):
        if low[i] < 0.35 <= low[i - 1] and here[i] and here[i - 1]:
            k = max(0, i - 2)
            v = (max(low[k:i]) - low[i]) / (ts[i] - ts[k])
            P = shot.frames(a, i)["Waist"].p
            u = (P - shot.frames(a, i - 1)["Waist"].p) / (ts[i] - ts[i - 1])
            c = S.floor(P)
            if v > 3:
                out.append({"kind": "fall", "t": ts[i], "who": a.who.id, "with": "body", "at": _v((P[0], c[0], P[2])), "normal": [0, 1, 0], "way": _v(unit(u * [1, 0, 1])) if np.hypot(u[0], u[2]) > 1 else [0, 0, 0], "speed": round(float(np.linalg.norm(u)), 1), "power": round(float(min(2.0, 0.4 + v / 34)), 2), "surface": c[1]})
    return out


def _scrapes(sw: dict, S: _Set) -> list[dict]:
    """Where the tip of a blade runs along a wall or the floor."""
    out, run = [], []
    for q in [*sw["path"], None]:
        hit = None
        if q:
            p = np.array(q[2])
            w, (g, c) = S.wall(p), S.floor(p + [0, 1.0, 0])
            if w and w[2] < 0.3:
                hit = (q[0], _v(w[0]), _v(w[1]), w[3])
            elif p[1] - g < 0.22:
                hit = (q[0], _v((p[0], g, p[2])), [0.0, 1.0, 0.0], c)
        if hit and (not run or run[-1][2] == hit[2]):
            run.append(hit)
            continue
        if len(run) > 2:
            far = float(np.linalg.norm(np.subtract(run[-1][1], run[0][1])))
            if far > 1.0:
                T = run[-1][0] - run[0][0]
                out.append({"kind": "scrape", "t": run[0][0], "until": run[-1][0], "who": sw["who"], "with": "blade", "at": run[0][1], "normal": run[0][2], "surface": run[0][3], "way": _v(unit(np.subtract(run[-1][1], run[0][1]))), "speed": round(far / max(T, 0.02), 1),
                            "power": round(min(2.0, 0.5 + far / 6), 2), "path": [(t, p) for t, p, _, _ in run]})
        run = [hit] if hit else []
    return out


def _cross(shot, a, b, i: int):
    """Where the weapons of two people lie on each other at drawing i, or None when one of them has none."""
    P, Q, t = shot.frames(a, i), shot.frames(b, i), shot.ts[i]
    p, q = _tip(a, P, "blade", t), _tip(b, Q, "blade", t)
    if not (p and q):
        return None
    f, g = _hand(a, P), _hand(b, Q)
    x, y = _closest(f + (p[1] - f) * 0.28, p[1], g + (q[1] - g) * 0.28, q[1])  # past the hands
    return (x + y) / 2


def _met(shot, h: dict, S: _Set) -> dict:
    """Puts something the shot was told to do in its place."""
    acts = {a.who.id: a for a in shot.acts.values()}
    a, b = acts[h["who"]], acts.get(h.get("on"))
    t = h["t"]
    i = shot.drawing(t)
    P = shot.frames(a, i)
    out = {"power": 1.0, **{k: v for k, v in h.items() if k not in ("id", "way")}, "kind": h["id"].rstrip("0123456789").rstrip("-"), "id": h["id"], "blow": h.get("way")}
    was = max(0, i - 1)
    kind = out["kind"]
    if kind == "clash" and b:
        m, p = _cross(shot, a, b, i), _tip(a, P, "blade", t)
        if m is not None:
            before = _tip(a, shot.frames(a, was), "blade", shot.ts[was])[1]
            return {**out, "at": _v(m), "way": _v(unit(p[1] - before) if np.linalg.norm(p[1] - before) > 1e-3 else P["Waist"].r @ [0, 0, -1.0]), "normal": _v(unit(P["Waist"].p - shot.frames(b, i)["Waist"].p)), "with": "blade", "speed": round(float(np.linalg.norm(p[1] - before)) / max(1e-3, shot.ts[i] - shot.ts[was]), 1)}
    if kind in MET and b:
        Q = shot.frames(b, i)
        best = None
        way = out.get("blow")
        ends = (out["with"],) if out.get("with") in (*ENDS, "blade") else ("blade",) if way in ("cut", "thrust") and a.held(t)[0] else (*ENDS, "blade") if way is None or way in BLADED else [k for k in ENDS if ("foot" in k) == (way in KICKS)]
        for what in ends:
            for d in range(i, min(i + 2, len(shot.ts))):
                q = _tip(a, shot.frames(a, d), what, t)
                if q is None:
                    continue
                on, far, n = _nearest(shot.frames(b, d), q[1])
                far += 0.0 if what != "blade" or out.get("blow") in ("cut", "thrust") else 1.0
                if best is None or far < best[0] - 0.05:
                    best = (far, what, on, n, q[1], d)
        far, what, on, n, tip, d = best
        if far > 1.0 and way in ("cut", "thrust") and h.get("spot"):  # the point is past them already, or the cut opens late: it is where it was told to be
            on = shot.where((b, h["spot"]), d)
            n = unit((P["Waist"].p - Q["Waist"].p) * [1, 0, 1])
        elif kind == "hit" and what != "blade" and h.get("spot"):  # an arm that flies past the fist is not what was struck
            q = np.asarray(shot.where((b, h["spot"]), d), float)
            if np.linalg.norm(q - tip) < 2.6 and np.linalg.norm(q - on) > 0.7:
                on, n = q + unit(tip - q) * 0.45, unit((P["Waist"].p - Q["Waist"].p) * [1, 0, 1])
        e = _tip(a, shot.frames(a, max(0, d - 1)), what, shot.ts[max(0, d - 1)])[1]
        v = tip - e
        way = Q["Waist"].p - P["Waist"].p
        if np.linalg.norm(v) > 0.4 and v @ way > 0:
            way = unit(v) + unit(way) * 0.6
        return {**out, "at": _v(on), "way": _v(unit(way)), "normal": _v(n), "with": what, "speed": round(float(np.linalg.norm(v)) / max(1e-3, shot.ts[d] - shot.ts[max(0, d - 1)]), 1)}
    body, prev = P["Waist"].p, shot.frames(a, was)["Waist"].p
    v = (body - prev) / max(1e-3, shot.ts[i] - shot.ts[was])
    if kind in SET:
        q = _tip(a, P, "blade", t) if kind != "wall" else None
        p = q[1] if q else body
        w, (g, c) = S.wall(p, v if kind == "wall" and np.linalg.norm(v) > 1 else None, 3.4 if kind == "wall" else 0.0), S.floor(p)
        if kind == "wall" and w:
            return {**out, "at": _v(w[0]), "normal": _v(w[1]), "way": _v(-w[1]), "surface": w[3], "room": round(w[4], 2), "speed": round(float(np.linalg.norm(v)), 1), "with": "body", "floor": round(S.floor(w[0] + w[1])[0], 3)}
        if w and w[2] < p[1] - g:
            return {**out, "at": _v(w[0]), "normal": _v(w[1]), "way": _v(-w[1]), "surface": w[3], "room": round(w[4], 2), "with": "blade", "speed": 0.0, "floor": round(g, 3)}
        return {**out, "at": _v((p[0], g, p[2])), "normal": [0, 1, 0], "way": [0, -1, 0], "surface": c, "with": "blade", "speed": 0.0}
    g, c = S.floor(body)
    if kind in ("land", "fall", "stomp"):
        return {**out, "at": _v((body[0], g, body[2])), "normal": [0, 1, 0], "way": _v(unit(v * [1, 0, 1])) if np.hypot(v[0], v[2]) > 1 else [0, 0, 0], "surface": c, "speed": round(float(np.linalg.norm(v)), 1)}
    if kind == "slam":  # somebody is driven into the ground: it is where they lie
        q = shot.frames(b or a, i)["Waist"].p
        g, c = S.floor(q + [0, 1.0, 0])
        return {**out, "at": _v((q[0], g, q[2])), "normal": [0, 1, 0], "way": [0, -1, 0], "surface": c, "speed": round(float(np.linalg.norm(v)), 1), "with": "body"}
    q = _tip(a, P, "blade", t)
    return {**out, "at": _v(q[1] if q else P["RightWrist"].p), "way": _v(P["Waist"].r @ [0, 0, -1.0]), "speed": 0.0}


def _hand(a, P) -> np.ndarray:
    from .fight import blade
    return blade(a, P).p


def _closest(a, b, c, d) -> tuple[np.ndarray, np.ndarray]:
    """The two places where the stretches a-b and c-d come closest."""
    u, v, w = b - a, d - c, a - c
    A, B, C, D, E = u @ u, u @ v, v @ v, u @ w, v @ w
    k = A * C - B * B
    s = min(1.0, max(0.0, (B * E - C * D) / k)) if k > 1e-9 else 0.0
    t = min(1.0, max(0.0, (B * s + E) / max(C, 1e-9)))
    s = min(1.0, max(0.0, (B * t - D) / max(A, 1e-9)))
    return a + u * s, c + v * t


LASTS = {"wall", "slam", "blast", "scar"}  # what a place never gets over: the hole is there in every shot that comes after
AFTER = 2.4  # seconds in which what a blow has thrown up is still in the air
BURNT = {"finish", "burnt"}  # ground that a great blow has opened: it goes on glowing and cools
OVER = {"thread", "string", "impact", "sever", "burn", "pool", "scar", "steam", "clash", "swing"}  # what the next shot has by itself, or what is over with the cut


def _marks(s) -> list[dict]:
    """The holes a shot leaves behind. Working out a shot takes seconds and every later one asks, so the answer is kept for the next time."""
    if not any(_kind(h["id"]) in LASTS | BURNT for h in s.hits + s.own):
        return []
    import hashlib
    import json
    import os
    import tempfile
    from pathlib import Path
    f = s.fight
    try:
        code = max(p.stat().st_mtime_ns for p in Path(__file__).parent.glob("*.py"))
        key = hashlib.sha256(Path(f.script).read_bytes() + f"{code} {f.shots.index(s)} {s.name}".encode()).hexdigest()[:24]
        kept = Path(tempfile.gettempdir()) / f"flame-motion-marks-{key}.json"
        if kept.is_file():
            return json.loads(kept.read_text("utf-8"))
    except OSError:
        kept = None
    out = []
    for m in moments(s):
        if m["kind"] in BURNT:  # a finish, or ground marked as burnt: Flame FX draws what is left of it, in the element it was made of
            fl = m.get("floor", m["at"][1])
            if m["at"][1] - fl < 9:
                out.append({"kind": "burnt", "was": m["kind"], "t": 0.0, "at": [m["at"][0], fl + 0.02, m["at"][2]], "normal": [0.0, 1.0, 0.0], "way": [0.0, 1.0, 0.0], "power": m["power"], "speed": 0.0, "surface": m.get("surface"), "floor": fl, "struck": m["t"],
                            "older": m.get("age", 0.0), **{k: m[k] for k in ("made", "who", "size", "element", "hole") if m.get(k) is not None}})
            continue
        if m["kind"] not in LASTS or m["kind"] == "blast" and m["at"][1] - m.get("floor", 0.0) > 3.5:
            continue
        up = abs(m["normal"][1]) > 0.5 or m["kind"] == "blast"
        out.append({"kind": "scar", "was": m["kind"], "t": 0.0, "at": [m["at"][0], m.get("floor", m["at"][1]) if m["kind"] == "blast" else m["at"][1], m["at"][2]], "normal": [0.0, 1.0, 0.0] if up else m["normal"], "way": [-x for x in m["normal"]], "power": m["power"], **({"room": m["room"]} if "room" in m else {}), "speed": 0.0,
                    "surface": m.get("surface"), "floor": m.get("floor", m["at"][1]), "struck": m["t"], **({"made": m["made"]} if m.get("made") else {}), **({"burnt": True} if m["kind"] == "blast" else {})})
    if kept is not None:
        try:
            part = kept.with_suffix(f".{os.getpid()}")
            part.write_text(json.dumps(out), "utf-8")
            part.replace(kept)
        except OSError:
            pass
    return out


def scars(shot, since: float = 0.0) -> list[dict]:
    """What earlier shots have broken and what is still to be seen in this one: holes in walls and floors, for Flame FX. They make no sound. `since` = the seconds
    before this shot that `lead` brings along itself."""
    f, out = shot.fight, []
    here = [a.ground(0.0).p for a in shot.acts.values()]
    back = 0.0
    for s in reversed(f.shots[:f.shots.index(shot)]):
        for m in reversed(_marks(s)):
            if back + s.seconds - m["struck"] <= since + 1e-6 and m["was"] not in ("scar", "burnt"):
                continue
            p = np.array(m["at"])
            if any(np.linalg.norm(p - q["at"]) < 4 for q in out) or not here or min(np.linalg.norm(p - q) for q in here) > 60:
                continue
            out.append({**m, "age": round(m["older"] + back + s.seconds - m["struck"], 2)} if m["kind"] == "burnt" else m)
        back += s.seconds
    near = lambda m: min(np.linalg.norm(np.array(m["at"]) - q) for q in here) - 6 * m["power"]
    return sorted(out, key=near)[:7]


TIMES = ("t", "until", "peak", "cut", "fire")  # everything in a moment that is a time: whoever moves a moment to another clock moves all of them


def lead(shot, back: float = AFTER) -> tuple[float, list[dict]]:
    """What the last seconds before a cut have thrown into the air, set on the floor or poured out: it is still there after the cut, at the same place and just as old.
    (seconds before this shot, their moments counted from there). A shot that is `fresh` begins with nothing."""
    f, n, T, rows = shot.fight, shot.fight.shots.index(shot), 0.0, []
    while n > 0 and T < back and not f.shots[n].fresh:
        n -= 1
        s = f.shots[n]
        rows.append((s, T + s.seconds))
        T += s.seconds
    since, out = min(T, back), []
    for s, ago in rows:
        for m in moments(s):
            t = m["t"] - ago + since
            if t < 0 and m["kind"] == "skid" and m.get("path") and m.get("until", 0.0) - ago + since > 0.2:  # smoke that has been made for longer than that: its last part is still there
                first = ago - since
                m = {**m, "t": first, "path": [q for q in m["path"] if q[0] >= first]}
                t = 0.0 if len(m["path"]) > 1 else t
            if m["kind"] in OVER or t < 0 or any(clears(z, m) for z in f.shots[f.shots.index(s) + 1:f.shots.index(shot) + 1]):
                continue
            out.append(_later(m, since - ago))
    return since, out


def clears(shot, m: dict) -> bool:
    """Whether the smoke of an explosion before the cut has to be gone in this shot: the camera, or somebody it looks at, would stand in the middle of it and nobody
    could see a thing. Smoke that hangs behind them stays."""
    if m["kind"] != "blast":
        return False
    shot.solve()  # its camera and its people may not have been worked out yet
    p, reach = np.array(m["at"], float), 13.0 * m["power"]
    for x in np.arange(0.0, min(1.2, shot.seconds - 0.02), 0.2):
        eye, _ = shot.fight.camera(shot, float(x))
        if np.linalg.norm(eye.p - p) < reach:
            return True
        i = shot.drawing(float(x))
        for a in shot.acts.values():
            if a.absent(float(x)):
                continue
            q = shot.frames(a, i)["Waist"].p
            way = q - eye.p
            on = eye.p + way * min(1.0, max(0.0, float((p - eye.p) @ way) / max(1e-6, float(way @ way))))  # the place on the line of sight that is nearest to it
            if np.linalg.norm(on - p) < 0.8 * reach:
                return True
    return False


def _later(m: dict, by: float) -> dict:
    """A moment on another clock."""
    go = lambda t: round(t + by, 4)
    out = {**m, **{k: go(m[k]) for k in TIMES if m.get(k) is not None}}
    if "path" in m:
        out["path"] = [(go(q[0]), *q[1:]) for q in m["path"]]
    return out


def running(shot) -> tuple[float, list[dict]]:
    """(seconds before the shot that count too, everything Flame FX draws in it): what is happening, what has just happened, and what has been broken for good."""
    since, out = lead(shot)
    cut = {m.get("who") for m in out if m["kind"] == "split"}
    own = [_later(m, since) for m in moments(shot) if not (m["kind"] == "pool" and m.get("who") in cut)]
    return since, scars(shot, since) + out + own


def _kind(id: str) -> str:
    return id.rstrip("0123456789").rstrip("-")


def moments(shot) -> list[dict]:
    """Everything in a solved shot that can be seen or heard, in order."""
    if not getattr(shot, "ts", None):
        shot.solve()
    S = _Set(shot)
    said = [(h["id"].rstrip("0123456789").rstrip("-"), h.get("who"), h["t"]) for h in shot.hits]
    hits = shot.hits + [h for h in shot.own if h["t"] < shot.seconds and not any(k == h["id"] and w == h["who"] and abs(t - h["t"]) < 0.25 for k, w, t in said)]
    out = [_met(shot, h, S) for h in hits if h.get("who") in {a.who.id for a in shot.acts.values()} and "where" not in h and not h["id"].startswith(("step", "whoosh", "scrape"))]
    out += [_placed(shot, h, S) for h in shot.hits if "where" in h or not h.get("who")]
    out += _lines(shot) + _strokes(shot)
    for q in shot.engines:  # a car is heard the whole time, as fast as it goes
        out.append({"kind": "engine", "id": q["id"], "t": 0.0, "until": round(shot.seconds if q["crash"] is None else q["crash"], 3), "speed": max(v for _, v in q["speed"]) * 110, "power": 1.0, "at": _v((q["at"][0], 1.0, -q["at"][1])), "way": [0, 1, 0], "normal": [0, 1, 0], "revs": q["speed"]})
    said = [(m["t"], m.get("who")) for m in out if m["kind"] in ("land", "fall", "stomp", "wall")]
    for a in shot.acts.values():
        sw = [] if shot.link else _swings(shot, a)  # on the way from one shot to the next a blade is only carried: no arc of fire through empty air
        for h in shot.hits:  # the swing that a blow is: of all limbs the fastest one just before it
            if h.get("who") == a.who.id and h.get("way") and not h["id"].startswith("step"):
                near = [q for q in sw if q["t"] - 0.02 <= h["t"] and q["until"] >= h["t"] - 0.1 and (q["with"] != "blade" or h["way"] in BLADED) and (h["way"] not in KICKS or "foot" in q["with"]) and (h["way"] in KICKS or "foot" not in q["with"])]
                told = next((m.get("with") for m in out if m.get("id") == h["id"]), None)
                ahead = shot.frames(a, shot.drawing(h["t"]))["Waist"].r @ [0, 0, -1.0]
                if near:
                    max(near, key=lambda q: q["speed"] * (1.2 + float(np.dot(q["way"], ahead)) + 3 * (q["with"] == told)))["blow"] = h["way"]
        _wound_up(shot, a, sw)
        out += sw
        for q in sw:
            if q["with"] == "blade":
                out += _scrapes(q, S)
        for m in _feet(shot, a, S):
            if m["kind"] in ("land", "fall") and any(abs(m["t"] - t) < 0.13 and who == m["who"] for t, who in said):
                continue
            out.append(m)
    out += _strains(shot, out)
    for a in shot.acts.values():
        for t, T, what, power in a.burns:
            end = min(shot.seconds, t + T) if T else shot.seconds
            for m in out:
                if m.get("who") == a.who.id and m.get("with") == what and m["kind"] != "slide" and m.get("until", m["t"]) > t and m["t"] < end and min(end, m.get("until", m["t"])) - max(t, m["t"]) >= 0.5 * (m.get("until", m["t"]) - m["t"]):  # and a fire that goes out as the swing begins leaves none in the air
                    m["burning"] = power
            out += _burns(shot, a, what, t, end, power)
    for a in shot.acts.values():
        K = a.who.cut
        if not shot.fight.blood or K is None or not a.whole or a.halves is None:
            continue
        rows, p = split.wounds(K), K["c"]
        own = next((m for m in out if m["kind"] == "split" and m.get("who") == a.who.id), None)
        if own is not None:
            own.update(at=_v([p[0], own["at"][1], p[2]]), wounds=rows)
        elif a.halves["opens"] < 0:  # they came apart before this picture: the blood goes on where it was
            out.append({"kind": "pool", "id": "pool", "who": a.who.id, "t": 0.0, "at": _v(p), "way": [0, 1, 0], "normal": [0.0, 1.0, 0.0], "floor": round(S.floor(p)[0], 3), "power": 1.0, "wounds": rows, "since": round(-a.halves["opens"], 3)})
    last: dict = {}
    for m in sorted((m for m in out if m["kind"] in ("land", "fall") and m.get("who")), key=lambda m: m["t"]):  # two feet at once are one landing, and a roll is one fall
        was = last.get(m["who"])
        if was and m["t"] - was["t"] < (0.1 if m["kind"] == "land" else 0.4) and m["kind"] == was["kind"]:
            if m["kind"] == "land" and m["t"] == was["t"]:
                was["at"] = _v((np.array(was["at"]) + m["at"]) / 2)
            was["power"] = max(was["power"], m["power"])
            out.remove(m)
            continue
        last[m["who"]] = m
    for m in out:
        if shot.fight.blood and (m["kind"] == "split" or m["kind"] == "hit" and m.get("on") in shot.fight.fighters and m.get("blow") in ("cut", "thrust") and not _blunt(shot, m)):
            m["blood"] = True
            if m["kind"] == "hit":
                _opened(shot, m, S)
        if getattr(m.get("surface"), "made", None):
            m["made"] = m["surface"].made
    return sorted(out, key=lambda m: (m["t"], m["kind"]))


def _blunt(shot, m: dict) -> bool:
    """The end of a pole breaks ribs and opens nothing."""
    a = shot.acts.get(m.get("who"))
    return a is not None and (a.weapon or a.who.last.weapon) in BLUNT


def _opened(shot, m: dict, S: _Set) -> None:
    """The wound of a blow with an edge: it stays with the body for as long as it runs, so that the blood comes out of whoever was hit and not out of the air."""
    a = next(a for a in shot.acts.values() if a.who.id == m["on"])
    if a.halves and abs(a.halves["t"] - m["t"]) < 0.3:  # the same blow cuts them in two, and that has wounds of its own
        m["blood"] = False
        return
    at, way = np.array(m["at"], float), np.array(m["way"], float) * [1, 0.4, 1]
    P = shot.frames(a, shot.drawing(m["t"]))
    j = min(("Waist", "Root", "Neck", *(s + q for s in ("Left", "Right") for q in ("Shoulder", "Elbow", "Hip", "Knee"))), key=lambda j: np.linalg.norm(P[j].p - at) - (0.4 if j == "Waist" else 0))
    f = P[j].inverse()
    p, n = f.at(at), P[j].r.T @ unit(np.array(m["normal"], float) + way * 0.4)
    ts = [round(0.1 * k, 1) for k in range(7)]
    rows = [shot.frames(a, shot.drawing(min(m["t"] + t, shot.seconds - 1e-3)))[j] for t in ts]
    m["floor"] = round(S.floor(at + [0, 0.5, 0])[0], 3)
    m |= {"wounds": [{"t": ts, "p": [_v(F.at(p)) for F in rows], "n": [_v(F.r @ n) for F in rows], "half": [0.3, 0.12], "way": _v(way), "spurt": 0.8, "pour": 0.3, "for": 0.6}], "amount": round(0.22 + 0.2 * m["power"], 2), "wide": 14.0}


def _in_front(shot, p, t: float, reach: float) -> float:
    """How far a cloud of `reach` studs has to stay back so that it swallows nobody who is nearer to the camera than its middle."""
    more = 0.0
    for x in np.arange(t, min(t + 0.8, shot.seconds - 0.02), 0.12):
        eye, _ = shot.fight.camera(shot, float(x))
        i, look = shot.drawing(float(x)), -eye.r[:, 2]
        for a in shot.acts.values():
            if a.absent(float(x)):
                continue
            to, gone = shot.frames(a, i)["Waist"].p - eye.p, p - eye.p
            near = float((gone - to) @ look)  # studs it is behind them
            if to @ look > 1 and near > 0.5 and np.linalg.norm((gone - to) - near * look) < reach + 2:
                more = max(more, reach + 3 - near)
    return round(min(26.0, more), 2)


def _placed(shot, h: dict, S: _Set) -> dict:
    """A mark with a place of its own, or one that belongs to nobody."""
    from .fight import Act, spot3
    i, w = shot.drawing(h["t"]), h.get("where")
    on = isinstance(w, tuple) and isinstance(w[0], Act)  # a place on a body: (act, "face")
    own = on or callable(w)
    if on:
        h = {"way": _v(-shot.frames(h["where"][0], i)["Neck"].r[:, 2]), **h}
    p = np.asarray(shot.where(h["where"], i), float) if own else np.asarray(spot3(h["where"]), float) if "where" in h else np.mean([shot.frames(a, shot.drawing(h["t"]))["Waist"].p for a in shot.acts.values()] or [np.zeros(3)], 0)
    g, c = S.floor(p)
    if h["id"].startswith("ashes") and h.get("who"):  # who falls to ashes: where every part of them is at that moment
        body = next((shot.frames(a, i) for a in shot.acts.values() if a.who.id == h["who"]), {})
        h = {**h, "body": [_v(f.p) for j, f in body.items() if j != "Root"]}
    if h["id"].startswith("blast") and "behind" not in h:
        h = {**h, "behind": _in_front(shot, p, h["t"], 14 * h.get("power", 1.0))}
    kind = h["id"].rstrip("0123456789").rstrip("-")
    if "power" not in h and "sound" not in h and kind not in HEARD:  # a mark with a name of their own and no force: something to hang an effect on, not a blow
        h = {**h, "sound": False}
    return {"power": 1.0, "way": [0, 1, 0], **{k: v for k, v in h.items() if k not in ("id", "where")}, "kind": kind, "id": h["id"], "at": _v(p), "normal": [float(x) for x in h.get("normal", (0, 1, 0))], "floor": round(g, 3), "surface": c, "speed": 0.0}


def _in_the_lens(shot, ends, start: float, stop: float, near: float = 3.0) -> float | None:
    """When a thread passes right in front of the camera, or the camera through the thread, while it is there."""
    for t in np.arange(start, stop, 1 / 24):
        c, _ = shot.fight.camera(shot, float(t))
        a, b = ends(float(t))
        d = b - a
        x = float(np.clip((c.p - a) @ d / max(float(d @ d), 1e-9), 0, 1))
        way = a + d * x - c.p
        if np.linalg.norm(way) < near and way @ -c.r[:, 2] > -1.0:
            return float(t)
    return None


def _lines(shot) -> list[dict]:
    """What happens to threads, ropes and chains: shot out, cut, set on fire."""
    out = []
    for q in shot.lines:
        ends = lambda t: (np.asarray(shot.where(q["a"], shot.drawing(t)), float), np.asarray(shot.where(q["b"], shot.drawing(t)), float))
        base = {"with": "line", "color": q["color"], "normal": [0, 1, 0]}
        start, stop = max(0.0, q["at"]), min(shot.seconds, q["until"], 1e9 if q["cut"] is None else q["cut"] + 0.6, 1e9 if q["fire"] is None else q["fire"] + q["burns"])
        late = _in_the_lens(shot, ends, start, stop) if stop - start > 0.02 else None
        if late is not None:  # as thick as a tree trunk from there, and all it does is hide what happens
            if late - start < 0.35 or q["cut"] is not None:
                continue
            burning = q["fire"] is not None and q["fire"] < late - 0.1
            q, stop = {**q, "until": late} | ({} if burning else {"cut": round(late - 0.32, 3), "fire": None}), late  # it was seen before that: it snaps, and is not just gone
        if stop - start > 0.02:
            ts = sorted({start, stop, *(float(t) for t in shot.ts if start < t < stop)})
            path = [(round(t, 4), *map(_v, ends(t))) for t in ts]
            path = path[:1] if all(k[1:] == path[0][1:] for k in path) else path
            out.append({**base, "kind": "thread", "t": round(start, 4), "until": round(stop, 4), "stays": stop > shot.seconds - 0.03, "at": path[0][1], "way": [0, 1, 0], "speed": 0.0, "power": 0.2, "path": path, "thick": q["thick"], "drawn": q["drawn"], "cut": q["cut"], "share": q["share"], "fire": q["fire"], "burns": q["burns"]})
        if q["drawn"] and q["at"] < shot.seconds:
            a, b = ends(q["at"])
            far = float(np.linalg.norm(b - a))
            out.append({**base, "kind": "string", "t": q["at"], "until": q["at"] + q["drawn"], "at": _v((a + b) / 2), "way": _v(unit(b - a)), "speed": round(far / q["drawn"], 1), "power": round(min(1.5, 0.4 + far / 80), 2), "path": [(q["at"], _v(a)), (q["at"] + q["drawn"], _v(b))]})
        if q["cut"] is not None and q["cut"] < shot.seconds:
            a, b = ends(q["cut"])
            out.append({**base, "kind": "snap", "t": q["cut"], "at": _v(a + (b - a) * q["share"]), "way": _v(unit(b - a)), "speed": 0.0, "power": round(min(1.5, 0.4 + float(np.linalg.norm(b - a)) / 60), 2)})
        if q["fire"] is not None and q["fire"] < shot.seconds:
            a, b = ends(q["fire"])
            out.append({**base, **({"who": q["by"]} if q.get("by") else {}), "kind": "fuse", "t": q["fire"], "until": min(shot.seconds, q["fire"] + q["burns"]), "at": _v(a), "way": _v(unit(b - a)), "speed": round(float(np.linalg.norm(b - a)) / q["burns"], 1), "power": 1.0, "burning": 1.0, "path": [(q["fire"], _v(a)), (q["fire"] + q["burns"], _v(b))]})
    return out


def _strokes(shot) -> list[dict]:
    from .fight import spot3
    out = []
    for q in shot.strokes:
        P = np.array([spot3(p) for p in q["points"]], float)
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        row = []
        for i in range(1, len(P) - 2):  # a soft line through every place
            a, b, c, d = P[i - 1:i + 3]
            row += [0.5 * (2 * b + (c - a) * x + (2 * a - 5 * b + 4 * c - d) * x * x + (3 * b - a - 3 * c + d) * x**3) for x in np.linspace(0, 1, 12, endpoint=i == len(P) - 3)]
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(row, axis=0), axis=1))])
        path = []
        for p, x in zip(row, far / far[-1]):
            w = q["wide"] / 2 * min(1.0, 0.25 + 3 * x, 0.35 + 4 * (1 - x))
            path.append((round(q["at"] + q["drawn"] * float(x), 4), _v(p - [0, w, 0]), _v(p + [0, w, 0])))
        out.append({"kind": "stroke", "t": q["at"], "until": min(shot.seconds, q["at"] + q["seconds"]), "who": q["who"], "with": "blade", "at": _v(row[len(row) // 2]), "way": _v(unit(row[-1] - row[0])), "normal": [0, 1, 0], "speed": round(float(far[-1]) / q["drawn"], 1), "power": q["power"], **({"burning": q["power"]} if q["burning"] else {}), "path": path})
    return out


def _burns(shot, a, what: str, t: float, end: float, power: float) -> list[dict]:
    """Where something that is on fire is, for every picture of a film: it waits with the drawing and flies on with a body that is fast."""
    out, path = [], []

    def done():
        if len(path) > 1:
            P = np.array([q[2] for q in path])
            far = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
            T = path[-1][0] - path[0][0] + 1 / 24
            out.append({"kind": "burn", "t": path[0][0], "until": round(min(end, path[-1][0] + 1 / 24), 4), "who": a.who.id, "with": what, "at": _v(P[len(P) // 2]), "way": [0, 1, 0], "normal": [0, 1, 0], "speed": round(far / T, 1), "power": power, "burning": power, "path": list(path)})
        path.clear()

    # every picture of the film, also where time stands still or runs slowly, and every new drawing: else the fire is a drawing behind the blade
    seen = {round(shot.to_shot(k / 24), 4) for k in range(math.ceil(shot.length * 24))} | {round(x, 4) for x in shot.ts}
    for now in sorted(x for x in seen if t - 1e-6 <= x < end - 1e-6):
        i = shot.drawing(now)
        q = None if any(x <= now + 1e-6 < y for x, y in a.gone) else _tip(a, shot.frames(a, i), what, now)
        if q is None:
            done()
            continue
        go = shot.glide(a, i, now)
        path.append((round(now, 4), *(_v(p if go is None else p + go) for p in q)))
    done()
    return out


def _strains(shot, found: list[dict]) -> list[dict]:
    """Two who push against each other and get nowhere: everything shakes. `with` = blade where steel leans on steel."""
    out: list[dict] = []
    for a in shot.acts.values():
        for t, T, k in a.trembles:
            if T < 0.4 or any(abs(q["t"] - t) < 0.3 for q in out):
                continue
            met = next((m for m in found if m["kind"] in ("clash", "clinch", "catch", "hook") and abs(m["t"] - t) < 0.35), None) or next((m for m in found if m["kind"] == "press" and abs(m["t"] - t) < 0.1), None)
            P, end = shot.frames(a, shot.drawing(t)), min(t + T, shot.seconds)
            other = next((b for b in shot.acts.values() if met and b.who.id != a.who.id and b.who.id in (met.get("on"), met.get("who"))), None)
            path = [(round(x, 3), _v(c)) for x in np.arange(t, end, 0.125) if other and (c := _cross(shot, a, other, shot.drawing(float(x)))) is not None]  # the place wanders while they push
            if other and len(path) < 2:  # no two things that touch: the place goes with the two of them
                half = lambda x: (shot.frames(a, shot.drawing(x))["Waist"].p + shot.frames(other, shot.drawing(x))["Waist"].p) / 2
                path = [(round(x, 3), _v(np.array(met["at"], float) + half(float(x)) - half(met["t"]))) for x in np.arange(t, end, 0.08)]
            fire = any(what == "blade" and x < end and (T is None or x + T > t) for x, T, what, _ in a.burns)
            held = next((q["color"] for q in shot.lines if other and q["at"] < end and any(isinstance(q[e], tuple) and q[e][0] is other for e in ("a", "b"))), None)
            duel = {"against": held, "push": _v(unit((shot.frames(other, shot.drawing(t))["Waist"].p - P["Waist"].p) * [1, 0, 1]))} if fire and held else {}  # a burning blade against somebody's threads: two powers push
            out.append({"kind": "strain", **duel, "t": t, "until": end, **({"path": path} if path else {}), "who": a.who.id, "with": "blade" if met and met["kind"] in ("clash", "press") else "hand", "at": met["at"] if met else _v(P["RightWrist"].p), "normal": [0, 1, 0], "way": [0, 1, 0], "speed": 0.0, "power": round(min(2.0, float(k)), 2)})
    return out


def in_film(f, shot) -> list[dict]:
    """The moments of a shot as the film has them: seconds from the start of the film, and where the camera sees each one: `pan` from -1 left
    to 1 right, `far` in studs. Flame Audio hangs its sounds on these."""
    out = []
    n = f.shots.index(shot) + 1
    for m in moments(shot):
        c, fov = f.camera(shot, m["t"])
        q = c.r.T @ (np.array(m["at"], float) - c.p)
        side = math.tan(math.radians(fov) / 2) * 16 / 9
        k = {**m, "shot": n, "t": round(shot.to_film(m["t"]) + shot.start, 4), "pan": round(max(-1.0, min(1.0, float(q[0]) / max(0.5, abs(float(q[2]))) / side)), 2), "far": round(float(np.linalg.norm(q)), 1)}
        for a in TIMES[1:]:
            if m.get(a) is not None:
                k[a] = round(shot.to_film(m[a]) + shot.start, 4)
        if "revs" in m:  # seconds from its own start
            k["revs"] = [(round(shot.to_film(a) - shot.to_film(m["t"]), 3), v) for a, v in m["revs"]]
        k.pop("path", None)
        out.append(k)
    return out
