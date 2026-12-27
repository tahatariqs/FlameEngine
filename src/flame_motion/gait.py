"""Going somewhere at any speed that changes on the way: a stroll that becomes a run that becomes a sprint, in one flow and without a foot that slides, and the
great leap out of the run. `A.course(at, [(2.0, "walk"), (1.5, "run"), (1.0, "sprint")])`, then `A.bound(...)`."""
from __future__ import annotations

import math

import numpy as np

from flame.core import FlameError

from .body import Spot
from .kit import STANCES, arm

PACE = {"stroll": 3.6, "walk": 6.0, "jog": 10.5, "run": 15.0, "sprint": 24.0}  # studs a second
# speed: stride, how far ahead a foot lands, share of the time it stands, lift, heel, arms, elbows, chest, hips, bob, lean, how wide
_AT = {0.0: (1.6, 0.35, 0.70, 0.12, 14, 4, 10, 2, 1, 0.02, 0, 0.42), 3.6: (2.2, 0.75, 0.62, 0.26, 34, 17, 14, 8, 5, 0.06, -2, 0.36), 6.0: (2.7, 0.90, 0.60, 0.34, 42, 32, 26, 14, 9, 0.09, 4, 0.34),
       10.5: (3.7, 0.95, 0.48, 0.62, 66, 48, 72, 20, 13, 0.18, 13, 0.30), 15.0: (4.7, 0.95, 0.40, 0.85, 82, 62, 92, 27, 17, 0.26, 20, 0.26), 24.0: (6.2, 1.05, 0.33, 1.10, 96, 84, 96, 34, 22, 0.34, 32, 0.22)}
_V = np.array(list(_AT))
_P = np.array(list(_AT.values()))


def _at(v: float) -> np.ndarray:
    return np.array([np.interp(v, _V, _P[:, k]) for k in range(_P.shape[1])])


