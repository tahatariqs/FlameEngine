"""Cuts that nobody trips over. A fight is told in shots, and a script says for each where everybody stands and what they do. Between two of them people used
to jump: from the floor to their feet, from one end of the clearing to the other, out of a crater that had only just broken. `join` finds those places and
puts a short shot between them, in which it is seen: whoever lies gets up, whoever has to be somewhere else runs, leaps or falls there, out of exactly the
pose the last picture had into exactly the pose the next one starts with, and the camera swings round them instead of cutting. After a heavy blow it first
stays where it is until what the blow has done has been seen. Cuts between which nobody has to move stay cuts.

    f.flowing = False                  no such shots in this fight
    f.shot(1.2, "years later", fresh=True)   another time or another place: a real cut, on purpose
"""
from __future__ import annotations

import math

import numpy as np

from flame.motion import forward
from flame.xform import CF, slerp_matrix

HEAVY = {"slam": 0.0, "wall": 0.0, "blast": 0.0, "breach": 0.0, "stab": 1.5, "stomp": 1.5, "land": 1.5, "fall": 1.0}  # what has to be seen for a moment after it: kind, and from which power on
SEEN = 0.8  # seconds that takes
FAR = 15.0  # studs: whoever is further away than that after a cut was not on screen for longer than a leap


def _kind(id: str) -> str:
    return id.rstrip("0123456789").rstrip("-")


def _turn(a, b) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, (float(np.trace(a.T @ b)) - 1) / 2))))


def ends(a, t: float) -> tuple[dict, CF]:
    """(pose, where they stand) of somebody at a time as their blocks have it, before hands meet anything. Quick: nothing else of the shot is worked out."""
    b = a.body()
    b.settle_hips(a.shot.seconds)
    return b.pose(t)[0], a.ground(t)


def jump(x, y) -> dict:
    """What somebody would have to do within no time at the cut between act x and act y: studs over the ground, studs up, degrees round, and how far hands and feet are from where they were."""
    (P, g), (Q, h) = ends(x, x.shot.seconds), ends(y, 0.0)
    a, b = (forward(R, root=CF((k.p[0], k.p[1] + 3.0, k.p[2]), k.r))[1] for R, k in ((P, g), (Q, h)))
    va, vb = a["Root"].p - g.p, b["Root"].p - h.p
    limbs = [float(np.linalg.norm((a[j].p - a["Root"].p) - (b[j].p - b["Root"].p))) for j in ("Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle")]
    flat = float(np.hypot(*(h.p - g.p)[[0, 2]]))
    return {"far": flat, "up": float((h.p + vb - g.p - va)[1]), "round": _turn(a["Root"].r, b["Root"].r), "limb": max(limbs), "low": float(va[1]), "lying": (a["Waist"].r[1, 1] < 0.45 and va[1] < 1.6) and b["Waist"].r[1, 1] > 0.7}


def rest(s) -> float:
    """Seconds of a shot's end that are still missing until its last heavy blow has been seen."""
    at = max((h["t"] for h in s.hits + s.own if _kind(h["id"]) in HEAVY and h.get("power", 1.0) >= HEAVY[_kind(h["id"])] and h["t"] < s.seconds), default=-9.0)
    return max(0.0, SEEN - (s.seconds - at)) if at >= 0 else 0.0


def seams(f) -> list[dict]:
    """Every cut of a fight at which the same people are on both sides, and what jumps there."""
    out = []
    for i, (s, z) in enumerate(zip(f.shots, f.shots[1:])):
        who = [w for w in z.acts if w in s.acts and not s.acts[w].absent(s.seconds - 0.02) and not z.acts[w].absent(0.0) and s.acts[w].halves is None]
        out.append({"after": i, "who": {w: jump(s.acts[w], z.acts[w]) for w in who}, "rest": rest(s), "fresh": z.fresh})
    return out


