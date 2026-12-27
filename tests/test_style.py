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
from flame.project import Project, validate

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


EGG = """<Item class="Model" referent="M{n}"><Properties><string name="Name">{name}</string></Properties><Item class="Part" referent="P{n}"><Properties><string name="Name">Shell</string><Vector3 name="size"><X>4</X><Y>6</Y><Z>4</Z></Vector3>
<CoordinateFrame name="CFrame"><X>{x}</X><Y>5</Y><Z>0</Z><R00>1</R00><R01>0</R01><R02>0</R02><R10>0</R10><R11>1</R11><R12>0</R12><R20>0</R20><R21>0</R21><R22>1</R22></CoordinateFrame><Color3uint8 name="Color3uint8">{c}</Color3uint8><token name="Material">256</token><token name="TopSurface">3</token></Properties></Item></Item>"""


def their_place(tmp_path):
    p = tmp_path / "place.rbxlx"
    p.write_text(PLACE.format(m=256, s=3).replace("</Item><Item class=\"Lighting\"", EGG.format(n=1, name="GoldenEgg", x=0, c=4294954010) + EGG.format(n=2, name="DragonEgg", x=60, c=4292421146) + "</Item><Item class=\"Lighting\""))
    return p


def test_their_own_egg_is_in_the_film(tmp_path):
    from flame import theirs
    g = game.read(their_place(tmp_path))
    theirs.keep(tmp_path, g.pop("pieces"))
    s = scene(tmp_path)
    s.style("voxel")
    egg = s.treasure("dragon egg", (0, 0, -20))
    s.their_map(egg, (0, 0, -20))
    s.light(0, 1, (0, 3, 0))
    e = s.data()
    props = e["preview"]["props"]
    assert egg == "egg" and s._whose["egg"] == "DragonEgg" and len(props) == 2
    assert not any(l["kind"] == "shape" for l in e["layers"])  # nothing of theirs is written into the effect
    lo, hi = theirs.reach(theirs.find(tmp_path, "DragonEgg"))
    assert np.allclose(hi - lo, (4, 6, 4)) and lo[1] == 2
    with pytest.raises(FlameError, match="no model called"):
        s.theirs("Spaceship")


def test_the_dragon_does_what_it_is_told(tmp_path):
    s = Scene("t", "T", 14.0, palette="ember", root=tmp_path, world="day-field", caster=None)
    s.victim("thief", (9, 3, 30), floats=0)
    d = s.dragon("dragon", (0, 0, 0), (0, 0, 30))
    t = d.roar(d.wake(d.asleep(0, 1.4)) + 0.4)
    t = d.walk(t, "thief", 2)
    d.fire(t + 1.2, "thief", 1.2)
    C = np.array(s.place("thief", t + 1.2))
    M = np.array(d.mouth(t + 1.3))
    ahead = np.array(d.at("head", (0, -3.4, 33.0), t + 1.3)) - M
    to = C - M
    assert 12 < np.linalg.norm(to) < 50 and ahead @ to / np.linalg.norm(ahead) / np.linalg.norm(to) > 0.97, "the mouth looks at them"
    for foot in ("fl", "fr", "hl", "hr"):  # it stands on the ground, not in it and not over it
        assert abs(d.at(foot, (0, -12.2 if foot[0] == "f" else -9.2, 0), d.s.time(2.9))[1]) < 2.6, foot
    end = d.lie_down(t + 3.0)
    assert np.linalg.norm(np.subtract(d.at("body", (0, 0, 0), end), d.at("body", (0, 0, 0), 0.0))) < 5
    with pytest.raises(FlameError, match="no pose"):
        d.pose(1, "dance")
    assert {l["asset"] for l in s.layers if l["id"].endswith("-skin")}


def test_the_thief_faces_where_he_goes(tmp_path):
    s = Scene("t", "T", 9.0, palette="ember", root=tmp_path, world="day-field", caster=None)
    egg = s.treasure("egg", (0, 0, -20))
    s.victim("thief", (-10, 3, -3), floats=0)
    s.steals("thief", egg, 1.5)
    assert math.dist(s.place("thief", 1.5), (0, 3, -20)) < 4.5 and s.place(egg, 2.1)[1] > 5
    s.carries("thief", egg, 2.2, (0, 0, -6))
    s.caught("thief", egg, 3.6, (0, 20, -30), roar=4.0)
    s.flees("thief", 4.8, (4, 0, 21))
    assert math.dist(s.place(egg, 6), (0, 0, -20)) < 0.1 and math.dist(s.place("thief", 6.2), (4, 3, 21)) < 0.1
    path = next(l for l in s.layers if l["kind"] == "path" and l["binding"] == "thief")
    yaw = math.radians(180 + path["turn"][-1][1][1])  # nobody runs backwards: turned by nothing they look to -Z
    assert -math.cos(yaw) > 0.9


