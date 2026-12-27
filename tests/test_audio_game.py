"""Flame Audio in a project and in a game: commands, versions, licences, the library, the critic and the Roblox pack. No Studio here."""
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest
from conftest import ROOT, Flame, need

from flame import tools
from flame_audio import files, game
from flame_audio.synth import RATE

HIT = '''from flame_audio import Sound
s = Sound("{id}", 1.4, space="outdoor")
hit = s.event("hit", 0.2)
s.impact(hit, size={size}, debris=False)
s.save()
'''


def script(f, sid, size=2.0):
    p = f.root / "sounds" / sid / "sound.py"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(HIT.format(id=sid, size=size))


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """One small game with a bit of everything, packed once."""
    f = Flame(tmp_path_factory.mktemp("game") / "my game")
    f("init")
    script(f, "boom")
    t = np.arange(int(8 * RATE)) / RATE  # a plain beat at 120, made here so nobody else owns it
    beat = np.zeros(len(t))
    for i in range(16):
        k = int(i * 0.5 * RATE)
        n = min(len(t) - k, 9000)
        beat[k:k + n] += np.sin(2 * np.pi * (60 if i % 4 else 90) * t[:n]) * np.exp(-t[:n] * 25)
    files.write(f.root / "beat.wav", np.stack([beat, beat], 1) * 0.5)
    f("audio", "import", f.root / "beat.wav", "--licence", "own", "--author", "me")
    (f.root / "sounds/game.json").write_text(json.dumps({
        "sounds": {"boom": {"takes": 3}}, "materials": {"grass": ["step"], "stone": ["step", "land"]}, "interface": {"kinds": ["hover", "press"]},
        "engines": {"kart": {"idle": 1200, "redline": 5000, "wind": False, "road": False}}, "zones": {"woods": {"place": "forest", "seconds": 6}},
        "music": {"theme": {"file": "audio/beat.wav", "bpm": 120}}}))
    f.pack = f("audio", "export")
    return f


def pack(f):
    return f.root / "build" / "audio-pack"


# --- the project ---
def test_start_make_change_and_go_back(demo):
    r = demo("audio", "start", "slam", "--seconds", "1.5")
    assert (demo.root / "sounds/slam/sound.py").is_file() and "make slam" in r["nextAction"]
    script(demo, "slam", 2)
    a = demo("audio", "make", "slam")
    script(demo, "slam", 4)
    b = demo("audio", "make", "slam")
    assert (a["version"], b["version"]) == (1, 2) and (demo.root / "build/audio/slam/slam.wav").is_file()
    demo("audio", "versions", "slam", "--restore", "1")
    assert "size=2" in (demo.root / "sounds/slam/sound.py").read_text()
    assert demo("audio", "make", "slam")["cache"]["made"] == 0


def test_a_broken_script_says_which_line(demo):
    script(demo, "bad")
    p = demo.root / "sounds/bad/sound.py"
    p.write_text(p.read_text().replace("s.impact(", "s.impcat("))
    r = demo("audio", "make", "bad", ok=False)
    assert "impact" in json.dumps(r["diagnostics"]) and "line 4" in json.dumps(r["diagnostics"])


def test_takes_and_layers_can_be_written(demo):
    script(demo, "hit")
    demo("audio", "render", "hit", "--takes", "3", "--format", "ogg")
    got = list((demo.root / "build/audio/hit").rglob("*.ogg"))
    assert len(got) == 3 and len({p.read_bytes() for p in got}) == 3


# --- who owns what ---
def test_dice_are_ranked_alone_and_in_the_mix(demo):
    script(demo, "duo")
    with open(demo.root / "sounds/duo/sound.py", "a") as f:
        f.write("\ns.roar(0.1, 0.8, size=6)\ns.save()\n")
    r = demo("audio", "takes", "duo", "roar", "-n", "3")
    assert len(r["takes"]) == 4 and sum(t["now"] for t in r["takes"]) == 1 and all({"is", "inTheMix", "wrong"} <= set(t) for t in r["takes"])


def test_help_answers_for_everything_a_script_can_say(demo):
    for n in ("Sound", "layer", "bus", "mix", "sources", "processors", "roar", "strike", "lowpass"):
        demo("audio", "blocks", n)


def test_candidates_can_be_tried_without_a_sound_of_their_own(demo):
    r = demo("audio", "try", "impact(size=3, material='ice')", "strike material=steel size=0.4", "charge(0, 0.8, mood='dark'); burst(0.8)", "say('hey', who='man')")
    assert [t["n"] for t in r["tried"]] == [1, 2, 3, 4] and all(t["heardAs"] and Path(t["file"]).is_file() for t in r["tried"])
    assert abs(r["tried"][0]["peakAt"]) < 0.15 and r["tried"][2]["peakAt"] > 0.6
    assert (demo.root / "build/audio/try/try.jpg").is_file() and not (demo.root / "sounds/try").exists()
    assert "impact" in json.dumps(demo("audio", "try", "impcat(size=3)", ok=False)["diagnostics"])
    assert "until" in json.dumps(demo("audio", "try", "charge()", ok=False)["diagnostics"])


