"""Gas simulation (Mantaflow) and its transparent render, kept as two stages so relighting never re-simulates."""
import math
import os

import bpy

FPS = 30


def simulate(job, out):
    from worker import reset
    s = reset()
    p = job
    os.makedirs(out, exist_ok=True)
    frames, res = p["frames"], p["resolution"]
    s.render.fps = FPS
    s.frame_start, s.frame_end = 1, frames
    size, height = p.get("domainWidth", 4.8), p.get("domainHeight", 5.0)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, height / 2))
    dom = bpy.context.object
    dom.name = "Domain"
    dom.scale = (size, size, height)
    bpy.ops.object.transform_apply(scale=True)
    mod = dom.modifiers.new("Fluid", "FLUID")
    mod.fluid_type = "DOMAIN"
    d = mod.domain_settings
    d.domain_type = "GAS"
    d.resolution_max = res
    d.cache_directory = os.path.join(os.path.abspath(out), "cache")
    d.cache_type = "ALL"
    d.cache_frame_start, d.cache_frame_end = 1, frames
    d.vorticity = p.get("vorticity", 0.6)
    d.alpha = p.get("densityBuoyancy", 0.6)
    d.beta = p.get("heatBuoyancy", 2.2)
    d.time_scale = p.get("timeScale", 1.0)
    d.use_dissolve_smoke = True
    d.use_dissolve_smoke_log = False
    d.dissolve_speed = int(p.get("dissolveFrames", 52))
    d.use_adaptive_domain = False
    d.timesteps_max = p.get("maxSubsteps", 4)
    if p.get("noise"):
        d.use_noise = True
        d.noise_scale = 2
        d.noise_strength = p["noise"]

    # An off-centre pair of sources makes the plume roll to one side instead of rising as a symmetric mushroom.
    burst = p.get("burstFrames", 7)
    for i, (x, y, r, v) in enumerate(((0.0, 0.0, 0.58, 1.0), (0.32, 0.10, 0.34, 1.35), (-0.30, -0.08, 0.30, 0.8))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, 0.55), segments=20, ring_count=12)
        o = bpy.context.object
        o.name = f"Source{i}"
        o.hide_render = True
        m = o.modifiers.new("Fluid", "FLUID")
        m.fluid_type = "FLOW"
        f = m.flow_settings
        f.flow_type, f.flow_behavior = "SMOKE", "INFLOW"
        f.density, f.temperature = p.get("density", 1.6), p.get("heat", 1.8)
        f.use_initial_velocity = True
        f.velocity_factor = 0
        f.velocity_coord = (0.35 * v * (1 if x >= 0 else -1), 0.1, p.get("launch", 4.2) * v)
        f.use_inflow = True
        f.keyframe_insert("use_inflow", frame=1)
        f.use_inflow = False
        f.keyframe_insert("use_inflow", frame=burst + i)
    # A small obstacle above the source splits the head so the top rolls.
    if p.get("obstacle", True):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(-0.1, 0.05, 2.0))
        o = bpy.context.object
        o.name, o.hide_render = "Splitter", True
        m = o.modifiers.new("Fluid", "FLUID")
        m.fluid_type = "EFFECTOR"

    bpy.context.view_layer.objects.active = dom
    for o in s.objects:
        o.select_set(o == dom)
    bpy.ops.fluid.bake_all()
    stats = []
    for fr in range(1, frames + 1):
        s.frame_set(fr)
        g = dom.evaluated_get(bpy.context.evaluated_depsgraph_get()).modifiers["Fluid"].domain_settings.density_grid
        stats.append(round(float(sum(g)), 2) if len(g) else 0.0)
    s.frame_set(max(1, frames // 3))
    peak = max(dom.evaluated_get(bpy.context.evaluated_depsgraph_get()).modifiers["Fluid"].domain_settings.density_grid or [0.0])
    d.cache_directory = "//cache"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), "simulation.blend"))
    vdb = sum(1 for f in os.listdir(os.path.join(out, "cache", "data")) if f.endswith(".vdb"))
    return {"solver": "Mantaflow gas", "gridVoxelsLongestSide": res, "frames": frames, "cachedFrames": vdb,
            "totalDensityByFrame": stats, "peakDensity": round(float(peak), 4), "fps": FPS,
            "domain": [size, size, height], "settings": {k: v for k, v in p.items() if k not in ("out", "task")}}


def render(job, out):
    from worker import camera, cycles, light, world
    bpy.ops.wm.open_mainfile(filepath=os.path.join(job["sim"], "simulation.blend"))
    s = bpy.context.scene
    dom = bpy.data.objects["Domain"]
    dom.modifiers["Fluid"].domain_settings.cache_directory = os.path.join(os.path.abspath(job["sim"]), "cache")
    p = job
    mat = bpy.data.materials.new("Smoke")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*p.get("albedo", (0.86, 0.86, 0.90)), 1)
    vol.inputs["Density"].default_value = p.get("volumeDensity", 9.0)
    vol.inputs["Anisotropy"].default_value = 0.2
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(vol.outputs[0], out_n.inputs["Volume"])
    dom.data.materials.clear()
    dom.data.materials.append(mat)
    size, height = p.get("domainWidth", 4.8), p.get("domainHeight", 5.0)
    frame = p.get("frameStuds", height * 0.98)
    camera(s, (0, -12, frame / 2 + 0.02), (0, 0, frame / 2 + 0.02), ortho=frame)
    light(s, "AREA", (-4, -3, 7), p.get("keyLight", 900), (1, 0.97, 0.92), 3)
    light(s, "AREA", (5, 3, 3), p.get("rimLight", 420), (0.75, 0.85, 1), 3)
    world(s, (0.6, 0.65, 0.75), p.get("fill", 0.45))
    cycles(s, p["px"], p["samples"])
    s.cycles.use_denoising = True  # OpenImageDenoise on the CPU; it also cleans stochastic volume alpha
    s.cycles.volume_bounces = 2
    s.cycles.volume_step_rate = p.get("stepRate", 1.0)
    for i, fr in enumerate(p["frames"]):
        s.frame_set(int(fr))
        # Fade the thin remainder over the last samples; the solver alone leaves a faint haze.
        q = i / max(1, len(p["frames"]) - 1)
        vol.inputs["Density"].default_value = p.get("volumeDensity", 9.0) * min(1.0, (1.0 - q) / 0.3 + 0.03)
        s.render.filepath = os.path.join(os.path.abspath(out), f"frame_{i + 1:02d}.png")
        bpy.ops.render.render(write_still=True)
        print("FLAME_PROGRESS", i + 1, len(p["frames"]), flush=True)
    return {"camera": {"type": "orthographic", "view": "front", "frameStuds": round(frame, 3), "pivot": "frame centre, fixed"},
            "film": "transparent, straight alpha PNG", "viewTransform": "Standard", "samples": p["samples"], "sourceFrames": p["frames"]}
