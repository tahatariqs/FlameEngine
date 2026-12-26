"""Everything a game plays, baked into small files, with the list the runtime reads and the instructions for the person."""
from __future__ import annotations

import difflib
import math
import re
import shutil
from html import escape
from pathlib import Path

import numpy as np

from . import check, dsp, files, game, meters, render, rights, vary
from .core import Diagnostic, FlameError, digest, file_digest, read_json, write_json, write_text
from .places import BUTTONS
from .synth import RATE, db

FORMAT = 4  # goes up when the same recipe would give another file
MOST_BYTES, MOST_SECONDS = 20 * 2 ** 20, 7 * 60
RUNTIME = "0.1.0"
SOUND = {"takes", "group", "near", "far", "flat", "loop", "limit", "pitch", "level", "amount", "gap", "priority", "travel"}
KNOWN = {"schemaVersion", "volume", "groups", "sounds", "materials", "interface", "engines", "zones", "music", "help"}


def _file(s) -> Path:
    return s.root / "sounds" / "game.json"


def load(s) -> dict:
    f = _file(s)
    if not f.is_file():
        raise FlameError("This project has no sounds/game.json yet.", "no-game", str(f), "Run: flame audio game")
    d = read_json(f)
    bad = [Diagnostic("error", "game", f"'{k}' is not part of game.json.", k, "Known: " + ", ".join(sorted(KNOWN - {"help"}))) for k in set(d) - KNOWN]
    for i, o in (d.get("sounds") or {}).items():
        bad += [Diagnostic("error", "game", f"'{k}' is not a setting of a sound.", f"sounds.{i}.{k}", "Known: " + ", ".join(sorted(SOUND))) for k in set(o) - SOUND]
        if o.get("group") and o["group"] not in game.GROUPS:
            bad.append(Diagnostic("error", "game", f"There is no group '{o['group']}'.", f"sounds.{i}.group", "Groups: " + ", ".join(game.GROUPS)))
        if i not in s.ids():
            bad.append(Diagnostic("error", "not-found", f"There is no sound called '{i}'.", f"sounds.{i}", "You have: " + ", ".join(s.ids())))
    for g in d.get("groups") or {}:
        if g not in game.GROUPS:
            bad.append(Diagnostic("error", "game", f"There is no group '{g}'.", f"groups.{g}", "Groups: " + ", ".join(game.GROUPS)))
    if bad:
        raise FlameError(f"sounds/game.json has {len(bad)} problem(s).", diagnostics=bad)
    return d


HELP = {
    "sounds": "each sound of this project that goes into the game. Leave a setting out and Flame decides. takes: variations; group: " + ", ".join(game.GROUPS) + "; near and far: studs; flat: not in the world but in both ears; loop; limit: how many at once; pitch: how much it varies, 0.05 is 5 %; level: dB louder or softer. A sound whose script says loudness= keeps that against the others: -12 is 8 dB over -20",
    "materials": "floors and surfaces: {\"grass\": [\"step\", \"land\"], \"stone\": [\"step\", \"land\", \"hit\", \"slide\", \"break\"]}, or with how many versions of each: {\"grass\": {\"step\": 4, \"land\": 2}}. Can be: " + ", ".join(game.SURFACES) + ". Materials: " + ", ".join(game.FLOORS),
    "interface": "menu sounds: {\"kinds\": [\"hover\", \"press\"], \"pitch\": 1}. Kinds: " + ", ".join(BUTTONS),
    "engines": "{\"kart\": {\"idle\": 900, \"redline\": 6500, \"cylinders\": 4, \"size\": 1, \"rough\": 0.6, \"turbo\": 0, \"gears\": 5}}. Also wind, road, skid, shift, start, backfire, nitro: true, false, or a sound of your own: \"skid\": \"my-skid\"",
    "zones": "{\"woods\": {\"place\": \"forest\"}, \"boss\": {\"sound\": \"<your loop>\", \"events\": [{\"sound\": \"<id>\", \"every\": 9}]}}",
    "music": "tracks you bring: {\"calm\": {\"file\": \"audio/calm.ogg\"}, \"fight\": {\"stems\": [{\"file\": \"audio/fight.ogg\"}, {\"file\": \"audio/drums.ogg\", \"from\": 0.5}]}}. from: the intensity at which a stem joins",
    "groups": "{\"Combat\": {\"volume\": 1, \"duck\": 0}}: change a group's level, or how many dB it steps back when something bigger sounds"}
