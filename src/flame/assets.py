"""Asset recipes: which backend makes each one, how it is cached, and what stands in when it cannot be made."""
from __future__ import annotations

import difflib
import json
import math
import shutil
from pathlib import Path

from PIL import Image

from . import atlas, blaze, darkmatter, flow3d, fluid, forms, game, gas3d, paint, textures, tools
from .cache import Cache
from .core import Diagnostic, FlameError, digest, file_digest, inside, replace_tree, write_json, write_text
from .glb import write_glb

TEXTURE_VERSION = 3  # bump when a CPU generator's output changes
ATLAS_VERSION = 2
FORMS_VERSION = 1  # bump when a plain-Python solid's output changes

# name: (kind, backend, parameters {name: (default, low, high)}, asset-free stand-in)
_SMOKE = {"gridResolution": (72, 16, 256), "frames": (46, 8, 240), "vorticity": (0.6, 0, 4), "launch": (4.2, 0, 20), "heat": (1.8, 0, 10),
          "density": (1.6, 0.1, 10), "dissolveFrames": (52, 2, 400), "burstFrames": (7, 2, 100), "noise": (0.8, 0, 4)}
_SMOKE_RENDER = {"samples": (32, 4, 512), "volumeDensity": (9.0, 0.5, 60), "keyLight": (900, 0, 10000), "rimLight": (420, 0, 10000), "fill": (0.45, 0, 5)}
_SHEET = {"grid": (4, 2, 8), "insetPx": (8, 1, 64), "lifetimeSeconds": (0.8, 0.05, 20)}
RECIPES: dict[str, tuple[str, str, dict, str]] = {
    **{k: ("texture", "cpu", v[1], v[3]) for k, v in textures.RECIPES.items()},
    "plasma-shader": ("texture", "blender", {"scale": (4.0, 0.5, 16), "detail": (4.0, 0, 12), "distortion": (0.6, 0, 6), "sharpness": (9.0, 1, 60)}, ""),
    "calibration-sheet": ("flipbook", "synthetic", dict(_SHEET), textures.SMOKE),
    "synthetic-puff": ("flipbook", "synthetic", dict(_SHEET), textures.SMOKE),
    "smoke-burst": ("flipbook", "blender", {**_SMOKE, **_SMOKE_RENDER, **_SHEET, "grade": ("none", ["none", *atlas.GRADES])}, textures.SMOKE),
    "sword": ("mesh", "blender", {"length": (4.2, 0.5, 60), "width": (0.62, 0.05, 12), "thickness": (0.2, 0.02, 4), "curvature": (0.0, -0.4, 0.4),
                                  "taper": (0.38, 0, 0.9), "fuller": (0.45, 0, 0.8), "guardWidth": (1.9, 0.2, 30), "guardSweep": (0.22, -2, 2),
                                  "gripLength": (1.0, 0.2, 10)}, "Block"),
    "rock": ("mesh", "blender", {"cuts": (9, 0, 24)}, "Block"),
    "crystal": ("mesh", "blender", {"height": (2.4, 0.1, 40), "radius": (0.5, 0.05, 12), "sides": (6, 3, 14)}, "Wedge"),
    "axis-test": ("mesh", "blender", {}, "Block"),
    "sculta-shard": ("mesh", "sculta", {"height": (2.2, 0.1, 40), "radius": (0.5, 0.05, 12), "sides": (6, 3, 14)}, "Wedge"),
    "sculta-link": ("mesh", "sculta", {"length": (1.2, 0.2, 10), "width": (0.75, 0.1, 8), "rod": (0.13, 0.02, 2)}, "Block"),
    "cut-solid": ("fracture", "blender", {"solid": ("disk", ["disk", "slab", "crystal"]), "radius": (4, 0.2, 60), "thickness": (1.4, 0.05, 40),
                                          "height": (4, 0.2, 60), "normalX": (0.5, -1, 1), "normalY": (0.86, -1, 1), "normalZ": (-0.12, -1, 1),
                                          "upperCells": (9, 1, 24), "lowerCells": (1, 1, 24)}, "Block"),
    **{k: ("mesh", "cpu", v[1], v[2]) for k, v in forms.RECIPES.items()},
    "split-solid": ("fracture", "cpu", forms.SOLIDS, "Block"),
    "broken-mesh": ("fracture", "cpu", {"of": ("", None), "cells": (18, 2, 60), "clean": (0, 0, 1)}, "Block"),
    "body-splash": ("liquid", "blender", {"layer": ("", None), "x": (0.0, -5000, 5000), "z": (0.0, -5000, 5000), "fromSeconds": (0.0, 0, 60), "seconds": (2.0, 0.2, 10), "width": (60.0, 2, 400), "breadth": (44.0, 2, 400), "height": (40.0, 2, 400),
                              "depth": (11.0, 1, 100), "resolution": (112, 24, 256), "meshScale": (2, 1, 3), "gravity": (80.0, 1, 600), "drag": (0.06, 0, 10), "thickness": (0.5, 0.05, 2), "cell": (0.5, 0.05, 10), "droplets": (40, 0, 400),
                              "dropRadius": (3.0, 0.1, 100), "dropSpeed": (90.0, 1, 1000), "slant": (0.0, -80, 80)}, ""),
    "liquid-flow": ("liquid", "cpu", {"kind": ("burst", list(flow3d.KINDS)), "seconds": (0.0, 0, 12), "loose": (0.0, 0, 10), "detail": (64, 24, 128), "power": (1.0, 0.3, 3), "lean": (0.0, -3, 3), "thick": (0.0, 0, 1), "spray": (1.0, 0, 4), "high": (0.0, 0, 1.6), "aim": (0.0, -1, 2),
                              "floor": (1, 0, 1), "variant": (0, 0, 99), "personX": (0.0, -2, 2), "personZ": (0.0, -2, 2), "personRadius": (0.0, 0, 1), "personHeight": (0.0, 0, 2), "tint": ("", None)}, ""),
    "blood": ("liquid", "cpu", {"wounds": ("", None), "seconds": (3.0, 0.2, 10), "wide": (18.0, 4, 60), "amount": (1.0, 0.1, 3)}, ""),
    "dark-matter": ("liquid", "cpu", {"shape": ("dragon", list(darkmatter.SHAPES)), "lines": ("", None), "detail": (96, 32, 160), "variant": (1, 0, 99), "lift": (1.0, 0, 1.6), "skirt": (0.40, 0, 0.6), "tint": ("", None)}, ""),
    "shader-paint": ("texture", "paint", {}, ""),
    "shader-flipbook": ("flipbook", "paint", {**_SHEET, "loop": (0, 0, 1)}, ""),
    "fluid-flipbook": ("flipbook", "fluid", {**_SHEET, "kind": ("burst", list(fluid.KINDS)), "look": ("auto", ["auto", "fire", "flame", "smoke", "ink", "liquid", "glow"]), "steps": (0, 0, 12), "wild": (1.0, 0, 4), "power": (1.0, 0.2, 3)}, ""),
    "cloud-pieces": ("texture", "cpu", {"thick": (0.7, 0, 1), "torn": (0.2, 0, 1), "haze": (0, 0, 1)}, textures.SMOKE),
    "smoke-flow": ("flow", "cpu", {"kind": ("burst", list(gas3d.FLOWS)), "seconds": (0.0, 0, 12), "count": (120, 8, 400), "power": (1.0, 0.2, 3), "variant": (0, 0, 99)}, ""),
    "supplied-image": ("texture", "supplied", {}, ""),
    "real-model": ("model", "supplied", {"pose": (-1.0, -1, 3600)}, "Block"),  # a .glb with its pictures, for the preview only
    "real-fire": ("flipbook", "cpu", {**_SHEET, "insetPx": (2, 1, 64), "kind": ("fireball", [*blaze.KINDS, *blaze.BIG]), "part": (0, 0, 3)}, "Real fire, gun flashes, smoke and dirt, simulated in three dimensions. Most of it comes ready with Flame"),
    "supplied-mesh": ("mesh", "supplied", {"scale": (1.0, 0.001, 1000)}, "Block"),
}
COMMON_PARAMS = {"timeoutSeconds": (600, 5, 7200)}


