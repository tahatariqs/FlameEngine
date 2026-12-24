"""The looks that need help to exist in Roblox: glowing edges, opened floors, simulated water, burning glass cloth, painted bands."""
import json

import numpy as np
import pytest
from conftest import need
from test_luau import suite

from flame import native

SCENE = '''
from flame.kit import Scene
s = Scene("looks", "Every look", 2.0, palette="ember", world="void")
hit = s.mark("hit", 0.5)
at = (0, 0, -14)
s.act([(0, "ready"), (hit, "slam", "expo-out")])
s.shot(0, (4, 5, 10), (0, 2, -10), 60)
s.crystal(0, 1.8, (0, 0, -20), height=9)
s.impact_frame(hit, 0.08)
s.crater_pit(hit, at, 24, layers=3)
s.chasm(1.1, (12, -4), (18, -40), 8, seconds=0.8)
s.debris(hit, at, 6, (0.5, 1.5), (10, 30), 0.6, 30, (0.8, 1.2), 0, 3, 1.0)
s.helix(0.1, 1.2, at, 4, 9)
s.veil(0.2, 1.5, [(0, s.sheet((0, 6, -10), 10, 8)), (1.0, s.sheet((0, 7, -10), 12, 8, billow=3))], burn=[[0, 0], [0.4, 0], [1.4, 2]])
s.add("lens", hit, 0.4, at, "bend", shape="hole", radius=3, strength=1)
s.save()
'''


def test_edges_become_strips_of_the_same_shape():
    box = {"vertices": [[x, y, z] for x in (0, 2) for y in (0, 1) for z in (0, 1)], "color": [1, 1, 1], "size": [2, 1, 1], "min": [0, 0, 0], "max": [2, 1, 1]}
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    box["triangles"] = [[[i, 0] for i in t] for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]
    e = native.edge_strips(box, 0.1)
    assert len(e["triangles"]) == 12 * 2 * 2  # twelve edges, a strip on both sides; the diagonals inside a face stay dark
    V = np.array(e["vertices"])
    assert V.min(0) == pytest.approx([0, 0, 0], abs=0.05) and V.max(0) == pytest.approx([2, 1, 1], abs=0.05)
    assert native.edge_mesh({"parts": {"stone": box, "glow-line": box}}, 0.1).keys() == {"stone"}


def test_heavy_water_is_thinned():
    n = 120
    g = np.stack(np.meshgrid(np.linspace(0, 10, n), np.linspace(0, 10, n), indexing="ij"), -1).reshape(-1, 2)
    P = np.column_stack([g[:, 0], np.sin(g[:, 0]), g[:, 1]])
    a = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
    T = np.vstack([np.column_stack([a, a + 1, a + n]), np.column_stack([a + 1, a + n + 1, a + n])])
    p, c, t = native._thin(P, np.ones((len(P), 3)), T, 3000)
    assert 1500 < len(t) <= 3000 and t.max() == len(p) - 1 and len(c) == len(p)
    assert np.ptp(p[:, 0]) > 9.5


@pytest.fixture(scope="module")
def looks(tmp_path_factory):
    pytest.importorskip("moderngl")
    from conftest import Flame
    f = Flame(tmp_path_factory.mktemp("looks"))
    f("init")
    d = f.root / "effects" / "looks"
    d.mkdir(parents=True)
    (d / "scene.py").write_text(SCENE)
    f("make", "looks")
    f("build", "looks")
    return f


def test_package_carries_the_strips(looks):
    out = looks.root / "build" / "looks"
    strips = sorted(p.stem for p in (out / "effect").glob("Mesh_*-edges.luau"))
    assert len(strips) >= 5 and all((out / "art" / f"{s[5:]}.glb").exists() for s in strips)
    plan = json.loads((out / "plans" / "high.json").read_text())
    pit = [l for l in plan["layers"] if "raise" in l]
    assert sum("opens" in l for l in pit) == 2 and all(l["raise"][0] >= -l["offset"][1] for l in pit)
    tear = next(l for l in pit if "opensLength" in l)
    assert tear["opensLength"] == pytest.approx(np.hypot(6, 36), abs=0.01) and tear["opens"] < 8


def test_a_tear_is_covered_by_its_own_ledge():
    """The hole that is cut in the floor lies outside the torn edge and inside the ledge, all along, or the floor would show through or be missing."""
    from flame import ground
    for long, width, seed in ((40, 8, 1), (120, 17, 1), (90, 12, 4), (30, 18, 9)):
        u, mid, left, right = ground.crack(long, width, seed)
        hole = ground.reach(width) * ground.lens(u)
        assert (mid + width / 2 * right <= hole + 1e-6).all() and (mid - width / 2 * left >= -hole - 1e-6).all()
        V = np.array(ground.tear(long, width, 5, 1.0, ground.reach(width) * 1.32 - width * 0.525, seed).finish()["parts"]["tear"]["vertices"])
        for i in range(2, len(u) - 2):
            near = V[np.abs(V[:, 2] - u[i] * long) < long / len(u) * 0.6]
            assert near[:, 0].max() >= hole[i] and near[:, 0].min() <= -hole[i], (long, width, i)


@need("lune")
def test_looks_in_the_runtime(looks):
    suite("looks", looks)
    suite("effects:0:1", looks)



@need("blender")
def test_water_opens_in_front_of_a_face(demo, monkeypatch):
    """Simulated water round a real creature, drawn: it stays closed at first and tears open where the head comes out."""
    pytest.importorskip("moderngl")
    from flame.cinema import Cinema
    from flame.kit import Scene
    s = Scene("rise", "Rise", 1.2, palette="sea", world="moonlit-sea", root=demo.root)
    s.creature("beast", 1.1, path=[(0, -30, -40), (0, -10, -36), (0, 14, -30), (0, 26, -20)], travel=[(0, 20), (1.1, 90)], length=60, scale=1.2)
    s.water_body(0.1, "beast", (0, 0, -34), 0.7, size=(24, 16, 24), depth=5, resolution=32)
    s.shot(0, (0, 8, 10), (0, 8, -30), 60)
    s.save()
    seen, face = [], Cinema._face

    def watched(self, l, D, t):
        seen.append((t, *face(self, l, D, t)))
        return seen[-1][1:]
    monkeypatch.setattr(Cinema, "_face", watched)
    demo("look", "rise", "--times", "0.2,0.75")
    assert seen[0][2] == 0.0 and seen[-1][2] > 0.3 and seen[-1][1][1] > 2, [(round(q[0], 2), round(q[2], 2)) for q in seen]