STARTERS = {
    "materials": {m: ["step", "land"] for m in ("grass", "stone", "wood", "metal", "sand")}, "interface": {"kinds": ["hover", "press", "confirm", "error", "open", "close", "reward", "coin"]},
    "engines": {"kart": {"idle": 900, "redline": 6500, "cylinders": 4, "size": 1, "rough": 0.6}}, "zones": {"woods": {"place": "forest"}}}


def start(s, add: list[str], write: bool = True) -> tuple[Path, dict, list[str]]:
    """Writes game.json, or adds what is new to the one that is there. Nothing in it is ever changed."""
    f = _file(s)
    d = read_json(f) if f.is_file() else {"schemaVersion": 1, "help": HELP, "sounds": {}}
    did = []
    for i in s.ids():
        if i not in d.setdefault("sounds", {}):
            d["sounds"][i] = {}
            did.append(i)
    for k in add:
        if k not in STARTERS:
            raise FlameError(f"Flame has no starter for '{k}'.", "unknown-starter", fix="Choices: " + ", ".join(STARTERS) + ". Music needs your own files.")
        if k not in d:
            d[k] = STARTERS[k]
            did.append(k)
    if write:
        write_json(f, d)
    return f, d, did


def size_of(d: dict) -> float:
    return max((float(l["params"]["size"]) for l in d["layers"] if isinstance((l.get("params") or {}).get("size"), (int, float)) and not l.get("mute") and (l.get("gain", 0) if not isinstance(l.get("gain"), list) else 0) > -14), default=1.0)


def group_of(d: dict) -> str:
    if d.get("clip") or d.get("effect"):
        return "Cinematic"
    n: dict = {}
    for l in d["layers"]:
        if not l.get("mute"):
            g = l.get("gain", 0) if not isinstance(l.get("gain"), list) else max(p[1] for p in l["gain"])
            k = game.OF_BUS.get(l.get("bus", "abilities"), "Abilities")
            n[k] = n.get(k, 0) + db(g) ** 2
    return max(n, key=n.get) if n else "Abilities"


def takes_for(d: dict, o: dict) -> int:
    if (o.get("group") or group_of(d)) == "Interface":  # a menu answers the same way every time
        return int(o.get("takes", 1))
    if o.get("loop") or d.get("loop") or d.get("clip"):
        return int(o.get("takes", 1))
    return int(o.get("takes") or (4 if d["seconds"] <= 2.5 else 3 if d["seconds"] <= 4 else 1))


def plan(s, d: dict) -> tuple[list[dict], dict]:
    """Every sound that will be in the pack: [{id, recipes, options}], and the rest of the manifest."""
    items, more = [], {"engines": {}, "zones": {}, "music": {}, "steps": {}}
    for i, o in (d.get("sounds") or {}).items():
        r = s.run(i)
        if o.get("loop") and not r.get("loop"):
            r = {**r, "loop": True}
        items.append({"id": i, "recipes": [vary.take(r, k, float(o.get("amount", 0.5))) for k in range(takes_for(r, o))], "o": o, "own": True})
    for m, acts in (d.get("materials") or {}).items():
        for a in (list(game.SURFACES) if acts == "all" else acts):
            r = game.surface(a, m)
            o = {"group": "Footsteps" if a in ("step", "land", "jump") else "Destruction" if a == "break" else "Combat", "level": {"step": 0, "land": 5, "jump": -1, "hit": -3, "drop": -5, "break": 0}.get(a, -7), "limit": 6 if a == "step" else 4, "far": {"step": 70, "land": 100, "jump": 70}.get(a, 160)}
            some = 1 if r.get("loop") else int(acts[a]) if isinstance(acts, dict) else 5 if a == "step" else 3
            items.append({"id": f"{a}-{m}", "recipes": [vary.take(r, k, 0.8) for k in range(some)], "o": o})
            if a in ("step", "land"):
                more["steps"].setdefault(a, {})[m] = f"{a}-{m}"
    ui = d.get("interface") or {}
    for k in ui.get("kinds") or []:
        items.append({"id": f"ui-{k}", "recipes": [game.menu(k, float(ui.get("pitch", 1)))], "o": {"group": "Interface", "flat": True, "level": {"hover": -8, "type": -4, "press": -1, "level-up": 4, "reward": 3}.get(k, 0), "pitch": 0.02 if k in ("hover", "press", "type") else 0}})
    for k, o in (d.get("engines") or {}).items():
        rs, more["engines"][k] = game.engine(k, o)
        for q, r in rs:
            part = q[len(k) + 1:]
            items.append({"id": q, "recipes": [r], "o": {"group": "Vehicles", "near": 14, "far": 320, "limit": 8, "level": {"wind": -7, "road": -7, "skid": -2, "shift": -4, "start": 1, "backfire": 2, "nitro": 5, "nitro-loop": 2}.get(part, 0)}})
        m, have = more["engines"][k], {i["id"] for i in items}
        for part, q in [*((p, m[p]) for p in game.PARTS if p in m), *(("loop", x) for x in [*m["pull"], *m["coast"]])]:
            if q not in have:  # a sound of the person's own, used as a part of the engine
                r = s.run(q)
                items.append({"id": q, "recipes": [{**r, "loop": True} if part in ("wind", "road", "skid", "loop") else r], "o": {"group": "Vehicles", "near": 14, "far": 320, "limit": 8}})
                have.add(q)
    taken = {i["id"] for i in items}
    for k, o in (d.get("zones") or {}).items():
        rs, more["zones"][k] = game.zone(k, o, taken)
        items += [{"id": q, "recipes": r, "o": op} for q, r, op in rs]
    seen: dict = {}
    for i in items:
        if i["id"] in seen:
            raise FlameError(f"Two sounds in the pack are called '{i['id']}'.", "same-name", i["id"], "Rename the sound, zone or engine.")
        seen[i["id"]] = 1
    return items, more


