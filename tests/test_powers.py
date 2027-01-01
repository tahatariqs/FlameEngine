"""Flame FX's big blocks: elements, simulated pictures, swarms, threads; blows that land on their time; what a first-time agent gets out of one sentence."""
import json
import math

import numpy as np
import pytest
from conftest import ROOT, need

from flame import craft, elements, kit, library, outfits, people
from flame.core import FlameError
from flame.endings import Endings
from flame.feats import Feats
from flame.powers import Powers
from flame.project import Project, validate
from flame.strands import Strands
from flame.vehicles import Vehicles
from flame.volumes import Volumes

C, G = (4, 7, -26), (4, 0, -26)
ROAD = [(0.06 * i, (i * 2 - 6, 4 + (i % 3), -14 - 2 * i)) for i in range(7)]
CALLS = {
    "cord": lambda s: s.cord(0.4, 1.4, (0, 4, -4), C, sag=0.4, pluck=[0.9], cut=1.5), "web": lambda s: s.web(0.4, 1.4, [((-9, 0, -30), C), ((12, 14, -30), C, {"at": 0.1, "width": 2})], cut=[(0, 1.5)]),
    "fire_river": lambda s: s.fire_river(0.5, ROAD), "standoff": lambda s: s.standoff(0.2, 1.0, (0, 4, 0), (0, 0, 1), "ember", "#3AA0FF", 1.2, path=[(0.2, (0, 4, 0)), (1.2, (0, 4, 3))]),
    "explosion": lambda s: s.explosion(1, G, floor=0), "ruin": lambda s: s.ruin(G), "blade_fire": lambda s: s.blade_fire(0.5, [(0.05 * i, (i, 3, -8), (i * 1.5, 5, -10)) for i in range(6)]),
    "element": lambda s: s.element("fire").hit(1, C), "fluid": lambda s: s.film(0.5, 1, C, s.fluid("smoke")), "swarm": lambda s: s.swarm(0.3, 2.4, C, [(0, "burst"), (0.6, "wings"), (1.8, "dust")], 300), "film": lambda s: s.film(0.5, 1, C, s.fluid("ink", look="liquid"), 12, loops=2),
    "fire": lambda s: s.fire(0.3, 2, G, 9, behind=2), "smoke": lambda s: [s.smoke(0.3, 1.2, G, k) for k in ("plume", "tire", "exhaust", "dust", "rocket", "fire", "magic", "burst", "column", "ring", "gust", "vortex")], "ink_cloud": lambda s: s.ink_cloud(0.5, C), "whirlpool": lambda s: s.whirlpool(0.3, 2, G), "breath": lambda s: s.breath(0.5, 1.2, (0, 5, -4), C),
    "rift": lambda s: s.rift(0.2, 2.6, (0, 20, -60), 40), "light_ribbons": lambda s: s.light_ribbons(0.2, 2, C), "roots": lambda s: s.roots(0.3, 2.4, G, reach=C), "dissolve": lambda s: s.dissolve(0.6, s.victim("prey", C)), "assemble": lambda s: s.assemble(0.4, s.victim("ghost", C)),
    "ink_slash": lambda s: s.ink_slash(0.6, C), "slash_storm": lambda s: s.slash_storm(0.4, 1.2, C), "screen_cut": lambda s: s.screen_cut(1, C), "ink_frame": lambda s: s.ink_frame(1, C),
    "sun": lambda s: s.sun(0.3, 2.2, C, [(0, 3), (1, 20, "back-out")], split=1.6), "spider_web": lambda s: s.spider_web(0.3, 2, C, 24, cut=1.8), "wrap": lambda s: s.wrap(s.victim("prey", C), 0.4, 1.6, crush=1.2),
    "giant_hand": lambda s: (s.victim("prey", C, outfit="king"), s.giant_hand("prey", 0.3, 2.2, down=True)), "left_behind": lambda s: (s.victim("prey", C, outfit="demon"), s.left_behind("prey", 0.3)),
    "send_flying": lambda s: (s.victim("prey", (4, 3, -26), outfit="demon"), s.send_flying("prey", 0.8, seconds=1.0)), "flying_shot": lambda s: (s.victim("prey", (4, 3, -26), outfit="demon"), s.send_flying("prey", 0.8, seconds=1.0), s.flying_shot("prey")),
    "ball": lambda s: s.ball(0.1, (-6, 12, 0), C, 1.7, 9), "great_wave": lambda s: s.great_wave(0.2, 2.8, (-40, 0, -40), G, breaks=1.9), "shaft": lambda s: s.shaft(0.3, 2, (0, 40, -60), G), "ground_portal": lambda s: s.ground_portal(0.3, 2, G),
    "drag_under": lambda s: s.drag_under(s.victim("prey", C), 0.3, 2.2), "shatter_body": lambda s: s.shatter_body(s.victim("prey", C), 1.0), "cut_body": lambda s: s.cut_body(s.victim("prey", C, outfit="demon"), 0.8, 0.4), "portrait": lambda s: s.portrait(0, 1),
    "cocoon": lambda s: s.cocoon(s.victim("prey", C), 0.4, 1.8, crush=1.4),
    "liquid": lambda s: s.liquid(0.5, G, "crown", 12), "puddle": lambda s: s.puddle(0.5, 1.5, G, 9),
    "lamp": lambda s: s.smoke(0.3, 1, G, lamps=[s.lamp(C, (0, -1, 0))]), "fog": lambda s: s.fog(0, 3, G, lamps=[s.lamp(C)]), "light_beam": lambda s: s.light_beam(0.2, 2, C, bars=6), "god_rays": lambda s: s.god_rays(0.2, 2.6, G),
    "stand_in_car": lambda s: s.burnout(0.3, 1.5, s.stand_in_car(where=G)), "headlights": lambda s: s.headlights(0.2, 2, s.stand_in_car(where=G)), "taillights": lambda s: s.taillights(0.2, 2, s.stand_in_car(where=G), brake=(0.8,)), "burnout": lambda s: s.burnout(0.3, 1.5, s.point("mine", G), ((-2, 0.3, 4), (2, 0.3, 4))),
    "skid": lambda s: (s.move(s.point("heel", G), 0.2, [(0, (0, 0, 0)), (1, (9, 0, 0))]), s.skid(0.2, 1, "heel")),
}


