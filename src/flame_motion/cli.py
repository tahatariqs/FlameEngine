"""flame motion ...: the commands. Each does one whole step of the work and says what to do next."""
from __future__ import annotations

import sys
from pathlib import Path

import flame.cli_timeline  # noqa: F401  build, install, history and the rest work with Motion alone
from flame.cli import arg, command, rel
from flame.core import Diagnostic, FlameError, Result, read_json

from .work import Studio

ID = arg("id", help="move ID: lowercase words joined by dashes")


def studio(a) -> Studio:
    return Studio.find(Path(a.project or "."))


def _also(f: Path, words: str) -> list[str]:
    from .hints import fitting
    rows = fitting(f.read_text(encoding="utf-8"), words) if f.is_file() else []
    return ["Fits what was asked for and is not used yet:", *(f"  {x}" for x in rows)] if rows else []


@command("motion start", "write a starter script for a move, with a first draft of what you ask for", ID, arg("--ask", help="what the person asked for, in their own words"), arg("--weapon", help="sword, dagger, greatsword, hammer, axe, spear, staff"), arg("--stance", help="how the body stands before and after"), arg("--title"))
def start(a):
    s = studio(a)
    f = s.home(a.id) / "move.py"
    if a.dry_run:
        return Result("motion start", data={"dryRun": True}, text=[f"{rel(f)} is already there; nothing would change." if f.exists() else f"Would write {rel(f)}."])
    f = s.starter(a.id, a.ask, a.weapon, a.stance, a.title)
    more = _also(f, " ".join(x for x in (a.ask, a.title, a.id.replace("-", " ")) if x))
    more = [*_not_yet(a.ask or ""), *more]
    if s.is_fight(a.id):
        if ".car(" in f.read_text(encoding="utf-8"):
            return Result("motion start", outputs=[rel(f)], text=[f"Wrote {rel(f)}: every shot of the drive, with the street, the cars and the camera. It can be filmed as it is. Then make it your own: change the places and times a car goes through; flame motion blocks car lists all of it.", *more], next_action=f"flame motion make {a.id} --fx --draft, then flame motion critic {a.id}: 3 or 4 rounds are usual, until a critic gives 90 or the score stands still")
        return Result("motion start", outputs=[rel(f)], text=[f"Wrote {rel(f)}: a whole fight, with people, a place and every blow. It can be filmed as it is. Then make it your own: flame motion beats lists the pieces, flame motion blocks wear places the clothes and the places.", *more], next_action=f"flame motion make {a.id} --fx --draft, then flame motion critic {a.id}: 3 or 4 rounds are usual, until a critic gives 90 or the score stands still")
    return Result("motion start", outputs=[rel(f)], text=[f"Wrote {rel(f)}, a first draft. Turn it into your move: flame motion blocks lists what there is.", *more], next_action=f"flame motion make {a.id}")


def _not_yet(text: str) -> list[str]:
    """What they asked for by name and nobody can hold yet: said aloud, so that it is told to them and not left out in silence."""
    import re

    from .ask import NOT_YET
    from .kit import WEAPONS
    lost = [n for n, w in NOT_YET.items() if re.search(r"\b(?:" + w.replace(" ", "|") + r")\b", text.lower())]
    return [f"Flame Motion has no {' or '.join(lost)} to hold yet, so the draft goes without. Tell them, or give them one of these: {', '.join(WEAPONS)}. One of your own is s.thing(..., boxes=[...])."] if lost else []


