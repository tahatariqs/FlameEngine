"""One small edit rebuilds only what depends on it."""
import json

import pytest
from conftest import copy_showcase


@pytest.fixture(scope="module")
def show(tmp_path_factory):
    f = copy_showcase(tmp_path_factory.mktemp("inc") / "p")
    for e in ("black-hole", "spectral-sword", "frost-chain"):
        f("build", e)
    return f


def rebuilt(f, eid):
    r = f("build", eid)
    return {(s["stage"], s["item"].split("/")[-1].split("@")[0]) for s in r["stages"] if s["result"] != "reused"}


def stages(rows):
    return {s for s, _ in rows}


def test_nothing_changed(show):
    assert rebuilt(show, "black-hole") == set()


@pytest.mark.parametrize("change", ["layers.core.color=#101018", "layers.release-light.color=#FFFFFF", "durationSeconds=8.1"])
def test_tints_light_and_length_only_recompile(show, change):
    d = json.loads((show.root / "effects/black-hole/effect.json").read_text())
    lid = change.split(".")[1] if change.startswith("layers") else None
    if lid and lid not in {l["id"] for l in d["layers"]}:
        kind = "light" if "light" in lid else "shape"
        change = change.replace(lid, next(l["id"] for l in d["layers"] if l["kind"] == kind))
    show("set", "black-hole", change)
    assert stages(rebuilt(show, "black-hole")) == {"compile"}


def test_camera_edit_only_recompiles(show):
    def edit(d):
        cam = next(l for l in d["layers"] if l["kind"] == "camera")
        cam["shake"] = [["release", 0.4], ["release+0.4", 0]]
    show.edit("black-hole", edit)
    assert stages(rebuilt(show, "black-hole")) == {"compile"}


def test_one_mesh_profile_rebuilds_one_mesh_recipe(show):
    before = json.loads((show.root / "effects/frost-chain/effect.json").read_text())
    tex = next(a for a in before["assets"] if a["recipe"] == "soft-dust")
    show.edit("frost-chain", lambda d: next(a for a in d["assets"] if a["id"] == tex["id"]).update(resolution=64 if tex.get("resolution") != 64 else 128))
    got = rebuilt(show, "frost-chain")
    assert {i for s, i in got if s == "texture"} == {tex["id"]}


def test_a_seed_edit_leaves_shared_shapes_alone(show):
    show("set", "frost-chain", "seed=99")
    got = rebuilt(show, "frost-chain")
    assert "compile" in stages(got) and "simulation" not in stages(got)


def test_speed_edit_of_the_sword_keeps_everything_but_the_turn(show):
    """The brief's example: each revolution faster than the last, exactly three, landing at the same time, no new mesh."""
    from flame.curves import value

    def spin(keys):
        def edit(d):
            d["layers"][0]["spin"] = keys
        show.edit("spectral-sword", edit)
        got = rebuilt(show, "spectral-sword")
        return got, json.loads((show.root / "build/spectral-sword/plans/high.json").read_text())
    _, old = spin([["spin", 0, "linear"], ["impact", 1080]])
    got, new = spin([["spin", 0, "monotone"], ["spin+1.4", 360, "monotone"], ["spin+2.4", 720, "monotone"], ["impact", 1080, "monotone"]])
    assert stages(got) <= {"compile"}, got  # the original timing may still be cached
    a, b = ({l["id"]: l for l in p["layers"]} for p in (old, new))
    assert [k for k in a if a[k] != b[k]] == ["sword"] and old["markers"] == new["markers"]
    t0, t1 = (next(m["t"] for m in new["markers"] if m["id"] == n) for n in ("spin", "impact"))
    c = b["sword"]["tracks"]["spin"]
    ts = [t0 + (t1 - t0) * i / 3000 for i in range(3001)]
    v = [value(c, t) for t in ts]
    assert all(y >= x - 1e-6 for x, y in zip(v, v[1:]))
    at = [next(t for t, x in zip(ts, v) if x >= n - 1e-3) for n in (0, 360, 720, 1080)]
    assert [round(q - p, 2) for p, q in zip(at, at[1:])] == pytest.approx([1.4, 1.0, 0.6], abs=0.02)
    changed = show("diff", "spectral-sword", "--from", show("history", "spectral-sword")["revisions"][-2]["id"])["changes"]
    assert [x["path"] for x in changed] == ["layers.sword.spin"]
