"""Blood that behaves like something thick and wet: it is thrown out of a wound that moves, pulls into ropes and beads, lands where it lands and runs together on the ground, slowly
and unevenly, into every dip. A small liquid solver of Flame's own (points that drag and hold on to each other, a thin film on the ground), made in seconds without any other program.
What comes out is what `flame.liquid` reads: a run of meshes, so it plays in a preview, over a film and in the game like the simulated water does."""
from __future__ import annotations

import json

import numpy as np

HEAVY = 46.0  # studs a second, every second
CELL, FILM = 0.10, 0.105  # the grid the ropes are drawn on, and the one of the film on the ground


def _noise(n: int, cells: int, seed: int) -> np.ndarray:
    from scipy.ndimage import zoom
    a = np.random.default_rng(seed).random((cells + 3, cells + 3))
    q = zoom(a, (n + n // cells * 3) / (cells + 3), order=3)[:n, :n]
    return (q - q.min()) / max(1e-9, float(np.ptp(q)))


def _nets(D: np.ndarray, level: float, low, cell: float) -> tuple[np.ndarray, np.ndarray]:
    """The surface where a field of numbers on a grid passes a level: one point in every cell it goes through, joined up."""
    S = D > level
    c = np.zeros(tuple(n - 1 for n in D.shape), np.uint8)
    for i in range(8):
        a, b, d = i & 1, i >> 1 & 1, i >> 2 & 1
        c += S[a:a + c.shape[0], b:b + c.shape[1], d:d + c.shape[2]]
    at = np.argwhere((c > 0) & (c < 8))
    if not len(at):
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    P, W = np.zeros((len(at), 3)), np.zeros(len(at))
    corner = np.array([(i & 1, i >> 1 & 1, i >> 2 & 1) for i in range(8)])
    V = np.stack([D[tuple((at + k).T)] for k in corner], 1)
    for i in range(8):
        for ax in range(3):
            j = i | 1 << ax
            if j == i:
                continue
            u, v = V[:, i], V[:, j]
            m = (u > level) != (v > level)
            x = np.where(m, (level - u) / np.where(m, v - u, 1), 0)[:, None]
            P += (corner[i] + (corner[j] - corner[i]) * x) * m[:, None]
            W += m
    P = (P / W[:, None] + at) * cell + low
    ids = np.full(c.shape, -1, np.int64)
    ids[tuple(at.T)] = np.arange(len(at))
    T = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[ax], b[ax] = slice(None, -1), slice(1, None)
        flip = S[tuple(a)] != S[tuple(b)]
        e = np.argwhere(flip)
        e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < c.shape[u]) & (e[:, v] < c.shape[v])]
        out = S[tuple(a)][tuple(e.T)]
        q = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            k = e.copy()
            k[:, u] -= du
            k[:, v] -= dv
            q.append(ids[tuple(k.T)])
        q = np.stack(q, 1)
        q[~out] = q[~out][:, ::-1]
        T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return P, np.concatenate(T)


def _field(P, V, r, low, shape) -> np.ndarray:
    """Points as soft drops, drawn out along the way they fly, on a grid."""
    D = np.zeros(int(np.prod(shape)), np.float32)
    k = np.arange(-2, 3)
    K = np.stack(np.meshgrid(k, k, k, indexing="ij"), -1).reshape(-1, 3)
    for back in (-0.045, -0.030, -0.015, 0.0, 0.015):
        Q = (P + V * back - low) / CELL
        i = np.floor(Q).astype(int)
        for o in K:
            j = i + o
            d = np.linalg.norm((j - Q) * CELL, axis=1) / (r * 2.0)
            m = (d < 1) & (j >= 0).all(1) & (j < shape).all(1)
            if m.any():
                w = (1 - d[m] ** 2) ** 2 * 0.50
                D += np.bincount(np.ravel_multi_index(j[m].T, shape), w, len(D)).astype(np.float32)
    return D.reshape(shape)


