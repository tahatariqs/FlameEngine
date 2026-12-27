"""What a blade leaves on somebody: a dark red gash where it went in, and, when it goes all the way through, two halves.

`B.split(0.98, by=A)` cuts somebody in two exactly where the blade of A goes through at that moment: one straight cut through everything in its way, the clothes, the chest and both
arms. A thin red line runs round all of it, then the upper half slides off along the cut, what was cut off the arms drops, the lower half goes down on its knees and over. Inside there is
flesh, a hollow with gut in it, a backbone (flame.flesh); Flame FX lets the blood pour out and run together on the ground. The game does the same with the character that plays it (`for_game`).
Every hit with an edge (`way="cut"` or "thrust") leaves a gash that stays to the end of the fight. `f.blood = False` leaves all of it out."""
from __future__ import annotations

import math

import numpy as np

from flame import flesh
from flame.motion import R15, SIZES, forward
from flame.xform import CF, axis_angle, euler_of, slerp_matrix

UPPER = frozenset(j for j in R15 if j.startswith(("Waist", "Neck", "LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist")))
INSIDE, FLESH, RIM = "#3C0508", "#7E0D14", "#B3161E"  # the depth of a cut, its faces, its edge
SEAM = SIZES["Waist"][1] / 2  # from the middle of the upper body down to where it ends
FALLS = 0.95  # seconds from the moment they come apart to the moment the upper half lies
STEEP, HIGH, LOW = 26.0, 0.42, -0.62  # how slanted a cut may be, and how far from the middle of the chest


def _put(f: CF, X: np.ndarray) -> np.ndarray:
    return X @ np.asarray(f.r).T + f.p


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _low(P: dict, joints) -> float:
    """The lowest corner of some parts of a body."""
    return min(float(P[j].p[1] - np.abs(P[j].r[1]) @ (np.array(SIZES[j]) / 2)) for j in joints)


def _tipped(P: dict, joints, about, way, angle: float, turned: float, slid, drop: float, floor: float) -> CF:
    """Some parts, stiff: turned round their own length by `turned`, tipped over towards `way`, moved, and never under the floor."""
    return _moved(P, joints, about, axis_angle(np.cross((0, 1, 0), way), math.radians(angle)) @ axis_angle((0, 1, 0), math.radians(turned)), slid, drop, floor)


def _flattened(r) -> np.ndarray:
    """The nearest way a long box can lie on the ground: its length along it, and one of its sides down."""
    r = np.asarray(r, float)
    long = _flat(r[:, 1])
    r = axis_angle(np.cross(r[:, 1], long), math.acos(max(-1.0, min(1.0, float(r[:, 1] @ long))))) @ r if abs(r[1, 1]) > 1e-4 else r
    over = math.atan2(float(r[1, 0]), float(r[1, 2]))  # how far it is rolled round its length
    rest = over - round(over / (math.pi / 2)) * math.pi / 2
    return min((axis_angle(long, a) @ r for a in (rest, -rest)), key=lambda m: abs(m[1, 0] * m[1, 2]))


def _moved(P: dict, joints, about, R, slid, drop: float, floor: float) -> CF:
    """Some parts, stiff: turned by R round a place, moved, and never under the floor."""
    M = CF(np.asarray(about) - R @ np.asarray(about) + np.asarray(slid) - np.array([0, drop, 0]), R)
    under = floor + 0.02 - _low({j: M * P[j] for j in joints}, joints)
    return CF(M.p + np.array([0, max(0.0, under), 0]), M.r)


def _flat(v) -> np.ndarray:
    v = np.asarray(v, float) * [1, 0, 1]
    return v / (float(np.linalg.norm(v)) or 1.0)


def _angle(a, b) -> float:
    """How far one turns round the upright from one way to another, in degrees."""
    return (math.degrees(math.atan2(a[2], a[0]) - math.atan2(b[2], b[0])) + 180) % 360 - 180


def limp(row: dict, x: float, side: int) -> dict:
    """Arms and a head without strength on somebody who lies on their back: both arms flat on the ground, one far out, one near the body."""
    much, out = _ease((x - 0.10) / 0.55), dict(row)
    for S, k in (("Left", 1), ("Right", -1)):
        far = 74 if k == side else 34
        for joint, m in ((S + "Shoulder", axis_angle((0, 0, 1), math.radians(-far * k)) @ axis_angle((1, 0, 0), math.radians(-6))), (S + "Elbow", axis_angle((1, 0, 0), math.radians(6))), (S + "Wrist", np.eye(3))):
            was = row.get(joint, CF())
            out[joint] = CF(was.p, slerp_matrix(np.asarray(was.r), m, much))
    was = row.get("Neck", CF())
    out["Neck"] = CF(was.p, slerp_matrix(np.asarray(was.r), axis_angle((0, 0, 1), math.radians(-10 * side)), much))
    return out


