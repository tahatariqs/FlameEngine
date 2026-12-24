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
    return finish({"core": core, "cluster": base} if n else {"core": core})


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
    if p["centred"]:  # one broken piece, turning about its own middle and one unit long
        V = np.array(band.V + marks.V + glow.V)
        mid, big = (V.min(0) + V.max(0)) / 2, (V.max(0) - V.min(0)).max()
        for q in (band, marks, glow):
            q.V = [[float(x) for x in (np.array(v) - mid) / big] for v in q.V]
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


# A sea dragon in layers: a sculpted skull, long overlapping armour leaves, sickle fins and two-tone horns.
def spread_profile(rows, n, m):
    """Smooth hull through authored cross-sections. rows: (z, [(x, y), ...]) for the right side, top centre to lip."""
    from .choreo import rail_weights
    Z = np.array([r[0] for r in rows], float)
    P = np.array([r[1] for r in rows], float)
    W = rail_weights(np.linspace(0, 1, n), len(rows))
    V = rail_weights(np.linspace(0, 1, m), P.shape[1])
    G = np.einsum("ai,bj,ijk->abk", W, V, P)
    G[:, 0, 0] = 0
    return np.concatenate([G, np.broadcast_to((W @ Z)[:, None, None], (n, m, 1))], 2)


def mirrored(G):
    """Both sides of a right-hand half, joined along the middle."""
    return np.concatenate([(G * (-1, 1, 1))[:, :0:-1], G], 1)


def leaf(part, base, along, normal, length, width, lift=0.12, ridge=0.16, curl=0.0, both=True):
    """One armour leaf: two long facets meeting at a ridge, pinned at its base and lifting toward a sharp point."""
    d, n = unit(np.asarray(along, float)), np.asarray(normal, float)
    n = unit(n - d * (n @ d))
    s = np.cross(d, n)
    flip = s[1] < 0  # the painted light edge always faces up
    s = -s if flip else s
    U = np.array([0, 0.16, 0.38, 0.62, 0.82, 1.0])
    H = np.array([0.62, 0.92, 1.0, 0.78, 0.42, 0.0]) * width / 2
    P, UV = np.zeros((6, 3, 3)), np.zeros((6, 3, 2))
    for i, (u, h) in enumerate(zip(U, H)):
        c = np.asarray(base, float) + d * length * u + n * lift * length * u * u + s * curl * length * u * u
        for j, v in enumerate((-1, 0, 1)):
            P[i, j] = c + s * h * v + n * (ridge * width * (1 - u) ** 0.6 if j == 1 else -0.03 * width)
            UV[i, j] = (0.02 + 0.96 * u, 0.5 + 0.48 * v)
    part.grid(P, UV, smooth=False, both=both, flip=not flip)


def sickle(part, root, d0, d1, length, chord, n=14, across=6, thick=0.0, back=(0, 0, 1)):
    """A curved fin: the leading edge bends from d0 to d1 and the chord runs along `back`, scooped at the trailing edge."""
    d0, d1, back = unit(np.asarray(d0, float)), unit(np.asarray(d1, float)), np.asarray(back, float)
    P, UV, c = np.zeros((n + 1, across + 1, 3)), np.zeros((n + 1, across + 1, 2)), np.asarray(root, float).copy()
    for i in range(n + 1):
        u = i / n
        d = unit(d0 * (1 - u) ** 1.2 + d1 * u ** 0.8)
        if i:
            c = c + d * length / n
        side = unit(back - d * (back @ d) + 1e-6)
        w = chord * (0.62 + 0.75 * u) * (1 - u) ** 0.8
        for j in range(across + 1):
            v = j / across
            P[i, j] = c + side * w * v - d * 0.20 * chord * v * v * (1 - u)
            UV[i, j] = (u, v)
    part.grid(P, UV, both=True)


def horn(top, low, path, radius, around=10):
    """A tapering horn in two pieces, so the upper and lower halves can be painted differently."""
    P = np.asarray(path, float)
    from .choreo import rail_weights
    W = rail_weights(np.linspace(0, 1, 22), len(P))
    Q, r = W @ P, np.maximum(W @ np.asarray(radius, float), 0.004)
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    X = np.cross(T, (0, 1, 0))
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    Y = np.cross(X, T)
    for part, a0, a1 in ((top, -0.12, math.pi + 0.12), (low, math.pi + 0.12, 2 * math.pi - 0.12)):
        a = np.linspace(a0, a1, around)
        k = 1 - 0.14 * np.abs(np.sin(1.5 * a))  # soft three-sided section
        G = Q[:, None] + r[:, None, None] * (k * np.cos(a))[None, :, None] * X[:, None] * 0.8 + r[:, None, None] * (k * np.sin(a))[None, :, None] * Y[:, None]
        UV = np.stack(np.meshgrid(np.linspace(0, 1, 22), np.linspace(0, 1, around), indexing="ij"), 2)
        part.grid(G, UV)


