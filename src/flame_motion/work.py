"""Everything that touches a project folder: where moves live, running their scripts, the files they become, kept versions."""
from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from flame.core import Diagnostic, FlameError, digest, find_root, read_json, write_json, write_text
from flame.motion import compile_clip, keyframe_sequence, load_clip

from . import check, look
from . import ask as words_of
from .ask import draft, is_fight
from .kit import STANCES, WEAPONS, Move, _pick

ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
WHO = "character"
MADE_BY = "Made by Flame Motion from moves/"
PRIORITY = {"idle": 0, "movement": 1, "action": 2, "action2": 3, "action3": 4, "action4": 5}  # Enum.AnimationPriority


def effect(m: Move, clip: dict, road: list, speed: float) -> dict:
    """The effect file that plays this move in a game, with its moments as markers."""
    T = clip["durationSeconds"]
    r = lambda x: round(float(x), 4)
    marks = [{"id": k["id"], "time": k["time"]} for k in clip["markers"]]
    taken = {k["id"] for k in marks}
    name = lambda n: n if n not in taken else f"{n}-of-clip"
    pose = {"id": "body", "kind": "pose", "binding": WHO, "clip": clip["id"], "importance": 10}
    d = {"schemaVersion": 2, "id": m.id, "title": m.title, "seed": 1, "durationSeconds": T, "request": {"prompt": m.about or m.title, "assumptions": [f"{MADE_BY}{m.id}/move.py. Change that script, not this file."]}}
    if clip.get("loop"):  # fade in, go round until it is told to stop, fade out
        a = r(T * math.ceil(0.2 / T))
        b = r(a + T)
        d["durationSeconds"] = r(b + 0.25)
        marks += [{"id": name("again"), "time": a}, {"id": name("around"), "time": b}, {"id": name("out"), "time": r(b + 0.25)}]
        d["loop"] = {"from": name("again"), "to": name("around")}
        pose |= {"startMarker": name("in"), "endMarker": name("out"), "weight": [[0, 0, "smooth"], [min(0.2, a), 1], [b, 1, "smooth"], [r(b + 0.25), 0]]}
    elif m.stays:  # the last pose is held until the effect is stopped
        d["durationSeconds"] = r(T + 0.8)
        marks += [{"id": name("held"), "time": r(T + 0.05)}, {"id": name("still"), "time": r(T + 0.45)}, {"id": name("out"), "time": r(T + 0.8)}]
        d["loop"] = {"from": name("held"), "to": name("still")}
        pose |= {"startMarker": name("in"), "endMarker": name("out"), "weight": [[0, 0, "smooth"], [0.08, 1], [r(T + 0.45), 1, "smooth"], [r(T + 0.8), 0]]}
    else:
        marks += [{"id": name("out"), "time": T}]
        pose |= {"startMarker": name("in"), "endMarker": name("out"), "weight": [[0, 0, "smooth"], [r(min(0.08, T * 0.2)), 1], [r(max(T * 0.6, T - 0.18)), 1, "smooth"], [T, 0]]}
    marks.insert(0, {"id": name("in"), "time": 0.0})
    if m.mask:
        pose["mask"] = m.mask
    layers = [pose]
    if road:
        ks = _road(road)
        layers.insert(0, {"id": "road", "kind": "path", "binding": WHO, "startMarker": name("in"), "endMarker": name("out"), "keys": [[r(t), [r(x), 0, r(-f)], "linear"] for t, x, f, _ in ks], "importance": 10,
                          **({"turn": [[r(t), [0, r(a), 0], "linear"] for t, _, _, a in ks]} if any(abs(k[3]) > 0.01 for k in ks) else {})})
    if m.cameras or m.shakes:
        cam = {"id": "camera", "kind": "camera", "binding": WHO, "space": "world", "modes": ["cinematic"], "startMarker": name("in"), "endMarker": name("out"), "importance": 5}
        ks = sorted(m.cameras, key=lambda k: k["t"]) or [{"t": 0.0, "eye": (5.5, 4.6, 9.5), "at": (0, 2.8, 0.6), "fov": 48.0}]
        ks = [k for i, k in enumerate(ks) if not i or k["t"] - ks[i - 1]["t"] > 1e-3]
        cam |= {"position": [[r(k["t"]), [k["eye"][0], k["eye"][1], -k["eye"][2]], "smooth"] for k in ks], "lookAt": [[r(k["t"]), [k["at"][0], k["at"][1], -k["at"][2]], "smooth"] for k in ks], "fov": [[r(k["t"]), k["fov"], "smooth"] for k in ks]}
        E = d["durationSeconds"]
        cam["weight"] = [[0, 1], [r(max(0.02, E - 0.3)), 1, "smooth"], [E, 0]] if m.cameras else [[0, 0], [E, 0]]
        cam["shake"] = _shakes(m.shakes, E)
        layers.append(cam)
    names, props = look.preview_props(m.weapon)
    d |= {"bindings": [{"id": WHO, "kind": "character", "required": True, "label": "The R15 character who moves" + (". The road moves its anchored root; leave a player's own character to your movement code" if road else ""), **({"allowDrive": True} if road else {})}],
          "markers": sorted(marks, key=lambda k: k["time"]), "layers": layers, "preview": {"stage": "dusk", "character": {"binding": WHO}, "bindings": {WHO: {"position": [0, 0, 0]}, **names}, "props": props, "views": {"player": {"eye": [6, 4.6, -11], "target": [0, 2.8, 0], "fov": 50}}}}
    return d


