"""The critic loop: show the finished picture to someone who has never seen the code, write down what they say, fix it, show it again,
until somebody gives it the goal. The best version is kept.

Flame prepares the pictures, keeps every version and does the counting. It never scores anything itself: a round without an answer
from a reviewer stays unscored, and only scored versions compete."""
from __future__ import annotations

import json
import secrets
import shutil
import time
from pathlib import Path

import jsonschema
import numpy as np
from PIL import Image

from . import eyes, library, render
from .core import Diagnostic, FlameError, read_json, write_json, write_text
from .project import Project

GOAL, ROUNDS, MOST = 90, 6, 10  # what counts as finished; how many rounds there are (3 or 4 are usual); more than MOST nobody gets: every round costs the person money
STEP = 2.0  # a round that adds less than this has not moved the score
RUBRIC = [("impact", 20, "The hit", "A quiet beat, then a strike that feels huge: light, shake, debris, a change you could feel. It really touches what it hits, nobody moves before it does, and whoever is hit shows its full force. What it leaves behind."),
          ("motion", 20, "Life in the movement", "Wind-up, burst, overshoot, settling. Turns and strikes that speed up. Nothing slides, hangs still or moves at one even speed."),
          ("shapes", 15, "Quality of the art", "Strong silhouettes, designed edges and textures. Nothing looks like a plain primitive, a blurry blob or a placeholder."),
          ("scale", 10, "Size and presence", "Far bigger than the caster, filling and even leaving the picture, with small detail beside the large shapes."),
          ("light", 10, "Light", "White-hot cores inside coloured edges, bloom, and light that really falls on the ground, the fog and the people."),
          ("colour", 10, "Colour", "A clear family of colours with one contrasting partner that has its own job."),
          ("staging", 10, "Camera and story", "You always know where to look and what is happening. Shots change with the action. The people read."),
          ("depth", 5, "Depth", "Things in front, in the middle and far behind; a floor or a sky that belongs to the scene.")]
# the same rows with other eyes, for an effect that has to look like footage and not like a drawing
REAL = {"impact": ("The blow", "The shot, the blast or the crash is sudden and violent: a flash of one or two pictures, light on everything near, pieces, dust, a camera that is shaken. Light and heavy things differ clearly. What it leaves behind stays: holes, a wreck, burnt ground."),
        "motion": ("Physics in the movement", "Gas shoots out fast, slows down at once and drifts; fire climbs and rolls; heavy things fall heavily, bounce once and lie. Nothing slides, hangs in the air, moves at one even speed or lasts too long."),
        "shapes": ("Does it look real", "Fire, smoke, dust, metal and glass as in footage: uneven, detailed, soft where it is thin. No cotton balls, no cut edges, no visible squares, no picture that repeats, no plain blocks. A model that is plain because the buyer gave none costs little; an effect that is plain costs much."),
        "scale": ("Size", "As large as it would be: a pistol flash is not a bomb, a car that burns towers over the street. The effect fills enough of the picture to be judged."),
        "light": ("Light", "The flash and the fire light the ground, the walls and the smoke, and go out with them. Smoke is lit from where the sun or the lamp is. Things throw shadows."),
        "colour": ("Colour", "As a camera sees it: fire from white over orange to dark, smoke grey, brown or black by what burns, nothing neon, nothing washed out."),
        "staging": ("Camera", "The camera stands where it shows the thing best, close enough and long enough, and shows what is left. One always knows what happens."),
        "depth": ("Place", "It happens somewhere: smoke in front of and behind things, a ground it lies on, a street or a room that belongs to it.")}
