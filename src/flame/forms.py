"""Solid shapes built in plain Python: crystals, cut solids, slabs, a sword, seal relief and a sea serpent.

No 3D tool is needed. Every recipe returns {part: Part}; `finish` turns that into the same mesh data and GLB the Blender
recipes give. Units are studs, Y up, and a creature or weapon faces -Z.
"""
from __future__ import annotations

import json
import math
import struct

import numpy as np

from .glb import weld
from .rng import stream
from .xform import axis_angle, unit


class Part:
    """Loose triangles with per-corner normals and UVs."""

    def __init__(self, color=(0.7, 0.7, 0.7)):
        self.color, self.V, self.C, self.T, self.S = list(color), [], [], [], []

    def poly(self, pts, uvs, slot=0, normals=None):
        """A flat or gently bent convex polygon, counter-clockwise from outside."""
        P = np.asarray(pts, float)
        n = np.zeros(3)
        for i in range(len(P)):
            n += np.cross(P[i] - P[0], P[(i + 1) % len(P)] - P[0])
        if np.linalg.norm(n) < 1e-10:
            return
        N = [unit(n)] * len(P) if normals is None else normals
        b = len(self.V)
        for p, m, q in zip(P, N, uvs):
            self.V.append([float(x) for x in p])
            self.C.append([float(x) for x in (*m, *q)])
        for i in range(1, len(P) - 1):
            self.T.append([b, b + i, b + i + 1])
            self.S.append(slot)

    def grid(self, P, UV, slot=0, smooth=True, both=False, flip=False):
        """A (rows, cols, 3) sheet. Rows wrap or not depending on the caller repeating the first row."""
        P, UV = np.asarray(P, float), np.asarray(UV, float)
        du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
        if np.allclose(P[0], P[-1]):
            du[0] = du[-1] = (P[1] - P[-2]) / 2
        if np.allclose(P[:, 0], P[:, -1]):
            dv[:, 0] = dv[:, -1] = (P[:, 1] - P[:, -2]) / 2
        N = np.cross(du, dv)
        L = np.linalg.norm(N, axis=2, keepdims=True)
        N = N / np.maximum(L, 1e-9)
        for i in range(P.shape[0]):  # collapsed tips borrow a neighbour's direction
            if L[i].max() < 1e-7:
                N[i] = N[min(i + 1, P.shape[0] - 1)] if i < P.shape[0] / 2 else N[i - 1]
        sides = [(1, flip)] + ([(-1, not flip)] if both else [])
        for sg, rev in sides:
            k = -sg if flip else sg
            for i in range(P.shape[0] - 1):
                for j in range(P.shape[1] - 1):
                    ix = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    if rev:
                        ix = ix[::-1]
                    self.poly([P[a] for a in ix], [UV[a] for a in ix], slot, [N[a] * k for a in ix] if smooth else None)

    def done(self) -> dict:
        m = weld(self.V, self.C, self.T, self.S)
        m["color"] = [round(float(c), 4) for c in self.color]
        return m


def finish(parts: dict, sockets: dict | None = None) -> dict:
    return {"parts": {k: p.done() for k, p in parts.items()}, "sockets": {k: [round(float(x), 5) for x in v] for k, v in (sockets or {}).items()}, "notes": []}


def tube(part: Part, path, radius, around=8, uv=(1, 1), squash=1.0, up=(0, 1, 0), slot=0):
    """Sweep a circle along points. `radius` is a number or one per point."""
    P = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    X = np.cross(T, np.asarray(up, float))
    bad = np.linalg.norm(X, axis=1) < 1e-4
    X[bad] = np.cross(T[bad], (1, 0, 0.1))
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    Y = np.cross(X, T)
    a = np.linspace(0, 2 * math.pi, around + 1)
    ring = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * X[:, None] * squash + np.sin(a)[None, :, None] * Y[:, None])
    s = np.linspace(0, uv[0], len(P))
    UV = np.stack(np.meshgrid(s, a / (2 * math.pi) * uv[1], indexing="ij"), 2)
    part.grid(ring, UV, slot)


# --- convex solids and clean cuts ----------------------------------------------------------------------------------
def clip(faces: list, n, d: float, slot: int, cap=lambda p: (0, 0)) -> list:
    """Keep the side where n.x <= d, and close the cut with a new face. Faces are (points, uvs, slot, smooth centre)."""
    out, rim = [], []
    n = np.asarray(n, float)
    for P, Q, s, c in faces:
        h = P @ n - d
        if (h <= 1e-9).all():
            out.append((P, Q, s, c))
            rim += [p for p, x in zip(P, h) if abs(x) < 1e-9]
            continue
        if (h >= -1e-9).all():
            continue
        np_, nq = [], []
        for i in range(len(P)):
            j = (i + 1) % len(P)
            if h[i] <= 0:
                np_.append(P[i])
                nq.append(Q[i])
            if h[i] * h[j] < 0:
                f = h[i] / (h[i] - h[j])
                np_.append(P[i] + (P[j] - P[i]) * f)
                nq.append(Q[i] + (Q[j] - Q[i]) * f)
                rim.append(np_[-1])
        if len(np_) > 2:
            out.append((np.array(np_), np.array(nq), s, c))
    if len(rim) > 2:
        R = np.array(rim)
        c = R.mean(0)
        x = unit(np.cross(n, (0.3, 1, 0.2)))
        y = np.cross(n, x)
        a = np.arctan2((R - c) @ y, (R - c) @ x)
        R = R[np.argsort(a)]
        keep = [0]
        for i in range(1, len(R)):
            if np.linalg.norm(R[i] - R[keep[-1]]) > 1e-6:
                keep.append(i)
        R = R[keep]
        if len(R) > 2:
            out.append((R, np.array([cap(p) for p in R], float), slot, None))
    return out


