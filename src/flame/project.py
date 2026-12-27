"""Projects on disk: locate, load, migrate and validate effects."""
from __future__ import annotations

import copy
import dataclasses
import difflib
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema

from . import SCHEMA_VERSION, modules, schema
from .core import ID_RE, Diagnostic, FlameError, find_root, make_root, read_json
from .timeline import resolve_markers, time_at

TIERS = ("low", "medium", "high", "emergency")
_PRESETS = Path(__file__).parent / "presets"

# v1 fixtures named only a texture recipe. v2 names the movement preset too.
_V1_PRESET = {"tapered-streak": "spark-fan", "soft-dust": "dust-lag"}


def migrate_1_to_2(d: dict) -> dict:
    """v1 -> v2: bursts name their movement preset explicitly instead of inheriting one from the texture recipe."""
    d = copy.deepcopy(d)
    recipes = {a.get("id"): a.get("recipe") for a in d.get("assets", []) if isinstance(a, dict)}
    for layer in d.get("layers", []):
        if isinstance(layer, dict) and layer.get("kind") == "burst" and "preset" not in layer:
            p = _V1_PRESET.get(recipes.get(layer.get("asset")))
            if p:
                layer["preset"] = p
    d["schemaVersion"] = 2
    return d


MIGRATIONS = {1: migrate_1_to_2}


def migrate(d: dict) -> tuple[dict, list[str]]:
    v = d.get("schemaVersion") if isinstance(d, dict) else None
    if not isinstance(v, int) or isinstance(v, bool):
        raise FlameError("schemaVersion is missing or is not a whole number.", "schema-version", "schemaVersion",
                         f"Add \"schemaVersion\": {SCHEMA_VERSION}.")
    if v > SCHEMA_VERSION:
        raise FlameError(f"This effect uses schema {v}; this copy of Flame understands up to {SCHEMA_VERSION}. "
                         "Opening it could silently drop settings.", "future-schema", "schemaVersion", "Update Flame.")
    notes = []
    while v < SCHEMA_VERSION:
        if v not in MIGRATIONS:
            raise FlameError(f"No migration exists from schema {v}.", "schema-version", "schemaVersion")
        d = MIGRATIONS[v](d)
        notes.append(f"schema {v} -> {v + 1}: {MIGRATIONS[v].__doc__.split(': ', 1)[1]}")
        v = d["schemaVersion"]
    return d, notes


@dataclass
class Effect:
    data: dict
    path: Path
    markers: dict[str, float] = field(default_factory=dict)
    migrated: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.data["id"]


class Project:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.state = self.root / ".flame"

    @classmethod
    def find(cls, start: Path) -> "Project":
        return cls(find_root(start))

    @classmethod
    def init(cls, root: Path) -> tuple["Project", bool]:
        new = make_root(root, ("effects", "presets", "art"))
        return cls(root), new

    def effect_ids(self) -> list[str]:
        d = self.root / "effects"
        return sorted(p.name for p in d.iterdir() if (p / "effect.json").is_file()) if d.is_dir() else []

    def effect_path(self, eid: str) -> Path:
        if not ID_RE.match(eid):
            raise FlameError(f"'{eid}' is not a valid effect ID.", "invalid-id", fix="Use lowercase words joined by dashes.")
        return self.root / "effects" / eid / "effect.json"

    def presets(self) -> dict[str, dict]:
        """Project presets override the built-in ones with the same ID."""
        out = {}
        for d in (_PRESETS, self.root / "presets"):
            if d.is_dir():
                for p in sorted(d.glob("*.json")):
                    out[p.stem] = read_json(p)
        return out

    def load(self, eid: str) -> Effect:
        p = self.effect_path(eid)
        if not p.exists():
            if (p.parent / "scene.py").exists():
                raise FlameError(f"'{eid}' has a scene but has not been made yet.", "not-made", str((p.parent / "scene.py").relative_to(self.root)), f"flame make {eid}")
            known = self.effect_ids()
            near = difflib.get_close_matches(eid, known, 1)
            raise FlameError(f"There is no effect called '{eid}'.", "unknown-effect", str(p.relative_to(self.root)),
                             f"Did you mean '{near[0]}'?" if near else "Known effects: " + (", ".join(known) or "none yet"))
        data, notes = migrate(read_json(p))
        eff = Effect(data, p, migrated=notes)
        errors = [d for d in validate(eff, self) if d.severity == "error"]
        if errors:
            raise FlameError(f"'{eid}' has {len(errors)} problem(s).", diagnostics=errors)
        return eff


