"""The auditor finds real faults, packets give nothing away, and a pin beats any score."""
import json

import numpy as np
import pytest
from PIL import Image

from conftest import IDS

from flame import review


@pytest.fixture
def hit(demo):
    demo("new", "hit", "--template", "impact")
    demo("build", "hit")
    demo("set", "hit", "layers.sparks.count=30", "layers.sparks.color=#FF7A30")
    demo("build", "hit", "--reason", "improved warmer sparks")
    return demo


def answer(f, r, points, skip=(), who="independent", verdict="ready"):
    p = f.root / "build/reviews" / r["token"] / "answer.json"
    d = json.loads(p.read_text())
    d["reviewer"] = who
    key = json.loads((f.root / ".flame/reviews" / f"{r['token']}.json").read_text())["key"]
    for n, c in d["candidates"].items():
        c.update(verdict=verdict, confidence="medium")
        for k, s in c["scores"].items():
            s["points"] = None if k in skip else round(review.POINTS[k] * points[key[n]], 1)
    p.write_text(json.dumps(d))
    return p


def test_packet_is_neutral(hit, monkeypatch):
    r = hit("review", "hit", "--against", "r001")
    d = hit.root / "build/reviews" / r["token"]
    names = [p.name for p in d.rglob("*")]
    text = " ".join(names) + (d / "BRIEF.md").read_text() + (d / "shots.json").read_text() + (d / "answer.json").read_text()
    for leak in ("r001", "r002", "improved", "warmer", "hit-", str(hit.root), "build/hit", "sparks\""):
        assert leak not in text, leak
    assert {n[0] for n in names if n.endswith(".png")} == {"A", "B"} and "not Roblox" in text
    assert not any(Image.open(p).info for p in d.rglob("*.png"))
    sides = set()
    monkeypatch.setattr(review.preview, "frames", lambda a, jobs, *_: [np.zeros((36, 64, 3), np.uint8)] * len(jobs))
    monkeypatch.setattr(review.audit, "run", lambda *a: {"passed": True, "findings": []})
    for _ in range(12):
        r = hit("review", "hit", "--against", "r001", "--mode", "high", "--more", 50)
        sides.add(json.loads((hit.root / ".flame/reviews" / f"{r['token']}.json").read_text())["key"]["A"])
        if len(sides) == 2:
            break
    assert sides == {"r001", "r002"}, "the order must be random"


@pytest.fixture
def quick(monkeypatch):
    """These tests are about bookkeeping, so the pictures can be blank and the audit is taken as passed."""
    monkeypatch.setattr(review.preview, "frames", lambda a, jobs, *_: [np.zeros((36, 64, 3), np.uint8)] * len(jobs))
    monkeypatch.setattr(review.audit, "run", lambda *a: {"passed": True, "findings": []})


def test_a_worse_later_revision_loses_and_a_pin_wins(hit, quick):
    assert hit("history", "hit")["standing"]["recommended"] == "r002"
    r = hit("review", "hit", "--against", "r001")
    out = hit("review", "hit", "--import", answer(hit, r, {"r001": 0.9, "r002": 0.5}))
    st = hit("history", "hit")["standing"]
    assert out["comparable"] and st["bestReviewed"] == st["recommended"] == "r001" and st["latestValid"] == "r002" and "scored lower" in st["why"]
    hit("pin", "hit", "--revision", "r002")
    st = hit("history", "hit")["standing"]
    assert st["recommended"] == "r002" and st["bestReviewed"] == "r001"


def test_different_coverage_is_not_ranked(hit, quick):
    r = hit("review", "hit", "--mode", "high", "--against", "r001")
    hit("review", "hit", "--import", answer(hit, r, {"r001": 0.9, "r002": 0.5}))
    r = hit("review", "hit", "--mode", "high")
    hit("review", "hit", "--import", answer(hit, r, {"r002": 0.4}, skip=("timing", "camera")))
    st = hit("history", "hit")["standing"]
    assert st["bestReviewed"] == "r002" and st["notComparable"] == ["r001"]