def join(f) -> None:
    """Puts what is missing between the shots of a fight, once. Called when the script is done."""
    if f.joined or not f.flowing:
        return
    f.joined = True
    for q in reversed(seams(f)):  # from the end, so that the numbers of the cuts before stay right
        hold = 0.0 if q["fresh"] else q["rest"]
        go = {w: j for w, j in q["who"].items() if j["far"] <= FAR and (j["far"] > 2.0 or abs(j["up"]) > 1.2 or j["round"] > 100 or j["lying"])}
        if q["fresh"] or not q["who"] or any(j["far"] > FAR for j in q["who"].values()) or not (go or hold > 0.12):
            continue
        _put(f, q["after"] + 1, q["who"], hold, go)


def _long(j: dict) -> float:
    """Seconds somebody needs for it."""
    T = 0.22 + (j["far"] / 24 if j["far"] > 4 else j["far"] * 0.07)
    T = max(T, j["round"] / 420, 0.3 + abs(j["up"]) / 22 if abs(j["up"]) > 1.2 else 0.0)
    return T + (0.42 if j["lying"] else 0.0)


def _put(f, n: int, who: dict, hold: float, go: dict) -> None:
    from .fight import Shot
    a, z = f.shots[n - 1], f.shots[n]
    T = hold + min(1.5, max([_long(j) for j in go.values()], default=0.2))
    s = Shot(f, round(T * 24) / 24, f"on to {z.name}", 24)
    s.link, s.hold, s.piece, s.free, s.without = (a, z), hold, z.piece, None, set(z.without)
    f.shots.insert(n, s)
    for k, (m, q) in enumerate(f.wreck):  # everything that remembers a shot by its number
        if m > n:
            f.wreck[k] = (m + 1, q)
    for _, q in f.wreck:
        if q.get("taken", 0) > n:
            q["taken"] += 1
    for x in f.fighters.values():
        x.carried = [(w, k + (k >= n), t) for w, k, t in x.carried]
        for w in x.gashes:
            w["shot"] += w["shot"] >= n
        last = x.last
        if x.id in a.acts or x.id in z.acts:
            old, new = a.acts.get(x.id), z.acts.get(x.id)
            _way(s, x, old, new, who.get(x.id), hold, go.get(x.id))
        x.last = last
    s.lights = [(0.0, a.lit(a.seconds)), (T, z.lit(0.0))] if a.lights or z.lights else []
    s.days = [(0.0, a.sun(1e9)), (T, z.sun(0.0))] if a.sun(1e9) != 1 or z.days else []
    same = {id(o): s.acts.get(o.who.id) for o in (*a.acts.values(), *z.acts.values())}
    here = lambda e: (same[id(e[0])], *e[1:]) if isinstance(e, tuple) and id(e[0]) in same else e
    for q in a.lines:  # what hung there goes on hanging, and what somebody holds stays in the hand if the next shot has some of it too
        if q["until"] >= a.seconds and q["cut"] is None and q["fire"] is None and (q.get("strung") or any(x["at"] < 0.1 for x in z.lines if not x.get("strung"))):
            s.lines.append({**q, "a": here(q["a"]), "b": here(q["b"]), "at": 0.0, "until": 1e9, "drawn": 0.0})
    t = 0.0
    for q in f.shots:
        q.start = round(t, 6)
        t += q.length