def _road(road: list) -> list:
    """The way a character travels, in at most 64 steps from the very start."""
    ks = [tuple(q) for q in road]
    if ks[0][0] > 0.01:
        ks.insert(0, (0.0, *ks[0][1:]))
    return ks if len(ks) <= 64 else [ks[round(i * (len(ks) - 1) / 63)] for i in range(64)]


def _shakes(rows, end: float, high=None) -> list:
    """Shakes that add up, as one curve. high(seconds) = how far the camera is above the floor: close to it, it shakes less, so that no blow pushes it through."""
    ts = sorted({0.0, end, *(x for t, _, s in rows for x in (max(0, t - 0.005), t, t + s * 0.35, t + s) if x < end)})
    at = lambda q: sum(0.55 * p * (1 - (q - t) / s) ** 2 for t, p, s in rows if t - 1e-6 <= q < t + s)
    out = []
    for t in ts:
        if not out or t - out[-1][0] > 1e-3:
            out.append([round(t, 4), round(min(5, at(t), max(0.12, high(t) - 0.35) if high else 5), 4), "linear"])
    return out


def facts_of(m: Move) -> dict:
    b = m.body()
    return {"id": m.id, "title": m.title, "about": m.about, "weapon": m.weapon, "armedFrom": m.armed_from, "travel": [[round(float(x), 5) for x in q] for q in b.travel], "speed": b.pace, "loop": m.loop, "priority": m.priority, "mask": m.mask, "stays": m.stays}


def save(m: Move) -> Path:
    root = Path(os.environ.get("FLAME_MOTION_ROOT") or find_root(Path.cwd()))
    if not ID.match(m.id):
        raise FlameError(f"'{m.id}' is not a valid move ID.", "invalid-id", fix="Use lowercase words joined by dashes.")
    clip, rows = m.bake()
    facts = facts_of(m)
    if facts["travel"]:  # so that whoever plays the clip knows where it goes
        clip["travel"] = [[round(float(x), 4) for x in q] for q in _road(facts["travel"])]
    write_json(root / "clips" / f"{m.id}.json", clip)
    load_clip(root, m.id)
    folder = root / "effects" / m.id
    ours = _ours(folder)
    if ours:
        write_json(folder / "effect.json", effect(m, clip, facts["travel"], facts["speed"]))
    film = look.Film(clip, facts)
    found = check.notes(m, clip, rows, film)
    out = root / "build" / "motion" / m.id
    write_json(out / "move.json", facts | {"effect": ours, "notes": [n.as_dict() for n in found], "marks": {k["id"]: k["time"] for k in clip["markers"]}, "keys": len(clip["keys"]), "seconds": clip["durationSeconds"], "measured": check.measures(film, rows)})
    return root / "clips" / f"{m.id}.json"