class _Film:
    """A thin film of something thick on uneven ground: it creeps outwards where it stands high enough, first into the dips."""

    def __init__(self, wide: float, seed: int):
        self.n = int(wide / FILM) | 1
        self.half, self.h = self.n * FILM / 2, np.zeros((self.n, self.n))
        g = 0.55 * _noise(self.n, 9, seed) + 0.30 * _noise(self.n, 26, seed + 1) + 0.15 * _noise(self.n, 60, seed + 2)
        self.ground = 0.085 * g
        self.holds = 0.022 + 0.050 * _noise(self.n, 34, seed + 3)  # how thick it has to stand before it wets the next bit
        self.fresh = np.zeros_like(self.h)

    def add(self, x, z, much) -> None:
        i, j = ((np.asarray(q) + self.half) / FILM for q in (x, z))
        a, b = np.floor(i).astype(int), np.floor(j).astype(int)
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                m = (a + du >= 0) & (b + dv >= 0) & (a + du < self.n) & (b + dv < self.n)
                w = (0.36 if not du and not dv else 0.10 if not du or not dv else 0.06) * np.asarray(much)[m]
                np.add.at(self.h, ((a + du)[m], (b + dv)[m]), w)

    def step(self, dt: float) -> None:
        h, H = self.h, self.h + self.ground
        for ax in (0, 1):
            d = np.diff(H, axis=ax)
            up, down = (h[1:], h[:-1]) if ax == 0 else (h[:, 1:], h[:, :-1])  # noqa: E741
            hold = (self.holds[1:], self.holds[:-1]) if ax == 0 else (self.holds[:, 1:], self.holds[:, :-1])
            source = np.where(d > 0, up, down)
            dry = np.where(d > 0, down, up) < 1e-4
            free = np.where(dry, source > np.where(d > 0, hold[0], hold[1]), True)
            go = np.clip(d * np.clip(source * 5.0, 0, 0.55) * dt * 26.0, -source * 0.22, source * 0.22) * free
            if ax == 0:
                h[1:] -= go
                h[:-1] += go
            else:
                h[:, 1:] -= go
                h[:, :-1] += go
        np.maximum(h, 0, out=h)

    def mesh(self) -> tuple[np.ndarray, np.ndarray]:
        from scipy.ndimage import gaussian_filter
        h = gaussian_filter(self.h, 0.8)
        wet = h > 0.010
        if wet.sum() < 4:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        k = wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]
        q = np.argwhere(k)
        ids = np.full(h.shape, -1)
        need = np.zeros(h.shape, bool)
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
            need[q[:, 0] + a, q[:, 1] + b] = True
        at = np.argwhere(need)
        ids[need] = np.arange(len(at))
        x = at * FILM - self.half + FILM / 2
        deep = h[need]
        g = np.gradient(h, FILM)
        slope = np.stack([g[0][need], g[1][need]], 1)
        dry = deep < 0.010
        pull = np.where(dry[:, None], slope / np.maximum(np.linalg.norm(slope, axis=1, keepdims=True), 1e-6) * np.minimum(FILM, (0.010 - deep) / np.maximum(np.linalg.norm(slope, axis=1), 1e-6))[:, None], 0)
        x = x + pull  # the rim lies on the line where it ends, not on the corners of a grid
        y = np.where(dry, 0.012, 0.030 + 0.075 * np.minimum(1.0, (np.maximum(deep, 0) / 0.09)) ** 0.5)
        V = np.stack([x[:, 0], y, x[:, 1]], 1)
        a, b, c, d = (ids[q[:, 0] + i, q[:, 1] + j] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)))
        return V, np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])


