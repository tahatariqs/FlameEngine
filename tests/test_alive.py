"""Bodies that are not boards, and the critic loop that says when a film is good enough."""
import json

import numpy as np
import pytest
from conftest import Flame

from flame.core import FlameError
from flame.motion import forward
from flame.xform import CF, axis_angle
from flame_motion import alive, review
from flame_motion.fight import Fight
from flame_motion.work import Studio


def test_the_free_arm_comes_after_the_chest_and_settles():
    ts = [i / 24 for i in range(49)]
    chest = lambda t: axis_angle((0, 1, 0), 1.6 * min(1.0, max(0.0, (t - 0.3) / 0.15)))
    rows = [{"Waist": CF((0, 0, 0), chest(t))} | {j: CF() for j in alive.PARTS} for t in ts]
    alive.follow(rows, [CF((0, 3, 0))] * len(ts), ts, lambda j, t: 0.0 if j == "RightShoulder" else 1.0)
    turn = np.degrees([alive._vector(r["LeftShoulder"].r)[1] for r in rows])
    assert turn[9:12].min() < -4 and turn[12:24].max() > 1 and abs(turn[-1]) < 1  # behind, then a little too far, then still
    assert all(np.allclose(r["RightShoulder"].r, np.eye(3)) for r in rows)  # that one holds the sword


def test_nobody_who_waits_stands_like_a_post():
    f = Fight("wait", on=24)
    f.flowing = False
    a = f.fighter("a", stance="fight")
    s = f.shot(2.0, "they look at each other")
    A = s.put(a, (0, 0), 0)
    s.solve()
    hand = np.array([(lambda P: P["LeftWrist"].p - P["Root"].p)(forward(r)[1]) for r in A.rows])
    foot = np.array([s.frames(A, i)["LeftAnkle"].p for i in range(len(s.ts))])
    assert np.ptp(hand, axis=0).max() > 0.2 and np.ptp(foot, axis=0).max() < 0.05


@pytest.fixture
def film(tmp_path):
    p = Flame(tmp_path / "game")
    p("init")
    p("motion", "start", "jab", "--ask", "a quick jab")
    p.made = p("motion", "make", "jab")
    return p


def _answer(p, share, mistakes=()):
    st = json.loads((p.root / "build/motion/jab/critic/state.json").read_text())
    f = p.root / f"build/motion/jab/critic/round-{st['rounds'][-1]['n']}/answer.json"
    d = json.loads(f.read_text())
    d["scores"] = {k: {"points": q * share, "why": "seen"} for k, q in review.POINTS.items()}
    d["shots"] = [{"shot": q["shot"], "points": round(100 * share), "why": "seen"} for q in d["shots"]]
    f.write_text(json.dumps(d | {"mistakes": list(mistakes)}))
    return f


def test_a_film_is_not_finished_before_a_critic_gives_ninety(film):
    s = Studio(film.root)
    d = review.packet(s, "jab")
    brief = (film.root / "build/motion/jab/critic/round-1/BRIEF.md").read_text()
    assert d["round"] == 1 and "a quick jab" in brief and "90" not in brief.split("How hard to score")[1]  # a critic is not told what is hoped for
    bad = {"from": 0.2, "to": 0.4, "area": "contact", "severity": 3, "see": "the arm goes through the chest", "should": "in front of it"}
    row = review.record(s, "jab", _answer(film, 1.0, [bad]))["rounds"][-1]
    assert row["score"] == 100 - review.POINTS["contact"] / 2 and not review.finished(row)
    film("motion", "critic", "jab")
    film("motion", "critic", "jab", "--zoom", "0.2,0.3")
    r = film("motion", "critic", "jab", "--answer", _answer(film, 0.92))
    st = review.state(s, "jab")
    assert r["score"] == 92 and review.finished(st["rounds"][-1]) and review.best(st)["n"] == 1
    for _ in range(3):
        review.packet(s, "jab")
        st = review.record(s, "jab", _answer(film, 0.5))
    assert review.stuck(st) and review.over(st) and not review.over(st, 8) and review.over({"rounds": st["rounds"] * 3}, 31)


def test_whoever_judges_their_own_film_does_three_rounds():
    row = {"score": 95, "reviewer": "author", "mistakes": []}
    assert not review.finished(row, rounds=2) and review.finished(row, rounds=3) and review.finished(row | {"reviewer": "independent"}, rounds=1)


def test_make_says_what_is_still_to_do_and_an_old_film_is_not_judged(film):
    assert "NOT FINISHED" in str(film.made) and "motion critic jab" in str(film.made)
    m = film.root / "moves/jab/move.py"
    m.write_text(m.read_text() + "\n# changed\n")
    import os
    import time
    os.utime(m, (time.time() + 5, time.time() + 5))
    with pytest.raises(FlameError, match="has changed"):
        review.packet(Studio(film.root), "jab")
