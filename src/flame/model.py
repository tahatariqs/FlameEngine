"""Realistic models in the preview: a car, a gun, a vault door as a .glb with its pictures (colour, dents, roughness, metal). `s.model(...)` places one, `s.car(...)`, `s.gun(...)` and `s.wreck(...)` also find out where its
wheels, its lamps and its muzzle are. The model itself is the game's: the film shows it, the effect that ships only holds a place for it."""
from __future__ import annotations

import io
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .core import FlameError
from .glb import read

VERSION = 5
BIG = 2048  # no picture larger than this


def _picture(doc, blob, tex) -> Image.Image | None:
    if tex is None:
        return None
    t = doc["textures"][tex["index"]]
    src = t.get("source", t.get("extensions", {}).get("EXT_texture_webp", {}).get("source"))
    q = doc["images"][src]
    if "bufferView" not in q:
        return None
    v = doc["bufferViews"][q["bufferView"]]
    a = v.get("byteOffset", 0)
    try:
        im = Image.open(io.BytesIO(blob[a:a + v["byteLength"]]))
        im.load()
    except OSError:
        return None
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
    return im if max(im.size) <= BIG else im.resize([max(1, round(x * BIG / max(im.size))) for x in im.size], Image.LANCZOS)


def _shine(doc, blob, g) -> tuple[Image.Image | None, Image.Image | None, list, float, float]:
    """The older way to say it (diffuse, specular, glossiness) in the words of today: (colour, roughness and metal, factor, rough, metal)."""
    d, sg = _picture(doc, blob, g.get("diffuseTexture")), _picture(doc, blob, g.get("specularGlossinessTexture"))
    f, spec, gloss = g.get("diffuseFactor", [1, 1, 1, 1]), g.get("specularFactor", [1, 1, 1]), g.get("glossinessFactor", 1.0)
    if sg is None:
        m = 1.0 if max(spec) > 0.4 and max(f[:3]) < 0.3 and d is None else 0.0
        return d, None, [*spec, f[3]] if m else f, 1 - gloss, m
    s = np.asarray(sg.convert("RGBA"), np.float32) / 255
    k = (s[..., :3] * np.array(spec, np.float32)).max(-1)
    metal = np.clip((k - 0.22) / 0.25, 0, 1)
    rough = 1 - s[..., 3] * gloss
    if d is not None:
        c = np.asarray(d.convert("RGBA").resize(sg.size, Image.LANCZOS), np.float32) / 255
        c[..., :3] = c[..., :3] * (1 - metal[..., None]) + np.maximum(c[..., :3], s[..., :3]) * metal[..., None]
        d = Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    mr = np.dstack([np.zeros_like(rough), rough, metal])
    return d, Image.fromarray((mr * 255 + 0.5).astype(np.uint8), "RGB"), f, 1.0, 1.0


def _posed(doc, acc, at: float) -> list[dict]:
    """The nodes as its own animation has them at a moment: a door that is modelled open can stand there closed."""
    nodes = [dict(n) for n in doc["nodes"]]
    for a in doc.get("animations", []):
        for c in a["channels"]:
            s, k, i = a["samplers"][c["sampler"]], c["target"]["path"], c["target"].get("node")
            if i is None or k == "weights":
                continue
            T, V = acc(s["input"]).ravel(), acc(s["output"]).astype(float)
            if s.get("interpolation") == "CUBICSPLINE":
                V = V[1::3]
            nodes[i][k] = V[int(np.argmin(np.abs(T - at)))].tolist()
    return nodes


def closed(src: Path) -> float | None:
    """The second of its own animation at which a model takes up the least room: a door that is modelled open, shut. None when nothing in it moves."""
    doc, _, acc, local = read(src, 256 << 20)
    times = [acc(s["input"]).ravel() for a in doc.get("animations", []) for s in a["samplers"]]
    if not times:
        return None
    top = max(float(t.max()) for t in times)
    some = {}  # a few corners of every part, and the bone each hangs on
    for i, n in enumerate(doc["nodes"]):
        for pr in doc["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            at = pr["attributes"]
            P = acc(at["POSITION"]).astype(float)
            pick = np.linspace(0, len(P) - 1, min(len(P), 160)).astype(int)
            P, bones = np.c_[P[pick], np.ones(len(pick))], None
            if "skin" in n and "JOINTS_0" in at:
                sk = doc["skins"][n["skin"]]
                back = acc(sk["inverseBindMatrices"]).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1) if "inverseBindMatrices" in sk else np.repeat(np.eye(4)[None], len(sk["joints"]), 0)
                J, w = acc(at["JOINTS_0"])[pick].astype(int), acc(at["WEIGHTS_0"])[pick]
                own = J[np.arange(len(J)), w.argmax(1)]
                P, bones = np.einsum("nij,nj->ni", back[own], P), np.array(sk["joints"])[own]
            some.setdefault(i, []).append((P, bones))

    def room(at):
        nodes, place = _posed(doc, acc, at), {}

        def walk(i, parent, depth=0):
            place[i] = parent @ local(nodes[i])
            for c in nodes[i].get("children", []) if depth < 64 else ():
                walk(c, place[i], depth + 1)
        for r in doc["scenes"][doc.get("scene", 0)]["nodes"]:
            walk(r, np.eye(4))
        P = np.vstack([p @ place[i].T if b is None else np.einsum("nij,nj->ni", np.stack([place[k] for k in b]), p) for i, parts in some.items() if i in place for p, b in parts])[:, :3]
        return round(float(np.prod(P.max(0) - P.min(0))), 6)
    return min((round(top * i / 40, 3) for i in range(41)), key=room)


