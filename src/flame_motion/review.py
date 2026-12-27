"""The critic loop: a fresh pair of eyes sees every picture of the film, says what is wrong and scores it; fix, film again, ask again, until it is good.

Flame lays out the pictures, keeps every version and does the counting. It never scores anything itself: a round without an answer has no score."""
from __future__ import annotations

import secrets
import shutil
import subprocess
from pathlib import Path

import jsonschema
import numpy as np
from PIL import Image, ImageDraw

from flame.core import Diagnostic, FlameError, digest, read_json, write_json, write_text

GOAL = 90
ALONE = 5  # rounds before somebody who judges their own film may call it finished
RUBRIC = [("poses", 15, "Poses that read", "Every key pose is clear from its outline alone. Joints bend the way a body bends: no arm turned backwards, no twisted leg, no limb in a place no person puts it."),
          ("weight", 20, "Power and life", "Wind-up, a fast blow, follow-through, settling. Hips, chest, arms and head move one after the other and never all as one board. No stiff or dead holds, no twitching, no floating or sliding."),
          ("contact", 15, "Contact", "Blows land where the eye sees them land. Nothing goes through anything. Feet stand on the ground. Hands hold what they hold. A blade that swings cuts something, or is clearly dodged or blocked."),
          ("reaction", 10, "Reaction", "Whoever is hit shows it at once, in the direction and with the strength of the blow, with the whole body and the face."),
          ("flow", 15, "One continuous scene", "Across a cut a move goes on in the same pose, place and direction. Nobody and nothing jumps, vanishes or appears. What is broken stays broken. One can follow who does what to whom."),
          ("camera", 10, "Camera", "The one who matters is whole, large enough and not hidden, faces are seen at the big moments, the hit fills the picture, and the frame moves with a purpose."),
          ("effects", 10, "Effects", "Fire, blood, dust, craters and light sit exactly where the contact was and lie flat on the surface they belong to. They move, have depth and detail, and are as strong as the blow. Nothing is a flat cut-out."),
          ("place", 5, "People, place and light", "The place has depth and detail, the people are dressed for their part and stand out from the background.")]
POINTS = {k: p for k, p, *_ in RUBRIC}
ANSWER = {"type": "object", "additionalProperties": False, "required": ["packet", "reviewer", "scores", "mistakes"], "properties": {
    "packet": {"type": "string"}, "reviewer": {"enum": ["independent", "author", "person"]},
    "scores": {"type": "object", "additionalProperties": False, "required": list(POINTS), "properties": {k: {"type": "object", "additionalProperties": False, "required": ["points"], "properties": {"points": {"type": ["number", "null"], "minimum": 0, "maximum": p}, "why": {"type": "string"}}} for k, p in POINTS.items()}},
    "keep": {"type": "array", "items": {"type": ["string", "object"]}},
    "mistakes": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["from", "to", "area", "severity", "see", "should"], "properties": {
        "from": {"type": "number"}, "to": {"type": "number"}, "shot": {"type": "integer"}, "area": {"enum": list(POINTS)}, "severity": {"enum": [1, 2, 3]}, "see": {"type": "string"}, "should": {"type": "string"}}}}}}
RATE, ROWS, COLS, SIZE = 12, 6, 5, (384, 216)  # pictures a second on the sheets, and how they are laid out


def _file(s, mid: str) -> Path:
    return s.out(mid) / "critic" / "state.json"


def state(s, mid: str) -> dict:
    f = _file(s, mid)
    return read_json(f) if f.is_file() else {"id": mid, "rounds": []}


def scored(st: dict) -> list[dict]:
    return [r for r in st["rounds"] if r["score"] is not None]


def best(st: dict) -> dict | None:
    return max(scored(st), key=lambda r: (r["score"], r["n"]), default=None)


