"""Flame Audio, the sound itself: sources, recipes, the mix, words, checks. Nothing here judges taste; it checks what can be measured."""
import copy
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from flame.core import FlameError
from flame_audio import check, ear, feel, files, library_sources, meters, recipe, render, vary
from flame_audio.kit import BLOCKS, MOODS, Sound
from flame_audio.synth import RATE, samples

S = library_sources()


def mix(s, tmp_path, **kw):
    return render.render(s.d if isinstance(s, Sound) else s, tmp_path, tmp_path / "cache", **kw)


# --- sources ---
@pytest.mark.parametrize("name", [n for n in S.SOURCES if n != "recording"])
def test_every_source_makes_a_sound_and_the_same_one_twice(name):
    a, b, c = (S.make(name, 0.5, seed, {}) for seed in (3, 3, 4))
    assert np.isfinite(a).all() and len(a) == samples(0.5) and np.abs(a).max() > 1e-3
    assert np.array_equal(a, b)
    if name not in ("osc", "bell", "modal", "sub"):  # plain tones have nothing to roll dice about
        assert not np.array_equal(a, c)


@pytest.mark.parametrize("name", [n for n, s in S.SOURCES.items() if n != "recording" and any(isinstance(r, tuple) for r in s["ranges"].values())])
def test_sources_survive_the_ends_of_their_ranges(name):
    for end in (0, 1):
        x = S.make(name, 0.3, 1, {k: r[end] for k, r in S.SOURCES[name]["ranges"].items() if isinstance(r, tuple)})
        assert np.isfinite(x).all() and np.abs(x).max() < 200, end


# --- recipes ---
def test_a_recipe_with_mistakes_says_what_and_where():
    d = Sound("x", 2).d | {"layers": [{"name": "a", "source": "rora"}, {"name": "b", "source": "roar", "params": {"who": "cat", "sise": 2}}, {"name": "c", "source": "boom", "at": "hti"}, {"name": "c", "source": "boom", "gain": 90}]}
    p = {q.path: q for q in recipe.problems(d)}
    assert "roar" in p["layers.a.source"].fix if "layers.a.source" in p else any("roar" in q.fix for q in p.values())
    assert sum(q.severity == "error" for q in p.values()) >= 4


def test_moments_can_be_named_and_moved():
    ev = {"hit": 1.0, "charge-up": 0.2}
    assert recipe.moment("hit", ev) == 1.0 and recipe.moment("hit - 0.25", ev) == 0.75 and recipe.moment("charge-up+0.1", ev) == pytest.approx(0.3)
    with pytest.raises(FlameError):
        recipe.moment("miss", ev)
    s = Sound("x", 3)
    hit = s.event("hit", 1.0)
    s.impact(hit + 0.1, 2)
    s.d["events"]["hit"] = 2.0  # the whole block follows
    assert all(abs(render.spec(l, s.d)["at"] - 2.1) < 0.2 for l in s.d["layers"] if "snap" in l["name"])


def test_a_wrong_block_name_gets_a_hint():
    with pytest.raises(FlameError, match="explosoin") as e:
        Sound("x", 1).explosoin(0)
    assert "explosion" in e.value.diagnostics[0].fix


@pytest.mark.parametrize("name", sorted(set(BLOCKS) - {"feel", "level", "play"}))  # those three need something that is already there
def test_every_block_writes_a_valid_recipe(name):
    import inspect
    s = Sound("x", 6).impact(5, 1)
    need = [p for p in list(inspect.signature(getattr(Sound, name)).parameters.values())[1:] if p.default is inspect.Parameter.empty and p.kind is p.POSITIONAL_OR_KEYWORD]
    getattr(s, name)(*[{"at": 1.0, "start": 0.5, "until": 2.0, "seconds": 1.0, "kind": "night", "line": "woah", "end": 2.0, "hit": 2.0}.get(p.name, 1.0) for p in need])
    assert not [str(q) for q in recipe.problems(s.d) if q.severity == "error"]


