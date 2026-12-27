"""The `flame` command and what every Flame module shares: finding the project, the tools, the guides. Each module adds its own commands.
Results go to stdout, progress to stderr, and no unfinished job is ever reported as done."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from . import SCHEMA_VERSION, __version__, core, modules, tools
from .core import Diagnostic, FlameError, Result

COMMANDS: dict[str, tuple] = {}


def arg(*names, **kw):
    return names, kw


def command(name, help, *args):
    def deco(fn):
        COMMANDS[name] = (fn, help, args)
        return fn
    return deco


def rel(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def root(a) -> Path:
    return core.find_root(Path(a.project or "."))


# --- project --------------------------------------------------------------------------------------------------
@command("doctor", "check which tools work here, by using them", arg("--refresh", action="store_true", help="run every probe again"))
def doctor(a):
    try:
        state = root(a) / ".flame"
    except FlameError:
        import tempfile
        state = Path(tempfile.gettempdir()) / "flame-doctor"
    fx = modules.has("flame.kit")
    found = tools.probe(state, a.refresh, None if fx else ("ffmpeg", "lune", "rojo"))
    found["studio"] = {"state": "not reachable from the CLI", "fix": "Connect Roblox Studio's MCP server to your agent, then run flame preview <id> --studio and hand it the plan."}
    r = Result("doctor", data={"flame": __version__, "schema": SCHEMA_VERSION, "python": sys.version.split()[0], "platform": sys.platform, "backends": found, "offlineCore": "ok"})
    r.text = [f"Flame {__version__}   Python {sys.version.split()[0]}   core offline path: ok"]
    for n, x in found.items():
        extra = x.get("limitation") or x.get("reason") or x.get("fix") if x["state"] != "exercised" or "limitation" in x else ""
        r.text.append(f"  {n:13} {x['state']:10} {x.get('version', '')}" + (f"\n{'':16}{extra}" if extra else ""))
    return r


@command("setup", "get the programs Flame works with: Blender (3D water, smoke) is downloaded when it is missing", arg("--check", action="store_true", help="only say what is here"))
def setup(a):
    from . import fetch
    rows, ok = {}, True
    fx = modules.has("flame.kit")
    for name, use in ((("blender", "3D water, smoke, broken stone"),) if fx else ()) + (("ffmpeg", "films and sound files"),):
        if not a.check and not a.dry_run:
            try:
                tools.need(name)
            except FlameError as e:
                rows[name] = {"state": "missing", "for": use, "why": str(e), "fix": e.diagnostics[0].fix}
                ok = False
                continue
        p = tools.find(name)
        v = tools.version(name) if p else None
        good = bool(v) and not tools.too_old(name)
        ok &= good
        rows[name] = {"state": "ready" if good else "too old" if v else "does not start" if p else "missing", "for": use, **({"version": v} if v else {}), **({"path": str(p)} if p else {}), **({} if good else {"fix": tools.SPEC[name][3]})}
    try:
        if fx:
            from . import paint
            paint.render("float ink(vec2 uv, vec2 p){ return 1.; }", ["#000000", "#FFFFFF"], {}, 1, 16)
            rows["renderer"] = {"state": "ready", "for": "pictures, films and painted art"}
    except Exception as e:  # a missing graphics driver shows up as many different errors
        ok, rows["renderer"] = False, {"state": "does not start", "for": "pictures, films and painted art", "why": str(e)[:200], "fix": "Update the graphics driver. On a computer without a screen: apt install libegl1 libgl1-mesa-dri"}
    r = Result("setup", status="ok" if ok else "partial", data={"tools": rows, "folder": str(fetch.folder())})
    r.text = [f"  {n:9} {x['state']:15} {x.get('version', '')}  ({x['for']})" + "".join(f"\n{'':12}{x[k]}" for k in ("why", "fix") if x.get(k)) for n, x in rows.items()]
    return r


def _agents(at: Path, have: dict) -> list[str]:
    """AGENTS.md, which coding agents other than Claude look for. One that is already there belongs to the person and stays as it is."""
    f = at / "AGENTS.md"
    if f.exists() or not have:
        return []
    does = {n: re.search(r"^description: (.+?)\.(?: |$)", (src / "SKILL.md").read_text("utf-8"), re.M) for n, src in have.items()}
    core.write_text(f, "\n".join(["# This folder is made with Flame", "", "Flame is a command-line tool, `flame`, for Roblox games. You have probably never seen it. Before you make anything here, read its guide: `flame guide`, or the files below.", "",
                                  *(f"- `.claude/skills/{n}/SKILL.md`: {m[1] if m else n}." for n, m in does.items()), "",
                                  "The game around this folder is the person's own. Look at it first. Use its characters, places, materials and style, make only what is missing, and match how the rest looks and sounds.", ""]))
    return [rel(f)]


@command("init", "make a Flame project folder (use --project for the location)")
def init(a):
    at = Path(a.project or ".")
    have = modules.guides()
    folders = [*(("effects", "presets", "art") if "flame" in have else ()), *(("moves",) if "flame-motion" in have else ()), *(("sounds",) if "flame-audio" in have else ())]
    if a.dry_run:
        return Result("init", data={"dryRun": True}, text=[f"Would create {at}/flame.json" + (f" with {'/, '.join(folders)}/." if folders else ".")])
    new = core.make_root(at, folders)
    outs, put = [rel(at)], []
    outs += _agents(at, have)
    for name, src in have.items():  # the guides travel with the project, so any agent that opens it knows how to work
        to = at / ".claude" / "skills" / name
        if not to.exists():
            shutil.copytree(src, to)
            outs.append(rel(to))
        put.append(rel(to))
    return Result("init", outputs=outs, text=[f"{'Created' if new else 'Already a Flame project:'} {at.resolve()}", f"The guide is in {' and '.join(put)}; flame guide prints it."], next_action="flame make my-move" if "flame" in have else "flame motion start my-move" if "flame-motion" in have else "flame audio start my-sound")


@command("game", "look at THEIR game first: its style, colours, light, people and models, so that what you make fits it", arg("path", nargs="?", help="a place file (.rbxl, .rbxlx), a model file, or their game folder"),
         arg("--style", choices=["realistic", "lowpoly", "voxel", "anime", "studs"], help="say what it looks like; counts more than the guess"), arg("--snippet", action="store_true", help="print the script that reads an open Studio place"),
         arg("--facts", help="a file with the line that script printed"), arg("--forget", action="store_true", help="go back to Flame's own style"))
def game_cmd(a):
    from . import game, theirs
    if a.snippet:
        return Result("game", data={"script": game.SNIPPET}, text=["Run this in their open place (Studio's command bar, or your Studio tool). It only reads. Save the line that starts with FLAME-GAME into a file, then: flame game --facts that-file", "", game.SNIPPET])
    p = core.find_root(Path(a.project or "."))
    if a.forget:
        game.keep(p, None)
        theirs.keep(p, None)
        return Result("game", text=["Forgotten. Scenes are drawn in Flame's own style again."])
    old = game.known(p)
    if a.path or a.facts:
        raw = game.heard(Path(a.facts).expanduser().read_text("utf-8")) if a.facts else game.read(a.path)
        g = game.judge(raw, game.CALLED.get(a.style, a.style))
        g["from"] = Path(a.facts or a.path).name
        rows = raw.get("pieces") or []
        if rows:
            g["map"] = len(rows)
        if not a.dry_run:
            theirs.keep(p, rows)
    elif a.style:
        g = {**(old or {}), "style": game.CALLED.get(a.style, a.style), "guessed": False}
        g.pop("why", None)
    elif old:
        g = old
    else:
        raise FlameError("Nothing is known about their game yet.", "no-game", fix="flame game <place file or game folder>; for an open place flame game --snippet; or look at a screenshot and say it: flame game --style " + " | ".join(game.STYLES))
    if g is not old and not a.dry_run:
        game.keep(p, g)
    return Result("game", data=g, text=[*game.told(g), "", "Every scene is drawn in this style from now on, and world=\"game\" is a preview stage that looks like their map. Use what they have; model only what is missing, and give it their colours and materials."],
                  next_action='flame brief "their exact words"')


@command("guide", "how to work with Flame, for an agent that has only this command", arg("chapter", nargs="?", help="a chapter; the first page names them"))
def guide_cmd(a):
    pages, first = {}, {}
    for name, src in modules.guides().items():
        first[name] = src / "SKILL.md"
        for f in sorted((src / "references").glob("*.md")):
            pages[f.stem if name == "flame" else f"{name.removeprefix('flame-')}-{f.stem}"] = f
    pages |= {name.removeprefix("flame-"): f for name, f in first.items() if name != "flame"}
    if "flame-motion" in first:
        import flame_motion
        moves = {f.parent.name: f for f in sorted(flame_motion.examples().glob("*/move.py"))}
        if a.chapter in moves:
            text = moves[a.chapter].read_text("utf-8")
            return Result("guide", data={"chapter": a.chapter, "text": text}, text=[f"# {moves[a.chapter]}", text])
    if "flame" in first and a.chapter and a.chapter not in pages:
        from . import library
        have = library.pieces()
        if f := library.script(a.chapter) if a.chapter in have else None:
            text = f.read_text("utf-8")
            return Result("guide", data={"chapter": a.chapter, "text": text}, text=[f"# {f}", text], next_action=f"flame library {a.chapter}")
    lead = next((n for n in ("flame", "flame-motion", "flame-audio") if n in first), None)
    start = first.get(lead)
    of = "flame" if not a.chapter else next((n for n in first if n != "flame" and a.chapter.split("-")[0] == n.removeprefix("flame-")), "flame")  # whose page this is
    if of == "flame" and "flame" not in first:
        of = lead
    if start is None or a.chapter and a.chapter not in pages:
        raise FlameError(f"There is no chapter '{a.chapter}'." if start else "No Flame module is installed, so there is nothing to explain yet.", "unknown-chapter", fix="Chapters: " + ", ".join(pages) if pages else "Install Flame FX, Flame Motion or Flame Audio.")
    body = (pages[a.chapter] if a.chapter else start).read_text("utf-8")
    if body.startswith("---"):
        body = body.split("---", 2)[2].lstrip()
    end = "\nChapters: flame guide " + " | ".join(k for k in pages if start != pages[k])
    if not a.chapter:
        more = {"flame-motion": "Bodies in it can be animated properly: flame guide motion", "flame-audio": "This move can have sound too: flame guide audio"}
        end = "".join(f"\n{t}" for n, t in more.items() if n in first and n != lead) + end
    if of == "flame":
        from . import resource
        end += f"\nFinished scenes to read: {resource('examples', 'showcase', 'effects')}{os.sep}<name>{os.sep}scene.py\nMore: {resource('docs', 'authoring.md')}"
    if of == "flame-motion":
        end += "\nFinished moves to read: flame guide " + " | ".join(moves)
    if of == "flame-audio":
        import flame_audio
        end += f"\nFinished sounds to read: {flame_audio.examples()}{os.sep}<name>{os.sep}sound.py"
    return Result("guide", data={"chapter": a.chapter or "start", "text": body}, text=[body + end])


@command("storage", "show what the cache uses and optionally clear unused results", arg("--clean", action="store_true"))
def storage(a):
    state = root(a) / ".flame"
    e = []
    if modules.has("flame.kit") or modules.has("flame_motion"):
        from .cache import Cache
        e = Cache(state / "cache").entries()
    if (state / "cache" / "audio").is_dir():
        e = [x for x in e if x["stage"] != "audio"] + [{"stage": "audio", "item": "layers of sounds", "bytes": sum(f.stat().st_size for f in (state / "cache" / "audio").rglob("*") if f.is_file())}]
    total = sum(x["bytes"] for x in e)
    r = Result("storage", data={"entries": e, "bytes": total, "dryRun": not a.clean or a.dry_run})
    r.text = [f"{len(e)} cached results, {total / 2**20:.1f} MiB"] + [f"  {x['bytes'] / 2**20:7.2f} MiB  {x['stage']:13} {x['item']}" for x in e[:20]]
    if a.clean and not a.dry_run:
        for d in ("cache", "tmp", "jobs"):
            shutil.rmtree(state / d, ignore_errors=True)
        r.text.append("Cleared. Effects, revisions, notes, baked/, art/ and sounds were not touched.")
    elif a.clean:
        r.text.append("Would clear all of these. Effects, revisions, notes, baked/, art/ and sounds stay.")
    return r


# --- entry ----------------------------------------------------------------------------------------------------------
@command("modules", "list the Flame modules installed here")
def modules_cmd(a):
    rows = modules.load()
    return Result("modules", data={"modules": rows}, text=[f"{m['name']} {m.get('version', '')}: {m['about']}" + (f"  (broken: {m['problem']})" if m.get("problem") else "") if m["installed"] else f"{m['name']}: not installed ({m['about']})" for m in rows])


def parser() -> argparse.ArgumentParser:
    modules.load()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", help="project folder (default: search upward from here)")
    common.add_argument("--json", action="store_true", help="machine-readable result on stdout")
    common.add_argument("--dry-run", action="store_true", help="show what would change")
    p = argparse.ArgumentParser(prog="flame", description="Direct, build, review and ship original effects, animation and sound for Roblox.")
    p.add_argument("--version", action="version", version=f"flame {__version__}")
    sub = p.add_subparsers(dest="command", required=True, metavar="command")
    groups: dict = {}
    for name, (fn, help, args) in COMMANDS.items():
        where = sub
        if " " in name:
            g, name2 = name.split(" ")
            if g not in groups:
                groups[g] = sub.add_parser(g, help=f"{g} commands").add_subparsers(dest="sub", required=True, metavar="action")
            where, name = groups[g], name2
        s = where.add_parser(name, help=help, description=help[0].upper() + help[1:] + ".", parents=[common])
        for names, kw in args:
            s.add_argument(*names, **kw)
        s.set_defaults(fn=fn)
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        return run(argv)
    except BrokenPipeError:  # `flame kit | head`: whoever was reading has seen enough
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


def run(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for word, name in (("audio", "Flame Audio"), ("motion", "Flame Motion")):
        if argv[:1] == [word] and not modules.has(f"flame_{word}"):
            print(f"{name} is not installed here. It is a module of its own; the rest of Flame works without it.", file=sys.stderr)
            return 2
    a = parser().parse_args(argv)
    t = time.time()
    try:
        r = a.fn(a)
    except FlameError as e:
        r = Result(a.command, e.status, getattr(a, "effect", None), diagnostics=e.diagnostics, text=[str(e)])
    except KeyboardInterrupt:
        r = Result(a.command, "failed", getattr(a, "effect", None), diagnostics=[Diagnostic("error", "cancelled", "Stopped. Finished stages are kept; run the same command to resume.")])
    except OSError as e:
        r = Result(a.command, "failed", getattr(a, "effect", None), diagnostics=[Diagnostic("error", "disk", f"{e.strerror or e}", str(e.filename or ""), "Free some space or check permissions, then run it again. The last good build is untouched.")])
    except Exception as e:  # a bug in Flame; say so plainly instead of printing a wall of text
        if os.environ.get("FLAME_DEBUG"):
            raise
        r = Result(a.command, "failed", getattr(a, "effect", None), diagnostics=[Diagnostic("error", "internal", f"Something in Flame itself went wrong: {type(e).__name__}: {str(e)[:300]}", fix="Your files are as they were. Set FLAME_DEBUG=1 and run it again for the full trace.")])
    r.elapsed = time.time() - t
    if a.json:
        print(json.dumps(r.envelope(), ensure_ascii=False, indent=2))
    else:
        for line in r.text:
            print(line)
        for d in r.diagnostics:
            print(d, file=sys.stderr if d.severity == "error" else sys.stdout)
        if r.status != "ok":
            print(f"status: {r.status}")
        if r.next_action:
            print(f"next: {r.next_action}")
    return 0 if r.ok else 3 if r.status in ("needs_studio", "needs_approval") else 2 if r.status == "unsupported" else 1