def leviathan(p, seed):
    """Head faces -Z with its neck at z = 0; the body runs back along +Z. Parts named head*, jaw* and body* bend differently."""
    k, L = p["scale"], p["length"]
    navy, indigo, ivory, cyan = (0.045, 0.060, 0.20), (0.16, 0.19, 0.46), (0.74, 0.90, 1.0), (0.12, 0.72, 0.95)
    names = {"head-hide": navy, "head-plate": indigo, "head-palate": (0.06, 0.62, 0.66), "head-throat": ivory, "head-teeth": (0.95, 0.95, 0.92), "head-horn": (0.78, 0.92, 1.0), "head-horn-top": (0.25, 0.27, 0.38), "head-fin": cyan,
             "glow-head-eye": (0.30, 1.0, 0.90), "head-pupil": (0.01, 0.02, 0.05), "glow-head-mark": (0.25, 1.0, 0.95), "jaw-hide": ivory, "jaw-inner": (0.05, 0.55, 0.60), "jaw-tongue": (0.10, 0.70, 0.72), "jaw-teeth": (0.95, 0.95, 0.92), "jaw-plate": indigo,
             "body-back": navy, "body-plate": indigo, "body-belly": ivory, "body-fin": cyan, "glow-body-line": (0.12, 0.85, 1.0), "body-tail": cyan}
    parts = {n: Part(c) for n, c in names.items()}
    rng = np.random.default_rng(seed + 77)
    K = lambda *a: np.array(a, float) * k
    # --- skull: top centre, crest, brow, cheek, lip
    skull = [(1.4, [(0, 1.95), (0.9, 1.85), (1.75, 1.10), (1.95, -0.2), (1.55, -1.35)]), (-0.6, [(0, 2.50), (1.0, 2.42), (2.05, 1.45), (2.30, 0.10), (1.95, -1.25)]), (-2.6, [(0, 2.85), (1.05, 2.82), (2.28, 1.95), (2.35, 0.55), (2.05, -0.95)]),
             (-4.3, [(0, 2.55), (0.95, 2.62), (2.18, 2.02), (1.92, 0.78), (1.90, -0.62)]), (-5.9, [(0, 1.92), (0.72, 1.95), (1.52, 1.38), (1.58, 0.52), (1.62, -0.42)]), (-7.8, [(0, 1.42), (0.48, 1.36), (0.98, 0.88), (1.20, 0.24), (1.22, -0.42)]),
             (-9.9, [(0, 1.22), (0.40, 1.20), (0.76, 0.74), (0.84, 0.10), (0.78, -0.62)]), (-11.8, [(0, 0.66), (0.24, 0.58), (0.44, 0.20), (0.44, -0.35), (0.32, -1.05)]), (-13.0, [(0, -0.45), (0.06, -0.50), (0.10, -0.75), (0.10, -1.10), (0.04, -1.75)])]
    n, m = 34, 13
    G = spread_profile(skull, n, m) * k
    UV = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 2 * m - 1), indexing="ij"), 2)
    parts["head-hide"].grid(mirrored(G), UV, flip=False)

    def on(z, s, sx=1, out=0.0):
        """A point on the skull and its outward direction, at depth z (units) and place s from crown (0) to lip (1)."""
        zz = G[:, 0, 2] / k
        a = float(np.interp(-z, -zz, np.arange(n)))
        i, j = min(int(a), n - 2), min(int(s * (m - 1)), m - 2)
        f, g = a - i, s * (m - 1) - j
        q = lambda x, y: G[min(x, n - 1), min(y, m - 1)]
        P = (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g
        N = unit(np.cross(q(i + 1, j) - q(i, j), q(i, j + 1) - q(i, j)) + 1e-9)
        N = N if N @ np.array([P[0], P[1] - 0.4 * k, 0]) > 0 else -N
        return (P + N * out * k) * (sx, 1, 1), N * (sx, 1, 1)
    # roof of the mouth, arched and open toward the throat
    lip = spread_profile(skull, 46, 5)[4:, -1] * k
    a = np.linspace(0, math.pi, 13)
    up = 0.95 * k * np.clip(np.linspace(1.25, 0.15, len(lip)), 0.15, 1.1)
    R = np.stack([np.stack([-lip[i, 0] * 0.96 * np.cos(a), lip[i, 1] + 0.06 * k + up[i] * np.sin(a) ** 0.8, np.full(13, lip[i, 2])], 1) for i in range(len(lip))])
    parts["head-palate"].grid(R, np.stack(np.meshgrid(np.linspace(0, 1, len(lip)), np.linspace(0, 1, 13), indexing="ij"), 2), both=True)
    # a ball inside the joint, so the head can turn on the neck without opening a gap
    ball = [(2.0 * k * math.sin(q), 1.86 * k * math.cos(q) + 0.01, 1.95 * k * math.cos(q), -1.95 * k * math.cos(q), 0) for q in np.linspace(-1.45, 1.45, 15)]
    loft(parts["head-hide"], ball, 20, (0.1, 0.1), (-22, 202), flip=True)
    loft(parts["head-throat"], ball, 14, (0.5, 1), (200, 340), flip=True)
    # --- lower jaw: rim, side, keel, bottom centre; hinged at the back corner of the mouth
    hinge = K(0, -0.95, -1.2)
    low = [(0.6, [(1.55, -0.95), (1.75, -1.5), (1.05, -2.25), (0, -2.35)]), (-0.8, [(1.80, -0.80), (1.98, -1.65), (1.20, -2.60), (0, -2.70)]), (-2.6, [(1.78, -0.62), (1.90, -1.55), (1.10, -2.40), (0, -2.52)]), (-4.8, [(1.48, -0.62), (1.55, -1.40), (0.88, -2.02), (0, -2.15)]),
           (-7.0, [(1.14, -0.66), (1.20, -1.32), (0.66, -1.80), (0, -1.92)]), (-9.0, [(0.86, -0.62), (0.90, -1.20), (0.50, -1.66), (0, -1.80)]), (-10.6, [(0.50, -0.42), (0.52, -0.92), (0.28, -1.32), (0, -1.42)]), (-11.9, [(0.05, 0.02), (0.07, -0.30), (0.03, -0.60), (0, -0.66)])]
    J = spread_profile([(z, q[::-1]) for z, q in low], 40, 13) * k
    parts["jaw-hide"].grid(mirrored(J), np.stack(np.meshgrid(np.linspace(0, 5, 40), np.linspace(0, 1, 25), indexing="ij"), 2), flip=True)
    rim = J[:, -1]
    F = np.stack([np.stack([-rim[i, 0] * 0.95 * np.cos(a), rim[i, 1] - 0.05 * k - 0.62 * k * np.sin(a) ** 0.7 * min(1, rim[i, 0] / k), np.full(13, rim[i, 2])], 1) for i in range(3, len(rim))])
    parts["jaw-inner"].grid(F, np.stack(np.meshgrid(np.linspace(0, 1, len(F)), np.linspace(0, 1, 13), indexing="ij"), 2), both=True)
    for part, a0, a1 in (("head-palate", 0.15, -0.50), ("jaw-inner", 0.86, -0.12)):  # the wall at the back of the mouth: half belongs to each jaw, so it opens with them
        W = np.zeros((7, 15, 3))
        for i, q in enumerate(np.linspace(a0, a1, 7)):
            for j, b in enumerate(np.linspace(0, math.pi, 15)):
                reach = (4.3 - 2.9 * math.sin(b) ** 0.8) * (1 - 0.30 * abs(q) ** 1.5)
                W[i, j] = hinge + np.array([1.50 * math.cos(b), math.sin(q) * reach, -math.cos(q) * reach]) * k
        parts[part].grid(W, np.stack(np.meshgrid(np.linspace(0.8, 1, 7), np.linspace(0, 1, 15), indexing="ij"), 2), both=True)
    s = np.linspace(0, 1, 16)
    tube(parts["jaw-tongue"], np.stack([0 * s, -1.15 + 0.35 * np.sin(s * 3.0) + 0.25 * s, -1.5 - 6.6 * s], 1) * k, (0.62 * (1 - s) ** 0.6 + 0.03) * k, 8, squash=1.35)
    # teeth: curved, uneven, with a long pair in front and a longer pair before the cheek

    def tooth(part, at, down, length, r, lean):
        q = np.linspace(0, 1, 6)
        path = np.asarray(at) + np.outer(q, np.array([0, down, 0]) * length) + np.outer(q ** 2, np.array([0, 0, lean]) * length)
        tube(part, path, r * (1 - q) ** 0.75 + 0.004 * k, 6)
    for i in range(15):
        z = -3.0 - 0.60 * i
        big = {4: 2.9, 12: 2.0, 13: 1.5}.get(i, 0.62 + 0.42 * ((i * 7) % 5) / 4)
        for sx in (-1, 1):
            q, _ = on(z, 1.0, sx)
            tooth(parts["head-teeth"], q * (0.93, 1, 1) + K(0, 0.12, 0), -1, 0.98 * big * k, 0.21 * k * big ** 0.55, 0.34)
    zz = rim[:, 2] / k
    for i in range(14):
        z = -2.7 - 0.60 * i
        big = {12: 2.3, 11: 1.4, 6: 1.5}.get(i, 0.62 + 0.40 * ((i * 5) % 4) / 3)
        x, y = np.interp(-z, -zz, rim[:, 0]), np.interp(-z, -zz, rim[:, 1])
        for sx in (-1, 1):
            tooth(parts["jaw-teeth"], (sx * x * 0.92, y - 0.1 * k, z * k), 1, 0.92 * big * k, 0.20 * k * big ** 0.55, 0.26)
    P = parts["head-plate"]
    for sx in (-1, 1):
        # eye: a bulging almond with a slit, tucked under a heavy brow
        c, N = on(-4.35, 0.60, sx, 0.10)
        f = unit(np.array([0, 0.10, -1.0]) - N * (np.array([0, 0.10, -1.0]) @ N))
        h = np.cross(f, N) * (1 if np.cross(f, N)[1] > 0 else -1)
        t = np.linspace(-1, 1, 15)
        E = np.zeros((15, 7, 3))
        for i, q in enumerate(t):
            hi, lo = 0.36 * (1 - abs(q) ** 1.7), -0.21 * (1 - abs(q) ** 1.5)
            for j in range(7):
                v = j / 6
                y = lo + (hi - lo) * v
                E[i, j] = c + (f * (q * 1.22) + h * (y + 0.30 * -q) + N * 0.16 * (1 - q * q) * math.sin(math.pi * v)) * k
        parts["glow-head-eye"].grid(E, np.stack(np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 7), indexing="ij"), 2), both=True)
        D = np.stack([np.stack([c + (f * (0.10 + w * 0.095 * math.sin(math.pi * v) ** 0.7) + h * (-0.24 + 0.58 * v) + N * 0.22) * k for w in (-1, 0, 1)]) for v in np.linspace(0, 1, 9)])
        parts["head-pupil"].grid(D, np.zeros((9, 3, 2)), both=True)
        # brow and lids
        for z, s_, ln, wd, aim, lift in ((-7.0, .36, 5.6, 1.0, (0, .24, 1), .0),):
            q, nn = on(z, s_, sx, 0.06)
            leaf(P, q + nn * 0.10 * k, np.array(aim) * (1, 1, 1) + nn * 0.05, nn, ln * k, wd * k, lift + 0.05, 0.28)
        # crown and cheek: long blades sweeping back past the neck, in two rows
        for i, (z, s_, ln, wd, out) in enumerate(((-2.9, .14, 5.8, 1.9, .16), (-2.6, .34, 6.8, 2.1, .22), (-1.1, .50, 6.6, 2.0, .24), (-0.8, .66, 6.6, 2.0, .24), (-0.8, .82, 6.0, 1.9, .22), (-0.9, .97, 5.0, 1.6, .16),
                                                  (-0.6, .24, 6.8, 1.9, .30), (-0.2, .42, 7.6, 2.0, .36), (0.1, .58, 7.6, 2.0, .36), (0.2, .74, 7.0, 1.9, .32), (0.2, .90, 6.0, 1.7, .26))):
            q, nn = on(z, s_, sx, 0.05 if i < 6 else 0.0)
            leaf(P, q, np.array([0, 0.10 - 0.42 * s_, 1.0]) + nn * out, nn, ln * k * (0.94 + 0.12 * rng.random()), wd * k, 0.08, 0.2, curl=0.05 * (rng.random() - 0.5))
        for z, s_, ln in ((-9.6, .72, 6.4), (-5.2, .86, 5.2)):  # a long line of armour above the lip
            q, nn = on(z, s_, sx, 0.05)
            leaf(P, q, (0, 0.03, 1.0), nn, ln * k, 0.62 * k, 0.02, 0.10)
        # three cheek cuts, following the skull
        for i in range(3):
            pts = [on(-3.45 + 0.74 * i + 0.95 * math.sin(1.9 * u), 0.50 + 0.44 * u, sx, 0.12)[0] for u in np.linspace(0, 1, 12)]
            w = np.sin(np.linspace(0.03, math.pi * 0.98, 12)) ** 1.1 * 0.150 * k
            g = np.gradient(np.array(pts), axis=0)
            nn = on(-3.0 + 0.80 * i, 0.68, sx)[1]
            sd = np.cross(g, nn)
            sd /= np.linalg.norm(sd, axis=1, keepdims=True)
            parts["glow-head-mark"].grid(np.stack([np.array(pts) - sd * w[:, None], np.array(pts) + nn * 0.05 * k, np.array(pts) + sd * w[:, None]], 1), np.zeros((12, 3, 2)), both=True)
        horn(parts["head-horn-top"], parts["head-horn"], [K(sx * 1.35, 2.0, -2.2), K(sx * 1.75, 3.8, 1.0), K(sx * 2.3, 6.3, 5.0), K(sx * 2.7, 8.1, 8.6), K(sx * 2.8, 8.2, 11.6), K(sx * 2.7, 6.6, 14.4)], [0.95 * k, 1.08 * k, 0.98 * k, 0.78 * k, 0.46 * k, 0.0])
        for i in range(5):  # feather fins fanned behind the cheek
            q = math.radians(66 - 27 * i)
            root = np.array([sx * (1.35 + 0.25 * math.cos(q)), 0.5 + 1.5 * math.sin(q), 0.2 + 0.25 * i]) * k
            sickle(parts["head-fin"], root, (sx * 0.42, math.sin(q) * 1.15 + 0.15, 0.55), (sx * 0.20, math.sin(q) * 0.25 - 0.30, 1.0), (10.6 - 0.8 * i) * k, (3.6 - 0.2 * i) * k, back=(0, -0.75, 0.55))
        for z, y, ln in ((-0.6, -1.5, 3.2), (-0.2, -2.1, 3.0), (-1.4, -2.3, 2.6)):  # hooks at the angle of the jaw
            leaf(parts["jaw-plate"], K(sx * 1.72, y, z), (sx * 0.16, -0.10, 1), (sx, -0.35, 0), ln * k, 0.95 * k, 0.08, 0.2)
    # --- body
    q = lambda d: np.interp(np.asarray(d) / L, [0, 0.07, 0.26, 0.52, 0.78, 0.92, 1.0], [2.05, 2.30, 2.85, 2.45, 1.45, 0.66, 0.34]) * k
    zs = np.linspace(-0.6 * k, L, int(p["rings"]))
    loft(parts["body-back"], [(z, q(z) * 0.93, q(z) * 1.0, -q(z) * 0.95, 0) for z in zs], 24, (L / (8.0 * k), 1), (-30, 210), flip=True)
    step, z, i = 2.1 * k, 0.2 * k, 0
    while z < L - 1.0 * k:  # broad belly plates, each lapping over the next
        r0, r1 = q(z), q(z + step)
        rows = [(z, r0 * 0.90, r0 * 0.9, -r0 * 0.99, 0.06), (z + step * 0.35, r0 * 0.94, r0 * 0.9, -r0 * 1.03, 0.06), (z + step * 1.02, r1 * 0.985, r1 * 0.9, -r1 * 1.10, 0.06), (z + step * 1.05, r1 * 0.90, r1 * 0.9, -r1 * 0.98, 0.06)]
        a0 = len(parts["body-belly"].C)
        loft(parts["body-belly"], rows, 14, (1, 1), (190, 350), flip=True)
        for c in parts["body-belly"].C[a0:]:
            c[3] += i  # one picture per plate; u still runs along the body
        z, i = z + step, i + 1
    span = z / i  # studs per picture, so light inside can find its place
    rows, d, i = [(15, 1.0), (43, 1.05), (71, 1.05), (100, 1.0)], 0.4 * k, 0
    while d < L * 0.985:
        r = float(q(d))
        g = r / (2.45 * k)
        for j, (deg, size) in enumerate(rows):
            dd = d + (0.5 * 2.35 * k * g if j % 2 else 0)
            for sx in (-1, 1):
                an = math.radians(deg + 3 * (rng.random() - 0.5))
                rr = float(q(dd))
                nn = np.array([sx * math.sin(an), math.cos(an), 0])
                dn = np.array([sx * math.cos(an), -math.sin(an), 0])
                leaf(parts["body-plate"], nn * rr * (0.93, 1.0, 1) * 0.985 + np.array([0, 0, dd]), np.array([0, 0, 1.0]) + dn * (0.10 + 0.20 * deg / 100), nn, 5.9 * k * g * size * (0.93 + 0.14 * rng.random()), 2.05 * k * g, 0.10, 0.20, both=False)
        d += 2.35 * k * max(0.45, g)
    for sx in (-1, 1):  # a broken line of light beside the crest
        d, side = 0.5 * k, 1
        while d < L * 0.97:
            ln = k * (0.9 + 1.1 * rng.random()) * float(q(d)) / (2.4 * k)
            r0, r1 = float(q(d)), float(q(d + ln))
            a0, a1 = math.radians(9 + 9 * (side > 0) + 4 * rng.random()), math.radians(9 + 9 * (side < 0) + 4 * rng.random())
            pt = lambda an, r, dz: np.array([sx * math.sin(an) * r * 0.95, math.cos(an) * r, dz])
            A, B = pt(a0, r0 * 1.20, d), pt(a1, r1 * 1.20, d + ln)
            w = 0.11 * k * (0.4 + 1.0 * rng.random()) * r0 / (2.4 * k)
            tube(parts["glow-body-line"], [A, A * 0.55 + B * 0.45 + (0, 0.02 * k, 0), B], [w * 0.4, w, w * 0.25], 4)
            d += ln * (0.86 if rng.random() < 0.8 else 1.5)
            side = -side
    n = int(p["fins"])
    for i in range(n):  # crest fins: tallest behind the shoulders, small again at the hips
        u = i / (n - 1)
        d = L * (0.045 + 0.82 * u)
        h = (4.6 * math.sin(math.pi * min(1, 0.20 + 0.78 * u)) ** 0.8 + 1.2) * k * (1.0 if i % 2 == 0 else 0.68)
        sickle(parts["body-fin"], (0, float(q(d)) * 0.85, d), (0, 1, 0.65), (0, 0.10, 1), h * 1.5, h * 0.52, back=(0, -0.55, 0.85))
    for sx in (-1, 1):
        sickle(parts["body-fin"], (sx * float(q(0.17 * L)) * 0.85, -0.3 * k, 0.17 * L), (sx, -0.25, 0.8), (sx * 0.25, -0.45, 1), 10.5 * k, 3.4 * k, back=(0, -0.3, 1))
    for sy in (-1, 1):  # two long lobes, standing in the plane the body arches in
        sickle(parts["body-tail"], (0, sy * 0.12 * k, L - 0.8 * k), (0, sy * 0.95, 0.85), (0, sy * 0.72, 0.55), 11.5 * k, 3.2 * k, n=20, back=(0, -sy * 0.35, 1))
        sickle(parts["body-tail"], (0, sy * 0.10 * k, L - 0.4 * k), (0, sy * 0.40, 1), (0, sy * 0.55, 1), 5.4 * k, 1.8 * k, back=(0, -sy * 0.8, 0.5))
    out = finish(parts, {"jaw": hinge, "throat": K(0, -0.4, -1.6), "mouth": K(0, -0.7, -5.5), "eye": K(2.2, 1.6, -4.3)})
    out["parts"]["body-belly"]["pictureLength"] = round(span, 4)
    return out


