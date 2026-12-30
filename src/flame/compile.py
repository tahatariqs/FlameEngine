"""Turn an authored effect into one resolved plan per quality tier.

The plan is plain data: absolute times, sampled random choices, merged presets and explicit fallbacks. The offline preview
and the Roblox runtime both read this same plan.
"""
from __future__ import annotations

import functools
import math
from pathlib import Path

import numpy as np

from . import RUNTIME_VERSION, choreo, schema
from .core import FlameError, digest
from .curves import constant, sample, value
from .project import Effect, compile_tracks, layer_span, merged_layer, rgb
from .timeline import sort_events
from .xform import euler_yxz

PLAN_FORMAT = 1
COMPILER_VERSION = 12

DEFAULT_TRACKS = {
    "card": {"opacity": constant(1), "color": constant(1, 1, 1), "spin": constant(0), "move": constant(0, 0, 0), "brightness": constant(1)},
    "shape": {"opacity": constant(1), "color": constant(1, 1, 1), "spin": constant(0), "move": constant(0, 0, 0), "brightness": constant(1), "scroll": constant(0, 0)},
    "liquid": {"opacity": constant(1), "glow": constant(1), "deepColor": constant(0.01, 0.06, 0.16), "midColor": constant(0.05, 0.36, 0.62), "lightColor": constant(0.42, 0.86, 0.96), "foamColor": constant(0.95, 1, 1), "glowColor": constant(0.1, 0.75, 1)},
    "volume": {"rate": constant(1), "size": constant(1), "opacity": constant(1), "color": constant(1, 1, 1), "glow": constant(0), "glowColor": constant(1, 0.5, 0.2)},
    "lens": {"width": constant(4), "twist": constant(0)},
    "orbit": {"lift": constant(1), "radius": constant(1), "angle": constant(0), "lag": constant(1), "opacity": constant(1)},
    "debris": {}, "fracture": {"seamColor": constant(1, 0.32, 0.05), "open": constant(0), "hinge": constant(0), "seamGlow": constant(1)},
    "bolt": {"width": constant(0.25), "color": constant(1, 1, 1), "opacity": constant(1), "reveal": constant(1), "sweep": constant(0)},
    "ribbon": {"curl": constant(0), "roll": constant(0), "twist": constant(0), "shapePhase": constant(0), "flow": constant(0), "tear": constant(0),
               "drift": constant(0, 0, 0), "reveal": constant(1), "opacity": constant(1), "color": constant(1, 1, 1)},
    "strand": {"width": constant(1), "sag": constant(0), "pluck": constant(0), "reveal": constant(1), "loose": constant(0), "opacity": constant(1), "color": constant(1, 1, 1)},
    "river": {"width": constant(1)},
    "swarm": {"travel": constant(0), "size": constant(1), "color": constant(1, 0.5, 0.2), "opacity": constant(1), "brightness": constant(1)},
    "chain": {"reveal": constant(1), "slack": constant(0.4), "tighten": constant(1), "scatter": constant(0), "color": constant(0.7, 0.9, 1), "opacity": constant(1)},
    "surface": {"shapePhase": constant(0), "flow": constant(0), "spread": constant(1), "tension": constant(0), "opacity": constant(1), "color": constant(1, 1, 1),
                "accentColor": constant(1, 1, 1), "accentBrightness": constant(1), "rimColor": constant(1, 1, 1), "foldGlow": constant(1), "burn": constant(0), "burnColor": constant(1, 0.55, 0.1)},
    "spine": {"jaw": constant(0), "headTurn": constant(0, 0, 0), "roll": constant(0), "sway": constant(0), "pulse": constant(-1e4), "pulseColor": constant(0.3, 1, 0.5),
              "pulseStrength": constant(0), "opacity": constant(1), "color": constant(1, 1, 1), "markGlow": constant(2.4), "markColor": constant(0.3, 1, 0.85), "mouthGlow": constant(0), "mouthColor": constant(0.1, 0.75, 0.8)},
    "wreck": {"burnt": constant(1), "heat": constant(0), "move": constant(0, 0, 0), "turn": constant(0, 0, 0)},
    "highlight": {"color": constant(1, 1, 1), "outline": constant(1, 1, 1), "opacity": constant(0.5), "outlineOpacity": constant(0)},
    "light": {"color": constant(1, 1, 1)},
    "post": {"brightness": constant(0), "contrast": constant(0), "saturation": constant(0), "tint": constant(1, 1, 1), "zoom": constant(0), "split": constant(0), "exposure": constant(1)},
    "camera": {"position": constant(0, 6, 18), "lookAt": constant(0, 4, 0), "fov": constant(70), "weight": constant(1), "shake": constant(0), "shakeTurn": constant(0), "roll": constant(0)},
    "pose": {"weight": constant(1)}, "reach": {"weight": constant(1)}, "path": {"turn": constant(0, 0, 0), "hoverAmount": constant(1)},
}
LOW_LIMITS = {"particles": 90, "parts": 24, "beams": 40}


def _life(v, color=False):
    conv = rgb if color else float
    return [[0.0, conv(v)], [1.0, conv(v)]] if not isinstance(v, list) else [[float(t), conv(x)] for t, x in v]


def _mat(deg):
    return [round(float(x), 9) for x in euler_yxz(deg).reshape(-1)]