def scene(root, seconds=3.2, **k):
    s = kit.Scene("trial", "Trial", seconds, palette="ember", world="night-arena", caster=(-6, 0, -4), root=root, **k)
    s.mark("hit", 1.0)
    s.shot(0, (0, 5, 14), (0, 6, -20), 60)
    return s


def good(s, root):
    s.save()
    p = Project.find(root)
    e = p.load("trial")
    bad = [d for d in validate(e, p) if d.severity == "error"]
    assert not bad, bad
    return e.data


def test_every_big_block_is_tried_and_explained():
    names = [n for c in (Strands, Powers, Feats, Endings, Volumes, Vehicles) for n, f in vars(c).items() if callable(f) and not n.startswith("_")]
    assert sorted(names) == sorted(CALLS)
    for n in names:
        assert (getattr(kit.Scene, n).__doc__ or "").strip(), f"{n} does not say what it is for"


@pytest.mark.parametrize("name", CALLS)
def test_big_block_makes_a_valid_effect(name, demo):
    s = scene(demo.root)
    CALLS[name](s)
    assert good(s, demo.root)["layers"]


@pytest.mark.parametrize("name", elements.ELEMENTS)
def test_an_element_does_everything_in_its_own_art(name, demo):
    s = scene(demo.root, 5.0)
    e = s.element(name)
    e.charge(0.1, 0.8)
    e.cut(0.6, C, 18, 30)
    e.throw(0.5, (-5, 5, -6), C)
    e.trail(0.4, ROAD)
    e.unmake(s.victim("other", (-4, 3, -20)), 1.4, 1.2)
    e.sever(s.victim("third", (8, 3, -20)), 1.2, 0.4)
    e.finish(1.0, C, 34)
    d = good(s, demo.root)
    assert len(d["layers"]) <= 400
    moving = {a["id"] for a in d["assets"] if a["recipe"] in ("shader-flipbook", "fluid-flipbook")}
    alive = [l for l in d["layers"] if l.get("asset") in moving or l.get("skin") in moving or l["kind"] in ("river", "strand", "swarm")]
    assert len(alive) >= 8, "most of an element is a surface that moves"


def test_a_wet_finish_fills_its_crater_and_a_hot_one_does_not(demo):
    for name, wet in (("blood", True), ("shadow", True), ("fire", False)):
        s = scene(demo.root, 5.0)
        s.element(name).finish(1.0, C, 34)
        lakes = [l for l in s.data()["layers"] if l["id"].startswith("lake")]
        assert bool(lakes) == wet, name
        assert all(l["offset"][1] < 0 for l in lakes)  # it lies inside the hole, not on the floor


def test_blows_land_exactly_on_their_time(demo):
    """The pose of a blow is reached on the second it is given, coming from a held wind-up, so that arm and effect meet."""
    s = scene(demo.root)
    s.act([(0, "ready"), (0.6, "wind-up"), (1.0, "slash"), (2.0, "stand-tall")])
    good(s, demo.root)
    keys = {k["t"]: k for k in s._clip["keys"]}
    assert s._blows == [1.0] and {0.94, 1.12} <= set(keys)  # held, loaded, until a breath before; through it a breath after
    assert keys[0.94]["ease"] == "expo-out" and "loaded" in keys[0.94]["label"] and keys[1.12]["pose"] == kit.POSES["slash"]


def test_the_last_look_sees_the_wound_and_ends_the_film_in_time(demo):
    s = scene(demo.root, 5.0)
    s.element("fire").finish(1.0, C, 34)
    s.last_look(2.5, C, 34)
    d = good(s, demo.root)
    assert d["preview"]["out"] == 4.3 and d["durationSeconds"] == 5.0
    last = s.shots[-1]
    assert last.eye[1] > 34 * 0.62 / 3 and last.look[1] < 2
    s = scene(demo.root)
    s.star(0.5, C)
    s.end_film(2.0)
    assert s.data()["preview"]["out"] == 2.0


def test_streams_may_fly_backwards_but_stones_may_not(demo):
    s = scene(demo.root)
    s.add("stream", 0.2, 1, C, "in", asset=s.asset("radial-glow"), rate=20, lifetimeSeconds=[0.2, 0.4], speed=[-60, -40], size=1.0, space="world")
    s.debris(0.5, C, speed=(-5, 900))
    by = {l["kind"]: l for l in good(s, demo.root)["layers"]}
    assert by["stream"]["speed"] == [-60, -40]
    assert by["debris"]["speed"][0] >= 0 and by["debris"]["speed"][1] <= 500


@pytest.mark.parametrize("name", outfits.OUTFITS if hasattr(outfits, "OUTFITS") else ("swordsman", "weaver", "mage", "king", "monk", "demon"))
def test_people_come_dressed(name, demo):
    s = scene(demo.root)
    s.look_of(outfit=name, color="#223355", accent="#FFCC44")
    s.victim("other", C, outfit=name, hair="#AA2222")
    s.star(1, C)
    good(s, demo.root)
    with pytest.raises(FlameError):
        s.look_of(outfit="astronaut")


def test_clothes_have_a_shape_and_faces_follow_the_body(demo):
    s = scene(demo.root)
    s.victim("other", C, outfit="demon")
    s.react("other", [(0, "ready"), (0.5, "slash"), (1.0, "brace")])
    a = s._stand_in("other")
    assert [m for _, m in a["moods"]] == ["angry", "shout", "wide"] and a["eyeGlow"] > 1
    for body in ("block", "round"):
        for x in people.pieces(a, "shout", body):
            if "key" in x:
                P, N, T = people.shape(x["key"][1])
                assert np.isfinite(P).all() and np.allclose(np.linalg.norm(N[np.unique(T)], axis=1), 1, atol=0.01) and len(people.corners(x["key"][1])) == 3 * len(T), x
    blocks, _ = s._pieces("other", 0.6)
    assert sum(q[5] is not None for q in blocks) > 15  # the cut goes through the hair and the clothes too
    for wrong in ({"mesh": "wings", "color": "#FFFFFF"}, {"mesh": "cape", "color": "#FFFFFF", "wings": 2}, {"on": "Tail", "low": 0, "high": 1, "color": "#FFFFFF"}, {"mesh": "cape"}, {"joint": "Neck", "color": "#FFFFFF"}):
        with pytest.raises(FlameError):
            s.look_of(wears=[wrong])


