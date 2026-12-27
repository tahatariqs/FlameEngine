"""Bodies brought along: the parts of somebody's own R15 rig, for the pictures and films Flame draws.

`bring(file)` reads a .blend, .fbx, .glb or .obj through Blender once and keeps the fifteen parts in Flame's own folder. From then on every
picture shows that body. The file stays the user's: nothing of it goes into an effect, a clip or a game.
"""
from __future__ import annotations

import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import avatar
from .core import FlameError
from .motion import STAND, forward

JOINT = {"Head": "Neck", "UpperTorso": "Waist", "LowerTorso": "Root", **{s + p: s + j for s in ("Left", "Right") for p, j in (
    ("UpperArm", "Shoulder"), ("LowerArm", "Elbow"), ("Hand", "Wrist"), ("UpperLeg", "Hip"), ("LowerLeg", "Knee"), ("Foot", "Ankle"))}}
KINDS = (".blend", ".fbx", ".glb", ".gltf", ".obj")


def folder() -> Path:
    from .fetch import folder as tools
    return Path(os.environ.get("FLAME_RIGS") or tools() / "rigs")


def names() -> list[str]:
    """The bodies there are, the last one brought first."""
    d = folder()
    return [p.stem for p in sorted(d.glob("*.npz"), key=lambda p: -p.stat().st_mtime)] if d.is_dir() else []


@lru_cache(None)
def load(name: str) -> dict:
    """{joint: (points, normals, triangles)}, every part in its own frame."""
    with np.load(folder() / f"{name}.npz", allow_pickle=False) as d:
        return {j: (d[j + "/v"], d[j + "/n"], d[j + "/t"]) for j in JOINT.values()}


def fit(raw: dict) -> dict:
    """The parts as they stand in a file, cut up into the frames of the joints. A rig of another size is brought to the usual height."""
    lost = [p for p in JOINT if p + "/v" not in raw]
    if lost:
        raise FlameError("This is not a whole R15 character: " + ", ".join(lost) + (" is" if len(lost) == 1 else " are") + " missing.", "bad-rig", fix="The parts must be separate meshes with Roblox's names: Head, UpperTorso, LowerTorso, LeftUpperArm and so on.")
    V = {p: np.asarray(raw[p + "/v"], float) for p in JOINT}
    low, high = min(v[:, 1].min() for v in V.values()), max(v[:, 1].max() for v in V.values())
    rest = forward({})[1]
    k = 1.0
    if not 4.9 < high - low < 5.4:
        k = 5.1 / (high - low)
    hips = (V["LowerTorso"].min(axis=0) + V["LowerTorso"].max(axis=0)) / 2
    about = np.array([1, 1, 1]) if V["LeftHand"][:, 0].mean() < V["RightHand"][:, 0].mean() else np.array([-1, 1, -1])  # one that looks the other way is turned round
    out = {}
    for p, j in JOINT.items():
        v = (V[p] - (hips[0], low, hips[2])) * k * about - rest[j].p - (0, STAND, 0)
        out[j] = v.astype("f4"), (np.asarray(raw[p + "/n"]) * about).astype("f4"), np.asarray(raw[p + "/t"], "i4")
    return out


def keep(raw: dict, name: str) -> str:
    out = fit(raw)
    folder().mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder() / f"{name}.npz", **{f"{j}/{k}": x for j, m in out.items() for k, x in zip("vnt", m)})
    load.cache_clear()
    avatar.part.cache_clear()
    return name


def bring(file: Path, name: str | None = None) -> str:
    """Takes the body out of a rig file. Scripts inside the file are never run."""
    from . import resource
    from .tools import need, run
    file = Path(file)
    if not file.is_file():
        raise FlameError(f"There is no file {file}.", "no-file", str(file), "Give the path of the rig's file.")
    if file.suffix.lower() not in KINDS:
        raise FlameError(f"{file.name} is not a rig Flame can read.", "bad-rig", str(file), "Give it a " + ", ".join(KINDS) + " file with the fifteen parts of an R15 character.")
    name = re.sub(r"[^a-z0-9]+", "-", (name or file.stem).lower()).strip("-")[:40] or "rig"
    with tempfile.TemporaryDirectory(prefix="flame-rig-") as t:
        out, log = Path(t) / "raw.npz", Path(t) / "log.txt"
        code = run([str(need("blender")), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1", "--python", str(resource("workers", "blender", "rig.py")), "--", str(file.resolve()), str(out)], Path(t), 180, log)
        if code or not out.is_file():
            raise FlameError(f"Blender could not read {file.name}.", "bad-rig", str(file), " ".join(log.read_text("utf-8", "replace").split()[-40:]))
        with np.load(out, allow_pickle=False) as d:
            return keep(dict(d), name)
