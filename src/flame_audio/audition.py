"""Trying things: a handful of candidates, each played by itself, measured the same way and drawn under one another."""
from __future__ import annotations

import ast
import inspect
import re
from pathlib import Path

import numpy as np

from . import check, ear, files, library_sources, meters, picture, recipe, render
from .core import FlameError
from .kit import BLOCKS, Sound
from .synth import RATE, db, samples

TIMES = {"at", "start", "until", "hit", "collapse", "burst"}  # what they are called where a block asks for a moment
LEAD = 1.2  # room for whatever comes before the moment, such as a breath or a fall
ROOM = 14.0


def _value(text: str):
    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text


def calls(text: str) -> list[tuple[str, list, dict]]:
    """'impact(size=7, material="ice")', 's.impact(0, size=7)' and 'impact size=7 material=ice' all mean the same. ';' puts several blocks into one candidate."""
    out = []
    for one in re.split(r";(?![^(\[]*[)\]])", text):
        one = re.sub(r"^\s*s\.", "", one).strip()
        if not one:
            continue
        if re.fullmatch(r"[a-z_]+(\s+\w+=\S+)*", one):
            name, *rest = one.split()
            out.append((name, [], {k: _value(v) for k, _, v in (p.partition("=") for p in rest)}))
            continue
        try:
            c = ast.parse(one, mode="eval").body
            if not isinstance(c, ast.Call) or not isinstance(c.func, ast.Name):
                raise ValueError
            out.append((c.func.id, [ast.literal_eval(a) for a in c.args], {k.arg: ast.literal_eval(k.value) for k in c.keywords}))
        except (ValueError, SyntaxError, TypeError):
            raise FlameError(f"Cannot read '{one}'.", "script", fix="Write it as in a script, with plain numbers: \"impact(size=7, material='ice')\"") from None
    return out


def build(text: str, space: str, size: float, recordings: bool = True) -> dict:
    """The candidate as a sound of its own, only as long as it needs to be."""
    s = Sound("try", ROOM, space=space, space_size=size, duck=0, recordings=recordings)
    sources = library_sources().SOURCES
    for name, a, k in calls(text):
        if name not in BLOCKS and name in sources:  # a bare generator, as a layer of its own
            if a:
                raise FlameError(f"'{name}' is a generator. Give its settings by name.", "script", fix=f"{name}(size=2, seconds=1)")
            secs, gain, chain = k.pop("seconds", sources[name].get("seconds") or 1.5), k.pop("gain", -6), k.pop("chain", None)
            s.layer(name, name, LEAD, min(secs, ROOM - LEAD - 1), gain, **({"chain": chain} if chain else {}), **k)
            continue
        fn = getattr(s, name)  # answers with the nearest name when there is no such block
        want = [p for p in inspect.signature(fn).parameters.values() if p.name != "self"]
        given = dict(zip([p.name for p in want], a)) | k
        if a and want[0].name in TIMES and isinstance(a[0], str):  # say("woahhh"): the moment was left out
            given = dict(zip([p.name for p in want[1:]], a)) | k
        first = next((p.name for p in want if p.name in TIMES), None)
        if first and given.get(first) is None:
            given[first] = 0
        lost = [p.name for p in want if p.default is p.empty and p.kind is p.POSITIONAL_OR_KEYWORD and p.name not in given]
        if lost:
            raise FlameError(f"{name} also needs {' and '.join(lost)}.", "script", fix=f"{name}(0, " + ", ".join(f"{x}=1.5" if x in TIMES else f"{x}=..." for x in lost) + ")")
        for q in (TIMES | {"end"}) & set(given):
            if isinstance(given[q], (int, float)):
                given[q] = given[q] + LEAD
        fn(**given)
    d = s.d
    if not d["layers"]:
        raise FlameError(f"'{text}' makes no sound by itself.", "script", fix="Add a block it can work on: \"roar(); muffle(0.5)\"")
    wrong = [q for q in recipe.problems(d) if q.severity == "error"]
    if wrong:
        raise FlameError(f"'{text}' has {len(wrong)} problem(s).", diagnostics=wrong)
    end = max(l.get("at", 0) + l.get("seconds", 1) for l in d["layers"])
    d["seconds"] = round(min(ROOM, max(1.0, end + 0.5)), 3)
    return d


