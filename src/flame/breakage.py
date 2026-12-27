"""Break any finished mesh into pieces that fit together: a clock, a mask, a statue, a shield. No Blender needed."""
from __future__ import annotations

import numpy as np

from .glb import topology, weld
from .rng import stream

VERSION = "2"


def _corners(part: dict) -> tuple[np.ndarray, np.ndarray]:
    """(triangles, 3 corners, position + normal + uv) and one slot per triangle."""
    P, C, T = np.asarray(part["vertices"], float), np.asarray(part["corners"], float), np.asarray(part["triangles"], int)
    return np.concatenate([P[T[..., 0]], C[T[..., 1]]], 2), np.asarray(part.get("slots") or [0] * len(T), int)


def _finer(D: np.ndarray, S: np.ndarray, edge: float, limit: int = 90_000) -> tuple[np.ndarray, np.ndarray]:
    """Cut long triangles in half until a break line through them looks torn and not like a staircase."""
    for _ in range(14):
        L = np.linalg.norm(D[:, [1, 2, 0], :3] - D[:, :, :3], axis=2)
        k, far = L.argmax(1), L.max(1) > edge
        if not far.any() or len(D) + far.sum() > limit:
            break
        t, i = D[far], np.arange(int(far.sum()))
        a, b, c = t[i, k[far]], t[i, (k[far] + 1) % 3], t[i, (k[far] + 2) % 3]
        m = (a + b) / 2
        D = np.concatenate([D[~far], np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
        S = np.concatenate([S[~far], S[far], S[far]])
    return D, S


def solid(q: dict, thick: float) -> dict:
    """Gives a torn-off piece of skin a back and a rim, so that it is a closed body and not a hollow shell seen from behind.
    `skin` counts the triangles that were there before; they come first."""
    P, C, T = np.asarray(q["vertices"], float), np.asarray(q["corners"], float), np.asarray(q["triangles"], int)
    F, n = T[..., 0], len(T)
    every = np.arange(3 * n)
    nxt = every // 3 * 3 + (every + 1) % 3
    ends, far = F.ravel(), F.ravel()[nxt]  # half-edge i runs from corner i of the flat list to the next one of its triangle
    lo, hi = np.minimum(ends, far), np.maximum(ends, far)
    order = np.lexsort((hi, lo))
    starts = np.flatnonzero(np.r_[True, (lo[order][1:] != lo[order][:-1]) | (hi[order][1:] != hi[order][:-1])])
    count = np.diff(np.r_[starts, len(order)])
    pair, two = np.full(3 * n, -1), starts[count == 2]
    a, b = order[two], order[two + 1]
    ok = ends[a] != ends[b]  # the two faces run the shared edge in opposite directions, as neighbours on one skin do
    pair[a[ok]], pair[b[ok]] = b[ok], a[ok]
    if (pair >= 0).all():
        return {**q, "skin": n}
    # Faces that hang together around a point share it; where skins only touch in a point, each gets its own.
    own, a = every, np.flatnonzero(pair >= 0)
    x, y = np.r_[a, nxt[a]], np.r_[nxt[pair[a]], pair[a]]
    while True:
        m, new = np.minimum(own[x], own[y]), own.copy()
        np.minimum.at(new, x, m)
        np.minimum.at(new, y, m)
        new = new[new]
        if (new == own).all():
            break
        own = new
    ids, V = np.unique(own, return_inverse=True)
    pos, tri = P[ends[ids]], V.reshape(n, 3)
    face, N = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]]), np.zeros_like(pos)
    for k in range(3):
        np.add.at(N, tri[:, k], face)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    m, c, back, edge = len(pos), len(C), C.copy(), np.flatnonzero(pair < 0)
    back[:, :3] *= -1
    e0, e1 = V[edge], V[nxt[edge]]
    side = np.cross(pos[e1] - pos[e0], N[e0] + N[e1])
    far = np.linalg.norm(side, axis=1, keepdims=True)
    side = np.where(far > 1e-9, side / np.maximum(far, 1e-12), (0.0, 1.0, 0.0))  # a rim without a direction would be drawn black
    uv, k = C[T.reshape(-1, 2)[:, 1]][:, 3:], len(edge)
    r0, r1 = 2 * c + np.arange(k), 2 * c + k + np.arange(k)
    tris = np.concatenate([np.stack([tri, T[..., 1]], 2), np.stack([tri[:, ::-1] + m, T[:, ::-1, 1] + c], 2),
                           np.stack([np.c_[e1, r1], np.c_[e0, r0], np.c_[e0 + m, r0]], 1), np.stack([np.c_[e1, r1], np.c_[e0 + m, r0], np.c_[e1 + m, r1]], 1)]).tolist()
    P2 = np.round(np.concatenate([pos, pos - N * thick]), 5)
    lo, hi = P2.min(0), P2.max(0)
    corners = np.round(np.concatenate([C, back, np.c_[side, uv[edge]], np.c_[side, uv[nxt[edge]]]]), 4)
    return {**q, "skin": n, "vertices": P2.tolist(), "corners": corners.tolist(), "triangles": tris, "slots": [*q["slots"], *[0] * (n + 2 * k)], "min": lo.tolist(), "max": hi.tolist(), "size": np.round(hi - lo, 5).tolist(), "topology": topology(P2, tris)}


