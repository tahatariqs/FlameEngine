"""What the measuring commands see, and the critic loop: rounds, answers, saved versions and bringing the best one back."""
import json
import os
import time

import numpy as np
import pytest

from flame import assets, cache, eyes, kit, textures, tools
from flame.project import Project

N, W, H = 80, 160, 90


def film(fn):
    y, x = np.mgrid[0:H, 0:W]
    return np.clip(np.stack([fn(i / eyes.FPS, x, y) for i in range(N)]), 0, 255).astype(np.uint8)


def test_a_dead_picture_is_called_dead():
    f = film(lambda t, x, y: np.repeat(((x - 80) ** 2 + (y - 45) ** 2 < 60)[..., None] * 120.0, 3, 2))
    said = " ".join(n["what"] for n in eyes.notes(eyes.measure(f)))
    assert "nothing moves" in said and "nothing lands" in said and "fills little" in said


def test_a_hit_with_a_quiet_beat_is_found():
    def fn(t, x, y):
        rng = np.random.default_rng(int(t * 20))
        if 1.6 <= t < 2.0:
            return np.zeros((H, W, 3))
        if 2.0 <= t < 2.1:
            return np.full((H, W, 3), 250.0)
        return rng.uniform(0, 1, (9, 16, 3)).repeat(10, 0).repeat(10, 1) * (90 if t < 1.6 else 200) * (1.0, 0.5, 0.1)
    m = eyes.measure(film(fn))
    assert m["main"] == pytest.approx(2.0, abs=0.1)
    assert not any("no quiet" in n["what"] for n in eyes.notes(m))


def test_strips_show_every_moment(tmp_path):
    f = film(lambda t, x, y: np.full((H, W, 3), t * 50))
    files = eyes.strips(f, tmp_path, "s", every=0.1)
    assert len(files) == 2 and all(x.exists() for x in files)
    assert len(eyes.pairs(f, f[:40], tmp_path, match=[(2.0, 1.0)])) == 2


def test_light_that_runs_off_a_painting_is_faded():
    from PIL import Image
    im = textures.fade_border(Image.new("RGBA", (64, 64), (255, 255, 255, 255)))
    a = np.asarray(im)[..., 3]
    assert a[0].max() == 0 and a[:, -1].max() == 0 and a[32, 32] == 255


def test_only_one_process_makes_an_entry(tmp_path):
    c, made = cache.Cache(tmp_path), []

    def make(d):
        made.append(1)
        (d / "a.txt").write_text("x")
    key = "ab" * 32
    lock = tmp_path / "staging" / f"{key[:32]}.lock"
    lock.parent.mkdir(parents=True)
    lock.write_text("999999999")  # an owner that is long gone must not block anybody
    t = time.time()
    c.get(key, "s", "l", make)
    c.get(key, "s", "l", make)
    assert made == [1] and time.time() - t < 5 and not lock.exists()
    assert cache.alive(os.getpid()) and not cache.alive(999999999)


@pytest.fixture
def critic(demo, monkeypatch):
    """The loop without the slow part: pictures are stand-ins, everything else is real."""
    import flame.cli_eyes as cli_eyes
    from flame import critic, render
    demo("new", "hit", "--template", "impact")

    def movie(sa, out, fps, size, say=None, span=None, memory=None):
        out.write_bytes(b"movie")
    monkeypatch.setattr(render, "movie", movie)
    monkeypatch.setattr(render, "frames", lambda sa, ts, size: [np.zeros((90, 160, 3), np.uint8)] * len(ts))
    monkeypatch.setattr(eyes, "decode", lambda *a, **k: film(lambda t, x, y: np.full((H, W, 3), 128 + 100 * np.sin(t * 9))))
    monkeypatch.setattr(cli_eyes, "_stage", lambda p, eid, quiet=False: (p.load(eid), {"duration": 1.0}, {}))
    return demo, critic


def answer(demo, r, share, who="independent", bad=2, rounds=0):
    from flame.critic import POINTS
    f = demo.root / "build/critic/hit" / f"round-{r['round']}" / "answer.json"
    a = json.loads(f.read_text())
    assert all(v["points"] is None for v in a["scores"].values())
    a |= {"reviewer": who, "scores": {k: {"points": p * share, "why": "test"} for k, p in POINTS.items()}, "fixes": [{"at": "1 s", "see": "small", "change": "bigger", "severity": bad}]}
    f.write_text(json.dumps(a))
    return demo("critic", "hit", "--answer", f, "--rounds", rounds) if rounds else demo("critic", "hit", "--answer", f)


