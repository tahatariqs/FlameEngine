"""References: finished sounds that explain themselves, the ones that come with Flame and the ones a person keeps. A reference is a folder
with the script, the recipe it wrote, a preview, two pictures and reference.json, which holds the reasons. People read SOUND.md, agents read
the JSON; both say the same."""
from __future__ import annotations

import math
import os
import re
import shutil
import sys
from pathlib import Path

from . import files, picture, rights
from .core import ID_RE, FlameError, read_json, write_json, write_text

BUILT_IN = Path(__file__).resolve().parent / "data" / "library"
FIELDS = {"title": "", "category": "mine", "tags": [], "about": "", "use": "", "direction": "", "why": [], "mistakes": [], "change": []}
SAME = {"hit": "impact slam", "slam": "impact heavy", "boom": "explosion", "blast": "explosion burst", "spell": "magic burst", "freeze": "ice frost", "frost": "ice", "ice": "frost", "snow": "ice frost", "frozen": "ice frost", "cold": "ice frost", "cut": "sword slash", "blade": "sword", "scary": "horror", "spooky": "horror ghost", "click": "button press", "ui": "interface", "menu": "interface", "thunder": "lightning", "zap": "electric lightning",
        "monster": "dragon creature roar", "ocean": "sea water", "splash": "water", "warp": "teleport portal", "blink": "teleport", "coins": "reward coin", "win": "reward", "wall": "stone", "rocks": "stone debris", "window": "glass", "door": "mechanism latch", "vehicle": "car engine", "motor": "engine", "exhaust": "car engine", "machine": "mechanical mechanism", "epic": "cinematic", "gold": "holy divine", "god": "holy divine"}


def places(s) -> list[tuple[str, Path]]:
    """Where references live, the person's own first."""
    out = [("project", s.root / "library" / "sounds")] if s else []
    out.append(("shared", shared()))
    return [*out, ("flame", BUILT_IN)]


def shared() -> Path:
    """Every project on this computer sees these. Beside the Python environment Flame runs in, or wherever FLAME_LIBRARY says."""
    return Path(os.environ.get("FLAME_LIBRARY") or Path(sys.prefix) / "flame-library") / "sounds"


def every(s) -> list[dict]:
    got: dict = {}
    for where, root in places(s):
        if root.is_dir():
            for f in sorted(root.glob("*/reference.json")):
                d = read_json(f)
                got.setdefault(d["name"], d | {"where": where, "folder": f.parent})
    return sorted(got.values(), key=lambda d: (d["where"] == "flame", d["category"], d["name"]))


def words(text: str) -> list[str]:
    return [w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in ("a", "the", "for", "of", "and", "my", "some", "sound", "sounds", "with", "to", "in", "on", "that", "like", "it")]


def find(s, query: str) -> list[tuple[float, dict]]:
    """Search by what a person would say. Names and tags count most, then the description, then what is in the layers."""
    want: dict = {}
    for w in words(query):
        want[w] = 1.0
        for o in SAME.get(w, "").split():
            want.setdefault(o, 0.6)
    all_, out = every(s), []

    def fields(d):
        return ((5, words(d["name"] + " " + d["title"])), (4, words(" ".join(d["tags"]) + " " + d["category"])), (2, words(d["about"] + " " + d["use"] + " " + d["direction"])), (1, words(" ".join(l["what"] + " " + l["why"] for l in d["layers"]))))
    texts = [fields(d) for d in all_]
    rare = {w: math.log(1 + len(all_) / (1 + sum(any(w in t for _, t in f) for f in texts))) for w in want}
    for d, f in zip(all_, texts):
        score = sum(k * rare[w] * max((g for g, t in f if any(w == q or (len(w) > 3 and q.startswith(w)) for q in t)), default=0) for w, k in want.items())
        if score > 0:
            out.append((round(score, 2), d))
    return sorted(out, key=lambda q: -q[0])


def get(s, name: str) -> dict:
    for d in every(s):
        if d["name"] == name:
            return d
    near = [d["name"] for _, d in find(s, name.replace("-", " "))[:3]]
    raise FlameError(f"There is no reference called '{name}'.", "not-found", fix=("Did you mean " + ", ".join(near) + "?") if near else "flame audio library lists them.")


def write(s, sid: str, out: Path, made: dict, notes: dict, author: str = "", licence: str = "") -> dict:
    """Makes the folder of a reference from a sound that was just made."""
    r, rep = made["recipe"], made["report"]
    out.mkdir(parents=True, exist_ok=True)
    for f in ("sound.py", "sound.json"):
        if (s.home(sid) / f).is_file():
            shutil.copy2(s.home(sid) / f, out / f)
    x = files.read(made["wav"])[0]
    files.write(out / "preview.ogg", x)
    picture.save(picture.draw(x, notes["title"], 900, 130, 250, marks=r.get("events") or {}), out / "sound.jpg")
    shutil.copy2(made["layerPicture"], out / "layers.jpg")
    recs = sorted({str(l["params"]["file"]) for l in r["layers"] if l["source"] == "recording"})
    layers = [{"name": l["name"], "what": l["source"], "why": l.get("why", ""), "at": l.get("at", 0), "seconds": l.get("seconds"), "gain": l.get("gain", 0), "group": l.get("bus", "abilities"), "settings": l.get("params") or {}, "chain": l.get("chain") or []} for l in r["layers"]]
    d = {"schemaVersion": 1, "kind": "sound", "name": out.name, **{k: notes.get(k) or v for k, v in FIELDS.items()}, "seconds": r["seconds"], "loop": bool(r.get("loop")), "space": r.get("space"), "events": r.get("events") or {}, "seed": r.get("seed", 1), "layers": layers,
         "materials": sorted({str(l["settings"]["material"]) for l in layers if l["settings"].get("material")}), "moments": r.get("moments") or [], "master": r.get("master") or {},
         "measured": {k: rep[k] for k in ("loudness", "loudest", "range", "truePeak", "bands")}, "resembles": [q[:2] for q in made.get("takenFor") or []], "variation": {"takes": 1 if r.get("loop") else 4 if r["seconds"] <= 2.5 else 3, "amount": 0.5}, "export": {"format": "ogg", "rate": 48000},
         "sources": [{"file": f, **{k: v for k, v in rights.of(s.path(f)).items() if k in ("licence", "author", "source")}} for f in recs], "author": author, "licence": licence, "files": {"preview": "preview.ogg", "picture": "sound.jpg", "layers": "layers.jpg", "script": "sound.py", "recipe": "sound.json"}}
    write_json(out / "reference.json", d)
    write_text(out / "SOUND.md", "\n".join(tell(d)) + "\n")
    return d


