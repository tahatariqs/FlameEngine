"""Things brought along: real clothes, hair, hats and other accessories out of model files, for the people in the films Flame draws.

`bring(file)` reads a .fbx, .blend, .glb or .obj through Blender once, fits what it finds to the body Flame draws and keeps it in Flame's own folder.
Layered clothing is fitted the way Roblox does it: the file carries an inner cage, the body an outer one, and the cloth is stretched from the first
onto the second. The files stay the user's: nothing of them goes into an effect, a clip or a game, where players wear their own avatar."""
from __future__ import annotations

import json
import re
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import avatar, rigs
from .core import FlameError
from .motion import STAND, forward

JOINTS = list(rigs.JOINT.values())
PARTS = {p.lower(): JOINTS.index(j) for p, j in rigs.JOINT.items()}
HEAD = JOINTS.index("Neck")
OTHERS = ((r"head|face|hair|jaw|eye|hat", "Neck"), (r"toe|foot|ankle|heel", "Ankle"), (r"finger|thumb|index|middle|ring|pinky|hand|wrist|palm", "Wrist"), (r"forearm|elbow", "Elbow"), (r"shin|calf|knee", "Knee"), (r"thigh|hip$|upleg", "Hip"),
          (r"collar|clavicle|shoulder|spine|chest|neck|torso", "Waist"), (r"root|pelvis|hips|waist", "Root"))


def folder() -> Path:
    return rigs.folder() / "worn"


def names() -> list[str]:
    d = folder()
    return sorted(p.stem for p in d.glob("*.npz") if not p.stem.startswith("_")) if d.is_dir() else []


def bone(name: str) -> int:
    """The joint a bone of some rig belongs to."""
    n = re.sub(r"[^a-z]", "", name.lower())
    for p, i in PARTS.items():
        if p in n:
            return i
    side = "Left" if re.search(r"left|(?:^|[^a-z])l(?:[^a-z]|$)", name.lower()) else "Right"
    for pattern, j in OTHERS:
        if re.search(pattern, n):
            return JOINTS.index(j if j in JOINTS else side + j)
    return JOINTS.index("Waist")


# -- from one body to another ------------------------------------------------------------------------------------------------
def pairs(uv, at, uv2, at2, near=2e-3) -> tuple:
    """The same places of two cages, found by where they lie on the cages' picture: every one Roblox accepts shares that layout."""
    order = np.argsort(uv2[:, 0])
    a, b, x = [], [], uv2[order, 0]
    lo, hi = np.searchsorted(x, uv[:, 0] - near), np.searchsorted(x, uv[:, 0] + near)
    for i, (l, h) in enumerate(zip(lo, hi)):
        if h > l:
            k = order[l:h]
            d = np.abs(uv2[k] - uv[i]).max(axis=1)
            if d.min() < near:
                a.append(at[i])
                b.append(at2[k[d.argmin()]])
    if not a:
        return np.zeros((0, 3)), np.zeros((0, 3))
    a, b = np.array(a), np.array(b)
    _, u = np.unique((a / max(np.ptp(a), 1e-9) * 1e5).round().astype(int), axis=0, return_index=True)
    return a[u], b[u]


def bend(P, N, src, dst, reach=20, stiff=0.02) -> tuple:
    """Moves the points along with the cage near them: around every one the best stretch and turn that takes the old skin onto the new one."""
    k = min(reach, len(src))
    out, turned = np.empty_like(P), np.empty_like(N)
    for s in range(0, len(P), 512):
        p, n = P[s:s + 512], N[s:s + 512]
        d = np.linalg.norm(p[:, None] - src[None], axis=2)
        i = np.argpartition(d, k - 1, axis=1)[:, :k]
        d = np.take_along_axis(d, i, 1)
        w = 1 / (d ** 2 + (0.35 * d.mean(axis=1, keepdims=True)) ** 2 + 1e-9)
        w = (w / w.sum(axis=1, keepdims=True))[..., None]
        A, B = src[i], dst[i]
        ca, cb = (w * A).sum(axis=1, keepdims=True), (w * B).sum(axis=1, keepdims=True)
        A, B = A - ca, B - cb
        size = (w * A * A).sum(axis=(1, 2)), (w * B * B).sum(axis=(1, 2))
        g = np.sqrt(size[1] / np.maximum(size[0], 1e-12))[:, None, None]
        eye = np.eye(3)[None] * (stiff * size[0][:, None, None] + 1e-9)
        M = np.linalg.solve(np.swapaxes(w * A, 1, 2) @ A + eye, np.swapaxes(w * A, 1, 2) @ B + eye * g)
        out[s:s + 512] = np.einsum("ni,nij->nj", p - ca[:, 0], M) + cb[:, 0]
        q = np.einsum("nij,nj->ni", np.linalg.pinv(M), n)
        turned[s:s + 512] = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    return out, turned