def compile_layer(layer: dict, eff: Effect, seed: int, project) -> dict:
    kind = layer["kind"]
    start, stop, end = layer_span(layer, eff)
    if "cutMarker" in layer:  # a film cut: nothing of it is left in the next picture
        cut = eff.markers[layer["cutMarker"]]
        stop, end = max(start, min(stop, cut)), max(start + 1e-3, min(end, cut))
    out = {**({"shadows": True} if layer.get("shadows") else {}), "id": layer["id"], "kind": kind, "binding": layer.get("binding"), "space": layer.get("space", "world" if kind in schema.EMITTERS | schema.BALLISTIC_KINDS else "local"),
           "offset": layer.get("offset", [0, 0, 0]), "rotation": _mat(layer.get("rotation", [0, 0, 0])), "start": round(start, 9), "stop": round(stop, 9), "finish": round(end, 9),
           "priority": layer.get("priority", 0), "importance": layer.get("importance", 5), "flash": layer.get("flash", False), "modes": layer.get("modes"), "asset": layer.get("asset")}
    if layer.get("hold"):
        out["hold"] = [[round(start + a, 9), round(d, 9)] for a, d in sorted(layer["hold"]) if d > 0]
    tr = compile_tracks(layer, kind, start, eff)
    if kind in DEFAULT_TRACKS:
        out["tracks"] = {**DEFAULT_TRACKS[kind], **tr}
    L = lambda k, d=None: layer.get(k, d)
    if L("sunken"):  # below the floor. Where the floor cannot be opened, the game shows the crater standing a quarter as high above it
        d = -out["offset"][1]
        out["raise"] = [round(d + max(0.0, L("sunken") - d) * 0.25, 4), 0.25]
    if L("opensFloor"):
        out["opens"] = L("opensFloor")
        if L("opensLength"):  # a long tear along the layer's own +Z instead of a round hole
            out["opensLength"] = L("opensLength")
    if "edgeGlow" in tr:
        out["edgeWidth"] = L("edgeWidth", 0.12)
        out["tracks"].setdefault("edgeColor", constant(1, 1, 1))
    if kind in schema.EMITTERS:
        em = layer.get("emitter")
        out |= {"count": L("count"), "lifetime": list(choreo.pair(L("lifetimeSeconds"))), "speed": list(choreo.pair(L("speed", 5))), "spread": L("spreadDegrees", [0, 0]),
                "drag": L("drag", 0), "acceleration": L("acceleration", [0, 0, 0]), "size": _life(L("size", 1)), "opacity": _life(L("opacity", 1)), "squash": _life(L("squash", 0)),
                "color": _life(L("color", "#FFFFFF"), True), "rotationRange": list(choreo.pair(L("rotationDegrees", 0))), "rotationSpeed": list(choreo.pair(L("rotationSpeed", 0))),
                "lightEmission": L("lightEmission", 0), "lightInfluence": L("lightInfluence", 1), "brightness": L("brightness", 1), "inherit": L("velocityInheritance", 0),
                "zOffset": L("zOffset", 0), "orientation": L("orientation", "FacingCamera"),
                "emitter": {"shape": em["shape"], "size": em["size"], "partial": em.get("partial", 1), "surface": em.get("surface", False), "inward": em.get("inward", False)} if em else None}
        if kind == "stream":
            out["tracks"] = tr
    elif kind == "card":
        out |= {"blend": L("blend", "additive"), "faceCamera": L("faceCamera", False), "zOffset": L("zOffset", 0), **({"axial": True} if L("axial") else {}), **({"pick": True} if L("pick") else {}), **({"lit": L("lit")} if "lit" in layer else {})}
    elif kind == "shape":
        out |= {"shape": L("shape", "Ball"), "material": L("material", "SmoothPlastic"), "spinAxis": L("spinAxis", [0, 1, 0]), "castShadow": L("castShadow", False), "skin": L("skin"), "blend": L("blend", "alpha")}
    elif kind == "orbit":
        out |= {"pieces": choreo.bake_orbit(layer, seed), "shape": L("shape", "Block"), "material": L("material", "Slate"), "vanish": L("vanishRadius", 0), "skin": L("skin"), "variants": L("variants"),
                "tint": [rgb(c) for c in L("tint", ["#FFFFFF"])]}
        if "color" not in tr:
            out["tracks"].pop("color", None)
    elif kind == "debris":
        out |= {"pieces": choreo.bake_debris(layer, seed), "gravity": -abs(L("gravity", 60)) if L("gravity", 60) >= 0 else L("gravity"), "drag": L("drag", 0.2), "floor": L("floor"), "fade": L("fadeFraction", 0.35), "skin": L("skin"), "variants": L("variants"),
                "shape": L("shape", "Block"), "material": L("material", "Slate"), "tint": [rgb(c) for c in L("tint", ["#FFFFFF"])]}
        out["ending"] = L("ending") or OWN_END.get(out["material"], "shrink")
        land(out, layer)
    elif kind == "fracture":
        out |= {"gravity": -abs(L("gravity", 20)), "drag": L("drag", 0.15), "floor": L("floor"), "fade": L("fadeFraction", 0.3), "ending": L("ending") or OWN_END.get(L("material", "Basalt"), "shrink"), "material": L("material", "Basalt"), "scale": L("scale", 1),
                "keepWhole": L("keepWhole", []), "pieceLimit": L("pieceLimit", 64), "skin": L("skin"), "seamSkin": L("seamSkin"), "molten": L("molten", False)}
    elif kind == "bolt":
        to = L("to")
        out |= {"to": to if isinstance(to, str) else None, "toOffset": to if not isinstance(to, str) else None, "fromRadius": L("fromRadius", 0), "variants": choreo.bake_bolt(layer, seed), "strands": L("strands", 1),
                "strandSpread": L("strandSpread", 360), "restrike": L("restrikeRate", 6), "haloWidth": L("haloWidth", 4), "haloOpacity": L("haloOpacity", 0.35), "jitter": L("jitter", 0.02)}
        out["tracks"].setdefault("haloColor", out["tracks"]["color"])
    elif kind == "ribbon":
        out |= {"path": L("path", "auto"), "length": L("length"), "segments": L("segments", 24), "across": L("across", 4), "tiles": L("tiles", 1), "taper": L("taper", 0.35), "heading": L("heading", [0, 0, 1]),
                "curlBias": L("curlBias", 0.6), "wave": L("waveDegrees", 14), "waves": L("waves", 1.2), "sway": L("sway", 8), "ripple": L("ripple", 0.12), "ripples": L("ripples", 3), "tearGap": L("tearGap", 1.5),
                "tearTwist": L("tearTwist", 160), "blend": L("blend", "alpha"), "rimWidth": L("rimWidth", 0), "brightness": L("brightness", 1)}
        if out["rimWidth"]:
            out["tracks"].setdefault("rimColor", constant(1, 0.8, 0.42))
    elif kind == "surface":
        out |= compile_surface(layer, eff, seed, start)
    elif kind == "spine":
        side = None if L("side") == "up" else L("side", [0, 0, 1])
        table = choreo.bake_path(L("path") or next(iter(layer["shapes"].values())), side, 1.0)
        out |= {"table": table, "length": L("length"), "segments": L("segments", 36), "skin": L("skin"), "finSkin": L("finSkin"), "bellySkin": L("bellySkin"), "mouthSkin": L("mouthSkin"), **({"hide": [round(int(L("hideColor")[i:i + 2], 16) / 255, 4) for i in (1, 3, 5)]} if L("hideColor") else {}), "swayAmount": L("swayAmount", 0), "swayWaves": L("swayWaves", 1.5), "finLag": L("finLag", 0.25), "pulseWidth": L("pulseWidth", 4), "pulseSwell": L("pulseSwell", 0),
                "heaveAmount": L("heaveAmount", 0), "heaveWaves": L("heaveWaves", 1.6), "inked": L("inked", False), "drag": L("drag", 0), "dragLimit": L("dragLimit", 6), "finGlow": L("finGlow", 0.5),
                "whiskers": [{"jaw": False, "bend": [0, 0, 0], "lag": 0.25, "curl": 0.12, "waves": 0.8, "speed": 0.5, "phase": 0, "width": 0.3, **q} for q in L("whiskers", [])]}
        if L("shapes"):
            from .curves import compile_curve
            from .timeline import time_at
            names = list(layer["shapes"])
            out["tables"] = [choreo.bake_path(v, side, 1.0) for v in layer["shapes"].values()]
            keys = []
            for q in L("shapeKeys", [[0, names[0]]]):
                if q[1] not in names:
                    raise FlameError(f"There is no body shape '{q[1]}'.", "spine-shape", f"layers.{layer['id']}.shapeKeys", "Shapes: " + ", ".join(names))
                keys.append({"t": round(time_at(q[0], eff.markers, start, f"layers.{layer['id']}.shapeKeys"), 9), "v": [1.0 if n == q[1] else 0.0 for n in names], "ease": q[2] if len(q) > 2 else "smooth"})
            out["tracks"]["shape"] = compile_curve(keys, len(names))
            out["table"] = out["tables"][0]
    elif kind == "liquid":
        out["foam"], out["tear"], out["size"] = L("foam", 1.0), L("tear", 1.0), L("size", 1.0)
        if layer.get("facets"):
            out["facets"] = layer["facets"]
        beast = next((a.get("params", {}).get("layer") for a in eff.data.get("assets", []) if a["id"] == L("asset")), None)
        if beast:  # the creature it was simulated around: the water tears open in front of its face
            out["around"] = beast
        if "time" not in tr:  # plays at the speed it was simulated
            from .curves import compile_curve
            out["tracks"]["time"] = compile_curve([{"t": start, "v": [0.0], "ease": "linear"}, {"t": start + 60.0, "v": [60.0], "ease": "linear"}], 1)
    elif kind == "volume":
        out |= compile_volume(layer, eff, seed, start)
    elif kind == "wreck":
        out |= {"soot": [rgb(c) for c in L("soot", ["#121110", "#1E1A17", "#33261D"])], "shatter": L("shatter", True), "gone": L("gone", False), "dent": L("dent", 1.0), **({"crush": L("crush")} if L("crush") else {}), "swap": L("swap"), "seed": seed % 997, "loose": [
            {"names": [w.lower() for w in q["names"]], "gone": q.get("gone", False), "tracks": {"move": constant(0, 0, 0), "turn": constant(0, 0, 0), **compile_tracks(q, "wreck", start, eff, f"layers.{layer['id']}.loose[{i}]")}} for i, q in enumerate(L("loose", []))]}
        out["space"] = layer.get("space", "world")
    elif kind == "lens":
        out["shape"] = L("shape", "hole")
    elif kind == "trail":
        out |= {"to": L("to"), "color": _life(L("color", "#FFFFFF"), True), "opacity": _life(L("opacity", [[0, 1], [1, 0]])), "widthScale": _life(L("widthScale", [[0, 1], [1, 0]])), "trail": L("trailSeconds"),
                "minLength": L("minLength", 0.1), "blend": L("blend", "additive"), "brightness": L("brightness", 1), "faceCamera": L("faceCamera", False)}
    elif kind == "strand":
        to = L("to")
        out |= {"to": to if isinstance(to, str) else None, "toOffset": to if not isinstance(to, str) else None, "taper": L("taper", [1, 1]), "point": L("point", [0, 0]), "flare": L("flare", 0), "tile": L("tile", 8), "flow": L("flow", 0), "phase": L("phase", 0), "bow": L("bow", 0), "sway": L("sway", 0), "swayRate": L("swayRate", 0.4),
                "spiral": L("spiral", [0, 0, 0]), "cutAt": L("cutAt", 0.5), "pieces": L("pieces", 6), "brightness": L("brightness", 1), "blend": L("blend", "alpha"), "lit": L("lit", 0), "zOffset": L("zOffset", 0)}
    elif kind == "river":
        out |= {"wear": [layer["asset"], *L("wear", [])], "widthScale": _life(L("widthScale", 1)), "opacity": _life(L("opacity", [[0, 1], [1, 0]])), "color": _life(L("color", "#FFFFFF"), True), "life": L("lifeSeconds"), "tile": L("tile", 8), "flow": L("flow", 0), "phase": L("phase", 0),
                "drift": L("drift", [0, 0, 0]), "sway": L("sway", 0), "tip": L("tipSeconds", 0), "pieces": L("pieces", 10), "brightness": L("brightness", 1), "blend": L("blend", "alpha"), "lit": L("lit", 0), "zOffset": L("zOffset", 0)}
    elif kind == "swarm":
        out |= compile_swarm(layer, eff, seed, start)
        out["tracks"].setdefault("hotColor", out["tracks"]["color"])
    elif kind == "chain":
        out |= {"to": L("to"), "links": L("links"), "linkSize": L("linkSize", [0.35, 0.22, 0.9]), "ringRadius": L("ringRadius", 3), "ringTurns": L("ringTurns", 1.15), "arc": L("arc", 5), "ringShare": L("ringShare", 0.45),
                "material": L("material", "Ice"), "scatterDirs": choreo.bake_scatter(layer, seed)}
    elif kind == "camera":
        out |= {"collide": L("collide", True)}
    elif kind == "pose":
        from .motion import compile_clip, load_clip
        out |= {"clip": compile_clip(load_clip(project.root, L("clip"))), "rate": L("rate", 1), "mask": L("mask"), "additive": L("additive", False)}
    elif kind == "reach":
        to = L("to")
        out |= {"chain": L("chain"), "to": to if isinstance(to, str) else None, "toOffset": to if not isinstance(to, str) else None, "pole": L("pole")}
    elif kind == "path":
        out |= {"from": L("from"), "bank": L("bank", 0), "face": L("face", True), "hover": {"turn": [0, 0, 0], "phase": 0, **L("hover")} if L("hover") else None}
    elif kind == "spring":
        out |= {"stiffness": L("stiffness", 90), "damping": L("damping", 0.7), "limit": L("limitDegrees", 40), "joints": L("joints")}
    film = next((a for a in eff.data.get("assets", []) if a["id"] == L("skin" if kind == "shape" else "asset")), None) if kind in ("card", "shape") else None
    if film:
        from .assets import asset_kind, params_of
        if asset_kind(film, project) == "flipbook":  # its pictures play on this very surface, once over the layer unless `play` says otherwise
            from .curves import compile_curve
            out["cells"] = params_of(film)["grid"]
            out["tracks"].setdefault("play", compile_curve([{"t": start, "v": [0.0], "ease": "linear"}, {"t": max(stop, start + 1e-3), "v": [1.0], "ease": "linear"}], 1))
    if L("faceCamera") and kind == "shape":
        out["faceCamera"] = True
    if "poseCurve" in out:
        out["tracks"]["pose"] = out.pop("poseCurve")
    return {k: v for k, v in out.items() if v is not None}


