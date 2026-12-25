"""flame audio ...: the commands. Each does one whole step of the work and says what to do next."""
from __future__ import annotations

import json
from pathlib import Path

from flame.cli import arg, command, rel
from flame.core import FlameError, Result

from .work import Studio

ID = arg("id", help="sound ID: lowercase words joined by dashes")


def studio(a) -> Studio:
    return Studio.find(Path(a.project or "."))


def value(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return text


# --- looking and starting ---------------------------------------------------------------------------------------------
@command("audio watch", "study a clip before scoring it: pictures with times, and every cut, flash and hit", arg("clip", help="a film: .mp4, .mov, .webm"), arg("--effect", help="a Flame FX effect in this project, for its named moments"), arg("--step", type=float, help="seconds between pictures"))
def watch(a):
    s = studio(a)
    d = s.watched(s.path(a.clip), a.effect, a.step)
    r = Result("audio watch", data=d, outputs=[rel(Path(p)) for p in d["pages"]])
    r.text = [f"{Path(d['clip']).name}: {d['seconds']} s" + (", has its own sound" if d["hasSound"] else ", silent"), "", "Open these pictures and write down what happens, with times:"] + [f"  {rel(Path(p))}" for p in d["pages"]] + ["", "Measured:"]
    r.text += [f"  {e['at']:6.2f}  {e.get('name') or e['kind']}" + (f" until {e['until']:.2f}" if "until" in e else f"  force {e['force']:g}" if e["kind"] in ("flash", "burst") else "") for e in d["events"]]
    r.next_action = f"flame audio start my-sound --clip {a.clip}" + (f" --effect {a.effect}" if a.effect else "")
    return r


@command("audio start", "write a starter script for a sound, with a clip's moments already in it", ID, arg("--clip"), arg("--effect"), arg("--seconds", type=float), arg("--title"))
def start(a):
    s = studio(a)
    f = s.starter(a.id, a.seconds, a.clip, a.effect, a.title)
    return Result("audio start", outputs=[rel(f)], text=[f"Wrote {rel(f)}.", "Turn it into your sound: flame audio blocks lists what there is."], next_action=f"flame audio make {a.id}")


@command("audio blocks", "list what a sound script can use, or explain some: blocks, sources, processors, places, words", arg("names", nargs="*", help="for example: roar impact, or: sources, processors, places, words"))
def blocks(a):
    from . import dsp, feel, kit, library_sources, places
    src = library_sources()

    def limits(r):
        return ", ".join(f"{k} {v[0]:g}..{v[1]:g}" if isinstance(v, tuple) else f"{k}: {'|'.join(map(str, v))}" if isinstance(v, list) else k for k, v in r.items())
    if not a.names:
        text, group = ["What a script can call (s = Sound(...)). `at` is the moment something is seen. Every block also takes gain (dB), pan (-1..1) and name.", ""], ""
        for n, (g, about, _) in kit.BLOCKS.items():
            if g != group:
                text.append(f"{g}:")
                group = g
            text.append(f"  {kit.signature(n)}\n      {about}")
        text += ["", kit.SIZES, "mood: " + ", ".join(__import__("flame_audio.made", fromlist=["MOODS"]).MOODS), "material: " + ", ".join(src.MATERIALS), "space (the place everything happens in): " + ", ".join(dsp.SPACES),
                 "", "s.event(name, seconds) names a moment. s.layer(name, source, at, seconds, gain=, chain=[...]) adds one raw source: flame audio blocks sources."]
        return Result("audio blocks", data={"blocks": {n: {"group": g, "about": ab, "call": kit.signature(n)} for n, (g, ab, _) in kit.BLOCKS.items()}, "places": list(places.PLACES), "spaces": list(dsp.SPACES), "words": list(feel.WORDS)}, text=text)
    text, data = [], {}
    for n in a.names:
        if n == "sources":
            group = ""
            for k, s in src.SOURCES.items():
                if s["group"] != group:
                    group = s["group"]
                    text.append(f"{group}:")
                text.append(f"  {k}: {s['about']}  [{limits(s['ranges'])}]")
        elif n in ("processors", "chain", "effects"):
            text += ['Used in chain=[{"fx": "lowpass", "hz": 900}, ...]. A number may also be a curve: [[seconds, value], ...].'] + [f"  {k}: {e[1]}  [{limits(e[2])}]" for k, e in dsp.EFFECTS.items()]
        elif n in ("places", "spaces"):
            text += ["space=, the room everything rings in: " + ", ".join(dsp.SPACES), "", "s.ambience(place), the air of it:"] + [f"  {k}: {v[0]}" for k, v in places.PLACES.items()]
        elif n in ("words", "feel"):
            text += ["s.feel(name, word=0..1):  " + ", ".join(feel.WORDS)]
        elif n in kit.BLOCKS:
            g, about, fn = kit.BLOCKS[n]
            text += [f"{kit.signature(n)}", f"  {about}"]
        elif n in src.SOURCES:
            s = src.SOURCES[n]
            text += [f"source {n}: {s['about']}", "  defaults: " + ", ".join(f"{k}={v}" for k, v in src.controls(n).items()), "  limits: " + limits(s["ranges"])]
        elif n in dsp.EFFECTS:
            e = dsp.EFFECTS[n]
            text += [f"processor {n}: {e[1]}", "  defaults: " + ", ".join(f"{k}={v}" for k, v in dsp.controls(n).items()), "  limits: " + limits(e[2])]
        else:
            import difflib
            near = difflib.get_close_matches(n, [*kit.BLOCKS, *src.SOURCES, *dsp.EFFECTS], 3)
            raise FlameError(f"There is nothing called '{n}'.", "unknown-block", fix=("Did you mean " + ", ".join(near) + "?") if near else "flame audio blocks lists everything.")
        text.append("")
    return Result("audio blocks", data=data, text=text)


# --- making -----------------------------------------------------------------------------------------------------------
def _told(s: Studio, r: Result, d: dict) -> Result:
    p, b = d["report"], d["report"]["bands"]
    r.data |= {k: v for k, v in d.items() if k not in ("diagnostics", "result", "recipe")}
    r.outputs += [rel(Path(d[k])) for k in ("film", "wav", "picture", "layerPicture") if k in d]
    r.text += [f"{d['id']}: {d['seconds']:g} s, {d['layers']} layers ({d['cache']['made']} made, {d['cache']['reused']} unchanged), version {d['version']}",
               f"  loudness {p['loudness']} LUFS, loudest moment {p['loudest']}, moves by {p['range']} dB, peak {p['truePeak']} dB", "  balance (dB): " + "  ".join(f"{k} {v:.0f}" for k, v in b.items())]
    if d.get("takenFor"):
        r.text.append("  a listening machine takes it for: " + ", ".join(f"{x} {y:.2f}" for x, y in d["takenFor"]) + "  (what it resembles, not how good it is)")
    r.diagnostics += d["diagnostics"]
    return r


@command("audio make", "run a sound's script, render it, put it under its clip and say what could be better", ID, arg("--clip", help="a film to put it under, instead of the one in the script"), arg("--no-film", action="store_true"), arg("--keep-own", type=float, default=0.0, metavar="LEVEL", help="mix in the clip's own sound, 0 to 1"))
def make(a):
    s = studio(a)
    if a.dry_run:
        d = s.run(a.id)
        return Result("audio make", data={"layers": len(d["layers"])}, text=[f"{a.id} is valid: {len(d['layers'])} layers, {d['seconds']:g} s. Nothing was rendered."])
    d = s.make(a.id, clip=a.clip, film=not a.no_film, keep_own=a.keep_own)
    r = _told(s, Result("audio make"), d)
    r.text.append(f"Look at {rel(Path(d['picture']))} and {rel(Path(d['layerPicture']))}: hits should stand up from what is around them.")
    r.next_action = f"flame audio critic {a.id}" if not d["diagnostics"] else f"flame audio make {a.id}"
    return r


@command("audio validate", "check sounds without rendering them", arg("ids", nargs="*"))
def validate(a):
    s = studio(a)
    ids = a.ids or s.ids()
    text = []
    for i in ids:
        d = s.run(i)
        text.append(f"{i}: fine, {len(d['layers'])} layers, {d['seconds']:g} s")
    return Result("audio validate", data={"checked": ids}, text=text or ["There are no sounds yet."], next_action="" if ids else "flame audio start my-sound")


@command("audio render", "write finished files: other formats, takes that differ a little, or every layer on its own", ID, arg("--format", default="wav", help="wav, ogg, mp3, flac or m4a"), arg("--takes", type=int, default=0, help="this many variations, so a repeated sound never repeats exactly"),
         arg("--amount", type=float, default=0.5, help="how different the takes are, 0 to 1"), arg("--stems", action="store_true", help="every layer as its own file"), arg("--mono", action="store_true"), arg("--out", help="folder"))
def render_cmd(a):
    from . import render, vary
    from .dsp import mono
    from .files import write
    s = studio(a)
    d = s.run(a.id)
    out = Path(a.out) if a.out else s.out(a.id) / ("takes" if a.takes else "stems" if a.stems else "files")
    done, end = [], "." + a.format.lstrip(".")
    shape = mono if a.mono else (lambda x: x)
    if a.stems:
        r = render.render(d, s.root, s.cache, keep=True)
        done = [write(out / f"{n.replace('/', '-')}{end}", shape(x)) for n, x in r["stems"].items()]
        done.append(write(out / f"place{end}", shape(r["wet"])))
    elif a.takes:
        done = [write(out / f"{a.id}-{i + 1}{end}", shape(render.render(vary.take(d, i, a.amount), s.root, s.cache)["mix"])) for i in range(a.takes)]
    else:
        done.append(write(out / f"{a.id}{end}", shape(render.render(d, s.root, s.cache)["mix"])))
    return Result("audio render", outputs=[rel(p) for p in done], text=[f"Wrote {len(done)} file(s) to {rel(out)}."])


@command("audio film", "put any sound file under any film; the pictures are copied untouched", arg("clip"), arg("sound", help="a sound ID here, or a sound file"), arg("--out", required=True), arg("--keep-own", type=float, default=0.0))
def film(a):
    from . import files
    s = Studio(Path(a.project or "."))
    p = Path(a.sound)
    if not p.is_file():
        p = studio(a).out(a.sound) / f"{a.sound}.wav"
        if not p.is_file():
            raise FlameError(f"There is no finished sound at {a.sound}.", "missing-file", fix=f"flame audio make {a.sound} first, or give a file.")
    d = files.film(s.path(a.clip), files.read(p, mono=False)[0], Path(a.out), a.keep_own)
    return Result("audio film", data=d, outputs=[rel(Path(a.out))], text=[f"Wrote {rel(Path(a.out))}: {d['seconds']} s."])


@command("audio feel", "change a sound's character with words: heavier=0.6 darker=0.3 (flame audio blocks words)", ID, arg("words", nargs="+", metavar="word=amount"), arg("--layer", help="one block or layer only"), arg("--as", dest="new", help="save as another sound"))
def feel_cmd(a):
    from . import feel, recipe
    s = studio(a)
    d = s.run(a.id)
    words = {}
    for w in a.words:
        k, _, v = w.partition("=")
        words[k] = float(v or 0.5)
    ls = [l for l in d["layers"] if not a.layer or l["name"] == a.layer or l["name"].startswith(a.layer + "/")]
    if not ls:
        raise FlameError(f"There is no layer called '{a.layer}'.", "unknown-layer", fix="Layers: " + ", ".join(dict.fromkeys(l["name"].split("/")[0] for l in d["layers"])))
    script = s.home(a.id) / "sound.py"
    if script.is_file() and not a.new:
        call = "".join(f", {k}={v:g}" for k, v in words.items())
        names = [a.layer] if a.layer else list(dict.fromkeys(l["name"].split("/")[0] for l in ls))
        text = script.read_text(encoding="utf-8")
        i = text.rfind("s.save(")
        if i < 0:
            raise FlameError("The script has no s.save() to put this in front of.", "script", str(script))
        script.write_text(text[:i] + "".join(f"s.feel({n!r}{call})\n" for n in names) + text[i:], encoding="utf-8")
        return Result("audio feel", outputs=[rel(script)], text=[f"Added to {rel(script)}: " + ", ".join(f"{k} {v:g}" for k, v in words.items())], next_action=f"flame audio make {a.id}")
    feel.apply(ls, words)
    sid = a.new or a.id
    d["id"] = sid
    f = s.home(sid) / "sound.json"
    recipe.save(f, d)
    return Result("audio feel", outputs=[rel(f)], text=[f"Wrote {rel(f)}."], next_action=f"flame audio make {sid}")


# --- judging ----------------------------------------------------------------------------------------------------------
@command("audio check", "what a careful ear would complain about, for a sound here or any sound file or film", arg("what", help="a sound ID or a file"), arg("--layers", action="store_true", help="also say what each layer is taken for by itself"))
def check_cmd(a):
    from . import check, files, meters, picture, render
    p = Path(a.what)
    if p.is_file():
        x = files.read(p, mono=False)[0]
        notes, rep = check.sound(x), meters.report(x)
        out = p.with_suffix(".check.jpg") if a.project is None else Path(a.project) / f"{p.stem}.check.jpg"
        picture.save(picture.draw(x, p.name, 1400), out)
        r = Result("audio check", data={"report": rep, "takenFor": [(n, round(float(v), 2)) for n, v in check.taken_for(x, 6)]}, outputs=[rel(out)], diagnostics=notes)
        r.text = [f"{p.name}: {rep['seconds']} s, {rep['loudness']} LUFS, peak {rep['truePeak']} dB, moves by {rep['range']} dB", "  balance (dB): " + "  ".join(f"{k} {v:.0f}" for k, v in rep["bands"].items()), "  a listening machine takes it for: " + ", ".join(f"{n} {v:.2f}" for n, v in r.data["takenFor"])]
        return r
    s = studio(a)
    d = s.make(a.what, film=False)
    r = _told(s, Result("audio check"), d)
    if a.layers:
        sp = d["recipe"].get("space") or {}
        from .dsp import space
        got = check.recognised(d["recipe"], d["result"]["stems"], (lambda y: y) if sp.get("kind") == "none" else lambda y: space(y, sp.get("kind", "outdoor"), sp.get("size", 1.0), wet=0.3))
        r.data["layersTakenFor"] = got
        r.text += ["", "Each layer by itself:"] + [f"  {n:28} {v['want']:.2f}  " + ", ".join(f"{q} {z:.2f}" for q, z in v["hears"]) for n, v in got.items()]
    _ = render
    return r


@command("audio critic", "one round with a critic who did not make the sound; the best version wins", ID, arg("--answer", help="the filled-in answer.json"), arg("--rounds", type=int, default=3))
def critic(a):
    from . import review
    s = studio(a)
    if not a.answer:
        d = review.packet(s, a.id, a.rounds)
        r = Result("audio critic", data={k: v for k, v in d.items() if k != "diagnostics"}, outputs=[rel(Path(d["packet"]))])
        r.text = [f"Round {d['round']} of {d['limit']} is ready. Start a fresh agent that has not seen this conversation, with exactly this sentence:", "", f"  Read {Path(d['packet']).resolve()}/BRIEF.md and do what it says. Look only at the files in that folder.", "", "No agent available? Fill in answer.json yourself with \"reviewer\": \"author\", and say so to the person."]
        r.next_action = f"flame audio critic {a.id} --answer {rel(Path(d['packet']) / 'answer.json')}"
        return r
    st = review.record(s, Path(a.answer))
    row, top = st["row"], review.best(st)
    who = {"independent": "an independent critic", "author": "the author", "person": "a person"}[row["reviewer"]]
    r = Result("audio critic", data={"rounds": st["rounds"], "best": top["n"]})
    r.text = [f"Round {row['n']}: {row['score']:g} of 100 from {who}, who {'listened' if row['basis'] == 'listened' else 'read pictures and numbers and did not listen'}", "  " + "  ".join(f"{k} {v:g}/{review.POINTS[k]}" for k, v in row["scores"].items())]
    r.text += [f"  {q.get('at', '')} s: {q['problem']} Instead: {q.get('instead', '')}" for q in row["fix"]]
    done = len([q for q in st["rounds"] if q.get("score") is not None])
    if top["n"] != row["n"]:
        r.text.append(f"Round {top['n']} is still the best with {top['score']:g} (version {top['version']}). Picture of both: {rel(review.side_by_side(s, a.id, top['version'], row['version']))}")
    if done >= a.rounds:
        if top["n"] != row["n"]:
            s.restore(a.id, top["version"])
            r.text.append(f"Round {top['n']} scored best, so its version is back. Nothing was deleted.")
        r.text.append("That was the last round.")
    else:
        r.text.append(f"Fix these in sounds/{a.id}/sound.py, make it, then ask for the next round.")
        r.next_action = f"flame audio critic {a.id}"
    return r


@command("audio compare", "two sounds side by side: pictures and numbers at equal loudness", arg("a"), arg("b"), arg("--out", default="build/audio/compare.jpg"))
def compare(a):
    from . import files, meters, picture
    from .synth import db
    s = Studio(Path(a.project or "."))

    def get(w):
        p = Path(w)
        if p.is_file():
            return p.name, files.read(p, mono=False)[0]
        sid, _, n = w.partition("@")  # my-sound@3 is version 3
        s2 = studio(a)
        f = (s2.out(sid) / "versions" / n if n else s2.out(sid)) / f"{sid}.wav"
        if not f.is_file():
            raise FlameError(f"There is no finished sound called '{w}'.", "not-found", fix=f"flame audio make {sid}")
        return w, files.read(f, mono=False)[0]
    pairs = [get(a.a), get(a.b)]
    pics, reps = [], []
    for n, x in pairs:
        rep = meters.report(x)
        reps.append(rep)
        pics.append(picture.draw(x * db(-16 - rep["loudness"]), f"{n}   {rep['loudness']} LUFS   moves by {rep['range']} dB   " + "  ".join(f"{k} {v:.0f}" for k, v in rep["bands"].items()), 1400, 110, 220, peak=1.0))
    out = picture.save(picture.stack(pics), s.root / a.out)
    rows = ["loudness", "loudest", "range", "truePeak", "centre", "width"]
    return Result("audio compare", data={"a": reps[0], "b": reps[1]}, outputs=[rel(out)], text=[f"{'':10}{pairs[0][0][:24]:>26}{pairs[1][0][:24]:>26}"] + [f"{k:10}{reps[0][k]:>26}{reps[1][k]:>26}" for k in rows] + [f"{k:10}{reps[0]['bands'][k]:>26}{reps[1]['bands'][k]:>26}" for k in reps[0]["bands"]])


@command("audio versions", "list every finished version of a sound, or bring one back", ID, arg("--restore", type=int, metavar="N"))
def versions(a):
    s = studio(a)
    if a.restore:
        s.restore(a.id, a.restore)
        return Result("audio versions", data={"restored": a.restore}, text=[f"Version {a.restore} of {a.id} is back. Newer ones are kept."], next_action=f"flame audio make {a.id}")
    v = s.versions(a.id)
    return Result("audio versions", data={"versions": v}, text=[f"{x['n']}: {rel(s.out(a.id) / 'versions' / str(x['n']))}" for x in v] or ["None yet."])
