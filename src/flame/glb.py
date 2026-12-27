"""Read triangle meshes and named sockets from a GLB without any 3D tool."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

from .core import FlameError

_T = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
_N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(path: Path, limit_bytes: int = 64 << 20) -> tuple:
    """(the scene as written, its bytes, a reader of accessors, the matrix of a node)."""
    raw = path.read_bytes()
    if len(raw) > limit_bytes:
        raise FlameError(f"{path.name} is larger than {limit_bytes >> 20} MiB.", "file-too-large", str(path))
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise FlameError(f"{path.name} is not a binary glTF file.", "invalid-mesh", str(path), "Export as .glb.")
    pos, doc, blob = 12, None, b""
    while pos + 8 <= len(raw):
        n, kind = struct.unpack_from("<II", raw, pos)
        chunk = raw[pos + 8:pos + 8 + n]
        if len(chunk) != n:
            raise FlameError(f"{path.name} is cut short.", "invalid-mesh", str(path))
        if kind == 0x4E4F534A:
            doc = json.loads(chunk)
        elif kind == 0x004E4942:
            blob = chunk
        pos += 8 + n
    if doc is None:
        raise FlameError(f"{path.name} has no scene data.", "invalid-mesh", str(path))

    def acc(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        dt, k = np.dtype(_T[a["componentType"]]), _N[a["type"]]
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = v.get("byteStride") or dt.itemsize * k
        if off + stride * (a["count"] - 1) + dt.itemsize * k > len(blob):
            raise FlameError("A mesh buffer points outside the file.", "invalid-mesh", str(path))
        idx = off + stride * np.arange(a["count"])[:, None] + np.arange(dt.itemsize * k)
        out = np.frombuffer(blob, np.uint8)[idx].tobytes()
        return np.frombuffer(out, dt).reshape(a["count"], k)

    def local(n):
        if "matrix" in n:
            return np.array(n["matrix"], float).reshape(4, 4).T
        m = np.eye(4)
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        return m

    return doc, blob, acc, local


def load(path: Path, limit_bytes: int = 64 << 20) -> dict:
    doc, _, acc, local = read(path, limit_bytes)
    parts, sockets, notes = {}, {}, []

    def visit(i, parent, depth=0):
        if depth > 64:
            raise FlameError("The node tree is too deep or loops.", "invalid-mesh", str(path))
        n = doc["nodes"][i]
        m = parent @ local(n)
        if "mesh" in n:
            V, C, T, S = [], [], [], []
            for si, pr in enumerate(doc["meshes"][n["mesh"]]["primitives"]):
                if pr.get("mode", 4) != 4:
                    notes.append(f"{n.get('name')}: a non-triangle primitive was skipped")
                    continue
                at = pr["attributes"]
                p = acc(at["POSITION"]).astype(float)
                p = p @ m[:3, :3].T + m[:3, 3]
                nm = np.linalg.inv(m[:3, :3]).T
                nor = acc(at["NORMAL"]).astype(float) @ nm.T if "NORMAL" in at else np.zeros_like(p)
                nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)
                uv = acc(at["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in at else np.zeros((len(p), 2))
                ix = acc(pr["indices"]).ravel().astype(int) if "indices" in pr else np.arange(len(p))
                if np.linalg.det(m[:3, :3]) < 0:
                    ix = ix.reshape(-1, 3)[:, ::-1].ravel()
                base = len(V)
                V += p.tolist()
                C += np.hstack([nor, uv]).tolist()
                T += (ix.reshape(-1, 3) + base).tolist()
                S += [pr.get("material", si)] * (len(ix) // 3)
            if T:
                name = n.get("name") or f"Part{i}"
                parts[name] = weld(V, C, T, S)
                mats = doc.get("materials", [])
                col = next((mats[s].get("pbrMetallicRoughness", {}).get("baseColorFactor") for s in S if s < len(mats)), None)
                parts[name]["color"] = [round(c, 4) for c in (col or [0.7, 0.7, 0.7])[:3]]
        elif n.get("name", "").startswith("socket-"):
            sockets[n["name"][7:].split(".")[0]] = [round(x, 5) for x in m[:3, 3]]
        for c in n.get("children", []):
            visit(c, m, depth + 1)

    for r in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(r, np.eye(4))
    if doc.get("skins"):
        notes.append("Skin weights are present; this reader keeps the rest pose only.")
    if doc.get("animations"):
        notes.append("Animations are present and were not read.")
    if not parts:
        raise FlameError(f"{path.name} contains no triangles.", "invalid-mesh", str(path))
    return {"parts": parts, "sockets": sockets, "notes": notes}


def weld(V, C, T, S) -> dict:
    """Split-vertex GLB data back to shared positions plus per-corner normal/UV."""
    P = np.asarray(V)
    if not np.isfinite(P).all():
        raise FlameError("The mesh contains non-finite positions.", "invalid-mesh")
    uniq, inv = np.unique(np.round(P, 5), axis=0, return_inverse=True)
    inv = inv.ravel()
    corners, cinv = np.unique(np.round(np.asarray(C), 4), axis=0, return_inverse=True)
    cinv = cinv.ravel()
    tris = [[[int(inv[i]), int(cinv[i])] for i in t] for t in T]
    keep = [k for k, t in enumerate(tris) if len({t[0][0], t[1][0], t[2][0]}) == 3]
    lo, hi = uniq.min(0), uniq.max(0)
    return {"vertices": uniq.tolist(), "corners": corners.tolist(), "triangles": [tris[k] for k in keep], "slots": [int(S[k]) for k in keep],
            "min": lo.tolist(), "max": hi.tolist(), "size": np.round(hi - lo, 5).tolist(), "topology": topology(uniq, [tris[k] for k in keep])}


def topology(P, tris) -> dict:
    P = np.asarray(P, float)
    F = np.array([[c[0] for c in t] for t in tris], int)
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    directed = {}
    for x, y in e.tolist():
        directed[(x, y)] = directed.get((x, y), 0) + 1
    und: dict = {}
    for (x, y), k in directed.items():
        und.setdefault((min(x, y), max(x, y)), []).append(k if x < y else -k)
    return {"triangles": len(F), "vertices": len(P), "openEdges": sum(1 for v in und.values() if sum(map(abs, v)) != 2),
            "reversedEdges": sum(1 for v in und.values() if sum(map(abs, v)) == 2 and sum(v) != 0),
            "degenerateTriangles": int((area < 1e-9).sum()), "volume": round(float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6), 6)}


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
        if "colors" in m:  # one colour per vertex, as Roblox keeps it on a MeshPart
            at["COLOR_0"] = push(np.array(m["colors"], np.float32)[pairs[:, 0]], 34962, "VEC3")
        meshes.append({"name": name, "primitives": [{"attributes": at, "indices": push(ix.ravel().astype(np.uint32), 34963, "SCALAR"), "material": len(mats) - 1}]})
        nodes.append({"name": name, "mesh": len(meshes) - 1, **({"translation": m["center"]} if "center" in m else {})})
    for k, v in (sockets or {}).items():
        nodes.append({"name": f"socket-{k}", "translation": v})
    doc = json.dumps({"asset": {"version": "2.0", "generator": "Flame"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": mats, "accessors": accs, "bufferViews": views,
                      "buffers": [{"byteLength": len(blob)}]}, separators=(",", ":")).encode()
    doc += b" " * (-len(doc) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(doc) + len(blob)) + struct.pack("<II", len(doc), 0x4E4F534A) + doc + struct.pack("<II", len(blob), 0x004E4942) + blob)