@command("motion blocks", "list what a move script can use, or explain some: blocks, stances, weapons, channels, feel, arms", arg("names", nargs="*", help="for example: punch slash, or: stances, weapons, channels, feel, moves, or a group such as fight"))
def blocks(a):
    import inspect

    from . import kit
    from .body import GROUPS
    B = kit.BLOCKS
    groups = list(dict.fromkeys(g for g, _, _ in B.values()))
    lines = lambda n: [f"  m.{kit.signature(n)}", f"      {B[n][1]}"]
    if not a.names:
        text = ["What a script can call (m = Move(...)). `at` is the moment that matters, in seconds or as a name (\"hit+0.2\"); the wind-up before it comes by itself.", ""]
        for g in groups:
            text += [f"{g}:"] + [x for n, (q, _, _) in B.items() if q == g for x in lines(n)]
        text += ["", "Move(id, seconds=None, stance=None, weapon=None, title=None, about=''): seconds are worked out when left out", "the whole move: m.feel(bigger=0.5, heavier=0.3), m.pause(at, seconds) a hit stop, m.shake(at, power), m.camera([...]), m.mark(name, at), m.only_upper(), m.stay()",
                 "more: flame motion blocks stances | weapons | channels | feel | arms | Move. For fights: flame motion beats, flame motion blocks Fight | Shot | Act | camera | light | wear | places"]
        return Result("motion blocks", data={"blocks": {n: {"group": g, "about": ab, "call": kit.signature(n)} for n, (g, ab, _) in B.items()}, "stances": list(kit.STANCES), "weapons": list(kit.WEAPONS), "feel": list(kit.FEEL)}, text=text)
    text = []
    for n in a.names:
        n = n.partition("(")[0].removeprefix("m.")
        if n in B:
            text += lines(n)
        elif n in groups:
            text += [f"{n}:"] + [x for k, (g, _, _) in B.items() if g == n for x in lines(k)]
        elif n in ("stances", "stance"):
            text += ["stance=, how the body stands before and after; m.stance(at, name) changes it:"] + [f"  {k}: {v[3]}" for k, v in kit.STANCES.items()]
        elif n in ("weapons", "weapon"):
            text += ["weapon=, what the right hand holds (drawn in pictures; in the game it is your own tool):"] + [f"  {k}: {'both hands' if v[1] == 2 else 'one hand'}, weight {v[3]:g}, stands as {v[2]}" for k, v in kit.WEAPONS.items()]
        elif n in ("channels", "poses"):
            text += ["What a pose in m.keys can say. Degrees, or studs for `at`. Forward, right and up are positive; turning and tilting are positive to the character's left. What a pose leaves out stays as in the stance.",
                     "  at: x (right), y (up from standing), fwd", "  hips: lean (forward), turn, tilt        chest: bend, twist, side        head: nod (down), look, cock. The head keeps looking ahead whatever the chest does.",
                     "  arms, r_ or l_ in front: raise (90 level in front, 180 overhead), out (away from the body), roll (90 turns the elbow so the forearm comes across the chest), elbow (0 straight, 140 closed), wrist, flick",
                     "  aim_r, aim_l: (right, up from the floor, forward), a place this hand points or punches at; it replaces raise and out", "  swing (with a weapon): w_plane (0 level, 45 from the right shoulder to the left hip, 90 straight down), w_angle (0 in front, 140 wound up behind, -100 followed through), w_lag (how far the blade trails the hand), w_reach, w_high, w_hold (0 lets go)",
                     "  legs: m.foot(side, at, seconds, Spot(x, fwd, y=0, yaw=0, pitch=0, air=False)); from flame_motion.body import Spot. A foot that is not sent anywhere stays planted.",
                     "  how a pose is reached: flow (pass through), stop (come to rest), hit (arrive fast and go on), snap (arrive fast, stop dead), soft (overshoot a little and settle)", "  all names: " + ", ".join(c for g in GROUPS.values() for c in g)]
        elif n in ("feel", "words"):
            text += ["m.feel(word=0..1.5), over the whole move:"] + [f"  {k}: {v}" for k, v in kit.FEEL.items()]
        elif n == "arms":
            text += ["from flame_motion.kit import arm; arm(name, \"left\" | \"right\" | \"both\") gives an arm shape for a pose: " + ", ".join(kit.ARMS)]
        elif n in ("wear", "clothes", "outfits"):
            from .wear import WEAR
            text += ['f.fighter("hero", wear="samurai", color="#A3243B", accent="#E2B23A") dresses somebody of a fight; in the game it is the player\'s own avatar:'] + [f"  {k}: for {', '.join(w.split()[1:9])}" for k, (_, _, w) in WEAR.items()]
        elif n in ("place", "places"):
            from .places import PLACES, about
            text += ["f.place(name) builds everything round a fight:"] + [f"  {k}: {about(k)}" for k in PLACES]
        elif n in ("Move", "move", "moves"):
            text += ["Move" + str(inspect.signature(kit.Move.__init__)).replace("self, ", "").replace(" -> None", "")]
            text += [f"  m.{k}{str(inspect.signature(getattr(kit.Move, k))).replace('self, ', '').replace('self', '')}\n      {getattr(kit.Move, k).__doc__.splitlines()[0]}" for k in ("feel", "mark", "pause", "shake", "camera", "act", "foot", "go", "only_upper", "stay", "call_fine", "save")]
        elif found := _of_a_fight(n):
            text += found
        else:
            raise FlameError(f"There is nothing called '{n}'.", "unknown-block", fix=_near(n, [*B, *groups, "wear", "places", "stances", "weapons", "channels", "feel", "arms", "Move", "Fight", "Shot", "Act", "camera", "light"]))
        text.append("")
    return Result("motion blocks", data={"help": text}, text=text)