def asset_kind(a: dict, project=None) -> str:
    return RECIPES[a["recipe"]][0]


def params_of(a: dict) -> dict:
    spec = {**RECIPES[a["recipe"]][2], **COMMON_PARAMS}
    return {k: v[0] for k, v in spec.items()} | {k: v for k, v in a.get("params", {}).items() if k != "seed"}


def validate_asset(a: dict, where: str, project) -> list[Diagnostic]:
    out = []
    err = lambda code, msg, f, fix="": out.append(Diagnostic("error", code, msg, f"{where}.{f}", fix))
    r = a.get("recipe")
    if r not in RECIPES:
        near = difflib.get_close_matches(str(r), list(RECIPES), 1)
        err("unknown-recipe", f"There is no asset recipe '{r}'.", "recipe", f"Did you mean '{near[0]}'?" if near else "Run: flame recipes")
        return out
    kind, backend, spec, _ = RECIPES[r]
    spec = {**spec, **COMMON_PARAMS, "seed": (0, 0, 2**31 - 1)}  # an asset seed lets several effects share one expensive bake
    for k, v in a.get("params", {}).items():
        if k not in spec:
            near = difflib.get_close_matches(k, list(spec), 1)
            err("unknown-field", f"'{r}' has no parameter '{k}'.", f"params.{k}", f"Did you mean '{near[0]}'?" if near else "It accepts: " + ", ".join(spec))
        elif spec[k][1] is None:
            if not isinstance(v, str):
                err("schema", "This parameter is the ID of a layer.", f"params.{k}")
        elif isinstance(spec[k][1], list):
            if v not in spec[k][1]:
                err("out-of-range", f"Choose one of {', '.join(spec[k][1])}.", f"params.{k}")
        elif isinstance(v, bool) or not isinstance(v, (int, float)):
            err("schema", "This parameter must be a number.", f"params.{k}")
        elif not spec[k][1] <= v <= spec[k][2]:
            err("out-of-range", f"{v} is outside {spec[k][1]} to {spec[k][2]}.", f"params.{k}")
    if out:
        return out
    for t, q in a.get("quality", {}).items():
        bad = set(q) - {"resolution", "static"} if isinstance(q, dict) else {"?"}
        if t not in ("low", "medium", "high", "emergency") or bad:
            err("unknown-field", "Asset quality takes low/medium/high/emergency with 'resolution' or 'static'.", f"quality.{t}")
    res = [a.get("resolution", default_resolution(a))] + [q["resolution"] for q in a.get("quality", {}).values() if "resolution" in q]
    for n in res:
        if kind not in ("mesh", "fracture", "liquid", "flow", "model") and (n & (n - 1) or not 16 <= n <= 2048):
            err("out-of-range", f"Texture size {n} should be a power of two from 16 to 2048.", "resolution")
    if kind == "flipbook" and not out:
        p = params_of(a)
        large = a["recipe"] == "real-fire" and p["kind"] in blaze.BIG
        if (p["grid"] != atlas.CARD) if large else p["grid"] not in atlas.LAYOUTS:
            err("atlas-grid", "The large fires are cut 3 by 3 and for cards only: give them grid=3." if large else "The grid must be 2, 4 or 8 to match a standard Roblox layout.", "params.grid")
        elif min(res) // p["grid"] - 2 * inset_for(a, min(res)) < 16:
            err("atlas-inset", "The smallest variant leaves under 16 px of picture per cell.", "params.insetPx")
    if backend == "paint":
        if not a.get("source"):
            err("missing-field", "A painting needs 'source': a shader file of the project, or one of Flame's own such as 'flame:torn-ring'.", "source", "Run: flame paint")
        else:
            out += paint.check(a, where, project)
    elif a.get("values") or a.get("palette") and backend != "fluid":
        err("unknown-field", "Only shader paintings take 'palette' and 'values'.", "palette" if a.get("palette") else "values")
    if backend == "supplied":
        if not a.get("source"):
            err("missing-field", "A supplied asset needs 'source'.", "source")
        else:
            try:
                p = inside(project.root, a["source"], f"{where}.source")
                if not p.is_file():
                    err("missing-file", f"'{a['source']}' is not in the project.", "source")
            except FlameError as e:
                out += e.diagnostics
        if not a.get("license") or not a.get("origin"):
            out.append(Diagnostic("warning", "provenance", "Record where this file came from and what permits its use.", where, "Fill in 'origin' and 'license'."))
    return out


