"""Where the camera of a shot stands. `shot.film(0.0, "full")` finds a place from which the blow, both faces and the gap between the two
can be seen; `blind(shot)` says which moments nobody watching will see."""
from __future__ import annotations

import math

import numpy as np

from flame.motion import R15, SIZES
from flame.xform import euler_yxz

from .kit import _pick

ARMS = ("LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist")
SHOTS = {  # what has to be in the picture: joints, how much of the picture they fill
    "far": (tuple(R15), 0.36), "wide": (tuple(R15), 0.56), "full": (tuple(R15), 0.84), "knee": (("Root", "Waist", "Neck", *ARMS, "LeftHip", "RightHip"), 0.92),
    "waist": (("Waist", "Neck", *ARMS), 0.94), "close": (("Neck", "LeftShoulder", "RightShoulder"), 0.86), "face": (("Neck",), 0.7), "hands": (("LeftWrist", "RightWrist", "LeftElbow", "RightElbow"), 0.8), "feet": (("LeftAnkle", "RightAnkle", "LeftKnee", "RightKnee"), 0.84)}
CORNERS = np.array([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)])
WIDE = 16 / 9


def _boxes(shot, i: int, who=None):
    """Every body part at a drawing: whose, which joint, middle, turn, half size."""
    for a in who or shot.acts.values():
        t = shot.ts[i]
        if any(x <= t + 1e-6 < y for x, y in a.gone):
            continue
        P = shot.frames(a, i)
        for j in R15:
            yield a, j, P[j].p, P[j].r, np.array(SIZES[j]) / 2


def _drawing(shot, t: float) -> int:
    return shot.drawing(t)


def hit_by(eye, points, C, R, H, slack=0.04) -> np.ndarray:
    """Which lines from the eye to the points go through which boxes: points by boxes."""
    if not len(C):
        return np.zeros((len(points), 0), bool)
    o = np.einsum("nij,ni->nj", R, eye - C)
    d = np.einsum("nij,mni->mnj", R, np.broadcast_to((points - eye)[:, None], (len(points), len(C), 3)))
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    a, b = (-H - o) / d, (H - o) / d
    near, far = np.minimum(a, b).max(axis=2), np.maximum(a, b).min(axis=2)
    n = np.linalg.norm(points - eye, axis=1)[:, None]
    return (far > np.maximum(near, 0)) & (near < 1 - slack / n)


def props_of(shot):
    ps = [p for p in shot.fight.props if p.get("tag") not in shot.without]
    if not ps:
        return ps, np.zeros((0, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3))
    return ps, np.array([p["position"] for p in ps]), np.array([euler_yxz(p["rotation"]) for p in ps]), np.array([p["size"] for p in ps], float) / 2


class Nobody(dict):
    """What can be seen of people who are not there: nothing, whatever is asked for."""

    def __missing__(self, key) -> float:
        return 0.0


def seen(shot, i: int, eye, acts=None) -> dict:
    """How much of everybody can be seen from a place at a drawing: {(act, joint): 0..1}, and "face": 0..1 for the face of each."""
    B = list(_boxes(shot, i))
    C, R, H = np.array([b[2] for b in B]), np.array([b[3] for b in B]), np.array([b[4] for b in B]) * 0.96
    out, eye = {}, np.asarray(eye, float)
    pts, owner = [], []
    for n, (a, j, p, r, h) in enumerate(B):
        for c in CORNERS * 1.5:
            q = p + r @ (c * h)
            u = q - p
            if (eye - p) @ u > 0:  # only the side that looks at the camera
                pts.append(q + unit3(eye - q) * 0.05)
                owner.append(n)
    if not pts:  # nobody is there at that moment
        return Nobody()
    pts, owner = np.array(pts), np.array(owner)
    X = hit_by(eye, pts, C, R, H)
    X[np.arange(len(pts)), owner] = False
    free = ~X.any(axis=1)
    for n, (a, j, *_) in enumerate(B):
        mine = owner == n
        out[a, j] = float(free[mine].mean()) if mine.any() else 0.0
    for a in {b[0] for b in B}:
        N = shot.frames(a, i)["Neck"]
        q = np.array([N.at((x, y, -0.66)) for x in (-0.3, 0, 0.3) for y in (-0.25, 0.1)])
        looks = float(unit3(eye - N.p) @ (N.r @ np.array([0, 0, -1.0])))
        blocked = hit_by(eye, q, C, R, H).any(axis=1)
        out[a, "face"] = float((~blocked).mean()) * max(0.0, min(1.0, (looks - 0.05) / 0.45))
    return out


