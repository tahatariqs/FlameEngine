"""Shapes made of points, for `s.swarm`: what thousands of glowing flecks can gather into.

    from flame import points
    s.swarm("cast", 6, (0, 8, -30), [
        (0.0, "burst"),
        (0.8, points.dragon(length=44), {"seconds": 1.4, "bundle": 0.8, "coil": 9}),
        (3.6, points.words("FLAME", 14), {"seconds": 0.9})])

A shape is an array of places (n, 3) in studs, or one of the specs below. Anything you can write as an array works, so make your own:
a face, a flower, a map, a crowd. Every function takes the number of flecks last and leaves it to the swarm when you leave it out.
"""
from __future__ import annotations

import math

import numpy as np

from .choreo import BODY, PACK, pack
from .xform import unit


class Shape:
    """A recipe for a shape: `make(n, rng)` gives {"kind", "P", ...}. Shapes can be put side by side with `+`, moved with `.at(x, y, z)`,
    turned with `.turned(x, y, z)` degrees and sized with `.scaled(k)`."""

    def __init__(self, make, share=1.0):
        self.make, self.share = make, share

    def __add__(self, other):
        a, b = self, _shape(other)

        def both(n, rng):
            k = max(1, min(n - 1, round(n * a.share / (a.share + b.share))))
            x, y = a.make(k, rng), b.make(n - k, rng)
            if x["kind"] != "points" or y["kind"] != "points":
                raise ValueError("Only plain shapes can be put side by side: give a body, a dragon or a stream a swarm of its own.")
            return {**x, "P": np.concatenate([x["P"], y["P"]])}
        return Shape(both, a.share + b.share)

    def _with(self, f):
        def make(n, rng):
            q = self.make(n, rng)
            if q["kind"] != "points":
                raise ValueError("This shape follows something, so it is placed by what it follows.")
            return {**q, "P": f(q["P"])}
        return Shape(make, self.share)

    def at(self, x=0.0, y=0.0, z=0.0):
        return self._with(lambda P: P + np.array([x, y, z], float))

    def turned(self, x=0.0, y=0.0, z=0.0):
        from .xform import euler_yxz
        r = euler_yxz((x, y, z))
        return self._with(lambda P: P @ r.T)

    def scaled(self, k):
        return self._with(lambda P: P * np.asarray(k, float))

    def weight(self, share: float):
        """How large a part of the flecks this one gets when shapes are put side by side."""
        return Shape(self.make, share)

    def spinning(self, degrees_per_second: float, axis=(0, 1, 0)):
        return Shape(lambda n, rng: {**self.make(n, rng), "spin": degrees_per_second, "axis": list(axis)}, self.share)


def _points(f) -> Shape:
    return Shape(lambda n, rng: {"kind": "points", "P": np.asarray(f(n, rng), float)})


def _shape(q) -> Shape:
    if isinstance(q, Shape):
        return q
    if isinstance(q, str):
        name, _, rest = q.partition(":")
        if name == "words":
            return words(rest)
        if name == "body":
            return body(rest or "caster")
        if name in NAMED:
            return NAMED[name]()
        raise ValueError(f"There is no swarm shape '{q}'. There is: {', '.join(NAMED)}, words:TEXT, body:NAME, or an array of places.")
    if hasattr(q, "finish"):
        return solid(q)
    A = np.asarray(q, float)
    return _points(lambda n, rng: A[rng.integers(0, len(A), n)] if n > len(A) else A[rng.permutation(len(A))[:n]])


def _ball(n, rng):
    d = rng.normal(size=(n, 3))
    return d / np.linalg.norm(d, axis=1, keepdims=True)


# --- simple ones ------------------------------------------------------------------------------------------------------
def ball(radius=6.0) -> Shape:
    """A full ball, denser in its middle."""
    return _points(lambda n, r: _ball(n, r) * (radius * r.random((n, 1)) ** 0.45))


def shell(radius=6.0) -> Shape:
    return _points(lambda n, r: _ball(n, r) * radius * r.normal(1, 0.015, (n, 1)))


def ring(radius=9.0, thick=0.35) -> Shape:
    """A ring lying flat. Stand it up with `.turned(90)`."""
    def f(n, r):
        a, b = r.random(n) * 2 * math.pi, np.abs(r.normal(0, 1, n)) * thick
        c = r.random(n) * 2 * math.pi
        return np.stack([np.cos(a) * (radius + b * np.cos(c)), b * np.sin(c), np.sin(a) * (radius + b * np.cos(c))], 1)
    return _points(f)


