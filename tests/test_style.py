"""Things with a body instead of flat pictures, and effects that fit the buyer's own game."""
import json
import math
import shutil
import subprocess

import numpy as np
import pytest
from PIL import Image

from flame import craft, darkmatter, game, liquid, native
from flame.cli_fx import picture_size
from flame.compile import compile_layer
from flame.core import FlameError
from flame.endings import stickers
from flame.kit import Scene
from flame.project import Project

PLACE = """<roblox version="4"><Item class="Workspace" referent="A"><Properties><string name="Name">Workspace</string></Properties>
<Item class="Part" referent="B"><Properties><string name="Name">Baseplate</string><Vector3 name="size"><X>512</X><Y>4</Y><Z>512</Z></Vector3><Color3uint8 name="Color3uint8">4284256589</Color3uint8><token name="Material">{m}</token><token name="TopSurface">{s}</token></Properties></Item>
<Item class="Model" referent="C"><Properties><string name="Name">Robber</string></Properties><Item class="Humanoid" referent="D"><Properties><string name="Name">Humanoid</string></Properties></Item></Item>
</Item><Item class="Lighting" referent="E"><Properties><float name="ClockTime">14.5</float></Properties></Item></roblox>"""


def scene(tmp_path, **k):
    return Scene("t", "T", 4.0, palette="violet", root=tmp_path, **k)


def test_dark_matter_is_a_body_that_loops():
    clouds = darkmatter._cloud(1), darkmatter._cloud(2)
    for shape in darkmatter.SHAPES:
        lines = [[[0, 0, 0, 0.05], [0.1, 0.3, 0, 0.04], [0, 0.6, -0.1, 0.02]]]
        P, T, L = darkmatter.moment(shape, 1.0, 0.0, 1, 1 / 60, lines, clouds=clouds)
        assert len(T) > 2000 and np.ptp(P[:, 1]) > (0.1 if shape == "pool" else 0.4), shape
        edges = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        assert (np.unique(edges, axis=0, return_counts=True)[1] >= 2).all(), f"{shape} has a hole"
        A = P[T]
        assert np.einsum("ij,ij->i", A[:, 0], np.cross(A[:, 1], A[:, 2])).sum() > 0, f"{shape} is inside out"
        Q, U, _ = darkmatter.moment(shape, 1.0, 1.0, 1, 1 / 60, lines, clouds=clouds)
        assert abs(len(U) - len(T)) < 0.02 * len(T), f"{shape} jumps where its loop closes"


def test_dark_matter_and_void_in_a_scene(tmp_path):
    s = scene(tmp_path, world="night-arena")
    s.dark_matter(0.2, 3.5, (0, 0, -20), "hydra", 24, come=((0, 0, 0), 1.0))
    e = s.data()
    k = {l["kind"] for l in e["layers"]}
    dark = [l for l in e["layers"] if l["kind"] == "liquid"]
    assert "liquid" in k and len(dark) == 2 and e["preview"]["set"]["floor"]["holes"]
    t = [q[0] for l in dark for q in [l["time"]] for q in q]
    assert all(b > a for l in dark for a, b in zip([q[0] for q in l["time"]], [q[0] for q in l["time"]][1:])) and max(t) < 4
    assert sum(l["id"].startswith("void-ledge") for l in e["layers"]) == 4
    with pytest.raises(FlameError):
        s.dark_matter(0.2, 1, (0, 0, 0), "cat")
    with pytest.raises(FlameError):
        s.dark_matter(0.2, 1, (0, 0, 0), "strokes")


def test_dark_matter_reaches_the_game(tmp_path):
    darkmatter.write(tmp_path / "l.npz", "pool", 40, 1)
    w = liquid.load(tmp_path / "l.npz")
    assert w["void"] and len(w["frames"]) == round((darkmatter.RISE + darkmatter.LOOP) * darkmatter.FPS)
    run = native.water_meshes(tmp_path / "l.npz", frames=4)
    assert run["look"] == "void" and np.array(run["parts"]["f02"]["colors"]).mean() < 0.35
    liquid.compact(tmp_path / "l.npz", tmp_path / "s.npz")
    assert liquid.load(tmp_path / "s.npz")["void"]