def _where(prefix: str, err_path) -> str:
    s = prefix
    for part in err_path:
        s += f"[{part}]" if isinstance(part, int) else (f".{part}" if s else str(part))
    return s


def _schema_errors(instance, sch, prefix: str) -> list[Diagnostic]:
    out = _raw_schema_errors(instance, sch, prefix)
    for i, x in enumerate(out):  # say which layer or asset it is by its name, not only by its number
        m = re.match(r"(layers|assets|markers|bindings)\[(\d+)\]", x.path) if not prefix else None
        row = instance[m[1]][int(m[2])] if m else None
        if isinstance(row, dict) and isinstance(row.get("id"), str):
            out[i] = dataclasses.replace(x, message=f"{m[1][:-1]} '{row['id']}': {x.message}")
    return out


def _raw_schema_errors(instance, sch, prefix: str) -> list[Diagnostic]:
    out = []
    for e in jsonschema.Draft202012Validator(sch).iter_errors(instance):
        where, msg, fix, code = _where(prefix, e.absolute_path), e.message if len(e.message) < 400 else f"{len(e.instance)} entries is more than the {e.validator_value} allowed here." if e.validator == "maxItems" else e.message[:300] + " ...", "", "schema"
        if e.validator == "additionalProperties":
            allowed = list(sch.get("properties", {})) if not e.absolute_path else list(e.schema.get("properties", {}))
            for extra in sorted(set(e.instance) - set(e.schema.get("properties", {}))):
                near = difflib.get_close_matches(extra, allowed, 1)
                out.append(Diagnostic("error", "unknown-field", f"'{extra}' is not a field here.", f"{where}.{extra}".lstrip("."),
                                      f"Did you mean '{near[0]}'?" if near else "Remove it, or check docs/effect.schema.json."))
            continue
        if e.validator == "anyOf":
            msg, fix = f"{str(e.instance)[:80]!r} does not fit any accepted form.", "Use a constant or keys like [[time, value, \"ease\"], ...]."
            best = jsonschema.exceptions.best_match([e])
            if best is not None and best is not e:
                msg += f" Closest: {best.message[:160]}"
        elif e.validator in ("minimum", "maximum"):
            code, fix = "out-of-range", f"Allowed: {e.schema.get('minimum', '-inf')} to {e.schema.get('maximum', 'inf')}."
        elif e.validator == "pattern":
            code = "invalid-format"
            fix = "Colors look like #FFB453." if "a-fA-F" in e.validator_value else "IDs are lowercase words joined by dashes."
        out.append(Diagnostic("error", code, msg, where, fix))
    return out


def _finite(x, path: str, out: list, depth: int = 0) -> None:
    if depth > 40:
        out.append(Diagnostic("error", "too-deep", "Nested too deeply.", path))
    elif isinstance(x, float) and not math.isfinite(x):
        out.append(Diagnostic("error", "non-finite", "Number is not finite.", path))
    elif isinstance(x, dict):
        for k, v in x.items():
            _finite(v, f"{path}.{k}" if path else str(k), out, depth + 1)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            _finite(v, f"{path}[{i}]", out, depth + 1)


def _unique(items, path: str, out: list) -> dict:
    seen: dict = {}
    for i, it in enumerate(items):
        iid = it.get("id") if isinstance(it, dict) else None
        if iid in seen:
            out.append(Diagnostic("error", "duplicate-id", f"The ID '{iid}' is used twice.", f"{path}[{i}].id",
                                  "Every ID in a list must be unique."))
        if iid is not None:
            seen[iid] = it
    return seen


def merged_layer(layer: dict, override: dict | None, presets: dict) -> dict:
    """preset values < layer < tier override. Bookkeeping such as `preset` never leaks into the result's values."""
    base = {**layer, **(override or {})}
    p = presets.get(base.get("preset", ""), {}).get("values", {})
    return {**p, **base}