def galaxy(radius=14.0, arms=3, turns=1.1, thick=0.8) -> Shape:
    """A flat spiral with bright arms and a full heart: make it turn with `.spinning(60)`."""
    def f(n, r):
        q = r.random(n) ** 0.7
        a = np.floor(r.random(n) * arms) / arms * 2 * math.pi + q * turns * 2 * math.pi + r.normal(0, 0.16 + 0.25 * (1 - q), n)
        return np.stack([np.cos(a) * q * radius, r.normal(0, thick, n) * (1.1 - q) ** 1.5, np.sin(a) * q * radius], 1)
    return _points(f)


def helix(radius=5.0, height=24.0, turns=3.0, ropes=2, thick=0.35) -> Shape:
    def f(n, r):
        u = r.random(n)
        a = np.floor(r.random(n) * ropes) / ropes * 2 * math.pi + u * turns * 2 * math.pi
        return np.stack([np.cos(a) * radius, u * height, np.sin(a) * radius], 1) + r.normal(0, thick, (n, 3))
    return _points(f)


def funnel(height=30.0, foot=1.5, mouth=12.0, bands=7) -> Shape:
    """A whirlwind: spin it."""
    def f(n, r):
        u = r.random(n) ** 0.8
        a = r.random(n) * 2 * math.pi
        u = np.clip(np.round(u * bands + 0.5 * a / math.pi) / bands * 0.7 + u * 0.3, 0, 1)
        w = foot + (mouth - foot) * u ** 1.6
        return np.stack([np.cos(a) * w, u * height, np.sin(a) * w], 1) + r.normal(0, 0.2, (n, 3))
    return _points(f)


def curve(points, thick=0.3) -> Shape:
    """Along a smooth line through a few places: a lightning bolt, a whip, a drawn sign."""
    from .choreo import rail_weights
    P = np.asarray(points, float)

    def f(n, r):
        fine = rail_weights(np.linspace(0, 1, 400), len(P)) @ P if len(P) > 2 else np.linspace(0, 1, 400)[:, None] * (P[1] - P[0]) + P[0]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
        u = r.random(n) * s[-1]
        return np.stack([np.interp(u, s, fine[:, k]) for k in range(3)], 1) + r.normal(0, thick, (n, 3))
    return _points(f)


def lines(pairs, thick=0.12) -> Shape:
    """Straight strokes: [(a, b), ...]. What a drawing made of light is made of."""
    A, B = (np.array([p[k] for p in pairs], float) for k in (0, 1))
    far = np.linalg.norm(B - A, axis=1)

    def f(n, r):
        i = r.choice(len(A), n, p=far / far.sum())
        return A[i] + (B[i] - A[i]) * r.random((n, 1)) + r.normal(0, thick, (n, 3))
    return _points(f)


# --- pictures, words and solids ---------------------------------------------------------------------------------------
def picture(image, height=16.0, depth=0.6, edges=0.5) -> Shape:
    """The bright places of a picture (a path, a PIL image or an array 0..1), standing up and facing the viewer. `edges` = how much of it goes to
    the outlines, which is what makes a shape readable from far away."""
    from PIL import Image
    if isinstance(image, np.ndarray):
        a = image.astype(float)
    else:
        q = image if isinstance(image, Image.Image) else Image.open(image)
        a = np.asarray(q.convert("RGBA").resize((max(8, round(256 * q.width / q.height)), 256)), float) / 255
        a = a[..., :3].max(2) * a[..., 3]
    gy, gx = np.gradient(a)
    e = np.hypot(gx, gy)
    w = (1 - edges) * a / max(a.sum(), 1e-9) + edges * e / max(e.sum(), 1e-9)

    def f(n, r):
        i = r.choice(a.size, n, p=(w / w.sum()).reshape(-1))
        y, x = np.divmod(i, a.shape[1])
        k = height / a.shape[0]
        return np.stack([(x + r.random(n) - a.shape[1] / 2) * k, (a.shape[0] / 2 - y - r.random(n)) * k, r.normal(0, depth, n)], 1)
    return _points(f)