def _meshes(raw: dict) -> list[dict]:
    about = json.loads(str(raw["about"]))
    return [{**a, **{q: np.asarray(raw[f"m{i}/{q}"]) for q in ("v", "n", "i", "t", "uv", "w")}} for i, a in enumerate(about)]


def _named(meshes, end) -> list:
    return [m for m in meshes if re.search(end + r"(?:\.\d+)?$", m["name"])]


def _part(m) -> str:
    return re.sub(r"[^a-z]", "", re.sub(r"(?i)_(?:geo|outercage|innercage).*$", "", m["name"]).lower())


def cage_of(meshes: list[dict]) -> dict | None:
    """The outer skin of a body and the way it stands, if the file holds a whole body with one: what clothes are stretched onto."""
    body = {_part(m): m["v"] for m in meshes if _part(m) in PARTS and not re.search(r"(?i)cage", m["name"])}
    skins = [m for m in _named(meshes, "OuterCage") if _part(m) in PARTS]
    if len(body) < 15 or len(skins) < 15:
        return None
    V = np.vstack(list(body.values()))
    low, high = V[:, 1].min(), V[:, 1].max()
    k = 1.0 if 4.9 < high - low < 5.4 else 5.1 / (high - low)
    hips = (body["lowertorso"].min(axis=0) + body["lowertorso"].max(axis=0)) / 2
    about = np.array([1, 1, 1]) if body["lefthand"][:, 0].mean() < body["righthand"][:, 0].mean() else np.array([-1, 1, -1])
    place = lambda v: (v - (hips[0], low, hips[2])) * k * about - (0, STAND, 0)
    return {"v": place(np.vstack([m["v"] for m in skins])), "uv": np.vstack([m["uv"] for m in skins]), "head": np.array([place(body["head"]).min(axis=0), place(body["head"]).max(axis=0)])}


@lru_cache(None)
def _skin(stamp) -> dict:
    with np.load(folder() / "_body.npz", allow_pickle=False) as d:
        return dict(d)


def skin() -> dict | None:
    """The outer cage of the body, once a body with cages has been read."""
    f = folder() / "_body.npz"
    return _skin(f.stat().st_mtime_ns) if f.is_file() else None


def fit(m: dict, meshes: list[dict], body: dict, on: str | None = None) -> dict:
    """One thing out of a file, on Flame's body: places and normals in the rest pose, the joints it follows, triangles."""
    stem = re.sub(r"\.\d+$", "", m["name"])
    inner = next((c for c in _named(meshes, "InnerCage") if c["name"].startswith(stem + "_")), None)
    v, n = np.asarray(m["v"], float), np.asarray(m["n"], float)
    a = b = np.zeros((0, 3))
    if inner is not None:
        a, b = pairs(inner["uv"], inner["v"], body["uv"], body["v"])
    if len(a) >= 40:
        flip = np.array([-1, 1, -1]) if (a[:, 0] * b[:, 0]).sum() < 0 else np.ones(3)  # files look towards +z, Flame's people the other way
        v, n, a = v * flip, n * flip, a * flip
        size = np.ptp(b, axis=0).max() / max(np.ptp(a, axis=0).max(), 1e-9)
        v, n = bend(v * size, n, a * size, b)
    else:  # hair or a hat without a cage: it sits on the head that came with it, or it is as wide as a head
        head = next((q["v"] for q in meshes if _part(q) == "head" and not re.search(r"(?i)cage", q["name"])), None)
        lo, hi = body["head"]
        flip = np.array([-1, 1, -1])
        if head is not None:
            lo2, hi2 = head.min(axis=0), head.max(axis=0)
            k = (hi - lo)[0] / (hi2 - lo2)[0]
            v = (v - ((lo2[0] + hi2[0]) / 2, hi2[1], (lo2[2] + hi2[2]) / 2)) * k * flip + ((lo[0] + hi[0]) / 2, hi[1], (lo[2] + hi[2]) / 2)
        else:
            lo2, hi2 = v.min(axis=0), v.max(axis=0)
            k = (hi - lo)[0] * 1.12 / (hi2 - lo2)[0]
            v = (v - ((lo2[0] + hi2[0]) / 2, hi2[1], (lo2[2] + hi2[2]) / 2)) * k * flip + ((lo[0] + hi[0]) / 2, hi[1] + 0.12, (lo[2] + hi[2]) / 2)
        n = n * flip
    W = np.zeros((len(v), len(JOINTS)))
    if on or not m["groups"] or m["w"].sum() < 1e-6:
        W[:, JOINTS.index(on) if on else HEAD] = 1
    else:
        for g, name in enumerate(m["groups"]):
            W[:, bone(name)] += m["w"][:, g]
        lost = W.sum(axis=1) < 1e-6
        W[lost, JOINTS.index("Waist")] = 1
    if inner is not None and not on:
        v = clear(v, W)
    top = np.argsort(-W, axis=1)[:, :4]
    w = np.take_along_axis(W, top, 1)
    return {"v": v.astype("f4"), "n": n.astype("f4"), "uv": np.asarray(m["uv"], "f4"), "t": np.asarray(m["t"], "i4"), "j": top.astype("i2"), "w": (w / w.sum(axis=1, keepdims=True)).astype("f4")}


