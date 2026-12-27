"""flame audio ...: the commands. Each does one whole step of the work and says what to do next."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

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
@command("audio watch", "study a clip before scoring it: pictures with times, and every cut, flash and hit", arg("clip", help="a film: .mp4, .mov, .webm"), arg("--effect", help="a Flame FX effect in this project, for its named moments"), arg("--step", type=float, help="seconds between pictures"), arg("--from", dest="start", type=float, metavar="S", help="only this part, picture by picture: for the exact moment of a hit"), arg("--to", dest="end", type=float, metavar="S"))
def watch(a):
    from . import study
    s = studio(a)
    if a.start is not None or a.end is not None:
        d = s.closer(s.path(a.clip), a.start or 0.0, a.end if a.end is not None else (a.start or 0.0) + 1.0, a.step)
        return Result("audio watch", data=d, outputs=[rel(Path(p)) for p in d["pages"]], text=[f"{Path(d['clip']).name}, {d['from']:.2f} to {d['to']:.2f} s, a picture every {d['step']:.3f} s:"] + [f"  {rel(Path(p))}" for p in d["pages"]] + [f"  {e['at']:6.3f}  {study.label(e)}" for e in d["events"]])
    d = s.watched(s.path(a.clip), a.effect, a.step)
    r = Result("audio watch", data=d, outputs=[rel(Path(p)) for p in d["pages"]])
    r.text = [f"{Path(d['clip']).name}: {d['seconds']} s" + (", has its own sound" if d["hasSound"] else ", silent"), "", "Open these pictures and write down what happens, with times:"] + [f"  {rel(Path(p))}" for p in d["pages"]] + ["", "Measured:"]
    r.text += [f"  {e['at']:6.2f}  {study.label(e)}" + (f" until {e['until']:.2f}" if "until" in e else f"  force {e['force']:g}" if e["kind"] in ("flash", "burst") else "") for e in d["events"]]
    r.next_action = f"flame audio start my-sound --clip {a.clip}" + (f" --effect {a.effect}" if a.effect else "")
    return r


@command("audio start", "write a starter script for a sound, with a clip's moments already in it", ID, arg("--clip"), arg("--effect"), arg("--seconds", type=float), arg("--title"), arg("--ask", help="what the person asked for, in their own words; a critic is told"), arg("--style", choices=["anime", "realistic", "cartoon"], help="how their game looks: anime is big (the usual), realistic close and dry, cartoon short and round (low poly, studs)"))
def start(a):
    s = studio(a)
    if a.dry_run:
        return Result("audio start", data={"dryRun": True}, text=[f"Would write {rel(s.home(a.id) / 'sound.py')}." if not (s.home(a.id) / "sound.py").exists() else f"{rel(s.home(a.id) / 'sound.py')} is already there; nothing would change."])
    f = s.starter(a.id, a.seconds, a.clip, a.effect, a.title, a.ask, a.style)
    return Result("audio start", outputs=[rel(f)], text=[f"Wrote {rel(f)}.", "Turn it into your sound: flame audio blocks lists what there is."], next_action=f"flame audio make {a.id}")


@command("audio blocks", "list what a sound script can use, or explain some: blocks, sources, processors, places, words", arg("names", nargs="*", help="for example: roar impact \"roar(who='void')\", or: sources, processors, places, words"))
def blocks(a):
    from . import dsp, feel, kit, library_sources, places
    src = library_sources()

    def limits(r):
        return ", ".join(f"{k} {v[0]:g}..{v[1]:g}" if isinstance(v, tuple) else f"{k}: {'|'.join(map(str, v))}" if isinstance(v, list) else k for k, v in r.items())
    if not a.names:
        text, group = ["What a script can call (s = Sound(...)). `at` is the moment something is seen. Every block also takes gain (dB), pan (-1..1), name, and end, the moment by which its tails are gone.", ""], ""
        for n, (g, about, _) in kit.BLOCKS.items():
            if g != group:
                text.append(f"{g}:")
                group = g
            text.append(f"  {kit.signature(n)}\n      {about}")
        text += ["", kit.SIZES, "mood: " + ", ".join(__import__("flame_audio.made", fromlist=["MOODS"]).MOODS), "material: " + ", ".join(src.MATERIALS), "Sound(...) itself: flame audio blocks Sound", "space (the place everything happens in): " + ", ".join(dsp.SPACES),
                 "", "s.event(name, seconds) names a moment. s.layer(name, source, at, seconds, gain=, chain=[...]) adds one raw source: flame audio blocks sources."]
        return Result("audio blocks", data={"blocks": {n: {"group": g, "about": ab, "call": kit.signature(n)} for n, (g, ab, _) in kit.BLOCKS.items()}, "places": list(places.PLACES), "spaces": list(dsp.SPACES), "words": list(feel.WORDS)}, text=text)
    text, data = [], {}
    from .work import ONE
    said = {w: b for words, _, _, *lines in ONE for b in [k for k in re.findall(r"s\.(\w+)\(", " ".join(o for o in lines if isinstance(o, str))) if k in kit.BLOCKS and k != "hush"][:1] for w in words}
    known = {*kit.BLOCKS, *src.SOURCES, *dsp.EFFECTS, *(g for g, _, _ in kit.BLOCKS.values())}
    for n in a.names:
        if n.lower() in said and n not in known:  # their word for it, not ours
            text.append(f"'{n}' is the block {said[n.lower()]}:")
            n = said[n.lower()]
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
        elif n.lower() in ("sound", "settings", "master"):
            text += kit.SETTINGS
        elif n == "layer":
            text += kit.LAYER
        elif n in ("bus", "buses", "groups"):
            from .recipe import BUSES
            text += ["bus=, the group a sound is mixed in. When a leading group is loud, the ones under it step back:"] + [f"  {k}: leads {v[1]} of 5" for k, v in sorted(BUSES.items(), key=lambda b: -b[1][1])]
        elif n in {g for g, _, _ in kit.BLOCKS.values()}:
            text += [f"{n}:"] + [line for k, (g, about, _) in kit.BLOCKS.items() if g == n for line in (f"  {kit.signature(k)}", f"      {about}")]
        elif (called := n.partition("(")[0].strip()) in kit.BLOCKS:
            call, n = n, called
            g, about, fn = kit.BLOCKS[n]
            from . import audition
            text += [f"{kit.signature(n)}", f"  {about}"]
            if g not in ("mix", "recordings"):
                text += ["  It is made of these parts. Any of them can be told apart: s.level(\"" + (rows := audition.parts(call))[0].split("/")[0] + "/...\", -6), or s.feel(...):"]
                text += [f"    {p}" for p in rows]
                text += ["  Like every block it also takes gain and pan, as numbers or curves [[seconds, value], ...], and end=, the moment by which all its tails have faded out."]
        elif n in src.SOURCES:
            s = src.SOURCES[n]
            text += [f"source {n}: {s['about']}", "  defaults: " + ", ".join(f"{k}={v}" for k, v in src.controls(n).items()), "  limits: " + limits(s["ranges"])]
        elif n in dsp.EFFECTS:
            e = dsp.EFFECTS[n]
            text += [f"processor {n}: {e[1]}", "  defaults: " + ", ".join(f"{k}={v}" for k, v in dsp.controls(n).items()), "  limits: " + limits(e[2])]
        else:
            import difflib
            near = difflib.get_close_matches(n, ["sources", "processors", "places", "words", "Sound", "layer", "bus", *{g for g, _, _ in kit.BLOCKS.values()}, *kit.BLOCKS, *src.SOURCES, *dsp.EFFECTS], 3)
            raise FlameError(f"There is nothing called '{n}'.", "unknown-block", fix=("Did you mean " + ", ".join(near) + "?") if near else "flame audio blocks lists everything.")
        text.append("")
    return Result("audio blocks", data=data, text=text)


# --- making -----------------------------------------------------------------------------------------------------------
def _likes(rows) -> str:
    return ", ".join(f"{n} {v:.2f} at {t:g} s" + (f" ({', '.join(who[0])})" if who and who[0] else "") for n, v, t, *who in rows)


def _blow(h: dict) -> str:
    """The numbers of the biggest hit, with what they mean."""
    much = "a hard one; more silence before it adds nothing now, the hit itself has to" if h["jump"] >= 26 else "a hard one" if h["jump"] >= 14 else "soft: quieter before it, or a blink of silence" if h["jump"] < 8 else "firm"
    small = "a phone plays nearly all of it" if h["phone"] > -4 else "a phone loses much of it: more body between 300 Hz and 2 kHz" if h["phone"] < -9 else "a phone still has it"
    return f"the hit at {h['at']:g} s: jumps {h['jump']:g} dB in {h['rise']} ms ({much}), {h['phone']:g} dB on a phone ({small}), stands for {h['stands']:g} s"


def _told(s: Studio, r: Result, d: dict) -> Result:
    p, b = d["report"], d["report"]["bands"]
    r.data |= {k: v for k, v in d.items() if k not in ("diagnostics", "result", "recipe")}
    r.outputs += [rel(Path(d[k])) for k in ("film", "wav", "picture", "layerPicture") if k in d]
    r.text += [f"{d['id']}: {d['seconds']:g} s, {d['layers']} layers ({d['cache']['made']} made, {d['cache']['reused']} unchanged), version {d['version']}",
               f"  loudness {p['loudness']} LUFS, loudest moment {p['loudest']}, moves by {p['range']} dB, peak {p['truePeak']} dB", "  balance (dB): " + "  ".join(f"{k} {v:.0f}" for k, v in b.items())]
    if d.get("hit"):
        r.text.append("  " + _blow(d["hit"]))
    if d.get("takenFor"):
        r.text.append("  a listening machine takes it for: " + _likes(d["takenFor"]) + "  (what it resembles, not how good it is)")
    r.diagnostics += d["diagnostics"]
    return r


@command("audio make", "run a sound's script, render it, put it under its clip and say what could be better", arg("ids", nargs="*", help="one sound ID or several"), arg("--all", action="store_true", help="every sound of the project"), arg("--clip", help="a film to put it under, instead of the one in the script"), arg("--no-film", action="store_true"), arg("--keep-own", type=float, default=0.0, metavar="LEVEL", help="mix in the clip's own sound, 0 to 1"))
def make(a):
    s = studio(a)
    ids = s.ids() if a.all else list(dict.fromkeys(a.ids))
    if not ids:
        raise FlameError("Say which sound to make.", "missing", "ids", "You have: " + ", ".join(s.ids()) if s.ids() else "Start one: flame audio start <id>")
    if a.dry_run:
        ds = {i: s.run(i) for i in ids}
        return Result("audio make", data={"layers": len(ds[ids[0]]["layers"])} if len(ids) == 1 else {"sounds": {i: {"layers": len(d["layers"])} for i, d in ds.items()}}, text=[f"{i} is valid: {len(d['layers'])} layers, {d['seconds']:g} s. Nothing was rendered." for i, d in ds.items()])
    if len(ids) > 1:
        return _several(s, ids, a)
    d = s.make(ids[0], clip=a.clip, film=not a.no_film, keep_own=a.keep_own, say=_progress)
    r = _told(s, Result("audio make"), d)
    r.text.append(f"Look at {rel(Path(d['picture']))} and {rel(Path(d['layerPicture']))}: hits should stand up from what is around them.")
    if d["diagnostics"] and all(q.severity == "info" for q in d["diagnostics"]):
        r.text.append("No faults. The info lines below are questions, not orders: act on one only if the clip agrees with it.")
    r.next_action = f"flame audio check {ids[0]} --layers" if d["seconds"] <= 5 and not d["recipe"].get("clip") and not any(q.severity != "info" for q in d["diagnostics"]) else f"flame audio critic {ids[0]}" if not any(q.severity != "info" for q in d["diagnostics"]) else f"flame audio make {ids[0]}"
    return r


def _progress(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def _several(s: Studio, ids: list[str], a) -> Result:
    """Many sounds in one go: every script is checked before the first one is made, and each is told as soon as it is ready."""
    r, failed, ds = Result("audio make", data={"sounds": {}}), [], {}

    def no(i, e):
        failed.append(i)
        r.diagnostics.extend(e.diagnostics)
        _progress(f"  {i} stopped: {e.diagnostics[0].message}" if e.diagnostics else f"  {i} stopped")
    for i in ids:
        try:
            ds[i] = s.run(i)
        except FlameError as e:
            no(i, e)
    if failed:
        _progress(f"{len(failed)} of {len(ids)} cannot be made yet; making the others.")
    for n, i in enumerate(ds):
        try:
            d = s.make(i, ds[i], clip=a.clip, film=not a.no_film, keep_own=a.keep_own)
        except FlameError as e:
            no(i, e)
            continue
        r.data["sounds"][i] = {k: v for k, v in d.items() if k not in ("diagnostics", "result", "recipe")}
        r.outputs += [rel(Path(d[k])) for k in ("film", "wav", "picture") if k in d]
        p = d["report"]
        told = [f"{i}: {d['seconds']:g} s, {d['layers']} layers, {p['loudness']} LUFS" + (f"; taken for {_likes(d['takenFor'][:3])}" if d.get("takenFor") else "")]
        told += ["    " + _blow(d["hit"])] if d.get("hit") else []
        told += [f"    {q.code}: {q.message}" + (f"  Fix: {q.fix}" if q.fix else "") for q in d["diagnostics"]]
        _progress(f"[{n + 1}/{len(ds)}] {i}")
        r.text += [*told, f"    pictures: {rel(Path(d['picture']))}, {rel(Path(d['layerPicture']))}"]
    if failed:
        r.status = "failed"
        r.text.append(f"Not made: {', '.join(failed)}. What stopped them stands below.")
    r.next_action = f"flame audio make {failed[0]}" if failed else f"flame audio check {ids[0]} --layers"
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
    from . import check, render, vary
    from .dsp import mono
    from .files import write
    s = studio(a)
    d = s.run(a.id)
    out = Path(a.out) if a.out else s.out(a.id) / ("takes" if a.takes else "stems" if a.stems else "files")
    done, notes, end = [], [], "." + a.format.lstrip(".")
    shape = mono if a.mono else (lambda x: x)
    if a.stems:
        r = render.render(d, s.root, s.cache, keep=True)
        done = [write(out / f"{n.replace('/', '-')}{end}", shape(x)) for n, x in r["stems"].items()]
        done.append(write(out / f"place{end}", shape(r["wet"])))
    elif a.takes:
        xs = [render.render(vary.take(d, i, a.amount), s.root, s.cache)["mix"] for i in range(a.takes)]
        done, notes = [write(out / f"{a.id}-{i + 1}{end}", shape(x)) for i, x in enumerate(xs)], check.alike(xs)
    else:
        done.append(write(out / f"{a.id}{end}", shape(render.render(d, s.root, s.cache)["mix"])))
    return Result("audio render", outputs=[rel(p) for p in done], text=[f"Wrote {len(done)} file(s) to {rel(out)}."], diagnostics=notes)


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
    if a.dry_run:
        return Result("audio feel", data={"dryRun": True, "words": words, "layers": [l["name"] for l in ls]}, text=[f"Would change {len(ls)} layer(s) of {a.new or a.id}: " + ", ".join(f"{k} {v:g}" for k, v in words.items())])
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
@command("audio check", "what a careful ear would complain about, for a sound here or any sound file or film", arg("what", help="a sound ID or a file"), arg("more", nargs="*", help="more of them"), arg("--layers", action="store_true", help="also say what each layer is taken for by itself"), arg("--from", dest="start", type=float, metavar="S", help="look closely at one part only"), arg("--to", dest="end", type=float, metavar="S"))
def check_cmd(a):
    from . import check, files, meters, picture, render
    if a.more:
        import copy
        every, a.more = [a.what, *a.more], []
        got = []
        for w in every:
            b = copy.copy(a)
            b.what = w
            got.append(check_cmd(b))
        r = Result("audio check", data={"sounds": {w: g.data for w, g in zip(every, got)}}, outputs=[o for g in got for o in g.outputs], diagnostics=[q for g in got for q in g.diagnostics])
        r.text = [line for g in got for line in g.text]
        return r
    p = Path(a.what)
    if a.start is not None or a.end is not None:
        return _closely(a, p)
    if p.is_file():
        x = files.read(p, mono=False)[0]
        notes, rep = check.sound(x), meters.report(x)
        out = _beside(a, p, "check")
        picture.save(picture.draw(x, p.name, 1400), out)
        r = Result("audio check", data={"report": rep, "takenFor": [(n, round(v, 2), round(t, 1)) for n, v, t in check.taken_for(x, 6)]}, outputs=[rel(out)], diagnostics=notes)
        r.text = [f"{p.name}: {rep['seconds']} s, {rep['loudness']} LUFS, peak {rep['truePeak']} dB, moves by {rep['range']} dB", "  balance (dB): " + "  ".join(f"{k} {v:.0f}" for k, v in rep["bands"].items()), "  a listening machine takes it for: " + _likes(r.data["takenFor"])]
        return r
    s = studio(a)
    d = s.make(a.what, film=False)
    r = _told(s, Result("audio check"), d)
    if a.layers:
        sp = d["recipe"].get("space") or {}
        from .dsp import space
        got = check.recognised(d["recipe"], d["result"]["stems"], (lambda y: y) if sp.get("kind") == "none" else lambda y: space(y, sp.get("kind", "outdoor"), sp.get("size", 1.0), wet=0.3))
        r.data["layersTakenFor"] = got
        left = d["layers"] - len(got)
        r.text += ["", "Each layer by itself: how surely it is what it should be, and what it is taken for" + (f" (the loudest {len(got)}; {left} quieter or nameless ones left out)" if left else "")] + [f"  {n:28} {v['want']:.2f}  " + ", ".join(f"{q} {z:.2f}" for q, z in v["hears"]) for n, v in got.items()]
    _ = render
    return r


def _beside(a, p: Path, what: str) -> Path:
    """Where a picture of someone's file goes: into the project's build folder, never among the sounds they are about to import."""
    try:
        return studio(a).root / "build" / "audio" / "checked" / f"{p.stem}-{what}.jpg"
    except FlameError:
        return p.with_name(f"{p.stem}-{what}.jpg")


def _closely(a, p: Path) -> Result:
    """One part of a sound under a magnifying glass: its numbers, its picture, and what it is taken for moment by moment."""
    from . import check, ear, files, meters, picture, render
    from .synth import RATE, samples
    if p.is_file():
        x, marks, name, out = files.read(p, mono=False)[0], {}, p.name, _beside(a, p, "part")
    else:
        s = studio(a)
        d = s.run(a.what)
        x, marks, name, out = render.render(d, s.root, s.cache)["mix"], d.get("events") or {}, a.what, s.out(a.what) / f"{a.what}-part.jpg"
    t0, t1 = max(0.0, a.start or 0.0), min(len(x) / RATE, a.end if a.end is not None else len(x) / RATE)
    if t1 - t0 < 0.05:
        raise FlameError(f"There is nothing between {t0:g} and {t1:g} s; the sound lasts {len(x) / RATE:.2f} s.", "order", fix="--from comes before --to, in seconds.")
    part = x[samples(t0) if t0 else 0:samples(t1)]
    picture.save(picture.draw(part, f"{name}, {t0:g} to {t1:g} s", 1400, marks=marks, start=t0), out)
    at, sc = ear.scores(check.in_a_room(x), RATE)
    names, rep = ear.names(), meters.report(part)
    lines, seen = [], []
    inside = [i for i, t in enumerate(at) if t0 <= t <= t1] or [int(np.abs(at - (t0 + t1) / 2).argmin())]  # each look is a second long, around its middle
    for t, row in zip(at[inside], sc[inside]):
        top = [(names[i], round(float(row[i]), 2)) for i in np.argsort(-row)[:12] if names[i] not in check.DULL][:4]
        seen.append({"at": round(float(t), 2), "takenFor": top})
        lines.append(f"  {max(0, t - 0.48):4.1f} to {t + 0.48:4.1f} s  " + ", ".join(f"{k} {v:.2f}" for k, v in top))
    r = Result("audio check", data={"from": t0, "to": t1, "report": rep, "seen": seen}, outputs=[rel(out)])
    r.text = [f"{name} from {t0:g} to {t1:g} s: {rep['loudness']} LUFS, peak {rep['truePeak']} dB, moves by {rep['range']} dB", "  balance (dB): " + "  ".join(f"{k} {v:.0f}" for k, v in rep["bands"].items()), "  what a listening machine takes it for, second by second:", *lines]
    return r


@command("audio try", "play a few candidates by themselves, one next to the other: what each is taken for, how long it lasts, where its sound sits. Nothing in your project changes", arg("line", nargs="+", help="as in a script: \"impact(size=7, material='ice')\" \"say('hiyah', who='crowd')\". The moment can be left out. A generator works too: \"strike(material='steel', size=0.3)\". ';' puts several into one candidate"), arg("--like", help="try them in the space of this sound"), arg("--space", help="or in this one: hall, cave, outdoor, none ..."), arg("--no-recordings", action="store_true", help="everything made, nothing recorded, as with Sound(..., recordings=False)"))
def try_cmd(a):
    from . import audition
    s, space, size = studio(a), a.space or "outdoor", 1.0
    if a.like:
        d = s.run(a.like).get("space") or {}
        space, size = a.space or d.get("kind", "outdoor"), d.get("size", 1.0)
    out = s.root / "build" / "audio" / "try"
    got = audition.go(s.root, s.cache, a.line, out, space, size, _progress, not a.no_recordings)
    r = Result("audio try", data={"space": space, "tried": got}, outputs=[rel(out / "try.jpg")])
    for g in got:
        if "skipped" in g:
            r.text += [f"{g['n']}. {g['try']}", f"     skipped: {g['skipped']}"]
            continue
        b = g["bands"]
        r.text += [f"{g['n']}. {g['try']}", "     heard as " + ", ".join(f"{n} {v:.2f}" for n, v in g["heardAs"]), f"     lasts {g['lasts']:.2f} s, loudest {g['peakAt']:+.2f} s from its moment, {g['layers']} layer{'s' if g['layers'] > 1 else ''}; " + "  ".join(f"{k} {v:.0f}" for k, v in b.items())]
    r.text.append("Each is brought to the same loudness. The machine ear says what a sound resembles, not whether it is good; differences under 0.1 mean nothing.")
    return r


@command("audio takes", "make the same block ten times with other dice and rank them by how surely they are heard as what they should be, alone and in the mix", ID, arg("name", help="a block or layer in that sound, such as roar"), arg("-n", "--count", type=int, default=10))
def takes_cmd(a):
    from . import check, ear, library_sources, recipe, render
    from .files import write
    from .kit import retake
    from .synth import RATE
    s = studio(a)
    d = s.run(a.id)
    mine = [l for l in d["layers"] if l["name"] == a.name or l["name"].startswith(a.name + "/")]
    if not mine:
        raise FlameError(f"There is no block or layer called '{a.name}'.", "unknown-layer", fix="Names: " + ", ".join(dict.fromkeys(l["name"].split("/")[0] for l in d["layers"])))
    src, known, names = library_sources().SOURCES, set(ear.names()), ear.names()

    def height(l):
        g = l.get("gain", 0)
        return max(p[1] for p in g) if isinstance(g, list) else g
    lead = max((l for l in mine if any(k in known for k in src[l["source"]]["like"])), key=height, default=None)
    want = [k for k in src[lead["source"]]["like"] if k in known] if lead else []
    fine = {k for l in mine for k in src[l["source"]]["like"]} | check.DULL
    for f in (("Animal", "Wild animals", "Domestic animals, pets", "Roar", "Bird", "Dog"), ("Water", "Liquid", "Splash, splatter", "Ocean"), ("Music", "Musical instrument", "Bell", "Chime"), ("Vehicle", "Engine"), ("Explosion", "Boom"), ("Human voice", "Speech", "Shout", "Screaming")):
        fine |= set(f) if fine & set(f[2:] or f) else set()  # a lion that is also heard as an animal is no mistake
    alone = len(mine) == len(d["layers"])
    names_mine = {l["name"] for l in mine}
    first = min(recipe.moment(l.get("at", 0), d.get("events") or {}, l["name"]) for l in mine)
    got = []
    now_ = next((i for i in range(1, 200) if [l["seed"] for l in retake(mine, d.get("seed", 1), i)] == [l.get("seed") for l in mine]), 0)  # 0: the dice it was born with
    for i in dict.fromkeys([now_, *range(1, a.count + 1)]):
        new = {l["name"]: l for l in (mine if i == now_ else retake(mine, d.get("seed", 1), i))}
        one = {**d, "moments": [], "layers": list(new.values())}
        done = render.render(one, s.root, s.cache, keep=True)
        x, last = done["mix"], max(at + len(y) for at, y in done["stems"].parts.values()) / RATE

        def heard(y):
            at, sc = ear.scores(check.in_a_room(y), RATE)
            now = (at >= first - 0.7) & (at <= last + 0.5)
            m = sc[now].max(0) if now.any() else sc.max(0)
            return m, max((float(m[names.index(k)]) for k in want), default=0.0)
        m, good = heard(x)
        among = good if alone and not d.get("moments") else heard(render.render({**d, "layers": [new.get(l["name"], l) if l["name"] in names_mine else l for l in d["layers"]]}, s.root, s.cache)["mix"])[1]  # the whole sound exactly as it would be made: a take that is sure of itself alone may still drown in it
        k, wrong = next(((names[j], float(m[j])) for j in np.argsort(-m) if names[j] not in fine), ("nothing", 0.0))
        got.append({"take": i, "now": i == now_, "is": round(good, 2), "inTheMix": round(among, 2), "takenFor": k, "wrong": round(wrong, 2), "file": str(write(s.out(a.id) / "takes" / f"{a.name.replace('/', '-')}-{i}.wav", x))})
    got.sort(key=lambda g: g["wrong"] - g["is"] - 1.5 * g["inTheMix"])
    r = Result("audio takes", data={"wanted": want, "takes": got}, outputs=[rel(Path(got[0]["file"]).parent)])
    r.text = [f"{a.name}, {len(got)} takes, best first. How surely it is heard as {' or '.join(want[:2]) or 'itself'}:"] + [f"  {'as it is' if g['take'] == now_ else 'take ' + format(g['take'], '3')}  alone {g['is']:.2f}  in the mix {g['inTheMix']:.2f}  mistaken for {g['takenFor']} {g['wrong']:.2f}" for g in got]
    r.text.append(("What you have is already the best of these. " if got[0]["take"] == now_ else f'Use one: s.take("{a.name}", {got[0]["take"]}) anywhere after the line that adds it. ') + "Differences under 0.1 mean nothing.")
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
            d = s.bring_back(a.id, top["version"], _progress)
            r.outputs = [rel(Path(d[k])) for k in ("wav", "film") if d.get(k)]
            r.text.append(f"Round {top['n']} scored best, so version {top['version']} is back: the script, the sound{' and the film' if d.get('film') else ''}. Nothing was deleted; version {row['version']} is still in flame audio versions {a.id}.")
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
        d = s.bring_back(a.id, a.restore, _progress)
        return Result("audio versions", data={"restored": a.restore}, outputs=[rel(Path(d[k])) for k in ("wav", "film") if d.get(k)], text=[f"Version {a.restore} of {a.id} is back: the script, the sound{' and the film' if d.get('film') else ''}. Newer ones are kept."])
    v = s.versions(a.id)
    return Result("audio versions", data={"versions": v}, text=[f"{x['n']}: {rel(s.out(a.id) / 'versions' / str(x['n']))}" for x in v] or ["None yet."])


@command("audio import", "bring a sound file into the project with a note about who owns it", arg("file"), arg("--licence", "--license", dest="licence", default="unknown", help="own, cc0, cc-by, cc-by-sa, cc-by-nc, royalty-free, roblox, permission or unknown"), arg("--author", default=""), arg("--source", default="", help="where it came from"), arg("--note", default=""), arg("--name"))
def import_cmd(a):
    from . import rights
    s = studio(a)
    if a.dry_run:
        return Result("audio import", data={"dryRun": True}, text=[f"Would copy {Path(a.file).name} into {rel(s.root / 'audio')} and note its licence: {a.licence}."])
    p, d = rights.bring(s, a.file, a.licence, a.author, a.source, a.note, a.name)
    m = rights.LICENCES[d["licence"]]
    r = Result("audio import", data=d, outputs=[rel(p)])
    r.text = [f"{rel(p)}: {d['seconds']:g} s, {'mono' if d['channels'] == 1 else 'stereo'}, {d['licence']} ({m[0]}).", f"In a game: {'yes' if m[1] else 'no'}. Passing the file itself on: {'yes' if m[2] else 'no'}." + (" It needs a credit line; export writes it." if m[3] else ""), f'Use it: s.play("audio/{p.name}", 1.0)   or in game.json under music.']
    if not m[1]:
        r.text.append("Export will refuse it until the licence is known and allows it.")
    return r


@command("audio game", "write or extend sounds/game.json: everything the game should play", arg("--add", nargs="+", default=[], metavar="PART", help="starters: materials, interface, engines, zones"))
def game_cmd(a):
    from . import pack
    s = studio(a)
    f, d, did = pack.start(s, a.add, not a.dry_run)
    if a.dry_run:
        return Result("audio game", data={"dryRun": True, "adds": did}, text=[f"Would add {', '.join(did)} to {rel(f)}." if did else "Nothing new to add."])
    r = Result("audio game", data={k: v for k, v in d.items() if k != "help"}, outputs=[rel(f)], next_action="flame audio export")
    r.text = [f"Added {', '.join(did)}." if did else "Nothing new to add."] + [f"  {k}: {v}" for k, v in pack.HELP.items()]
    r.text.append("Edit it, then: flame audio export")
    return r


@command("audio export", "bake everything in sounds/game.json into files, modules and instructions for Roblox", arg("--out", help="folder; build/audio-pack if left out"), arg("--force", action="store_true", help="make every file again"))
def export_cmd(a):
    from . import pack
    s = studio(a)
    if a.dry_run:
        items, more = pack.plan(s, pack.load(s))
        return Result("audio export", data={"dryRun": True, "sounds": [i["id"] for i in items]}, text=[f"Would pack {len(items)} sounds in {sum(len(i['recipes']) for i in items)} files into {rel(Path(a.out) if a.out else s.root / 'build' / 'audio-pack')}: " + ", ".join(i["id"] for i in items)])
    d = pack.export(s, Path(a.out) if a.out else None, None if a.json else print, a.force)
    r = Result("audio export", data={"files": d["files"], "bytes": d["bytes"], "sounds": d["sounds"], "engines": list(d["more"]["engines"]), "zones": list(d["more"]["zones"]), "music": list(d["more"]["music"]), "withoutId": d["missing"], "changedSinceImport": d["stale"], "madeAgain": d["rebaked"]}, outputs=[rel(d["out"])], diagnostics=d["diagnostics"])
    r.text = [f"{len(d['sounds'])} sounds in {d['files']} files, {d['bytes'] / 2 ** 20:.1f} MB, in {rel(d['out'])}. {d['rebaked']} made new, the rest was still right.", "Nothing was uploaded. The person has to import the files; INSTALL.md says how."]
    if d["missing"]:
        r.text.append(f"{len(d['missing'])} file(s) have no asset ID yet and stay silent in the game.")
        r.next_action = "flame audio ids --from <list of names and IDs>"
    return r


@command("audio ids", "write down the asset IDs Roblox gave the imported files", arg("pairs", nargs="*", metavar="name=id"), arg("--from", dest="src", help="a text file with one name and ID per line"))
def ids_cmd(a):
    from . import pack
    s = studio(a)
    pairs = [tuple(p.split("=", 1)) for p in a.pairs if "=" in p]
    if len(pairs) != len(a.pairs):
        raise FlameError("Write each one as name=id.", "bad-id", fix="For example: flame audio ids boom-1=1234567890")
    if a.src:
        pairs += pack.parse_ids(Path(a.src).read_text(encoding="utf-8"))
    if not pairs:
        d = pack.ids(s)
        return Result("audio ids", data={k: v["id"] for k, v in d.items()}, text=[f"{k} = {v['id']}" for k, v in d.items()] or ["No IDs yet. flame audio ids name=id ..., or --from a text file."])
    if a.dry_run:
        return Result("audio ids", data={"dryRun": True, "set": dict(pairs)}, text=["Would write down: " + ", ".join(f"{k} = {v}" for k, v in pairs)])
    n, notes = pack.set_ids(s, pairs)
    left = [k for k in pack.read_json(s.root / "build" / "audio-pack" / "pack.json")["files"] if k not in pack.ids(s)]
    return Result("audio ids", data={"set": n, "withoutId": left}, diagnostics=notes, outputs=[rel(s.root / "sounds" / "ids.json")], text=[f"{n} ID(s) written. " + (f"{len(left)} file(s) still have none: {', '.join(left[:8])}{' ...' if len(left) > 8 else ''}" if left else "Every file has one."), "FlameSoundIds.luau and FlameAudio.rbxmx in the pack are up to date; put them in the game again."])


@command("audio music", "study a music file: tempo, bars and where it can loop without a seam", arg("file"))
def music_cmd(a):
    from . import files, music
    s = studio(a)
    q = music.study(files.read(s.path(a.file))[0])
    r = Result("audio music", data=q)
    r.text = [f"Tempo {q['bpm']:g}, first beat at {q['firstBeat']:.2f} s (sure: {q['sure']:.2f} of 1)" if q["bpm"] else "No steady beat."] + [f"  loops from {l['start']:.2f} to {l['end']:.2f} s, alike {l['likeness']:.2f}" for l in q["loops"][:4]] + ['In game.json: "music": {"calm": {"file": "' + str(a.file) + '"}}. The best loop is used unless you give "loop": [start, end].']
    return r


@command("audio library", "finished sounds that explain themselves: list, find <words>, show <name>, use <name>, save <id>", arg("do", nargs="?", default="list", choices=["list", "find", "show", "use", "save"]), arg("what", nargs="*", help="words to look for, a name, or a name and changes like colder=0.6"),
         arg("--as", dest="new", help="use: the ID of the new sound"), arg("--name", help="save: name of the reference"), arg("--title"), arg("--about"), arg("--use", help="save: what it is for"), arg("--direction", help="save: the idea behind it"), arg("--why", action="append", help="save: a decision and its reason; can be repeated"),
         arg("--mistake", action="append", help="save: what to avoid; can be repeated"), arg("--try", dest="change", action="append", help="save: a change worth trying; can be repeated"), arg("--tags", help="save: words to find it by, separated by commas"), arg("--category"), arg("--author", default=""), arg("--licence", default=""),
         arg("--to", choices=["project", "shared"], default="project", help="save: only this project, or every project on this computer"), arg("--replace", action="store_true"))
def library_cmd(a):
    from . import library
    s = studio(a)
    if a.do in ("list", "find"):
        got = [d for _, d in library.find(s, " ".join(a.what))] if a.do == "find" or a.what else library.every(s)
        r = Result("audio library", data={"references": [{k: d[k] for k in ("name", "title", "category", "tags", "about", "use", "seconds", "loop", "where")} for d in got]})
        last = None
        for d in got[:12] if a.do == "find" else got:
            if a.do == "list" and d["category"] != last:
                last = d["category"]
                r.text.append(f"{last}:")
            r.text.append(f"  {d['name']:<22} {d['about']}" + ("" if d["where"] == "flame" else f"  ({d['where']})"))
        r.text = r.text or ["Nothing like that. flame audio library lists everything."]
        if got:
            r.next_action = f"flame audio library show {got[0]['name']}"
        return r
    if not a.what:
        raise FlameError(f"Say which one: flame audio library {a.do} <name>.", "missing", "what")
    if a.do == "show":
        d = library.get(s, a.what[0])
        f = d["folder"]
        return Result("audio library", data={k: v for k, v in d.items() if k != "folder"}, outputs=[str(f / x) for x in ("preview.ogg", "sound.jpg", "layers.jpg", "sound.py")], text=[*library.tell(d), "", "The script:", "", *["    " + x for x in (f / "sound.py").read_text(encoding="utf-8").splitlines()]] if (f / "sound.py").is_file() else library.tell(d), next_action=f"flame audio library use {d['name']} --as my-{d['name']}")
    if a.dry_run:
        return Result("audio library", data={"dryRun": True}, text=[f"Would {'copy' if a.do == 'use' else 'keep'} {a.what[0]}" + (f" as sounds/{a.new}" if a.do == "use" and a.new else "") + ". Nothing was written."])
    if a.do == "use":
        from .feel import WORDS
        feel, new = {}, a.new
        for w in a.what[1:]:
            k, eq, v = w.partition("=")
            if not eq and k not in WORDS and not new:  # library use heavy-impact my-slam
                new = k
                continue
            try:
                feel[k] = float(v or 0.5)
            except ValueError:
                raise FlameError(f"'{w}' is not a word with an amount.", "bad-amount", w, "For example colder=0.6") from None
        new = new or f"my-{a.what[0]}"
        home = library.use(s, a.what[0], new, feel)
        return Result("audio library", data={"id": new, "from": a.what[0], "changed": feel}, outputs=[rel(home / "sound.py")], text=[f"{a.what[0]} is now sounds/{new}" + (f", {', '.join(f'{k} by {v:g}' for k, v in feel.items())}" if feel else "") + ". Its script is yours to change."], next_action=f"flame audio make {new}")
    notes = {"title": a.title, "about": a.about, "use": a.use, "direction": a.direction, "why": a.why, "mistakes": a.mistake, "change": a.change, "tags": [t.strip() for t in (a.tags or "").split(",") if t.strip()], "category": a.category, "author": a.author, "licence": a.licence}
    d = library.save(s, a.what[0], {k: v for k, v in notes.items() if v}, a.name, a.to, a.replace)
    r = Result("audio library", data={k: v for k, v in d.items() if k != "folder"}, outputs=[rel(d["folder"])], text=[f"Kept as '{d['name']}'. Find it again with: flame audio library find {' '.join(library.words(d['title'])[:2])}"])
    empty = [k for k, v in (("--use", d["use"]), ("--why", d["why"]), ("--mistake", d["mistakes"])) if not v]
    if empty:
        r.text.append("It would teach more with " + ", ".join(empty) + ". Save it again with --replace.")
    return r
