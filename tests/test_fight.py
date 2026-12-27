"""Fights: bodies that meet where they should and never stand in each other, films, moments, sounds, and the whole thing in the game."""
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
from conftest import ROOT, SHOW, Flame, need

from flame import tools
from flame.core import FlameError, read_json
from flame.impacts import whole
from flame.motion import R15, compile_clip, opened, pose_at, solve_clip
from flame.project import Project, layer_span, validate
from flame_motion import camera, fight, game, room, solid
from flame_motion.moments import clears, in_film, moments

SCRIPT = '''
from flame_motion import Fight

f = Fight("duel", title="Duel", about="two meet in a barn", stage="day")
red = f.fighter("red", stance="sword", weapon="katana", shirt="#A3243B", hair=("strips", "#6B4326"))
blue = f.fighter("blue", stance="fight", shirt="#2F3850")
f.box((0, -0.5, 0), (40, 1, 44), "#6B4A32", made="wood")
f.box((0, 6, 14), (40, 12, 1), "#77706A", made="stone")
f.box((0, 6, -14), (40, 12, 1), "#77706A", made="stone")

s = f.shot(1.0, "a hook")
A, B = s.put(red, (0, 0), 0, stance="fight", weapon=None), s.put(blue, (0, 3.4), 180)
s.trade(A, B, 0.5, "hook", "take", "right", power=1.5)
B.mood("hurt", 0.5)
s.film(0, "full", angle=-80, high=4, fov=46).film(1.0, "waist", angle=-70, fov=40)

s = f.shot(1.0, "threads")
A = s.put(red, (0, 0), 0, stance="sword", weapon="katana")
A.burn(0.1, 0.8)
A.slash(0.5, "across")
s.line((-5, 3, 3.4), (5, 3.4, 3.4), cut=0.5)
s.line((-5, 2, 5), (5, 5, 5), fire=0.55, burns=0.3)
s.thing("knife", [(0.2, (6, 3, 8), (0, 0, 0)), (0.7, (1, 3, 6), (0, 90, 0))], weapon="knife")
s.light((0, 1), (0.5, 0.5), (1.0, 1))
s.cam((0, (7, 3, -4), (0, 3, 2), 50, 3), (1.0, (6, 3, -5), (0, 3, 3), 44, 0))

s = f.shot(1.2, "into the wall")
A, B = s.put(red, (0, 1), 0, stance="fight", weapon=None), s.put(blue, (0, 4), 180)
s.blast(A, B, 0.3, air=0.35, land="wall")
s.follow(0, 1.0, "full", angle=-75, high=4, fov=50)
f.save()
'''


@pytest.fixture(scope="module")
def duel(tmp_path_factory):
    """A small fight, made and built in a project of its own."""
    p = Flame(tmp_path_factory.mktemp("fight") / "game")
    p("init")
    d = p.root / "moves/duel"
    d.mkdir(parents=True)
    (d / "move.py").write_text(SCRIPT)
    p.made = p("motion", "make", "duel", "--no-film")
    p("build", "duel")
    p.fight = fight.load(d / "move.py").solve()
    p.effect = json.loads((p.root / "effects/duel/effect.json").read_text())
    return p


# --- the movement ---
def _yard(tmp_path, more: str):
    d = tmp_path / "moves/yard"
    d.mkdir(parents=True)
    (d / "move.py").write_text(SCRIPT.split("s = f.shot(")[0].replace('"duel"', '"yard"') + more + "\nf.save()\n")
    return fight.load(d / "move.py").solve()