def words(text: str, height=10.0) -> Shape:
    """Letters made of light: the name of the move."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(200)
    x0, y0, x1, y1 = font.getbbox(text)
    im = Image.new("L", (x1 - x0 + 24, y1 - y0 + 24))
    ImageDraw.Draw(im).text((12 - x0, 12 - y0), text, 255, font, stroke_width=3)
    return picture(np.asarray(im, float) / 255, height, 0.25, 0.7)


def _triangles(model) -> np.ndarray:
    parts = model.finish()["parts"] if hasattr(model, "finish") else model
    out = []
    for m in parts.values() if isinstance(parts, dict) else parts:
        V, T = np.asarray(m.V if hasattr(m, "V") else m["positions"], float).reshape(-1, 3), np.asarray(m.T if hasattr(m, "T") else m["indices"], int).reshape(-1, 3)
        out.append(V[T])
    return np.concatenate(out)


def solid(model, size=None, edges=0.6) -> Shape:
    """The skin of a sculpted `Model` (or of a list of triangles (n, 3, 3)), with most flecks on its sharp edges: a sword, a gate, a mask, a hand
    drawn in light. `size` = how tall it becomes."""
    tri = np.asarray(model, float) if isinstance(model, np.ndarray) else _triangles(model)
    if size:
        lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
        tri = (tri - (lo + hi) / 2) * (size / max(hi[1] - lo[1], 1e-6))

    def f(n, r):
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        area = np.linalg.norm(cross, axis=1)
        N = cross / np.maximum(area, 1e-12)[:, None]
        V = np.round(tri.reshape(-1, 3), 4)
        _, ids = np.unique(V, axis=0, return_inverse=True)
        ids, seen = ids.reshape(-1, 3), {}
        for t, row in enumerate(ids):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                seen.setdefault((min(row[a], row[b]), max(row[a], row[b])), []).append((t, a, b))
        sharp = [v[0] for v in seen.values() if len(v) == 1 or N[v[0][0]] @ N[v[1][0]] < 0.86]
        k = round(n * edges) if sharp else 0
        i = r.choice(len(tri), n - k, p=area / area.sum())
        u, v = r.random((2, n - k, 1))
        over = u + v > 1
        u, v = np.where(over, 1 - u, u), np.where(over, 1 - v, v)
        P = tri[i, 0] + (tri[i, 1] - tri[i, 0]) * u + (tri[i, 2] - tri[i, 0]) * v
        if k:
            A, B = np.array([tri[t, a] for t, a, _ in sharp]), np.array([tri[t, b] for t, _, b in sharp])
            far = np.linalg.norm(B - A, axis=1)
            j = r.choice(len(A), k, p=far / far.sum())
            P = np.concatenate([P, A[j] + (B[j] - A[j]) * r.random((k, 1))])
        return P
    return _points(f)


def sword(length=16.0) -> Shape:
    """A curved single-edged blade drawn in light, point up."""
    h = length
    edge = lambda k, w: [(w + 0.055 * h * math.sin(u * 1.5) * u, h * (0.24 + 0.76 * u), 0) for u in np.linspace(0, k, 24)]
    e = np.array(edge(1, 0.03 * h)), np.array(edge(0.94, -0.012 * h))
    blade = [(a, b) for q in e for a, b in zip(q, q[1:])] + [(e[0][-1], e[1][-1])]
    grip = [((x * h, 0, 0), (x * h, 0.22 * h, 0)) for x in (-0.012, 0.02)] + [((-0.012 * h, y * h, 0), (0.02 * h, (y + 0.02) * h, 0)) for y in np.linspace(0.01, 0.19, 8)]
    a = np.linspace(0, 2 * math.pi, 17)
    guard = [((math.cos(x) * 0.06 * h, 0.23 * h, math.sin(x) * 0.045 * h), (math.cos(y) * 0.06 * h, 0.23 * h, math.sin(y) * 0.045 * h)) for x, y in zip(a, a[1:])]
    return lines(blade + grip + guard, 0.004 * h) + _points(lambda n, r: (lambda i, q: e[0][np.minimum(i, len(e[1]) - 1)] * q + e[1][np.minimum(i, len(e[1]) - 1)] * (1 - q))(r.integers(0, 24, n), r.random((n, 1)))).weight(0.35)


def wings(span=26.0, feathers=11) -> Shape:
    """Two spread wings of light, feather by feather. Put them on somebody's back."""
    out = []
    for side in (-1, 1):
        for row, (k, q) in enumerate(((1.0, 1.0), (0.62, 0.7), (0.36, 0.42))):
            for i in range(feathers):
                u = i / (feathers - 1)
                root = np.array([side * span * 0.5 * (0.06 + 0.40 * u * q), span * (0.02 + 0.17 * math.sin(u * 2.2)), 0.02 * span * row])
                a = math.radians(-78 + 100 * u)
                tip = root + np.array([side * math.cos(a), math.sin(a), 0.12 * (1 - u)]) * span * k * (0.20 + 0.22 * u)
                side_v = np.array([-(tip - root)[1], (tip - root)[0], 0]) * 0.09
                out += [(root, (root + tip) / 2 + side_v), ((root + tip) / 2 + side_v, tip), (root, tip), (tip, (root + tip) / 2 - side_v)]
        arm = [np.array([side * span * 0.5 * (0.02 + 0.46 * u), span * (0.03 + 0.17 * math.sin(u * 2.2)), 0]) for u in np.linspace(0, 1, 9)]
        out += [(a, b) for a, b in zip(arm, arm[1:])] * 2
    return lines(out, 0.0035 * span)