POINTS = {k: p for k, p, *_ in RUBRIC}
ANSWER = {"type": "object", "additionalProperties": False, "required": ["packet", "reviewer", "scores", "fixes"], "properties": {
    "packet": {"type": "string"}, "reviewer": {"enum": ["independent", "author", "person"]},
    "scores": {"type": "object", "additionalProperties": False, "required": list(POINTS), "properties": {k: {"type": "object", "additionalProperties": False, "required": ["points"], "properties": {"points": {"type": ["number", "null"], "minimum": 0, "maximum": p}, "why": {"type": "string", "maxLength": 800}}} for k, p in POINTS.items()}},
    "keep": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 500}},
    "fixes": {"type": "array", "maxItems": 12, "items": {"type": "object", "additionalProperties": False, "required": ["at", "see", "change"], "properties": {"at": {"type": ["string", "number"]}, "see": {"type": "string", "maxLength": 800}, "change": {"type": "string", "maxLength": 800}, "severity": {"enum": [1, 2, 3]}}}}}}


def _home(p: Project, eid: str) -> Path:
    return p.state / "critic" / eid


def state(p: Project, eid: str) -> dict:
    f = _home(p, eid) / "state.json"
    return read_json(f) if f.exists() else {"effect": eid, "limit": ROUNDS, "rounds": []}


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


