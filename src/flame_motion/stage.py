"""Actors play to the camera. A block head has its face on one side only, and a block arm is as wide as the head it belongs to: without these two passes
half of a fight is sleeves and backs of heads. `open_faces` turns heads a little towards the camera, `clear_faces` leads arms that stand in front of a head
out of its way. A hand that holds, hits or blocks something stays where it is, only the elbow swings aside.
"""
from __future__ import annotations

import math

import numpy as np

from flame.motion import SIZES, forward, solve_limb
from flame.xform import CF, axis_angle, slerp_matrix, unit

from .camera import WIDE, hit_by, settle, unit3

SWING = np.array([0, -10, 10, -20, 20, -32, 32, -46, 46, -62, 62, -80, 80, -100, 100], float)  # an arm led round the shoulder, in the picture
ROLL = np.array([-20, 20, -40, 40, -60, 60, -85, 85], float)  # the elbow round the line from the shoulder to the hand
WAYS = np.array([(a, 0.0) for a in SWING] + [(0.0, b) for b in ROLL])


def _smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


KNEEL = {"y": -1.5, "lean": 30, "bend": 26, "nod": -8, "l_raise": 26, "l_out": 26, "l_elbow": 20, "r_raise": 40, "r_out": 14, "r_elbow": 60}


def carry_on(a) -> None:
    """A cut in the middle of a movement: the first drawings come out of the pose the last shot ended with. Somebody who lay on the floor and now stands is
    seen getting up instead, and whoever holds or presses something from the first picture on stays as they are."""
    was = a.before
    shots = a.shot.fight.shots
    if was is None or a.carry <= 0 or was.shot not in shots or shots.index(was.shot) != shots.index(a.shot) - 1 or any(q["at"] < 0.06 for q in a.touches):
        return
    end = was.shot.seconds
    if any(x <= end - 0.05 < y for x, y in was.gone) or any(x <= 0.0 < y for x, y in a.gone):
        return
    old = was.body()
    old.settle_hips(end)
    P = old.pose(end)[0]
    g, h = was.ground(end), a.ground(0.0)
    off = g.p - h.p
    if np.linalg.norm(off) > 2.2:  # a real jump, on purpose
        off = np.zeros(3)
    up = lambda q: (q.get("Root", CF()).r @ q.get("Waist", CF()).r)[1, 1]
    seconds = a.carry
    if up(P) < 0.45 and P.get("Root", CF()).p[1] < -1.5 and up(a.rows[0]) > 0.7:  # from lying (hips on the floor, not only bent low) to standing: off one knee
        from .fight import Act
        b = Act(a.shot, a.who, a.at(0.0), a.faces(0.0), a._stance_at(0.0), None)
        b.keys([(0.0, "stop", KNEEL)], back=None, start=0.0)
        low = b.body()
        low.settle_hips(1.0)
        P, seconds = low.pose(0.0)[0], max(0.34, a.carry * 2)
    for i, t in enumerate(a.shot.ts):
        if t >= seconds - 1e-6:
            break
        k = _smooth((t + 0.02) / seconds)
        new = a.rows[i]
        a.rows[i] = {j: CF((1 - k) * np.asarray(P.get(j, CF()).p) + k * np.asarray(new.get(j, CF()).p), slerp_matrix(P.get(j, CF()).r, new.get(j, CF()).r, k)) for j in {*P, *new}}
        a.roots[i] = CF(a.roots[i].p + off * (1 - k), a.roots[i].r)  # and they stand where they stood


