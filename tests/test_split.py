"""Somebody cut in two, wounds that stay, and bodies that do nothing no body can do."""
import numpy as np
import pytest

from flame.motion import R15, SIZES
from flame_motion import Fight
from flame_motion import split


def _duel(blood=True):
    f = Fight("two-halves", on=24, stage="dusk")
    f.blood = blood
    a, b = f.fighter("red", weapon="katana"), f.fighter("blue", weapon="katana")
    f.finish(a, b)
    return f, a, b


def _low(P, joints):
    return min(float(P[j].p[1] - np.abs(P[j].r[1]) @ (np.array(SIZES[j]) / 2)) for j in joints)


def test_a_blade_that_goes_right_through_leaves_two_halves_on_the_floor():
    f, a, b = _duel()
    s = f.shots[-1]
    s.solve()
    B = s.acts["blue"]
    whole, last = s.frames(B, s.drawing(0.9)), s.frames(B, len(s.ts) - 1)
    apart = lambda P: float(np.linalg.norm(P["Waist"].at((0, -split.SEAM, 0)) - P["Root"].at((0, SIZES["Root"][1] / 2, 0))))
    assert apart(whole) < 0.02 and apart(last) > 1.0
    legs = [j for j in R15 if j not in split.UPPER]
    for part in (split.UPPER, legs):  # each half lies, neither hangs in the air nor under the ground
        assert -0.05 < _low(last, part) < 0.35
        assert max(last[j].p[1] for j in part if j in ("Root", "Waist", "Neck")) < 2.4  # a block body lies on its arm
    names = [q["id"] for q in s.things]
    assert "blue-seam" in names and names.count("blue-cut-face") == 2 and any(n.startswith("blue-gash") for n in names)
    from flame_motion.moments import moments
    assert any(m["kind"] == "split" and m.get("blood") for m in moments(s))


def test_without_blood_nobody_comes_apart():
    f, a, b = _duel(blood=False)
    s = f.shots[-1]
    s.solve()
    assert not s.acts["blue"].whole and not any("gash" in q["id"] or "seam" in q["id"] for q in s.things)


def test_the_picture_of_two_halves_has_every_triangle_once():
    f, a, b = _duel()
    s = f.shots[-1]
    s.solve()
    from flame_motion.look import dressed
    B, i = s.acts["blue"], len(s.ts) - 1
    P, Q = B.whole[i]
    count = lambda rows: sum(len(m[2]) for _, m, *_ in rows if not isinstance(m, str))
    assert count(dressed(P, b.look)) == count(split.shapes(dressed(P, b.look), P, Q))


@pytest.mark.parametrize("angle", range(-180, 181, 30))
def test_no_arm_with_a_sword_goes_where_no_arm_goes(angle):
    """Wherever the blade is asked to be, the shoulder and the wrist stay human."""
    f = Fight("arms", on=24)
    s = f.shot(0.5, "one")
    s.clear = s.solid = False  # what is asked for, before the blade is led round the body
    A = s.put(f.fighter("red", weapon="katana"))
    A.keys([(0.0, "stop", {"w_hold": 1, "w_plane": 10, "w_angle": angle, "w_lag": 30, "w_reach": 1.3, "w_high": -0.4})], back=None, start=0.0)
    s.solve()
    P = s.frames(A, 3)
    down = P["Waist"].r.T @ -P["RightShoulder"].r[:, 1]
    assert np.degrees(np.arcsin(np.clip(down[2], -1, 1))) < 68
    m = P["RightElbow"].r.T @ P["RightWrist"].r
    assert np.degrees(np.arccos(np.clip((np.trace(m) - 1) / 2, -1, 1))) < 74


def test_nobody_flickers():
    """A drawing that jumps out of a movement and back again is led onto the way."""
    f = Fight("still", on=24)
    s = f.shot(0.8, "one")
    A = s.put(f.fighter("red"))
    s.solve()
    from flame.xform import CF, euler_yxz
    from flame_motion import stage
    q = A.rows[8]["LeftShoulder"]
    A.rows[8] = {**A.rows[8], "LeftShoulder": CF(q.p, q.r @ euler_yxz((40, 0, 0)))}
    stage.calm(s)
    off = A.rows[7]["LeftShoulder"].r.T @ A.rows[8]["LeftShoulder"].r
    assert np.degrees(np.arccos(np.clip((np.trace(off) - 1) / 2, -1, 1))) < 8


def test_out_of_a_deep_bow_the_blade_does_not_whip_round():
    """A body that is only bent low was taken for one that lies on the floor: it came up over one knee, with the arms in front."""
    f = Fight("bow")
    a = f.fighter("a", weapon="katana")
    behind = {"w_hold": 1, "w_plane": 90, "w_angle": -66, "w_lag": -72, "w_reach": 0.95, "w_high": -0.7, "w_side": 0.85}
    s = f.shot(0.6, "bent low")
    A = s.put(a, (0, 0), 0)
    A.keys([(0.0, "stop", {"y": -1.3, "lean": 36, "bend": 34, **behind})], back=None, start=0.0)
    s2 = f.shot(0.8, "up and away")
    A = s2.put(a)
    A.keys([(0.0, "stop", {"y": -0.2, "lean": 6, **behind})], back=None, start=0.0)
    f.solve()
    for i in range(6):
        P, R = s2.frames(A, i), A.roots[i].r
        assert (R.T @ (P["RightWrist"].p - P["Waist"].p))[2] > -0.6, i  # never out in front


def test_a_broken_door_holds_nobody_back():
    from flame_motion.solid import walls
    f = Fight("door")
    f.place("train")
    s = f.shot(1.0, "in")
    s.put(f.fighter("a"), (0, 0), 0)
    s.solve()
    whole = len(walls(s)[0])
    s.breach(0.3)
    assert len(walls(s)[0]) == whole - 1


def test_the_fire_leaves_nobody_behind():
    f = Fight("gone", on=24)
    a, b = f.fighter("red"), f.fighter("blue")
    s = f.shot(2.0, "ashes")
    A, B = s.put(a, (0, 0), 0), s.put(b, (0, 7), 180)
    B.ashes(0.4, seconds=1.0)
    f.solve()
    from flame_motion.look import scene_shapes
    whole = lambda t: [q for q in scene_shapes(s, s.drawing(t), t)]
    size = lambda rows: sum(float(np.linalg.norm(np.cross(m[0][m[2]][:, 1] - m[0][m[2]][:, 0], m[0][m[2]][:, 2] - m[0][m[2]][:, 0]), axis=1).sum()) for _, m, *_ in rows if not isinstance(m, str))
    before, black, half, after = (size(whole(t)) for t in (0.3, 0.6, 1.1, 1.5))
    assert abs(black - before) < 0.02 * before and 0.55 * before < half < 0.97 * before and after < 0.55 * before
    from flame_motion.moments import moments
    m = next(m for m in moments(s) if m["kind"] == "ashes")
    assert m["over"] == 0.6 and len(m["body"]) >= 14


def test_a_seat_on_somebody_does_not_press_them_through_the_floor():
    f = Fight("astride", on=24)
    a, b = f.fighter("red", weapon="knife"), f.fighter("blue")
    f.pounce(a, b)
    s = next(s for s in f.shots if s.name == "beside the face")
    s.solve()
    B = s.acts["blue"]
    assert min(_low(s.frames(B, i), ("Neck", "Waist", "Root")) for i in range(len(s.ts))) > -0.3
