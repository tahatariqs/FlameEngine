"""What a fresh agent ran into on its first fight: every point of the blind buyer tests has its check here."""
import pytest
from conftest import need

from flame.core import FlameError
from flame_motion import Fight, beats, camera, game, room


@pytest.mark.parametrize("word, says", [("Fight", "f.place("), ("Shot", "s.slow("), ("Act", "a.travel("), ("camera", "s.film("), ("light", "s.light("), ("Shot.slow", "rate"), ("s.film", "face"), ("hang", "strung")])
def test_the_help_knows_what_a_fight_can_do(word, says, demo):
    r = demo("motion", "blocks", word)
    assert says in "\n".join(r["help"])


def test_a_word_nobody_knows_gets_a_near_one(demo):
    r = demo("motion", "blocks", "camra", ok=False)
    assert "camera" in str(r)


def test_the_forest_is_a_place_of_the_night():
    f = Fight("night")
    f.place("forest")
    assert f.stage == "moon"
    g = Fight("day", stage="day")
    g.place("forest")
    assert g.stage == "day"


def test_threads_can_be_taken_down():
    f = Fight("threads", on=12)
    a = f.fighter("a")
    f.hang((-6, 3, 4), (6, 3, 4))
    s = f.shot(0.8, "into it")
    A = s.put(a, (0, 0), 0)
    A.travel(0.0, (0, 9), 0.7, "run")
    f.shot(0.4, "torn").put(a)
    f.strung.clear()
    f.hang((-6, 5, 20), (6, 5, 20))
    f.shot(0.4, "another one").put(a)
    f.solve()
    assert s.lines[0]["cut"] is not None and len(f.shots[1].lines) == 2 and len(f.shots[2].lines) == 1


def test_a_camera_inside_a_rock_is_told_and_a_tagged_one_goes():
    for tag in (None, "rock"):
        f = Fight("rock")
        f.ball((3, 1, -6), (4, 4, 4), "#6F7478", made="stone", **({"tag": tag} if tag else {}))
        s = f.shot(0.4, "one")
        s.put(f.fighter("a"), (0, 0), 0)
        s.cam((0, (3, 1.5, -6), (0, 3, 0), 45))
        s.tune(0, 0)
        s.solve()
        assert bool(camera.buried(s)) == (tag is None)
        assert ("rock" in s.away(0)) == (tag is not None)


def test_small_remarks_about_finished_pieces_stay_out_of_the_way():
    f = Fight("small")
    s = f.shot(0.5, "own")
    s.put(f.fighter("a"), (0, 0), 0)
    p = {"problems": [], "short": [("a", "right-hand", 0.2, 0.5)], "through": [("a Neck", "a RightWrist", 0.3, 0.2), ("a Neck", "a weapon", 0.9, 0.2)], "outside": [], "blind": [], "buried": []}
    assert len(game.check(f, [p])) == 3
    s.piece = "finish"
    codes = [d.code for d in game.check(f, [p])]
    assert codes == ["goes-through", "small-things"]


def test_shots_know_the_piece_they_come_from():
    f = Fight("pieces")
    a, b = f.fighter("a"), f.fighter("b")
    f.place("dojo")
    f.standoff(a, b)
    f.shot(0.5, "own")
    assert [s.piece for s in f.shots][-1] is None and f.shots[0].piece == "standoff"
    assert beats.signature("standoff").startswith("f.standoff(a, b")


@need("lune")
def test_many_pictures_come_on_sheets_that_can_be_read(tmp_path):
    from PIL import Image
    p = tmp_path / "move.py"
    p.write_text('from flame_motion import Fight\nf = Fight("sheets", stage="day")\ns = f.shot(1.0, "one")\ns.put(f.fighter("a"), (0, 0), 0)\ns.film(0, "full")\nf.save()\n')
    ps = room.boards(p, tmp_path / "x.jpg", [(0, [i / 24 for i in range(23)])], 160, 90)
    assert [q.name for q in ps] == ["x-1.jpg", "x-2.jpg"] and all(Image.open(q).height <= 450 for q in ps)
    assert [q.name for q in room.boards(p, tmp_path / "x.jpg", [(0, [0.1])], 160, 90)] == ["x.jpg"] and not (tmp_path / "x-1.jpg").exists()


def test_the_sound_goes_along_when_the_film_gets_longer(tmp_path):
    from flame_motion.work import Studio
    film, f = tmp_path / "boss.mp4", tmp_path / "sound.py"
    f.write_text("from flame_audio import Sound\n\ns = Sound('boss', 12.5, clip='x.mp4', space=\"forest\")\ns.wind(0, speed=0.8)\n")
    (tmp_path / "boss.moments.json").write_text('{"seconds": 15.25, "moments": []}')
    told = []
    Studio(tmp_path)._as_long(f, "boss", film, told.append)
    assert "Sound('boss', 15.25, clip" in f.read_text() and "speed=0.8" in f.read_text() and told


def test_a_moment_of_ones_own_has_a_weight():
    pytest.importorskip("flame_audio")
    from flame_audio import Sound
    s = Sound("own", 3.0)
    s.fight([{"kind": "meteor", "t": 1.0, "power": 1.6}])
    assert any("own-meteor" in str(x) for x in vars(s).values())
    with pytest.raises(FlameError):
        s.fight("nowhere.json")


def test_what_leaves_a_hand_starts_in_the_hand_and_stays_on_the_floor():
    import numpy as np
    from flame.xform import euler_yxz
    from flame_motion import look
    from flame_motion.fight import blade
    f = Fight("drop", on=24)
    a = f.fighter("a", weapon="knife")
    s = f.shot(2.0, "it falls")
    A = s.put(a, (0, 0), 0)
    A.drop(0.5)
    s.thing("rod", [(1.0, (5, 5, 5), (0, 0, 0)), (1.3, (3, 0.2, 5), (0, 40, 0))], weapon="rod", stays=True, out_of=A)
    s.solve()
    rod, knife = next(q for q in s.things if q["id"] == "rod"), next(q for q in s.things if q["id"] == "knife-dropped")
    grip = blade(A, s.frames(A, s.drawing(1.0))).p
    assert np.allclose(rod["keys"][0][1], (grip[0], grip[1], -grip[2]), atol=1e-6)
    assert not list(look.thing_shapes(rod, 0.9)) and list(look.thing_shapes(rod, 1.9))  # never two of it: it is not there before it is let go
    ends = [m + k * z[2] / 2 for z, m, _ in look.WEAPONS["knife"][0] for k in (-1, 1)]
    for _, p, e in knife["keys"]:
        assert min(p[1] - euler_yxz(e)[1, 2] * x for x in ends) > 0.0
    assert abs(euler_yxz(knife["keys"][-1][2])[1, 2]) < 0.2 and list(look.thing_shapes(knife, 1.99))


def test_no_thread_runs_through_the_lens():
    from flame_motion.moments import moments
    f = Fight("lens", on=12)
    a = f.fighter("a")
    s = f.shot(1.0, "threads")
    s.put(a, (0, 0), 0)
    s.cam((0, (8, 3, 0), (0, 3, 0), 45))
    s.line((7, 2.5, -6), (7, 3.5, 6), tears=False)
    s.line((-4, 3, -6), (-4, 3, 6), tears=False)
    f.solve()
    assert len([m for m in moments(s) if m["kind"] == "thread"]) == 1


def test_a_beam_without_flame_fx_has_a_shape():
    from flame_motion import look
    f = Fight("beams")
    f.place("rooftop")
    assert look.set_mesh(f, pieces=True) is not None