def box(center, size) -> list:
    c, h = np.asarray(center, float), np.asarray(size, float) / 2
    out = []
    for ax in range(3):
        for sg in (-1, 1):
            n = np.zeros(3)
            n[ax] = sg
            u = np.roll(n, 1) * 1.0
            v = np.cross(n, u)
            pts = [c + n * h[ax] + u * (h @ np.abs(u)) * a + v * (h @ np.abs(v)) * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            out.append((np.array(pts), np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float), 0, None))
    return out


def sphere(radius, lon=44, lat=26) -> list:
    P = lambda i, j: radius * np.array([math.cos(2 * math.pi * i / lon) * math.sin(math.pi * j / lat), math.cos(math.pi * j / lat), math.sin(2 * math.pi * i / lon) * math.sin(math.pi * j / lat)])
    out = []
    for i in range(lon):
        for j in range(lat):
            ix = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if j == 0:
                ix = [ix[0], ix[2], ix[3]]
            elif j == lat - 1:
                ix = ix[:3]
            out.append((np.array([P(*q) for q in ix]), np.array([(q[0] / lon, q[1] / lat) for q in ix], float), 0, np.zeros(3)))
    return out


def volume(faces) -> float:
    return sum(float(np.dot(P[0], np.cross(P[i], P[i + 1]))) for P, *_ in faces for i in range(1, len(P) - 1)) / 6


def add_faces(part: Part, faces, shift=0.0):
    for P, Q, s, c in faces:
        part.poly(P - shift, Q, s, None if c is None else [unit(p - c) for p in P])


BODY = {"head": ((0, 4.6, 0), (1.2, 1.2, 1.2)), "torso": ((0, 3, 0), (2, 2, 1)), "left-arm": ((-1.5, 3, 0), (1, 2, 1)), "right-arm": ((1.5, 3, 0), (1, 2, 1)),
        "left-leg": ((-0.5, 1, 0), (1, 2, 1)), "right-leg": ((0.5, 1, 0), (1, 2, 1))}


def faceted(radius, count, rng) -> list:
    """A closed stone ball of flat polished planes. Always convex, so it can be cut without losing volume."""
    f = box((0, 0, 0), (radius * 2.2,) * 3)
    for i in range(count):
        h = 1 - 2 * (i + 0.5) / count
        a = i * 2.39996 + rng.uniform(-0.2, 0.2)
        n = unit([math.sqrt(1 - h * h) * math.cos(a), h + rng.uniform(-0.06, 0.06), math.sqrt(1 - h * h) * math.sin(a)])
        x = unit(np.cross(n, (0.3, 1, 0.1)))
        y = np.cross(n, x)
        f = clip(f, n, radius * rng.uniform(0.88, 1.0), 0, lambda q, x=x, y=y: (0.5 + float(q @ x) / (0.9 * radius), 0.5 + float(q @ y) / (0.9 * radius)))
    return f


def split_solid(p, seed) -> dict:
    """A solid cut in two closed halves, each half optionally broken into fitted cells. Slots: 0 outside, 1 the cut, 2 later breaks."""
    rng = stream(seed, "split", p["solid"])
    n = unit([p["normalX"], p["normalY"], p["normalZ"]])
    r = p["radius"]
    x = unit(np.cross(n, (0, 0, 1)))
    y = np.cross(n, x)
    cap = lambda q: (0.5 + float(q @ x) / (2 * r), 0.5 + float(q @ y) / (2 * r))
    if p["solid"] == "sphere":
        solids = [sphere(r)]
    elif p["solid"] == "figure":  # a hair apart, so each limb stays its own closed solid
        solids = [box(np.array(c) - (0, 3, 0), np.array(s) - 0.012) for c, s in BODY.values()]
    else:
        solids = [faceted(r, 30, rng)]
    whole = sum(volume(s) for s in solids)
    pieces = []
    for half, sg, cells in (("lower", 1, int(p["lowerCells"])), ("upper", -1, int(p["upperCells"]))):
        body = [f for f in (clip(s, n * sg, 0.0, 1, cap) for s in solids) if f]
        if cells <= 1:
            pieces.append((half, body))
            continue
        pts = []
        while len(pts) < cells:  # more, smaller cells toward the cut, where the stress is
            q = rng.uniform(-1, 1, 3) * r
            h = float(q @ n) * -sg
            if np.linalg.norm(q) < r * 0.97 and h > 0 and rng.random() < 1.15 - 0.75 * h / r:
                pts.append(q)
        for i, a in enumerate(pts):
            f = body[0]
            for j, b in enumerate(pts):
                if i != j:
                    m = b - a
                    k = np.linalg.norm(m)
                    f = clip(f, m / k, float((a + b) @ m) / (2 * k), 2, cap)
            if f and volume(f) > 1e-4 * whole:
                pieces.append((half, [f]))
    pieces.sort(key=lambda q: (q[0], -sum(volume(f) for f in q[1])))
    out, count = [], {"upper": 0, "lower": 0}
    for half, body in pieces:
        count[half] += 1
        vol = sum(volume(f) for f in body)
        pts = np.concatenate([P for f in body for P, *_ in f])
        c = (pts.min(0) + pts.max(0)) / 2
        q = Part()
        for f in body:
            add_faces(q, [(P - c, Q, s, None if k is None else k - c) for P, Q, s, k in f])
        out.append({**q.done(), "id": f"{half}-{count[half]}", "half": half, "center": [round(float(v), 5) for v in c], "volume": round(vol, 5)})
    total = sum(q["volume"] for q in out)
    return {"pieces": out, "planeNormal": [round(float(v), 6) for v in n], "wholeVolume": round(whole, 5), "pieceVolume": round(total, 5), "volumeError": round(abs(total - whole) / whole, 6)}