def default_resolution(a: dict) -> int:
    return 1024 if RECIPES[a["recipe"]][0] == "flipbook" else 256


def resolution_for(a: dict, tier: str) -> int:
    return a.get("quality", {}).get(tier, {}).get("resolution", a.get("resolution", default_resolution(a)))


def inset_for(a: dict, res: int) -> int:
    """Padding is authored for the full sheet and scales down with smaller variants, never below 2 px."""
    return max(2, math.ceil(params_of(a)["insetPx"] * res / a.get("resolution", 1024)))


def _near(track, a, b):
    """The keys of a track that shape it between two moments: what happens before or after does not matter there."""
    if not isinstance(track, list) or not track or not isinstance(track[0], list):
        return track
    first = max([i for i, k in enumerate(track) if k[0] <= a], default=0)
    last = min([i for i, k in enumerate(track) if k[0] >= b], default=len(track) - 1)
    return track[first:last + 1]


class Builder:
    def __init__(self, project, cache: Cache | None = None, quiet: bool = False):
        self.project = project
        self.cache = cache or Cache(project.state / "cache")
        self.quiet = quiet
        self.used: list[tuple[str, str, Path]] = []
        self.effect = None  # the effect being built: a splash is thrown by one of its own creatures

    def _kept(self, design: str) -> Path:
        """Outputs committed with the project (`flame bake --keep`), so expensive bakes travel without the tool."""
        return self.project.root / "baked" / design[:24]

    def _get(self, stage, a, design, tool_version, make):
        kept = self._kept(design)
        key = digest(design, tool_version)
        extra = None
        if kept.is_dir():
            m = self.cache.valid(kept)
            if m:  # whatever version is installed here; delete the folder to bake it again
                extra, key = kept, m["key"]
        if tool_version is None and extra is None:
            raise FlameError(f"'{a['id']}' needs a tool that is not on this machine.", "missing-tool", status="unsupported")
        path, info = self.cache.get(key, stage, a["id"], make, extra)
        self.used.append((stage, design, path))
        return path, info

    def _progress(self, a, label):
        return None if self.quiet else (lambda w: tools.say(f"  {a['id']}: {label} {w[0]}/{w[1]}"))

    def _job(self, key: str) -> Path:
        return self.project.state / "jobs" / key[:16]

    # -- public ---------------------------------------------------------------------------------
    def build(self, a: dict, seed: int, tier: str) -> dict:
        """{status, kind, files:{role: path}, info, evidence}. A missing tool gives status 'pending' and keeps the recipe."""
        kind, backend, _, stand_in = RECIPES[a["recipe"]]
        seed = int(a.get("params", {}).get("seed", seed))
        base = {"id": a["id"], "kind": kind, "backend": backend, "standIn": stand_in, "recipe": a["recipe"]}
        try:
            r = getattr(self, f"_{kind}")(a, seed, tier)
        except FlameError as e:
            if e.status != "unsupported":
                raise
            tool = "blender" if backend == "blender" else backend
            return {**base, "status": "pending", "files": {}, "info": {}, "evidence": "not built",
                    "reason": str(e), "fix": tools.SPEC.get(tool, ("", "", "", ""))[3]}
        if kind == "flipbook" and a.get("quality", {}).get(tier, {}).get("static"):
            # One representative frame instead of an animated sheet: cheaper, and safe when flipbooks are dropped.
            r = {**r, "files": {"image": r["files"]["still"]}, "info": {**{k: v for k, v in r["info"].items() if k != "playback"}, "static": True, "resolution": Image.open(r["files"]["still"]).width}}
            return {**base, "status": "ready", **r, "kind": "texture"}
        return {**base, "status": "ready", **r}

    def _texture(self, a, seed, tier):
        res, recipe, p = resolution_for(a, tier), a["recipe"], params_of(a)
        p.pop("timeoutSeconds")
        if recipe == "supplied-image":
            src = inside(self.project.root, a["source"])
            design = digest("supplied-image", file_digest(src), res, TEXTURE_VERSION)

            def make(d):
                try:
                    with Image.open(src) as im:
                        if im.width * im.height > 64_000_000:
                            raise FlameError("The image is over 64 megapixels.", "file-too-large", a["source"])
                        im = im.convert("RGBA")
                except OSError as e:
                    raise FlameError(f"Cannot read '{a['source']}' as an image: {e}", "invalid-image", a["source"]) from None
                side = max(im.size)
                sq = Image.new("RGBA", (side, side), (255, 255, 255, 0))
                sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
                atlas._resize_premultiplied(sq, res).save(d / "image.png")
                return {"measure": textures.inspect(Image.open(d / "image.png")), "sourceHash": file_digest(src)}
            path, info = self._get("texture", a, design, "cpu", make)
            evidence = "supplied"
        elif recipe == "cloud-pieces":
            variant = int(a.get("params", {}).get("seed", 3))  # not the seed of the effect: every effect shares the same few sheets, so they are uploaded once
            design = digest("cloud-pieces", gas3d.VERSION, p, variant, res)
            path, info = self._get("texture", a, design, "cpu", lambda d: {} if gas3d.finished_sheet(variant, res, p["thick"], p["torn"], p["haze"], d / "image.png") else (gas3d.haze(variant, res) if p["haze"] else gas3d.puffs(variant, res, p["thick"], p["torn"])).save(d / "image.png") or {})
            evidence = "smoke simulated and marched through by Flame"
        elif recipe == "shader-paint":
            _, text = paint.source_of(a, self.project)
            tiles = paint.wraps(text)
            design = digest("shader-paint", text, paint.PRELUDE, a.get("palette"), a.get("values", {}), seed, res, paint.PAINT_VERSION, *([a["hollow"]] if a.get("hollow") else []), *([a["brush"], game.VERSION] if a.get("brush") else []))

            def make(d):
                im = paint.render(text, a.get("palette"), a.get("values", {}), seed, res, brush=a.get("brush"))
                if a.get("hollow"):
                    im = textures.hollow(im, a["hollow"], seed)
                m = textures.inspect(im, tiles)
                if textures.problems(m, tiles):  # light that runs off the picture would show a cut edge: fade it out there instead of refusing
                    im = textures.fade_border(im)
                    m = textures.inspect(im, tiles)
                if bad := textures.problems(m, tiles):
                    raise FlameError(f"'{a['id']}': " + " ".join(bad), "texture-quality", a["id"], "Multiply the result by disc(p) or edge(p), or write '// wraps: solid' for art that fills its whole square.")
                atlas.bleed(im).save(d / "image.png")
                textures.proof(im, f"{a['id']}  {a['source']}  {res}px").save(d / "proof.png")
                return {"measure": m, "tiles": tiles}
            path, info = self._get("shader-paint", a, design, "cpu", make)
            evidence = "painted with shader code"
        elif recipe == "plasma-shader":
            design = digest("shader-bake", p, seed, a["id"], res, tools.worker_digest("worker.py", "shaders.py"))

            def make(d):
                rep = tools.blender({"task": "shader-bake", "seed": seed, "params": p, "px": res}, d, self._job(design), 300)
                m = Image.open(d / "mask.png").convert("L")
                white = Image.new("RGBA", m.size, (255, 255, 255, 0))
                white.putalpha(m)
                white.save(d / "image.png")
                return {"measure": textures.inspect(white, "uv"), "blender": rep["blender"]}
            path, info = self._get("shader-bake", a, design, tools.version("blender"), make)
            evidence = "Blender shader bake"
        else:
            tiles = textures.RECIPES[recipe][2]
            design = digest("texture", recipe, p, seed, a["id"], res, TEXTURE_VERSION, *textures.REVISIONS.get(recipe, ()), *([a["hollow"]] if a.get("hollow") else []))

            def make(d):
                im = textures.render(recipe, res, p, seed, a["id"])
                if a.get("hollow"):
                    im = textures.hollow(im, a["hollow"], seed)
                m = textures.inspect(im, tiles)
                if bad := textures.problems(m, tiles):
                    raise FlameError(f"'{a['id']}': " + " ".join(bad), "texture-quality", a["id"], "Change the recipe parameters or the seed.")
                im.save(d / "image.png")
                textures.proof(im, f"{a['id']}  {recipe}  {res}px").save(d / "proof.png")
                return {"measure": m, "tiles": tiles}
            path, info = self._get("texture", a, design, "cpu", make)
            evidence = "procedural"
        return {"files": {"image": path / "image.png", **({"proof": path / "proof.png"} if (path / "proof.png").exists() else {})},
                "info": {**info, "resolution": res, "channels": "rgb = display colour, a = straight opacity"}, "evidence": evidence}

    def _frames(self, a, seed) -> tuple[Path, dict, str]:
        """Source frames for a flipbook. Simulation, frame render and packing are separate cache stages."""
        p, r = params_of(a), a["recipe"]
        count = p["grid"] ** 2
        if r == "shader-flipbook":
            _, text = paint.source_of(a, self.project)
            px = min(512, max(256, a.get("resolution", 1024) // p["grid"]))
            design = digest("shader-frames", text, paint.PRELUDE, a.get("palette"), a.get("values", {}), seed, count, p["loop"], paint.PAINT_VERSION, *([px] if px != 256 else []), *([a["hollow"]] if a.get("hollow") else []), *([a["brush"], game.VERSION] if a.get("brush") else []))

            def make(d):
                for i, f in enumerate(paint.frames(text, a.get("palette"), a.get("values", {}), seed, count, px, bool(p["loop"]), a.get("brush"))):
                    f = textures.hollow(f, a["hollow"], seed) if a.get("hollow") else f
                    f.save(d / f"frame_{i + 1:02d}.png")
                return {"sourceTimes": [i / count * p["lifetimeSeconds"] for i in range(count)]}
            path, info = self._get("frames", a, design, "cpu", make)
            return path, info, "painted with shader code"
        if r == "fluid-flipbook":
            own = {k: p[k] for k in ("kind", "look", "steps", "wild", "power")}
            design = digest("fluid-frames", own, a.get("palette"), seed, count, fluid.FLUID_VERSION, *([a["brush"], game.VERSION] if a.get("brush") else []))

            def make(d):
                pics = fluid.frames(p["kind"], a.get("palette") or paint.DEFAULT_RAMP, seed, count, 256 if count <= 16 else 160, None if p["look"] == "auto" else p["look"], int(p["steps"]), p["wild"], p["power"])
                for i, f in enumerate(pics):
                    game.finish(f, a.get("brush") or {}).save(d / f"frame_{i + 1:02d}.png")
                return {"sourceTimes": [i / count * p["lifetimeSeconds"] for i in range(count)], "solver": "flame fluid, two dimensions"}
            path, info = self._get("frames", a, design, "cpu", make)
            return path, info, "simulated"
        if r == "real-fire":
            large = p["kind"] in blaze.BIG  # 36 moments over four sheets
            sheet = blaze.MADE / f"{p['kind']}-{seed}-{int(p['part'])}.png" if large else None
            design = digest("real-fire", p["kind"], seed, blaze.VERSION, 4, *([int(p["part"]), file_digest(sheet) if sheet.exists() else ""] if large else []))  # a sheet that was painted anew is a new picture

            def make(d):
                if large:
                    im = blaze.big_sheet(p["kind"], seed, int(p["part"]))
                    c = im.width // 3
                    for i in range(9):
                        im.crop((i % 3 * c, i // 3 * c, i % 3 * c + c, i // 3 * c + c)).save(d / f"frame_{i + 1:02d}.png")
                    return {"sourceTimes": [i / count * p["lifetimeSeconds"] for i in range(count)], "solver": "flame fire, three dimensions"}
                if not blaze.finished(p["kind"], seed, 1024, d / "sheet.png"):
                    blaze.sheet(p["kind"], seed).save(d / "sheet.png")
                with Image.open(d / "sheet.png") as im:
                    im, c = im.convert("RGBA"), 256
                    for i in range(16):
                        blaze.inside(im.crop((i % 4 * c, i // 4 * c, i % 4 * c + c, i // 4 * c + c)), p["kind"], i).save(d / f"frame_{i + 1:02d}.png")
                return {"sourceTimes": [i / count * p["lifetimeSeconds"] for i in range(count)], "solver": "flame fire, three dimensions"}
            path, info = self._get("frames", a, design, "cpu", make)
            return path, info, "simulated"
        if r != "smoke-burst":
            design = digest("synthetic-frames", r, count, seed if r == "synthetic-puff" else 0, ATLAS_VERSION)

            def make(d):
                fr = atlas.calibration_frames(count, 240) if r == "calibration-sheet" else atlas.synthetic_puff(count, 240, seed)
                for i, f in enumerate(fr):
                    f.save(d / f"frame_{i + 1:02d}.png")
                return {"sourceTimes": [i / count * p["lifetimeSeconds"] for i in range(count)]}
            path, info = self._get("frames", a, design, "cpu", make)
            return path, info, "synthetic"
        ver, wd = tools.version("blender"), tools.worker_digest("worker.py", "fluids.py")
        sim_p = {k: p[k] for k in _SMOKE if k != "gridResolution"} | {"resolution": int(p["gridResolution"])}
        sim_design = digest("smoke-sim", sim_p, seed, wd)
        n = int(p["frames"])
        pick = [round(2 + (n - 2) * i / (count - 1)) for i in range(count)]
        ren_p = {k: p[k] for k in _SMOKE_RENDER}
        design = digest("smoke-render", sim_design, ren_p, pick)

        def simulate(d):
            if not self.quiet:
                tools.say(f"  {a['id']}: simulating {n} frames at {int(p['gridResolution'])} voxels")
            return tools.blender({"task": "smoke-sim", "seed": seed, **sim_p}, d, self._job(sim_design), p["timeoutSeconds"])

        def make(d):
            sim, rep = self._get("simulation", a, sim_design, ver, simulate)
            r = tools.blender({"task": "smoke-render", "sim": str(sim.resolve()), "px": 240, "frames": pick, **ren_p, "samples": int(ren_p["samples"])},
                              d, self._job(design), p["timeoutSeconds"], self._progress(a, "frame"))
            return {"sourceTimes": [round((f - pick[0]) / rep["fps"], 5) for f in pick], "simulation": {k: rep[k] for k in ("solver", "gridVoxelsLongestSide", "cachedFrames", "peakDensity", "domain")},
                    "render": {k: r[k] for k in ("camera", "film", "viewTransform", "samples")}, "blender": r["blender"]}
        path, info = self._get("frame-render", a, design, ver, make)
        return path, info, "simulated"

    def _flipbook(self, a, seed, tier):
        p, res = params_of(a), resolution_for(a, tier)
        g = int(p["grid"])
        frames_dir, finfo, evidence = self._frames(a, seed)
        inset = inset_for(a, res)
        files = sorted(frames_dir.glob("frame_*.png"))
        design = digest("atlas", [file_digest(f) for f in files], res, g, inset, p["lifetimeSeconds"], ATLAS_VERSION, *([p["grade"], atlas.GRADES[p["grade"]]] if p.get("grade", "none") != "none" else []))

        def make(d):
            fr = [Image.open(f).convert("RGBA") for f in files]
            if p.get("grade", "none") != "none":
                fr = atlas.grade(fr, p["grade"])
            check = atlas.check_frames(fr)
            sheet = atlas.pack(fr, res, g, inset)
            sheet.save(d / "image.png")
            cov = check["coverage"]
            still = cov.index(max(cov))
            atlas._resize_premultiplied(fr[still], max(64, res // 4)).save(d / "still.png")
            strip = Image.new("RGBA", (g * 100, (g * 100)), (58, 66, 84, 255))
            from PIL import ImageDraw
            dr = ImageDraw.Draw(strip)
            for i, f in enumerate(fr):
                strip.alpha_composite(f.resize((96, 96), Image.LANCZOS), (i % g * 100 + 2, i // g * 100 + 2))
                dr.text((i % g * 100 + 5, i // g * 100 + 4), str(i + 1), fill=(255, 226, 150))
            strip.save(d / "overview.png")
            m = atlas.manifest(res, g, inset, p["lifetimeSeconds"], finfo["sourceTimes"], evidence)
            write_json(d / "playback.json", {**m, "stillFrame": still + 1})
            return {"playback": m, "frameCheck": check}
        path, info = self._get("atlas", a, design, "cpu", make)
        return {"files": {"image": path / "image.png", "still": path / "still.png", "overview": path / "overview.png", "playback": path / "playback.json"},
                "info": {**finfo, **info, "resolution": res}, "evidence": evidence}

    def _model(self, a, seed, tier):
        from . import model
        src, pose = inside(self.project.root, a["source"]), params_of(a)["pose"]
        pose = None if pose < 0 else pose
        path, info = self._get("model", a, digest("real-model", file_digest(src), model.VERSION, pose), "cpu", lambda d: {k: v for k, v in model.prepare(src, d, pose).items() if k in ("low", "high", "triangles")})
        return {"files": {"model": path / "model.json"}, "info": info, "evidence": "supplied"}

    def _mesh(self, a, seed, tier):
        r, p = a["recipe"], params_of(a)
        timeout = p.pop("timeoutSeconds")
        if r == "supplied-mesh":
            src = inside(self.project.root, a["source"])
            design = digest("supplied-mesh", file_digest(src), p)

            def make(d):
                from .glb import load
                m = load(src)
                k = p["scale"]
                for q in m["parts"].values():
                    q["vertices"] = [[c * k for c in v] for v in q["vertices"]]
                    for f in ("min", "max", "size"):
                        q[f] = [c * k for c in q[f]]
                m["sockets"] = {n: [c * k for c in v] for n, v in m["sockets"].items()}
                write_text(d / "mesh.json", json.dumps(m, separators=(",", ":")))
                shutil.copyfile(src, d / "mesh.glb")
                return {"sockets": m["sockets"], "notes": m["notes"], "topology": {n: q["topology"] for n, q in m["parts"].items()}, "sourceHash": file_digest(src)}
            path, info = self._get("mesh", a, design, "cpu", make)
            evidence = "supplied"
        elif RECIPES[r][1] == "cpu":
            design = digest("forms", r, p, seed, a["id"], FORMS_VERSION, forms.source())

            def make(d):
                m = forms.RECIPES[r][0](p, seed)
                write_text(d / "mesh.json", json.dumps(m, separators=(",", ":")))
                write_glb(m["parts"], d / "mesh.glb", m["sockets"])
                return {"sockets": m["sockets"], "topology": {n: q["topology"] for n, q in m["parts"].items()}}
            path, info = self._get("mesh", a, design, "cpu", make)
            evidence = "plain-Python mesh"
        elif RECIPES[r][1] == "sculta":
            script = sculta_script(r, p)
            design = digest("sculta", script)

            def make(d):
                write_text(d / "source.sculta", script)
                code = tools.run([str(tools.need("sculta")), "eval", "--strict", "--out", "mesh.glb", "--render", "views-quad.png", "--size", "512", "source.sculta"],
                                 d, 60, self._job(design) / "log.txt")
                if code:
                    raise FlameError(f"Sculta rejected '{a['id']}' (exit {code}): " + (self._job(design) / "log.txt").read_text()[-300:], "worker-failed", a["id"],
                                     "Strict mode is kept on. Change the parameters or use a Blender recipe.")
                from .glb import load
                m = load(d / "mesh.glb")
                write_text(d / "mesh.json", json.dumps(m, separators=(",", ":")))
                return {"sockets": m["sockets"], "topology": {n: q["topology"] for n, q in m["parts"].items()}}
            path, info = self._get("mesh", a, design, tools.version("sculta"), make)
            evidence = "Sculta strict build"
        else:
            design = digest("mesh", r, p, seed, a["id"], tools.worker_digest("worker.py", "meshes.py"))

            def make(d):
                p2 = {k: int(v) if isinstance(RECIPES[r][2][k][0], int) else v for k, v in p.items()}
                rep = tools.blender({"task": "mesh", "shape": r, "params": p2, "seed": seed}, d, self._job(design), timeout)
                return {k: rep[k] for k in ("topology", "sockets", "size", "blender")}
            path, info = self._get("mesh", a, design, tools.version("blender"), make)
            evidence = "Blender mesh"
        if a.get("brush"):  # the same thing as their game would build it
            src = path / "mesh.json"

            def again(d):
                m = game.rebuilt(json.loads(src.read_text()), a["brush"])
                write_text(d / "mesh.json", json.dumps(m, separators=(",", ":")))
                write_glb(m["parts"], d / "mesh.glb", m["sockets"])
                return {**info, "topology": {n: q["topology"] for n, q in m["parts"].items()}}
            path, info = self._get("mesh", a, digest("mesh-style", file_digest(src), a["brush"], game.VERSION), "cpu", again)
        return {"files": {"mesh": path / "mesh.json", "glb": path / "mesh.glb", **{f.stem: f for f in sorted(path.glob("views-*.png"))}}, "info": info, "evidence": evidence}

    def _flow(self, a, seed, tier):
        return self._way(a)

    def _liquid(self, a, seed, tier):  # a splash only depends on what the creature does while it is being simulated
        """Water simulated around the real motion of a creature layer, or under a falling body. Re-made only when that motion changes."""
        if a["recipe"] == "dark-matter":
            p = {k: v for k, v in params_of(a).items() if k not in ("tint", "timeoutSeconds")}
            path, info = self._get("dark-matter", a, digest("dark-matter", darkmatter.VERSION, p), "cpu", lambda d: darkmatter.write(d / "liquid.npz", p["shape"], p["detail"], p["variant"], p["lines"], p["lift"], p["skirt"], self._progress(a, "dark matter, picture")))
            return {"files": {"liquid": path / "liquid.npz"}, "info": info, "evidence": "Flame's own dark matter"}
        if a["recipe"] == "blood":
            from . import blood
            p = params_of(a)

            def pour(d):
                return blood.write(d / "liquid.npz", p["wounds"], seconds=p["seconds"], wide=p["wide"], amount=p["amount"], seed=seed, say=self._progress(a, "blood, picture"))
            path, info = self._get("blood", a, digest("blood", p, seed, file_digest(Path(blood.__file__))), "1", pour)
            return {"files": {"liquid": path / "liquid.npz"}, "info": info, "evidence": "Flame's own liquid solver"}
        from . import liquid
        if a["recipe"] == "liquid-flow":
            return self._tank(a)
        p = params_of(a)
        timeout, name = p.pop("timeoutSeconds"), p.pop("layer")
        times = [p["fromSeconds"] + i / 30 for i in range(max(2, round(p["seconds"] * 30)))]
        if name:
            layer = next((l for l in self.effect.data["layers"] if l["id"] == name), None) if self.effect else None
            if layer is None or layer["kind"] != "spine":
                raise FlameError(f"'{a['id']}' needs 'layer' to name a spine layer of this effect.", "missing-layer", a["id"])
            from .compile import compile_layer
            from .core import read_json
            l = compile_layer(layer, self.effect, self.effect.data["seed"], self.project)
            motion = {k: l.get(k) for k in ("table", "tables", "length", "swayAmount", "swayWaves", "heaveAmount", "heaveWaves")} | {"tracks": {k: _near(v, times[0], times[-1]) for k, v in l["tracks"].items() if k in ("travel", "shape", "sway", "roll", "headTurn")}}
            creature = next(x for x in self.effect.data["assets"] if x["id"] == layer["asset"])
            shape = [creature["recipe"], params_of(creature)]
        else:
            motion = shape = l = creature = None
        design = digest("body-splash", {k: v for k, v in p.items()}, motion, shape, tools.worker_digest("worker.py", "liquid.py"))

        def make(d):
            import numpy as np
            if l:
                mesh = read_json(self.build(creature, seed, tier)["files"]["mesh"], 256 << 20)
                P, T = liquid.spine_body(l, mesh, times, p["thickness"])
            else:
                P, T = liquid.falling_body([t - times[0] for t in times], p["dropRadius"], p["dropSpeed"], p["slant"])
                P = P + (p["x"], 0, p["z"])
            work = self._job(design)
            work.mkdir(parents=True, exist_ok=True)
            low = [p["x"] - p["width"] / 2, -p["depth"], p["z"] - p["breadth"] / 2]
            np.savez(work / "body.npz", points=P.astype(np.float32), triangles=T, size=np.array([p["width"], p["depth"] + p["height"], p["breadth"]]), low=np.array(low))
            rep = tools.blender({"task": "liquid-sim", "body": str((work / "body.npz").resolve()), **{k: p[k] for k in ("resolution", "meshScale", "gravity", "drag", "depth", "cell", "droplets")}}, d, work, timeout, self._progress(a, "water frame"))
            return {k: rep[k] for k in ("solver", "gridVoxelsLongestSide", "frames", "fps", "mostTriangles", "triangles", "drops", "bytes", "blender")}
        path, info = self._get("liquid-sim", a, design, tools.version("blender"), make)
        return {"files": {"liquid": path / "liquid.npz"}, "info": info, "evidence": "Blender liquid simulation"}

    def _tank(self, a):
        """A liquid Flame simulates itself, of size 1. It does not depend on the colour, the place or the size it is used in, so the same run serves many hits."""
        p = {k: v for k, v in params_of(a).items() if k not in ("tint", "timeoutSeconds")}
        design = digest("liquid-flow", flow3d.VERSION, p, *([flow3d.REVISED[p["kind"]]] if p["kind"] in flow3d.REVISED else []))

        def make(d):
            q = dict(p)
            x, z, r, h = (q.pop("person" + k) for k in ("X", "Z", "Radius", "Height"))
            tell = self._progress(a, "liquid frame")
            q["resolution"] = int(q.pop("detail"))
            return flow3d.simulate(q.pop("kind"), q.pop("variant"), d / "liquid.npz", body=(x, z, r, h) if r and h else None, progress=lambda i, n: tell((i, n)) if tell and i % 10 == 0 else None, **q)
        path, info = self._get("liquid-sim", a, design, "cpu", make)
        return {"files": {"liquid": path / "liquid.npz"}, "info": info, "evidence": "liquid simulated by Flame"}

    def _way(self, a):
        p = params_of(a)
        design = digest("smoke-flow", gas3d.VERSION, "herd-4", {k: v for k, v in p.items() if k != "timeoutSeconds"})

        def make(d):
            tell = self._progress(a, "smoke step")
            write_json(d / "flow.json", gas3d.herd(gas3d.finished_flow(p["kind"], p["variant"], p["count"], p["seconds"], p["power"]) or gas3d.flow(p["kind"], p["variant"], p["count"], seconds=p["seconds"], power=p["power"], progress=lambda i, n: tell((i, n)) if tell else None)))
            return {"pieces": p["count"]}
        path, info = self._get("smoke-flow", a, design, "cpu", make)
        return {"files": {"flow": path / "flow.json"}, "info": info, "evidence": "gas simulated by Flame"}

    def _fracture(self, a, seed, tier):
        p = params_of(a)
        timeout = p.pop("timeoutSeconds")
        if a["recipe"] == "split-solid":
            design = digest("split-solid", p, seed, a["id"], FORMS_VERSION, forms.source())

            def cut(d):
                m = forms.split_solid(p, seed)
                if m["volumeError"] > 0.005 or any(q["topology"]["openEdges"] for q in m["pieces"]):
                    raise FlameError(f"The cut lost {m['volumeError']:.2%} of the volume.", "fracture-quality", a["id"], "Try another seed or fewer cells.")
                write_text(d / "fracture.json", json.dumps(m, separators=(",", ":")))
                write_glb({q["id"]: q for q in m["pieces"]}, d / "mesh.glb")
                return {k: m[k] for k in ("wholeVolume", "pieceVolume", "volumeError")} | {"openEdges": 0, "pieces": len(m["pieces"])}
            path, info = self._get("fracture", a, design, "cpu", cut)
            return {"files": {"fracture": path / "fracture.json", "glb": path / "mesh.glb"}, "info": info, "evidence": "plain-Python prepared cut"}
        if a["recipe"] == "broken-mesh":
            from . import breakage
            from .core import read_json
            whole = next((x for x in self.effect.data["assets"] if x["id"] == p["of"]), None) if self.effect else None
            if whole is None or asset_kind(whole) != "mesh":
                raise FlameError(f"'{a['id']}' needs 'of' to name a mesh of this effect.", "missing-asset", a["id"])
            r = self.build(whole, self.effect.data["seed"], tier)
            if r["status"] != "ready":
                raise FlameError(f"'{p['of']}' is not made, so it cannot be broken.", "missing-asset", a["id"], r.get("fix", ""), status=r["status"])
            design = digest("broken-mesh", p["cells"], seed, file_digest(r["files"]["mesh"]), breakage.VERSION, *(["clean"] if p.get("clean") else []))

            def smash(d):
                m = breakage.shatter(read_json(r["files"]["mesh"], 256 << 20)["parts"], int(p["cells"]), seed, bool(p.get("clean")))
                write_text(d / "fracture.json", json.dumps(m, separators=(",", ":")))
                write_glb({q["id"]: q for q in m["pieces"]}, d / "mesh.glb")
                return {"pieces": len(m["pieces"]), "triangles": sum(len(q["triangles"]) for q in m["pieces"])}
            path, info = self._get("fracture", a, design, "cpu", smash)
            return {"files": {"fracture": path / "fracture.json", "glb": path / "mesh.glb"}, "info": info, "evidence": "plain-Python break"}
        design = digest("fracture", p, seed, a["id"], tools.worker_digest("worker.py", "meshes.py"))

        def make(d):
            n = [p["normalX"], -p["normalZ"], p["normalY"]]  # Roblox axes to Blender axes
            job = {"task": "fracture", "solid": p["solid"], "params": {k: p[k] for k in ("radius", "thickness", "height")}, "planeNormal": n,
                   "planePoint": [0, 0, 0], "cells": {"upper": int(p["upperCells"]), "lower": int(p["lowerCells"])}, "seed": seed}
            rep = tools.blender(job, d, self._job(design), timeout)
            if rep["openEdges"] or rep["volumeError"] > 0.01:
                raise FlameError(f"The cut left {rep['openEdges']} open edges and {rep['volumeError']:.2%} volume error.", "fracture-quality", a["id"], "Try another seed or fewer cells.")
            return {k: rep[k] for k in ("pieces", "wholeVolume", "pieceVolume", "volumeError", "openEdges", "smallestPieceShare", "blender")}
        path, info = self._get("fracture", a, design, tools.version("blender"), make)
        return {"files": {"fracture": path / "fracture.json", "glb": path / "mesh.glb", **{f.stem: f for f in sorted(path.glob("*-*.png"))}}, "info": info, "evidence": "Blender prepared fracture"}

    KEEP = {"shader-paint": ("image", "report"), "frame-render": ("frame_", "report"), "shader-bake": ("image", "mask", "report"), "mesh": ("mesh.", "views-", "source.sculta", "report"),
            "fracture": ("fracture.json", "mesh.glb", "reassembled-three", "separated-three", "report"), "liquid-sim": ("liquid.npz", "report")}

    def keep(self) -> list[Path]:
        """Copy the expensive results used by this run into baked/, so a machine without the tool can still build."""
        out = []
        for stage, design, d in self.used:
            if stage not in self.KEEP:
                continue
            meta, target = self.cache.valid(d), self._kept(design)
            if meta is None or d == target:
                continue
            files = {k: v for k, v in meta["files"].items() if k.startswith(self.KEEP[stage])}
            staged = self.project.state / "tmp" / design[:24]
            shutil.rmtree(staged, ignore_errors=True)
            for name in files:
                (staged / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(d / name, staged / name)
            if stage == "liquid-sim":
                from .liquid import compact
                compact(d / "liquid.npz", staged / "liquid.npz")
                files["liquid.npz"] = file_digest(staged / "liquid.npz")
            write_json(staged / "entry.json", {**meta, "files": files})
            replace_tree(staged, target)
            out.append(target)
        return out


def sculta_script(recipe: str, p: dict) -> str:
    """Generated from numbers only. No project text ever reaches the modelling language."""
    f = lambda x: f"{float(x):.5f}"
    if recipe == "sculta-shard":
        k, h, r = int(p["sides"]), p["height"], p["radius"]
        ring = lambda s, tw: "[" + ", ".join(f"({f(r * s * w * math.cos(2 * math.pi * i / k + tw))}, {f(r * s * w * math.sin(2 * math.pi * i / k + tw))})"
                                              for i, w in ((i, 0.86 + 0.24 * ((i * 7) % k) / k) for i in range(k))) + "]"
        return (f"shard = loft([({f(-h / 2)}, {ring(0.12, 0)}), ({f(-h * 0.28)}, {ring(1, 0)}), ({f(h * 0.12)}, {ring(0.92, 0.05)}), ({f(h / 2)}, {ring(0.05, 0.05)})])"
                ' | mat("crystal", color=(0.55, 0.85, 0.95), roughness=0.15) | flat()\n')
    if recipe == "sculta-link":
        L, W, t = p["length"], p["width"], p["rod"]
        a, b = L / 2 - W / 2, W / 2 - t
        pts = []
        for cx, st in ((a, -90), (-a, 90)):
            pts += [(cx + b * math.cos(math.radians(st + 180 * i / 8)), b * math.sin(math.radians(st + 180 * i / 8))) for i in range(9)]
        path = ", ".join(f"({f(x)}, {f(y)}, 0)" for x, y in pts)
        return f'link = sweep(circle2d({f(t)}, segs=8), [{path}], closed=true) | mat("frost", color=(0.72, 0.9, 1.0), roughness=0.2)\n'
    raise KeyError(recipe)