FIGHT_WORDS = {  # what somebody looks for, and the calls that answer it
    "camera": ("Shot.film", "Shot.follow", "Shot.cam", "Shot.tune", "Shot.shake", "Shot.cut_away", "Fight.inside"), "light": ("Shot.light", "Shot.day", "Shot.impact", "Fight.place"),
    "car": ("Fight.car", "Shot.drive", "Shot.chase"), "time": ("Shot.slow", "Shot.stop", "Shot.rate", "Fight.shot"), "set": ("Fight.place", "Fight.box", "Fight.ball", "Fight.post", "Shot.thing", "Shot.breach", "Shot.cut_away", "Fight.inside"),
    "threads": ("Fight.hang", "Shot.line", "Shot.stroke"), "moments": ("Shot.mark", "Act.mark"), "gore": ("Act.split",)}


def _of_a_fight(n: str) -> list[str]:
    """Everything a script can call on f, a shot or somebody in it: a whole class, a word like "camera", or one call by its name."""
    import inspect

    from .fight import Act, Fight, Shot  # the fight first: the pieces hang on it
    from .kit import Move
    BEATS = __import__("flame_motion.beats", fromlist=["BEATS"]).BEATS
    kinds = {"Fight": (Fight, "f"), "Shot": (Shot, "s"), "Act": (Act, "a")}
    full = {}
    for k, (c, short) in kinds.items():
        for m, g in inspect.getmembers(c, inspect.isfunction):
            if m[0] != "_" and g.__doc__ and not (k == "Fight" and m in BEATS):
                full[f"{k}.{m}"] = short, g
    sign = lambda g: __import__("re").sub(r": '([^']*)'", r": \1", str(inspect.signature(g)).replace("(self, ", "(").replace("(self)", "()").partition(" -> ")[0])
    say = lambda q, whole=True: [f"  {full[q][0]}.{q.split('.')[1]}{sign(full[q][1])}"] + [f"      {x.strip()}" for x in full[q][1].__doc__.strip().splitlines()[:None if whole else 1] if x.strip()]
    word = n.lower()
    if word in FIGHT_WORDS:
        return [f"{word}:"] + [x for q in FIGHT_WORDS[word] if q in full for x in say(q)]
    if word in ("fight", "shot", "act", "fighter"):
        k = {"fight": "Fight", "shot": "Shot"}.get(word, "Act")
        about = {"Fight": 'f = Fight("id", title="", about="", stage="moon", on=12). The finished pieces are in: flame motion beats',
                 "Shot": 's = f.shot(1.5, "what happens"). By word: flame motion blocks camera | light | time | set | threads | moments',
                 "Act": "a = s.put(fighter): somebody in one shot. Every block of a single move works on it as well: flame motion blocks"}[k]
        own = [q for q in full if q.startswith(k + ".") and not (k == "Act" and hasattr(Move, q[4:]))]
        return [f"{k}: {about}"] + [x for q in own for x in say(q, False)] + ["  one call with everything it takes: flame motion blocks " + own[0].split(".")[1]]
    word = n.split(".")[-1]
    if word in BEATS:  # a finished piece of a fight, also when it is asked for here
        from .beats import signature
        return [f"  {signature(word)}", f"      {BEATS[word][0]}", "      All finished pieces: flame motion beats"]
    return [x for q in full if q.split(".")[1] == word for x in say(q)]