def _kept(D: np.ndarray, S: np.ndarray, n: np.ndarray, d: float) -> tuple[np.ndarray, np.ndarray]:
    """The part of a skin on the side of a plane where p . n <= d, cut clean through its triangles."""
    h = d - D[..., :3] @ n
    inside = h > 1e-7
    k = inside.sum(1)
    if (k == 3).all():
        return D, S
    out, slots = [D[k == 3]], [S[k == 3]]
    for many in (1, 2):
        m = k == many
        if not m.any():
            continue
        t, g, i = D[m], h[m], np.arange(int(m.sum()))
        a = (inside[m] if many == 1 else ~inside[m]).argmax(1)  # the corner that stands alone
        A, B, C = (t[i, (a + j) % 3] for j in range(3))
        ga, gb, gc = (g[i, (a + j) % 3][:, None] for j in range(3))
        ab, ac = A + (B - A) * (ga / (ga - gb)), A + (C - A) * (ga / (ga - gc))
        out += [np.stack([A, ab, ac], 1)] if many == 1 else [np.stack([ab, B, C], 1), np.stack([ab, C, ac], 1)]
        slots += [S[m]] * many
    D, S = np.concatenate(out), np.concatenate(slots)
    big = np.linalg.norm(np.cross(D[:, 1, :3] - D[:, 0, :3], D[:, 2, :3] - D[:, 0, :3]), axis=1) > 1e-9
    return D[big], S[big]


def shatter(parts: dict, cells: int, seed: int, clean: bool = False) -> dict:
    """Pieces in the shape Flame's prepared cuts have. Parts called glow-* stay the glowing side of every piece. `clean` = they break along
    straight edges, as ice, glass and crystal do, instead of torn ones."""
    r, D, S, colour = stream(seed, "shatter"), [], [], None
    for name, part in parts.items():
        d, s = _corners(part)
        D.append(d)
        S.append(np.full(len(d), 1) if name.startswith("glow") else np.minimum(s, 1))
        colour = colour or (None if name.startswith("glow") else part.get("color"))
    D, S = np.concatenate(D), np.concatenate(S)
    lo, hi = D[..., :3].min((0, 1)), D[..., :3].max((0, 1))
    size = np.maximum(hi - lo, 1e-3)
    flat = int(size.argmin())
    area = float(np.linalg.norm(np.cross(D[:, 1, :3] - D[:, 0, :3], D[:, 2, :3] - D[:, 0, :3]), axis=1).sum() / 2)
    whole = D, S
    D, S = _finer(D, S, max(0.12 * np.sqrt(area / cells), float(size.max()) / 160))
    mid = D[..., :3].mean(1)
    w = np.linalg.norm(np.cross(D[:, 1, :3] - D[:, 0, :3], D[:, 2, :3] - D[:, 0, :3]), axis=1)
    seeds = [mid[r.choice(len(mid), p=w / w.sum())]]
    while len(seeds) < cells:  # spread over the surface, but unevenly: a few large pieces, many small ones
        q = mid[r.choice(len(mid), 7, p=w / w.sum())]
        far = np.linalg.norm(q[:, None] - np.array(seeds)[None], axis=2).min(1)
        seeds.append(q[int(far.argmax()) if r.random() < 0.6 else int(r.integers(7))])
    seeds = np.array(seeds)
    rough = 0.10 * float(np.sqrt(area / cells))
    wob = np.stack([np.sin(mid @ r.normal(size=3) / max(rough * 2.2, 1e-6) + r.uniform(0, 6)) for _ in range(3)], 1) * rough
    own = ((mid + wob)[:, None] - seeds[None]).__pow__(2).sum(2).argmin(1) if len(mid) * cells < 4_000_000 else np.concatenate([((m[:, None] - seeds[None]) ** 2).sum(2).argmin(1) for m in np.array_split(mid + wob, 16)])
    out = []
    for i in range(cells):
        if clean:
            d, s = whole
            for j in np.argsort(((seeds - seeds[i]) ** 2).sum(1))[1:]:
                n = seeds[j] - seeds[i]
                if len(d) and n @ n > 1e-12:
                    d, s = _kept(d, s, n, float(n @ (seeds[i] + seeds[j]) / 2))
        else:
            d, s = D[own == i], S[own == i]
        if not len(d):
            continue
        a, b = d[..., :3].min((0, 1)), d[..., :3].max((0, 1))
        c = (a + b) / 2
        V = d[..., :3].reshape(-1, 3) - c
        q = weld(V, d[..., 3:].reshape(-1, d.shape[2] - 3), np.arange(len(V)).reshape(-1, 3), s)
        q = solid(q, min(0.16 * float(np.sqrt(area / cells)), 0.3 * float(size[flat])))
        half = "upper" if len(out) % 2 else "lower"
        out.append({**q, "color": colour or [0.7, 0.7, 0.72], "id": f"{half}-{i + 1}", "half": half, "center": [round(float(x), 5) for x in c], "volume": round(float(np.prod(np.maximum(b - a, 0.05 * size.max()))), 5)})
    n = [0.0, 0.0, 0.0]
    n[flat] = 1.0
    out.sort(key=lambda q: -q["volume"])
    total = sum(q["volume"] for q in out)
    return {"pieces": out, "planeNormal": n, "wholeVolume": round(total, 5), "pieceVolume": round(total, 5), "volumeError": 0.0, "volumeScale": round(12 * out[0]["volume"], 5)}
