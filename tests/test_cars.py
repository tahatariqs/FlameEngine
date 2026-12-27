"""Cars that drive on springs, what tells a new agent what fits, and cuts nobody jumps across."""
import math

import numpy as np
import pytest

from flame.core import FlameError
from flame_motion import Fight, ask, cars, cuts, hints


def _scene(seconds=2.0, at=(0, 0), **k):
    f = Fight("cars", on=24)
    c = f.car("red", at=at)
    s = f.shot(seconds, "one", on=0)
    s.drive(c, [(0.0, (0, 0)), (0.9, (0, 30)), (1.6, (10, 84))], **k)
    return f, c, s


def _keys(s, id):
    return next(q for q in s.things if q["id"] == id)["keys"]


def test_a_wheel_rolls_as_far_as_the_car_goes():
    f, c, s = _scene()
    K = _keys(s, "red-back-left")
    a, b = next(k for k in K if k[0] > 1.2), K[-1]  # while it pulls hard the wheels may spin
    far = sum(math.dist(p[1], q[1]) for p, q in zip(K, K[1:]) if p[0] >= a[0])
    assert far > 20 and -(b[2][0] - a[2][0]) * math.pi / 180 * c.radius == pytest.approx(far, rel=0.12)


def test_it_leans_out_of_the_corner_and_squats_when_it_pulls():
    f, c, s = _scene()
    K = _keys(s, "red-body")
    assert max(k[2][0] for k in K if k[0] < 0.6) > 0.6  # the nose comes up
    right = [k[2][2] for k in K if 1.0 < k[0] < 1.6]
    assert max(map(abs, right)) > 1.0


def test_the_next_shot_goes_on_where_and_how_the_last_one_ended():
    f, c, s = _scene()
    z = f.shot(1.0, "two", on=0)
    p = c.place
    z.drive(c, [(0.0, p), (1.0, (p[0], p[1] + 90))])
    for id in ("red-body", "red-front-left", "red-back-right"):
        a, b = _keys(s, id)[-1], _keys(z, id)[0]
        assert math.dist(a[1], b[1]) < 0.35, id
        assert abs((a[2][1] - b[2][1] + 180) % 360 - 180) < 6 and abs(a[2][2] - b[2][2]) < 1.2, id


def test_a_drift_leaves_smoke_and_rubber_that_stays():
    f, c, s = _scene(drift=1.0)
    from flame_motion.moments import moments
    s.solve()
    kinds = {m["kind"] for m in moments(s)}
    assert {"engine", "skid"} <= kinds
    z = f.shot(1.0, "after", on=0)
    z.solve()
    assert any("rubber" in q["id"] for q in s.things) and any("rubber" in q["id"] for q in z.things)


def test_a_crash_bends_it_for_good_and_shoves_the_other_one():
    f = Fight("crash", on=24)
    c, o = f.car("red", at=(0, 0)), f.car("van", kind="van", at=(0, 74), yaw=80)
    s = f.shot(2.0, "one", on=0)
    s.drive(c, [(0.0, (0, 0)), (1.0, (0, 62))], crash=1.0)
    ids = [q["id"] for q in s.things]
    assert "red-body" in ids and "red-body-bent" in ids and "van-body-bent" in ids and any("-bit-" in i for i in ids)
    assert _keys(s, "red-body")[-1][0] == pytest.approx(_keys(s, "red-body-bent")[0][0], abs=0.05)
    assert o.place[1] > 76 and c.bent and c.place[1] < 62
    f.shot(1.0, "two", on=0)
    cars.park(f.shots[-1])
    assert any(q["id"] == "red-body-bent" for q in f.shots[-1].things)


def test_a_jump_leaves_the_road_and_comes_back_to_it():
    f, c, s = _scene(jump=(0.9, 1.5))
    up = [k[1][1] for k in _keys(s, "red-body") if 1.0 < k[0] < 1.4]
    assert max(up) > 2.5 and abs(_keys(s, "red-body")[-1][1][1]) < 0.9


def test_a_way_that_makes_no_sense_says_so():
    f = Fight("bad", on=24)
    c, s = f.car("red"), f.shot(1.0, "one")
    with pytest.raises(FlameError):
        s.drive(c, [(0.0, (0, 0))])
    with pytest.raises(FlameError):
        s.drive(c, [(0.5, (0, 0)), (0.2, (0, 9))])


@pytest.mark.parametrize("words,what", [("make a car animation", "drive"), ("police chase with a crash", "drive"), ("red truck jumping a ramp", "drive"), ("fire battlegrounds move", "ability"), ("cool katana ultimate", "ability"),
                                        ("a guy fights another in front of a car", "fight"), ("walk cycle", "move"), ("punch animation", "move"), ("teleport kick combo with shadow", "ability"), ("make some cool animations", "ability"),
                                        ("cool walk animation", "move"), ("fire slash", "ability"), ("cool idle for a knight", "move")])
def test_the_words_find_the_right_kind_of_scene(words, what):
    got = "fight" if ask.is_fight(words) else "drive" if ask.is_drive(words) else "ability" if ask.is_ability(words) else "move"
    assert got == what


