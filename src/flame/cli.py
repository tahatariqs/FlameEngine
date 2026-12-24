"""The `flame` command. Results go to stdout, progress to stderr, and no unfinished job is ever reported as done."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from . import SCHEMA_VERSION, __version__, build, core, preview, resource, revisions, tools
from .core import Diagnostic, FlameError, Result, read_json, write_json
from .project import TIERS, Project, layer_span, validate

COMMANDS: dict[str, tuple] = {}
TEMPLATES = {"impact": "impact-spray", "smoke": "smoke-pulse"}


def arg(*names, **kw):
    return names, kw


EFFECT = arg("effect", help="effect ID")
JSON_VAL = "JSON value, for example 24, [1,2,3] or \"#FFB453\""


def command(name, help, *args):
    def deco(fn):
        COMMANDS[name] = (fn, help, args)
        return fn
    return deco


def project(a) -> Project:
    return Project.find(Path(a.project or "."))


def rel(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def tiers(a) -> tuple[str, ...]:
    q = getattr(a, "quality", None) or "all"
    if q == "all":
        return TIERS
    out = tuple(x.strip() for x in q.split(","))
    if bad := [x for x in out if x not in TIERS]:
        raise FlameError(f"'{bad[0]}' is not a quality tier.", "unknown-tier", fix="Use all, " + ", ".join(TIERS))
    return out


# --- project --------------------------------------------------------------------------------------------------
@command("doctor", "check which tools work here, by using them", arg("--refresh", action="store_true", help="run every probe again"))
def doctor(a):
    try:
        state = project(a).state
    except FlameError:
        state = Path.home() / ".cache" / "flame"
        import tempfile
        state = Path(tempfile.gettempdir()) / "flame-doctor"
    found = tools.probe(state, a.refresh)
    found["studio"] = {"state": "not reachable from the CLI", "fix": "Connect Roblox Studio's MCP server to your agent, then run flame preview <id> --studio and hand it the plan."}
    r = Result("doctor", data={"flame": __version__, "schema": SCHEMA_VERSION, "python": sys.version.split()[0], "platform": sys.platform, "backends": found, "offlineCore": "ok"})
    r.text = [f"Flame {__version__}   Python {sys.version.split()[0]}   core offline path: ok"]
    for n, x in found.items():
        extra = x.get("limitation") or x.get("reason") or x.get("fix") if x["state"] != "exercised" or "limitation" in x else ""
        r.text.append(f"  {n:13} {x['state']:10} {x.get('version', '')}" + (f"\n{'':16}{extra}" if extra else ""))
    return r


@command("setup", "get the programs Flame works with: Blender (3D water, smoke) is downloaded when it is missing", arg("--check", action="store_true", help="only say what is here"))
def setup(a):
    from . import fetch
    rows, ok = {}, True
    for name, use in (("blender", "3D water, smoke, broken stone"), ("ffmpeg", "films")):
        if not a.check and not a.dry_run:
            try:
                tools.need(name)
            except FlameError as e:
                rows[name] = {"state": "missing", "for": use, "why": str(e), "fix": e.diagnostics[0].fix}
                ok = False
                continue
        p = tools.find(name)
        v = tools.version(name) if p else None
        good = bool(v) and not tools.too_old(name)
        ok &= good
        rows[name] = {"state": "ready" if good else "too old" if v else "does not start" if p else "missing", "for": use, **({"version": v} if v else {}), **({"path": str(p)} if p else {}), **({} if good else {"fix": tools.SPEC[name][3]})}
    try:
        from . import paint
        paint.render("float ink(vec2 uv, vec2 p){ return 1.; }", ["#000000", "#FFFFFF"], {}, 1, 16)
        rows["renderer"] = {"state": "ready", "for": "pictures, films and painted art"}
    except Exception as e:  # a missing graphics driver shows up as many different errors
        ok, rows["renderer"] = False, {"state": "does not start", "for": "pictures, films and painted art", "why": str(e)[:200], "fix": "Update the graphics driver. On a computer without a screen: apt install libegl1 libgl1-mesa-dri"}
    r = Result("setup", status="ok" if ok else "partial", data={"tools": rows, "folder": str(fetch.folder())})
    r.text = [f"  {n:9} {x['state']:15} {x.get('version', '')}  ({x['for']})" + "".join(f"\n{'':12}{x[k]}" for k in ("why", "fix") if x.get(k)) for n, x in rows.items()]
    return r


@command("init", "make a Flame project folder (use --project for the location)")
def init(a):
    root = Path(a.project or ".")
    if a.dry_run:
        return Result("init", data={"dryRun": True}, text=[f"Would create {root}/flame.json with effects/, presets/ and art/."])
    p, new = Project.init(root)
    outs, skill = [rel(p.root)], root / ".claude" / "skills" / "flame"
    if not skill.exists():  # the guide travels with the project, so any agent that opens it knows how to work
        shutil.copytree(resource(".claude", "skills", "flame"), skill)
        outs.append(rel(skill))
    return Result("init", outputs=outs, text=[f"{'Created' if new else 'Already a Flame project:'} {p.root.resolve()}", f"The guide is in {rel(skill)}; flame guide prints it."], next_action="flame make my-move")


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


@command("validate", "check an effect without building it", arg("effect", nargs="?", help="effect ID; every effect when omitted"), arg("--target", default="roblox", choices=["roblox"]))
def validate_cmd(a):
    p = project(a)
    ids = [a.effect] if a.effect else p.effect_ids()
    r = Result("validate", effect=a.effect, data={"target": a.target, "checked": ids})
    for eid in ids:
        try:
            eff = p.load(eid)
            r.diagnostics += [Diagnostic("info", "migrated", n, eid) for n in eff.migrated] + validate(eff, p)
            r.text.append(f"{eid}: valid. {len(eff.data['layers'])} layers, {len(eff.markers)} markers, {eff.data['durationSeconds']:g} s")
        except FlameError as e:
            r.status = "failed"
            r.diagnostics += e.diagnostics
            r.text.append(f"{eid}: {e}")
    return r


@command("migrate", "rewrite an older effect file in the current schema", EFFECT)
def migrate_cmd(a):
    p = project(a)
    eff = p.load(a.effect)
    if eff.migrated and not a.dry_run:
        backup = eff.path.with_name("effect.before-migration.json")
        if not backup.exists():
            shutil.copyfile(eff.path, backup)
        write_json(eff.path, eff.data)
    return Result("migrate", effect=a.effect, data={"steps": eff.migrated, "dryRun": a.dry_run}, text=eff.migrated or ["Already current."])


@command("plan", "show the resolved timing, layers and cost of one tier", EFFECT, arg("--quality", default="high"))
def plan(a):
    from .compile import tier_layers
    p = project(a)
    eff = p.load(a.effect)
    t = tiers(a)[0]
    rows = []
    for l in tier_layers(eff, t, p.presets()):
        s, stop, end = layer_span(l, eff)
        rows.append({"id": l["id"], "kind": l["kind"], "start": round(s, 6), "stop": round(stop, 6), "end": round(end, 6), "count": l.get("count"), "asset": l.get("asset"), "binding": l.get("binding")})
    parts = sum(r["count"] or 0 for r in rows if r["kind"] == "burst")
    todo = [x["id"] for x in eff.data.get("assets", [])]
    r = Result("plan", effect=a.effect, data={"quality": t, "seed": eff.data["seed"], "durationSeconds": eff.data["durationSeconds"], "markers": eff.markers, "layers": rows, "burstParticles": parts, "assets": todo})
    r.text = [f"{a.effect}  {t}  {eff.data['durationSeconds']:g} s  seed {eff.data['seed']}", "  markers  " + "  ".join(f"{m} {x:g}" for m, x in sorted(eff.markers.items(), key=lambda q: q[1]))]
    r.text += [f"  {x['start']:6.2f} -> {x['end']:6.2f}  {x['kind']:9} {x['id']:20} " + (f"x{x['count']} " if x["count"] else "") + (x["asset"] or "") for x in rows]
    return r


def _build(a, p, eid, **kw):
    from .assets import Builder
    b = Builder(p, quiet=a.json)
    # Every tier is always compiled together, so a build folder and its revision are never partial.
    return build.run(p, eid, TIERS, b, getattr(a, "owner", None), getattr(a, "reason", "") or "", **kw)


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


@command("build", "compile every tier and save a revision", EFFECT, arg("--quality", default="all", help="tiers to report; all are compiled together"), arg("--reason", help="why this revision exists"), arg("--owner", help="user:123 or group:456, to use that owner's asset IDs"))
def build_cmd(a):
    p = project(a)
    if a.dry_run:
        eff = p.load(a.effect)
        return Result("build", effect=a.effect, data={"dryRun": True, "tiers": tiers(a)}, text=[f"Would build {', '.join(tiers(a))} into build/{eff.id}/ and save a revision if anything changed."])
    b = _build(a, p, a.effect)
    built = [x for x in b["stages"] if x["result"] != "reused"]
    r = Result("build", effect=a.effect, outputs=[rel(b["out"])], diagnostics=b["warnings"],
               data={"revision": b["revision"], "newRevision": b["newRevision"], "tiers": b["manifest"]["tiers"], "budgets": b["manifest"]["budgets"], "stages": b["stages"], "assets": b["manifest"]["assets"], "pending": b["manifest"]["pending"]})
    r.text = [f"{a.effect} {b['revision']}{'' if b['newRevision'] else ' (unchanged)'}  {len(built)} stage(s) run, {len(b['stages']) - len(built)} reused  {b['seconds']:g} s"]
    r.text += [f"  {t:9} particles {x['burstParticles']:4} burst / {x['peakParticlesEstimate']:4} peak   parts {x['parts']:3}  beams {x['beams']:3}  textures {x['textures']} ({x['textureBytesEstimate'] / 2**20:.2f} MiB est.)" for t, x in b["manifest"]["budgets"].items() if t in tiers(a)]
    r.next_action = f"flame preview {a.effect} --offline"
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
    w, h = (int(x) for x in a.size.lower().split("x"))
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


@command("render", "draw finished frames, or a clean movie, outside Roblox", EFFECT, arg("--times", help="draw a sheet of these seconds or markers instead of a movie"), arg("--span", help="only this part: two times or markers"), arg("--view", default="cinematic"), arg("--quality", default="high"),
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
    w, h = (int(x) for x in a.size.lower().split("x"))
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
    return r


# --- checking -------------------------------------------------------------------------------------------------------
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


# --- delivery ---------------------------------------------------------------------------------------------------------
@command("export", "write a package for your game", arg("effects", nargs="+", metavar="effect"), arg("--out", help="default: dist/<first effect>"), arg("--dev", action="store_true", help="include test tools and local art; never ship this"), arg("--owner"))
def export_cmd(a):
    from . import delivery
    p = project(a)
    out = Path(a.out) if a.out else p.root / "dist" / a.effects[0]
    if a.dry_run:
        return Result("export", data={"dryRun": True}, text=[f"Would write {', '.join(a.effects)} and the runtime to {rel(out)}."])
    builds = [_build(a, p, e) for e in a.effects]
    d = delivery.export(p, builds, out, a.dev)
    r = Result("export", effect=a.effects[0], data=d, outputs=[rel(out)], diagnostics=[w for b in builds for w in delivery.asset_notice(b)])
    r.text = [f"Wrote {len(d['files'])} files, {d['bytes'] / 1024:.0f} KB, to {rel(out)}", f"Rojo check: {d['rojo']['state']}" + (f". {d['rojo']['reason']}" if "reason" in d["rojo"] else "")]
    r.next_action = f"flame install {' '.join(a.effects)} --into <your game folder>"
    return r


def _install(a, ids, drop=None):
    from . import delivery, studio
    p = project(a) if ids else None
    name = a.command
    if a.studio:
        eid = drop or ids[0]
        if len(ids) > 1:
            raise FlameError("Install one effect at a time through Studio.", "usage")
        b = _build(a, p, eid) if ids else None
        home = (p or project(a)).root / "build" / "studio-install" / f"{name}-{eid}"
        d = studio.install(b, eid, a.place, home)
        r = Result(name, "needs_studio", eid, data={**d, "steps": studio.INSTALL_STEPS}, outputs=[rel(Path(x)) for x in d["scripts"]], diagnostics=delivery.asset_notice(b) if b else [])
        r.text = [f"Nothing has changed in Studio yet. {len(d['scripts'])} script(s) in {rel(home)}, for your agent to run in order:"] + [f"  {i + 1}. {s}" for i, s in enumerate(studio.INSTALL_STEPS)]
        return r
    game, pf = delivery.find_game(a.into)
    builds = [_build(a, p, e) for e in ids]
    d = delivery.apply(game, pf, a.folder, builds, drop, getattr(a, "map", False), a.dry_run)
    r = Result(name, effect=drop or (ids[0] if ids else None), data=d, diagnostics=[w for b in builds for w in delivery.asset_notice(b)])
    n = d["changed"]
    r.text = [("Would change" if a.dry_run else "Changed" if n else "Already up to date; nothing changed in") + (f" {n} file(s) in" if n or a.dry_run else "") + f" {rel(game / a.folder)}"]
    if a.dry_run or n < 12:
        r.text += [f"  {c['do']:7} {c['path']}" for c in d["changes"][:60]]
    if d["mappingDiff"]:
        r.text += ["Rojo project change, " + ("applied:" if d["mapping"] == "applied" and not a.dry_run else "not applied. Add --map to apply it:"), d["mappingDiff"].rstrip()]
    elif not pf and ids:
        r.text.append(f"No default.project.json here. Map {a.folder}/Flame and {a.folder}/FlameEffects into ReplicatedStorage.")
    if drop:
        r.text.append("Your effect project, art and any uploaded images are untouched." + ("" if d["effects"] else " That was the last effect, so the shared runtime went too."))
    return r


INTO = (arg("--into", help="your game folder (default: here)"), arg("--folder", default="flame", help="where Flame keeps its files inside it"), arg("--studio", action="store_true", help="make a script for an open Studio place instead"), arg("--place", type=int, help="refuse any other place ID (Studio only)"))


@command("install", "add effects to a game, or do nothing if they are already there", arg("effects", nargs="+", metavar="effect"), *INTO, arg("--map", action="store_true", help="also edit the Rojo project file; the change is shown either way"), arg("--owner"))
def install_cmd(a):
    return _install(a, a.effects)


@command("update", "bring installed effects up to date", arg("effects", nargs="*", metavar="effect"), *INTO, arg("--all", action="store_true"), arg("--map", action="store_true"), arg("--owner"))
def update_cmd(a):
    from . import delivery
    if a.studio:
        return _install(a, a.effects)
    game, _ = delivery.find_game(a.into)
    have = delivery.load_receipt(game / a.folder)["effects"]
    ids = sorted(have) if a.all else a.effects
    missing = [e for e in ids if e not in have]
    if missing or not ids:
        raise FlameError(f"'{missing[0]}' is not installed here." if missing else "Name an effect, or use --all.", "not-installed", fix="Installed: " + (", ".join(have) or "nothing"))
    return _install(a, ids)


@command("remove", "uninstall one effect; the shared runtime stays while anything uses it", EFFECT, *INTO)
def remove_cmd(a):
    return _install(a, [], a.effect)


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


# --- editing and history --------------------------------------------------------------------------------------------
@command("set", "change values by path; locked paths are refused", EFFECT, arg("changes", nargs="+", metavar="path=value", help=JSON_VAL))
def set_cmd(a):
    p, ch = project(a), {}
    for c in a.changes:
        k, eq, v = c.partition("=")
        if not eq:
            raise FlameError(f"'{c}' needs the form path=value.", "usage", fix="Example: layers.sparks.count=24")
        try:
            ch[k] = json.loads(v)
        except json.JSONDecodeError:
            ch[k] = v
    r = revisions.set_values(p, a.effect, ch, a.dry_run)
    return Result("set", effect=a.effect, data=r, text=[f"  {c['path']}: {json.dumps(c.get('from'))[:90]} -> {json.dumps(c.get('to'))[:90]}" for c in r["changes"]] or ["No change."])


@command("lock", "protect a path from edits, for example layers.sparks or layers.*.color", EFFECT, arg("paths", nargs="+"))
def lock(a):
    paths = revisions.flatten(project(a).load(a.effect).data)
    for x in a.paths:
        if not any(revisions.locked([x], q) for q in paths):
            raise FlameError(f"Nothing in '{a.effect}' matches '{x}', so locking it would protect nothing.", "unknown-path", x, "Use IDs, for example layers.sparks or markers.hit.")
    return _locks(a, lambda cur: sorted({*cur, *a.paths}))


@command("unlock", "remove protection", EFFECT, arg("paths", nargs="+"))
def unlock(a):
    return _locks(a, lambda cur: [x for x in cur if x not in a.paths])


def _locks(a, fn):
    p = project(a)
    eff = p.load(a.effect)
    eff.data["locks"] = fn(eff.data.get("locks", []))
    if not a.dry_run:
        write_json(eff.path, {k: v for k, v in eff.data.items() if k != "locks" or v})
    return Result(a.command, effect=a.effect, data={"locks": eff.data["locks"], "dryRun": a.dry_run}, text=["Locked: " + (", ".join(eff.data["locks"]) or "nothing")])


@command("history", "list revisions, pins and notes", EFFECT)
def history(a):
    p = project(a)
    ix = revisions.index(p, a.effect)
    st = revisions.standing(p, a.effect)
    r = Result("history", effect=a.effect, data={**{k: ix[k] for k in ("revisions", "pins", "notes")}, "standing": st})
    r.text = [f"  {x['id']}  {x['created']}  {x['reason']}" + ("  [pinned]" if x["id"] in ix["pins"].values() else "") for x in ix["revisions"]] or ["No revisions yet."]
    r.text += [f"  note on {n['revision']}: {n['text']}" for n in ix["notes"]] + [f"Recommended: {st['recommended']}. {st['why']}"]
    return r


@command("diff", "compare two revisions, or a revision with the working file", EFFECT, arg("--from", dest="a", required=True), arg("--to", dest="b", help="working file when omitted"))
def diff(a):
    p = project(a)
    old = revisions.load(p, a.effect, a.a)
    cur = revisions.load(p, a.effect, a.b) if a.b else p.load(a.effect).data
    d = revisions.diff(old, cur)
    return Result("diff", effect=a.effect, data={"from": a.a, "to": a.b or "working", "changes": d}, text=[f"  {c['path']}: {json.dumps(c.get('from'))[:90]} -> {json.dumps(c.get('to'))[:90]}" for c in d] or ["No difference."])


@command("restore", "bring back an earlier revision's editable source", EFFECT, arg("--revision", required=True))
def restore(a):
    p = project(a)
    r = revisions.restore(p, a.effect, a.revision, a.dry_run)
    return Result("restore", effect=a.effect, data=r, text=[("Would change" if a.dry_run else "Restored") + f" {len(r['changes'])} value(s)."] + [f"  {c['path']}: {json.dumps(c.get('from'))[:80]} -> {json.dumps(c.get('to'))[:80]}" for c in r["changes"][:40]],
                  next_action=f"flame build {a.effect} --reason \"restored {a.revision}\"")


@command("pin", "mark the revision you like; no score outranks it", EFFECT, arg("--revision", required=True))
def pin(a):
    pins = revisions.pin(project(a), a.effect, a.revision) if not a.dry_run else {}
    return Result("pin", effect=a.effect, data={"pins": pins}, text=[f"Pinned {a.revision}."])


@command("note", "save feedback with a revision", EFFECT, arg("text"), arg("--revision"))
def note(a):
    return Result("note", effect=a.effect, data={"note": revisions.note(project(a), a.effect, a.text, a.revision)}, text=["Saved."])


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


@command("schema", "print or write the JSON Schema for effect files", arg("--out"))
def schema_cmd(a):
    from .schema import published_schema
    if a.out:
        write_json(Path(a.out), published_schema())
        return Result("schema", outputs=[a.out], text=[f"Wrote {a.out}"])
    return Result("schema", data={"schema": published_schema()}, text=[json.dumps(published_schema(), indent=2)])


@command("storage", "show what the cache uses and optionally clear unused results", arg("--clean", action="store_true"))
def storage(a):
    from .cache import Cache
    p = project(a)
    e = Cache(p.state / "cache").entries()
    total = sum(x["bytes"] for x in e)
    r = Result("storage", data={"entries": e, "bytes": total, "dryRun": not a.clean or a.dry_run})
    r.text = [f"{len(e)} cached results, {total / 2**20:.1f} MiB"] + [f"  {x['bytes'] / 2**20:7.2f} MiB  {x['stage']:13} {x['item']}" for x in e[:20]]
    if a.clean and not a.dry_run:
        for d in ("cache", "tmp", "jobs"):
            shutil.rmtree(p.state / d, ignore_errors=True)
        r.text.append("Cleared. Effects, revisions, notes, baked/ and art/ were not touched.")
    elif a.clean:
        r.text.append("Would clear all of these. Effects, revisions, notes, baked/ and art/ stay.")
    return r


# --- entry ----------------------------------------------------------------------------------------------------------
@command("modules", "list the Flame modules installed here")
def modules_cmd(a):
    from . import modules
    rows = modules.load()
    return Result("modules", data={"modules": rows}, text=[f"{m['name']} {m.get('version', '')}: {m['about']}" + (f"  (broken: {m['problem']})" if m.get("problem") else "") if m["installed"] else f"{m['name']}: not installed ({m['about']})" for m in rows])


def parser() -> argparse.ArgumentParser:
    from . import modules
    modules.load()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", help="project folder (default: search upward from here)")
    common.add_argument("--json", action="store_true", help="machine-readable result on stdout")
    common.add_argument("--dry-run", action="store_true", help="show what would change")
    p = argparse.ArgumentParser(prog="flame", description="Direct, build, review and ship original Roblox VFX and motion.")
    p.add_argument("--version", action="version", version=f"flame {__version__}")
    sub = p.add_subparsers(dest="command", required=True, metavar="command")
    groups: dict = {}
    for name, (fn, help, args) in COMMANDS.items():
        where = sub
        if " " in name:
            g, name2 = name.split(" ")
            if g not in groups:
                groups[g] = sub.add_parser(g, help=f"{g} commands").add_subparsers(dest="sub", required=True, metavar="action")
            where, name = groups[g], name2
        s = where.add_parser(name, help=help, description=help[0].upper() + help[1:] + ".", parents=[common])
        for names, kw in args:
            s.add_argument(*names, **kw)
        s.set_defaults(fn=fn)
    return p


from . import cli_eyes  # noqa: E402,F401  (its commands register themselves; it needs everything above)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    a = parser().parse_args(argv)
    t = time.time()
    try:
        r = a.fn(a)
    except FlameError as e:
        r = Result(a.command, e.status, getattr(a, "effect", None), diagnostics=e.diagnostics, text=[str(e)])
    except KeyboardInterrupt:
        r = Result(a.command, "failed", getattr(a, "effect", None), diagnostics=[Diagnostic("error", "cancelled", "Stopped. Finished stages are kept; run the same command to resume.")])
    except OSError as e:
        r = Result(a.command, "failed", getattr(a, "effect", None), diagnostics=[Diagnostic("error", "disk", f"{e.strerror or e}", str(e.filename or ""), "Free some space or check permissions, then run it again. The last good build is untouched.")])
    except Exception as e:  # a bug in Flame; say so plainly instead of printing a wall of text
        if os.environ.get("FLAME_DEBUG"):
            raise
        r = Result(a.command, "failed", getattr(a, "effect", None), diagnostics=[Diagnostic("error", "internal", f"Something in Flame itself went wrong: {type(e).__name__}: {str(e)[:300]}", fix="Your files are as they were. Set FLAME_DEBUG=1 and run it again for the full trace.")])
    r.elapsed = time.time() - t
    if a.json:
        print(json.dumps(r.envelope(), ensure_ascii=False, indent=2))
    else:
        for line in r.text:
            print(line)
        for d in r.diagnostics:
            print(d, file=sys.stderr if d.severity == "error" else sys.stdout)
        if r.status != "ok":
            print(f"status: {r.status}")
        if r.next_action:
            print(f"next: {r.next_action}")
    return 0 if r.ok else 3 if r.status in ("needs_studio", "needs_approval") else 2 if r.status == "unsupported" else 1