def unit3(v) -> np.ndarray:
    return v / (np.linalg.norm(v) or 1.0)


def place(points, yaw: float, high: float, fov: float, fill: float) -> tuple[np.ndarray, np.ndarray]:
    """The eye and what it looks at, so that all points fill the picture just so. yaw 0 looks from -Z, degrees to the left; high = degrees up."""
    P = np.asarray(points, float)
    y, e = math.radians(yaw), math.radians(high)
    back = np.array([-math.sin(y) * math.cos(e), math.sin(e), -math.cos(y) * math.cos(e)])  # from the subject to the eye
    right = unit3(np.cross(np.array([0, 1.0, 0]), back))
    up = np.cross(back, right)
    at, k = P.mean(axis=0), math.tan(math.radians(fov) / 2) * fill
    far = 1.0
    for _ in range(4):
        q = P - at
        x, v, z = q @ right, q @ up, q @ back
        far = max(1.2, float(np.max(z + np.maximum(np.abs(v) / k, np.abs(x) / (k * WIDE)))))
        s = far - z
        at = at + right * float((np.max(x / s) + np.min(x / s)) / 2) * far * 0.9 + up * float((np.max(v / s) + np.min(v / s)) / 2) * far * 0.9
    return at + back * far, at


def subject(shot, i: int, who, size: str) -> np.ndarray:
    joints = SHOTS[size][0]
    return np.array([p + r @ (c * h * 2) for a, j, p, r, h in _boxes(shot, i, who) if j in joints for c in CORNERS] or [(0, 3.0, 0)])


def _moments(shot, who) -> list[tuple]:
    """(drawing, who strikes, the joints that matter) of what happens in a shot."""
    out = []
    for a in who:
        for q in a.touches:
            c = {"right-hand": ("RightWrist", "RightElbow"), "left-hand": ("LeftWrist", "LeftElbow"), "right-foot": ("RightAnkle", "RightKnee"), "left-foot": ("LeftAnkle", "LeftKnee")}[q["chain"]]
            out.append((_drawing(shot, min(shot.seconds, q["at"] + min(0.05, q["hold"]))), a, c))
    return out[:8] or [(_drawing(shot, shot.seconds * x), who[0], ("RightWrist", "LeftWrist")) for x in (0.2, 0.5, 0.8)]


def best(shot, who, size: str, high: float, fov: float, base: float, around=None) -> float:
    """The angle round the fighters from which most of what matters can be seen."""
    ps, C, R, H = props_of(shot)
    what = _moments(shot, who)
    last = getattr(shot.fight, "_side", None)
    score = {}
    for ang in around or range(-180, 180, 15):
        total = 0.0
        for i, a, joints in what:
            pts = subject(shot, i, who, size)
            eye, at = place(pts, base + ang, high, fov, SHOTS[size][1])
            if eye[1] < 0.35:
                eye[1] = 0.35
            eye = shot.fight._indoors(eye, at, fov)[0]
            v = seen(shot, i, eye)
            s = 3.0 * np.mean([v.get((a, j), 0) for j in joints])
            s += sum(1.4 * v.get((b, "face"), 0) + 1.6 * np.mean([v.get((b, j), 0) for j in SHOTS[size][0]]) for b in who) / len(who) * 1.5
            if len(who) > 1:  # two next to each other read better than one behind the other
                p, q = (shot.frames(b, i)["Waist"].p for b in who[:2])
                s += 1.4 * abs(float(unit3((q - p) * (1, 0, 1)) @ unit3(np.cross((0, 1.0, 0), eye - at))))
            if len(ps):
                X = hit_by(eye, np.array([at, *[shot.frames(b, i)["Waist"].p for b in who]]), C, R, H).any(axis=0)
                s -= sum(6.0 if not p.get("tag") else 0.05 for p, x in zip(ps, X) if x)
            total += s
        total /= len(what)
        if last is not None and len(who) > 1 and _side(who, base + ang, shot) == last:
            total += 0.8  # stay on the same side of the two, or they seem to swap places
        score[ang] = total
    return max(score, key=score.get)


