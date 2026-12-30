"""Flame FX's commands for building, reviewing and shipping effects. The ones for making and judging them from pictures are in cli_eyes."""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from . import build, core, preview, resource
from .cli import arg, command, rel
from .cli_timeline import EFFECT, _build, project, tiers
from .core import Diagnostic, FlameError, Result, read_json, write_json
from .project import TIERS

TEMPLATES = {"impact": "impact-spray", "smoke": "smoke-pulse"}


def picture_size(text: str) -> tuple[int, int]:
    """"640x360", or one number for a wide picture of that width."""
    m = re.fullmatch(r"(\d{2,4})(?:\s*[x:*]\s*(\d{2,4}))?", str(text).strip().lower())
    if not m:
        raise FlameError(f"'{text}' is no picture size.", "invalid-size", "--size", "Write width x height, for example --size 1280x720, or only the width: --size 1280")
    w = int(m[1])
    return w, int(m[2]) if m[2] else round(w * 9 / 16 / 2) * 2


# --- effects --------------------------------------------------------------------------------------------------------
@command("new", "start an effect from a template", EFFECT, arg("--template", default="impact"), arg("--seed", type=int))
def new(a):
    p = project(a)
    src = resource("examples", "showcase")
    tid = TEMPLATES.get(a.template, a.template)
    known = sorted({*TEMPLATES, *(x.parent.name for x in src.glob("effects/*/effect.json"))})
    if not (src / "effects" / tid / "effect.json").exists() or not core.ID_RE.match(tid):
        raise FlameError(f"There is no template '{a.template}'.", "unknown-template", fix="Templates: " + ", ".join(known))
    path = p.effect_path(a.effect)
    if path.exists():
        raise FlameError(f"'{a.effect}' already exists.", "exists", str(path), "Pick another ID, or edit the existing one with flame set.")
    d = read_json(src / "effects" / tid / "effect.json")
    d["id"] = a.effect
    if a.effect != tid:
        d["title"] = a.effect.replace("-", " ").capitalize()
    if a.seed is not None:
        d["seed"] = a.seed
    clips = [l["clip"] for l in d["layers"] if l["kind"] == "pose"]
    outs = [path, *(p.root / "clips" / f"{c}.json" for c in clips), *(p.root / x["source"] for x in d.get("assets", []) if "source" in x)]
    if not a.dry_run:
        write_json(path, d)
        for o in outs[1:]:
            if not o.exists():
                o.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src / o.relative_to(p.root), o)
        for h in (src / "baked").glob("*") if (src / "baked").is_dir() else []:  # finished bakes for this template's exact recipe
            if not (p.root / "baked" / h.name).exists() and _template_uses(src, d, h.name):
                shutil.copytree(h, p.root / "baked" / h.name)
    return Result("new", effect=a.effect, outputs=[rel(o) for o in outs], data={"template": a.template, "seed": d["seed"], "dryRun": a.dry_run},
                  text=[("Would write " if a.dry_run else "Wrote ") + ", ".join(rel(o) for o in outs)], next_action=f"flame build {a.effect}")


def _template_uses(src: Path, d: dict, design: str) -> bool:
    ix = src / "baked" / "index.json"
    names = {a["id"] for a in d.get("assets", [])}
    return ix.exists() and read_json(ix).get(design) in names


@command("bake", "make this effect's art, reusing everything unchanged", EFFECT, arg("--changed", action="store_true", help="only list what was rebuilt"),
         arg("--keep", action="store_true", help="copy expensive results to baked/ so other machines need no Blender"), arg("--owner"))