# name: (function, {parameter: (default, low, high)}, primitive stand-in)
def disk_band(p, seed):
    """A wide flat ribbon bent into a ring: the bright disk that crosses in front of a black hole, a ring of a planet, a halo you can stand in.
    U runs around it, V from the inner edge (0) to the outer (1). It rolls up and down a little so it never looks machined."""
    rng = stream(seed, "disk")
    n, m = int(p["around"]), 8
    a = np.linspace(0, 2 * math.pi, n + 1)
    ph = rng.uniform(0, 6.28, 4)
    P, UV = np.zeros((n + 1, m + 1, 3)), np.zeros((n + 1, m + 1, 2))
    for j in range(m + 1):
        v = j / m
        r = 0.5 * (p["inner"] + (1 - p["inner"]) * v) * (1 + p["uneven"] * (0.6 * np.sin(2 * a + ph[0]) + 0.4 * np.sin(5 * a + ph[1])) * v)
        y = 0.5 * p["wave"] * (np.sin(2 * a + ph[2] + 1.2 * v) * 0.6 + np.sin(3 * a + ph[3] - 0.8 * v) * 0.4) * (0.35 + v) + 0.5 * p["cup"] * v * v
        P[:, j] = np.stack([np.cos(a) * r, y, np.sin(a) * r], 1)
        UV[:, j] = np.stack([a / (2 * math.pi) * p["tiles"], np.full(n + 1, v)], 1)
    q = Part((1, 1, 1))
    q.grid(P, UV, flip=True)
    return finish({"disk": q})


