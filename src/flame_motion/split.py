"""What a blade leaves on somebody: a dark red gash where it went in, and, when it goes all the way through, two halves.

`B.split(0.98)` cuts somebody in two at the waist: a seam runs round the body, then the upper half slips off, tips over and falls, the lower half goes down to the
other side, and both cut faces are dark red. A real Roblox avatar can do that too, because it comes apart at a joint it has: the clip moves the joint, nothing has to
be cut out of a mesh. Every hit with an edge (`way="cut"` or "thrust") leaves a gash that stays to the end of the fight. `f.blood = False` leaves all of it out."""
from __future__ import annotations

import math

import numpy as np

from flame.motion import R15, SIZES, forward
from flame.xform import CF, axis_angle, euler_of

UPPER = frozenset(j for j in R15 if j.startswith(("Waist", "Neck", "LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist")))
INSIDE, FLESH, RIM = "#3C0508", "#7E0D14", "#B3161E"  # the depth of a cut, its faces, its edge
SEAM = SIZES["Waist"][1] / 2  # from the middle of the upper body down to where it ends
FALLS = 0.80  # seconds from the moment they come apart to the moment the upper half lies


def _put(f: CF, X: np.ndarray) -> np.ndarray:
    return X @ np.asarray(f.r).T + f.p


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def limp(side: int) -> dict:
    """Arms and a head without strength, lying on one side: the arm on top falls across in front of the chest."""
    under, top = ("r", "l") if side > 0 else ("l", "r")
    return {f"{under}_raise": 78, f"{under}_out": 2, f"{under}_elbow": 24, f"{top}_raise": 62, f"{top}_out": -38, f"{top}_elbow": 20, "nod": 14, "cock": 0}


def _low(P: dict, joints) -> float:
    """The lowest corner of some parts of a body."""
    return min(float(P[j].p[1] - np.abs(P[j].r[1]) @ (np.array(SIZES[j]) / 2)) for j in joints)


def _tipped(P: dict, joints, about, way, angle: float, slid: float, drop: float, floor: float) -> CF:
    """Some parts, stiff, tipped over a line on the ground `way` they fall, moved along it, and never under the floor."""
    R = axis_angle(np.cross((0, 1, 0), way), math.radians(angle))
    M = CF(np.asarray(about) - R @ np.asarray(about) + np.asarray(way) * slid - np.array([0, drop, 0]), R)
    under = floor + 0.02 - _low({j: M * P[j] for j in joints}, joints)
    return CF(M.p + np.array([0, max(0.0, under), 0]), M.r)


def halves(a, i: int, t: float, P: dict, start: dict, floor: float) -> tuple[CF, CF]:
    """(how the upper half has moved since the cut opened, how the lower one has), at drawing i."""
    x, k = t - a.halves["opens"], a.halves["side"]
    way = start["Root"].r[:, 0] * [1, 0, 1] * k
    way = way / (float(np.linalg.norm(way)) or 1.0)
    seam = start["Waist"].at((0, -SEAM, 0))
    tip = 90.0 * min(1.0, max(0.0, x - 0.10) / 0.58) ** 1.8 + 6.0 * _ease(x / 0.1)
    if tip > 90:
        tip = 90.0 + 5.0 * math.exp(-(x - 0.6) * 7) * abs(math.cos((x - 0.6) * 11))
    fall = max(0.0, x - 0.40)
    now = start["Waist"] * P["Waist"].inverse()  # the arms go on moving
    up = _tipped({j: now * P[j] for j in UPPER}, UPPER, seam + way * 0.9, way, tip, 0.75 * _ease(x / 0.35) + 2.2 * min(fall, 0.45), 34.0 * fall * fall, floor)
    legs = [j for j in R15 if j not in UPPER]
    y = max(0.0, x - 0.38)
    foot = P["Root"].p * [1, 0, 1] - way * 0.5 + np.array([0, floor, 0])
    down = _tipped(P, legs, foot, -way, 88.0 * min(1.0, y / 0.62) ** 2.0, 0.0, 0.0, floor)
    return up, down