def tell(d: dict) -> list[str]:
    """A reference in words."""
    L = [f"# {d['title']}", "", d["about"], ""]
    for k, t in (("use", "Use it for"), ("direction", "Direction")):
        if d[k]:
            L += [f"**{t}:** {d[k]}", ""]
    for k, t in (("why", "Why it is built this way"), ("mistakes", "Mistakes to avoid"), ("change", "Try")):
        if d[k]:
            L += [f"## {t}", "", *[f"- {x}" for x in d[k]], ""]
    L += ["## Layers", ""]
    for l in d["layers"]:
        g = l["gain"] if not isinstance(l["gain"], list) else "moving"
        L.append(f"- `{l['name']}` at {l['at']}, {g}{' dB' if g != 'moving' else ' level'}, {l['what']}: {l['why']}")
    m = d["measured"]
    L += ["", "## Measured", "", f"{d['seconds']:g} s{', loops' if d['loop'] else ''}. {m['loudness']} LUFS, moves by {m['range']} dB. Balance in dB: " + ", ".join(f"{k} {v:g}" for k, v in m["bands"].items()) + ".",
          "A listening machine takes it for " + ", ".join(f"{a} ({b:.2f})" for a, b in d["resembles"][:4]) + ". That says what it resembles, not how good it is.", "", f"Seed {d['seed']}. Licence: {d['licence'] or 'not stated'}" + (f" By {d['author']}." if d["author"] else "")]
    return L


def use(s, name: str, new: str, feel: dict | None = None) -> Path:
    """Puts a reference in the project as a sound of its own, changed by words if asked."""
    d = get(s, name)
    if not ID_RE.match(new):
        raise FlameError(f"'{new}' is not a valid sound ID.", "invalid-id", fix="Use lowercase words joined by dashes.")
    home = s.home(new)
    if home.exists() and any(home.iterdir()):
        raise FlameError(f"sounds/{new} is already there.", "exists", str(home), "Pick another name with --as.")
    src = d["folder"] / "sound.py"
    home.mkdir(parents=True, exist_ok=True)
    if src.is_file():
        t = src.read_text(encoding="utf-8")
        t = re.sub(r'(Sound\(\s*)(["\'])[^"\']+\2', lambda m: f'{m[1]}"{new}"', t, count=1)
        if feel:
            from .feel import WORDS
            for w in feel:
                if w not in WORDS:
                    shutil.rmtree(home)
                    raise FlameError(f"'{w}' is not a word Flame knows for a sound.", "unknown-word", w, "Words: " + ", ".join(WORDS))
            line = "s.feel(\"all\", " + ", ".join(f"{k}={v:g}" for k, v in feel.items()) + ")"
            t = re.sub(r"(?m)^(s\.save\()", line + "\n" + r"\1", t, count=1) if re.search(r"(?m)^s\.save\(", t) else t + "\n" + line + "\n"
        write_text(home / "sound.py", t.replace('"""', f'"""From the reference {name}. ', 1))
        s.run(new)
    else:
        r = read_json(d["folder"] / "sound.json")
        r["id"] = new
        if feel:
            from .feel import apply
            apply(r["layers"], feel)
        write_json(home / "sound.json", r)
    return home


def save(s, sid: str, notes: dict, name: str | None = None, to: str = "project", over: bool = False) -> dict:
    name = name or sid
    if not ID_RE.match(name):
        raise FlameError(f"'{name}' is not a valid name.", "invalid-id", "--name", "Use lowercase words joined by dashes.")
    root = dict(places(s))[to]
    out = root / name
    if out.exists() and not over:
        raise FlameError(f"There is already a reference called '{name}'.", "exists", str(out), "Pick another --name, or say --replace.")
    made = s.make(sid, film=False)
    recs = [str(l["params"]["file"]) for l in made["recipe"]["layers"] if l["source"] == "recording"]
    r = made["recipe"]
    notes = {"title": notes.get("title") or r.get("title") or name.replace("-", " ").capitalize(), "about": notes.get("about") or r.get("about") or "", **{k: v for k, v in notes.items() if k not in ("title", "about")}}
    d = write(s, sid, out, made, notes, notes.get("author", ""), notes.get("licence", "") or ("Contains recordings; see sources." if recs else "Made with Flame Audio; it belongs to the person who made it."))
    if recs:  # the file itself may only travel if its owner allows that
        for f in recs:
            k = rights.of(s.path(f)).get("licence", "unknown")
            if rights.LICENCES.get(k, rights.LICENCES["unknown"])[2]:
                (out / "audio").mkdir(exist_ok=True)
                shutil.copy2(s.path(f), out / "audio" / Path(f).name)
    return d | {"folder": out}