def bake(a):
    from .assets import Builder
    p = project(a)
    eff = p.load(a.effect)
    if a.dry_run:
        rows = [f"{x['id']}: {x['recipe']}" for x in eff.data.get("assets", [])]
        return Result("bake", effect=a.effect, data={"dryRun": True, "assets": rows}, text=["Would make or reuse:"] + ["  " + r for r in rows])
    b = Builder(p, quiet=a.json)
    art = build.build_assets(p, eff, TIERS, b)
    kept = b.keep() if a.keep else []
    if kept:
        ix = p.root / "baked" / "index.json"
        known = read_json(ix) if ix.exists() else {}
        by = {design[:24]: next((x["item"] for x in b.cache.log if x["key"] == path.name[:12]), "") for _, design, path in b.used}
        by |= {design[:24]: read_json(path / "entry.json")["item"] for _, design, path in b.used}
        write_json(ix, dict(sorted((known | {k.name: by[k.name] for k in kept}).items())))
    pend = {x["id"]: x for t in art.values() for x in t.values() if x["status"] == "pending"}
    r = Result("bake", effect=a.effect, status="unsupported" if pend else "ok", data={"stages": b.cache.log, "kept": [rel(k) for k in kept]})
    r.diagnostics = [Diagnostic("warning", "asset-pending", f"'{i}' was not made: {x['reason']}", f"assets.{i}", x.get("fix") or "") for i, x in pend.items()]
    rows = b.cache.built() if a.changed else b.cache.log
    r.text = [f"  {x['result']:22} {x['stage']:13} {x['item']}" + (f"  {x['seconds']:.1f} s" if "seconds" in x else "") for x in rows] or ["Nothing changed. Everything was reused."]
    return r


def _times(s: str | None, plan: dict, count=8, cfg: dict | None = None) -> list[float]:
    if not s:
        return [t for t in (cfg or {}).get("times", []) if t <= plan["duration"]] or preview.default_times(plan, count)
    m = {x["id"]: x["t"] for x in plan["markers"]}
    from .timeline import time_at
    out = []
    for x in s.split(","):
        x = x.strip()
        v = float(x) if re.fullmatch(r"\d*\.?\d+", x) else time_at(x, m, 0, "--times")
        if not 0 <= v <= 600:
            raise FlameError(f"{x} is not a usable time.", "invalid-time", "--times")
        out.append(v)
    return out


@command("preview", "draw timed frames, or write the Studio plan", EFFECT, arg("--offline", action="store_true", help="CPU schematic (default)"), arg("--studio", action="store_true", help="write the harness and the steps for your agent's Studio connection"),
         arg("--times", help="seconds or markers, for example 0,hit+0.1,1.2"), arg("--view", default="player"), arg("--quality", default="high"), arg("--mode", default="gameplay", choices=["gameplay", "cinematic"]),
         arg("--backdrop", choices=["dusk", "night", "day", "studio"]), arg("--size", default="480x270"), arg("--clip", action="store_true", help="also write an mp4 (needs ffmpeg)"), arg("--span", help="only this part in the clip: two times or markers, for example collapse,cool"), arg("--asset-free", action="store_true", help="draw the native fallback"), arg("--out"))
def preview_cmd(a):
    p = project(a)
    if a.studio:
        from . import studio
        return studio.plan(p, a.effect, a.mode, tiers(a)[0], None, a.view)
    b = _build(a, p, a.effect)
    t = tiers(a)[0]
    pl, eff = b["plans"][t], b["effect"]
    w, h = picture_size(a.size)
    if not (64 <= w <= 1920 and 64 <= h <= 1080):
        raise FlameError("Preview size must be from 64x64 to 1920x1080.", "out-of-range", "--size")
    times = _times(a.times, pl, cfg=eff.data.get("preview", {}))
    view = "cinematic" if a.mode == "cinematic" and a.view == "player" else a.view
    sa = (eff.data, pl, b["art"][t], not a.asset_free, a.backdrop)
    out = Path(a.out) if a.out else p.root / "build" / "previews" / a.effect
    name = f"{t}-{view}{'-assetfree' if a.asset_free else ''}{'-' + a.backdrop if a.backdrop else ''}"
    img, fr, meta = preview.contact(sa, times, view, (w, h), f"{a.effect}  {b['revision']}  {t}  {view}{'  asset-free fallback' if a.asset_free else ''}")
    out.mkdir(parents=True, exist_ok=True)
    img.save(out / f"{name}.png")
    outs = [out / f"{name}.png"]
    ev = preview.write_evidence(out / "evidence" / name, [{**m, "revision": b["revision"], "quality": t} for m in meta], {"effect": a.effect, "revision": b["revision"]})
    r = Result("preview", effect=a.effect, data={"backend": "offline-schematic", "revision": b["revision"], "quality": t, "view": view, "shots": meta}, diagnostics=b["warnings"])
    if a.clip:
        span = _times(a.span, pl) if a.span else None
        if span and (len(span) != 2 or span[0] >= span[1]):
            raise FlameError("--span needs a start and a later end.", "usage", "--span")
        c = preview.clip(sa, view, out / f"{name}.mp4", span=span)
        if c is None:
            r.diagnostics.append(Diagnostic("warning", "missing-tool", "No clip was written: ffmpeg is not here.", fix="Install ffmpeg."))
        elif "error" in c:
            r.diagnostics.append(Diagnostic("warning", "clip-failed", c["error"]))
        else:
            outs.append(Path(c["file"]))
    r.outputs = [rel(x) for x in (*outs, ev)]
    r.text = [f"Wrote {rel(x)}" for x in outs] + ["This is an offline schematic of the same compiled plan, not a Roblox capture."]
    return r


