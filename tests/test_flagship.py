"""The black hole: its shape in time, and the follow-up note applied without touching what was to be kept."""
import json

import numpy as np
from conftest import copy_showcase
from edits import LOCKS, SWORD_LOCKS, black_hole_note, sword_note

from flame.curves import sample, value


def plan(f, tier="high"):
    return json.loads((f.root / f"build/black-hole/plans/{tier}.json").read_text())


def layers(p):
    return {l["id"]: l for l in p["layers"]}


def mark(p, name):
    return next(m["t"] for m in p["markers"] if m["id"] == name)


def test_beats(showcase):
    p = plan(showcase)
    L = layers(p)
    assert {m["id"]: m["t"] for m in p["markers"]} == {"crease": 0, "fissures": 0.8, "open": 1.5, "orbit": 2.5, "forks": 4.5, "collapse": 5.5, "still": 6.2, "release": 6.5, "cool": 7.2, "clear": 8}
    core = [sample(L["core"]["tracks"]["size"], t)[0] for t in np.linspace(5.5, 6.45, 40)]
    assert all(b <= a + 1e-6 for a, b in zip(core, core[1:])), "the collapse may only shrink"
    a = [value(L["stones"]["tracks"]["angle"], t) for t in np.linspace(1.5, 6.2, 300)]
    assert np.all(np.diff(a) >= -1e-6), "debris never turns back"
    assert not [l for l in p["layers"] if l["kind"] == "burst" and 6.2 <= l["start"] < 6.5], "nothing bursts during the pause"
    for t in ("high", "medium", "low", "emergency"):
        assert {"core", "rim"} <= set(layers(plan(showcase, t)))


def test_follow_up_note(tmp_path, monkeypatch):
    f = copy_showcase(tmp_path / "p")
    f("build", "black-hole")
    old = {t: plan(f, t) for t in ("high", "low")}
    f("lock", "black-hole", *LOCKS)
    before = f.root / "effects/black-hole/effect.json"
    saved = json.loads(before.read_text())
    f.edit("black-hole", black_hole_note)
    from flame.revisions import check_locks
    assert check_locks(saved, json.loads(before.read_text())) == [], "the kept parts must be untouched"
    b = f("build", "black-hole", "--reason", "follow-up note")
    assert {s["stage"] for s in b["stages"] if s["result"] != "reused"} == {"compile"}, "no art may be remade"
    for t in ("high", "low"):
        new = plan(f, t)
        a, c = layers(old[t]), layers(new)
        assert {k for k in c if a.get(k) != c[k]} == {"core", "rim", "stones", "fork-last"} and set(a) <= set(c)
        assert old[t]["markers"] == new["markers"]
    n, o = layers(plan(f)), layers(old["high"])
    assert n["fork-last"]["start"] == 6.25, "half of a 0.5 s beat before 6.5 s"
    assert sample(n["core"]["tracks"]["size"], 4)[0] > 1.15 * sample(o["core"]["tracks"]["size"], 4)[0]
    speed = lambda l, x, y: (value(l["tracks"]["angle"], y) - value(l["tracks"]["angle"], x)) / (y - x)
    assert speed(n["stones"], 2.5, 4) < 0.8 * speed(o["stones"], 2.5, 4) and speed(n["stones"], 5.8, 6.1) > 1.2 * speed(o["stones"], 5.8, 6.1)
    assert value(n["stones"]["tracks"]["angle"], 6.2) == value(o["stones"]["tracks"]["angle"], 6.2)
    paths = {c["path"] for c in f("diff", "black-hole", "--from", "r001", "--to", "r002")["changes"]}
    assert {p.split(".")[1] for p in paths if p.startswith("layers")} == {"core", "rim", "stones", "fork-last"}


def test_sword_strike_note(tmp_path):
    f = copy_showcase(tmp_path / "p")
    f("build", "spectral-sword")
    path = f.root / "effects/spectral-sword/effect.json"
    old, saved = json.loads((f.root / "build/spectral-sword/plans/high.json").read_text()), json.loads(path.read_text())
    f("lock", "spectral-sword", *SWORD_LOCKS)
    f.edit("spectral-sword", sword_note)
    from flame.revisions import check_locks
    assert check_locks({**saved, "locks": SWORD_LOCKS}, json.loads(path.read_text())) == []
    b = f("build", "spectral-sword")
    assert {s["stage"] for s in b["stages"] if s["result"] != "reused"} == {"compile"}
    a, c = layers(old), layers(json.loads((f.root / "build/spectral-sword/plans/high.json").read_text()))
    assert {k for k in c if a.get(k) != c[k]} == {"blade-energy", "floor-cracks", "floor-ring", "floor-ring-late", "stone", "stone-dust"}
    assert f("audit", "spectral-sword")["passed"]