# --- crystals ---------------------------------------------------------------------------------------------------------
def gem_faces(height, radius, sides, rng, blunt=0.0) -> list:
    """A cut stone: pointed crown, long flat sides and a broken base. Every facet is flat and gets its own full picture."""
    jit = lambda k: 1 + rng.uniform(-k, k)
    ang = [2 * math.pi * (i + rng.uniform(-0.16, 0.16)) / sides for i in range(sides)]
    lean = rng.uniform(-0.06, 0.06, 2) * height
    rings = []
    for h, k in ((-0.5, 0.42), (-0.28, 0.95), (0.16, 1.0), (0.30, 0.66)):
        rings.append([np.array([math.cos(a) * radius * k * jit(0.09) + lean[0] * (h + 0.5), h * height * jit(0.05), math.sin(a) * radius * k * jit(0.09) + lean[1] * (h + 0.5)]) for a in ang])
    top, low = np.array([lean[0], height * (0.5 - blunt), lean[1]]), np.array([0, -0.5 * height, 0])
    tri = np.array([(0.02, 0.98), (0.98, 0.98), (0.5, 0.02)])
    out = []
    for i in range(sides):
        j = (i + 1) % sides
        out.append((np.array([rings[0][j], rings[0][i], low]), tri, 0, None))
        for a, b in zip(rings, rings[1:]):
            if (i + len(out)) % 2:
                out += [(np.array([a[i], b[i], a[j]]), tri, 0, None), (np.array([b[j], a[j], b[i]]), tri, 0, None)]
            else:
                out += [(np.array([a[j], a[i], b[j]]), tri, 0, None), (np.array([b[i], b[j], a[i]]), tri, 0, None)]
        out.append((np.array([rings[-1][j], rings[-1][i], top]), tri, 0, None))
    return [(P if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), P.mean(0) - np.array([0, P.mean(0)[1], 0]) + 1e-3 * np.array([0, P.mean(0)[1], 0])) > 0 else P[::-1], Q, s, c) for P, Q, s, c in out]


def gem(p, seed):
    q = Part((1, 1, 1))
    add_faces(q, gem_faces(p["height"], p["radius"], int(p["sides"]), stream(seed, "gem"), p["blunt"]))
    return finish({"gem": q})


def gem_cluster(p, seed):
    """A tall stone rising from a crown of smaller ones."""
    rng = stream(seed, "cluster")
    H, r = p["height"], p["radius"]
    core, base = Part((1, 1, 1)), Part((1, 1, 1))
    for P, Q, s, c in gem_faces(H, r, 7, rng):
        core.poly(P + (0, H * 0.5, 0), Q, s)
    n = int(p["count"])
    for i in range(n):
        a = 2 * math.pi * (i * 0.381966 + rng.uniform(-0.04, 0.04))
        ring = i % 3
        h = H * (0.5 - 0.11 * ring) * rng.uniform(0.75, 1.15)
        w = r * (0.34 - 0.06 * ring) * rng.uniform(0.8, 1.2)
        tilt = math.radians(18 + 21 * ring + rng.uniform(-6, 6))
        M = axis_angle((math.sin(a), 0, -math.cos(a)), -tilt)
        at = np.array([math.cos(a), 0, math.sin(a)]) * r * (0.75 + 0.32 * ring)
        for P, Q, s, c in gem_faces(h, w, int(rng.integers(5, 8)), rng):
            base.poly((P + (0, h * 0.42, 0)) @ M.T + at, Q, s)
    return finish({"core": core, "cluster": base})


def slab(p, seed):
    """A broken piece of paving or rock: flat top, rough chipped sides."""
    rng = stream(seed, "slab")
    sx, sy, sz = 1, p["thickness"], p["length"]
    f = box((0, 0, 0), (sx, sy, sz))
    for i in range(int(p["cuts"])):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / p["cuts"]
        n = unit([math.cos(a), rng.uniform(-0.55, 0.35), math.sin(a)])
        ext = abs(n[0]) * sx / 2 + abs(n[1]) * sy / 2 + abs(n[2]) * sz / 2
        f = clip(f, n, ext * rng.uniform(0.62, 0.86), 0, lambda q: (0.5 + q[0] * 0.5 + q[1] * 0.3, 0.5 + q[2] * 0.5))
    q = Part((0.5, 0.5, 0.52))
    add_faces(q, f)
    return finish({"slab": q})


# --- open shapes for splashes, dust fronts and fans ------------------------------------------------------------------
def flare(p, seed):
    """A flared open ring one unit across: U runs around it, V from the base (1) to the lip (0). The lip is uneven, so the
    outline is never a clean circle even before its art is applied."""
    rng = stream(seed, "flare")
    n, m = int(p["around"]), 8
    a = np.linspace(0, 2 * math.pi, n + 1)
    arc = math.radians(p["arcDegrees"]) / (2 * math.pi)
    a = a * arc
    k = [(int(rng.integers(2, 5)), 0.5), (int(rng.integers(5, 9)), 0.3), (int(rng.integers(10, 17)), 0.2)]
    ph = rng.uniform(0, 6.28, 3)
    lip = 1 + p["uneven"] * sum(w * np.sin(f * a / arc + q) for (f, w), q in zip(k, ph))
    P, UV = np.zeros((n + 1, m + 1, 3)), np.zeros((n + 1, m + 1, 2))
    for j in range(m + 1):
        v = j / m
        r = 0.5 * (p["base"] + (1 - p["base"]) * v ** p["curve"])
        P[:, j] = np.stack([np.cos(a) * r, v * lip * 0.5, np.sin(a) * r], 1)
        UV[:, j] = np.stack([a / (2 * math.pi) * p["tiles"], np.full(n + 1, 1 - v)], 1)
    q = Part((1, 1, 1))
    q.grid(P, UV, flip=True)
    return finish({"flare": q})


def fan(p, seed):
    """One curved blade of light or water: narrow root at the origin, wide ragged lip, bowed sideways."""
    n, m = 14, 6
    P, UV = np.zeros((n + 1, m + 1, 3)), np.zeros((n + 1, m + 1, 2))
    bow, w = p["bow"], p["width"]
    for i in range(n + 1):
        u = i / n
        c = np.array([bow * u * u, math.sin(u * 1.35) / math.sin(1.35), 0.25 * bow * math.sin(3 * u)])
        for j in range(m + 1):
            v = j / m - 0.5
            half = w * (0.10 + 0.9 * math.sin(math.pi * min(1, 0.12 + 0.78 * u)))
            P[i, j] = c + np.array([v * half * 0.35, 0, v * half]) + np.array([-0.22 * half * (4 * v * v), 0, 0])
            UV[i, j] = (u, j / m)
    q = Part((1, 1, 1))
    q.grid(P, UV)
    return finish({"fan": q})