def eye(width=16.0) -> Shape:
    """A great open eye that faces the viewer: lids, iris, slit."""
    def f(n, r):
        kind, a, q = r.random(n), r.random(n) * 2 * math.pi, r.random(n)
        x = r.random(n) * 2 - 1
        lid = np.stack([x, np.sign(r.random(n) - 0.5) * 0.46 * (1 - x * x) ** 0.8, 0.12 * (1 - x * x)], 1)
        iris = np.stack([np.cos(a) * 0.36, np.sin(a) * 0.36, np.full(n, 0.2)], 1)
        rays = np.stack([np.cos(a) * (0.14 + 0.21 * q), np.sin(a) * (0.14 + 0.21 * q), np.full(n, 0.2)], 1)
        y = q * 2 - 1
        slit = np.stack([0.055 * (1 - y * y) * (2 * r.random(n) - 1), y * 0.30, np.full(n, 0.24)], 1)
        P = np.where((kind < 0.42)[:, None], lid, np.where((kind < 0.6)[:, None], iris, np.where((kind < 0.86)[:, None], rays, slit)))
        return (P + r.normal(0, 0.006, (n, 3))) * width / 2
    return _points(f)


def lotus(radius=9.0, petals=8) -> Shape:
    """A flower that opens flat on the ground: three rings of petals."""
    def f(n, r):
        ring_ = np.minimum(2, np.floor(r.random(n) ** 0.7 * 3))
        k = np.array([0.42, 0.72, 1.0])[ring_.astype(int)]
        i = np.floor(r.random(n) * petals)
        a = (i + 0.5 * (ring_ % 2)) / petals * 2 * math.pi
        u = r.random(n)
        w = 0.36 * np.sin(math.pi * u ** 0.75) * np.where(r.random(n) < 0.7, np.sign(r.random(n) - 0.5), 2 * r.random(n) - 1)
        rr = k * (0.12 + 0.88 * u)
        x, z = rr * np.cos(a) - w * k * np.sin(a), rr * np.sin(a) + w * k * np.cos(a)
        return np.stack([x, (0.55 - 0.45 * k) * u ** 1.7 + 0.04, z], 1) * radius + r.normal(0, 0.008 * radius, (n, 3))
    return _points(f)


# --- things that follow something -------------------------------------------------------------------------------------
def body(who="caster", edges=0.55, thick=0.06) -> Shape:
    """Somebody made of light: the flecks sit on every part of a character and move with it. `who` is the name of a place that is a character: a
    `victim`, or "caster". For a teleport, a death, a summoned warrior, a clone."""
    from .motion import SIZES

    def make(n, r):
        size = np.array([SIZES[j] for j in BODY], float)
        area = 2 * (size[:, 0] * size[:, 1] + size[:, 1] * size[:, 2] + size[:, 0] * size[:, 2])
        J = r.choice(len(BODY), n, p=area / area.sum())
        P = r.random((n, 3)) - 0.5
        ax, far = r.integers(0, 3, n), np.where(r.random(n) < 0.5, -0.5, 0.5)
        P[np.arange(n), ax] = far
        m = r.random(n) < edges
        P[np.arange(n)[m], (ax[m] + 1 + r.integers(0, 2, m.sum())) % 3] = np.where(r.random(m.sum()) < 0.5, -0.5, 0.5)
        P += r.normal(0, thick, (n, 3)) / size[J] * 0.6 + np.sign(P) * thick / size[J]
        return {"kind": "body", "P": P, "J": J, "binding": who}
    return Shape(make)