ASKS = {
    "make some cool vfx": ([], False), "a fire sword slash": (["fire"], False), "blood web woman catches a guy": (["blood"], False), "black hole move": (["shadow"], False), "ice queen freezes everybody": (["ice"], False),
    "hey use flaem to amek me a cool anime demon slayer style animaiton with guy with a fire sword fighting a blood web woman": (["fire", "blood"], True), "lightning dragon": (["lightning"], False), "portal with an eye": ([], False), "hydra": ([], False),
    "shadow roots grab a king and drag him into a dark portal in the ground": (["shadow"], False), "ice slam that freezes three enemies and then everything shatters": (["ice"], False),
    "the sky opens like a portal and a giant eye looks down and beams someone up": ([], False), "teleport slash where she turns into cherry petals and he gets cut after a pause": (["blossom"], False), "water punch and then a giant wave": (["water"], False),
    "make a fast lightning pvp move for my battlegrounds game, he teleports behind him, slashes him super fast, kicks him up and smashes him down": (["lightning"], False),
}


@pytest.mark.parametrize("ask", ASKS)
def test_one_sentence_becomes_a_whole_first_scene(ask, demo):
    names, fight = ASKS[ask]
    q = craft.heard(ask)
    assert [e["name"] for e in q["elements"]] == names and q["fight"] == fight
    (demo.root / "effects/trial").mkdir(parents=True)
    f = demo.root / "effects/trial/scene.py"
    f.write_text(craft.starter("trial", "Trial", ask), "utf-8")
    exec(compile(f.read_text("utf-8").replace("s.save()", "s.root = ROOT; s.save()"), str(f), "exec"), {"ROOT": demo.root, "__name__": "scene"})
    p = Project.find(demo.root)
    e = p.load("trial")
    assert not [d for d in validate(e, p) if d.severity == "error"]
    moving = {a["id"] for a in e.data["assets"] if a["recipe"] in ("shader-flipbook", "fluid-flipbook")}
    missing = [r["what"] for r in craft.check(e.data, moving, {m["id"]: m["time"] for m in e.data["markers"]}, f.read_text("utf-8")) if not r["has"]]
    assert not missing, missing


def test_words_find_the_block_that_already_is_that_thing():
    blocks = lambda ask: {t["block"] for t in craft.heard(ask)["things"]}
    assert blocks("a dark portal in the ground") == {"ground_portal"} and blocks("a portal in the sky") == {"rift"}
    assert "drag_under" not in blocks("a dragon") and "drag_under" in blocks("it drags him under")
    assert {"shaft", "rift"} <= blocks("a giant eye beams someone up") and "ray" not in blocks("a giant eye beams someone up")
    assert "encase" in blocks("they freeze and shatter") and "unmake" in blocks("he bursts into flames") and "great_wave" in blocks("a tsunami")
    assert [craft.heard(q)["crowd"] for q in ("freeze three enemies", "kill everybody", "hit a guy", "both guys", "12 demons")] == [3, 5, 1, 2, 8]


def test_a_forgotten_word_is_named(demo):
    ask = "ice slam that freezes three enemies and a dragon"
    assert craft.named(ask, craft.starter("trial", "Trial", ask)) == []
    lost = [w for w, _ in craft.named(ask, 's.element("ice").finish(1, C)  # no dragon yet')]
    assert "dragon" in lost and "freezes" in lost and "ice" not in lost


def test_a_wave_breaks_when_it_is_told(demo):
    s = scene(demo.root)
    assert s.great_wave(0.4, 2.6, (-40, 0, -40), G, breaks=2.1) == 2.1
    wave = next(l for l in good(s, demo.root)["layers"] if l["kind"] == "surface")
    assert wave["pose"][-1][0] <= wave["durationSeconds"] + 1e-6  # its shapes are timed from its own start


def test_brief_and_library(demo):
    t = demo("brief", "guy with a fire sword fighting a blood web woman")
    assert {"fire", "blood"} <= {e["name"] for e in t["elements"]} and "motion start" in t["nextAction"]
    all_ = library.pieces()
    assert len(all_) >= 8
    for n, p in all_.items():
        assert library.script(n).is_file(), n
        for key in ("title", "how", "why", "frames", "words"):
            assert p.get(key), (n, key)
        times = [f["t"] for f in p["frames"]]
        assert times == sorted(times) and all(f["name"] for f in p["frames"]), n
        for f in ("strip.jpg", "clip.mp4", "frames.pdf"):
            assert (p["at"] / f).stat().st_size > 20_000, (n, f)
    first = next(n for n, p in all_.items() if not p.get("scene")) if any(not p.get("scene") for p in all_.values()) else next(iter(all_))
    r = demo("library", first, "--use", "mine")
    assert (demo.root / "effects/mine/scene.py").is_file(), r
    code = (demo.root / "effects/mine/scene.py").read_text("utf-8")
    assert '"mine"' in code


def test_a_painting_can_be_seen_in_a_named_palette(demo):
    pytest.importorskip("moderngl")
    demo("paint", "liquid-lake", "--palette", "blood", "--size", "96")
    r = demo("paint", "liquid-lake", "--palette", "blod", ok=False)
    assert "blood" in json.dumps(r)


@need("ffmpeg")
def test_explain_makes_a_book_of_an_effect(demo):
    pytest.importorskip("moderngl")
    s = scene(demo.root, 1.6)
    s.star(0.2, C)
    s.ring(1.0, G)
    s.save()
    (demo.root / "effects/trial/about.json").write_text(json.dumps({"title": "Trial", "words": ["x"], "one": "A star.", "how": ["A star, then a ring."], "why": ["It is short."], "frames": [{"t": 0.3, "name": "Star", "what": "A star.", "how": "s.star"}, {"t": 1.1, "name": "Ring", "what": "A ring.", "how": "s.ring"}]}), "utf-8")
    r = demo("explain", "trial", "--out", str(demo.root / "book.pdf"))
    assert (demo.root / "book.pdf").read_bytes()[:4] == b"%PDF", r


