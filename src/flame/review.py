"""Blind review packets, scored results and what they are allowed to decide."""
from __future__ import annotations

import random
import secrets
import shutil
import tempfile
import time
from pathlib import Path

import jsonschema
from PIL import Image

from . import audit, preview, revisions
from .assets import Builder
from .build import build_assets
from .cache import Cache
from .compile import compile_tier
from .core import Diagnostic, FlameError, read_json, write_json, write_text
from .project import Effect, Project

RUBRIC = [("fidelity", 15, "Fidelity to the brief and locked direction", "Required actions, mood, silhouette and exclusions"),
          ("staging", 15, "Staging and readability", "One clear focal point; actor and target legible at gameplay distance"),
          ("timing", 15, "Timing and movement", "Anticipation, acceleration, contact, follow-through and rhythm"),
          ("impact", 10, "Impact and aftermath", "A visible change of state, convincing scale and a satisfying decay"),
          ("depth", 10, "Depth and physical coherence", "Occlusion, perspective, attachment, weight and movement in space"),
          ("detail", 10, "Art and material detail", "Intentional textures, edges, clean seams and consistent materials"),
          ("palette", 10, "Palette and exposure", "Controlled contrast, coherent accents, kept shadows and highlights"),
          ("camera", 5, "Camera and player comfort", "Framing, continuity, control recovery and restraint"),
          ("originality", 5, "Originality and consistency", "Recognisable design choices that fit the game"),
          ("low-quality", 5, "Lower-quality readability", "The essential shape and event survive in the cheap version")]
POINTS = {k: p for k, p, *_ in RUBRIC}
MODES = {"off": {"rounds": 0, "frames": 0, "views": 0, "clip": False}, "economy": {"rounds": 0, "frames": 6, "views": 1, "clip": False}, "standard": {"rounds": 1, "frames": 9, "views": 1, "clip": False},
         "high": {"rounds": 3, "frames": 10, "views": 2, "clip": False}, "cinematic": {"rounds": 3, "frames": 12, "views": 3, "clip": True}}
SCORE = {"type": "object", "additionalProperties": False, "required": ["points"], "properties": {"points": {"type": ["number", "null"], "minimum": 0, "maximum": 15}, "why": {"type": "string", "maxLength": 1000}}}
RESULT = {"type": "object", "additionalProperties": False, "required": ["packet", "reviewer", "candidates"], "properties": {
    "packet": {"type": "string"}, "reviewer": {"enum": ["independent", "author", "person"]}, "better": {"enum": ["A", "B", "same", None]},
    "candidates": {"type": "object", "additionalProperties": {"type": "object", "additionalProperties": False, "required": ["verdict", "confidence", "scores"], "properties": {
        "verdict": {"enum": ["ready", "needs-work", "reject"]}, "confidence": {"enum": ["low", "medium", "high"]},
        "scores": {"type": "object", "additionalProperties": False, "required": list(POINTS), "properties": {k: SCORE for k in POINTS}},
        "keep": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 500}},
        "fixes": {"type": "array", "maxItems": 3, "items": {"type": "object", "additionalProperties": False, "required": ["time", "view", "symptom", "change", "check"],
                                                              "properties": {"time": {"anyOf": [{"type": "number"}, {"type": "string", "maxLength": 60}]}, **{k: {"type": "string", "maxLength": 800} for k in ("view", "symptom", "change", "check")}}}}}}}}}


def _store(project) -> Path:
    return project.state / "reviews"


def snapshot(project: Project, eid: str, rid: str) -> dict:
    """An earlier revision's plans and art, rebuilt aside from the current ones. Unchanged art comes straight from the cache."""
    data = revisions.load(project, eid, rid)
    saved = read_json(project.state / "revisions" / eid / rid / "inputs.json")
    tmp = Path(tempfile.mkdtemp(prefix="flame-rev-"))
    try:
        for kind in ("presets", "clips"):
            for n, v in saved[kind].items():
                write_json(tmp / kind / f"{n}.json", v)
        for d in ("art", "baked"):
            if (project.root / d).is_dir():
                try:
                    (tmp / d).symlink_to(project.root / d, target_is_directory=True)
                except OSError:  # Windows without developer mode
                    shutil.copytree(project.root / d, tmp / d)
        write_json(tmp / "flame.json", read_json(project.root / "flame.json"))
        write_json(tmp / "effects" / eid / "effect.json", data)
        p = Project(tmp)
        eff = p.load(eid)
        art = build_assets(p, eff, ("high", "low"), Builder(p, Cache(project.state / "cache"), quiet=True))
        return {"effect": eff, "art": art, "plans": {t: compile_tier(eff, t, p, art[t]) for t in ("high", "low")}, "revision": rid}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def views_for(eff: Effect, n: int) -> list[str]:
    have = eff.data.get("preview", {}).get("views", {})
    order = ["player", "three-quarter", "side", *sorted(have)]
    return [v for i, v in enumerate(order) if v not in order[:i] and (v in have or v == "player")][:max(1, n)]


