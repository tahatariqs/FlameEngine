"""Flame Motion: scripts become clips that hold together, play in the simulated game, and never overwrite somebody's work."""
import json
import math
import subprocess
import xml.etree.ElementTree as ET

import numpy as np
import pytest
from conftest import ROOT, need

from flame import tools
from flame.core import FlameError
from flame.motion import R15, STAND, compile_clip, forward, solve_clip
from flame_motion import check, look, work
from flame_motion.body import LIMBS, SIDES
from flame_motion.kit import BLOCKS, STANCES, WEAPONS, Move

EXAMPLES = sorted(p.parent.name for p in (ROOT / "examples/showcase/moves").glob("*/move.py") if "import Fight" not in p.read_text("utf-8"))  # fights: test_fight.py
CALLS = {  # every block, called the way the guide does
    "punch": ("fight", lambda m: [m.punch(0.6 + 0.7 * i, way=w) for i, w in enumerate(("jab", "straight", "hook", "uppercut", "hammer"))]),
    "kick": ("fight", lambda m: [m.kick(0.8 + 1.4 * i, way=w) for i, w in enumerate(("front", "round", "side", "low", "spin"))]),
    "block_hit": ("fight", lambda m: m.block_hit(0.4)), "dodge": ("fight", lambda m: [m.dodge(0.5 + i, w) for i, w in enumerate(("back", "left", "right", "duck"))]),
    "hurt": ("fight", lambda m: [m.hurt(0.2 + 1.2 * i, w, 1.0, side=s) for i, (w, s) in enumerate((("head", "left"), ("body", "front"), ("back", "right")))]),
    "knock_down": ("fight", lambda m: m.knock_down(0.2)), "get_up": ("fight", lambda m: (m.knock_down(0.2), m.get_up(1.8))), "die": ("relaxed", lambda m: m.die(0.2)),
    "slash": ("sword", lambda m: [m.slash(0.7 + i, w) for i, w in enumerate(("down", "up", "across", "back", "over"))]), "stab": ("sword", lambda m: m.stab(0.6)), "spin_slash": ("greatsword", lambda m: m.spin_slash(0.9, turns=2)),
    "combo": ("sword", lambda m: m.combo([0.5, 0.9, 1.5])), "draw": ("sword", lambda m: m.draw(0.5)),
    "cast": ("mage", lambda m: [m.cast(1.0 + 1.6 * i, w) for i, w in enumerate(("push", "point", "raise", "slam", "sweep", "burst", "clap"))]), "charge": ("relaxed", lambda m: m.charge(0.4, 1.0)), "throw": ("relaxed", lambda m: m.throw(0.7)),
    "jump": ("relaxed", lambda m: m.jump(0.45, way="flip", forward=3)), "slam": ("relaxed", lambda m: m.slam(1.4)), "dash": ("relaxed", lambda m: m.dash(0.35)), "roll": ("relaxed", lambda m: m.roll(0.4)), "step": ("relaxed", lambda m: m.step(0.2, 5)),
    "turn": ("relaxed", lambda m: m.turn(0.2, 120)), "stance": ("relaxed", lambda m: m.stance(0.2, "power")), "wave": ("relaxed", lambda m: m.wave(0.5)), "head": ("relaxed", lambda m: m.head(0.2, "no")), "bow": ("relaxed", lambda m: m.bow(0.8)),
    "point": ("relaxed", lambda m: m.point(0.6, (5, 6, 8))), "cheer": ("relaxed", lambda m: m.cheer(0.5)), "clap": ("relaxed", lambda m: m.clap(0.5)), "laugh": ("relaxed", lambda m: m.laugh(0.5)), "shrug": ("relaxed", lambda m: m.shrug(0.4)),
    "salute": ("relaxed", lambda m: m.salute(0.5)), "think": ("relaxed", lambda m: m.think(0.5)), "sit": ("relaxed", lambda m: m.sit(0.8)), "walk": ("relaxed", lambda m: m.walk(6, "happy")), "run": ("relaxed", lambda m: m.run(18)),
    "idle": ("fight", lambda m: m.idle()), "dance": ("relaxed", lambda m: m.dance("robot")), "keys": ("relaxed", lambda m: m.keys([(0.5, "snap", {"lean": 20, "r_raise": 90})], back=0.4)),
    "fly_kick": ("fight", lambda m: m.fly_kick(1.0)), "guard": ("fight", lambda m: m.guard(0.5)), "hop": ("fight", lambda m: (m.hop(0.5), m.hop(1.7, high=True))), "kip_up": ("fight", lambda m: (m.knock_down(0.2), m.kip_up(2.0))),
    "launched": ("fight", lambda m: m.launched(0.2)), "lifted": ("fight", lambda m: m.lifted(0.3)), "lunge": ("fight", lambda m: m.lunge(0.7)), "skid": ("fight", lambda m: m.skid(0.4)), "stomp": ("fight", lambda m: m.stomp(0.6)),
    "twirl": ("staff", lambda m: [m.twirl(0.3 + 1.4 * i, way=w) for i, w in enumerate(("front", "side", "over"))]), "wall_run": ("fight", lambda m: m.wall_run(0.5)),
    "hand": ("relaxed", lambda m: m.hand("right", 0.5, (0.6, 2.0, 1.2))), "look": ("relaxed", lambda m: m.look(0.4, left=50)),
}