def test_it_goes_on_until_somebody_gives_it_90(critic):
    demo, _ = critic
    seen = []
    for i, share in enumerate((0.3, 0.55, 0.92, 0.94)):
        demo.edit("hit", lambda d, i=i: d.update(seed=200 + i))
        r = demo("critic", "hit")
        assert (r["changed"] is not None) == (i > 0)
        last = answer(demo, r, share, bad=3 if i == 2 else 2)
        seen.append((last["finished"], last["nextAction"]))
    assert [f for f, _ in seen] == [False] * 3 + [True]  # 92 with something that ruins a moment is not finished either
    assert all(n == "flame critic hit" for _, n in seen[:3]) and seen[3][1] == "flame render hit"
    from flame.critic import verdict
    from flame.project import Project
    assert verdict(Project.find(demo.root), "hit")[0]
    demo.edit("hit", lambda d: d.update(seed=7))
    done, said = verdict(Project.find(demo.root), "hit")
    assert not done and "NOT FINISHED" in said and "changed" in said  # nobody has seen what was changed after the last round


def test_a_score_that_stands_still_ends_the_rounds(critic):
    demo, _ = critic
    for i, share in enumerate((0.5, 0.6, 0.61, 0.6)):
        demo.edit("hit", lambda d, i=i: d.update(seed=300 + i))
        last = answer(demo, demo("critic", "hit"), share)
        assert (last["nextAction"] == "flame render hit") == (i == 3)
    assert last["best"] == 3 and last["restored"] == 3 and not last["finished"]
    from flame.critic import MOST, over, verdict
    from flame.project import Project
    assert "STOP HERE" in verdict(Project.find(demo.root), "hit")[1]
    assert demo("critic", "hit", ok=False)["diagnostics"][0]["code"] == "rounds-used"
    assert demo("critic", "hit", "--rounds", 31)["rounds"] == MOST  # the person asked for more, and even then there is an end
    rows = [{"n": i, "score": 5.0 * i} for i in range(12)]
    assert over({"limit": 31, "asked": True, "rounds": rows}) and over({"limit": 6, "rounds": rows[:6]}) and not over({"limit": 6, "rounds": rows[:5]})


def test_the_critic_gets_every_picture_of_the_hit_and_the_bar(critic):
    demo, _ = critic
    r = demo("critic", "hit")
    out = demo.root / "build/critic/hit/round-1"
    brief = (out / "BRIEF.md").read_text()
    assert len(list(out.glob("bar-*.jpg"))) == 2 and "every single picture" in brief and list(out.glob("hit-*.jpg"))
    assert all(f"`{x.name}`" in brief for x in out.glob("*.jpg")) and r["pictures"] == len(list(out.glob("*.jpg")))


def test_the_last_round_brings_the_best_back(critic):
    demo, _ = critic
    seeds = []
    for i, share in enumerate((0.5, 0.8, 0.6)):
        seeds.append(100 + i)
        demo.edit("hit", lambda d, i=i: d.update(seed=100 + i))
        r = demo("critic", "hit", "--rounds", 3)
        brief = (demo.root / f"build/critic/hit/round-{i + 1}/BRIEF.md").read_text()
        assert "open only the files in this folder" in brief and "scene.py" not in brief and "effect.json" not in brief
        last = answer(demo, r, share)
        assert last["rounds"][-1]["score"] == share * 100
    assert last["best"] == 2 and last["restored"] == 2
    assert json.loads((demo.root / "effects/hit/effect.json").read_text())["seed"] == 101
    demo("critic", "hit", "--restore", "after-last-round")
    assert json.loads((demo.root / "effects/hit/effect.json").read_text())["seed"] == 102
    assert demo("critic", "hit", "--rounds", 3, ok=False)["diagnostics"][0]["code"] == "rounds-used"
    assert demo("critic", "hit", "--new")["round"] == 1


def test_scores_are_never_made_up(critic):
    demo, _ = critic
    r = demo("critic", "hit")
    f = demo.root / "build/critic/hit/round-1/answer.json"
    assert demo("critic", "hit", "--answer", f, ok=False)["diagnostics"][0]["code"] == "critic-format"  # an empty answer records nothing
    assert demo("critic", "hit")["round"] == 1  # an unanswered round is replaced, not counted
    again = demo("critic", "hit")
    answer(demo, again, 0.5)
    a = json.loads(f.read_text())
    a["packet"] = r["token"]
    f.write_text(json.dumps(a))
    assert demo("critic", "hit", "--answer", f, ok=False)["diagnostics"][0]["code"] == "unknown-packet"