@command("motion beats", "list the finished pieces a fight is made of: runs, blows, throws, clashes, powers, a whole fight in one line", arg("names", nargs="*", help="only these, for example: launch finish"))
def beats(a):
    from . import Fight, beats as pieces  # the fight first: the pieces hang on it
    assert Fight
    BEATS, signature = pieces.BEATS, pieces.signature
    for n in a.names:
        if n not in BEATS:
            raise FlameError(f"There is no piece called '{n}'.", "unknown-beat", fix=_near(n, list(BEATS)).replace("blocks", "beats"))
    names = a.names or list(BEATS)
    text = ["Every line adds one to three shots to a fight f = Fight(...), bodies, camera, slow motion and what effects and sound answer to; the next goes on where it ends."] if not a.names else []
    for n in names:
        text += [f"  {signature(n)}", f"      {BEATS[n][0]}"]
    return Result("motion beats", data={"beats": {n: {"about": BEATS[n][0], "call": signature(n)} for n in names}}, text=text)


def _near(n, names) -> str:
    import difflib
    near = difflib.get_close_matches(n, names, 3)
    return ("Did you mean " + ", ".join(near) + "?") if near else "flame motion blocks lists everything."


def _told_fight(d: dict) -> list[str]:
    t = [f"{d['id']}: {d['seconds']:g} s in {len(d['shots'])} shots, {len(d['fighters'])} fighters ({', '.join(d['fighters'])}), version {d['version']}"]
    if d["effect"]:
        t.append(f"  effects/{d['id']}/effect.json plays all of it in the game: bodies, places, camera and, with Flame FX, weapons and effects.")
    else:
        t.append("  effects/ holds an effect of the same name that Motion did not make, so only the clips were written.")
    if d["set"]:
        t.append(f"  build/motion/{d['id']}/set.rbxmx is the set as a model of plain parts, to insert in Studio.")
    return t


def _told(d: dict) -> list[str]:
    if d.get("fight"):
        return _told_fight(d)
    q = d["measured"]
    t = [f"{d['id']}: {d['seconds']:g} s" + (", loops" if d["loop"] else "") + f", {d['keys']} keys, version {d['version']}", "  moments: " + (", ".join(f"{k} {v:.2f}" for k, v in d["marks"].items()) or "none"), f"  fastest {'blade' if d['weapon'] else 'hand'} {q['fastest']:g} studs/s at {q['fastestAt']:.2f} s, hips between {q['hipsLow']:g} and {q['hipsHigh']:g} studs, {q['airSeconds']:g} s in the air"]
    if d["speed"]:
        t.append(f"  made for {d['speed']:g} studs a second. In the game: play it at rate = real speed / {d['speed']:g}, or the feet slide.")
    if d["travel"]:
        x, f, a = d["travel"][-1][1:]
        t.append(f"  travels {f:.1f} studs forward" + (f", {x:.1f} right" if abs(x) > 0.05 else "") + (f", turns {a:.0f} degrees" if abs(a) > 0.5 else "") + ". The effect moves an anchored NPC along; a player is moved by your game's code.")
    if not d["effect"]:
        t.append("  effects/ holds an effect of the same name that Motion did not make, so only the clip was written. Use the clip in that effect.")
    return t