def readable(shot, times) -> float:
    """How well the camera of a shot tells what happens at some times: faces, the hands and feet that strike, everybody in the picture and big in it,
    nobody's back or sleeve in front of the lens."""
    total, weight, blows = 0.0, 0.0, {}
    for i, a, joints in (_moments(shot, list(shot.acts.values())) if any(a.touches for a in shot.acts.values()) else []):
        blows.setdefault(i, []).append((a, joints))
    for t in times:
        i = _drawing(shot, t)
        c, fov = shot.fight.camera(shot, shot.ts[i])
        v = seen(shot, i, c.p)
        k = math.tan(math.radians(fov) / 2)
        acts = {a for a, _ in v}
        s, tall = 0.0, 0.0
        for a in acts:
            q = c.inverse().at(shot.frames(a, i)["Neck"].p)
            inside = -q[2] > 0.4 and abs(q[0]) < -q[2] * k * WIDE * 0.92 and abs(q[1]) < -q[2] * k * 0.90
            tall = max(tall, 5.0 / (max(0.4, -q[2]) * 2 * k))  # how much of the picture somebody standing there would fill
            s += (2.0 * v.get((a, "face"), 0) + 0.7 * v.get((a, "Neck"), 0) + 0.8 * float(np.mean([v.get((a, j), 0) for j in ("Waist", "RightElbow", "LeftElbow")]))) * inside / max(1, len(acts))
        s -= 1.2 * max(0.0, 0.5 - tall)  # so far away that nobody can feel it
        for a, joints in blows.get(i, ()):  # the hand or foot that lands comes first: whoever does not see it land does not feel it
            end, other = shot.frames(a, i)[joints[0]].p, [b for b in acts if b is not a]
            s += (1.9 * v.get((a, joints[0]), 0) + 0.4 * v.get((a, joints[1]), 0)) / len(blows[i])
            if other:  # and it reads from the side, not along the arm
                way = (shot.frames(other[0], i)["Waist"].p - shot.frames(a, i)["Waist"].p) * (1, 0, 1)
                s += 0.9 * (1 - abs(float(unit3(way) @ unit3((c.p - end) * (1, 0, 1))))) / len(blows[i])
        for a, j, p, r, h in _boxes(shot, i):  # a limb that fills the lens
            q = c.inverse().at(p)
            if -q[2] > 0.05 and abs(q[0]) < -q[2] * k * WIDE + 0.7 and abs(q[1]) < -q[2] * k + 0.7:
                big = float(np.max(h)) / (-q[2] * k)
                s -= 1.6 * max(0.0, big - (0.62 if j == "Neck" else 0.42))
        w = 1.7 if i in blows else 1.0
        total, weight = total + s * w, weight + w
    return total / max(1e-6, weight) - 4.0 * min(1.0, sum(x for _, x in inside_somebody(shot)))


def inside_somebody(shot, room: float = 0.75, every: float = 1 / 12) -> list[tuple[float, float]]:
    """When the camera of a shot goes through a body or brushes past it, so that a picture is nothing but cloth: (seconds, how deep, 0..1)."""
    out = []
    for k in range(int(shot.seconds / every) + 1):
        t = min(shot.seconds, k * every)
        eye = shot.fight.camera(shot, t)[0].p
        deep = 0.0
        for a, j, p, r, h in _boxes(shot, shot.drawing(t)):
            gap = float(np.linalg.norm(np.maximum(np.abs(r.T @ (eye - p)) - h, 0)))
            deep = max(deep, 1 - gap / room)
        if deep > 0:
            out.append((round(t, 3), round(deep, 2)))
    return out