USUAL = {"Combat": -14, "Abilities": -14, "Cinematic": -14, "Dialogue": -18, "Destruction": -14, "Vehicles": -18, "Interface": -20, "Footsteps": -20, "Environment": -26, "Music": -18}  # LUFS a sound of this group is usually made at


def _bake(s, it: dict, out: Path, old: dict) -> tuple[dict, list, dict]:
    """Renders the takes of one sound, unless the files are still right. Returns its entry in the list, notes, and what each file is."""
    o, first = it["o"], it["recipes"][0]
    grp = o.get("group") or group_of(first)
    loop = bool(first.get("loop"))
    flat = bool(o.get("flat", grp in ("Cinematic", "Interface") and not {"near", "far"} & set(o)))  # who says how far it carries wants it to stand somewhere
    key = digest(FORMAT, [_own(r, s) for r in it["recipes"]], flat)
    names = [it["id"] if len(it["recipes"]) == 1 else f"{it['id']}-{i + 1}" for i in range(len(it["recipes"]))]
    paths = [out / "sounds" / f"{n}.ogg" for n in names]
    was, notes = old.get(it["id"]), []
    if was and was["key"] == key and all(p.is_file() and file_digest(p) == q for p, q in zip(paths, was["files"].values())):
        m = was["measured"]
    else:
        xs = []
        for r in it["recipes"]:
            x = render.render(r, s.root, s.cache)["mix"]
            x = x if flat and np.abs(x[:, 0] - x[:, 1]).max() > 0.02 else dsp.mono(x)
            if not loop:  # no dead air in front, none behind: the game's timing is the file's timing
                e = np.abs(x if x.ndim == 1 else x.max(1))
                last = np.flatnonzero(e > db(-60) * max(e.max(), 1e-9))
                x = x[:min(len(x), (last[-1] if len(last) else 0) + int(0.03 * RATE))].copy()
                k = min(len(x), int(0.02 * RATE))
                x[len(x) - k:] *= dsp.env_like(np.linspace(1, 0, k), x)
            xs.append(x / max(np.abs(x).max(), 1e-9) * db(-1.5))
        notes += [Diagnostic(n.severity, n.code, n.message, it["id"], n.fix) for n in check.alike(xs)]
        for p, x in zip(paths, xs):
            files.write(p, x)
            back = files.read(p)[0]
            if np.abs(back).max() < 0.05 or abs(len(back) - len(x)) > 0.05 * RATE:
                raise FlameError(f"{p.name} came out wrong: {len(back) / RATE:.2f} s instead of {len(x) / RATE:.2f} s.", "encode", str(p), "Run flame setup to check ffmpeg.")
        st = np.concatenate([xs[0], xs[0]]) if loop else xs[0]
        t, e = meters.moments(st if st.ndim == 2 else np.stack([st, st], 1), 0.02, 0.2)
        top = np.flatnonzero(e > e.max() - 10)
        m = {"loudest": round(float(np.mean([meters.loudest(x if x.ndim == 2 else np.stack([x, x], 1)) for x in xs])), 2), "seconds": round(max(len(x) for x in xs) / RATE, 4), "lead": 0 if loop else round(float(t[top[-1]] if len(top) else 0), 2), "channels": 1 if xs[0].ndim == 1 else 2}
    for p in paths:
        if p.stat().st_size > MOST_BYTES or m["seconds"] > MOST_SECONDS:
            notes.append(Diagnostic("error", "too-big", f"{p.name} is {p.stat().st_size / 2 ** 20:.1f} MB and {m['seconds']:.0f} s long; Roblox takes 20 MB and 7 minutes.", it["id"], "Make it shorter, or split it."))
    g, size = game.GROUPS[grp], size_of(first)
    asked = (first.get("master") or {}).get("loudness")
    own = max(-18.0, min(18.0, float(asked) - USUAL[grp])) if asked is not None and it.get("own") else 0.0  # louder or softer than such a sound usually is, as its script asks
    want = g[4] + float(o.get("level", 0)) + own + (max(-5.0, min(5.0, 2.2 * math.log2(size / 3))) if grp in ("Combat", "Abilities", "Destruction") and "level" not in o and asked is None else 0)
    if grp == "Interface" and "level" not in o:  # a long menu sound is a big moment: a legendary find must not be as shy as a click
        want += max(-2.0, min(7.0, 3 * math.log2(max(m["seconds"], 0.1) / 0.5)))
    vol = db(want - m["loudest"])
    if vol > 4:
        notes.append(Diagnostic("info", "quiet-file", f"{it['id']} is made of very short peaks; its volume in the game is held at 4.", it["id"], "Add a body or a tail if it should be louder."))
    big = grp in ("Combat", "Abilities", "Destruction", "Cinematic") and m["seconds"] > 0.8
    entry = {"files": names, "group": grp, "volume": round(min(4.0, vol), 3), "near": float(o.get("near", round(8 + 3 * size))), "far": float(o.get("far", round(90 + 60 * size))), "seconds": m["seconds"], "loop": loop, "flat": flat or None,
             "priority": int(o.get("priority", g[1])), "vary": float(o.get("pitch", 0 if loop or flat else 0.05)), "gap": float(o.get("gap", 0.03)), "limit": int(o.get("limit", 2 if grp == "Cinematic" else 4)), "lead": min(3.0, m["lead"]) if big and g[1] >= 4 else 0,
             "hit": None if loop else _hit(first, m["seconds"]), "travel": o.get("travel", True if big and size >= 5 and not flat else None)}
    return {k: v for k, v in entry.items() if v is not None}, notes, {"key": key, "files": {n: file_digest(p) for n, p in zip(names, paths)}, "measured": m, "bytes": sum(p.stat().st_size for p in paths)}