def key_times(plan: dict, eff: Effect, n: int) -> list[float]:
    t = eff.data.get("preview", {}).get("times")
    t = [x for x in t if x <= plan["duration"]] if t else preview.default_times(plan, n, eff.data.get("scene", {}).get("mainImpact"))
    if len(t) > n:
        t = [t[round(i * (len(t) - 1) / (n - 1))] for i in range(n)]
    return t


def used(project, eid) -> int:
    f = _store(project) / f"{eid}.json"
    return read_json(f)["rounds"] if f.exists() else 0


def packet(project: Project, b: dict, mode: str, against: str | None = None, captures: dict | None = None, more: int = 0) -> dict:
    """Everything a stranger needs to judge the picture, and nothing that would tell them what to think."""
    cfg, eid, eff = MODES[mode], b["effect"].id, b["effect"]
    a = audit.run(project, b)
    if not a["passed"]:
        return {"audit": a, "packet": None, "why": "The technical audit found errors. Fix those before asking anyone to look."}
    if not cfg["rounds"]:
        return {"audit": a, "packet": None, "why": f"{mode} mode stops after the technical audit."}
    spent = used(project, eid)
    if spent >= cfg["rounds"] + more:
        return {"audit": a, "packet": None, "budgetSpent": True, "why": f"All {cfg['rounds'] + more} review round(s) for this effect are used. The last revision stays unranked."}
    sides = [b]
    if against:
        if against == b["revision"]:
            raise FlameError("That compares a revision with itself.", "same-revision", "--against")
        sides.append(snapshot(project, eid, against))
    random.SystemRandom().shuffle(sides)
    token = secrets.token_hex(4)
    out = project.root / "build" / "reviews" / token
    shots, frames = [], 0
    main = b["plans"]["high"]
    times, views = key_times(main, eff, cfg["frames"]), views_for(eff, cfg["views"])
    hit = next((m["t"] for m in main["markers"] if m["id"] == eff.data.get("scene", {}).get("mainImpact")), None)
    low = sorted({*times[2::3], *([min(times, key=lambda t: abs(t - hit - 0.04))] if hit is not None else [])})  # the cheap version must show the impact too
    for name, s in zip("AB", sides):
        if captures and s is b:
            raise FlameError("Studio captures can be reviewed alone, not against offline frames.", "mixed-evidence", status="conflict") if against else None
        rows = []
        if captures:
            for i, c in enumerate(captures["shots"]):
                with Image.open(Path(captures["folder"]) / c["file"]) as im:  # re-saved, so no name or metadata travels with it
                    clean = Image.new("RGB", im.size)
                    clean.paste(im.convert("RGB"))
                f = f"{name}-{i + 1:02d}.png"
                (out / "frames").mkdir(parents=True, exist_ok=True)
                clean.save(out / "frames" / f)
                rows.append({"file": f"frames/{f}", "candidate": name, "time": c["sceneTime"], "view": c["view"], "quality": "main" if c["quality"] == "high" else "cheap"})
        else:
            jobs = [("high", v, t) for v in views for t in times] + [("low", views[0], t) for t in low]
            for q in ("high", "low"):
                part = [(t, 640, 360, v) for qq, v, t in jobs if qq == q]
                ims = preview.frames((s["effect"].data, s["plans"][q], s["art"][q], True), part)
                for (t, _, _, v), im in zip(part, ims):
                    f = f"{name}-{len(rows) + 1:02d}.png"
                    (out / "frames").mkdir(parents=True, exist_ok=True)
                    Image.fromarray(im).save(out / "frames" / f)
                    rows.append({"file": f"frames/{f}", "candidate": name, "time": round(t, 3), "view": v, "quality": "main" if q == "high" else "cheap"})
            if cfg["clip"]:
                c = preview.clip((s["effect"].data, s["plans"]["high"], s["art"]["high"], True), views[0], out / "frames" / f"{name}.mp4")
                if c and "error" not in c:
                    rows.append({"file": f"frames/{name}.mp4", "candidate": name, "view": views[0], "quality": "main"})
        shots += rows
        frames += len(rows)
    moving = any(s["file"].endswith(".mp4") for s in shots)
    source = "Roblox Studio pictures" if captures else "an offline schematic renderer, not Roblox: judge shape, timing and colour, not final lighting or materials"
    names = [n for n, _ in zip("AB", sides)]
    write_text(out / "BRIEF.md", _brief(eff, names, source, moving, shots, main["duration"]))
    write_json(out / "shots.json", {"packet": token, "source": source, "shots": shots})
    write_json(out / "answer.json", {"packet": token, "reviewer": "independent", "better": None, "candidates": {n: {"verdict": "needs-work", "confidence": "low", "scores": {k: {"points": None, "why": ""} for k in POINTS}, "keep": [], "fixes": []} for n in names}})
    write_json(_store(project) / f"{token}.json", {"packet": token, "effect": eid, "mode": mode, "key": {n: s["revision"] for n, s in zip(names, sides)}, "evidence": "roblox-studio" if captures else "offline-schematic",
                                                   "views": views, "clip": moving, "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "imported": False})
    write_json(_store(project) / f"{eid}.json", {"rounds": spent + 1})
    return {"audit": a, "packet": str(out), "token": token, "frames": frames, "round": spent + 1, "rounds": cfg["rounds"] + more, "candidates": len(sides)}


def _brief(eff: Effect, names, source, moving, shots, dur) -> str:
    q = eff.data.get("request", {})
    lines = [f"- {x}" for x in q.get("keep", [])] or ["- none given"]
    rows = "\n".join(f"| {k} | {p} | {t} | {look} |" for k, p, t, look in RUBRIC)
    listing = "\n".join(f"- `{s['file']}`" + (f" at {s['time']:g} s" if "time" in s else " (moving)") + f", {s['view']} view" + (", cheap version for weak devices" if s["quality"] == "cheap" else "") for s in shots)
    both = f"\nThere are two candidates, {names[0]} and {names[1]}, in random order. Judge each alone first, then say which is better.\n" if len(names) == 2 else ""
    return f"""# Review a {dur:g}-second visual effect

Look only at the files in this folder. You cannot change anything; your job is to say what you see.
{both}
## What was asked for

{q.get('prompt') or 'No written brief.'}

It must keep:

{chr(10).join(lines)}

It will run on: {q.get('hardware', 'laptops and phones')}.

## What you are looking at

The pictures come from {source}.{'' if moving else ' There is no moving clip, so keep confidence in timing low.'}

{listing}

## How to answer

Fill in `answer.json`. Give points up to the maximum. Use `null` for anything these pictures cannot show; do not guess.

| Key | Most points | Area | Look for |
|---|---:|---|---|
{rows}

- `keep`: the strongest moments, which must survive the next edit.
- `fixes`: at most three, the most valuable first, each with these keys: `time` (6.5, or "2.5-5.5 s"), `view`, `symptom` (what you can see), `change` (what to change) and `check` (how to tell it worked).
- "At 6.5 s in the player view, the white disk hides the character; narrow its centre" helps. "Make it more epic" does not.
- `verdict`: ready, needs-work or reject.
"""


def read_result(project: Project, path: Path) -> dict:
    r = read_json(path)
    errs = sorted(jsonschema.Draft202012Validator(RESULT).iter_errors(r), key=lambda e: list(map(str, e.path)))
    if errs:
        raise FlameError("The review is not filled in correctly. Nothing was recorded.", diagnostics=[Diagnostic("error", "review-format", e.message[:300], ".".join(map(str, e.path))) for e in errs[:8]])
    f = _store(project) / f"{r['packet']}.json"
    if not f.exists() or not r["packet"].isalnum():
        raise FlameError(f"There is no packet {r['packet']}.", "unknown-packet")
    key = read_json(f)
    if key["imported"]:
        raise FlameError("This packet already has a review.", "already-reviewed")
    if set(r["candidates"]) != set(key["key"]):
        raise FlameError("The review must cover exactly: " + ", ".join(key["key"]), "review-format", "candidates")
    out = {}
    for n, c in r["candidates"].items():
        over = [k for k, s in c["scores"].items() if s["points"] is not None and s["points"] > POINTS[k]]
        if over:
            raise FlameError(f"{over[0]} allows at most {POINTS[over[0]]} points.", "review-format", f"candidates.{n}.scores.{over[0]}")
        done = [k for k, s in c["scores"].items() if s["points"] is not None]
        if not done:
            raise FlameError(f"Candidate {n} has no scores, so there is nothing to record.", "review-format", f"candidates.{n}.scores")
        rid = key["key"][n]
        out[rid] = {"packet": r["packet"], "reviewer": r["reviewer"], "evidence": key["evidence"], "coverage": sorted(done), "points": round(sum(c["scores"][k]["points"] for k in done), 2), "available": sum(POINTS[k] for k in done),
                    "verdict": c["verdict"], "confidence": c["confidence"], "scores": {k: s["points"] for k, s in c["scores"].items()}, "keep": c.get("keep", []), "fixes": c.get("fixes", [])}
    better = key["key"].get(r.get("better")) if r.get("better") in ("A", "B") else r.get("better")
    for rid, s in out.items():
        revisions.record_review(project, key["effect"], rid, s)
    write_json(f, {**key, "imported": True})
    cov = {tuple(s["coverage"]) for s in out.values()}
    return {"effect": key["effect"], "reviews": out, "better": better, "comparable": len(cov) == 1, "standing": revisions.standing(project, key["effect"])}
