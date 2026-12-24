"""Bake a procedural material to an image. This is a UV bake on a plane, not a render of a volume."""
import math
import os

import bpy


def bake(job, out):
    from worker import cycles, reset
    s = reset()
    p, px = job["params"], job["px"]
    bpy.ops.mesh.primitive_plane_add(size=2)
    ob = bpy.context.object
    m = bpy.data.materials.new("Plasma")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    uv = N("ShaderNodeTexCoord")
    sep = N("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs[0])

    def math_node(op, a, b=None):
        n = N("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        return n.outputs[0]

    # Wrap both axes onto circles in 4D so the bake tiles exactly.
    tau = 2 * math.pi
    r = p["scale"] / tau
    ang_u, ang_v = math_node("MULTIPLY", sep.outputs[0], tau), math_node("MULTIPLY", sep.outputs[1], tau)
    comb = N("ShaderNodeCombineXYZ")
    for i, (f, a) in enumerate((("COSINE", ang_u), ("SINE", ang_u), ("COSINE", ang_v))):
        nt.links.new(math_node("ADD", math_node("MULTIPLY", math_node(f, a), r), 10.0 + job["seed"] % 97), comb.inputs[i])
    w = math_node("MULTIPLY", math_node("SINE", ang_v), r)
    noise = N("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    nt.links.new(comb.outputs[0], noise.inputs["Vector"])
    nt.links.new(w, noise.inputs["W"])
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = p["detail"]
    noise.inputs["Roughness"].default_value = 0.58
    noise.inputs["Distortion"].default_value = p["distortion"]
    # Thin bright filaments where the noise crosses its middle value.
    d = math_node("ABSOLUTE", math_node("SUBTRACT", noise.outputs[0], 0.5))
    line = math_node("POWER", math_node("SUBTRACT", 1.0, math_node("MINIMUM", math_node("MULTIPLY", d, p["sharpness"]), 1.0)), 2.2)
    ramp = N("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1)
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(line, ramp.inputs[0])
    em = N("ShaderNodeEmission")
    nt.links.new(ramp.outputs[0], em.inputs[0])
    o = N("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], o.inputs[0])
    img = bpy.data.images.new("bake", px, px, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    t = N("ShaderNodeTexImage")
    t.image = img
    nt.nodes.active = t
    ob.data.materials.append(m)
    cycles(s, px, 4, transparent=False)
    s.render.bake.margin = 0
    bpy.ops.object.bake(type="EMIT")
    img.filepath_raw = os.path.join(os.path.abspath(out), "mask.png")
    img.file_format = "PNG"
    img.save()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), "source.blend"))
    return {"bake": "EMIT to UV image, linear mask", "tiles": "uv", "px": px}