def _hit(d: dict, seconds: float) -> float | None:
    """When the blow lands inside the file, so a game can start on it: an event called hit, or else the climax the script named."""
    from .recipe import moment
    ev = d.get("events") or {}
    at = ev.get("hit") if "hit" in ev else next((m["at"] for m in d.get("moments") or [] if m["do"] == "climax"), None)
    t = None if at is None else round(float(moment(at, ev, "hit")), 3)
    return t if t and 0.02 < t < seconds - 0.05 else None


def _own(r: dict, s) -> list:
    """A recipe and the recordings in it; both decide what the file sounds like."""
    recs = [str(l["params"]["file"]) for l in r["layers"] if l["source"] == "recording"]
    return [{k: v for k, v in r.items() if k not in ("title", "about", "tags", "clip", "effect")}, [file_digest(s.path(f)) for f in recs if s.path(f).is_file()]]


def _music(s, d: dict, out: Path) -> tuple[dict, list, dict]:
    tracks, notes, used = {}, [], {}
    for k, o in (d.get("music") or {}).items():
        stems = o.get("stems") or ([{"file": o["file"]}] if o.get("file") else [])
        if not stems:
            raise FlameError(f"The track '{k}' has no file.", "music", f"music.{k}", 'Give "file": "audio/<name>.ogg", or "stems".')
        made, lengths = [], []
        for i, st in enumerate(stems):
            src = s.path(st["file"])
            if not src.is_file():
                raise FlameError(f"There is no file {st['file']}.", "missing-file", f"music.{k}", "Put your track in with: flame audio import <file> --licence <what you may do with it>")
            info = files.about(src)
            name = f"music-{k}" if len(stems) == 1 else f"music-{k}-{i + 1}"
            to = out / "sounds" / f"{name}{src.suffix.lower() if src.suffix.lower() in ('.ogg', '.mp3', '.wav', '.flac') else '.ogg'}"
            if src.suffix.lower() == to.suffix and info["bytes"] <= MOST_BYTES and (info.get("rate") or 0) <= 48000:
                shutil.copy2(src, to)
            else:
                to = to.with_suffix(".ogg")
                files.write(to, files.read(src)[0])
            if to.stat().st_size > MOST_BYTES or (info["seconds"] or 0) > MOST_SECONDS:
                notes.append(Diagnostic("error", "too-big", f"{src.name} is {to.stat().st_size / 2 ** 20:.1f} MB and {info['seconds']:.0f} s long; Roblox takes 20 MB and 7 minutes.", f"music.{k}", "Shorten or split it."))
            lengths.append(info["seconds"])
            made.append({"file": name, "volume": round(float(st.get("volume", 1)), 3)} | ({"from": float(st["from"])} if st.get("from") is not None else {}))
            used[name] = {"digest": file_digest(to), "path": to.name, "source": str(st["file"])}
        if max(lengths) - min(lengths) > 0.05:
            notes.append(Diagnostic("warning", "stems", f"The stems of '{k}' are not equally long ({min(lengths):.2f} to {max(lengths):.2f} s), so they will drift apart when they loop.", f"music.{k}", "Export them all from the same start to the same end."))
        from . import music
        x = files.read(s.path(stems[0]["file"]))[0]
        q = music.study(x)
        loud = meters.loudness(x if x.ndim == 2 else np.stack([x, x], 1))
        t = {"stems": made, "volume": round(min(4.0, db(game.GROUPS["Music"][4] + float(o.get("level", 0)) - loud)), 3), "loops": o.get("loop", True) is not False}
        if isinstance(o.get("loop"), list):
            t["loop"] = [float(v) for v in o["loop"]]
        elif o.get("loop", True) is True and q["loops"]:
            t["loop"] = [q["loops"][0]["start"], q["loops"][0]["end"]]
        if o.get("bpm") or q["bpm"]:
            t["bar"] = round(240 / float(o["bpm"]), 4) if o.get("bpm") else q["bar"]
            t["first"] = float(o.get("firstBeat", q["firstBeat"] or 0))
            if not o.get("bpm") and q["sure"] < 0.35:
                notes.append(Diagnostic("info", "tempo", f"The tempo of '{k}' is a guess ({q['bpm']:g}).", f"music.{k}", 'Write the real one: "bpm": 128.'))
        tracks[k] = t
    return tracks, notes, used