def parts(call: str) -> list[str]:
    """What a block is made of when it is called with nothing but its moment, or as somebody wrote it: roar(who='void')."""
    name, _, given = call.partition("(")
    want = [p for p in inspect.signature(getattr(Sound, name)).parameters.values() if p.default is p.empty and p.name in TIMES | {"collapse"} and p.name not in ("at", "start")]
    d = build(call if given else f"{name}(0" + "".join(f", {p.name}=1.5" for p in want) + ")", "outdoor", 1.0) if name != "ambience" or given else build("ambience('forest', seconds=6)", "outdoor", 1.0)

    def loud(g):
        return max(p[1] for p in g) if isinstance(g, list) else g
    rows = []
    for l in d["layers"]:
        at = float(l.get("at", 0)) - LEAD if name != "ambience" else 0
        rows.append(f"{l['name']:22} {l['source']:10} {loud(l.get('gain', 0)):+5.0f} dB  at {at:+.2f} s" + (f" for {l['seconds']:.1f} s" if l.get("seconds") else "") + f"  {l.get('why', '')}")
    return rows


def heard(x: np.ndarray) -> np.ndarray:
    """What it is taken for, over five readings a little apart: a single reading of a short sound is a throw of the dice."""
    return np.mean([ear.scores(check.in_a_room(np.pad(x, ((samples(0.16 * i), 0), (0, 0)))), RATE)[1].max(0) for i in range(5)], 0)


def tell(x: np.ndarray) -> dict:
    """The numbers that separate one candidate from another."""
    rep = meters.report(x)
    t, v = meters.moments(x)
    top = float(v.max())
    on = t[v > top - 30]
    return {"loudness": rep["loudness"], "loudest": rep["loudest"], "peakAt": round(float(t[int(np.argmax(v))]) - LEAD, 2), "lasts": round(float(on[-1] - on[0]) if len(on) else 0, 2), "bands": rep["bands"]}


def go(root: Path, cache: Path, texts: list[str], out: Path, space: str = "outdoor", size: float = 1.0, say=lambda text: None, recordings: bool = True) -> list[dict]:
    names, got, pics = ear.names(), [], []
    plans = []  # every mistake first, before anything takes time; one bad candidate does not take the good ones with it
    for t in texts:
        try:
            plans.append(build(t, space, size, recordings))
        except FlameError as e:
            plans.append(e)
        except (TypeError, ValueError, ZeroDivisionError, IndexError) as e:
            plans.append(FlameError(f"'{t}' could not be built: {e}", "script", fix="Check its numbers against: flame audio blocks " + t.split("(")[0].strip()))
    if all(isinstance(p, FlameError) for p in plans):
        raise plans[0] if len(plans) == 1 else FlameError("None of these can be played.", "script", diagnostics=[q for p in plans for q in p.diagnostics])
    for old in [*out.glob("try*.jpg"), *(f for f in out.glob("*.wav") if f.stem.isdigit())]:  # what an earlier try left would sit among the new ones
        old.unlink()
    for i, (t, d) in enumerate(zip(texts, plans), 1):
        if isinstance(d, FlameError):
            got.append({"n": i, "try": t, "skipped": d.diagnostics[0].message + (" " + d.diagnostics[0].fix if d.diagnostics[0].fix else "")})
            continue
        say(f"{i} of {len(texts)}: {t}")
        x = render.render(d, root, cache)["mix"]
        m = heard(x)
        order = [j for j in np.argsort(-m) if names[j] != "Silence"][:4]
        row = {"n": i, "try": t, **tell(x), "heardAs": [[names[j], round(float(m[j]), 2)] for j in order], "layers": len(d["layers"]), "file": str(files.write(out / f"{i}.wav", x))}
        got.append(row)
        pics.append(picture.draw(x * db(-16 - row["loudness"]), f"{i}. {t[:90]}   ->  " + ", ".join(f"{n} {v}" for n, v in row["heardAs"][:3]), 1200, 50, 130))
    for a in range(0, len(pics), 5):
        picture.save(picture.stack(pics[a:a + 5]), out / f"try{'' if a == 0 else a // 5 + 1}.jpg")
    return got