def stream(path, width=1.2, tail=1.0) -> Shape:
    """A river of light that keeps running along a path: a rope in the air, blood drawn out of somebody, a soul. Drive it with `travel`."""
    def make(n, r):
        a, q = r.random(n) * 2 * math.pi, np.abs(r.normal(0, 0.5, n)) * width
        L = float(np.sum(np.linalg.norm(np.diff(np.asarray(path, float), axis=0), axis=1))) * 1.15
        return {"kind": "along", "P": np.stack([r.random(n) * L * tail, np.cos(a) * q, np.sin(a) * q], 1), "path": [list(map(float, p)) for p in path], "length": round(L * tail, 3), "wrap": tail >= 1}
    return Shape(make)


def dragon(path=None, length=44.0, fat=1.0, sway=1.6) -> Shape:
    """A dragon of light that swims along a path: scaled body, spines on its back, legs, horns, open jaws and whiskers. Carry it with `travel`
    (studs its head has come along the path). Without a path it hangs in the air in a coil that faces the viewer."""
    if path is None:
        a = np.linspace(-0.4, 2.6, 13) * math.pi
        path = np.stack([np.cos(a) * length * 0.17 * (1 - 0.05 * a), length * (0.05 + 0.045 * (a + 1.3)), np.sin(a) * length * 0.13], 1)
        path = np.concatenate([path, path[-1:] + [[0.02 * length, 0.10 * length, 0.14 * length]]])
    L, R = length, 0.026 * length * fat

    def make(n, r):
        kind, rows = r.random(n), []
        thick = lambda u: R * np.clip(np.minimum(0.62 + 3.2 * u, 1.12 - 1.04 * u ** 1.5), 0.05, None)  # neck, chest, a long thin tail
        # scales: little arches in staggered rows, so the body reads as scales and not as a tube of dust
        k = int((kind < 0.50).sum())
        u = 0.07 + 0.93 * r.random(k) ** 0.9
        row = np.floor(u * L / (R * 0.55))
        col = np.floor(r.random(k) * 9)
        arc = r.random(k) * 2 - 1
        ang = (col + 0.5 * (row % 2) + 0.46 * arc) / 9 * 2 * math.pi
        d = (row + 0.9 * (1 - arc * arc)) * R * 0.55
        w = thick(np.clip(d / L, 0, 1))
        rows.append(np.stack([d, np.cos(ang) * w, np.sin(ang) * w], 1))
        # spines along the back
        k = int(((kind >= 0.50) & (kind < 0.64)).sum())
        i, q = np.floor(r.random(k) * 34), r.random(k)
        u = 0.06 + 0.90 * (i + 0.5) / 34
        h = R * (1.5 - 0.7 * u) * q
        rows.append(np.stack([u * L + h * 0.9 + np.where(r.random(k) < 0.5, 0, (1 - q) * R * 0.55), r.normal(0, 0.03 * R, k), thick(u) + h], 1))
        # head: skull, open jaw, horns swept back, whiskers. d < 0 is in front of the neck.
        k = int(((kind >= 0.64) & (kind < 0.87)).sum())
        segs = []
        for s in (-1, 1):
            segs += [((0.8, s * 0.7, 0.55), (-0.2, s * 0.85, 0.95), 1.4), ((-0.2, s * 0.85, 0.95), (-1.9, s * 0.42, 0.42), 1.8), ((-1.9, s * 0.42, 0.42), (-2.5, s * 0.18, 0.40), 1.0), ((-2.5, s * 0.18, 0.40), (-2.35, s * 0.30, 0.02), 0.6), ((-2.35, s * 0.30, 0.02), (-0.3, s * 0.72, -0.05), 1.6),
                     ((0.5, s * 0.7, -0.3), (-0.3, s * 0.62, -0.85), 1.0), ((-0.3, s * 0.62, -0.85), (-1.9, s * 0.26, -1.55), 1.6), ((-1.9, s * 0.26, -1.55), (-2.1, s * 0.1, -1.30), 0.5), ((-0.45, s * 0.66, 0.62), (-0.85, s * 0.62, 0.70), 1.6), ((-0.85, s * 0.62, 0.70), (-0.6, s * 0.70, 0.45), 1.2),
                     ((0.2, s * 0.6, 1.0), (1.7, s * 1.1, 1.9), 1.5), ((1.7, s * 1.1, 1.9), (3.5, s * 1.25, 2.1), 1.4), ((0.6, s * 0.75, 0.5), (1.9, s * 1.5, 0.75), 0.8), ((-2.2, s * 0.3, 0.25), (-1.6, s * 1.6, 0.9), 0.8), ((-1.6, s * 1.6, 0.9), (0.9, s * 2.6, 0.2), 1.0), ((0.9, s * 2.6, 0.2), (3.4, s * 2.3, 1.2), 0.9)]
            segs += [((-0.6 - 0.36 * j, s * (0.62 - 0.09 * j), -0.02), (-0.68 - 0.36 * j, s * (0.60 - 0.09 * j), -0.36), 0.22) for j in range(5)]
            segs += [((-0.7 - 0.36 * j, s * (0.52 - 0.08 * j), -0.98 - 0.13 * j), (-0.74 - 0.36 * j, s * (0.52 - 0.08 * j), -0.66 - 0.13 * j), 0.2) for j in range(4)]
        A, B, W = np.array([x[0] for x in segs]), np.array([x[1] for x in segs]), np.array([x[2] for x in segs])
        j = r.choice(len(A), k, p=W / W.sum())
        rows.append((A[j] + (B[j] - A[j]) * r.random((k, 1))) * R * 1.35 + r.normal(0, 0.045 * R, (k, 3)))
        # four legs with claws, and a torn tuft at the end of the tail
        k = n - sum(len(x) for x in rows)
        leg = r.random(k) < 0.72
        s, f = np.where(r.random(k) < 0.5, -1, 1), np.where(r.random(k) < 0.5, 0.25, 0.55)
        q = r.random(k)
        joint = np.array([[0, 1.0, -0.4], [0.9, 2.2, -1.5], [-0.5, 2.7, -2.7], [-1.3, 2.9, -3.0]])
        p = np.stack([np.interp(q, (0, 0.4, 0.78, 1), joint[:, c]) for c in range(3)], 1)
        claw = np.where(q > 0.78, r.integers(-1, 2, k) * (q - 0.78) * 4.0, 0)
        P = np.stack([f * L + p[:, 0] * R, s * (p[:, 1] + claw * 0.5) * R, p[:, 2] * R], 1) + r.normal(0, 0.10 * R, (k, 3))
        t = np.floor(r.random(k) * 7) - 3
        tuft = np.stack([L * 0.97 + q * R * 3.4, t * 0.18 * R * q, np.abs(t) * -0.05 * R + np.sin(t * 2) * R * q * 0.9], 1)
        rows.append(np.where(leg[:, None], P, tuft))
        return {"kind": "along", "P": np.concatenate(rows), "path": [list(map(float, p)) for p in path], "length": round(L, 3), "sway": sway, "waves": 1.5, "speed": 0.7, "wrap": False}
    return Shape(make)


