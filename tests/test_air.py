"""Fog, light and smoke for a whole place: the package `flame air` writes, and its runtime against the simulated Roblox (not Studio)."""
import json
import subprocess

import pytest
from conftest import ROOT, Flame, need

from flame import air, tools


@pytest.fixture(scope="module")
def packed(tmp_path_factory):
    root = tmp_path_factory.mktemp("air")
    (root / "flame.json").write_text('{"flameProject": 1}')
    r = Flame(root)("air", "--dev", "--out", root / "FlameAir")
    assert r["rojo"]["state"] in ("built", "not checked"), r["rojo"]
    return root


def test_the_package_has_everything_to_import(packed):
    out = packed / "FlameAir"
    assert (out / "Flame/VFX/Air.luau").is_file() and (out / "FlameAir.client.luau").is_file() and any((out / "FlameLocalArt/flame-air").iterdir())
    tree = json.loads((out / "default.project.json").read_text())["tree"]
    tags = [t for q in tree["Workspace"]["Street"].values() if isinstance(q, dict) for t in [*q.get("$properties", {}).get("Tags", []), *q.get("Light", {}).get("$properties", {}).get("Tags", [])]]
    assert {"FlameFog", "FlameLight", "FlameSmoke"} <= set(tags)
    text = (out / "README.md").read_text()
    assert all(f"`{t}`" in text for t in ("FlameFog", "FlameLight", "FlameShafts", "FlameSmoke")) and all(f"`{k}`" in text for k in air.KINDS)
    d = json.loads((packed / "effects/flame-air/effect.json").read_text())
    assert {"fog", "beam", "cone", "shaft-1", "shaft-2", *air.KINDS} <= {l["id"] for l in d["layers"]}  # the names the runtime asks for


@need("lune")
def test_it_runs_from_tags(packed):
    p = subprocess.run([str(tools.find("lune")), "run", "tests/luau/run.luau", "air", "runtime/roblox/Flame", str(packed / "build")], cwd=ROOT, capture_output=True, text=True, timeout=300)
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["checks"] > 50 and not r["failures"], r["failures"]
