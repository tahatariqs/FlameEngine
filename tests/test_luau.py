"""The unmodified Roblox runtime, run headless against simulated instances. These are not Roblox Studio results."""
import json
import re
import shutil
import subprocess

import pytest
from conftest import IDS, ROOT, need

from flame import tools

pytestmark = need("lune")
RUNTIME = "runtime/roblox/Flame"


def suite(name, showcase, extra=None):
    cmd = [str(tools.find("lune")), "run", "tests/luau/run.luau", name, RUNTIME, str(showcase.root / "build"), *([str(extra)] if extra else [])]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=110)
    try:
        r = json.loads(p.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        pytest.fail((p.stdout + p.stderr)[-3000:])
    assert r["checks"] > 0 and not r["failures"], "\n".join(r["failures"][:20])


@pytest.mark.parametrize("name", ["lifecycle", "camera", "motion", "net", "dev"])
def test_runtime(name, showcase):
    suite(name, showcase)


@pytest.mark.parametrize("part", range(4))
def test_every_effect_at_every_tier(part, showcase):
    suite(f"effects:{part}:4", showcase)


def test_python_and_luau_agree(showcase, tmp_path):
    import golden
    plans = {e: json.loads((showcase.root / f"build/{e}/plans/high.json").read_text()) for e in IDS}
    (tmp_path / "golden.json").write_text(json.dumps(golden.golden(plans)))
    suite("parity", showcase, tmp_path / "golden.json")


def test_parity_would_notice_a_difference(showcase, tmp_path):
    import golden
    g = golden.golden({"impact-spray": json.loads((showcase.root / "build/impact-spray/plans/high.json").read_text())})
    g["shake"][1][1] += 0.01
    (tmp_path / "golden.json").write_text(json.dumps(g))
    with pytest.raises(AssertionError):
        suite("parity", showcase, tmp_path / "golden.json")


def test_studio_installer_and_harness(showcase, tmp_path):
    from flame import build, studio
    from flame.assets import Builder
    from flame.project import TIERS, Project
    p = Project(showcase.root)
    a, b = (build.run(p, e, TIERS, Builder(p, quiet=True)) for e in ("impact-spray", "ember-aura"))
    studio.install(a, "impact-spray", None, tmp_path / "a")
    studio.install(b, "ember-aura", None, tmp_path / "b")
    src = tmp_path / "src"
    shutil.copytree(a["out"] / "effect", src / "effect")
    f = src / "effect/high.luau"
    f.write_text(f.read_text() + "-- newer\n")
    newer = {**a, "out": src}
    studio.install(newer, "impact-spray", None, tmp_path / "a2")
    f.write_text(f.read_text() + "-- newest\n")
    (src / "effect/aaa.luau").write_text("return 1\n")
    studio.install(newer, "impact-spray", None, tmp_path / "fail", fail_after=1)
    studio.install(None, "impact-spray", None, tmp_path / "remove-a")
    studio.install(None, "ember-aura", None, tmp_path / "remove-b")
    suite("studio", showcase, tmp_path)


def test_runtime_only_uses_real_roblox_api():
    """Every Enum in the runtime and harness exists in Roblox's published API list."""
    api = json.loads((ROOT / "tests/fixtures/roblox-enums.json").read_text())
    for d in ("runtime", "studio"):
        for f in (ROOT / d).rglob("*.luau"):
            for e, i in re.findall(r"Enum\.(\w+)\.(\w+)", f.read_text()):
                assert e in api["enums"] and (i in api["enums"][e] or i in ("GetEnumItems", "Name")), f"{f.name}: Enum.{e}.{i}"


def test_runtime_never_blocks_on_engine_only_features():
    for f in (ROOT / "runtime").rglob("*.luau"):
        t = f.read_text()
        assert "FastForward" not in t and "loadstring" not in t and "HttpService" not in t and "getfenv" not in t, f


@need("stylua")
def test_formatting():
    p = subprocess.run([shutil.which("stylua"), "--check", "runtime", "studio", "tests/luau"], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-1500:]
