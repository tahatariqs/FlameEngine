"""The same three props from Sculta and from Blender: python tests/benchmark_geometry.py [folder for pictures].
Measures cold start, a warm batch, script length, memory and what arrives after import. Needs both tools."""
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from flame import tools  # noqa: E402
from flame.glb import load  # noqa: E402

SCULTA = {
    "guard": """half = loft([(0, [(-0.17,-0.13),(0.17,-0.13),(0.17,0.13),(-0.17,0.13)]), (0.7, [(-0.14,-0.09),(0.10,-0.09),(0.10,0.09),(-0.14,0.09)]), (1.25, [(-0.02,-0.03),(0.12,-0.03),(0.12,0.03),(-0.02,0.03)])]) | rot(0,90,0)
guard = box(0.5,0.34,0.42) | add(half, at=(0.2,0,0)) | add(half | mirror(x), at=(-0.2,0,0)) | bevel(sharp, 0.015)
""",
    "ring": """lug = box(0.16,0.12,0.26) | bevel(all,0.02)
ring = torus(1.4,0.09,segs=48,rings=10) | add([lug | move(1.4,0,0) | rot(0,0,i*15) for i in range(24)])
""",
    "shards": "shards = union([loft([(0,[(s*c*0.1,s*n*0.1) for (c,n) in p]),(s*0.7,[(s*c*0.42,s*n*0.42) for (c,n) in p]),(s*2.2,[(s*c*0.04,s*n*0.04) for (c,n) in p])]) | rot(i*23%40-20,i*31%40-20,0) | move(cos(i*0.785)*2.4,sin(i*0.785)*2.4,0) for i in range(8)"
              " for s in [0.6+(i*5%8)*0.08] for p in [[(cos(k*1.0472),sin(k*1.0472)) for k in range(6)]]])\n",
}
HEAD = "import bpy,bmesh,math,sys\nfrom mathutils import Matrix,Vector\n"
BLENDER = {
    "guard": """def loft(bm, rows, m):
    vs=[[bm.verts.new(m@Vector(p)) for p in r] for r in rows]
    for a,b in zip(vs,vs[1:]):
        for i in range(4): bm.faces.new((a[i],a[(i+1)%4],b[(i+1)%4],b[i]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
def part(fn):
    bm=bmesh.new(); fn(bm); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('p'); bm.to_mesh(me); o=bpy.data.objects.new('p',me); bpy.context.scene.collection.objects.link(o); return o
rows=[[(0,-.17,-.13),(0,.17,-.13),(0,.17,.13),(0,-.17,.13)],[(.7,-.14,-.09),(.7,.10,-.09),(.7,.10,.09),(.7,-.14,.09)],[(1.25,-.02,-.03),(1.25,.12,-.03),(1.25,.12,.03),(1.25,-.02,.03)]]
swap=Matrix(((1,0,0,.2),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
body=part(lambda bm: bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Diagonal((.5,.34,.42,1))))
for m in (swap, Matrix.Scale(-1,4,(1,0,0))@swap):
    o=part(lambda bm: loft(bm,rows,m)); k=body.modifiers.new('u','BOOLEAN'); k.operation='UNION'; k.object=o; k.solver='EXACT'
b=body.modifiers.new('b','BEVEL'); b.width=.015; b.limit_method='ANGLE'
result=[body]
""",
    "ring": """bpy.ops.mesh.primitive_torus_add(major_radius=1.4,minor_radius=.09,major_segments=48,minor_segments=10)
body=bpy.context.object
bm=bmesh.new()
for i in range(24): bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Rotation(math.radians(i*15),4,'Z')@Matrix.Translation((1.4,0,0))@Matrix.Diagonal((.16,.12,.26,1)))
me=bpy.data.meshes.new('l'); bm.to_mesh(me); lug=bpy.data.objects.new('l',me); bpy.context.scene.collection.objects.link(lug)
b=lug.modifiers.new('b','BEVEL'); b.width=.02
k=body.modifiers.new('u','BOOLEAN'); k.operation='UNION'; k.object=lug; k.solver='EXACT'
result=[body]
""",
    "shards": """bm=bmesh.new()
for i in range(8):
    s=.6+(i*5%8)*.08; m=Matrix.Translation((math.cos(i*.785)*2.4,math.sin(i*.785)*2.4,0))@Matrix.Rotation(math.radians(i*31%40-20),4,'Y')@Matrix.Rotation(math.radians(i*23%40-20),4,'X')
    vs=[[bm.verts.new(m@Vector((s*math.cos(k*1.0472)*r,s*math.sin(k*1.0472)*r,z*s))) for k in range(6)] for z,r in ((0,.1),(.7,.42),(2.2,.04))]
    for a,b in zip(vs,vs[1:]):
        for k in range(6): bm.faces.new((a[k],a[(k+1)%6],b[(k+1)%6],b[k]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
me=bpy.data.meshes.new('s'); bm.to_mesh(me); o=bpy.data.objects.new('s',me); bpy.context.scene.collection.objects.link(o); result=[o]
""",
}
SAVE = """
bpy.ops.object.select_all(action='DESELECT')
for o in result: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True,export_apply=True)
"""
RESET = "bpy.ops.wm.read_factory_settings(use_empty=True)\n"