# --- the mix ---
@pytest.fixture(scope="module")
def blast(tmp_path_factory):
    s = Sound("blast", 3.5, space="arena")
    s.wind(0, speed=0.8)
    hit = s.event("hit", 1.2)
    s.charge(0.1, hit, mood="dark", hush=0.15)
    s.explosion(hit, 6, mood="fire")
    s.shatter(hit + 0.1, "glass", size=3)
    s.climax(hit)
    t = tmp_path_factory.mktemp("blast")
    return s, mix(s, t, keep=True), t


def test_a_mix_is_loud_enough_and_never_clips(blast):
    _, r, _ = blast
    rep = meters.report(r["mix"])
    assert r["mix"].shape == (samples(3.5), 2) and np.isfinite(r["mix"]).all()
    assert rep["peak"] <= -0.9 and -20 < rep["loudness"] < -12
    assert rep["range"] > 6  # there is a quiet and a loud


def test_the_hush_is_silent_and_the_hit_is_not(blast):
    s, r, _ = blast
    x = np.abs(r["mix"]).max(1)
    assert x[samples(1.10):samples(1.19)].max() < 0.02
    assert x[samples(1.2):samples(1.3)].max() > 0.5
    assert min(abs(t - 1.2) for t, _ in meters.hits(r["mix"], 8)) < 0.05


def test_stems_add_up_to_the_mix_before_the_master(blast):
    s, r, _ = blast
    x = np.sum(list(r["stems"].values()), 0) + r["wet"]
    for mo in s.d["moments"]:
        x = render._moment(x, mo, s.d["events"])
    assert len(r["stems"]) == len(s.d["layers"])
    got = render.master(x, {**recipe_master(), **s.d["master"]})
    k = samples(2.5)
    assert np.allclose(got[:k], r["mix"][:k], atol=1e-6)


def recipe_master():
    return dict(render.MASTER)


def test_only_what_changed_is_made_again(blast):
    s, _, t = blast
    again = mix(s, t)["cache"]
    assert again["made"] == 0
    d = copy.deepcopy(s.d)
    d["layers"][0]["at"] = 0.2  # sliding a layer costs nothing
    next(l for l in d["layers"] if l["name"] == "explosion/body")["params"]["size"] = 5.4
    assert mix(d, t)["cache"]["made"] == 1


def test_two_renders_are_the_same_to_the_last_bit(blast, tmp_path):
    s, r, _ = blast
    assert np.array_equal(mix(s, tmp_path)["mix"], r["mix"])


def test_glass_stays_clear_of_the_blast(blast):
    """The tail of an explosion makes room for details; without that they are lost."""
    s, r, t = blast
    flat = copy.deepcopy(s.d)
    flat["master"]["duck"] = 0
    f = mix(flat, t, keep=True)

    def clear(r):
        a, b = samples(1.45), samples(2.4)
        glass = np.sum([x for n, x in r["stems"].items() if n.startswith("shatter")], 0)[a:b]
        tail = np.sum([x for n, x in r["stems"].items() if n.startswith("explosion/") and "debris" not in n], 0)[a:b]
        return check._frames(glass.mean(1), 1200, 7000).sum() / check._frames(tail.mean(1), 1200, 7000).sum()
    assert clear(r) > 1.2 * clear(f)


def test_a_loop_has_no_seam(tmp_path):
    s = Sound("bed", 5, loop=True, space="none")
    s.wind(0, speed=1.2)
    x = mix(s, tmp_path)["mix"]
    step = np.percentile(np.abs(np.diff(x[:, 0])), 99.9)
    assert abs(x[0, 0] - x[-1, 0]) < 3 * step
    assert not [n for n in check.faults(x, s.d) if n.code.startswith("loop")]


# --- words and takes ---
@pytest.mark.parametrize("word,sign", [("heavier", -1), ("darker", -1), ("brighter", 1), ("lighter", 1)])
def test_words_change_character_not_just_loudness(word, sign, tmp_path):
    s = Sound("hit", 1.4, space="none")
    s.impact(0.1, 1.5, debris=False)
    d = copy.deepcopy(s.d)
    feel.apply(d["layers"], {word: 1.0})
    a, b = (mix(q, tmp_path)["mix"] for q in (s.d, d))
    assert abs(meters.loudness(a) - meters.loudness(b)) < 4.5
    assert sign * np.log2(meters.centroid(b) / meters.centroid(a)) > 0.08