def validate(eff: Effect, project: "Project") -> list[Diagnostic]:
    d, out = eff.data, []
    _finite(d, "", out)
    if out:
        return out
    out += _schema_errors(d, schema.effect_schema(), "")
    if out:
        return out
    if d["id"] != eff.path.parent.name:
        out.append(Diagnostic("error", "id-mismatch", f"The file says '{d['id']}' but lives in '{eff.path.parent.name}'.", "id",
                              "Make the folder name and the ID match."))
    presets = project.presets()
    bindings = _unique(d.get("bindings", []), "bindings", out)
    assets = _unique(d.get("assets", []), "assets", out)
    _unique(d["markers"], "markers", out)
    layers = _unique(d["layers"], "layers", out)
    if any(x.code == "duplicate-id" for x in out):
        return out
    try:
        eff.markers = resolve_markers(d["markers"])
    except FlameError as e:
        return out + e.diagnostics
    dur = d["durationSeconds"]
    for m, t in eff.markers.items():
        if not 0 <= t <= dur + 1e-9:
            out.append(Diagnostic("error", "marker-range", f"Marker '{m}' lands at {t:g} s, outside 0 to {dur:g} s.", f"markers.{m}"))
    if "loop" in d:
        a, b = (eff.markers.get(d["loop"][k]) for k in ("from", "to"))
        if a is None or b is None or b - a < 0.05:
            out.append(Diagnostic("error", "invalid-loop", "The loop needs two known markers at least 0.05 s apart.", "loop"))
    if d.get("anchor") and d["anchor"] not in bindings:
        out.append(Diagnostic("error", "unknown-binding", f"Anchor '{d['anchor']}' is not a binding.", "anchor"))
    hosts = {l["id"] for l in d["layers"] if isinstance(l, dict) and l.get("kind") in ("spine", "surface")}
    for i, b in enumerate(d.get("bindings", [])):
        seen, at = {b["id"]}, b
        while at and "parent" in at:
            up = at["parent"]
            if up in seen:
                out.append(Diagnostic("error", "binding-circle", f"'{b['id']}' ends up being carried by itself.", f"bindings[{i}].parent"))
                break
            if up not in bindings and up not in hosts:
                if at is b:
                    out.append(Diagnostic("error", "unknown-binding", f"'{up}' is neither a binding nor a creature or cloth layer.", f"bindings[{i}].parent", "Can be carried by: " + ", ".join([*bindings, *sorted(hosts)])))
                break
            seen.add(up)
            at = bindings.get(up)
    for i, b in enumerate(d.get("bindings", [])):
        if b.get("onMissing") == "fallback" and "fallback" not in b:
            out.append(Diagnostic("error", "missing-field", "onMissing 'fallback' needs a fallback position.", f"bindings[{i}].fallback"))
    if not modules.has("flame.assets"):  # Flame FX is not here: say so once and plainly, instead of failing somewhere inside
        need = [f"layer '{l['id']}' ({l['kind']})" for l in d["layers"] if l.get("kind") in schema.KINDS and l["kind"] not in schema.BASE_KINDS] + [f"asset '{a['id']}'" for a in d.get("assets", [])]
        if need:
            return out + [Diagnostic("error", "needs-module", f"This needs Flame FX, which is not installed: {', '.join(need[:4])}{' and more' if len(need) > 4 else ''}.", "layers", "Install Flame FX. Without it an effect can use: " + ", ".join(schema.BASE_KINDS) + ".")]
    for i, a in enumerate(d.get("assets", [])):
        from . import assets as asset_mod  # recipes live with their generators
        out += asset_mod.validate_asset(a, f"assets[{i}]", project)
    for t, table in d.get("quality", {}).items():
        for lid in table:
            if lid not in layers:
                out.append(Diagnostic("error", "unknown-layer", f"There is no layer '{lid}'.", f"quality.{t}.{lid}"))
            elif {"id", "kind"} & set(table[lid]):
                out.append(Diagnostic("error", "locked-field", "A quality tier cannot change a layer's id or kind.", f"quality.{t}.{lid}"))
    if out:
        return out
    seen = set()
    for t in (None, *TIERS):
        table = d.get("quality", {}).get(t, {}) if t else {}
        for i, raw in enumerate(d["layers"]):
            if t and raw["id"] not in table:
                continue
            where = f"quality.{t}.{raw['id']}" if t else f"layers[{i}]"
            for x in _check_layer({**raw, **table.get(raw["id"], {})}, where, eff, bindings, assets, presets, project):
                if not t and x.path.startswith(where):  # the name helps more than the number
                    x = dataclasses.replace(x, message=f"layer '{raw['id']}': {x.message}")
                same = (raw["id"], x.code, x.path[len(where):] if x.path.startswith(where) else x.path, x.message.removeprefix(f"layer '{raw['id']}': "))
                if same not in seen:  # a tier repeats what is wrong with the layer itself
                    seen.add(same)
                    out.append(x)
    return out


