"""The critic loop: show the finished picture to someone who has never seen the code, write down what they say, fix it, keep the best.

Flame prepares the pictures, keeps every version and does the counting. It never scores anything itself: a round without an answer
from a reviewer stays unscored, and only scored versions compete."""
from __future__ import annotations

import secrets
import shutil
import time
from pathlib import Path

import jsonschema
from PIL import Image

from . import eyes, render
from .core import Diagnostic, FlameError, read_json, write_json, write_text
from .project import Project

RUBRIC = [("impact", 20, "The hit", "A quiet beat, then a strike that feels huge: light, shake, debris, a change you could feel. What it leaves behind."),
          ("motion", 20, "Life in the movement", "Wind-up, burst, overshoot, settling. Turns and strikes that speed up. Nothing slides, hangs still or moves at one even speed."),
          ("shapes", 15, "Quality of the art", "Strong silhouettes, designed edges and textures. Nothing looks like a plain primitive, a blurry blob or a placeholder."),
          ("scale", 10, "Size and presence", "Far bigger than the caster, filling and even leaving the picture, with small detail beside the large shapes."),
          ("light", 10, "Light", "White-hot cores inside coloured edges, bloom, and light that really falls on the ground, the fog and the people."),
          ("colour", 10, "Colour", "A clear family of colours with one contrasting partner that has its own job."),
          ("staging", 10, "Camera and story", "You always know where to look and what is happening. Shots change with the action. The people read."),
          ("depth", 5, "Depth", "Things in front, in the middle and far behind; a floor or a sky that belongs to the scene.")]
POINTS = {k: p for k, p, *_ in RUBRIC}
ANSWER = {"type": "object", "additionalProperties": False, "required": ["packet", "reviewer", "scores", "fixes"], "properties": {
    "packet": {"type": "string"}, "reviewer": {"enum": ["independent", "author", "person"]},
    "scores": {"type": "object", "additionalProperties": False, "required": list(POINTS), "properties": {k: {"type": "object", "additionalProperties": False, "required": ["points"], "properties": {"points": {"type": ["number", "null"], "minimum": 0, "maximum": p}, "why": {"type": "string", "maxLength": 800}}} for k, p in POINTS.items()}},
    "keep": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 500}},
    "fixes": {"type": "array", "maxItems": 6, "items": {"type": "object", "additionalProperties": False, "required": ["at", "see", "change"], "properties": {"at": {"type": ["string", "number"]}, "see": {"type": "string", "maxLength": 800}, "change": {"type": "string", "maxLength": 800}}}}}}


def _home(p: Project, eid: str) -> Path:
    return p.state / "critic" / eid


def state(p: Project, eid: str) -> dict:
    f = _home(p, eid) / "state.json"
    return read_json(f) if f.exists() else {"effect": eid, "limit": 3, "rounds": []}


def sources(p: Project, eid: str) -> list[Path]:
    """Every file that makes this effect what it is."""
    folder = p.effect_path(eid).parent
    out = [f for f in sorted(folder.rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
    d = read_json(p.effect_path(eid))
    out += [p.root / "clips" / f"{l['clip']}.json" for l in d["layers"] if l["kind"] == "pose"]
    out += [p.root / a["source"] for a in d.get("assets", []) if isinstance(a.get("source"), str) and not a["source"].startswith("flame:")]
    return [f for f in dict.fromkeys(out) if f.is_file()]


def save(p: Project, eid: str, name: str) -> Path:
    to = _home(p, eid) / name
    shutil.rmtree(to, ignore_errors=True)
    for f in sources(p, eid):
        q = to / f.resolve().relative_to(p.root.resolve())
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, q)
    return to


def restore(p: Project, eid: str, name: str) -> list[str]:
    src = _home(p, eid) / name
    if not src.is_dir():
        raise FlameError(f"There is no saved version '{name}'.", "unknown-version", fix="Saved: " + ", ".join(sorted(q.name for q in _home(p, eid).glob("*") if q.is_dir())))
    done = []
    for f in sorted(src.rglob("*")):
        if f.is_file():
            q = p.root / f.relative_to(src)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, q)
            done.append(str(f.relative_to(src)))
    return done


