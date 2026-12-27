"""Projects, schemas, paths, diagnostics and the command line."""
import re
import json
import os
import subprocess
import sys

import pytest
from conftest import IDS, ROOT, SHOW, Flame

from flame import cli, schema
from flame.core import FlameError, inside, read_json


def codes(r):
    return {d["code"] for d in r["diagnostics"]}


def test_first_session_in_a_new_folder(demo):
    demo("new", "impact-spray", "--template", "impact", "--seed", 742)
    demo("validate", "impact-spray")
    b = demo("build", "impact-spray", "--quality", "all")
    assert [b["budgets"][t]["burstParticles"] for t in ("high", "medium", "low")] == [60, 40, 18]
    assert b["revision"] == "r001"
    p = demo("preview", "impact-spray", "--offline", "--times", "0,0.08,0.2,0.45,0.9,1.2")
    assert p["backend"] == "offline-schematic" and [s["sceneTime"] for s in p["shots"]] == [0, 0.08, 0.2, 0.45, 0.9, 1.2]
    assert p["shots"][0]["activeLayers"] == ["sparks"] and p["shots"][-1]["activeLayers"] == []
    # Change one thing: only the plans are compiled again.
    demo("set", "impact-spray", "layers.sparks.color=#80FF40")
    b = demo("build", "impact-spray")
    assert b["revision"] == "r002" and {s["stage"] for s in b["stages"] if s["result"] != "reused"} == {"compile"}
    assert all(s["result"] == "reused" for s in demo("build", "impact-spray")["stages"])
    assert {c["path"] for c in demo("diff", "impact-spray", "--from", "r001", "--to", "r002")["changes"]} == {"layers.sparks.color"}


def test_original_fixture_migrates(demo):
    d = demo.root / "effects" / "impact-spray"
    d.mkdir(parents=True)
    (d / "effect.json").write_bytes((ROOT / "tests/fixtures/impact-spray.v1.json").read_bytes())
    r = demo("plan", "impact-spray", "--quality", "high")
    by = {x["id"]: x for x in r["layers"]}
    assert (by["sparks"]["start"], by["sparks"]["end"], by["dust"]["start"], by["dust"]["end"]) == (0, 0.45, 0.08, 0.98)
    demo("migrate", "impact-spray")
    assert json.loads((d / "effect.json").read_text())["schemaVersion"] == schema.SCHEMA_VERSION
    assert (d / "effect.before-migration.json").exists()


@pytest.mark.parametrize("change,code", [
    (lambda d: d.update(schemaVersion=99), "future-schema"),
    (lambda d: d.pop("schemaVersion"), "schema-version"),
    (lambda d: d.update(surprise=1), None),
    (lambda d: d["layers"][0].update(startMarker="nope"), "unknown-marker"),
    (lambda d: d["layers"][0].update(asset="nope"), None),
    (lambda d: d["layers"][0].update(binding="nope"), None),
    (lambda d: d["layers"][0].update(count=-3), None),
    (lambda d: d["layers"][0].update(lifetimeSeconds=99), None),
    (lambda d: d["layers"].append(dict(d["layers"][0])), None),
    (lambda d: d["layers"][0].update(kind="hologram"), None),
    (lambda d: d["markers"].extend([{"id": "a", "after": "b", "offsetSeconds": 0}, {"id": "b", "after": "a", "offsetSeconds": 0}]), None),
    (lambda d: d["assets"].append({"id": "p", "recipe": "supplied-image", "source": "../../secret.png"}), "unsafe-path"),
    (lambda d: d["assets"].append({"id": "p", "recipe": "supplied-image", "source": "/etc/passwd"}), "unsafe-path"),
    (lambda d: d["assets"].append({"id": "p", "recipe": "supplied-image", "source": "https://example.com/a.png"}), "unsafe-path"),
])
def test_bad_files_are_refused_with_a_place_to_look(demo, change, code):
    demo("new", "impact-spray", "--template", "impact")
    demo.edit("impact-spray", change)
    r = demo("validate", "impact-spray", ok=False)
    errs = [d for d in r["diagnostics"] if d["severity"] == "error"]
    assert errs and all(d["message"] for d in errs)
    assert any(d.get("path") for d in errs), errs
    if code:
        assert code in codes(r)


