"""Liquid simulation (Mantaflow FLIP): a tank of water, disturbed by a moving body, saved as light meshes that remember their speed.

Input arrays are Y-up studs. Inside Blender one unit is four studs, which keeps the solver in the range it was tuned for.
"""
import gzip
import os
import shutil
import struct

import bpy
import numpy as np

FPS, UNIT = 30, 0.25


def simulate(job, out):
    from worker import reset
    s, D = reset(), np.load(job["body"])
    P, tri, size, low = D["points"], D["triangles"], D["size"].astype(float), D["low"].astype(float)
    F, res = len(P), int(job["resolution"])
    s.render.fps, s.frame_start, s.frame_end, s.use_gravity = FPS, 1, F, False
    turn = lambda a: np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1) * UNIT  # Y-up studs to Z-up units
    a = turn(np.array([low, low + size])).reshape(2, 3)
    a0, a1 = a.min(0), a.max(0)

    def box(name, p, q):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(p + q) / 2)
        o = bpy.context.object
        o.name, o.scale = name, q - p
        bpy.ops.object.transform_apply(scale=True, location=False)
        return o
    dom = box("Domain", a0, a1)
    mod = dom.modifiers.new("Fluid", "FLUID")
    mod.fluid_type = "DOMAIN"
    d = mod.domain_settings
    d.domain_type, d.resolution_max, d.cache_type = "LIQUID", res, "ALL"
    d.cache_directory = os.path.join(os.path.abspath(out), "cache")
    d.cache_frame_start, d.cache_frame_end = 1, F
    d.use_mesh, d.mesh_scale, d.mesh_particle_radius = True, int(job["meshScale"]), 1.7
    d.mesh_concave_upper, d.mesh_concave_lower, d.mesh_smoothen_pos, d.mesh_smoothen_neg = 3.0, 0.6, 1, 1
    d.use_adaptive_timesteps, d.timesteps_max, d.timesteps_min, d.cfl_condition, d.flip_ratio = True, 6, 1, 4, 0.97
    d.gravity = (0, 0, -job["gravity"] * UNIT)
    d.use_collision_border_top = False  # what flies out of the top is gone; it must not hang from a ceiling
    level = low[1] + job["depth"]
    tank = box("Tank", a0 - 0.1, np.array([a1[0] + 0.1, a1[1] + 0.1, level * UNIT]))
    f = tank.modifiers.new("Fluid", "FLUID")
    f.fluid_type = "FLOW"
    f.flow_settings.flow_type, f.flow_settings.flow_behavior = "LIQUID", "GEOMETRY"
    B = turn(P)
    me = bpy.data.meshes.new("Body")
    me.from_pydata(B[0].tolist(), [], tri.tolist())
    body = bpy.data.objects.new("Body", me)
    s.collection.objects.link(body)
    cache = os.path.join(os.path.abspath(out), "body.pc2")
    with open(cache, "wb") as fh:
        fh.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, B.shape[1], 1.0, 1.0, F))
        fh.write(B.astype("<f4").tobytes())
    mc = body.modifiers.new("Cache", "MESH_CACHE")
    mc.cache_format, mc.filepath, mc.frame_start = "PC2", cache, 1
    e = body.modifiers.new("Fluid", "FLUID")
    e.fluid_type = "EFFECTOR"
    e.effector_settings.effector_type, e.effector_settings.subframes, e.effector_settings.surface_distance = "COLLISION", 3, 0.3
    for fr, z in ((1, 0.0), (F, 1e-4)):  # the solver only re-reads a body it believes is moving
        body.location.z = z
        body.keyframe_insert("location", frame=fr)
    if job["drag"] > 0:
        bpy.ops.object.effector_add(type="DRAG", location=(a0 + a1) / 2)
        bpy.context.object.field.linear_drag, bpy.context.object.field.quadratic_drag = 0, job["drag"]
    bpy.context.view_layer.objects.active = dom
    for o in s.objects:
        o.select_set(o == dom)
    bpy.ops.fluid.bake_all()
    rep = pack(os.path.join(out, "cache"), D, res, level, job, os.path.join(out, "liquid.npz"))
    shutil.rmtree(os.path.join(out, "cache"), ignore_errors=True)
    os.remove(cache)
    return {"solver": "Mantaflow FLIP liquid", "gridVoxelsLongestSide": res, "frames": F, "fps": FPS, **rep}


def read(path):
    b = gzip.open(path).read()
    n = int(np.frombuffer(b, "<i4", 1)[0])
    v, o = np.frombuffer(b, "<f4", n * 3, 4).reshape(-1, 3), 4 + n * 12
    o += 4 + 12 * int(np.frombuffer(b, "<i4", 1, o)[0])
    k = int(np.frombuffer(b, "<i4", 1, o)[0])
    return v, np.frombuffer(b, "<i4", k * 3, o + 4).reshape(-1, 3)


def cluster(P, T, cell):
    """Join points that share a small cube. Quick, never opens holes, and drops slivers."""
    q = np.floor(P / cell).astype(np.int64)
    q -= q.min(0)
    s = q.max(0) + 1
    _, ix, n = np.unique((q[:, 0] * s[1] + q[:, 1]) * s[2] + q[:, 2], return_inverse=True, return_counts=True)
    C = np.stack([np.bincount(ix, P[:, i]) for i in range(3)], 1) / n[:, None]
    t = ix[T]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    r = np.sort(t, 1)
    _, u = np.unique((r[:, 0] * len(C) + r[:, 1]) * len(C) + r[:, 2], return_index=True)
    return C, t[np.sort(u)]