@command("render", "draw finished frames, or a clean movie, outside Roblox: about 3 to 9 minutes for 10 seconds at 60 frames on a small machine, half of that with --fps 30 (judge pictures with `flame look` first, it takes seconds); it says how far it is, the file is there when it ends; pictures that did not change are taken from the last time, so stopping it loses nothing", EFFECT, arg("--times", help="draw a sheet of these seconds or markers instead of a movie"), arg("--span", help="only this part: two times or markers"), arg("--view", default="cinematic"), arg("--quality", default="high"),
         arg("--size", default="1280x720"), arg("--fps", type=int, default=60, choices=[24, 30, 60]), arg("--out", help="the .mp4 or .png to write"))
def render_cmd(a):
    import importlib.util
    if not importlib.util.find_spec("moderngl"):
        raise FlameError("Finished renders need the moderngl package.", "missing-tool", status="unsupported", fix='Install it inside this project\'s environment: pip install "flame-engine[render]". flame preview --offline works without it.')
    from . import render
    p = project(a)
    b = _build(a, p, a.effect)
    t = tiers(a)[0]
    pl, eff = b["plans"][t], b["effect"]
    w, h = picture_size(a.size)
    if not (64 <= w <= 1920 and 64 <= h <= 1080) or w % 2 or h % 2:
        raise FlameError("Render size must be even and from 64x64 to 1920x1080.", "out-of-range", "--size")
    cfg = eff.data.get("preview", {})
    sa = (eff.data, pl, b["art"][t], True)
    base = p.root / "build" / "renders"
    note = "Rendered from Flame data outside Roblox. Studio verification is still pending."
    if a.times:
        out = Path(a.out) if a.out else base / f"{a.effect}-{t}-{a.view}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        times = _times(a.times, pl)
        render.sheet(sa, times, (w, h), a.view, title=f"{a.effect}  {b['revision']}").save(out)
        return Result("render", effect=a.effect, data={"backend": "offline-render", "revision": b["revision"], "quality": t, "view": a.view, "times": times}, outputs=[rel(out)], diagnostics=b["warnings"], text=[f"Wrote {rel(out)}", note])
    span = _times(a.span, pl) if a.span else [cfg.get("in", 0.0), cfg.get("out", pl["duration"])]
    if len(span) != 2 or span[0] >= span[1]:
        raise FlameError("--span needs a start and a later end.", "usage", "--span")
    out = Path(a.out) if a.out else base / f"{a.effect}_OFFLINE.mp4"
    m = render.movie(sa, out, a.fps, (w, h), a.view, span, say=None if a.json else print, memory=p.state / "tmp" / "film")
    m["check"] = render.check_movie(out, a.fps, m["frames"])
    c = m["check"]
    r = Result("render", effect=a.effect, data={**m, "revision": b["revision"], "quality": t}, outputs=[rel(out)], diagnostics=b["warnings"])
    r.text = [f"Wrote {rel(out)}: {c['frames']} frames, {c['seconds']} s at {a.fps} fps, longest still {c['longestStill']['frames']} frames", note]
    from . import critic
    if (p.root / "moves" / a.effect).is_dir():  # a move of Flame Motion has critics of its own
        return r
    r.data["finished"], said = critic.verdict(p, a.effect)
    r.text.append(said)
    if not r.data["finished"] and not critic.over(critic.state(p, a.effect)):
        r.next_action = f"flame critic {a.effect}"
    return r