def _way(s, x, old, new, j: dict | None, hold: float, go: dict | None) -> None:
    """What one of them does in between."""
    T = s.seconds
    if old is None or j is None or old.absent(old.shot.seconds - 0.02) or new is None:
        still = new if old is None or new is not None and j is None and old.absent(old.shot.seconds - 0.02) else old
        x.last = still
        t = 0.0 if still is new else still.shot.seconds
        p = still.ground(t).p
        a = s.put(x, (float(p[0]), float(-p[2]), float(p[1])), still.faces(t), stance=still._stance_at(t))
        a.before, a.between = still, (None, still) if still is new else (still, None)
        if still.absent(0.0 if still is new else still.shot.seconds - 0.02):
            a.hide(0.0)
        if new is not None:
            new.before = a
        return
    x.last = old
    p = old.ground(old.shot.seconds).p
    a = s.put(x, (float(p[0]), float(-p[2]), float(p[1])), old.faces(old.shot.seconds), stance=new._stance_at(0.0))
    a.between, a.carry, new.before = (old, new), 0.0, a
    if old.held(old.shot.seconds)[0] != a.weapon:
        a.wield(old.held(old.shot.seconds)[0], -0.5)
    for t, w in new.moods[:1]:
        if t <= 0.02:
            a.mood(w, max(0.0, T - 0.2))
    fire = {q[2]: q[3] for q in old.burns if q[1] is None or q[0] + q[1] >= old.shot.seconds - 0.05}
    a.burns = [(0.0, None, what, (fire[what] + power) / 2) for t, _, what, power in new.burns if t < 0.05 and what in fire]
    if go is None:
        end = new.ground(0.0).p
        if j["far"] > 0.05:
            a.walk_to(T, (float(end[0]), float(-end[2])), T - hold, face=new.faces(0.0))
        return
    q = new.ground(0.0)
    t0 = hold + (0.34 if j["lying"] else 0.0)
    there, L = (float(q.p[0]), float(-q.p[2])), T - t0
    d = a.ground(0.0).inverse().at(q.p)
    turn = (new.faces(0.0) - a.faces(0.0) + 180) % 360 - 180
    ahead = -d[2] > 0.75 * j["far"]
    if j["far"] > 4.5 and ahead and abs(turn) < 60:
        a.travel(t0, there, L, "sprint" if j["far"] / L > 13 else "run", face=new.faces(0.0), ready=False)
    elif j["far"] > 3.0:  # a leap back or to the side: both feet leave the ground, the eyes stay on the other one
        a.walk_to(T, there, L, face=new.faces(0.0), ease="even")
        up = min(1.9, 0.35 + 0.13 * j["far"])
        s0, s1 = float(np.sign(d[0])) * 12 * (abs(d[0]) > abs(d[2])), -1 if d[2] > 0 else 1
        fold = {"lean": 10 * s1, "tilt": -s0, "bend": 16, "nod": -8 * s1, "l_raise": 34, "l_out": 48, "l_elbow": 40}
        a.keys([(t0 + 0.12 * L, "snap", {"y": -0.9, "lean": 18, "bend": 18, "nod": -14}), (t0 + 0.5 * L, "flow", {"y": up, **fold}), (t0 + 0.86 * L, "flow", {"y": -0.5, "lean": 14, "bend": 12, "nod": -10})], back=0.12 * L)
        s.own.append({"id": "land", "who": x.id, "t": round(T - 0.12 * L, 3), "power": 0.6 + 0.05 * j["far"]})
    elif j["far"] > 0.05 or abs(turn) > 2:
        a.walk_to(T, there, L, face=new.faces(0.0))
    if j["up"] < -2.5:
        s.own.append({"id": "land", "who": x.id, "t": round(T - 0.1, 3), "power": 1.2})


def fit(a) -> None:
    """The first and the last drawings of somebody between two shots are the last one of the shot before and the first one of the shot after."""
    old, new = a.between
    ts, T, hold = a.shot.ts, a.shot.seconds, a.shot.hold
    lying = bool(old and new and jump(old, new)["lying"])
    A = _open(old, -1) if old else None
    Z = _open(new, 0) if new else None
    if A is None or Z is None:
        P, r = A or Z
        for i in range(len(ts)):
            a.rows[i], a.roots[i], a.world[i] = P, r, None
        return
    out, into = (0.5 if lying else 0.24), 0.26
    if hold + out + into > T:
        k = (T - hold) / (out + into)
        out, into = out * k, into * k
    kneel = None
    if lying:
        from .fight import Act
        from .stage import KNEEL
        b = Act(a.shot, a.who, a.at(0.0), a.faces(0.0), a._stance_at(0.0), None)
        b.keys([(0.0, "stop", KNEEL)], back=None, start=0.0)
        low = b.body()
        low.settle_hips(1.0)
        kneel = low.pose(0.0)[0]
    for i, t in enumerate(ts):
        P, r = a.rows[i], a.roots[i]
        k = _smooth((t - hold) / out)
        if kneel and k < 1:
            P = _mid(kneel, P, _smooth(2 * k - 1)) if k > 0.5 else _mid(A[0], kneel, _smooth(2 * k))
        elif k < 1:
            P = _mid(A[0], P, k)
        if t < hold:
            r = A[1]
        m = _smooth((t - (T - into)) / (into - 1 / 24)) if into > 0.06 else float(t >= T - 1 / 24)
        if m > 0:
            P = _mid(P, Z[0], m)
            r = CF(r.p + (Z[1].p - r.p) * m, slerp_matrix(r.r, Z[1].r, m))
        a.rows[i], a.roots[i], a.world[i] = P, r, None