def test_the_library_lies_where_the_package_looks():
    assert library.home() == ROOT / "examples/library"


def test_a_web_shuts_a_cut_leaves_a_trench_and_a_crystal_bursts(demo):
    s = scene(demo.root)
    s.spider_web(0.2, 2.2, C, 24, spokes=8, cut=1.9, close=(1.4, 0.4))
    ends = [p for p in s.paths if p[0].startswith("web-end")] if hasattr(s, "paths") else [l for l in s.layers if l["kind"] == "path" and l["binding"].startswith("web-end")]
    assert len(ends) == 8  # every spoke is hauled in
    s.element("fire").finish(1.0, C, 30, wound="trench")
    ids = [l["id"] for l in s.layers]
    assert any("chasm" in i for i in ids) and not any(i.startswith("crater") for i in ids)
    s.crystal(0.3, 1.2, G, 30, end="shatter")
    assert any(l["kind"] == "fracture" and l["id"].startswith("crystal-breaks") and abs(s.time(l.get("startMarker", 0)) + l.get("offsetSeconds", 0) - 1.5) < 1e-6 for l in s.layers)
    assert good(s, demo.root)["layers"]


def test_a_sea_has_no_crater(demo):
    s = kit.Scene("trial", "Trial", 4, palette="sea", world="moonlit-sea", caster=(-6, 0, -4), root=demo.root)
    s.shot(0, (0, 5, 14), (0, 6, -20), 60)
    s.element("water").finish(1.0, C, 30)
    assert not any(l["id"].startswith(("crater", "slab", "debris")) for l in s.layers) and s.set["water"]["bumps"]


def test_a_stream_is_a_curve_and_not_bent_tape():
    from flame.elements import _round_off
    way = [(0.0, (0, 0, 0)), (0.1, (4, 3, 0)), (0.2, (8, 0, 0)), (0.3, (12, 3, 0))]
    fine = _round_off(way)
    assert fine[0] == way[0] and fine[-1] == way[-1] and len(fine) > 30 and all(any(abs(t - q) < 1e-9 for q, _ in fine) for t, _ in way)
    assert _round_off(way[:2]) == way[:2]


def test_classic_clothes_lie_on_the_body_the_way_roblox_wraps_them(tmp_path, monkeypatch):
    """Every outfit has a shirt, trousers and a face; each part of the body looks up the place Roblox gives it, and a picture somebody brought takes over."""
    from PIL import Image

    from flame import classic, worn
    from flame.kit import Scene
    from flame.outfits import OUTFITS, outfit
    monkeypatch.setenv("FLAME_RIGS", str(tmp_path))
    for n in OUTFITS:
        if n == "golem":  # stone wears nothing
            continue
        own = outfit(n)[0]["classic"]
        assert own["shirt"] in classic.SHIRTS and own["pants"] in classic.PANTS and own["kind"] in classic.FACES
    a = {"outfit": ["ninja", "#1030C0", "#FF0000", "#222222"], "colors": outfit("ninja", "#1030C0")[0], "classic": outfit("ninja", "#1030C0")[0]["classic"]}
    front = classic.corners("Waist", "block")
    z = front[:, 2].reshape(-1, 3)
    chest = front[np.repeat(z.max(axis=1) < z.min() + 0.01, 3)]
    x, y, w, h = classic.TORSO["F"]
    assert len(chest) and ((chest[:, 6] * 585 >= x - 1) & (chest[:, 6] * 585 <= x + w + 1) & (chest[:, 7] * 2 * 559 >= y - 1) & (chest[:, 7] * 2 * 559 <= y + h + 1)).all()
    assert classic.tone(a, "Neck") == a["colors"]["head"] and classic.names(a, "Neck", "shout") != classic.names(a, "Neck", "calm")
    red = np.zeros((559, 585, 4), np.uint8)
    red[..., (0, 3)] = 255
    Image.fromarray(red).save(tmp_path / "Red Shirt.png")
    worn.give_picture("ninja", "shirt", classic.keep(tmp_path / "Red Shirt.png", "shirt"))
    assert classic.tone(a, "Waist") == "#FF0000" and worn.dressed({"outfit": a["outfit"], "wears": []}) == ([], [])
    s = Scene("dressed", "Dressed", 2.0, caster=None)
    s.victim("boss", (0, 3, -20), shirt="suit", pants="dress", face="fangs", color="#1A1A22")
    boss = next(a for a in s.actors if a["binding"] == "boss")
    assert boss["classic"]["shirt"] == "suit" and boss["classic"]["kind"] == "fangs"
    with pytest.raises(FlameError):
        s.victim("other", (4, 3, -20), shirt="no-such-shirt")


def test_the_first_scene_puts_the_right_people_and_weapon_in(tmp_path):
    """Who a sentence speaks of is who stands there, dressed, with the weapon it names; the name of a series is nobody."""
    first = lambda q: craft.starter("x", "X", q)
    duel = first("make me a cool anime demon slayer style animation with guy with a fire sword fighting a blood web woman")
    assert 'look_of(outfit="swordsman"' in duel and 'outfit="weaver", accent=other' in duel and '"fire", "katana")' in duel
    assert outfits.called("freeze the king in ice") == ["king"] and 'look_of(outfit="mage"' in first("freeze the king in ice")
    assert '"scythe")' in first("ice scythe reaper ability") and "energy_blade" in first("cool lightsaber slash") and "s.sword(" not in first("make a cool explosion")


def test_a_sword_in_the_hand_is_steel_that_burns(tmp_path, monkeypatch):
    """`sword` arms the caster, takes the hilt out of the sheath, lets the element run up the blade and stream along every cut."""
    monkeypatch.setenv("FLAME_RIGS", str(tmp_path))
    s = kit.Scene("sword", "Sword", 3.0, caster=(0, 0, 0))
    s.look_of(outfit="swordsman")
    s.act([(0, "ready"), (0.8, "wind-up"), (1.2, "slash", "expo-out"), (1.8, "wind-up"), (2.1, "slash", "expo-out")])
    s.sword(0.2, 2.6, "fire")
    d = s.data()
    wears = d["preview"]["character"]["wears"]
    assert not [x for x in wears if x.get("tag") == "hilt"] and [x for x in wears if x.get("mesh") == "blade" and x["joint"] == "RightWrist"]
    assert {"sword-body", "sword-back"} <= {l["id"] for l in d["layers"]} and sum(l["kind"] == "river" for l in d["layers"]) >= 2
    for name in outfits.REACH:
        assert outfits.weapon(name) and all(people.problem(x) is None for x in outfits.weapon(name, tilt=33))


