"""Water that a creature or a falling body really moves: builds the moving body for the solver and reads its result back."""
from __future__ import annotations

import math

import numpy as np

from . import choreo
from .curves import sample
from .xform import euler_yxz

SOFT = ("fin", "horn", "teeth", "tail", "glow", "pupil", "tongue", "inner", "palate", "line")


def body_radius(mesh: dict):
    """How thick a creature is at each place along its length, leaving out fins, horns and teeth."""
    Z, R = [], []
    for n, p in mesh["parts"].items():
        if not any(s in n for s in SOFT):
            V = np.asarray(p["vertices"], float)
            Z.append(V[:, 2])
            R.append(np.hypot(V[:, 0], V[:, 1]))
    Z, R = np.concatenate(Z), np.concatenate(R)
    edges = np.linspace(Z.min(), Z.max(), 60)
    i = np.clip(np.digitize(Z, edges) - 1, 0, 58)
    r = np.array([np.percentile(R[i == k], 70) if (i == k).any() else np.nan for k in range(59)])
    mid = (edges[1:] + edges[:-1]) / 2
    ok = ~np.isnan(r)
    return mid[ok], r[ok]


def spine_body(l: dict, mesh: dict, times, thick: float, around=14):
    """The creature as one closed tube at each moment: (moments, points, 3) and its triangles."""
    zz, rr = body_radius(mesh)
    step = max(1.2, l["length"] / 90)
    hz, bz = np.arange(zz.min() + 0.2, -0.3 * step, step * 0.7), np.arange(0, l["length"] + 0.01, step)
    r = np.interp(np.concatenate([hz, bz]), zz, rr) * thick
    a = np.arange(around) * 2 * math.pi / around
    out = []
    for t in times:
        p, F = choreo.eval_spine(l, float(t), bz)
        H = F[0] @ euler_yxz(sample(l["tracks"]["headTurn"], float(t)))
        C = np.vstack([p[0] + np.outer(hz, H[:, 2]), p])
        X = np.vstack([np.repeat(H[:, 0][None], len(hz), 0), F[:, :, 0]])
        Y = np.vstack([np.repeat(H[:, 1][None], len(hz), 0), F[:, :, 1]])
        ring = C[:, None] + (X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]
        out.append(np.vstack([ring.reshape(-1, 3), C[:1], C[-1:]]))
    return np.array(out), _tube(len(hz) + len(bz), around)


def _tube(n, m):
    T = []
    for i in range(n - 1):
        for j in range(m):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + j, (i + 1) * m + (j + 1) % m
            T += [[a, b, c], [b, d, c]]
    for j in range(m):
        T += [[n * m, (j + 1) % m, j], [n * m + 1, (n - 1) * m + j, (n - 1) * m + (j + 1) % m]]
    return np.array(T)


def falling_body(times, radius, speed, slant, m=16):
    """A blunt stone that strikes the water at 0.12 s and keeps sinking."""
    n = 10
    ring = [(math.sin(math.pi * i / n) * radius, -math.cos(math.pi * i / n) * radius) for i in range(1, n)]
    a = np.arange(m) * 2 * math.pi / m
    P = np.array([[r * math.cos(x), y, r * math.sin(x)] for r, y in ring for x in a] + [[0, -radius, 0], [0, radius, 0]])
    d = np.array([math.sin(math.radians(slant)), -math.cos(math.radians(slant)), 0.0])
    out = []
    for t in times:
        q = t - 0.12
        s = speed * q if q < 0 else speed * 0.35 * (1 - math.exp(-q / 0.35))
        out.append(P + d * s + (0, radius, 0))
    return np.array(out), _tube(n - 1, m)