def compile_swarm(layer: dict, eff: Effect, seed: int, start: float) -> dict:
    from .curves import EASES
    from .rng import stream
    from .timeline import time_at
    L, where, n = lambda k, d=None: layer.get(k, d), f"layers.{layer['id']}", layer["count"]
    names, forms = list(layer["forms"]), []
    for name, f in layer["forms"].items():
        q, here = {**f}, f"{where}.forms.{name}"
        if "pts" in f:  # a lower tier keeps the first flecks: they were shuffled, so any number of them still draws the whole shape
            if len(f["pts"]) < 6 * n:
                raise FlameError(f"The shape '{name}' has {len(f['pts']) // 6} places for {n} flecks.", "swarm-count", here, "Make every shape of a swarm with the same count.")
            q["pts"] = f["pts"][:6 * n]
        if "part" in f:
            q["part"] = f["part"][:n]
        if f["kind"] == "points":
            q = {"mid": [round(a + b / 2, 4) for a, b in zip(f["low"], f["span"])], "spin": 0, "axis": [0, 1, 0], **q}
        elif f["kind"] == "along":
            q = {"wrap": False, "sway": 0, "waves": 1.2, "speed": 0.6, **{k: v for k, v in q.items() if k not in ("path", "side")}, "table": choreo.bake_path(f["path"], f.get("side"), 1.0)}
        elif f["kind"] == "scatter":
            q = {"lift": 0, "fall": 0, "out": 1, **q}
        forms.append(q)
    keys = []
    for i, k in enumerate(layer["shapeKeys"]):
        if k["form"] not in names:
            raise FlameError(f"There is no shape '{k['form']}' in this swarm.", "swarm-form", f"{where}.shapeKeys[{i}]", "Shapes: " + ", ".join(names))
        j = names.index(k["form"])
        turn = choreo.swarm_turn(forms[j], k.get("order", "random"))
        keys.append({"t": round(time_at(k["at"], eff.markers, start, f"{where}.shapeKeys[{i}]"), 9), "form": j, "seconds": k.get("seconds", 0.8), "stagger": k.get("stagger", 0.4), "ease": EASES.index({"monotone": "smooth", "hermite": "smooth"}.get(k.get("ease", "smooth"), k.get("ease", "smooth"))),
                     "bundle": k.get("bundle", 0), "coil": k.get("coil", 0), "ropes": k.get("ropes", 3), "turns": k.get("turns", 1), "stir": k.get("stir", 0), "bow": k.get("bow", 0), **({"turn": turn} if turn else {})})
    for a, b in zip(keys, keys[1:]):
        if b["t"] <= a["t"]:
            raise FlameError("The shapes of a swarm must follow each other in time.", "swarm-order", f"{where}.shapeKeys")
        a["seconds"] = min(a["seconds"], round(b["t"] - a["t"], 6))  # it has to arrive before it leaves again
    r = stream(seed, layer["id"], "swarm")
    return {"count": n, "forms": forms, "keys": keys, "bits": choreo.pack(r.random((n, choreo.SWARM_BITS))), "alive": L("alive", 0.05), "grain": round(2 * math.pi / L("grain", 9.0), 6), "appear": L("appear", 0.3), "vanish": L("vanish", 0.4),
            "sizeRange": L("sizeRange", [0.05, 0.16]), "stretch": L("stretch", 0.03), "longest": L("longest", 14), "hotSpeed": L("hotSpeed", 80), "tint": [rgb(c) for c in L("tint", [])], "twinkle": L("twinkle", 0.35)}