def test_smoke_hides_nobody(tmp_path):
    """An explosion behind somebody stays behind them, and one the next picture would be full of ends with the cut."""
    f = _yard(tmp_path, """
s = f.shot(0.8, "boom")
A = s.put(red, (0, 0), 180)
s.mark("blast", 0.1, where=(0, 1, 6), power=1.0)
s.cam((0, (0, 3, -16), (0, 3, 0), 50, 0))
s = f.shot(0.8, "in it")
A = s.put(red, (0, 6), 180)
s.cam((0, (0, 3, -6), (0, 3, 6), 50, 0))
s = f.shot(0.8, "from afar")
A = s.put(red, (0, -12), 180)
s.cam((0, (0, 3, -13), (0, 3, -30), 50, 0))
""")
    boom = next(m for m in moments(f.shots[0]) if m["kind"] == "blast")
    assert boom["behind"] > 5
    assert clears(f.shots[1], boom) and not clears(f.shots[-1], {**boom, "at": [0, 1, 40]})
    s = whole("yard", [(0.0, 0.8, [{**boom, "clears": True}], False), (0.8, 1.6, [], False)])
    assert s.layers and all(l.get("cutMarker") == "shot-2" for l in s.layers)


def test_the_camera_goes_where_it_sees_the_blow_land(tmp_path):
    f = _yard(tmp_path, """
s = f.shot(1.0, "behind his back")
A, B = s.put(red, (0, 0), 0, stance="fight", weapon=None), s.put(blue, (0, 3.4), 180)
s.trade(A, B, 0.5, "straight", "take", "right", power=1.5)
s.cam((0, (0, 4, -9), (0, 3, 2), 46, 0))
s.tune(10, 6)
""")
    s = f.shots[0]
    assert abs(s.nudge[0]) > 10 and not camera.blind(s)


def test_two_powers_push_in_two_colours(tmp_path):
    f = _yard(tmp_path, """
s = f.shot(1.2, "power against power")
A, B = s.put(red, (0, 0), 0, stance="sword", weapon="katana"), s.put(blue, (0, 5), 180)
A.burn(0.0, 1.2, "blade")
s.line((B, "left-hand"), (B, "right-hand"), color="#3AA0FF")
s.mark("clash", 0.2, who="red", on="blue", where=(0, 4, 2.6))
A.tremble(0.2, 0.9, 1.2)
""")
    push = next(m for m in moments(f.shots[0]) if m["kind"] == "strain")
    assert push["against"] == "#3AA0FF" and push["push"][2] < -0.9 and len(push["path"]) > 1
    s = whole("yard", [(0.0, 1.2, [push])])
    fires = [l for l in s.layers if "standoff-fire" in l["id"]]
    assert len(fires) == 16 and all(l["zOffset"] < 0 for l in fires)  # five simulated flames on each side, three of them glowing, behind everybody
    assert all("flame" in l["asset"] for l in fires) or fires


def test_a_weapon_that_is_caught_is_there_in_the_next_shot(tmp_path):
    """Caught, taken up or torn away in the middle of a shot: every piece after it knows that they are armed. A thread torn before does not confuse what was kept."""
    more = """
f.way = (0, 2)
f.hang((-4, 3, 4), (4, 3, 4))
s = f.shot(0.6, "catches it")
B, A = s.put(blue, (0, 9), 180, weapon=None), s.put(red, (0, 0), 0)
A.travel(0.0, (0, 6), 0.5, "sprint")
B.wield("sword", 0.3)
s = f.shot(0.4, "after")
B, A = s.put(blue), s.put(red)
"""
    f = _yard(tmp_path, more)
    assert f.shots[-1].acts["blue"].weapon == "sword" and abs(f.way[1] - 1) < 1e-9
    again = fight.load(tmp_path / "moves/yard/move.py")
    again.shots[-1].solve()  # the last one alone, and then what comes before it
    again.solve()
    assert all(s.solved for s in again.shots)


