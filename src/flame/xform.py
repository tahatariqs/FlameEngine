"""Small rigid-transform helpers matching Roblox CFrame conventions: Y-up, right-handed, -Z forward."""
from __future__ import annotations

import math

import numpy as np

I = np.eye(3)


class CF:
    __slots__ = ("p", "r")

    def __init__(self, p=(0, 0, 0), r=None):
        self.p = np.asarray(p, float)
        self.r = I if r is None else r

    def __mul__(self, o: "CF") -> "CF":
        return CF(self.p + self.r @ o.p, self.r @ o.r)

    def at(self, v) -> np.ndarray:
        return self.p + self.r @ np.asarray(v, float)

    def vec(self, v) -> np.ndarray:
        return self.r @ np.asarray(v, float)

    def inverse(self) -> "CF":
        return CF(-self.r.T @ self.p, self.r.T)

    def row(self) -> list[float]:
        return [*self.p, *self.r.reshape(-1)]


def axis_angle(axis, a: float) -> np.ndarray:
    x, y, z = np.asarray(axis, float) / (np.linalg.norm(axis) or 1)
    c, s, t = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
                     [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])


def euler_yxz(deg) -> np.ndarray:
    """Same order as Roblox's Orientation property (CFrame.fromEulerAnglesYXZ), angles in degrees."""
    x, y, z = (math.radians(a) for a in deg)
    return axis_angle((0, 1, 0), y) @ axis_angle((1, 0, 0), x) @ axis_angle((0, 0, 1), z)


def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([0.0, 1.0, 0.0])


def look_at(eye, target, up=(0, 1, 0)) -> CF:
    f = unit(np.subtract(target, eye))
    r = np.cross(f, up)
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(f, (0, 0, 1))
    r = unit(r)
    return CF(eye, np.column_stack([r, np.cross(r, f), -f]))


def slerp_matrix(a: np.ndarray, b: np.ndarray, t: float) -> np.ndarray:
    d = a.T @ b
    c = max(-1.0, min(1.0, (np.trace(d) - 1) / 2))
    ang = math.acos(c)
    if ang < 1e-7:
        return a
    if math.pi - ang < 1e-5:
        w, v = np.linalg.eigh((d + d.T) / 2)
        return a @ axis_angle(v[:, -1], ang * t)
    ax = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]])
    return a @ axis_angle(ax, ang * t)