def tune(shot) -> None:
    """Turns the camera of a shot, all of its way together, to where most can be seen: round to the side, up or down, a bit nearer or further."""
    wide, high = shot.free
    blows = [shot.ts[i] for i, *_ in _moments(shot, list(shot.acts.values()))] if any(a.touches for a in shot.acts.values()) else []
    times = sorted({*(shot.seconds * x for x in (0.06, 0.3, 0.55, 0.8, 0.97)), *blows[:4]})
    tried: dict = {}

    def worth(x, y, z):
        if (x, y, z) not in tried:
            shot.nudge = (wide * x, high * y, 0.3 * z)
            tried[x, y, z] = readable(shot, times) - 0.12 * abs(x) - 0.05 * abs(y) - 0.10 * abs(z)
        return tried[x, y, z]
    grid = (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)
    at = (0, 0, 0)
    for axis, steps in ((0, grid), (1, (-1, -0.5, 0, 0.5, 1)), (2, (-0.6, 0, 0.6, 1)), (0, None)):
        steps = steps or [max(-1, min(1, at[0] + d)) for d in (-0.25, -0.12, 0, 0.12, 0.25)]
        at = max((tuple(q if n == axis else at[n] for n in range(3)) for q in steps), key=lambda q: worth(*q))
    shot.nudge, shot.reads = (wide * at[0], high * at[1], 0.3 * at[2]), tried[at]
    witness(shot, times)


def _faces(shot, blows) -> list[tuple]:
    """Whose head has to be seen in which picture: everybody who is hit, in the picture in which it lands, and those a beat asks for."""
    ids, near = {a.who.id: a for a in shot.acts.values()}, [shot.ts[i] for i, *_ in blows]
    want = [(h["t"], h["on"]) for h in shot.hits if h.get("on") in ids and any(abs(h["t"] - t) < 0.1 for t in near)] + [q for q in shot.faces if q[1] in ids]
    return [(_drawing(shot, t), ids[w]) for t, w in dict.fromkeys(want) if not ids[w].absent(t)]


def shown(shot, blows) -> list[float]:
    """How much of every hand and foot that lands can be seen in the picture in which it lands, 0..1, whoever or whatever stands before it."""
    out, (_, C, R, H) = {}, props_of(shot)
    lands = lambda i, a, x: out.__setitem__((i, a), max(x, out.get((i, a), 0.0)))  # both palms at once are one blow: one of them is enough
    for i, a, joints in blows:
        c, fov = shot.fight.camera(shot, shot.ts[i])
        q, v = c.inverse().at(shot.frames(a, i)[joints[0]].p), seen(shot, i, c.p)
        k = math.tan(math.radians(fov) / 2) * max(0.01, -q[2])
        if len(C) and hit_by(c.p, shot.frames(a, i)[joints[0]].p[None], C, R, H).any():
            lands(i, a, 0.0)
            continue
        lands(i, a, 0.0 if not (-q[2] > 0.2 and abs(q[0]) < k * WIDE * 0.94 and abs(q[1]) < k * 0.92) else 0.7 * v.get((a, joints[0]), 0) + 0.3 * v.get((a, joints[1]), 0))
    out = list(out.values())
    for i, a in _faces(shot, blows):  # and the head of whoever takes it: a sleeve before it, or a head over the edge, and nobody feels anything
        c, fov = shot.fight.camera(shot, shot.ts[i])
        q, v = c.inverse().at(shot.frames(a, i)["Neck"].p + [0, 0.5, 0]), seen(shot, i, c.p)
        k = math.tan(math.radians(fov) / 2) * max(0.01, -q[2])
        out.append(0.0 if not (-q[2] > 0.2 and abs(q[0]) < k * WIDE * 0.94 and abs(q[1]) < k * 0.94) else 0.55 * v.get((a, "Neck"), 0) + 0.45 * v.get((a, "face"), 0))
    return out


