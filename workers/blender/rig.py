"""Reads the fifteen parts of an R15 character out of a Blender, FBX, glTF or OBJ file. Runs inside Blender; scripts in the file stay off.

blender --background --factory-startup --disable-autoexec --python rig.py -- FILE OUT.npz
Every part is written as it stands in the rest pose: points and normals per corner in studs (x right, y up, front towards -z), triangles."""
import sys
from pathlib import Path

import bpy
import numpy as np

PARTS = ("Head", "UpperTorso", "LowerTorso", *(s + p for s in ("Left", "Right") for p in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")))


def opened(f: Path) -> None:
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    kind = f.suffix.lower()
    if kind == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(f), load_ui=False, use_scripts=False)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {".fbx": bpy.ops.import_scene.fbx, ".glb": bpy.ops.import_scene.gltf, ".gltf": bpy.ops.import_scene.gltf, ".obj": bpy.ops.wm.obj_import}[kind](filepath=str(f))


def plain(name: str) -> str:
    return "".join(c for c in name.split(".")[0] if c.isalnum()).lower()


def main() -> None:
    f, out = (Path(x) for x in sys.argv[sys.argv.index("--") + 1:][:2])
    opened(f)
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"
    bpy.context.view_layer.update()
    want, data = {plain(p): p for p in PARTS}, {}
    for o in bpy.data.objects:
        part = want.get(plain(o.name)) if o.type == "MESH" else None
        if not part or not o.data.polygons or f"{part}/v" in data:
            continue
        m, M = o.data, np.array(o.matrix_world)
        m.calc_loop_triangles()
        at = np.array([v.co for v in m.vertices]) @ M[:3, :3].T + M[:3, 3]
        n = np.array([c.vector for c in m.corner_normals]) @ np.linalg.inv(M[:3, :3])
        turn = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # Blender's up is z
        data[f"{part}/v"] = at[[c.vertex_index for c in m.loops]] @ turn.T
        data[f"{part}/n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) @ turn.T
        data[f"{part}/t"] = np.array([list(t.loops) for t in m.loop_triangles])
    np.savez_compressed(out, **data)


if __name__ == "__main__":
    main()