@command("motion make", "run a move's script: write the clip and the effect, draw it, film it, measure it, keep the version", arg("ids", nargs="*", help="one move ID or several"), arg("--all", action="store_true", help="every move of the project"), arg("--no-film", action="store_true"), arg("--draft", action="store_true", help="a fight: a small film with half as many pictures, several times quicker, to judge a change by"), arg("--fx", action="store_true", help="a fight: film it with the effects of Flame FX. Without this you see the movement alone"), arg("--sound", action="store_true", help="a fight: put sound on the film with Flame Audio"))
def make(a):
    s = studio(a)
    ids = s.ids() if a.all else list(dict.fromkeys(a.ids))
    if not ids:
        raise FlameError("Say which move to make.", "missing", "ids", "You have: " + ", ".join(s.ids()) if s.ids() else "Start one: flame motion start <id>")
    r, failed = Result("motion make", effect=ids[0] if len(ids) == 1 else None, data={"moves": {}}), []
    if a.dry_run:
        for i in ids:
            if not (s.home(i) / "move.py").is_file():
                raise FlameError(f"There is no move called '{i}'.", "not-found", fix=f"Start one: flame motion start {i}")
        return Result("motion make", data={"dryRun": True}, text=[f"Would make {', '.join(ids)}: a clip, an effect, a picture and a film each."])
    for i in ids:
        try:
            d = s.make(i, film=not a.no_film, fx=a.fx, draft=a.draft, say=lambda t: print(t, file=sys.stderr, flush=True))
            if a.sound and d.get("fight") and "film" in d:
                d["silent"], d["film"] = d["film"], s.sounding(i, Path(d["film"]), d["title"] if "title" in d else None, lambda t: print(t, file=sys.stderr, flush=True))
        except FlameError as e:
            if len(ids) == 1:
                raise
            failed.append(i)
            r.diagnostics += e.diagnostics
            continue
        r.data["moves"][i] = d
        r.outputs += [rel(Path(d[k])) for k in ("film", "picture") if k in d]
        if "film" in d:
            r.text.append(f"The film to hand over: {rel(Path(d['film']))}" + (", with its sound" if "silent" in d else ", without sound" if d.get("fight") else ""))
        r.text += _told(d) + _also(s.home(i) / "move.py", f"{d.get('about') or ''} {d.get('title') or ''} {i.replace('-', ' ')}")
        r.diagnostics += [Diagnostic(**(n | {"path": ", ".join(x for x in (i, n.get("path")) if x)})) for n in d["notes"]]
    if failed:
        r.status = "failed"
        r.text.append(f"Not made: {', '.join(failed)}. The reasons are below.")
        r.next_action = f"flame motion make {failed[0]}"
    elif r.data["moves"][ids[0]].get("fight"):
        r.text.append(f"Open {r.outputs[-1]}: is it clear in every shot who does what to whom? Then every drawing of the shots that matter: flame motion look {ids[0]} --shot 3 --side")
        r.next_action = _judged(s, ids[0], r) if a.fx else f"flame motion make {ids[0]} --fx --draft, once the movement alone is good, then flame motion critic {ids[0]}"
    else:
        r.text.append(f"Open {r.outputs[-1]} and look at every pose: can you tell what it is from the shape alone? Then `flame motion look {ids[0]} --at 0.4,0.5` for one moment up close.")
        r.next_action = _judged(s, ids[0], r) if not a.no_film else f"flame motion make {ids[0]}"
    return r


def _judged(s: Studio, mid: str, r: Result) -> str:
    """What is still to do after a film: critics, until one of them gives it the goal."""
    from . import review
    from flame.core import digest
    done = review.scored(review.state(s, mid))
    if done and review.finished(done[-1], rounds=len(done)) and done[-1]["digest"] == digest((s.home(mid) / "move.py").read_text(encoding="utf-8")):
        r.data["finished"] = True
        return f"flame build {mid}"
    last = f"The last critic gave {done[-1]['score']:g} of 100 after {len(done)} round(s)." if done else "Nobody but you has seen it."
    r.data["finished"] = False
    if done and (why := review.over(review.state(s, mid))):
        top = review.best(review.state(s, mid))
        r.data["toDo"] = f"STOP HERE: {why}. The best score is {top['score']:g} of 100 (round {top['n']}). Make no more rounds; tell the person the score, what still holds it down and what you would do about it."
        r.text.append(r.data["toDo"])
        return f"flame build {mid}"
    r.data["toDo"] = (f"NOT FINISHED. {last} The person expects 90. Let a critic see it: flame motion critic {mid}. Repair everything at once, film once, a new critic: 3 or 4 rounds are usual. Do this without being asked; a first try usually has mistakes that you do not notice yourself.")
    r.text.append(r.data["toDo"])
    return f"flame motion critic {mid}"