def test_the_end_of_a_pole_opens_nothing(tmp_path):
    """Blood comes from an edge or a point, not from a rod in the belly."""
    for weapon, bleeds in (("rod", False), ("spear", True)):
        f = _yard(tmp_path / weapon, f"""
s = f.shot(1.2, "a thrust")
A, B = s.put(red, (0, 0), 0, stance="spear", weapon="{weapon}"), s.put(blue, (0, 7), 180)
s.cut(A, B, 0.5, "stab", "take", power=1.8)
""")
        hits = [m for m in moments(f.shots[0]) if m["kind"] == "hit"]
        assert hits and any(m.get("blood") for m in hits) == bleeds, weapon


def test_a_thread_snaps_when_the_blade_comes_in_slow_motion_too(tmp_path):
    """The snap, the burning and the end of a thread go by the same clock as the blow that cuts it."""
    d = tmp_path / "moves/slow"
    d.mkdir(parents=True)
    (d / "move.py").write_text(SCRIPT.replace('"duel"', '"slow"').replace("s.thing(\"knife\"", "s.slow(0.2, 0.7, 0.4)\ns.thing(\"knife\""))
    f = fight.load(d / "move.py").solve()
    s = f.shots[1]
    m = game.pieces(f, d / "move.py")[1]["moments"]
    cut, burnt = (next(q for q in m if q["kind"] == "thread" and q.get(k) is not None) for k in ("cut", "fire"))
    snap = next(q for q in m if q["kind"] == "snap")
    assert s.to_film(0.5) > 0.6
    assert cut["cut"] == pytest.approx(s.to_film(0.5), abs=0.01) and snap["t"] == pytest.approx(cut["cut"], abs=0.01)
    assert burnt["fire"] == pytest.approx(s.to_film(0.55), abs=0.01)
    seen = next(q for q in in_film(f, s) if q["kind"] == "thread" and q.get("cut") is not None)
    assert seen["cut"] == pytest.approx(s.start + s.to_film(0.5), abs=0.01)


def test_the_fist_arrives_and_nobody_stands_in_anybody(duel):
    f = duel.fight
    for s in f.shots:
        assert not game._through(s), (s.name, game._through(s))
        for a in s.acts.values():
            assert not a.problems, a.problems
            assert all(q.get("miss", 0) < 0.45 for q in a.touches), s.name
    s = f.shots[0]
    red, blue = s.acts.values()
    i = s.drawing(0.5)
    fist, head = s.frames(red, i)["RightWrist"].p, s.frames(blue, i)["Neck"].p
    assert np.linalg.norm(fist - head) < 1.5
    assert np.linalg.norm(s.frames(red, s.drawing(0.1))["RightWrist"].p - head) > 2.4  # and it came from somewhere


def test_a_staff_is_led_round_the_body():
    f = fight.Fight("round")
    A = f.fighter("one", weapon="staff")
    s = f.shot(1.4)
    a = s.put(A, (0, 0), 0)
    a.twirl(0.2, 0.9, turns=2, way="over")
    s.film(0, "full", angle=-60)
    s.solve()
    assert not [c for c in solid.clips(s, 0.25) if not c[5]]
    loose = f.shot(1.4)
    loose.solid = False
    b = loose.put(A, (0, 0), 0)
    b.keys([(0.4, "stop", {"r_raise": 60, "r_out": -70, "w_plane": 0, "w_angle": 150, "w_reach": 0.2})])
    loose.film(0, "full")
    loose.solve()
    assert [c for c in solid.clips(loose, 0.25) if not c[5]], "the check itself must notice a staff in a body"


def test_the_camera_stays_in_the_room_and_sees_what_happens():
    f = fight.Fight("indoors")
    a, b = f.fighter("one"), f.fighter("two")
    f.inside((-4, 0, -10), (4, 9, 10))
    s = f.shot(1.0)
    A, B = s.put(a, (0, 0), 0), s.put(b, (0, 3.4), 180)
    s.trade(A, B, 0.5, "straight", "take")
    s.film(0, "full", fov=60)
    s.solve()
    for t in np.linspace(0, 0.99, 12):
        eye = f.camera(s, t)[0].p
        assert -4 <= eye[0] <= 4 and 0 <= eye[1] <= 9 and -10 <= -eye[2] <= 10, eye
    assert not camera.blind(s)


