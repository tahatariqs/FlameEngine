"""Commands for making and judging effects from pictures: kit, paint, make, look, watch, study, critic."""
from __future__ import annotations

import inspect
import os
import re
import subprocess
import sys
from pathlib import Path

from .cli import arg, command, rel
from .cli_fx import EFFECT, _times, picture_size, project
from .core import FlameError, Result
from .project import Project, validate


def _scene(p: Project, eid: str) -> Path:
    return p.effect_path(eid).parent / "scene.py"


def _stage(p: Project, eid: str, quiet=False):
    from .assets import Builder
    from .build import build_assets
    from .compile import compile_tier
    import importlib.util
    if not importlib.util.find_spec("moderngl"):
        raise FlameError("Finished pictures need the moderngl package.", "missing-tool", status="unsupported", fix='pip install "flame-engine[render]"')
    eff = p.load(eid)
    art = build_assets(p, eff, ("high",), Builder(p, quiet=quiet))["high"]
    return eff, compile_tier(eff, "high", p, art), art


def _run(p: Project, eid: str) -> list[str]:
    """Run the scene script, so what you look at is always what the script says."""
    f, made = _scene(p, eid), p.effect_path(eid)
    old = made.stat().st_mtime if made.exists() else 0
    if not f.exists() or (f.stat().st_mtime < old and max(q.stat().st_mtime for q in Path(__file__).parent.glob("*.py")) < old):  # nothing new in it, or in Flame, since the last run
        return []
    r = subprocess.run([sys.executable, str(f)], cwd=p.root, capture_output=True, text=True, errors="replace", env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if r.returncode:
        lines = [x for x in r.stderr.strip().splitlines() if x.strip()]
        where = next((x.strip() for x in reversed(lines) if str(f.name) in x), "")
        raise FlameError(f"scene.py stopped: {lines[-1] if lines else 'no message'}", "scene-script", rel(f), where or "Run it directly to see the whole message.")
    return r.stdout.strip().splitlines()


TOOLS = ("Scene", "pose", "mix", "Palette", "Model", "elements", "shapes")


SAID = {r"cameras?|cam|view|angle": "shot cut focus handheld shake", r"lens|blur|dof|depth|bokeh": "focus shot", r"grad\w*|colou?r_?grad\w*|lut|saturation|contrast": "dim grey flash world", r"slow\w*|time|timescale|bullet_?time|pause": "freeze shot",
        r"gun|shoot\w*|fire_gun|muzzle\w*|flash_?hider": "gunfire gun shooter", r"bullets?|impacts?|hole|decal": "bullet_hit", r"explo\w*|bomb|blast|boom": "real_explosion car_explodes grenade explosion", r"wreck\w*|destroy": "wreck car_explodes car_crash",
        r"vehicle|sedan|truck": "car stand_in_car car_explodes burnout", r"tyres?|tires?|drift": "burnout skid", r"flames?|burn|fire": "burning fire_jet fire_run", r"dust|steam|cloud": "smoke fog", r"map|street|road|city|place": "street world vault", r"glass|window": "window_breaks shatter", r"lights?|lamp": "light glow headlights"}


@command("kit", "list the building blocks a scene script can use, or explain some", arg("names", nargs="*", help="block names, for example crater splash"))
def kit_cmd(a):
    from . import kit
    from .sculpt import Model
    rows = {n: f for c in reversed(kit.Scene.__mro__[:-1]) for n, f in vars(c).items() if not n.startswith("_") and n != "palette" and callable(getattr(f, "__func__", f)) and not isinstance(f, property)}
    from . import craft, elements
    if a.names and all(n in TOOLS for n in a.names):
        text = []
        for n in a.names:
            if n == "elements":
                text += ['power = s.element("fire")   # or any words that name one; s.element("fire", "violet") recolours it'] + [f"    {k:10} {e['about']}" for k, e in elements.ELEMENTS.items()] + ["", "What each of them can do:"]
                for k, f in vars(elements.Element).items():
                    if not k.startswith("_") and inspect.isfunction(f):
                        text += ["power." + k + str(inspect.signature(f)).replace("(self, ", "(").replace("(self)", "()").replace("'", '"').split(" -> ")[0], "    " + inspect.cleandoc(f.__doc__ or "").replace("\n", "\n    ")]
            elif n == "shapes":
                from . import points
                text += ["from flame import points   # shapes for s.swarm; put them side by side with +, move them with .at .turned .scaled .spinning"]
                for k in points.__all__:
                    f = getattr(points, k)
                    if inspect.isfunction(f) and k != "unit":
                        text += ["points." + k + str(inspect.signature(f)).split(" -> ")[0], "    " + inspect.cleandoc(f.__doc__ or "").replace("\n", "\n    ")]
            elif n == "Model":
                text += ["from flame.sculpt import Model", "    " + inspect.cleandoc(Model.__doc__ or "").replace("\n", "\n    "), ""]
                for k, f in vars(Model).items():
                    if not k.startswith("_") and callable(f):
                        text += ["m." + k + str(inspect.signature(f)).replace("(self, ", "(").replace("(self)", "()"), "    " + inspect.cleandoc(f.__doc__ or "").replace("\n", "\n    ")]
            elif n == "Scene":
                text += ["from flame.kit import Scene", "s = Scene" + str(inspect.signature(kit.Scene)).split(" -> ")[0], '    s = Scene("coin-kill", "Coin kill", 6.6, palette="solar", world="day-field", caster=(-1.2, 0, -13), prompt="their own words")',
                         "    palette: a name (" + ", ".join(kit.PALETTES) + "), one colour \"#FF3E7A\", or a list from dark to white hot", "    world: " + ", ".join(kit.WORLDS) if hasattr(kit, "WORLDS") else "    world: see flame kit world",
                         "    caster: where the one who acts stands, None for nobody; people look along -Z, the camera of a first scene stands on the +Z side", "    seconds: how long all of it lasts; s.end_film(t) stops the film sooner", ""]
            elif n == "Palette":
                text += ['s.palette("ember")  ->  a Palette, also s.pal for the scene\'s own', "    " + inspect.cleandoc(kit.Palette.__doc__ or "").replace("\n", "\n    "), "    fields: " + ", ".join(kit.Palette.__dataclass_fields__)]
                text += [f"    {k:10} " + "  ".join(f"{x}={getattr(q, x)}" for x in ("dark", "main", "hot", "core", "accent")) for k, q in kit.PALETTES.items()]
            else:
                f = getattr(kit, n)
                text += [f"from flame.kit import {n}", n + str(inspect.signature(f)).split(" -> ")[0], "    " + inspect.cleandoc(f.__doc__ or "").replace("\n", "\n    "), ""]
        return Result("kit", data={"names": a.names}, text=text)
    a.names = [n.partition("(")[0].removeprefix("s.") for n in a.names]
    of_power = {k: f for k, f in vars(elements.Element).items() if not k.startswith("_") and inspect.isfunction(f)}
    a.names = [n.removeprefix("power.") for n in a.names]
    powers = [x for n in a.names if n in of_power for x in ("power." + n + str(inspect.signature(of_power[n])).replace("(self, ", "(").replace("(self)", "()").replace("'", '"').split(" -> ")[0] + '   # power = s.element("fire")', "    " + inspect.cleandoc(of_power[n].__doc__ or "").replace("\n", "\n    "), "")]
    bad = [n for n in a.names if n not in rows and n not in TOOLS and n not in of_power]
    def meant(names):
        import difflib
        said = [q for n in names for w, of in SAID.items() if re.fullmatch(w, n.lower()) for q in of.split()]  # what others call it
        near = said or [q for n in names for q in difflib.get_close_matches(n, [*rows, *TOOLS], 3, 0.5) or [x for x in rows if n.lower() in x][:4]]
        return "Did you mean " + ", ".join(dict.fromkeys(near)) + "? " if near else ""
    if bad and len(bad) == len(a.names):
        raise FlameError(f"There is no block '{bad[0]}'.", "unknown-block", fix=meant(bad) + "flame kit lists them all. Also: " + ", ".join(TOOLS))
    sig = lambda n, f: "s." + n + str(inspect.signature(getattr(f, "__func__", f))).replace("(self, ", "(").replace("(self)", "()").replace("'", '"').split(" -> ")[0]
    doc = lambda f: inspect.cleandoc(getattr(f, "__func__", f).__doc__ or "").strip()
    data = {n: {"call": sig(n, f), "about": doc(f)} for n, f in rows.items() if not a.names or n in a.names}
    text = [x for n, q in data.items() for x in ([q["call"], "    " + q["about"].replace("\n", "\n    "), ""] if a.names else [f"  {n:14} {q['about'].splitlines()[0] if q['about'] else ''}"])]
    if a.names:
        text = powers + text
    if a.names:  # blocks and tools may be asked for together, and one wrong name does not hide the others
        for n in a.names:
            if n in TOOLS:
                text += kit_cmd(type(a)(**{**vars(a), "names": [n]})).text
        text += [f"There is no block '{n}'. {meant([n])}flame kit lists them all." for n in bad]
    else:
        text, left = [], dict.fromkeys(data)
        def first(n):  # its first sentence, or as much of it as fits
            about = re.split(r"(?<=[.])\s", " ".join(data[n]["about"].split()), maxsplit=1)[0]
            return about if len(about) <= 150 else about[:147].rsplit(" ", 1)[0] + " ..."
        for g, names in {**craft.GROUPS, "More": []}.items():
            names = [n for n in names if n in left] if names else list(left)
            for n in names:
                left.pop(n, None)
            text += [g + ":"] + [f"  {n:14} {first(n)}" for n in names] + [""] if names else []
        text += ["Palettes: " + ", ".join(kit.PALETTES), "Worlds:   " + ", ".join(kit.WORLDS), "Poses:    " + ", ".join(kit.POSES), "", "flame kit <name> ... shows how to call a block. Also: flame kit " + " | ".join(TOOLS)]
    return Result("kit", data={"blocks": data, "palettes": list(kit.PALETTES), "worlds": list(kit.WORLDS), "poses": list(kit.POSES)}, text=text)


@command("paint", "list the paintings that come with Flame, or look at one (yours too) before you use it", arg("names", nargs="*", help="library names, or paths to your own .glsl"), arg("--palette", default="#000000,#1C1C6A,#4A6CFF,#BFD8FF,#FFFFFF", help="a palette name (ember, blood, ...) or colours from dark to hot, separated by commas"), arg("--size", type=int, default=420), arg("--seed", type=int, default=1), arg("--out"))
def paint_cmd(a):
    from PIL import Image, ImageDraw
    from . import paint
    p = Project.find(Path(a.project or "."))
    lib = {f.stem: f for f in sorted(paint.LIBRARY.glob("*.glsl"))}
    about = lambda f: next((x[2:].strip() for x in f.read_text("utf-8").splitlines() if x.startswith("//") and not x[2:].strip().startswith("wraps:")), "")
    if not a.names:
        return Result("paint", data={"paintings": {n: about(f) for n, f in lib.items()}}, text=[f"  {n:14} {about(f)}" for n, f in lib.items()] + ["", "flame paint <name> ... draws them. Copy one from " + rel(paint.LIBRARY) + " to art/ in your project to change it."])
    pal, tiles = a.palette.split(","), []
    if not a.palette.startswith("#"):  # by name, as in a scene
        from . import kit
        if a.palette not in kit.PALETTES:
            raise FlameError(f"There is no palette '{a.palette}'.", "unknown-palette", fix="Use one of " + ", ".join(kit.PALETTES) + ", or colours from dark to hot such as \"#000000,#7A0010,#FF2038,#FFFFFF\".")
        pal = list(kit.PALETTES[a.palette].ramp)
    for n in a.names:
        n = n.removeprefix("flame:")
        f = lib.get(n) or (Path(n) if Path(n).is_file() else p.root / "art" / (n if n.endswith(".glsl") else n + ".glsl"))
        if not f.is_file():
            raise FlameError(f"There is no painting '{n}'.", "unknown-painting", fix="Library: " + ", ".join(lib))
        text = f.read_text("utf-8")
        moving = any(re.search(r"\bT\b", x.split("//")[0]) for x in text.splitlines())
        tiles += [(f"{f.stem}  T {t:.2f}", im) for t, im in zip([i / 7 for i in range(8)], paint.frames(text, pal, {}, a.seed, 8, a.size))] if moving else [(f.stem, paint.render(text, pal, {}, a.seed, a.size))]
    c = min(4, len(tiles))
    im = Image.new("RGB", (c * (a.size + 8) + 8, -(-len(tiles) // c) * (a.size + 28) + 8), (24, 26, 32))
    d = ImageDraw.Draw(im)
    for i, (n, q) in enumerate(tiles):
        x, y = 8 + i % c * (a.size + 8), 8 + i // c * (a.size + 28)
        g = Image.new("RGBA", q.size, (10, 10, 16, 255))
        g.alpha_composite(q)
        im.paste(g.convert("RGB"), (x, y))
        d.text((x + 2, y + a.size + 2), n, fill=(230, 233, 240), font_size=14)
    out = Path(a.out) if a.out else p.root / "build" / "paint" / ("-".join(Path(n).stem for n in a.names[:3]) + ".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return Result("paint", outputs=[rel(out)], text=[f"Look at {rel(out)}"])


@command("brief", "START HERE with somebody's exact words: what they ask for, which blocks already are that, and the way there", arg("words", nargs="+", help="their sentence, in quotes"))
def brief_cmd(a):
    from . import craft, game, library, modules
    ask = " ".join(a.words)
    q, have = craft.heard(ask), modules.guides()
    id = re.sub(r"[^a-z0-9]+", "-", " ".join([e["name"] for e in q["elements"]][:2] + ([t["word"] for t in q["things"]][:1] if not q["fight"] else ["fight"])).lower()).strip("-") or "my-move"
    text = [f'They said: "{ask}"', ""]
    try:
        theirs = game.known(project(a).root)
    except FlameError:
        theirs = None
    text += ([*game.told(theirs), ""] if theirs else ["FIRST look at THEIR game, so that this fits it: flame game <their place file or folder> (open in Studio: flame game --snippet), or look at a screenshot and say it: flame game --style realistic | lowpoly | voxel | anime.",
                                                      "Use their people, map and models. Make only what is missing. No game yet? Then go on, Flame has its own look.", ""])
    if q["fight"] and "flame-motion" in have:
        text += ["This is a FIGHT between people: Flame Motion choreographs and films it, Flame FX answers every blow, Flame Audio makes it sound.",
                 '  1. flame guide motion-fights            read it before anything else', f'  2. flame motion start {id} --ask "{ask}"', f"  3. flame motion make {id} --fx --draft  the whole fight, small and rough, in minutes; after a change only the changed shots are drawn", f"  4. flame motion look {id} --shot 3 --fx any shot, picture by picture. Make it theirs, draft, look, again", f"  5. flame motion make {id} --fx --sound  the finished film"]
        done = _fights(ask)
        if done:
            text.append("     Finished fights whose script you can read: " + "; ".join(f"flame guide {n} ({about})" for n, about in done))
        if q["elements"]:
            text.append("     Give each fighter their element and every blow of theirs is made of it: " + "; ".join(f'f.fighter("...", element="{e["name"]}") for "{e["word"]}"' for e in q["elements"][:2]))
        text.append('     Big moves inside the fight take one line: s.mark("charge" | "storm" | "tear" | "rift" | "finish", at, who=..., where=...). flame guide effects-in-a-fight')
    else:
        text += ["This is a MOVE or a scene: one Python file made of Flame's blocks."] + (["  They want a fight, but Flame Motion is not installed: stage it with s.act for the caster and s.victim for the other one."] if q["fight"] else [])
        text += ["  0. flame guide realistic                what makes it look real, one page. Read it before you change the scene"] if q.get("real") else ["  0. flame guide good                     what makes VFX great, one page; then look at the pieces of flame library that are named below"] if library.pieces() else []
        text += [f'  1. flame make {id} --ask "{ask}"      writes a first scene that already has every beat, in their element', f"  2. flame look {id}, then change it, then flame watch {id}; flame guide says how"]
    if q.get("real"):
        from . import realstart
        text += ["", *realstart.told(ask)]
    if q["elements"]:
        text += ["", "Elements in their words:"] + [f"  {e['word']:12} s.element(\"{e['name']}\")   {elements_about(e['name'])}" for e in q["elements"]]
    for name, how in q["styles"]:
        text += ["", f"\"{name}\" is a way of drawing they love. Take the craft: {how}." + ("" if name == "anime" else " Invent your own people, marks and moves; nothing of that series goes into the film or the game.")]
    if q["things"] and not q.get("real"):
        text += ["", "Things in their words, and the block that already is that thing:"] + [f"  {t['word']:12} {t['how']}" for t in q["things"]]
    near = [] if q.get("real") else library.near(ask)
    if near:
        text += ["", "Reference pieces close to this. Look at the strip, read how it works, take what you need:"] + [f"  flame library {n:18} {about}" for n, about in near]
    yes, no = craft.features(ask)
    show = lambda f: [f"  {f['name']}: {f['what']}", f"      {f['line']}"]
    if yes and not q.get("real"):
        text += ["", "USE THESE. Their words call for them, Flame has them built in, and a plain picture instead looks cheap:"] + [x for f in yes for x in show(f)]
    text += [] if q.get("real") else ["", "Flame also has (take what makes it better; flame kit lists every block): " + "; ".join(f"{f['name']} ({f['line'].split('(')[0].removeprefix('power.').removeprefix('s.')})" for f in no)]
    text += ["", "Before you show anything, go through every word of their sentence and point at the picture where it can be seen: large, clear, for most of the film."]
    if "flame-audio" in have:
        text.append("Then give it sound: flame guide audio.")
    return Result("brief", data=q | {"id": id, "library": [n for n, _ in near]}, text=text, next_action=f'flame motion start {id} --ask "{ask}"' if q["fight"] and "flame-motion" in have else f'flame make {id} --ask "{ask}"')


def _fights(ask: str) -> list[tuple[str, str]]:
    """The finished fights of Flame Motion, the ones that share a word with the sentence first."""
    from flame_motion import examples
    out = []
    for f in sorted(examples().glob("*/move.py")):
        text = f.read_text("utf-8")
        about = re.search(r"\bFight\([^\n]*about=\"([^\"]*)\"", text)
        if about:
            words = {w[:5] for w in re.findall(r"[a-z]{4,}", f"{f.parent.name} {text[:1500]}".lower())}
            out.append((-sum(w[:5] in words for w in set(re.findall(r"[a-z]{4,}", ask.lower()))), f.parent.name, about[1]))
    return [(n, a) for _, n, a in sorted(out)][:2]


def elements_about(name: str) -> str:
    from .elements import ELEMENTS
    return ELEMENTS[name]["about"]


@command("make", "run an effect's scene.py, then check the result; the first time it writes a first scene", EFFECT, arg("--ask", default="", help="what the person asked for, in their words: the first scene is made of it"))
def make_cmd(a):
    p = project(a)
    f = _scene(p, a.effect)
    if not f.exists():
        if p.effect_path(a.effect).exists():  # a fight, a clip or a finished piece: a first scene would write over it
            raise FlameError(f"'{a.effect}' is already finished without a scene of its own.", "exists", fix=f"Look at it with flame look {a.effect}, or choose another name for the new one: flame make <name> --ask \"what they want\".")
        f.parent.mkdir(parents=True, exist_ok=True)
        if a.dry_run:
            return Result("make", effect=a.effect, text=[f"Would write a starter {rel(f)}"])
        from . import craft, game
        text = craft.starter(a.effect, a.effect.replace("-", " ").title(), a.ask or a.effect.replace("-", " "))
        if game.known(p.root) and "world=\"moonlit-sea\"" not in text:  # it will play in their map, under their sky
            text = re.sub(r"^s\.sky\([^\n]*\n", "", re.sub(r'world="[\w-]+"', 'world="game"', text), flags=re.M)
            from . import theirs
            if theirs.load(p.root):
                text = re.sub(r"^s\.street\([^\n]*", "s.their_map()   # their own map round it", text, flags=re.M)
        f.write_text(text, "utf-8")
        return Result("make", effect=a.effect, outputs=[rel(f)], text=[f"Wrote a first scene: {rel(f)}", "It has every beat already. Run this again and look at it, then change it into the move they asked for. It is a first draft of 30 to 45 points out of 100: it is finished when a critic gives it 90 (flame critic, usually 3 or 4 rounds)."], next_action=f"flame make {a.effect}")
    os.utime(f)
    made = p.effect_path(a.effect)
    was = made.stat().st_mtime_ns if made.exists() else 0
    said = _run(p, a.effect)
    if not made.exists() or made.stat().st_mtime_ns == was:
        raise FlameError("scene.py ran, but it did not write the effect.", "scene-script", rel(f), f'End it with s.save(), and give the Scene the same name as its folder: Scene("{a.effect}", ...).')
    eff = p.load(a.effect)
    d = validate(eff, p)
    kinds: dict[str, int] = {}
    for l in eff.data["layers"]:
        kinds[l["kind"]] = kinds.get(l["kind"], 0) + 1
    r = Result("make", "failed" if any(x.severity == "error" for x in d) else "ok", a.effect, data={"layers": len(eff.data["layers"]), "kinds": kinds, "markers": eff.markers, "durationSeconds": eff.data["durationSeconds"]}, outputs=[rel(eff.path)], diagnostics=d)
    r.text = [f"{a.effect}: {len(eff.data['layers'])} layers, {eff.data['durationSeconds']:g} s", "  moments  " + "  ".join(f"{m} {t:g}" for m, t in sorted(eff.markers.items(), key=lambda q: q[1]))]
    from collections import Counter
    parts = Counter(re.sub(r"(-\d+)+$", "", l["id"]) for l in eff.data["layers"])
    r.data["blocks"] = dict(parts.most_common())
    r.text.append(f"  layers   {len(eff.data['layers'])} (over 400 is heavy for a phone, 4000 is the end); most: " + "  ".join(f"{n} {c}" for n, c in parts.most_common(6)))
    r.text[:0] = [f"  | {x}" for x in said[:60]]  # what the script printed
    if r.status == "ok":
        from . import craft
        rows = craft.check(eff.data, {x["id"] for x in eff.data["assets"] if "flipbook" in x["recipe"]}, eff.markers, f.read_text("utf-8"))
        r.data["craft"] = rows
        r.text += ["", f"  what strong effects have: {sum(q['has'] for q in rows)} of {len(rows)}. This only counts parts; whether it is good, your eyes decide."] + [f"  {'yes' if q['has'] else 'NO '}  {q['what']}" + ("" if q["has"] else f"\n         try: {q['try']}") for q in rows]
    from . import critic
    r.data["finished"], said = critic.verdict(p, a.effect)
    r.text += ["", said]
    r.next_action = f"flame look {a.effect} --times " + ",".join(f"{t:g}" for t in _plan_times(eff.markers, (eff.data.get("preview") or {}).get("out") or eff.data["durationSeconds"]))
    return r


def _plan_times(markers: dict, T: float) -> list[float]:
    ts = sorted({round(min(T - 0.05, max(0.0, t) + 0.12), 2) for t in markers.values()} | {round(T * 0.94, 2)})
    return ts if len(ts) <= 12 else [ts[round(i * (len(ts) - 1) / 11)] for i in range(12)]


@command("look", "draw finished stills of some moments", EFFECT, arg("--times", help="seconds or markers, for example 0.4,impact,impact+0.3"), arg("--size", default="640x360"), arg("--out"))
def look_cmd(a):
    from . import render
    p = project(a)
    _run(p, a.effect)
    eff, plan, art = _stage(p, a.effect, a.json)
    w, h = picture_size(a.size)
    ts = _times(a.times, plan) if a.times else _plan_times(eff.markers, (eff.data.get("preview") or {}).get("out") or plan["duration"])
    out = Path(a.out) if a.out else p.root / "build" / "look" / f"{a.effect}.jpg"
    out = out if out.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") else out / f"{a.effect}.jpg"  # they named a folder
    out.parent.mkdir(parents=True, exist_ok=True)
    render.sheet((eff.data, plan, art, True), ts, (w, h), title=a.effect).save(out, quality=90)
    return Result("look", effect=a.effect, data={"times": ts}, outputs=[rel(out)], text=[f"Look at {rel(out)}", "Ask of every picture: is it big enough, bright enough, and does it have depth? Then flame watch " + a.effect + " to see it move."], next_action=f"flame watch {a.effect}")


@command("watch", "draw the effect moving, as strips you can read, and say what is measurably weak", EFFECT, arg("--reference", help="a movie to hold it against"), arg("--match", help="moments that belong together, reference:ours, for example 2.1:1.8,4:3.6"),
         arg("--span", help="only this part: two times or markers"), arg("--every", type=float, default=0.1, help="seconds between the frames shown"), arg("--size", default="640x360"))
def watch_cmd(a):
    from . import eyes, render
    p = project(a)
    _run(p, a.effect)
    eff, plan, art = _stage(p, a.effect, a.json)
    w, h = picture_size(a.size)
    cfg = eff.data.get("preview", {})
    span = _times(a.span, plan) if a.span else [cfg.get("in", 0.0), cfg.get("out", plan["duration"])]
    if len(span) != 2 or span[0] >= span[1]:
        raise FlameError("--span needs a start and a later end.", "usage", "--span")
    out = p.root / "build" / "watch" / a.effect
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jpg"):
        old.unlink()
    render.movie((eff.data, plan, art, True), out / "draft.mp4", eyes.FPS, (w, h), span=span, say=None if a.json else print, memory=p.state / "tmp" / "film")
    f = eyes.decode(out / "draft.mp4", (w, h))
    m = eyes.measure(f, named={k: t - span[0] for k, t in eff.markers.items()})
    files = eyes.strips(f, out, "strip", every=a.every, t0=span[0], title=a.effect)
    ref = None
    real = bool(cfg.get("set", {}).get("real"))
    text = [f"This effect: {eyes.summary(m)}", "A realistic scene: look for what a camera would not see. Pieces that stand still in the air, flat pictures, light that does not reach the street, everything equally large" if real else "Strong moves: movement 9 to 18, glowing 5 to 25%, lit 30 to 80%, two or more colours, a quiet beat right before the main hit"]
    if a.reference:
        g = eyes.decode(Path(a.reference), (w, h))
        ref = eyes.measure(g)
        pairs = [tuple(float(x) for x in q.split(":")) for q in a.match.split(",")] if a.match else [(ref["main"], m["main"])] if ref["main"] and m["main"] else None
        files += eyes.pairs(f, g, out, match=pairs)
        text.append(f"Reference:   {eyes.summary(ref)}")
    ns = eyes.notes(m, ref, real) if not a.span else []
    text += ["Look at " + ", ".join(rel(x) for x in files), ""]
    text += [f"  {n['at'][0]:g}-{n['at'][1]:g} s  {n['what']}\n{'':12}{n['try']}" for n in ns] if ns else ([] if a.span else ["  Nothing is measurably off. That only means the basics are there; your eyes decide whether it is any good."])
    keep = {k: v for k, v in m.items() if k in ("seconds", "hits", "main", "mean", "hues")}
    return Result("watch", effect=a.effect, data={"measured": keep, "reference": {k: v for k, v in ref.items() if k in keep} if ref else None, "notes": ns}, outputs=[rel(x) for x in [*files, out / "draft.mp4"]], text=text, next_action=f"flame critic {a.effect}")


@command("study", "take a reference movie apart: every moment in order, its beats and its colours", arg("movie"), arg("--span", help="only this part, for example 2.0,3.5"), arg("--every", type=float, default=0.1))
def study_cmd(a):
    from . import eyes
    p = Project.find(Path(a.project or "."))
    src = Path(a.movie)
    span = [float(x) for x in a.span.split(",")] if a.span else None
    f = eyes.decode(src, (640, 360), span=span)
    m = eyes.measure(f)
    out = p.root / "build" / "study" / src.stem
    out.mkdir(parents=True, exist_ok=True)
    files = eyes.strips(f, out, "part" if a.span else "strip", every=a.every, t0=span[0] if span else 0.0, title=src.stem)
    quiet = [q for q in eyes._spans(m["smooth"] < 0.45 * max(1.0, m["mean"]["motion"]), m["fps"], 0.2)]
    text = [eyes.summary(m), "  quiet:  " + (", ".join(f"{x:g}-{y:g} s" for x, y in quiet[:8]) or "never"), "Look at " + ", ".join(rel(x) for x in files), "",
            "Write down, second by second: what is on screen, how big it is next to the people, what colour and how bright, what the camera does,",
            "what speeds up or stops, and what is left at the end. Build that list with the kit; never use the movie itself as a picture in the effect."]
    return Result("study", data={"measured": {k: v for k, v in m.items() if k in ("seconds", "hits", "main", "mean", "hues")}, "quiet": quiet}, outputs=[rel(x) for x in files], text=text)


@command("critic", "one round with a critic who never sees the code; 3 or 4 rounds are usual, it stops at 90 or when the score stands still, the best version is kept", EFFECT, arg("--reference", help="a movie that sets the bar"), arg("--answer", help="the filled-in answer.json"), arg("--goal", type=float, default=90.0, help="the score that counts as finished"), arg("--rounds", type=int, help="stop after so many; 6 by itself, only the person may ask for more, never above 10"), arg("--new", action="store_true", help="start over; old versions are kept"),
         arg("--restore", help="bring back a saved version, for example round-2"))
def critic_cmd(a):
    from . import critic
    p = project(a)
    if a.restore:
        critic.save(p, a.effect, "before-restore")
        return Result("critic", effect=a.effect, data={"restored": a.restore}, outputs=critic.restore(p, a.effect, a.restore), text=[f"Brought back {a.restore}. What was there is saved as before-restore."])
    moved = critic.fresh(p, a.effect) if a.new else None
    if not a.answer:
        _run(p, a.effect)
        eff, plan, art = _stage(p, a.effect, a.json)
        d = critic.packet(p, eff, plan, art, a.rounds, Path(a.reference) if a.reference else None, None if a.json else print)
        r = Result("critic", effect=a.effect, data=d | ({"movedAside": moved} if moved else {}), outputs=[rel(Path(d["packet"]))])
        r.text = [f"First look yourself at {rel(Path(d['changed']))}: the best round so far above, this one below. Did a repair lose something that was better before? Then put that back first.", ""] if d["changed"] else []
        r.text += [f"Round {d['round']}: {d['pictures']} pictures in {rel(Path(d['packet']))}. This version is saved.", "", "Start a fresh agent that has not seen this conversation or the code, a new one every round, and tell it only:",
                  f'  "Open {Path(d["packet"]).resolve() / "BRIEF.md"} and do what it says. Look at every picture in that folder and open nothing outside it. Write your answer into answer.json there."', "",
                   "No way to start an agent? Then be the critic yourself: open every picture, forget what you meant, compare it with the bar pictures, write \"reviewer\": \"author\", and say so when you hand over."]
        r.next_action = f"flame critic {a.effect} --answer {rel(Path(d['packet']) / 'answer.json')}"
        return r
    s = critic.record(p, Path(a.answer))
    row, top = s["rounds"][-1], critic.best(s)
    r = Result("critic", effect=s["effect"], data={"rounds": s["rounds"], "best": top["n"]})
    r.text = [f"Round {row['n']}: {row['score']:g} of 100, scored by {'the author' if row['reviewer'] == 'author' else 'a person' if row['reviewer'] == 'person' else 'an independent critic'}", "  " + "  ".join(f"{k} {v if v is None else format(v, 'g')}/{critic.POINTS[k]}" for k, v in row["scores"].items())]
    worst = sorted(row["fixes"], key=lambda f: -f.get("severity", 2))
    r.text += [f"  keep: {x}" for x in row["keep"]] + [f"  {'!' * f.get('severity', 2):<3} {f['at']}: {f['see']}\n      -> {f['change']}" for f in worst]
    done, e = critic.scored(s), s["effect"]
    r.text.append("All rounds: " + ", ".join(f"{x['n']}: {x['score']:g}" for x in done))
    r.data |= {"score": row["score"], "goal": a.goal, "finished": critic.finished(row, a.goal)}
    if r.data["finished"]:
        r.text.append(f"That is the goal of {a.goal:g}, and nothing ruins a moment any more. Hand it over with the score, how many rounds it took, who scored it and what the critic still found.")
        r.next_action = f"flame render {e}"
        return r
    if not (why := critic.over(s)):
        if row["n"] != top["n"]:
            r.text.append(f"Round {top['n']} is still the best with {top['score']:g}. flame critic {e} --restore round-{top['n']} brings it back if this direction was wrong.")
        r.text.append(f"NOT FINISHED: {row['score']:g} of 100, the goal is {a.goal:g}" + (" with nothing marked !!!" if row["score"] >= a.goal else "") + f". Fix every !!! and as many !! as you can in scene.py, look at those moments yourself (flame look), then run flame critic {e} again and ask a new critic. All repairs in one go, not one round for each. Go on by yourself, nobody has to tell you.")
        if len(done) > 1 and row["score"] < max(x["score"] for x in done[:-1]) + critic.STEP:
            r.text.append("This round did not move the score. One more like it and Flame stops, so do not polish: take the weakest part out and do that moment another way: another block from flame kit, another shape, another place for the camera, fewer things at once. flame library shows how the finished pieces do it.")
        r.next_action = f"flame critic {e}"
        return r
    pins = _pinned(p, s["effect"])
    r.text.append(f"STOP HERE: {why}, and the goal of {a.goal:g} was not reached. Make no more rounds and do not start over. Hand over the best one, and tell the person its score, what still holds it down and what you would do about it. They decide whether more is worth it.")
    if pins:
        r.text.append(f"You pinned {pins}, and no score outranks that, so nothing was changed.")
    elif top["n"] == row["n"] and critic.same(p, s["effect"], row["saved"]):
        r.text.append("The last version is the best one, and it is what you have now.")
    else:
        critic.save(p, s["effect"], "after-last-round")
        critic.restore(p, s["effect"], top["saved"])
        r.text.append(f"Round {top['n']} scored best, so it was brought back. Every version is kept in {rel(critic._home(p, s['effect']))}.")
        r.data["restored"] = top["n"]
    r.next_action = f"flame render {s['effect']}"
    return r


def _pinned(p: Project, eid: str) -> str:
    from . import revisions
    return ", ".join(sorted(set(map(str, revisions.index(p, eid)["pins"].values()))))