def open_faces(shot) -> None:
    """Seen from the side a block head is a blank wall: the face is only on its front. So heads turn a little towards the camera, as actors do on a stage."""
    settle(shot)
    for a in shot.acts.values():
        turn = np.zeros(len(shot.ts))
        for i, t in enumerate(shot.ts):
            head = shot.frames(a, i)["Neck"]
            eye, ahead = shot.fight.camera(shot, t)[0].p - head.p, head.r @ np.array([0, 0, -1.0])
            off = (math.degrees(math.atan2(-eye[0], -eye[2]) - math.atan2(-ahead[0], -ahead[2])) + 180) % 360 - 180
            far = abs(off)
            k = _smooth((far - 20) / 60) * _smooth((158 - far) / 44) * _smooth((head.r[1, 1] - 0.35) / 0.4)
            j = max(0, i - 1)
            if i:  # whoever spins looks where the body goes
                was = shot.frames(a, j)["Root"].r
                fast = math.degrees(math.acos(max(-1.0, min(1.0, float(was[:, 2] @ shot.frames(a, i)["Root"].r[:, 2]))))) / max(1e-3, shot.ts[i] - shot.ts[j])
                k *= 1 - _smooth((fast - 300) / 300)
            turn[i] = math.copysign(shot.open * k, off)
        n = min(3, (len(turn) - 1) // 2)
        w = np.hanning(2 * n + 3)[1:-1]
        turn = np.convolve(np.pad(turn, n, mode="edge"), w / w.sum(), "valid")
        for i, d in enumerate(turn):
            if abs(d) > 0.5:
                P = shot.frames(a, i)
                neck = P["Waist"].r.T @ axis_angle((0, 1, 0), math.radians(d)) @ P["Neck"].r
                far = math.degrees(math.acos(max(-1, min(1, (np.trace(neck) - 1) / 2))))
                was = a.rows[i].get("Neck", CF())
                if far > 74:
                    neck = slerp_matrix(was.r, neck, 0.4)
                a.rows[i], a.world[i] = {**a.rows[i], "Neck": CF(was.p, neck)}, None


def _head_points(shot, i: int, t: float, eye, view) -> list[tuple]:
    """(points on the side of each head that the camera sees, how much it matters that they are free, whose)."""
    cam, k = view
    out = []
    for a in shot.acts.values():
        if any(x <= t + 1e-6 < y for x, y in a.gone):
            continue
        N = shot.frames(a, i)["Neck"]
        q = cam.inverse().at(N.p)
        if -q[2] < 0.6 or abs(q[0]) > -q[2] * k * WIDE * 1.05 or abs(q[1]) > -q[2] * k * 1.08:
            continue
        looks = float(unit3(eye - N.p) @ (N.r @ np.array([0, 0, -1.0])))
        P = [N.at((x, y, -0.62)) for x in (-0.36, 0, 0.36) for y in (-0.34, 0.0, 0.3)] if looks > 0.12 else []
        for ax in range(3):  # and of the head as a whole
            for sign in (-1, 1):
                n = N.r[:, ax] * sign
                if (eye - N.p) @ n > 0.25 and not (ax == 2 and sign < 0 and P):
                    u, v = N.r[:, (ax + 1) % 3], N.r[:, (ax + 2) % 3]
                    P += [N.p + n * 0.6 + u * x + v * y for x in (-0.34, 0.34) for y in (-0.34, 0.34)]
        out.append((np.array(P), 1.0 if looks > 0.12 else 0.45, a))
    return out


def covered(shot, i: int) -> dict:
    """How much of each head in the picture is behind somebody's arm: {fighter: (its own arms, the arms of others)}."""
    t = shot.ts[i]
    cam, fov = shot.fight.camera(shot, t)
    heads, out = _head_points(shot, i, t, cam.p, (cam, math.tan(math.radians(fov) / 2))), {}
    for P, _, a in heads:
        rows = []
        for mine in (True, False):
            X = [(F[j].p, F[j].r, np.array(SIZES[j]) / 2) for b in shot.acts.values() if (b is a) == mine and not any(x <= t + 1e-6 < y for x, y in b.gone) for F in (shot.frames(b, i),) for j in (s + e for s in ("Left", "Right") for e in ("Shoulder", "Elbow", "Wrist"))]
            rows.append(float(hit_by(cam.p, P, *map(np.array, zip(*X))).any(axis=1).mean()) if X else 0.0)
        out[a.who.id] = tuple(rows)
    return out


def _bound(a, side: str, t: float) -> float:
    """How firmly a hand is where it is: 1 while it touches, holds or strikes something."""
    w = 0.0
    for q in a.touches:
        if q["chain"] == f"{side}-hand":
            w = max(w, q["weight"] * (1.0 if q["at"] - 1e-6 <= t <= q["at"] + q["hold"] + 1e-6 else _smooth(1 - (q["at"] - t) / q["in"]) if t < q["at"] and q["in"] > 1e-6 else _smooth(1 - (t - q["at"] - q["hold"]) / q["out"]) if t > q["at"] and q["out"] > 1e-6 else 0.0))
    return w


def clear_faces(shot) -> None:
    """Leads arms out of the way of heads, as little as it takes and without a jump from one drawing to the next."""
    ts = shot.ts
    views = [(c, math.tan(math.radians(v) / 2)) for c, v in (shot.fight.camera(shot, t) for t in ts)]
    for a in shot.acts.values():
        for side in ("right", "left"):
            S, L, H = (side.capitalize() + j for j in ("Shoulder", "Elbow", "Wrist"))
            half = np.array([np.array(SIZES[j]) / 2 for j in (S, L, H)])
            cost = np.zeros((len(ts), len(WAYS)))
            turns: list = []
            for i, t in enumerate(ts):
                row: list = [np.eye(3)] * len(WAYS)
                turns.append(row)
                if any(x <= t + 1e-6 < y for x, y in a.gone):
                    continue
                eye = views[i][0].p
                heads = _head_points(shot, i, t, eye, views[i])
                F = shot.frames(a, i)
                up, low, hand, chest = F[S], F[L], F[H], F["Waist"]
                pivot = up.at((0, SIZES[S][1] / 2 - 0.25, 0))
                look, line = unit(pivot - eye), hand.p - pivot
                line = line / (np.linalg.norm(line) or 1.0)
                bound = _bound(a, side, t)
                armed = 1.0 if side == "right" and a.held(t)[0] else 0.0
                C0, R0 = np.array([up.p, low.p, hand.p]) - pivot, np.array([up.r, low.r, hand.r])
                for n, (swing, roll) in enumerate(WAYS):
                    T = axis_angle(look, math.radians(swing)) if swing else axis_angle(line, math.radians(roll)) if roll else np.eye(3)
                    row[n] = T
                    if not heads and n:
                        cost[i, n] = abs(swing) + abs(roll)
                        continue
                    C, R = pivot + C0 @ T.T, T @ R0
                    if roll:
                        R[2] = hand.r
                    hidden = sum(w * (1.0 if b is a else 0.7) * float(hit_by(eye, P, C, R, half).any(axis=1).mean()) for P, w, b in heads)
                    q = chest.r.T @ (C[1] - chest.p)  # the arm may not go into the chest instead
                    inside = max(0.0, min(0.9 - abs(q[0]), 0.95 - abs(q[1]), 0.75 - abs(q[2])))
                    cost[i, n] = 100 * hidden + 60 * inside + abs(swing) * (0.28 + 2.2 * bound + 0.25 * armed) + abs(roll) * 0.22
            if cost[:, 0].max() < 6:
                continue
            # the cheapest way through all drawings that does not jump
            gap = np.array([[abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in WAYS] for p in WAYS])
            total, back = cost[0].copy(), []
            for i in range(1, len(ts)):
                h = max(0.03, ts[i] - ts[i - 1])
                step = total[:, None] + gap * min(1.0, 0.05 / h) * 0.55
                back.append(step.argmin(axis=0))
                total = step.min(axis=0) + cost[i]
            way = [int(total.argmin())]
            for b in reversed(back):
                way.append(int(b[way[-1]]))
            way = way[::-1]
            soft = np.array([WAYS[n] for n in way], float)
            if len(soft) > 2:
                soft = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 1, mode="edge"), (0.22, 0.56, 0.22), "valid"), 0, soft)
            for i, (swing, roll) in enumerate(soft):
                if abs(swing) < 1 and abs(roll) < 1:
                    continue
                F = shot.frames(a, i)
                up, low, hand, chest = F[S], F[L], F[H], F["Waist"]
                pivot = up.at((0, SIZES[S][1] / 2 - 0.25, 0))
                line = unit(hand.p - pivot)
                T = axis_angle(line, math.radians(roll)) @ axis_angle(unit(pivot - views[i][0].p), math.radians(swing))
                row = dict(a.rows[i])
                was = {j: row.get(j, CF()) for j in (S, H)}
                row[S] = CF(was[S].p, chest.r.T @ T @ up.r)
                if abs(roll) >= 1 or side == "right" and a.held(ts[i])[0]:  # the hand, and what it holds, stays turned as it was
                    row[H] = CF(was[H].p, (T @ low.r).T @ hand.r)
                a.rows[i], a.world[i] = row, None


