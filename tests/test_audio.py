"""Flame Audio, the sound itself: sources, recipes, the mix, words, checks. Nothing here judges taste; it checks what can be measured."""
import copy
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from flame.core import FlameError
from flame_audio import check, dsp, ear, feel, files, library_sources, meters, recipe, render, vary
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


@pytest.mark.parametrize("name", sorted(set(BLOCKS) - {"feel", "level", "play", "take"}))  # those four need something that is already there
def test_every_block_writes_a_valid_recipe(name):
    import inspect
    s = Sound("x", 6).impact(5, 1)
    need = [p for p in list(inspect.signature(getattr(Sound, name)).parameters.values())[1:] if p.default is inspect.Parameter.empty and p.kind is p.POSITIONAL_OR_KEYWORD]
    getattr(s, name)(*[{"at": 1.0, "start": 0.5, "until": 2.0, "seconds": 1.0, "kind": "night", "line": "woah", "end": 2.0, "hit": 2.0, "moments": [{"kind": "hit", "t": 1.0, "power": 1.4}, {"kind": "step", "t": 1.5, "power": 0.5}]}.get(p.name, 1.0) for p in need])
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
    got = render._ride(render.master(x, {**recipe_master(), **s.d["master"]}), 1.2, 4.5)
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


def test_a_loop_is_exactly_as_long_as_asked_and_goes_round(tmp_path):
    """What rings over the end is heard at the beginning, and nothing is lost for a crossfade."""
    s = Sound("round", 4, loop=True, space="none")
    s.layer("bell", "strike", 3.7, 1.5, -6, material="bell", size=1, why="over the edge")
    r = mix(s, tmp_path)
    assert len(r["mix"]) == samples(4)
    assert meters.lufs(meters.power(r["mix"][:samples(0.3)], 0.1, 0.05)).max() > -40


def test_parts_of_the_mix_are_kept_small_and_add_up():
    one, two = np.ones((10, 2)), np.full((5, 2), 2.0)
    st = render.Stems(30, {"a": (3, one), "b": (10, two)})
    whole = np.zeros((30, 2))
    whole[3:13] += 1
    whole[10:15] += 2
    assert np.array_equal(st.sum(), whole) and np.array_equal(st.sum(None, 8, 12), whole[8:12])
    assert np.array_equal(st["a"], st.sum(["a"])) and st.cut("b", 0, 9) is None


def test_the_climax_really_is_the_biggest_moment(tmp_path):
    s = Sound("two", 5, space="none")
    s.explosion(0.6, 7)
    s.punch(3.5, 0.6)
    s.climax(3.5)
    r = mix(s, tmp_path, keep=True)
    x, big = r["mix"], meters.loudest(r["mix"][samples(3.5):samples(4.2)])
    assert big - meters.loudest(x[:samples(2.5)]) > 3.5
    assert not check.rivals(x, s.d, r["stems"])
    loud = x.copy()
    loud[:samples(2.5)] *= 3
    (n,) = check.rivals(loud, s.d, r["stems"])
    assert n.code == "rival" and "explosion" in n.message


def test_the_block_that_sounds_wrong_is_named(tmp_path):
    s = Sound("odd", 3, space="none")
    s.wind(0, speed=0.7)
    s.roar(1.0, 1.4, who="dragon", size=7)
    s.sparkle(1.0, 1.0, gain=-14)
    r = mix(s, tmp_path, keep=True)
    assert check.blame(r["stems"], "Roar", 1.6)[0] == "roar"


def test_a_loop_that_pulses_is_told_from_one_that_breathes():
    n = samples(6)
    hum = np.random.default_rng(1).normal(size=(n, 2)) * 0.05
    ramp = hum * (10 ** (np.linspace(0, 12, n) / 20))[:, None]
    assert "loop-step" in [q.code for q in check.faults(ramp, {"loop": True})]
    waves = hum * (10 ** (8 * np.sin(2 * np.pi * np.arange(n) / n * 3) / 20))[:, None]
    assert "loop-step" not in [q.code for q in check.faults(waves, {"loop": True})]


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
    lands = sorted(l["at"] for l in s.d["layers"] if l["name"].startswith("boulders") and l["name"].endswith("/landing"))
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
    found = check.strays({}, pile, render.Stems(n, {"stones/chips": (0, wet)}), wet)
    assert [x.code for x in found] == ["stray"] and "rain" in found[0].message and "from stones" in found[0].message
    assert not check.strays({}, [{"name": "weather/rain", "source": "rain"}], render.Stems(n, {"weather/rain": (0, wet)}), wet)  # rain that is meant is fine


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


def test_any_number_of_a_source_may_be_a_curve():
    from flame_audio import library_sources
    src = library_sources()
    for name, s in src.SOURCES.items():
        if name == "recording":
            continue  # it needs a file
        nums = [k for k, r in s["ranges"].items() if isinstance(r, tuple)]
        for k in nums[:2] + [k for k in nums[2:] if k == "pitch"]:
            lo, hi = s["ranges"][k]
            have = src.controls(name)[k]
            mid = have if isinstance(have, (int, float)) and not isinstance(have, bool) else (lo + hi) / 2
            a, b = (float(np.clip(mid * f, lo, hi)) for f in (0.8, 1.2))
            x = src.make(name, 0.2, 3, {k: [[0, a], [0.2, b]]})
            assert len(x) == samples(0.2) and np.isfinite(x).all(), (name, k)
            assert np.abs(x).max() > 1e-4 or np.abs(src.make(name, 0.2, 3, {k: a})).max() < 1e-4, (name, k)  # a bird may not have sung yet


def test_a_bent_pitch_really_bends():
    from flame_audio import sources
    x = dsp.mono(sources.make("aura", 2.0, 1, {"pitch": [[0, 200], [2, 800]], "mood": "holy", "rough": 0}))
    n = samples(0.25)
    f, octaves = np.fft.rfftfreq(n, 1 / RATE), np.arange(6.5, 12.5, 0.02)

    def tones(at):
        p = np.log(np.abs(np.fft.rfft(x[samples(at):samples(at) + n] * np.hanning(n))) + 1e-3)
        p = np.interp(2 ** octaves, f, p)
        return p - np.convolve(p, np.ones(51) / 51, "same")
    a, b = tones(0.1), tones(1.6)
    up = max(range(-50, 121), key=lambda k: float(a[50:150] @ b[50 + k:150 + k])) * 0.02
    assert abs(up - np.log2(717 / 267)) < 0.35, up  # the same chord, as much higher as was asked