def test_clothes_are_stretched_from_cage_to_cage(tmp_path, monkeypatch):
    """A tube of cloth on a thin body lies just outside the blocky one, follows its bones, and an outfit with something real puts down what was drawn."""
    from flame import worn
    from flame.motion import forward
    monkeypatch.setenv("FLAME_RIGS", str(tmp_path))
    g, hang = np.random.default_rng(3), np.array(forward({})[1]["LeftElbow"].p)
    uv = g.random((400, 2))
    ring = np.stack([np.cos(uv[:, 0] * 6.283), uv[:, 1] * 2 - 1, np.sin(uv[:, 0] * 6.283)], axis=1)
    square = ring / np.abs(ring[:, [0, 2]]).max(axis=1, keepdims=True) * (0.5, 1, 0.5)
    square[:, 1] = ring[:, 1] * 0.5
    body = {"v": square + hang, "uv": uv, "head": np.array([[-0.6, 0.9, -0.6], [0.6, 2.1, 0.6]])}
    cloth = {"name": "Sleeve", "v": ring * (0.21, 0.5, 0.21), "n": ring * (1, 0, 1), "uv": uv, "t": np.arange(399).reshape(-1, 3), "groups": ["LeftLowerArm"], "w": np.ones((400, 1)), "pictures": []}
    cage = {**cloth, "name": "Sleeve_InnerCage", "v": ring * (0.2, 0.5, 0.2)}
    out = worn.fit(cloth, [cloth, cage], body)
    far = np.abs(out["v"] - hang)[:, [0, 2]].max(axis=1)
    assert 0.5 < far.min() and far.max() < 0.75 and (out["j"][:, 0] == worn.JOINTS.index("LeftElbow")).all()
    worn.folder().mkdir(parents=True)
    np.savez_compressed(worn.folder() / "sleeve.npz", **out, picture=np.full((4, 4, 3), 200, np.uint8))
    np.savez_compressed(worn.folder() / "_body.npz", **body)
    P = forward({})[1]
    here = worn.posed(worn.load("sleeve"), P)
    assert np.allclose(here[:, :3], worn.load("sleeve")["v"], atol=1e-4) and worn.names() == ["sleeve"]
    worn.give("ninja", "sleeve", ["Elbow"], "$accent")
    real, drawn = worn.dressed({"outfit": ["ninja", "#111111", "#FF0000", "#222222"], "wears": [{"on": "Elbow", "low": 0, "high": 1, "color": "#FFFFFF"}, {"mesh": "scarf", "color": "#FFFFFF"}]})
    assert real == [{"worn": "sleeve", "color": "#FF0000", "instead": ["Elbow"]}] and [x.get("mesh") for x in drawn] == ["scarf"]
    assert worn.dressed({"wears": [{"worn": "not-here"}]}) == ([], []) and worn.picture("sleeve", "#FF0000")[0, 0, 0] > 0.9


def test_what_an_element_leaves_and_throws(demo):
    from flame.kit import Scene
    for n in ("fire", "ice", "blood", "wind", "shadow", "blossom", "lightning"):
        s = Scene(f"left-{n}", "t", 4, world="night-arena", caster=(0, 0, 8), root=demo.root)
        e = s.element(n)
        e.throw(0.1, (0, 4, 8), (0, 4, -20), 5, 0.6)
        before = len(s.layers)
        e.aftermath((0, 0, -20), 16, age=2.0)
        assert len(s.layers) > before, f"{n} leaves nothing"
    s = Scene("torn", "t", 3, world="night-arena", caster=(0, 0, 8), root=demo.root)
    s.element("fire").cut(0.5, (0, 5, -5), 30)
    assert any("torn-slash" in str(a.get("source")) for a in s.assets.values())


def test_a_big_blow_marks_the_ground_of_the_next_shots(demo):
    pytest.importorskip("flame_motion")
    from flame_motion import Fight
    from flame_motion.moments import scars
    f = Fight("left", on=24)
    a, b = f.fighter("a", element="fire"), f.fighter("b")
    for i in range(3):
        s = f.shot(1.0, f"s{i}")
        s.put(a, (0, 0), 0), s.put(b, (0, 8), 180)
        if i == 0:
            s.mark("finish", 0.5, who="a", where=(0, 3, 8), power=1.2)
        s.solve()
    one, two = scars(f.shots[1]), scars(f.shots[2])
    assert [q["kind"] for q in one] == ["burnt"] and not scars(f.shots[0])
    assert two[0]["age"] > one[0]["age"] >= 0.4


@pytest.mark.parametrize("near, what", [(True, "horn"), (False, "horn"), (True, None)])
def test_flame_notices_when_nobody_can_see_who_is_hit(near, what, demo):
    """The hit close enough to see somebody, and afterwards something that tells what became of them: both are asked for."""
    s = kit.Scene("trial", "Trial", 5, palette="ember", world="night-arena", root=demo.root)
    s.mark("hit", 2.0)
    s.victim("target", (0, 0, -20), outfit="demon", until=2.1)
    s.shot(0, (0, 5, 60), (0, 5, -14), 60)
    if near:
        s.cut(s.hit_shot("hit", "target"), (0, 5, 60), (0, 5, -14), 60)
    if what:
        land = s.left_behind("target", 2.4, (0, 0, -6), what)
        s.cut(3.4, (land[0] + 0.5, 1.0, land[2] + 5), land, 50)
    s.save()
    e = Project.find(demo.root).load("trial")
    rows = {r["what"]: r["has"] for r in craft.check(e.data, set(), {"hit": 2.0}, "")}
    seen, left = (next(v for k, v in rows.items() if k.startswith(w)) for w in ("the one who is hit is seen", "we see what became"))
    assert (seen, left) == (near, what is not None)