def made(name, call, **k):
    m = Move(name, **k)
    call(m)
    clip, facts = m.bake()
    return m, clip, facts


def test_every_block_is_tried_here():
    assert set(CALLS) == set(BLOCKS)


@pytest.mark.parametrize("name", CALLS)
def test_block_holds_together(name):
    stance, call = CALLS[name]
    m, clip, facts = made("t-" + name.replace("_", "-"), call, **({"weapon": stance} if stance in WEAPONS else {"stance": stance}))
    assert not m.problems
    assert clip["keys"][0]["t"] == 0 and len(clip["keys"]) <= 2000
    film = look.Film(clip, work.facts_of(m))
    bad = [n for n in check.notes(m, clip, facts, film) if n.code in ("cut-off", "loop-seam", "off-balance", "cut-short", "long-tail", "empty")]
    assert not bad, bad
    for i in range(0, 41):  # nothing sinks into the floor, whatever the pose
        t = film.seconds * i / 40 * 0.999
        for j in ("Waist", "Neck"):
            assert film.parts(t)[j].p[1] > 0.3, (name, t, j)


def test_the_blow_lands_when_it_was_asked_to():
    for way in ("straight", "hook", "uppercut"):
        m, clip, _ = made("hit", lambda m: m.punch(0.6, way=way, charge=0.1), stance="fight")
        f = look.Film(clip, work.facts_of(m))
        speed = lambda t: np.linalg.norm(f.tip(t + 0.004) - f.tip(t - 0.004)) / 0.008
        fast = max((i / 200 for i in range(2, 240)), key=speed)
        assert 0.48 <= fast <= 0.66, (way, fast)
        assert -f.tip(0.6)[2] > 1.2, way  # in front of the body
        assert next(k["time"] for k in clip["markers"] if k["id"] == "hit") == 0.6


def test_feet_stay_where_they_stand():
    m, clip, facts = made("still", lambda m: m.punch(0.6), stance="fight")
    f = look.Film(clip, work.facts_of(m))
    for side in SIDES:
        n = 0
        while n < len(facts) and facts[n]["planted"][side]:
            n += 1
        at = [f.parts(i / 60)[LIMBS[side]].at((0, -0.15, -0.36)) for i in range(n)]
        assert n > 10 and max(math.dist(p, at[0]) for p in at) < 0.12