def _check_layer(layer, where, eff, bindings, assets, presets, project) -> list[Diagnostic]:
    out: list[Diagnostic] = []
    err = lambda code, msg, f="", fix="": out.append(Diagnostic("error", code, msg, f"{where}.{f}".rstrip("."), fix))
    kind = layer.get("kind")
    if kind not in schema.KINDS:
        near = difflib.get_close_matches(str(kind), list(schema.KINDS), 1)
        err("unknown-kind", f"'{kind}' is not a layer kind.", "kind", f"Did you mean '{near[0]}'?" if near else "Kinds: " + ", ".join(schema.KINDS))
        return out
    if "preset" in layer:
        p = presets.get(layer["preset"])
        if p is None:
            err("unknown-preset", f"There is no preset '{layer['preset']}'.", "preset", "Presets: " + ", ".join(presets))
            return out
        if kind not in p.get("for", []):
            err("preset-kind", f"Preset '{layer['preset']}' is for {', '.join(p.get('for', []))} layers.", "preset")
            return out
    full = merged_layer(layer, None, presets)
    out += _schema_errors(full, schema.layer_schema(kind), where)
    for need in schema.KINDS[kind][1]:
        if not any(n in full for n in need.split("|")):
            err("missing-field", f"A {kind} layer needs {need.replace('|', ' or ')}.", need.split("|")[0])
    if out:
        return out
    if kind not in ("post", "camera") and "binding" not in layer or layer.get("binding", None) not in (*bindings, None):
        err("unknown-binding", f"Binding '{layer.get('binding')}' is not declared.", "binding", "Bindings: " + ", ".join(bindings))
    if isinstance(full.get("to"), str) and full["to"] not in bindings:
        err("unknown-binding", f"'{full['to']}' is not a binding.", "to")
    if "from" in full and full["from"] not in bindings:
        err("unknown-binding", f"'{full['from']}' is not a binding.", "from")
    for f in ("startMarker", "endMarker", "cutMarker"):
        if f in full and full[f] not in eff.markers:
            err("unknown-marker", f"Marker '{full[f]}' does not exist.", f, "Markers: " + ", ".join(eff.markers))
    if "asset" in full:
        a = assets.get(full["asset"])
        if a is None:
            err("unknown-asset", f"Asset '{full['asset']}' is not declared.", "asset", "Assets: " + (", ".join(assets) or "none"))
        else:
            from .assets import asset_kind
            k = asset_kind(a, project)
            want = {"shape": {"mesh"}, "orbit": {"mesh"}, "debris": {"mesh"}, "fracture": {"fracture"}, "spine": {"mesh"}, "liquid": {"liquid"}, "volume": {"texture"}}.get(kind, {"texture", "flipbook"})
            if k not in want:
                err("asset-kind", f"'{full['asset']}' is a {k}; a {kind} layer needs {' or '.join(sorted(want))}.", "asset")
    refs = [(f, full[f], {"texture", "flipbook"} if f == "skin" and kind == "shape" else {"texture"}) for f in ("skin", "seamSkin", "accent", "finSkin", "bellySkin", "mouthSkin") if isinstance(full.get(f), str)]
    refs += [("variants", v, {"mesh"}) for v in full.get("variants", [])] if isinstance(full.get("variants"), list) else []
    refs += [("flow", full["flow"], {"flow"})] if kind == "volume" and "flow" in full else []
    refs += [("wear", v, {"texture"}) for v in full.get("wear", [])]
    for f, aid, want in refs:
        if aid not in assets:
            err("unknown-asset", f"Asset '{aid}' is not declared.", f, "Assets: " + (", ".join(assets) or "none"))
            continue
        from .assets import asset_kind as kind_of
        if kind_of(assets[aid], project) not in want:
            err("asset-kind", f"'{aid}' cannot be used as {f}; it needs a {' or '.join(want)}.", f)
            if k == "flipbook" and kind == "burst" and isinstance(full.get("lifetimeSeconds"), list):
                err("flipbook-lifetime", "A one-shot flipbook spreads its frames over the lifetime, so the lifetime must be one value.", "lifetimeSeconds")
    if kind in schema.EMITTERS and "lifetimeSeconds" not in full:
        err("missing-field", "Particles need lifetimeSeconds.", "lifetimeSeconds")
    if kind in schema.EMITTERS | schema.BALLISTIC_KINDS:
        for f in ("lifetimeSeconds", "speed", "spin"):
            v = full.get(f)
            if isinstance(v, list) and v[0] > v[1]:
                err("reversed-range", f"The range [{v[0]:g}, {v[1]:g}] runs backwards.", f)
        for f in ("size", "opacity", "color", "squash"):
            v = full.get(f)
            if kind in schema.EMITTERS and isinstance(v, list):
                ts = [k[0] for k in v]
                if ts[0] != 0 or ts[-1] != 1 or any(b <= a for a, b in zip(ts, ts[1:])):
                    err("curve-order", "Life curves start at 0, end at 1 and only move forward.", f)
    for i, q in enumerate(full.get("lamps", [])):
        for f in ("binding", "to"):
            if f in q and q[f] not in bindings:
                err("unknown-binding", f"'{q[f]}' is not a binding.", f"lamps[{i}].{f}", "Bindings: " + ", ".join(bindings))
    if kind == "volume" and (full["mode"] == "flow") != ("flow" in full):
        err("volume-flow", "A cloud with mode 'flow' needs 'flow', the id of a 'smoke-flow' asset, and only that one does.", "flow")
    if kind == "volume" and full["mode"] == "beam" and not full.get("lamps"):
        err("missing-field", "Dust in a beam needs the lamp that makes the beam.", "lamps")
    if kind == "volume" and full["mode"] == "fog" and "area" not in full:
        err("missing-field", "Fog needs 'area': how wide, high and deep it lies.", "area")
    if out:
        return out
    try:
        span = layer_span(full, eff)
        compile_tracks(full, kind, span[0], eff, where)
    except FlameError as e:
        return out + [Diagnostic("error", x.code, x.message, x.path or where, x.fix) for x in e.diagnostics]
    dur = eff.data["durationSeconds"]
    if span[0] < -1e-9 or span[1] > dur + 1e-6:
        err("outside-scene", f"The layer runs {span[0]:g} to {span[1]:g} s but the scene lasts {dur:g} s, so cleanup would cut it off.", "",
            "Lengthen durationSeconds or shorten the layer.")
    return out


