"""Break any finished mesh into pieces that fit together: a clock, a mask, a statue, a shield. No Blender needed."""
from __future__ import annotations

import numpy as np

from .glb import weld
from .rng import stream

VERSION = "1"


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


def shatter(parts: dict, cells: int, seed: int) -> dict:
    """Pieces in the shape Flame's prepared cuts have. Parts called glow-* stay the glowing side of every piece."""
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
        d, s = D[own == i], S[own == i]
        if not len(d):
            continue
        a, b = d[..., :3].min((0, 1)), d[..., :3].max((0, 1))
        c = (a + b) / 2
        V = d[..., :3].reshape(-1, 3) - c
        q = weld(V, d[..., 3:].reshape(-1, d.shape[2] - 3), np.arange(len(V)).reshape(-1, 3), s)
        half = "upper" if len(out) % 2 else "lower"
        out.append({**q, "color": colour or [0.7, 0.7, 0.72], "id": f"{half}-{i + 1}", "half": half, "center": [round(float(x), 5) for x in c], "volume": round(float(np.prod(np.maximum(b - a, 0.05 * size.max()))), 5)})
    n = [0.0, 0.0, 0.0]
    n[flat] = 1.0
    out.sort(key=lambda q: -q["volume"])
    total = sum(q["volume"] for q in out)
    return {"pieces": out, "planeNormal": n, "wholeVolume": round(total, 5), "pieceVolume": round(total, 5), "volumeError": 0.0, "volumeScale": round(12 * out[0]["volume"], 5)}