def plane(shot, a, h: dict) -> tuple[np.ndarray, np.ndarray]:
    """Where the cut goes: (a place, the way up from it), seen from the upper body. Out of the blade itself, if there is one near: the plane it sweeps at that moment."""
    from .fight import blade
    i = shot.drawing(h["t"])
    W = shot.frames(a, i)["Waist"]
    slope, high, by = h.get("slope"), h.get("high"), h.get("by")
    if by is not None and by.weapon and slope is None:
        k, l = max(0, i - 1), min(len(shot.ts) - 1, i + 1)
        F = [blade(by, shot.frames(by, j)) for j in (k, i, l)]
        mid = [f.at((0, 0, -2.4)) for f in F]
        n = np.cross(F[1].r[:, 2], mid[2] - mid[0])
        if np.linalg.norm(n) > 1e-6:
            n = n / np.linalg.norm(n) * (1 if n[1] >= 0 else -1)
            m = W.r.T @ n
            slope = math.degrees(math.atan2(-m[0], m[1]))
            if high is None and abs(n[1]) > 0.3:
                high = float((W.r.T @ (np.array([W.p[0], F[1].p[1] - (n[0] * (W.p[0] - F[1].p[0]) + n[2] * (W.p[2] - F[1].p[2])) / n[1], W.p[2]]) - W.p))[1])
    slope = 14.0 * h["side"] if slope is None else slope
    slope = math.copysign(min(STEEP, max(9.0, abs(slope))), slope or 1.0)  # never quite level: the upper half has to slide off
    q = math.radians(slope)
    if high is None or by is not None:  # through both arms where they hang, not past a hand by a finger: the nearest height at which it does
        want = -0.05 if high is None else high
        ends = [W.inverse().at(shot.frames(a, i)[S + "Wrist"].at((0, -SIZES[S + "Wrist"][1] / 2, 0))) for S in ("Left", "Right")]
        deep = lambda y: sum(min(0.25, float((np.array([0.0, y, 0.0]) - e) @ [-math.sin(q), math.cos(q), 0.0])) for e in ends)
        high = max(np.linspace(LOW, HIGH, 27), key=lambda y: deep(y) - 0.25 * abs(y - want))
    return np.array([0.0, min(HIGH, max(LOW, high)), 0.0]), np.array([-math.sin(q), math.cos(q), 0.0])


def _begin(shot, a, i: int, h: dict) -> dict:
    """Everything that has to be known about somebody at the moment they come apart; the rest follows from it, in this shot and in all after it."""
    P = shot.frames(a, i)
    c, n = h["plane"]
    W = P["Waist"]
    floor = max(0.0, _low(P, ("LeftAnkle", "RightAnkle")))
    K = {"row": dict(a.rows[i]), "root": a.roots[i], "P": {j: CF(f.p, f.r) for j, f in P.items()}, "c": W.at(c), "n": W.r @ n, "plane": (c, n), "floor": floor, "arms": {}, "side": 1 if n[0] < 0 else -1, "id": a.who.id}
    for S in ("Left", "Right"):
        for j in (S + "Shoulder", S + "Elbow", S + "Wrist"):
            end = P[j].at((0, -SIZES[j][1] / 2, 0))
            if (end - K["c"]) @ K["n"] < 0:
                f = P[j].inverse()
                rest = [S + q for q in ("Shoulder", "Elbow", "Wrist")][[S + "Shoulder", S + "Elbow", S + "Wrist"].index(j):]
                K["arms"][S] = {"joint": j, "at": f.at(K["c"]), "n": f.r @ K["n"], "rest": rest}
                break
    K["faces"] = _faces(a, K)
    return K


def _faces(a, K: dict) -> list[dict]:
    """The faces of the cut: where each one is, on whom, and what lies on it."""
    from flame import avatar
    out, body = [], avatar.usual(a.who.look.get("body"))
    for part in ("Waist", *(q["joint"] for q in K["arms"].values())):
        c, n = K["plane"] if part == "Waist" else next((q["at"], q["n"]) for q in K["arms"].values() if q["joint"] == part)
        c, n = np.asarray(c, float), np.asarray(n, float)
        V, _, T = avatar.part(part, body)[:3]
        X = np.asarray(V, float)[np.asarray(T, int).reshape(-1, 3)]
        across = _unit(np.cross(n, (0, 0, 1.0)))
        F = CF(c - n * 0.0, np.column_stack([across, n, np.cross(across, n)]))  # x to the right, y out of the lower face, z to the back
        Q = flesh.section(X, (X - c) @ n)
        if len(Q) < 3:
            continue
        O = flesh.hull(((Q - F.p) @ F.r)[:, [0, 2]])
        if len(O) < 3 or min(np.ptp(O, axis=0)) < 0.2:
            continue
        kind = "body" if part == "Waist" else "limb"
        seed = 1 + len(out) * 5
        both = {}
        for up in (True, False):  # the face that looks up is on the lower half
            both[up] = [(flesh.face(O, kind, up, seed), None)]
            if kind == "body":
                both[up] += [(m, None) for m in flesh.coils(O, up, seed + 2, 0.115)[: 2 if up else 1]]
        out.append({"joint": part, "frame": F, "outline": O, "meshes": both})
    return out


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / (float(np.linalg.norm(v)) or 1.0)