def test_the_same_sound_is_the_same_file(tmp_path):
    x = np.random.default_rng(1).standard_normal((RATE // 2, 2)) * 0.1
    for e in (".ogg", ".mp3", ".m4a"):
        assert files.write(tmp_path / f"a{e}", x).read_bytes() == files.write(tmp_path / f"b{e}", x).read_bytes()


def test_several_sounds_in_one_go(demo):
    script(demo, "one", 1)
    script(demo, "two", 1)
    demo("audio", "make", "one", "two", "--no-film")
    assert all((demo.root / f"build/audio/{i}/{i}.wav").is_file() for i in ("one", "two"))


def test_nothing_without_a_licence_gets_into_a_game(demo):
    x = np.random.default_rng(1).standard_normal((RATE, 2)) * 0.1
    files.write(demo.root / "found.wav", x)
    demo("audio", "import", demo.root / "found.wav")  # nobody said whose it is
    p = demo.root / "sounds/noise/sound.py"
    p.parent.mkdir(parents=True)
    p.write_text('from flame_audio import Sound\ns = Sound("noise", 1)\ns.layer("a", "recording", 0, 1, file="audio/found.wav")\ns.save()\n')
    demo("audio", "make", "noise")
    (demo.root / "sounds/game.json").write_text(json.dumps({"sounds": {"noise": {}}}))
    r = demo("audio", "export", ok=False)
    assert "found.wav" in json.dumps(r["diagnostics"]) and not (pack(demo) / "FlameSounds.luau").exists()
    demo("audio", "import", demo.root / "found.wav", "--licence", "cc-by", "--author", "Ada", "--source", "https://example.com/a")
    demo("audio", "export")
    assert "Ada" in (pack(demo) / "CREDITS.md").read_text()


# --- the pack ---
def test_the_pack_is_complete_and_within_the_limits(made):
    d = json.loads((pack(made) / "pack.json").read_text())
    assert {"boom", "step-grass", "land-stone", "ui-press", "woods-bed"} <= set(d["sounds"])
    for name in d["files"]:
        f = next((pack(made) / "sounds").glob(name + ".*"))
        x, about = files.read(f)
        assert f.stat().st_size < 20 * 2 ** 20 and 0.03 < len(x) / RATE < 420 and 0.05 < np.abs(x).max() <= 1.0, name
    assert len(list((pack(made) / "sounds").iterdir())) == len(d["files"])
    text = (pack(made) / "INSTALL.md").read_text()
    assert "Flame has uploaded nothing" in text and "not yet" in text


def test_packed_loops_have_no_seam(made):
    d = json.loads((pack(made) / "pack.json").read_text())["sounds"]
    loops = [n for n, s in d.items() if s["loop"]]
    assert loops
    for n in loops:
        x = files.read(pack(made) / "sounds" / f"{d[n]['files'][0]}.ogg")[0]
        x = x.reshape(len(x), -1)
        step = np.percentile(np.abs(np.diff(x[:, 0])), 99.9)
        assert np.abs(x[0] - x[-1]).max() < 3 * step, n


def test_exporting_again_makes_nothing_again(made):
    before = {p.name: p.stat().st_mtime_ns for p in (pack(made) / "sounds").iterdir()}
    r = made("audio", "export")
    assert {p.name: p.stat().st_mtime_ns for p in (pack(made) / "sounds").iterdir()} == before or r["madeAgain"] == 0


def test_asset_ids_are_kept_and_go_stale(made):
    (made.root / "ids.txt").write_text("boom-1 1234567890\nboom-2.ogg: rbxassetid://2234567890\n")
    made("audio", "ids", "--from", made.root / "ids.txt")
    ids = (pack(made) / "FlameSoundIds.luau").read_text()
    assert "1234567890" in ids and "2234567890" in ids and '["boom-3"] = 0' in ids
    assert not made("audio", "ids", "boom-9=1234567", ok=False)["exit"] == 0
    assert not made("audio", "ids", "boom-3=soon", ok=False)["exit"] == 0
    script(made, "boom", 3.0)
    made("audio", "export")
    assert re.search(r'"boom-1"\] = 1234567890,.*changed after', (pack(made) / "FlameSoundIds.luau").read_text())


@need("lune")
def test_ids_typed_into_the_module_are_kept(made):
    f = pack(made) / "FlameSoundIds.luau"
    f.write_text(f.read_text().replace('["boom-3"] = 0', '["boom-3"] = 3234567890'))
    made("audio", "export")
    assert "3234567890" in f.read_text() and "3234567890" in (made.root / "sounds" / "ids.json").read_text()


def test_a_dry_run_writes_nothing(made):
    def files_now():
        return {p: p.read_bytes() for p in made.root.rglob("*") if p.is_file() and not {".flame", "__pycache__"} & set(p.parts)}
    was = files_now()
    for c in (("start", "new-thing"), ("game", "--add", "zones"), ("ids", "boom-1=5555555555"), ("export",), ("feel", "boom", "bigger=0.5"), ("library", "use", "heavy-impact")):
        assert made("audio", *c, "--dry-run")["dryRun"]
    now = files_now()
    assert set(was) == set(now) and not [p for p in was if was[p] != now[p]]


@need("lune")
def test_the_pack_plays_in_a_simulated_client(made):
    p = subprocess.run([str(tools.find("lune")), "run", "tests/luau/run.luau", "audiopack", "runtime/roblox/FlameAudio", str(made.root / "effects"), str(pack(made))], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert p.stdout.strip(), p.stderr[-3000:]
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["checks"] > 60 and not r["failures"], "\n".join(r["failures"][:20])


@need("lune")
def test_the_runtime_in_a_simulated_client(tmp_path):
    p = subprocess.run([str(tools.find("lune")), "run", "tests/luau/run.luau", "audio", "runtime/roblox/FlameAudio", str(tmp_path)], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert p.stdout.strip(), p.stderr[-3000:]
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["checks"] > 300 and not r["failures"], "\n".join(r["failures"][:20])


@need("rojo")
def test_the_pack_is_a_working_rojo_project(made, tmp_path):
    p = subprocess.run([str(tools.find("rojo")), "build", str(pack(made)), "-o", str(tmp_path / "a.rbxm")], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr


# --- game parts ---
def test_every_action_on_every_floor_can_be_written():
    from flame_audio import recipe
    for what in game.SURFACES:
        for m in game.FLOORS:
            d = game.surface(what, m)
            assert d["layers"] and not [q for q in recipe.problems(d) if q.severity == "error"], (what, m)


def test_a_game_can_have_a_real_supercar():
    rows, d = game.engine("super", {"idle": 1000, "redline": 8300, "cylinders": 10, "lead": True})
    rows = dict(rows)
    for q in (*d["pull"], *d["coast"], d["start"]):
        assert any(l["source"] == "revs" and l["params"]["of"] == "v10" for l in rows[q]["layers"]), q
    assert any(l["source"] == "real" and l["params"]["of"] == "shift" for l in rows[d["shift"]]["layers"])
    assert any(l["params"].get("of") == "pop" for l in rows[d["backfire"]]["layers"]) and any(l["params"].get("of") == "squeal" for l in rows[d["skid"]]["layers"])


def test_an_engine_covers_its_range():
    rows, d = game.engine("v8", {"idle": 700, "redline": 7000, "cylinders": 8, "turbo": True})
    assert d["rpm"][0] == 700 and d["rpm"][-1] == 7000 and len(d["pull"]) == len(d["coast"]) == len(d["rpm"]) >= 5
    assert max(b / a for a, b in zip(d["rpm"], d["rpm"][1:])) < 1.7  # close enough to blend
    assert {q for q, _ in rows} == {*d["pull"], *d["coast"], d["wind"], d["road"], d["skid"], d["shift"], d["start"], d["backfire"]}


# --- music somebody else made ---
def test_music_is_measured_not_made(made):
    r = made("audio", "music", "audio/beat.wav")
    assert abs(r["bpm"] - 120) < 1.5 or abs(r["bpm"] - 60) < 1 or abs(r["bpm"] - 240) < 3
    assert "theme" in (pack(made) / "FlameSounds.luau").read_text()


# --- the library and the critic ---
def test_a_library_sound_can_be_found_and_used(demo):
    names = [x["name"] for x in demo("audio", "library")["references"]]
    assert len(names) >= 25
    found = demo("audio", "library", "find", "dragon", "roar")
    assert "roar" in json.dumps(found)
    demo("audio", "library", "use", "heavy-impact", "my-slam", "heavier=0.5")
    assert (demo.root / "sounds/my-slam/sound.py").is_file()
    assert demo("audio", "make", "my-slam", "--no-film")["layers"] > 3


def test_your_own_sound_can_join_the_library(demo):
    script(demo, "slam", 3)
    demo("audio", "make", "slam")
    demo("audio", "library", "save", "slam")
    assert "slam" in [x["name"] for x in demo("audio", "library")["references"]]


def test_a_critic_round_keeps_the_best(demo):
    script(demo, "slam", 3)
    demo("audio", "make", "slam")
    r = demo("audio", "critic", "slam")
    answer = next(demo.root.rglob("answer.json"))
    d = json.loads(answer.read_text())
    assert (answer.parent / "BRIEF.md").is_file()
    assert all(v is None for v in d["scores"].values())  # Flame never fills in a score itself
    d |= {"reviewer": "author", "basis": "read", "scores": {k: 5 for k in d["scores"]}}
    answer.write_text(json.dumps(d))
    demo("audio", "critic", "slam", "--answer", answer)
    assert r["exit"] == 0
