"""Validate, make art, compile every tier and commit one atomic build plus an immutable revision."""
from __future__ import annotations

import base64
import json
import shutil
import time
import uuid
from pathlib import Path

from . import RUNTIME_VERSION, __version__, luau, modules
from .cache import Cache
from .compile import budget, compile_key, compile_tier
from .core import Diagnostic, FlameError, digest, file_digest, lock, read_json, replace_tree, write_json, write_text
from .project import TIERS, Effect, Project, validate

BANDS = 4  # lengthwise strips of a sheet drawn with beams; the runtime uses the same number
ART_PX = 128  # local, never-uploaded copies used only by the Studio harness


class NoArt:
    """Stands in for Flame FX's art builder when FX is not installed. Effects without pictures or meshes need nothing more than its cache."""

    def __init__(self, project: Project):
        self.cache, self.used = Cache(project.state / "cache"), []

    def build(self, a: dict, seed: int, tier: str) -> dict:
        raise FlameError(f"'{a['id']}' is art, and making art needs Flame FX.", "needs-module", f"assets.{a['id']}", "Install Flame FX, or take the art out.", status="unsupported")

    def keep(self) -> list:
        return []


def builder(project: Project, quiet: bool = False):
    """Makes the art of an effect: Flame FX's builder when it is here."""
    if modules.has("flame.assets"):
        from .assets import Builder
        return Builder(project, quiet=quiet)
    return NoArt(project)


def build_assets(project: Project, eff: Effect, tiers, builder) -> dict[str, dict[str, dict]]:
    """{tier: {asset: result}}. Tiers that share a resolution share the same cached file."""
    used = {l.get("asset") for l in eff.data["layers"]} | {o.get("asset") for q in eff.data.get("quality", {}).values() for o in q.values()}
    used |= {p.get(k) for p in eff.data.get("preview", {}).get("props", []) for k in ("asset", "skin")}
    for l in [*eff.data["layers"], *(o for q in eff.data.get("quality", {}).values() for o in q.values())]:
        used |= {l.get("skin"), l.get("seamSkin"), l.get("accent"), l.get("finSkin"), l.get("bellySkin"), l.get("mouthSkin"), l["flow"] if isinstance(l.get("flow"), str) else None, *(v if isinstance(v := l.get("variants"), list) else []), *l.get("wear", [])}
    torn = {l["asset"] for l in eff.data["layers"] if l["kind"] == "ribbon" and "asset" in l}
    banded = {l[k] for l in eff.data["layers"] if l["kind"] in ("surface", "volume") for k in ("asset", "accent") if k in l}
    out: dict = {}
    builder.effect = eff
    for t in tiers:
        out[t] = {a["id"]: builder.build(a, eff.data["seed"], t) for a in eff.data.get("assets", []) if a["id"] in used}
        for aid in torn:
            r = out[t].get(aid)
            if r and r["status"] == "ready" and r["kind"] == "texture":
                for half, box in (("a", 0), ("b", 1)):
                    out[t][f"{aid}-{half}"] = _strip(builder, r, f"{aid}-{half}", box, 2)
        for aid in banded:
            r = out[t].get(aid)
            if r and r["status"] == "ready" and r["kind"] == "texture":
                for i in range(BANDS):
                    out[t][f"{aid}-v{i + 1}"] = _strip(builder, r, f"{aid}-v{i + 1}", i, BANDS)
    return out


