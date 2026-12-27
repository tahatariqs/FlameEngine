"""Turns looks that only exist in the offline renderer into ordinary meshes Roblox can show: glowing edges become thin strips,
simulated water becomes a short run of light meshes. Nothing here needs a shader in the game."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .core import digest

SOURCE = digest(Path(__file__).read_text("utf-8"))  # an edited builder never reuses an old mesh
EDGE_TRIANGLES, WATER_TRIANGLES, WATER_FRAMES = 9000, 5000, 24


def _part(P, N, T, color=(1.0, 1.0, 1.0), colors=None) -> dict:
    """A mesh part with one corner per vertex, in the same form every other Flame mesh has."""
    lo, hi = P.min(0), P.max(0)
    C = np.hstack([N, np.zeros((len(P), 2))])
    out = {"vertices": np.round(P, 4).tolist(), "corners": np.round(C, 3).tolist(), "triangles": [[[int(i), int(i)] for i in t] for t in T], "slots": [0] * len(T),
           "size": (hi - lo).tolist(), "min": lo.tolist(), "max": hi.tolist(), "color": list(color)}
    if colors is not None:
        out["colors"] = np.round(colors, 3).tolist()
    return out


def edge_strips(part: dict, width: float, degrees=24.0, most=EDGE_TRIANGLES) -> dict | None:
    """A low ridge of light along every hard edge of a mesh part."""
    V = np.asarray(part["vertices"], float)
    F = np.asarray(part["triangles"], int)[:, :, 0]
    span = float(np.ptp(V, axis=0).max()) or 1.0
    _, first, same = np.unique(np.round(V / span * 20000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    V, F = V[first], same.ravel()[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    around: dict[tuple, list[int]] = {}
    for i, f in enumerate(F.tolist()):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            around.setdefault((min(a, b), max(a, b)), []).append(i)
    limit = math.cos(math.radians(degrees))
    hard = [(float(np.linalg.norm(V[a] - V[b])), a, b, fs) for (a, b), fs in around.items() if len(fs) == 1 or min(float(n[fs[0]] @ n[g]) for g in fs[1:]) < limit]
    hard.sort(key=lambda e: -e[0])
    P, N, T, count = [], [], [], 0
    for length, a, b, fs in hard:
        if length < 1e-6 or count + 2 * len(fs) > most:
            continue
        along = (V[b] - V[a]) / length
        up = n[fs].sum(0)
        up = up / (np.linalg.norm(up) or 1.0)
        w = min(width, length * 0.6)
        for f in fs:
            mid = V[F[f]].mean(0) - (V[a] + V[b]) / 2
            side = mid - along * (mid @ along)
            side /= np.linalg.norm(side) or 1.0
            k, lift = len(P), n[f] * w * 0.10
            P += [V[a] + up * w * 0.3, V[b] + up * w * 0.3, V[b] + side * w + lift, V[a] + side * w + lift]
            N += [up, up, n[f], n[f]]
            q = np.cross(P[k + 1] - P[k], P[k + 2] - P[k])
            T += [(k, k + 1, k + 2), (k, k + 2, k + 3)] if q @ n[f] > 0 else [(k, k + 2, k + 1), (k, k + 3, k + 2)]
            count += 2
    return _part(np.array(P), np.array(N), T) if T else None


def edge_mesh(mesh: dict, width: float) -> dict[str, dict]:
    """The strips for every part of a mesh or prepared fracture, by the same part names. Parts that already glow need none."""
    parts = mesh["parts"] if "parts" in mesh else {p["id"]: p for p in mesh["pieces"]}
    share = EDGE_TRIANGLES * 2 // max(1, len(parts))
    out = {k: edge_strips(p, width, most=min(EDGE_TRIANGLES, max(200, share))) for k, p in parts.items() if not k.startswith("glow")}
    return {k: v for k, v in out.items() if v}


def edge_widths(plan: dict, meshes: dict[str, dict]) -> dict[str, float]:
    """How wide the strips of each mesh must be, in the mesh's own units, for the layers of this effect that light its edges."""
    seen: dict[str, list[float]] = {}
    for l in plan["layers"]:
        if "edgeGlow" not in l.get("tracks", {}):
            continue
        for a in [l.get("asset"), *(l.get("variants") or [])]:
            m = meshes.get(a)
            if m is None:
                continue
            big = max(max(p["size"]) for p in (m["parts"].values() if "parts" in m else m["pieces"])) or 1.0
            if "pieces" in l and l["kind"] != "fracture":
                k = float(np.median([max(q["s"]) for q in l["pieces"]] or [1.0])) / big
            elif l["kind"] == "fracture":
                k = l.get("scale", 1)
            else:
                from .curves import sample
                k = float(np.max(np.abs(sample(l["tracks"]["size"], (l["start"] + l["finish"]) / 2))))
            seen.setdefault(a, []).append(1.6 * l["edgeWidth"] / max(k, 1e-6))
    return {a: float(np.median(w)) for a, w in seen.items()}


