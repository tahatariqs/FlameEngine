"""Model your own shapes with a few lines of Python. The result is saved as an ordinary GLB in the project, one part per name.

    m = Model()
    m.color("#2A2F45").tube([(0, 0, 0), (0, 3, 0.4), (0.6, 5, 1)], [0.6, 0.5, 0.05])
    with m.place((2, 0, 0), turn=(0, 30, 0), scale=1.5):
        m.part("glow").gem(height=3, radius=0.6)      # parts whose name starts with "glow" shine
    s.sculpt("staff", m)

Studs, Y up, the front faces -Z. Every solid has flat, readable facets unless `smooth` is set. 20,000 triangles per part.
"""
from __future__ import annotations

import math
from contextlib import contextmanager

import numpy as np

from . import forms
from .rng import stream
from .xform import axis_angle, euler_yxz, unit


def _rgb(c):
    return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] if isinstance(c, str) else list(c)


class _Placed:
    """Collects faces of the current part through the current placement."""

    def __init__(self, model):
        self.m = model

    def poly(self, pts, uvs, slot=0, normals=None):
        r, p, k = self.m._at[-1]
        P = np.asarray(pts, float) * k @ r.T + p
        N = None if normals is None else [unit(r @ (np.asarray(n) / np.where(np.abs(k) < 1e-9, 1e-9, k))) for n in normals]
        self.m._part().poly(P, uvs, slot, N)

    grid = forms.Part.grid