def test_a_walk_keeps_its_feet_on_the_road():
    m, clip, facts = made("walk", lambda m: m.walk(6))
    c, T = compile_clip(clip), clip["durationSeconds"]
    for side in SIDES:
        runs, last = [], []
        for i in range(len(facts)):
            t = min(i / 60, T)
            if facts[i]["planted"][side]:
                last.append(forward(solve_clip(c, t % T))[1][LIMBS[side]].at((0, -0.15, -0.36))[2] - 6 * t)
            elif last:
                runs, last = [*runs, last], []
        assert max(max(r) - min(r) for r in [*runs, last] if r) < 0.2


@pytest.mark.parametrize("call", [lambda m: m.walk(5, "heavy"), lambda m: m.run(24), lambda m: m.idle(), lambda m: m.dance("bounce")])
def test_loops_close(call):
    m, clip, facts = made("loop", call)
    assert clip["loop"]
    c = compile_clip(clip)
    a, b = solve_clip(c, 0.0), solve_clip(c, clip["durationSeconds"] - 1e-6)
    assert max(np.abs(a[j].r - b[j].r).max() for j in R15 if j in a) < 0.02


def test_same_script_same_clip():
    one, two = (made("same", CALLS["cast"][1], stance="mage")[1] for _ in range(2))
    assert one == two


def test_blocks_flow_instead_of_going_home_in_between():
    m, clip, _ = made("flow", lambda m: (m.charge(0.5, 1.0, "sky"), m.cast(2.05, "slam", charge=0)), stance="mage")
    f = look.Film(clip, work.facts_of(m))
    assert min(f.parts(1.5 + 0.02 * i)["RightWrist"].p[1] for i in range(15)) > f.parts(1.5)["Waist"].p[1] + 0.6  # the arms stay up


def test_a_spin_is_not_unwound():
    m, clip, _ = made("spin", lambda m: (m.spin_slash(1.0), m.slash(1.75, "over")), weapon="sword")
    turns = [math.degrees(math.atan2(-look.Film(clip, work.facts_of(m)).parts(t)["Root"].r[2, 0], look.Film(clip, work.facts_of(m)).parts(t)["Root"].r[0, 0])) for t in np.arange(1.3, 1.75, 0.03)]
    assert max(abs(x) for x in turns) < 100, turns


def test_hands_and_heads_do_not_flicker():
    for name in ("jump", "slam", "cast", "slash"):
        stance, call = CALLS[name]
        m, clip, facts = made("f", call, **({"weapon": stance} if stance in WEAPONS else {"stance": stance}))
        assert not [n for n in check.notes(m, clip, facts, look.Film(clip, work.facts_of(m))) if n.code == "joint-snap"], name


def test_mistakes_say_what_to_do():
    with pytest.raises(FlameError, match="sword|swing"):
        Move("a").slash(0.5)
    with pytest.raises(FlameError):
        Move("a", stance="karate")
    with pytest.raises(FlameError):
        Move("a", stance="fight").punch(0.5, way="huk")
    with pytest.raises(FlameError):
        Move("a").bake()
    m = Move("a", stance="fight")
    m.punch(0.6)
    m.kick(0.62)
    m.bake()
    assert m.problems and m.problems[0][0] == "cut-off"
    m = Move("b")
    m.walk(5)
    with pytest.raises(FlameError):
        m.dance()


def test_stances_and_weapons_can_all_be_drawn(tmp_path):
    for s in STANCES:
        m, clip, _ = made("s", lambda m: m.idle(), stance=s)
        assert look.draw(look.Film(clip, work.facts_of(m)), 0.0, w=80, h=80).std() > 5
    for w in WEAPONS:
        m, clip, _ = made("w", lambda m: m.slash(0.7), weapon=w)
        assert look.draw(look.Film(clip, work.facts_of(m)), 0.7, w=80, h=80).std() > 5