def simulate(wounds: list[dict], seconds: float, wide: float = 18.0, seed: int = 1, amount: float = 1.0, fps: int = 24, say=None) -> dict:
    """Blood out of wounds that move. A wound: {"t": [seconds], "p": [(right, up, back)], "n": [the way out of it], "half": (how wide, how deep), "way": the way it is thrown,
    "spurt": how hard, "pour": how much goes on running, "for": seconds, "lid": seconds in which something still lies on it, so that it can only
    get out at the sides}; places from the middle of the ground, y = 0 is the ground. Gives back the rows of a liquid file."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    P, V, R = np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0)
    film, spray, frames = _Film(wide, seed), [], []
    sub, high = 3, max(6.0, max((max(p[1] for p in w["p"]) for w in wounds), default=4.0) + 5.0)
    dt = 1 / fps / sub
    total = max(1, round(seconds * fps))
    for w in wounds:
        w["t"], w["p"], w["n"] = (np.asarray(w[k], float) for k in ("t", "p", "n"))
        w["way"] = np.asarray(w.get("way", (0, 0, 0)), float)
    owed = np.zeros(len(wounds))
    for frame in range(total):
        for step in range(sub):
            t = (frame + step / sub) / fps
            for i, w in enumerate(wounds):
                x = t - w["t"][0]
                if x < 0 or x > w.get("for", 1e9):
                    continue
                at = lambda q, x: np.array([np.interp(w["t"][0] + x, w["t"], w[q][:, k]) for k in range(3)])
                c, n = at("p", x), at("n", x)
                n = n / max(1e-9, float(np.linalg.norm(n)))
                moves = (at("p", x + 0.03) - c) / 0.03
                beat = 1.0 + 0.9 * max(0.0, np.cos(x * 2 * np.pi / 0.42)) ** 3  # it comes in beats
                first = np.exp(-x / 0.10)
                owed[i] += dt * amount * (2300 * w.get("spurt", 1.0) * first + 380 * w.get("pour", 1.0) * beat * np.exp(-x / 0.45) + 46 * w.get("pour", 1.0) * np.exp(-x / 1.8))
                k = int(owed[i])
                owed[i] -= k
                if not k:
                    continue
                if x > 0.55 and (c[1] < 2.2 or x > 1.1):  # it lies on the ground by now: no more spurting, it seeps out from under it
                    a, r = rng.random(k) * 2 * np.pi, 0.4 + 0.5 * rng.random(k)
                    film.add(c[0] + np.cos(a) * r * w["half"][0], c[2] + np.sin(a) * r * w["half"][0], np.full(k, 0.045))
                    continue
                side = np.cross(n, (0.0, 0.0, 1.0) if abs(n[2]) < 0.8 else (1.0, 0.0, 0.0))
                side /= np.linalg.norm(side)
                back = np.cross(side, n)
                a, r = rng.random(k) * 2 * np.pi, np.sqrt(rng.random(k))
                u, v = np.cos(a) * r * w["half"][0], np.sin(a) * r * w["half"][1]
                strand = np.floor(a * 9 / (2 * np.pi) + 0.35 * np.sin(x * 40))  # it leaves in a few thick ropes, not as a mist
                own = np.random.default_rng(seed + i * 31 + int(x / 0.09)).random((9, 3))[strand.astype(int) % 9]
                force = w.get("spurt", 1.0) * first
                out = side * np.cos(a)[:, None] + back * np.sin(a)[:, None]
                free = 1.0 if x >= w.get("lid", 0.0) else 0.12 + 0.88 * (x / w["lid"]) ** 2
                speed = n * free * ((1.2 + 5.5 * force * own[:, 0] + 3.2 * beat * np.exp(-x / 0.6))[:, None]) + out * ((0.6 + 10.0 * force * own[:, 1])[:, None]) + w["way"] * ((force * (3 + 13 * own[:, 2]))[:, None])
                P = np.vstack([P, c + side * u[:, None] + back * v[:, None] + n * 0.04])
                V = np.vstack([V, moves * 0.8 + speed + rng.normal(0, 0.55, (k, 3))])
                R = np.append(R, 0.050 + 0.055 * rng.random(k) ** 2)
                for _ in range(rng.poisson(26 * force * amount * dt * 24)):
                    s = moves * 0.8 + n * rng.uniform(1, 9) + out[0] * rng.uniform(2, 12) + w["way"] * rng.uniform(4, 18) + rng.normal(0, 2.5, 3)
                    spray.append((t, 0.25 + 0.45 * rng.random(), *c, *s, 0.035 + 0.05 * rng.random()))
            if len(P):
                if len(P) > 8:
                    pairs = cKDTree(P).query_pairs(0.34, output_type="ndarray")
                    if len(pairs):
                        a, b = pairs.T
                        d = P[b] - P[a]
                        L = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
                        dv = (V[b] - V[a]) * 0.13 * (1 - L / 0.34) + d / L * np.clip((L - 0.17) * 1.3, -0.24, 0.025)
                        many = np.maximum(1.0, np.bincount(pairs.ravel(), minlength=len(P)) / 7.0)[:, None]
                        for k in range(3):
                            V[:, k] += (np.bincount(a, dv[:, k], len(P)) - np.bincount(b, dv[:, k], len(P))) / many[:, 0]
                V[:, 1] -= HEAVY * dt
                V *= 1 - 0.35 * dt
                P = P + V * dt
                down = P[:, 1] < 0.06
                if down.any():
                    film.add(P[down, 0], P[down, 2], (R[down] / 0.075) ** 3 * 0.058)
                    hard = np.flatnonzero(down)[np.abs(V[down, 1]) > 12]
                    for j in hard[rng.random(len(hard)) < 0.10]:
                        spray.append((t, 0.16 + 0.14 * rng.random(), P[j, 0], 0.1, P[j, 2], V[j, 0] * 0.3 + rng.normal(0, 2.5), rng.uniform(3, 8), V[j, 2] * 0.3 + rng.normal(0, 2.5), 0.03 + 0.03 * rng.random()))
                    P, V, R = P[~down], V[~down], R[~down]
            film.step(dt)
        rows = []
        if len(P):
            half = film.half
            lo = np.maximum(P.min(0) - 0.5, (-half, 0.0, -half))
            hi = np.minimum(P.max(0) + 0.5, (half, high, half))
            shape = tuple(np.maximum(3, np.ceil((hi - lo) / CELL).astype(int) + 1))
            near = np.array([len(q) for q in cKDTree(P).query_ball_point(P, 0.30)])
            D = _field(P, V, R * np.clip(0.62 + near / 16, 0, 1), lo, shape)  # what flies alone is a drop, not a lump
            A, T = _nets(D, 0.34, lo, CELL)
            if len(A):
                tree = cKDTree(P)
                _, near = tree.query(A)
                rows.append((A, T, V[near], np.zeros(len(A))))
        A, T = film.mesh()
        if len(A):
            rows.append((A, T, np.zeros((len(A), 3)), np.ones(len(A))))  # the last number tells the film from what flies
        frames.append(rows)
        if say:
            say((frame + 1, total))
    size = np.array([wide + 1.0, high + 1.0, wide + 1.0])
    low = np.array([-size[0] / 2, -0.5, -size[2] / 2])
    A, U, F, T, a, b = [], [], [], [], [0], [0]
    for rows in frames:
        n, m = 0, 0
        for p, t, v, f in rows:
            A.append(p), U.append(v), F.append(f), T.append(t + n)
            n += len(p)
            m += len(t)
        a.append(a[-1] + n)
        b.append(b[-1] + m)
    cat = lambda q, w, k: np.concatenate(q) if q else np.zeros((0, w) if w > 1 else 0, k)
    return {"points": np.round(np.clip((cat(A, 3, float) - low) / size, 0, 1) * 65535).astype(np.uint16), "speeds": np.round(np.clip(cat(U, 3, float), -320, 320) * 100).astype(np.int16), "foam": np.round(cat(F, 1, float) * 255).astype(np.uint8),
            "triangles": cat(T, 3, np.int64).astype(np.uint32), "pointStart": np.array(a), "triangleStart": np.array(b), "drops": np.array(spray, float).reshape(-1, 9), "low": low, "size": size, "level": np.array(0.0), "fps": np.array(float(fps)), "gravity": np.array(HEAVY), "thick": np.array(1)}


def write(path, wounds: str | list, **k) -> dict:
    rows = simulate(json.loads(wounds) if isinstance(wounds, str) else wounds, **k)
    np.savez_compressed(path, **rows)
    d = np.diff(rows["triangleStart"])
    return {"solver": "flame blood", "frames": len(d), "fps": int(rows["fps"]), "mostTriangles": int(d.max()), "triangles": int(d.sum()), "drops": len(rows["drops"])}