def packet(p: Project, eff, plan: dict, art, limit: int, reference: Path | None = None, say=None) -> dict:
    eid, s = eff.id, state(p, eff.id)
    s["limit"] = limit
    if s["rounds"] and s["rounds"][-1]["score"] is None:
        s["rounds"].pop()  # nobody answered the last packet; this one replaces it
    if len(s["rounds"]) >= limit:
        raise FlameError(f"All {limit} rounds are used.", "rounds-used", eid, f"flame critic {eid} --rounds {limit + 1} allows another. flame critic {eid} --new starts over and keeps every saved version.")
    n, token = len(s["rounds"]) + 1, secrets.token_hex(4)
    out = p.root / "build" / "critic" / eid / f"round-{n}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    sa = (eff.data, plan, art, True)
    movie = out / "movie.mp4"
    render.movie(sa, movie, eyes.FPS, (640, 360), say=say, memory=p.state / "tmp" / "film")
    f = eyes.decode(movie, (640, 360))
    m = eyes.measure(f, named=eff.markers)
    strip = eyes.strips(f, out, "motion", title="every tenth of a second", width=400)
    big = eyes.moments(m)
    stills = []
    for t, im in zip(big, render.frames(sa, big, (1280, 720))):
        stills.append(out / f"still-{t:05.2f}s.jpg")
        Image.fromarray(im).save(stills[-1], quality=92)
    ref = []
    if reference:
        g = eyes.decode(reference, (640, 360))
        ref = eyes.strips(g, out, "reference", title="REFERENCE, every tenth of a second", width=400)
    write_text(out / "BRIEF.md", _brief(eff.data, m, strip, stills, ref))
    write_json(out / "answer.json", {"packet": token, "reviewer": "independent", "scores": {k: {"points": None, "why": ""} for k in POINTS}, "keep": [], "fixes": []})
    save(p, eid, f"round-{n}")
    s["rounds"].append({"n": n, "packet": token, "saved": f"round-{n}", "score": None, "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    write_json(_home(p, eid) / "state.json", s)
    return {"packet": str(out), "token": token, "round": n, "rounds": limit, "pictures": len(strip) + len(stills) + len(ref), "measured": eyes.summary(m), "notes": eyes.notes(m)}


def _brief(d: dict, m: dict, strip, stills, ref) -> str:
    q = d.get("request", {})
    keep = "\n".join(f"- {x}" for x in q.get("keep", []))
    rows = "\n".join(f"| {k} | {p} | {t} | {look} |" for k, p, t, look in RUBRIC)
    names = lambda fs: "\n".join(f"- `{x.name}`" for x in fs)
    return f"""# Be the critic of a {m['seconds']:g}-second game effect

You have not seen how this was made, and you must not go looking: open only the files in this folder. Somebody will fix what you point at, so be honest and exact. Polite scores waste everyone's time.

## What was asked for

{q.get('prompt') or 'No written brief.'}
{chr(10) + 'It must keep:' + chr(10) + keep if keep else ''}
## What to look at

The effect in motion. Read the frames left to right, row by row, like a comic, and imagine them playing:
{names(strip)}

Large stills of its key moments:
{names(stills)}
{chr(10) + 'The reference that sets the bar. Compare size, light, movement and detail with it, not only the idea:' + chr(10) + names(ref) + chr(10) if ref else ''}
Pictures come from an offline renderer, not from Roblox. `movie.mp4` is the same thing moving, if you can play it.

## How to answer

Look at every picture first. Then fill in `answer.json`: points up to the maximum for each row, with one sentence why. Use `null` only for something these pictures cannot show.

| Key | Most points | Area | Look for |
|---|---:|---|---|
{rows}

How hard to score: half the points is an ordinary free effect. Four fifths is the best move in a popular game. Full points means people stop scrolling and watch it again.

- `keep`: up to five things that work and must survive the next edit.
- `fixes`: up to six, the most valuable first. `at` is a time ("2.1-2.8 s"), `see` is what you see that is weak, `change` is what should be there instead. "From 2.1 to 2.8 s the ring hangs still; it should spin up and shake before it breaks" helps. "Make it more epic" does not.
"""


def record(p: Project, path: Path) -> dict:
    r = read_json(path)
    errs = sorted(jsonschema.Draft202012Validator(ANSWER).iter_errors(r), key=lambda e: list(map(str, e.path)))
    if errs:
        raise FlameError("The answer is not filled in correctly. Nothing was recorded.", diagnostics=[Diagnostic("error", "critic-format", e.message[:300], ".".join(map(str, e.path))) for e in errs[:8]])
    for f in (p.state / "critic").glob("*/state.json"):
        s = read_json(f)
        row = next((x for x in s["rounds"] if x["packet"] == r["packet"]), None)
        if row:
            break
    else:
        raise FlameError(f"There is no critic round with packet {r['packet']}.", "unknown-packet")
    if row["score"] is not None:
        raise FlameError("This round already has an answer.", "already-reviewed")
    done = {k: v["points"] for k, v in r["scores"].items() if v["points"] is not None}
    if not done:
        raise FlameError("There are no points in the answer, so there is nothing to record.", "critic-format", "scores")
    row |= {"score": round(100 * sum(done.values()) / sum(POINTS[k] for k in done), 1), "reviewer": r["reviewer"], "scores": {k: v["points"] for k, v in r["scores"].items()}, "why": {k: v.get("why", "") for k, v in r["scores"].items()}, "keep": r.get("keep", []), "fixes": r["fixes"]}
    write_json(f, s)
    return s


def best(s: dict) -> dict | None:
    done = [x for x in s["rounds"] if x["score"] is not None]
    return max(done, key=lambda x: (x["score"], x["n"]), default=None)


def fresh(p: Project, eid: str) -> str | None:
    """Start over. The old rounds and their saved versions move aside; nothing is deleted."""
    h = _home(p, eid)
    if not h.exists():
        return None
    i = 1
    while (to := h.with_name(f"{eid}.before-{i}")).exists():
        i += 1
    h.rename(to)
    return str(to)


def same(p: Project, eid: str, name: str) -> bool:
    src = _home(p, eid) / name
    now = sources(p, eid)
    return all((q := src / f.resolve().relative_to(p.root.resolve())).is_file() and q.read_bytes() == f.read_bytes() for f in now) and sum(1 for f in src.rglob("*") if f.is_file()) == len(now)