def test_smoke_gets_the_time_it_needs_and_the_film_does_not_grow(demo):
    s = scene(demo.root, 2.0)
    s.smoke(0.5, 1.4, G, "tire")
    assert s.seconds > 4 and s._film_out == 2.0
    e = good(s, demo.root)
    assert e["preview"]["out"] == 2.0
    v = next(l for l in e["layers"] if l["kind"] == "volume")
    assert v["durationSeconds"] == pytest.approx(1.4), "a car that drives out of the picture smokes to the end"


def test_the_smoke_that_comes_with_flame_is_the_smoke_it_would_simulate():
    from flame import gas3d
    from flame.choreo import unpack
    for kind in gas3d.FLOWS:
        for v in range(3):
            whole, some = (gas3d.finished_flow(kind, v, n) for n in (gas3d.PIECES, 40))
            assert whole["count"] == 150 and some["count"] == 40 and whole["low"] == some["low"], f"run scripts/gas.py: {kind}-{v} is missing or old"
            assert unpack(some["way"], 4).shape == (some["moments"] * 40, 4) and some["born"][-1] == whole["born"][-1]
    assert gas3d.finished_flow("burst", 7, 100) is None and gas3d.finished_flow("burst", 0, 100, power=2) is None
    small = gas3d.flow("ring", 1, 12, 6, seconds=0.3, n=24)
    assert small == gas3d.flow("ring", 1, 12, 6, seconds=0.3, n=24)


@pytest.mark.parametrize("ask,calls", [("make me a sick car burnout with tons of smoke", ("stand_in_car", "burnout", "headlights")), ("foggy haunted forest with light rays", ("god_rays", "fog")), ("police car drifts then it explodes", ("burnout", "car_explodes")),
                                       ("ninja smoke bomb", ("smoke", "fog"))])
def test_a_sentence_about_smoke_or_light_is_answered_with_the_volumetric_blocks(demo, ask, calls):
    text = craft.starter("trial", "Trial", ask)
    assert all(f"s.{c}(" in text for c in calls) and not craft.named(ask, text)
    ns = text.replace('s = Scene("trial"', f's = Scene(root={str(demo.root)!r}, id="trial"').replace('id="trial", "Trial", ', 'id="trial", title="Trial", seconds=')
    exec(ns.replace("s.save()", ""), g := {})
    good(g["s"], demo.root)


def test_a_cut_is_a_cut(demo):
    """The shot before a cut holds until the cut, also when it ends a frame before it: nothing in between is ever seen."""
    s = scene(demo.root)
    s.shot(1.0, (0, 5, 18), (0, 4, -10))
    s.cut(1.04, (60, 5, -40), (0, 4, -10))
    s.shot(1.5, (60, 5, -38), (0, 4, -10))
    s._camera()
    track = next(q for q in s.layers if q["kind"] == "camera")["position"]
    assert next(k for k in track if k[0] == 1.0)[2] == "constant"


def test_a_car_that_slides_and_crashes_smokes_in_volume(demo):
    from flame import impacts
    way = [(0.2 + 0.1 * i, (4.0 * i, 0.0, -8.0)) for i in range(8)]
    s = impacts.scene("slide", [{"kind": "skid", "t": 0.2, "until": 0.9, "at": [0, 0, -8], "path": way, "power": 1.3, "speed": 40.0, "floor": 0.0},
                                {"kind": "crash", "t": 1.0, "at": [30, 2, -8], "normal": [-1.0, 0.0, 0.0], "power": 2.0, "floor": 0.0}], 2.4, root=demo.root)
    assert {q["id"].split("-")[1] for q in s.layers if q["kind"] == "volume"} >= {"tire", "ring", "plume"}
    s.save()
    e = Project.find(demo.root).load("slide")
    assert not [d for d in validate(e, Project.find(demo.root)) if d.severity == "error"]


def test_a_giant_hand_really_closes(demo):
    """The outer half of every finger starts where the inner half ends, at every moment, and shut it stands before the body, not beside it."""
    s = scene(demo.root)
    s.victim("prey", (0, 3, -20), outfit="king")
    s.giant_hand("prey", 0.3, 2.0, 12, grab=0.5, face=(0, 1))
    inner, outer = ([q for q in s.layers if q["id"].startswith(n)] for n in ("giant-finger", "giant-claw"))
    assert len(inner) == len(outer) == 5
    for a, b in zip(inner, outer):
        assert [k[0] for k in a["spin"]] == [k[0] for k in b["move"]]
        axis, base, tip = np.array(a["spinAxis"]), np.array(a["offset"]), np.array(b["offset"])
        for (_, angle, *_), (_, to, *_) in zip(a["spin"], b["move"]):
            w, v = np.radians(angle), tip - base
            turned = v * np.cos(w) + np.cross(axis, v) * np.sin(w) + axis * (axis @ v) * (1 - np.cos(w))
            assert np.abs(base + turned - (tip + np.array(to))).max() < 0.05
    palm = next(q["offset"] for q in s.bindings if q["id"] == inner[0]["binding"])
    front = [palm[2] + b["offset"][2] + b["move"][-1][1][2] for b in outer[:4]]
    assert min(front) > -20 + 1.0


def test_ice_that_is_to_break_stands_until_it_breaks(demo):
    s = scene(demo.root)
    s.crystals(0.2, (0, 0, -20), 30, 12, 1.0, 14, palette="frost", end="shatter")
    s.crystal(0.2, 1.0, (0, 0, -30), 30, palette="frost", end="shatter")
    ice = [q for q in s.layers if q["id"].startswith(("spike", "crystal")) and q["kind"] == "shape" and isinstance(q.get("size"), list) and isinstance(q["size"][0], list)]
    assert len(ice) >= 13 and all(q["size"][-1][1][1] > 0.7 * max(k[1][1] for k in q["size"]) for q in ice)
    assert any(q["kind"] == "fracture" for q in s.layers)
    before = len(s.layers)
    s.crystals(0.2, (0, 0, -20), 30, 12, 1.0, 14, palette="frost")
    assert all(q["size"][-1][1][1] < 1 for q in s.layers[before:] if q["id"].startswith("spike"))