@command("motion look", "draw some moments of a move big, from any side", ID, arg("--at", help="seconds or moments, with commas: 0.4,hit,hit+0.1"), arg("--from", dest="start", type=float, metavar="S", help="every picture of one stretch"), arg("--to", dest="end", type=float, metavar="S"), arg("--view", default="front,side", help="front, side, back, or degrees round the character"), arg("--size", type=int, default=420), arg("--shot", help="a fight: every drawing of these shots, as the film has them: 3 or 3,4"), arg("--side", action="store_true", help="a fight: also from beside, to judge distances"), arg("--fx", action="store_true", help="a fight: with the place, the light, the clothes and the effects of the film, slower"))
def look_cmd(a):
    from . import look
    s = studio(a)
    if s.is_fight(a.id):
        return _look_fight(a, s)
    f = s.film_of(a.id)
    marks = {m["id"]: m["t"] for m in f.clip["markers"]}

    def when(x: str) -> float:
        import re
        m = re.fullmatch(r"(.+?)([+-][\d.]+)?", x.strip())
        try:
            return float(x)
        except ValueError:
            if m and m[1] in marks:
                return marks[m[1]] + float(m[2] or 0)
            raise FlameError(f"'{x}' is not a time or a moment of this move.", "unknown-name", "at", "Moments: " + (", ".join(marks) or "none")) from None
    if a.start is not None or a.end is not None:
        t0, t1 = a.start or 0.0, a.end if a.end is not None else f.seconds
        n = max(2, min(24, round((t1 - t0) * 30) + 1))
        ts = [t0 + (t1 - t0) * i / (n - 1) for i in range(n)]
    else:
        ts = [when(x) for x in a.at.split(",")] if a.at else None
    views = []
    for v in a.view.split(","):
        try:
            views.append((float(v), 8))
        except ValueError:
            if v not in look.VIEWS:
                raise FlameError(f"There is no view '{v}'.", "unknown-name", "view", "Views: " + ", ".join(look.VIEWS) + ", or degrees: 0 is straight in front.") from None
            views.append(v)
    p = look.sheet(f, s.out(a.id) / f"{a.id}-look.jpg", views=tuple(views), size=max(160, min(900, a.size)), times=[max(0.0, min(f.seconds, t)) for t in ts] if ts else None)
    return Result("motion look", outputs=[rel(p)], text=[f"Wrote {rel(p)}. Blue is the character's right side, orange the left; the red dots are the path of the hand or blade."])


def _look_fight(a, s: Studio) -> Result:
    def numbers(text: str, kind, what: str) -> list:
        try:
            return [kind(x) for x in text.split(",")]
        except ValueError:
            raise FlameError(f"'{text}' is not {what}.", "bad-value", fix="Give numbers with commas.") from None
    shots = [k - 1 for k in numbers(a.shot, int, "a shot, or several")] if a.shot else None
    times = numbers(a.at, float, "a time in seconds, or several") if a.at else None
    if a.start is not None or a.end is not None:
        t0, t1 = a.start or 0.0, a.end if a.end is not None else (a.start or 0.0) + 1.0
        n = max(2, min(24, round((t1 - t0) * 24) + 1))
        times = [t0 + (t1 - t0) * i / (n - 1) for i in range(n)]
    ps = s.look_fight(a.id, shots, times, a.side, max(240, min(960, a.size + 60)), a.fx)
    return Result("motion look", outputs=[rel(p) for p in ps], text=[f"Wrote {', '.join(rel(p) for p in ps)}: the shots as the film's camera sees them, " + ("with" if a.fx else "without") + " effects" + (", and below each one the same moment from beside." if a.side else ".") + " Each picture says its shot, the second after the cut, and below it the second of the film: --at alone counts in the film, --at with one --shot counts from its cut."])


@command("motion list", "the moves of this project, or finished examples to read", arg("--examples", action="store_true"))
def list_cmd(a):
    if a.examples:
        from . import examples
        ns = sorted(p.parent.name for p in examples().glob("*/move.py"))
        return Result("motion list", data={"examples": ns}, text=[f"  {n}   flame guide {n}" for n in ns] or ["There are none in this install."])
    s = studio(a)
    ids = s.ids()
    return Result("motion list", data={"moves": ids}, text=[f"  {i}  versions: {', '.join(str(v['n']) for v in s.versions(i)) or 'not made yet'}" for i in ids] or ["There are no moves yet."], next_action="" if ids else "flame motion start my-move")


