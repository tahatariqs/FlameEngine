"""Somebody cut in two, wounds that stay, and bodies that do nothing no body can do."""
import json
import subprocess

import numpy as np
import pytest
from conftest import ROOT, Flame, need

from flame import tools
from flame.motion import PART, SIZES
from flame_motion import Fight, split


def _duel(blood=True):
    f = Fight("two-halves", on=24, stage="dusk")
    f.blood = blood
    a, b = f.fighter("red", weapon="katana"), f.fighter("blue", weapon="katana")
    f.finish(a, b)
    return f, a, b


def _low(P, joints):
    return min(float(P[j].p[1] - np.abs(P[j].r[1]) @ (np.array(SIZES[j]) / 2)) for j in joints)


def _drawn(s, i, legs=False):
    """Every corner of what is drawn of the one who is cut, and how much surface that is."""
    from flame_motion.look import scene_shapes
    s.acts["red"].gone.append((0.0, 1e9))
    rows = [(m[0] @ np.asarray(f.r).T + f.p, m[2]) for f, m, *_ in scene_shapes(s, i, lines=False) if not isinstance(m, str)]
    s.acts["red"].gone.pop()
    return np.concatenate([v for v, _ in rows]), sum(float(np.linalg.norm(np.cross(v[t][:, 1] - v[t][:, 0], v[t][:, 2] - v[t][:, 0]), axis=1).sum()) / 2 for v, t in rows)


def test_a_blade_that_goes_right_through_leaves_two_halves_on_the_floor():
    f, a, b = _duel()
    s = f.shots[-1]
    s.solve()
    B, K = s.acts["blue"], b.cut
    assert B.whole and K["faces"], "nobody was cut in two"
    before, last = min(B.whole) - 1, len(s.ts) - 1
    up, down = B.whole[last][1]["up"], B.whole[last][1]["down"]
    assert float(np.linalg.norm(up.p - down.p)) + float(np.abs(up.r - down.r).max()) > 1.0  # they are two pieces that have gone two ways
    V, _ = _drawn(s, last)
    assert V[:, 1].min() > -0.35 and V[:, 1].max() < 3.4, "a half stands, hangs in the air or lies under the ground"
    assert any(q["id"].startswith("blue-gash") for q in s.things) or K
    from flame_motion.moments import moments
    m = next(m for m in moments(s) if m["kind"] == "split")
    assert m["blood"] and len(m["wounds"]) >= 1 and before > 0


def test_the_cut_goes_where_the_blade_went_and_through_the_arms():
    f = Fight("through", on=24)
    a, b = f.fighter("red", weapon="katana"), f.fighter("blue")
    s = f.shot(2.4, "one")
    A, B = s.put(a, (0, 0), 0), s.put(b, (0, 4.2), 180)
    A.slash(0.8, "across", power=1.6)
    B.split(0.8, opens=0.5, by=A)
    s.solve()
    c, n = b.cut["plane"]
    assert abs(float(np.linalg.norm(n)) - 1) < 1e-6 and n[1] > 0.85  # a level swing leaves a level cut
    assert abs(c[1]) < SIZES["Waist"][1] / 2, "it is the chest that is cut, not the hips"
    i = next(k for k, t in enumerate(s.ts) if t > 1.0)
    whole, cut = _drawn(s, min(b_ for b_ in B.whole) - 1)[1], _drawn(s, i)[1]
    assert 0.98 * whole < cut < 1.35 * whole  # nothing is lost, and there are cut faces now


def test_without_blood_nobody_comes_apart():
    f, a, b = _duel(blood=False)
    s = f.shots[-1]
    s.solve()
    assert not s.acts["blue"].whole and not any("gash" in q["id"] for q in s.things)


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
    A.world[8] = None  # what was worked out from the drawing before
    stage.calm(s)
    off = A.rows[7]["LeftShoulder"].r.T @ A.rows[8]["LeftShoulder"].r
    assert np.degrees(np.arccos(np.clip((np.trace(off) - 1) / 2, -1, 1))) < 8


def test_out_of_a_deep_bow_the_blade_does_not_whip_round():
    """A body that is only bent low was taken for one that lies on the floor: it came up over one knee, with the arms in front."""
    f = Fight("bow")
    a = f.fighter("a", weapon="katana")
    behind = {"w_hold": 1, "w_plane": 90, "w_angle": -66, "w_lag": -72, "w_reach": 0.95, "w_high": -0.7, "w_side": 0.85}
    s = f.shot(0.6, "bent low")
    s.put(a, (0, 0), 0).keys([(0.0, "stop", {"y": -1.3, "lean": 36, "bend": 34, **behind})], back=None, start=0.0)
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
    _, B = s.put(a, (0, 0), 0), s.put(b, (0, 7), 180)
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


@need("lune")
def test_the_game_takes_them_apart_at_the_same_place(tmp_path):
    """The character in the simulated game is divided where the blade went, and its pieces lie where those of the film do."""
    from flame_motion import fight
    flame = Flame(tmp_path / "game")
    flame("init")
    (flame.root / "moves/two-halves").mkdir(parents=True)
    (flame.root / "moves/two-halves/move.py").write_text('from flame_motion import Fight\nf = Fight("two-halves", on=24, stage="dusk")\na, b = f.fighter("red", weapon="katana"), f.fighter("blue", weapon="katana")\nf.finish(a, b)\nf.save()\n')
    flame("motion", "make", "two-halves", "--no-film")
    flame("build", "two-halves")
    f = fight.load(flame.root / "moves/two-halves/move.py")
    k = next(k for k, s in enumerate(f.shots) if s.solve() or f.fighters["blue"].cut)
    s, K = f.shots[k], f.fighters["blue"].cut
    t = K["at"] + 0.9
    i = s.drawing(t)
    q = split.state(K, s.ts[i] - K["at"])
    want = {"id": "two-halves", "who": "blue", "fighters": ["red", "blue"], "cut": s.start + s.to_film(K["at"]), "t": s.start + s.to_film(s.ts[i]) + 0.004, "names": {j: PART[j] for j in SIZES}, "sizes": {PART[j]: list(map(float, v)) for j, v in SIZES.items()},
            "up": list((q["up"] * q["P"]["Waist"]).p), "down": list((q["down"] * q["P"]["Waist"]).p), "loose": {S: {PART[j]: list((q["loose"][S] * K["P"][j]).p) for j in w["rest"]} for S, w in K["arms"].items()}}
    (tmp_path / "g.json").write_text(json.dumps(want))
    p = subprocess.run([str(tools.find("lune")), "run", "tests/luau/run.luau", "cut", "runtime/roblox/Flame", str(flame.root / "build"), str(tmp_path / "g.json")], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stderr[-1500:]
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["checks"] > 20 and not r["failures"], r["failures"][:8]