@command("air", "VOLUMETRIC FOG, LIGHT AND SMOKE for a whole game, to import into Studio: a place file and a folder; in the game they are set up with tags on parts and lamps, without code",
         arg("--out", help="default: dist/FlameAir"), arg("--dev", action="store_true", help="with its pictures inside, so that Studio shows them before anything is uploaded; do not publish that one"), arg("--owner", help="user:123 or group:456, whose uploaded pictures it uses"))
def air_cmd(a):
    from . import air
    from .cli_eyes import _run
    from .cli_timeline import _build
    p = project(a)
    out = Path(a.out) if a.out else p.root / "dist/FlameAir"
    if a.dry_run:
        return Result("air", data={"dryRun": True}, text=[f"Would write the effect {air.ID} and the package {rel(out)}."])
    scene = p.root / "effects" / air.ID / "scene.py"
    if not scene.exists():
        scene.parent.mkdir(parents=True, exist_ok=True)
        scene.write_text(air.SCENE, "utf-8")
    if not p.effect_path(air.ID).exists() or p.effect_path(air.ID).stat().st_mtime < scene.stat().st_mtime:
        _run(p, air.ID)
    d = air.pack(p, _build(a, p, air.ID), out, a.dev)
    r = Result("air", effect=air.ID, data=d, outputs=[rel(out)])
    place = out / f"{out.name}.rbxl"
    r.text = [f"Wrote {rel(out)}: {d['bytes'] / 1024:.0f} KB. Rojo: {d['rojo']['state']}" + (f", {d['rojo']['reason']}" if "reason" in d["rojo"] else ""),
              f"Open {rel(place)} in Studio and press Play: fog, a street lamp, a car's lights and tyre smoke, steam out of the ground." if place.exists() else "The folder holds everything for Rojo.",
              "README.md there has the tags: FlameFog, FlameLight, FlameShafts, FlameSmoke. Not yet checked in Roblox Studio itself."]
    if d["waiting"] and not a.dev:
        r.next_action = "flame air --dev   # shows the pictures in Studio without uploading them"
    return r


# --- checking -------------------------------------------------------------------------------------------------------
@command("model", "look into a model file (.glb): how large it is, what its parts are called, what Flame takes for its wheels, doors and muzzle", arg("file"), arg("--match", help="only parts whose names have this in them (a regular expression)"))
def model_cmd(a):
    import tempfile
    from . import model
    f = Path(a.file)
    if not f.is_file():
        raise FlameError(f"There is no model '{a.file}'.", "missing-file", fix="Give the path of a .glb: from Studio (File > Export selection), from Blender, or a free one the buyer may use.")
    d = Path(tempfile.gettempdir()) / "flame-models" / core.digest(core.file_digest(f), model.VERSION, None)[:20]
    if not (d / "model.json").is_file():
        d.mkdir(parents=True, exist_ok=True)
        model.prepare(f, d, None)
    info, _ = model.load(str(d))
    parts: dict[str, list] = {}
    for q in info["pieces"]:
        b = parts.setdefault(q["name"], [list(q["low"]), list(q["high"]), 0])
        b[0], b[1], b[2] = [min(x, y) for x, y in zip(b[0], q["low"])], [max(x, y) for x, y in zip(b[1], q["high"])], b[2] + 1
    if a.match:
        parts = {n: b for n, b in parts.items() if re.search(a.match, n, re.I)}
    size = [h - l for l, h in zip(info["low"], info["high"])]
    knows = {k: [n for n in parts if any(re.search(w.replace("_", "[_ .-]?"), n, re.I) for w in words)] for k, words in model.LOOSE.items()}
    say = lambda v: " x ".join(f"{x:.3g}" for x in v)
    text = [f"{f.name}: {say(size)} (wide, high, deep, in its own units), {len(parts)} parts, materials: " + ", ".join(m["name"] for m in info["materials"][:12]), ""]
    same = len(os.path.commonprefix(list(parts)).rpartition("/")[0]) + 1 if len(parts) > 1 else 0
    text += [f"  {n[same:][-44:]:44} {say([h - l for l, h in zip(b[0], b[1])]):24} middle {say([(l + h) / 2 for l, h in zip(b[0], b[1])])}" for n, b in sorted(parts.items(), key=lambda q: -max(h - l for l, h in zip(q[1][0], q[1][1])))[:60]]
    if len(parts) > 60:
        text.append(f"  and {len(parts) - 60} smaller ones: --match finds them")
    if any(knows.values()):
        text += ["", "It knows by their names: " + "; ".join(f"{k} = {', '.join(v[:2])}" for k, v in knows.items() if v) + ". These can fly off or turn."]
    text += ["", f's.model("{a.file}", (0, 0, -20), length=6)   # or s.car(...), s.gun(...); only=, without=, leaf= take words of these names', "Then flame look: does it stand upright and face the right way? turn=(0, 180, 0) turns it round."]
    return Result("model", data={"size": size, "parts": {n: {"low": b[0], "high": b[1]} for n, b in parts.items()}, "loose": knows}, text=text)