@command("motion rig", "draw pictures and films with your own R15 rig from now on, or list the bodies there are", arg("file", nargs="?", help="a .blend, .fbx, .glb, .gltf or .obj file with the fifteen parts of an R15 character; Blender reads it"), arg("--name", help="what to call it"))
def rig_cmd(a):
    from flame import avatar, rigs
    if a.file and a.dry_run:
        return Result("motion rig", data={"dryRun": True}, text=[f"Would read {a.file} with Blender and keep its fifteen parts in {rigs.folder()}."])
    if a.file:
        name = rigs.bring(Path(a.file), a.name)
        return Result("motion rig", data={"rig": name}, text=[f"Pictures and films show the body \"{name}\" from now on.", "It is only for pictures. Nothing of the file goes into a clip, an effect or a game; there the game's own characters move."], next_action="flame motion make <id>")
    mine = rigs.names()
    return Result("motion rig", data={"rigs": mine, "drawn": avatar.usual()}, text=[f"Drawn now: {avatar.usual()}", "Your own: " + (", ".join(mine) or "none yet"), f"They lie in {rigs.folder()}. Take a file out of there to go back to Flame's block body."], next_action="flame motion rig <file>")


@command("motion export", "write an .rbxmx for Roblox's Animation Editor, for games that play animations by asset ID", ID, arg("--fps", type=int, default=30))
def export_cmd(a):
    s = studio(a)
    p = s.export(a.id, max(5, min(60, a.fps)))
    return Result("motion export", outputs=[rel(p)], text=[f"Wrote {rel(p)}: a KeyframeSequence for R15, with its loop, priority and moments.", "It is not uploaded. Insert it in Studio and publish it from the Animation Editor yourself. Flame's own runtime plays the clip without any upload: flame install."])