def _thin(P, colors, T, most):
    """Joins neighbouring points until few enough triangles are left."""
    span = float(np.ptp(P, axis=0).max()) or 1.0
    cell = span / 50
    for step in range(12):
        q = np.floor(P / cell).astype(np.int64)
        _, ix, n = np.unique(q, axis=0, return_inverse=True, return_counts=True)
        ix = ix.ravel()
        t = ix[T]
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
        if len(t):
            _, keep = np.unique(np.sort(t, 1), axis=0, return_index=True)
            t = t[np.sort(keep)]
        if len(t) <= most and (len(t) > 0.7 * most or step > 5 or len(t) >= 0.7 * len(T)):
            mean = lambda A: np.stack([np.bincount(ix, A[:, i], len(n)) for i in range(A.shape[1])], 1) / n[:, None]
            used, t2 = np.unique(t, return_inverse=True)
            return mean(P)[used], mean(colors)[used], t2.reshape(-1, 3)
        cell *= min(1.5, max(0.5, math.sqrt(max(len(t), 1) / (0.85 * most))))
    return P[:0], colors[:0], T[:0]


def water_look(plan: dict, asset: str) -> dict:
    """Colours of a simulated liquid in this effect, from the first layer that shows it: they are painted into its points."""
    from .curves import sample
    l = next((l for l in plan["layers"] if l["kind"] == "liquid" and l["asset"] == asset), None)
    if not l:
        return {}
    at = lambda k: [round(float(v), 4) for v in sample(l["tracks"][k], l["start"])]
    deep, mid = at("deepColor"), at("midColor")
    return {"deep": [round((x + y) / 2, 4) for x, y in zip(deep, mid)], "light": at("lightColor"), "foam": at("foamColor"), **({"facets": l["facets"], "size": l.get("size", 1.0)} if l.get("facets") else {})}


def _facets(P, C, t, color) -> tuple:
    """Every triangle on its own, flat and in one colour."""
    f = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
    f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
    return P[t].reshape(-1, 3), np.repeat(f, 3, 0), np.arange(3 * len(t)).reshape(-1, 3).tolist(), color, np.repeat(C[t].mean(1), 3, 0)


def _cubes(P, C, t, size, color) -> dict:
    from .game import cube, cubes
    V, N, W, F = cubes(P, t, C[t], cube(size) / size)
    return _part(V, N, F.tolist(), color, W)


def water_meshes(path, deep=(0.02, 0.16, 0.36), light=(0.42, 0.86, 0.96), foam=(0.95, 1.0, 1.0), frames=WATER_FRAMES, most=WATER_TRIANGLES, facets=None, size=1.0) -> dict:
    """{"parts": {"f00": ..}, "times": [..]}: simulated water as a run of light meshes, painted by depth and foam in vertex colours."""
    from .liquid import load
    w = load(path)
    n = len(w["frames"])
    even = 1.0
    if w["thick"]:  # blood: dark, wet, and nearly all of it happens at the beginning
        deep, light, foam, even = (0.10, 0.004, 0.010), (0.42, 0.016, 0.026), (0.17, 0.006, 0.012), 1.7
    pick = sorted({round((i / max(1, frames - 1)) ** even * (n - 1)) for i in range(min(frames, n))})
    parts, times = {}, []
    top = max(float(f[0][:, 1].max()) for f in w["frames"]) or 1.0
    for i in pick:
        A, T = w["frames"][i]
        if len(T) < 8 or not np.ptp(A[:, 1]):
            continue
        h = np.clip(A[:, 1:2] / top, 0, 1) ** 0.6
        c = np.array(deep) * (1 - h) + np.array(light) * h
        f = np.clip(A[:, 9:10] * 1.5, 0, 1)
        if w["void"]:  # black as night; only what is thin or turned up catches a little of its own light
            c = np.array(deep) * 0.5 + np.array(light) * (0.10 * np.clip(A[:, 4:5], 0, 1) ** 2)
        P, C, t = _thin(A[:, :3].astype(float), c * (1 - f) + np.array(foam) * f, T, min(most, 1500) if facets == "flat" else most)
        if len(t) < 4:
            continue
        g = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        N = np.stack([np.bincount(t.ravel(), np.repeat(g[:, k], 3), len(P)) for k in range(3)], 1)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        parts[f"f{len(times):02d}"] = _part(*_facets(P, C, t, light)) if facets == "flat" else _cubes(P, C, t, size, light) if facets else _part(P, N, t.tolist(), light, C)
        times.append(round(i / w["fps"], 4))
    return {"parts": parts, "times": times, **({"look": "void"} if w["void"] else {}), **({"facets": facets, "size": size} if facets else {})}


def lighter(run: dict, frames=12, most=900) -> dict:
    """The same run small enough for a script: fewer moments and fewer, larger triangles. Parts keep their names, so `f07` is still the seventh moment."""
    names = list(run["parts"])
    pick = sorted({round(i * (len(names) - 1) / max(1, frames - 1)) for i in range(min(frames, len(names)))})
    out = {}
    for i in pick:
        q = run["parts"][names[i]]
        P, C, t = _thin(np.array(q["vertices"], float), np.array(q["colors"], float), np.array(q["triangles"], int)[:, :, 0], most)
        if len(t) < 4:
            continue
        g = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        N = np.stack([np.bincount(t.ravel(), np.repeat(g[:, k], 3), len(P)) for k in range(3)], 1)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        if run.get("facets") == "cubes":
            t = np.array(q["triangles"], int)[:, :, 0]
            out[names[i]] = _cubes(np.array(q["vertices"], float), np.array(q["colors"], float), t, run["size"] / 1.8, q["color"])
            continue
        out[names[i]] = _part(*_facets(P, C, t, q["color"])) if run.get("facets") else _part(P, N, t.tolist(), q["color"], C)
    return {"parts": out}