def _open(a, i: int):
    if not a.rows:
        a.shot.solve()
    return a.rows[i], a.roots[i]


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _mid(P: dict, Q: dict, k: float) -> dict:
    o = CF()
    return {j: CF((1 - k) * np.asarray(P.get(j, o).p) + k * np.asarray(Q.get(j, o).p), slerp_matrix(P.get(j, o).r, Q.get(j, o).r, k)) for j in {*P, *Q}}


def film(s) -> None:
    """The camera between two shots: from where the one stopped to where the next one starts, round the people and not through them. When that would be a whip round half
    the place it cuts once, after the blow has been seen, and nobody jumps at that cut."""
    a, z = s.link
    f, T, hold = s.fight, s.seconds, s.hold
    (c0, v0), (c1, v1) = f.camera(a, a.seconds), f.camera(z, 0.0)
    who = [x for x in s.acts.values() if not x.absent(0.0)] or list(s.acts.values())
    mid = lambda i: np.mean([s.frames(x, i)["Waist"].p for x in who], 0)
    m0, m1 = mid(0), mid(len(s.ts) - 1)
    d0, d1 = c0.p - m0, c1.p - m1
    r0, r1 = (max(1e-3, float(np.hypot(d[0], d[2]))) for d in (d0, d1))
    y0, y1 = math.atan2(d0[0], d0[2]), math.atan2(d1[0], d1[2])
    y1 = y0 + (y1 - y0 + math.pi) % (2 * math.pi) - math.pi
    L = T - hold
    roll = lambda c: math.degrees(math.atan2(-float(c.r[:, 1] @ _level(c)[:, 0]), float(c.r[:, 1] @ _level(c)[:, 1])))
    q0, q1 = roll(c0), roll(c1)
    aim0, aim1 = _aim(c0, m0), _aim(c1, m1)
    s.keys, s.jumps = [], []
    put = lambda t, eye, at, fov, r, how="even": s.keys.append({"t": float(t), "eye": _back(eye), "at": _back(at), "fov": fov, "roll": r, "how": how})
    if hold > 0.02:
        put(0.0, c0.p, aim0, v0, q0, "smooth")
    if abs(y1 - y0) / max(0.05, L) > math.radians(230):
        put(hold, c0.p + (aim0 - c0.p) * 0.05 * min(1.0, hold), aim0, v0, q0)
        t = hold + 0.001
        s.jumps.append(t)
        for k in range(5):  # they come to where the next shot wants them, and the camera is there already and follows
            x = k / 4
            i = s.drawing(t + (T - t) * x)
            go = mid(i) - m1
            put(t + (T - t) * x, c1.p + go * 0.55, aim1 + go * 0.8, v1, q1)
        return
    n = max(2, round(L * 12))
    for k in range(n + 1):
        x = _smooth(k / n)
        m = mid(s.drawing(hold + L * k / n))
        y, r = y0 + (y1 - y0) * x, max(r0 + (r1 - r0) * x, min(r0, r1, 5.0))
        eye = np.array([m[0] + r * math.sin(y), 0.0, m[2] + r * math.cos(y)])
        eye[1] = max(0.45, c0.p[1] + (c1.p[1] - c0.p[1]) * x)
        put(hold + L * k / n, eye, m + (aim0 - m0) * (1 - x) + (aim1 - m1) * x, v0 + (v1 - v0) * x, q0 + (q1 - q0) * x)


def _level(c: CF) -> np.ndarray:
    from flame.xform import look_at
    return look_at((0, 0, 0), -c.r[:, 2]).r


def _aim(c: CF, m: np.ndarray) -> np.ndarray:
    """What a camera looks at, as far away as the people are."""
    ahead = -c.r[:, 2]
    return c.p + ahead * max(3.0, float((m - c.p) @ ahead))


def _back(p) -> tuple[float, float, float]:
    return float(p[0]), float(p[1]), float(-p[2])