def state(K: dict, x: float) -> dict:
    """How somebody is, x seconds after they came apart: the pose they would have in one piece, and how far each piece has moved from there. The upper half slides off
    along the cut, turns and lands on its back; what was cut off the arms drops beside them; the knees of the lower half give way and it falls forward, away from it."""
    kept = K.setdefault("states", {})
    key = round(x, 4)
    if key in kept:
        return kept[key]
    k, floor, P0 = K["side"], K["floor"], K["P"]
    row = limp(_give(K["row"], x), x, k)
    P = forward(row, root=K["root"])[1]
    down_hill = _unit(-np.array([0, 1.0, 0]) + K["n"] * K["n"][1])  # the way things slide on the cut
    side, front = _flat(down_hill), _flat(-P0["Root"].r[:, 2])
    way = _flat(side * 0.9 - front * 0.8)
    slid = min(1.0, max(0.0, x) / 0.34) ** 1.6  # first it only slides, along the cut and nowhere else
    tip = 90.0 * min(1.0, max(0.0, x - 0.08) / 0.74) ** 2.3  # what slides on a slope leans over it from the first moment
    if tip >= 90:
        tip = 90.0 + 5.0 * math.exp(-(x - 0.82) * 7) * abs(math.cos((x - 0.82) * 11))
    fall, lies = max(0.0, x - 0.46), _ease((x - 0.24) / 0.5)
    torso = {j: P[j] for j in UPPER if j in ("Waist", "Neck") or not any(j in q["rest"] for q in K["arms"].values())}
    up = _tipped(torso, tuple(torso), K["c"] + way * 0.5, way, tip, _angle(-front, way) * lies, down_hill * 0.95 * slid + way * 1.9 * _ease(fall / 0.42), 34.0 * fall * fall, floor)
    if x < 0.30:  # it lies on the cut: nothing holds it up but the lower half
        up = _tipped(torso, tuple(torso), K["c"] + way * 0.5, way, tip, 0.0, down_hill * 0.95 * slid, 0.0, -1e3)
        more = _ease((x - 0.20) / 0.10)
        if more > 0:
            q = _tipped(torso, tuple(torso), K["c"] + way * 0.5, way, tip, _angle(-front, way) * lies, down_hill * 0.95 * slid, 0.0, -1e3)
            up = CF(up.p + (q.p - up.p) * more, slerp_matrix(up.r, q.r, more))
    y = max(0.0, x - 0.52)
    ahead = _flat(front - side * 0.45)
    foot = P["Root"].p * [1, 0, 1] + ahead * 0.4 + np.array([0, floor, 0])
    legs = [j for j in R15 if j not in UPPER]
    down = _tipped(P, legs, foot, ahead, 90.0 * min(1.0, y / 0.62) ** 2.0, _angle(front, ahead) * _ease(y / 0.6), ahead * 0.6 * _ease(y / 0.6), 0.0, floor)
    loose = {}
    for S, q in K["arms"].items():
        z = max(0.0, x - 0.04)
        out = _flat(P0["Waist"].r[:, 0] * (-1 if S == "Left" else 1) + front * (0.5 if S == "Left" else -0.2))
        top = P0[q["joint"]].at(q["at"] * [0, 1, 0])
        slid, drop, turned = out * 1.2 * _ease(z / 0.55), 26.0 * z * z, (30 if S == "Left" else -50) * _ease(z / 0.6)
        free = _tipped(P0, tuple(q["rest"]), top, out, 90.0 * min(1.0, z / 0.42) ** 1.4, turned, slid, drop, floor)
        lies = _ease((z - 0.16) / 0.34)  # however the arm was held: in the end it lies on its side, along the ground
        if lies > 0:
            free = _moved(P0, tuple(q["rest"]), top, slerp_matrix(free.r, _flattened(free.r @ P0[q["rest"][0]].r) @ P0[q["rest"][0]].r.T, lies), slid, drop, floor)
        loose[S] = free
    kept[key] = {"row": row, "P": P, "up": up, "down": down, "loose": loose}
    return kept[key]


