"""Cuts that nobody trips over. A fight is told in shots, and a script says for each where everybody stands and what they do. Between two of them people used
to jump: from the floor to their feet, from one end of the clearing to the other, out of a crater that had only just broken. `join` finds those places and
puts a short shot between them, in which it is seen: whoever lies gets up, whoever has to be somewhere else runs, leaps or falls there, out of exactly the
pose the last picture had into exactly the pose the next one starts with, and the camera swings round them instead of cutting. After a heavy blow it first
stays where it is until what the blow has done has been seen. Cuts between which nobody has to move stay cuts.

    f.flowing = False                  no such shots in this fight
    f.shot(1.2, "years later", fresh=True)   another time or another place: a real cut, on purpose
    f.shot(0.6, "and the other one", plain=True)   only this cut stays as it is: somebody else's face, a hand, two who run towards each other in turn
"""
from __future__ import annotations

import math

import numpy as np

from flame.motion import forward
from flame.xform import CF, look_at, slerp_matrix

HEAVY = {"slam": 0.0, "wall": 0.0, "blast": 0.0, "stab": 1.5, "stomp": 1.5, "land": 1.5, "fall": 1.0}  # what has to be seen for a moment after it: kind, and from which power on
SEEN = 0.8  # seconds that takes
FAR = 15.0  # studs: whoever is further away than that after a cut was not on screen for longer than a leap


def _kind(id: str) -> str:
    return id.rstrip("0123456789").rstrip("-")


def _turn(a, b) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, (float(np.trace(a.T @ b)) - 1) / 2))))


def ends(a, t: float) -> tuple[dict, CF]:
    """(pose, where they stand) of somebody at a time as their blocks have it, before hands meet anything. Quick: nothing else of the shot is worked out."""
    b = getattr(a, "made", None)
    if b is None:
        b = a.made = a.body()
        b.settle_hips(a.shot.seconds)
    return b.pose(t)[0], a.ground(t)