def helix_band(p, seed):
    """A strip wound around the Y axis, one unit across and one tall: thin at both ends, uneven between, with a little body.
    U runs along it, V across it. With no height it is an open ring."""
    rng = stream(seed, "helix")
    n = max(24, int(p["turns"] * 40))
    u = np.linspace(0, 1, n + 1)
    a = 2 * math.pi * p["turns"] * u
    ph = rng.uniform(0, 6.28, 3)
    wob = 1 + p["uneven"] * (0.10 * np.sin(a * 0.7 + ph[0]) + 0.06 * np.sin(a * 1.9 + ph[1]))
    r = 0.5 * wob * (1 - p["taper"] * u)
    w = p["width"] * np.clip(np.minimum(u, 1 - u) / 0.14, 0.03, 1) ** 0.7 * (1 + 0.35 * p["uneven"] * np.sin(a * 1.3 + ph[2]))
    C = np.stack([np.cos(a) * r, (u - 0.5) * p["rise"], np.sin(a) * r], 1)
    out = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], 1)
    lean = math.radians(p["leanDegrees"])
    across = out * math.sin(lean) + np.array([0, 1, 0]) * math.cos(lean)
    nrm = np.cross(across, np.stack([-np.sin(a), np.zeros_like(a), np.cos(a)], 1))
    m = 4
    P, UV = np.zeros((n + 1, m + 1, 3)), np.zeros((n + 1, m + 1, 2))
    for j in range(m + 1):
        v = j / m - 0.5
        P[:, j] = C + across * (v * w)[:, None] + nrm * ((0.25 - v * v) * w * 0.8)[:, None]
        UV[:, j] = np.stack([u * p["tiles"], np.full(n + 1, j / m)], 1)
    q = Part((1, 1, 1))
    q.grid(P, UV)
    return finish({"band": q})


def seal_relief(p, seed):
    """Raised metalwork for a drawn seal: an interrupted band with stepped diamonds and spear points. One unit across.
    `portion` below 1 keeps only that share of the ring, starting at +X, so a seal can break into its own sections."""
    band, marks, glow = Part((1.0, 0.55, 0.10)), Part((1.0, 0.62, 0.14)), Part((1.0, 0.86, 0.42))
    n, r, w, h = int(p["marks"]), 0.5 * p["inner"], p["band"], p["relief"]

    def arc(part, r0, r1, a0, a1, y0, y1, k=10):
        a = np.linspace(a0, a1, k)
        ring = lambda rr, y: np.stack([np.cos(a) * rr, np.full(k, y), np.sin(a) * rr], 1)
        A, B, C, D = ring(r0, y0), ring(r1, y0), ring(r1, y1), ring(r0, y1)
        for x, y in ((D, C), (C, B), (A, D), (B, A)):
            for i in range(k - 1):
                part.poly([x[i], x[i + 1], y[i + 1], y[i]], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(max(1, round(n * p["portion"]))):
        a = 2 * math.pi * i / n
        s = 2 * math.pi / n
        arc(band, r, r + w, a + 0.20 * s, a + 0.80 * s, 0, h)
        arc(band, r + 1.7 * w, r + 2.1 * w, a + 0.12 * s, a + 0.88 * s, 0, h * 0.7)
        arc(glow, r + 1.15 * w, r + 1.35 * w, a + 0.26 * s, a + 0.74 * s, 0, h * 0.4)
        c, x, z = np.array([math.cos(a), 0, math.sin(a)]), np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        at = c * (r + 0.8 * w)
        big = 1.0 if i % 3 == 0 else 0.62
        for part, k, y0, y1 in ((marks, 1.9 * big, 0, h * 1.5), (band, 1.2 * big, h * 1.5, h * 2.1), (glow, 0.55 * big, h * 2.1, h * 3)):
            q = [at + x * w * k * 1.35, at + z * w * k, at - x * w * k * 1.35, at - z * w * k]
            top = [v + (0, y1, 0) for v in q]
            bot = [v + (0, y0, 0) for v in q]
            part.poly(top[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)])
            for j in range(4):
                e = (j + 1) % 4
                part.poly([bot[j], top[j], top[e], bot[e]], [(0, 1), (0, 0), (1, 0), (1, 1)])
        if i % 3 == 0:  # spear points outside the band
            tip = c * (r + 6.2 * w)
            root = c * (r + 3.0 * w)
            q = [root - z * w * 0.8, tip, root + z * w * 0.8]
            marks.poly([v + (0, h, 0) for v in q[::-1]], [(0, 1), (1, 1), (0.5, 0)])
            marks.poly(q, [(0, 1), (1, 1), (0.5, 0)])
            for j in range(3):
                e = (j + 1) % 3
                marks.poly([q[j], q[j] + (0, h, 0), q[e] + (0, h, 0), q[e]], [(0, 1), (0, 0), (1, 0), (1, 1)])
    return finish({"band": band, "marks": marks, "glow": glow})


