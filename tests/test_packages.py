"""What a buyer installs: one package for the base and one for each module, out of one tree, each module working without the other."""
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("wheels", ROOT / "scripts" / "wheels.py")
wheels = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wheels)


@pytest.fixture(scope="module")
def parts(tmp_path_factory):
    home = tmp_path_factory.mktemp("parts")
    for name in wheels.PARTS:
        wheels.stage(name, home / name)
    return home


def flame(at, *owned, args=()):
    """Runs the command with only these packages on the path, as if nothing else had been bought."""
    code = f"import sys; sys.path[:] = [p for p in sys.path if 'FlameEngine' not in p]; sys.meta_path[:] = [m for m in sys.meta_path if 'editable' not in type(m).__module__.lower() + repr(m).lower()]; sys.path[:0] = {[str(at / o) for o in owned]!r}; from pkgutil import extend_path; import flame; flame.__path__ = extend_path(flame.__path__, 'flame'); from flame.cli import main; sys.exit(main({list(args)!r}))"
    clean = at / "clean"  # programs that the command starts must not find this checkout either
    clean.mkdir(exist_ok=True)
    (clean / "sitecustomize.py").write_text("import sys\nsys.path[:] = [p for p in sys.path if 'FlameEngine' not in p]\n")
    env = os.environ | {"PYTHONPATH": os.pathsep.join(str(p) for p in (clean, *(at / o for o in owned)))}
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=at, env=env)


def test_no_file_is_in_two_packages(parts):
    seen = {}
    for name, p in wheels.PARTS.items():
        for f in (parts / name / p["package"]).rglob("*"):
            if f.is_file():
                key = f.relative_to(parts / name).as_posix()
                assert key not in seen, f"{key} is in {seen[key]} and {name}"
                seen[key] = name
    assert {"flame/cli.py", "flame/kit.py", "flame/motion.py", "flame/cli_timeline.py", "flame_motion/kit.py", "flame_motion/data/guide/SKILL.md", "flame_motion/data/examples/meteor-fist/move.py", "flame_audio/kit.py", "flame_audio/data/NOTICE.md", "flame_audio/data/runtime/FlameAudio/init.luau"} <= set(seen)


def test_a_package_asks_for_everything_it_imports(parts):
    """A buyer who owns one module gets every library its files import: Flame FX once shipped without scipy, and its 3D liquid could not start."""
    import ast
    called = {"PIL": "Pillow", "imageio_ffmpeg": "imageio-ffmpeg", "yaml": "PyYAML"}
    clean = lambda names: {n.split(">")[0].split("=")[0].split("[")[0].lower() for n in names}
    base = clean(wheels.PARTS["flame-engine"]["needs"])
    for name, p in wheels.PARTS.items():
        have = base | clean(p["needs"])
        for f in (parts / name / p["package"]).rglob("*.py"):
            if any(q in f.parts for q in ("workers", "data")):  # run by Blender's own Python, or scripts that are read
                continue
            for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                tops = [a.name.split(".")[0] for a in n.names] if isinstance(n, ast.Import) else [n.module.split(".")[0]] if isinstance(n, ast.ImportFrom) and n.module and not n.level else []
                for top in tops:
                    if top not in sys.stdlib_module_names and top not in ("flame", "flame_motion", "flame_audio", "bpy", "mathutils", "bmesh", "compression"):  # `compression` belongs to Python itself from 3.14 on; before that it is done without
                        assert called.get(top, top).lower() in have, f"{name}: {f.name} imports {top}, which its package does not ask for"


def test_nothing_private_goes_into_a_package(parts):
    for f in parts.rglob("*"):
        assert f.suffix != ".pyc" and f.name not in (".env", "BRIEF.md", "progress.md", "handover.md", "CLAUDE.md", "prompts.md"), f


@pytest.mark.parametrize("owned, there, gone", [(("flame-engine", "flame-audio"), "audio", "look"), (("flame-engine", "flame-fx"), "look", None), (("flame-engine", "flame-motion"), "motion", "look")])
def test_each_module_works_without_the_other(parts, owned, there, gone):
    r = flame(parts, *owned, args=["--help"])
    assert r.returncode == 0 and there in r.stdout, r.stdout + r.stderr
    if gone:
        assert flame(parts, *owned, args=[gone, "x"]).returncode == 2
        assert flame(parts, *owned, args=[there, "blocks", {"audio": "roar", "motion": "punch"}[there]]).returncode == 0
    else:
        q = flame(parts, *owned, args=["audio"])
        assert q.returncode == 2 and "Flame Audio" in q.stdout + q.stderr


def test_motion_alone_goes_all_the_way(parts, tmp_path):
    """From an empty folder to a Roblox game, with the base and Flame Motion and nothing else."""
    owned, game, home = ("flame-engine", "flame-motion"), tmp_path / "game", tmp_path / "mine"
    game.mkdir()
    (game / "default.project.json").write_text('{"name": "g", "tree": {"$className": "DataModel"}}')
    run = lambda *a: flame(parts, *owned, args=[*a, "--project", str(home)])
    for a in (["init"], ["motion", "start", "big-punch", "--ask", "a crazy punch"], ["motion", "make", "big-punch", "--no-film"], ["build", "big-punch"], ["motion", "export", "big-punch"], ["install", "big-punch", "--into", str(game)],
              ["motion", "start", "rooftop", "--ask", "two samurai duel with katanas"], ["motion", "make", "rooftop", "--no-film"], ["build", "rooftop"], ["install", "rooftop", "--into", str(game)]):
        r = run(*a)
        assert r.returncode == 0, (a, r.stdout[-1500:], r.stderr[-1500:])
    assert (home / ".claude/skills/flame-motion/SKILL.md").is_file() and not (home / ".claude/skills/flame").exists()
    assert (game / "flame/Flame/init.luau").is_file()
    assert "meteor-fist" in run("guide").stdout and "slam" in run("guide", "meteor-fist").stdout
    (home / "effects/spark").mkdir()
    (home / "effects/spark/effect.json").write_text('{"schemaVersion": 2, "id": "spark", "title": "S", "seed": 1, "durationSeconds": 1, "bindings": [{"id": "a", "kind": "transform"}], "markers": [{"id": "in", "time": 0}], "layers": [{"id": "l", "kind": "light", "binding": "a", "durationSeconds": 0.5}]}')
    r = run("build", "spark")
    assert r.returncode and "Flame FX" in r.stdout + r.stderr  # it says which module is missing instead of falling over


@pytest.mark.parametrize("version", ["3.11", "3.12"])
def test_every_promised_python_can_read_it(version):
    """The packages say 3.11 and up; newer spellings slip in unnoticed on a newer Python."""
    exe = shutil.which(f"python{version}")
    if not exe:
        pytest.skip(f"no Python {version} here")
    code = "import pathlib, sys\nfor r in sys.argv[1:]:\n    for p in pathlib.Path(r).rglob('*.py'):\n        compile(p.read_text(encoding='utf-8'), str(p), 'exec')"
    r = subprocess.run([exe, "-c", code, *(str(ROOT / d) for d in ("src", "examples", "scripts"))], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-600:]
