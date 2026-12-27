"""The finished pieces of a fight, and a whole fight out of one sloppy sentence."""
import numpy as np
import pytest

from flame_motion import Fight, ask, beats, camera
from flame_motion.fight import blade
from flame_motion.moments import moments

SENTENCES = ["make me a cool corridor fight", "two samurai duel on a roof", "guy with fire sword vs blood web lady", "2 guys fist fighting in a train", "epic anime fight with powers",
             "a girl with a spear fights a guy with an axe in the forest", "fight", "shadow king vs light knight 60 seconds"]


def written(sentence: str, where) -> Fight:
    from flame_motion import fight
    move = where / "move.py"
    move.write_text(ask.draft("trial", None, sentence), "utf-8")
    return fight.load(move)


@pytest.mark.parametrize("sentence", SENTENCES)
def test_one_sentence_is_a_whole_fight(sentence, tmp_path):
    f = written(sentence, tmp_path)
    assert len(f.fighters) == 2 and len(f.shots) >= 14 and 24 <= f.seconds <= 75
    assert f.props and all(x.look.get("classic") for x in f.fighters.values())
    names = [s.name for s in f.shots]
    assert len(set(names)) > 0.4 * len(names)  # not the same thing over and over


def pair(weapon=None, other=None):
    f = Fight("trial", stage="day", on=24)
    a, b = f.fighter("a", weapon=weapon, wear="street"), f.fighter("b", weapon=other, wear="gentleman")
    f.place("dojo")
    return f, a, b


@pytest.mark.parametrize("name", ["launch", "undercut"])
def test_the_fist_that_lands_is_seen(name):
    f, a, b = pair()
    s = getattr(f, name)(a, b)[1]
    f.solve([s])
    hit = next(m for m in moments(s) if m["kind"] == "hit")
    me = next(x for x in s.acts.values() if x.who.id == hit["who"])
    side = {"right-hand": "Right", "left-hand": "Left"}[hit["with"]]
    i = s.drawing(hit["t"])
    seen = camera.seen(s, i, f.camera(s, s.ts[i])[0].p)
    assert max(seen[me, side + "Wrist"], seen[me, side + "Elbow"]) >= 0.5


def test_what_is_dropped_falls_out_of_the_hand_onto_the_floor():
    f, a, b = pair("knife")
    s = f.shot(1.5, "gone")
    A = s.put(a, (0, 0), 0)
    s.put(b, (0, 6), 180)
    A.drop(0.4)
    f.solve([s])
    q = next(q for q in s.things if q["weapon"] == "knife")
    hand = blade(A, s.frames(A, s.drawing(0.4))).p
    assert np.linalg.norm(q["keys"][0][1] - hand * (1, 1, -1)) < 0.2
    assert q["keys"][-1][1][1] < 0.3 and A.held(0.5)[0] is None and A.held(0.3)[0] == "knife"
    assert any(m["kind"] == "clatter" for m in moments(s))


def test_the_last_blow_without_an_edge_stays_on_the_body():
    f, a, b = pair("rod", "knife")
    f._side = None
    s, s2 = f.finish(a, b)
    f.solve([s, s2])
    A, B = (next(x for x in s2.acts.values() if x.who is w) for w in (a, b))
    F = blade(A, s2.frames(A, 0))
    end = F.at((0, 0, -3.15))
    assert np.linalg.norm(end - s2.frames(B, 0)["Waist"].p) < 1.4
    assert not camera.inside_somebody(s) and not camera.inside_somebody(s2)


def test_every_piece_says_what_it_is():
    assert len(beats.BEATS) >= 25 and all(len(about) > 20 for about, *_ in beats.BEATS.values())


def test_a_walk_grows_into_a_sprint_and_a_leap_without_a_foot_that_slides(tmp_path):
    from flame_motion import ask
    assert ask.is_run("make my guy walk then run and jump") and not ask.is_run("a run cycle") and not ask.is_run("a high jump")
    f = Fight("run", on=24)
    a = f.fighter("hero", wear="street", stance="relaxed")
    s = f.shot(5.0, "go")
    A = s.put(a, (0, 0), 0)
    q = A.course(0.0, [(1.4, "walk"), (1.0, "run"), (1.0, "sprint")])
    b = A.bound(q["end"] + 0.14, 24, 8, speed=q["speed"])
    s.solve()
    assert q["speed"] > 21 and 1.0 < b["end"] - q["end"] < 1.3
    top = max(s.frames(A, i)["Root"].p[1] for i in range(len(s.ts)))
    assert top > 9
    slid = 0.0
    for side in ("Left", "Right"):
        P = np.array([s.frames(A, i)[f"{side}Ankle"].p for i, t in enumerate(s.ts) if t < q["end"]])
        low = np.flatnonzero((P[1:, 1] < P[:, 1].min() + 0.06) & (P[:-1, 1] < P[:, 1].min() + 0.06))
        slid = max(slid, float(np.median(np.linalg.norm((P[1:] - P[:-1])[low][:, [0, 2]], axis=1))))
    assert slid < 0.1