def film_of(s, mid: str) -> Path:
    """The newest film of a move. It has to be newer than the script, or somebody would judge what is not there any more."""
    out, script = s.out(mid), s.home(mid) / "move.py"
    if not script.is_file():
        raise FlameError(f"There is no move called '{mid}'.", "not-found", fix="You have: " + (", ".join(s.ids()) or "none yet"))
    films = [f for f in (out / f"{mid}{a}.mp4" for a in ("", "-draft", "-movement", "-movement-draft")) if f.is_file()]
    f = max(films, key=lambda q: q.stat().st_mtime, default=None)
    make = f"flame motion make {mid}" + (" --fx --draft" if s.is_fight(mid) else "")
    if f is None:
        raise FlameError(f"{mid} has no film yet.", "no-film", fix=make)
    if f.stat().st_mtime < script.stat().st_mtime:
        raise FlameError(f"moves/{mid}/move.py has changed since its film was made.", "old-film", fix=make)
    return f


def pictures(film: Path, size: tuple[int, int], times: list[float] | None = None, rate: float = RATE) -> np.ndarray:
    """The film as pictures: so many a second, or at some moments."""
    exe, (w, h) = shutil.which("ffmpeg"), size
    if not exe:
        raise FlameError("ffmpeg is needed to look at a film.", "missing-tool", fix="flame setup")

    def read(*a) -> np.ndarray:
        r = subprocess.run([exe, "-v", "error", *a, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        return np.frombuffer(r.stdout[:len(r.stdout) // (w * h * 3) * (w * h * 3)], np.uint8).reshape(-1, h, w, 3)
    if times is None:
        return read("-i", str(film), "-vf", f"fps={rate:g},scale={w}:{h}")
    return np.concatenate([read("-ss", f"{max(0.0, t):.4f}", "-i", str(film), "-frames:v", "1", "-vf", f"scale={w}:{h}") for t in times])


def _sheet(ims, notes: list[str], cols: int, to: Path) -> Path:
    h, w = ims[0].shape[:2]
    S = Image.new("RGB", (w * cols, h * -(-len(ims) // cols)))
    for i, (im, note) in enumerate(zip(ims, notes)):
        q = Image.fromarray(np.array(im))
        ImageDraw.Draw(q).text((5, 4), note, fill="yellow", stroke_width=2, stroke_fill="black")
        S.paste(q, (i % cols * w, i // cols * h))
    S.save(to, quality=88)
    return to


def zoom(film: Path, times: list[float], to: Path, size: int = 640) -> Path:
    ims = pictures(film, (size, round(size * 9 / 16 / 2) * 2), times)
    if not len(ims):
        raise FlameError("There is no picture at these seconds.", "no-picture", "zoom")
    return _sheet(ims, [f"{t:.2f} s" for t in times], min(3, len(ims)), to)


def _shots(d: dict) -> list[dict]:
    return [{"name": q["name"], "start": q["start"], "seconds": q["seconds"]} for q in d.get("shots") or [{"name": d.get("title") or d["id"], "start": 0.0, "seconds": d["seconds"]}]]


def packet(s, mid: str) -> dict:
    st, film = state(s, mid), film_of(s, mid)
    d = read_json(s.out(mid) / "move.json")
    if st["rounds"] and st["rounds"][-1]["score"] is None:
        st["rounds"].pop()  # nobody answered the last one; this one replaces it
    n, token = len(st["rounds"]) + 1, secrets.token_hex(4)
    out = s.out(mid) / "critic" / f"round-{n}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shots, ims = _shots(d), pictures(film, SIZE)
    if not len(ims):
        raise FlameError(f"{film.name} has no pictures.", "no-picture", str(film))
    shot = lambda t: max(1, sum(1 for q in shots if q["start"] <= t + 1e-3))
    notes = [f"{i / RATE:.2f} s  shot {shot(i / RATE)}" for i in range(len(ims))]
    each = ROWS * COLS
    sheets = [_sheet(ims[a:a + each], notes[a:a + each], COLS, out / f"pictures-{a // each + 1:02}.jpg") for a in range(0, len(ims), each)]
    shutil.copyfile(film, out / "film.mp4")
    np.savez_compressed(out / "small.npz", ims=np.stack([np.asarray(Image.fromarray(x).resize((192, 108))) for x in ims]))
    fx = "-movement" not in film.name
    write_text(out / "BRIEF.md", _brief(d, shots, sheets, len(ims) / RATE, fx, n))
    write_json(out / "answer.json", {"packet": token, "reviewer": "independent", "scores": {k: {"points": None, "why": ""} for k in POINTS}, "keep": [], "mistakes": []})
    st["rounds"].append({"n": n, "packet": token, "score": None, "version": s.keep(mid), "digest": digest((s.home(mid) / "move.py").read_text(encoding="utf-8")), "film": film.name, "shots": shots})
    top = best(st)
    changed = _changed(s, mid, top, st["rounds"][-1]) if top else None
    write_json(_file(s, mid), st)
    return {"packet": str(out), "round": n, "sheets": len(sheets), "film": str(film), "changed": changed, "against": top["n"] if top else None}


def _changed(s, mid: str, old: dict, new: dict) -> str | None:
    """The shots that look different from the best round so far, the old one above the new one: a repair must not lose what was good."""
    home = s.out(mid) / "critic"
    try:
        A, B = (np.load(home / f"round-{r['n']}" / "small.npz")["ims"] for r in (old, new))
    except OSError:
        return None
    ims, notes, was = [], [], {}
    for q in old["shots"]:
        was.setdefault(q["name"], []).append(q)
    pick = lambda X, q: X[np.clip(np.round((q["start"] + q["seconds"] * (np.arange(6) + 0.5) / 6) * RATE).astype(int), 0, len(X) - 1)]
    for k, q in enumerate(new["shots"]):
        if not was.get(q["name"]):
            continue
        p = was[q["name"]].pop(0)
        a, b = pick(A, p), pick(B, q)
        if np.abs(a.astype(np.int16) - b).mean() > 4:
            ims += [*a, *b]
            notes += [f"round {old['n']}, shot {k + 1}"] + [""] * 5 + [f"now, shot {k + 1}"] + [""] * 5
    if not ims:
        return None
    return str(_sheet(ims[:240], notes, 6, home / f"round-{new['n']}-changed.jpg"))  # beside the packet, not in it: a critic is not told what was changed


def _brief(d: dict, shots: list[dict], sheets: list[Path], seconds: float, fx: bool, n: int) -> str:
    rows = "\n".join(f"| {k} | {p} | {t} | {look} |" for k, p, t, look in RUBRIC)
    cuts = "\n".join(f"| {i + 1} | {q['start']:.2f} | {q['start'] + q['seconds']:.2f} |" for i, q in enumerate(shots))
    several = d.get("fight")
    return f"""# Be the critic of a {seconds:.1f}-second piece of Roblox character animation

Somebody pays for this. You did not make it, you do not know how it was made, and you must not go looking: open only the files in this folder and write only `answer.json`. Find everything that is wrong, by looking at every picture yourself. Polite scores waste everybody's time. Do not start other agents.

## What was asked for

{d.get('about') or d.get('title') or d['id']}

## What to look at

Read every sheet, in order: {', '.join(f'`{q.name}`' for q in sheets)}. {RATE} pictures a second, left to right, row by row, each with its second and its shot. Imagine them playing: compare every picture with the one before it.

Look closer at everything suspicious, at every blow, and at the first and last picture of every shot, twenty times or more. This writes some moments big (several seconds with commas) to a picture that you then open:

    flame motion critic {d['id']} --zoom 3.10,3.18,3.26

| Shot | from | to |
|---:|---:|---:|
{cuts}

Allowed, do not list it: bodies made of blocks with box hands and flat faces, few drawings a second, no sound, softness from a small test size.{'' if fx else ' This film shows the movement alone: give `null` for effects.'}

## How to answer

Fill in `answer.json`.

`mistakes`: every one you saw, up to about sixty, in the order of the film: `from` and `to` in seconds, `shot`, `area` (a key of the table), `severity` (3 = a buyer sees it at once and it ruins the moment, 2 = clearly wrong when you look, 1 = small), `see` (exactly what is wrong in the picture) and `should` (what belongs there instead). "At 4.1 s the crater stands at a right angle to the wall, in the air" helps. "Make it more epic" does not. Only what you saw, never a guess.

`scores`: points up to the maximum for each row, with one sentence why. `null` only for what cannot be judged here{'' if several else ', such as reaction when nobody is hit'}.

| Key | Most points | Area | Look for |
|---|---:|---|---|
{rows}

How hard to score: a third of the points is a first try that somebody would send back. Half is an ordinary free animation. Four fifths is the best fight in a popular game. Nine tenths and more means you would pay for it as it is and found nothing that spoils it. An area with a mistake of severity 3 gets half its points at most.

`keep`: up to eight moments that work and must not get lost, each one sentence with its seconds.

It looks like this when it is filled in (invented, only for the form):

    "scores": {{"poses": {{"points": 6, "why": "the arms hide behind the body in most blows"}}, ...}},
    "keep": ["4.2 to 4.6 s: the flight into the wall"],
    "mistakes": [{{"from": 4.1, "to": 4.4, "shot": 3, "area": "effects", "severity": 3, "see": "the crater stands at a right angle to the wall, in the air", "should": "it lies flat in the wall behind his back"}}]
"""


def record(s, mid: str, path: Path) -> dict:
    r = read_json(path)
    errs = sorted(jsonschema.Draft202012Validator(ANSWER).iter_errors(r), key=lambda e: list(map(str, e.path)))
    if errs:
        raise FlameError("The answer is not filled in correctly. Nothing was recorded.", diagnostics=[Diagnostic("error", "critic-format", e.message[:300], ".".join(map(str, e.path))) for e in errs[:8]])
    st = state(s, mid)
    row = next((x for x in st["rounds"] if x["packet"] == r["packet"]), None)
    if not row:
        raise FlameError(f"{mid} has no round with packet {r['packet']}.", "unknown-packet", fix=f"flame motion critic {mid}")
    if row["score"] is not None:
        raise FlameError("This round already has an answer.", "already-reviewed")
    done = {k: v["points"] for k, v in r["scores"].items() if v["points"] is not None}
    if sum(POINTS[k] for k in done) < 60:
        raise FlameError("Too few rows have points to make a score of them.", "critic-format", "scores")
    red = {m["area"] for m in r["mistakes"] if m["severity"] == 3}
    capped = {k: min(p, POINTS[k] / 2) if k in red else p for k, p in done.items()}
    row |= {"score": round(100 * sum(capped.values()) / sum(POINTS[k] for k in capped), 1), "reviewer": r["reviewer"], "scores": capped, "why": {k: v.get("why", "") for k, v in r["scores"].items()}, "keep": [k if isinstance(k, str) else ", ".join(f"{a} {b}" for a, b in k.items()) for k in r.get("keep", [])], "mistakes": r["mistakes"]}
    write_json(_file(s, mid), st)
    return st


def finished(row: dict, goal: float = GOAL, rounds: int = 0) -> bool:
    """Good enough to hand over: the points, and nothing left that ruins a moment. Whoever judges their own film needs some rounds first."""
    return row["score"] >= goal and (row["reviewer"] != "author" or rounds >= ALONE) and not any(m["severity"] == 3 for m in row["mistakes"])


def stuck(st: dict) -> bool:
    """Three rounds without a better score."""
    done = scored(st)
    return len(done) > 3 and max(r["score"] for r in done[-3:]) <= max(r["score"] for r in done[:-3])


def fresh(s, mid: str) -> str | None:
    """Start over. The old rounds move aside; nothing is deleted."""
    h = _file(s, mid).parent
    if not h.exists():
        return None
    i = 1
    while (to := h.with_name(f"critic-before-{i}")).exists():
        i += 1
    h.rename(to)
    return str(to)