def test_unknown_words_are_refused():
    with pytest.raises(FlameError) as e:
        feel.apply(Sound("x", 1).impact(0, 1).d["layers"], {"heavyer": 1})
    assert "heavier" in e.value.diagnostics[0].fix


def test_takes_differ_but_belong_together(tmp_path):
    s = Sound("hit", 1.0, space="none")
    s.impact(0.05, 1.5, debris=False)
    x = [mix(vary.take(s.d, i), tmp_path)["mix"] for i in range(4)]
    assert not check.alike(x)
    assert max(meters.loudness(q) for q in x) - min(meters.loudness(q) for q in x) < 4
    assert [n.code for n in check.alike([x[0], x[0] * 0.98])]  # and the check does see copies


# --- checks ---
def test_clicks_are_found_and_not_imagined(blast):
    s, r, _ = blast
    assert not [n for n in check.faults(r["mix"], s.d) if n.code == "clicks"]
    x = r["mix"].copy()
    x[samples(0.6)] += 0.6
    assert [n for n in check.faults(x, s.d) if n.code == "clicks"]


def test_the_climax_can_be_named_before_anything_else(tmp_path):
    s = Sound("early", 3, space="none")
    s.climax(1.0)
    s.impact(1.0, size=3).impact(2.0, size=9)
    d = json.loads(s.save(tmp_path / "sound.json").read_text())
    assert [(m["at"], m["lift"]) for m in d["moments"] if m["do"] == "climax"] == [(1.0, 4)]


def test_blocks_for_things_people_kept_building_by_hand():
    s = Sound("x", 5, space="none")
    s.boulders(0.5, 2, count=6).spin(0, 2, turns=(2, 8)).spikes(3, 0.5, count=4, material="ice").roar(3, 1, who="ender dragon")
    assert not [p for p in s.check() if p.severity == "error"]
    lands = sorted(l["at"] for l in s.d["layers"] if l["name"].endswith("/thud"))
    gaps = np.diff(lands)
    assert len(lands) == 6 and gaps.std() > 0.03  # uneven, or it is a drum
    passes = [l["at"] for l in s.d["layers"] if "/pass-" in l["name"]]
    assert np.diff(passes)[0] > 2.5 * np.diff(passes)[-2]  # it speeds up
    assert {l["params"]["who"] for l in s.d["layers"] if l["name"] == "roar/voice"} == {"void"}
    assert any(l["name"] == "roar/echo" for l in s.d["layers"])


def test_a_silence_that_leads_nowhere_is_pointed_out():
    x = np.random.default_rng(1).normal(0, 0.1, (RATE * 3, 2))
    d = {"moments": [{"do": "hush", "at": 1.0, "seconds": 0.2}], "events": {}}
    x[RATE:int(1.2 * RATE)] = 0
    assert [n.code for n in check.breaths(x, d)] == ["empty-breath"]
    x[int(1.2 * RATE):int(1.6 * RATE)] *= 4
    assert not check.breaths(x, d)


def test_a_pile_of_debris_that_turns_into_rain_is_named():
    from flame_audio import nature
    n = samples(4)
    wet = nature.rain(n, np.random.default_rng(1))
    wet = wet if wet.ndim == 2 else np.stack([wet, wet], 1)
    pile = [{"name": "stones/chips", "source": "rubble"}]
    found = check.strays({}, pile, {"stones/chips": wet}, wet)
    assert [x.code for x in found] == ["stray"] and "rain" in found[0].message and "stones/chips" in found[0].message
    assert not check.strays({}, [{"name": "weather/rain", "source": "rain"}], {"weather/rain": wet}, wet)  # rain that is meant is fine


def test_a_hit_with_no_punch_is_called_weak(tmp_path):
    s = Sound("weak", 3, space="none")
    s.wind(0, speed=2)
    s.event("hit", 1.5)
    x = mix(s, tmp_path)["mix"]
    assert any("hit" in n.message for n in check.contrast(x, s.d["events"]))