def compact(src, dst, most: int = 16000) -> None:
    """A lighter copy for the project folder: the same water with fewer, larger triangles, so it can travel without a simulation."""
    z = np.load(src)
    size = z["size"].astype(float)
    P, U, W, T = z["points"].astype(float), z["speeds"].astype(float), z["foam"].astype(float), z["triangles"].astype(np.int64)
    step = size / size.max()  # the packed points fill the box on every axis; compare them at their true proportions
    out: dict[str, list] = {"points": [], "speeds": [], "foam": [], "triangles": []}
    at, tri = [0], [0]
    for a, b, c, d in zip(z["pointStart"], z["pointStart"][1:], z["triangleStart"], z["triangleStart"][1:]):
        t, cell = T[c:d], 65535 / 420
        while True:
            _, ix, n = np.unique(np.floor(P[a:b] * step / cell).astype(np.int64), axis=0, return_inverse=True, return_counts=True)
            q = ix.ravel()[t]
            q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 2] != q[:, 0])]
            if len(q) <= most:
                break
            cell *= 1.12
        mean = lambda A, ix=ix.ravel(), n=n: np.stack([np.bincount(ix, A[:, i], len(n)) for i in range(A.shape[1])], 1) / n[:, None]
        if len(t):
            out["points"].append(np.round(mean(P[a:b])).astype(np.uint16))
            out["speeds"].append(np.round(mean(U[a:b])).astype(np.int16))
            out["foam"].append(np.round(mean(W[a:b, None])[:, 0]).astype(np.uint8))
            out["triangles"].append(q.astype(np.uint16 if len(n) < 65536 else np.uint32))
        at.append(at[-1] + (len(n) if len(t) else 0))
        tri.append(tri[-1] + len(q))
    np.savez_compressed(dst, **{k: np.concatenate(v) for k, v in out.items()}, pointStart=np.array(at), triangleStart=np.array(tri), **{k: z[k] for k in ("drops", "low", "size", "level", "fps", "gravity", "fine", "thick", "void") if k in z.files})


def load(path) -> dict:
    """Frames of (points, normals, speeds, foam) in studs with the calm surface at y = 0, centred in x and z."""
    z = np.load(path)
    low, size, level = z["low"].astype(float), z["size"].astype(float), float(z["level"])
    mid = np.array([low[0] + size[0] / 2, level, low[2] + size[2] / 2])
    P = z["points"].astype(np.float32) / 65535 * size.astype(np.float32) + (low - mid).astype(np.float32)
    own = "fine" in z.files  # Flame's own liquid: of size 1, already grown as it should be
    U, W, T = z["speeds"].astype(np.float32) / (1000 if own else 100), z["foam"].astype(np.float32) / 255, z["triangles"].astype(np.int64)
    out, fps, leap = [], float(z["fps"]), None
    for i, (a, b, c, d) in enumerate(zip(z["pointStart"], z["pointStart"][1:], z["triangleStart"], z["triangleStart"][1:])):
        p, t = P[a:b], T[c:d]
        if leap is None and not own and "thick" not in z and len(p) and p[:, 1].max() > 1.5:
            leap = i
        if leap is not None and i < leap + 0.30 * fps:  # the solver lifts a whole block of water at once; it grows out of the surface instead, ragged
            late = 0.035 * (2 + np.sin(p[:, 0] * 0.83 + 1.7 * np.sin(p[:, 2] * 0.61)) + np.sin(p[:, 2] * 1.13 + 2.1 * np.sin(p[:, 0] * 0.47 + 1.0)))
            q = np.clip(((i - leap + 0.5) / fps - late) / 0.13, 0, 1)
            grown, pace, high = 1 - (1 - q) ** 2, 2 * (1 - q) * (q > 0) / 0.13, np.maximum(p[:, 1], 0)
            p[:, 1] += high * (grown - 1)
            U[a:b, 1] = np.where(high > 0, U[a:b, 1] * grown + high * pace, U[a:b, 1])
        if not len(t):
            out.append((np.zeros((3, 10), np.float32), np.zeros((1, 3), int)))
            continue
        f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        n = np.stack([np.bincount(t.ravel(), np.repeat(f[:, i], 3), len(p)) for i in range(3)], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        out.append((np.hstack([p, n, U[a:b], W[a:b, None]]).astype(np.float32), t))
    q = z["drops"].astype(float)
    if len(q):
        q[:, 2:5] -= mid
    return {"own": own, "thick": "thick" in z, "void": "void" in z, "frames": out, "drops": q, "fps": float(z["fps"]), "gravity": float(z["gravity"]), "low": low - mid, "high": low + size - mid}
