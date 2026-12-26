"""The commands around finished pieces: `library` to learn from them, `explain` to take any effect apart into a PDF, frame by frame."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from .cli import arg, command, rel
from .cli_eyes import _run, _stage
from .cli_fx import EFFECT, project
from .core import FlameError, Result


@command("library", "reference pieces to learn from: how each works, why it looks good, frame by frame", arg("name", nargs="*", help="one piece, or words to look for"), arg("--use", metavar="ID", help="copy its script into effects/ID to build on"))
def library_cmd(a):
    from . import library
    P = library.pieces()
    if not P:
        raise FlameError("There is no reference library in this installation.", "missing-library", fix="Install Flame FX again, or read the finished scenes that `flame guide` names.")
    name = "-".join(a.name).lower()
    if not a.name:
        text = ["Finished pieces, each with a clip, a script, how it works and a PDF that goes through it frame by frame. This is the level to reach.", ""]
        text += [f"  {n:18} {q['title']}: {q['idea']}\n{'':21}made with {', '.join(q.get('made', [])[:7])}" for n, q in P.items()]
        return Result("library", data={"pieces": {n: {k: v for k, v in q.items() if k != "at"} for n, q in P.items()}}, text=text + ["", "flame library <name> opens one. flame library <any words> finds the nearest."], next_action=f"flame library {next(iter(P))}")
    if name not in P:
        near = library.near(" ".join(a.name))
        if not near:
            raise FlameError(f"There is no piece called '{name}'.", "unknown-piece", fix="There is: " + ", ".join(P))
        if len(near) > 1 or a.use:
            return Result("library", data={"near": [n for n, _ in near]}, text=["Nearest to that:"] + [f"  {n:18} {t}: {P[n]['idea']}" for n, t in near], next_action=f"flame library {near[0][0]}")
        name = near[0][0]
    q, at = P[name], P[name]["at"]
    script = library.script(name)
    if a.use:
        to = project(a).root / "effects" / a.use / "scene.py"
        if to.exists():
            raise FlameError(f"{rel(to)} is already there.", "exists", fix="Choose another id.")
        to.parent.mkdir(parents=True, exist_ok=True)
        code = script.read_text("utf-8")
        to.write_text(re.sub(r'Scene\(\s*"[^"]+",\s*"[^"]*"', f'Scene("{a.use}", "{a.use.replace("-", " ").capitalize()}"', code, count=1), "utf-8")
        for f in library.art(name):
            here = project(a).root / "art" / f.name
            here.parent.mkdir(exist_ok=True)
            if not here.exists():
                shutil.copyfile(f, here)
        return Result("library", outputs=[rel(to)], text=[f"Copied the script of {name} to {rel(to)}. Turn it into the move they asked for: another shape, another place, another idea. A copy in another colour is not an answer."], next_action=f"flame make {a.use}")
    files = {k: at / f for k, f in (("strip", "strip.jpg"), ("clip", "clip.mp4"), ("pdf", "frames.pdf")) if (at / f).exists()}
    text = [f"# {q['title']}", q["idea"], ""]
    if "strip" in files:
        text += [f"Open this picture first: {files['strip']}", ""]
    text += ["How it works"] + [f"  - {x}" for x in q.get("how", [])] + ["", "Why it looks good"] + [f"  - {x}" for x in q.get("why", [])] + ["", "Frame by frame"]
    for f in q.get("frames", []):
        text += [f"  {f['t']:5.2f} s  {f.get('name', '')}: {f.get('what', '')}"] + [f"{'':11}{k}: {f[k]}" for k in ("how", "why") if f.get(k)]
    text += ["", f"Script: {script}"] + [f"{'Frame by frame with pictures' if k == 'pdf' else 'Clip'}: {v}" for k, v in files.items() if k != "strip"]
    return Result("library", data={"name": name, **{k: v for k, v in q.items() if k != "at"}, "script": str(script), **{k: str(v) for k, v in files.items()}}, text=text, next_action=f"flame library {name} --use my-move")


@command("explain", "a PDF that goes through an effect frame by frame: what happens, how it is made, what is on screen", EFFECT, arg("--film", help="take the pictures out of this finished film instead of drawing them"), arg("--shift", type=float, default=0.0, help="second of the effect at which that film begins"), arg("--out"))
def explain_cmd(a):
    from PIL import Image

    from . import explain, render
    p = project(a)
    _run(p, a.effect)
    eff, plan, art = _stage(p, a.effect, a.json)
    note = p.root / "effects" / a.effect / "about.json"
    about = json.loads(note.read_text("utf-8")) if note.exists() else {}
    T, marks = plan["duration"], sorted((t, m) for m, t in eff.markers.items() if m not in ("start", "end"))
    about = {"title": eff.data.get("title", a.effect), "ask": eff.data.get("request", {}).get("prompt", ""), **about}
    frames = about.get("frames") or [{"t": round(min(T - 0.05, t + 0.06), 3), "name": m} for t, m in marks] + [{"t": round(T * k, 3), "name": n} for k, n in ((0.72, "what is left"), (0.93, "the end"))]
    frames = sorted(frames, key=lambda f: f["t"])
    hit = next((t for w in ("hit", "impact", "slam", "strike", "boom", "blast", "blow", "bite", "cut") for t, m in marks if w in m), T / 2)
    hits, small = [round(hit - 0.125 + i / 24, 4) for i in range(24) if hit - 0.125 + i / 24 < T - 0.02], [round(T * (i + 0.5) / 16, 3) for i in range(16)]
    def shoot(ts, size):
        if a.film:
            return explain.grab(Path(a.film), [t - a.shift for t in ts], size)
        return [Image.fromarray(x) if not isinstance(x, Image.Image) else x for x in render.frames((eff.data, plan, art, True), ts, size)]
    big = shoot([f["t"] for f in frames], (1152, 648))
    moving = {x["id"] for x in eff.data["assets"] if (x.get("params") or {}).get("grid") or x.get("recipe") in ("fluid", "flipbook")}
    for f, im in zip(frames, big):
        f |= {"image": im, "work": explain.at_work(eff.data, plan, moving, f["t"])}
    out = Path(a.out) if a.out else p.root / "build" / "explain" / f"{a.effect}.pdf"
    explain.book(about, [f for f in frames if "image" in f], list(zip(hits, shoot(hits, (480, 270)))), list(zip(small, shoot(small, (480, 270)))), out)
    said = "" if about.get("frames") else f"It names the moments but not the reasons. Write them into {rel(note)} (title, idea, how, why, frames: t, name, what, how, why) and run this again."
    return Result("explain", effect=a.effect, outputs=[rel(out)], text=[f"Wrote {rel(out)}"] + ([said] if said else []))
