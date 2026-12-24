"""Textures, atlases, meshes and what happens when a tool is missing or fails."""

import numpy as np
import pytest
from conftest import IDS, SHOW, need
from PIL import Image

from flame import atlas, glb, textures, tools
from flame.assets import Builder
from flame.build import build_assets
from flame.core import FlameError, file_digest, read_json
from flame.project import Project

TEX = sorted(textures.RECIPES)


@pytest.mark.parametrize("recipe", TEX)
def test_texture_recipes(recipe):
    p = {k: v[0] for k, v in textures.RECIPES[recipe][1].items()} if isinstance(textures.RECIPES[recipe][1], dict) else {}
    a, b, c = (textures.render(recipe, 128, p, seed, "x") for seed in (5, 5, 6))
    assert a.tobytes() == b.tobytes(), "the same seed must give the same picture"
    tiles = textures.RECIPES[recipe][2]
    m = textures.inspect(a, tiles)
    assert not textures.problems(m, tiles)
    if recipe not in ("radial-glow", "star-flare", "cross-glow", "ember-fleck"):
        assert a.tobytes() != c.tobytes(), "another seed must give another picture"


def test_each_asset_has_its_own_random_stream():
    p = {k: v[0] for k, v in textures.RECIPES["soft-dust"][1].items()}
    a, b, again = (textures.render("soft-dust", 64, p, 1, n).tobytes() for n in ("a", "b", "a"))
    assert a != b and a == again


def test_atlas_order_and_insets():
    frames = atlas.calibration_frames(16, 200)
    sheet = atlas.pack(frames, 1024, 4, 8)
    assert sheet.size == (1024, 1024)
    cells = atlas.unpack(sheet, 4)
    for i, (f, c) in enumerate(zip(frames, cells)):
        a = np.asarray(c)
        assert a[:8].max() == 0 or a[..., 3][:8].max() == 0, "the inset must stay empty"
        want, got = np.asarray(atlas._resize_premultiplied(f, 240)).astype(int), a[8:248, 8:248].astype(int)
        seen = lambda q: q[..., :3] * (q[..., 3:] / 255)  # what lies under a transparent pixel is nobody's business but the fringe's
        assert np.abs(got[..., 3] - want[..., 3]).max() <= 2 and np.abs(seen(got) - seen(want)).max() <= 2, f"cell {i} holds the wrong frame"


def test_atlas_timing():
    assert [atlas.frame_at(t, 0.8, 16) for t in (0, 0.049, 0.05, 0.4, 0.799, 0.8, 5)] == [0, 0, 1, 8, 15, 15, 15]


def test_blank_frames_are_refused():
    good = atlas.synthetic_puff(16, 64, 1)
    atlas.check_frames(good)
    blank = Image.new("RGBA", (64, 64), (255, 255, 255, 0))
    with pytest.raises(FlameError):
        atlas.check_frames([blank] * 16)
    with pytest.raises(FlameError):
        atlas.check_frames(good[:5] + [Image.new("RGBA", (32, 64))] + good[6:])


def test_smoke_package(showcase):
    m = read_json(showcase.root / "build/smoke-pulse/manifest.json")
    row = {r["tier"]: r for r in m["assets"] if r["asset"] == "smoke"}
    assert row["high"]["resolution"] == 1024 and row["low"]["resolution"] == 512 and row["emergency"]["kind"] == "texture"
    text = (showcase.root / "build/smoke-pulse/effect/Assets.luau").read_text()
    assert "Grid4x4" in text and "OneShot" in text and "startRandom = false" in text
    big, small = (Image.open(row[t]["file"]) for t in ("high", "low"))
    for im, inset in ((big, 8), (small, 4)):
        cells = [np.asarray(c)[..., 3] for c in atlas.unpack(im, 4)]
        assert all(c[:inset].max() == 0 and c[:, :inset].max() == 0 for c in cells)
        assert sum(c.max() > 8 for c in cells) >= 14


def test_supplied_picture_and_odd_file_names(demo):
    demo("new", "hit", "--template", "impact")
    (demo.root / "art").mkdir(exist_ok=True)
    y, x = np.mgrid[0:90, 0:140]
    a = np.zeros((90, 140, 4), np.uint8)
    a[..., :3] = 200
    a[..., 3] = np.clip(255 - np.hypot(x - 70, y - 45) * 7, 0, 255)
    Image.fromarray(a).save(demo.root / "art/my spärk 1.png")

    def edit(d):
        d["assets"][0] = {"id": "streak", "recipe": "supplied-image", "source": "art/my spärk 1.png", "resolution": 128}
    demo.edit("hit", edit)
    r = demo("build", "hit")
    assert [x["evidence"] for x in r["assets"] if x["asset"] == "streak"] == ["supplied"] * 4
    (demo.root / "art/my spärk 1.png").write_bytes(b"not a picture")
    assert demo("build", "hit", ok=False)["diagnostics"][0]["code"] == "invalid-image"
    (demo.root / "art/my spärk 1.png").unlink()
    assert demo("build", "hit", ok=False)["status"] == "failed"


def test_shared_bakes_win_over_another_blender_version(demo, tmp_path, monkeypatch):
    fake = tmp_path / "blender"
    fake.write_text("#!/bin/sh\necho Blender 9.9.9\n[ \"$1\" = --version ] || exit 7\n")
    fake.chmod(0o755)
    monkeypatch.setenv("FLAME_BLENDER", str(fake))
    monkeypatch.setattr(tools, "_versions", {})
    demo("new", "smoke-pulse", "--template", "smoke")
    assert demo("build", "smoke-pulse")["pending"] == []