def test_a_first_scene_never_writes_over_finished_work(demo):
    demo("new", "mine", ok=None)
    at = demo.root / "effects" / "mine"
    if not (at / "effect.json").exists():
        at.mkdir(parents=True, exist_ok=True)
        (at / "effect.json").write_text("{}")
    (at / "scene.py").unlink(missing_ok=True)
    assert demo("make", "mine", ok=None)["exit"] != 0 and not (at / "scene.py").exists()


@pytest.mark.parametrize("name", ["water", "blood", "fire", "lightning"])
def test_a_ball_is_held_thrown_and_there_on_the_hit(tmp_path, name):
    s = scene(tmp_path)
    B = (6.0, 5.0, -28.0)
    go = s.element(name).ball(0.2, (-7, 14, 0), B, 2.4, 14, fly=0.6)
    assert abs(go - 1.8) < 0.01
    body = s._ball["body"]
    way = next(l for l in s.layers if l["kind"] == "path" and l["binding"] == body)["keys"]
    at = next(q["offset"] for q in s.bindings if q["id"] == body)
    end = [a + b for a, b in zip(at, way[-1][1])]
    assert math.dist(end, B) < 0.05 and abs(0.2 + way[-1][0] - 2.4) < 0.01, end
    held = [k for k in way if 0.2 + k[0] < go - 0.3]
    assert all(math.dist(k[1], (0, 0, 0)) < 2 for k in held)  # until then it hangs over them
    drop = [l for l in s.layers if l.get("binding") == body and l["kind"] in ("liquid", "card")]
    assert any(l["kind"] == "liquid" for l in drop) == (name in ("water", "blood"))
    assert all(l["offsetSeconds"] + l["durationSeconds"] <= 2.45 for l in drop), "the ball is gone the moment it bursts"


def test_the_name_of_the_tool_is_not_an_element():
    from flame import craft
    names = lambda t: [e["name"] for e in craft.heard(t)["elements"]]
    assert names("yo use flame to make me a crazy water attack") == ["water"]
    assert names("make a guy with flame hands using flame") == ["fire"]
    assert names("use Flame Engine for an ice move") == ["ice"]
    assert names("a sword with flame") == ["fire"]
    q = craft.heard("he throws a giant water ball and it explodes on the guy")
    assert "ball" in {t["block"] for t in q["things"]}
    assert "power.ball(" in craft.starter("wb", "Water Ball", "he throws a giant water ball and it explodes on the guy")
    assert not craft.heard("a football game")["things"]


@pytest.mark.parametrize("name", ["water", "fire", "lightning"])
def test_whoever_is_hit_flies_before_the_burst_and_lands(tmp_path, name):
    s = scene(tmp_path, seconds=4.0)
    s.caster_at = (0, 0, 0)
    s.victim("target", (4, 3, -26), outfit="demon", floats=0)
    s.react("target", [(0, "ready"), (0.6, "both-up")])
    land, place = s.element(name).send_flying("target", 1.0)
    end = s.flying_shot("target", 1.0, lead=0.3)
    assert land == pytest.approx(1.84) and end > land
    assert place[2] < -55 and place[1] < 1  # away from the caster, down on the floor
    high = [s._place_at("target", 1.0 + 0.05 * i) for i in range(16)]
    assert max(p[1] for p in high) > 7
    acts = next(a for a in s.actors if a["binding"] == "target")["acts"]
    assert [round(k[0], 2) for k in acts][:2] == [0, 0.6] and acts[2][0] > 0.99 and acts[2][1] == acts[1][1]  # what they did before stays, until the blow
    shots = [q for q in s.shots if q.t >= 1.0]
    side = [abs(q.eye[2] - s._place_at("target", q.t)[2]) < 8 for q in shots]
    assert side[0]  # the blow itself is seen from the side: only there one sees that it touches them
    for q in shots:  # then the camera comes round to their front, close, and never in them
        p = s._place_at("target", q.t)
        assert 4 < math.dist(q.eye, p) < 22, (q.t, q.eye, p)
    assert shots[-1].eye[2] < s._place_at("target", shots[-1].t)[2]


@pytest.mark.parametrize("name, size", [("water", 20), ("fire", 20), ("lightning", 9), ("blood", 4)])
def test_nobody_moves_before_it_touches_them_and_it_really_touches_them(tmp_path, name, size):
    """The owner, 27 December: "he's getting off the ground before the thing comes to him, and it is a couple of meters away"."""
    s = scene(tmp_path, seconds=5.0)
    s.caster_at = (0, 0, 0)
    s.victim("target", (4, 3, -26), outfit="demon", floats=0)
    s.react("target", [(0, "ready"), (2.0, "guard")])
    power = s.element(name)
    go = power.ball(0.2, (0, 14, -2), (4, 7, -26), 2.5, size, fly=0.7, who="target", bursts=False, press=0.13)
    power.send_flying("target", 2.5, press=0.13)
    assert go == pytest.approx(1.8)
    for t in (1.0, 2.2, 2.45, 2.49):  # both feet where they were, in the pose they waited in
        assert s._place_at("target", t) == pytest.approx((4, 3, -26), abs=1e-3)
    acts = next(a for a in s.actors if a["binding"] == "target")["acts"]
    wait = [k for k in acts if k[0] < 2.5]
    assert wait[-1][0] > 2.49 and wait[-1][1] == wait[-2][1] and acts[len(wait)][0] < 2.54
    at = next(p for t, p in s._ball["way"] if t >= 2.4999)
    gap = math.dist(at, (4, 3.6, -26)) - size * (0.52 if power.wet else 0.56)
    assert -1.2 < gap < 0.6, gap  # its skin is on their chest
    held, gone = s._place_at("target", 2.62), s._place_at("target", 2.75)
    assert math.dist(held, (4, 3, -26)) < 2.8 and math.dist(gone, held) > 5  # a held blow, then torn away


def test_what_winds_up_round_them_never_crosses_their_face(tmp_path):
    s = scene(tmp_path, seconds=4.0)
    s.element("water").charge(0.2, 2.0, "caster")
    paths = [q for q in s.layers if q["kind"] == "path"]
    assert paths
    for q in paths:
        for _, p, *_ in q["keys"]:
            if p[2] < -2.5:  # they look along -z
                assert p[1] < 4.0, p