def course(A, at, legs, begins: float | None = None, trail: bool = False, stop: bool = False) -> dict:
    """legs = [(seconds, "walk" or studs a second), ...], one after the other, straight on in the direction they face. The speed grows from one to the next within
    the stride, and arms, lean and knees grow with it. begins = the speed they come with (0 = from standing; left out: that of the first leg). trail = above a run
    the arms trail behind, as ninjas run. stop = they come to a stand at the end. Gives back {"end", "speed", "side" (the foot that lands next), "far"}."""
    t0, dt = A.time(at), 1 / 96
    for _, w in legs:
        if isinstance(w, str) and w not in PACE:
            raise FlameError(f"There is no pace called '{w}'.", "unknown-name", fix="Use " + ", ".join(PACE) + ", or studs a second.")
    want = [(float(s), PACE[w] if isinstance(w, str) else float(w)) for s, w in legs]
    T = sum(s for s, _ in want)
    v0 = want[0][1] if begins is None else float(begins)
    n = max(2, round(T / dt))
    ts, goal = np.arange(n + 1) * T / n, np.zeros(n + 1)
    edge = 0.0
    for s, v in want:
        goal[ts >= edge - 1e-9] = v
        edge += s
    if stop:
        goal[ts > T - min(0.5, 0.35 * T)] = 0.0
    v, V = v0, []
    for g in goal:  # nobody is at another speed at once: some strides lie between
        v += (g - v) * (1 - math.exp(-dt / (0.10 if g < v else 0.22)))
        V.append(v)
    V = np.array(V)
    D = np.concatenate([[0], np.cumsum((V[1:] + V[:-1]) / 2 * T / n)])
    phase = np.concatenate([[0], np.cumsum([(a + b) / 2 / _at((a + b) / 2)[0] * T / n for a, b in zip(V, V[1:])])]) + 0.25
    inv = lambda p: float(np.interp(p, phase, ts, left=ts[0] - (phase[0] - p) / max(0.5, (phase[1] - phase[0]) / (ts[1] - ts[0])), right=ts[-1] + (p - phase[-1]) / max(0.5, (phase[-1] - phase[-2]) / (ts[1] - ts[0]))))
    step = max(1, round(1 / 24 / (T / n)))
    for i in range(0, n, step):
        j = min(n, i + step)
        A.go(t0 + ts[i], ts[j] - ts[i], float(D[j] - D[i]), ease="even")
    S = STANCES[A._stance_at(t0)]
    side = "right" if S[1].fwd >= S[2].fwd else "left"
    rows, k = [], 0
    while True:
        k += 1
        land = inv(k)
        if land > T + 0.6:
            break
        sp = float(np.interp(land, ts, V))
        stride, front, duty, lift, heel, swing, elbow, chest, hips, bob, lean, wide = _at(sp)
        each = max(0.08, inv(k + 0.5) - inv(k - 0.5))
        m = 1 if side == "right" else -1
        up = max(0.0, land - 2 * each * (1 - duty))
        fast = min(1.0, max(0.0, (sp - 8) / 8))  # 0 = walks, 1 = runs: a walk is highest over the standing leg, a run between two steps
        if land <= T + 1e-6:
            A.foot(side, t0 + up, land - up, Spot(wide * m, front, yaw=-4 * m), lift, "smooth", heel, when=t0 + land)
            A.shot.mark("step", t0 + land, who=A.who.id, side=side, power=round(0.3 + 0.028 * sp, 2))
        behind = trail and sp > 13
        arms = lambda q: ({**arm("back", out=20, elbow=8), "l_raise": -66 - 7 * q * m, "r_raise": -66 + 7 * q * m} if behind else
                          {"l_raise": swing * q * m + 5, "r_raise": -swing * q * m + 5, "l_elbow": elbow + 16 * q * m, "r_elbow": elbow - 16 * q * m, "l_out": 8 + 5 * fast, "r_out": 8 + 5 * fast, "l_roll": 14 * fast, "r_roll": 14 * fast})
        more = 14 if behind else 0
        pose = lambda q, y, le=0.0: {"turn": -hips * q * m, "twist": chest * q * m * 1.5, "look": -0.45 * chest * q * m, "tilt": 2.4 * q * m, "side": -1.6 * q * m, "y": y, "lean": lean + more + le, "bend": 0.35 * lean, "nod": -0.55 * (lean + more), **arms(q)}
        low = -0.10 - 0.10 * fast
        # it lands, sinks onto that leg, passes over it, and pushes off
        for x, p in ((0.0, pose(1.0, low - 0.3 * bob * (1 - fast))), (0.22, pose(0.72, low - bob * (0.35 + 0.5 * fast), 2.0 * fast)), (0.52, pose(0.05, low + bob * (0.9 - 1.0 * fast))), (0.80, pose(-0.62, low + bob * (0.35 + 0.65 * fast), -2.0 * fast))):
            q = land + x * each
            if 0.02 < q < T - 1e-6:
                rows.append((t0 + q, "flow", p))
        side = "left" if side == "right" else "right"
    if rows:
        A.act("course", rows, back=0.2 if stop else None, moment=t0, start=max(0.0, t0 - 0.02))
    if stop:
        A.foot("left", t0 + T - 0.1, 0.2, None, 0.14)
        A.foot("right", t0 + T + 0.12, 0.2, None, 0.14)
    A.foot_next = side
    return {"end": t0 + T, "speed": float(V[-1]), "side": side, "far": float(D[-1])}