def islands(n, T):
    lab = np.arange(n)
    for _ in range(400):
        m, new = lab[T].min(1), lab.copy()
        for i in range(3):
            np.minimum.at(new, T[:, i], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    return lab


def pack(cache, D, res, level, job, out):
    import openvdb
    size, low = D["size"].astype(float), D["low"].astype(float)
    S, dx = float(size.max()), float(size.max()) / res
    mid = low + size / 2
    rng = np.random.default_rng(7)
    V, U, W, T, drops, nv, nt = [], [], [], [], [], [0], [0]
    F = len(D["points"])
    for fr in range(1, F + 1):
        p, t = read(os.path.join(cache, "mesh", f"fluid_mesh_{fr:04d}.bobj.gz"))
        p = np.stack([p[:, 0] * S + mid[0], p[:, 2] * S + mid[1], -p[:, 1] * S + mid[2]], 1)
        p, t = cluster(p, t, job["cell"])
        t = t[p[t][:, :, 1].max(1) > level - 0.35]  # what stays under the calm surface is the sea's business
        lab = islands(len(p), t)
        n = np.bincount(lab[t[:, 0]], minlength=len(p))
        small = n[lab[t[:, 0]]] < 26
        g = openvdb.read(os.path.join(cache, "data", f"fluid_data_{fr:04d}.vdb"), "velocity")
        v = np.zeros((*[int(x) for x in g.metadata["file_base_resolution"]], 3), np.float32)
        g.copyToArray(v)

        def speed(q):
            c = np.stack([(q[:, 0] - low[0]) / dx, (low[2] + size[2] - q[:, 2]) / dx, (q[:, 1] - low[1]) / dx], 1) - 0.5
            i = np.clip(np.floor(c).astype(int), 0, np.array(v.shape[:3]) - 2)
            f = np.clip(c - i, 0, 1)
            r = np.zeros((len(q), 3))
            for k in range(8):
                o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
                r += np.prod(np.where(o, f, 1 - f), 1)[:, None] * v[tuple((i + o).T)]
            return np.stack([r[:, 0], r[:, 2], -r[:, 1]], 1) / UNIT
        # loose blobs become drops with a path of their own; the finest spray is shed from fast, thin places
        for q in np.unique(lab[t[small][:, 0]]) if small.any() else ():
            at = p[lab == q].mean(0)[None]
            if at[0, 1] > level + 0.8 and rng.random() < 0.5:
                drops.append([(fr - 1) / FPS, 0.55 + 0.6 * rng.random(), *at[0], *speed(at)[0], job["cell"] * (0.30 + 0.35 * rng.random())])
        t = t[~small]
        used, t = np.unique(t, return_inverse=True)
        t = t.reshape(-1, 3)
        p = p[used]
        u = speed(p)
        c = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        nr = np.stack([np.bincount(t.ravel(), np.repeat(c[:, i], 3), len(p)) for i in range(3)], 1)
        nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
        # white water: fast, high, or sharply curved outward
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        deg = np.maximum(np.bincount(e.ravel(), minlength=len(p)), 1)
        near = np.stack([np.bincount(e[:, 0], p[e[:, 1], i], len(p)) + np.bincount(e[:, 1], p[e[:, 0], i], len(p)) for i in range(3)], 1) / deg[:, None]
        bulge = np.sum((p - near) * nr, 1) / job["cell"]
        sp, high = np.linalg.norm(u, axis=1), p[:, 1] - level
        foam = np.clip(1.5 * bulge + 0.25 * np.clip(high / 14, 0, 1) + 0.35 * np.clip((sp - 14) / 40, 0, 1), 0, 1)
        pick = np.nonzero((high > 1.5) & (foam > 0.35) & (sp > 10))[0]
        for i in rng.permutation(pick)[:int(job["droplets"])]:
            drops.append([(fr - 1) / FPS + rng.random() / FPS, 0.35 + 0.75 * rng.random(), *p[i], *(u[i] * (0.85 + 0.5 * rng.random()) + rng.normal(0, 4.0, 3)), job["cell"] * (0.10 + 0.20 * rng.random() ** 2)])
        V.append(np.round((p - low) / size * 65535).clip(0, 65535).astype(np.uint16))
        U.append(np.clip(np.round(u * 100), -32767, 32767).astype(np.int16))
        W.append((foam * 255).astype(np.uint8))
        T.append(t.astype(np.uint32))
        nv.append(nv[-1] + len(p))
        nt.append(nt[-1] + len(t))
        print("FLAME_PROGRESS", fr, F, flush=True)
    cat = lambda a, w: np.concatenate(a) if a else np.zeros((0, w))
    np.savez_compressed(out, points=cat(V, 3), speeds=cat(U, 3), foam=cat(W, 1), triangles=cat(T, 3), pointStart=np.array(nv), triangleStart=np.array(nt), drops=np.array(drops, np.float32).reshape(-1, 9),
                        low=low.astype(np.float32), size=size.astype(np.float32), level=np.float32(level), fps=np.float32(FPS), gravity=np.float32(job["gravity"]))
    return {"mostTriangles": int(np.diff(nt).max()), "triangles": int(nt[-1]), "drops": len(drops), "bytes": os.path.getsize(out)}
