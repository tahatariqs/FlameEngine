"""A sound design as data: sounds/<id>/sound.json. The script beside it writes this file; everything after reads only this file."""
from __future__ import annotations

import difflib
import math
import re
from pathlib import Path

from .core import ID_RE, Diagnostic, FlameError, digest, read_json, write_json
from .dsp import SPACES
from .dsp import check as check_fx

VERSION = 1
BUSES = {  # how much of the shared space each hears, who gives way to whom (5 leads), and how many may sound at once in a game
    "impacts": (0.30, 5, 6), "creatures": (0.34, 5, 3), "voices": (0.22, 5, 4), "abilities": (0.26, 4, 8), "weapons": (0.22, 4, 6), "destruction": (0.30, 3, 8), "movement": (0.18, 3, 6),
    "water": (0.24, 3, 6), "vehicles": (0.10, 3, 4), "footsteps": (0.14, 2, 6), "interface": (0.0, 4, 4), "ambience": (0.12, 1, 4), "music": (0.0, 1, 2)}
TOP = {"schemaVersion", "id", "title", "about", "seconds", "seed", "clip", "effect", "events", "space", "master", "moments", "layers", "loop", "tags", "fine"}
NOTES = {"boomy", "buried", "chopped", "copies", "dull", "empty-breath", "faint", "flat", "harsh", "hole", "in-a-silence", "lopsided", "no-room", "many-breaths", "masked", "mistaken", "muddy", "no-build", "no-settling", "off-time", "phase",
         "phone", "quieter-than-asked", "rival", "same-takes", "stray", "unheard", "weak-hit"}  # what a person may call fine; real faults stay faults
LAYER = {"name", "why", "source", "params", "at", "seconds", "gain", "pan", "chain", "send", "bus", "seed", "mute", "loop", "fade", "priority", "distance", "end"}
MASTER = {"loudness": (-40, -6), "peak": (-12, 0), "glue": (0, 1), "width": (0, 2), "phones": (0, 1.5), "tilt": (-1, 1), "duck": (0, 24)}
MOMENTS = {"climax": "the one moment the rest serves", "hush": "silence before a hit", "duck": "everything else steps back", "muffle": "the world goes dull", "slow": "pitch and time sag"}