def test_a_pinned_version_is_not_replaced(critic):
    demo, _ = critic
    from flame import revisions
    from flame.project import Project
    real = revisions.index
    demo.pinned = True
    revisions.index = lambda p, eid: {**real(p, eid), "pins": {"user": "r1"}}
    try:
        for share in (0.8, 0.4, 0.3):
            last = answer(demo, demo("critic", "hit", "--rounds", 3), share)
            demo.edit("hit", lambda d: d.update(seed=d["seed"] + 1))
    finally:
        revisions.index = real
    assert "restored" not in last
    assert Project.find(demo.root)


def test_a_film_goes_on_where_it_stopped_and_redraws_only_what_changed(demo, tmp_path):
    pytest.importorskip("moderngl")
    if not tools.find("ffmpeg"):
        pytest.skip("needs ffmpeg")
    from flame import render
    from flame.build import build_assets
    from flame.compile import compile_tier
    s = kit.Scene("trial", "Trial", 3, root=demo.root)
    s.shot(0, (0, 5, 14), (0, 5, -14), 60)
    s.glow(0.2, 0.6, (0, 6, -16), 6)
    s.glow(2.1, 0.7, (0, 6, -16), 6)
    s.save()
    p = Project.find(demo.root)
    e = p.load("trial")
    art = build_assets(p, e, ["high"], assets.Builder(p))["high"]
    shoot = lambda out, memory: render.movie((e.data, compile_tier(e, "high", p, art), art, True), tmp_path / out, 6, (160, 90), workers=1, memory=memory)
    first = shoot("a.mp4", tmp_path / "memory")
    assert first["frames"] == 18 and "reused" not in first and shoot("a.mp4", tmp_path / "memory")["reused"] == 18
    gone = sorted((tmp_path / "memory").glob("*.h264"))[0]
    gone.unlink()  # as if the run had been stopped
    assert shoot("a.mp4", tmp_path / "memory")["reused"] == 12
    layer = [l for l in e.data["layers"] if l["kind"] == "card"][-1]
    layer["brightness"] = 0.3
    assert shoot("b.mp4", tmp_path / "memory")["reused"] == 12  # the first two seconds do not know about it
    shoot("c.mp4", None)
    b, c = eyes.decode(tmp_path / "b.mp4", (160, 90)), eyes.decode(tmp_path / "c.mp4", (160, 90))
    assert len(b) == len(c) == round(3 * eyes.FPS) and np.abs(b.astype(int) - c).max() <= 2


def test_simulated_water_grows_out_of_the_surface(tmp_path):
    """A solver lifts a whole block of water in one step; on screen it must come up ragged, not pop in as a box."""
    from flame import liquid
    x, z = (q.ravel() for q in np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 40)))
    calm, box = np.stack([x, 0 * x + 0.2, z], 1), np.stack([x, 0 * x + 0.9, z], 1)
    P = np.concatenate([calm] * 2 + [box] * 10)
    n, k = len(x), 12
    np.savez(tmp_path / "w.npz", points=np.round(P * 65535).astype(np.uint16), speeds=np.zeros_like(P, np.int16), foam=np.zeros(len(P), np.uint8), triangles=np.concatenate([np.array([[0, 1, 40], [1, 41, 40]])] * k), pointStart=np.arange(k + 1) * n, triangleStart=np.arange(k + 1) * 2,
             drops=np.zeros((0, 9)), low=np.array([0, -8, 0]), size=np.array([40, 40, 40]), level=0.0, fps=30.0, gravity=90.0)
    high = [f[0][:, 1] for f in liquid.load(tmp_path / "w.npz")["frames"]]
    assert high[1].max() < 0.01 and 1 < high[2].max() < 10 and high[4].std() > 3  # low at first, then uneven
    assert [round(float(h.mean()), 2) for h in high] == sorted(round(float(h.mean()), 2) for h in high)
    assert abs(high[-1].min() - 28) < 0.05


def test_the_sky_has_no_seam_behind_you(demo):
    """The painted clouds run once round the horizon; where the end meets the beginning no edge may show, whichever way a scene looks."""
    pytest.importorskip("moderngl")
    from flame.kit import Scene
    s = Scene("sky", "Sky", 1.0, world="moonlit-sea", root=demo.root)
    s.shot(0, (0, 6, 0), (0, 30, 60), 80)
    s.glow(0, 1, (0, 4, -10), 2)
    s.save()
    demo("look", "sky", "--times", "0.5", "--size", "640x360")
    from PIL import Image
    a = np.asarray(Image.open(demo.root / "build/look/sky.jpg").convert("L")).astype(float)[44:220, 12:648]
    step = np.abs(np.diff(a, axis=1)).mean(0)  # how much each column differs from the next
    middle = step[a.shape[1] // 2 - 6:a.shape[1] // 2 + 6].max()
    assert middle < np.percentile(step, 99) * 1.5 + 0.5, (middle, np.percentile(step, 99))