def test_silence_is_skipped_without_changing_the_sound():
    from scipy.signal import sosfilt
    from flame_audio.synth import biquad, cut
    x = np.zeros(RATE * 4)
    x[RATE:RATE + 9000] = np.random.default_rng(1).normal(size=9000)
    for kind, hz, q in (("high", 24, 0.7), ("low", 85, 0.6), ("band", 100, 20), ("band", 3000, 60)):
        assert np.abs(cut(x, kind, hz, q) - sosfilt(biquad(kind, hz, q), x)).max() < 1e-9


def test_another_take_is_other_dice_and_nothing_else():
    a, b = Sound("x", 2, space="none"), Sound("x", 2, space="none")
    a.roar(0.5, 1).wind(0)
    b.roar(0.5, 1).wind(0).take("roar", 3)
    for p, q in zip(a.d["layers"], b.d["layers"]):
        assert ("seed" in q) == q["name"].startswith("roar/")
        assert {k: v for k, v in q.items() if k != "seed"} == p


def test_pictures_carry_their_exact_time(tmp_path):
    n = 120
    f = np.repeat((np.arange(n) + 20).astype(np.uint8)[:, None], 32 * 32 * 3, 1)  # a film that is its own clock
    clip = tmp_path / "clock.mp4"
    subprocess.run([files.ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "32x32", "-r", "60", "-i", "-", "-c:v", "libx264rgb", "-qp", "0", str(clip)], input=f.tobytes(), check=True)
    for rate in (2, 5, 10, 30):
        t = (files.frames(clip, rate, 32)[:, 5, 5, 0].astype(float) - 20) / 60
        assert np.abs(t - np.arange(len(t)) / rate).max() < 0.001, rate


def test_a_long_roar_heaves():
    from flame_audio import sources
    x = dsp.mono(sources.make("roar", 3.0, 4, {"who": "dragon", "size": 7}))
    e = np.sqrt(np.convolve(x ** 2, np.ones(4800) / 4800, "same"))[samples(0.4):samples(1.7)]
    peaks = [i for i in range(2400, len(e) - 2400, 240) if e[i] == e[i - 2400:i + 2400:240].max()]
    assert len(peaks) >= 2 and e.min() < 0.75 * e.max()  # held steady it is taken for a lorry


def test_a_menu_sound_starts_as_a_menu_sound(tmp_path):
    from flame_audio.work import Studio
    (tmp_path / "flame.json").write_text(json.dumps({"flameProject": 1, "name": "x", "target": "roblox"}))
    s = Studio.find(tmp_path)
    text = s.starter("shop", None, None, None, None, "a click for my menu").read_text()
    assert "s.button(" in text and "s.wind" not in text and 'space="none"' in text
    assert "s.wind" in s.starter("meteor", None, None, None, None, "a meteor hits the ground").read_text()


