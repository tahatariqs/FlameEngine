"""Flame's Blender worker. Runs one validated job file and writes files plus a report.

    blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python worker.py -- job.json

Blender is Z-up; Flame and Roblox are Y-up. Exports use (x, z, -y). One Blender unit is one stud.
"""
import json
import math
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    for name in ("cycles", "io_scene_gltf2"):
        addon_utils.enable(name)
    return bpy.context.scene


def cycles(scene, px, samples, transparent=True, transform="Standard"):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.seed = 7
    scene.render.resolution_x = scene.render.resolution_y = px
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.view_settings.view_transform = transform


def camera(scene, loc, target, ortho=None, fov=40):
    from mathutils import Vector
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    else:
        cam.data.angle = math.radians(fov)
    scene.camera = cam
    return cam


def light(scene, kind, loc, energy, color=(1, 1, 1), size=2.0):
    from mathutils import Vector
    d = bpy.data.lights.new(kind, kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    o = bpy.data.objects.new(kind, d)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def world(scene, color, strength):
    w = bpy.data.worlds.new("W")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


def main():
    job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
    out = job["out"]
    os.makedirs(out, exist_ok=True)
    started = time.time()
    import fluids
    import liquid
    import meshes
    import shaders
    tasks = {"probe": probe, "smoke-sim": fluids.simulate, "smoke-render": fluids.render, "liquid-sim": liquid.simulate, "shader-bake": shaders.bake,
             "mesh": meshes.build, "fracture": meshes.fracture, "ribbon-rig": meshes.ribbon_rig, "views": meshes.views}
    report = tasks[job["task"]](job, out) or {}
    report.update(task=job["task"], blender=bpy.app.version_string, seconds=round(time.time() - started, 2),
                  files=sorted(f for f in os.listdir(out) if os.path.isfile(os.path.join(out, f)) and f != "report.json"))
    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("FLAME_DONE", job["task"], report["seconds"], flush=True)


def probe(job, out):
    """Exercise a render, a glTF export and a tiny fluid bake. A binary on PATH proves none of them."""
    s = reset()
    r = {"render": False, "gltf": False, "fluid": False}
    bpy.ops.mesh.primitive_cube_add(size=1)
    cube = bpy.context.object
    camera(s, (3, -3, 2), (0, 0, 0))
    world(s, (1, 1, 1), 1)
    cycles(s, 32, 2)
    s.render.filepath = os.path.join(out, "probe.png")
    bpy.ops.render.render(write_still=True)
    r["render"] = os.path.exists(s.render.filepath)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "probe.glb"), export_format="GLB")
    r["gltf"] = os.path.exists(os.path.join(out, "probe.glb"))
    r["hasCellFracture"] = hasattr(bpy.types, "OBJECT_OT_add_fracture_cell_objects")
    with open(os.path.join(out, "report.json"), "w") as f:  # survives if the solver aborts the process
        json.dump({**r, "task": "probe", "blender": bpy.app.version_string, "partial": True}, f)
    if job.get("fluid", True):
        import fluids
        bpy.data.objects.remove(cube)
        rep = fluids.simulate({"resolution": 16, "frames": 4, "seed": 1}, os.path.join(out, "sim"))
        r["fluid"] = rep["peakDensity"] > 0
    return r


if __name__ == "__main__":
    main()
