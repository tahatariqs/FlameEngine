"""Export, install, update, remove: other people's files always survive."""
import hashlib
import json
import shutil

import pytest
from conftest import need

from flame import build, delivery
from flame.assets import Builder
from flame.core import FlameError
from flame.project import TIERS, Project


def tree(root):
    return {p.relative_to(root).as_posix(): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture
def game(tmp_path):
    g = tmp_path / "My Game"
    (g / "src").mkdir(parents=True)
    (g / "src/Main.server.luau").write_text("print('mine')\n")
    (g / "default.project.json").write_text(json.dumps({"name": "game", "tree": {"$className": "DataModel", "ServerScriptService": {"$path": "src"}}}, indent=2) + "\n")
    return g


@pytest.fixture
def two(demo):
    demo("new", "hit", "--template", "impact")
    demo("new", "aura", "--template", "ember-aura")
    return demo


@need("rojo")
def test_export_is_a_working_rojo_package(two, tmp_path):
    r = two("export", "hit", "aura", "--out", tmp_path / "pkg")
    assert r["rojo"]["state"] == "built"
    pkg = tmp_path / "pkg"
    assert not (pkg / "Flame/Dev").exists() and not (pkg / "FlameLocalArt").exists() and not (pkg / "Flame/Motion").exists()
    assert "not-uploaded" in {d["code"] for d in r["diagnostics"]}
    assert 'Flame.Play("hit"' in (pkg / "usage/hit.client.luau").read_text()
    dev = two("export", "hit", "--dev", "--out", tmp_path / "dev")
    assert dev["rojo"]["state"] == "built" and (tmp_path / "dev/Flame/Dev").exists() and list((tmp_path / "dev/FlameLocalArt/hit").glob("*.luau"))
    other = tmp_path / "other"
    other.mkdir()
    (other / "notes.txt").write_text("x")
    assert two("export", "hit", "--out", other, ok=False)["status"] == "conflict" and (other / "notes.txt").exists()


def test_install_update_remove(two, game):
    start = tree(game)
    r = two("install", "hit", "--into", game, "--dry-run")
    assert tree(game) == start and "FlameEffects" in r["mappingDiff"]
    r = two("install", "hit", "--into", game)
    assert r["mapping"] == "not applied" and tree(game)["default.project.json"] == start["default.project.json"]
    r = two("install", "hit", "--into", game, "--map")
    assert r["mapping"] == "applied" and json.loads((game / "default.project.json").read_text())["tree"]["ServerScriptService"] == {"$path": "src"}
    done = tree(game)
    assert two("install", "hit", "--into", game, "--map")["changed"] == 0 and tree(game) == done

    two("install", "aura", "--into", game)
    aura = {k: v for k, v in tree(game).items() if "/aura/" in k}
    two("set", "hit", "layers.sparks.count=33")
    r = two("update", "hit", "--into", game)
    assert {c["path"].split("/")[1] for c in r["changes"]} == {"hit"}
    assert {k: v for k, v in tree(game).items() if "/aura/" in k} == aura

    two("remove", "hit", "--into", game)
    assert (game / "flame/Flame/init.luau").exists() and not (game / "flame/FlameEffects/hit").exists() and {k: v for k, v in tree(game).items() if "/aura/" in k} == aura
    two("remove", "aura", "--into", game)
    assert tree(game).keys() == start.keys() and json.loads((game / "default.project.json").read_text()) == {"name": "game", "tree": {"$className": "DataModel", "ServerScriptService": {"$path": "src"}}}
    assert (two.root / "effects/hit/effect.json").exists()
    assert two("remove", "aura", "--into", game, ok=False)["diagnostics"][0]["code"] == "not-installed"


def test_hand_edits_and_strangers_are_conflicts(two, game):
    two("install", "hit", "--into", game)
    f = game / "flame/FlameEffects/hit/high.luau"
    f.write_text("-- my tweak\n" + f.read_text())
    before = tree(game)
    two("set", "hit", "layers.sparks.count=33")
    for c in (["update", "hit"], ["remove", "hit"]):
        r = two(*c, "--into", game, ok=False)
        assert r["status"] == "conflict" and "high.luau" in r["diagnostics"][0]["message"] and tree(game) == before
    f.write_text(f.read_text().removeprefix("-- my tweak\n"))
    (game / "flame/Flame/VFX/Mine.luau").write_text("return 1\n")
    before = tree(game)
    assert two("update", "hit", "--into", game, ok=False)["status"] == "conflict" and tree(game) == before


def test_a_folder_that_was_already_called_flame(two, game):
    (game / "flame/Flame").mkdir(parents=True)
    (game / "flame/Flame/init.luau").write_text("return 'someone else'\n")
    before = tree(game)
    assert two("install", "hit", "--into", game, ok=False)["status"] == "conflict" and tree(game) == before
    shutil.rmtree(game / "flame")
    (game / "shared/Flame").mkdir(parents=True)
    p = json.loads((game / "default.project.json").read_text())
    p["tree"]["ReplicatedStorage"] = {"$path": "shared"}
    (game / "default.project.json").write_text(json.dumps(p))
    before = tree(game)
    assert two("install", "hit", "--into", game, "--map", ok=False)["status"] == "conflict" and tree(game) == before


@pytest.mark.parametrize("fresh", [True, False])
def test_a_failure_half_way_restores_everything(two, game, fresh):
    p = Project(two.root)
    b = build.run(p, "hit", TIERS, Builder(p, quiet=True))
    pf = game / "default.project.json"
    if not fresh:
        delivery.apply(game, pf, "flame", [b], map_it=True)
        two("set", "hit", "layers.sparks.count=33")
        b = build.run(p, "hit", TIERS, Builder(p, quiet=True))
    before = tree(game)

    def fail(i, row):
        if i == (3 if fresh else 1):
            raise OSError(28, "No space left on device")
    with pytest.raises(OSError):
        delivery.apply(game, pf, "flame", [b], map_it=True, hook=fail)
    assert tree(game) == before
    assert not fresh or not (game / "flame").exists()


@need("rojo")
def test_a_project_rojo_refuses_is_put_back(two, game):
    pf = game / "default.project.json"
    d = json.loads(pf.read_text())
    d["tree"]["Workspace"] = {"$properties": {"Nope": {"Bad": 1}}}
    pf.write_text(json.dumps(d))
    before = tree(game)
    assert two("install", "hit", "--into", game, "--map", ok=False)["diagnostics"][0]["code"] == "rojo-failed"
    assert tree(game) == before


def test_folder_cannot_leave_the_game(two, game):
    assert two("install", "hit", "--into", game, "--folder", "../out", ok=False)["diagnostics"][0]["code"] == "unsafe-path"
    with pytest.raises(FlameError):
        delivery.find_game(str(game / "nowhere"))


def test_studio_commands_never_claim_success(two):
    r = two("install", "hit", "--studio", ok=None)
    assert r["status"] == "needs_studio" and r["exit"] == 3 and r["steps"]
    assert all(len(open(two.root / s if not s.startswith("/") else s).read()) < 199_999 for s in r["scripts"])
    r = two("preview", "hit", "--studio", ok=None)
    assert r["status"] == "needs_studio" and any("until" in s.get("code", "") for s in r["steps"])


def test_studio_pictures_need_a_reported_scene_time(two, tmp_path):
    from PIL import Image
    d = tmp_path / "shots"
    d.mkdir()
    two("build", "hit")
    for n in ("00.100", "00.500"):
        Image.new("RGB", (64, 36), (30, 60, 90)).save(d / f"{n}.png")
    assert two("capture", "hit", "--import", d, ok=False)["status"] == "failed"
    (d / "00.100.json").write_text(json.dumps({"effect": "hit", "revision": "r001", "sceneTime": 0.31, "quality": "high", "view": "player"}))
    r = two("capture", "hit", "--import", d)
    assert [(s["requestedTime"], s["sceneTime"]) for s in r["shots"]] == [(0.1, 0.31)] and "no-scene-time" in {x["code"] for x in r["diagnostics"]}
    two("set", "hit", "layers.sparks.count=30")
    assert two("review", "hit", "--captures", ok=False)["diagnostics"][0]["code"] == "stale-captures"
