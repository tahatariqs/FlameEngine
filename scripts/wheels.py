"""Builds what a buyer installs: the base and one package per module, each usable without the others.

    python scripts/wheels.py [--out dist]

flame-engine is the command, the project file, the tool finder and the shared timeline: effect files, curves, the clock, bodies on it,
and the Luau that plays them. flame-fx, flame-motion and flame-audio each need only that. All of it comes out of this one source tree;
nothing is copied by hand and no file is in two packages."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ("__init__.py", "__main__.py", "cli.py", "core.py", "fetch.py", "modules.py", "tools.py",
        # the shared timeline: what an effect file is, how it compiles, plays, is versioned and reaches a game
        "avatar.py", "build.py", "cache.py", "choreo.py", "classic.py", "cli_timeline.py", "compile.py", "curves.py", "delivery.py", "flesh.py", "game.py", "luau.py", "motion.py", "outfits.py", "people.py", "project.py", "raster.py", "revisions.py", "rigs.py", "rng.py", "schema.py", "studio.py", "theirs.py", "timeline.py", "volume.py", "worn.py", "xform.py")
RUNTIME = "runtime/roblox/Flame"
RIGS = ("workers/blender/rig.py", "workers/blender/worn.py")  # read somebody's own rig and clothes for the pictures; the base's, because every module draws bodies
DRAWN = "VFX"  # the one folder of the runtime that belongs to Flame FX; clock, bindings, bodies and cameras are the base's
SLOW = {"shader-paint", "liquid-sim"}  # finished art that is quick to make again, or that only one scene uses, stays out of the installer
VERSION = re.search(r'__version__ = "(.+?)"', (ROOT / "src/flame/__init__.py").read_text())[1]
VERSION_MOTION = re.search(r'__version__ = "(.+?)"', (ROOT / "src/flame_motion/__init__.py").read_text())[1]
VERSION_AUDIO = re.search(r'__version__ = "(.+?)"', (ROOT / "src/flame_audio/__init__.py").read_text())[1]

PARTS = {
    "flame-engine": dict(version=VERSION, about="Flame Engine: the base every Flame module runs on", needs=["numpy>=1.26", "imageio-ffmpeg>=0.6", "jsonschema>=4.20", "scipy>=1.11", "Pillow>=10"], package="flame", script=True),
    "flame-fx": dict(version=VERSION, about="Flame FX: direct, build, review and ship original Roblox effects and motion from a coding agent",
                     needs=[f"flame-engine=={VERSION}", "scipy>=1.11", "Pillow>=10", "moderngl>=5.10"], package="flame"),
    "flame-motion": dict(version=VERSION_MOTION, about="Flame Motion: make, check and pack original character animation for Roblox from a coding agent",
                         needs=[f"flame-engine=={VERSION}", "scipy>=1.11", "Pillow>=10", "moderngl>=5.10"], package="flame_motion"),
    "flame-audio": dict(version=VERSION_AUDIO, about="Flame Audio: design, mix, check and pack original sound for Roblox from a coding agent",
                        needs=[f"flame-engine=={VERSION}", "scipy>=1.11", "Pillow>=10"], package="flame_audio"),
}
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc")


def stage(name: str, at: Path) -> None:
    """Lays out one part as a package folder of its own."""
    part, src = PARTS[name], ROOT / "src"
    home = at / part["package"]
    home.mkdir(parents=True)
    if name == "flame-engine":
        for f in BASE:
            shutil.copyfile(src / "flame" / f, home / f)
        shutil.copytree(ROOT / RUNTIME, home / "_bundled" / RUNTIME, ignore=lambda d, fs: [f for f in fs if Path(d) == ROOT / RUNTIME and f == DRAWN])
        shutil.copytree(ROOT / "studio", home / "_bundled/studio", ignore=SKIP)
        for f in RIGS:
            shutil.copyfile(ROOT / f, _made(home / "_bundled" / Path(f).parent) / Path(f).name)
    elif name == "flame-fx":
        shutil.copytree(src / "flame", home, dirs_exist_ok=True, ignore=lambda d, fs: [f for f in fs if f == "__pycache__" or Path(d) == src / "flame" and f in BASE])
        put = home / "_bundled"
        for a in (f"{RUNTIME}/{DRAWN}", "workers", ".claude/skills/flame", "examples/showcase/effects", "examples/showcase/clips", "examples/showcase/art", "examples/library"):
            shutil.copytree(ROOT / a, put / a, ignore=SKIP)
        for f in RIGS:
            (put / f).unlink()
        for a in ("docs/authoring.md", "docs/runtime.md", "docs/studio.md", "examples/showcase/flame.json"):
            (put / a).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / a, put / a)
        for d in sorted((ROOT / "examples/showcase/baked").iterdir()):
            if d.is_file():
                shutil.copyfile(d, _made(put / "examples/showcase/baked") / d.name)
            elif json.loads((d / "entry.json").read_text("utf-8"))["stage"] not in SLOW:
                shutil.copytree(d, _made(put / "examples/showcase/baked") / d.name)
    elif name == "flame-motion":
        shutil.copytree(src / "flame_motion", home, dirs_exist_ok=True, ignore=SKIP)
        shutil.copytree(ROOT / ".claude/skills/flame-motion", home / "data/guide", ignore=SKIP)
        shutil.copytree(ROOT / "examples/showcase/moves", home / "data/examples", ignore=lambda d, fs: [f for f in fs if f.endswith(".pyc") or f == "__pycache__"])
    else:
        shutil.copytree(src / "flame_audio", home, dirs_exist_ok=True, ignore=SKIP)
        shutil.copytree(ROOT / "runtime/roblox/FlameAudio", home / "data/runtime/FlameAudio", ignore=SKIP)
        shutil.copytree(ROOT / ".claude/skills/flame-audio", home / "data/guide", ignore=SKIP)
        shutil.copytree(ROOT / "examples/showcase/sounds", home / "data/examples", ignore=lambda d, fs: [f for f in fs if f.endswith((".json", ".pyc")) or f == "__pycache__"])
    scripts = '\n[project.scripts]\nflame = "flame.cli:main"\n' if part.get("script") else ""
    (at / "pyproject.toml").write_text(f"""[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "{name}"
version = "{part['version']}"
description = "{part['about']}"
requires-python = ">=3.11"
dependencies = {json.dumps(part['needs'])}
{scripts}
[tool.hatch.build.targets.wheel]
packages = ["{part['package']}"]
artifacts = ["*"]
""")


def _made(p: Path) -> Path:
    p.mkdir(parents=True, exist_ok=True)
    return p


def build(out: Path, names=tuple(PARTS)) -> list[Path]:
    made = []
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        with tempfile.TemporaryDirectory() as t:
            at = Path(t) / name
            at.mkdir()
            stage(name, at)
            for old in out.glob(name.replace("-", "_") + "-*.whl"):
                old.unlink()
            subprocess.run([sys.executable, "-m", "pip", "wheel", str(at), "--no-deps", "-q", "-w", str(out)], check=True)
        made += out.glob(name.replace("-", "_") + "-*.whl")
    return made


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("parts", nargs="*", metavar="part", help=", ".join(PARTS) + "; all when left out")
    p.add_argument("--out", type=Path, default=ROOT / "dist")
    a = p.parse_args()
    for w in build(a.out, tuple(a.parts) or tuple(PARTS)):
        print(f"{w}  {w.stat().st_size / 1e6:.1f} MB")