@command("audit", "look for technical problems and cost", EFFECT, arg("--report", action="store_true", help="also write build/<effect>/audit.json"), arg("--fast", action="store_true", help="skip the frame checks"))
def audit_cmd(a):
    from . import audit
    p = project(a)
    b = _build(a, p, a.effect)
    d = audit.run(p, b, not a.fast, *([] if a.json else [print]))
    r = Result("audit", "ok" if d["passed"] else "failed", a.effect, data=d)
    if a.report and not a.dry_run:
        r.outputs = [rel(write_json(b["out"] / "audit.json", d))]
    r.text = [f"{f['severity']:8} {f['code']}: {f.get('where', '')}  {f['observed']}" + (f"  (expected {f['expected']})" if f.get("expected") else "") + (f"\n{'':9}accepted: {f['accepted']}" if "accepted" in f else f"\n{'':9}{f['suggestion']}" if f.get("suggestion") else "") for f in d["findings"]]
    r.text.append(f"{'No errors' if d['passed'] else 'Errors found'}: {sum(f['severity'] == 'warning' for f in d['findings'])} warning(s). {d['basis']}")
    return r


@command("capture", "collect timed pictures: offline now, or from Studio", EFFECT, arg("--backend", default="studio", choices=["studio", "offline"]), arg("--times"), arg("--view", default="player"), arg("--quality", default="high"),
         arg("--mode", default="gameplay", choices=["gameplay", "cinematic"]), arg("--import", dest="folder", help="folder with Studio pictures and their JSON answers"))
def capture_cmd(a):
    from . import studio
    p = project(a)
    if a.folder:
        d = studio.ingest(p, a.effect, Path(a.folder))
        if not d["shots"]:
            return Result("capture", "failed", a.effect, data=d | {"problems": len(d["problems"])}, diagnostics=d["problems"] or [Diagnostic("error", "no-pictures", f"There are no pictures in {a.folder}.")])
        out = p.root / "build" / "captures" / a.effect
        rev = {s["revision"] for s in d["shots"]}
        if not a.dry_run:
            out.mkdir(parents=True, exist_ok=True)
            for s in d["shots"]:
                if (Path(a.folder) / s["file"]).resolve() != (out / s["file"]).resolve():
                    shutil.copyfile(Path(a.folder) / s["file"], out / s["file"])
            write_json(out / "evidence.json", {"schemaVersion": 1, "label": "Roblox Studio capture", "effect": a.effect, "shots": d["shots"]})
        late = [s for s in d["shots"] if s["requestedTime"] is not None and abs(s["sceneTime"] - s["requestedTime"]) > 0.05]
        return Result("capture", effect=a.effect, data={"backend": "roblox-studio", "shots": d["shots"]}, outputs=[rel(out / "evidence.json")], diagnostics=d["problems"],
                      text=[f"Kept {len(d['shots'])} Studio picture(s) of {', '.join(sorted(rev))}."] + ([f"{len(late)} were taken more than 0.05 s from the time asked for; the real time is recorded."] if late else []), next_action=f"flame review {a.effect} --captures")
    if a.backend == "offline":
        a.studio = a.clip = a.asset_free = False
        a.out = a.backdrop = a.span = None
        a.size = "480x270"
        r = preview_cmd(a)
        r.action = "capture"
        return r
    b = _build(a, p, a.effect)
    r = studio.plan(p, a.effect, a.mode, tiers(a)[0], _times(a.times, b["plans"][tiers(a)[0]], cfg=b["effect"].data.get("preview", {})), a.view, b)
    r.action = "capture"
    return r