def compile_volume(layer: dict, eff: Effect, seed: int, start: float) -> dict:
    from .curves import compile_curve
    from .rng import stream
    from .timeline import time_at
    from .volume import BITS
    L, n = lambda k, d=None: layer.get(k, d), layer["count"]
    lamps = []
    for i, q in enumerate(L("lamps", [])):
        raw = q.get("power", 1)
        keys = [{"t": round(time_at(k[0], eff.markers, start, f"layers.{layer['id']}.lamps[{i}].power"), 9), "v": [float(k[1])], "ease": k[2] if len(k) > 2 else "smooth"} for k in (raw if isinstance(raw, list) else [[0, raw]])]
        D = np.array(q.get("toward", [0, 0, -1]), float)
        lamps.append({"binding": q.get("binding", layer.get("binding")), "offset": q.get("offset", [0, 0, 0]), "toward": [round(float(x), 6) for x in D / (np.linalg.norm(D) or 1)], **({"to": q["to"]} if "to" in q else {}), "color": rgb(q.get("color", "#FFF2D8")),
                      "power": compile_curve(keys, 1), "range": q["range"], "cone": q.get("cone", 180), "bars": q.get("bars", 0), "dims": q.get("dims", 0.6)})
    r = stream(seed, layer["id"], "volume")
    return {"mode": layer["mode"], "count": n, "life": L("lifeSeconds", 3.0), "sizes": layer["pieceSize"], "launch": L("launch", [0, 0, 0]), "scatter": L("scatter", 0.35), "spread": L("spread", 0.3), "drag": L("drag", 1.6), "rise": L("rise", 2.0), "wind": L("wind", [0, 0, 0]),
            "swirl": L("swirl", 1.0), "grain": round(2 * math.pi / L("grain", 14.0), 6), "floor": L("floor"), "shadow": L("shadow", 0.5), "shade": rgb(L("shadeColor", "#3A4252")), "thins": L("thins", 0.35), "burst": bool(L("burst", False)), "swell": L("swell", 2.6), "heatSeconds": L("heatSeconds", 0), "sunlit": L("sunlit", 1.0), "body": L("body", 1.0),
            "area": L("area"), "follow": L("follow", False), "reach": L("reach", 1.0), "lamps": lamps, "bits": choreo.pack(r.random((n, BITS)))}