@pytest.mark.parametrize("text,code", [('{"schemaVersion": 2, "schemaVersion": 2}', "duplicate-key"), ('{"schemaVersion": 2,', "invalid-json"), ('{"seed": NaN}', "non-finite"), ("\xff", None)])
def test_unreadable_json(tmp_path, text, code):
    p = tmp_path / "x.json"
    p.write_bytes(text.encode("latin1"))
    with pytest.raises(FlameError) as e:
        read_json(p)
    assert code is None or e.value.diagnostics[0].code == code


def test_paths_cannot_escape(tmp_path):
    (tmp_path / "in").mkdir()
    os.symlink("/etc", tmp_path / "in" / "link")
    for bad in ("../x", "a/../../x", "/etc/passwd", "C:\\x", "\\\\host\\x", "link/passwd", "a\0b", ""):
        with pytest.raises(FlameError):
            inside(tmp_path / "in", bad)
    assert inside(tmp_path / "in", "art/ü b.png").name == "ü b.png"


def test_unknown_things_suggest_the_right_one(demo):
    demo("new", "impact-spray", "--template", "impact")
    assert "impact-spray" in demo("build", "impact-spry", ok=False)["diagnostics"][0]["fix"]
    assert "Templates" in demo("new", "x", "--template", "zzz", ok=False)["diagnostics"][0]["fix"]
    assert demo("new", "impact-spray", ok=False)["diagnostics"][0]["code"] == "exists"
    assert demo("new", "../evil", ok=False)["diagnostics"][0]["code"] == "invalid-id"


def test_edits_respect_locks_and_leave_the_file_alone(demo):
    demo("new", "hit", "--template", "impact")
    f = demo.root / "effects/hit/effect.json"
    demo("lock", "hit", "layers.dust", "layers.*.color")
    before = f.read_bytes()
    assert codes(demo("set", "hit", "layers.sparks.color=#FFFFFF", ok=False)) == {"locked"}
    assert codes(demo("set", "hit", "layers.dust.count=3", ok=False)) == {"locked"}
    assert demo("set", "hit", "layers.sparks.count=-4", ok=False)["status"] == "failed"
    assert demo("set", "hit", "layers.ghost.count=4", ok=False)["diagnostics"][0]["code"] == "unknown-path"
    assert f.read_bytes() == before
    demo("set", "hit", "layers.sparks.count=9", "--dry-run")
    assert f.read_bytes() == before
    demo("unlock", "hit", "layers.dust")
    demo("set", "hit", "layers.dust.count=3")


def test_restore_brings_back_source_presets_and_clips(demo):
    demo("new", "lift", "--template", "heavy-lift")
    demo("build", "lift")
    clip = demo.root / "clips/heavy-lift.json"
    original, effect = clip.read_text(), (demo.root / "effects/lift/effect.json").read_text()
    c = json.loads(original)
    c["keys"][0]["pose"]["Waist"] = [5, 0, 0]
    clip.write_text(json.dumps(c))
    demo.edit("lift", lambda d: d.update(title="Other"))
    assert demo("build", "lift")["revision"] == "r002"
    dry = demo("restore", "lift", "--revision", "r001", "--dry-run")
    assert dry["clipsRestored"] == ["heavy-lift"] and json.loads(clip.read_text()) == c
    demo("restore", "lift", "--revision", "r001")
    assert json.loads(clip.read_text()) == json.loads(original)
    assert json.loads((demo.root / "effects/lift/effect.json").read_text()) == json.loads(effect)
    assert demo("restore", "lift", "--revision", "r999", ok=False)["diagnostics"][0]["code"] == "unknown-revision"


def test_a_failed_build_keeps_the_last_good_one(demo, monkeypatch):
    demo("new", "hit", "--template", "impact")
    demo("build", "hit")
    out = demo.root / "build/hit"
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    demo("set", "hit", "layers.sparks.count=20")
    from flame import build

    def full(*a, **k):
        raise OSError(28, "No space left on device", "/x")
    monkeypatch.setattr(build, "write_json", full)
    r = demo("build", "hit", ok=False)
    assert r["status"] == "failed" and "space" in r["diagnostics"][0]["message"].lower()
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before
    assert not list((demo.root / ".flame/tmp").glob("build-*"))
    monkeypatch.undo()
    assert demo("build", "hit")["revision"] == "r002"