@command("review", "make a neutral packet for a fresh reviewer, or record their answer", EFFECT, arg("--mode", default="standard", choices=["off", "economy", "standard", "high", "cinematic"]), arg("--against", help="also show this revision, in random order"),
         arg("--captures", action="store_true", help="use the imported Studio pictures"), arg("--import", dest="answer", help="a filled-in answer.json"), arg("--more", type=int, default=0, help="allow this many extra rounds"))
def review_cmd(a):
    from . import review
    p = project(a)
    if a.answer:
        d = review.read_result(p, Path(a.answer))
        r = Result("review", effect=d["effect"], data=d)
        r.text = [f"  {rid}: {s['points']:g} of {s['available']} points scored, {s['verdict']}, {s['confidence']} confidence ({s['reviewer']} review of {s['evidence']})" for rid, s in d["reviews"].items()]
        r.text += [f"    {f['time'] if isinstance(f['time'], str) else format(f['time'], 'g') + ' s'}, {f['view']}: {f['symptom']} -> {f['change']}" for s in d["reviews"].values() for f in s["fixes"]]
        if not d["comparable"]:
            r.text.append("The two were scored on different things, so their totals are not compared.")
        r.text.append(f"Recommended: {d['standing']['recommended']}. {d['standing']['why']}")
        return r
    if a.dry_run:
        m = review.MODES[a.mode]
        return Result("review", effect=a.effect, data={"dryRun": True, "allowance": m, "roundsUsed": review.used(p, a.effect)}, text=[f"{a.mode}: up to {m['rounds']} round(s), {m['frames']} times, {m['views']} view(s){', a clip' if m['clip'] else ''}. Used so far: {review.used(p, a.effect)}."])
    b = _build(a, p, a.effect)
    caps = None
    if a.captures:
        f = p.root / "build" / "captures" / a.effect / "evidence.json"
        caps = {**read_json(f), "folder": str(f.parent)}
        old = {s["revision"] for s in caps["shots"]} - {b["revision"]}
        if old:
            raise FlameError(f"The pictures show {', '.join(sorted(old))}, but the current build is {b['revision']}.", "stale-captures", fix=f"Capture again: flame capture {a.effect}")
    d = review.packet(p, b, a.mode, a.against, caps, a.more)
    ok = d["audit"]["passed"]
    r = Result("review", "ok" if ok else "failed", a.effect, data={k: v for k, v in d.items() if k != "audit"} | {"findings": d["audit"]["findings"], "score": None}, outputs=[rel(Path(d["packet"]))] if d["packet"] else [])
    if not d["packet"]:
        r.text = [d["why"]] + [f"  {f['severity']}: {f['code']} {f.get('where', '')} {f['observed']}" for f in d["audit"]["findings"] if f["severity"] != "info"]
        return r
    r.text = [f"Packet {d['token']}: {d['frames']} pictures, round {d['round']} of {d['rounds']}. Nobody has scored it yet.", "Give only that folder to someone who has not seen this work: a fresh agent session, or a person."]
    r.next_action = f"flame review {a.effect} --import {rel(Path(d['packet']) / 'answer.json')}"
    return r