def clock(cmd, cwd, runs):
    t = []
    for _ in range(runs):
        a = time.perf_counter()
        p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
        t.append(time.perf_counter() - a)
        assert p.returncode == 0, (p.stdout + p.stderr)[-1500:]
    return round(1000 * statistics.median(t), 1)


def peak(cmd, cwd):
    code = "import resource,subprocess,sys;subprocess.run(sys.argv[1:],stdout=-3,stderr=-3);print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)"
    return round(int(subprocess.run([sys.executable, "-c", code, *map(str, cmd)], cwd=cwd, capture_output=True, text=True).stdout) / 1024)


def main(show=None):
    w = Path(tempfile.mkdtemp())
    bl = [tools.need("blender"), "--background", "--factory-startup", "--python-exit-code", "1", "--python"]
    sc = [tools.need("sculta"), "eval", "--strict", "--out"]
    rows = []
    for n in SCULTA:
        (w / f"{n}.sculta").write_text(SCULTA[n])
        (w / f"{n}.py").write_text(HEAD + RESET + BLENDER[n] + SAVE.replace("OUT", repr(str(w / f"{n}-b.glb"))))
        (w / f"{n}-warm.py").write_text(HEAD + "import time\n_T=[]\nfor _n in range(10):\n    _a=time.perf_counter()\n" + "".join("    " + x + "\n" for x in (RESET + BLENDER[n] + SAVE.replace("OUT", repr(str(w / "warm.glb")))).splitlines())
                                        + "    _T.append(time.perf_counter()-_a)\nprint('WARM',sorted(_T)[5]*1000)\n")
        s, b = [*sc, f"{n}-s.glb", f"{n}.sculta"], [*bl, w / f"{n}.py"]
        warm = subprocess.run([str(x) for x in (*bl, w / f"{n}-warm.py")], capture_output=True, text=True).stdout
        for tool, cmd, runs, text, glb in (("sculta", s, 10, SCULTA[n], f"{n}-s.glb"), ("blender", b, 3, BLENDER[n], f"{n}-b.glb")):
            cold = clock(cmd, w, runs)
            parts = load(w / glb)["parts"]
            top = [p["topology"] for p in parts.values()]
            total = {k: round(sum(t[k] for t in top), 3) for k in ("triangles", "openEdges", "reversedEdges", "degenerateTriangles", "volume")}
            lo = [min(p["min"][i] for p in parts.values()) for i in range(3)]
            hi = [max(p["max"][i] for p in parts.values()) for i in range(3)]
            rows.append({"prop": n, "tool": tool, "coldMs": cold, "warmMs": cold if tool == "sculta" else round(float(warm.split("WARM")[1].split()[0]), 1), "peakMiB": peak(cmd, w),
                         "scriptCharacters": len(text), **total, "size": [round(h - q, 3) for q, h in zip(lo, hi)]})
            if show:
                Path(show).mkdir(parents=True, exist_ok=True)
                subprocess.run([str(tools.need("sculta")), "convert", "--size", "420", "--view", "iso", glb, str(Path(show).resolve() / f"{n}-{tool}.png")], cwd=w, check=True, capture_output=True)
    return rows


if __name__ == "__main__":
    for r in main(*sys.argv[1:]):
        print(json.dumps(r))