def _give(row: dict, x: float) -> dict:
    """The joints of legs without strength: first the knees give way, on the ground they lie nearly straight, one a little drawn up."""
    much, lie = _ease((x - 0.30) / 0.45), _ease((x - 0.70) / 0.45)
    out = dict(row)
    for s, hip, knee, wide in (("Left", 34, -78, 9), ("Right", 26, -60, -12)):
        end_h, end_k = (-2, -26) if s == "Left" else (-2, -4)
        for joint, deg, w in ((s + "Hip", hip + (end_h - hip) * lie, wide * lie), (s + "Knee", knee + (end_k - knee) * lie, 0), (s + "Ankle", -40 * lie, 0)):
            was = row.get(joint, CF())
            out[joint] = CF(was.p, slerp_matrix(np.asarray(was.r), axis_angle((0, 0, 1), math.radians(-w)) @ axis_angle((1, 0, 0), math.radians(deg)), much))
    return out


def come_apart(shot) -> None:
    """After everybody has been posed: whoever is cut in two comes apart, and every wound is put where it belongs."""
    n, blood = shot.fight.shots.index(shot), shot.fight.blood
    for a in shot.acts.values():
        a.whole = {}
        here = [i for i, t in enumerate(shot.ts) if not any(x <= t + 1e-6 < y for x, y in a.gone)]
        h = a.halves
        if h and blood:
            if h["in"] is not shot and a.who.cut is None:  # how it was cut is worked out where it was cut
                h["in"].solve()
            if a.who.cut is None or a.who.cut["shot"] > n:
                h["plane"] = plane(shot, a, h)
            for i in here:
                t = shot.ts[i]
                if t < h["t"] - 1e-6:
                    continue
                if t < h["opens"] - 1e-6:  # cut, and it does not know yet: only a line, and the upper half a finger further
                    P = {j: CF(f.p, f.r) for j, f in shot.frames(a, i).items()}
                    c, m = h["plane"]
                    W = P["Waist"]
                    hill = _unit(-np.array([0, 1.0, 0]) + (W.r @ m) * float((W.r @ m)[1]))
                    k = _begin(shot, a, i, h) if h.get("early") is None else h["early"]
                    h["early"] = k
                    a.whole[i] = (P, {"P": P, "up": CF(hill * 0.05 * _ease((t - h["t"]) / 0.25)), "down": CF(), "loose": {S: CF(hill * 0.03 - np.array([0, 0.03, 0])) for S in k["arms"]}}, k, _ease((t - h["t"]) / 0.12))
                    continue
                if a.who.cut is None or a.who.cut["shot"] > n or a.who.cut["shot"] == n and a.who.cut["at"] != h["opens"]:
                    a.who.cut = {**_begin(shot, a, i, h), "shot": n, "at": h["opens"]}
                K = a.who.cut
                q = state(K, t - h["opens"])
                a.roots[i] = q["down"] * K["root"]
                a.world[i] = None
                base = forward({"Root": q["row"].get("Root", CF())}, root=a.roots[i])[1]["Root"]
                _, c0, c1 = R15["Waist"]
                a.rows[i] = {**q["row"], "Waist": (base * CF(c0)).inverse() * (q["up"] * q["P"]["Waist"]) * CF(c1)}
                a.whole[i] = (q["P"], q, K, 1.0)
                a.world[i] = forward(a.rows[i], root=a.roots[i])[1]
                for S, arm in K["arms"].items():  # what was cut off an arm lies by itself: whatever holds on to it, burns on it or falls to ashes with it looks there
                    a.world[i].update({j: q["loose"][S] * q["P"][j] for j in arm["rest"]})
            if a.whole and a.who.cut is not None:
                strew(a.who.cut, [shot.ts[i] - h["opens"] for i in a.whole])
        _wounds(shot, a, here, n, blood)


def _wounds(shot, a, here: list[int], n: int, blood: bool) -> None:
    """The gashes somebody has by now."""
    for w in a.who.gashes if blood else ():
        at = [i for i in here if w["shot"] < n or w["shot"] == n and shot.ts[i] >= w["t"] - 1e-6]
        _stick(shot, at, a, w["joint"], (0, 0, 0), _gash(a.who, w), "gash")


def _stick(shot, at: list[int], a, joint: str, offset, boxes: list, name: str) -> None:
    """Blocks that sit on a part of somebody: drawing by drawing where the part is, and gone when they are."""
    if not at or not boxes:
        return
    keys, was = [], None
    for i in at:
        f = shot.frames(a, i)[joint] * CF(offset)
        e = np.array(euler_of(f.r), float)
        if was is not None:
            e = was + (e - was + 180) % 360 - 180
        was = e
        end = shot.ts[i + 1] if i + 1 < len(shot.ts) else shot.seconds + 0.01
        spot, turn = (float(f.p[0]), float(f.p[1]), float(-f.p[2])), tuple(float(q) for q in e)
        keys += [(shot.ts[i], spot, turn), (end - 5e-4, spot, turn)]
    shot.things.append({"id": f"{a.who.id}-{name}", "keys": keys, "boxes": [(s, (p[0], p[1], -p[2]), c, *turn) for s, p, c, *turn in boxes], "made": "cloth", "glow": 0.12, "stuck": (a.who.id, joint, tuple(offset)), "eaten": a.eaten})