@command("assets upload", "plan image uploads; sends nothing without --approve", EFFECT, arg("--owner", required=True, help="user:123 or group:456"), arg("--approve", help="the code from the plan you agreed to"), arg("--wait", type=float, default=60, help="seconds to wait for Roblox"))
def assets_upload(a):
    from . import uploads
    p = project(a)
    b = _build(a, p, a.effect)
    d = uploads.plan(p, b, a.owner)
    resume = any(r["state"] in uploads.RESUME for r in d["rows"])
    r = Result("assets upload", effect=a.effect, data={"plan": d, "sent": 0})
    r.text = [f"Owner: {d['owner']['type']} {d['owner']['id']}"] + [f"  {x['state']:10} {x['asset']:18} {x['pixels']:>5} px  {x['bytes'] / 1024:7.0f} KB  {x['image'] or ''}" for x in d["rows"]]
    if d["meshes"]:
        r.text.append(f"Shapes ({', '.join(d['meshes'])}) are not uploaded; the package carries their geometry.")
    if a.dry_run or (d["send"] and not a.approve):
        if d["send"]:
            r.status = "needs_approval"
            r.text += [f"Would upload {len(d['send'])} image(s), {d['bytes'] / 2**20:.1f} MB, as {d['owner']['type']} {d['owner']['id']}. Nothing was sent. {d['fees']}", "Uploading does not publish a place."]
            r.next_action = f"after the person agrees: flame assets upload {a.effect} --owner {a.owner} --approve {d['approval']}"
        else:
            r.text.append("Nothing new to upload.")
        return r
    if not d["send"] and not resume:
        r.text.append("Nothing new to upload.")
        return r
    o = uploads.run(p, d, a.owner, a.approve or "", wait=a.wait)
    r.data |= {k: v for k, v in o.items() if k != "problems"}
    r.diagnostics = o["problems"]
    r.status = "failed" if any(x.severity == "error" for x in o["problems"]) else "ok"
    r.text = [f"  {k:18} {v}" for k, v in o["states"].items()] + ([f"{o['waiting']} still being processed by Roblox. Run the same command later."] if o["waiting"] else [])
    r.next_action = f"flame build {a.effect} --owner {a.owner}"
    return r


@command("assets map", "save an image ID you already have", EFFECT, arg("asset"), arg("image"), arg("--owner", required=True))
def assets_map(a):
    from . import uploads
    p = project(a)
    d = uploads.plan(p, _build(a, p, a.effect), a.owner)
    o = uploads.record(p, d, a.owner, a.asset, a.image)
    return Result("assets map", effect=a.effect, data=o, text=[f"{o['asset']} -> {o['image']} ({', '.join(o['tiers'])}). Not yet seen loading in Roblox."], next_action=f"flame build {a.effect} --owner {a.owner}")


# --- reference ----------------------------------------------------------------------------------------------------
@command("recipes", "list art recipes, presets and layer kinds")
def recipes(a):
    from .assets import RECIPES
    from .schema import KINDS
    pr = project(a).presets() if _has_project(a) else {x.stem: read_json(x) for x in (Path(__file__).parent / "presets").glob("*.json")}
    data = {"recipes": {k: {"kind": v[0], "backend": v[1], "params": {n: {"default": q[0], "min": q[1] if not isinstance(q[1], list) else None, "max": q[2] if len(q) > 2 else None, "choices": q[1] if isinstance(q[1], list) else None} for n, q in v[2].items()}} for k, v in RECIPES.items()},
            "presets": {k: {"about": v.get("about", ""), "for": v["for"]} for k, v in pr.items()}, "layers": {k: list(v[0]) for k, v in KINDS.items()}}
    return Result("recipes", data=data, text=["Art"] + [f"  {k:20} {v['kind']:9} {v['backend']:10} {', '.join(v['params'])}" for k, v in data["recipes"].items()] + ["Presets"] + [f"  {k:20} {v['about']}" for k, v in data["presets"].items()] + ["Layers", "  " + ", ".join(data["layers"])])


def _has_project(a):
    try:
        return bool(project(a))
    except FlameError:
        return False


from . import cli_eyes, cli_library  # noqa: E402,F401  (their commands register themselves; they need everything above)
