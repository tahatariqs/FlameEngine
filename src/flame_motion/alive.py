"""What makes a body a body and not a board: the parts nobody is using hang on the parts that move. The chest throws itself round, and the free arm and the head
come after it, go a little too far and settle. Blocks and poses say where a body wants to be; this adds what follows of itself, in every move and every fight."""
from __future__ import annotations

import math

import numpy as np

from flame.motion import forward
from flame.xform import CF, axis_angle

# joint: how often a second it swings, how soon it calms down, how much of the parent's turning it does not follow, the furthest it goes (degrees)
PARTS = {"Neck": (3.4, 0.55, 0.30, 9.0), "LeftShoulder": (2.5, 0.42, 0.50, 17.0), "RightShoulder": (2.5, 0.42, 0.50, 17.0)}
STEP = 1 / 120


def _vector(m) -> np.ndarray:
    """A rotation as an axis times its angle."""
    a = math.acos(max(-1.0, min(1.0, (float(np.trace(m)) - 1) / 2)))
    v = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    n = float(np.linalg.norm(v))
    return v / n * a if n > 1e-7 else np.zeros(3)


def _bound(v: np.ndarray, most: float) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v if n <= most else v * (most / n)


def follow(rows: list[dict], roots: list[CF], ts: list[float], free=lambda joint, t: 1.0, loose: float = 1.0) -> None:
    """Lets head and arms come after the chest, in place. free(joint, seconds) = 0 for a limb that is busy with something, 1 for one that only hangs there."""
    if len(rows) < 3 or loose <= 0:
        return
    W = [forward(P, root=r)[1] for P, r in zip(rows, roots)]
    chest = [w["Waist"] for w in W]
    dt = np.maximum(np.diff(ts), 1e-3)
    spin = np.array([_vector(a.r.T @ b.r) / d for a, b, d in zip(chest, chest[1:], dt)])  # how fast the chest turns, in its own eyes
    go = np.array([a.r.T @ (b.p - a.p) / d for a, b, d in zip(chest, chest[1:], dt)])
    push = np.zeros((len(rows), 3))
    push[1:-1] = [_bound(b - a, 40.0) for a, b in zip(go, go[1:])]
    kick = np.zeros((len(rows), 3))
    kick[1:-1] = [_bound(b - a, 22.0) for a, b in zip(spin, spin[1:])]
    for j, (often, calm, share, most) in PARTS.items():
        own = np.array([float(np.linalg.norm(_vector(a[j].r.T @ b[j].r))) / d if j in a and j in b else 0.0 for a, b, d in zip(rows, rows[1:], dt)])
        busy = np.array([own[max(0, i - 2):i + 2].max(initial=0.0) for i in range(len(rows))])  # a limb that strikes leads and does not hang behind
        k, c = (2 * math.pi * often) ** 2, 2 * calm * 2 * math.pi * often
        e, v, end = np.zeros(3), np.zeros(3), j.replace("Shoulder", "Wrist")
        for i in range(1, len(rows)):
            for _ in range(max(1, round(dt[i - 1] / STEP))):
                h = dt[i - 1] / max(1, round(dt[i - 1] / STEP))
                v = v + (-k * e - c * v) * h
                e = _bound(e + v * h, math.radians(most))
            hang = chest[i].r.T @ (W[i][end].p - W[i][j].p) if end != j else np.array([0, 0.7, 0])
            v = v - share * kick[i] + np.cross(hang, -push[i]) * (0.055 if end != j else 0.03)
            f = loose * float(free(j, ts[i])) * max(0.0, min(1.0, 1.4 - busy[i] / 9.0))
            n = float(np.linalg.norm(e))
            if n * f > 1e-4 and j in rows[i]:
                rows[i] = {**rows[i], j: CF(rows[i][j].p, axis_angle(e / n, n * f) @ rows[i][j].r)}
