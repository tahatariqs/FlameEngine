"""What a buyer installs: three packages out of one tree, each module working without the other."""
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
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=at, env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})


def test_no_file_is_in_two_packages(parts):
    seen = {}
    for name, p in wheels.PARTS.items():
        for f in (parts / name / p["package"]).rglob("*"):
            if f.is_file():
                key = f.relative_to(parts / name).as_posix()
                assert key not in seen, f"{key} is in {seen[key]} and {name}"
                seen[key] = name
    assert {"flame/cli.py", "flame/kit.py", "flame_audio/kit.py", "flame_audio/data/NOTICE.md", "flame_audio/data/runtime/FlameAudio/init.luau"} <= set(seen)


def test_nothing_private_goes_into_a_package(parts):
    for f in parts.rglob("*"):
        assert f.suffix != ".pyc" and f.name not in (".env", "BRIEF.md", "progress.md", "handover.md", "CLAUDE.md", "prompts.md"), f


@pytest.mark.parametrize("owned, there, gone", [(("flame-engine", "flame-audio"), "audio", "look"), (("flame-engine", "flame-fx"), "look", None)])
def test_each_module_works_without_the_other(parts, owned, there, gone):
    r = flame(parts, *owned, args=["--help"])
    assert r.returncode == 0 and there in r.stdout, r.stdout + r.stderr
    if gone:
        assert flame(parts, *owned, args=[gone, "x"]).returncode == 2
        assert flame(parts, *owned, args=["audio", "blocks", "roar"]).returncode == 0
    else:
        q = flame(parts, *owned, args=["audio"])
        assert q.returncode == 2 and "Flame Audio" in q.stdout + q.stderr


@pytest.mark.parametrize("version", ["3.11", "3.12"])
def test_every_promised_python_can_read_it(version):
    """The packages say 3.11 and up; newer spellings slip in unnoticed on a newer Python."""
    exe = shutil.which(f"python{version}")
    if not exe:
        pytest.skip(f"no Python {version} here")
    code = "import pathlib, sys\nfor r in sys.argv[1:]:\n    for p in pathlib.Path(r).rglob('*.py'):\n        compile(p.read_text(encoding='utf-8'), str(p), 'exec')"
    r = subprocess.run([exe, "-c", code, *(str(ROOT / d) for d in ("src", "examples", "scripts"))], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-600:]