def test_flat_pictures_are_named(tmp_path):
    s = scene(tmp_path)
    (tmp_path / "art").mkdir()
    (tmp_path / "art" / "dragon.glsl").write_text("float ink(vec2 uv, vec2 p){return disc(p);}")
    art = s.paint("art/dragon.glsl")
    s.add("card", 0.1, 2, (0, 0.2, -10), "his-shadow", asset=art, size=[24, 24])
    s.add("card", 0.1, 0.2, (0, 0.2, -10), "blink", asset=s.paint("art/dragon.glsl", 512), size=[24, 24])
    s.pool(0.1, 2, (0, 0, -10), 20)
    e = s.data()
    assert len(stickers(e)) == 1 and "his-shadow" in stickers(e)[0]
    row = next(r for r in craft.check(e, set(), {"start": 0}) if "sticker" in r["what"])
    assert not row["has"] and "dark_matter" in row["try"]


def test_reads_their_place(tmp_path):
    f = tmp_path / "p.rbxlx"
    f.write_text(PLACE.format(m=256, s=3))
    g = game.judge(game.read(f))
    assert g["style"] == "voxel" and g["guessed"] and g["ground"] == {"color": "#5C914D", "material": "Plastic"} and g["characters"] == ["Robber"] and g["clock"] == 14.5
    f.write_text(PLACE.format(m=816, s=0))
    assert game.judge(game.read(f))["style"] == "realistic"
    assert game.judge(game.read(f), "lowpoly")["style"] == "lowpoly"
    line = 'x FLAME-GAME {"parts":[["Part|SmoothPlastic|#FF0000|0",30,900,400]],"classes":{},"lighting":{}} y'
    assert game.judge(game.heard(line))["style"] == "lowpoly"
    (tmp_path / "bad.rbxl").write_bytes(b"<roblox!\x89\xff\r\n\x1a\n" + b"\0" * 9)
    with pytest.raises(FlameError):
        game.read(tmp_path / "nothing.rbxl")
    with pytest.raises(FlameError):
        game.heard("hello")


@pytest.mark.skipif(not shutil.which("rojo"), reason="Rojo is not installed")
def test_reads_a_binary_place(tmp_path):
    part = lambda n, size, color, m: {"Name": n, "ClassName": "Part", "Properties": {"Size": size, "Color": color, "Material": m}}
    (tmp_path / "m.model.json").write_text(json.dumps({"ClassName": "Folder", "Children": [part("Base", [512, 4, 300], [0.36, 0.6, 0.3], "Grass"), *[part(f"W{i}", [20, 12, 1], [0.8, 0.5, 0.2], "Brick") for i in range(40)],
                                                                                         {"Name": "Guard", "ClassName": "Model", "Children": [{"Name": "Humanoid", "ClassName": "Humanoid"}]}]}))
    (tmp_path / "default.project.json").write_text(json.dumps({"name": "P", "tree": {"$className": "DataModel", "Workspace": {"Map": {"$path": "m.model.json"}}, "Lighting": {"$properties": {"ClockTime": 18.5}}}}))
    for kind in ("rbxl", "rbxlx"):
        subprocess.run(["rojo", "build", "-o", f"p.{kind}"], cwd=tmp_path, check=True, capture_output=True)
    a, b = (game.judge(game.read(tmp_path / f"p.{k}")) for k in ("rbxl", "rbxlx"))
    a.pop("ambient", None), b.pop("ambient", None)
    assert a == b and a["parts"] == 41 and a["ground"]["material"] == "Grass" and a["characters"] == ["Guard"] and a["clock"] == 18.5


def test_a_scene_takes_their_style(tmp_path):
    (tmp_path / "flame.json").write_text('{"flameProject": 1, "game": {"style": "voxel", "ground": {"color": "#5C994D", "material": "Grass"}, "clock": 14}}')
    s = scene(tmp_path, world="game")
    s.debris(0.2, (0, 0, -10))
    s.ring(0.2, (0, 0, -10))
    s.dark_matter(0.3, 2, (0, 0, -20), "hand", 16)
    s.hydra("beast", 0.5, 3, (0, 0, -40), heads=1)
    e = s.data()
    d = next(l for l in e["layers"] if l["kind"] == "debris")
    assert d["material"] == "Plastic" and d["shape"] == "Block" and "asset" not in d and d["tint"][0] != "#23263A"
    assert next(l for l in e["layers"] if l["kind"] == "liquid")["facets"] == "cubes" and e["preview"]["set"]["floor"]["kind"] == "studs"
    paints = [a for a in e["assets"] if a["recipe"] == "shader-paint"]
    assert paints and all(a["brush"].get("pixels") for a in paints) and any(a.get("brush", {}).get("cubes") for a in e["assets"])
    s.save()
    p = Project.find(tmp_path)
    made = p.load("t")
    assert all(compile_layer(l, made, 1, p)["facets"] == "cubes" for l in made.data["layers"] if l["kind"] == "liquid")  # the film and the game are told so too
    r = Scene("r", "R", 3.0, palette="ember", root=tmp_path)
    r.style("realistic")
    r.ink_frame(0.5, (0, 3, -10))
    r.flash(0.5, 0.4)
    assert not any(l["id"].startswith("ink-frame") for l in r.data()["layers"])
    with pytest.raises(FlameError):
        r.style("oil painting")
    plain = Scene("p", "P", 3.0, root=tmp_path / "other")
    plain.debris(0.2, (0, 0, -10))
    assert all("brush" not in a for a in plain.data()["assets"])