def bound(A, at, forward: float = 24.0, height: float = 8.0, air: float | None = None, speed: float = 24.0, land: str = "low") -> dict:
    """The great leap out of a run: one foot stamps down at `at`, the other knee drives up, the body opens wide in the air, folds, and lands. land = low (deep, one
    hand on the floor), or run (goes on running: call `A.course(end, ..., begins=speed)`). Gives back {"end", "top"}."""
    t = A.time(at)
    air = air or max(0.5, 0.27 * math.sqrt(max(0.5, height)) + 0.1)
    end, k = t + air, 1 if getattr(A, "foot_next", "right") == "right" else -1  # the foot that would come next stamps, the other knee goes up
    stamp, free = ("right", "left") if k > 0 else ("left", "right")
    v = 4 * height / air
    y = lambda x: 4 * height * x * (1 - x)
    s = lambda x: {"y": (v * (1 - 2 * x),) * 2}
    near, far = ("r", "l") if k > 0 else ("l", "r")  # the arm over the stamping leg goes up with the knee of the other side
    dip = 0.14
    rows = [(t - dip, "flow", {"y": -0.35, "lean": 6, "bend": 4, "nod": -8, "l_raise": -46, "r_raise": -46, "l_out": 22, "r_out": 22, "l_elbow": 30, "r_elbow": 30, "turn": 0, "twist": 0, "look": 0, "tilt": 0}),
            (t - 0.05, "flow", {"y": -0.95, "lean": 12, "bend": 16, "nod": -14, "l_raise": -58, "r_raise": -58, "l_out": 24, "r_out": 24, "l_elbow": 34, "r_elbow": 34, "turn": 0, "twist": 0}),
            (t + 0.03, "flow", {"y": 0.15, "lean": 12, "bend": -12, "nod": -22, f"{near}_raise": 158, f"{far}_raise": 70, "l_out": 16, "r_out": 16, "l_elbow": 16, "r_elbow": 16, "twist": 16 * k}),
            (t + 0.30 * air, "flow", {"y": y(0.30), "_slope": s(0.30), "lean": 16, "bend": -16, "nod": -18, f"{near}_raise": 128, f"{far}_raise": -34, "l_out": 48, "r_out": 48, "l_elbow": 14, "r_elbow": 14, "twist": 20 * k, "turn": 8 * k}),
            (t + 0.52 * air, "flow", {"y": y(0.52), "_slope": s(0.52), "lean": 26, "bend": -20, "nod": -20, f"{near}_raise": 60, f"{far}_raise": -52, "l_out": 74, "r_out": 74, "l_elbow": 10, "r_elbow": 10, "twist": 12 * k, "turn": 4 * k}),
            (t + 0.80 * air, "flow", {"y": y(0.80), "_slope": s(0.80), "lean": 6, "bend": 22, "nod": 2, "l_raise": 72, "r_raise": 72, "l_out": 40, "r_out": 40, "l_elbow": 18, "r_elbow": 18, "twist": 0, "turn": 0}),
            (end, "flow", {"y": -0.1, "_slope": s(1.0), "lean": 14, "bend": 12, "nod": 4, "l_raise": 46, "r_raise": 46, "l_out": 46, "r_out": 46, "l_elbow": 24, "r_elbow": 24})]
    if land == "low":
        deep = {"y": -1.38, "lean": 40, "bend": 26, "nod": 6, "r_raise": 74, "r_out": 14, "r_elbow": 10, "l_raise": -62, "l_out": 46, "l_elbow": 16, "twist": -16, "turn": -12, "look": 10}
        rows += [(end + 0.09, "hit", deep), (end + 0.30, "stop", {**deep, "y": -1.28, "nod": -30, "lean": 36}), (end + 0.62, "stop", {**deep, "y": -1.22, "nod": -36, "lean": 34, "l_raise": -52})]
    elif land == "run":
        rows += [(end + 0.08, "flow", {"y": -0.8, "lean": 34, "bend": 14, "nod": -10, "l_raise": -40, "r_raise": 40, "l_out": 20, "r_out": 20, "l_elbow": 70, "r_elbow": 70})]
    else:
        raise FlameError(f"A leap cannot land '{land}'.", "unknown-name", "land", 'Use land="low" or land="run".')
    A.act("bound", rows, back=0.55 if land == "low" else None, moment=t, start=t - dip - 0.06)
    A.go(t - dip, dip, speed * dip, ease="even")
    A.go(t, air, forward, ease="even")
    x = 0.42
    A.foot(stamp, t - 0.26, 0.21, Spot(x * k, 0.7, yaw=0), 0.5, "smooth", 40, when=t - 0.05)
    A.foot(free, t - 0.08, 0.30 * air + 0.08, Spot(-x * k, 1.35, 1.35, 0, 8, True), 0.0)
    A.foot(stamp, t + 0.02, 0.40 * air, Spot(x * k, -1.25, 0.75, 0, 74, True), 0.0)
    A.foot(free, t + 0.50 * air, 0.30 * air, Spot(-x * k, 1.15, 0.45, 0, -14, True), 0.0)
    A.foot(stamp, t + 0.56 * air, 0.28 * air, Spot(x * k, 0.75, 0.35, 0, -6, True), 0.0)
    if land == "low":
        A.foot(free, end - 0.14 * air, 0.14 * air, Spot(-x * k * 1.5, 1.15), 0.0, when=end)
        A.foot(stamp, end - 0.10 * air, 0.12 * air, Spot(x * k * 1.7, -1.0, yaw=-16 * k), 0.0, when=end)
        A.go(end, 0.30, 1.5, ease="out")
        A.foot(free, end + 0.95, 0.24, None, 0.12)
        A.foot(stamp, end + 1.10, 0.26, None, 0.16)
        A.shot.mark("slam", end, who=A.who.id, on=A.who.id, power=1.3)
        A.shot.shake(end, 0.9, 0.35)
    else:
        A.foot(free, end - 0.14 * air, 0.14 * air, Spot(-x * k * 0.7, 0.8), 0.0, when=end)
        A.shot.mark("land", end, who=A.who.id, power=1.2)
    A.shot.mark("takeoff", t, who=A.who.id, power=1.2)
    return {"end": end, "top": t + air / 2}