# --- where the skin or the cloth is ---------------------------------------------------------------------------------------------
def _cloth(who) -> list:
    """All the triangles somebody is made of and wears, standing straight, seen from the middle of the upper body."""
    if who.surface is None:
        from .look import dressed
        P = forward({})[1]
        back, out = P["Waist"].inverse(), []
        for f, mesh, *_ in dressed(P, who.look):
            if not isinstance(mesh, str):
                out.append(_put(back * f, np.asarray(mesh[0], float)[np.asarray(mesh[2], int)].reshape(-1, 3)).reshape(-1, 3, 3))
        who.surface = np.concatenate(out)
    return who.surface


def _gash(who, w: dict) -> list:
    """One cut: wide in its middle, running out thin, dark inside. It lies on the cloth, on the side the blade came from."""
    x, y, z = SIZES[w["joint"]]
    front = w["face"]
    if w["joint"] == "Waist":
        T = _cloth(who).reshape(-1, 3)
        near = T[(np.abs(T[:, 0]) < 0.8) & (np.abs(T[:, 1] - w["high"]) < 0.5) & (np.abs(T[:, 2]) < 1.2)]
        deep = float(np.quantile(near[:, 2] * front, 0.97)) if len(near) else z / 2
        deep = min(max(deep, z / 2), z / 2 + 0.4)
    else:
        deep = z / 2
    long, q = min(x * 0.92, w["long"]), math.radians(w["slope"])
    along = lambda u: (w["right"] + math.cos(q) * u, w["high"] + math.sin(q) * u, (deep + 0.015) * front)
    rows = []
    for u, share, thick in ((0.0, 0.52, 1.0), (-0.36, 0.30, 0.55), (0.36, 0.30, 0.55)):
        rows += [((long * share, 0.20 * thick, 0.05), along(long * u), RIM, (0, 0, w["slope"])), ((long * share * 0.96, 0.10 * thick, 0.08), along(long * u), INSIDE, (0, 0, w["slope"]))]
    return rows


def gash(who, shot: int, t: float, spot: str, power: float, slope: float, behind: bool = False) -> None:
    """Remembers a wound, for this shot and all that follow."""
    from .fight import SPOTS
    joint, at = SPOTS.get(spot, SPOTS["chest"])
    if joint in ("Neck", "Root"):  # nobody's face is cut open: it goes over the chest
        joint, at = "Waist", (0, 0.45 if joint == "Neck" else -0.5, 0)
    if sum(1 for w in who.gashes if w["joint"] == joint) >= 4:
        return
    who.gashes.append({"shot": shot, "t": t, "joint": joint, "right": 0.0, "high": float(at[1]) * 0.8 if joint == "Waist" else 0.0, "face": 1.0 if behind else -1.0, "long": 0.9 + 0.5 * power, "slope": slope})


