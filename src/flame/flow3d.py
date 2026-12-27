"""Real liquid in three dimensions, without Blender: water, blood, lava or slime that bursts, sprays, pours, whirls and falls back under its own weight.

Tens of thousands of drops carry the motion and a grid keeps them from being squeezed together (the FLIP method of film effects). Every moment
is then covered with one skin, so sheets, threads and lumps come out by themselves. A run takes seconds to a minute, once; afterwards it is
kept. Everything is worked out for a liquid of size 1 and scaled to the size it is needed in, so one run serves many hits.

    burst    a lump that is struck: sheets and fingers fly to all sides, fall and slop over the floor
    crown    something fell in: a torn ring rises, opens and collapses, and a thin column shoots up in its middle
    pillar   a geyser that breaks out of the floor, fans out at its top and crashes down
    jet      a hard stream to the front that splits on whoever stands in its way
    pour     it falls from above, breaks on the floor and spreads
    orb      streams fly in and join into a trembling ball; at `loose` it is let go and bursts
    whirl    it climbs round somebody in a spinning wall, and is flung out when it stops
    wave     a wall that rushes to the front, curls and breaks
    slash    a crescent, thrown forward, that tears into threads
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage, sparse

from .rng import stream

VERSION, FPS = 4, 30
REVISED = {"burst": 1, "orb": 2}  # what was changed for one kind only: the others keep the runs they have
#          seconds, pull downward, half width, height, half breadth of the space, when it is let go
KINDS = {"burst": (1.6, 3.4, 1.15, 1.30, 1.15, 0.0), "crown": (1.5, 3.4, 1.05, 1.35, 1.05, 0.0), "pillar": (2.1, 3.2, 0.95, 2.10, 0.95, 0.8), "jet": (1.5, 2.2, 0.80, 0.95, 1.90, 0.9),
         "pour": (1.8, 3.2, 1.05, 1.45, 1.05, 0.9), "orb": (2.4, 3.0, 1.10, 1.70, 1.10, 1.5), "whirl": (2.4, 3.0, 1.05, 1.55, 1.05, 1.6), "wave": (2.0, 2.6, 1.35, 1.10, 1.70, 0.0), "slash": (1.1, 1.8, 1.25, 1.35, 1.40, 0.0)}

HIGH = {"burst": 0.42, "jet": 0.36, "pour": 1.38, "orb": 0.86, "slash": 0.42, "crown": 0.0, "pillar": 0.0, "whirl": 0.0, "wave": 0.0}  # how high over the floor it begins


class Tank:
    """Drops in an open box that stands on the floor. Lengths are in cells while it runs."""

    def __init__(self, half, res: int, rng):
        self.h = 2 * max(half[0], half[1] / 2, half[2]) / res
        self.n = np.maximum(8, np.ceil(np.array([2 * half[0], half[1], 2 * half[2]]) / self.h).astype(int))
        self.low, self.rng = np.array([-half[0], 0.0, -half[2]]), rng
        self.P, self.V, self.age = np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32), np.zeros(0, np.float32)
        self.W, self.tear = np.zeros(0, np.float32), 0.85  # how much skin a drop gives: uneven, so that what is pulled out thin tears into holes and threads instead of ending as a smooth tongue
        self.waves = rng.normal(0, 1, (14, 3)), rng.uniform(0, 2 * math.pi, 14)
        self.free = 0.0  # when it is let go: from then on it breaks up in the air
        self.floor = True
        self.body = None  # an upright capsule nothing can enter: (x, z, radius, height)
        self.mist: list = []
        self.t = 0.0

    # --- where drops come from; all in units of the liquid's size ---
    def add(self, P, V) -> None:
        Q = np.asarray(P, float) - np.asarray(V, float) * self.t  # a stream carries its unevenness along
        k, f = self.waves
        W = np.exp(self.tear * 0.55 * sum(np.sin(Q @ (d / np.linalg.norm(d) * w) + q) for d, q, w in zip(k, f, np.geomspace(14, 95, len(k)))) / 1.9)
        P = (np.asarray(P, np.float32) - self.low) / self.h
        ok = ((P > 0.05) & (P < self.n - 1.05)).all(1)
        self.P = np.vstack([self.P, P[ok].astype(np.float32)])
        self.V = np.vstack([self.V, (np.asarray(V, np.float32)[ok] / self.h).astype(np.float32)])
        self.age = np.concatenate([self.age, np.zeros(int(ok.sum()), np.float32)])
        self.W = np.concatenate([self.W, np.clip(W[ok], 0.12, 2.6).astype(np.float32)])

    def fill(self, inside, speed, box, crowd=8) -> None:
        """Drops everywhere in `box` (low, high) where `inside(points)` holds."""
        lo, hi = np.array(box[0], float), np.array(box[1], float)
        k = int(np.prod((hi - lo) / self.h) * crowd)
        Q = lo + self.rng.random((k, 3)) * (hi - lo)
        Q = Q[inside(Q)]
        self.add(Q, speed(Q))

    def spout(self, at, way, radius, speed, dt, rough=0.12, crowd=8) -> None:
        """What a nozzle lets out during dt."""
        way = np.array(way, float) / math.hypot(*way)
        a = np.cross(way, (0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
        a /= np.linalg.norm(a)
        b = np.cross(way, a)
        k = max(1, int(math.pi * radius**2 * speed * dt / self.h**3 * crowd))
        r, w = radius * np.sqrt(self.rng.random(k)), self.rng.random(k) * 2 * math.pi
        out = (np.cos(w) * r)[:, None] * a + (np.sin(w) * r)[:, None] * b
        self.add(np.array(at) + out + way * (self.rng.random(k) * speed * dt)[:, None], way * speed * (1.0 - 0.25 * (r / radius) ** 2)[:, None] + self.rng.normal(0, rough * speed, (k, 3)) * 0.4 + out / radius * rough * speed)

    # --- one small step ---
    def _corners(self, P, shift):
        q = P - shift
        i = np.floor(q).astype(np.int32)
        return i, (q - i).astype(np.float32)

    def _spread(self, P, v, shift, dim):
        i, f = self._corners(P, shift)
        flat, size = np.zeros(int(np.prod(dim))), int(np.prod(dim))
        mass = np.zeros(size)
        for c in range(8):
            o = (c & 1, c >> 1 & 1, c >> 2 & 1)
            w = np.prod([f[:, a] if o[a] else 1 - f[:, a] for a in range(3)], 0)
            j = [np.clip(i[:, a] + o[a], 0, dim[a] - 1) for a in range(3)]
            j = (j[0] * dim[1] + j[1]) * dim[2] + j[2]
            mass += np.bincount(j, w, size)
            flat += np.bincount(j, w * v, size)
        return (flat / np.maximum(mass, 1e-6)).reshape(dim).astype(np.float32), (mass > 1e-4).reshape(dim)

    def _gather(self, P, fields, known, shift):
        i, f = self._corners(P, shift)
        dim, total, out = known.shape, np.zeros(len(P), np.float32), [np.zeros(len(P), np.float32) for _ in fields]
        K, G = known.ravel(), [g.ravel() for g in fields]
        for c in range(8):
            o = (c & 1, c >> 1 & 1, c >> 2 & 1)
            w = (f[:, 0] if o[0] else 1 - f[:, 0]) * (f[:, 1] if o[1] else 1 - f[:, 1]) * (f[:, 2] if o[2] else 1 - f[:, 2])
            j = [np.clip(i[:, a] + o[a], 0, dim[a] - 1) for a in range(3)]
            j = (j[0] * dim[1] + j[1]) * dim[2] + j[2]
            w = w * K[j]
            total += w
            for q, g in zip(out, G):
                q += w * g[j]
        return [q / np.maximum(total, 1e-6) for q in out]

    def step(self, dt, force=None, stick=0.06, drag=0.0) -> None:
        """`force(places, speeds)` gives an acceleration, both in units of the size; `stick` is how syrupy it is; `drag` slows what is fast."""
        self.t += dt
        if not len(self.P):
            return
        if force is not None:
            self.V += (force(self.P * self.h + self.low, self.V * self.h) / self.h * dt).astype(np.float32)
        if drag:
            self.V *= np.exp(-drag * dt * np.minimum(1, np.linalg.norm(self.V, axis=1, keepdims=True) * self.h / 2))
        n, solid = self.n, self._solid()
        SH = [np.array([0, .5, .5], np.float32), np.array([.5, 0, .5], np.float32), np.array([.5, .5, 0], np.float32)]
        dims = [tuple(n + np.eye(3, dtype=int)[a]) for a in range(3)]
        G, known = map(list, zip(*(self._spread(self.P, self.V[:, a], SH[a], dims[a]) for a in range(3))))
        old = [g.copy() for g in G]
        cell = np.clip(np.floor(self.P).astype(np.int32), 0, n - 1)
        flat = (cell[:, 0] * n[1] + cell[:, 1]) * n[2] + cell[:, 2]
        count = np.bincount(flat, minlength=int(np.prod(n))).reshape(n)
        wet = (count > 0) & ~solid
        if self.floor:
            G[1][:, 0, :] = np.maximum(G[1][:, 0, :], 0)
            known[1][:, 0, :] = True
        if self.body:
            for a in range(3):
                S = np.zeros(dims[a], bool)
                lo, hi = [slice(None)] * 3, [slice(None)] * 3
                lo[a], hi[a] = slice(0, -1), slice(1, None)
                S[tuple(lo)] |= solid
                S[tuple(hi)] |= solid
                G[a][S] = 0
        self._press(G, wet, solid, count)
        new = np.stack([self._gather(self.P, (G[a], G[a] - old[a]), known[a], SH[a]) for a in range(3)])  # (3, 2, drops)
        smooth, change = new[:, 0].T, new[:, 1].T
        self.V = (stick * smooth + (1 - stick) * (self.V + change)).astype(np.float32)
        mid = self.P + 0.5 * dt * smooth
        half = np.stack([self._gather(mid, (G[a],), known[a], SH[a])[0] for a in range(3)], 1)
        lone = count.ravel()[flat] < 3  # a drop on its own flies on its own
        self.P = self.P + dt * np.where(lone[:, None], self.V, half)
        self._walls()
        self.age += dt

    def _solid(self):
        S = np.zeros(self.n, bool)
        if self.body:
            x, z, r, top = self.body
            X = (np.arange(self.n[0]) + 0.5) * self.h + self.low[0] - x
            Z = (np.arange(self.n[2]) + 0.5) * self.h + self.low[2] - z
            S |= ((X[:, None] ** 2 + Z[None, :] ** 2) < r * r)[:, None, :] & (((np.arange(self.n[1]) + 0.5) * self.h) < top)[None, :, None]
        return S

    def _walls(self):
        low = (self.P[:, 1] < 0.02) & self.floor
        self.P[low, 1] = 0.02 + 0.03 * self.rng.random(int(low.sum()))
        self.V[low, 1] = np.maximum(self.V[low, 1], 0)
        self.V[low] *= (0.985, 1, 0.985)
        if self.body:
            x, z, r, top = self.body
            q = self.P[:, [0, 2]] * self.h + self.low[[0, 2]] - (x, z)
            d = np.hypot(q[:, 0], q[:, 1])
            inside = (d < r) & (self.P[:, 1] * self.h < top)
            if inside.any():
                w = q[inside] / np.maximum(d[inside], 1e-4)[:, None]
                self.P[inside, 0], self.P[inside, 2] = (w[:, 0] * r + x - self.low[0]) / self.h, (w[:, 1] * r + z - self.low[2]) / self.h
                into = np.minimum(0, self.V[inside, 0] * w[:, 0] + self.V[inside, 2] * w[:, 1])
                self.V[inside, 0] -= into * w[:, 0]
                self.V[inside, 2] -= into * w[:, 1]
        ok = ((self.P > (-0.5, -0.5, -0.5)) & (self.P < self.n + (-0.5, 0, -0.5))).all(1)
        if not ok.all():
            self.P, self.V, self.age, self.W = self.P[ok], self.V[ok], self.age[ok], self.W[ok]

    def _press(self, G, wet, solid, count):
        """Take out of the flow what would squeeze the liquid; crowded places push apart a little."""
        n, where = self.n, np.flatnonzero(wet)
        if not len(where):
            return
        u, v, w = G
        div = (u[1:] - u[:-1]) + (v[:, 1:] - v[:, :-1]) + (w[:, :, 1:] - w[:, :, :-1])
        b = -(div - np.clip((count - 9) * 0.6, 0, 14) * (count > 9)).ravel()[where]
        ix = np.full(int(np.prod(n)), -1, np.int64)
        ix[where] = np.arange(len(where))
        ix, m = ix.reshape(n), len(where)
        I = np.stack(np.unravel_index(where, n), 1)
        diag, rows, cols = np.zeros(m), [], []
        for a in range(3):
            for s in (-1, 1):
                J = I.copy()
                J[:, a] += s
                out = (J[:, a] < 0) | (J[:, a] >= n[a])
                Q = np.clip(J, 0, n - 1)
                hard = solid[Q[:, 0], Q[:, 1], Q[:, 2]] & ~out | (out if a == 1 and s == -1 and self.floor else False)
                diag += ~hard
                k = np.where(out | hard, -1, ix[Q[:, 0], Q[:, 1], Q[:, 2]])
                r = np.flatnonzero(k >= 0)
                rows.append(r)
                cols.append(k[r])
        rows, cols, diag = np.concatenate(rows), np.concatenate(cols), np.maximum(diag, 1)
        A = sparse.csr_matrix((-np.ones(len(rows)), (rows, cols)), shape=(m, m))
        x, r = np.zeros(m), b.copy()  # conjugate gradients with the diagonal taken out
        z = r / diag
        d, rz, goal = z.copy(), r @ z, 1e-3 * np.abs(b).max() + 1e-9
        for _ in range(90):
            q = diag * d + A @ d
            k = rz / max(d @ q, 1e-12)
            x += k * d
            r -= k * q
            if np.abs(r).max() < goal:
                break
            z = r / diag
            rz, was = r @ z, rz
            d = z + rz / max(was, 1e-30) * d
        p = np.zeros(n + 2)
        p[1:-1, 1:-1, 1:-1].ravel()[:] = 0
        q = np.zeros(int(np.prod(n)))
        q[where] = x
        p[1:-1, 1:-1, 1:-1] = q.reshape(n)
        block = np.pad(solid, 1)
        block[:, 0] = self.floor
        for a, g in enumerate(G):
            lo, hi, cut = [slice(1, -1)] * 3, [slice(1, -1)] * 3, [slice(None)] * 3
            lo[a], hi[a], cut[a] = slice(0, -1), slice(1, None), slice(None)
            step = p[tuple(hi)] - p[tuple(lo)]
            step[block[tuple(hi)] | block[tuple(lo)]] = 0
            g -= step.astype(np.float32)


def _rough(rng, k, waves=(2, 3, 5, 7, 11)):
    """An uneven factor round a circle, about 1."""
    a = [(m, rng.uniform(0, 6.3), rng.uniform(0.4, 1.0) / m**0.35) for m in waves]
    return lambda w: 1 + k * sum(s * np.cos(m * w + p) for m, p, s in a)


def _start(kind, T: Tank, rng, power, lean, loose, high, aim):
    """Lay the first drops and return (every(step), force): what goes on while it runs."""
    g = KINDS[kind][1]
    down = np.array([0, -g, 0])
    fall = lambda P, V: np.broadcast_to(down, P.shape)
    radius = lambda P, c=(0, 0, 0): np.linalg.norm(P - np.array(c), axis=1)
    if kind == "burst":
        c = np.array([0, high, 0])
        fine = float(np.clip((max(T.n) - 80) / 32, 0, 1))  # the finer it is worked out, the finer it may tear: a cell is as thin as anything gets
        n = int(110 + 330 * fine)
        lumps = rng.normal(0, 1, (n, 3)) + (0, 0.35, 0)
        lumps /= np.linalg.norm(lumps, axis=1, keepdims=True)
        force_, sharp = 0.12 + 1.35 * rng.random(n) ** (1.7 + 1.1 * fine), 75 + 330 * fine
        if fine:
            fans, side = rng.normal(0, 1, (7, 3)), rng.normal(0, 1, (7, 3))
            fans /= np.linalg.norm(fans, axis=1, keepdims=True)

        def speed(P):
            q = P - c
            d = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-3)
            k = (np.exp((d @ lumps.T - 1) * sharp) * force_).max(1)  # it flies in many fingers with thin skin between them
            if not fine:
                return d * (0.85 + 3.3 * k)[:, None] * power + (0.55 * lean, 0.8, 0)
            sheet = (np.exp(-((d @ fans.T) / 0.055) ** 2) * np.clip(0.5 + 0.6 * (d @ side.T), 0.1, 1)).max(1)  # and in a few thin fans, each open to one side, that run out into threads
            k = k * (1 - 0.35 * fine) + fine * sheet * (0.28 + 0.75 * k)
            return d * (0.85 - 0.25 * fine + 3.3 * k)[:, None] * power + (0.55 * lean, 0.8, 0)
        T.fill(lambda P: np.abs(radius(P, c) - 0.19) < 0.065 - 0.030 * fine, speed, (c - 0.26, c + 0.26), 10)  # hollow: a full ball would swell up like jelly
        return None, fall
    if kind == "crown":
        r1, r2 = _rough(rng, 0.13), _rough(rng, 0.16, (7, 11, 16, 23, 31))

        def speed(P):
            w, r = np.arctan2(P[:, 2], P[:, 0]), np.hypot(P[:, 0], P[:, 2])
            k = np.exp(-((r - 0.30 * r1(w)) / 0.062) ** 2) * np.clip(r1(w) * r2(w), 0.25, 1.7)  # a thin wall whose rim runs out into many points
            return np.stack([np.cos(w) * k * 0.95, 0.15 + 2.55 * k, np.sin(w) * k * 0.95], 1) * power
        T.fill(lambda P: np.hypot(P[:, 0], P[:, 2]) < 0.52, speed, ((-0.56, 0, -0.56), (0.56, 0.075, 0.56)), 9)

        def every(T, dt):
            if 0.42 < T.t < 0.60 and T.floor:  # the hole closes and throws up a column
                T.spout((0, 0.02, 0), (0.05 * lean, 1, 0.02), 0.062, 2.5 * power * (1 - (T.t - 0.42) / 0.5), dt, 0.05)
        return every, fall
    if kind == "pillar":
        jets = [(0.0, 0.0, 1.0)] + [(2 * math.pi * i / 6 + rng.uniform(-.4, .4), rng.uniform(0.10, 0.34), rng.uniform(0.55, 1.05)) for i in range(6)]

        def every(T, dt):  # one strong stream in the middle, and others round it that lean out and fall sooner
            if T.t < loose:
                k = min(1, T.t / 0.06) * (1 - 0.5 * (T.t / loose) ** 2)
                for i, (a, out, v) in enumerate(jets):
                    beat = 1 + 0.22 * math.sin(T.t * (31 + 5 * i) + i)
                    T.spout((0.07 * math.cos(a) * (i > 0), 0.01, 0.07 * math.sin(a) * (i > 0)), (out * math.cos(a) + 0.12 * lean, 1, out * math.sin(a)), (0.092 if i == 0 else 0.05) * beat, 5.4 * power * k * v, dt, 0.10)
        return every, fall
    if kind == "jet":
        rise = (aim - high) / 2.72 + 0.08  # so that it comes down to `aim` where somebody stands

        def every(T, dt):  # three cords that wind round each other: a stream that is alive, not a pipe
            if T.t < loose:
                for i in range(3):
                    a = 2 * math.pi * i / 3 + 15 * T.t
                    beat = 1 + 0.16 * math.sin(T.t * (37 + 9 * i) + 2 * i)
                    T.spout((0.055 * math.cos(a), high + 0.055 * math.sin(a), 1.72), (0.075 * math.cos(a + 1.2), rise + 0.075 * math.sin(a + 1.2), -1), 0.058 * beat * min(1.0, T.t / 0.05 + 0.3), 6.0 * power, dt, 0.09)
        return every, fall
    if kind == "pour":
        def every(T, dt):
            if T.t < loose:
                T.spout((0.05 * math.sin(T.t * 6), high, 0.05 * math.cos(T.t * 5)), (0.05 * lean, -1, 0), 0.13 * (1 - 0.6 * max(0, T.t / loose - 0.7) / 0.3), 1.5 * power, dt, 0.07)
        return every, fall
    if kind == "orb":
        c = np.array([0, high, 0])
        arms = [(2 * math.pi * i / 5 + rng.uniform(-.3, .3), high + rng.uniform(-0.62, 0.62)) for i in range(5)]
        lumps = rng.normal(0, 1, (18, 3))
        lumps /= np.linalg.norm(lumps, axis=1, keepdims=True)

        def every(T, dt):
            if T.t < 0.75:
                for a, y in arms:
                    p = np.array([math.cos(a) * 0.95, max(0.05, y), math.sin(a) * 0.95])
                    side = np.array([-math.sin(a), 0, math.cos(a)])
                    T.spout(p, (c - p) + side * 0.45, 0.064, 1.9 * power, dt, 0.05)
            if T.t - dt < loose <= T.t:  # let go: it is thrown apart from inside
                q = T.P * T.h + T.low - c
                d = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-3)
                k = (np.exp((d @ lumps.T - 1) * 12)).max(1)
                T.V += (d * (0.8 + 2.6 * k)[:, None] * power / T.h).astype(np.float32)

        def force(P, V):
            if T.t >= loose:
                return np.broadcast_to(down, P.shape)
            q = c - P
            d = np.linalg.norm(q, axis=1, keepdims=True)
            spin = np.stack([q[:, 2], 0 * d[:, 0], -q[:, 0]], 1)
            beat = 1 + 0.22 * math.sin(T.t * 17)
            return q / np.maximum(d, 0.02) * np.minimum(1, d / 0.10) * 24 * beat - V * 3.6 + spin * 4.5 + np.stack([np.sin(24 * P[:, 1] + 11 * T.t), np.sin(21 * P[:, 2] + 13 * T.t), np.sin(26 * P[:, 0] - 12 * T.t)], 1) * 2.4  # it swells and ripples, but it stays a ball
        return every, force
    if kind == "whirl":
        def every(T, dt):
            if T.t < loose - 0.12:
                for i in range(4):
                    a = 2 * math.pi * i / 4 + T.t * 4.0
                    T.spout((0.50 * math.cos(a), 0.03, 0.50 * math.sin(a)), (-math.sin(a), 0.5, math.cos(a)), 0.052, 3.1 * power, dt, 0.06)

        def force(P, V):
            r = np.hypot(P[:, 0], P[:, 2])
            if T.t >= loose:
                return np.broadcast_to(down, P.shape)
            want = 0.42 + 0.17 * np.sin(5 * P[:, 1] - 6 * T.t) * np.clip(P[:, 1], 0, 1) + 0.10 * P[:, 1]
            e = np.stack([P[:, 0], 0 * r, P[:, 2]], 1) / np.maximum(r, 0.05)[:, None]
            s = np.stack([-e[:, 2], 0 * r, e[:, 0]], 1)
            turn = (V * s).sum(1)
            out = -(turn**2) / np.maximum(r, 0.12) + 40 * (want - r) - 5 * (V * e).sum(1)
            return e * out[:, None] + s * (5 * (3.1 - turn))[:, None] + np.array([0, 1, 0]) * (6.0 * (1.0 * np.clip((1.22 - P[:, 1]) / 0.4, -0.6, 1) - V[:, 1]))[:, None]
        return every, force
    if kind == "wave":
        r1, r2 = rng.uniform(0, 6, 4), rng.uniform(0, 6, 4)
        rag = lambda x, q: sum(np.sin(m * x + p) for m, p in zip((3.1, 5.3, 8.7, 13.1), q)) / 4

        def speed(P):
            y = np.clip(P[:, 1] / 0.62, 0, 1)
            return np.stack([0.25 * rag(P[:, 0], r2), 0.55 + 1.15 * y * (P[:, 2] < 1.25), -(1.35 + 1.75 * y**1.5) * (1 + 0.16 * rag(P[:, 0], r1))], 1) * power
        wall = lambda P: (P[:, 1] < 0.60 * (1 + 0.14 * rag(P[:, 0], r1)) * np.clip((1.62 - P[:, 2]) / 0.42, 0, 1) ** 0.6) & (P[:, 2] > 1.12 + 0.10 * rag(P[:, 0], r2)) & (np.abs(P[:, 0]) < 1.02 + 0.06 * rag(P[:, 1] * 3, r2))
        T.fill(wall, speed, ((-1.1, 0, 0.95), (1.1, 0.72, 1.62)), 8)
        return None, fall
    if kind == "slash":
        r1 = _rough(rng, 0.10, (3, 5, 9, 14))
        c = np.array([0, high, 0.95])
        tilt = math.radians(28 * lean)
        ex, ey = np.array([math.cos(tilt), math.sin(tilt), 0]), np.array([-math.sin(tilt), math.cos(tilt), 0])

        def polar(P):
            q = P - c
            x, y = q @ ex, q @ ey
            return np.arctan2(x, y), np.hypot(x, y)

        def inside(P):
            w, r = polar(P)
            thick = 0.085 * np.clip(np.cos(w * 0.86), 0, 1) ** 0.8
            return (np.abs(r - 0.56) < thick) & (np.abs(P[:, 2] - c[2]) < 0.35 * thick + 0.03) & (np.abs(w) < 1.8)

        def speed(P):
            w, r = polar(P)
            out = np.sin(w)[:, None] * ex + np.cos(w)[:, None] * ey
            along = np.cos(w)[:, None] * ex - np.sin(w)[:, None] * ey
            return (out * (0.75 * r1(w) + 5.0 * (r - 0.56))[:, None] + along * 0.9 + np.array([0, 0.25, -2.2]) * (0.75 + 0.25 * np.cos(w))[:, None]) * power
        T.fill(inside, speed, ((-1.0, 0.02, 0.85), (1.0, 1.2, 1.05)), 14)
        return None, fall
    raise ValueError(kind)


# --- the skin -----------------------------------------------------------------------------------------------------------
def _net(D, level):
    """Smooth closed surface where the field D passes `level`: (points in cells, triangles). One point per crossed cube, as in surface nets."""
    A = D > level
    n = np.array(D.shape)
    C = np.zeros(n - 1, np.int8)
    for o in range(8):
        C += A[(slice(o & 1, n[0] - 1 + (o & 1))), slice(o >> 1 & 1, n[1] - 1 + (o >> 1 & 1)), slice(o >> 2 & 1, n[2] - 1 + (o >> 2 & 1))]
    I = np.stack(np.nonzero((C > 0) & (C < 8)), 1)
    if not len(I):
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)
    ix = np.full(n - 1, -1, np.int64)
    ix[tuple(I.T)] = np.arange(len(I))
    P, k = np.zeros((len(I), 3)), np.zeros(len(I))
    corner = [np.array([o & 1, o >> 1 & 1, o >> 2 & 1]) for o in range(8)]
    val = [D[tuple((I + q).T)] for q in corner]
    for a in range(8):
        for ax in range(3):
            if corner[a][ax]:
                continue
            b = a | (1 << ax)
            u, v = val[a], val[b]
            x = (u > level) != (v > level)
            f = np.where(x, (level - u) / np.where(x, v - u, 1), 0)
            q = np.repeat(corner[a][None].astype(float), len(I), 0)
            q[:, ax] += f
            P += q * x[:, None]
            k += x
    P = P / k[:, None] + I
    T = []
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3
        lo, hi = [slice(None)] * 3, [slice(None)] * 3
        lo[ax], hi[ax] = slice(0, -1), slice(1, None)
        E0, E1 = A[tuple(lo)], A[tuple(hi)]
        J = np.stack(np.nonzero(E0 != E1), 1)
        J = J[(J[:, b] > 0) & (J[:, c] > 0) & (J[:, b] < n[b] - 1) & (J[:, c] < n[c] - 1)]
        up = E0[tuple(J.T)]
        q = []
        for db, dc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            Q = J.copy()
            Q[:, b] += db
            Q[:, c] += dc
            q.append(ix[tuple(Q.T)])
        q = np.stack(q, 1)
        q[~up] = q[~up][:, ::-1]
        T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return P.astype(np.float32), np.concatenate(T)


def _skin(T: Tank, fine: float, thin: float):
    """Cover the drops with a surface: (points, triangles, speeds, foam), and the drops too lonely for it."""
    h = T.h / fine
    n = np.ceil(T.n * fine).astype(int) + 6
    P, V = T.P * fine + 3, T.V * T.h
    streak = np.clip(np.linalg.norm(T.V, axis=1) * 0.010, 0, 0.9)[:, None] * T.V / np.maximum(np.linalg.norm(T.V, axis=1, keepdims=True), 1e-3) * fine  # stretched along the way they fly, so that sheets hold together
    dim, size = tuple(n), int(np.prod(n))
    flown = np.clip((np.minimum(T.age, T.t - T.free) - 0.22) / 0.55, 0, 1) * (T.P[:, 1] * T.h > 0.07)
    W = T.W * (1 - 0.62 * T.tear * flown)  # in the air it frays: lumps become strings, strings become beads
    D, S = np.zeros(size, np.float32), [np.zeros(size, np.float32) for _ in range(3)]
    for k, w in ((-1, 0.3), (0, 0.4), (1, 0.3)):
        q = P + streak * k
        i = np.floor(q - 0.5).astype(np.int32)
        f = q - 0.5 - i
        for c in range(8):
            o = (c & 1, c >> 1 & 1, c >> 2 & 1)
            m = w * np.prod([f[:, a] if o[a] else 1 - f[:, a] for a in range(3)], 0)
            j = [np.clip(i[:, a] + o[a], 0, n[a] - 1) for a in range(3)]
            j = (j[0] * n[1] + j[1]) * n[2] + j[2]
            D += np.bincount(j, m * W, size).astype(np.float32)
            if k == 0:
                for a in range(3):
                    S[a] += np.bincount(j, m * V[:, a], size).astype(np.float32)
    D = D.reshape(dim)
    D[:, :3] = D[:, 5:2:-1]  # the floor does not thin it out
    D = ndimage.gaussian_filter(np.minimum(D * fine**3 / 8, 1.6), 0.85 * fine, mode="constant")
    return D, S, h, dim


def _mesh(T: Tank, fine=1.7, level=0.17):
    D, S, h, dim = _skin(T, fine, level)
    at = np.clip(np.round(T.P * fine + 2.5).astype(int), 0, np.array(dim) - 1)
    lone = D[tuple(at.T)] < level * 0.8
    p, t = _net(D, level)
    if not len(t):
        return np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)), np.zeros(0), lone
    lab, _ = ndimage.label(D > level)
    big = np.bincount(lab.ravel())
    q = np.clip(np.round(p).astype(int), 0, np.array(dim) - 2)
    own = np.max([lab[tuple(np.minimum(q + (o & 1, o >> 1 & 1, o >> 2 & 1), np.array(dim) - 1).T)] for o in range(8)], 0)
    keep = big[own] > 14
    t = t[keep[t].all(1)]
    if not len(t):
        return np.zeros((0, 3)), t, np.zeros((0, 3)), np.zeros(0), lone
    used, t = np.unique(t, return_inverse=True)
    p, t = p[used], t.reshape(-1, 3)
    W = ndimage.gaussian_filter(np.stack([s.reshape(dim) for s in S]), (0, 1.2, 1.2, 1.2))
    mass = ndimage.gaussian_filter(np.bincount(((at[:, 0]) * dim[1] + at[:, 1]) * dim[2] + at[:, 2], minlength=int(np.prod(dim))).reshape(dim).astype(np.float32), 1.2)
    u = np.stack([ndimage.map_coordinates(w, p.T - 0.0, order=1) for w in W], 1) / np.maximum(ndimage.map_coordinates(mass, p.T, order=1), 1e-3)[:, None]
    fast = np.linalg.norm(T.V, axis=1).max() * T.h
    s = np.linalg.norm(u, axis=1, keepdims=True)
    u *= np.minimum(1, fast / np.maximum(s, 1e-6))
    for _ in range(2):  # a little rounder
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        deg = np.maximum(np.bincount(e.ravel(), minlength=len(p)), 1)[:, None]
        near = np.stack([np.bincount(e[:, 0], p[e[:, 1], i], len(p)) + np.bincount(e[:, 1], p[e[:, 0], i], len(p)) for i in range(3)], 1) / deg
        p = 0.5 * p + 0.5 * near
    c = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    N = np.stack([np.bincount(t.ravel(), np.repeat(c[:, i], 3), len(p)) for i in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    bulge = ((p - near) * N).sum(1)
    sp = np.linalg.norm(u, axis=1)
    foam = np.clip(1.1 * bulge + 0.22 * np.clip((sp - 0.9) / 2.2, 0, 1) + 0.12 * np.clip(p[:, 1] * h, 0, 1), 0, 1)
    p = (p - 2.5) * h + T.low - (0.5 * h * 0, 0, 0)
    return p, t, u, foam, lone


def simulate(kind: str, seed: int, out, resolution=64, seconds=0.0, power=1.0, lean=0.0, loose=0.0, high=0.0, aim=0.0, floor=1, body=None, thick=0.0, spray=1.0, progress=None) -> dict:
    """Run it and write liquid.npz, the same file the Blender simulation writes, for a liquid of size 1."""
    span, g, X, Y, Z, free = KINDS[kind]
    span, loose = seconds or span + max(0.0, loose - free) * (loose > 0), loose or free
    rng = stream(seed, "flow3d", kind)
    T = Tank((X, Y, Z), resolution, rng)
    T.floor, T.body, T.tear, T.free = bool(floor), tuple(body) if body else None, 0.85 - 0.45 * thick, loose if kind in ("orb", "whirl") else 0.0
    every, force = _start(kind, T, rng, power, lean, loose, high or HIGH[kind], aim or HIGH[kind])
    pad, F = 1.0, round(span * FPS)
    low, size = np.array([-X - pad, -0.2, -Z - pad]), np.array([2 * X + 2 * pad, Y + 0.6, 2 * Z + 2 * pad])
    pts, spd, foam, tri, drops, nv, nt = [], [], [], [], [], [0], [0]
    for fr in range(F):
        left = (F - fr) / (FPS * min(0.45, span * 0.3))  # at the end it soaks away: lower and lower, and beads instead of a sheet
        p, t, u, w, lone = _mesh(T, level=0.17 + 0.16 * max(0.0, 1 - left)) if len(T.P) > 20 else (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)), np.zeros(0), np.zeros(len(T.P), bool))
        if len(p) and T.floor:
            p[:, 1] = np.where((p[:, 1] < 0.16) & (p[:, 1] > 0), p[:, 1] * (0.45 + 0.55 * p[:, 1] / 0.16), p[:, 1])  # what lies on the floor lies flat
        if left < 1 and len(p):
            p[:, 1] = np.where(p[:, 1] < 0.4, p[:, 1] * (0.25 + 0.75 * left), p[:, 1])
        if len(T.P):
            gone = lone & (T.age > 0.02)
            for i in np.flatnonzero(gone):
                x, v = T.P[i] * T.h + T.low, T.V[i] * T.h
                if rng.random() < 0.30 * spray and x[1] > 0.04:
                    drops.append([fr / FPS, min(0.9, span - fr / FPS), *x, *v, T.h * rng.uniform(0.07, 0.24)])
            if gone.any():
                T.P, T.V, T.age, T.W = T.P[~gone], T.V[~gone], T.age[~gone], T.W[~gone]
        pts.append(np.round((p - low) / size * 65535).clip(0, 65535).astype(np.uint16))
        spd.append(np.clip(np.round(u * 1000), -32767, 32767).astype(np.int16))
        foam.append((w * 255).astype(np.uint8))
        tri.append(t.astype(np.uint32))
        nv.append(nv[-1] + len(p))
        nt.append(nt[-1] + len(t))
        quick = np.percentile(np.linalg.norm(T.V, axis=1), 99) if len(T.V) else 0
        k = int(np.clip(math.ceil(quick / FPS / 2.5), 2, 5))
        for _ in range(k):
            if every:
                every(T, 1 / FPS / k)
            T.step(1 / FPS / k, force, 0.05 + 0.5 * thick, 0.35 + 1.0 * thick)
        if progress:
            progress(fr + 1, F)
    cat = lambda a, w: np.concatenate(a) if a else np.zeros((0, w))
    np.savez_compressed(out, points=cat(pts, 3), speeds=cat(spd, 3), foam=cat(foam, 1), triangles=cat(tri, 3), pointStart=np.array(nv), triangleStart=np.array(nt), drops=np.array(drops, np.float32).reshape(-1, 9),
                        low=low.astype(np.float32), size=size.astype(np.float32), level=np.float32(0), fps=np.float32(FPS), gravity=np.float32(g), fine=np.float32(1000))
    return {"solver": "Flame FLIP liquid", "gridVoxelsLongestSide": int(T.n.max()), "frames": F, "fps": FPS, "mostTriangles": int(np.diff(nt).max()), "triangles": int(nt[-1]), "drops": len(drops)}


__all__ = ["HIGH", "KINDS", "REVISED", "simulate", "VERSION"]
