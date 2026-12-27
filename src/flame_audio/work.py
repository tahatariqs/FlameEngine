"""Everything that touches a project folder: where sounds live, running their scripts, finished files, kept versions."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from . import check, ear, files, meters, picture, recipe, render, study
from .core import Diagnostic, FlameError, digest, file_digest, find_root, read_json, write_json, write_text
from .synth import RATE

ID = __import__("re").compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


class Studio:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.cache = self.root / ".flame" / "cache" / "audio"

    @classmethod
    def find(cls, start: Path) -> "Studio":
        return cls(find_root(start))

    def home(self, sid: str) -> Path:
        if not ID.match(sid):
            raise FlameError(f"'{sid}' is not a valid sound ID.", "invalid-id", fix="Use lowercase words joined by dashes.")
        return self.root / "sounds" / sid

    def out(self, sid: str) -> Path:
        return self.root / "build" / "audio" / sid

    def ids(self) -> list[str]:
        d = self.root / "sounds"
        return sorted(p.name for p in d.iterdir() if (p / "sound.json").is_file() or (p / "sound.py").is_file()) if d.is_dir() else []

    def path(self, p: str) -> Path:
        q = Path(p)
        return q if q.is_absolute() else self.root / q if (self.root / q).exists() else q.resolve()

    # --- the script and the recipe ---
    def run(self, sid: str) -> dict:
        """Runs sound.py when there is one, then loads and checks the recipe it wrote."""
        home = self.home(sid)
        script = home / "sound.py"
        if script.is_file():
            env = os.environ | {"PYTHONPATH": os.pathsep.join(x for x in (str(Path(__file__).resolve().parents[1]), os.environ.get("PYTHONPATH")) if x), "PYTHONIOENCODING": "utf-8", "FLAME_AUDIO_ROOT": str(self.root)}
            r = subprocess.run([sys.executable, str(script)], cwd=self.root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            if r.returncode == 3:
                say = [Diagnostic("error", "recipe", x.partition(": ")[2] or x, x.partition(": ")[0]) for x in r.stderr.strip().splitlines()]
                raise FlameError(f"sounds/{sid}/sound.py has {len(say)} problem(s).", diagnostics=say)
            if r.returncode:
                tail = [x for x in r.stderr.strip().splitlines() if x.strip()]
                at = next((x.strip() for x in reversed(tail) if "sound.py" in x), "")
                raise FlameError(f"sounds/{sid}/sound.py stopped: {tail[-1] if tail else 'no message'}", "script", at, "\n".join(tail[-7:]) if len(tail) > 1 else "")
        f = home / "sound.json"
        if not f.is_file():
            if (script.is_file()):
                raise FlameError(f"sounds/{sid}/sound.py wrote no recipe.", "no-recipe", fix="End the script with s.save().")
            raise FlameError(f"There is no sound called '{sid}'.", "not-found", fix=("You have: " + ", ".join(self.ids())) if self.ids() else f"Start one: flame audio start {sid}")
        return recipe.load(f)

    # --- making it ---
    def make(self, sid: str, d: dict | None = None, clip: str | None = None, film: bool = True, keep_own: float = 0.0, listen: bool = True, say=lambda text: None) -> dict:
        d = d or self.run(sid)
        out = self.out(sid)
        out.mkdir(parents=True, exist_ok=True)
        r = render.render(d, self.root, self.cache, keep=True, say=say)
        x = r["mix"]
        wav = files.write(out / f"{sid}.wav", x)
        data = {"id": sid, "wav": str(wav), "seconds": d["seconds"], "layers": len([l for l in d["layers"] if not l.get("mute")]), "cache": r["cache"], "report": meters.report(x)}
        ev = d.get("events") or {}
        blow = next((recipe.moment(m["at"], ev, "hit") for m in d.get("moments") or [] if m["do"] == "climax"), recipe.moment(ev["hit"], ev, "hit") if "hit" in ev else None)
        if blow is not None and (hard := check.strike(x, float(blow))):
            data["hit"] = hard
        notes = check.faults(x, d) + check.sound(x, d) + check.contrast(x, d.get("events") or {}) + check.growth(d, r["layers"], r["stems"]) + check.layers(d, r["stems"], x)
        notes += check.breaths(x, d) + check.rivals(x, d, r["stems"])
        if listen:
            heard = ear.scores(check.in_a_room(x), RATE)
            data["takenFor"] = [(a, round(b, 2), round(t, 1), check.blame(r["stems"], a, t)) for a, b, t in check.taken_for(x, 6, heard)]
            strays = check.strays(d, r["layers"], r["stems"], x, heard)
            notes += check.reads(d, r["layers"], r["stems"], x) + strays
            notes += check.mistaken(d, r["layers"], r["stems"], {n.path.removeprefix("layers.") for n in strays})
        clip = clip or d.get("clip")
        ev = []
        if clip:
            c = self.path(clip)
            if not c.is_file():
                raise FlameError(f"There is no clip at {clip}.", "missing-file", "clip", "Give a path from the project folder, or a full path.")
            ev = self.watched(c, d.get("effect"))["events"]
            notes += check.timing(x, ev, r["layers"])
            if film:
                data["film"] = str(out / f"{sid}.mp4")
                files.film(c, x, out / f"{sid}.mp4", keep_own)
        marks = d.get("events") or {}
        pic = [picture.draw(x, f"{d['title']}: the whole mix", 1400, marks=marks)]
        data["picture"] = str(picture.save(pic[0], out / f"{sid}.jpg"))
        data["layerPicture"] = str(picture.save(lanes(d, r["stems"], marks), out / f"{sid}-layers.jpg"))
        data["version"] = self.keep(sid, wav)
        fine = d.get("fine") or []
        kept = [n for n in notes if n.severity == "error" or not (n.code in fine or any(n.path.removeprefix("layers.").split("/")[0] == f or n.path.removeprefix("layers.") == f for f in fine))]
        data["calledFine"], notes = len(notes) - len(kept), kept
        data["notes"] = [n.as_dict() for n in notes]
        write_json(out / "report.json", data)
        return data | {"diagnostics": notes, "result": r, "recipe": d}

    def closer(self, clip: Path, start: float, end: float, step: float | None = None) -> dict:
        """Every picture of one short part of a clip, up to 60, or one every `step` seconds."""
        info = files.about(clip)
        a, b = max(0.0, start), min(end, info["seconds"] or end)
        if not a < b:
            raise FlameError("That part is empty.", "bad-range", "from", f"The clip is {info['seconds']:.2f} s long.")
        fps = float(info.get("fps") or 30)
        i, j = int(np.ceil(a * fps - 1e-3)), int(np.floor(b * fps + 1e-3))
        every = max(1, int(np.ceil((j - i + 1) / 60)), int(round((step or 0) * fps)))
        a, step = i / fps, every / fps
        ev = [e for e in self.watched(clip)["events"] if a - step <= e["at"] <= b + step]
        pages = study.sheets(clip, self.root / "build" / "audio" / "watch", f"{Path(clip).stem}-{a:.2f}-{b:.2f}", b - a, ev, step, start=a, numbers=(i, j, every))
        return {"clip": str(clip), "seconds": info["seconds"], "from": a, "to": b, "step": round(step, 4), "events": ev, "pages": [str(p) for p in pages], "hasSound": "codec" in info}

    def watched(self, clip: Path, effect: str | None = None, step: float | None = None) -> dict:
        """The study of a clip, done once per version of the file."""
        fx = self.root / "effects" / effect / "effect.json" if effect else None
        if effect and not fx.is_file():
            raise FlameError(f"There is no effect called '{effect}' in this project.", "not-found", "effect", "Leave effect out, or give the ID of a Flame FX effect here.")
        key = digest(4, file_digest(clip), file_digest(fx) if fx else "", step)[:12]
        name = Path(clip).stem
        out = self.root / "build" / "audio" / "watch" / f"{name}-{key}"
        if (out / f"{name}.json").is_file():
            d = read_json(out / f"{name}.json")
            if all(Path(p).is_file() for p in d["pages"]):
                return d
        out.mkdir(parents=True, exist_ok=True)
        return study.study(clip, out, name, fx, step)

    # --- versions: nothing that was ever finished is lost ---
    def keep(self, sid: str, wav: Path) -> int:
        home, root = self.home(sid), self.out(sid) / "versions"
        now = digest(file_digest(home / "sound.json"), file_digest(home / "sound.py") if (home / "sound.py").is_file() else "")
        old = self.versions(sid)
        same = next((v["n"] for v in reversed(old) if v["digest"] == now), None)
        if same:  # nothing changed, or an older version came back
            shutil.copy2(wav, root / str(same) / wav.name)
            return same
        n = (old[-1]["n"] if old else 0) + 1
        to = root / str(n)
        to.mkdir(parents=True, exist_ok=True)
        for f in ("sound.json", "sound.py"):
            if (home / f).is_file():
                shutil.copy2(home / f, to / f)
        shutil.copy2(wav, to / wav.name)
        write_json(to / "version.json", {"n": n, "digest": now})
        return n

    def versions(self, sid: str) -> list[dict]:
        root = self.out(sid) / "versions"
        return sorted((read_json(p / "version.json") for p in root.iterdir() if (p / "version.json").is_file()), key=lambda v: v["n"]) if root.is_dir() else []

    def restore(self, sid: str, n: int) -> None:
        src = self.out(sid) / "versions" / str(n)
        if not src.is_dir():
            raise FlameError(f"{sid} has no version {n}.", "not-found", fix="Versions: " + ", ".join(str(v["n"]) for v in self.versions(sid)))
        for f in ("sound.json", "sound.py"):
            if (src / f).is_file():
                shutil.copy2(src / f, self.home(sid) / f)

    def bring_back(self, sid: str, n: int, say=lambda text: None) -> dict:
        """An older version, whole: its script, and the sound, film and pictures made from it again."""
        self.restore(sid, n)
        return self.make(sid, say=say)

    def starter(self, sid: str, seconds: float | None, clip: str | None, effect: str | None, title: str | None, ask: str | None = None, style: str | None = None) -> Path:
        home = self.home(sid)
        f = home / "sound.py"
        if f.exists():
            raise FlameError(f"sounds/{sid}/sound.py is already there.", "exists", str(f), "Change that file, or pick another ID.")
        ev: list[dict] = []
        if clip:
            w = self.watched(self.path(clip), effect)
            seconds, ev = seconds or w["seconds"], w["events"]
            told = self.path(clip).with_suffix(".moments.json")
            if told.is_file():  # a fight of Flame Motion wrote down what happens in it
                from .fight import script
                try:
                    called = told.resolve().relative_to(self.root.resolve()).as_posix()
                except ValueError:
                    called = str(told)
                write_text(f, script(sid, title, seconds, clip, effect, told, called, ask))
                return f
        elif effect:  # no film of it yet: its own moments are enough to begin with
            fx = self.root / "effects" / effect / "effect.json"
            if not fx.is_file():
                raise FlameError(f"There is no effect called '{effect}' in this project.", "not-found", "effect", "Leave effect out, or give the ID of an effect here.")
            seconds = seconds or read_json(fx).get("durationSeconds")
            ev = [e for e in study.named(fx) if 0.01 < e["at"] < seconds - 0.01]
        named, asked = (_words(q) for q in (f"{sid} {title or ''}", ask or ""))
        style = style or next((k for k, (w, *_) in STYLES.items() if (named | asked) & w), "anime")
        small = not clip and not effect and (seconds or 0) <= 3  # "legendary" in the story of a dragon is not a menu
        menu = next((k for k, w in MENU if named & w), None) or (next((k for k, w in MENU if asked & w), None) if len(asked) <= 14 else None) if small else None
        one = None if menu or ev or clip or effect or (seconds or 0) > 8 else next((v for w in (named - VAGUE, asked - VAGUE if len(asked) <= 14 else set(), named, asked if len(asked) <= 14 else set()) for k, *v in ONE if w & k), None)
        room, own = "outdoor", True
        if one and style != "anime":
            _, room, own, blocks, after = STYLES[style]
            b = next((b for o in one[2:] if isinstance(o, str) for b in re.findall(r"^s\.(\w+)\(", o) if b in blocks), "")
            one = [one[0], one[1], *([blocks[b]] if b else [o for o in one[2:] if not isinstance(o, str) or not o.startswith("s.hush")]), *([after] if after and one[1] is not None else [])]
        seconds = seconds or (1.2 if menu else one[0] if one else 2.0)
        lines = ['"""' + (title or sid.replace("-", " ").capitalize()) + f'. Run `flame audio make {sid}` after every change."""', "from flame_audio import Sound", ""]
        extra = "".join(f", {k}={v!r}" for k, v in (("clip", clip), ("effect", effect), ("about", ask), *(q for o in one or () if isinstance(o, dict) for q in o.items())) if v)
        lines.append(f"s = Sound({sid!r}, {round(seconds, 3)}{extra}, space=\"{'none' if menu else room}\"{'' if own or menu else ', recordings=False'})")
        if ev:
            lines += ["", "# What the pictures show, in order. Names follow the sound around; delete what needs no sound."]
            n: dict = {}
            for e in ev:
                if e["kind"] == "marker":
                    lines.append(f"{e['name'].replace('-', '_')} = s.event({e['name']!r}, {e['at']})")
                elif e["kind"] in ("flash", "burst") and not any(o["kind"] == "marker" and abs(o["at"] - e["at"]) < 0.12 for o in ev):
                    n[e["kind"]] = n.get(e["kind"], 0) + 1
                    lines.append(f"{e['kind']}{n[e['kind']]} = s.event(\"{e['kind']}{n[e['kind']]}\", {e['at']})  # {'bright' if e['kind'] == 'flash' else 'sudden movement'}, force {e['force']}")
                elif e["kind"] in SEEN:
                    lines.append(f"# {e['at']}: {SEEN[e['kind']]}{e.get('to', '')}")
                elif e["kind"] == "calm":
                    lines.append(f"# calm from {e['at']} to {e['until']}")
        if menu:
            lines += ["", "# A menu sound: short, soft and clear, because it is heard a thousand times. No wind, no room.", "# Everything Flame tunes is in D major, so give your own notes from D E F# A B: 587 659 740 880 988 Hz, or half or double.",
                      f"s.button(0.02, {menu!r})  # others: flame audio blocks button", "", "s.save()", ""]
            write_text(f, "\n".join(lines))
            return f
        if one:
            lines += ["", *(["# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = \"hit\" })", f"hit = s.event(\"hit\", {one[1]})"] if one[1] is not None else ["# One sound for the game."]), *(o for o in one[2:] if isinstance(o, str)), "",
                      "# No wind and no bed here: it plays a hundred times, over the game's own places.", "# Something must lead it, or be thrown up by it: flame audio blocks lists everything there is.", *(["s.climax(hit)"] if one[1] is not None else []), "s.save()", ""]
            write_text(f, "\n".join(lines))
            return f
        hits = [e for e in ev if e["kind"] in ("flash", "burst")]
        blow = [e["at"] for e in ev if e["kind"] == "marker" and re.match(r"(hit|cast|strike|land|floor)", e["name"])]
        big = max(hits, key=lambda e: e["force"])["at"] if hits else blow[-1] if blow else round(seconds * 0.4, 2)
        lines += ["", "# 1. The place, quiet, under everything.", "s.wind(0, speed=0.8)", "", "# 2. What happens. flame audio blocks lists everything there is.", f"s.impact({big}, size=4, material=\"stone\")", "", "s.save()", ""]
        write_text(f, "\n".join(lines))
        return f


MENU = (("level-up", {"level", "levelup", "rank"}), ("coin", {"coin", "coins", "gem", "gems", "cash", "money"}), ("buy", {"buy", "purchase", "shop", "sell"}), ("reward", {"reward", "legendary", "rare", "common", "unlock", "prize", "chest"}),
        ("error", {"error", "denied", "wrong"}), ("notify", {"notify", "notification", "alert"}), ("hover", {"hover"}), ("open", {"open", "popup"}), ("close", {"close"}), ("press", {"click", "button", "press", "tap", "menu", "ui", "interface"}))
VAGUE = {"smash", "break", "breaking", "cut", "swing", "block", "landing", "impact", "destruction", "wall", "drive", "driving", "start", "fast"}  # these say how; another word in the same sentence says what
STYLES = {  # how the same starter is written for another kind of game: words that give it away, the place, recordings or not, first lines that differ, what comes last
    "realistic": ({"realistic", "realism", "police", "robbery", "heist", "military", "soldier", "gritty", "gta"}, "outdoor", True, {
        "punch": "s.punch(hit, power=1, lead=True)", "slash": "s.slash(hit, size=1.4, light=True)", "wall": "s.wall(hit, material=\"stone\", size=4, warning=0.2, lead=True)", "explosion": "s.explosion(hit, size=6, debris=\"concrete\", lead=True)"}, ""),
    "cartoon": ({"cartoon", "cartoony", "lowpoly", "simulator", "tycoon", "cute", "obby", "kids"}, "tight", False, {
        "punch": "s.punch(hit, power=1, size=0.7)", "slash": "s.slash(hit, size=1.2)", "wall": "s.wall(hit, material=\"stone\", size=2.5, warning=0.12)", "explosion": "s.explosion(hit, size=3, debris=None)"}, "s.feel(\"all\", shorter=0.3, softer=0.1, cleaner=0.3)"),
}
CAR = "cylinders=10, turbo=0, lead=True"  # 10 howls, 8 is raw. Without lead it is made, for any other car


def _words(text: str) -> set[str]:
    text = re.sub(r"[-_]+", " ", text.lower())
    for two, one in ((r"car('s)? doors?|doors? of (the |a |my )?car", "cardoor"), (r"low ?poly", "lowpoly"), (r"(car|cars|supercar|racer|vehicle) (\w+ )?(pass(es|ing)?( by)?|flies by|flying by|races? past|racing past|speeds? (by|past)|speeding (by|past)|goes by|going by|fly ?by)|car ?pass", "carpass"), (r"(engine|car) (starts?|starting|start ?up)|(start|turn on) (the |an? |my )?(engine|car)|ignition", "enginestart")):
        text = re.sub(rf"\b({two})\b", one, text)
    return set(re.findall(r"[a-z]+", text))


ONE = (  # what a single sound for a game starts from: words, seconds, where the blow sits, how it is finished if not as usual, the first lines. The first five are the versions the owner picked by ear
    ({"energy", "ki", "laser", "plasma", "beam"}, 2.6, 0.78, "s.energy_blast(hit, mood=\"tech\", size=7, charge=0.75)  # charge=0 if the game has a charging sound of its own; lead=True for a second version, with real current in it", "s.take(\"energy-blast\", 9)  # the take a person liked best", "s.hush(hit - 0.09, 0.09)"),
    ({"clash", "parry", "block", "deflect"}, 1.8, 0.1, "s.clash(hit, power=1.2)"), ({"punch", "kick", "uppercut", "jab", "fist", "fists"}, 1.4, 0.25, "s.punch(hit, power=2.4, size=1.3)  # 0.5 a jab, 1 a clean hit, 2 one that moves the body, 3 the most; lead=True for a second version, rawer and closer", "s.hush(hit - 0.035, 0.035, depth=-14)  # a blink before it, not a hole: cut to nothing, a punch is heard as a gun"),
    ({"sword", "slash", "katana", "swing", "cut", "slice", "blade"}, 1.2, 0.22, "s.slash(hit, size=2.2)  # heavy; light=True for a quick, light blade. into=\"flesh\" or \"steel\" when it meets something; mood= for a magic blade"),
    ({"explosion", "explode", "bomb", "grenade", "nuke", "missile"}, 4.8, 0.4, {"loudness": -13.5, "phones": 0.9}, "s.layer(\"breath\", \"suck\", \"hit-0.38\", 0.28, -10, size=6, why=\"the air goes first\")", "s.hush(hit - 0.1, 0.1)", "s.explosion(hit, size=8, debris=\"concrete\")  # lead=True for a second version, a recorded blast in front", "s.debris(hit + 0.9, 1.9, size=4, gain=-11)"),
    ({"rock", "wall", "stone", "boulder", "rubble", "destruction", "smash"}, 3.6, 0.35, {"loudness": -14, "phones": 0.9}, "s.wall(hit, material=\"stone\", size=6, warning=0.32)  # cracks, burst, the upper half, then rock by rock; lead=True for a second version, sharper and drier", "s.hush(hit - 0.03, 0.03, depth=-18)"),
    ({"cardoor"}, 1.3, 0.3, "s.car_door(hit, kind=\"close\")  # or kind=\"open\"; size 0.7 an old small car, 1.8 a heavy one"),
    ({"carpass"}, 5.0, 2.3, "s.car_pass(hit, speed=60, near=6, seconds=4.4, cylinders=10)  # hit is when it is beside you; speed 30 a street, 90 a race; cylinders=8 is rawer"),
    ({"skid", "drift", "drifting", "tyre", "tyres", "tire", "tires", "burnout", "squeal", "screech"}, 2.4, None, "s.skid(0.05, 2, lead=True)  # real tyres in front; under a drive, let its speed fall there"),
    ({"enginestart"}, 4.0, None, f"s.start_engine(0.05, seconds=3.9, idle=1000, {CAR})  # a real supercar: cylinders=10 howls, 8 is raw. An ordinary car: cylinders=4, lead=False"),
    ({"rev", "revs", "revving", "vroom"}, 5.0, None, f"s.rev(0, 5, blips=(0.4, 1.7, 2.3), {CAR})  # the foot goes down at each of blips; cylinders=8 is rawer"),
    ({"car", "cars", "supercar", "sportscar", "engine", "vehicle", "race", "racing"}, 8.0, None, f"s.drive(0, 8, speed=[[0, 0], [0.3, 0.03], [1.2, 0.17], [2.6, 0.36], [4.6, 0.55], [6.4, 0.68], [8, 0.4]], redline=8300, {CAR})  # every gear takes longer than the last; it crackles where the speed falls. A clip of a drive; for a car people drive, put an engine with \"lead\": true in sounds/game.json"),
    ({"gate", "door"}, 2.0, 0.1, "s.door(hit, kind=\"open\")  # or close, slam, locked, knock, kick; material=\"metal\"; stops=0.5 is when the swing on screen ends"),
    ({"lightning", "thunder"}, 4.0, 0.2, "s.lightning(hit, size=5)"), ({"glass", "window", "crystal"}, 2.5, 0.1, "s.shatter(hit, material=\"glass\", size=3)"), ({"splash", "water"}, 2.5, 0.1, "s.splash(hit, size=3)"),
    ({"roar", "dragon", "monster", "beast"}, 3.0, 0.2, "s.roar(hit, 2.2, who=\"dragon\", size=6)"), ({"dash", "whoosh", "dodge"}, 1.0, 0.3, "s.whoosh(hit, size=2, speed=2.5)"), ({"teleport", "blink", "vanish"}, 1.4, 0.3, "s.blink(hit)"),
    ({"spell", "magic", "cast"}, 2.4, 0.6, "s.charge(0.05, hit, mood=\"arcane\", size=4)", "s.burst(hit, mood=\"arcane\", size=4)"), ({"slam", "impact", "smash", "stomp", "landing"}, 2.5, 0.1, "s.impact(hit, size=4, material=\"stone\")"))
SEEN = {"cut": "the picture cuts", "snap": "everything changes at once: a camera snap, or a new picture", "colourless": "the colour goes out of the picture", "gleam": "a small bright gleam", "hue": "the light turns "}


def lanes(d: dict, stems: render.Stems, marks: dict, width: int = 1400):
    """Every layer on its own line, grouped as in the script: what plays when, and how loud. Pale means the rest covers it."""
    from PIL import Image, ImageDraw
    rows, many = [l for l in d["layers"] if l["name"] in stems], {}
    for l in rows:
        many.setdefault(l["name"].split("/")[0], []).append(l)
    if len(rows) > 45:  # too many to read: one line for each block, as one sound
        rows = [{**b[0], "name": k, "of": [l["name"] for l in b]} for k, b in many.items()]
    h, left = 26 if len(rows) < 30 else 20, 230
    img = Image.new("RGB", (width, 44 + h * len(rows) + 20), picture.PAPER)
    g = ImageDraw.Draw(img)
    g.text((10, 8), f"{d['title']}: layers", picture.INK, picture.font(15))
    n, w = max(1, int(d["seconds"] * 48000)), width - left - 12
    colours = {"impacts": (255, 150, 110), "creatures": (170, 230, 120), "voices": (255, 214, 140), "abilities": (190, 160, 255), "weapons": (230, 230, 240), "destruction": (205, 170, 130), "movement": (140, 200, 255), "water": (90, 190, 255), "ambience": (120, 140, 150)}
    edges = np.linspace(0, n, w + 1).astype(int)

    def level(x, at=0):  # loudness in each column of the picture
        c = np.concatenate([[0], np.cumsum((x[:n - at] ** 2).sum(1))])
        on = c[np.clip(edges - at, 0, len(c) - 1)]
        return np.sqrt(np.maximum(np.diff(on) / np.maximum(np.diff(edges), 1), 1e-12))
    whole = level(stems.sum()) if stems else np.ones(w)
    for i, l in enumerate(rows):
        y, e = 36 + i * h, level(stems.sum(l["of"])) if "of" in l else level(stems.parts[l["name"]][1], stems.parts[l["name"]][0])
        v = np.clip((20 * np.log10(e / max(whole.max(), 1e-9)) + 42) / 40, 0, 1) ** 1.3 * (h / 2 - 1)  # 40 dB from a hair to a full bar
        c = colours.get(l.get("bus", "abilities"), (190, 160, 255))
        g.text((8, y + h / 2 - 7), l["name"][:28] + (f"  ({len(l['of'])})" if len(l.get("of") or []) > 1 else ""), picture.DIM, picture.font(12))
        for k in np.flatnonzero(v > 0.2):
            pale = e[k] < 0.11 * whole[k]
            g.line([(left + k, y + h / 2 - v[k]), (left + k, y + h / 2 + v[k])], tuple(int(q * 0.42) for q in c) if pale else c)
    free = [-1.0] * 2
    for name, at in sorted(marks.items(), key=lambda m: m[1]):
        xx, text = left + at / d["seconds"] * w, str(name)[:14]
        g.line([(xx, 32), (xx, 36 + h * len(rows))], (120, 90, 50))
        row = next((r for r in (1, 0) if xx > free[r]), None)
        if row is not None:
            g.text((xx + 2, 12 + 12 * row), text, picture.HOT, picture.font(11))
            free[row] = xx + 8 + 6 * len(text)
    step = next(s for s in (0.1, 0.25, 0.5, 1, 2, 5, 10, 30) if d["seconds"] / s <= 24)
    for k in range(int(d["seconds"] / step) + 1):
        xx, t = left + k * step / d["seconds"] * w, f"{k * step:g}"
        g.line([(xx, 34 + h * len(rows)), (xx, 38 + h * len(rows))], picture.DIM)
        g.text((xx - 3 * len(t), 39 + h * len(rows)), t, picture.DIM, picture.font(11))
    return img