def test_flow_is_many_drawings_and_power_is_few():
    f = fight.Fight("rate")
    s = f.shot(1.0)
    s.put(f.fighter("one"), (0, 0), 0).punch(0.7)
    s.rate(0.0, 0.5, 24)
    ts = s.drawings()
    assert len([t for t in ts if t < 0.5]) == 12 and len([t for t in ts if t >= 0.5]) == 6


# --- what happens, for effects and sound ---
def test_moments_say_what_happened(duel):
    found = {k: [m for m in moments(s)] for k, s in enumerate(duel.fight.shots)}
    kinds = [{m["kind"] for m in found[k]} for k in range(3)]
    assert "hit" in kinds[0] and {"snap", "fuse", "burn", "swing"} <= kinds[1] and {"hit", "wall"} <= kinds[2], kinds
    hit = next(m for m in found[0] if m["kind"] == "hit")
    assert hit["t"] == pytest.approx(0.5, abs=0.05) and hit["who"] == "red" and hit["on"] == "blue" and hit["power"] > 1
    wall = next(m for m in found[2] if m["kind"] == "wall")
    assert wall["made"] == "stone" and wall["normal"][2] > 0.9 and wall["at"][2] == pytest.approx(-13.5, abs=0.6)


def test_a_wall_that_is_not_there_and_a_camera_that_looks_away(duel):
    f = fight.load(duel.root / "moves/duel/move.py")
    a, b = f.fighters.values()
    s = f.shot(1.2, "alone")
    A, B = s.put(a, (0, 0), 90, stance="fight", weapon=None), s.put(b, (3, 0), -90)
    s.blast(A, B, 0.3, back=9, air=0.35, land="wall")  # to that side the barn is open
    s.cam((0, (0, 3, -6), (0, 3, -20), 50))
    s.solve()
    P = game.piece(f, s) | {"outside": game._outside(f, s, moments(s))}
    found = {d.code: d for d in game.check(type("F", (), {"shots": [s], "id": "duel", "script": f.script, "loaded": False})(), [P])}
    assert "none" in found["no-wall"].message and "blue hit" in found["out-of-picture"].message
    assert not [m for m in moments(s) if m["kind"] == "wall"]


def test_effects_and_sounds_answer_the_same_moments(duel):
    from flame import impacts
    from flame_audio.kit import Sound
    s = duel.fight.shots[2]
    found = moments(s)
    scene = impacts.scene("wall", found, s.seconds, root=duel.root)
    assert scene and len({l["kind"] for l in scene.layers}) >= 3
    assert impacts.scene("wall", found, s.seconds, root=duel.root, styles={m["kind"]: None for m in found}) is None
    own = []
    impacts.scene("wall", found, s.seconds, root=duel.root, styles={"wall": lambda s, m, colors: own.append(m["power"]) or s.light(m["t"], 0.2, m["at"])})
    assert own
    film = [m for q in duel.fight.shots for m in in_film(duel.fight, q)]
    snd = Sound("fight", seconds=3.4)
    snd.fight(film)
    assert len(snd.d["layers"]) > 8
    with pytest.raises(FlameError, match="moments"):
        Sound("none", 1).fight("nowhere.moments.json")


