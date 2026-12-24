"""Commands for making and judging effects from pictures: kit, paint, make, look, watch, study, critic."""
from __future__ import annotations

import inspect
import os
import re
import subprocess
import sys
from pathlib import Path

from .cli import EFFECT, _times, arg, command, project, rel
from . import resource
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
    if not f.exists() or (made.exists() and f.stat().st_mtime < made.stat().st_mtime):  # nothing new in it since the last run
        return []
    r = subprocess.run([sys.executable, str(f)], cwd=p.root, capture_output=True, text=True, errors="replace", env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if r.returncode:
        lines = [x for x in r.stderr.strip().splitlines() if x.strip()]
        where = next((x.strip() for x in reversed(lines) if str(f.name) in x), "")
        raise FlameError(f"scene.py stopped: {lines[-1] if lines else 'no message'}", "scene-script", rel(f), where or "Run it directly to see the whole message.")
    return r.stdout.strip().splitlines()


@command("guide", "how to make a move, for an agent that has only this command", arg("chapter", nargs="?", choices=["directing", "moves", "painting", "roblox"]))
def guide_cmd(a):
    root = resource(".claude", "skills", "flame")
    body = (root / "references" / f"{a.chapter}.md" if a.chapter else root / "SKILL.md").read_text("utf-8")
    if body.startswith("---"):
        body = body.split("---", 2)[2].lstrip()
    end = f"\nChapters: flame guide directing | moves | painting | roblox\nFinished scenes to read: {resource('examples', 'showcase', 'effects')}{os.sep}<name>{os.sep}scene.py\nMore: {resource('docs', 'authoring.md')}"
    return Result("guide", data={"chapter": a.chapter or "start", "text": body}, text=[body + end])


TOOLS = ("pose", "mix", "Palette", "Model")


@command("kit", "list the building blocks a scene script can use, or explain some", arg("names", nargs="*", help="block names, for example crater splash"))
def kit_cmd(a):
    from . import kit
    from .sculpt import Model
    rows = {n: f for n, f in vars(kit.Scene).items() if not n.startswith("_") and n != "palette" and callable(getattr(f, "__func__", f)) and not isinstance(f, property)}
    if a.names and all(n in TOOLS for n in a.names):
        text = []
        for n in a.names:
            if n == "Model":
                text += ["from flame.sculpt import Model", "    " + inspect.cleandoc(Model.__doc__ or "").replace("\n", "\n    "), ""]
                for k, f in vars(Model).items():
                    if not k.startswith("_") and callable(f):
                        text += ["m." + k + str(inspect.signature(f)).replace("(self, ", "(").replace("(self)", "()"), "    " + inspect.cleandoc(f.__doc__ or "").replace("\n", "\n    ")]
            elif n == "Palette":
                text += ['s.palette("ember")  ->  a Palette, also s.pal for the scene\'s own', "    " + inspect.cleandoc(kit.Palette.__doc__ or "").replace("\n", "\n    "), "    fields: " + ", ".join(kit.Palette.__dataclass_fields__)]
                text += [f"    {k:10} " + "  ".join(f"{x}={getattr(q, x)}" for x in ("dark", "main", "hot", "core", "accent")) for k, q in kit.PALETTES.items()]
            else:
                f = getattr(kit, n)
                text += [f"from flame.kit import {n}", n + str(inspect.signature(f)).split(" -> ")[0], "    " + inspect.cleandoc(f.__doc__ or "").replace("\n", "\n    "), ""]
        return Result("kit", data={"names": a.names}, text=text)
    if bad := [n for n in a.names if n not in rows]:
        raise FlameError(f"There is no block '{bad[0]}'.", "unknown-block", fix="Blocks: " + ", ".join(rows) + ". Also: " + ", ".join(TOOLS))
    sig = lambda n, f: "s." + n + str(inspect.signature(getattr(f, "__func__", f))).replace("(self, ", "(").replace("(self)", "()").replace("'", '"').split(" -> ")[0]
    doc = lambda f: inspect.cleandoc(getattr(f, "__func__", f).__doc__ or "").strip()
    data = {n: {"call": sig(n, f), "about": doc(f)} for n, f in rows.items() if not a.names or n in a.names}
    text = [x for n, q in data.items() for x in ([q["call"], "    " + q["about"].replace("\n", "\n    "), ""] if a.names else [f"  {n:14} {q['about'].splitlines()[0] if q['about'] else ''}"])]
    if not a.names:
        text += ["", "Palettes: " + ", ".join(kit.PALETTES), "Worlds:   " + ", ".join(kit.WORLDS), "Poses:    " + ", ".join(kit.POSES), "", "flame kit <name> ... shows how to call a block. Also: flame kit " + " ".join(TOOLS)]
    return Result("kit", data={"blocks": data, "palettes": list(kit.PALETTES), "worlds": list(kit.WORLDS), "poses": list(kit.POSES)}, text=text)


@command("paint", "list the paintings that come with Flame, or look at one (yours too) before you use it", arg("names", nargs="*", help="library names, or paths to your own .glsl"), arg("--palette", default="#000000,#1C1C6A,#4A6CFF,#BFD8FF,#FFFFFF", help="dark to hot, separated by commas"), arg("--size", type=int, default=420), arg("--seed", type=int, default=1), arg("--out"))
def paint_cmd(a):
    from PIL import Image, ImageDraw
    from . import paint
    p = Project.find(Path(a.project or "."))
    lib = {f.stem: f for f in sorted(paint.LIBRARY.glob("*.glsl"))}
    about = lambda f: next((x[2:].strip() for x in f.read_text("utf-8").splitlines() if x.startswith("//")), "")
    if not a.names:
        return Result("paint", data={"paintings": {n: about(f) for n, f in lib.items()}}, text=[f"  {n:14} {about(f)}" for n, f in lib.items()] + ["", "flame paint <name> ... draws them. Copy one from " + rel(paint.LIBRARY) + " to art/ in your project to change it."])
    pal, tiles = a.palette.split(","), []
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


@command("make", "run an effect's scene.py, then check the result", EFFECT)
def make_cmd(a):
    p = project(a)
    f = _scene(p, a.effect)
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        if a.dry_run:
            return Result("make", effect=a.effect, text=[f"Would write a starter {rel(f)}"])
        f.write_text(STARTER.replace("ID", a.effect).replace("TITLE", a.effect.replace("-", " ").title()), "utf-8")
        return Result("make", effect=a.effect, outputs=[rel(f)], text=[f"Wrote a starter scene: {rel(f)}", "Change it into your move, then run this again."], next_action=f"flame make {a.effect}")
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
    r.text.append(f"  layers   {len(eff.data['layers'])} of 400; most: " + "  ".join(f"{n} {c}" for n, c in parts.most_common(6)))
    r.text[:0] = [f"  | {x}" for x in said[:60]]  # what the script printed
    r.next_action = f"flame look {a.effect} --times " + ",".join(f"{t:g}" for t in _plan_times(eff.markers, eff.data["durationSeconds"]))
    return r


def _plan_times(markers: dict, T: float) -> list[float]:
    ts = sorted({round(min(T - 0.05, t + 0.12), 2) for t in markers.values()} | {round(T * 0.94, 2)})
    return ts if len(ts) <= 12 else [ts[round(i * (len(ts) - 1) / 11)] for i in range(12)]


@command("look", "draw finished stills of some moments", EFFECT, arg("--times", help="seconds or markers, for example 0.4,impact,impact+0.3"), arg("--size", default="640x360"), arg("--out"))
def look_cmd(a):
    from . import render
    p = project(a)
    _run(p, a.effect)
    eff, plan, art = _stage(p, a.effect, a.json)
    w, h = (int(x) for x in a.size.lower().split("x"))
    ts = _times(a.times, plan) if a.times else _plan_times(eff.markers, plan["duration"])
    out = Path(a.out) if a.out else p.root / "build" / "look" / f"{a.effect}.jpg"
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
    w, h = (int(x) for x in a.size.lower().split("x"))
    span = _times(a.span, plan) if a.span else [0.0, plan["duration"]]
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
    text = [f"This effect: {eyes.summary(m)}", "Strong moves: movement 9 to 18, glowing 5 to 25%, lit 30 to 80%, two or more colours, a quiet beat right before the main hit"]
    if a.reference:
        g = eyes.decode(Path(a.reference), (w, h))
        ref = eyes.measure(g)
        pairs = [tuple(float(x) for x in q.split(":")) for q in a.match.split(",")] if a.match else [(ref["main"], m["main"])] if ref["main"] and m["main"] else None
        files += eyes.pairs(f, g, out, match=pairs)
        text.append(f"Reference:   {eyes.summary(ref)}")
    ns = eyes.notes(m, ref) if not a.span else []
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


@command("critic", "one round with a critic who never sees the code; the best version wins", EFFECT, arg("--reference", help="a movie that sets the bar"), arg("--answer", help="the filled-in answer.json"), arg("--rounds", type=int, default=3), arg("--new", action="store_true", help="start over; old versions are kept"),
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
        r.text = [f"Round {d['round']} of {d['rounds']}: {d['pictures']} pictures in {rel(Path(d['packet']))}. This version is saved.", "", "Start a fresh agent that has not seen this conversation or the code, and tell it only:",
                  f'  "Open {Path(d["packet"]).resolve() / "BRIEF.md"} and do what it says. Look at every picture in that folder and open nothing outside it. Write your answer into answer.json there."']
        r.next_action = f"flame critic {a.effect} --answer {rel(Path(d['packet']) / 'answer.json')}"
        return r
    s = critic.record(p, Path(a.answer))
    row, top = s["rounds"][-1], critic.best(s)
    r = Result("critic", effect=s["effect"], data={"rounds": s["rounds"], "best": top["n"]})
    r.text = [f"Round {row['n']}: {row['score']:g} of 100, scored by {'the author' if row['reviewer'] == 'author' else 'a person' if row['reviewer'] == 'person' else 'an independent critic'}", "  " + "  ".join(f"{k} {v if v is None else format(v, 'g')}/{critic.POINTS[k]}" for k, v in row["scores"].items())]
    r.text += [f"  keep: {x}" for x in row["keep"]] + [f"  {f['at']}: {f['see']}\n      -> {f['change']}" for f in row["fixes"]]
    if row["n"] < s["limit"]:
        if row["n"] != top["n"]:
            r.text.append(f"Round {top['n']} is still the best with {top['score']:g}. flame critic {s['effect']} --restore round-{top['n']} brings it back if this direction was wrong.")
        r.text.append(f"Fix these in scene.py, look at the result yourself, then run flame critic {s['effect']} again ({s['limit'] - row['n']} round(s) left).")
        r.next_action = f"flame critic {s['effect']}"
        return r
    pins = _pinned(p, s["effect"])
    r.text.append("All rounds: " + ", ".join(f"{x['n']}: {x['score']:g}" for x in s["rounds"] if x["score"] is not None))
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


STARTER = '''"""TITLE. Run `flame make ID`, then `flame look ID` and `flame watch ID`."""
from flame.kit import Scene

s = Scene("ID", "TITLE", 5.0, palette="violet", world="night-arena", caster=(-8, 0, 0),
          prompt="Write here what the person asked for, in their words.")

# 1. The beats. A move is a small story: gather, grow, a quiet breath, the hit, what it leaves.
gather, grow, quiet, hit = s.mark("gather", 0.3), s.mark("grow", 1.0), s.mark("quiet", 2.0), s.mark("hit", 2.35)
X, Y, Z = C = (6, 8, -22)
HAND = s.hand("right")

# 2. The caster acts it out: (time, pose, how that pose is reached).
s.act([(0, "ready"), (gather, "call", "back-out"), (grow, "both-up", "ease-in-out"), (quiet, "gather", "ease-in-out"), (hit, "slam", "expo-out"), (hit + 1.2, "brace", "ease-in-out")])
v = s.victim("target", (X, 7, Z))

# 3. Gather and grow: every beat bigger and faster than the last.
s.star(gather, HAND, 10); s.pull(gather, quiet - gather, C, 30, 90)
s.seal(grow, quiet - grow + 0.3, C, 26, upright=True)
s.whirl(grow, quiet - grow, C, 22)
s.bolts(grow + 0.3, quiet - grow, C, 18)

# 4. One quiet breath, then everything at once.
s.dim(quiet, hit - quiet, 0.7, 0.12, 0.02)
s.star(quiet + 0.1, C, 12, hit - quiet - 0.1)
s.impact_frame(hit)
s.blast(hit + 0.05, (X, 0, Z), 44)
s.debris_storm(hit + 0.05, (X, 0, Z), 50, lens=(-8, 6, 24))

# 5. What is left.
s.crater_pit(hit + 0.05, (X, 0, Z), 36)
s.embers(hit + 0.3, 2.2, (X, 0, Z), 120, (50, 2, 30))
s.mist(hit + 0.4, 2.2, (X, 5, Z - 8), 34)

# 6. The camera is part of the move.
s.shot(0, (-14, 3, 10), (0, 7, Z), 55)
s.shot(grow, (-17, 4, 14), (2, 9, Z), 60, 3, "ease-in-out")
s.shot(quiet, (-12, 4, 9), (3, 9, Z), 50, -4, "ease-in-out")
s.cut(hit + 0.02, (-15, 4, 18), (3, 9, Z), 62)
s.shot(5.0, (-18, 16, 20), (4, 3, Z), 58, 0, "ease-in-out")
s.preview["give_back"] = False
s.save()
'''
