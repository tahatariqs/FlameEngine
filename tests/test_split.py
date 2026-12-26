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