def jump(x, y) -> dict:
    """What somebody would have to do within no time at the cut between act x and act y: studs over the ground, studs up, degrees round, and how far hands and feet are from where they were."""
    (P, g), (Q, h) = ends(x, x.shot.seconds), ends(y, 0.0)
    a, b = (forward(R, root=CF((k.p[0], k.p[1] + 3.0, k.p[2]), k.r))[1] for R, k in ((P, g), (Q, h)))
    va, vb = a["Root"].p - g.p, b["Root"].p - h.p
    limbs = [float(np.linalg.norm((a[j].p - a["Root"].p) - (b[j].p - b["Root"].p))) for j in ("Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle")]
    flat = float(np.hypot(*(h.p - g.p)[[0, 2]]))
    before = max(0.0, x.shot.seconds - 0.09)
    R, r = ends(x, before)
    c = forward(R, root=CF((r.p[0], r.p[1] + 3.0, r.p[2]), r.r))[1]
    fast = max(float(np.linalg.norm(a[j].p - c[j].p)) for j in ("Root", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle")) / max(0.02, x.shot.seconds - before)
    spin = _turn(c["Root"].r, a["Root"].r) / max(0.02, x.shot.seconds - before)
    return {"fast": round(fast, 1), "spin": round(spin), "far": round(flat, 3), "up": round(float((h.p + vb - g.p - va)[1]), 3), "round": _turn(a["Root"].r, b["Root"].r), "limb": max(limbs), "low": float(va[1]), "lying": bool(a["Waist"].r[1, 1] < 0.45 and va[1] < 1.6 and b["Waist"].r[1, 1] > 0.7)}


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
    from . import kept
    for q in reversed(kept.note(f, "seams", lambda: seams(f))):  # from the end, so that the numbers of the cuts before stay right
        if f.shots[q["after"] + 1].plain:
            continue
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
    s.movers, s.link, s.hold, s.piece, s.free, s.without = [w for w in who if w in go], (a, z), hold, z.piece, None, set(z.without)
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
    _threads(s, a, z, here)
    t = 0.0
    for q in f.shots:
        q.start = round(t, 6)
        t += q.length


def _threads(s, a, z, here) -> None:
    """What is strung or held taut across the cut. Nothing of it is there in one picture and gone in the next: what both shots have goes on hanging, what only
    the first one has snaps before our eyes, and what only the next one has shoots out just before it."""
    ends = lambda q: frozenset((e[0].who.id, e[1]) if isinstance(e, tuple) and hasattr(e[0], "who") else tuple(round(float(v)) for v in e) if isinstance(e, (tuple, list)) else id(e) for e in (q["a"], q["b"]))
    old = [q for q in a.lines if q["until"] >= a.seconds and q["cut"] is None and q["fire"] is None]
    new = [q for q in z.lines if q["at"] < 0.1]
    both, held = {ends(q) for q in old} & {ends(q) for q in new}, any(not q.get("strung") for q in new)
    for n, q in enumerate(old):
        stays = q.get("strung") or ends(q) in both
        at = None if stays else round((s.seconds - 0.14 if held else s.hold + 0.05) + 0.02 * (n % 3), 3)
        s.lines.append({**q, "a": here(q["a"]), "b": here(q["b"]), "at": 0.0, "until": 1e9, "drawn": 0.0, "cut": at})
    if s.seconds < 0.3:
        return
    for n, q in enumerate(q for q in new if not q.get("strung") and ends(q) not in both):
        who = [here(e)[0] for e in (q["a"], q["b"]) if isinstance(e, tuple) and hasattr(e[0], "who")]
        if all(w is not None and not w.absent(s.seconds - 0.02) for w in who):
            s.lines.append({**q, "a": here(q["a"]), "b": here(q["b"]), "at": round(max(s.hold, s.seconds - 0.32) + 0.02 * (n % 4), 3), "until": 1e9, "drawn": 0.2, "cut": None, "fire": None})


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
            if still is new:  # in between they stand as the next shot finds them, so nothing has to go over into it
                new.carry = 0.0
        return
    x.last = old
    p = old.ground(old.shot.seconds).p
    a = s.put(x, (float(p[0]), float(-p[2]), float(p[1])), old.faces(old.shot.seconds), stance=new._stance_at(0.0))
    a.between, a.carry, new.before, new.carry = (old, new), 0.0, a, 0.0  # it ends in the very pose the next shot starts with
    if old.held(old.shot.seconds)[0] != a.weapon:
        a.wield(old.held(old.shot.seconds)[0], -0.5)
    for t, w in new.moods[:1]:
        if t <= 0.02:
            a.mood(w, max(0.0, T - 0.2))
    fire = {q[2]: q[3] for q in old.burns if q[1] is None or q[0] + q[1] >= old.shot.seconds - 0.05}
    a.burns = [(0.0, None, what, (fire[what] + power) / 2) for t, _, what, power in new.burns if t < 0.05 and what in fire]
    on = {b[2] for b in a.burns}
    a.burns += [(0.0, min(0.34, 0.6 * T), what, 0.8 * power) for what, power in fire.items() if what not in on]  # what is not alight any more burns down before their eyes: a cut never puts it out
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
    if not lying and _air(a, *A) > 1.6 and _air(a, *Z) > 1.6:  # in the air on both sides of the cut: one flight, and no landing in between
        a.shot.own = [q for q in a.shot.own if q.get("who") != a.who.id or _kind(q["id"]) != "land"]
        for i, t in enumerate(ts):
            k = max(0.0, min(1.0, t / max(1e-6, T - 1 / 24)))
            p = A[1].p + (Z[1].p - A[1].p) * k + np.array([0.0, 4 * k * (1 - k) * min(1.2, 11 * T * T), 0.0])
            a.rows[i], a.roots[i], a.world[i] = _mid(A[0], Z[0], _smooth(k)), CF(p, slerp_matrix(A[1].r, Z[1].r, _smooth(k))), None
        return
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
        if k < 0.16:  # while the blow is still being seen nobody turns to stone: they give a little, on the way to what comes next
            k = max(k, 0.16 * _smooth(t / max(0.12, hold)))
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
    high = [float(r.at(np.asarray(P["Root"].p if "Root" in P else (0, 0, 0)))[1]) for P, r in zip(a.rows, a.roots)]
    down = high[0] - high[-1]
    if hold < T and not lying and down > 1.5:  # from up there it falls, faster and faster, and is not suddenly below
        L = min(T - hold, max(0.2, math.sqrt(2 * down / 88)))
        last = max(i for i, t in enumerate(ts) if t <= hold + L + 1e-6)
        L = max(1e-6, ts[last] - hold)
        for i in range(last):
            if ts[i] > hold:
                y = high[0] - (high[0] - high[last]) * ((ts[i] - hold) / L) ** 1.7
                a.roots[i] = CF(a.roots[i].p + np.array([0.0, y - high[i], 0.0]), a.roots[i].r)


def _air(a, row: dict, root: CF) -> float:
    """Studs between somebody's lower foot and the ground below."""
    from .moments import _Set
    P = forward(row, root=root)[1]
    j = min(("LeftAnkle", "RightAnkle"), key=lambda q: P[q].p[1])
    return float(P[j].p[1]) - 0.4 - _Set(a.shot).floor(P[j].p)[0]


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
    n = max(2, round(L * 12))

    def path(bow: float) -> list[tuple]:
        """The way from one place to the other; `bow` = how much further out it swings in the middle of it."""
        way = []
        for k in range(n + 1):
            x = _smooth(k / n)
            m = mid(s.drawing(hold + L * k / n))
            y, r = y0 + (y1 - y0) * x, max(r0 + (r1 - r0) * x, min(r0, r1, 5.0)) + bow * math.sin(math.pi * k / n)
            eye = np.array([m[0] + r * math.sin(y), 0.0, m[2] + r * math.cos(y)])
            eye[1] = max(0.45, c0.p[1] + (c1.p[1] - c0.p[1]) * x)
            way.append((hold + L * k / n, eye, m + (aim0 - m0) * (1 - x) + (aim1 - m1) * x, v0 + (v1 - v0) * x, q0 + (q1 - q0) * x))
        return way
    ways = [path(b) for b in (0.0, 2.0, 4.0, 6.5)]
    way = next((w for w in ways if _stays(s, w) and _clear(s, w) and _apart(s, w)), None)  # as near as it can without a back that fills the picture or a head over its edge
    if way is None or abs(y1 - y0) / max(0.05, L) > math.radians(230):
        movers = [s.acts[w] for w in s.movers if w in s.acts] or who
        spot = lambda i: np.mean([s.frames(x, i)["Waist"].p for x in movers], 0)
        ts = [hold + L * k / 8 for k in range(9)]
        late = lambda t: (c1.p + (mid(s.drawing(t)) - m1) * 0.55, aim1 + (mid(s.drawing(t)) - m1) * 0.8)
        free = lambda t: _clear(s, [None, *((x, *late(x), v1, q1) for x in ts if x >= t), None])
        from_ = next((t for t in ts[:5] if _sees(s, t, *late(t), v1, movers) and free(t)), None)  # as soon as nobody stands in front of it any more
        until = T if from_ is None else max(hold, from_)
        p0 = spot(0)
        for t in [t for t in ts if t < until - 1e-6] + ([T] if from_ is None else []):  # it stays with whoever gets up or runs
            go = spot(s.drawing(min(t, T - 1e-3))) - p0
            put(t, c0.p + go * 0.45, aim0 + go * 0.9, v0, q0)
        if from_ is None:
            return
        if until > hold:
            put(until, *(lambda go: (c0.p + go * 0.45, aim0 + go * 0.9))(spot(s.drawing(until)) - p0), v0, q0)
        elif not s.keys:
            put(until, c0.p, aim0, v0, q0)
        t = until + 0.001
        s.jumps.append(t)
        for x in [t, *(q for q in ts if q > t + 0.02)]:  # they come to where the next shot wants them, and the camera is there already and follows
            put(x, *late(min(x, T - 1e-3)), v1, q1)
        return
    for t, eye, at, fov, r in way:
        put(t, eye, at, fov, r)


def _sees(s, t: float, eye, at, fov: float, who: list) -> bool:
    """Whether a camera shows one of these people, with nobody right in front of it."""
    i, c, k = s.drawing(min(t, s.seconds - 1e-3)), look_at(eye, at), math.tan(math.radians(fov) / 2)
    if any(np.linalg.norm(s.frames(a, i)[j].p - eye) < 3.4 for a in s.acts.values() if not a.absent(t) for j in ("Neck", "Waist", "Root")):
        return False
    q = [c.inverse().at(s.frames(a, i)["Waist"].p + [0, 0.6, 0]) for a in who if not a.absent(t)]
    return any(-z > 0.5 and abs(x) < -z * k * 16 / 9 * 0.95 and abs(y) < -z * k * 1.05 for x, y, z in q)


def _clear(s, way: list) -> bool:
    """Whether everybody a camera shows on its way keeps the head in the picture, and no back or sleeve fills it."""
    for t, eye, at, fov, _ in way[1:-1]:
        i, c, k = s.drawing(min(t, s.seconds - 1e-3)), look_at(eye, at), math.tan(math.radians(fov) / 2)
        for a in s.acts.values():
            if a.absent(t):
                continue
            P = s.frames(a, i)
            x, y, z = c.inverse().at(P["Waist"].p + [0, 0.4, 0])
            if z > -0.3 or abs(x) > -z * k * 16 / 9:
                continue
            if 4.4 / (-z * 2 * k) > 1.05 and abs(x) < -z * k * 0.9:
                return False
            x, y, z = c.inverse().at(P["Neck"].p + [0, 0.6, 0])
            if z > -0.3 or abs(y) > -z * k * 1.02:
                return False
    return True


def _apart(s, way: list) -> bool:
    """Whether nobody goes past right before somebody else on the way: two pictures in which the one is only a back and the other is gone are a hole in the fight."""
    hid = 0
    for t, eye, at, fov, _ in way:
        i, c = s.drawing(min(t, s.seconds - 1e-3)), look_at(eye, at)
        seen = [c.inverse().at(s.frames(a, i)["Waist"].p + [0, 0.5, 0]) for a in s.acts.values() if not a.absent(t)]
        hid += any(p[2] < -0.3 and q[2] < p[2] - 2.5 and abs(p[0] / -p[2] - q[0] / -q[2]) < 1.25 / -p[2] for p in seen for q in seen)
    return hid < 2


def _stays(s, way: list) -> bool:
    """Whether a camera on its way keeps somebody in the picture that it had at the start and has at the end, and goes through nobody."""
    seen = []
    for t, eye, at, fov, _ in way:
        i, here = s.drawing(min(t, s.seconds - 1e-3)), set()
        c = look_at(eye, at)
        k = math.tan(math.radians(fov) / 2)
        for w, a in s.acts.items():
            if a.absent(t):
                continue
            P = s.frames(a, i)
            if min(np.linalg.norm((P[j].p - eye)) for j in ("Neck", "Waist", "Root")) < 3.4:
                return False
            x, y, z = c.inverse().at(P["Waist"].p + [0, 0.6, 0])
            if -z > 0.5 and abs(x) < -z * k * 16 / 9 * 0.92 and abs(y) < -z * k * 1.05:
                here.add(w)
        seen.append(here)
    return bool(set.intersection(*seen))


def _level(c: CF) -> np.ndarray:
    return look_at((0, 0, 0), -c.r[:, 2]).r


def _aim(c: CF, m: np.ndarray) -> np.ndarray:
    """What a camera looks at, as far away as the people are."""
    ahead = -c.r[:, 2]
    return c.p + ahead * max(3.0, float((m - c.p) @ ahead))


def _back(p) -> tuple[float, float, float]:
    return float(p[0]), float(p[1]), float(-p[2])


def notes(f) -> list[tuple]:
    """What still jumps at a cut: (number of the shot after it from 0, code, what, what to do about it)."""
    from . import kept
    out = []
    for q in kept.note(f, "after", lambda: seams(f)):
        n = q["after"] + 1
        s, z = f.shots[n - 1], f.shots[n]
        if s.link or z.link or z.fresh:
            continue
        for w, j in q["who"].items():
            if j["far"] > 2.2 and not z.plain:
                out.append((n, "cut-jump", f"{w} is {j['far']:.0f} studs away from where the last picture had them.", "Leave the place out in s.put(who): then they go on where they stood. Or show the way there, or say that time has passed: f.shot(..., fresh=True)."))
            if (j["fast"] > 34 or j["spin"] > 420) and (j["limb"] > 2.4 or j["round"] > 70):
                out.append((n, "cut-in-move", f"{w} is in the middle of a move when the picture changes ({'a spin' if j['spin'] > 420 else 'a swing'}), and in the next one it is another move.", "Let the move end before the cut, or let the next shot begin in the same pose and go on the same way. Best is one shot for the whole move, with a camera that goes along: s.follow(...)."))
        if q["rest"] > 0.12 and not z.plain:
            out.append((n, "cut-early", f"The picture changes {SEEN - q['rest']:.1f} s after a heavy blow in shot {n}: nobody sees what it has done.", f"Give shot {n} {q['rest']:.1f} s more, in which they get up."))
        for a in s.things:
            b = next((t for t in z.things if t["id"] == a["id"]), None)
            if b and a is not b and not z.plain and a["keys"] and b["keys"]:
                far = math.dist(a["keys"][-1][1], b["keys"][0][1])
                if far > 1.5:
                    out.append((n, "cut-jump", f"{a['id']} is {far:.0f} studs away from where the last picture had it.", "Let its first key be the last one of the shot before."))
    return out


def jerks(s) -> list[tuple]:
    """What no body does, in a solved shot: (seconds, whose, code, what). A hand that goes there and back from drawing to drawing, hips that are suddenly somewhere else."""
    out, ts = [], s.ts
    if len(ts) < 5:
        return out
    dt = np.diff(ts)
    for a in s.acts.values():
        P = [s.frames(a, i) for i in range(len(ts))]
        off = [a.absent(t) or i in a.whole for i, t in enumerate(ts)]
        X = np.array([p["Root"].p for p in P])
        L = np.linalg.norm(np.diff(X, axis=0), axis=1)
        for i in range(len(L)):
            if not off[i] and not off[i + 1] and L[i] > 1.8 and L[i] / dt[i] > 60 and L[i] > 2.6 * float(np.median(L[max(0, i - 3):i + 4])):
                out.append((round(float(ts[i + 1]), 2), a.who.id, "teleport", f"{L[i]:.1f} studs from one drawing to the next"))
                break
        for j in ("Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle"):
            v = np.diff(np.array([p[j].p for p in P]) - X, axis=0)
            n, least = np.linalg.norm(v, axis=1), 0.5 if "Ankle" in j else 0.3  # quick steps on the spot are steps
            back = [i for i in range(1, len(v)) if not off[i] and dt[i] < 0.1 and min(n[i], n[i - 1]) > least and v[i] @ v[i - 1] < -0.55 * n[i] * n[i - 1]]
            many = next((i for i in back if sum(1 for k in back if 0 <= ts[k] - ts[i] <= 0.4) >= 3), None)
            if many is not None:
                out.append((round(float(ts[many]), 2), a.who.id, "twitch", j))
        at = _whips(np.unwrap([math.atan2(R[0, 2], R[2, 2]) for R in ((a.ground(t).r.T @ p["Waist"].r) for t, p in zip(ts, P))]), ts, off)
        if at is not None:
            out.append((round(at, 2), a.who.id, "whips", "chest"))
    return out + _still(s)


def _whips(yaw, ts, off) -> float | None:
    """When a chest begins to turn far round and back again, over and over: three turns of more than a hundred degrees, each the other way, none longer than 0.4 s from end to end."""
    ends, up = [0], 0
    for i in range(1, len(yaw)):  # the places where it turns back, small wobbles left out
        d = yaw[i] - yaw[ends[-1]]
        if up == 0 or d * up > 0:
            if abs(d) > 0.35 or up:
                up = up or (1 if d > 0 else -1)
                ends.append(i) if len(ends) == 1 else ends.__setitem__(-1, i)
        elif abs(d) > 0.35:
            up = -up
            ends.append(i)
    turns = [(i, j) for i, j in zip(ends, ends[1:]) if abs(yaw[j] - yaw[i]) > 1.85 and ts[j] - ts[i] < 0.4 and not any(off[i:j + 1])]
    for p, q, r in zip(turns, turns[1:], turns[2:]):
        if p[1] == q[0] and q[1] == r[0]:
            return float(ts[p[0]])
    return None


STILL, WAIT = 0.9, 1.0  # studs a second under which nobody seems to move, and how long that may last


def _still(s) -> list[tuple]:
    """A photograph in the middle of a film: everybody in the shot stands like a statue for a second."""
    from .fight import blade
    ts, dt = s.ts, np.diff(s.ts)
    v = np.zeros(len(dt))
    seen = np.zeros(len(dt), bool)
    for a in s.acts.values():
        P = [s.frames(a, i) for i in range(len(ts))]
        X = np.array([[p[j].p for j in ("Root", "Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle")] + ([blade(a, p).p + blade(a, p).r[:, 2] * -2] if a.held(ts[i])[0] else [p["Root"].p]) for i, p in enumerate(P)])
        here = ~np.array([a.absent(t) for t in ts[1:]])
        seen |= here
        v = np.where(here, np.maximum(v, np.linalg.norm(np.diff(X, axis=0), axis=2).max(1) / dt), v)
    out, i = [], 0
    while i < len(dt):
        j = i
        while j < len(dt) and seen[j] and v[j] < STILL:
            j += 1
        if ts[j] - ts[i] >= WAIT:
            out.append((round(float(ts[i]), 2), "everybody", "frozen", f"{ts[j] - ts[i]:.1f}"))
        i = max(j, i + 1)
    return out