@command("motion critic", "one round with a critic who sees every picture and not your script; 3 or 4 rounds are usual, it stops at 90 or when the score stands still", ID, arg("--answer", help="the filled-in answer.json"), arg("--zoom", metavar="S", help="for the critic: some seconds of the film big, 3.1,3.2"), arg("--goal", type=float, default=90.0), arg("--rounds", type=int, help="stop after so many; 6 by itself, only the person may ask for more, never above 10"), arg("--new", action="store_true", help="start counting again; the old rounds are kept"))
def critic(a):
    from . import review
    s = studio(a)
    if a.zoom:
        try:
            ts = [float(x) for x in a.zoom.split(",") if x.strip()][:12]
        except ValueError:
            raise FlameError(f"'{a.zoom}' are not seconds.", "bad-value", "zoom", "For example --zoom 3.1,3.2,3.3") from None
        st = review.state(s, a.id)
        home = s.out(a.id) / "critic" / f"round-{st['rounds'][-1]['n']}" if st["rounds"] else s.out(a.id)
        film = home / "film.mp4" if st["rounds"] else review.film_of(s, a.id)
        p = review.zoom(film, ts, home / ("zoom-" + "-".join(f"{t:g}" for t in ts[:4]) + ".jpg"))
        return Result("motion critic", outputs=[rel(p)], text=[f"Open {p.resolve()}"])
    if a.dry_run:
        return Result("motion critic", data={"dryRun": True}, text=[f"Would {'write down the answer about' if a.answer else 'lay out every picture of'} {a.id}."])
    if not a.answer:
        if a.new:
            review.fresh(s, a.id)
        if why := review.over(review.state(s, a.id), a.rounds):
            raise FlameError(f"No more rounds: {why}.", "rounds-used", a.id, f"Hand over the best one with its score and what still holds it down. Only when the person asks for more: --rounds <number>, {review.MOST} at the most.")
        d = review.packet(s, a.id)
        r = Result("motion critic", effect=a.id, data=d, outputs=[rel(Path(d["packet"]))])
        if d["changed"]:
            r.outputs.append(rel(Path(d["changed"])))
            r.text.append(f"First open {rel(Path(d['changed']))} yourself: every shot that changed, round {d['against']} above, now below. Did a repair lose something that was better before? Then put that back first.")
        r.text += [f"Round {d['round']}, {d['pictures']} pictures, every single one there is" + (f"; {d['content']} shots stay as they are, a critic was content with them" if d["content"] else "") + ". Start a fresh agent that has not seen your script or this conversation, a new one every round, with exactly this sentence:", "", f"  Read {Path(d['packet']).resolve()}/BRIEF.md and do what it says.", "",
                   f"No way to start an agent? Then be the critic yourself: open every sheet, forget what you meant, write \"reviewer\": \"author\" in answer.json, and say so when you hand over. Be harder than feels right: a film its maker gave 77 got 60 from a stranger. Alone you need at least {review.ALONE} rounds."]
        r.next_action = f"flame motion critic {a.id} --answer {rel(Path(d['packet']) / 'answer.json')}"
        return r
    st = review.record(s, a.id, Path(a.answer))
    row, top = next(x for x in st["rounds"] if x["packet"] == read_json(Path(a.answer))["packet"]), review.best(st)
    who = {"independent": "an independent critic", "author": "the author", "person": "a person"}[row["reviewer"]]
    r = Result("motion critic", effect=a.id, data={"score": row["score"], "rounds": [{k: x[k] for k in ("n", "score", "version")} for x in review.scored(st)], "best": top["n"], "mistakes": row["mistakes"]})
    r.text = [f"Round {row['n']}: {row['score']:g} of 100 from {who}", "  " + "  ".join(f"{k} {v:g}/{review.POINTS[k]}" for k, v in row["scores"].items())]
    worst = sorted(row["mistakes"], key=lambda m: (-m["severity"], m["from"]))
    r.text += [f"  {'!' * m['severity']:<3} {m['from']:g} to {m['to']:g} s, {m['area']}: {m['see']} Instead: {m['should']}" for m in worst]
    r.text += [f"  keep: {k}" for k in row["keep"]]
    if row.get("again"):
        r.text.append("Shots to make again, worst first: " + "; ".join(f"{q['shot']} ({q['points']:g}{', ' + q['why'] if q.get('why') else ''})" for q in sorted(row["again"], key=lambda q: q["points"])) + ". Leave the others alone.")
    r.text.append("All rounds: " + ", ".join(f"{x['n']}: {x['score']:g}" for x in review.scored(st)))
    if top["n"] != row["n"]:
        r.text.append(f"Round {top['n']} is still the best with {top['score']:g}. flame motion back {a.id} {top['version']} --no-film brings its script back if this direction was wrong.")
    if review.finished(row, a.goal, len(review.scored(st))):
        r.text.append(f"That is the goal of {a.goal:g}, and nothing ruins a moment any more. Hand it over, with the score, how many rounds it took and what the critic still found.")
        r.next_action = f"flame motion make {a.id}" + (" --fx --sound" if s.is_fight(a.id) else "")
    elif why := review.over(st, a.rounds):
        r.text.append(f"STOP HERE: {why}. Make no more rounds and do not start over. Hand over the best one, round {top['n']} with {top['score']:g}, and tell the person its score, what still holds it down and what you would do about it. They decide whether more is worth it.")
    else:
        r.text.append(f"Not finished: the goal is {a.goal:g} with nothing marked !!!, and {review.LEAST} for every single shot. Fix all of !!! and as many !! as you can in moves/{a.id}/move.py, look at those moments yourself (flame motion look), all of it in one go, then film once and ask a new critic.")
        if row["reviewer"] == "author":
            r.text.append(f"You judged your own film, so go on for {max(1, review.ALONE - len(review.scored(st)))} more round(s) at least, whatever the score is. A maker sees less than a stranger.")
        points = [x["score"] for x in review.scored(st)]
        if len(points) > 1 and points[-1] < max(points[:-1]) + review.STEP:
            r.text.append("This round did not move the score. One more like it and Flame stops, so do not polish: take the weakest shot out and stage that moment in another way, with another block, another side, fewer things at once.")
        r.next_action = f"flame motion make {a.id}" + (" --fx --draft" if s.is_fight(a.id) else "") + f", then flame motion critic {a.id}"
    return r


@command("motion back", "bring an older version of a move back; the one you have now is kept too", ID, arg("version", type=int), arg("--no-film", action="store_true"))
def back(a):
    s = studio(a)
    if a.dry_run:
        return Result("motion back", data={"dryRun": True}, text=[f"Would bring back version {a.version} of {a.id}."])
    d = s.bring_back(a.id, a.version, film=not a.no_film)
    return Result("motion back", outputs=[rel(Path(d["picture"]))], text=[f"Version {a.version} is back.", *_told(d)], next_action=f"flame build {a.id}")