def compile_surface(layer: dict, eff: Effect, seed: int, start: float) -> dict:
    from .curves import compile_curve
    from .rng import stream
    from .timeline import time_at
    L = lambda k, d=None: layer.get(k, d)
    where = f"layers.{layer['id']}"
    poses = {k: np.array(v, float) for k, v in layer["poses"].items()}
    shapes = {v.shape for v in poses.values()}
    if len(shapes) != 1:
        raise FlameError("Every pose of a surface needs the same number of rails and points.", "surface-pose", f"{where}.poses")
    rails = next(iter(shapes))[:2]
    keys = []
    for k in layer["pose"]:
        if k[1] not in poses:
            raise FlameError(f"There is no pose '{k[1]}'.", "surface-pose", f"{where}.pose", "Poses: " + ", ".join(poses))
        keys.append({"t": round(time_at(k[0], eff.markers, start, f"{where}.pose"), 9), "v": poses[k[1]].reshape(-1).tolist(), "ease": k[2] if len(k) > 2 else "monotone"})
    out = {"path": L("path", "auto"), "segments": L("segments", 40), "across": L("across", 14), "rails": list(rails), "accent": L("accent"), "accentTiles": L("accentTiles", [2, 1]),
           "folds": [{"skew": 0, "speed": 1, "phase": 0, "sharp": 0, **f} for f in L("folds", [])], "pins": L("pins", []), "brightness": L("brightness", 1), "rimWidth": L("rimWidth", 0), **({"glass": L("glass", 0)} if L("glass", 0) else {}), **({"burnFrom": L("burnFrom", [0.5, 0.5])} if "burn" in layer else {})}
    if "strain" in layer:
        out["strain"] = {"lift": [0, 0, 0], **layer["strain"]}
    rng = stream(seed, layer["id"], "surface")
    sm = {"roughness": 0.03, "stretch": [1, 1], "edgeColor": "#FFE0A0", "edgeSeconds": 0.6, **L("seams", {})}
    out["seams"] = {**sm, "edgeColor": rgb(sm["edgeColor"]), "phases": [round(float(x), 4) for x in rng.uniform(0, 6.28, 10)]}
    out["patches"] = []
    for i, p in enumerate(L("patches", [])):
        ax = np.array(p.get("axis", [0, 0, 1]), float)
        q = {"id": p["id"], "at": p["at"], "from": p.get("from", p["at"]), "release": round(time_at(p["release"], eff.markers, start, f"{where}.patches[{i}].release"), 9), "delay": p.get("delay", 0.4),
             "drift": p.get("drift", [0, 0, 0]), "axis": [round(float(x), 6) for x in ax / (np.linalg.norm(ax) or 1)], "spin": p.get("spin", 0), "peel": p.get("peel", 0), "settle": p.get("settle", 0), "fade": p.get("fade", [50, 60])}
        if "pull" in p:
            q["pull"] = p["pull"]
        out["patches"].append(q)
    if out["patches"]:
        choreo.patch_bounds(out)
    out["poseCurve"] = compile_curve(keys, rails[0] * rails[1] * 3)
    return out