def ids(s) -> dict:
    f = s.root / "sounds" / "ids.json"
    return read_json(f) if f.is_file() else {}


def set_ids(s, pairs: list[tuple[str, str]]) -> tuple[int, list[Diagnostic]]:
    """Writes asset IDs the person got from Roblox. Knows which version of a file each belongs to, so a changed sound is not forgotten."""
    m = s.root / "build" / "audio-pack" / "pack.json"
    if not m.is_file():
        raise FlameError("There is nothing to give IDs to yet.", "no-pack", fix="Run: flame audio export")
    have = read_json(m)["files"]
    adopt(s, m.parent, have)
    d, notes = ids(s), []
    for name, v in pairs:
        name = re.sub(r"\.(ogg|mp3|wav|flac)$", "", name.strip().strip('"\','))
        num = re.search(r"(\d{4,})", str(v))
        if name not in have:
            near = difflib.get_close_matches(name, have, 2)
            raise FlameError(f"There is no file '{name}' in the pack. Nothing was saved.", "unknown-file", name, "Did you mean " + " or ".join(near) + "?" if near else "")
        if not num:
            raise FlameError(f"'{v}' is not an asset ID. Nothing was saved.", "bad-id", name, "An asset ID is a long number, as in rbxassetid://1234567890.")
        d[name] = {"id": int(num[1]), "digest": have[name]}
    seen: dict = {}
    for k, v in d.items():
        if v["id"] in seen:
            notes.append(Diagnostic("warning", "same-id", f"{k} and {seen[v['id']]} have the same asset ID.", k, "Check the list; every file has its own."))
        seen[v["id"]] = k
    write_json(s.root / "sounds" / "ids.json", d)
    _write_ids(s, s.root / "build" / "audio-pack", have)
    return len(pairs), notes


def parse_ids(text: str) -> list[tuple[str, str]]:
    out = []
    for line in text.splitlines():
        m = re.match(r"\s*[\"'\[]*([\w.-]+?)[\"'\]]*\s*[=:,;\s]\s*[\"']?(?:rbxassetid://)?(\d{4,})", line)
        if m:
            out.append((m[1], m[2]))
    return out


def lua(v, depth=0) -> str:
    pad, end = "\t" * (depth + 1), "\t" * depth
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return f"{v:g}" if float(v) != int(v) else str(int(v))
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(v, (list, tuple)):
        flat = "{ " + ", ".join(lua(x, depth + 1) for x in v) + " }" if v else "{}"
        return flat if len(flat) < 100 and "\n" not in flat else "{\n" + "".join(f"{pad}{lua(x, depth + 1)},\n" for x in v) + end + "}"
    ks = {k: (k if re.fullmatch(r"[A-Za-z_]\w*", k) and k not in ("end", "for", "in", "do", "if", "or", "and", "not", "nil", "true", "false", "then", "else", "while", "until", "repeat", "return", "local", "function", "break") else f'["{k}"]') for k in v}
    flat = "{ " + ", ".join(f"{ks[k]} = {lua(x, depth + 1)}" for k, x in v.items()) + " }" if v else "{}"
    return flat if depth and len(flat) < 110 and "\n" not in flat else "{\n" + "".join(f"{pad}{ks[k]} = {lua(x, depth + 1)},\n" for k, x in v.items()) + end + "}"