def test_bodies_out_of_cubes_and_facets():
    from flame import forms
    from flame.assets import params_of
    m = forms.RECIPES["boulder"][0](params_of({"id": "b", "recipe": "boulder"}), 1)
    for body in ({"cubes": 26}, {"facets": 12}):
        q = game.rebuilt(m, body)["parts"]
        a, b = next(iter(m["parts"].values())), next(iter(q.values()))
        assert np.allclose(a["size"], b["size"], atol=0.25 * max(a["size"])) and set(a) <= set(b)
        N = np.array(b["corners"])[:, :3]
        assert np.allclose(np.linalg.norm(N, axis=1), 1, atol=0.01) and (not body.get("cubes") or np.allclose(np.abs(N).max(1), 1, atol=0.01))
        P, t = np.array(b["vertices"]), np.array(b["triangles"])[:, :, 0]
        A = P[t]
        assert np.einsum("ij,ij->i", A[:, 0], np.cross(A[:, 1], A[:, 2])).sum() > 0


def test_the_brush():
    x = np.zeros((128, 128, 4), np.uint8)
    y, z = np.mgrid[:128, :128]
    x[np.hypot(y - 64, z - 64) < 50] = (255, 60, 10, 255)
    im = Image.fromarray(x, "RGBA")
    assert game.finish(im, {}) is im
    p = np.asarray(game.finish(im, {"pixels": 16}))
    assert (p.reshape(16, 8, 16, 8, 4) == p.reshape(16, 8, 16, 8, 4)[:, :1, :, :1]).all()
    f = np.asarray(game.finish(im, {"facets": 10}))
    assert f.shape == x.shape and 0.7 < (f[..., 3] > 0).sum() / (x[..., 3] > 0).sum() < 1.5


def test_small_things_a_new_agent_stumbled_over(tmp_path):
    assert picture_size("640") == (640, 360) and picture_size("1280x720") == (1280, 720)
    with pytest.raises(FlameError):
        picture_size("big")
    s = scene(tmp_path)
    s.victim("v", (0, 3, -10), floats=0)
    s.move("v", 0, [(0, (0, 0, 0)), (1, (4, 0, 0), "linear")])
    s.move("v", 2, [(0, (4, 0, 0)), (1, (4, 0, 6), "linear")])  # a second way goes on after the first
    assert math.dist(s.spot("v", 1.0), (4, 3, -10)) < 0.05 and math.dist(s.spot("v", 3.0), (4, 3, -4)) < 0.05
    assert len([l for l in s.layers if l["kind"] == "path"]) == 1
    s.ring(0.5, (0, 0, -5))
    gone = s.layers[-1]["id"]
    s.low[gone] = {"enabled": False}
    s.layers.pop()
    assert gone not in json.dumps(s.data().get("quality", {}))


def test_a_beast_bites_and_rams(tmp_path):
    for then in ("slam", "throw", "swallow"):
        s = Scene("b", "B", 9.0, palette="violet", root=tmp_path, world="night-arena")
        s.sky("#C0203A")
        s.victim("v", (6, 3, -30), floats=0)
        heads = s.hydra("beast", 0.5, 8, (5, 0, -62), heads=3, height=54, face=(6, 3, -30))
        end, place = s.bite(heads[1], "v", 3.0, then=then)
        seen = s.bite_shot(heads[1])
        e = s.data()
        assert 3.8 < end < 8 and seen > 3 and len(place) == 3
        head, who = s.spot(heads[1], 3.6), s._place_at("v", 3.6)
        assert math.dist(head, who) < 14 and who[1] > 3, then  # it really has them, off the ground
        assert any(l["kind"] == "path" and l["binding"] == "v" for l in e["layers"])


def test_a_monster_is_a_whole_scene():
    text = craft.starter("m", "M", "he summons some dark stuff that eats the enemy")
    assert "s.hydra(" in text and "s.bite(" in text and 'then="swallow"' in text and "s.dark_matter(" in text and "s.void(" in text