def come_apart(shot) -> None:
    """After everybody has been posed: whoever is cut in two comes apart, and every wound is put where it belongs."""
    n, blood = shot.fight.shots.index(shot), shot.fight.blood
    for a in shot.acts.values():
        a.whole = {}
        here = [i for i, t in enumerate(shot.ts) if not any(x <= t + 1e-6 < y for x, y in a.gone)]
        h = a.halves
        if not h:
            _wounds(shot, a, here, n, blood)
            continue
        apart = [i for i in here if shot.ts[i] >= h["opens"] - 1e-6]
        if blood:
            seen = [i for i in here if h["t"] - 1e-6 <= shot.ts[i] < h["opens"] - 1e-6]
            _stick(shot, seen, a, "Waist", (0, 0, 0), _ring(a.who), "seam")
        if not apart:
            _wounds(shot, a, here, n, blood)
            continue
        start = dict(shot.frames(a, apart[0]))
        floor = max(0.0, _low(start, ("LeftAnkle", "RightAnkle")))
        if h["opens"] < 0:  # it began before the cut to this shot, where the feet may already have left the ground
            floor = 0.0
        for i in apart:
            P = shot.frames(a, i)
            up, down = halves(a, i, shot.ts[i], P, start, floor)
            root = CF((0, 0, 0)) * a.roots[i]
            whole = {j: q for j, q in P.items()}
            a.roots[i] = down * root
            base = forward({"Root": a.rows[i].get("Root", CF())}, root=a.roots[i])[1]["Root"]
            _, c0, c1 = R15["Waist"]
            a.rows[i] = {**a.rows[i], "Waist": (base * CF(c0)).inverse() * (up * start["Waist"]) * CF(c1)}
            a.world[i] = None
            a.whole[i] = (whole, shot.frames(a, i))
        _wounds(shot, a, here, n, blood)
        if blood:
            x, _, z = SIZES["Waist"]
            face = lambda k: [((x * 0.985, 0.07, z * 0.97), (0, 0, 0), FLESH), ((x * 0.80, 0.09, z * 0.72), (0, 0.01 * k, 0), INSIDE), ((0.24, 0.12, 0.22), (0, 0.015 * k, 0.05), "#C39482")]
            _stick(shot, apart, a, "Waist", (0, -SEAM, 0), face(-1), "cut-face")
            _stick(shot, apart, a, "Root", (0, SIZES["Root"][1] / 2, 0), face(1), "cut-face")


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
    shot.things.append({"id": f"{a.who.id}-{name}", "keys": keys, "boxes": [(s, (p[0], p[1], -p[2]), c, *turn) for s, p, c, *turn in boxes], "made": "cloth", "glow": 0.12, "stuck": (a.who.id, joint, tuple(offset))})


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


def _around(who, high: float, wide: float = 1.0) -> np.ndarray:
    """The outline of the body with its clothes at a height, without the arms: points (x, z) round it."""
    T = _cloth(who)
    T = T[(np.abs(T[:, :, 0]) <= wide * 1.5).all(1)]
    points = []
    for k in range(3):
        a, b = T[:, k], T[:, (k + 1) % 3]
        da, db = a[:, 1] - high, b[:, 1] - high
        cross = (da >= 0) != (db >= 0)
        x = (da[cross] / (da[cross] - db[cross]))[:, None]
        points.append((a[cross] + (b[cross] - a[cross]) * x)[:, [0, 2]])
    Q = np.concatenate(points) if points else np.zeros((0, 2))
    x, _, z = SIZES["Waist"]
    Q = Q[(np.abs(Q[:, 0]) < wide * 1.25) & (np.abs(Q[:, 1]) < 1.3)]
    return np.concatenate([Q, [(sx * x / 2, sz * z / 2) for sx in (-1, 1) for sz in (-1, 1)]])


def _hull(Q: np.ndarray) -> np.ndarray:
    Q = np.unique(np.round(Q, 2), axis=0)
    def half(P):
        out: list = []
        for p in P:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(list(Q)) + half(list(Q[::-1])))


def _ring(who) -> list:
    """The seam round the waist before they come apart."""
    H = _hull(_around(who, -SEAM + 0.05))
    out = []
    for p, q in zip(H, np.roll(H, -1, 0)):
        long = float(np.linalg.norm(q - p))
        if long < 0.06:
            continue
        mid, turn = (p + q) / 2, math.degrees(math.atan2(-(q - p)[1], (q - p)[0]))
        for size, c in (((long + 0.10, 0.17, 0.10), RIM), ((long + 0.12, 0.07, 0.14), INSIDE)):
            out.append((size, (float(mid[0]), -SEAM + 0.05, float(mid[1])), c, (0, turn, 0)))
    return out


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
def shapes(rows, P: dict, Q: dict):
    """Everything somebody is drawn with in the pose they would have in one piece (P), as two halves (Q): each triangle goes with the part of the body next to it."""
    from flame.people import Loose
    names = list(R15)
    C, R, H = np.array([P[j].p for j in names]), np.array([P[j].r for j in names]), np.array([SIZES[j] for j in names]) / 2
    up = np.array([j in UPPER for j in names])
    move = {True: Q["Waist"] * P["Waist"].inverse(), False: Q["Root"] * P["Root"].inverse()}
    for f, mesh, *more in rows:
        if isinstance(mesh, str):
            top = up[_nearest(np.asarray(f.p)[None], C, R, H)][0]
            yield move[bool(top)] * f, mesh, *more
            continue
        V, T = np.asarray(mesh[0], float), np.asarray(mesh[2], int)
        near = _nearest(_put(f, V[T].mean(1)), C, R, H)
        top = up[near]
        if (near == names.index("Neck")).mean() > 0.2:  # hair goes with the head, however long it is
            top = np.ones(len(T), bool)
        share = float(top.mean()) if len(top) else 1.0
        if not 0.02 < share < 0.98:
            yield move[share >= 0.5] * f, mesh, *more
            continue
        picture = getattr(mesh, "picture", None)
        for side in (True, False):
            keep = T[top == side]
            if picture:
                part = Loose((mesh[0][keep.ravel()], mesh[1][keep.ravel()], np.arange(keep.size).reshape(-1, 3)))
                part.uv, part.picture = mesh.uv[keep.ravel()], picture
            else:
                part = Loose((mesh[0], mesh[1], keep))
            yield move[side] * f, part, *more


def _nearest(X, C, R, H) -> np.ndarray:
    q = np.einsum("wji,nwj->nwi", R, X[:, None] - C[None])
    return np.linalg.norm(np.maximum(np.abs(q) - H, 0), axis=2).argmin(1)