# --- a winged sword --------------------------------------------------------------------------------------------------
def winged_sword(p, seed):
    """Point down along -Y with its tip at the origin. Guard and wings lie in the XY plane."""
    L, W, G = p["length"], p["width"], p["guard"]
    blade, edge, gold, light, gem_ = Part((0.10, 0.34, 0.95)), Part((0.16, 0.72, 1.0)), Part((1.0, 0.58, 0.10)), Part((1.0, 0.74, 0.24)), Part((0.55, 1.0, 1.0))

    def bar(part, prof, z):
        """prof: [(y, half width)], a lens cross-section with a ridge at +-z."""
        for (y0, w0), (y1, w1) in zip(prof, prof[1:]):
            for sx in (-1, 1):
                for sz in (-1, 1):
                    q = [np.array([sx * w0, y0, 0]), np.array([sx * w1, y1, 0]), np.array([0, y1, sz * z * (w1 > 0.02) + 0]), np.array([0, y0, sz * z * (w0 > 0.02) + 0])]
                    if sx * sz > 0:
                        q = q[::-1]
                    part.poly(q, [(0, 1), (1, 1), (1, 0), (0, 0)])
    bar(edge, [(0, 0.0), (0.10 * L, W * 0.62), (0.72 * L, W * 0.98), (0.80 * L, W * 1.2), (0.84 * L, W * 0.7)], W * 0.24)
    bar(blade, [(0.10 * L, 0.0), (0.18 * L, W * 0.42), (0.72 * L, W * 0.70), (0.83 * L, W * 0.5)], W * 0.36)
    y = 0.86 * L
    for sx in (-1, 1):  # three layered feathers per side, swept up at the ends
        for k, (span, rise, drop, zz) in enumerate(((1.0, 0.36, 0.12, 0.30), (0.78, 0.16, 0.20, 0.44), (0.52, 0.02, 0.26, 0.58))):
            part = light if k == 0 else gold
            n = 12
            up, lo = [], []
            for i in range(n + 1):
                u = i / n
                xx = sx * (0.10 + u * span) * G
                cy = y + rise * G * u ** 1.7 - drop * G * math.sin(math.pi * u) * 0.35
                th = G * 0.155 * (1 - u) ** 0.7 * (1 + 0.35 * math.sin(math.pi * u)) + 0.01
                up.append(np.array([xx, cy + th * 0.55, 0]))
                lo.append(np.array([xx, cy - th * (1.0 + 0.45 * (i % 3 == 1) * (1 - u)), 0]))
            for i in range(n):
                z0, z1 = zz * W * 0.5 * (1 - i / n) ** 0.5 + 0.02, zz * W * 0.5 * (1 - (i + 1) / n) ** 0.5 + 0.02
                for sz in (-1, 1):
                    m0, m1 = (up[i] + lo[i]) / 2 + (0, 0, sz * z0), (up[i + 1] + lo[i + 1]) / 2 + (0, 0, sz * z1)
                    for a, b, c, d in ((up[i], up[i + 1], m1, m0), (m0, m1, lo[i + 1], lo[i])):
                        q = [a, b, c, d]
                        if sx * sz > 0:
                            q = q[::-1]
                        part.poly(q, [(0, 0), (1, 0), (1, 1), (0, 1)])
    tube(gold, [(0, y - 0.03 * L, 0), (0, y + 0.02 * L, 0), (0, y + 0.13 * L, 0)], [W * 0.62, W * 0.34, W * 0.26], 8)
    add_faces(gem_, [(P * (1, 1, 1) + (0, y + 0.005 * L, W * 0.36), Q, s, c) for P, Q, s, c in gem_faces(W * 1.1, W * 0.34, 6, stream(seed, "sword"))])
    add_faces(light, [(P + (0, y + 0.16 * L, 0), Q, s, c) for P, Q, s, c in gem_faces(W * 1.5, W * 0.46, 6, stream(seed, "pommel"))])
    return finish({"blade": blade, "glow-edge": edge, "gold": gold, "glow-gold": light, "glow-gem": gem_}, {"tip": (0, 0, 0), "guard": (0, y, 0), "wing-left": (-G * 1.05, y + 0.3 * G, 0), "wing-right": (G * 1.05, y + 0.3 * G, 0), "pommel": (0, y + 0.18 * L, 0)})


def arch(p, seed):
    """One bay of a ruined arcade: two piers, a round arch with stepped moulding and a broken cornice."""
    rng = stream(seed, "arch")
    W, H, D = p["width"], p["height"], p["depth"]
    q = Part((0.5, 0.5, 0.5))
    pier = 0.2 * W
    add = lambda c, s: add_faces(q, box(c, s))
    spring = 0.56 * H
    for sx in (-1, 1):
        add((sx * (W - pier) / 2, spring / 2, 0), (pier, spring, D))
        add((sx * (W - pier) / 2, 0.03 * H, 0), (pier * 1.3, 0.06 * H, D * 1.3))
        add((sx * (W - pier) / 2, spring, 0), (pier * 1.35, 0.045 * H, D * 1.35))
    n, r0 = 16, (W - 2 * pier) / 2
    r1 = r0 + 0.13 * W
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        z = D / 2 * (1.0 if k % 2 else 0.94)
        c = lambda a, r, zz: np.array([math.cos(a) * r, spring + math.sin(a) * r, zz])
        A = [c(a0, r0, z), c(a0, r1, z), c(a1, r1, z), c(a1, r0, z)]
        B = [v * (1, 1, -1) for v in A]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        q.poly(A, uv)
        q.poly(B[::-1], uv)
        q.poly([A[1], B[1], B[2], A[2]], uv)
        q.poly([A[3], B[3], B[0], A[0]], uv)
    top = spring + r1
    x = -W / 2
    while x < W / 2 and p["cornice"] > 0:
        w = rng.uniform(0.12, 0.2) * W
        if rng.random() < p["cornice"]:
            h = rng.uniform(0.05, 0.12) * H
            add((min(W / 2, x + w / 2), top + h / 2 - 0.02 * H, 0), (w * 0.96, h, D * 1.12))
        x += w
    return finish({"arch": q})


# --- a sea serpent -----------------------------------------------------------------------------------------------------
def loft(part, stations, around=20, tiles=(1, 1), arc=(0, 360), flip=False):
    """Stations: (z, half width, top y, bottom y, squareness, x offset). Angles run from the right side over the top."""
    a = np.radians(np.linspace(arc[0], arc[1], around + 1))
    P = np.zeros((len(stations), around + 1, 3))
    for i, (z, w, top, bot, sq, *_ ) in enumerate(stations):
        c, h = (top + bot) / 2, (top - bot) / 2
        ca, sa = np.cos(a), np.sin(a)
        e = 2 / (2 + 2 * sq)
        P[i, :, 0] = w * np.sign(ca) * np.abs(ca) ** e
        P[i, :, 1] = c + h * np.sign(sa) * np.abs(sa) ** e
        P[i, :, 2] = z
    UV = np.stack(np.meshgrid(np.linspace(0, tiles[0], len(stations)), np.linspace(0, tiles[1], around + 1), indexing="ij"), 2)
    part.grid(P, UV, flip=flip)
    return P