# --- flying apart -----------------------------------------------------------------------------------------------------
def burst(reach=24.0, lift=2.0, fall=6.0, out=1.0) -> Shape:
    """Everything flies apart from where it was: `reach` studs far, then sinks (`fall`). Works after any other shape."""
    return Shape(lambda n, rng: {"kind": "scatter", "reach": reach, "lift": lift, "fall": fall, "out": out})


def dust(reach=5.0, rise=-3.0) -> Shape:
    """It crumbles instead: comes loose a little and drifts up and away."""
    return Shape(lambda n, rng: {"kind": "scatter", "reach": reach, "lift": 1.0, "fall": rise, "out": 0.4})


NAMED = {"ball": ball, "shell": shell, "ring": ring, "galaxy": galaxy, "helix": helix, "funnel": funnel, "sword": sword, "wings": wings, "eye": eye, "lotus": lotus, "dragon": dragon, "burst": burst, "dust": dust}


def written(shape, n: int, rng, mix) -> dict:
    """A shape as it stands in an effect file. `mix` is the order all shapes of one swarm share, so that any first few flecks show the whole."""
    q = dict(_shape(shape).make(n, rng))
    if "P" not in q:
        return q
    P = q.pop("P")[mix]
    lo, hi = P.min(0), P.max(0)
    span = np.maximum(hi - lo, 1e-3)
    J = q.pop("J", None)
    if J is not None:
        q["part"] = "".join(PACK[int(j)] for j in J[mix])
    if q["kind"] == "points":
        q["mid"] = [round(float(x), 3) for x in P.mean(0)]
    return {**q, "pts": pack((P - lo) / span), "low": [round(float(x), 4) for x in lo], "span": [round(float(x), 4) for x in span]}


__all__ = ["Shape", "unit", *NAMED, "words", "picture", "solid", "curve", "lines", "body", "stream"]