class Model:
    """A mesh built from shapes, one call after another; `s.sculpt("name", m)` saves it and gives an asset to use anywhere.
    m = Model(); m.part("blade", "#8899FF"); m.lathe(...); m.part("glow-edge", "#FFE0A0"); m.spike(...)
    Up is +Y, forward is -Z, sizes are studs. Every part keeps its own colour; the texture of the layer lies over all of them."""

    def __init__(self, seed: int = 1):
        self.parts: dict[str, forms.Part] = {}
        self.sockets: dict[str, list] = {}
        self._name, self._color, self._at, self.rng = "body", [0.7, 0.7, 0.72], [(np.eye(3), np.zeros(3), np.ones(3))], stream(seed, "sculpt")
        self._sink = _Placed(self)

    def _part(self) -> forms.Part:
        if self._name not in self.parts:
            self.parts[self._name] = forms.Part(self._color)
        return self.parts[self._name]

    # -- where the next shapes go --------------------------------------------------------------------------------------
    def part(self, name: str, color=None) -> "Model":
        """Following shapes join this part. Each part can have its own colour; one that starts with 'glow' shines."""
        self._name = name
        if color is not None:
            self._color = _rgb(color)
        return self

    def color(self, color) -> "Model":
        """The colour of the part being built, "#RRGGBB" or three numbers 0..1."""
        self._color = _rgb(color)
        if self._name in self.parts:
            self.parts[self._name].color = self._color
        return self

    @contextmanager
    def place(self, at=(0, 0, 0), turn=(0, 0, 0), scale=1.0):
        r, p, k = self._at[-1]
        q = r @ euler_yxz(turn)
        self._at.append((q, p + r @ (np.asarray(at, float) * k), k * np.broadcast_to(np.asarray(scale, float), (3,))))
        try:
            yield self
        finally:
            self._at.pop()

    def around(self, count: int, radius: float = 0.0, start: float = 0.0, jitter: float = 0.0):
        """`for i in m.around(8, 3): m.spike(...)` repeats shapes in a ring, each turned to face outward (its -Z)."""
        for i in range(count):
            a = math.radians(start) + 2 * math.pi * (i + (self.rng.uniform(-jitter, jitter) if jitter else 0)) / count
            with self.place((-math.sin(a) * radius, 0, -math.cos(a) * radius), (0, math.degrees(a), 0)):
                yield i

    def socket(self, name: str, at) -> "Model":
        self.sockets[name] = [float(x) for x in at]
        return self

    # -- shapes ----------------------------------------------------------------------------------------------------------
    def sheet(self, points, uv=None, both=True, smooth=True) -> "Model":
        """Any surface: a (rows, columns, 3) array of points."""
        P = np.asarray(points, float)
        if uv is None:
            uv = np.stack(np.meshgrid(np.linspace(0, 1, P.shape[0]), np.linspace(0, 1, P.shape[1]), indexing="ij"), 2)
        self._sink.grid(P, uv, smooth=smooth, both=both)
        return self

    def tube(self, path, radius, around=10, squash=1.0, smooth_path=0) -> "Model":
        """A pipe, horn, tail, root or handle: a radius for every point, or one for all. `smooth_path` = how many rings are laid along the smooth curve
        through the points (12 or more for something seen close)."""
        P, r = np.asarray(path, float), np.broadcast_to(np.asarray(radius, float), (len(path),))
        if smooth_path:
            from .choreo import rail_weights
            W = rail_weights(np.linspace(0, 1, smooth_path), len(P))
            P, r = W @ P, np.maximum(W @ r, 1e-3)
        forms.tube(self._sink, P, r, around, squash=squash, up=self._steady(P))
        return self

    @staticmethod
    def _steady(P):
        """The side a tube's rings are lined up by. Straight up is the habit; a tube that itself runs up and down would then turn over from ring to ring and pinch, so it takes the axis it runs along least."""
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        X = np.cross(T, (0.0, 1.0, 0.0))
        flat = np.linalg.norm(X, axis=1) < 1e-4
        X[flat] = np.cross(T[flat], (1, 0, 0.1))
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        if len(X) < 2 or (X[1:] * X[:-1]).sum(1).min() > 0.2:
            return (0.0, 1.0, 0.0)
        return tuple(np.eye(3)[int(np.argmin(np.abs(T).max(axis=0)))])

    def revolve(self, profile, around=32, smooth=True, arc=360.0) -> "Model":
        """Spin an outline [(radius, y), ...] round the Y axis: bowls, bells, rings, shields, crowns, columns."""
        a = np.linspace(0, math.radians(arc), around + 1)
        Q = np.array([[(math.cos(t) * r, y, math.sin(t) * r) for r, y in profile] for t in a])
        self._sink.grid(Q, np.stack(np.meshgrid(np.linspace(0, 1, around + 1), np.linspace(1, 0, len(profile)), indexing="ij"), 2), smooth=smooth, both=False, flip=False)
        return self

    def _solid(self, faces, at=(0, 0, 0)):
        for P, Q, s, c in faces:
            self._sink.poly(P + np.asarray(at, float), Q, s)
        return self

    def box(self, size=(1, 1, 1), at=(0, 0, 0)) -> "Model":
        return self._solid(forms.box(at, size))

    def rock(self, size=(1, 1, 1), at=(0, 0, 0), planes=16) -> "Model":
        return self._solid(forms.boulder_faces(np.broadcast_to(np.asarray(size, float), (3,)), planes, self.rng), at)

    def gem(self, height=2.0, radius=0.5, sides=6, at=(0, 0, 0), blunt=0.0) -> "Model":
        """A cut stone standing on its root."""
        return self._solid(forms.gem_faces(height, radius, sides, self.rng, blunt), np.asarray(at, float) + (0, height * 0.42, 0))

    def spike(self, base=(0, 0, 0), tip=(0, 2, 0), radius=0.3, sides=5, bend=(0, 0, 0)) -> "Model":
        """A sharp faceted thorn, tooth, claw or ray from base to tip, optionally bent sideways in the middle."""
        a, b = np.asarray(base, float), np.asarray(tip, float)
        d = unit(b - a)
        x = unit(np.cross(d, (0.31, 0.2, 0.93) if abs(d[2]) < 0.9 else (1, 0.1, 0)))
        y = np.cross(x, d)
        rings = [[a + (b - a) * u + np.asarray(bend, float) * math.sin(math.pi * u) + (x * math.cos(2 * math.pi * i / sides) + y * math.sin(2 * math.pi * i / sides)) * radius * k for i in range(sides)] for u, k in ((0, 1), (0.35, 0.78), (0.7, 0.42))]
        tri = np.array([(0, 1), (1, 1), (0.5, 0)], float)
        for i in range(sides):
            j = (i + 1) % sides
            for lo, hi in zip(rings, rings[1:]):
                self._sink.poly([lo[i], lo[j], hi[j], hi[i]], [(0, 1), (1, 1), (1, 0), (0, 0)])
            self._sink.poly([rings[-1][i], rings[-1][j], b], tri)
            self._sink.poly([rings[0][j], rings[0][i], a], tri)
        return self

    def plate(self, outline, thickness=0.2, bevel=0.0, at=(0, 0, 0)) -> "Model":
        """Cut a flat shape out of a sheet: outline [(x, y), ...] counter-clockwise, front face toward -Z... swords, runes, wings, shields."""
        O = np.asarray(outline, float)
        c, t = O.mean(0), thickness / 2
        I = c + (O - c) * (1 - bevel) if bevel else O
        lo, hi = O.min(0), O.max(0)
        uv = lambda q: (q - lo) / np.maximum(hi - lo, 1e-9) * (1, -1) + (0, 1)
        o = np.asarray(at, float)
        n = len(O)
        for i in range(n):
            j = (i + 1) % n
            for sg in (-1, 1):
                f = [(*c, sg * t), (*I[i], sg * t), (*I[j], sg * t)]
                q = [uv(c), uv(I[i]), uv(I[j])]
                self._sink.poly([np.array(v) + o for v in (f if sg > 0 else f[::-1])], q if sg > 0 else q[::-1])
            if bevel:
                for sg in (-1, 1):
                    f = [(*O[i], 0.0), (*O[j], 0.0), (*I[j], sg * t), (*I[i], sg * t)]
                    self._sink.poly([np.array(v) + o for v in (f if sg > 0 else f[::-1])], [(0, 1), (1, 1), (1, 0), (0, 0)])
            else:
                f = [(*O[i], -t), (*O[j], -t), (*O[j], t), (*O[i], t)]
                self._sink.poly([np.array(v) + o for v in f], [(0, 1), (1, 1), (1, 0), (0, 0)])
        return self

    def feather(self, root, along, up, length=2.0, width=0.5, curl=0.2) -> "Model":
        """One long scale, leaf, petal or feather with a ridge down the middle."""
        forms.leaf(self._sink, root, along, up, length, width, curl=curl)
        return self

    def fin(self, root, start, end, length=3.0, chord=1.0) -> "Model":
        """A curved sickle: wings, fins, crests, flames. It leaves the root toward `start` and bends round to `end`."""
        forms.sickle(self._sink, root, start, end, length, chord)
        return self

    # -- finishing ---------------------------------------------------------------------------------------------------------
    def rough(self, amount: float, scale: float = 1.0) -> "Model":
        """Push every corner of the current part about, so it looks broken instead of modelled."""
        q = self._part()
        key = {}
        for i, v in enumerate(q.V):
            k = tuple(round(c, 4) for c in v)
            key.setdefault(k, self.rng.normal(size=3) * amount)
            q.V[i] = [c + d for c, d in zip(v, key[k])]
        for a, b, c in q.T:
            n = unit(np.cross(np.subtract(q.V[b], q.V[a]), np.subtract(q.V[c], q.V[a])) + 1e-12)
            for i in (a, b, c):
                q.C[i][:3] = [float(x) for x in n]
        return self

    def finish(self) -> dict:
        return forms.finish({k: p for k, p in self.parts.items() if p.T}, self.sockets)


__all__ = ["Model", "axis_angle", "unit"]