# --- the command line and the files ---
def test_from_a_sloppy_sentence_to_the_game(demo):
    demo("motion", "start", "boss-combo", "--ask", "make a crazy sword combo for my boss")
    assert "f.assault(" in (demo.root / "moves/boss-combo/move.py").read_text()  # a combo is shown on somebody it lands on
    demo("motion", "start", "boss-hit", "--ask", "just the sword swing animation for my boss")
    assert "slash" in (demo.root / "moves/boss-hit/move.py").read_text()
    r = demo("motion", "make", "boss-hit", "--no-film")
    assert (demo.root / "build/motion/boss-hit/boss-hit.jpg").is_file() and r["moves"]["boss-hit"]["marks"]["hit"] > 0
    demo("build", "boss-hit")
    e = json.loads((demo.root / "effects/boss-hit/effect.json").read_text())
    assert {"hit", "out"} <= {m["id"] for m in e["markers"]}
    demo("motion", "make", "nothing-here", ok=False)
    (demo.root / "moves/boss-hit/move.py").write_text('from flame_motion import Move\nm = Move("boss-hit")\n\nm.slash(0.5)\nm.save()\n')
    r = demo("motion", "make", "boss-hit", ok=False)
    assert "line 4" in json.dumps(r) and "weapon=" in json.dumps(r)
    demo("motion", "back", "boss-hit", "1", "--no-film")
    assert "swing animation for my boss" in (demo.root / "moves/boss-hit/move.py").read_text()


@pytest.mark.skipif(not tools.find("ffmpeg"), reason="ffmpeg is not installed; this check did not run")
def test_film(tmp_path):
    m, clip, _ = made("f", lambda m: m.jump(0.45, height=2))
    out = look.film(look.Film(clip, work.facts_of(m)), tmp_path / "f.mp4", "Jump", w=320, h=180, fps=15)
    assert out.stat().st_size > 3000


def test_an_effect_that_is_not_ours_is_left_alone(demo):
    demo("motion", "start", "fist", "--ask", "a punch")
    p = demo.root / "effects/fist/effect.json"
    p.parent.mkdir(parents=True)
    p.write_text('{"mine": true}')
    r = demo("motion", "make", "fist", "--no-film")
    assert p.read_text() == '{"mine": true}' and r["moves"]["fist"]["effect"] is False


def test_export_is_a_keyframe_sequence(demo):
    demo("motion", "start", "strut", "--ask", "a proud walk")
    r = demo("motion", "export", "strut")
    t = ET.parse(demo.root / r["outputs"][0]).getroot()
    seq = next(i for i in t.iter("Item") if i.get("class") == "KeyframeSequence")
    assert next(b.text for b in seq.iter("bool") if b.get("name") == "Loop") == "true"
    assert len([i for i in seq.iter("Item") if i.get("class") == "Keyframe"]) > 8


def test_only_the_upper_body(demo):
    d = demo.root / "moves/shoot"
    d.mkdir(parents=True)
    (d / "move.py").write_text('from flame_motion import Move\nm = Move("shoot")\nm.cast(0.8, "point")\nm.only_upper()\nm.save()\n')
    demo("motion", "make", "shoot", "--no-film")
    e = json.loads((demo.root / "effects/shoot/effect.json").read_text())
    mask = next(l for l in e["layers"] if l["kind"] == "pose")["mask"]
    assert "RightShoulder" in mask and "LeftHip" not in mask


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    """The finished examples, made and built in a project of their own."""
    from conftest import Flame
    import shutil
    f = Flame(tmp_path_factory.mktemp("moves") / "game")
    f("init")
    shutil.rmtree(f.root / "moves", ignore_errors=True)
    shutil.copytree(ROOT / "examples/showcase/moves", f.root / "moves")
    f.made = f("motion", "make", *EXAMPLES, "--no-film")
    for i in EXAMPLES:
        f("build", i)
    return f


