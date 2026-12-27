"""What can be measured about a move. It finds sliding feet, floors gone through, snaps and stiffness; whether a move is good is for eyes."""
from __future__ import annotations

import math

import numpy as np

from flame.core import Diagnostic
from flame.motion import SIZES, STAND, compile_clip, forward, solve_clip
from flame.xform import CF

from .body import FPS, LIMBS
from .look import Film

MASS = {"Root": 0.15, "Waist": 0.38, "Neck": 0.09, "LeftHip": 0.09, "RightHip": 0.09, "LeftKnee": 0.05, "RightKnee": 0.05, "LeftShoulder": 0.03, "RightShoulder": 0.03, "LeftElbow": 0.02, "RightElbow": 0.02}
CORNERS = [(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]


def notes(move, clip: dict, facts: list[dict], film: Film) -> list[Diagnostic]:
    out: list[Diagnostic] = [Diagnostic("warning", c, m, fix=f) for c, m, f in move.problems]
    warn = lambda code, text, fix="", level="warning": out.append(Diagnostic(level, code, text, fix=fix))
    c = compile_clip(clip)
    n, T = len(facts), c["duration"]
    ts = [min(T, i / FPS) for i in range(n)]
    poses = [solve_clip(c, t if not c["loop"] else t % T) for t in ts]
    roots = [CF((0, STAND, -film.speed * t)) if film.speed else film.root(t) for t in ts]
    parts = [forward(p, root=r)[1] for p, r in zip(poses, roots)]

    # feet that stand must stand still
    for side in ("left", "right"):
        j = LIMBS[side]
        start, worst, when = None, 0.0, 0.0
        for i, f in enumerate(facts):
            if not f["planted"][side]:
                start = None
                continue
            ball = parts[i][j].at((0, -0.15, -0.36))
            start = ball if start is None else start
            d = math.hypot(ball[0] - start[0], ball[2] - start[2])
            if d > worst:
                worst, when = d, ts[i]
        if worst > 0.22:
            warn("foot-slide", f"The {side} foot slides {worst:.2f} studs while it stands, near {when:.2f} s.", "Give the body a step there (m.step, or m.foot to send the foot), or less lean and travel.")
    # nothing through the floor
    low, who, when = 0.0, "", 0.0
    for i, P in enumerate(parts):
        for j in ("Waist", "Neck", "LeftKnee", "RightKnee", "LeftAnkle", "RightAnkle", "LeftWrist", "RightWrist"):
            y = min(P[j].at(np.multiply(k, SIZES[j]))[1] for k in CORNERS) + (0.18 if j[-4:] == "Knee" or j[-5:] == "Wrist" else 0)  # a square knee or fist on the floor always loses a corner
            if y < low:
                low, who, when = y, j, ts[i]
    if low < -0.32:
        warn("floor-clip", f"{who} goes {-low:.2f} studs into the floor at {when:.2f} s.", "Raise it: a higher y, or another pose for that limb.")
    # snaps: one joint far faster than a body can turn it, outside the hits
    fast = [m["t"] for m in c["markers"] if m["id"].split("-")[0] in ("hit", "swing", "drawn", "release", "cast", "hurt", "floor", "dash", "blocked", "takeoff", "land", "dodge", "roll")]
    snap = (0.0, 0.0, "")
    for i in range(1, n):
        if any(-0.2 <= ts[i] - q <= 0.16 for q in fast):
            continue
        for j, q in poses[i].items():
            a = poses[i - 1].get(j, CF()).r.T @ q.r
            w = math.degrees(math.acos(max(-1, min(1, (np.trace(a) - 1) / 2)))) * FPS
            if w > snap[0]:
                snap = (w, ts[i], j)
    if snap[0] > 4200:
        warn("joint-snap", f"{snap[2]} jumps at {snap[0]:.0f} degrees a second near {snap[1]:.2f} s.", "Two blocks may be fighting over it: put more time between them, or give the pose more time to arrive.")
    # a loop has to close
    if c["loop"]:
        a, b = poses[-2], poses[0]
        gap = max((math.degrees(math.acos(max(-1, min(1, (np.trace(a[j].r.T @ b[j].r) - 1) / 2)))) for j in b), default=0)
        usual = max((math.degrees(math.acos(max(-1, min(1, (np.trace(poses[i - 1][j].r.T @ poses[i][j].r) - 1) / 2)))) for i in range(1, n - 1) for j in b), default=0)
        if gap > max(3.0, 1.6 * usual):
            warn("loop-seam", f"The loop jumps {gap:.0f} degrees where it starts again.", "End on the pose it begins with.")
    # does the body stand over its feet when nothing carries it
    off = []
    for i, f in enumerate(facts):
        if film.speed or not any(f["planted"].values()):
            continue
        near = range(max(0, i - 15), min(n, i + 16))  # a foot that is just coming down, or has just left, still counts: that is how a step works
        feet = [parts[k][LIMBS[s]].p for s in ("left", "right") for k in near if facts[k]["planted"][s]]
        m = sum(parts[i][j].p * w for j, w in MASS.items())
        dx = max(min(p[0] for p in feet) - 0.7 - m[0], m[0] - max(p[0] for p in feet) - 0.7, 0)
        dz = max(min(p[2] for p in feet) - 0.95 - m[2], m[2] - max(p[2] for p in feet) - 0.95, 0)
        if math.hypot(dx, dz) > 0.3:
            off.append(ts[i])
    if len(off) > 0.45 * FPS:
        warn("off-balance", f"The body hangs beside its feet for {len(off) / FPS:.1f} s, around {off[len(off) // 2]:.2f} s.", "Move the hips over the feet (fwd, x), or send a foot under it.")
    if len(clip["keys"]) > 420:
        warn("too-long", f"This move holds {len(clip['keys'])} poses. As one script that comes near the 200,000 letters Roblox Studio allows.", "Split it into two moves that follow each other.")
    # does it live
    if not c["loop"]:
        still = run = 0
        for i in range(1, n):
            d = max(float(np.linalg.norm(parts[i][j].p - parts[i - 1][j].p)) for j in ("Neck", "LeftWrist", "RightWrist", "LeftAnkle", "RightAnkle"))
            run = run + 1 if d < 0.0025 else 0
            still = max(still, run)
        if still > 0.7 * FPS and not move.stays and "floor" not in " ".join(move.marks):
            warn("frozen", f"Nothing moves for {still / FPS:.1f} s.", "Let it breathe, or make the move shorter.", "info")
        if move.asked and move.end > move.asked + 0.02:
            warn("cut-short", f"The move is {move.asked:g} s long but its last block ends at {move.end:.2f} s.", f"Leave seconds out, or make it {move.end + 0.1:.1f}.")
        stops = sorted(move.marks.values())
        if not move.events:
            warn("empty", "Nothing happens in this move.", "Add a block: flame motion blocks")
        elif stops and T - max(move.end, stops[-1]) > 1.2:
            warn("long-tail", f"After {max(move.end, stops[-1]):.1f} s nothing happens until {T:.1f} s.", "Make the move shorter.", "info")
    return [d for d in out if d.severity == "error" or d.code not in move.fine]


def measures(film: Film, facts: list[dict]) -> dict:
    """Numbers for the report: how fast the hand or blade is, how far the hips drop, how long the feet are off the floor."""
    n = max(2, round(film.seconds * 120))
    tip = np.array([film.tip(film.seconds * i / n) for i in range(n + 1)])
    v = np.linalg.norm(np.diff(tip, axis=0), axis=1) * n / film.seconds
    hips = [film.parts(film.seconds * i / 60)["Root"].p[1] for i in range(61)]
    air = sum(1 for f in facts if not f["planted"]["left"] and not f["planted"]["right"]) / FPS
    return {"fastest": round(float(v.max()), 1), "fastestAt": round(float(v.argmax() / n * film.seconds), 3), "hipsLow": round(min(hips), 2), "hipsHigh": round(max(hips), 2), "airSeconds": round(air, 2)}