def dense(keys, n):
    """Smooth stations between a few authored ones."""
    from .choreo import rail_weights
    K = np.array(keys, float)
    return [tuple(r) for r in rail_weights(np.linspace(0, 1, n), len(K)) @ K]


def blade_fin(part, root, tip, chord, thick=0.05, sweep=0.0, up=(0, 1, 0), n=9, curve=0.25, ribs=1.0):
    """A thin swept membrane from root to tip; `chord` lies along +Z."""
    root, tip = np.asarray(root, float), np.asarray(tip, float)
    ax = tip - root
    bend = np.cross(unit(ax), (0, 0, 1))
    P, UV = np.zeros((n + 1, 7, 3)), np.zeros((n + 1, 7, 2))
    for i in range(n + 1):
        u = i / n
        w = chord * (1 - u) ** 0.72 * (1 + 0.5 * u)
        c = root + ax * u + np.array([0, 0, sweep]) * u * u + bend * curve * math.sin(math.pi * u) * np.linalg.norm(ax) * 0.18
        for j in range(7):
            v = j / 6
            P[i, j] = c + np.array([0, 0, 1.0]) * w * (v - 0.12) - unit(ax) * 0.16 * w * v * math.sin(math.pi * u) * 1.2
            UV[i, j] = (u, v * ribs)
    part.grid(P, UV, both=True)