def hi(v) -> float:
    return v[1] if isinstance(v, list) else v


def layer_span(layer: dict, eff: Effect) -> tuple[float, float, float]:
    """(start, stop, end): stop is when new output ends, end is when the last remnant is gone."""
    start = eff.markers.get(layer.get("startMarker"), 0.0) + layer.get("offsetSeconds", 0.0)
    kind = layer["kind"]
    stop = None
    if "endMarker" in layer:
        stop = eff.markers[layer["endMarker"]] + layer.get("endOffsetSeconds", 0.0)
    elif "durationSeconds" in layer:
        stop = start + layer["durationSeconds"]
    if stop is not None and stop <= start:
        raise FlameError(f"The layer ends at {stop:g} s, not after its start at {start:g} s.", "empty-layer")
    tail = 0.0
    if kind in schema.EMITTERS:
        tail = hi(layer["lifetimeSeconds"])
        stop = start if kind == "burst" else stop
    elif kind in schema.BALLISTIC_KINDS:
        tail = hi(layer["lifetimeSeconds"]) + layer.get("staggerSeconds", 0.0) + layer.get("secondaryDelaySeconds", 0.0) + layer.get("holdSeconds", 0.0) + layer.get("crackSeconds", 0.0)
        stop = start
    elif kind == "river":
        tail = layer["lifeSeconds"]
    elif kind == "trail":
        tail = layer["trailSeconds"]
    elif kind == "volume" and layer["mode"] == "trail":
        tail = layer.get("lifeSeconds", 3.0)
    elif kind == "pose" and stop is None:
        from .motion import load_clip
        clip = load_clip(eff.path.parents[2], layer["clip"])
        stop = start + clip["durationSeconds"] / layer.get("rate", 1.0)
    return start, stop, stop + tail


