"""Geometry jobs: generated props, prepared fracture, a rigged ribbon strip and neutral inspection renders."""
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector


# --- shared helpers -------------------------------------------------------------------------
def to_roblox(v):
    return [round(v[0], 5), round(v[2], 5), round(-v[1], 5)]


def new_object(name, bm, material=None, smooth_deg=32):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for m in material if isinstance(material, (list, tuple)) else [material] if material else []:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    for e in me.edges:
        e.use_edge_sharp = False
    me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    return ob


def material(name, color, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def topology(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bad = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    flipped = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    seen, parts = set(), 0
    for v in bm.verts:
        if v in seen:
            continue
        parts += 1
        stack = [v]
        while stack:
            q = stack.pop()
            if q in seen:
                continue
            seen.add(q)
            stack += [e.other_vert(q) for e in q.link_edges]
    r = {"triangles": len(bm.faces), "vertices": len(bm.verts), "openEdges": bad, "reversedEdges": flipped, "shells": parts,
         "degenerateTriangles": sum(1 for f in bm.faces if f.calc_area() < 1e-9), "volume": round(bm.calc_volume(signed=True), 6)}
    bm.free()
    return r


def mesh_data(ob, center=None):
    """Triangles with split normals and UVs in Roblox axes, small enough to rebuild through EditableMesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    c = Vector(center) if center is not None else Vector((0, 0, 0))
    uv = me.uv_layers.active.data if me.uv_layers.active else None
    verts = [to_roblox(v.co - c) for v in me.vertices]
    corner, index, tris, slots = [], {}, [], []
    for t in me.loop_triangles:
        row = []
        for li in t.loops:
            n = to_roblox(me.corner_normals[li].vector)
            u = (round(uv[li].uv[0], 5), round(1 - uv[li].uv[1], 5)) if uv else (0, 0)
            key = (*[round(x, 3) for x in n], *u)
            if key not in index:
                index[key] = len(corner)
                corner.append([*[round(x, 3) for x in n], *u])
            row.append([me.loops[li].vertex_index, index[key]])
        tris.append(row)
        slots.append(t.material_index)
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    return {"vertices": verts, "corners": corner, "triangles": tris, "slots": slots, "min": lo, "max": hi,
            "size": [round(b - a, 5) for a, b in zip(lo, hi)]}


def unwrap(ob, angle=50):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")


def export(objects, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True)


def loft(bm, rings, cap=True, slot=0):
    """Skin equal-length closed rings; caps are n-gons, triangulated later by the exporter."""
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = slot
    if cap:
        bm.faces.new(list(reversed(vs[0]))).material_index = slot
        bm.faces.new(vs[-1]).material_index = slot
    return vs


# --- props --------------------------------------------------------------------------------------
def sword(p, rnd):
    """Blade along +Z, edge along X. Flattened hexagon with a fuller, a flared guard, a waisted grip and a faceted pommel."""
    L, W, T = p["length"], p["width"], p["thickness"]
    curve, taper = p["curvature"], p["taper"]
    steel, dark, brass = (material("Blade", (0.55, 0.62, 0.70), 0.22, 1.0), material("Grip", (0.05, 0.05, 0.08), 0.7),
                          material("Guard", (0.60, 0.42, 0.18), 0.35, 1.0))
    bm = bmesh.new()
    rings, n = [], 18
    for i in range(n + 1):
        s = i / n
        z = L * (s if s < 0.82 else 0.82 + (s - 0.82))
        k = 1 - taper * s
        tip = 1.0 if s < 0.84 else max(0.0, 1 - ((s - 0.84) / 0.16) ** 1.6)
        w, t = W / 2 * k * tip + 0.004, T / 2 * (1 - 0.45 * s) * (0.25 + 0.75 * tip) + 0.003
        x0 = curve * L * s * s
        fuller = p["fuller"] * t * (1 - min(1, max(0, (s - 0.55) / 0.15))) * min(1, s / 0.05 if s else 0)
        # edge, bevel, fuller shoulder, fuller floor, mirrored round the section
        half = [(-w, 0), (-w * 0.52, t), (-w * 0.2, t), (0, t - fuller), (w * 0.2, t), (w * 0.52, t)]
        ring = half + [(-x, -y) for x, y in half]
        rings.append([(x0 + x, y, z) for x, y in ring])
    loft(bm, rings)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    blade = new_object("Blade", bm, steel, 24)

    bm = bmesh.new()
    G, rings = p["guardWidth"] / 2, []
    for i in range(13):
        q = -1 + 2 * i / 12
        a = abs(q)
        h, d = 0.17 * (1 - 0.35 * a) + 0.10 * max(0, a - 0.8) * 5, 0.20 * (1 - 0.45 * a)
        z = -0.10 + p["guardSweep"] * a**2.2
        rings.append([(q * G, d * math.cos(t), z + h * math.sin(t)) for t in [2 * math.pi * j / 8 + math.pi / 8 for j in range(8)]])
    loft(bm, rings)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    guard = new_object("Guard", bm, brass, 40)

    bm = bmesh.new()
    H, rings = p["gripLength"], []
    for i in range(15):
        q = i / 14
        r = 0.125 * (1 - 0.18 * math.sin(math.pi * q)) * (1.07 if i % 2 else 0.96)
        rings.append([(r * 1.15 * math.cos(t), r * 0.85 * math.sin(t), -0.20 - H * q) for t in [2 * math.pi * j / 10 for j in range(10)]])
    loft(bm, rings)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    grip = new_object("Grip", bm, dark, 50)

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.21)
    for v in bm.verts:
        v.co = Vector((v.co.x, v.co.y * 0.8, v.co.z * 1.1 - 0.20 - H - 0.10))
    pommel = new_object("Pommel", bm, brass, 10)
    sockets = {"root": (0, 0, -0.30 - H), "grip": (0, 0, -0.20 - H / 2), "guard": (0, 0, -0.10), "blade-base": (0, 0, 0.05),
               "edge": (W / 2 + curve * L * 0.25, 0, L * 0.5), "tip": (curve * L, 0, L)}
    return [blade, guard, grip, pommel], sockets


def rock(p, rnd):
    """A chipped stone: a deformed icosphere cut by random planes."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.6)
    for v in bm.verts:
        v.co *= 1 + rnd.uniform(-0.10, 0.10)
    for _ in range(p["cuts"]):
        n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        cut(bm, n * rnd.uniform(0.33, 0.48), n)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return [new_object("Rock", bm, material("Rock", (0.16, 0.15, 0.19), 0.9), 12)], {"root": (0, 0, 0)}


def crystal(p, rnd):
    bm = bmesh.new()
    h, r, k = p["height"], p["radius"], p["sides"]
    radii = [r * rnd.uniform(0.82, 1.12) for _ in range(k)]
    ring = lambda z, s, tw: [(radii[i] * s * math.cos(2 * math.pi * i / k + tw), radii[i] * s * math.sin(2 * math.pi * i / k + tw), z) for i in range(k)]
    loft(bm, [ring(-h * 0.5, 0.12, 0), ring(-h * 0.28, 1, 0), ring(h * 0.12, 0.92, 0.05), ring(h * 0.5, 0.04, 0.05)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return [new_object("Crystal", bm, material("Crystal", (0.35, 0.75, 0.85), 0.12), 5)], {"root": (0, 0, 0), "tip": (0, 0, h / 2)}


def band(p, rnd):
    """A tilted-disk rim: an open-looking but closed ring with a lens section and repeating notches."""
    bm = bmesh.new()
    R, w, t, n = p["radius"], p["width"], p["thickness"], p["segments"]
    sec = [(-w / 2, 0), (0, t / 2), (w / 2, 0), (0, -t / 2)]
    rows = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 - (0.35 if p["notches"] and (i * p["notches"] // n) % 2 else 0)
        rows.append([bm.verts.new(((R + x * k) * math.cos(a), (R + x * k) * math.sin(a), z * k)) for x, z in sec])
    for i in range(n):
        A, B = rows[i], rows[(i + 1) % n]
        for j in range(4):
            bm.faces.new((A[j], B[j], B[(j + 1) % 4], A[(j + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return [new_object("Band", bm, material("Band", (0.7, 0.9, 1.0), 0.3, 0, 2), 30)], {"root": (0, 0, 0)}


def axis_test(p, rnd):
    """Asymmetric calibration solid: long +X arm, medium +Y (Blender) arm, short up arm, offset pivot, named tip."""
    bm = bmesh.new()
    for size, at in (((3, 0.4, 0.4), (1.5, 0, 0)), ((0.4, 2, 0.4), (0, 1.2, 0)), ((0.4, 0.4, 1), (0, 0, 0.7))):
        q = bmesh.new()
        bmesh.ops.create_cube(q, size=1, matrix=__import__("mathutils").Matrix.LocRotScale(Vector(at), None, Vector(size)))
        me = bpy.data.meshes.new("t")
        q.to_mesh(me)
        bm.from_mesh(me)
        q.free()
    return [new_object("AxisTest", bm, material("Axis", (0.8, 0.3, 0.2)), 30)], {"root": (0, 0, 0), "tip": (3, 0, 0)}


SHAPES = {"sword": sword, "rock": rock, "crystal": crystal, "band": band, "axis-test": axis_test}


def finish(objs, sockets, out, extra=None):
    for o in objs:
        unwrap(o)
    empties = []
    for name, at in sockets.items():
        e = bpy.data.objects.new("socket-" + name, None)
        bpy.context.scene.collection.objects.link(e)
        e.location = at
        empties.append(e)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), "source.blend"))
    export([*objs, *empties], os.path.join(out, "mesh.glb"))
    parts = {o.name: {**mesh_data(o), "topology": topology(o), "materials": [m.name for m in o.data.materials],
                      "color": [round(c, 4) for c in next(n for n in o.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3]]}
             for o in objs}
    data = {"parts": parts, "sockets": {k: to_roblox(Vector(v)) for k, v in sockets.items()}, **(extra or {})}
    with open(os.path.join(out, "mesh.json"), "w") as f:
        json.dump(data, f, separators=(",", ":"))
    return {"topology": {k: v["topology"] for k, v in parts.items()}, "sockets": data["sockets"],
            "size": {k: v["size"] for k, v in parts.items()}}


def build(job, out):
    from worker import reset
    reset()
    objs, sockets = SHAPES[job["shape"]](job["params"], random.Random(job["seed"]))
    r = finish(objs, sockets, out)
    render_views(objs, out, job.get("px", 320))
    return r


# --- fracture -------------------------------------------------------------------------------------
def cut(bm, co, no, slot=None):
    """Keep the half behind the plane and seal the opening. Returns the new cap faces."""
    g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=co, plane_no=no,
                               clear_outer=True, clear_inner=False)
    edges = [e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and len(e.link_faces) == 1]
    if not edges:
        return []
    caps = bmesh.ops.holes_fill(bm, edges=edges, sides=0)["faces"]
    if slot is not None:
        uv = bm.loops.layers.uv.verify()
        n = Vector(no).normalized()
        a = n.orthogonal().normalized()
        b = n.cross(a)
        for f in caps:
            f.material_index = slot
            for l in f.loops:
                l[uv].uv = (l.vert.co.dot(a) * 0.2 + 0.5, l.vert.co.dot(b) * 0.2 + 0.5)
    return caps


def base_solid(job, rnd):
    kind, p = job["solid"], job["params"]
    bm = bmesh.new()
    if kind == "disk":
        n = 40
        rings = []
        for z, s in ((-0.5, 0.90), (-0.36, 1.0), (0.36, 1.0), (0.5, 0.92)):
            rings.append([(p["radius"] * s * math.cos(2 * math.pi * i / n), p["radius"] * s * math.sin(2 * math.pi * i / n), z * p["thickness"]) for i in range(n)])
        loft(bm, rings)
    elif kind == "crystal":
        return crystal({"height": p["height"], "radius": p["radius"], "sides": 7}, rnd)[0][0]
    else:
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((v.co.x * p["radius"] * 2, v.co.y * p["radius"] * 2, v.co.z * p["thickness"]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object("Solid", bm, material("Basalt", (0.06, 0.06, 0.075), 0.85), 30)


def fracture(job, out):
    """Cut into two halves, optionally break each half into seeded cells, and prove nothing went missing."""
    from worker import reset
    reset()
    rnd = random.Random(job["seed"])
    solid = base_solid(job, rnd)
    unwrap(solid)
    whole = topology(solid)
    if whole["openEdges"]:
        raise RuntimeError(f"The solid has {whole['openEdges']} open edges, so a cut cannot be sealed.")
    seam = material("Seam", (1.0, 0.32, 0.05), 0.4, 0, 6)
    solid.data.materials.append(seam)
    plane_no = Vector(job["planeNormal"]).normalized()
    plane_co = Vector(job["planePoint"])
    pieces = []
    for half, sign in (("upper", 1), ("lower", -1)):
        cells = job["cells"][half]
        base = bmesh.new()
        base.from_mesh(solid.data)
        cut(base, plane_co, -plane_no * sign, slot=1)
        lo = [min(v.co[i] for v in base.verts) for i in range(3)]
        hi = [max(v.co[i] for v in base.verts) for i in range(3)]
        seeds = [Vector([rnd.uniform(lo[i], hi[i]) for i in range(3)]) for _ in range(cells)]
        for i in range(max(1, cells)):
            bm = base.copy()
            for j in range(cells):
                if j != i:
                    d = seeds[j] - seeds[i]
                    if bm.faces:
                        cut(bm, (seeds[i] + seeds[j]) / 2, d.normalized(), slot=1)
            if len(bm.faces) < 4:
                bm.free()
                continue
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            pieces.append((half, new_object(f"{half}-{i + 1}", bm, [solid.data.materials[0], seam], 28)))
            bm.free()
        base.free()
    rows, total = [], 0.0
    for half, o in pieces:
        t = topology(o)
        total += t["volume"]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        c = sum((f.calc_center_median() * f.calc_area() for f in bm.faces), Vector()) / sum(f.calc_area() for f in bm.faces)
        bm.free()
        data = mesh_data(o, c)
        rows.append({"id": o.name, "half": half, "center": to_roblox(c), "volume": t["volume"], "topology": t,
                     "cutNormal": to_roblox(plane_no * (1 if half == "upper" else -1)), **data})
    rows.sort(key=lambda r: -r["volume"])
    err = abs(total - whole["volume"]) / whole["volume"]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), "source.blend"))
    objs = [o for _, o in pieces]
    export(objs, os.path.join(out, "mesh.glb"))
    with open(os.path.join(out, "fracture.json"), "w") as f:
        json.dump({"pieces": rows, "solid": {**mesh_data(solid), "topology": whole}, "planeNormal": to_roblox(plane_no)}, f, separators=(",", ":"))
    solid.hide_render = True
    render_views(objs, out, job.get("px", 320), explode=0.0, tag="reassembled")
    for half, o in pieces:
        o.location += plane_no * (0.7 if half == "upper" else -0.7)
    render_views(objs, out, job.get("px", 320), tag="separated")
    return {"pieces": len(rows), "wholeVolume": whole["volume"], "pieceVolume": round(total, 6), "volumeError": round(err, 6),
            "openEdges": sum(r["topology"]["openEdges"] for r in rows), "smallestPieceShare": round(rows[-1]["volume"] / total, 5)}


# --- rigged strip --------------------------------------------------------------------------------
def ribbon_rig(job, out):
    """A two-sided strip skinned to a bone chain, for the prepared (non-EditableMesh) ribbon path."""
    from worker import reset
    reset()
    L, W, n, m = job["length"], job["width"], job["segments"], job["bones"]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    th = 0.02
    rows = []
    for i in range(n + 1):
        u = i / n
        rows.append([[bm.verts.new((W * (v - 0.5), s * th / 2, L * u)) for v in (0, 0.5, 1)] for s in (1, -1)])
    for i in range(n):
        for s in (0, 1):
            for j in range(2):
                q = (rows[i][s][j], rows[i][s][j + 1], rows[i + 1][s][j + 1], rows[i + 1][s][j])
                f = bm.faces.new(q if s else tuple(reversed(q)))
                for l in f.loops:
                    l[uv].uv = (l.vert.co.z / L, l.vert.co.x / W + 0.5)
    for i in range(n):  # close the thin rim
        for j in (0, 2):
            f = bm.faces.new((rows[i][0][j], rows[i + 1][0][j], rows[i + 1][1][j], rows[i][1][j]))
            for l in f.loops:
                l[uv].uv = (l.vert.co.z / L, 0 if j == 0 else 1)
    for r in (rows[0], rows[-1]):
        for j in range(2):
            f = bm.faces.new((r[0][j], r[0][j + 1], r[1][j + 1], r[1][j]))
            for l in f.loops:
                l[uv].uv = (l.vert.co.z / L, l.vert.co.x / W + 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_object("Ribbon", bm, material("Ribbon", (0.15, 0.15, 0.4), 0.6), 60)
    arm = bpy.data.objects.new("RibbonRig", bpy.data.armatures.new("RibbonRig"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    prev = None
    for i in range(m):
        b = arm.data.edit_bones.new(f"Seg{i + 1:02d}")
        b.head, b.tail = (0, 0, L * i / m), (0, 0, L * (i + 1) / m)
        b.parent, prev = prev, b
    bpy.ops.object.mode_set(mode="OBJECT")
    for i in range(m):
        ob.vertex_groups.new(name=f"Seg{i + 1:02d}")
    worst = 0
    for v in ob.data.vertices:
        x = v.co.z / L * m - 0.5
        a = min(m - 1, max(0, math.floor(x)))
        w = min(1, max(0, x - a))
        ob.vertex_groups[a].add([v.index], 1 - w, "REPLACE")
        if w > 0 and a + 1 < m:
            ob.vertex_groups[a + 1].add([v.index], w, "REPLACE")
        worst = max(worst, sum(1 for g in v.groups if g.weight > 0))
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), "source.blend"))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "mesh.glb"), export_format="GLB", use_selection=True, export_yup=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(out, "mesh.glb"))
    back = [o for o in bpy.data.objects if o not in before]
    bones = [b.name for o in back if o.type == "ARMATURE" for b in o.data.bones]
    return {"topology": topology(ob), "bones": m, "maxInfluences": worst, "roundTripBones": len(bones)}


# --- inspection --------------------------------------------------------------------------------
def render_views(objs, out, px, explode=0.0, tag="views"):
    from worker import camera, cycles, light, world
    s = bpy.context.scene
    pts = [o.matrix_world @ v.co + o.location * 0 for o in objs for v in o.data.vertices]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    c = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
    r = max((p - c).length for p in pts)
    if not any(o.type == "LIGHT" for o in s.objects):
        light(s, "SUN", (-3, -5, 7), 3.2)
        light(s, "SUN", (6, 2, 2), 1.0, (0.7, 0.8, 1))
        world(s, (0.20, 0.22, 0.27), 1.0)
    cycles(s, px, 12, transparent=False)
    s.cycles.use_denoising = True
    for name, d in (("front", (0, -1, 0)), ("side", (1, 0, 0)), ("three-quarter", (0.75, -0.9, 0.55))):
        camera(s, c + Vector(d).normalized() * r * 6, c, ortho=r * 2.15)
        s.render.filepath = os.path.join(os.path.abspath(out), f"{tag}-{name}.png")
        bpy.ops.render.render(write_still=True)


def views(job, out):
    """Render any GLB from neutral angles. Used to look at imports and at other tools' output the same way."""
    from worker import reset
    reset()
    bpy.ops.import_scene.gltf(filepath=job["file"])
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.context.view_layer.update()
    render_views(objs, out, job.get("px", 320))
    return {"objects": [o.name for o in bpy.context.scene.objects], "topology": {o.name: topology(o) for o in objs},
            "locations": {o.name: to_roblox(o.matrix_world.translation) for o in bpy.context.scene.objects},
            "sizeRoblox": {o.name: [round(o.dimensions[0], 4), round(o.dimensions[2], 4), round(o.dimensions[1], 4)] for o in objs}}