def test_one_part_of_a_clip_can_be_seen_picture_by_picture(tmp_path):
    n = 120
    f = np.repeat((np.arange(n) + 20).astype(np.uint8)[:, None], 32 * 32 * 3, 1)
    film = tmp_path / "count.mp4"
    subprocess.run([files.ffmpeg(), "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "32x32", "-r", "60", "-i", "-", "-c:v", "libx264rgb", "-qp", "0", str(film)], input=f.tobytes(), check=True)
    assert list(files.frames(film, 60, 32, numbers=(54, 60, 1))[:, 5, 5, 0] - 20) == list(range(54, 61))
    from flame_audio.work import Studio
    (tmp_path / "flame.json").write_text("{}")
    d = Studio(tmp_path).closer(film, 0.9, 1.0)
    assert d["from"] == 0.9 and d["step"] == round(1 / 60, 4) and Path(d["pages"][0]).is_file()
    with pytest.raises(FlameError, match="empty"):
        Studio(tmp_path).closer(film, 5, 6)


def test_a_car_changes_gear_and_a_crash_breaks(tmp_path):
    s = Sound("car", 7, space="none")
    s.drive(0, 5, speed=[[0, 0], [5, 1]], gears=4)
    assert sum("gear" in l["name"] or "shift" in l["name"] for l in s.d["layers"]) >= 3
    revs = next(l["params"]["rpm"] for l in s.d["layers"] if l["source"] == "engine")
    v = [b for _, b in revs]
    assert sum(b < a * 0.85 for a, b in zip(v, v[1:])) >= 3  # they fall at every change
    s.crash(5.2, size=3)
    x = mix(s, tmp_path)["mix"]
    assert ear.score(x[:samples(5)], RATE, "Vehicle", "Car", "Race car, auto racing") > 0.4


def _line(x):
    """The strongest line between 150 and 900 Hz."""
    f, y = np.fft.rfftfreq(len(x), 1 / RATE), np.abs(np.fft.rfft(x * np.hanning(len(x))))
    y = np.where((f > 150) & (f < 900), y, 0)
    return f[int(y.argmax())]


@pytest.mark.parametrize("of", ["v8", "v10"])
def test_a_real_engine_turns_as_fast_as_it_is_told(of, monkeypatch):
    from flame_audio import revs
    from flame_audio.sources import make
    assert 0 < revs.UNEVEN < 0.01
    monkeypatch.setattr(revs, "UNEVEN", 0)  # its small waver to both sides smears the line that is measured here
    x = make("revs", 3, 1, {"of": of, "rpm": [[0, 4500], [1.4, 4500], [1.5, 6300], [3, 6300]], "load": 1})
    slow, fast = _line(x[samples(0.2):samples(1.2)]) / (4500 / 120), _line(x[samples(1.8):samples(2.8)]) / (6300 / 120)
    assert abs(slow - round(slow)) < 0.12 and abs(fast - round(fast)) < 0.12  # whole strokes in every turn of the engine, at both speeds
    x = make("revs", 3, 1, {"of": of, "rpm": 6000, "load": 1})
    assert ear.score(np.stack([x, x], 1) * 2, RATE, "Vehicle", "Car", "Race car, auto racing") > 0.4


def test_nobody_talks_in_the_recorded_engines():
    from flame_audio.recordings import SHELF, shelf
    speech = ear.names().index("Speech")
    for of in ("engine-v8", "engine-v10", "engine-pipe"):
        x = files.read(SHELF / f"{of}.flac", mono=True)[0]
        for t in shelf()[of]["takes"]:
            y = np.zeros((max(t["n"], RATE), 2))
            y[:t["n"]] = x[t["at"]:t["at"] + t["n"], None]
            assert ear.scores((y * 0.6 / np.abs(y).max()).astype(np.float32), RATE)[1].max(0)[speech] < 0.25, (of, t["at"])


def test_a_supercar_climbs_through_its_gears():
    s = Sound("super", 8, space="none")
    s.drive(0, 8, speed=[[0, 0], [8, 1]], cylinders=10, idle=1000, redline=8300, turbo=0, lead=True)
    lead = next(l for l in s.d["layers"] if l["source"] == "revs")
    rpm = [r for _, r, *_ in lead["params"]["rpm"]]
    falls = [b / a for a, b in zip(rpm, rpm[1:]) if b < a * 0.85]
    assert lead["params"]["of"] == "v10" and len(falls) == 4 and falls == sorted(falls)  # every change up falls less than the one before
    assert rpm[0] < 1500 and max(rpm) <= 8300
    assert not any(l["name"].endswith("/note") for l in s.d["layers"])  # a clean note beside a real engine is a siren


def test_a_supercar_is_an_engine_and_an_exhaust():
    s = Sound("super", 8, space="none")
    s.drive(0, 8, speed=[[0, 0], [5, 0.7], [6.5, 0.4], [8, 0.4]], cylinders=10, redline=8300, turbo=0, lead=True)
    of = {l["params"]["of"]: l for l in s.d["layers"] if l["source"] == "revs"}
    assert set(of) == {"v10", "pipe"}
    assert max(p[1] for p in of["v10"]["gain"]) - min(p[1] for p in of["v10"]["gain"]) > 10  # far quieter off the gas
    pops = [l for l in s.d["layers"] if l["source"] == "real" and l["params"]["of"] == "pop"]
    assert pops and all(4.8 < l["at"] < 6.6 for l in pops)  # it crackles where the foot comes off, not at every gear
    quiet = Sound("polite", 8, space="none")
    quiet.drive(0, 8, speed=[[0, 0], [5, 0.7], [6.5, 0.4], [8, 0.4]], cylinders=10, redline=8300, turbo=0, pops=0, lead=True)
    assert not [l for l in quiet.d["layers"] if l["params"].get("of") == "pop"]
    made = Sound("made", 6, space="none", recordings=False)
    made.rev(0, 4, lead=True).crackle(4.5, 0.8).skid(4.5, 1, lead=True)
    assert not {l["source"] for l in made.d["layers"]} & {"real", "revs"}


def test_a_car_that_passes_is_loudest_beside_you(tmp_path):
    s = Sound("pass", 5, space="none")
    s.car_pass(2.3, speed=60, seconds=4.4)
    x = render.render(s.d, tmp_path, tmp_path / "cache", workers=1)["mix"]
    loud = [float(np.sqrt((x[int(t * RATE):int((t + 0.4) * RATE)] ** 2).mean())) for t in (0.3, 2.1, 4.0)]
    assert loud[1] > 3 * loud[0] and loud[1] > 3 * loud[2]
    assert all("flyby" in {c["fx"] for c in l["chain"]} for l in s.d["layers"] if l["source"] == "revs")


def test_two_stabs_at_the_throttle_are_two():
    s = Sound("rev", 5, space="none")
    s.rev(0, 5, blips=(0.4, 1.0), lead=True)
    rpm = next(l for l in s.d["layers"] if l["source"] == "revs")["params"]["rpm"]
    t, r = [p[0] for p in rpm], [p[1] for p in rpm]
    assert t == sorted(t) and np.interp(1.0, t, r) < 0.6 * max(r) and r[-1] == r[0]


def test_a_car_door_and_a_door_that_stops_on_time():
    s = Sound("doors", 5, space="none")
    s.car_door(0.5, kind="open").car_door(2, kind="close")
    assert {l["params"]["of"] for l in s.d["layers"] if l["source"] == "real"} == {"doorpull", "doorshut"}
    with pytest.raises(FlameError, match="car's door"):
        s.car_door(3, kind="kick")
    d = Sound("door", 3, space="none")
    d.door(1.0, kind="open", stops=0.5)
    ends = [l["at"] for l in d.d["layers"] if "/leaf" in l["name"]]
    assert ends == [1.5] and all(l["at"] + l["seconds"] < 2.6 for l in d.d["layers"])


def test_a_starter_hears_what_and_for_which_game(tmp_path):
    from flame_audio.work import Studio
    (tmp_path / "flame.json").write_text("{}")
    s = Studio(tmp_path)

    def text(sid, ask, style=None):
        return s.starter(sid, None, None, None, None, ask, style).read_text()
    assert "s.shatter(" in text("smash-case", "the robber smashes the glass case") and "s.wall(" in text("smash-wall", "smash through a wall")
    assert 's.car_door(hit, kind="close")' in text("getting-in", "the car door closes") and "s.door(" in text("vault", "the vault door opens")
    assert "s.start_engine(" in text("ignition", None) and "s.rev(" in text("revs", None) and "s.drive(" in text("cool", "some cool supercar sounds")
    assert "s.car_pass(" in text("by", "a car races past the player") and "s.skid(" in text("drift", "drift sound") and "s.car_pass(" not in text("lot", "a car sound for my game")
    assert "climax" not in (s.home("cool") / "sound.py").read_text()  # nothing there is called hit
    low, real = text("punch-a", "a punch for my low-poly game"), text("punch-b", None, "realistic")
    assert "recordings=False" in low and "s.feel(" in low and "s.hush" not in low + real and "lead=True" in real


def test_a_whole_block_can_swell_and_cross_the_stage():
    s = Sound("x", 6)
    hit = s.event("hit", 1.0)
    s.explosion(hit, 4, gain=[[0, -12], [2, 0]], pan=[[0, -1], [2, 1]])
    ls = {l["name"]: l for l in s.d["layers"]}
    late = recipe.moment(ls["explosion/debris"]["at"], s.d["events"]) - 1.0
    assert abs(ls["explosion/debris"]["pan"][0][1] - (-1 + late)) < 0.01  # the curve counts from the block, not from each part
    assert ls["explosion/sub"]["gain"][-1][1] - ls["explosion/sub"]["gain"][0][1] == pytest.approx(12, abs=0.1)
    assert not [q for q in recipe.problems(s.d) if q.severity == "error"]


@pytest.mark.parametrize("make", ["sparkle", "reward", "level-up", "coin"])
def test_magic_and_menus_are_not_a_telephone(make, tmp_path):
    """Small tuned bells one after another are what a phone does. Averaged over places in the window, one reading means little."""
    phone = [ear.names().index(k) for k in ("Ringtone", "Telephone", "Alarm")]
    got = []
    for i in range(4):
        s = Sound("x", 3, space="none")
        s.sparkle(0.4 + 0.16 * i, 1.8) if make == "sparkle" else s.button(0.4 + 0.16 * i, make)
        got.append(ear.scores(check.in_a_room(mix(s, tmp_path)["mix"]), RATE)[1].max(0)[phone].max())
    assert np.mean(got) < 0.4


def test_lightning_under_a_roar_is_on_time(tmp_path):
    s = Sound("x", 5)
    s.roar(1.0, 3.0, who="void", size=8, gain=4)
    s.lightning(2.4, size=3, gain=2)
    x = mix(s, tmp_path)["mix"]
    assert not check.timing(x, [{"at": 2.4, "kind": "flash", "force": 0.9}])
    hum = np.random.default_rng(1).normal(size=(samples(5), 2)) * 0.02
    assert [q.code for q in check.timing(hum, [{"at": 2.4, "kind": "flash", "force": 0.9}])] == ["unheard"]


def test_a_part_that_is_not_there_is_explained():
    s = Sound("x", 3).impact(1)
    with pytest.raises(FlameError) as e:
        s.level("impact/bodi", 3)
    assert "impact/body" in e.value.diagnostics[0].fix


# --- a sound is what it says it is ---
def ears(call, tmp_path, *labels):
    """How sure the machine ear is of any of these, averaged over places in its window."""
    from flame_audio import audition
    s = audition.heard(mix(audition.build(call, "outdoor", 1.0), tmp_path)["mix"])
    return max(float(s[ear.names().index(k)]) for k in labels)


HORNS = ("Vehicle horn, car horn, honking", "Telephone", "Violin, fiddle", "Synthesizer", "Air horn, truck horn")


@pytest.mark.parametrize("call", ["impact(material='ice')", "impact(material='glass')", "tear(material='metal')", "grind()", "layer('a','strike',material='ice',size=3)", "shatter(material='ice')"])
def test_brittle_and_metal_things_are_not_horns_or_telephones(call, tmp_path):
    assert ears(call, tmp_path, *HORNS) < 0.45


@pytest.mark.parametrize("call", ["debris()", "boulders()", "thud()"])
def test_falling_stones_are_not_a_machine_gun(call, tmp_path):
    assert ears(call, tmp_path, "Machine gun") < 0.5


def test_a_tear_in_space_is_not_a_rude_noise(tmp_path):
    assert ears("tear(material='space')", tmp_path, "Fart") < 0.3


@pytest.mark.parametrize("mood", ["dark", "electric", "gravity"])
def test_a_power_that_hums_is_not_rain(mood, tmp_path):
    assert ears(f"aura(mood='{mood}')", tmp_path, "Rain", "Rain on surface", "Raindrop") < 0.35


def test_a_small_beast_screeches_like_an_animal(tmp_path):
    assert ears("screech()", tmp_path, "Animal", "Bird", "Wild animals", "Crow") > max(0.5, ears("screech()", tmp_path, "Skidding", "Vehicle"))


@pytest.mark.parametrize("block", [n for n, (g, _, _) in BLOCKS.items() if g not in ("mix", "recordings")])
def test_every_block_takes_every_material_mood_and_creature(block):
    """Whatever word a person puts in is either made or answered with the choices. It never falls over later."""
    import inspect

    from flame_audio import audition
    from flame_audio.kit import KNOWN
    ps = inspect.signature(getattr(Sound, block)).parameters
    more = "".join(f", {k}=1.5" for k in ("until", "hit", "collapse") if k in ps and ps[k].default is ps[k].empty)
    for q in ("material", "mood", "who"):
        for o in KNOWN[q] if q in ps else ():
            if block in ("roar", "growl") and o in ("people", "crowd"):
                continue
            first = next(k for k in ps if k != "self")
            assert audition.build(f"{block}({first}=0, {q}='{o}'{more})", "none", 1.0)["layers"]


def test_a_block_with_all_its_options_together_still_names_every_layer_once():
    """A magic sword that hits somebody once stopped with an error: two of its parts had the same name."""
    import inspect
    import itertools
    seen = 0
    for block, (group, _, _) in BLOCKS.items():
        if group in ("mix", "recordings") or block == "fight":
            continue
        ps = inspect.signature(getattr(Sound, block)).parameters
        first = next(k for k in ps if k != "self")
        need = {k: 3.0 for k in ps if k not in ("self", first) and ps[k].default is ps[k].empty and ps[k].kind is ps[k].POSITIONAL_OR_KEYWORD}
        ways = {"mood": (None, *MOODS), "into": (None, "flesh", "cloth", "steel", "stone", "wood", "glass"), "hang": (0, 0.8), "cuts": (1, 3)} | {k: (True, False) for k in ps if isinstance(ps[k].default, bool)}
        ways = {k: v for k, v in ways.items() if k in ps}
        if len(ways) < 2:
            continue
        for combo in itertools.product(*ways.values()):
            s = Sound("x", 12, space="none")
            getattr(s, block)(1.0, **need, **dict(zip(ways, combo)))
            names = [l["name"] for l in s.d["layers"]]
            assert len(names) == len(set(names)), (block, dict(zip(ways, combo)))
            seen += 1
    assert seen > 100


@pytest.mark.parametrize("into, mood", [("flesh", "holy"), ("steel", "fire"), ("stone", None), ("somebody", "holy"), ("enemy", None), ("shield", "dark")])
def test_a_sword_can_hit_somebody(into, mood, tmp_path):
    s = Sound("x", 2, space="none")
    s.slash(0.3, mood=mood, into=into)
    assert not [str(q) for q in recipe.problems(s.d) if q.severity == "error"]
    assert np.abs(mix(s, tmp_path)["mix"]).max() > 0.1


def test_a_block_can_be_told_when_to_be_over(tmp_path):
    dry = Sound("y", 6, space="none", loudness=-14)
    dry.explosion(1.0, size=8, end=2.0)
    y = mix(dry, tmp_path)["mix"]
    assert np.abs(y[samples(2.05):]).max() < 0.02 < np.abs(y[samples(1.0):samples(1.6)]).max()


def test_slowed_down_it_still_lasts_as_long_as_asked(tmp_path):
    long = {}
    for rate in (None, 0.5, [[0, 1], [1, 0.4]]):
        s = Sound("x", 6, space="none").layer("a", "osc", 0, 1.0, chain=[{"fx": "speed", "rate": rate}] if rate else None)
        long[str(rate)] = len(render.stem(render.spec(s.d["layers"][0], s.d), str(tmp_path))) / RATE
    assert all(abs(v - 1.0) < 0.03 for v in long.values()), long


def test_a_loudness_asked_for_is_met_or_explained(tmp_path):
    def hits(**k):
        s = Sound("x", 5, **k)
        for i, size in enumerate((3, 4, 9)):
            s.impact(0.6 + 1.3 * i, size=size)
        s.climax(3.2)
        return s
    got = {want: mix(hits(loudness=want), tmp_path)["mix"] for want in (-18, -15, -8)}
    assert abs(meters.loudness(got[-18]) + 18) < 1.2 and abs(meters.loudness(got[-15]) + 15) < 1.2
    assert "quieter-than-asked" in [q.code for q in check.sound(got[-8], hits(loudness=-8).d)]


def test_a_block_that_sounds_like_something_else_is_named(tmp_path):
    s = Sound("x", 3, space="none")
    for i, hz in enumerate((420, 530)):
        s.layer(f"slab/{i}", "osc", 0.5, 1.6, -3, shape="saw", pitch=hz)
    r = mix(s, tmp_path, keep=True)
    q = check.mistaken(s.d, r["layers"], r["stems"])
    assert not q or q[0].severity == "info" and "slab" in q[0].message
    t = Sound("y", 3).impact(1, size=5)
    r = mix(t, tmp_path, keep=True)
    assert not check.mistaken(t.d, r["layers"], r["stems"])


def test_a_cut_in_a_busy_film_is_found():
    from flame_audio import study
    n = 120
    m = {k: np.zeros(n) for k in ("bright", "shift", "vivid", "white")} | {"fps": 30.0, "motion": np.full(n, 0.085), "ratio": np.full(n, 0.95), "like": np.full(n, 0.75), "stays": np.full(n, 0.8), "colour": np.full((n, 3), 1 / 3), "count": n}
    m["motion"][60], m["ratio"][60], m["like"][60] = 0.185, 2.1, 0.28
    assert not [e for e in study.events(m) if e["kind"] == "cut"]  # the picture jumps but the place is still the same: a shake
    m["stays"][60] = 0.1
    assert [e["at"] for e in study.events(m) if e["kind"] == "cut"] == [2.0]


def test_black_and_white_and_quick_blows_are_seen():
    from flame_audio import study
    n = 150
    m = {k: np.zeros(n) for k in ("shift", "white")} | {"fps": 30.0, "bright": np.full(n, 0.2), "vivid": np.full(n, 0.2), "motion": np.full(n, 0.01), "ratio": np.ones(n), "like": np.ones(n), "stays": np.ones(n), "colour": np.full((n, 3), 1 / 3), "count": n}
    for i in (40, 46, 52):
        m["motion"][i:i + 2] = 0.09
    m["vivid"][90:110] = 0.0
    got = study.events(m)
    assert len([e for e in got if e["kind"] == "burst"]) == 3
    assert [(e["at"], e["until"]) for e in got if e["kind"] == "colourless"] == [(3.0, 3.667)]


def like(s, tmp_path, *labels):
    """The surest of these names, for a whole sound heard in a quiet room."""
    from flame_audio import audition
    m, names = audition.heard(render.render(s.d, tmp_path, tmp_path / "cache", workers=1)["mix"]), ear.names()
    return max(float(m[names.index(k)]) for k in labels)


def test_breath_and_whispers_are_a_mouth(tmp_path):
    from flame_audio import mouth
    assert [p for p, _ in mouth.script("I see you") if p != "_"] == ["AY", "S", "IY", "Y", "UW"] and mouth.sounds("shape") == ["SH", "EY", "P"]
    assert mouth.length("help me, please") > mouth.length("help me") + 0.3
    s = Sound("a", 6, space="corridor").breathe(0.5, 5, pace=0.5)
    assert like(s, tmp_path, "Breathing", "Snort", "Wheeze", "Gasp") > 0.6 and like(s, tmp_path, "Water", "Ocean", "Gunshot, gunfire") < 0.4
    s = Sound("b", 2.5, space="corridor").whisper(0.6, "I see you")
    assert like(s, tmp_path, "Speech", "Whispering", "Breathing") > 0.35
    s = Sound("c", 2, space="corridor").whisper(0.4, "zyx qwrt")  # nonsense is said somehow, not refused
    assert not [p for p in s.check() if p.severity == "error"]


def test_doors_have_kinds(tmp_path):
    ends = {}
    for k in ("open", "close", "slam", "locked", "knock", "kick"):
        s = Sound("d", 4, space="corridor").door(1.2, k)
        assert not [p for p in s.check() if p.severity == "error"], k
        ends[k] = {l["name"].split("/")[1] for l in s.d["layers"]}
    assert "hinge" in ends["open"] and "boom" in ends["slam"] and "splinters" in ends["kick"] and "knock-3" in ends["knock"]
    assert like(Sound("k", 2.5, space="corridor").door(0.6, "knock"), tmp_path, "Knock", "Door") > 0.4
    with pytest.raises(FlameError):
        Sound("d", 4).door(1, "explode")


def test_what_a_person_calls_fine_is_not_asked_again(tmp_path):
    s = Sound("a", 3, space="none")
    s.layer("beep", "osc", 0.5, 1.0, 0, shape="sine", pitch=880)
    s.fine("beep", "stray")
    assert s.d["fine"] == ["beep", "stray"] and not [p for p in s.check() if p.severity == "error"]
    s.fine("nobody")
    assert any("nobody" in p.message for p in s.check())


def test_a_finished_file_can_keep_its_own_level(tmp_path):
    from flame_audio import files, recordings, render
    t = np.arange(RATE) / RATE
    (tmp_path / "audio").mkdir()
    files.write(tmp_path / "audio" / "quiet.wav", 0.01 * np.sin(2 * np.pi * 440 * t))
    got = []
    for even in (True, False):
        s = Sound("a", 1.2, space="none", root=tmp_path).play("audio/quiet.wav", 0.05, even=even)
        recordings.at(tmp_path)
        r = render.stems(s.d, tmp_path, tmp_path / "cache", 1)
        got.append(max(float(np.abs(x).max()) for x in r[1].values()))
    assert got[1] < 0.02 < 5 * got[1] < got[0]


def test_what_follows_the_biggest_hit_should_fall_away(tmp_path):
    def after(gain):
        s = Sound("a", 7, space="outdoor").explosion(1.0, size=6)
        s.wind(1.5, 5.4, speed=5, gain=gain).fire(1.5, 5.4, size=6, gain=gain)
        s.climax(1.0)
        r = render.render(s.d, tmp_path, tmp_path / "cache", workers=1)
        return [n.code for n in check.rivals(r["mix"], s.d, r["stems"])]
    assert after(18) == ["no-settling"]
    assert after(-18) == []


def test_muffled_little_by_little(tmp_path):
    def top(ease):
        s = Sound("a", 3, space="none")
        s.layer("hiss", "osc", 0.0, 3.0, 0, shape="saw", pitch=3000)
        s.muffle(0.5, 2.0, hz=300, **({"ease": ease} if ease else {}))
        x = render.render(s.d, tmp_path, tmp_path / "cache", workers=1)["mix"]
        return float(np.abs(x[samples(0.8):samples(0.9)]).max())
    assert top(1.5) > 3 * top(None)


def test_a_scream_is_a_person_and_power_is_heard(tmp_path):
    for who in ("man", "woman", "kid"):
        s = Sound("a", 2.5, space="outdoor").say(0.6, "scream", who=who, power=0.9)
        assert like(s, tmp_path, "Screaming") > 0.5 and like(s, tmp_path, "Crow", "Siren") < 0.35, who
    s = Sound("b", 2.5, space="outdoor").screech(0.6)
    assert like(s, tmp_path, "Whistle", "Alarm") < 0.65  # the same throat, pitched up too far, is a referee
    from flame_audio import sources
    a, b = (sources.make("voice", 1.0, 5, {"say": "scream", "who": "woman", "power": p}) for p in (0.2, 1.0))
    assert np.abs(a / np.abs(a).max() - b / np.abs(b).max()).max() > 0.3  # it used to be the same file


def test_hands_clap_and_fingers_snap(tmp_path):
    s = Sound("a", 1.6, space="outdoor").snap(0.6)
    assert like(s, tmp_path, "Finger snapping", "Hands") > 0.5 and like(s, tmp_path, "Gunshot, gunfire") < 0.4
    s = Sound("b", 4, space="hall").applause(0.4, 3)
    assert like(s, tmp_path, "Applause", "Clapping") > 0.5 and like(s, tmp_path, "Rain", "Gunshot, gunfire") < 0.5


def test_everything_the_guide_says_people_can_say(tmp_path):
    from flame_audio.nature import SAYINGS, saying
    for word in "woahhh wow ahh ooh hey haha noooo gasp scream grunt hiyah yeah yessss woohoo yay boo".split():
        assert saying(word)[0] in SAYINGS, word
        assert Sound("a", 5, space="none").say(0.1, word, who="people").d["layers"]


def test_a_click_is_one_click():
    from flame_audio import sources
    x = np.abs(sources.make("click", 0.4, 3, {"material": "plastic"}))
    x = x if x.ndim == 1 else x.max(1)
    assert x[samples(0.06):].max() < 0.05 * x.max()


def test_any_layer_may_say_when_it_ends():
    s = Sound("a", 4)
    hit = s.event("hit", 2.0)
    s.layer("air", "hiss", 0.5, end=hit, gain=-10)
    assert s.d["layers"][0]["end"] == "hit" and not s.check()


def test_a_curve_where_a_block_wants_a_number_is_told_in_words():
    s = Sound("a", 3)
    with pytest.raises(FlameError) as e:
        s.impact(0.5, size=[[0, 2], [1, 6]])
    assert "size" in str(e.value) and "layer" in e.value.diagnostics[0].fix and not s.d["layers"]


def test_one_bad_candidate_does_not_spoil_the_rest(tmp_path):
    from flame_audio import audition
    got = audition.go(tmp_path, tmp_path / "cache", ["snap(0)", "boop(0)", "impact(0, size=[[0, 1], [1, 3]])"], tmp_path / "out")
    assert "heardAs" in got[0] and "boop" in got[1]["skipped"] and "size" in got[2]["skipped"]
    with pytest.raises(FlameError):
        audition.go(tmp_path, tmp_path / "cache", ["boop(0)"], tmp_path / "out")


def test_an_older_version_comes_back_whole(tmp_path):
    from flame_audio.work import Studio
    s, home = Studio(tmp_path), tmp_path / "sounds" / "a"
    home.mkdir(parents=True)
    script = "from flame_audio import Sound\ns = Sound('a', 1.0, space='none')\ns.{}\ns.save()\n"
    (home / "sound.py").write_text(script.format("snap(0.2)"))
    first = files.read(Path(s.make("a", listen=False)["wav"]), mono=False)[0]
    (home / "sound.py").write_text(script.format("applause(0.1, 0.8)"))
    assert s.make("a", listen=False)["version"] == 2
    d = s.bring_back("a", 1)
    assert d["version"] == 1 and "snap" in (home / "sound.py").read_text() and [v["n"] for v in s.versions("a")] == [1, 2]
    assert np.allclose(files.read(Path(d["wav"]), mono=False)[0], first, atol=1e-4)


def test_a_story_with_the_word_legendary_is_not_a_menu(tmp_path):
    from flame_audio.work import Studio
    s = Studio(tmp_path)
    assert "button" not in s.starter("dragon-catch", 31.0, None, None, None, "a dragon jumps out of the water, LEGENDARY").read_text()
    assert "button" in s.starter("buy", None, None, None, None, None).read_text()


def test_a_hit_needs_room_in_front_of_it(tmp_path):
    def before(gain):
        s = Sound("a", 7, space="outdoor").fire(0.2, 4.2, size=6, gain=gain).wind(0.2, 4.2, speed=5, gain=gain).explosion(4.6, size=4)
        s.climax(4.6)
        r = render.render(s.d, tmp_path, tmp_path / "cache", workers=1)
        return [n.code for n in check.rivals(r["mix"], s.d, r["stems"])]
    assert "no-room" not in before(-8) and set(before(22)) & {"no-room", "rival"}


def test_a_cheer_is_a_crowd(tmp_path):
    s = Sound("a", 5, space="outdoor").cheer(0.5, 4)
    assert like(s, tmp_path, "Crowd", "Cheering") > 0.3 and like(s, tmp_path, "Water", "Choir", "Rain") < 0.3


def test_a_moving_filter_gives_what_one_sample_after_another_would():
    from flame_audio.synth import NYQUIST, _moving
    rng = np.random.default_rng(3)
    for n in (1, 16, 17, 700):
        x, hz, q = rng.standard_normal(n), 200 + 9000 * np.abs(np.sin(np.arange(n) / 40)), 5.0
        want, i1, i2 = {"low": [], "band": [], "high": []}, 0.0, 0.0
        for j, v in enumerate(x):
            g = np.tan(np.pi * np.clip(hz[j // 16 * 16], 10, NYQUIST * 0.96) / RATE)
            c1 = 1 / (1 + g * (g + 1 / q))
            v1 = c1 * i1 + g * c1 * (v - i2)
            v2 = i2 + g * c1 * i1 + g * g * c1 * (v - i2)
            i1, i2 = 2 * v1 - i1, 2 * v2 - i2
            for kind, y in (("low", v2), ("band", v1 / q), ("high", v - v1 / q - v2)):
                want[kind].append(y)
        for kind, y in want.items():
            assert np.allclose(_moving(x, hz, q, kind), y, atol=1e-9), (n, kind)


def _one_tone(x):
    """How much of a knock (200 Hz to 8 kHz, its first 60 ms) sits within one sixth of an octave."""
    y = x.mean(1)[int(np.abs(x).max(1).argmax()) - 48:][:2880]
    p, f = np.abs(np.fft.rfft(y * np.hanning(2 * len(y))[len(y):], 16384)) ** 2, np.fft.rfftfreq(16384, 1 / 48000)
    p = p * ((f > 200) & (f < 8000))
    c = np.concatenate([[0], np.cumsum(p)])
    return ((c[np.searchsorted(f, f * 2 ** (1 / 12))] - c[np.searchsorted(f, f / 2 ** (1 / 12))]) / c[-1]).max()


def test_stones_knock_and_never_bubble():
    """The owner heard falling rocks as bubbles: every stone had one clean tone. A real one dropped on the ground has 0.09 to 0.19 of its sound in any one."""
    from flame_audio import sources
    for name, k in (("strike", dict(size=3, hard=0.4, ring=0.35)), ("strike", dict(size=6, hard=0.6)), ("drop", dict(size=4)), ("real", dict(of="stone"))):
        got = np.median([_one_tone(getattr(sources, name, None)(48000, np.random.default_rng(q), **({"material": "stone"} | k)) if name != "real" else __import__("flame_audio.recordings", fromlist=["real"]).real(48000, np.random.default_rng(q), **k)) for q in range(5)])
        assert got < 0.3, (name, k, got)


def test_a_collapse_thins_out_rock_by_rock(tmp_path):
    fall = lambda x: next(l for l in Sound("a", 5, seed=x).crumble(0.2, 3, size=6).d["layers"] if l["name"] == "crumble/rocks")["params"]["rate"]
    many = [v for _, v, *_ in fall(1)]
    assert many[0] < 20 and many[0] > many[2] > many[3], "rocks one can count, fewer and fewer"
    assert all(b[0] > a[0] for a, b in zip(fall(1), fall(1)[1:])), "a curve only goes forward"
    assert fall(1) == fall(1) != fall(2), "the same dice, the same fall"


def test_a_second_version_with_a_real_event_in_front():
    """The owner: "we can use both of them". The ordinary version never changes; lead=True, or light=True for a slash, is the other one."""
    for call in ("punch(0.4, power=1.8{})", "slash(0.4, size=2{})", "explosion(0.4, size=6{})", "wall(0.4, size=5{})", "crumble(0.4, 2.4, size=5{})"):
        plain, real, made = Sound("a", 5), Sound("a", 5), Sound("a", 5, recordings=False)
        more = ", light=True" if call.startswith("slash") else ", lead=True"
        eval("plain." + call.format("")), eval("real." + call.format(more)), eval("made." + call.format(more))
        assert not any("/lead" in l["name"] for l in plain.d["layers"]), call
        a = {l["name"]: max(p[1] for p in g) if isinstance(g := l.get("gain", 0), list) else g for l in real.d["layers"]}
        lead = next(n for n in a if n.endswith("/lead"))
        assert a[lead] >= max(v for n, v in a.items() if n.split("/")[0] == lead.split("/")[0]), call
        assert not any(l["source"] == "real" for l in made.d["layers"]), call


PICKED = {"punch": "e0383bdbb726", "sword": "418b47d34b40", "explosion": "3a65df03a687", "rock": "16b1cc44d78a", "energy": "2698c5cd0c7d"}


def test_the_five_sounds_the_owner_picked_stay_as_they_are(tmp_path):
    """Chosen by ear on 27 Dec 2026, all five against plain Python and again against a newer version. Whoever changes one asks the owner to listen."""
    from flame.core import digest
    from flame_audio.work import Studio
    (tmp_path / "flame.json").write_text("{}")
    s, got = Studio(tmp_path), {}
    for name in PICKED:
        exec(compile(s.starter(name, None, None, None, None).read_text().replace("s.save()", ""), name, "exec"), room := {})
        d = room["s"].d
        got[name] = digest([{k: v for k, v in l.items() if k != "why"} for l in d["layers"]], d["moments"], d["seconds"], d["space"])[:12]
    assert got == PICKED


def test_a_swing_rides_on_one_curve():
    """The owner's ear chose a plain swing over Flame's: Flame's low, middle and edge peaked at different moments, and its steel was two clean notes."""
    from flame_audio.sources import make
    from flame_audio.synth import cut
    for q in range(3):
        x = make("swipe", 0.55, q, {"size": 2, "speed": 2.6, "peak": 0.33}).mean(1)
        tops = []
        for lo, hi in ((60, 250), (400, 1600), (2500, 8000)):
            e = np.convolve(cut(cut(x, "high", lo), "low", hi) ** 2, np.ones(2400), "same")
            tops.append(np.sum(e * np.arange(len(e))) / e.sum() / 48000)
        assert max(tops) - min(tops) < 0.07, tops
        steel = make("shing", 1.2, q, {"size": 2, "peak": 0.14}).mean(1)
        P = np.abs(np.fft.rfft(steel[14400:38400] * np.hanning(24000))) ** 2
        assert np.sort(P)[::-1][:6].sum() / P.sum() < 0.6, "a whole edge, not a bell"


def test_quick_cuts_have_air_between_them():
    one = {l["name"]: l for l in Sound("a", 3).slash(0.5, size=1.5).d["layers"]}
    five = [l for l in Sound("a", 3).slash(0.5, size=1.5, cuts=5).d["layers"] if l["source"] == "swipe"]
    assert len(five) == 5 and all(l["seconds"] < 0.6 * one["slash/swing"]["seconds"] and l["params"]["speed"] > one["slash/swing"]["params"]["speed"] for l in five)


def test_a_wall_breaks_and_dies_away(tmp_path):
    d = Sound("a", 5).wall(0.4, size=5).d
    assert {"wall/warning", "wall/burst", "wall/breaks"} <= {l["name"] for l in d["layers"]}
    x = render.render(d, tmp_path, tmp_path / "c")["mix"]
    e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(2400) / 2400, "same"))  # 50 ms, about what an ear adds up
    top = lambda a, b: e[int(a * 48000):int(b * 48000)].max()
    assert top(0.4, 0.8) > 2 * top(1.6, 2.2) and top(0.4, 0.8) > 5 * top(2.9, 3.6), "no lone loud stone at the end"


def test_a_slash_can_stay_in_the_air(tmp_path):
    d = Sound("a", 3, space="hall").slash(0.5, size=5, hang=0.8).d
    hang = next(l for l in d["layers"] if l["name"] == "slash/hang")
    assert hang["source"] == "crescent" and hang["seconds"] == pytest.approx(1.05)
    assert "slash/hang" not in {l["name"] for l in Sound("a", 3).slash(0.5).d["layers"]}
    s = Sound("a", 2.5, space="hall").layer("c", "crescent", 0.4, 1.1, -3, size=5)
    assert like(s, tmp_path, "Whoosh, swoosh, swish", "Arrow") > 0.4 > like(s, tmp_path, "Vehicle horn, car horn, honking", "Air horn, truck horn", "Alarm")


def test_a_dark_glow_is_no_road(tmp_path):
    s = Sound("a", 4, space="hall").layer("glow", "aura", 0.5, 2.6, -6, mood="dark", size=2)
    assert like(s, tmp_path, "Music", "Scary music") > like(s, tmp_path, "Vehicle", "Car", "Traffic noise, roadway noise")


def test_a_block_can_be_kept_from_stepping_back():
    s = Sound("a", 3).sea(0, 3).roar(1, 1.5)
    s.keep_up("sea")
    assert {l["priority"] for l in s.d["layers"] if l["name"].startswith("sea")} == {5}
    with pytest.raises(FlameError, match="see"):
        s.keep_up("see")


def test_the_one_who_starts_is_the_one_named():
    ls = [{"name": "roar/voice", "at": 1.0, "gain": 1}, {"name": "roar/echo", "at": 1.52, "gain": -12}, {"name": "second/breath", "at": 1.1, "gain": -15}, {"name": "second/voice", "at": 1.5, "gain": 1}]
    x = np.random.default_rng(1).standard_normal((3 * RATE, 2)) * 0.1
    said = [n for n in check.timing(x, [{"kind": "flash", "at": 1.5, "force": 1.0}], ls) if n.code == "unheard"]
    assert said and "second start(s)" in said[0].message


def test_a_brighter_shot_is_no_flash():
    from flame_audio import study
    n = 60
    b = np.where(np.arange(n) < 30, 0.18, 0.28)
    b[10:13] = [0.7, 0.5, 0.3]
    m = {"fps": 30.0, "bright": b, "motion": np.concatenate([np.full(30, 0.002), [0.3], np.full(29, 0.002)]), "shift": np.zeros(n), "ratio": np.where(np.arange(n) == 30, 50.0, 1.0),
         "like": np.where(np.arange(n) == 30, 0.1, 1.0), "stays": np.where(np.abs(np.arange(n) - 30) < 3, 0.1, 1.0), "vivid": np.full(n, 0.3), "white": np.zeros(n), "colour": np.full((n, 3), 0.3), "count": n}
    ev = study.events(m)
    assert [e["at"] for e in ev if e["kind"] == "cut"] == [1.0]
    assert [round(e["at"], 2) for e in ev if e["kind"] == "flash"] == [0.33]


def test_a_swing_that_became_a_gunshot_is_named():
    from flame_audio import sources
    n, x = samples(3), 0.002 * np.random.default_rng(1).standard_normal((samples(3), 2))
    for i, t in enumerate((1.0, 1.12, 1.24, 1.36, 1.48, 1.6)):
        y = sources.boom(samples(0.3), np.random.default_rng(i), 0.5, 1.0, 1.0)
        y = 0.8 * y / np.abs(y).max()
        x[samples(t):samples(t) + len(y)] += y if y.ndim == 2 else y[:, None]
    air = [{"name": "cut/swing", "source": "whoosh", "at": 1.0, "seconds": 0.8}]
    said = [q.message for q in check.strays({}, air, render.Stems(n, {"cut/swing": (0, x)}), x)]
    assert any("a gunshot" in q and "cut" in q for q in said), said
    blast = [{"name": "blast/front", "source": "boom", "at": 1.0, "seconds": 0.8}]
    assert not any("a gunshot" in q.message for q in check.strays({}, blast, render.Stems(n, {"blast/front": (0, x)}), x))


def test_a_star_takes_every_part_that_fits():
    s = Sound("a", 5).boulders(0.2, 2, count=4, size=5)
    before = {l["name"]: l["gain"] for l in s.d["layers"]}
    s.level("boulders*/landing", -3)
    moved = [l["name"] for l in s.d["layers"] if l["gain"] != before[l["name"]]]
    assert len(moved) == 4 and all(n.endswith("/landing") for n in moved)