def test_a_game_of_blocks_burns_in_blocks(tmp_path):
    s = scene(tmp_path, world="day-field")
    s.style("voxel")
    s.explosion(1, (0, 2, -20), 20, floor=0)
    s.breath(0.5, 1.0, (0, 8, -40), (0, 3, -20), 8, "ember")
    s.ring(1, (0, 0.2, -20), 30)
    s.dust(1, (0, 0, -20))
    e = s.data()
    L = e["layers"]
    assert not any(l["kind"] in ("burst", "volume") and l["id"].startswith(("explosion", "smoke", "dust", "fire")) for l in L)
    assert all(l.get("shape") == "Block" or "-puff-" in l["asset"] for l in L if l["kind"] == "debris") and any(l["id"].startswith("hoop") for l in L)
    assert sum(l["count"] for l in L if l["kind"] == "debris") < 700


def test_fire_by_day_covers_the_sky(tmp_path):
    glow = {}
    for w in ("day-field", "night-arena"):
        s = scene(tmp_path, world=w)
        s.fireball(1, (0, 4, -20), 20)
        glow[w] = max(l.get("lightEmission", 0) for l in s.data()["layers"] if l["id"].startswith("fire"))
    assert glow["day-field"] < 0.1 < glow["night-arena"]


@pytest.mark.parametrize("words, thing", [("when some guy tries to steal the dragon egg and the dragon wakes up and destroys him", "dragon egg"), ("a boss wakes up when you take the treasure", "chest"), ("a sleeping ice dragon that wakes up and roars", None)])
def test_the_keeper_story_is_written(words, thing, tmp_path):
    text = craft.starter("t", "T", words)
    assert "s.dragon(" in text and ("s.steals(" in text) == (thing is not None) and (thing is None or f'"{thing}"' in text)
    assert not craft.named(words, text)


GOOD = [("make a level up effect for my game", 's.pillar(', '"player"'), ("make a level up effect that says LEVEL UP", 's.letters(', "LEVEL UP"), ("rebirth effect for my simulator", "s.halo(", '"player"'), ("make a epic heal effect", "s.helix(", "#4FE07A"), ("teleport effect for my rpg", "s.dissolve(", "s.assemble("),
        ("a cool transformation where my character goes super", "s.aura(", "s.pillar("), ("spawn effect when u join", "s.assemble(", '"player"'), ("coin pickup effect", 's.treasure("coin"', "s.rises("), ("make a rare fish catch effect", 's.treasure("fish"', "#2E90FF"),
        ("legendary sword drop from a chest", 's.treasure("sword"', "s.opens("), ("make an egg hatching effect", "s.hatches(", "baby=True"), ("unboxing a mythic pet crate", "s.opens(", "s.crowd(")]


@pytest.mark.parametrize("words, one, other", GOOD)
def test_nobody_is_hit_when_nobody_was_to_be_hit(words, one, other):
    """A level, a healing, a prize: something good for a player, not an attack on a demon."""
    text = craft.starter("t", "T", words)
    compile(text, "scene", "exec")
    assert one in text and other in text and "demon" not in text and ".finish(" not in text


@pytest.mark.parametrize("words", ["a guy teleports behind him and slices his head off", "he powers up and shoots a beam at a demon", "make a cool fire spell", "ice attack that freezes everyone", "a legendary sword slash", "make some cool vfx", "water punch and then a giant wave"])
def test_an_attack_stays_an_attack(words):
    text = craft.starter("t", "T", words)
    assert '"player"' not in text and "s.cheers(" not in text


@pytest.mark.parametrize("words", ["level up effect", "heal effect", "teleport effect", "a transformation", "coin pickup effect", "an egg hatches", "a legendary chest opens"])
def test_a_first_scene_without_a_fight_is_valid(words, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "flame.json").write_text('{"flameProject": 1}')
    exec(compile(craft.starter("t", "T", words), "scene", "exec"), {})
    p = Project.find(tmp_path)
    bad = [q for q in validate(p.load("t"), p) if q.severity == "error"]
    assert not bad, bad


@pytest.mark.parametrize("words, block", [("a crazy event where a giant meteor falls in the middle of my map and all the players go flying", "s.meteor("), ("natural disaster tornado that destroys the town", "s.tornado("), ("tsunami hits my map", "s.great_wave("), ("earthquake in my city", "s.chasm("),
                                          ("admin event black hole that eats everyone", "s.black_hole(")])
def test_a_disaster_happens_to_everybody(words, block, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "flame.json").write_text('{"flameProject": 1, "game": {"style": "voxel"}}')
    text = craft.starter("t", "T", words)
    assert block in text and "s.crowd(" in text and "s.scattered(" in text and "caster=None" in text
    exec(compile(text, "scene", "exec"), {})
    p = Project.find(tmp_path)
    bad = [q for q in validate(p.load("t"), p) if q.severity == "error"]
    assert not bad, bad


@pytest.mark.parametrize("words", ["make a black hole attack", "anime meteor attack", "a guy that summons a meteor"])
def test_a_meteor_somebody_casts_is_a_move(words):
    assert "s.crowd(" not in craft.starter("t", "T", words)