def boxes() -> dict:
    """Every part of the body as a box in the rest pose: its middle and half its size."""
    rest, out = forward({})[1], {}
    for i, j in enumerate(JOINTS):
        v = np.asarray(avatar.part(j, "block")[0], float) + np.array(rest[j].p)
        out[i] = (v.min(axis=0) + v.max(axis=0)) / 2, np.ptp(v, axis=0) / 2
    return out


def clear(v, W, gap=0.045) -> np.ndarray:
    """Cloth stays outside what it covers: a point that ended up in the part it hangs on is put just before the nearest side of it."""
    out, most = v.copy(), W.argmax(axis=1)
    for i, (c, h) in boxes().items():
        if i == HEAD:
            continue
        q = np.where(most == i)[0]
        d, room = v[q] - c, h + (gap, 0, gap)
        inside = (np.abs(d) < room).all(axis=1)
        q, d = q[inside], d[inside]
        side = (np.abs(d[:, [0, 2]]) / room[[0, 2]]).argmax(axis=1) * 2
        out[q, side] = c[side] + np.where(d[np.arange(len(q)), side] < 0, -1, 1) * room[side]
    return out


def covered(q: dict) -> dict:
    """{joint: how much of that part the cloth goes round, from 0 to 1}."""
    out = {}
    for i, (c, h) in boxes().items():
        y = q["v"][(q["j"][:, 0] == i) & (q["w"][:, 0] > 0.5), 1]
        out[JOINTS[i]] = float(np.clip((min(y.max(), c[1] + h[1]) - max(y.min(), c[1] - h[1])) / (2 * h[1]), 0, 1)) if len(y) > 12 else 0.0
    return out


# -- pictures ----------------------------------------------------------------------------------------------------------------
def paint(files: list[Path], size: int = 1024) -> np.ndarray:
    """The thing's own picture. Folds that are only in its normal map are put into it as light and shade, because films light it without one."""
    from PIL import Image, ImageFilter
    colour = next((f for f in files if not re.search(r"(?i)_(?:nor|nrm|normal|rgh|rough\w*|met|metal\w*)\b", f.stem.strip())), None)
    if colour is None:
        return np.full((4, 4, 3), 200, np.uint8)
    im = Image.open(colour).convert("RGBA")
    im = Image.alpha_composite(Image.new("RGBA", im.size, (128, 128, 128, 255)), im).convert("RGB")
    im.thumbnail((size, size))
    bumps = next((f for f in files if re.search(r"(?i)_(?:nor|nrm|normal)\b", f.stem.strip())), None)
    if bumps is None:
        return np.asarray(im)
    q = Image.open(bumps).convert("RGB").resize(im.size)
    deep = np.zeros((im.size[1], im.size[0]), np.float32)
    for r, k in ((1, 0.9), (4, 2.2)):  # creases in the weave and the big folds
        a = np.asarray(q.filter(ImageFilter.GaussianBlur(r)), np.float32) / 127.5 - 1
        deep += k * (np.gradient(a[..., 0], axis=1) - np.gradient(a[..., 1], axis=0))
    return np.clip(np.asarray(im, np.float32) * np.clip(1 - 2.2 * deep, 0.45, 1.5)[..., None], 0, 255).astype(np.uint8)