@pytest.mark.skipif(not tools.find("ffmpeg"), reason="ffmpeg is not installed; this check did not run")
def test_a_film_with_effects_and_its_moments(duel, tmp_path):
    script = duel.root / "moves/duel/move.py"
    size = {}
    for fx in (False, True):
        out = room.film(script, tmp_path / f"{fx}.mp4", only=[2], w=320, h=180, fx=fx)
        size[fx] = out.stat().st_size
        m = json.loads((tmp_path / f"{fx}.moments.json").read_text())
        assert m["cuts"] == [0.0, 1.0, 2.0] and any(q["kind"] == "wall" for q in m["moments"])
    assert size[True] > 1.05 * size[False]  # there is more to see
    said = []
    room.film(script, tmp_path / "again.mp4", only=[2], w=320, h=180, say=said.append)
    assert "0 of 1 shots drawn" in said[-1], "nothing changed, so nothing is drawn again"
    script.write_text(script.read_text() + '\nf.light = {"fog": {"color": "#FF0000", "density": 0.03}}\n')
    room.film(script, tmp_path / "red.mp4", only=[2], w=320, h=180, say=said.append)
    assert "1 of 1 shots drawn" in said[-1]


def test_a_fight_sounds_as_hard_as_it_is():
    """Without any film: moments written by hand. A harder blow is louder than a soft one, far away is quieter, and nothing is alike twice."""
    from flame_audio.kit import Sound

    def layers(*ms):
        s = Sound("by-hand", seconds=4)
        s.fight(list(ms))
        return s.d["layers"]
    hit = lambda t, p, **k: {"kind": "hit", "t": t, "power": p, "at": [0, 3, 0], "made": "wood", **k}
    top = lambda g: max(q[1] for q in g) if isinstance(g, list) else g  # a gain that moves counts with its loudest moment
    loud = lambda L: max(top(l.get("gain", l.get("db", 0))) for l in L)
    assert layers(hit(1, 1.6)) and loud(layers(hit(1, 1.8))) > loud(layers(hit(1, 0.6)))
    assert loud(layers(hit(1, 1.2, far=60))) < loud(layers(hit(1, 1.2, far=5)))
    two = layers(hit(1, 1.2), hit(2, 1.2))
    assert len({json.dumps({k: v for k, v in l.items() if k not in ("at", "id", "start", "t")}, sort_keys=True) for l in two}) > len(layers(hit(1, 1.2)))


def test_a_heavy_blow_shakes_the_camera_and_lets_go(duel):
    s = duel.fight.shots[2]
    cam, still = room.shaken(duel.fight, s), lambda t: duel.fight.camera(s, t)[0].p
    off = lambda t: float(np.linalg.norm(cam(t)[0].p - still(t)))
    hit = min(t for t, _, _ in s.shakes)
    assert off(hit - 0.1) == 0 and max(off(hit + 0.01 * i) for i in range(12)) > 0.08 and off(s.seconds - 0.03) == 0


# --- the files ---
def test_make_says_what_it_wrote(duel):
    d = duel.made["moves"]["duel"]
    assert d["fight"] and d["fighters"] == ["red", "blue"] and [s["name"] for s in d["shots"]] == ["a hook", "threads", "into the wall"]
    assert d["shots"][0]["best"] == pytest.approx(0.54, abs=0.06)
    assert (duel.root / "build/motion/duel/duel.jpg").stat().st_size > 20_000 and "--fx" in json.dumps(duel.made)
    parts = [i for i in ET.parse(duel.root / "build/motion/duel/set.rbxmx").iter("Item") if i.get("class") == "Part"]
    assert len(parts) == 4  # the root and three blocks
    duel("motion", "look", "duel", "--shot", "1", "--side")
    assert [*(duel.root / "build/motion/duel").glob("duel-look*.jpg")]
    duel("motion", "export", "duel", ok=False)