def prepare(src: Path, to: Path, pose: float | None = None) -> dict:
    """Reads a .glb once and leaves what the renderer wants: triangles by part and material in one .npz, the pictures as files."""
    doc, blob, acc, local = read(src, 256 << 20)
    pieces, arrays = [], {}
    if pose is not None:
        doc["nodes"] = _posed(doc, acc, pose)
    place = {}

    def walk(i, parent, depth=0):
        if depth <= 64:
            place[i] = parent @ local(doc["nodes"][i])
            for c in doc["nodes"][i].get("children", []):
                walk(c, place[i], depth + 1)

    for r in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))

    def skinned(n, at, P):
        """Where the bones have every corner, and the name of the bone it hangs on most."""
        s = doc["skins"][n["skin"]]
        back = acc(s["inverseBindMatrices"]).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1) if "inverseBindMatrices" in s else np.repeat(np.eye(4)[None], len(s["joints"]), 0)
        B = np.stack([place.get(j, np.eye(4)) for j in s["joints"]]) @ back
        J, w = acc(at["JOINTS_0"]).astype(int), acc(at["WEIGHTS_0"]).astype(float)
        w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
        return np.einsum("nk,nkij->nij", w, B[J]), doc["nodes"][s["joints"][int(np.bincount(J.ravel(), w.ravel()).argmax())]].get("name", "")

    def visit(i, parent, above, depth=0):
        if depth > 64:
            raise FlameError("The node tree is too deep or loops.", "invalid-mesh", str(src))
        n = doc["nodes"][i]
        m, names = parent @ local(n), [*above, n.get("name", "")]
        for pr in doc["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            at = pr["attributes"]
            if pr.get("mode", 4) != 4 or "KHR_draco_mesh_compression" in pr.get("extensions", {}):
                continue
            P, bone, M = acc(at["POSITION"]).astype(float), "", None
            if "skin" in n and "JOINTS_0" in at:
                M, bone = skinned(n, at, P)
                P = np.einsum("nij,nj->ni", M[:, :3, :3], P) + M[:, :3, 3]
            else:
                P = P @ m[:3, :3].T + m[:3, 3]
            ix = acc(pr["indices"]).ravel().astype(int) if "indices" in pr else np.arange(len(P))
            ix = ix[: len(ix) // 3 * 3]
            if M is None and np.linalg.det(m[:3, :3]) < 0:
                ix = ix.reshape(-1, 3)[:, ::-1].ravel()
            Q = P[ix]
            if "NORMAL" in at:
                N = acc(at["NORMAL"]).astype(float)
                N = np.einsum("nij,nj->ni", M[:, :3, :3], N) if M is not None else N @ np.linalg.inv(m[:3, :3])
                N = N[ix]
            else:
                a, b, c = Q[0::3], Q[1::3], Q[2::3]
                N = np.repeat(np.cross(b - a, c - a), 3, 0)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            U = acc(at["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in at else np.zeros((len(P), 2))
            if "TEXCOORD_0" in at and doc["accessors"][at["TEXCOORD_0"]].get("normalized"):
                U = U / np.iinfo(acc(at["TEXCOORD_0"]).dtype).max
            U = U[ix]
            arrays[f"p{len(pieces)}"] = np.hstack([Q, N, U]).astype(np.float32)
            pieces.append({"name": "/".join(q for q in [*names[-4:], bone] if q), "material": pr.get("material", -1), "low": Q.min(0).tolist(), "high": Q.max(0).tolist(), "triangles": len(ix) // 3})
        for c in n.get("children", []):
            visit(c, m, names, depth + 1)

    for r in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(r, np.eye(4), [])
    if re.search(COPTER, src.stem, re.I):
        pieces, arrays = _rotors(pieces, arrays)
    if not pieces:
        raise FlameError(f"{src.name} has no triangles Flame can read.", "invalid-mesh", str(src), "Export it as a plain .glb, without Draco compression.")
    materials = []
    for i, m in enumerate([*doc.get("materials", []), {}]):  # the last one is for parts without any
        q, x = m.get("pbrMetallicRoughness", {}), m.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness")
        if x:
            color, mr, f, rough, metal = _shine(doc, blob, x)
        else:
            color, mr = _picture(doc, blob, q.get("baseColorTexture")), _picture(doc, blob, q.get("metallicRoughnessTexture"))
            f, rough, metal = q.get("baseColorFactor", [1, 1, 1, 1] if color else [0.7, 0.7, 0.7, 1]), q.get("roughnessFactor", 1.0 if mr else 0.6), q.get("metallicFactor", 1.0 if mr else 0.0)
        out = {"name": m.get("name", ""), "color": [round(float(v), 4) for v in f], "rough": round(float(rough), 3), "metal": round(float(metal), 3), "glass": m.get("alphaMode") == "BLEND", "cut": m.get("alphaMode") == "MASK", "emits": m.get("emissiveFactor", [0, 0, 0])}
        for k, im in (("map", color), ("shine", mr), ("bumps", _picture(doc, blob, m.get("normalTexture")))):
            if im is not None:
                out[k] = f"{i}-{k}.png"
                (im if k == "map" else im.convert("RGB")).save(to / out[k], compress_level=1)
        if out["glass"] and f[3] > 0.98 and color is not None and (color.mode != "RGBA" or np.asarray(color)[..., 3].min() > 250):
            out["glass"] = False
        if out["glass"] and f[3] > 0.98 and color is not None and np.mean(np.asarray(color)[..., 3] > 250) > 0.8:  # a solid thing with a few clear spots, exported as if it were glass
            out |= {"glass": False, "cut": True}
        materials.append(out)
    np.savez(to / "model.npz", **arrays)
    low, high = np.min([p["low"] for p in pieces], 0).tolist(), np.max([p["high"] for p in pieces], 0).tolist()
    info = {"pieces": pieces, "materials": materials, "low": low, "high": high, "triangles": sum(p["triangles"] for p in pieces)}
    (to / "model.json").write_text(json.dumps(info, separators=(",", ":")), "utf-8")
    return info


COPTER = r"heli|chopper|copter|black ?hawk|apache|huey|[mua]h[-_ ]?\d"


def islands(P: np.ndarray) -> np.ndarray:
    """For every triangle, which connected piece of a mesh it belongs to."""
    _, at = np.unique(np.round(P / max(float(np.ptp(P, 0).max()), 1e-9), 5), axis=0, return_inverse=True)
    T = at.reshape(-1, 3)
    label = np.arange(at.max() + 1)
    while True:
        low = label[T].min(1)
        new = label.copy()
        np.minimum.at(new, T.ravel(), np.repeat(low, 3))
        new = new[new]
        if (new == label).all():
            return label[T[:, 0]]
        label = new


def _rotors(pieces: list, arrays: dict) -> tuple[list, dict]:
    """The blades of a helicopter are taken out of the parts they were exported with: "flame-rotor" and "flame-tail-rotor". `s.helicopter` shows them turning."""
    lo, hi = np.min([p["low"] for p in pieces], 0), np.max([p["high"] for p in pieces], 0)
    size, out, new, hub = hi - lo, [], {}, None
    for i, p, find in [(i, p, find) for find in (True, False) for i, p in enumerate(pieces)]:  # the big rotor first: the small one is far away from it
        V = arrays[f"p{i}"]
        T = V[:, :3].reshape(-1, 3, 3)
        which = islands(V[:, :3])
        ids, back = np.unique(which, return_inverse=True)
        a = np.stack([np.full(len(ids), np.inf)] * 3, 1)
        b = -a
        np.minimum.at(a, back, T.min(1))
        np.maximum.at(b, back, T.max(1))
        c, s = (a + b) / 2, b - a
        flat, small = np.maximum(s[:, 0], s[:, 2]), np.minimum(s[:, 0], s[:, 2])
        top = (c[:, 1] > lo[1] + 0.72 * size[1]) & (s[:, 1] < 0.12 * size[1]) & (flat > 0.16 * max(size[0], size[2]))
        if find:
            hub = [np.minimum(hub[0], a[top].min(0)), np.maximum(hub[1], b[top].max(0))] if hub and top.any() else [a[top].min(0), b[top].max(0)] if top.any() else hub
            continue
        mid = (hub[0] + hub[1]) / 2 if hub else (lo + hi) / 2
        far = (np.hypot(c[:, 0] - mid[0], c[:, 2] - mid[2]) > 0.5 * max(size[0], size[2])) & (c[:, 1] > lo[1] + 0.4 * size[1])
        tail = ~top & far & (small < 0.02 * max(size[0], size[2])) & (s[:, 1] > 0.10 * size[1]) & (s[:, 1] < 0.6 * size[1])
        for name, m in ((None, ~top & ~tail), ("flame-rotor", top), ("flame-tail-rotor", tail)):
            keep = np.repeat(m[back], 3)
            if keep.any():
                Q = V[keep]
                new[f"p{len(out)}"] = Q
                out.append({**p, "name": f"{p['name']}/{name}" if name else p["name"], "low": Q[:, :3].min(0).tolist(), "high": Q[:, :3].max(0).tolist(), "triangles": len(Q) // 3})
    return out, new


@lru_cache(8)
def load(folder: str) -> tuple[dict, dict]:
    f = Path(folder)
    with np.load(f / "model.npz") as z:
        return json.loads((f / "model.json").read_text("utf-8")), {k: z[k] for k in z.files}


def chosen(info: dict, only=None, without=None) -> list[int]:
    """The pieces whose name (or material) fits the words `only` and none of `without`: regular expressions, case does not matter."""
    text = [f"{p['name']} {info['materials'][p['material']]['name']}" for p in info["pieces"]]
    fits = lambda t, words: any(re.search(w, t, re.I) for w in ([words] if isinstance(words, str) else words))
    return [i for i, t in enumerate(text) if (only is None or fits(t, only)) and not (without and fits(t, without))]


def groups_cached(folder: str, ask: str):
    return _groups(folder, ask)


@lru_cache(64)
def _groups(folder: str, ask: str):
    return groups(folder, *json.loads(ask))


def groups(folder: str, only=None, without=None, bent=None) -> list[tuple[int, np.ndarray]]:
    """[(material, corners)] of a model, one for every material, and only the parts that were asked for. `bent` = [how much, turn, seed, crushed]: the same model after an explosion or a crash."""
    info, arrays = load(folder)
    by: dict[int, list] = {}
    for i in chosen(info, only, without):
        by.setdefault(info["pieces"][i]["material"] % len(info["materials"]), []).append(arrays[f"p{i}"])
    out = [(m, np.vstack(v)) for m, v in sorted(by.items())]
    if bent and bent[0] == "tyres":
        return tyres_gone(out)
    if without and any("wheel" in str(q) for q in without):
        out = hubs(info, arrays, out)
    if not bent or not (bent[0] or bent[3:]):
        return out
    every = np.vstack([v[:, :3] for _, v in out]) if out and bent[4:] else None
    return [(m, dented(v, info, *bent, box=every)) for m, v in out]


def _finer(T):
    """Every triangle in four, so that a flat door has something to bend."""
    T = T.reshape(-1, 3, 8)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.stack([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca], 1).reshape(-1, 8)


def crushed(P, lo, hi, crush) -> np.ndarray:
    """Corners of a car that ran into something: the side that struck is pushed in, the metal behind it folds up, spreads sideways and buckles; past that zone nothing moves. `crush` = [the way it was pushed in (x, y, z), how deep as a share of its length, how much deeper on its right side (-1 to 1)].
    The same place always goes to the same place. Twin of `crush` in runtime/roblox/Flame/VFX/Wreck.luau."""
    way, deep, skew = np.array(crush[:3], float) * (1, 0, 1), float(crush[3]), float(crush[4]) if len(crush) > 4 else 0.0
    way /= max(np.linalg.norm(way), 1e-9)
    side, mid, half = np.array([-way[2], 0, way[0]]), (lo + hi) / 2, (hi - lo) / 2
    long, wide, high = 2 * float(np.abs(way) @ half), 2 * float(np.abs(side) @ half), float(hi[1] - lo[1])
    q = P - mid
    s, x, y = q @ way / long + 0.5, q @ side / wide * 2, np.clip((P[:, 1] - lo[1]) / high, 0, 1)
    d = deep * np.clip(1 + skew * x, 0.15, 2.0)
    zone = np.minimum(0.9, 2.7 * d)
    u = np.clip(s / zone, 0, 1)
    near = 1 - u
    push = d * near ** 1.5  # the face comes in by `d`, the end of the zone stays
    fold = np.sin(u * 15.0 + 1.3 * x) * np.minimum(1, 4 * u) * near  # the panels fold like paper
    bulge = np.sin(np.pi * np.minimum(1, u * 1.15)) ** 2 * (u < 0.87)
    up = bulge * np.clip((y - 0.32) / 0.3, 0, 1) * (0.55 + 0.45 * np.cos(2.2 * x)) * deep * 0.85 + fold * 0.10 * deep * np.clip(y * 2, 0, 1)
    out = np.sign(x) * np.abs(x) ** 1.5 * (bulge * 0.42 + fold * 0.16) * deep
    return P + way * (push * long + fold * 0.10 * deep * long * 0.6)[:, None] + side * (out * long * 0.5)[:, None] + np.array([0, 1.0, 0]) * (up * long * 0.42)[:, None]


def hubs(info, arrays, out):
    """Behind a wheel that came off there is a flat disc, not the round lump that ends the axle of a model nobody was meant to see there: what stood inside the wheel is pressed flat."""
    new = [(m, v.copy()) for m, v in out]
    for i in chosen(info, WHEEL):
        P = arrays[f"p{i}"][:, :3]
        lo, hi = P.min(0), P.max(0)
        c, size = (lo + hi) / 2, hi - lo
        k = int(np.argmin(size))
        a, b = [q for q in range(3) if q != k]
        if size[a] < 0.5 * size[b] or size[b] < 0.5 * size[a]:
            continue
        out_ = 1.0 if c[k] > (np.array(info["low"]) + info["high"])[k] / 2 else -1.0
        flat = c[k] - out_ * 0.10 * size[k]
        for _, v in new:
            near = np.hypot(v[:, a] - c[a], v[:, b] - c[b]) < 0.40 * max(size[a], size[b])
            s = near & ((v[:, k] - flat) * out_ > 0) & ((v[:, k] - c[k]) * out_ < 0.8 * size[k])
            v[s, k] = flat
            v[s, 3:6] = 0
            v[s, 3 + k] = out_
    return new


def rests(P, heavy) -> tuple[float, float, float] | None:
    """How a stiff thing with the corners `P` comes to rest on flat ground when its weight is at `heavy`: (turn about X, turn about Z, how far down), small angles in degrees. It stands on three points, and its weight is between them."""
    from scipy.spatial import ConvexHull
    try:
        hull = ConvexHull(P)
    except Exception:
        return None
    for tri, plane in zip(hull.simplices, hull.equations):
        if plane[1] > -0.5:  # only what looks down
            continue
        a, b, c = P[tri][:, [0, 2]]
        m = np.column_stack([b - a, c - a])
        if abs(np.linalg.det(m)) < 1e-9:
            continue
        u, v = np.linalg.solve(m, np.array([heavy[0], heavy[2]]) - a)
        if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
            bx, bz, at = -plane[0] / plane[1], -plane[2] / plane[1], -plane[3] / plane[1]  # y = at + bx x + bz z
            return float(np.degrees(np.arctan(bz))), float(-np.degrees(np.arctan(bx))), float(-at)
    return None


def tyres_gone(out, left=0.34):
    """The wheels that stay on a car that burnt: the rubber is gone, a crust and some wire lie close round the rim, flat where it stands. Every wheel by itself, about its own axle."""
    every = np.vstack([v[:, :3] for _, v in out])
    mid = (every.min(0) + every.max(0)) / 2
    spread = np.ptp(every, 0)
    which = lambda P: sum(((P[:, a] > mid[a]) & (spread[a] > 1.6 * spread[1])).astype(int) * k for a, k in ((0, 1), (2, 2)))
    ids, new = which(every), [(m, v.copy()) for m, v in out]
    for i in np.unique(ids):
        P = every[ids == i]
        lo, hi = P.min(0), P.max(0)
        c, size = (lo + hi) / 2, hi - lo
        a, b = [q for q in range(3) if q != int(np.argmin(size))]  # the axle is its thin way
        R = max(size[a], size[b]) / 2
        for _, v in new:
            s = np.flatnonzero(which(v[:, :3]) == i)  # the wheels keep to their own side, so this stays true while they shrink
            d = v[s][:, [a, b]] - c[[a, b]]
            far = np.linalg.norm(d, axis=1)
            w = np.arctan2(d[:, 1], d[:, 0])
            rag = 1 + 0.10 * np.sin(5 * w + i) + 0.07 * np.sin(13 * w + 2 * i)
            to = np.where(far > 0.70 * R, 0.70 * R + (far - 0.70 * R) * left * rag, far)
            v[s[:, None], [a, b]] = (c[[a, b]] + d * (to / np.maximum(far, 1e-6))[:, None]).astype(np.float32)
    return new


def dented(V, info, much=1.0, turn=(0, 0, 0), seed=0, crush=None, fold=0.0, box=None) -> np.ndarray:
    """Sheet metal after a blast from inside and a fire: the roof hangs, the sides belly out, panels are creased. The same place always goes to the same place, so seams stay closed.
    `fold` = degrees: a panel that was torn off stays stiff and has one hard crease instead of waves; `box` = all corners of that panel."""
    from .rng import stream
    from .xform import euler_yxz
    R = euler_yxz(turn)
    lo, hi = np.array(info["low"]), np.array(info["high"])
    ends = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ R.T
    lo, hi = ends.min(0), ends.max(0)
    W, H, L = hi - lo
    mid = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    r = stream(int(seed), "dents")
    ways, off = r.normal(0, 1, (14, 3)), r.uniform(0, 6.3, 14)
    push = r.normal(0, 1, (14, 3))
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)

    if fold and box is not None:
        Q = np.asarray(box, float) @ R.T
        size, middle = np.ptp(Q, 0), (Q.min(0) + Q.max(0)) / 2
        thin, _, far = np.argsort(size)
        over, up = np.eye(3)[far] + np.eye(3)[3 - thin - far] * float(r.uniform(-0.45, 0.45)), np.eye(3)[thin] * float(r.choice([-1, 1]))
        over /= np.linalg.norm(over)
        at, bend = size[far] * float(r.uniform(-0.16, 0.16)), math.radians(fold)

    def folded(P):
        if not fold or box is None:
            return P
        s = np.maximum((P - middle) @ over - at, 0)
        return P + over * (s * (math.cos(bend) - 1))[:, None] + up * (s * math.sin(bend))[:, None]

    def field(P):
        return folded(waves(P))

    def waves(P):
        if crush:
            P = crushed(P, lo, hi, crush)
        if not much:
            return P
        q = (P - mid) / H
        d = np.zeros_like(q)
        for i in range(14):
            a = q @ ways[i] * (1.6 + 0.42 * i + 0.05 * i * i) + off[i]
            w = np.sin(a) if i < 5 else 1 - 2 * np.abs(((a / 3.1416) % 2) - 1)  # broad swellings, then sharp creases
            d += push[i] * (w * (0.012 if i < 5 else 0.060 / (1 + 0.24 * i)))[:, None]
        x, y, z = (P[:, 0] - mid[0]) / W * 2, np.clip(q[:, 1], 0, 1), (P[:, 2] - mid[2]) / L * 2
        d *= (0.35 + 0.65 * np.clip(y * 2.2, 0, 1))[:, None]
        top = np.clip((y - 0.72) / 0.22, 0, 1)  # the pillars hold: only the sheet between them hangs, or it is another car
        d[:, 1] -= top * (0.02 + 0.15 * np.exp(-((z - 0.10) / 0.26) ** 2) * np.clip(1.15 - (x / 0.72) ** 2, 0, 1))
        side = np.clip(1 - np.abs(y - 0.45) / 0.35, 0, 1) * np.clip(1 - np.abs(z) / 0.7, 0, 1)
        d[:, 0] += np.sign(x) * np.abs(x) ** 2 * side * 0.09
        return P + d * H * much

    V = _finer(np.asarray(V, np.float64)) if len(V) < 240000 else np.asarray(V, np.float64)
    while fold and len(V) < 9000:  # few corners cannot carry a crease
        V = _finer(V)
    P, N = V[:, :3] @ R.T, V[:, 3:6] @ R.T
    e = H * 0.012
    base = field(P)
    J = np.stack([(field(P + np.eye(3)[k] * e) - base) / e for k in range(3)], 2)
    try:
        N = np.einsum("nij,ni->nj", np.linalg.inv(J), N)
    except np.linalg.LinAlgError:
        pass
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    return np.hstack([base @ R, N @ R, V[:, 6:]]).astype(np.float32)


HANDS = r"(?<![a-z])(arms?|hands?|gloves?|sleeves?|fingers?)(?![a-z])"  # of a first-person file
WHEEL, FRONT, BACK = r"wheel|tyre|tire(?!d)|\brim|felge", r"front|head ?light|headlamp|hood|bonnet|grill|windshield|_f[lr]\b|\bf[lr]_", r"rear|back|tail ?light|trunk|boot|exhaust|_r[lr]\b|\br[lr]_"
LOOSE = {"hood": ["hood", "bonnet"], "trunk": ["trunk", "tailgate", "boot_lid", "bootlid"], "door-fl": ["door_fl", "doorfl", "door_lf", "door_front_l", "door_left", "leftdoor", "left_door"], "door-fr": ["door_fr", "doorfr", "door_rf", "door_front_r", "door_right", "rightdoor", "right_door"],
         "door-rl": ["door_rl", "doorrl", "door_lr", "door_back_l", "door_rear_l"], "door-rr": ["door_rr", "doorrr", "door_back_r", "door_rear_r"], "bumper": ["bumper_f", "bumperf", "bumper_front", "frontbumper"],
         "wheel-fl": ["wheel_fl", "wheelfl", "wheel_lf", "wheel_front_l"], "wheel-fr": ["wheel_fr", "wheelfr", "wheel_rf", "wheel_front_r"], "wheel-rl": ["wheel_rl", "wheelrl", "wheel_lr", "wheel_rear_l", "wheel_back_l"], "wheel-rr": ["wheel_rr", "wheelrr", "wheel_rear_r", "wheel_back_r"]}


def _grips(Q, z0, z1) -> dict:
    """Where hands go on a gun whose barrel points to -Z: the grip, and the underside further to the front."""
    long, low = z1 - z0, Q[:, 1].min()
    high = Q[:, 1].max() - low
    short = high > 0.42 * long  # a pistol: nearly as high as long, its grip is everything low
    if short:
        g = Q[Q[:, 1] < low + 0.55 * high]
        c = np.median(g, 0)
        return {"grip": (0.0, round(float(low + 0.42 * high), 3), round(float(c[2]), 3))}
    under = lambda a, b: Q[(Q[:, 2] > z0 + a * long) & (Q[:, 2] < z0 + b * long)][:, 1]
    slices = [(a, under(a, a + 0.03)) for a in np.arange(0.62, 0.76, 0.015)]  # behind the magazine: the lowest place is the grip
    a, y = min(((a, float(v.min())) for a, v in slices if len(v)), key=lambda q: q[1], default=(0.69, low))
    front = under(0.30, 0.42)
    return {"grip": (0.0, round(y + 0.10 * long * 0.6, 3), round(float(z0 + (a + 0.015) * long), 3)), "fore": (0.0, round(float(np.median(np.sort(front)[: max(1, len(front) // 8)])) - 0.02 if len(front) else y, 3), 0.0)}


class Models:
    """Mixed into `flame.kit.Scene`."""

    def _read_model(self, file, pose=None) -> tuple[str, str]:
        """(the asset, the folder it was read into). The file is copied into the project once."""
        import shutil
        import tempfile
        from .core import digest, file_digest
        f = Path(file).expanduser()
        f = f if f.is_absolute() else self.root / f
        if not f.is_file():
            raise FlameError(f"There is no model '{file}'.", "missing-file", fix="Give the path of a .glb: from Studio (File > Export), from Blender, or a free one the buyer may use.")
        inside = self.root / "art/models" / f.name
        if self.root.resolve() not in f.resolve().parents:
            inside.parent.mkdir(parents=True, exist_ok=True)
            if not inside.is_file() or file_digest(inside) != file_digest(f):
                shutil.copyfile(f, inside)
            f = inside
        if pose == "closed":
            pose = closed(f)
        d = Path(tempfile.gettempdir()) / "flame-models" / digest(file_digest(f), VERSION, pose)[:20]
        if not (d / "model.json").is_file():
            d.mkdir(parents=True, exist_ok=True)
            prepare(f, d, pose)
        return self.asset("real-model", source=f.resolve().relative_to(self.root.resolve()).as_posix(), origin="A model of the buyer's game, for the preview only", license="Theirs", **({} if pose is None else {"pose": float(pose)})), str(d)

    def model(self, file, where=(0, 0, 0), length=None, height=None, turn=(0, 0, 0), name=None, only=None, without=None, color=None, paint=None, foot=True, pose=None, shown=None) -> str:
        """A REALISTIC MODEL IN THE FILM, with its own pictures of colour, bumps, roughness and metal: `s.model("cars/sedan.glb", (0, 0, -20), length=15)`. Use the buyer's own files (Studio: File > Export selection). `length` = studs along its
        longest side on the ground, or `height`. `turn` in degrees puts it upright and to face -Z. `only` / `without` = words its parts are named by (regular expressions). `color` with `paint` = the name of the material that takes it, so a red car
        can be blue. `pose` = the second of its own animation it stands still at; "closed" finds the one where a door that is modelled open is shut. `shown` = (from, until) in seconds: the film has it only then. Gives back a place that `s.move` carries and effects can hang on. The game puts its own model there; nothing of the file ships."""
        from .xform import euler_yxz
        asset, folder = self._read_model(file, pose)
        info, arrays = load(folder)
        R = euler_yxz(turn)
        P = np.vstack([arrays[f"p{i}"][:, :3] for i in chosen(info, only, without)]) @ R.T
        lo, hi = P.min(0), P.max(0)
        k = float(height / (hi[1] - lo[1])) if height else float((length or 6.0) / max(hi[0] - lo[0], hi[2] - lo[2]))
        name = name or self._name(re.sub(r"[^a-z0-9]+", "-", Path(file).stem.lower()).strip("-") or "model")
        if name not in {b["id"] for b in self.bindings}:
            self.point(name, where, kind="prop", label=f"Your own model ({Path(file).stem})")
        base = np.array([(lo[0] + hi[0]) / 2, lo[1] if foot else (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2]) * k
        self.props.append({"asset": asset, "scale": round(k, 6), "binding": name, "offset": [round(float(-v), 4) for v in base], "rotation": [round(float(v), 3) for v in turn], **({"only": only} if only else {}), **({"without": without} if without else {}), **({"color": color} if color else {}), **({"paint": paint} if paint else {}), **({"visible": [self.time(shown[0]), self.time(shown[1])]} if shown else {})})
        self.__dict__.setdefault("_given", {})[name] = {"file": str(file), "folder": folder, "asset": asset, "scale": k, "turn": list(turn), "base": base, "low": (lo * k - base).tolist(), "high": (hi * k - base).tolist(), "only": only, "without": without}
        return name

    def town(self, file, length, when="golden", at=(0, 0), turn=0.0, lamps=(), without=None, only=None, **changes) -> None:
        """THEIR CITY AS ONE FILE round the scene, for the film: `s.town("models/city.glb", 520, "night")` instead of `s.street(...)`. A real place with real walls, signs and lamp posts beats every street Flame builds. `length` = studs along its longest side: a lane is about 12 studs
        wide and a door 7.5 high, so look once and correct it. `at` = (x, z), the spot of the city, in studs from its middle, that comes to (0, 0, 0) of the scene: put a crossing or the middle of a road there; its ground is height 0. `turn` in degrees turns it, so that the road runs along Z.
        `when` = "day", "golden", "dusk" or "night". `lamps` = [(x, y, z), ...] where street lamps shine at night. `without` = words of parts or materials to leave out (a brand on a wall). `changes` go to `s.world`. Nothing of the file ships."""
        from .xform import euler_yxz
        glow = {"fill": {"sky": "#4B546F", "ground": "#42362B"}, "key": {"strength": 0.62}, "sky": {"horizon": "#4A3B36", "glow": 0.5}, "fog": {"color": "#2C2527"}} if when == "night" else {}  # a whole city lights its own haze
        self.world(f"city-{when}", **{"floor": {"y": -0.5, "reflect": 0.0}, **glow, **changes})
        name = self.model(file, (0, 0, 0), length, None, (0, turn, 0), self._name("town"), only, without)
        m = self._given.pop(name)  # it is the place, not a thing in it: no blast throws it
        _, arrays = load(m["folder"])
        info = load(m["folder"])[0]
        T = np.vstack([arrays[f"p{i}"][:, :3] for i in chosen(info, only, without)]) @ euler_yxz((0, turn, 0)).T * m["scale"] - m["base"]
        A, B, C = T.reshape(-1, 3, 3).transpose(1, 0, 2)
        n = np.cross(B - A, C - A)
        flat = np.abs(n[:, 1]) > 0.9 * np.linalg.norm(n, axis=1).clip(1e-9)
        A, B, C = A[flat], B[flat], C[flat]
        px, pz = float(at[0]), float(at[1])
        side = lambda P, Q: (Q[:, 0] - P[:, 0]) * (pz - P[:, 2]) - (Q[:, 2] - P[:, 2]) * (px - P[:, 0])
        s = np.stack([side(A, B), side(B, C), side(C, A)])
        under = (s >= -1e-6).all(0) | (s <= 1e-6).all(0)
        up = under & (n[flat][:, 1] > 0)  # what one can stand on; a file whose faces are turned over has none of that
        under = up if up.any() else under
        high = A[under][:, 1] if under.any() else np.zeros(1)
        ground = float(high[high < high.min() + 4].max())  # the road over its bed, not the bridge over the road
        self.props[-1]["offset"] = [round(float(a - b), 4) for a, b in zip(self.props[-1]["offset"], (px, ground, pz))]
        if lamps:
            self.set["lamps"] = [*self.set.get("lamps", []), *({"at": [float(q) for q in p], "range": 46, "color": "#FFC489", "strength": 2.2} for p in lamps)]
        self._place = True

    def surface(self, what, start, end, at=0.0) -> tuple | None:
        """WHERE A LINE MEETS A MODEL OF THE SCENE: the first place of `what` (the name `s.model`, `s.car` gave it) on the way from `start` to `end`, and the way its skin looks there: ((what, offset), normal), or None when the line passes
        it by. For holes, sparks, a charge, an arrow or a hand that must sit ON a car and not float before it; the place goes along when the car moves. `s.gunfire(..., target=)` does it by itself."""
        from .xform import euler_yxz
        if isinstance(what, dict):
            what = what["binding"]
        m = self._given[what]
        if "skin" not in m:
            info, arrays = load(m["folder"])
            R = euler_yxz(m["turn"])
            m["skin"] = np.vstack([arrays[f"p{i}"][:, :3] for i in chosen(info, m["only"], m["without"])]).astype(float).reshape(-1, 3) @ R.T * m["scale"] - m["base"]
        home = np.array(self._place_at(what, self.time(at)), float)
        o, e = np.array(start, float) - home, np.array(end, float) - home
        d = e - o
        A, B, C = m["skin"].reshape(-1, 3, 3).transpose(1, 0, 2)
        u, v = B - A, C - A
        h = np.cross(d, v)
        det = (u * h).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            f, s = 1 / det, o - A
            a = f * (s * h).sum(1)
            q = np.cross(s, u)
            b, k = f * (q @ d), f * (v * q).sum(1)
            ok = (np.abs(det) > 1e-9) & (a >= 0) & (b >= 0) & (a + b <= 1) & (k > 0) & (k <= 1)
        if not ok.any():
            return None
        i = int(np.argmin(np.where(ok, k, np.inf)))
        n = np.cross(u[i], v[i])
        n = n / max(float(np.linalg.norm(n)), 1e-9) * (-1 if n @ d > 0 else 1)
        return (what, tuple(round(float(x), 3) for x in o + d * k[i])), tuple(round(float(x), 3) for x in n)

    def _part_box(self, name, words):
        """Where the parts of a model with such names are, in the frame of its place: [(name, low, high)]."""
        from .xform import euler_yxz
        m = self._given[name]
        info, arrays = load(m["folder"])
        R, out = euler_yxz(m["turn"]), []
        for i in chosen(info, words, m["without"]):
            P = arrays[f"p{i}"][:, :3] @ R.T * m["scale"] - m["base"]
            out.append((info["pieces"][i]["name"], P.min(0), P.max(0)))
        return out

    def car(self, file, where=(0, 0, 0), length=15.5, turn=None, name="car", color=None, paint=r"paint|body ?colou?r|carros", rolls=None, spins=None, steers=None) -> dict:
        """A REAL CAR in the film, its nose toward -Z, and everything `s.burnout`, `s.headlights`, `s.burning` and `s.car_explodes` need to know about it: its wheels, lamps, exhaust. It finds nose and wheels by the names of the parts; look at the first picture and give
        `turn=(0, 180, 0)` if it drives backwards or stands the other way round: `turn` counts from there, its nose toward -Z. `rolls` and `spins` = keys [(second, turns)] of the front and the driven rear wheels, `steers` = [(second, degrees)] of the front ones. Same words as `s.stand_in_car()`, which is Flame's own car when there is no file."""
        asset, folder = self._read_model(file)
        info, _ = load(folder)
        from .xform import euler_of, euler_yxz
        given = turn  # its nose is found first, `turn` comes on top
        size = np.array(info["high"]) - info["low"]
        turn = (0, 90, 0) if size[0] > size[2] else (0, 0, 0)
        R = euler_yxz(turn)
        mid = lambda words: [((np.array(p["low"]) + p["high"]) / 2 @ R.T)[2] for p in (info["pieces"][i] for i in chosen(info, words))]
        f, b = mid(FRONT), mid(BACK)
        if f and b and np.mean(f) > np.mean(b):
            turn = (0, turn[1] + 180, 0)
        if given is not None:
            turn = tuple(round(float(v), 2) for v in euler_of(euler_yxz(given) @ euler_yxz(turn)))
        self.model(file, where, length, None, turn, name, color=color, paint=paint if color else None)
        m = self._given[name]
        lo, hi = np.array(m["low"]), np.array(m["high"])
        W, H, L = hi - lo
        wheels = [q for q in self._part_box(name, WHEEL) if "steer" not in q[0].lower()]
        spots = {}
        for _, a, b in wheels:
            c, s = (a + b) / 2, b - a
            if max(s[1], s[2]) < 0.35 * H * 2 and s[0] < 0.4 * W:
                spots.setdefault((c[0] > 0, c[2] > 0), []).append((c, s))
        at = {k: np.mean([c for c, _ in v], 0) for k, v in spots.items()}
        r = float(np.median([s[1] / 2 for v in spots.values() for _, s in v])) if spots else 0.12 * L / 2
        corner = lambda right, back: at.get((right, back), np.array([(0.42 if right else -0.42) * W, r, (0.30 if back else -0.30) * L]))
        five = lambda v: tuple(round(float(x), 3) for x in v)
        facts = {"binding": name, "wheels": [five((corner(q, True)[0], 0.3, corner(q, True)[2])) for q in (False, True)], "steer": [five((corner(q, False)[0], 0.3, corner(q, False)[2])) for q in (False, True)], "tyre": round(r, 3), "front": five((0, 0.44 * H, lo[2] + 0.02 * L)), "apart": round(0.70 * W, 3),
                 "exhaust": [five((-0.25 * W, 0.17 * H, hi[2])), five((0.25 * W, 0.17 * H, hi[2]))], "tail": five((0, 0.55 * H, hi[2] - 0.01 * L)), "hood": five((0, 0.62 * H, lo[2] + 0.18 * L)), "size": five((W, H, L)), "model": True}
        m["car"] = facts
        if rolls or spins or steers:  # the wheels become pieces of their own that turn
            body = self.props[-1]
            loose = [w.replace("_", "[_ .-]?") for w in sum((LOOSE[q] for q in LOOSE if q.startswith("wheel")), [])]
            body["without"] = loose
            for q in ("wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"):
                words = [w.replace("_", "[_ .-]?") for w in LOOSE[q]]
                got = self._part_box(name, words)
                if got:
                    c = (np.min([a for _, a, _ in got], 0) + np.max([b for _, _, b in got], 0)) / 2
                    keys = rolls if q[6] == "f" else spins
                    self.props.append({**{k: v for k, v in body.items() if k != "without"}, "only": words, "axle": five(c), **({"spin": [[float(t), round(-360 * float(n), 1)] for t, n in keys]} if keys else {}), **({"steer": [[float(t), float(n)] for t, n in steers]} if steers and q[6] == "f" else {})})
        return facts

    def helicopter(self, file, where=(0, 0, 0), length=30.0, turn=(0, 0, 0), name="heli", at=0.0, seconds=None, rate=4.6, blades=4) -> str:
        """A REAL HELICOPTER in the film with its rotor turning: the blades of the file are taken away and a rotor too fast to see stands in their place, on top and at the tail. `s.move` carries it, `s.rotor_wash` is its wind. `rate` = turns a second.
        It knows the blades by their shape when the file is named helicopter, chopper, copter or like one. Gives back its place."""
        self.model(file, where, length, None, turn, name)
        for words, side in ((r"flame-rotor", False), (r"flame-tail-rotor", True)):
            got = self._part_box(name, words)
            if got:
                a, b = np.min([q[1] for q in got], 0), np.max([q[2] for q in got], 0)
                size = b - a
                across = 0 if side and size[0] < size[2] else 2 if side else 1
                self.rotor((name, tuple(round(float(v), 3) for v in (a + b) / 2)), float(max(np.delete(size, across))), at, seconds, rate * (3.1 if side else 1), blades if not side else 3, across)
        self.props[-1]["without"] = self._given[name]["without"] = [r"flame-(tail-)?rotor"]
        return name

    def rotor(self, where, size, at=0.0, seconds=None, rate=4.6, blades=4, across=1) -> str:
        """Blades that turn too fast to see: a helicopter, a drone, a fan, a boat's or a plane's propeller. `where` = its hub (it may move), `size` = from tip to tip, `across` = the axis it turns round: 0 = x, 1 = up, 2 = z."""
        t = self.time(at)
        T = float(seconds or self.seconds - t)
        art = self.paint("rotor-disc", 1024, ["#0C0D0F", "#1B1D20", "#4A4D50"], blades=float(blades))
        return self.add("card", t, T, where, "rotor", asset=art, size=[size, size], rotation=[[0, 0, 90], [0, 0, 0], [90, 0, 0]][across], spin=[[0, 0, "linear"], [round(T, 3), round(360 * rate * T, 1)]], blend="alpha", lit=0.5, importance=8)

    def gun(self, file, where=(0, 0, 0), length=4.2, turn=None, name="gun", parent=None, only=None, without=None, slide=None, pose=None, shown=None) -> dict:
        """A REAL GUN in the film, its barrel toward -Z, held at `where` (a place, or `s.hand("right")`). Gives back {"binding", "muzzle", "port", "length"} for `s.gunfire(at, gun)`: where the shot comes out and where the empty case flies out. If it points the
        wrong way or lies on its side, give `turn`. A file that holds more than the gun (its case, loose rounds): `only` or `without` = words of the parts' names. A first-person file with ARMS OR GLOVES that hold the gun is the best one there is for a film: they are found by their name, `length` stays that of the gun, `pose` = the second of its own animation in which it aims (0 at first).
        `shown` = (from, until): several guns take turns and none floats in the picture of the next one.
        `slide` = words of the parts that fly back at every shot (the slide of a pistol, the bolt of a rifle; `flame model` lists the parts); parts that are called slide or bolt are found by themselves."""
        asset, folder = self._read_model(file, pose)
        info, arrays = load(folder)
        from .xform import euler_yxz
        arms = [] if only else chosen(info, HANDS)  # a first-person file: the gun lies in somebody's hands already
        if arms and len(arms) == len(info["pieces"]):
            arms = []
        if arms and pose is None:
            pose = 0.0
            asset, folder = self._read_model(file, pose)
            info, arrays = load(folder)
        if only is None and without is None:  # what lies in the file beside the gun
            beside = [r"(?<![a-z])(gun ?|hard ?)?(case|box|crate|stand|table|display|ground|floor|plane|loose|cartridges?|ammo|bullets?|rounds?|shells?|bipod_?box)(?![a-z])"]
            if chosen(info, None, beside) and len(chosen(info, beside)) > 0:
                without = beside
        P = np.vstack([arrays[f"p{i}"][:, :3] for i in chosen(info, only, without) if i not in arms])  # its length, its barrel and its muzzle are those of the gun alone
        if turn is None:
            size = P.max(0) - P.min(0)
            turn = (0, 90, 0) if size[0] > size[2] else (0, 0, 0)
            Q = P @ euler_yxz(turn).T
            z0, z1 = Q[:, 2].min(), Q[:, 2].max()
            high = [np.ptp(Q[m][:, 1]) for m in (Q[:, 2] < z0 + 0.12 * (z1 - z0), Q[:, 2] > z1 - 0.12 * (z1 - z0))]
            if high[0] > high[1]:  # the thin end is the barrel
                turn = (0, turn[1] + 180, 0)
            T = (P @ euler_yxz(turn).T).reshape(-1, 3, 3)  # a gun that lies crooked in its file is laid level by its barrel
            z0, long = T[..., 2].min(), np.ptp(T[..., 2])
            big = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
            r = np.random.default_rng(1)
            f = r.dirichlet((1, 1, 1), 20000)
            Q = np.einsum("nk,nkj->nj", f, T[r.choice(len(T), 20000, p=big / big.sum())])
            cuts = [Q[(Q[:, 2] >= z0 + a * long) & (Q[:, 2] < z0 + (a + 0.05) * long)] for a in np.arange(0.06, 0.30, 0.04)]
            line = np.array([(c[:, 2].mean(), np.median(c[:, 1])) for c in cuts if len(c) > 8])
            if len(line) > 3:
                k, b = np.polyfit(line[:, 0], line[:, 1], 1)
                tilt = math.degrees(math.atan(k))
                if 2.0 < abs(tilt) < 30 and np.abs(np.polyval((k, b), line[:, 0]) - line[:, 1]).max() < 0.012 * long:
                    from .xform import euler_of
                    turn = tuple(round(float(v), 2) for v in euler_of(euler_yxz((tilt, 0, 0)) @ euler_yxz(turn)))
        w = self._where(where)
        if name not in {b["id"] for b in self.bindings}:
            self.point(name, w.get("offset", (0, 0, 0)), kind="prop", parent=parent or w["binding"], label="The gun, its barrel toward -Z")
        if arms:
            whole = np.vstack([arrays[f"p{i}"][:, :3] for i in chosen(info, only, without)]) @ euler_yxz(turn).T
            length *= float(max(np.ptp(whole[:, 0]), np.ptp(whole[:, 2])) / np.ptp((P @ euler_yxz(turn).T)[:, 2]))
        self.model(file, (0, 0, 0), length, None, turn, name, only, without, foot=False, pose=pose, shown=shown)
        m = self._given[name]
        Q = P @ euler_yxz(turn).T * m["scale"] - m["base"]
        z0, z1 = Q[:, 2].min(), Q[:, 2].max()
        tip = Q[Q[:, 2] < z0 + 0.03 * (z1 - z0)]
        five = lambda v: tuple(round(float(x), 3) for x in v)
        top = (tip[:, 1].min() + tip[:, 1].max()) / 2
        slide = slide or r"(?<![a-z])(slide|bolt|bolt ?carrier|charging ?handle)(?![a-z])"
        moving = chosen(info, slide, without)
        extra = {}
        if 0 < len(moving) < len(chosen(info, only, without)):  # a piece of its own that the shots throw back
            row = self.props[-1]
            self.point(f"{name}-slide", (0, 0, 0), kind="prop", parent=name, label="What flies back at every shot")
            self.props.append({**{k: v for k, v in row.items() if k != "without"}, "binding": f"{name}-slide", "only": slide})
            row["without"] = [*([without] if isinstance(without, str) else without or []), *([slide] if isinstance(slide, str) else slide)]
            back = [arrays[f"p{i}"][:, :3] @ euler_yxz(turn).T * m["scale"] for i in moving]
            nose = float(np.vstack(back)[:, 2].min()) < z0 + 0.04 * (z1 - z0)
            extra = {"slide": f"{name}-slide", **({"nose": True} if nose else {}), "back": round(0.17 * min(float(z1 - z0), 1.4 * float(np.ptp(np.vstack(back)[:, 2]))), 3)}
        extra["hold"] = _grips(Q, z0, z1)
        if arms:
            extra["hands"] = True
        return {**extra, "binding": name, "muzzle": five((np.median(tip[:, 0]), top, z0)), "port": five((Q[:, 0].max() * 0.6, top + 0.02 * (z1 - z0), z0 + 0.52 * (z1 - z0))), "length": round(float(z1 - z0), 3)}