def test_bad_answers_record_nothing(hit, quick):
    r = hit("review", "hit")
    p = hit.root / "build/reviews" / r["token"] / "answer.json"
    good = p.read_text()
    assert hit("review", "hit", "--import", p, ok=False)["status"] == "failed", "an empty form is not a review"

    def broken(fn):
        d = json.loads(good)
        fn(d)
        p.write_text(json.dumps(d))
        return hit("review", "hit", "--import", p, ok=False)["diagnostics"][0]["code"]
    assert broken(lambda d: d["candidates"]["A"]["scores"]["camera"].update(points=14)) == "review-format"
    assert broken(lambda d: d.update(packet="feedface")) == "unknown-packet"
    assert broken(lambda d: d["candidates"].update(B=d["candidates"]["A"])) == "review-format"
    assert broken(lambda d: d["candidates"]["A"].update(fixes=[{"time": 1}] * 4)) == "review-format"
    assert not any(x.get("reviews") for x in hit("history", "hit")["revisions"])
    p.write_text(good)
    hit("review", "hit", "--import", answer(hit, r, {"r002": 0.5}))
    assert hit("review", "hit", "--import", p, ok=False)["diagnostics"][0]["code"] == "already-reviewed"


def test_budget_runs_out(hit, quick):
    assert hit("review", "hit", "--mode", "off")["packet"] is None and hit("review", "hit", "--mode", "economy")["packet"] is None
    assert hit("review", "hit")["packet"]
    r = hit("review", "hit")
    assert r["packet"] is None and r["budgetSpent"] and r["score"] is None
    assert hit("review", "hit", "--more", 1)["packet"]


def test_faults_stop_a_review(hit):
    hit.edit("hit", lambda d: [l.update(opacity=0) for l in d["layers"]])
    r = hit("review", "hit", ok=False)
    assert r["packet"] is None and "blank" in {f["code"] for f in r["findings"]}


def test_auditor_finds_planted_faults(hit):
    ok = hit("audit", "hit")
    assert ok["passed"] and ok["frames"]["high"]["coverage"][-1] == 0

    def codes(fn, ok_=False):
        before = (hit.root / "effects/hit/effect.json").read_text()
        hit.edit("hit", fn)
        r = hit("audit", "hit", ok=None)
        (hit.root / "effects/hit/effect.json").write_text(before)
        return {f["code"] for f in r["findings"] if f["severity"] != "info"}, r

    def hide(d):
        for l in d["layers"]:
            l["opacity"] = 0
    assert "blank" in codes(hide)[0]
    assert "over-budget" in codes(lambda d: d["layers"][0].update(count=400))[0]
    blob = {"id": "flash", "kind": "card", "asset": "puff", "binding": "contact", "faceCamera": True, "startMarker": "hit", "durationSeconds": 1.2, "size": [60, 60], "color": "#FFFFFF", "brightness": 4}
    got, r = codes(lambda d: d["layers"].append(blob | {"opacity": [[i * 0.1, i % 2] for i in range(13)]}))
    assert "flashing" in got and not r["passed"], r["findings"]
    got, r = codes(lambda d: (d["layers"].append(blob | {"opacity": 1, "durationSeconds": 0.3}), d.update(auditExceptions={"washed-out": "one deliberate white frame"})))
    assert "washed-out" not in got and any(f.get("accepted") for f in r["findings"])


@pytest.mark.parametrize("part", range(4))
def test_every_example_passes_the_audit(showcase, part):
    for eid in IDS[part::4]:
        r = showcase("audit", eid)
        assert [f for f in r["findings"] if f["severity"] == "error"] == [], eid


def test_packets_show_the_impact_and_the_moment_before():
    from flame.preview import default_times
    plan = {"duration": 8, "markers": [{"id": f"m{i}", "t": i * 0.7} for i in range(9)] + [{"id": "boom", "t": 6.5}]}
    for n in (4, 8, 12):
        ts = default_times(plan, n, "boom")
        assert {0.0, 6.4, 6.54, 8} <= set(ts) and len(ts) <= max(n, 4)