TURNS = np.array([0, -8, 8, -16, 16, -25, 25, -35, 35, -47, 47, -60, 60, -75, 75], float)  # a blade led round the hand, in the picture


def clear_blades(shot) -> None:
    """A blade that crosses a face in the picture looks as if it went through the head, however far in front of it it is, and so does a shaft whose other end pokes into
    somebody. So weapons are turned in the hand, as little as it takes, until heads are free and nobody stands in the steel. A blow that is meant to land still does."""
    from .kit import WEAPONS
    from .look import GRIP
    from .solid import AT, HALF, JOINTS
    ts, acts = shot.ts, list(shot.acts.values())
    for me, a in enumerate(acts):
        armed = [a.held(t) for t in ts]
        if not any(w for w, _ in armed):
            continue
        cost, turns = np.zeros((len(ts), len(TURNS))), []
        for i, t in enumerate(ts):
            w, out = armed[i]
            turns.append(None)
            if not w or any(x <= t + 1e-6 < y for x, y in a.gone):
                cost[i] = np.abs(TURNS) * 0.05
                continue
            low, high = min(m - s[2] / 2 for s, m, _ in WEAPONS[w][0]) * out, max(m + s[2] / 2 for s, m, _ in WEAPONS[w][0]) * out
            cam, fov = shot.fight.camera(shot, t)
            F = shot.frames(a, i)
            grip = F["RightWrist"].p
            way = F["RightWrist"].r @ GRIP @ np.array([0, 0, -1.0])
            look = unit(grip - cam.p)
            along = np.linspace(low, high, 16)
            along = along[np.abs(along) > 0.35]
            T = np.array([axis_angle(look, math.radians(q)) @ way for q in TURNS])
            P = grip + T[:, None, :] * along[None, :, None]  # turns, places along the weapon
            flat = P.reshape(-1, 3)
            q = cam.inverse()
            seen = flat @ q.r.T + q.p
            wide = 0.95 if any(what == "blade" and at <= t < at + (seconds or 1e9) for at, seconds, what, _ in a.burns) else 0.74
            fast = np.linalg.norm(shot.frames(a, min(i + 1, len(ts) - 1))["RightWrist"].r[:, 2] - shot.frames(a, max(0, i - 1))["RightWrist"].r[:, 2])
            hits = any(abs(h["t"] - t) < 0.10 and h.get("who") == a.who.id and h.get("on") for h in shot.hits + shot.own)
            for k, b in enumerate(acts):
                if any(x <= t + 1e-6 < y for x, y in b.gone):
                    continue
                B = shot.frames(b, i)
                head = q.at(B["Neck"].p)
                if -head[2] > 0.5:
                    d = np.linalg.norm(seen[:, :2] / np.maximum(0.2, -seen[:, 2:3]) * -head[2] - head[:2], axis=1)
                    front = np.clip((seen[:, 2] - head[2] + 0.75) / 0.4, 0, 1) * np.clip((6.0 - (seen[:, 2] - head[2])) / 3, 0, 1)  # nearer to the lens than the back of the head
                    cover = (np.clip((wide - d) / 0.3, 0, 1) * front).reshape(len(TURNS), -1)
                    cost[i] += (70 if k == me else 95) * np.minimum(1.0, cover.sum(1) / 2.2) * (0.45 if fast > 0.8 else 1.0)
                for j in JOINTS:
                    if k == me and j in ("RightWrist", "RightElbow", "LeftWrist", "LeftElbow") or k != me and hits and j != "Neck":
                        continue
                    r = np.abs((flat - B[j].p) @ B[j].r) - HALF[AT[j]] - 0.05
                    cost[i] += (55 if j == "Neck" else 30) * np.minimum(1.0, (r.max(1) < 0).reshape(len(TURNS), -1).sum(1) / 2.0)
            held = max([0.0] + [q["weight"] for q in a.touches if q["aim"] is not None and q["at"] - 0.03 <= t <= q["at"] + q["hold"] + 0.03])
            if any(x <= t <= y for x, y in a.firm):
                cost[i] = np.abs(TURNS) * 9.0
                continue
            cost[i] += np.abs(TURNS) * (0.42 + 0.5 * held + (0.3 if hits else 0.0))
            turns[-1] = look
        if cost[:, 0].max() < 8:
            continue
        gap = np.abs(TURNS[:, None] - TURNS[None, :])
        total, back = cost[0].copy(), []
        for i in range(1, len(ts)):
            step = total[:, None] + gap * min(1.0, 0.05 / max(0.03, ts[i] - ts[i - 1])) * 0.6
            back.append(step.argmin(axis=0))
            total = step.min(axis=0) + cost[i]
        way = [int(total.argmin())]
        for b in reversed(back):
            way.append(int(b[way[-1]]))
        soft = TURNS[way[::-1]]
        if len(soft) > 2:
            soft = np.convolve(np.pad(soft, 1, mode="edge"), (0.22, 0.56, 0.22), "valid")
        for i, d in enumerate(soft):
            if abs(d) < 1 or turns[i] is None:
                continue
            F, was = shot.frames(a, i), a.rows[i].get("RightWrist", CF())
            a.rows[i] = {**a.rows[i], "RightWrist": CF(was.p, F["RightElbow"].r.T @ axis_angle(turns[i], math.radians(d)) @ F["RightWrist"].r)}
            a.world[i] = None



