"""The directed scenes: what must stay true of a sheet that tears, a carried place, a highlight and a finished movie."""
import json

import directing
import numpy as np
import pytest
from conftest import ROOT, SHOW, need
from test_luau import suite

from flame import choreo
from flame.project import Effect, Project, validate

SCENES = ["black-hole-dusk", "crimson-eclipse", "crownfall", "event-horizon", "gilded-verdict", "living-silk", "moonlit-breach", "painted-threads", "silk-proof", "solar-decree"]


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


@pytest.mark.parametrize("eid", ["living-silk", "silk-proof"])
def test_a_tear_starts_from_the_whole_sheet(eid, showcase):
    """Every torn piece begins exactly where it was in the whole cloth, at the speed it already had."""
    l = cloth(plan(showcase, eid))
    u, v = (x.ravel() for x in np.meshgrid(np.linspace(0.05, 0.95, 13), np.linspace(0.1, 0.9, 7)))
    for i, p in enumerate(l["patches"]):
        t, h = p["release"], 1 / 480
        for x, most in ((t - h, 1e-6), (t, 1e-6), (t + h, 0.02)):  # the cloth itself may ripple hard; the piece goes on from it
            assert np.abs(choreo.eval_surface(l, x, u, v, i)[0] - choreo.eval_surface(l, x, u, v)[0]).max() < most, (i, x)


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
    c = r["check"]
    assert c["frames"] == 12 and c["evenTimestamps"] and not c["decodeErrors"] and c["longestStill"]["frames"] == 0
    assert c["size"] == [320, 180] and c["pixels"] == "yuv420p"


FADE = '''
from flame.kit import Scene
s = Scene("fade", "A bright body fades back", 2.0, palette="ember", world="void")
s.shot(0, (0, 7, -4), (0, 7, -24), 40)
v = s.victim("held", (0, 7, -14), floats=0, pose="ready")
s.add("highlight", 0, 1.5, v, "rim", color="#FFFFFF", opacity=[[0, 1], [0.5, 1], [1.5, 0]], outline="#FFFFFF", outlineOpacity=[[0, 1], [1.5, 0]])
s.save()
'''


def test_a_fading_highlight_gives_the_body_back(tmp_path):
    """The body may not pass through black while a highlight on it fades out."""
    pytest.importorskip("moderngl")
    from conftest import Flame

    from flame import build, render
    f = Flame(tmp_path)
    f("init")
    (tmp_path / "effects/fade").mkdir(parents=True)
    (tmp_path / "effects/fade/scene.py").write_text(FADE)
    f("make", "fade")
    b = build.run(Project(tmp_path), "fade")
    sa = (b["effect"].data, b["plans"]["high"], b["art"]["high"], True)
    f = [np.asarray(x, float) for x in render.frames(sa, [0.4, 0.9, 1.3, 1.45, 1.49, 1.7], (320, 180), workers=1)]
    body = [x[80:100, 150:170].mean() for x in f]  # the figure's chest
    assert body[0] > 1.3 * body[-1] and min(body) > 0.85 * body[-1], body


def test_reference_material_is_not_in_the_project():
    for f in (ROOT / "examples").rglob("*"):
        assert f.suffix.lower() not in (".webp", ".pdf", ".mov") or f.name == "frames.pdf" and f.parent.parent.name == "library", f  # the library's own pages about Flame's own films