def leviathan(p, seed):
    """Head faces -Z with its neck at z = 0; the body runs back along +Z. Parts named head*, jaw* and body* bend differently."""
    k, L = p["scale"], p["length"]
    navy, ivory, cyan, pale = (0.055, 0.075, 0.24), (0.80, 0.80, 0.76), (0.10, 0.62, 0.95), (0.80, 0.84, 0.92)
    parts = {n: Part(c) for n, c in {"head-hide": navy, "head-brow": (0.09, 0.13, 0.36), "head-palate": (0.03, 0.22, 0.27), "head-throat": ivory, "head-teeth": (0.93, 0.95, 0.92), "head-horn": pale, "head-fin": cyan, "glow-head-eye": (0.35, 1.0, 0.72),
                                    "glow-head-mark": (0.2, 0.95, 0.95), "jaw-hide": ivory, "jaw-inner": (0.03, 0.24, 0.27), "jaw-teeth": (0.93, 0.95, 0.92), "body-back": navy, "body-belly": ivory, "body-fin": cyan, "glow-body-line": (0.10, 0.75, 0.95),
                                    "body-tail": (0.12, 0.72, 0.90)}.items()}
    S = lambda rows, n: [(z * k, w * k, t * k, b * k, q) for z, w, t, b, q in dense(rows, n)]
    # upper skull: a long wedge snout with a hooked tip, a step at the brow and a crest running into the neck
    up = S([(0.6, 2.05, 2.5, -1.5, .1), (-1.2, 2.25, 2.75, -0.95, .15), (-3.0, 2.15, 2.72, -0.70, .2), (-4.6, 1.72, 2.02, -0.62, .3), (-6.6, 1.32, 1.42, -0.58, .35), (-8.8, 1.02, 1.12, -0.58, .35), (-10.4, 0.72, 0.98, -0.72, .25), (-11.2, 0.10, 0.45, -0.80, 0)], 34)
    loft(parts["head-hide"], up, 26, (1.6, 1), (-14, 194), flip=True)
    parts["head-hide"].grid(*_cap_strip(up, True), flip=False)
    # a ball inside the joint, so the head can turn on the neck without opening a gap
    ball = [(2.02 * k * math.sin(a), 1.88 * k * math.cos(a) + 0.01, 2.11 * k * math.cos(a), -1.99 * k * math.cos(a), 0) for a in np.linspace(-1.45, 1.45, 15)]
    loft(parts["head-hide"], ball, 20, (0.6, 1), (-22, 202), flip=True)
    loft(parts["head-throat"], ball, 14, (0.5, 1), (200, 340), flip=True)
    pal = [(z, w * 0.93, b + 0.30 * k * math.sin(min(1, max(0, -z / (11 * k))) * math.pi) + 0.02, b - 0.02, q) for z, w, t, b, q in up[4:]]
    loft(parts["head-palate"], pal, 12, (3, 1), (200, 340), flip=True)
    # lower jaw: hinged at the back corner of the mouth
    hinge = np.array([0, -0.75, -1.4]) * k
    lo = S([(0.15, 0.95, -0.55, -1.15, .05), (-0.75, 1.72, -0.12, -1.62, .1), (-1.9, 1.86, 0.02, -1.62, .15), (-4.0, 1.55, 0.05, -1.38, .25), (-6.6, 1.16, 0.10, -1.12, .3), (-8.6, 0.86, 0.26, -0.78, .3), (-9.8, 0.10, 0.42, -0.05, 0)], 28)
    lo = [(z, w, t + hinge[1], b + hinge[1], q) for z, w, t, b, q in lo]
    loft(parts["jaw-hide"], lo, 24, (2, 1), (166, 374), flip=True)
    inn = [(z, w * 0.9, t - 0.02 * k, t - 0.42 * k * math.sin(math.pi * min(1, 0.15 + 0.8 * (-z / (10 * k)))) - 0.05, q) for z, w, t, b, q in lo[2:]]
    loft(parts["jaw-inner"], inn, 12, (3, 1), (180, 360), flip=False)
    # teeth: two offset rows, longest near the front
    def tooth(part, base, d, lean, r):
        d = np.asarray(d, float)
        tube(part, [np.array(base), np.array(base) + d * 0.5 + np.array([0, 0, lean * 0.35]), np.array(base) + d + np.array([0, 0, lean])], [r, r * 0.62, 0.012], 6)
    for stations, part, sg, off in ((up, "head-teeth", -1, 0.0), (lo, "jaw-teeth", 1, 0.5)):
        zs = np.array([s[0] for s in stations])
        for i in range(11):
            z = (-2.3 - (i + off) * 0.78) * k
            if z < zs.min() + 0.3 * k:
                continue
            j = int(np.argmin(abs(zs - z)))
            w, edge = stations[j][1], (stations[j][3] if sg < 0 else stations[j][2])
            big = 1.55 if i in (1, 7) else 1.0
            for sx in (-1, 1):
                tooth(parts[part], (sx * w * 0.90, edge + 0.12 * sg * -k, z), np.array([sx * 0.05, sg * (0.62 + 0.30 * math.sin(i * 2.1)) * big, 0]) * k, 0.22 * k, 0.16 * k * big ** 0.5)
    # brow ridge, eye, cheek marks
    for sx in (-1, 1):
        tube(parts["head-brow"], np.array([(sx * 1.5, 1.55, -5.2), (sx * 1.98, 2.15, -4.1), (sx * 2.2, 2.72, -2.6), (sx * 2.1, 3.1, -0.8)]) * k, np.array([0.08, 0.34, 0.42, 0.1]) * k, 8, squash=0.7)
        e = np.array([(sx * 1.90, 1.42, -4.05), (sx * 2.13, 1.60, -3.55), (sx * 2.26, 1.72, -3.05), (sx * 2.28, 1.66, -2.6)]) * k
        tube(parts["glow-head-eye"], e, np.array([0.03, 0.25, 0.28, 0.02]) * k, 8, squash=0.55)
        tube(parts["head-horn"], np.array([(sx * 1.55, 2.6, -1.9), (sx * 2.2, 3.9, -0.4), (sx * 2.6, 5.2, 2.0), (sx * 2.7, 5.9, 5.0), (sx * 2.6, 5.9, 7.6)]) * k, np.array([0.50, 0.44, 0.34, 0.19, 0.02]) * k, 10, (4, 1))
        tube(parts["head-horn"], np.array([(sx * 2.05, 1.9, -0.8), (sx * 3.0, 2.5, 0.8), (sx * 3.6, 2.9, 3.0), (sx * 3.8, 2.9, 4.8)]) * k, np.array([0.30, 0.25, 0.15, 0.02]) * k, 8, (3, 1))
        for i in range(5):  # swept crest behind the jaw
            a = math.radians(64 - 29 * i)
            root = np.array([sx * 1.95, 1.2 + 1.0 * math.sin(a), 0.1 + 0.22 * i]) * k
            tip = root + np.array([sx * (1.3 + 0.25 * i), 3.0 * math.sin(a) + 0.5, 3.0 - 0.18 * i]) * k * (1.15 - 0.09 * i)
            blade_fin(parts["head-fin"], root, tip, 1.25 * k, sweep=1.3 * k)
        for i in range(3):
            z = -0.4 - 0.75 * i
            tube(parts["glow-head-mark"], np.array([(sx * 2.17, -0.1 + 0.1 * i, z - 0.5), (sx * 2.34, 0.55 + 0.1 * i, z), (sx * 2.27, 1.2 + 0.05 * i, z + 0.32)]) * k, np.array([0.02, 0.10, 0.02]) * k, 5)
    # body: radius swells behind the neck, then tapers for two thirds of its length
    q = lambda d: np.interp(d / L, [0, 0.08, 0.28, 0.55, 0.80, 0.93, 1.0], [2.05, 2.25, 2.75, 2.35, 1.35, 0.62, 0.35]) * k
    zs = np.linspace(0, L, int(p["rings"]))
    back, belly = [], []
    for z in zs:
        r = q(z)
        back.append((z, r * 0.92, r * 1.04, -r * 0.96, 0))
        belly.append((z, r * (0.93 + 0.012), r * 1.04, -r * (1.0 + 0.05 * ((z / (0.8 * k)) % 1.0)), 0.05))
    loft(parts["body-back"], back, 26, (L / (8.0 * k), 1), (-22, 202), flip=True)
    loft(parts["body-belly"], belly, 14, (L / (8.0 * k), 1), (200, 340), flip=True)
    for sx in (-1, 1):
        path = np.array([(sx * q(z) * 0.955, -q(z) * 0.30 + 0.12 * q(z) * math.sin(z / (2.2 * k)), z) for z in zs])
        tube(parts["glow-body-line"], path, np.array([0.05 * q(z) for z in zs]), 4)
    n = int(p["fins"])
    for i in range(n):  # dorsal sails, tallest behind the shoulders
        d = L * (0.05 + 0.80 * i / (n - 1))
        h = (3.1 * math.sin(math.pi * min(1, 0.22 + 0.80 * i / (n - 1))) + 0.8) * k
        blade_fin(parts["body-fin"], (0, q(d) * 0.9, d), (0, q(d) + h, d + h * 0.55), 1.5 * h ** 0.62 * k ** 0.38, sweep=0.55 * h, curve=0)
    for sx in (-1, 1):
        blade_fin(parts["body-fin"], (sx * q(0.16 * L) * 0.9, -0.2 * k, 0.16 * L), (sx * 6.0 * k, -1.7 * k, 0.16 * L + 4.4 * k), 3.0 * k, sweep=2.0 * k)
    for sy in (-1, 1):  # two-lobed tail, standing in the plane the body arches in
        blade_fin(parts["body-tail"], (0, sy * 0.1 * k, L - 0.7 * k), (0, sy * 6.4 * k, L + 5.4 * k), 3.0 * k, sweep=3.0 * k, curve=0, n=14)
    for sx in (-1, 1):  # feelers trail from the snout along the body
        s = np.linspace(0, 1, 26)
        path = np.stack([sx * (0.8 + 2.6 * np.sin(s * 2.0)), 0.2 - 1.0 * s + 0.8 * np.sin(s * 5), -9.6 + 21 * s], 1) * k
        tube(parts["glow-head-mark"], path, (0.075 * (1 - s) + 0.012) * k, 5)
    return finish(parts, {"jaw": hinge, "throat": (0, -0.4 * k, -1.6 * k), "mouth": (0, -0.6 * k, -5.5 * k), "eye": (2.2 * k, 1.6 * k, -3.2 * k)})


