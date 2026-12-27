import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from concurrent.futures import ThreadPoolExecutor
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
            assert (code == 0) == ok, r.get("diagnostics") or r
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
    with lock(base / "showcase.lock", wait=1200, stale=1500):
        if not (base / "showcase.ok").exists():
            shutil.rmtree(root, ignore_errors=True)  # half of an earlier try would hide what really went wrong
            copy_showcase(root)
            env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}

            def build(e):
                p = subprocess.run([sys.executable, "-m", "flame", "build", e, "--json", "--project", str(root)], env=env, capture_output=True, text=True, timeout=600)
                assert p.returncode == 0, f"{e}: {p.stdout[-3000:]}{p.stderr[-1000:]}"
            # The largest recipes draw the most art, so they go first and the small ones fill the gaps.
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(build, sorted(IDS, key=lambda e: -(SHOW / "effects" / e / "effect.json").stat().st_size)))
            (base / "showcase.ok").touch()
    return Flame(root)


@pytest.fixture(scope="session")
def worker_id(request):
    return getattr(request.config, "workerinput", {}).get("workerid", "master")