def _filled(out: Path) -> dict | None:
    """What a critic has already written into the last packet and nobody has recorded."""
    try:
        q = json.loads((out / "answer.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None
    return q if isinstance(q, dict) and any((v or {}).get("points") is not None for v in (q.get("scores") or {}).values()) else None


def packet(p: Project, eff, plan: dict, art, limit: int | None = None, reference: Path | None = None, say=None) -> dict:
    eid, s = eff.id, state(p, eff.id)
    s["asked"], limit = bool(limit), min(limit or ROUNDS, MOST)
    s["limit"] = limit
    if s["rounds"] and s["rounds"][-1]["score"] is None:
        last = p.root / "build" / "critic" / eid / f"round-{s['rounds'][-1]['n']}"
        if _filled(last):  # a critic's work is never thrown away
            raise FlameError(f"Round {s['rounds'][-1]['n']} has been judged, but its answer is not recorded yet.", "answer-waiting", eid, f"flame critic {eid} --answer {last.relative_to(p.root) / 'answer.json'} records it; then flame critic {eid} makes the next round.")
        s["rounds"].pop()  # nobody answered the last packet; this one replaces it
    if why := over(s):
        raise FlameError(f"No more rounds: {why}.", "rounds-used", eid, f"Hand over the best one with its score and what still holds it down. Only when the person asks for more: --rounds <number>, {MOST} at the most. --new is for another idea, not for more of the same.")
    n, token = len(s["rounds"]) + 1, secrets.token_hex(4)
    out = p.root / "build" / "critic" / eid / f"round-{n}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    sa = (eff.data, plan, art, True)
    movie = out / "movie.mp4"
    cfg = eff.data.get("preview", {})
    t0 = cfg.get("in", 0.0)  # the film as `flame render` cuts it: what comes after its end is nobody's business
    render.movie(sa, movie, eyes.FPS, (640, 360), span=[t0, cfg.get("out", plan["duration"])], say=say, memory=p.state / "tmp" / "film")
    f = eyes.decode(movie, (640, 360))
    m = eyes.measure(f, named={k: t - t0 for k, t in eff.markers.items()})
    strip = eyes.strips(f, out, "motion", t0=t0, title="every tenth of a second", width=400)
    big = [round(t + t0, 2) for t in eyes.moments(m)]
    stills = []
    for t, im in zip(big, render.frames(sa, big, (1280, 720))):
        stills.append(out / f"still-{t:05.2f}s.jpg")
        Image.fromarray(im).save(stills[-1], quality=92)
    hit, close = m["main"], []
    if hit is not None and m["hits"]:  # every single picture of the blow: a gap, a jump too early or somebody who is lost for a moment cannot hide between two tenths of a second
        a, b = t0 + max(0.0, hit - 0.25), t0 + min(m["seconds"] - 0.02, hit + 0.72)
        ts = [round(a + i / 30, 4) for i in range(int((b - a) * 30) + 1)]
        close = eyes.strips(np.stack(list(render.frames(sa, ts, (640, 360)))), out, "hit", fps=30, every=1 / 30, t0=a, cols=4, rows=4, title="THE HIT, every picture", width=480)
    bar = []
    real = _real(p, eff)
    for name in [] if real else _bars(eff.data.get("request", {}).get("prompt") or ""):
        bar.append(out / f"bar-{name}.jpg")
        shutil.copyfile(library.pieces()[name]["at"] / "strip.jpg", bar[-1])
    ref = []
    if reference:
        g = eyes.decode(reference, (640, 360))
        ref = eyes.strips(g, out, "reference", title="REFERENCE, every tenth of a second", width=400)
    write_text(out / "BRIEF.md", _brief(eff.data, m, strip, stills, ref, close, bar, real))
    write_json(out / "answer.json", {"packet": token, "reviewer": "independent", "scores": {k: {"points": None, "why": ""} for k in POINTS}, "keep": [], "fixes": []})
    save(p, eid, f"round-{n}")
    s["rounds"].append({"n": n, "packet": token, "saved": f"round-{n}", "score": None, "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    write_json(_home(p, eid) / "state.json", s)
    return {"packet": str(out), "token": token, "round": n, "rounds": limit, "pictures": len(strip) + len(stills) + len(ref) + len(close) + len(bar), "changed": _changed(p, eid, s, f), "measured": eyes.summary(m), "notes": eyes.notes(m)}


def _real(p: Project, eff) -> bool:
    """Whether it has to look like footage: made with the realistic side, or for a game whose style is realistic."""
    from . import realstart
    f = p.effect_path(eff.id).parent / "scene.py"
    return realstart.is_real(eff.data, f.read_text("utf-8") if f.is_file() else "")


def _bars(ask: str) -> list[str]:
    """Two finished pieces that show the critic what 90 looks like: the one closest to what was asked for, and the best one."""
    have = [n for n, q in library.pieces().items() if (q["at"] / "strip.jpg").is_file()]
    return list(dict.fromkeys(n for n in [*[n for n, _ in library.near(ask, 1)], "crownfall", "event-horizon"] if n in have))[:2]


def _changed(p: Project, eid: str, s: dict, f) -> str | None:
    """For the maker, not for the critic: the best round so far above, this one below, at the same seconds. A repair can lose what was good."""
    top = best(s)
    old = p.root / "build" / "critic" / eid / f"round-{top['n']}" / "movie.mp4" if top else None
    if not old or not old.is_file():
        return None
    g = eyes.decode(old, (640, 360))
    out = p.root / "build" / "critic" / eid / f"changed-since-round-{top['n']}"
    shutil.rmtree(out, ignore_errors=True)
    n = min(len(f), len(g)) / eyes.FPS
    eyes.pairs(f, g, out, match=[(n, n)] if len(f) != len(g) else None, names=(f"round {top['n']}", "now"))
    return str(out)


def _brief(d: dict, m: dict, strip, stills, ref, close=(), bar=(), real=False) -> str:
    q = d.get("request", {})
    keep = "\n".join(f"- {x}" for x in q.get("keep", []))
    rows = "\n".join(f"| {k} | {p} | {t} | {look} |" for k, p, t, look in ([(k, p, *REAL[k]) for k, p, *_ in RUBRIC] if real else RUBRIC))
    level = ("It must look REAL, as footage or the newest open world game on a good computer. 90 in all is: somebody scrolling by would take it for such a game. A first version usually earns 30 to 45, a good free Roblox effect 45, the effects of a popular realistic Roblox game 60 to 70." if real else
             "90 in all is as good as the finished pieces shown above. A first version usually earns 30 to 45, a good free effect 50, something you would see in a popular game 70.")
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
{chr(10) + 'The main hit, every single picture of it, thirty a second. Compare each one with the one before it. When does it first touch what it hits, and is there a gap? Does anybody move before that? Are they ever hidden, washed out, cut off by the edge, or hanging in the air without a reason?' + chr(10) + names(close) + chr(10) if close else ''}{chr(10) + 'What about 90 points look like, two other finished pieces. Only their level counts, not their subject:' + chr(10) + names(bar) + chr(10) if bar else ''}{chr(10) + 'The reference that sets the bar. Compare size, light, movement and detail with it, not only the idea:' + chr(10) + names(ref) + chr(10) if ref else ''}
Pictures come from an offline renderer, not from Roblox. `movie.mp4` is the same thing moving, if you can play it.

## How to answer

Look at every picture first. Then fill in `answer.json`: points up to the maximum for each row, with one sentence why. Use `null` only for something these pictures cannot show.

| Key | Most points | Area | Look for |
|---|---:|---|---|
{rows}

How hard to score: {level} If you are unsure between two numbers, take the lower one. Do not give points for what was meant, only for what you see.

- `keep`: up to five things that work and must survive the next edit.
- `fixes`: up to twelve, the most valuable first. `at` is a time ("2.1-2.8 s"), `see` is what you see that is weak, `change` is what should be there instead, `severity` is 3 if it ruins the moment or anybody would laugh at it, 2 if it is clearly weak, 1 if it is polish. "From 2.1 to 2.8 s the ring hangs still; it should spin up and shake before it breaks" helps. "Make it more epic" does not. Look for plain mistakes as hard as for what is missing: something big that is only a flat picture (a shadow, a creature, a pool or a hole that looks like a sticker, with no body, no depth and no light on it: severity 3), something that floats, cuts through something, vanishes, turns up from nowhere, stands still, or that nobody could recognise.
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


def scored(s: dict) -> list[dict]:
    return [x for x in s["rounds"] if x["score"] is not None]


def finished(row: dict, goal: float = GOAL) -> bool:
    """Good enough to hand over: the points, and nothing left that ruins a moment."""
    return row["score"] >= goal and row.get("reviewer") != "author" and not any(f.get("severity") == 3 for f in row["fixes"])


def stuck(s: dict) -> bool:
    """Two rounds that did not move the score: more of them only cost money."""
    done = [x["score"] for x in scored(s)]
    return len(done) > 2 and max(done[-2:]) < max(done[:-2]) + STEP


def over(s: dict) -> str | None:
    """Why no more rounds are to be made, or None."""
    n = len(scored(s))
    most = min(s["limit"], MOST)
    if n >= most:
        return f"all {most} rounds are used"
    if stuck(s) and not s.get("asked"):
        return "two rounds did not move the score"
    return None


def verdict(p: Project, eid: str, goal: float = GOAL) -> tuple[bool, str]:
    """(is it finished, what to say about it): what every film says about itself until somebody has given it the goal."""
    s = state(p, eid)
    done = scored(s)
    if done and finished(done[-1], goal) and same(p, eid, done[-1]["saved"]):
        return True, f"A critic gave this version {done[-1]['score']:g} of 100 in round {done[-1]['n']}."
    if done and done[-1].get("reviewer") == "author" and done[-1]["score"] >= goal and same(p, eid, done[-1]["saved"]):
        return False, f"NOT FINISHED. You gave your own film {done[-1]['score']:g} of 100. Who made it scores it 15 to 25 points too high: films that gave themselves 88 and 86 got 72 and 63 from somebody new. Let somebody who has not seen the code look: a fresh agent with only the packet of flame critic {eid}. If you cannot start one, go through the pictures as a stranger who paid for it, and hand it over saying plainly that nobody else has judged it."
    top = best(s)
    if done and (why := over(s)):
        return False, f"STOP HERE: {why}. The best score is {top['score']:g} of 100 (round {top['n']}). Make no more rounds. Hand over the best version, and tell the person its score, what still holds it down and what you would do about it. They decide whether more is worth it."
    last = f"The best score so far is {top['score']:g} of 100 after {len(done)} round(s)" + (", and it was changed since." if finished(done[-1], goal) else ".") if done else "Nobody but you has judged it."
    return False, f"NOT FINISHED. {last} The person expects {goal:g}. Look at every moment yourself first (flame look, flame watch: cheap, look as often as it finds something) and repair everything you saw in one go. Then flame critic {eid}. 3 or 4 such rounds are usual, {ROUNDS} the limit. Do this without being asked; a first try has mistakes that its maker does not notice."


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