def test_a_first_scene_shows_the_one_who_is_hit():
    from flame import craft
    for ask in ("anime guy throws a fireball at a demon", "make a huge explosion attack", "blood magic attack on a knight"):
        text = craft.starter("one", "One", ask)
        assert "send_flying(" in text and "flying_shot(" in text, ask
        compile(text, ask, "exec")


def test_light_gives_back_a_lamp_and_a_film_may_grow_by_keys(tmp_path):
    s = scene(tmp_path)
    s.smoke(0.2, 1.0, (0, 0, -10), "burst", 10, lamps=[s.light(0.2, 1.0, (0, 5, -10))])
    s.film(0.2, 1.0, (0, 5, -10), s.flipbook("sun-ball", 256, 4, 1.0, ["#000000", "#FF8800", "#FFFFFF"]), [(0, 2, "back-out"), (0.4, (9, 6)), (1.0, 3)])
    assert s.layers[-1]["size"] == [[0, [2.0, 2.0], "back-out"], [0.4, [9.0, 6.0]], [1.0, [3.0, 3.0]]]


@pytest.mark.parametrize("asked", [{"elements": {"red": "lightning"}, "colors": {"hit": "#FF1838"}}, {"elements": {"red": ("lightning", "#FF1838")}}])
def test_a_big_blow_of_recoloured_lightning_has_no_other_colour(demo, asked):
    """The colour somebody asks for reaches everything a blow does, also the burst behind a really hard one."""
    import re
    from flame import impacts
    blow = {"kind": "hit", "who": "red", "t": 0.4, "at": [0, 4, -8], "way": [1.0, 0.0, 0.0], "power": 1.8, "blow": "punch", "burning": 1.0, "body": [[0, 3, -8], [0, 5, -8]]}
    s = impacts.scene("struck", [blow], 1.6, root=demo.root, **asked)
    s.save()
    e = Project.find(demo.root).load("struck")
    assert not [d for d in validate(e, Project.find(demo.root)) if d.severity == "error"]
    said = "".join(p.read_text() for p in (demo.root / "effects" / "struck").rglob("*.json"))
    blue = {c for c in re.findall(r"#[0-9A-Fa-f]{6}", said) if int(c[5:], 16) > int(c[1:3], 16) + 60}
    assert blue <= {"#3A52C8", "#3C62FF"}  # the light of the empty stage


def test_a_crater_is_as_big_as_it_is_told(demo):
    s = scene(demo.root)
    s.crater(0.3, (0, 0, -20), 6)
    s.crater(1.0, (0, 0, -20), 24)
    tall = [max(k[1][1] for k in q["size"]) for q in s.layers if q["id"].startswith("tooth")]
    cracks = [max(k[1][0] for k in q["size"]) for q in s.layers if q["id"].startswith("crater-cracks")]
    assert max(tall[:14]) < 6 * 0.65 and max(tall[14:]) > 8
    assert cracks[0] < 6 * 1.5


def rush(**more):
    s = kit.Scene("rush", "Rush", 5.0, palette="void", world="night-arena", caster=(-9, 0, -4), **more)
    s.victim("rival", (4, 3, -26), outfit="fighter", floats=0)
    return s, s.element("lightning")


def test_a_flurry_starts_behind_them_and_they_reel_another_way_each_cut():
    s, p = rush()
    cuts = p.flurry("rival", (0.9, 1.15, 1.3, 1.4))
    assert list(cuts) == [0.9, 1.15, 1.3, 1.4]
    me, they = np.array(s._place_at("caster", 0.85)), np.array((4, -26))
    came = they - np.array((-9, -4))
    away = me[[0, 2]] - they
    assert came @ away / np.linalg.norm(came) / np.linalg.norm(away) > 0.9 and 3 < np.linalg.norm(away) < 8  # at their back, in reach
    sides = [s._place_at("caster", t + 0.01) for t in cuts]
    assert all(math.dist(a, b) > 3 for a, b in zip(sides, sides[1:]))
    poses = [next(k[1] for k in reversed(s._stand_in("rival")["acts"]) if k[0] <= t + 0.05) for t in cuts]
    assert all(a != b for a, b in zip(poses, poses[1:]))


def test_kicked_up_and_smashed_down_ends_in_a_hole_with_them_in_it():
    s, p = rush()
    home = s._place_at("rival", 0.5)
    p.launch("rival", 1.0, high=20, seconds=0.3)
    assert math.dist(s._place_at("rival", 1.0), home) < 0.1 and s._place_at("rival", 1.45)[1] > home[1] + 17  # nobody moves before it touches
    land, where = p.smash("rival", 1.7)
    assert 1.8 < land < 2.1 and math.hypot(where[0] - 4, where[2] + 26) < 3
    assert s._place_at("rival", land)[1] < 2 and s._place_at("rival", 4.0)[1] < -2
    assert not [l for l in s.layers if l["id"].startswith("scar")]  # no flat cracks over the open hole


def test_a_flash_step_moves_the_body_in_the_preview(demo):
    s, p = rush(root=demo.root)
    (demo.root / "effects/rush").mkdir(parents=True)
    there = p.blink("caster", 0.5, (8, 0, -30), 0.08)
    assert 0.55 < there < 0.7 and math.dist(s._place_at("caster", there), (8, 0, -30)) < 0.1 and math.dist(s._place_at("caster", 0.45), (-9, 0, -4)) < 0.1
    s.shot(0, (0, 5, 14), (0, 5, -14), 60)
    s.save()
    pr = Project.find(demo.root)
    assert not [d for d in validate(pr.load("rush"), pr) if d.severity == "error"]


def test_an_aura_may_be_shorter_than_its_fades():
    s, _ = rush()
    s.aura(0.0, 0.3, "caster", 7)
    for l in s.layers:
        for c in [v for v in l.values() if isinstance(v, list) and v and isinstance(v[0], list)]:
            ts = [k[0] for k in c if isinstance(k[0], (int, float))]
            assert ts == sorted(ts)