def _pictures(m: dict, file: Path, given: Path | None) -> list[Path]:
    if given:
        beside = [p for p in given.parent.glob("*.png") if p != given and p.stem[:12] == given.stem[:12]]
        return [given, *beside]
    here = {p.name.strip().lower(): p for p in file.parent.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".tga")}
    found = [here.get(Path(str(p).replace("\\", "/")).name.strip().lower()) or Path(p) for p in m["pictures"]]
    found = [p for p in found if p.is_file()]
    if found:
        stem = re.sub(r"(?i)_(?:alb|dif|nor|nrm|rgh|met|albedo|diffuse).*$", "", found[0].stem)
        return found + [p for p in here.values() if p.stem.startswith(stem) and p not in found]
    word = max(re.findall(r"[A-Za-z]{4,}", m["name"]) or ["?"], key=len).lower()
    return sorted((p for n, p in here.items() if word in n), key=lambda p: not re.search(r"(?i)alb|dif|color", p.stem))


# -- bringing and showing ----------------------------------------------------------------------------------------------------
def read(file: Path, room: Path) -> list[dict]:
    """What is in a model file, read by Blender; pictures packed into it are laid out in `room`."""
    from . import resource
    from .tools import need, run
    file = Path(file)
    if not file.is_file():
        raise FlameError(f"There is no file {file}.", "no-file", str(file), "Give the path of the model file.")
    if file.suffix.lower() not in rigs.KINDS:
        raise FlameError(f"{file.name} is not a model Flame can read.", "bad-model", str(file), "Give it a " + ", ".join(rigs.KINDS) + " file.")
    out, log = room / "raw.npz", room / "log.txt"
    code = run([str(need("blender")), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1", "--python", str(resource("workers", "blender", "worn.py")), "--", str(file.resolve()), str(out)], room, 180, log)
    if code or not out.is_file():
        raise FlameError(f"Blender could not read {file.name}.", "bad-model", str(file), " ".join(log.read_text("utf-8", "replace").split()[-40:]))
    with np.load(out, allow_pickle=False) as d:
        return _meshes(dict(d))


def bring(file: Path, name: str | None = None, picture: Path | None = None, only: str | None = None, on: str | None = None) -> list[str]:
    """Takes everything somebody can wear out of a model file. Returns what it is called from now on; a body with cages becomes the one that is dressed."""
    with tempfile.TemporaryDirectory(prefix="flame-worn-") as room:
        return _bring(Path(file), Path(room), name, picture, only, on)


def _bring(file: Path, room: Path, name, picture, only, on) -> list[str]:
    d, meshes = folder(), read(file, room)
    d.mkdir(parents=True, exist_ok=True)
    body = cage_of(meshes)
    if body and not only:
        np.savez_compressed(d / "_body.npz", **body)
        return ["_body"]
    body = skin()
    if body is None:
        raise FlameError("Flame does not know yet what the clothes should be stretched onto.", "no-body", str(file), "First give it a body with cages, such as Roblox's own Blocky character (BlockyCharacter.fbx, under Resources in Roblox's avatar documentation).")
    things = [m for m in meshes if not re.search(r"(?i)cage|_att(?:achment)?\b", m["name"]) and _part(m) not in PARTS and not re.search(r"(?i)eye|teeth|tongue|lash|brow", m["name"])]
    if only:
        things = [m for m in things if only.lower() in m["name"].lower()]
    if not things:
        raise FlameError(f"There is nothing to wear in {file.name}.", "bad-model", str(file), "It holds: " + ", ".join(m["name"] for m in meshes)[:400])
    name = re.sub(r"[^a-z0-9]+", "-", (name or file.stem).lower()).strip("-")[:40] or "thing"
    parts = [fit(m, meshes, body, on) for m in things]
    out, at = {k: [] for k in ("v", "n", "uv", "t", "j", "w")}, 0
    for p in parts:
        for k in out:
            out[k].append(p[k] + at if k == "t" else p[k])
        at += len(p["v"])
    np.savez_compressed(d / f"{name}.npz", **{k: np.concatenate(v) for k, v in out.items()}, picture=paint(_pictures(things[0], file, picture)))
    return [name]


def dressed(actor: dict) -> tuple[list, list]:
    """What somebody has on that this computer has as real clothes, and the rest, which Flame draws itself. `instead` names the drawn pieces a real one replaces."""
    wears, (name, *own) = actor.get("wears", []), actor.get("outfit") or [None]
    real = [x for x in [*wears, *wardrobe().get(name, [])] if "worn" in x and load(x["worn"])]
    if own:
        real = [{**x, **({"color": dict(zip(("$color", "$accent", "$hair"), own)).get(x["color"], x["color"])} if x.get("color") else {})} for x in real]
    gone = {n for x in real for n in x.get("instead", [])}
    return real, [x for x in wears if "worn" not in x and (x.get("keep") or not gone & {x.get("mesh"), x.get("on"), x.get("tag")})]


def wardrobe() -> dict:
    """{outfit: [{"worn": name, "instead": [...], "color": ...}]}: what the finished outfits wear on this computer, from outfits.json beside the clothes."""
    f = folder() / "outfits.json"
    return _wardrobe(f.stat().st_mtime_ns) if f.is_file() else {}


def give(outfit: str, name: str, instead=(), color: str | None = None) -> None:
    """From now on that finished outfit has this on, in every film this computer draws. The same thing given twice is there once."""
    f = folder() / "outfits.json"
    all_ = dict(wardrobe())
    all_[outfit] = [x for x in all_.get(outfit, []) if x.get("worn") != name] + [{"worn": name, **({"color": color} if color else {}), **({"instead": list(instead)} if instead else {})}]
    f.write_text(json.dumps(all_, indent=1), "utf-8")


def give_picture(outfit: str, kind: str, name: str, mood: str | None = None) -> None:
    """From now on that outfit has this face, shirt, trousers or t-shirt picture (see `flame.classic`), in every film this computer draws; a face can be for one mood only."""
    f = folder() / "outfits.json"
    all_ = dict(wardrobe())
    own = dict(next((x for x in all_.get(outfit, []) if "worn" not in x), {}))
    if mood:
        own["faces"] = {**own.get("faces", {}), mood: name}
    else:
        own[kind] = name
    all_[outfit] = [x for x in all_.get(outfit, []) if "worn" in x] + [own]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(all_, indent=1), "utf-8")


@lru_cache(4)
def _wardrobe(stamp) -> dict:
    return json.loads((folder() / "outfits.json").read_text("utf-8"))


@lru_cache(None)
def _load(name: str, stamp) -> dict:
    with np.load(folder() / f"{name}.npz", allow_pickle=False) as d:
        q = dict(d)
    i = q["t"].reshape(-1)
    rest = forward({})[1]
    q["rest"] = np.array([rest[j].p for j in JOINTS])
    q.update({k: q[k][i] for k in ("v", "n", "uv", "j", "w")})
    q["covers"] = {j for j, k in covered(q).items() if k > 0.45 and j != "Neck"}
    return q


def load(name: str) -> dict | None:
    """A thing by its name, corner by corner, or None if this computer does not have it."""
    f = folder() / f"{name}.npz"
    return _load(name, f.stat().st_mtime_ns) if f.is_file() else None


def posed(q: dict, joints: dict, k: float = 1.0) -> np.ndarray:
    """Rows of place, normal and place on the picture, for a body whose joints stand like this: every corner follows its bones."""
    R, P = np.array([joints[j].r for j in JOINTS]), np.array([joints[j].p for j in JOINTS])
    j, w = q["j"], q["w"]
    V, N = np.zeros((len(j), 3)), np.zeros((len(j), 3))
    for c in range(j.shape[1]):
        g, r = w[:, c:c + 1], R[j[:, c]]
        if g.max() > 0:
            V += g * (np.einsum("nij,nj->ni", r, (q["v"] - q["rest"][j[:, c]]) * k) + P[j[:, c]])
            N += g * np.einsum("nij,nj->ni", r, q["n"])
    return np.hstack([V, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), q["uv"] * (1, -1) + (0, 1)]).astype(np.float32)