def save_fight(f) -> Path:
    """A scene of several: a clip for each fighter, one effect that plays all of it, the set as a model, and a report."""
    from . import game
    root = Path(os.environ.get("FLAME_MOTION_ROOT") or find_root(Path.cwd()))
    if not ID.match(f.id):
        raise FlameError(f"'{f.id}' is not a valid fight ID.", "invalid-id", fix="Use lowercase words joined by dashes.")
    game.ready(f)
    if f.seconds > 118:  # one effect holds two minutes
        raise FlameError(f"{f.id} is {f.seconds:.0f} s long. One film holds at most 118 s.", "too-long", fix=f'Make a long fight in reels of 60 to 100 s, each a script of its own: Fight("{f.id}-1"), Fight("{f.id}-2"), with the same fighters and the same place, the next one beginning where the last one ended. '
                         "In the game play the next one when the last one has finished; the films are put one after the other with ffmpeg.")
    P = game.pieces(f, f.script)
    clips, d = game.assemble(f, P, root)
    for c in clips:
        write_json(root / "clips" / f"{c['id']}.json", c)
        load_clip(root, c["id"])
    folder = root / "effects" / f.id
    ours = _ours(folder)
    if ours:
        write_json(folder / "effect.json", d)
        from flame.project import Project, validate
        p = Project.find(root)
        wrong = [q for q in validate(p.load(f.id), p) if q.severity == "error"]
        if wrong:  # better here than when somebody wants it in the game
            raise FlameError(f"{f.id} is worked out, but the effect it wrote for the game is not whole. That is a mistake of Flame, not of the script.", "bad-effect", diagnostics=wrong[:6])
    out = root / "build" / "motion" / f.id
    if f.props:
        write_text(out / "set.rbxmx", game.set_model(f))
    write_json(out / "move.json", {"id": f.id, "title": f.title, "about": f.about, "fight": True, "effect": ours, "set": bool(f.props), "seconds": f.seconds, "fighters": list(f.fighters), "keys": sum(len(c["keys"]) for c in clips),
                                   "shots": [{"name": s.name, "start": round(s.start, 4), "seconds": s.length, "best": round(s.to_film(_best(p["found"], s.seconds)), 3)} for s, p in zip(f.shots, P)], "notes": [n.as_dict() for n in game.check(f, P)]})
    return folder / "effect.json"


def _best(found: list, end: float) -> float:
    """The second of a shot that shows best what it is about: just after its strongest contact, or its middle."""
    hard = [m for m in found if m["kind"] not in ("step", "slide", "swing", "stroke", "burn", "string") and m["t"] < end - 0.05]
    return round(min(end - 0.02, max(hard, key=lambda m: m["power"])["t"] + 0.04), 3) if hard else round(end / 2, 3)


def _ours(folder: Path) -> bool:
    """Whether Motion made this effect, or may make it."""
    if (folder / "scene.py").exists():
        return False
    return not (folder / "effect.json").is_file() or any(MADE_BY in a for a in read_json(folder / "effect.json").get("request", {}).get("assumptions", []))