def witness(shot, times) -> None:
    """A blow nobody sees did not happen. Where a back or a sleeve still hides one that lands, the camera goes further round, over the shoulder or closer to the
    ground, as far as it takes and no further: never to the other side of the two, or they would seem to change places."""
    if not any(a.touches for a in shot.acts.values()):
        return
    met = [(h["t"], {h.get("who"), h.get("on")}) for h in shot.hits + shot.own if h.get("on")]
    blows = [q for q in _moments(shot, list(shot.acts.values())) if any(abs(shot.ts[q[0]] - t) < 0.1 and q[1].who.id in who for t, who in met)]  # a hand that only holds something is no blow
    if not blows and not shot.faces:
        return
    enough = lambda q: sum(min(x, 0.45) for x in q) / len(q) + 0.8 * min(0.35, min(q))
    was, now = shot.nudge, shown(shot, blows)
    if min(now) >= 0.3:
        return
    base, worth = enough(now), {}
    reads = readable(shot, times)
    for x in (-75, -60, -45, -30, -15, 0, 15, 30, 45, 60, 75):
        for y in (-14, 0, 12, 24):
            shot.nudge = (float(x), float(y), was[2])
            if y < 0 and min(shot.fight.camera(shot, t)[0].p[1] for t in times) < 1.4:  # down there chairs, tables and rubble stand and fly before the lens
                continue
            q = enough(shown(shot, blows))
            if q > base + 0.06:
                worth[shot.nudge] = q
    best_, score = was, 0.0
    for n in sorted(worth, key=worth.get, reverse=True)[:10]:  # of those that show it, the one in which everything else reads best too
        shot.nudge = n
        s = 4.0 * (worth[n] - base) + 1.3 * (readable(shot, times) - reads) - 0.004 * abs(n[0] - was[0])
        if s > score:
            best_, score = n, s
    shot.nudge = best_


def _passed(shot, who, i: int) -> int:
    """1, or -1 when the first two have changed places by running past each other since the cut. Two who circle each other have not."""
    now, was = 1, None
    for k in range(i + 1):
        p, q = (shot.frames(a, k)["Waist"].p for a in who[:2])
        d = (q - p) * (1, 0, 1)
        d = d / (float(np.linalg.norm(d)) or 1.0)
        if was is not None and float(d @ was) < 0:
            now = -now
        was = d
    return now


def _side(who, yaw, shot) -> int:
    p, q = (shot.frames(b, 0)["Waist"].p for b in who[:2])
    y = math.radians(yaw)
    return 1 if np.cross((q - p) * (1, 0, 1), np.array([-math.sin(y), 0, -math.cos(y)]))[1] > 0 else -1


def settle(shot) -> None:
    """Works out every place that was asked for by what it shows. Called when the bodies are done."""
    angle = None
    for k in shot.keys:
        q = k.get("film")
        if q:
            who = q["who"] or list(shot.acts.values())
            i = _drawing(shot, k["t"])
            shown = [a for a in who if not any(x <= shot.ts[i] + 1e-6 < y for x, y in a.gone)] or who
            if len(who) > 1:
                p, n = (shot.frames(b, i)["Waist"].p for b in who[:2])
                d = (n - p) * _passed(shot, who, i)  # whoever runs past the other one does not take the camera round with them
                base = math.degrees(math.atan2(-d[0], -d[2]))
            else:
                f = who[0].ground(0.0).r @ np.array([0, 0, -1.0])
                base = math.degrees(math.atan2(-f[0], -f[2]))
            if isinstance(q["angle"], tuple):  # the best one between two
                a, z = sorted(q["angle"])
                angle = shot.picked = best(shot, who, q["size"], q["high"], k["fov"], base, around=[a + (z - a) * n / 8 for n in range(9)])
            elif q["angle"] is not None:
                angle = q["angle"]
            elif angle is None:
                angle = best(shot, who, q["size"], q["high"], k["fov"], base)
                shot.picked = angle
            eye, at = place(subject(shot, i, shown, q["size"]), base + angle, q["high"], k["fov"], SHOTS[q["size"]][1] * q["fill"])
            shift = np.array(q["shift"], float) * (1, 1, -1)
            eye, at = eye + shift, at + shift
            eye[1] = max(0.3, eye[1])
            k["eye"], k["at"] = (float(eye[0]), float(eye[1]), float(-eye[2])), (float(at[0]), float(at[1]), float(-at[2]))
            if len(who) > 1:
                shot.fight._side = _side(who, base + angle, shot)
    if shot.free and shot.acts:
        tune(shot)
    clear_view(shot)