def _cap_strip(stations, top):
    """Closes the back of the skull so it does not look hollow from behind."""
    z, w, t, b, _ = stations[0]
    a = np.linspace(-0.25, math.pi + 0.25, 13)
    ring = np.stack([w * np.cos(a), (t + b) / 2 + (t - b) / 2 * np.sin(a), np.full(13, z)], 1)
    P = np.stack([ring, ring * (0.05, 0.05, 1) + (0, (t + b) / 2 * 0.95, 0)], 0)
    return P, np.zeros((2, 13, 2))


# name: (function, {parameter: (default, low, high)}, primitive stand-in)
RECIPES = {
    "gem": (gem, {"height": (2.4, 0.1, 60), "radius": (0.6, 0.05, 20), "sides": (6, 4, 12), "blunt": (0.0, 0, 0.3)}, "Wedge"),
    "gem-cluster": (gem_cluster, {"height": (16.0, 1, 100), "radius": (3.4, 0.2, 40), "count": (20, 0, 40)}, "Wedge"),
    "broken-slab": (slab, {"thickness": (0.35, 0.05, 2), "length": (1.2, 0.2, 5), "cuts": (7, 3, 16)}, "Block"),
    "flare-ring": (flare, {"around": (64, 12, 128), "base": (0.55, 0, 1), "curve": (1.6, 0.3, 5), "uneven": (0.45, 0, 1), "tiles": (5, 1, 24), "arcDegrees": (360, 20, 360)}, "Block"),
    "fan-blade": (fan, {"bow": (0.5, -2, 2), "width": (0.7, 0.05, 3)}, "Block"),
    "seal-relief": (seal_relief, {"marks": (18, 6, 48), "portion": (1.0, 0.03, 1), "inner": (0.80, 0.2, 0.95), "band": (0.022, 0.004, 0.1), "relief": (0.010, 0.001, 0.1)}, "Block"),
    "helix-band": (helix_band, {"turns": (2.2, 0.1, 12), "rise": (1.0, 0, 4), "width": (0.12, 0.005, 1), "taper": (0.0, -0.9, 0.9), "uneven": (1.0, 0, 3), "leanDegrees": (0, -90, 90), "tiles": (1, 1, 24)}, "Block"),
    "winged-sword": (winged_sword, {"length": (11.0, 1, 80), "width": (0.72, 0.1, 10), "guard": (3.8, 0.4, 40)}, "Block"),
    "ruined-arch": (arch, {"width": (10.0, 1, 80), "height": (13.0, 1, 100), "depth": (2.2, 0.2, 20), "cornice": (0.7, 0, 1)}, "Block"),
    "leviathan": (leviathan, {"scale": (1.0, 0.1, 10), "length": (52.0, 8, 400), "rings": (120, 20, 240), "fins": (9, 3, 24)}, "Block"),
}
SOLIDS = {"solid": ("sphere", ["sphere", "figure", "gem"]), "radius": (10.0, 0.2, 400), "normalX": (0.7, -1, 1), "normalY": (-0.7, -1, 1), "normalZ": (0.0, -1, 1),
          "upperCells": (12, 1, 40), "lowerCells": (12, 1, 40)}


def write_glb(parts: dict, path, sockets: dict | None = None) -> None:
    """The smallest correct GLB: one node per part, plus empty nodes named socket-*."""
    blob, views, accs, meshes, nodes, mats = b"", [], [], [], [], []

    def push(a, target, kind, **extra):
        nonlocal blob
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
        blob += a.tobytes() + b"\0" * (-a.nbytes % 4)
        accs.append({"bufferView": len(views) - 1, "componentType": 5126 if a.dtype == np.float32 else 5125, "count": len(a), "type": kind, **extra})
        return len(accs) - 1
    for name, m in parts.items():
        V, C = np.array(m["vertices"], np.float32), np.array(m["corners"], np.float32)
        pairs, ix = np.unique(np.array(m["triangles"], int).reshape(-1, 2), axis=0, return_inverse=True)
        P, K = V[pairs[:, 0]], C[pairs[:, 1]]
        mats.append({"name": name, "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": [*m.get("color", (0.7, 0.7, 0.7)), 1], "metallicFactor": 0, "roughnessFactor": 0.6}})
        at = {"POSITION": push(P, 34962, "VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), "NORMAL": push(K[:, :3].copy(), 34962, "VEC3"), "TEXCOORD_0": push(K[:, 3:5].copy(), 34962, "VEC2")}
        meshes.append({"name": name, "primitives": [{"attributes": at, "indices": push(ix.ravel().astype(np.uint32), 34963, "SCALAR"), "material": len(mats) - 1}]})
        nodes.append({"name": name, "mesh": len(meshes) - 1, **({"translation": m["center"]} if "center" in m else {})})
    for k, v in (sockets or {}).items():
        nodes.append({"name": f"socket-{k}", "translation": v})
    doc = json.dumps({"asset": {"version": "2.0", "generator": "Flame"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": mats, "accessors": accs, "bufferViews": views,
                      "buffers": [{"byteLength": len(blob)}]}, separators=(",", ":")).encode()
    doc += b" " * (-len(doc) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(doc) + len(blob)) + struct.pack("<II", len(doc), 0x4E4F534A) + doc + struct.pack("<II", len(blob), 0x004E4942) + blob)


def source() -> str:
    """Hash of this file, so an edited builder never reuses an old mesh."""
    from pathlib import Path
    from .core import digest
    return digest(Path(__file__).read_text())
