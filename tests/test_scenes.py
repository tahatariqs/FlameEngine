"""The directed scenes: what must stay true of a sheet that tears, a carried place, a highlight and a finished movie."""
import json

import directing
import numpy as np
import pytest
from conftest import ROOT, SHOW, need
from test_luau import suite

from flame import choreo
from flame.project import Effect, Project, validate

SCENES = ["black-hole-dusk", "crimson-eclipse", "crownfall", "gilded-verdict", "living-silk", "moonlit-breach", "painted-threads", "silk-proof", "solar-decree"]


def plan(showcase, eid, tier="high"):
    return json.loads((showcase.root / f"build/{eid}/plans/{tier}.json").read_text())


def cloth(p):
    return next(l for l in p["layers"] if l["kind"] == "surface" and l["patches"])


@need("lune")
@pytest.mark.parametrize("part", range(3))
def test_scenes_in_the_runtime(part, showcase, tmp_path):
    import golden
    p = Project(showcase.root)
    (tmp_path / "scenes.json").write_text(json.dumps({e: golden.scene(p.load(e).data, plan(showcase, e)) for e in SCENES}))
    suite(f"scenes:{part}:3", showcase, tmp_path / "scenes.json")


@pytest.mark.parametrize("name", list(directing.TESTS))
def test_a_directing_note_changes_only_what_it_names(name, showcase):
    r, *_ = directing.run(Project(showcase.root), name)
    assert r["passed"], r["measured"]


@pytest.mark.parametrize("eid", ["living-silk", "painted-threads", "silk-proof"])
def test_a_tear_starts_from_the_whole_sheet(eid, showcase):
    """Every torn piece begins exactly where it was in the whole cloth, at the speed it already had."""
    l = cloth(plan(showcase, eid))
    u, v = (x.ravel() for x in np.meshgrid(np.linspace(0.05, 0.95, 13), np.linspace(0.1, 0.9, 7)))
    for i, p in enumerate(l["patches"]):
        t, h = p["release"], 1 / 480
        a, b, c = (choreo.eval_surface(l, x, u, v, i)[0] for x in (t - h, t, t + h))
        whole = choreo.eval_surface(l, t, u, v)[0]
        if p["release"] == min(x["release"] for x in l["patches"]):
            assert np.abs(b - whole).max() < 1e-6
        assert np.abs((c - b) - (b - a)).max() < 0.02


def test_every_tier_keeps_the_subject(showcase):
    for eid in SCENES:
        high = {l["id"] for l in plan(showcase, eid)["layers"] if l.get("importance", 0) >= 9}
        assert high, eid
        for tier in ("medium", "low", "emergency"):
            assert high <= {l["id"] for l in plan(showcase, eid, tier)["layers"]}, (eid, tier)


def edited(fn):
    d = json.loads((SHOW / "effects/living-silk/effect.json").read_text())
    fn(d["bindings"])
    p = Project(SHOW)
    return {x.code for x in validate(Effect(d, SHOW / "effects/living-silk/effect.json"), p) if x.severity == "error"}


def test_bindings_that_follow_each_other_are_refused():
    def circle(b):
        b += [{"id": "a1", "kind": "transform", "label": "a", "parent": "b1"}, {"id": "b1", "kind": "transform", "label": "b", "parent": "a1"}]
    assert "binding-circle" in edited(circle)
    assert "unknown-binding" in edited(lambda b: b.append({"id": "a1", "kind": "transform", "label": "a", "parent": "nobody"}))
    assert not edited(lambda b: None)


def test_a_movie_has_every_frame(showcase, tmp_path):
    pytest.importorskip("moderngl")
    r = showcase("render", "crownfall", "--span", "2.4,2.8", "--fps", 30, "--size", "320x180", "--out", tmp_path / "hit.mp4")
    c = r["data"]["check"] if "data" in r else r["result"]["check"]
    assert c["frames"] == 12 and c["evenTimestamps"] and not c["decodeErrors"] and c["longestStill"]["frames"] == 0
    assert c["size"] == [320, 180] and c["pixels"] == "yuv420p"


def test_a_fading_highlight_gives_the_body_back(showcase):
    """The body may not pass through black while a highlight on it fades out."""
    pytest.importorskip("moderngl")
    from flame import build, render
    p = Project(showcase.root)
    b = build.run(p, "painted-threads", tiers=("high",))
    sa = (b["effect"].data, b["plans"]["high"], b["art"]["high"], True)
    f = [np.asarray(x, float) for x in render.frames(sa, [7.3, 7.6, 7.75, 7.9], (320, 180), workers=1)]
    body = [x[104:112, 171:177].mean() for x in f]  # the hanging figure's chest
    assert body[0] > body[3] and min(body) > 0.6 * body[3], body


def test_reference_material_is_not_in_the_project():
    for f in (ROOT / "examples").rglob("*"):
        assert f.suffix.lower() not in (".webp", ".pdf", ".mov"), f