QUIET = ("Waist", "Neck", "LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist")


def calm(shot, rounds: int = 3) -> None:
    """Nobody twitches. A part that goes one way and in the very next drawing back again is not a movement, it is a flicker: such a drawing is led onto the way
    between its neighbours. It comes from solving every drawing by itself, hands that hold something and bodies that are kept apart. Feet stay where they are."""
    from .fight import blade
    from .solid import deepest, walls
    ts, W = shot.ts, (walls(shot) if shot.solid else None)

    def restless(a, i: int) -> float:
        """How much head, hands and feet change their way round a drawing."""
        def places(k):
            P = shot.frames(a, k)
            tip = [blade(a, P).at((0, 0, -3.2)), blade(a, P).at((0, 0, -3.2))] if armed[k] else []  # what is held shows a twitch of the wrist many times over
            return np.array([*tip, *(P[j].p for j in ("Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle", "Root"))])
        some = range(max(0, i - 2), min(len(ts), i + 3))
        armed = {k: all(a.held(ts[q])[0] for q in some) for k in some}
        at = [places(k) for k in some]
        at = [np.concatenate([p, p - p[-1]]) for p in at]  # over the ground, and as seen from the hips
        return sum(float(np.linalg.norm(p - 2 * q + r, axis=1).sum()) for p, q, r in zip(at, at[1:], at[2:]))

    def smoother(a, i: int, new: dict) -> bool:
        """Takes a calmer drawing, as much of it as goes without an arm ending up in somebody again, or a back in the floor."""
        now = a.rows[i]
        had, low = deepest(shot, i, W) if W is not None else 0.0, min(-0.12, _lowest(a, i) - 0.05)
        shook = restless(a, i)
        limbs = [[side + j for j in some] for some in (("Hip", "Knee", "Ankle"), ("Shoulder", "Elbow", "Wrist")) for side in ("Left", "Right")]
        went = False
        for some in (None, *limbs):  # all of it, or if that does not go whatever limb it goes for
            for k in (1.0, 0.5, 0.25) if some is None else (1.0, 0.6):
                was, js = a.rows[i], {*now, *new} if some is None else some
                a.rows[i] = {**was, **{j: CF(np.asarray(now.get(j, CF()).p) * (1 - k) + np.asarray(new.get(j, CF()).p) * k, slerp_matrix(now.get(j, CF()).r, new.get(j, CF()).r, k)) for j in js}}
                a.world[i] = None
                if restless(a, i) < shook and _lowest(a, i) >= low and (W is None or deepest(shot, i, W) < max(0.16, had + 0.03)):
                    if some is None:
                        return True
                    went = True
                    break
                a.rows[i], a.world[i] = was, None
        return went

    for a in shot.acts.values():
        n = len(ts)
        if n < 4:
            continue
        still = [any(int(np.argmin(np.abs(np.asarray(ts) - q["at"]))) == i for q in a.touches) for i in range(n)]  # the drawing of a blow stays as it is
        for _ in range(rounds):
            fixed = False
            for i in range(1, n - 1):
                if still[i] or ts[i + 1] - ts[i] > 0.11 or ts[i] - ts[i - 1] > 0.11 or a.absent(ts[i - 1]) or a.absent(ts[i + 1]):
                    continue
                before, now, after = a.rows[i - 1], a.rows[i], a.rows[i + 1]
                new = dict(now)
                hips = [a.roots[k].at(a.rows[k].get("Root", CF()).p) for k in (i - 1, i, i + 1)]
                u, v = (a.roots[i].r.T @ (hips[k + 1] - hips[k]) for k in (0, 1))
                moved = None
                if min(np.linalg.norm(u), np.linalg.norm(v)) > 0.12 and u @ v < -0.3 * np.linalg.norm(u) * np.linalg.norm(v):
                    moved = (v - u) / 2
                    new["Root"] = CF(np.asarray(now["Root"].p if "Root" in now else (0, 0, 0)) + moved, now.get("Root", CF()).r)
                for j in ("Root", *QUIET):
                    p, q, r = (np.asarray(x.get(j, CF()).r) for x in (before, now, after))
                    if _back(p, q, r):
                        new[j] = CF(new.get(j, CF()).p, slerp_matrix(q, slerp_matrix(p, r, 0.5), 0.85))
                        moved = np.zeros(3) if j == "Root" and moved is None else moved
                        fixed = True
                if moved is not None:
                    fixed = True
                    new = _feet_stay(a, i, new)
                if moved is not None or any(new[j] is not now.get(j) for j in new):
                    still[i] = not smoother(a, i, new)
            if not fixed:
                break
        for i in range(1, n - 1):  # whoever lies does not dip into the ground for one drawing
            low = [_lowest(a, k) for k in (i - 1, i, i + 1)] if a.roots[i].at(a.rows[i].get("Root", CF()).p)[1] < 2.4 else [0, 0, 0]
            if low[1] < min(low[0], low[2]) - 0.15 and low[1] < -0.12:
                p, r = a.rows[i - 1], a.rows[i + 1]
                smoother(a, i, {**a.rows[i], **{j: CF((np.asarray(p.get(j, CF()).p) + np.asarray(r.get(j, CF()).p)) / 2, slerp_matrix(p.get(j, CF()).r, r.get(j, CF()).r, 0.5)) for j in ("Root", "Waist", "Neck")}})


