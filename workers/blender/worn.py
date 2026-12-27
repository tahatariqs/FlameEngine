"""Reads clothes, hair and other things people wear out of a Blender, FBX, glTF or OBJ file. Runs inside Blender; scripts in the file stay off.

blender --background --factory-startup --disable-autoexec --python worn.py -- FILE OUT.npz
Everything is written as it stands in the rest pose: a place, a normal and a place on the picture per corner (x right, y up, front towards +z), triangles,
the bones each corner follows, and the cages (the skins between which Roblox stretches layered clothing from one body to another)."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

TURN = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # Blender's up is z


def opened(f: Path) -> None:
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    kind = f.suffix.lower()
    if kind == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(f), load_ui=False, use_scripts=False)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {".fbx": bpy.ops.import_scene.fbx, ".glb": bpy.ops.import_scene.gltf, ".gltf": bpy.ops.import_scene.gltf, ".obj": bpy.ops.wm.obj_import}[kind](filepath=str(f))


def pictures(o, room: Path) -> list:
    """The pictures the thing is painted with: where they lie, or a copy of those that are packed into the file."""
    out = []
    for m in o.data.materials:
        for n in m.node_tree.nodes if m and m.node_tree else []:
            if n.type == "TEX_IMAGE" and n.image:
                p = Path(bpy.path.abspath(n.image.filepath, library=n.image.library))
                if n.image.packed_file and not p.is_file():
                    p = room / ("".join(c if c.isalnum() or c in "_-" else "-" for c in Path(n.image.name).stem) + (p.suffix or ".png"))
                    p.write_bytes(n.image.packed_file.data)
                out.append(str(p))
    return out


def main() -> None:
    f, out = (Path(x) for x in sys.argv[sys.argv.index("--") + 1:][:2])
    opened(f)
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"
    bpy.context.view_layer.update()
    data, about = {}, []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.data.polygons:
            continue
        m, M, k = o.data, np.array(o.matrix_world), f"m{len(about)}"
        m.calc_loop_triangles()
        at = np.array([v.co for v in m.vertices]) @ M[:3, :3].T + M[:3, 3]
        n = np.array([c.vector for c in m.corner_normals]) @ np.linalg.inv(M[:3, :3])
        i = np.array([c.vertex_index for c in m.loops])
        data[f"{k}/v"], data[f"{k}/i"] = at[i] @ TURN.T, i
        data[f"{k}/n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) @ TURN.T
        data[f"{k}/t"] = np.array([list(t.loops) for t in m.loop_triangles])
        data[f"{k}/uv"] = np.array([d.uv for d in (m.uv_layers.active or m.uv_layers[0]).data]) if m.uv_layers else np.zeros((len(i), 2))
        groups = [g.name for g in o.vertex_groups]
        w = np.zeros((len(m.vertices), max(len(groups), 1)))
        for v in m.vertices:
            for g in v.groups:
                if g.group < len(groups):
                    w[v.index, g.group] = g.weight
        data[f"{k}/w"] = w[i]
        about.append({"name": o.name, "groups": groups, "pictures": pictures(o, out.parent)})
    data["about"] = np.array(json.dumps(about))
    np.savez_compressed(out, **data)


if __name__ == "__main__":
    main()