@pytest.mark.parametrize("words", ["insane police chase with a crash and jump", "simple car animation", "blue van race at noon", "truck drifting"])
def test_a_drive_from_a_sentence_can_be_filmed(words, tmp_path):
    from flame_motion import fight
    p = tmp_path / "move.py"
    p.write_text(ask.drive_draft("x", None, words), encoding="utf-8")
    f = fight.load(p)
    assert f.shots and f.cars
    assert not [n for n in cuts.notes(f) if n[1] == "cut-jump"], cuts.notes(f)
    for s in f.shots:  # the camera is never inside a car
        for t in np.arange(0.05, s.seconds, 0.2):
            eye = f.camera(s, float(t))[0].p
            for q in s.things:
                if q.get("car") and "-body" in q["id"] and q["keys"][0][0] <= t <= q["keys"][-1][0]:
                    b = cars.frame_of(q["keys"], float(t))
                    p_ = b.inverse().at(eye)
                    assert not (abs(p_[0]) < 3.6 and abs(p_[2]) < 8.4 and -0.5 < p_[1] < 5), (s.name, t)


def test_a_new_agent_is_told_what_fits_and_not_what_it_has_already():
    script = 'from flame_motion import Fight\nf = Fight("x", about="slice him in half")\na = f.fighter("a", weapon="katana")\n'
    said = "\n".join(hints.fitting(script, "slice him in half with fire"))
    assert "split" in said and "element=" in said
    assert "act.split" not in "\n".join(hints.fitting(script + "B.split(1.0, by=A)\n", "slice him in half"))
    assert "Fight" in "\n".join(hints.fitting('from flame_motion import Move\nm = Move("x")\n', "two samurai fight"))
    assert hints.fitting('from flame_motion import Move\nm = Move("x")\nm.idle()\n', "idle loop") == []


def test_somebody_who_is_elsewhere_after_a_cut_is_seen_getting_there():
    f = Fight("links", on=24)
    a, b = f.fighter("a"), f.fighter("b")
    s = f.shot(1.0, "one")
    s.put(a, (0, 0), 0), s.put(b, (0, 6), 180)
    s = f.shot(1.0, "two")
    s.put(a, (7, 2), -90), s.put(b, (0, 6), 180)
    cuts.join(f)
    assert [bool(q.link) for q in f.shots] == [False, True, False]
    m = f.shots[1]
    m.solve(), f.shots[0].solve(), f.shots[2].solve()
    A, i = m.acts["a"], len(m.ts) - 1
    first, last = m.frames(A, 0)["Root"].p, m.frames(A, i)["Root"].p
    assert np.linalg.norm(first - f.shots[0].frames(f.shots[0].acts["a"], len(f.shots[0].ts) - 1)["Root"].p) < 0.6
    assert np.linalg.norm(last - f.shots[2].frames(f.shots[2].acts["a"], 0)["Root"].p) < 0.9


@pytest.mark.parametrize("more", [{"fresh": True}, {"plain": True}])
def test_a_cut_that_is_meant_stays_a_cut(more):
    f = Fight("cut", on=24)
    a = f.fighter("a")
    f.shot(1.0, "one").put(a, (0, 0), 0)
    f.shot(1.0, "two", **more).put(a, (7, 2), 0)
    cuts.join(f)
    assert len(f.shots) == 2


def test_a_burnout_stands_smokes_and_shoots_off():
    f = Fight("burn", on=24)
    f.place("street")
    red = f.car("red", at=(-4, -60))
    s = f.shot(2.8, "smoke", on=0)
    s.drive(red, [(2.3, (-4, -60)), (2.8, (-4, -46))], burnout=(0.2, 2.3))
    body = next(q for q in s.things if q["id"].startswith("red-body"))
    at = np.array([[k[0], k[1][0], k[1][2], k[2][1]] for k in body["keys"]])
    stands = at[(at[:, 0] > 0.3) & (at[:, 0] < 2.2)]
    assert np.ptp(stands[:, 2]) < 4 and np.ptp(stands[:, 3]) > 6 and at[-1, 2] > -48  # nearly in place, the tail swings, and off it goes
    smoke = [m for m in s.hits if m["id"].startswith("skid")]
    assert len(smoke) == 2 and all(m["spin"] and m["until"] - m["t"] > 2 for m in smoke)
    s = f.shot(1.5, "stop", on=0)
    s.drive(red, [(0, (-4, -46)), (1.4, (-4, 0))], stop=True)
    s = f.shot(3.4, "donuts", on=0)
    s.drive(red, [], donut=(0.15, 3.0, -2))
    assert red.speed == 0 and abs(red.yaw) < 40
    s = f.shot(1.0, "on", on=0)
    s.drive(red, [(0, red.place), (1, (-4, 60))])
    s = f.shot(2.0, "no", on=0)
    with pytest.raises(FlameError, match="still rolling"):
        s.drive(red, [], burnout=(0.2, 1.8))


@pytest.mark.parametrize("ask, wants", [("red car does a crazy burnout with tons of tire smoke", ["burnout="]), ("police chase with donuts", ["donut="]), ("drift car does donuts and a burnout then crashes", ["donut=", "burnout=", "crash="])])
def test_the_words_for_smoking_tyres_are_heard(ask, wants):
    from flame_motion import ask as words
    assert words.is_drive(ask)
    script = words.drive_draft("x", None, ask).replace("f.save()", "")
    assert all(w in script for w in wants)
    exec(script, {})