def adopt(s, out: Path, files_then: dict) -> int:
    """IDs somebody typed straight into FlameSoundIds.luau are kept as if `flame audio ids` had been told."""
    f, d, n = out / "FlameSoundIds.luau", ids(s), 0
    if not f.is_file():
        return 0
    for name, num in re.findall(r'^\s*\[?"?([\w.-]+?)"?\]?\s*=\s*"?(?:rbxassetid://)?(\d+)', f.read_text(encoding="utf-8"), re.M):
        if int(num) and d.get(name, {}).get("id") != int(num) and name in files_then:
            d[name], n = {"id": int(num), "digest": files_then[name]}, n + 1
    if n:
        write_json(s.root / "sounds" / "ids.json", d)
    return n


def _write_ids(s, out: Path, have: dict) -> tuple[list, list]:
    """The module with asset IDs. 0 means: not imported yet."""
    known = ids(s)
    gone = [n for n in have if n not in known]
    stale = [n for n in have if n in known and known[n].get("digest") != have[n]]
    rows = "".join(f'\t["{n}"] = {known.get(n, {}).get("id", 0)},{"" if n in known and n not in stale else "  -- not imported yet" if n in gone else "  -- the sound changed after this ID was made; import it again"}\n' for n in have)
    write_text(out / "FlameSoundIds.luau", "--!strict\n-- Your asset IDs, one for each file in sounds/. 0 is silent. Written by `flame audio ids`; you can also type them in here.\nreturn {\n" + rows + "} :: { [string]: number }\n")
    _model(out)
    return gone, stale


def _model(out: Path) -> None:
    """One file for Studio's "Insert from File", for people without Rojo."""
    n = iter(range(1, 10 ** 6))

    def script(name, src, kids=""):
        return f'<Item class="ModuleScript" referent="F{next(n)}"><Properties><string name="Name">{escape(name)}</string><ProtectedString name="Source"><![CDATA[{src.replace("]]>", "]]]]><![CDATA[>")}]]></ProtectedString></Properties>{kids}</Item>'
    rt = out / "FlameAudio"
    kids = "".join(script(p.stem, p.read_text(encoding="utf-8")) for p in sorted(rt.glob("*.luau")) if p.stem != "init")
    body = script("FlameAudio", (rt / "init.luau").read_text(encoding="utf-8"), kids) + script("FlameSounds", (out / "FlameSounds.luau").read_text(encoding="utf-8")) + script("FlameSoundIds", (out / "FlameSoundIds.luau").read_text(encoding="utf-8"))
    write_text(out / "FlameAudio.rbxmx", f'<roblox version="4">{body}</roblox>\n')


def runtime() -> Path:
    here = Path(__file__).resolve()
    for p in (here.parent / "data" / "runtime" / "FlameAudio", here.parents[2] / "runtime" / "roblox" / "FlameAudio"):
        if (p / "init.luau").is_file():
            return p
    raise FlameError("The Roblox part of Flame Audio is missing from this install.", "broken-install", fix="Install Flame Audio again.")


