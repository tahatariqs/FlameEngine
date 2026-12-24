import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
SHOW = ROOT / "examples" / "showcase"
IDS = sorted(p.parent.name for p in SHOW.glob("effects/*/effect.json"))

from flame import cli, tools  # noqa: E402


def need(tool):
    return pytest.mark.skipif(not tools.find(tool), reason=f"{tool} is not installed; this check did not run")


class Flame:
    """Runs the real command line in this process and reads its JSON."""

    def __init__(self, root: Path):
        self.root = root

    def __call__(self, *args, ok=True, project=True):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main([*map(str, args), "--json", *(["--project", str(self.root)] if project else [])])
        r = json.loads(out.getvalue())
        r["exit"] = code
        if ok is not None:
            assert (code == 0) == ok, r
        return r

    def edit(self, eid, fn):
        p = self.root / "effects" / eid / "effect.json"
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))
        return d


@pytest.fixture
def demo(tmp_path):
    """A new project in a folder whose name has spaces and accents."""
    f = Flame(tmp_path / "mon projet é")
    f("init")
    return f


def copy_showcase(to: Path) -> Flame:
    shutil.copytree(SHOW, to, ignore=shutil.ignore_patterns(".flame", "build", "dist"))
    return Flame(to)


@pytest.fixture(scope="session")
def showcase(tmp_path_factory, worker_id):
    """Every example, built once per test run and shared by all workers."""
    base = tmp_path_factory.getbasetemp() if worker_id == "master" else tmp_path_factory.getbasetemp().parent
    root = base / "showcase"
    from flame.core import lock
    with lock(base / "showcase.lock", wait=300, stale=600):
        if not (base / "showcase.ok").exists():
            copy_showcase(root)
            jobs = [subprocess.Popen([sys.executable, "-c", "import sys; from flame.cli import main; sys.exit(max(main(['build', e, '--json', '--project', sys.argv[1]]) for e in sys.argv[2:]))", str(root), *IDS[i::4]],
                                     env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(4)]
            for j in jobs:
                out = j.communicate(timeout=280)[0]
                assert j.returncode == 0, out[-3000:]
            (base / "showcase.ok").touch()
    return Flame(root)


@pytest.fixture(scope="session")
def worker_id(request):
    return getattr(request.config, "workerinput", {}).get("workerid", "master")
