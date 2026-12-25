"""Rounds with a critic who did not make the sound. The critic gets the film's pictures, the sound's pictures and every number, and says
whether they really listened or only read them. The best round is kept, compared at equal loudness."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import meters, picture
from .core import FlameError, read_json, write_json, write_text
from .synth import db

POINTS = {"timing": 20, "tells the story": 20, "contrast": 20, "clarity": 15, "weight": 10, "detail": 10, "finish": 5}
ASKS = {
    "timing": "Every hit, cut, flash and landing is heard when it is seen; things that build start early enough.",
    "tells the story": "Someone with closed eyes would know what happens: each thing on screen has a sound of its own, and it is the right one.",
    "contrast": "Quiet before the big moment, one clear climax, not equally loud all the way.",
    "clarity": "At each moment one sound leads and the rest make room. No mud, nothing important covered.",
    "weight": "Big things sound big: a snap, a body and a tail, more than one frequency range, not only louder.",
    "detail": "Small things after the big ones: pieces landing, air, the place answering.",
    "finish": "No clicks, holes, harshness, boom or chopped end; it holds up on a phone."}


def _home(s, sid: str) -> Path:
    return s.root / ".flame" / "audio-critic" / sid


def state(s, sid: str) -> dict:
    f = _home(s, sid) / "state.json"
    return read_json(f) if f.is_file() else {"id": sid, "rounds": []}


def packet(s, sid: str, limit: int = 3) -> dict:
    st = state(s, sid)
    if len([r for r in st["rounds"] if r.get("score") is not None]) >= limit:
        raise FlameError(f"All {limit} rounds are used.", "rounds-used", sid, f"flame audio critic {sid} --rounds {limit + 1} allows another.")
    d = s.make(sid)
    n = len(st["rounds"]) + 1
    if st["rounds"] and st["rounds"][-1].get("score") is None:
        n -= 1  # the last packet was never answered: use its number again
        st["rounds"].pop()
    out = s.root / "build" / "audio" / "critic" / sid / f"round-{n}"
    out.mkdir(parents=True, exist_ok=True)
    files = {"mix.jpg": d["picture"], "layers.jpg": d["layerPicture"], "sound.wav": d["wav"], **({"film.mp4": d["film"]} if "film" in d else {})}
    if d["recipe"].get("clip"):
        w = s.watched(s.path(d["recipe"]["clip"]), d["recipe"].get("effect"))
        files |= {f"film-{i + 1}.jpg": p for i, p in enumerate(w["pages"])}
    for name, p in files.items():
        shutil.copy2(p, out / name)
    r, ev = d["report"], d["recipe"].get("events") or {}
    from .recipe import moment
    lines = {}
    for l in d["recipe"]["layers"]:
        lines.setdefault(l["name"].split("/")[0], []).append((moment(l.get("at", 0), ev), l.get("why", "")))
    asked = d["recipe"].get("about") or f"Nobody wrote it down (about= in the script). The sound is called '{d['recipe'].get('title') or sid}'; judge it against what the film shows."
    text = f"""# Be the critic of a {d['seconds']:g}-second sound design

You did not make this. Be hard to please: this is sold to people who will close the game if it sounds cheap.

Look at every file in this folder: {", ".join(f"`{f}`" for f in files if f.endswith(".jpg"))}{", and the film itself, `film.mp4`" if "film" in d else ""}. In the sound pictures time runs left to right; the upper half is
loudness, the lower half pitch (low at the bottom), bright means loud. The film pictures carry their times.

If you can really hear audio, play `sound.wav`{" or `film.mp4`" if "film" in d else ""} and set `"basis": "listened"`. If you cannot, set `"basis": "read"` and judge only what pictures, times and numbers can show.
Never write that something sounds good or bad if you did not hear it.

## What was asked for

{asked}

## The moments

{chr(10).join(f"- {t:.2f} s  {k}" for k, t in sorted(ev.items(), key=lambda q: q[1])) or "- none were named"}

## What plays

