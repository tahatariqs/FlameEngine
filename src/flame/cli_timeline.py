"""Commands every effect file shares, whichever module wrote it: check, build, install, history. They belong to the shared timeline, so
Flame FX and Flame Motion both load them, and either works with only this and itself installed."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import build, modules, revisions
from .cli import arg, command, rel
from .core import Diagnostic, FlameError, Result, write_json
from .project import TIERS, Project, layer_span, validate

EFFECT = arg("effect", help="effect ID")
JSON_VAL = "JSON value, for example 24, [1,2,3] or \"#FFB453\""


def project(a) -> Project:
    return Project.find(Path(a.project or "."))


def tiers(a) -> tuple[str, ...]:
    q = getattr(a, "quality", None) or "all"
    if q == "all":
        return TIERS
    out = tuple(x.strip() for x in q.split(","))
    if bad := [x for x in out if x not in TIERS]:
        raise FlameError(f"'{bad[0]}' is not a quality tier.", "unknown-tier", fix="Use all, " + ", ".join(TIERS))
    return out


# --- the file and its builds -----------------------------------------------------------------------------------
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
    b = build.builder(p, quiet=a.json)
    # Every tier is always compiled together, so a build folder and its revision are never partial.
    return build.run(p, eid, TIERS, b, getattr(a, "owner", None), getattr(a, "reason", "") or "", **kw)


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
    r.text += [f"  {t:9} particles {x['burstParticles']:4} burst / {x['peakParticlesEstimate']:4} peak   parts {x['parts']:3}  beams {x['beams']:3}{'  swarm ' + str(x['swarmFlecks']) if x.get('swarmFlecks') else ''}  textures {x['textures']} ({x['textureBytesEstimate'] / 2**20:.2f} MiB est.)" for t, x in b["manifest"]["budgets"].items() if t in tiers(a)]
    r.next_action = f"flame preview {a.effect} --offline" if modules.has("flame.assets") else f"flame install {a.effect} --into <your game folder>"
    return r


# --- delivery --------------------------------------------------------------------------------------------------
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


# --- editing and history ---------------------------------------------------------------------------------------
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
    return Result("set", effect=a.effect, data=r, text=[f"  {c['path']}: {json.dumps(c.get('from'))[:90]} -> {json.dumps(c.get('to'))[:90]}" for c in r["changes"]] + (["  effects/" + a.effect + "/scene.py makes this effect: the next `flame make` writes it anew without these changes. To keep one, put it into the script: s.change(\"" + next((c["path"].split(".")[1] for c in r["changes"] if c["path"].startswith("layers.")), "name") + "\", ...)"] if (p.root / "effects" / a.effect / "scene.py").exists() else []) if r["changes"] else ["No change."])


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


@command("schema", "print or write the JSON Schema for effect files", arg("--out"))
def schema_cmd(a):
    from .schema import published_schema
    if a.out:
        write_json(Path(a.out), published_schema())
        return Result("schema", outputs=[a.out], text=[f"Wrote {a.out}"])
    return Result("schema", data={"schema": published_schema()}, text=[json.dumps(published_schema(), indent=2)])


# --- people in films ---------------------------------------------------------------------------------------------
@command("wear", "dress the people in your films in real Roblox clothes, hair, hats or faces: model files, or classic face, shirt and pants pictures", arg("file", nargs="?", help="a .fbx, .blend, .glb or .obj file with something to wear, or with --as a picture; without one: what there is"),
         arg("--as", dest="kind", choices=("face", "shirt", "pants", "tshirt"), help="the file is a picture: a classic face, or a shirt or pants in Roblox's template (585x559)"), arg("--mood", help="with --as face and --for: only for this mood, for example shout"),
         arg("--name", help="what to call it"), arg("--picture", help="its colour picture, if the file does not name it"), arg("--only", help="only the parts whose name holds this word, for example hair"),
         arg("--on", help="the joint it hangs on, for example Neck or RightWrist, for a thing without bones"), arg("--for", dest="outfit", help="give it to a finished outfit, for example swordsman"),
         arg("--instead", help="with --for: the drawn pieces it replaces, for example hair or Hip,Knee"), arg("--color", help="with --for: another colour for it, #RRGGBB, or $color, $accent, $hair of the outfit"))
def wear(a):
    from . import worn
    text = []
    if (a.file or a.outfit) and a.dry_run:
        return Result("wear", data={"dryRun": True}, text=([f"Would read {a.file} with Blender and keep what can be worn in {worn.folder()}."] if a.file else []) + ([f"Would give it to the outfit {a.outfit}."] if a.outfit else []))
    if a.outfit:
        from .outfits import OUTFITS
        if a.outfit not in OUTFITS:
            raise FlameError(f"There is no outfit called '{a.outfit}'.", "unknown-outfit", fix="There is: " + ", ".join(OUTFITS))
    if a.kind:
        from . import classic
        n = classic.keep(Path(a.file), a.kind, a.name) if a.file else a.name
        if classic.theirs(a.kind, n) is None:
            raise FlameError(f"There is no {a.kind} picture called '{n}'.", "no-picture", fix="Give its file: flame wear picture.png --as " + a.kind)
        if a.outfit:
            worn.give_picture(a.outfit, a.kind, n, a.mood if a.kind == "face" else None)
        return Result("wear", data={"picture": n, "as": a.kind}, text=[f"Kept: {n}. In a scene: s.look_of({a.kind}=\"{n}\"), s.victim(..., {a.kind}=\"{n}\")."] + ([f"outfit=\"{a.outfit}\" has it in every film this computer draws."] if a.outfit else []) + ["It is only for pictures and films. Whose work it is decides what else you may do with it."], next_action="flame look <id>")
    names = worn.bring(Path(a.file), a.name, Path(a.picture) if a.picture else None, a.only, a.on) if a.file else []
    if names == ["_body"]:
        return Result("wear", data={"body": True}, text=["Clothes are stretched onto this body from now on."], next_action="flame wear <clothes file>")
    if a.outfit:
        for n in names or ([a.name] if a.name in worn.names() else []):
            worn.give(a.outfit, n, [x.strip() for x in (a.instead or "").split(",") if x.strip()], a.color)
            text.append(f"outfit=\"{a.outfit}\" wears {n} in every film this computer draws.")
    if names:
        text = [f"Kept: {n}. In a scene: wears=[dict(worn=\"{n}\")], with color=\"#8E1B22\" for another colour." for n in names] + text + ["It is only for pictures and films. Nothing of the file goes into an effect or a game, where players wear their own avatar. Whose work it is decides what else you may do with it."]
        return Result("wear", data={"worn": names}, text=text, next_action="flame look <id>")
    mine = worn.names()
    return Result("wear", data={"worn": mine, "outfits": worn.wardrobe(), "body": worn.skin() is not None}, text=text + ["You have: " + (", ".join(mine) or "nothing yet"), *[f"  {o}: " + ", ".join(x["worn"] if "worn" in x else "face " + x["face"] if x.get("face") else "its own pictures" for x in w) for o, w in worn.wardrobe().items()],
        "Clothes are stretched from their own cage onto the body's. " + ("The body is known." if worn.skin() is not None else "First give it a body with cages: BlockyCharacter.fbx."), "Free sample characters with clothes, hair and shoes, made by Roblox: https://create.roblox.com/docs/avatar/resources"], next_action="flame wear <file>")