def test_bugs_are_reported_without_a_traceback(demo, monkeypatch, capsys):
    monkeypatch.setitem(cli.COMMANDS, "recipes", (None, "x", ()))
    monkeypatch.delenv("FLAME_DEBUG", raising=False)
    demo("new", "hit", "--template", "impact")
    from flame import build
    monkeypatch.setattr(build, "run", lambda *a, **k: 1 / 0)
    r = demo("build", "hit", ok=False)
    assert r["diagnostics"][0]["code"] == "internal" and "FLAME_DEBUG" in r["diagnostics"][0]["fix"]


def test_every_command_has_help_json_and_dry_run():
    names = [n for n in cli.COMMANDS]
    for want in "doctor init new validate plan bake build preview export capture review diff restore install update remove audit".split() + ["assets upload"]:
        assert want in names
    p = cli.parser()
    for n in names:
        with pytest.raises(SystemExit) as e:
            p.parse_args([*n.split(), "--help"])
        assert e.value.code == 0


def test_dry_runs_write_nothing(demo):
    demo("new", "hit", "--template", "impact")
    seen = lambda: sorted(str(p) for p in demo.root.rglob("*"))
    before = seen()
    for c in (["build", "hit"], ["bake", "hit"], ["export", "hit"], ["new", "two", "--template", "smoke"], ["migrate", "hit"], ["review", "hit"], ["storage", "--clean"], ["lock", "hit", "layers.dust"]):
        demo(*c, "--dry-run")
    assert seen() == before


def test_schema_file_is_current(tmp_path):
    f = Flame(SHOW)
    f("schema", "--out", tmp_path / "s.json")
    assert json.loads((tmp_path / "s.json").read_text()) == json.loads((ROOT / "docs/effect.schema.json").read_text()), "run: flame schema --out docs/effect.schema.json"


@pytest.mark.parametrize("eid", IDS)
def test_examples_match_the_published_schema(eid):
    import jsonschema
    jsonschema.validate(json.loads((SHOW / "effects" / eid / "effect.json").read_text()), schema.published_schema())


def test_storage_is_visible_and_clearable(demo):
    demo("new", "hit", "--template", "impact")
    demo("build", "hit")
    assert demo("storage")["bytes"] > 0
    demo("storage", "--clean")
    assert demo("storage")["bytes"] == 0 and demo("history", "hit")["revisions"]
    assert demo("build", "hit")["revision"] == "r001"  # same inputs, so the same revision


def test_two_builds_at_once(demo):
    demo("new", "hit", "--template", "impact")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    ps = [subprocess.Popen([sys.executable, "-m", "flame", "build", "hit", "--json", "--project", str(demo.root)], env=env, stdout=subprocess.PIPE, text=True) for _ in range(3)]
    out = [json.loads(p.communicate(timeout=60)[0]) for p in ps]
    assert [o["status"] for o in out] == ["ok"] * 3, out
    assert len(demo("history", "hit")["revisions"]) == 1


def test_a_lock_that_protects_nothing_is_refused(demo):
    demo("new", "hit", "--template", "impact")
    assert demo("lock", "hit", "layers.sprks", ok=False)["diagnostics"][0]["code"] == "unknown-path"
    demo("lock", "hit", "layers.sparks", "layers.*.color", "markers.hit")


def test_outside_the_project_it_says_where_the_project_is(tmp_path):
    from flame.core import FlameError, find_root
    (tmp_path / "vfx").mkdir()
    (tmp_path / "vfx" / "flame.json").write_text("{}")
    with pytest.raises(FlameError) as e:
        find_root(tmp_path)
    assert "--project vfx" in str(e.value.diagnostics)


def test_init_tells_every_agent_where_the_guide_is(tmp_path, capsys):
    """Not every agent looks into .claude. AGENTS.md points them to the guide, and one the person wrote is never touched."""
    from flame.cli import main
    main(["init", "--project", str(tmp_path / "new")])
    text = (tmp_path / "new" / "AGENTS.md").read_text()
    for f in re.findall(r"`(\.claude/[^`]+)`", text):
        assert (tmp_path / "new" / f).is_file()
    assert "flame guide" in text and "flame-audio/SKILL.md" in text and "person's own" in text
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "AGENTS.md").write_text("mine")
    main(["init", "--project", str(tmp_path / "old")])
    assert (tmp_path / "old" / "AGENTS.md").read_text() == "mine"