def attach_fracture(plan_layer: dict, layer: dict, data: dict, seed: int) -> None:
    """Combine prepared pieces with the layer's art direction: heavy halves drift, crumbs follow later."""
    from .rng import stream
    rng = stream(seed, layer["id"], "fracture")
    k = layer.get("scale", 1)
    n = np.array(data["planeNormal"], float)
    n /= np.linalg.norm(n)
    keep, limit = set(layer.get("keepWhole", [])), layer.get("pieceLimit", 64)
    s0, s1 = choreo.pair(layer.get("speed", [1, 3]))
    r0, r1 = choreo.pair(layer.get("spin", [10, 60]))
    l0, l1 = choreo.pair(layer["lifetimeSeconds"])
    vmax = data.get("volumeScale") or max(p["volume"] for p in data["pieces"])
    plan_layer["normal"] = [round(float(x), 6) for x in n]
    side = np.cross(n, (0, 1, 0)) if abs(n[1]) < 0.95 else np.cross(n, (1, 0, 0))
    if "hingeAxis" in layer:  # the part of the asked-for axis that lies in the cut
        side = np.array(layer["hingeAxis"], float) - n * float(np.array(layer["hingeAxis"], float) @ n)
    plan_layer["hingeAxis"] = [round(float(x), 6) for x in side / np.linalg.norm(side)]
    crack, bias = layer.get("crackSeconds", 0), np.array(layer.get("crackDirection", [0, 0, 0]), float)
    out = []
    for i, p in enumerate(data["pieces"][:limit]):
        half = 1 if p["half"] == "upper" else -1
        c = np.array(p["center"], float) * k
        solo = sum(1 for q in data["pieces"] if q["half"] == p["half"]) == 1
        out_dir = c - n * float(c @ n)
        away = choreo.unit(out_dir) if np.linalg.norm(out_dir) > 1e-3 else np.zeros(3)
        crumb = 0 if solo or p["id"] in keep else 1 - (p["volume"] / vmax) ** 0.33
        v = n * half * layer.get("separate", 2) * (1 - 0.4 * crumb) + away * layer.get("outward", 0.5) * (s0 + (s1 - s0) * rng.random()) * crumb + (0 if solo else bias)
        sz = [round(x * k, 4) for x in p["size"]]
        out.append({"id": p["id"], "o": [round(float(x), 5) for x in c], "v": [round(float(x), 5) for x in v],
                    "h": half, "d": round(float(layer.get("holdSeconds", 0) + (0 if solo else crack) + crumb * layer.get("secondaryDelaySeconds", 0) + rng.random() * layer.get("staggerSeconds", 0) * crumb), 5),
                    "l": round(float(l0 + (l1 - l0) * rng.random()), 5), "a": [round(float(x), 5) for x in choreo.unit(rng.normal(size=3))],
                    "w": round(math.radians(float(rng.uniform(r0, r1))) * (0.12 if solo else 1), 5), "s": sz, "g": 0.12 if solo else 1.0, "seam": sum(p["slots"]) > 0})
    plan_layer["pieces"] = out
    land(plan_layer, layer)


OWN_END = {"Ice": "melt", "Slate": "sink", "Basalt": "sink", "Rock": "sink", "Granite": "sink", "CrackedLava": "sink"}  # how loose pieces go when nobody says it


def land(pl: dict, layer: dict) -> None:
    """Everything that is thrown: no hanging in the air at the top of its way, a landing with hops, and an ending long enough to be seen."""
    G, R3 = pl["gravity"], np.array(pl["rotation"], float).reshape(3, 3)
    if G >= -1e-3:
        return
    up = R3[1]  # the world's up in the frame of a thing that stands turned
    if up[1] < 0.9999:
        pl["up"] = [round(float(x), 6) for x in up]
    if not layer.get("hang"):
        k = choreo.brisk(max((float(up @ np.array(q["v"])) / -(G * q.get("g", 1)) for q in pl["pieces"] if q.get("g", 1) > 0.5), default=0.0)) if layer.get("direction", (0, 1, 0))[1] > 0.5 else 1.0
        if k > 1:
            pl["gravity"] = G = round(G * k * k, 5)
            for q in pl["pieces"]:
                q["v"] = [round(x * k, 5) for x in q["v"]]
    if pl.get("floor") is None:
        return
    for q in pl["pieces"]:
        if q.get("g", 1) < 0.5:  # the two heavy halves of a cut thing drift, they do not hop
            continue
        world = {**q, "o": R3 @ np.array(q["o"]), "v": R3 @ np.array(q["v"])}
        b = choreo.settle(world, G * q.get("g", 1), pl["drag"], pl["floor"], layer.get("hole"))
        if b:
            q["b"] = b if "up" not in pl else [[s[0], *(round(float(x), 5) for x in R3.T @ np.array(s[1:4])), *(round(float(x), 5) for x in R3.T @ np.array(s[4:7])), *s[7:]] for s in b]
            e = choreo.lying(q, up)
            if e:
                q["e"] = e
    if any("e" in q for q in pl["pieces"]) and pl["ending"] != "shrink":
        mean = sum(q["l"] for q in pl["pieces"]) / len(pl["pieces"])
        pl["fade"] = round(max(pl["fade"], min(0.5, (0.7 if pl["ending"] == "melt" else 0.45) / max(mean, 1e-6))), 4)