{chr(10).join(f"- {min(t for t, _ in v):.2f} s  {k}: " + "; ".join(dict.fromkeys(w for _, w in v if w)) for k, v in lines.items())}

## Measured

- loudness {r['loudness']} LUFS, loudest moment {r['loudest']}, moves by {r['range']} dB, true peak {r['truePeak']} dB
- balance in dB under the whole: {", ".join(f"{k} {v:g}" for k, v in r['bands'].items())}
- a listening machine takes the mix for: {", ".join(f"{a} {b:.2f} at {t:g} s" for a, b, t, *_ in d.get('takenFor') or [])}
{chr(10).join(f"- {q['message']}" for q in d['notes']) or "- the checks found nothing to complain about"}

## Answer

Fill in `answer.json` in this folder. Points: {", ".join(f"{k} {v}" for k, v in POINTS.items())} (100 in all).

{chr(10).join(f"- **{k}**: {v}" for k, v in ASKS.items())}

`fix` is the important part: three to six things, worst first, each with the second it happens and what should be there instead.
"""
    write_text(out / "BRIEF.md", text)
    write_json(out / "answer.json", {"packet": f"{sid}/{n}/{d['version']}", "reviewer": "independent", "basis": "read or listened", "scores": {k: None for k in POINTS}, "good": [], "fix": [{"at": 0.0, "problem": "", "instead": ""}]})
    st["rounds"].append({"n": n, "version": d["version"], "packet": f"{sid}/{n}/{d['version']}", "score": None})
    write_json(_home(s, sid) / "state.json", st)
    return {"packet": str(out), "round": n, "limit": limit, "version": d["version"], "diagnostics": d["diagnostics"]}


def record(s, f: Path) -> dict:
    try:
        a = json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise FlameError(f"{f} could not be read: {e}", "critic-format", str(f), "It must be the answer.json from the packet, filled in.") from None
    sid = str(a.get("packet", "")).split("/")[0]
    st = state(s, sid) if sid else {"rounds": []}
    row = next((r for r in st["rounds"] if r["packet"] == a.get("packet")), None)
    if row is None:
        raise FlameError("This answer belongs to no round here.", "unknown-packet", str(f), "Use the answer.json that flame audio critic wrote.")
    bad = [k for k, v in POINTS.items() if not isinstance((a.get("scores") or {}).get(k), (int, float)) or not 0 <= a["scores"][k] <= v]
    if bad or a.get("basis") not in ("read", "listened") or a.get("reviewer") not in ("independent", "author", "person"):
        raise FlameError("The answer is not filled in. Nothing was recorded.", "critic-format", str(f), (f"Scores missing or out of range: {', '.join(f'{k} (0 to {POINTS[k]})' for k in bad)}. " if bad else "") + 'basis is "read" or "listened"; reviewer is "independent", "author" or "person".')
    row |= {"score": round(sum(a["scores"][k] for k in POINTS), 1), "scores": {k: a["scores"][k] for k in POINTS}, "basis": a["basis"], "reviewer": a["reviewer"], "fix": [q for q in a.get("fix") or [] if q.get("problem")], "good": a.get("good") or []}
    write_json(_home(s, sid) / "state.json", st)
    return st | {"row": row}


def best(st: dict) -> dict:
    return max((r for r in st["rounds"] if r.get("score") is not None), key=lambda r: (r["score"], r["n"]))


def side_by_side(s, sid: str, a: int, b: int) -> Path:
    """Two versions at the same loudness, so the louder one does not win for being louder."""
    from .files import read, write
    root, out, xs = s.out(sid) / "versions", s.root / "build" / "audio" / "critic" / sid, []
    for n in (a, b):
        x = read(root / str(n) / f"{sid}.wav")[0]
        x = x * db(-18 - meters.loudness(x))
        write(out / f"version-{n}-equal.wav", x)
        xs.append(picture.draw(x, f"version {n}, at equal loudness", 1400, 110, 220))
    return picture.save(picture.stack(xs), out / f"versions-{a}-{b}.jpg")