@pytest.mark.parametrize("words, name", [("make a crazy boss spawn where a giant slime king comes out of the ground in the middle of my map", "SLIME KING"), ("giant golem boss event", "GOLEM"), ("a big robot rises out of the ground", "ROBOT"), ("boss spawn", "BOSS"), ("boss spawn with the text BOSS in the sky", "BOSS")])
def test_a_boss_enters(words, name, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "flame.json").write_text('{"flameProject": 1, "game": {"style": "voxel"}}')
    text = craft.starter("t", "T", words)
    assert "s.climbs_out(" in text and ("s.letters(" in text) == (name in words)  # nothing is written into the picture unless they asked for words
    exec(compile(text, "scene", "exec"), {})
    p = Project.find(tmp_path)
    bad = [q for q in validate(p.load("t"), p) if q.severity == "error"]
    assert not bad, bad


@pytest.mark.parametrize("words", ["a knight kills a giant demon boss", "legendary boss chest opens", "a guy punches a golem"])
def test_a_boss_who_is_beaten_does_not_enter(words):
    assert "s.climbs_out(" not in craft.starter("t", "T", words)


def test_a_giant_comes_out_of_the_ground(tmp_path):
    s = scene(tmp_path)
    s.victim("boss", (0, 21, -50), scale=7, floats=0, outfit="king")
    stands = s.climbs_out("boss", 0.3, 2.0)
    assert s._place_at("boss", 0.3)[1] < -18 and s._place_at("boss", stands + 0.3)[1] == pytest.approx(21, abs=0.2)
    x, _, z = s.pounds("boss", 3.0)
    assert abs(x) < 0.1 and -40 < z < -25, "he strikes in front of him, towards the camera"


def test_a_crowd_is_thrown_and_lies_apart(tmp_path):
    s = scene(tmp_path)
    fans = s.crowd((0, 0, -20), 8, 9, arc=320)
    s.runs(fans, 0.2, (0, 0, -50), 12, 1.0)
    down = s.scattered(fans, 1.3, (0, 0, -50))
    lies = [np.array(s._place_at(n, down[n])) for n in fans]
    assert all(0.3 < q[1] < 1.6 for q in lies), "they lie on the ground"
    assert min(np.hypot(*(a - b)[[0, 2]]) for i, a in enumerate(lies) for b in lies[:i]) > 4
    assert all(q[2] > -20 for q in lies), "away from the blast"
    s.gets_up(fans[0], down[fans[0]] + 0.1, 1.0)
    assert s._place_at(fans[0], down[fans[0]] + 1.2)[1] == pytest.approx(3, abs=0.05)


def test_words_that_cannot_be_written(tmp_path):
    s = scene(tmp_path)
    with pytest.raises(FlameError, match="cannot be written"):
        s.letters(0, 1, (0, 9, -20), "é")
    assert s.letters(0, 1, (0, 9, -20), "HI!", 7) == pytest.approx(17.6)


def test_who_stands_in_their_map_stands_in_the_open():
    from flame import theirs
    eye = [1, 0, 0, 0, 1, 0, 0, 0, 1]
    row = lambda name, size, at: (name, name, "Block", size, "#FFFFFF", "Plastic", at, eye)
    flat = lambda q: q[3][1] < 6 and min(q[3][0], q[3][2]) > 180
    rows = [row("Baseplate", (512, 4, 512), (0, 1, 0)), row("Tower", (10, 40, 10), (0, 20, 0))]
    x, y, z = theirs._open(rows, flat)
    assert y == 3 and max(abs(x), abs(z)) - 5 >= 10


def test_a_judged_round_is_not_thrown_away(tmp_path):
    from flame import critic
    out = tmp_path / "round-1"
    out.mkdir()
    (out / "answer.json").write_text(json.dumps({"scores": {"a": {"points": None}}}))
    assert critic._filled(out) is None
    (out / "answer.json").write_text(json.dumps({"scores": {"a": {"points": 7}}}))
    assert critic._filled(out)


def test_fire_reaches_them_when_the_hit_is_and_is_one_stream(tmp_path):
    """A breath in a game of blocks: its clouds leave the mouth one after another without a gap and part round whoever stands at its end."""
    from flame.blocks import LAP
    s = scene(tmp_path, world="day-field")
    s.style("voxel")
    s.breath(1.0, 1.2, (0, 12, -30), (0, 3, 0), 8)
    fire = sorted((q for q in s.layers if q["id"].startswith("breath-fire")), key=lambda q: q["offsetSeconds"])
    assert len(fire) >= 20 and all(b["offsetSeconds"] - a["offsetSeconds"] < 0.06 for a, b in zip(fire, fire[1:]))
    for q in fire:
        end = next(k[1] for k in q["move"] if abs(k[0] - LAP) < 1e-6)
        assert abs(end[2] - 30) < 8 and abs(end[0]) <= 8 * 0.55
    smoke = next(q for q in s.layers if q["id"].startswith("breath-smoke"))
    assert smoke["asset"] in s._lumps()