def export(s, out: Path | None = None, say=None, force: bool = False) -> dict:
    d = load(s)
    out = out or s.root / "build" / "audio-pack"
    items, more = plan(s, d)
    if not items and not d.get("music"):
        raise FlameError("sounds/game.json asks for nothing.", "empty-pack", fix="Add a sound to it. flame audio game puts in everything you have.")
    recs = {str(l["params"]["file"]) for i in items for r in i["recipes"] for l in r["layers"] if l["source"] == "recording"} | {str(x["file"]) for t in (d.get("music") or {}).values() for x in (t.get("stems") or [t]) if x.get("file")}
    notes, credit = rights.may_ship(s, sorted(recs))
    if stop := [n for n in notes if n.severity == "error"]:
        raise FlameError(f"{len(stop)} recording(s) may not go into a game yet. Nothing was written.", diagnostics=stop)
    was = read_json(out / "pack.json") if (out / "pack.json").is_file() else {}
    typed = adopt(s, out, was.get("files") or {})
    if typed:
        notes.append(Diagnostic("info", "typed-ids", f"Kept {typed} asset ID(s) that were typed into FlameSoundIds.luau.", "sounds/ids.json"))
    was = {} if force else was
    (out / "sounds").mkdir(parents=True, exist_ok=True)
    sounds, made = {}, {}
    for n, it in enumerate(items):
        if say:
            say(f"[{n + 1}/{len(items)}] {it['id']}")
        sounds[it["id"]], more_notes, made[it["id"]] = _bake(s, it, out, was.get("made") or {})
        notes += more_notes
        write_json(out / "pack.json", {**was, "made": {**(was.get("made") or {}), **made}})  # a stopped export goes on where it was
    more["music"], more_notes, tracks = _music(s, d, out)
    notes += more_notes
    groups = {k: {"volume": g[0], "priority": g[1], "duck": g[2], "voices": g[3]} | {a: b for a, b in (d.get("groups") or {}).get(k, {}).items() if a in ("volume", "priority", "duck", "voices")} for k, g in game.GROUPS.items()}
    have = {n: q for m in made.values() for n, q in m["files"].items()} | {n: v["digest"] for n, v in tracks.items()}
    keep = {f"{n}.ogg" for m in made.values() for n in m["files"]} | {v["path"] for v in tracks.values()}
    for p in (out / "sounds").iterdir():  # only what an earlier export put there
        if p.name not in keep and p.stem in (was.get("files") or {}):
            p.unlink()
    write_text(out / "FlameSounds.luau", "--!strict\n-- What every sound is: its files, level, reach and manners. Written by `flame audio export`; change sounds/game.json instead.\nreturn " + lua({"version": 1, "volume": float(d.get("volume", 1)), "groups": groups, "sounds": sounds} | {k: v for k, v in more.items() if v}) + "\n")
    to = out / "FlameAudio"
    if to.exists():
        shutil.rmtree(to)
    shutil.copytree(runtime(), to)
    write_json(out / "pack.json", {"schemaVersion": 1, "runtime": RUNTIME, "files": have, "made": made, "sounds": sounds, "music": more["music"]})
    gone, stale = _write_ids(s, out, have)
    write_json(out / "default.project.json", {"name": "FlameAudioPack", "tree": {"$className": "Folder", "FlameAudio": {"$path": "FlameAudio"}, "FlameSounds": {"$path": "FlameSounds.luau"}, "FlameSoundIds": {"$path": "FlameSoundIds.luau"}}})
    write_text(out / "CREDITS.md", credit)
    size = sum((out / "sounds" / f).stat().st_size for f in keep)
    write_text(out / "Example.client.luau", _example(sounds, more))
    write_text(out / "INSTALL.md", _install(sounds, more, have, gone, stale, size))
    for n in stale:
        notes.append(Diagnostic("warning", "changed-sound", f"{n} changed after its asset ID was made, so the game would play the old one.", n, "Import the new file and set its ID again."))
    return {"out": out, "sounds": sounds, "more": more, "files": len(have), "bytes": size, "missing": gone, "stale": stale, "diagnostics": notes, "rebaked": sum(1 for k, v in made.items() if (was.get("made") or {}).get(k, {}).get("key") != v["key"])}


def _example(sounds: dict, more: dict) -> str:
    one = next((k for k, v in sounds.items() if not v.get("loop") and v["group"] not in ("Interface", "Footsteps", "Environment", "Vehicles")), None)
    L = ["-- A LocalScript that tries what is in the pack. Put it in StarterPlayerScripts.", "local Players = game:GetService(\"Players\")", "local Audio = require(game:GetService(\"ReplicatedStorage\"):WaitForChild(\"FlameAudio\"))", "Audio.start()", ""]
    if one:
        L += [f"-- {one}: press G to hear it where you stand", "game:GetService(\"UserInputService\").InputBegan:Connect(function(input, busy)", "\tif not busy and input.KeyCode == Enum.KeyCode.G then", "\t\tlocal c = Players.LocalPlayer.Character", f"\t\tAudio.play(\"{one}\", c and c.PrimaryPart)", "\tend", "end)", ""]
    ui = [k for k, v in sounds.items() if v["group"] == "Interface" and not v.get("loop")]
    if ui and "ui-press" not in sounds:
        L += ["-- Your menu sounds: call one of these where the thing happens", *[f'-- Audio.play("{k}")' + (f"  -- {v:.1f} s" if (v := sounds[k]["seconds"]) >= 1 else "") for k in ui], ""]
        press = next((k for w in ("click", "press", "button", "tap", "select") for k in ui if w in k), None)
        if press:
            L += ["-- Every button in the interface clicks by itself", f'Audio.buttons(Players.LocalPlayer:WaitForChild("PlayerGui"), {{ press = "{press}" }})', ""]
    if more["steps"]:
        L += ["-- Footsteps for everyone, matching the floor", "local function walk(p: Player)", "\tlocal function on(c: Model)", "\t\tAudio.footsteps(c)", "\tend", "\tp.CharacterAdded:Connect(on)", "\tif p.Character then", "\t\ton(p.Character)", "\tend", "end", "Players.PlayerAdded:Connect(walk)", "for _, p in Players:GetPlayers() do", "\twalk(p)", "end", ""]
    if "ui-press" in sounds:
        L += ["-- Every button in the interface", "Audio.buttons(Players.LocalPlayer:WaitForChild(\"PlayerGui\"))", ""]
    for z in list(more["zones"])[:1]:
        L += [f"-- An invisible box named {z.title().replace('-', '')}Zone marks the place", f"local area = workspace:FindFirstChild(\"{z.title().replace('-', '')}Zone\")", "if area then", f"\tAudio.zone(\"{z}\", area)", "end", ""]
    for e in list(more["engines"])[:1]:
        L += ["-- An engine: call drive every frame with speed, throttle (0 to 1), top speed and slip (0 to 1)", f"-- local engine = Audio.engine(\"{e}\", chassis)", "-- RunService.Heartbeat:Connect(function() engine:drive(speed, throttle, 120, slip) end)", ""]
    for m in list(more["music"])[:1]:
        L += [f"Audio.music(\"{m}\")", ""]
    return "\n".join(L)