def keep_shape(pl: dict, layer: dict, built: dict) -> None:
    """Give each loose piece its mesh's own proportions, so a long stone stays long and a slab stays flat."""
    from .core import read_json
    share = []
    for a in [layer.get("asset"), *layer.get("variants", [])]:
        b = built.get(a, {})
        size = [1, 1, 1]
        if b.get("status") == "ready" and "mesh" in b["files"]:
            size = next(iter(read_json(b["files"]["mesh"], 64 << 20)["parts"].values()))["size"]
        share.append([x / max(size) for x in size])
    for i, q in enumerate(pl["pieces"]):
        q["s"] = [round(a * b, 5) for a, b in zip(q["s"], share[i % len(share)])]
        x, y, z = q["s"]
        lies = y < 0.3 * min(x, z) or y < 0.5 * max(x, z) and y <= 1.2 * min(x, z) or ("long" if y > 1.9 * max(x, z) else False)
        if lies and q.get("b") and "up" not in pl and q.get("g", 1) > 0.5:  # bank notes, coins and plates come down on their flat side, shell cases and splinters lie
            b = choreo.settle(q, pl["gravity"] * q.get("g", 1), pl["drag"], pl["floor"], layer.get("hole"), lies)
            if b:
                q["b"] = b
                e = choreo.lying(q)
                if e:
                    q["e"] = e


def tier_layers(eff: Effect, tier: str, presets: dict) -> list[dict]:
    q = eff.data.get("quality", {})
    derived = tier == "emergency" and "emergency" not in q
    table = q.get("low" if derived else tier, {})
    out = [m for raw in eff.data["layers"] if (m := merged_layer(raw, table.get(raw["id"]), presets)).get("enabled", True)]
    if derived:  # the minimal fallback keeps only what tells the player what happened
        top = max((l.get("importance", 5) for l in out), default=5)
        out = [l for l in out if l.get("importance", 5) >= min(7, top)]
    return out


def compile_tier(eff: Effect, tier: str, project, built: dict[str, dict]) -> dict:
    d, seed = eff.data, eff.data["seed"]
    layers = []
    for layer in tier_layers(eff, tier, project.presets()):
        pl = compile_layer(layer, eff, seed, project)
        if pl["kind"] == "fracture":
            b = built.get(layer["asset"], {})
            if b.get("status") == "ready":
                from .core import read_json
                attach_fracture(pl, layer, read_json(b["files"]["fracture"], 64 << 20), seed)
            else:  # keep the event and a readable two-piece split when the prepared cut has not been baked
                pl["pieces"] = [{"id": h, "o": [0, s * 0.5, 0], "v": [s * 1.0, s * 2.0, 0], "d": layer.get("holdSeconds", 0), "l": choreo.pair(layer["lifetimeSeconds"])[0], "a": [0, 0, 1], "w": 0.1 * s,
                                 "s": [4, 1, 4], "g": 0.12, "seam": True} for h, s in (("upper-1", 1), ("lower-1", -1))]
        elif pl["kind"] == "volume" and "flow" in layer:
            b = built.get(layer["flow"], {})
            if b.get("status") != "ready":
                raise FlameError(f"The simulated way '{layer['flow']}' is not made.", "missing-asset", f"layers.{layer['id']}.flow")
            from .core import read_json
            f = read_json(b["files"]["flow"], 16 << 20)
            pl["flow"] = {k: f[k] for k in ("count", "moments", "seconds", "way", "born", "low", "span")}
            if pl["count"] > f["count"]:
                pl["count"], pl["bits"] = f["count"], pl["bits"][: 16 * f["count"]]
        elif pl["kind"] in ("debris", "orbit") and layer.get("keepShape"):
            keep_shape(pl, layer, built)
        layers.append(pl)
    dur = d["durationSeconds"]
    events = [{"t": round(t, 9), "k": "marker", "id": m, "p": 0, "x": dur} for m, t in eff.markers.items()]
    for l in layers:
        stop, finish = round(choreo.wall(l, l["stop"]), 9), round(choreo.wall(l, l["finish"]), 9)
        events.append({"t": l["start"], "k": "start", "id": l["id"], "p": l["priority"], "x": finish})
        if l["stop"] < l["finish"] and l["stop"] > l["start"]:
            events.append({"t": stop, "k": "stop", "id": l["id"], "p": l["priority"], "x": finish})
        events.append({"t": finish, "k": "end", "id": l["id"], "p": l["priority"], "x": finish})
    plan = {"format": PLAN_FORMAT, "id": eff.id, "tier": tier, "duration": dur, "runtime": RUNTIME_VERSION, "seed": seed,
            "anchor": d.get("anchor") or next((b["id"] for b in d.get("bindings", [])), None),
            "loop": {"from": eff.markers[d["loop"]["from"]], "to": eff.markers[d["loop"]["to"]]} if "loop" in d else None,
            "markers": [{"id": m, "t": round(t, 9)} for m, t in sorted(eff.markers.items(), key=lambda x: x[1])],
            "bindings": [{k: v for k, v in row.items() if v is not None} for row in ({"id": b["id"], "kind": b["kind"], "required": b.get("required", False), "follow": b.get("follow", "continuous"), "onMissing": b.get("onMissing", "cancel" if b.get("required") else "fade"),
                          "fallback": b.get("fallback"), "allowDrive": b.get("allowDrive"), "part": b.get("part"), "parent": b.get("parent"), "offset": b.get("offset"), "rotation": _mat(b["rotation"]) if "rotation" in b else None} for b in d.get("bindings", []))],
            "events": sort_events(events), "layers": layers}
    return {k: v for k, v in plan.items() if v is not None}