def test_missing_blender_is_pending_not_success(demo, monkeypatch):
    demo("new", "blade", "--template", "spectral-sword")
    for d in (demo.root / "baked").glob("*"):  # pretend the finished bakes were never shared
        import shutil
        shutil.rmtree(d) if d.is_dir() else d.unlink()
    monkeypatch.setenv("FLAME_BLENDER", "/nowhere/blender")
    monkeypatch.setenv("FLAME_SCULTA", "/nowhere/sculta")
    r = demo("bake", "blade", ok=None)
    assert r["status"] == "unsupported" and r["exit"] == 2 and "asset-pending" in {d["code"] for d in r["diagnostics"]}
    b = demo("build", "blade", ok=None)
    assert set(b["pending"]) == {"blade", "rock"}
    a = demo("audit", "blade", "--fast", ok=None)
    assert "not-made" in {f["code"] for f in a["findings"]}


def test_shared_bakes_need_no_blender(demo, monkeypatch):
    monkeypatch.setenv("FLAME_BLENDER", "/nowhere/blender")
    for t in ("smoke-pulse", "spectral-sword", "basalt-cut"):
        demo("new", t, "--template", t)
        assert demo("build", t)["pending"] == []


def test_a_crashed_worker_is_a_failure(tmp_path, monkeypatch):
    fake = tmp_path / "blender"
    fake.write_text("#!/bin/sh\necho Blender 5.3.1\n[ \"$1\" = --version ] || exit 7\n")
    fake.chmod(0o755)
    monkeypatch.setenv("FLAME_BLENDER", str(fake))
    monkeypatch.setattr(tools, "_versions", {})
    (tmp_path / "out").mkdir()
    with pytest.raises(FlameError) as e:
        tools.blender({"task": "rock", "seed": 1, "params": {}}, tmp_path / "out", tmp_path / "job", 20)
    assert e.value.status == "failed"


def test_mesh_quality(showcase):
    p = Project(showcase.root)
    for eid, aid in (("spectral-sword", "blade"), ("frost-chain", "shard"), ("black-hole", "rock")):
        eff = p.load(eid)
        r = build_assets(p, eff, ("high",), Builder(p, quiet=True))["high"][aid]
        m = read_json(r["files"]["mesh"], 64 << 20)
        for part in m["parts"].values():
            V = np.array(part["vertices"])
            assert len(part["triangles"]) <= 20000 and np.isfinite(V).all() and np.ptp(V, 0).min() > 0
        if eid == "spectral-sword":
            again = glb.load(r["files"]["glb"])
            assert sorted(again["parts"]) == sorted(m["parts"]), "names must survive the round trip"
            assert m.get("sockets") is not None or r["info"].get("sockets") is not None


def test_fracture_pieces_are_closed_and_fill_the_whole(showcase):
    p = Project(showcase.root)
    r = build_assets(p, p.load("basalt-cut"), ("high",), Builder(p, quiet=True))["high"]["disk"]
    d = read_json(r["files"]["fracture"], 64 << 20)

    def volume(q):
        V, T = np.array(q["vertices"]), np.array([[c[0] for c in t] for t in q["triangles"]])
        return np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6
    vols = [abs(volume(q)) for q in d["pieces"]]
    assert len(vols) >= 6 and min(vols) > 0
    if "volume" in d.get("whole", {}):
        assert abs(sum(vols) / d["whole"]["volume"] - 1) < 0.02
    assert all(any(q["slots"]) for q in d["pieces"]), "every piece needs a cut face"


def test_damaged_cache_is_rebuilt(demo):
    demo("new", "hit", "--template", "impact")
    demo("build", "hit")
    f = next((demo.root / ".flame/cache").glob("??/*/image.png"))
    good = file_digest(f)
    f.write_bytes(b"broken")
    r = demo("build", "hit")
    assert [s["result"] for s in r["stages"] if s["result"] != "reused"] == ["rebuilt after damage"]
    assert file_digest(f) == good


@need("blender")
def test_real_blender_worker(tmp_path):
    rep = tools.probe(tmp_path, True)["blender"]
    if rep["state"] != "exercised":
        pytest.skip(f"the Blender here does not work for this: {rep.get('reason', '')[:120]}")


@need("sculta")
def test_real_sculta(tmp_path):
    assert tools.probe(tmp_path, True)["sculta"]["state"] == "exercised"


def test_no_example_carries_private_paths():
    for p in SHOW.rglob("*"):
        if p.is_file() and not {".flame", "build", "dist"} & set(p.relative_to(SHOW).parts) and p.suffix in (".json", ".luau", ".md"):
            t = p.read_text()
            assert "/home/" not in t and "/root/" not in t and "/tmp/" not in t, p
    assert len(IDS) >= 15


def test_a_picture_has_no_fringe_when_it_is_shrunk():
    """The colour at the edge runs on under the transparent part, so shrinking mixes in neither white nor black."""
    y, x = np.mgrid[:128, :128]
    a = np.full((128, 128, 4), 255, np.uint8)
    inside = (x - 64) ** 2 + (y - 64) ** 2 < 30 ** 2
    a[inside, :3], a[~inside, 3] = (40, 10, 90), 0
    b = np.asarray(atlas.bleed(Image.fromarray(a)))
    assert (b[..., 3] == a[..., 3]).all() and (b[..., :3] == (40, 10, 90)).all()