def test_the_machine_ear_knows_a_few_things():
    t = np.arange(RATE * 2) / RATE
    tone = 0.3 * np.sin(2 * np.pi * 1000 * t) * (np.sin(2 * np.pi * 2 * t) > 0)
    noise = 0.2 * np.random.default_rng(1).standard_normal(RATE * 2)
    assert ear.score(tone, RATE, "Beep, bleep", "Sine wave") > ear.score(noise, RATE, "Beep, bleep", "Sine wave")
    assert ear.score(noise, RATE, "White noise", "Static", "Noise") > 0.2


# --- files ---
def test_wav_ogg_and_back(tmp_path):
    x = np.stack([0.4 * np.sin(np.arange(RATE) / 30), 0.3 * np.cos(np.arange(RATE) / 20)], 1)
    for ext, tol in (("wav", 1e-6), ("flac", 1e-4), ("ogg", 0.05)):
        y, about = files.read(files.write(tmp_path / f"a.{ext}", x))
        assert abs(len(y) - len(x)) < 600 and np.abs(y[2000:40000] - x[2000:40000]).mean() < tol, ext


def test_a_film_gets_sound_and_keeps_its_pictures(tmp_path):
    clip = tmp_path / "clip.mp4"
    subprocess.run([files.ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=30:duration=1.5", "-pix_fmt", "yuv420p", str(clip)], check=True)
    before = clip.read_bytes()
    files.film(clip, 0.2 * np.random.default_rng(1).standard_normal((int(1.5 * RATE), 2)), tmp_path / "out.mp4")
    assert clip.read_bytes() == before
    frames = [subprocess.run([files.ffmpeg(), "-v", "error", "-i", str(f), "-map", "0:v", "-f", "framemd5", "-"], capture_output=True, text=True, check=True).stdout.splitlines()[-45:] for f in (clip, tmp_path / "out.mp4")]
    assert [l.split(",")[-1] for l in frames[0]] == [l.split(",")[-1] for l in frames[1]]
    sound, about = files.read(tmp_path / "out.mp4")
    assert abs(len(sound) / RATE - 1.5) < 0.1 and np.abs(sound[:RATE]).max() > 0.05
    with pytest.raises(FlameError):
        files.film(clip, np.zeros((10, 2)), clip)


def test_moods_and_materials_all_work(tmp_path):
    for m in MOODS:
        x = S.make("release", 0.6, 2, {"mood": m})
        assert np.isfinite(x).all() and np.abs(x).max() > 0.01, m
    for m in S.MATERIALS:
        assert np.abs(S.make("strike", 0.4, 2, {"material": m})).max() > 0.01, m


def test_the_recipe_is_plain_json():
    d = Sound("x", 2).roar(0.3, size=4, who="dragon").d
    assert json.loads(json.dumps(d)) == d


def test_a_clip_is_watched_like_a_sound_designer_would(tmp_path):
    fps, w, h = 30, 160, 90
    rng, f = np.random.default_rng(1), []
    texture = rng.integers(60, 120, (h, w * 3, 3), np.uint8)
    for i in range(fps * 4):
        g = texture[:, i:i + w].copy()  # a slow pan
        g[..., 2] //= 3
        if 45 <= i < 48:
            g[:] = 245  # a flash
        if 70 <= i < 84:
            g[:] = g.mean(2, keepdims=True).astype(np.uint8) // 3  # the colour goes
        if i >= 105:
            r = min(9, 2 * (i - 104))
            g[40 - r:40 + r, 80 - r:80 + r] = 255  # a small gleam
        f.append(g)
    clip = tmp_path / "clip.mp4"
    subprocess.run([files.ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-pix_fmt", "yuv444p", "-crf", "8", str(clip)], input=np.stack(f).tobytes(), check=True)
    from flame_audio import study
    d = study.study(clip, tmp_path / "out", "clip")
    seen = {}
    for e in d["events"]:
        seen.setdefault(e["kind"], []).append(e["at"])
    for kind, at in (("flash", 1.5), ("colourless", 70 / 30), ("gleam", 3.5)):
        assert any(abs(t - at) < 0.1 for t in seen.get(kind, [])), (kind, seen)
    assert len(d["pages"]) == 3 and all(Path(p).is_file() for p in d["pages"])  # the graph, and forty pictures a tenth of a second apart