def budget(plan: dict, built: dict[str, dict]) -> dict:
    """Static upper estimates. These are planning numbers, not measurements. Parts, beams and lights are the most there are at one time."""
    dur = plan["duration"]
    N = max(128, min(4096, int(dur * 24)))
    ts = np.linspace(0, dur, N)
    parts, beams, lights, live, area, flecks = (np.zeros(N) for _ in range(6))
    emitters = bursts = tris = dynamic = 0
    for l in plan["layers"]:
        k = l["kind"]
        here = (ts >= l["start"] - dur / N) & (ts <= choreo.wall(l, l["finish"]) + dur / N)
        if k in schema.EMITTERS:
            emitters += 1
            life = (l["lifetime"][0] + l["lifetime"][1]) / 2
            size = float(np.mean([s for _, s in l["size"]]))
            if k == "burst":
                bursts += l["count"]
                n = np.where((ts >= l["start"]) & (ts < min(l["start"] + l["lifetime"][1], l["finish"])), l["count"], 0)
            else:
                rates = np.array([value(l["tracks"]["rate"], t) if l["start"] <= t < l["stop"] else 0 for t in ts])
                w = max(1, int(life / dur * N))
                n = np.convolve(rates, np.ones(w) / w, "full")[:N] * life
            live += n
            area += n * size * size * 0.35
        elif k in ("orbit", "debris", "fracture"):
            parts += here * len(l["pieces"])
        elif k == "shape":
            parts += here
        elif k == "card":
            beams += here
            sizes = [np.prod(sample(l["tracks"]["size"], choreo.own(l, t))) if on and choreo.alive(l, t) else 0 for t, on in zip(ts, here)]
            area += np.array(sizes, float)
        elif k == "bolt":
            segs = sum(len(x["p"]) // 3 - 1 for x in l["variants"][0]) * l["strands"]
            beams += here * segs * (2 if l["haloOpacity"] > 0 else 1)
        elif k in ("strand", "river"):
            beams += here * l["pieces"] * (2 if k == "strand" and len(l["tracks"]["loose"]["t"]) > 1 else 1)
        elif k == "ribbon":
            beams += here * 2 * min(10, l["segments"] // 2)
            tris += 4 * l["segments"] * l["across"]
            dynamic += 1
        elif k == "surface":
            tris += 4 * l["segments"] * l["across"]
            beams += here * 4 * min(12, max(4, l["segments"] // 5)) * (2 if l.get("accent") else 1)  # the default path; the triangles are the live-mesh path
            dynamic += 1 + len(l["patches"])
        elif k == "spine":
            parts += here * l["segments"]
        elif k == "volume":
            alive = min(1.0, (l["stop"] - l["start"]) / l["life"]) if l["mode"] == "trail" and not l["burst"] else 1.0  # a short trail never has all of its pieces in the air
            beams += here * math.ceil(l["count"] * alive) * (2 if l["lamps"] or l["heatSeconds"] else 1)
        elif k == "swarm":
            flecks += here * l["count"]
        elif k == "chain":
            parts += here * l["links"]
        elif k == "light":
            lights += here
    tex = {}
    for a, b in built.items():
        if b["status"] == "ready" and b["kind"] in ("texture", "flipbook") and any(l.get("asset") == a for l in plan["layers"]):
            tex[a] = b["info"]["resolution"] ** 2 * 4
        elif b["status"] == "ready" and b["kind"] in ("mesh", "fracture") and any(l.get("asset") == a for l in plan["layers"]):
            topo = b["info"].get("topology")
            if topo:
                tris += sum(t["triangles"] for t in topo.values())
    return {"burstParticles": int(bursts), "peakParticlesEstimate": int(round(live.max())), "emitters": emitters, "parts": int(parts.max()), "beams": int(beams.max()), **({"swarmFlecks": int(flecks.max())} if flecks.any() else {}), "lights": int(lights.max()), "meshTriangles": tris,
            "textures": len(tex), "textureBytesEstimate": int(sum(tex.values())), "peakTransparentStuds2": int(area.max()), "dynamicSurfaces": dynamic, "basis": "static estimate, not measured"}


@functools.cache
def _source() -> str:
    """Changing how plans are made must also change their key, or an old plan would be reused."""
    here = Path(__file__).parent
    return digest("source", *((here / f"{m}.py").read_text() for m in ("compile", "choreo", "volume", "motion", "curves", "timeline", "project", "rng", "xform")))


def compile_key(eff: Effect, tier: str, project, built: dict) -> str:
    presets = project.presets()
    used = {l["preset"]: presets[l["preset"]]["values"] for l in eff.data["layers"] if "preset" in l}
    sig = {a: [b["status"], b["evidence"], b["info"].get("resolution"), str(b["files"].get("fracture") or b["files"].get("mesh") or b["files"].get("image") or b["files"].get("flow") or "").rsplit("/", 2)[-2:]] for a, b in built.items()}
    clips = {}
    for l in eff.data["layers"]:
        if l["kind"] == "pose":
            from .motion import load_clip
            clips[l["clip"]] = load_clip(project.root, l["clip"])
    keep = {k: v for k, v in eff.data.items() if k in ("id", "seed", "durationSeconds", "bindings", "markers", "layers", "quality", "loop", "anchor")}
    keep["layers"] = [{k: v for k, v in l.items() if k not in ("label", "note")} for l in keep["layers"]]
    return digest("compile", COMPILER_VERSION, _source(), PLAN_FORMAT, RUNTIME_VERSION, tier, keep, used, sig, clips)