# --- the picture of somebody in two ---------------------------------------------------------------------------------------------
def shapes(rows, P: dict, q: dict, K: dict, line: float = 1.0):
    """Everything somebody is drawn with in the pose they would have in one piece (P), cut along the plane and each piece where it has got to (q, see `state`), with
    the faces of the cut on both sides."""
    names = list(R15)
    C, R, H = np.array([P[j].p for j in names]), np.array([P[j].r for j in names]), np.array([SIZES[j] for j in names]) / 2
    W, (c, n) = P["Waist"], K["plane"]
    c, n = W.at(c), W.r @ n
    order = {j: i for i, j in enumerate(names)}
    apart = {S: q["loose"][S] for S in K["arms"]}
    opened = "row" in q  # they have come apart, not only been cut

    def off(S, j):  # what is cut off an arm stays as it was at that moment, whatever the shoulder does
        return apart[S] * K["P"][j] * P[j].inverse() if opened else apart[S]

    def cut(X, f, near):
        """One mesh, corner by corner in its own places: [(how it has moved, its triangles)]."""
        G = _put(f, X[:, :, :3].reshape(-1, 3)).reshape(-1, 3, 3)
        out, ours = [], np.zeros(len(X), bool)
        for S, w in K["arms"].items():
            for j in ("Shoulder", "Elbow", "Wrist"):
                m = near == order[S + j]
                ours |= m
                if not m.any():
                    continue
                if S + j == w["joint"]:
                    J = P[S + j]
                    side = (G[m] - J.at(w["at"])) @ (J.r @ w["n"])
                    out += [(q["up"], flesh.clip(X[m], side)), (off(S, S + j), flesh.clip(X[m], -side))]
                else:
                    out.append((off(S, S + j) if S + j in w["rest"] else q["up"], X[m]))
        legs = np.isin(near, [order[j] for j in names if j not in UPPER]) & ~ours
        top = np.isin(near, [order[j] for j in names if j in UPPER and j != "Waist"]) & ~ours
        rest = ~(legs | top | ours)
        side = (G - c) @ n
        rest |= legs & (side.max(1) > 0)  # a sash or a skirt that begins above the cut
        out += [(q["down"], X[legs & ~rest]), (q["up"], X[top]), (q["up"], flesh.clip(X[rest], side[rest])), (q["down"], flesh.clip(X[rest], -side[rest]))]
        return out

    for f, mesh, *more in rows:
        if isinstance(mesh, str):
            i = int(_nearest(np.asarray(f.p)[None], C, R, H)[0])
            up = names[i] in UPPER and (names[i] != "Waist" or (np.asarray(f.p) - c) @ n > 0)
            yield (q["up"] if up else q["down"]) * f, mesh, *more
            continue
        uv, picture = getattr(mesh, "uv", None), getattr(mesh, "picture", None)
        T = np.asarray(mesh[2], int).reshape(-1, 3)
        X = np.concatenate([np.asarray(mesh[0], float)[T], np.asarray(mesh[1], float)[T], *([np.asarray(uv, float)[T]] if picture else [])], 2)
        near = _nearest(_put(f, X[:, :, :3].mean(1)), C, R, H)
        if (near == order["Neck"]).mean() > 0.2:  # hair goes with the head, however long it is
            yield q["up"] * f, mesh, *more
            continue
        rows_ = cut(X, f, near)
        if not any(len(Y) for _, Y in rows_):
            continue
        most = max(rows_, key=lambda r: len(r[1]))
        if len(most[1]) > 0.93 * len(X) and len(X) > 60 and most[0] in (q["up"], q["down"]):  # what hangs over the cut by a little stays in one piece: a bow, the ends of a belt
            yield most[0] * f, mesh, *more
            continue
        for move, Y in rows_:
            if len(Y):
                yield move * f, _part(Y, picture, getattr(mesh, "tint", None)), *more
    white = (1.0, 1.0, 1.0)
    for face in K["faces"]:
        j = face["joint"]
        S = None if j == "Waist" else j.replace("Shoulder", "").replace("Elbow", "").replace("Wrist", "")
        F = P[j] * face["frame"]
        for mesh, _ in face["meshes"][True]:  # it looks up: on the lower half, or on what fell off the arm
            yield (q["down"] if S is None else off(S, j)) * F, mesh, white, 0.0, "wet"
        for mesh, _ in face["meshes"][False]:
            yield q["up"] * F, mesh, white, 0.0, "wet"
        if not opened and line > 0.02:  # the line that runs round everything the blade went through
            O = np.asarray(face["outline"], float)
            mid = O.mean(0)
            ring = np.array([(p[0], 0.0, p[1]) for p in (*(mid + (O - mid) * 1.09), mid + (O[0] - mid) * 1.09)])
            fine = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(ring, ring[1:])] + [ring[-1:]])
            yield F, flesh.tube(fine, 0.07 * line, "lump"), white, 0.9, "wet"
    if opened:
        for points in q.get("ropes", ()):
            yield CF(), flesh.tube(points, 0.105), white, 0.0, "wet"
        for f, mesh in q.get("bits", ()):
            yield f, mesh, white, 0.0, "wet"


def _part(Y: np.ndarray, picture=None, tint=None):
    from flame.people import Loose
    Z = Y.reshape(-1, Y.shape[2])
    part = Loose((Z[:, :3], Z[:, 3:6], np.arange(len(Z)).reshape(-1, 3)))
    if picture:
        part.uv, part.picture = Z[:, 6:8], picture
        if tint is not None:
            part.tint = tint
    return part