def _strip(builder, r: dict, name: str, i: int, of: int) -> dict:
    """One lengthwise strip of a picture. A Beam always shows a whole image across its width, so each strip of a
    splitting ribbon or a wide sheet needs its own part to keep the original picture continuous."""
    from PIL import Image
    src = r["files"]["image"]
    design = digest("ribbon-half", file_digest(src), i) if of == 2 else digest("picture-band", file_digest(src), i, of)

    def make(d):
        im = Image.open(src).convert("RGBA")
        im.crop((0, i * im.height // of, im.width, (i + 1) * im.height // of)).save(d / "image.png")
        return {}
    path, _ = builder.cache.get(design, "texture", name, make)
    return {**r, "id": name, "files": {"image": path / "image.png"}, "standIn": ""}


def load_owner_map(project: Project, owner: str | None) -> dict:
    """Studio asset IDs live per owner, apart from the art. Another owner's mapping is never used silently."""
    if not owner:
        return {}
    p = project.root / "owners" / (owner.replace(":", "-") + ".json")
    return read_json(p).get("assets", {}) if p.exists() else {}


def asset_module(eff: Effect, art: dict[str, dict], mapping: dict) -> tuple[dict, list[dict]]:
    """What the runtime needs per asset: an image ID when one is mapped, otherwise a declared stand-in."""
    table, report = {}, []
    by_asset: dict[str, dict] = {}
    for t, assets in art.items():
        for aid, r in assets.items():
            by_asset.setdefault(aid, {})[t] = r
    for aid, tiers in by_asset.items():
        first = next(iter(tiers.values()))
        if first["kind"] == "model":  # stands in the preview only: the game has its own
            continue
        row: dict = {"kind": first["kind"], "standIn": first["standIn"] or None, "images": {}}
        for t, r in tiers.items():
            state = {"asset": aid, "tier": t, "kind": r["kind"], "evidence": r["evidence"], "status": r["status"]}
            if r["status"] == "ready" and r["kind"] in ("texture", "flipbook"):
                h = file_digest(r["files"]["image"])
                m = mapping.get(h)
                state |= {"hash": h[:16], "resolution": r["info"]["resolution"], "file": str(r["files"]["image"])}
                if m and m.get("state") == "usable":
                    row["images"][t] = m["image"]
                    state["roblox"] = m["image"]
                else:
                    state["roblox"] = "awaiting import" if not m else m.get("state", "awaiting import")
                if r["info"].get("static"):
                    row.setdefault("still", {})[t] = True
                if r["kind"] == "flipbook":
                    p = r["info"]["playback"]
                    row["flipbook"] = {"layout": p["layout"], "mode": p["mode"], "startRandom": p["startRandom"], "frames": p["frames"], "lifetime": p["lifetimeSeconds"]}
            elif r["status"] == "ready" and r["kind"] == "liquid":
                state |= {"hash": file_digest(r["files"]["liquid"])[:16], "file": str(r["files"]["liquid"]), "roblox": "a run of baked meshes, one per moment, once imported; painted splashes until then"}
            elif r["status"] == "ready" and r["kind"] == "flow":
                state |= {"hash": file_digest(r["files"]["flow"])[:16], "file": str(r["files"]["flow"]), "roblox": "carried inside the effect, nothing to import"}
            elif r["status"] == "ready":
                state |= {"hash": file_digest(r["files"]["glb"])[:16], "file": str(r["files"]["glb"]), "roblox": "built from packaged vertices when EditableMesh allows, else imported template, else primitive"}
                row["mesh"] = True
                if r["kind"] == "mesh":
                    row["sockets"], row["times"], row["look"] = r["info"].get("sockets"), r["info"].get("times"), r["info"].get("look")
            else:
                state |= {"reason": r.get("reason"), "fix": r.get("fix"), "roblox": "stand-in"}
            report.append(state)
        table[aid] = {k: v for k, v in row.items() if v not in (None, {})}
    return table, report


def native_meshes(plan: dict, art: dict[str, dict], cache) -> dict[str, dict]:
    """Extra meshes that carry a renderer look into the game: strips along glowing edges, and simulated water as a run of meshes."""
    ready = {a: r for a, r in art.items() if r["status"] == "ready"}
    if not ready:
        return {}
    from . import native
    from .glb import write_glb
    out = {}
    used = {a for l in plan["layers"] if "edgeGlow" in l.get("tracks", {}) for a in [l.get("asset"), *(l.get("variants") or [])] if a in ready and ready[a]["kind"] in ("mesh", "fracture")}
    data = {a: read_json(ready[a]["files"].get("mesh") or ready[a]["files"]["fracture"], 128 << 20) for a in used}
    for a, width in native.edge_widths(plan, data).items():
        def make(d, a=a, width=width):
            parts = native.edge_mesh(data[a], width)
            write_json(d / "mesh.json", {"parts": parts})
            if parts:
                write_glb(parts, d / "mesh.glb")
            return {"triangles": sum(len(p["triangles"]) for p in parts.values())}
        path, info = cache.get(digest("edge-strips", native.SOURCE, file_digest(ready[a]["files"].get("mesh") or ready[a]["files"]["fracture"]), round(width, 4)), "edge-strips", a, make)
        if info["triangles"]:
            out[a + "-edges"] = {"kind": "mesh", "status": "ready", "standIn": "", "evidence": f"glowing edges cut from '{a}'", "files": {"mesh": path / "mesh.json", "glb": path / "mesh.glb"}, "info": {**info, "of": a}}
    for a, r in ready.items():
        if r["kind"] == "liquid":
            look = native.water_look(plan, a)

            def make(d, r=r, look=look):
                w = native.water_meshes(r["files"]["liquid"], **look)
                write_json(d / "mesh.json", w)
                write_glb(w["parts"], d / "mesh.glb")
                write_json(d / "light.json", native.lighter(w))  # fewer moments, fewer triangles: what the game builds by itself while nobody has imported the real one
                return {"times": w["times"], "look": w.get("look"), "triangles": sum(len(p["triangles"]) for p in w["parts"].values())}
            path, info = cache.get(digest("water-meshes", native.SOURCE, file_digest(r["files"]["liquid"]), look), "water-meshes", a, make)
            out[a + "-frames"] = {"kind": "mesh", "status": "ready", "standIn": "", "evidence": f"'{a}' as a run of meshes", "files": {"mesh": path / "mesh.json", "glb": path / "mesh.glb", "light": path / "light.json"}, "info": {**info, "of": a}}
    return out


def mesh_payload(r: dict) -> dict:
    data = read_json(r["files"].get("light") or r["files"].get("mesh") or r["files"]["fracture"], 128 << 20)
    parts = data["parts"] if "parts" in data else {p["id"]: p for p in data["pieces"]}
    out = {}
    for name, p in parts.items():
        out[name] = {"v": [round(x, 3) for v in p["vertices"] for x in v], "c": [round(x, 3) for c in p["corners"] for x in c],
                     "t": [i + 1 for t in p["triangles"] for pair in t for i in pair], "s": p["slots"] if any(p["slots"]) else None,
                     "size": [round(x, 4) for x in p["size"]], "center": [round((a + b) / 2, 4) for a, b in zip(p["min"], p["max"])], "color": p.get("color"),
                     "k": [round(x, 2) for c in p["colors"] for x in c] if p.get("colors") else None}
    return out


def art_payload(path: Path, flipbook: bool) -> dict:
    """Raw RGBA for EditableImage. Studio-only: it lets custom art show before any upload."""
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    n = min(im.width, 256 if flipbook else ART_PX)
    from .atlas import _resize_premultiplied
    a = np.asarray(_resize_premultiplied(im, n) if n != im.width else im)
    return {"width": n, "height": n, "rgba": base64.b64encode(a.tobytes()).decode()}


def run(project: Project, eid: str, tiers=TIERS, maker=None, owner: str | None = None, reason: str = "") -> dict:
    t0 = time.time()
    eff = project.load(eid)
    maker = maker or builder(project)
    warnings = [d for d in validate(eff, project) if d.severity != "error"]
    art = build_assets(project, eff, tiers, maker)
    mapping = load_owner_map(project, owner)
    out = project.root / "build" / eid
    stage = project.state / "tmp" / f"build-{uuid.uuid4().hex[:8]}"
    pkg = stage / "effect"
    pkg.mkdir(parents=True)
    head = f"Generated by Flame {__version__} from effects/{eid}/effect.json. Edit the source, not this file."
    try:
        plans, budgets, keys = {}, {}, {}
        for t in tiers:
            key = compile_key(eff, t, project, art[t])
            keys[t] = key

            def make(d, t=t):
                p = compile_tier(eff, t, project, art[t])
                write_text(d / "plan.json", json.dumps(p, separators=(",", ":")))
                for name, text in luau.split_module(_slim(p), t, head).items():
                    write_text(d / "scripts" / f"{name}.luau", text)
                return {"budget": budget(p, art[t])}
            path, info = maker.cache.get(key, "compile", f"{eid}/{t}", make)
            plans[t] = read_json(path / "plan.json", 64 << 20)
            budgets[t] = info["budget"]
            for script in (path / "scripts").iterdir():
                shutil.copyfile(script, pkg / script.name)
        for c in {l["clip"]["id"]: l["clip"] for p in plans.values() for l in p["layers"] if l["kind"] == "pose" and "" in l["clip"]["joints"]}.values():
            write_text(pkg / f"Clip_{c['id']}.luau", luau.compact_module(c, head))
        extra = native_meshes(plans["high" if "high" in tiers else tiers[0]], art["high" if "high" in tiers else tiers[0]], maker.cache)
        for t in tiers:
            art[t] = {**art[t], **extra}
        table, report = asset_module(eff, art, mapping)
        write_text(pkg / "Assets.luau", luau.module(table, head + "\nImage IDs come from owners/<owner>.json. Entries without one use their stand-in."))
        top = art[tiers[0] if "high" not in tiers else "high"]
        for aid, r in top.items():
            if r["status"] == "ready" and r["kind"] in ("mesh", "fracture"):
                for name, text in luau.data_modules(mesh_payload(r), f"Mesh_{aid}", head).items():
                    write_text(pkg / f"{name}.luau", text)
            if r["status"] == "ready" and r["kind"] in ("texture", "flipbook"):
                for name, text in luau.data_modules(art_payload(r["files"]["image"], r["kind"] == "flipbook"), aid, "Studio preview copy. Never ship this folder.").items():
                    write_text(stage / "localart" / f"{name}.luau", text)
        rev_inputs = digest({k: v for k, v in eff.data.items()}, {t: keys[t] for t in tiers})
        write_text(pkg / "init.luau", _init_source(eff, tiers, head, rev_inputs[:12]))
        for t, assets in art.items():
            for aid, r in assets.items():
                for role, f in r["files"].items():
                    if f.suffix == ".png":
                        dst = stage / "art" / (f"{aid}@{r['info'].get('resolution', '')}-{role}.png" if "resolution" in r["info"] else f"{aid}-{role}.png")
                        if not dst.exists():
                            dst.parent.mkdir(exist_ok=True)
                            shutil.copyfile(f, dst)
                    elif role == "glb" and not (stage / "art" / f"{aid}.glb").exists():
                        (stage / "art").mkdir(exist_ok=True)
                        shutil.copyfile(f, stage / "art" / f"{aid}.glb")
        tool_versions = sorted({r["info"]["blender"] for a in art.values() for r in a.values() if "blender" in r["info"]})
        manifest = {"schemaVersion": 1, "effect": eid, "flame": __version__, "runtime": RUNTIME_VERSION, "seed": eff.data["seed"], "inputs": rev_inputs, "tiers": list(tiers), "compileKeys": keys,
                    "budgets": budgets, "assets": report, "markers": plans[tiers[0]]["markers"], "blender": tool_versions, "owner": owner,
                    "pending": sorted({r["asset"] for r in report if r["status"] == "pending"})}
        write_json(stage / "manifest.json", manifest)
        for t, p in plans.items():
            write_text(stage / "plans" / f"{t}.json", json.dumps(p, separators=(",", ":")))
        with lock(project.state / "locks" / f"{eid}.lock"):
            replace_tree(stage, out)
            from .revisions import commit
            rev, new = commit(project, eff, manifest, reason)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    for r in manifest["pending"]:
        why = next(x for x in report if x["asset"] == r)
        warnings.append(Diagnostic("warning", "asset-pending", f"'{r}' was not made: {why['reason']} The package uses its stand-in.", f"assets.{r}", why.get("fix") or ""))
    return {"effect": eff, "plans": plans, "art": art, "manifest": manifest, "out": out, "revision": rev, "newRevision": new, "warnings": warnings,
            "stages": maker.cache.log, "seconds": round(time.time() - t0, 2), "builder": maker}


def _slim(plan: dict) -> dict:
    """The plan as a script holds it: a long clip gets a script of its own, or every quality tier would carry all of it."""
    return {**plan, "layers": [{**l, "clip": l["clip"]["id"]} if l["kind"] == "pose" and "" in l["clip"]["joints"] else l for l in plan["layers"]]}


def _init_source(eff: Effect, tiers, head: str, stamp: str) -> str:
    rows = "".join(f"\t\t{t} = script.{t},\n" for t in tiers)
    kinds = sorted({l["kind"] for l in eff.data["layers"]})
    return (f"--!strict\n-- {head}\nreturn {{\n\tid = {luau.string(eff.id)},\n\tstamp = {luau.string(stamp)},\n\truntime = {luau.string(RUNTIME_VERSION)},\n"
            f"\tkinds = {luau.value(kinds)},\n\ttiers = {{\n{rows}\t}},\n\tassets = script.Assets,\n\tfolder = script,\n}}\n")


def load_build(project: Project, eid: str) -> tuple[dict, dict[str, dict]]:
    out = project.root / "build" / eid
    if not (out / "manifest.json").exists():
        raise FlameError(f"'{eid}' has not been built.", "not-built", fix=f"Run: flame build {eid}")
    m = read_json(out / "manifest.json")
    return m, {t: read_json(out / "plans" / f"{t}.json", 64 << 20) for t in m["tiers"]}