def shape(x: dict, joints: dict) -> tuple:
    """(mesh for one picture, its colour where nobody can draw pictures on cloth): a real thing on a body whose joints stand like this, for flame.over."""
    from .people import Loose
    D = posed(load(x["worn"]), joints)
    mesh = Loose((D[:, :3], D[:, 3:6], np.arange(len(D)).reshape(-1, 3)))
    mesh.uv, mesh.picture = D[:, 6:8], "worn:" + json.dumps([x["worn"], x.get("color")])
    return mesh, tuple(float(q) for q in picture(x["worn"], x.get("color"))[::16, ::16, :3].reshape(-1, 3).mean(axis=0))


@lru_cache(64)
def _picture(name: str, stamp, color: str | None) -> np.ndarray:
    p = load(name)["picture"].astype(np.float32) / 255
    if color:  # its own light and shade in another colour
        g = p @ (0.3, 0.59, 0.11)
        p = np.clip((g / max(float(np.percentile(g, 85)), 0.05))[..., None] ** 0.9 * np.array([int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]), 0, 1)
    return np.dstack([p, np.ones(p.shape[:2])]).astype(np.float32)


def picture(name: str, color: str | None = None) -> np.ndarray:
    return _picture(name, (folder() / f"{name}.npz").stat().st_mtime_ns, color)


__all__ = ["bring", "dressed", "folder", "give", "give_picture", "load", "names", "picture", "posed", "shape", "skin", "wardrobe"]