def _lowest(a, i: int) -> float:
    W = forward(a.rows[i], root=a.roots[i])[1]
    return min(float(W[j].p[1] - np.abs(W[j].r[1]) @ (np.array(SIZES[j]) / 2)) for j in ("Neck", "Waist", "Root"))


def _back(p, q, r, least: float = 5.0) -> bool:
    """Is q a jump there and back between p and r?"""
    u, v = _spin(p.T @ q), _spin(q.T @ r)
    a, b = float(np.linalg.norm(u)), float(np.linalg.norm(v))
    return min(a, b) > least and float(u @ v) < -0.3 * a * b


def _spin(m) -> np.ndarray:
    """A turn as its axis, as long as it has degrees."""
    x = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    s = float(np.linalg.norm(x))
    return x / s * math.degrees(math.atan2(s, float(np.trace(m)) - 1)) if s > 1e-9 else np.zeros(3)


def _feet_stay(a, i: int, new: dict) -> dict:
    """The hips have been moved: the legs reach for the same places as before."""
    W = forward(a.rows[i], root=a.roots[i])[1]
    for side in ("left", "right"):
        S = side.capitalize()
        hip, knee, foot = W[S + "Hip"].at((0, 0.6, 0)), (W[S + "Hip"].p + W[S + "Knee"].p) / 2, W[S + "Ankle"]
        line = unit(foot.p - hip)
        out = (knee - hip) - line * float((knee - hip) @ line)
        pole = a.roots[i].r.T @ (out if np.linalg.norm(out) > 0.05 else -W["Root"].r[:, 2])
        new = solve_limb(new, f"{side}-foot", foot, 1.0, root=a.roots[i], pole=pole)
    return new