TRACKS = {
    "stream": {"rate": 1}, "card": {"size": 2, "opacity": 1, "color": "c", "spin": 1, "move": 3, "brightness": 1, "play": 1},
    "shape": {"size": 3, "opacity": 1, "color": "c", "spin": 1, "move": 3, "brightness": 1, "scroll": 2, "play": 1, "edgeGlow": 1, "edgeColor": "c"},
    "orbit": {"lift": 1, "radius": 1, "angle": 1, "lag": 1, "opacity": 1, "color": "c", "edgeGlow": 1, "edgeColor": "c"},
    "debris": {"color": "c", "edgeGlow": 1, "edgeColor": "c"}, "fracture": {"color": "c", "seamColor": "c", "open": 1, "hinge": 1, "seamGlow": 1, "edgeGlow": 1, "edgeColor": "c"},
    "bolt": {"width": 1, "color": "c", "haloColor": "c", "opacity": 1, "reveal": 1, "sweep": 1},
    "ribbon": {"width": 1, "curl": 1, "roll": 1, "twist": 1, "shapePhase": 1, "flow": 1, "tear": 1, "drift": 3, "reveal": 1,
               "opacity": 1, "color": "c", "rimColor": "c"},
    "surface": {"shapePhase": 1, "flow": 1, "spread": 1, "tension": 1, "opacity": 1, "color": "c", "accentColor": "c", "accentBrightness": 1, "rimColor": "c", "foldGlow": 1, "burn": 1, "burnColor": "c"},
    "spine": {"travel": 1, "jaw": 1, "headTurn": 3, "roll": 1, "sway": 1, "pulse": 1, "pulseColor": "c", "pulseStrength": 1, "opacity": 1, "color": "c", "markGlow": 1, "markColor": "c", "mouthGlow": 1, "mouthColor": "c"},
    "highlight": {"color": "c", "outline": "c", "opacity": 1, "outlineOpacity": 1},
    "wreck": {"burnt": 1, "heat": 1, "move": 3, "turn": 3},
    "strand": {"width": 1, "sag": 1, "pluck": 1, "reveal": 1, "loose": 1, "opacity": 1, "color": "c"}, "river": {"width": 1},
    "swarm": {"travel": 1, "size": 1, "color": "c", "hotColor": "c", "opacity": 1, "brightness": 1},
    "chain": {"reveal": 1, "slack": 1, "tighten": 1, "scatter": 1, "color": "c", "opacity": 1},
    "light": {"brightness": 1, "range": 1, "color": "c"},
    "post": {"brightness": 1, "contrast": 1, "saturation": 1, "tint": "c", "zoom": 1, "split": 1, "exposure": 1},
    "liquid": {"time": 1, "opacity": 1, "glow": 1, "deepColor": "c", "midColor": "c", "lightColor": "c", "foamColor": "c", "glowColor": "c"},
    "volume": {"rate": 1, "size": 1, "opacity": 1, "color": "c", "glow": 1, "glowColor": "c"},
    "lens": {"radius": 1, "strength": 1, "width": 1, "twist": 1},
    "camera": {"position": 3, "lookAt": 3, "fov": 1, "weight": 1, "shake": 1, "shakeTurn": 1, "roll": 1},
    "pose": {"weight": 1}, "reach": {"weight": 1}, "path": {"keys": 3, "turn": 3, "hoverAmount": 1},
}


def rgb(h: str) -> list[float]:
    return [round(int(h[i:i + 2], 16) / 255, 6) for i in (1, 3, 5)]


def _val(v, width) -> list[float]:
    if width == "c":
        return rgb(v)
    if isinstance(v, (int, float)):
        return [float(v)] * width
    return [float(x) for x in v]


def compile_tracks(layer: dict, kind: str, start: float, eff: Effect, where: str = "") -> dict:
    from .curves import compile_curve
    out = {}
    for name, width in TRACKS.get(kind, {}).items():
        if name not in layer:
            continue
        raw, n = layer[name], 3 if width == "c" else width
        keyed = isinstance(raw, list) and raw and isinstance(raw[0], (list, dict))
        keys = []
        for j, k in enumerate(raw if keyed else [[0, raw]]):
            if isinstance(k, list):
                k = {"t": k[0], "v": k[1], **({"ease": k[2]} if len(k) > 2 else {})}
            p = f"{where}.{name}[{j}]"
            row = {"t": round(time_at(k["t"], eff.markers, start, p), 9), "v": _val(k["v"], width), "ease": k.get("ease", "smooth")}
            for side in ("in", "out"):
                if side in k:
                    row[side] = _val(k[side], n)
            keys.append(row)
        try:
            out[name] = compile_curve(keys, n)
        except FlameError as e:
            e.diagnostics[0].path = f"{where}.{name}"
            raise
    return out