def wounds(K: dict, seconds: float = 4.0) -> list[dict]:
    """Where it bleeds, for Flame FX: the faces of the cut on every piece, on their way (see flame.blood)."""
    ts = sorted({*np.round(np.arange(0, 1.7, 0.1), 3), 2.2, 3.0, seconds})
    out, n = [], K["n"]
    hill = _flat(-np.array([0, 1.0, 0]) + n * n[1])
    for face in K["faces"]:
        j, body = face["joint"], face["joint"] == "Waist"
        F = K["P"][j] * face["frame"]
        half = np.ptp(np.asarray(face["outline"]), axis=0) / 2 * 0.82
        S = None if body else j.replace("Shoulder", "").replace("Elbow", "").replace("Wrist", "")
        for up in (True, False):  # on the lower piece it looks up
            rows = []
            for x in ts:
                q = state(K, float(x))
                M = (q["down"] if body else q["loose"][S]) if up else q["up"] if body else q["up"] * q["P"][S + "Shoulder"] * K["P"][S + "Shoulder"].inverse()
                rows.append((M.at(F.p), M.r @ F.r[:, 1] * (1 if up else -1)))
            out.append({"t": [float(x) for x in ts], "p": [_l(p) for p, _ in rows], "n": [_l(v) for _, v in rows], "half": _l(half), "way": _l(hill * (0.8 if body else 0.4)), "spurt": (0.75 if up else 0.55) if body else 0.22, "pour": (0.9 if up else 1.1) if body else 0.35, **({"lid": 0.45} if body else {})})
    return out


def for_game(K: dict, end: float = 1.6) -> dict:
    """What the game needs to take a character apart where the blade went (runtime: Motion/Cut.luau): which parts are divided and by which plane, seen from the part;
    what has come off whole; the road of what was cut off the arms, seen from the middle of the fight, in seconds since they came apart; the flesh on both sides."""
    from flame.motion import PART as name
    from flame.xform import quaternion
    P = K["P"]

    def q4(f):
        w, x, y, z = quaternion(np.asarray(f.r))
        return [round(float(v), 4) + 0.0 for v in (*f.p, x, y, z, w)]

    parts, faces, roads = [], [], {}

    def one(joint, c, n, road, at):
        parts.append({"part": name[joint], "size": _l(SIZES[joint]), "c": _l(c), "n": _l(n), "at": q4(at), **({"road": road} if road else {})})

    one("Waist", *K["plane"], None, P["Root"].inverse() * P["Waist"])
    for S, w in K["arms"].items():
        for j in w["rest"]:
            if j == w["joint"]:
                one(j, w["at"], w["n"], S, P[j])
            else:
                parts.append({"part": name[j], "size": _l(SIZES[j]), "road": S, "at": q4(P[j])})
        roads[S] = [[round(float(x), 3), *q4(state(K, float(x))["loose"][S])] for x in np.linspace(0, end, 25)]
    for face in K["faces"]:
        j, body = face["joint"], face["joint"] == "Waist"
        O = np.asarray(face["outline"], float)
        for up in (True, False):
            for mesh in (flesh.face(O, "body" if body else "limb", up, 1, *((36, 9) if body else (18, 5))), *(flesh.coils(O, up, 3, 0.115, 44, 5)[: 2 if up else 1] if body else ())):
                V, T, tint = flesh.plain(mesh)
                mid, tint = (V.max(0) + V.min(0)) / 2, np.round(tint * 255).astype(int)
                faces.append({"part": name[j], "up": up, "at": q4(face["frame"] * CF(mid)), "v": [x for p, c in zip(np.round(V - mid, 3).tolist(), tint.tolist()) for x in (*p, *c)], "t": (T + 1).ravel().tolist()})
    return {"from": "root", "hips": _l(SIZES["Root"]), "parts": parts, "roads": roads, "faces": faces}


def _l(v) -> list[float]:
    return [round(float(x), 3) for x in v]


def strew(K: dict, xs: list[float]) -> None:
    """What hangs between the halves and what falls out of them, for the times x after they came apart (in order, from 0): it goes into the states of these times."""
    face = next((q for q in K["faces"] if q["joint"] == "Waist"), None)
    if face is None or not xs:
        return
    F, floor = K["P"]["Waist"] * face["frame"], K["floor"]
    half = np.ptp(np.asarray(face["outline"]), axis=0) / 2
    grid = sorted({0.0, *(x for x in xs if x >= 0)})
    way = lambda x: state(K, max(0.0, x))
    lines = []
    for i, (u, v, w, z, long) in enumerate(((-0.35, -0.1, 0.30, 0.1, 2.3), (0.30, 0.1, -0.10, -0.2, 3.1), (0.0, -0.25, 0.42, 0.0, 1.7))):
        ends = lambda x, u=u, v=v, w=w, z=z: (way(x)["down"].at(F.at((u * half[0], -0.05, v * half[1]))), way(x)["up"].at(F.at((w * half[0], 0.05, z * half[1]))))
        lines.append(flesh.rope(ends, grid, long, 15, 3 + i, floor, 0.10, 0.95 + 0.1 * i))
    rng, bits = np.random.default_rng(11), []
    hill = _flat(-np.array([0, 1.0, 0]) + K["n"] * K["n"][1])
    for i in range(13):  # torn pieces: thrown out, over the ground once, and still
        p = F.at(((rng.random() - 0.5) * 1.6 * half[0], 0.1, (rng.random() - 0.5) * 1.4 * half[1]))
        a = rng.random() * 2 * math.pi
        v = np.array([math.cos(a), 0, math.sin(a)]) * (1.5 + 5 * rng.random()) + hill * 3 + np.array([0, 4 + 9 * rng.random(), 0])
        big, turn, late = 0.14 + 0.20 * rng.random() ** 2, rng.random(3) * 14 - 7, 0.05 * rng.random()
        bits.append((p, v, big, turn, late, flesh.lump(20 + i, big)))
    for n, x in enumerate(grid):
        q = state(K, x)
        q["ropes"] = [r[n] for r in lines]
        q["bits"] = []
        for p, v, big, turn, late, mesh in bits:
            z = max(0.0, x - late)
            drop = (v[1] + math.sqrt(v[1] ** 2 + 2 * 44 * max(0.0, p[1] - floor - big * 0.4))) / 44  # when it meets the ground
            on = min(z, drop)
            at = p + v * on - np.array([0, 22.0 * on * on, 0])
            if z > drop:
                at = at + v * [1, 0, 1] * 0.16 * (1 - math.exp(-(z - drop) * 7))
                at[1] = floor + big * 0.4
            spin = turn * (on + 0.12 * (1 - math.exp(-(z - on) * 8)))
            q["bits"].append((CF(at, axis_angle((1, 0, 0), spin[0]) @ axis_angle((0, 1, 0), spin[1]) @ axis_angle((0, 0, 1), spin[2])), mesh))