def test_examples_have_nothing_to_complain_about(played):
    assert len(EXAMPLES) >= 6 and not played.made["diagnostics"], played.made["diagnostics"]
    for i in EXAMPLES:
        for q in (played.root / "build" / i / "effect").glob("*.luau"):
            assert q.stat().st_size < 195_000, q


@need("lune")
@pytest.mark.parametrize("suite", ["effects:0:1", "parity"])
def test_examples_in_the_simulated_game(played, suite, tmp_path):
    extra = []
    if suite == "parity":  # Luau must arrive at the same joints as the pictures here
        import golden
        (tmp_path / "g.json").write_text(json.dumps(golden.golden({i: json.loads((played.root / f"build/{i}/plans/high.json").read_text()) for i in EXAMPLES})))
        extra = [str(tmp_path / "g.json")]
    p = subprocess.run([str(tools.find("lune")), "run", "tests/luau/run.luau", suite, "runtime/roblox/Flame", str(played.root / "build"), *extra], cwd=ROOT, capture_output=True, text=True, timeout=300)
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["checks"] > 0 and not r["failures"], r["failures"]


# --- with the other modules ---
def test_a_scene_performs_a_clip(played):
    from flame.kit import Scene
    s = Scene("fist-scene", seconds=5, root=played.root)
    at = s.perform("meteor-fist", at=0.4)
    assert s.time("hit") == at["hit"] == pytest.approx(2.85)
    s.ring("hit", (0, 0.1, -7), 10, 0.6)
    s.save()
    e = json.loads((played.root / "effects/fist-scene/effect.json").read_text())
    assert {"perform", "perform-road"} <= {l["id"] for l in e["layers"]}
    played("validate", "fist-scene")
    with pytest.raises(FlameError, match="no clip"):
        s.perform("nobody")


def test_a_sound_starts_from_the_moments_of_a_move(played):
    played("audio", "start", "fist-sound", "--effect", "meteor-fist")
    text = (played.root / "sounds/fist-sound/sound.py").read_text()
    assert "hit = s.event('hit', 2.45)" in text and "s.impact(2.45" in text


def test_standing_height_is_the_shared_one():
    clip = made("a", lambda m: m.idle())[1]
    assert abs(look.Film(clip, {}).parts(0)["LeftAnkle"].p[1] - 0.15) < 0.08 and STAND == 3.0


def test_a_rig_of_your_own_takes_the_place_of_the_block_body(tmp_path, monkeypatch):
    import numpy as np

    from flame import avatar, rigs
    from flame.core import FlameError
    from flame.motion import STAND, forward
    monkeypatch.setenv("FLAME_RIGS", str(tmp_path / "rigs"))
    assert avatar.usual() == "block" and rigs.names() == []
    rest, raw = forward({})[1], {}
    for part, joint in rigs.JOINT.items():  # a file with the block body in it, twice the size and looking the other way
        v, n, t = avatar.part(joint, "block")
        about = np.array([-1, 1, -1])
        raw |= {f"{part}/v": (v + rest[joint].p + (0, STAND, 0)) * 2 * about, f"{part}/n": n * about, f"{part}/t": t}
    assert rigs.keep(raw, "mine") == "mine" and avatar.usual() == "mine" and avatar.usual("block") == "block"
    size = lambda b: np.concatenate([avatar.part(j, b)[0] + rest[j].p for j in rigs.JOINT.values()])
    mine, block = size("mine"), size("block")
    assert np.ptp(mine[:, 1]) == pytest.approx(5.1, abs=0.05) and np.allclose(mine / np.ptp(mine[:, 1]), block / np.ptp(block[:, 1]), atol=0.03)
    del raw["Head/v"]
    with pytest.raises(FlameError, match="Head is missing"):
        rigs.keep(raw, "half")
    with pytest.raises(FlameError, match="no file"):
        rigs.bring(tmp_path / "gone.blend")
    avatar.part.cache_clear()
    rigs.load.cache_clear()