def clear_view(shot) -> None:
    """Takes the tagged parts of the set out of a shot in which they stand between the camera and whoever it films."""
    ps, C, R, H = props_of(shot)
    breaks = {g for _, g in shot.broken}  # a door that is about to be kicked in has to be seen closed
    tagged = [k for k, p in enumerate(ps) if p.get("tag") and p["tag"] not in breaks]
    shot.hidden = [frozenset()] * len(shot.ts)
    if not tagged:
        return
    C, R, H, tags = C[tagged], R[tagged], H[tagged], [ps[k]["tag"] for k in tagged]
    for i, t in enumerate(shot.ts):
        pts = np.array([p for a, j, p, r, h in _boxes(shot, i) if j in ("Neck", "Waist", "Root", "RightWrist", "LeftWrist") and not a.absent(t)] or [(0, 3, 0)])
        X = np.zeros(len(tags), bool)
        for q in (t, (t + (shot.ts[i + 1] if i + 1 < len(shot.ts) else shot.seconds)) / 2):
            eye = shot.fight.camera(shot, q)[0].p
            X |= hit_by(eye, pts, C, R, H * 1.02).any(axis=0) | _within(eye, C, R, H + 0.6)
        shot.hidden[i] = frozenset(g for g, x in zip(tags, X) if x)
    away = frozenset().union(*shot.hidden)  # for the whole shot: a tree that goes in the middle of a picture is worse than one that was never there
    shot.hidden = [away] * len(shot.ts)


def _within(eye, C, R, H) -> np.ndarray:
    return (np.abs(np.einsum("kji,kj->ki", R, eye - C)) < H).all(axis=1)


def buried(shot) -> list[tuple[float, str]]:
    """Where the camera stands inside a part of the set that cannot be left out by itself, because it has no tag: the picture is dark there."""
    ps, C, R, H = props_of(shot)
    mine = [k for k, p in enumerate(ps) if not p.get("tag") and p.get("drawn") is not False and p.get("made") != "grass"]
    out = []
    for t in shot.ts if mine else ():
        for k in np.nonzero(_within(shot.fight.camera(shot, t)[0].p, C[mine], R[mine], H[mine]))[0]:
            q = ps[mine[k]]
            out.append((round(float(t), 2), f"{q.get('shape', 'box')} at ({q['position'][0]:g}, {q['position'][1]:g}, {-q['position'][2]:g})"))
    return out


def blind(shot) -> list[tuple[float, str, float]]:
    """Contacts this shot's camera does not show: (seconds, what, how much of it can be seen)."""
    out = []
    for i, a, joints in (_moments(shot, list(shot.acts.values())) if any(a.touches for a in shot.acts.values()) else []):
        c, fov = shot.fight.camera(shot, shot.ts[i])
        v = seen(shot, i, c.p)
        ends = [shot.frames(a, i)[j].p for j in joints]
        q = c.inverse().at(ends[0])
        k = math.tan(math.radians(fov) / 2) * max(0.01, -q[2])
        inside = -q[2] > 0.2 and abs(q[0]) < k * WIDE and abs(q[1]) < k
        x = float(np.mean([v.get((a, j), 0) for j in joints])) if inside else 0.0
        if x < 0.3:
            out.append((shot.ts[i], f"{a.who.id} {joints[0]}", round(x, 2)))
    return out


def film_key(size, who, angle, high, fill, shift) -> dict:
    _pick(SHOTS, size, "size of picture")
    return {"size": size, "who": who, "angle": tuple(map(float, angle)) if isinstance(angle, (tuple, list)) else angle, "high": float(high), "fill": float(fill), "shift": shift}