def _nearest(X, C, R, H) -> np.ndarray:
    q = np.einsum("wji,nwj->nwi", R, X[:, None] - C[None])
    return np.linalg.norm(np.maximum(np.abs(q) - H, 0), axis=2).argmin(1)


# --- the picture of somebody the fire takes ---------------------------------------------------------------------------------------
def _fine(mesh, most: float = 0.32):
    """The corners of a mesh, three to a triangle, cut up until no edge is longer than `most`: (places, normals, places on the picture or None)."""
    T = np.asarray(mesh[2], int).reshape(-1, 3)
    uv = getattr(mesh, "uv", None)
    X = np.concatenate([np.asarray(mesh[0], float)[T], np.asarray(mesh[1], float)[T], *([np.asarray(uv, float)[T]] if uv is not None else [])], 2)
    for _ in range(5):
        long = np.linalg.norm(X[:, :, :3] - np.roll(X[:, :, :3], -1, 1), axis=2)
        big = long.max(1) > most
        if not big.any() or len(X) > 60000:
            break
        Y, k = X[big], long[big].argmax(1)
        at = np.arange(len(Y))
        a, b, c = Y[at, k], Y[at, (k + 1) % 3], Y[at, (k + 2) % 3]
        m = (a + b) / 2
        X = np.concatenate([X[~big], np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    return X


def _lumps(p: np.ndarray) -> np.ndarray:
    """Uneven, 0 to 1, the same wherever it is asked for: where the fire eats first."""
    q = sum(np.sin(p @ np.array(w) + s) for w, s in (((2.3, 1.1, -1.7), 0.4), ((-1.3, 3.1, 2.2), 2.1), ((4.1, -2.7, 3.3), 4.0), ((-5.2, 4.4, 1.9), 1.2)))
    return np.clip(0.5 + q / 5.0, 0, 1)


def eaten(rows, x: float):
    """Everything somebody is drawn with while the fire takes them (x from 0 to 1): it turns black from the outside in, holes with glowing rims eat through it, and in
    the end nothing is there."""
    from flame.people import Loose
    from flame.cinema import rgb
    black, holes = _ease(x / 0.45), (x - 0.25) / 0.75
    tone = np.array([1.0, 1.0, 1.0]) * (1 - black) + np.array([0.085, 0.065, 0.060]) * black
    for f, mesh, c, glow, *more in rows:
        if isinstance(mesh, str):
            if holes < 0.5:
                yield f, mesh, tuple(np.asarray(rgb(c)) * tone), glow, *more
            continue
        X = _fine(mesh)
        level = _lumps(_put(f, X[:, :, :3].mean(1)))
        for keep, hot in ((level > holes + 0.06, False), ((level > holes) & (level <= holes + 0.06), True)):
            if holes <= 0 and hot or not keep.any():
                continue
            Y = X[keep].reshape(-1, X.shape[2])
            part = Loose((Y[:, :3], Y[:, 3:6], np.arange(len(Y)).reshape(-1, 3)))
            if hot:
                yield f, part, (1.0, 0.36, 0.06), 1.0, *more
                continue
            if X.shape[2] > 6 and getattr(mesh, "picture", None):
                part.uv, part.picture, part.tint = Y[:, 6:8], mesh.picture, tuple(float(q) for q in tone)
            yield f, part, tuple(np.asarray(rgb(c)) * tone), glow, *more
