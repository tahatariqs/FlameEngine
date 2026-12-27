"""Somebody becomes coins, gems, bricks or the buyer's own model: the pieces, the statue, the burst, the first scene, and the check that no longer says yes when it is missing."""
import numpy as np
import pytest

from flame import craft, kit, turned
from flame.core import FlameError
from flame.project import Project, validate
from flame.sculpt import Model


@pytest.fixture
def scene(tmp_path):
    (tmp_path / "flame.json").write_text('{"flameProject": 1}')

    def make(**k):
        s = kit.Scene("t", "T", 5, palette="solar", world="day-field", root=tmp_path, caster=(-1, 0, -13), **k)
        s.shot(0, (0, 4, 2), (0, 4, -18), 60)
        s.victim("target", (0, 3, -18), outfit="street", floats=0)
        return s
    return make


def sound(s):
    s.save()
    p = Project.find(s.root)
    bad = [q for q in validate(p.load("t"), p) if q.severity == "error"]
    assert not bad, bad


@pytest.mark.parametrize("what", [*turned.STUFF, "coins", "gold bars", "diamonds"])
def test_every_kind_makes_a_whole_person(what, scene):
    s = scene()
    done = s.turns_into("target", what, 1.0, 0.8)
    s.bursts("target", 2.4, until=4)
    a = s._stand_in("target")
    assert done == pytest.approx(1.8) and a["visible"][1] == pytest.approx(1.83)  # they are there until the last limb is
    limbs = [l for l in s.layers if l["id"].startswith("target-statue-") and l["kind"] == "shape"]
    assert len(limbs) == 11, [l["id"] for l in limbs]
    assert max(l["offsetSeconds"] for l in limbs) == next(l["offsetSeconds"] for l in limbs if "neck" in l["id"])  # the face goes last
    assert all(l["offsetSeconds"] + l["durationSeconds"] == pytest.approx(2.42, abs=0.01) for l in limbs)
    sound(s)


def test_the_buyers_own_model_and_a_model_of_ones_own(scene):
    s = scene()
    s.turns_into("target", Model().part("duck", "#FFDD22").box((2, 1, 4)).part("beak", "#FF7700").box((1, 1, 1), (0, 1, -2)), 1.0)
    s.throws(Model().box((1, 1, 1)), 2, (0, 3, -18), 100)
    assert sum(l["count"] for l in s.layers if l["id"].startswith("thrown")) == 100
    sound(s)
    with pytest.raises(FlameError, match="wombats"):
        s.turns_into("target", "wombats", 1.0)


def test_one_piece_is_one_part_with_its_colours_in_a_picture(scene):
    from flame.glb import load
    s = scene()
    arts = s.small("coins")
    look = s.small_look("coins")
    files = {a["id"]: a for a in s.assets.values()}
    assert len(arts) >= 2 and files[look["skin"]]["recipe"] == "supplied-image"
    for a in arts:
        assert len(load(s.root / files[a]["source"])["parts"]) == 1


def test_a_kill_in_one_blink(scene):
    s = scene()
    s.bursts("target", 1.0, "coins", count=60)
    assert s._stand_in("target")["visible"][1] < 1.05 and sum(l.get("count", 0) for l in s.layers if l["id"].startswith(("spill", "fling"))) < 90
    sound(s)


def test_coins_stay_coins_in_a_game_of_blocks(scene):
    s = scene()
    s.style("voxel")
    s.throws("coins", 1, (0, 3, -18), 10)
    s.debris(1, (0, 0, -18), 10)
    by = {l["id"]: l for l in s.data()["layers"]}
    assert by["thrown"].get("asset") and by["debris"].get("shape") == "Block"


WORDS = [("they get turned into coins and it looks insane", "coin"), ("turn him to gold", "coin"), ("they explode into gold bars", "bar"), ("he becomes a pile of bricks", "brick"), ("make people pop into candy", "candy"), ("burst into diamonds", "gem"),
         ("turn the enemy into a bunch of hearts", "heart"), ("shatters into a thousand gold coins", "coin"), ("turns into a dragon", None), ("coins rain from the sky", None), ("a golden dragon attack", None), ("melts into a puddle", None)]


@pytest.mark.parametrize("words, kind", WORDS)
def test_what_they_turn_into_is_heard(words, kind):
    assert (turned.stuff_in(words) or (None,))[0] == kind


@pytest.mark.parametrize("ask", ["yo can u use flame to make me a crazy kill effect for my game, like u kill someone with ur sword and they get turned into coins and it looks insane", "when i punch someone they explode into bricks", "a kill effect where he touches them and they turn into diamonds"])
def test_the_first_scene_does_it(ask, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "flame.json").write_text('{"flameProject": 1, "game": {"style": "voxel"}}')
    text = craft.starter("t", "T", ask)
    assert "s.turns_into(" in text and "s.bursts(" in text and "s.giant(" in text and ("s.sword(" in text) == ("sword" in ask)
    assert craft.named(ask, text) == []
    exec(compile(text, "scene", "exec"), {})
    p = Project.find(tmp_path)
    bad = [q for q in validate(p.load("t"), p) if q.severity == "error"]
    assert not bad, bad


def test_the_check_misses_the_coins():
    ask = "a kill effect with lots of coins"
    assert [w for w, _ in craft.named(ask, 's.explosion(hit, C)\ns.sever("target", hit)')] == ["coins"]
    assert not craft.named(ask, 's.throws("coins", hit, C)')


def test_what_act_does_after_a_hitstop_stays_on_its_time(scene):
    s = scene()
    s.act([(0, "ready"), (1, "slash"), (2, "backhand"), (3, "slash-back"), (4, "ready")])
    s.hitstop(1, 0.1)
    s.hitstop(3, 0.1)
    d = s.data()
    hold = next(l for l in d["layers"] if l["kind"] == "pose")["hold"]
    assert len(hold) == 2
    at = {k["label"]: k["t"] for k in s._clip["keys"]}
    seen = lambda t: t + sum(h for w, h in hold if w < t)
    assert seen(at["backhand"]) == pytest.approx(2, abs=0.02) and s._clip["durationSeconds"] <= s.seconds - 0.2


def test_ground_that_rears_up_leaves_the_lens_free(scene):
    s = scene()
    s.upheaval(1, (0, 0, -18), 60, spare=0)
    s.crater(1, (0, 0, -8), 22)
    eye = np.array((0, 2))
    for l in s.data()["layers"]:
        if l["kind"] == "shape" and l["id"].startswith("upheaval"):
            assert max(k[1][0] for k in l["size"]) / 2 < 20
        if l["id"].startswith("tooth"):
            o = np.array(l["offset"])[[0, 2]]
            assert np.linalg.norm(o - eye) > 3


def test_a_square_pixel_is_there_or_it_is_not():
    from PIL import Image

    from flame import game
    a = np.zeros((128, 128, 4), np.uint8)
    a[..., :3], a[..., 3] = 200, np.linspace(0, 255, 128).astype(np.uint8)
    out = np.asarray(game.finish(Image.fromarray(a, "RGBA"), {"pixels": 16}))
    assert set(np.unique(out[..., 3])) == {0, 255}


def test_a_card_without_a_picture_can_be_drawn():
    from flame.raster import Canvas
    from flame.xform import CF
    c = Canvas(64, 36, CF((0, 0, 10)), 60)
    c.quad(np.array([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], float), None, None, (1, 1, 1), 1.0, 0.0)