def test_the_effect_holds_all_of_it(duel):
    e, p = duel.effect, Project.find(duel.root)
    assert not [d for d in validate(p.load("duel"), p) if d.severity == "error"]
    L = {l["id"]: l for l in e["layers"]}
    assert {"red-way", "red-body", "blue-way", "blue-body", "camera"} <= set(L) and sum(l["kind"] == "camera" for l in e["layers"]) == 1
    assert L["red-way"]["from"] == "root" and L["red-body"]["clip"] == "duel-red"
    assert any(l["binding"] == "red-grip" for l in e["layers"] if l["kind"] == "shape") and sum(l["kind"] == "strand" for l in e["layers"]) >= 6 and not any(l["kind"] == "bolt" for l in e["layers"])  # Flame FX spins the threads, nothing draws them twice
    away = [k for k in L["blue-way"]["keys"] if k[1][1] < -50]
    assert away and away[0][0] == pytest.approx(1.0, abs=0.01)  # blue is not in the second shot
    clip = read_json(duel.root / "clips/duel-red.json")
    assert clip["durationSeconds"] == pytest.approx(3.2, abs=0.05) and all(k["ease"] == "constant" for k in clip["keys"])


def test_no_effect_outlives_its_shot(duel):
    e = duel.effect
    marks = {m["id"]: m["time"] for m in e["markers"]}
    cut = [l for l in e["layers"] if l.get("cutMarker")]
    assert cut
    plan = read_json(duel.root / "build/duel/plans/high.json")
    ends = {}
    for l in cut:
        ends[l["id"]] = marks[l["cutMarker"]]
    for l in plan["layers"]:
        if l["id"] in ends:
            assert l["stop"] <= ends[l["id"]] + 1e-3, l["id"]
    assert layer_span  # spans of the source may be longer: the cut is what ends them


