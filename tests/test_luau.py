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
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=300)
    try:
        r = json.loads(p.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        pytest.fail((p.stdout + p.stderr)[-3000:])
    assert r["checks"] > 0 and not r["failures"], "\n".join(r["failures"][:20])


@pytest.mark.parametrize("name", ["lifecycle", "camera", "motion", "net", "dev"])
def test_runtime(name, showcase):
    suite(name, showcase)


@pytest.mark.parametrize("part", range(8))
def test_every_effect_at_every_tier(part, showcase):
    suite(f"effects:{part}:8", showcase)


def test_python_and_luau_agree(showcase, tmp_path):
    import golden
    plans = {e: json.loads((showcase.root / f"build/{e}/plans/high.json").read_text()) for e in IDS}
    (tmp_path / "golden.json").write_text(json.dumps(golden.golden(plans)))
    suite("parity", showcase, tmp_path / "golden.json")


def test_threads_and_rivers_in_the_game(demo, tmp_path):
    """Living threads (whole, cut, burnt, tied to something that moves) and fire that lies where something went: played at every tier, and equal in Python and Luau."""
    import golden

    from flame import kit
    s = kit.Scene("strands", "Strands", 2.0, palette="ember", world="night-arena", root=demo.root)
    s.mark("hit", 1.0)
    s.shot(0, (0, 5, 14), (0, 5, -14), 60)
    n = s.point("hand", (0, 5, -10))
    s.move(n, 0, [(0, (0, 0, 0)), (1.5, (4, 2, 0), "linear")])
    s.cord(0.1, 1.6, (-8, 9, -16), n, cut="hit", pluck=[0.5])
    s.cord(0.1, 1.8, (8, 9, -16), (-3, 1, -12), burn=(1.0, 0.5))
    s.web(0.2, 1.7, [((-9, 1, -14), (8, 10, -18)), ((-8, 8, -12), (9, 2, -16)), ((-9, 5, -20), (9, 6, -12))], cut={1: 1.2})
    s.fire_river(0.3, [(0.06 * i, (i - 6, 2 + i * 0.4, -12)) for i in range(12)])
    s.blade_fire(0.4, [(0.05 * i, (i * 0.3, 3, -10), (i * 0.4, 6, -11)) for i in range(12)])
    s.save()
    demo("build", "strands")
    plans = {"strands": json.loads((demo.root / "build/strands/plans/high.json").read_text())}
    kinds = [l["kind"] for l in plans["strands"]["layers"]]
    assert kinds.count("strand") > 8 and kinds.count("river") >= 2
    (tmp_path / "golden.json").write_text(json.dumps(golden.golden(plans)))
    suite("parity", demo, tmp_path / "golden.json")
    suite("effects:0:1", demo)


def test_liquid_and_melting_ice_in_the_game(demo, tmp_path):
    """Simulated liquid is built from the package (cut into scripts Studio accepts), turns and grows as it was asked to, and ice that melts gets low and wide as in the preview."""
    import golden

    from flame import kit
    s = kit.Scene("liquid", "Liquid", 2.4, palette="sea", world="night-arena", root=demo.root)
    s.mark("hit", 0.6)
    s.shot(0, (0, 5, 14), (0, 5, -14), 60)
    s.liquid(0.1, (0, 4, -14), "burst", 14, detail=30)
    s.crystals(0.1, (6, 0, -16), 10, 6, 1.6, 4, palette="frost")
    s.debris("hit", (-6, 1, -14), 14, (0.4, 1.2), (10, 22), 1.4, ending="melt")
    s.save()
    demo("build", "liquid")
    pkg = demo.root / "build/liquid/effect"
    files = sorted(pkg.glob("Mesh_liquid-flow-frames*.luau"))
    assert files and all(len(f.read_text()) < 200_000 for f in pkg.glob("*.luau")), "Studio refuses a script of 200,000 letters"
    plans = {"liquid": json.loads((demo.root / "build/liquid/plans/high.json").read_text())}
    assert any(l["kind"] == "liquid" and l["size"] == 14 for l in plans["liquid"]["layers"])
    (tmp_path / "golden.json").write_text(json.dumps(golden.golden(plans)))
    suite("parity", demo, tmp_path / "golden.json")
    suite("effects:0:1", demo)


def test_volumes_in_the_game(demo, tmp_path):
    """Smoke behind something that moves, a simulated explosion, fog, a beam of light and a burnout: played at every tier, and equal in Python and Luau."""
    import golden

    from flame import kit
    s = kit.Scene("volumes", "Volumes", 2.4, palette="void", world="night-arena", root=demo.root)
    s.shot(0, (0, 5, 24), (0, 5, -14), 60)
    car = s.point("car", (0, 0, -10), kind="prop")
    s.move(car, 0, [(0, (0, 0, 0)), (1.6, (20, 0, -30))], face=True)
    lamps = s.headlights(0.1, 2.2, car)
    s.burnout(0.1, 1.0, car, lamps=lamps)
    s.fog(0, 2.4, (0, 0, -10), count=24, lamps=[s.lamp((0, 12, 0), (0, -1, 0.2), None, "#BFD6FF", 1.5, 40, 60, bars=8)])
    s.smoke(0.1, 1.2, car, "rocket", 6)
    s.smoke(0.2, 2.0, (10, 0, -20), "burst", 24, count=40)
    s.save()
    demo("build", "volumes")
    plans = {"volumes": json.loads((demo.root / "build/volumes/plans/high.json").read_text())}
    assert {l["mode"] for l in plans["volumes"]["layers"] if l["kind"] == "volume"} == {"trail", "flow", "fog", "beam"}
    g = golden.golden(plans)
    assert sum(len(r.get("volume", [])) for l in g["effects"]["volumes"]["layers"].values() for r in l) > 300
    (tmp_path / "golden.json").write_text(json.dumps(g))
    suite("parity", demo, tmp_path / "golden.json")
    suite("effects:0:1", demo)


def test_long_data_is_cut_into_scripts_and_comes_back_whole(tmp_path):
    from flame import luau
    data = {"a-part": {"v": [round(i * 0.37, 3) for i in range(60_000)], "t": [i % 977 for i in range(90_000)], "size": [1, 2, 3], "s": None}, "rgba": "Ab+/" * 90_000}
    files = luau.data_modules(data, "Mesh_x", "made by a test")
    assert len(files) > 3 and all(len(t) < 200_000 for t in files.values())
    for n, t in files.items():
        (tmp_path / f"{n}.luau").write_text(t.replace("script.Parent:WaitForChild(", "(").replace('require((', 'require("./" .. ('))
    (tmp_path / "go.luau").write_text('local d = require("./Mesh_x") :: any\nlocal v, t = 0, 0\nfor _, x in d["a-part"].v do v += x end\nfor _, x in d["a-part"].t do t += x end\nprint(#d["a-part"].v, #d["a-part"].t, #d.rgba, d["a-part"].size[3], string.format("%.1f", v), t, string.sub(d.rgba, 359997))\n')
    p = subprocess.run([str(tools.find("lune")), "run", str(tmp_path / "go.luau")], capture_output=True, text=True, timeout=60)
    assert p.stdout.split() == ["60000", "90000", "360000", "3", f"{sum(data['a-part']['v']):.1f}", str(sum(data["a-part"]["t"])), "Ab+/"], p.stdout + p.stderr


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