def moment(v, events: dict, where: str = "at") -> float:
    """Seconds from 2.4, "hit", "hit+0.1" or "hit - 0.25"."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = re.fullmatch(r"\s*([A-Za-z_][\w-]*?)\s*(?:([+-])\s*(\d*\.?\d+))?\s*", str(v))
    if m and m[1] not in events and str(v).strip() in events:
        return float(events[str(v).strip()])
    if not m:
        raise FlameError(f"'{v}' is not a time.", "bad-time", where, 'Write seconds (2.4) or an event with an offset ("hit-0.1").')
    if m[1] not in events:
        near = difflib.get_close_matches(m[1], events, 2)
        raise FlameError(f"There is no event called '{m[1]}'.", "unknown-event", where, ("Did you mean " + " or ".join(near) + "? " if near else "") + ("Events: " + ", ".join(events) if events else "This sound has no events yet."))
    return float(events[m[1]]) + (float(m[3]) * (-1 if m[2] == "-" else 1) if m[3] else 0.0)


def problems(d: dict) -> list[Diagnostic]:
    """Everything wrong with a recipe, each with where and how to fix it."""
    from . import library_sources
    out: list[Diagnostic] = []

    def bad(path, message, fix="", severity="error", code="recipe"):
        out.append(Diagnostic(severity, code, message, path, fix))

    def number(v, lo, hi, path, name):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
            bad(path, f"{name} must be a number from {lo} to {hi}, not {v!r}.", "Pick a value inside the range.")
            return False
        return True

    def track(v, lo, hi, path, name):
        if isinstance(v, (list, tuple)):
            if not v or any(not isinstance(p, (list, tuple)) or len(p) < 2 for p in v):
                return bad(path, f"{name} as a curve is a list of [time, value].", "For example [[0, -6], [1.5, 0]].")
            if any(b[0] < a[0] for a, b in zip(v, v[1:])):
                return bad(path, f"The times in {name} must go forward.", "Sort the points.")
            for i, p in enumerate(v):
                number(p[1], lo, hi, f"{path}.{i}", name)
        else:
            number(v, lo, hi, path, name)
    if not isinstance(d, dict):
        return [Diagnostic("error", "recipe", "A sound recipe must be a JSON object.", "", "")]
    if d.get("schemaVersion") != VERSION:
        bad("schemaVersion", f"This recipe says version {d.get('schemaVersion')!r}; this Flame Audio reads version {VERSION}.", f'Set "schemaVersion": {VERSION}.' if not isinstance(d.get("schemaVersion"), int) or d["schemaVersion"] < VERSION else "Update Flame Audio.")
    for k in set(d) - TOP:
        bad(k, f"'{k}' is not part of a recipe.", "Known: " + ", ".join(sorted(TOP)))
    if not ID_RE.match(str(d.get("id", ""))):
        bad("id", "The id must be lower-case words joined by dashes.", "For example sea-dragon.")
    if not number(d.get("seconds"), 0.02, 600, "seconds", "seconds"):
        return out
    events = d.get("events") or {}
    for k, v in events.items():
        number(v, -10, 600, f"events.{k}", f"event {k}")
    sp = d.get("space") or {}
    if sp.get("kind", "outdoor") not in (*SPACES, "none"):
        bad("space.kind", f"'{sp['kind']}' is not a place Flame knows.", "Choices: " + ", ".join(SPACES) + ", none")
    for k, v in (d.get("master") or {}).items():
        if k not in MASTER:
            bad(f"master.{k}", f"'{k}' is not a master setting.", "It has: " + ", ".join(MASTER))
        else:
            number(v, *MASTER[k], f"master.{k}", k)
    names, layers = set(), d.get("layers")
    if not isinstance(layers, list) or not layers:
        bad("layers", "A sound needs at least one layer.", "Add one in the script, for example s.impact(1.0).")
        return out
    for i, l in enumerate(layers):
        w = f"layers.{l.get('name', i)}"
        for k in set(l) - LAYER:
            near = difflib.get_close_matches(k, LAYER, 1)
            bad(f"{w}.{k}", f"'{k}' is not part of a layer.", (f"Did you mean {near[0]}? " if near else "") + "Known: " + ", ".join(sorted(LAYER)))
        if not l.get("name") or l["name"] in names:
            bad(w, "Every layer needs a name of its own.", "Rename one of them.")
        names.add(l.get("name"))
        if l.get("bus", "abilities") not in BUSES:
            bad(f"{w}.bus", f"There is no mixing group '{l['bus']}'.", "Groups: " + ", ".join(BUSES))
        try:
            at = moment(l.get("at", 0), events, f"{w}.at")
            if at > d["seconds"]:
                bad(f"{w}.at", f"It starts at {at:.2f} s, after the sound has ended ({d['seconds']} s).", "Start it earlier or lengthen the sound.", "warning", "late")
        except FlameError as e:
            out += e.diagnostics
        if "seconds" in l:
            number(l["seconds"], 0.01, 600, f"{w}.seconds", "seconds")
        track(l.get("gain", 0), -90, 24, f"{w}.gain", "gain")
        track(l.get("pan", 0), -1, 1, f"{w}.pan", "pan")
        if "send" in l:
            number(l["send"], 0, 1.5, f"{w}.send", "send")
        if "distance" in l:
            track(l["distance"], 0, 5000, f"{w}.distance", "distance")
        try:
            for p, m, f in library_sources().check(l.get("source"), l.get("params") or {}, f"{w}.params"):
                bad(p, m, f)
        except FlameError as e:
            out += [Diagnostic("error", x.code, x.message, f"{w}.source", x.fix) for x in e.diagnostics]
        for j, step in enumerate(l.get("chain") or []):
            for p, m, f in check_fx(step, f"{w}.chain.{j}"):
                bad(p, m, f)
    for i, k in enumerate(d.get("fine") or []):
        if not any(l.get("name") == k or str(l.get("name", "")).startswith(f"{k}/") for l in layers) and k not in NOTES:
            bad(f"fine.{i}", f"There is no sound and no note called '{k}'.", "Sounds here: " + ", ".join(sorted({str(l.get("name", "")).split("/")[0] for l in layers})[:20]) + ". Notes: " + ", ".join(sorted(NOTES)))
    for i, m in enumerate(d.get("moments") or []):
        if m.get("do") not in MOMENTS:
            bad(f"moments.{i}", f"'{m.get('do')}' is not something a moment can do.", "Choices: " + ", ".join(MOMENTS))
        try:
            moment(m.get("at", 0), events, f"moments.{i}.at")
        except FlameError as e:
            out += e.diagnostics
        for k in m.get("keep") or []:
            if not any(l.get("name") == k or str(l.get("name", "")).startswith(k + "/") for l in d.get("layers") or []):
                bad(f"moments.{i}.keep", f"There is no sound called '{k}' to keep.", "There are: " + ", ".join(sorted({str(l.get("name", "")).split("/")[0] for l in d.get("layers") or []})[:20]))
    return out


def load(path: Path) -> dict:
    d = read_json(path)
    if bad := [p for p in problems(d) if p.severity == "error"]:
        raise FlameError(f"{path.name} has {len(bad)} problem(s).", diagnostics=bad)
    return d


def save(path: Path, d: dict) -> None:
    write_json(path, d)


def key(d: dict) -> str:
    return digest(d)