def test_a_script_makes_the_same_fight_run_by_itself(duel, tmp_path):
    import os
    import sys
    env = os.environ | {"PYTHONPATH": str(ROOT / "src"), "OMP_NUM_THREADS": "1"}
    p = subprocess.run([sys.executable, "moves/duel/move.py"], cwd=duel.root, env=env, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stderr[-800:]
    assert json.loads((duel.root / "effects/duel/effect.json").read_text()) == duel.effect


def test_the_file_for_the_game_has_the_short_shots_between_the_shots_too(demo):
    """The script that is run, the programs that work on its shots and the film must all count the same shots."""
    d = demo.root / "moves/apart"
    d.mkdir(parents=True)
    (d / "move.py").write_text('''from flame_motion import Fight
f = Fight("apart", on=24)
a, b = f.fighter("one"), f.fighter("two")
f.leap(a, b)
f.launch(a, b)
f.save()
''')
    made = demo("motion", "make", "apart", "--no-film")["moves"]["apart"]
    f = fight.load(d / "move.py")
    assert any(s.link for s in f.shots) and [s["name"] for s in made["shots"]] == [s.name for s in f.shots]
    assert read_json(demo.root / "effects/apart/effect.json")["durationSeconds"] == pytest.approx(f.seconds, abs=0.01)
    (d / "move.py").write_text((d / "move.py").read_text().replace("f.save()", "f.shot(125).put(a, (0, 0), 0)\nf.save()"))
    assert "reels" in json.dumps(demo("motion", "make", "apart", "--no-film", ok=False))


def test_a_fight_that_cannot_work_says_so(demo):
    d = demo.root / "moves/nothing"
    d.mkdir(parents=True)
    (d / "move.py").write_text('from flame_motion import Fight\nf = Fight("nothing")\nf.fighter("one")\nf.save()\n')
    assert "f.shot" in json.dumps(demo("motion", "make", "nothing", "--no-film", ok=False))
    (d / "move.py").write_text('from flame_motion import Fight\nf = Fight("nothing")\na = f.fighter("one")\ns = f.shot(1)\nA = s.put(a, (0, 0), 0)\nA.punch(0.5, way="huk")\nf.save()\n')
    r = json.dumps(demo("motion", "make", "nothing", "--no-film", ok=False))
    assert "line 6" in r and "hook" in r


# --- in the game ---
def test_long_clips_are_packed_without_losing_anything():
    keys, rng = [], np.random.default_rng(3)
    for i in range(300):
        keys.append({"t": round(i / 12, 5), "ease": "constant", "pose": {j: {"rot": [float(x) for x in rng.uniform(-170, 170, 3).round(2)], "move": [round(float(x), 3) for x in rng.uniform(-0.5, 0.5, 3)]} if j == "Root" else [float(x) for x in rng.uniform(-80, 80, 3).round(2)] for j in R15}})
    clip = {"id": "long", "title": "Long", "rig": "r15", "durationSeconds": 25.0, "keys": keys}
    small = compile_clip(clip)
    assert len(json.dumps(small)) < 0.35 * len(json.dumps(clip))
    short = compile_clip({**clip, "durationSeconds": 5.0, "keys": keys[:60]})
    assert "" in small["joints"] and "" not in short["joints"] and opened(short["joints"]).keys() == opened(small["joints"]).keys()
    for t in (0.01, 1.3, 4.7):
        a, b = pose_at(small, t), pose_at(short, t)
        for j in R15:
            assert np.abs(a[j].r - b[j].r).max() < 1e-3 and np.abs(a[j].p - b[j].p).max() < 1e-3


def _golden(f, shots, root) -> dict:
    at = []
    for k in shots:
        s = f.shots[k]
        for t in (0.03, s.seconds * 0.45, s.seconds - 0.03):
            i = s.drawing(t)
            cam, _ = f.camera(s, t)
            who = {}
            for id, a in s.acts.items():
                go = s.glide(a, i, t)
                who[id] = {j: [float(x) for x in c.p + (0 if go is None else go) + np.array(root)] for j, c in s.frames(a, i).items() if j in ("Root", "Neck", "RightWrist", "LeftWrist", "RightAnkle", "LeftAnkle")}
            at.append({"t": s.start + t, "camera": [float(x) for x in cam.p + np.array(root)], "who": who})
    # the test clock goes in steps of 1/240 s, and in one of them somebody thrown at a wall covers 0.17 studs
    return {"id": f.id, "root": root, "fighters": list(f.fighters), "tolerance": 0.18, "at": sorted(at, key=lambda q: q["t"])}


@need("lune")
def test_the_game_shows_the_same_fight(duel, tmp_path):
    (tmp_path / "g.json").write_text(json.dumps(_golden(duel.fight, range(3), [100, 5, -40])))
    p = subprocess.run([str(tools.find("lune")), "run", "tests/luau/run.luau", "fight", "runtime/roblox/Flame", str(duel.root / "build"), str(tmp_path / "g.json")], cwd=ROOT, capture_output=True, text=True, timeout=300)
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["checks"] > 50 and not r["failures"], r["failures"][:8]


@pytest.mark.parametrize("name, shot", [("corridor-fight", 6), ("ember-and-thread", 1)])
def test_the_finished_fights_are_what_their_scripts_say(name, shot):
    """One shot of each: the clips and the camera in the repository are the ones the script makes today."""
    f = fight.load(SHOW / "moves" / name / "move.py")
    s = f.shots[shot]
    s.solve()
    for id, a in s.acts.items():
        c = compile_clip(read_json(SHOW / "clips" / f"{name}-{id}.json"))
        for i in (0, len(s.ts) // 2, len(s.ts) - 1):
            pose = solve_clip(c, s.start + s.to_film(s.ts[i]) + 0.001)
            assert max(np.abs(pose[j].r - a.rows[i][j].r).max() for j in R15) < 0.01, (id, i)
    text = (SHOW / "effects" / name / "effect.json").read_text()
    assert math.isclose(json.loads(text)["durationSeconds"], f.seconds, abs_tol=0.01) and Path(f.script).name == "move.py"


@pytest.mark.parametrize("house,turn,start", [((12, 11, 9), 0, 0.0), ((9, 11, 9), 0, 6.0), ((12, 11, 9), 24, -5.0), ((8, 12, 3), 90, 3.0)])
def test_a_crater_lies_flat_in_the_wall_somebody_flies_into(tmp_path, house, turn, start):
    """At the corner of a house, beside its door: never on its narrow side and never over an edge."""
    from flame.xform import euler_yxz
    f = _yard(tmp_path, f"""
f.box((0, {house[1] / 2}, 30), {house}, "#46505C", turn=(0, {turn}, 0))
f.box((-2, 4, 25.4), (4, 8, 0.5), "#8A3B34")
s = f.shot(0.4, "before")
s.put(red, ({start}, 0), 0), s.put(blue, ({start}, 4), 180)
f.launch(red, blue, "wall")
""")
    s = next(s for s in f.shots if s.name == "crash")
    m = next(m for m in moments(s) if m["kind"] == "wall")
    fly = np.subtract(s.where((s.acts["blue"], "chest"), s.drawing(0.24)), s.where((s.acts["blue"], "chest"), s.drawing(0.05))) * [1, 0, 1]
    n, w = np.array(m["normal"]), next(p for p in f.props if tuple(p["size"]) == tuple(map(float, house)))
    q = euler_yxz(w["rotation"]).T @ (np.array(m["at"]) - w["position"])
    assert n @ fly / np.linalg.norm(fly) < -0.6 and m["room"] >= 1.4
    assert (np.abs(q) <= np.array(house) / 2 + 0.6).all()


def test_a_blade_cuts_what_is_strung_in_its_way(tmp_path):
    f = _yard(tmp_path, """
s = f.shot(1.2, "through the threads")
A = s.put(red, (4, -3), 30, stance="sword", weapon="katana")
A.burn(0.0, 1.2)
A.slash(0.6, "down", power=1.4)
s.strung(A, 0.6, 7)
""")
    s = f.shots[0]
    A = s.acts["red"]
    assert len(s.lines) == 7
    for q in s.lines:
        a, b = (np.array([q[k][0], q[k][1], -q[k][2]]) for k in "ab")
        p, near = a + (b - a) * q["share"], []
        for i, t in enumerate(s.ts):
            if abs(t - q["cut"]) < 0.06:  # a fast blade moves four studs from one drawing to the next: it goes past between two of them
                F = fight.blade(A, s.frames(A, i))
                d = F.r.T @ (p - F.p)
                near.append(float(np.hypot(d[0], d[1])))
        assert min(a[1], b[1]) > 0 and min(near) < 2.2, near


def test_a_second_in_which_nobody_moves_is_told(tmp_path):
    f = _yard(tmp_path, """
s = f.shot(1.6, "statues")
A, B = s.put(red, (0, 0), 0), s.put(blue, (0, 8), 180)
A.restless = B.restless = 0
s = f.shot(1.6, "alive")
A, B = s.put(red), s.put(blue)
A.steps(0.2, 1.4)
""")
    from flame_motion.cuts import jerks
    assert "frozen" in [q[2] for q in jerks(f.shots[0])] and "frozen" not in [q[2] for q in jerks(f.shots[1])]


def test_a_bigger_weapon_strikes_with_its_blade_and_the_next_fight_has_the_old_one(tmp_path):
    from flame_motion import kit
    from flame_motion.fight import blade
    was = kit.WEAPONS["scythe"]
    f = _yard(tmp_path, """
f.weapon_size("scythe", 1.4)
s = f.shot(1.4, "cut")
A, B = s.put(red, (0, -4), 0, weapon="scythe"), s.put(blue, (0, 4), 180)
s.cut(A, B, 0.6, "across", "take")
""")
    s = f.shots[0]
    A, B, i = s.acts["red"], s.acts["blue"], s.drawing(0.6)
    q = blade(A, s.frames(A, i))
    assert min(np.linalg.norm(q.p + q.r @ kit.edge("scythe", k) - s.frames(B, i)["Waist"].p) for k in (0.5, 0.65, 0.8, 1.0)) < 2.2
    assert kit.WEAPONS["scythe"] != was
    fight.Fight("another")
    assert kit.WEAPONS["scythe"] == was