def _first(sounds: dict) -> str:
    k, v = next(iter(sounds.items()), ("explosion", {}))
    return f'Audio.play("{k}")' if v.get("flat") else f'Audio.play("{k}", workspace.SomePart)'


def _install(sounds, more, have, gone, stale, size) -> str:
    def far(v):
        return "both ears" if v.get("flat") else f"{v['far']:g} studs"
    rows = "\n".join(f"| `{k}` | {v['group']} | {len(v['files'])} | {v['seconds']:.1f} s{' loop' if v['loop'] else ''} | {far(v)} |" for k, v in sounds.items())
    todo = [*gone, *stale]
    return f"""# Putting the sounds in your game

{len(have)} files, {size / 2 ** 20:.1f} MB. {'Every file has an asset ID.' if not todo else f'{len(todo)} of them still need an asset ID; until then they are silent.'}

## 1. Import the files

Only you can do this: it uses your Roblox account. Flame has uploaded nothing.

1. Open your place in Roblox Studio, then **View > Asset Manager > Bulk Import**.
2. Pick all files in the folder `sounds`. For a group game, import them into the group.
3. Roblox checks each sound; that can take a few minutes. How many you may import a month depends on your account.
4. Give the experience permission to use them if Studio asks.
5. Copy the ID of each one (right-click in the Asset Manager, **Copy ID**).

## 2. Fill in the IDs

Write them in a text file, one line each (`{next(iter(have), 'boom-1')} 1234567890`), then:

```bash
flame audio ids --from ids.txt
```

You can also type them into `FlameSoundIds.luau`.

## 3. Put the modules in

- **Without Rojo:** right-click ReplicatedStorage in Studio, **Insert from File**, choose `FlameAudio.rbxmx`.
- **With Rojo:** put `FlameAudio`, `FlameSounds.luau` and `FlameSoundIds.luau` in ReplicatedStorage. `default.project.json` shows how.

## 4. Play

`Example.client.luau` is a LocalScript that uses what is in this pack.

```lua
local Audio = require(game.ReplicatedStorage.FlameAudio)
{_first(sounds)}
```

A second value says where: a part, a model, a player or a position. Without one the sound is in both ears, which is right for menus. In a server Script the same line plays it for everybody; `Audio.playFor(player, id)` for one.

## What is in it

| Sound | Group | Takes | Length | Reach |
| --- | --- | --- | --- | --- |
{rows}
{('Engines: ' + ', '.join(f'`{k}`' for k in more['engines']) + chr(10)) if more['engines'] else ''}{('Zones: ' + ', '.join(f'`{k}`' for k in more['zones']) + chr(10)) if more['zones'] else ''}{('Music: ' + ', '.join(f'`{k}`' for k in more['music']) + chr(10)) if more['music'] else ''}
## What has been checked

- **By Flame, on this computer:** every file opens, is within Roblox's size and length limits, and the levels are measured.
- **Against a simulated Roblox client:** the scripts, their limits, mixing and clean-up.
- **In Roblox Studio or on a phone: not yet.** Please try it, and listen.

Something silent? Look in the Output window: it names every sound without an ID. Sounds in Studio also stay silent when the asset is still being checked or the experience has no permission.
"""