class Studio:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()

    @classmethod
    def find(cls, start: Path) -> "Studio":
        return cls(find_root(start))

    def home(self, mid: str) -> Path:
        if not ID.match(mid):
            raise FlameError(f"'{mid}' is not a valid move ID.", "invalid-id", fix="Use lowercase words joined by dashes.")
        return self.root / "moves" / mid

    def out(self, mid: str) -> Path:
        return self.root / "build" / "motion" / mid

    def ids(self) -> list[str]:
        d = self.root / "moves"
        return sorted(p.name for p in d.iterdir() if (p / "move.py").is_file()) if d.is_dir() else []

    def run(self, mid: str) -> dict:
        """Runs move.py, which writes the clip and the effect, and returns what it found out."""
        script = self.home(mid) / "move.py"
        if not script.is_file():
            raise FlameError(f"There is no move called '{mid}'.", "not-found", fix=("You have: " + ", ".join(self.ids()) + ". " if self.ids() else "") + f"Start one: flame motion start {mid}")
        report = self.out(mid) / "move.json"
        report.unlink(missing_ok=True)
        env = os.environ | {"PYTHONPATH": os.pathsep.join(x for x in (str(Path(__file__).resolve().parents[1]), os.environ.get("PYTHONPATH")) if x), "PYTHONIOENCODING": "utf-8", "FLAME_MOTION_ROOT": str(self.root)}
        r = subprocess.run([sys.executable, "-m", "flame_motion.runner", str(script)], cwd=self.root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
        if r.returncode == 3:
            import json
            e = json.loads(r.stderr.strip().splitlines()[-1])
            raise FlameError(e["message"], e["code"], f"moves/{mid}/move.py" + (f", line {e['line']}" if e.get("line") else ""), e.get("fix") or "", diagnostics=[Diagnostic(**x) for x in e.get("diagnostics", [])] or None)
        if r.returncode:
            tail = [x for x in r.stderr.strip().splitlines() if x.strip()]
            at = next((x.strip() for x in reversed(tail) if "move.py" in x), "")
            raise FlameError(f"moves/{mid}/move.py stopped: {tail[-1] if tail else 'no message'}", "script", at, "\n".join(tail[-6:]) if len(tail) > 1 else "")
        if not report.is_file():
            raise FlameError(f"moves/{mid}/move.py wrote no move called '{mid}'.", "no-move", fix=f'Start it with m = Move("{mid}") and end it with m.save(). A fight: f = Fight("{mid}") and f.save().')
        return read_json(report)

    def is_fight(self, mid: str) -> bool:
        f = self.home(mid) / "move.py"
        return f.is_file() and re.search(r"^from flame_motion(\.fight)? import .*\bFight\b", f.read_text(encoding="utf-8"), re.M) is not None

    def film_of(self, mid: str) -> look.Film:
        f = self.out(mid) / "move.json"
        if not f.is_file():
            self.run(mid)
        return look.Film(load_clip(self.root, mid), read_json(f))

    def make(self, mid: str, film: bool = True, say=lambda text: None, fx: bool = False, draft: bool = False) -> dict:
        d = self.run(mid)
        if d.get("fight"):
            return self._make_fight(mid, d, film, fx, say, draft)
        f, out = look.Film(load_clip(self.root, mid), d), self.out(mid)
        d["picture"] = str(look.sheet(f, out / f"{mid}.jpg"))
        if film:
            say("Filming it...")
            d["film"] = str(look.film(f, out / f"{mid}.mp4", d["title"]))
        d["version"] = self.keep(mid)
        return d

    def _make_fight(self, mid: str, d: dict, film: bool, fx: bool, say, draft: bool = False) -> dict:
        from . import room
        script, out = self.home(mid) / "move.py", self.out(mid)
        d["picture"] = str(room.board(script, out / f"{mid}.jpg", [(k, [q["best"]]) for k, q in enumerate(d["shots"])]))
        if film:
            size = {"w": 640, "h": 360, "draft": True} if draft else {}  # small, but with every picture: at half of them a twitch cannot be seen
            d["film"] = str(room.film(script, out / f"{mid}{'' if fx else '-movement'}{'-draft' if draft else ''}.mp4", fx=fx, say=say, **size))
        d["version"] = self.keep(mid)
        return d

    def sounding(self, mid: str, film: Path, title: str | None = None, say=lambda text: None) -> str:
        """The film of a fight with its sound, by Flame Audio: sounds/<id>/sound.py is written once and is the person's own from then on."""
        import importlib.util
        if importlib.util.find_spec("flame_audio") is None:
            raise FlameError("Flame Audio is not installed, so the film stays silent.", "missing-module", fix=f"The film is {film}. Flame Audio is a module of its own.")
        from flame_audio.work import Studio as Sounds
        s, clip = Sounds(self.root), film.resolve().relative_to(self.root).as_posix() if film.resolve().is_relative_to(self.root) else str(film)
        if not (s.home(mid) / "sound.py").is_file():
            s.starter(mid, None, clip, None, title)
        else:
            self._as_long(s.home(mid) / "sound.py", mid, film, say)
        say("Putting sound on it...")
        made = Path(s.make(mid, clip=clip, say=say)["film"])
        out = film.with_name(film.stem + "-with-sound" + made.suffix)  # two films of the same name, one of them silent, get mixed up
        shutil.copyfile(made, out)
        return str(out)

    def _as_long(self, script: Path, mid: str, film: Path, say) -> None:
        """The fight has been cut since its sound was written: the one number that says how long the sound is goes along with it."""
        told = film.with_suffix(".moments.json")
        text = script.read_text(encoding="utf-8")
        m = re.search(r"\bSound\(\s*(['\"])" + re.escape(mid) + r"\1\s*,\s*(?:seconds\s*=\s*)?(\d+(?:\.\d+)?)", text)
        if not m or not told.is_file():
            return
        now = round(float(read_json(told)["seconds"]), 3)
        if abs(float(m[2]) - now) > 0.02:
            write_text(script, text[:m.start(2)] + f"{now:g}" + text[m.end(2):])
            say(f"The film is {now:g} s long now, so sounds/{mid}/sound.py is too (it said {m[2]}).")

    def look_fight(self, mid: str, shots: list[int] | None, times: list[float] | None, side: bool = False, size: int = 480, fx: bool = False) -> list[Path]:
        """Drawings of some shots as the film's camera sees them, and with `side` from beside as well. Times count from the start of the
        fight, or of the shot when one shot is asked for."""
        from . import fight, room
        script = self.home(mid) / "move.py"
        f = fight.load(script)
        if shots is None and times is None:
            want = [(k, [s.seconds / 2]) for k, s in enumerate(f.shots)]
        elif times is None:
            want = [(k, None) for k in shots]
        elif shots:
            want = [(shots[0], times)]
        else:
            want = []
            for t in times:
                k = max(0, sum(1 for s in f.shots if s.start <= t + 1e-6) - 1)
                if want and want[-1][0] == k:
                    want[-1][1].append(f.shots[k].to_shot(t - f.shots[k].start))
                else:
                    want.append((k, [f.shots[k].to_shot(t - f.shots[k].start)]))
        return room.boards(script, self.out(mid) / f"{mid}-look.jpg", want, size, round(size * 9 / 16), side=side, fx=fx)

    def export(self, mid: str, fps: int = 30) -> Path:
        """An .rbxmx for the Animation Editor, for games that play animations by their own asset ID."""
        d = self.run(mid)
        if d.get("fight"):
            raise FlameError("A fight is not one animation: its bodies, places and camera belong together.", "is-fight", mid, f"flame build {mid}, then flame install {mid} --into <game>. Flame's runtime plays it without any upload.")
        clip = compile_clip(load_clip(self.root, mid))
        text = keyframe_sequence(clip, fps, PRIORITY[d["priority"]], d["mask"])
        return write_text(self.out(mid) / f"{mid}.rbxmx", text)

    # --- versions: nothing that was ever finished is lost ---
    def keep(self, mid: str) -> int:
        script = self.home(mid) / "move.py"
        now, old = digest(script.read_text(encoding="utf-8")), self.versions(mid)
        same = next((v["n"] for v in reversed(old) if v["digest"] == now), None)
        if same:
            return same
        n = (old[-1]["n"] if old else 0) + 1
        to = self.out(mid) / "versions" / str(n)
        to.mkdir(parents=True, exist_ok=True)
        for f in (script, self.root / "clips" / f"{mid}.json", self.out(mid) / f"{mid}.jpg"):  # a fight has no clip of its own name: its clips come back with the script
            if f.is_file():
                shutil.copy2(f, to / ("clip.json" if f.suffix == ".json" else f.name))
        write_json(to / "version.json", {"n": n, "digest": now})
        return n

    def versions(self, mid: str) -> list[dict]:
        root = self.out(mid) / "versions"
        return sorted((read_json(p / "version.json") for p in root.iterdir() if (p / "version.json").is_file()), key=lambda v: v["n"]) if root.is_dir() else []

    def bring_back(self, mid: str, n: int, film: bool = True) -> dict:
        src = self.out(mid) / "versions" / str(n) / "move.py"
        if not src.is_file():
            raise FlameError(f"{mid} has no version {n}.", "not-found", fix="Versions: " + (", ".join(str(v["n"]) for v in self.versions(mid)) or "none yet"))
        self.keep(mid)
        shutil.copy2(src, self.home(mid) / "move.py")
        return self.make(mid, film)

    # --- starting ---
    def starter(self, mid: str, ask: str | None = None, weapon: str | None = None, stance: str | None = None, title: str | None = None) -> Path:
        f = self.home(mid) / "move.py"
        if f.exists():
            raise FlameError(f"moves/{mid}/move.py is already there.", "exists", str(f), "Change that file, or pick another ID.")
        if weapon:
            _pick(WEAPONS, weapon, "weapon")
        if stance:
            _pick(STANCES, stance, "stance")
        words = set(re.findall(r"[a-z]+", f"{mid} {title or ''} {ask or ''}".lower()))
        weapon = weapon or next((w for w in WEAPONS if w in words or w + "s" in words), None) or ("sword" if words & {"slash", "stab", "blade", "cut", "swordfight"} else None)
        if ask_ := next((t for t in (ask, title, mid.replace("-", " ")) if t and is_fight(t)), None):
            return write_text(f, draft(mid, title, ask or ask_))
        said = ask or title or mid.replace("-", " ")
        if words_of.is_drive(said):
            return write_text(f, words_of.drive_draft(mid, title, ask))
        if words_of.is_ability(said):
            return write_text(f, words_of.ability_draft(mid, title, ask))
        if words_of.is_run(said):
            return write_text(f, words_of.run_draft(mid, title, ask))
        lines, st = _first_draft(words, weapon)
        stance = stance or st
        args = [repr(mid)] + ([f"weapon={weapon!r}"] if weapon else []) + ([f"stance={stance!r}"] if stance and not weapon else []) + ([f"title={title!r}"] if title else []) + ([f"about={ask!r}"] if ask else [])
        write_text(f, f'"""{title or mid.replace("-", " ").capitalize()}. Run `flame motion make {mid}` after every change, then `flame motion critic {mid}`, until a critic gives 90."""\nfrom flame_motion import Move\n\nm = Move({", ".join(args)})\n' + "\n".join(lines) + "\n\nm.save()\n")
        return f


DRAFTS = [  # words in the request, what a first draft calls, its stance
    ({"idle", "breathing", "standing"}, ["m.idle()"], None), ({"sprint"}, ["m.run(speed=26)"], None), ({"run", "running", "jog"}, ["m.run(speed=18)"], None), ({"walk", "walking", "strut", "sneak"}, ['m.walk(speed=6, mood="normal")'], None),
    ({"dance", "dancing"}, ['m.dance("bounce", bpm=120)'], None), ({"wave", "hello", "greet"}, ["m.wave(0.5)"], None), ({"bow"}, ["m.bow(0.8)"], None), ({"cheer", "win", "victory", "celebrate"}, ["m.cheer(0.5)"], None), ({"laugh"}, ["m.laugh(0.5)"], None),
    ({"combo", "punches", "kicks"}, ["m.combo([0.55, 0.95, 1.5])", "m.feel(bigger=0.5, heavier=0.3)"], "fight"), ({"jab"}, ["m.punch(0.45, power=0.8)"], "fight"), ({"kick"}, ['m.kick(0.7, way="round")', "m.feel(bigger=0.5)"], "fight"), ({"dash"}, ["m.dash(0.35, forward=10)"], None), ({"roll", "dodge"}, ["m.roll(0.3, forward=7)"], None),
    ({"slam", "smash", "meteor"}, ['m.slam(1.4, height=6, way="fist", power=1.4)', "m.feel(bigger=0.6, heavier=0.5)"], None), ({"jump", "flip"}, ['m.jump(0.45, height=3.5, way="tuck")'], None), ({"death", "die", "dies", "dead"}, ['m.die(0.2, way="knees")'], None),
    ({"cast", "spell", "magic", "beam", "fireball"}, ['m.cast(1.1, way="push", charge=0.5)', "m.feel(bigger=0.5)"], "mage"), ({"punch", "fight", "attack", "hit"}, ["m.punch(0.6, charge=0.15, power=1.4)", "m.feel(bigger=0.5, heavier=0.3)"], "fight"),
]


def _first_draft(words: set, weapon: str | None) -> tuple[list[str], str | None]:
    if weapon and words & {"combo", "moves", "attacks", "slashes", "swings", "cuts"}:
        return ['m.slash(0.6, "down", power=0.9)', 'm.slash(1.0, "back", power=0.9, step=False)', "m.spin_slash(1.65)", 'm.slash(2.5, "over", power=1.6, charge=0.15)', "m.feel(bigger=0.5, heavier=0.3)"], None
    if weapon and not words & {"idle", "walk", "run", "dance"}:
        return ['m.slash(0.65, way="down", power=1.2)', "m.feel(bigger=0.5, heavier=0.3)"], None
    for want, lines, stance in DRAFTS:
        if words & want:
            return lines, stance
    return ["# flame motion blocks lists what a move can do; `at` is the moment that matters", 'm.cast(0.9, way="push")', "m.feel(bigger=0.4)"], None