def dome(p, seed):
    """The inside of a sky: a hemisphere (or more) seen from within, one unit across. An effect that brings its own dome looks the same on every map."""
    n, m, low = 64, 24, math.radians(p["below"])
    P, UV = np.zeros((n + 1, m + 1, 3)), np.zeros((n + 1, m + 1, 2))
    for i in range(n + 1):
        for j in range(m + 1):
            a, e = 2 * math.pi * i / n, -low + (math.pi / 2 + low) * j / m
            P[i, j] = 0.5 * np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)])
            UV[i, j] = (i / n * p["tiles"], 1 - j / m)
    q = Part((1, 1, 1))
    q.grid(P, UV)
    q.T = [t[::-1] if np.dot(np.cross(np.subtract(q.V[t[1]], q.V[t[0]]), np.subtract(q.V[t[2]], q.V[t[0]])), q.V[t[0]]) > 0 else t for t in q.T]
    q.C = [[*(-unit(np.array(v) + 1e-9)).tolist(), *c[3:]] for v, c in zip(q.V, q.C)]
    return finish({"dome": q})


def boulder_faces(size, planes, rng):
    """One chunky stone with a few big faces and many small chips, like a sculpted game rock."""
    f = [(P / 1.0, Q, s, c) for P, Q, s, c in faceted(1.0, int(planes), rng)]
    for _ in range(int(planes) // 2):
        n = unit(rng.normal(size=3))
        ext = max(float((P @ n).max()) for P, *_ in f)
        f = clip(f, n, ext * rng.uniform(0.80, 0.94), 0, lambda q: (0.5 + q[0] * 0.4 + q[1] * 0.2, 0.5 + q[2] * 0.4))
    return [(P * 0.5 * np.asarray(size, float), Q, s, c) for P, Q, s, c in f]


def boulder(p, seed):
    rng = stream(seed, "boulder")
    q = Part((0.45, 0.46, 0.5))
    add_faces(q, boulder_faces((1.0, p["tall"], rng.uniform(0.75, 1.0)), p["planes"], rng))
    return finish({"boulder": q})


def spire(p, seed):
    """A broken stone tooth that stands on the ground: root at y = 0, one unit tall. Punch a ring of them up out of a crater."""
    rng = stream(seed, "spire")
    q = Part((0.42, 0.42, 0.46))
    k = int(p["shards"])
    for i in range(k):
        h = 1.0 if i == 0 else rng.uniform(0.35, 0.72)
        w = p["width"] * (1.0 if i == 0 else rng.uniform(0.45, 0.8))
        a, lean = rng.uniform(0, 6.28), 0.0 if i == 0 else rng.uniform(0.10, 0.34)
        n = int(rng.integers(5, 7))
        rings = []
        for y, r in ((-0.12, 1.10), (0.18, 1.0), (0.52, 0.72), (0.80, 0.40)):
            rings.append([np.array([math.cos(2 * math.pi * j / n + 0.3) * w * r * rng.uniform(0.75, 1.15), y * h * rng.uniform(0.94, 1.06), math.sin(2 * math.pi * j / n + 0.3) * w * r * rng.uniform(0.75, 1.15)]) for j in range(n)])
        tip = np.array([rng.uniform(-0.3, 0.3) * w, h, rng.uniform(-0.3, 0.3) * w])
        at = np.zeros(3) if i == 0 else np.array([math.cos(a), 0, math.sin(a)]) * w * 1.1
        T = lambda v: v + at + np.array([math.cos(a), 0, math.sin(a)]) * lean * v[1]
        tri = np.array([(0.02, 0.98), (0.98, 0.98), (0.5, 0.02)])
        for j in range(n):
            l = (j + 1) % n
            for lo, hi in zip(rings, rings[1:]):
                for f in ((lo[l], lo[j], hi[j]), (lo[l], hi[j], hi[l])):
                    f = [T(v) for v in f]
                    q.poly(f if np.dot(np.cross(f[1] - f[0], f[2] - f[0]), (f[0] + f[1] + f[2]) / 3 - at - (0, h * 0.4, 0)) > 0 else f[::-1], tri)
            f = [T(rings[-1][l]), T(rings[-1][j]), T(tip)]
            q.poly(f if np.dot(np.cross(f[1] - f[0], f[2] - f[0]), (f[0] + f[1] + f[2]) / 3 - at - (0, h * 0.5, 0)) > 0 else f[::-1], tri)
    return finish({"spire": q})


def cliff_ring(p, seed):
    """A far wall of heaped boulders and teeth around the stage, one unit across: something solid for the light to hit behind the effect."""
    rng = stream(seed, "cliff")
    q = Part((0.40, 0.42, 0.50))
    n = int(p["count"])
    arc = math.radians(p["arcDegrees"])
    for i in range(n):
        a = -math.pi / 2 + arc * ((i + rng.uniform(-0.3, 0.3)) / n - 0.5)
        r = 0.5 * rng.uniform(0.86, 1.06)
        w = arc * 0.5 / n * rng.uniform(1.6, 3.6)
        h = p["height"] * rng.uniform(0.35, 1.0) * (1.25 if i % 5 == 0 else 1)
        M = axis_angle((0, 1, 0), rng.uniform(0, 6.28)) @ axis_angle((1, 0, 0), rng.uniform(-0.35, 0.35))
        for P, Q, s, _ in boulder_faces((w, h * 1.6, w * 0.9), 18, rng):
            q.poly(P @ M.T + (math.cos(a) * r, h * 0.28, math.sin(a) * r), Q, s)
    return finish({"cliff": q})


def crag(p, seed):
    """A big torn-out rock: several stones grown into one, with sheared faces and chips. For the largest pieces, which people look at."""
    rng = stream(seed, "crag")
    q = Part((0.42, 0.42, 0.47))
    add_faces(q, boulder_faces((0.86, 0.86 * p["tall"], 0.74), 22, rng))
    for i in range(int(p["lumps"])):
        a, e = 2.39996 * i + rng.uniform(-0.4, 0.4), rng.uniform(-0.8, 0.8)
        k = rng.uniform(0.22, 0.52)
        M = axis_angle(unit(rng.normal(size=3)), rng.uniform(0, 6.28))
        at = np.array([math.cos(a) * math.cos(e) * 0.36, math.sin(e) * 0.36 * p["tall"], math.sin(a) * math.cos(e) * 0.32])
        for P, Q, s, _ in boulder_faces((k, k * rng.uniform(0.5, 1.3), k * 0.8), 12, rng):
            q.poly(P @ M.T + at, Q, s)
    return finish({"crag": q})


def pit_layer(p, seed):
    """One step of a hole in the ground: a ledge of broken stone and the ragged wall under it. The opening is one unit across and the
    ledge lies at y = 0, so a deep hole is a stack of these, each smaller and lower, each with its own stone."""
    rng = stream(seed, "pit")
    q = Part((0.40, 0.39, 0.42))
    n = int(p["points"])
    a = (np.arange(n) + rng.uniform(-0.32, 0.32, n)) * 2 * math.pi / n
    big = sum(rng.uniform(0.3, 1) * np.sin(k * a + rng.uniform(0, 6.28)) for k in (2, 3, 5)) / 3
    rim = 0.5 * (1 + p["jag"] * (big + rng.uniform(-0.75, 0.75, n)))
    flat = p["drop"] * 0.10
    ring = lambda r, y: np.stack([np.cos(a) * r, np.broadcast_to(y, (n,)), np.sin(a) * r], 1)
    j = lambda k: 1 + rng.uniform(-k, k, n)
    rows = [ring(0.5 * p["ledge"] * j(0.05), rng.uniform(-flat, 0, n)), ring(rim * (1 + (p["ledge"] - 1) * 0.45) * j(0.03), rng.uniform(-flat * 0.4, flat, n)), ring(rim, rng.uniform(-flat, flat * 0.6, n)),
            ring(rim * (1 - p["slope"] * 0.25) * j(0.035), -p["drop"] * (0.34 + rng.uniform(-0.12, 0.12, n))), ring(rim * (1 - p["slope"] * 0.55) * j(0.045), -p["drop"] * (0.68 + rng.uniform(-0.12, 0.12, n))), ring(rim * (1 - p["slope"]) * j(0.03), -p["drop"] * 1.12)]
    tri = np.array([(0.02, 0.98), (0.98, 0.98), (0.5, 0.02)])
    for i, (A, B) in enumerate(zip(rows, rows[1:])):
        for k in range(n):
            l = (k + 1) % n
            for f in (((A[k], A[l], B[k]), (A[l], B[l], B[k])) if (k + i) % 2 else ((A[k], A[l], B[l]), (A[k], B[l], B[k]))):
                m = np.cross(f[1] - f[0], f[2] - f[0])
                c = (f[0] + f[1] + f[2]) / 3
                q.poly(f if m @ np.array([-c[0], 0.35, -c[2]]) > 0 else f[::-1], tri, 0)
    for k in range(int(p["rubble"])):  # loose stones sitting on the ledge and half out over the edge
        t = rng.uniform(0, 2 * math.pi)
        r = 0.5 * rng.uniform(0.97, 1 + (p["ledge"] - 1) * 0.6)
        w = rng.uniform(0.025, 0.085)
        M = axis_angle(unit(rng.normal(size=3)), rng.uniform(0, 6.28))
        for P, Q, s, _ in boulder_faces((w, w * rng.uniform(0.5, 1), w * 0.8), 8, rng):
            q.poly(P @ M.T + (math.cos(t) * r, w * 0.2, math.sin(t) * r), Q, s)
    return finish({"pit": q})


def slab_ring(p, seed):
    """A ring of broken floor plates thrown up at an angle, one unit across: the lip of a crater, or one step of a shock wave that lifts the ground."""
    rng = stream(seed, "slab-ring")
    q = Part((0.44, 0.44, 0.48))
    n = int(p["count"])
    for i in range(n):
        t = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
        w = math.pi / n * rng.uniform(0.7, 1.35) * p["wide"]
        h = p["height"] * rng.uniform(0.45, 1.25)
        thick = min(w, h) * rng.uniform(0.18, 0.34)
        f = box((0, h * 0.40, 0), (w, h, thick))
        for k in range(6):  # chip the corners so no plate is a clean box
            b = 2 * math.pi * (k + rng.uniform(-0.35, 0.35)) / 6
            m = unit([math.cos(b), math.sin(b), rng.uniform(-0.35, 0.35)])
            f = clip(f, m, float(m @ (0, h * 0.40, 0)) + (abs(m[0]) * w / 2 + abs(m[1]) * h / 2) * rng.uniform(0.66, 0.95), 0, lambda v: (0.5 + v[0] * 3, 0.5 + v[1] * 3))
        M = axis_angle((0, 1, 0), -t + math.pi / 2 + rng.uniform(-0.35, 0.35)) @ axis_angle((1, 0, 0), math.radians(p["leanDegrees"] + rng.uniform(-16, 16))) @ axis_angle((0, 0, 1), rng.uniform(-0.30, 0.30))
        r = 0.5 * rng.uniform(0.95, 1.10)
        for P, Q, s, _ in f:
            q.poly(P @ M.T + (math.cos(t) * r, 0, math.sin(t) * r), Q, s)
        for _ in range(int(p["chips"])):
            z = w * rng.uniform(0.12, 0.34)
            u, v = t + rng.uniform(-1, 1) * math.pi / n, 0.5 * rng.uniform(0.92, 1.30)
            for P, Q, s, _ in boulder_faces((z, z * 0.7, z), 7, rng):
                q.poly(P + (math.cos(u) * v, z * 0.2, math.sin(u) * v), Q, s)
    return finish({"slabs": q})


RECIPES = {
    "crag": (crag, {"lumps": (7, 0, 16), "tall": (0.9, 0.3, 3)}, "Block"),
    "pit-layer": (pit_layer, {"ledge": (1.45, 1.02, 4), "drop": (0.16, 0.01, 2), "slope": (0.12, -0.2, 0.8), "jag": (0.10, 0, 0.4), "points": (44, 8, 120), "rubble": (26, 0, 80)}, "Block"),
    "slab-ring": (slab_ring, {"count": (22, 4, 60), "height": (0.13, 0.01, 1), "wide": (1.5, 0.3, 4), "leanDegrees": (32, -80, 80), "chips": (3, 0, 8)}, "Block"),
    "disk-band": (disk_band, {"inner": (0.36, 0.02, 0.98), "wave": (0.05, 0, 1), "uneven": (0.05, 0, 0.5), "cup": (0.0, -1, 1), "tiles": (3, 1, 24), "around": (96, 12, 160)}, "Block"),
    "dome": (dome, {"below": (8.0, 0, 90), "tiles": (2, 1, 12)}, "Ball"),
    "boulder": (boulder, {"planes": (16, 6, 60), "tall": (0.85, 0.2, 4)}, "Block"),
    "spire": (spire, {"width": (0.20, 0.02, 1), "shards": (4, 1, 12)}, "Wedge"),
    "cliff-ring": (cliff_ring, {"count": (34, 3, 90), "height": (0.16, 0.01, 1), "arcDegrees": (300, 20, 360)}, "Block"),
    "gem": (gem, {"height": (2.4, 0.1, 60), "radius": (0.6, 0.05, 20), "sides": (6, 4, 12), "blunt": (0.0, 0, 0.3)}, "Wedge"),
    "gem-cluster": (gem_cluster, {"height": (16.0, 1, 100), "radius": (3.4, 0.05, 40), "count": (20, 0, 40)}, "Wedge"),
    "broken-slab": (slab, {"thickness": (0.35, 0.05, 2), "length": (1.2, 0.2, 5), "cuts": (7, 3, 16)}, "Block"),
    "flare-ring": (flare, {"around": (64, 12, 128), "base": (0.55, 0, 1), "curve": (1.6, 0.3, 5), "uneven": (0.45, 0, 1), "tiles": (5, 1, 24), "arcDegrees": (360, 20, 360)}, "Block"),
    "fan-blade": (fan, {"bow": (0.5, -2, 2), "width": (0.7, 0.05, 3)}, "Block"),
    "seal-relief": (seal_relief, {"marks": (18, 6, 48), "portion": (1.0, 0.03, 1), "inner": (0.80, 0.2, 0.95), "band": (0.022, 0.004, 0.1), "relief": (0.010, 0.001, 0.1), "centred": (0, 0, 1)}, "Block"),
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
