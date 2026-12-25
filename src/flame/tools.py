"""Optional external tools: find them, prove what they can do, and run them inside a job folder."""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from . import fetch, resource
from .core import FlameError, digest, read_json, write_json

SPEC = {
    "blender": ("FLAME_BLENDER", ["blender"], ["--version"], "Run flame setup: it downloads the official build into Flame's own folder. Or set FLAME_BLENDER to a Blender 5.x executable."),
    "sculta": ("FLAME_SCULTA", ["sculta"], ["--version"], "Build wrong-nebula/sculta and set FLAME_SCULTA."),
    "lune": ("FLAME_LUNE", ["lune"], ["--version"], "cargo install lune, or set FLAME_LUNE."),
    "rojo": ("FLAME_ROJO", ["rojo"], ["--version"], "cargo install rojo, or set FLAME_ROJO."),
    "stylua": ("FLAME_STYLUA", ["stylua"], ["--version"], "cargo install stylua --features luau"),
    "selene": ("FLAME_SELENE", ["selene"], ["--version"], "cargo install selene"),
    "luau-analyze": ("FLAME_LUAU_ANALYZE", ["luau-analyze"], ["--help"], "Build luau-lang/luau (make config=release luau-analyze)."),
    "ffmpeg": ("FLAME_FFMPEG", ["ffmpeg"], ["-version"], "pip install imageio-ffmpeg, or install ffmpeg."),
}
_versions: dict[tuple, str | None] = {}


def find(name: str) -> Path | None:
    env, names, *_ = SPEC[name]
    if v := os.environ.get(env):
        p = Path(v)
        return p if p.is_file() else None
    own = fetch.own_blender() if name == "blender" else None
    if own:  # once Flame has fetched the build it was tested with, that one wins
        return own
    for n in names:
        if w := shutil.which(n):
            return Path(w)
    return next(iter(fetch.usual_places(name)), None)


def version(name: str) -> str | None:
    exe, out = find(name), None
    key = (name, str(exe), exe.stat().st_mtime_ns if exe else 0)
    if key in _versions:
        return _versions[key]
    if exe:
        try:
            r = subprocess.run([str(exe), *SPEC[name][2]], capture_output=True, text=True, timeout=30)
            text = r.stdout + r.stderr
            line = next((x for x in text.splitlines() if re.search(r"\d+\.\d+", x)), text.strip().splitlines()[0] if text.strip() else "")
            out = line.strip()[:80] or "unknown"
        except (OSError, subprocess.SubprocessError):
            out = None
    _versions[key] = out
    return out


def too_old(name: str) -> bool:
    """Blender before 5 cannot run Flame's fluid jobs."""
    v = re.search(r"(\d+)\.\d+", version(name) or "") if name == "blender" else None
    return bool(v) and int(v[1]) < 5


def need(name: str) -> Path:
    """The tool, ready to run. A missing Blender is downloaded, unless FLAME_BLENDER points somewhere or downloads are turned off."""
    p = find(name)
    if name == "blender" and not os.environ.get("FLAME_BLENDER") and (not p or too_old(name)) and fetch.allowed():
        return fetch.blender(say)
    if not p:
        raise FlameError(f"{name} is not available on this machine.", "missing-tool", fix=SPEC[name][3], status="unsupported")
    return p


def _leave_with_parent():
    """Linux only: a tool that takes minutes must not go on alone after Flame itself was killed."""
    try:
        import ctypes
        ctypes.CDLL(None).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG
    except (OSError, AttributeError):
        pass


def run(cmd: list[str], cwd: Path, timeout: float, log: Path, progress=None) -> int:
    """Run in its own process group so a timeout or Ctrl-C also stops anything the tool started."""
    log.parent.mkdir(parents=True, exist_ok=True)
    kw = {"start_new_session": True} if os.name == "posix" else {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    if sys.platform == "linux":
        kw["preexec_fn"] = _leave_with_parent
    env = {k: v for k, v in os.environ.items() if not re.search(r"KEY|TOKEN|SECRET|PASSWORD|COOKIE", k, re.I)}
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=env, **kw)

        def stop():
            if os.name == "posix":
                os.killpg(p.pid, signal.SIGKILL)
            else:
                p.kill()

        import threading
        expired = threading.Event()
        timer = threading.Timer(timeout, lambda: (expired.set(), stop()))
        timer.start()
        old = None
        if threading.current_thread() is threading.main_thread():  # being told to quit must also stop the tool
            old = signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
        try:
            for line in p.stdout:
                f.write(line)
                if progress and line.startswith("FLAME_PROGRESS"):
                    progress(line.split()[1:])
            p.wait()
        except BaseException:
            stop()
            raise
        finally:
            timer.cancel()
            if old is not None:
                signal.signal(signal.SIGTERM, old)
    if expired.is_set():
        raise FlameError(f"{Path(cmd[0]).name} ran past its {timeout:g} s limit and was stopped.", "worker-timeout", str(log),
                         "Lower the resolution, or raise the asset's timeoutSeconds parameter.")
    return p.returncode


def worker_digest(*files: str) -> str:
    """What a worker's art depends on. In worker.py that is the shared helpers; its list of jobs may grow without outdating a bake."""
    return digest(*[resource("workers", "blender", f).read_bytes().replace(b"\r\n", b"\n").split(b"\ndef main(")[0] for f in files])[:16]


def blender(job: dict, out: Path, work: Path, timeout: float, progress=None) -> dict:
    exe = need("blender")
    work.mkdir(parents=True, exist_ok=True)
    jf = write_json(work / "job.json", {**job, "out": str(out)})
    log = work / "log.txt"
    code = run([str(exe), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1", "--python",
                str(resource("workers", "blender", "worker.py")), "--", str(jf)], work, timeout, log, progress)
    report = out / "report.json"
    if code != 0 or not report.exists():
        lines = [x.strip() for x in log.read_text("utf-8", "replace").splitlines() if x.strip()]
        tail = [x for x in lines if re.match(r"\w*(Error|Exception)\b.*:", x)][-2:] or lines[-4:]
        raise FlameError(f"Blender job '{job['task']}' failed (exit {code}). " + " | ".join(tail)[:600], "worker-failed", str(log),
                         "Read the log. Nothing was added to the cache.")
    rep = read_json(report)
    if rep.get("task") != job["task"] or rep.get("partial"):
        raise FlameError("Blender stopped before finishing its report.", "worker-incomplete", str(log))
    return rep


def probe(state: Path, refresh: bool = False, only=None) -> dict:
    """Exercise expensive integrations with tiny jobs. Results are cached per tool version."""
    cache = state / "probe.json"
    known = json.loads(cache.read_text()) if cache.exists() else {}
    out = {}
    for name in only or SPEC:
        v = version(name)
        if not v:
            out[name] = {"state": "missing", "fix": SPEC[name][3]}
            continue
        entry = known.get(name, {})
        if not refresh and entry.get("version") == v and entry.get("state") == "exercised":
            out[name] = entry
            continue
        t = time.time()
        entry = {"state": "detected", "version": v, "path": str(find(name))}
        fn = PROBES.get(name)
        if fn:
            work = state / "tmp" / f"probe-{name}"
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            try:
                entry |= {"state": "exercised", **fn(work)}
            except (FlameError, OSError, subprocess.SubprocessError, AssertionError) as e:
                entry |= {"state": "broken", "reason": str(e)[:400]}
            shutil.rmtree(work, ignore_errors=True)
        entry["probeSeconds"] = round(time.time() - t, 2)
        out[name] = entry
    write_json(cache, known | out)
    return out


def _probe_blender(work: Path) -> dict:
    try:
        r = blender({"task": "probe"}, work / "out", work, 120)
        return {"can": {k: r[k] for k in ("render", "gltf", "fluid", "hasCellFracture")}}
    except FlameError:
        partial = work / "out" / "report.json"
        if partial.exists():  # the solver can abort the whole process; keep what was proved before it
            r = read_json(partial)
            return {"can": {"render": r["render"], "gltf": r["gltf"], "fluid": False, "hasCellFracture": r["hasCellFracture"]},
                    "limitation": "This build renders and exports but its fluid solver crashes. Use an official blender.org build."}
        raise


def _cmd(args, work, text=None):
    r = subprocess.run([str(a) for a in args], cwd=work, capture_output=True, text=True, timeout=60, input=text)
    if r.returncode:
        raise FlameError((r.stderr or r.stdout)[-300:], "probe-failed")
    return r.stdout


def _probe_sculta(work: Path) -> dict:
    (work / "p.sculta").write_text("p = box(3, 1, 0.5) | bevel(all, 0.05)\n")
    _cmd([need("sculta"), "eval", "--strict", "--out", "p.glb", "--render", "p.png", "p.sculta"], work)
    from .glb import load
    parts = load(work / "p.glb")
    size = next(iter(parts["parts"].values()))["size"]
    return {"can": {"strictEval": True, "glb": True, "render": (work / "p.png").exists()}, "axes": f"box(3,1,0.5) arrives as {size} (Y-up)"}


def _probe_lune(work: Path) -> dict:
    (work / "p.luau").write_text('local r = require("@lune/roblox") local p = r.Instance.new("Beam") p.Width0 = 3 print(p.Width0, pcall(function() p.Nope = 1 end))')
    out = _cmd([need("lune"), "run", "p.luau"], work)
    return {"can": {"robloxTypes": out.startswith("3"), "rejectsUnknownProperties": "false" in out}}


def _probe_rojo(work: Path) -> dict:
    write_json(work / "default.project.json", {"name": "P", "tree": {"$path": "src"}})
    (work / "src").mkdir()
    (work / "src" / "init.luau").write_text("return 1")
    _cmd([need("rojo"), "build", "-o", "p.rbxm"], work)
    return {"can": {"build": (work / "p.rbxm").exists()}}


PROBES = {"blender": _probe_blender, "sculta": _probe_sculta, "lune": _probe_lune, "rojo": _probe_rojo}


def say(*a) -> None:
    """Progress goes to stderr so --json output stays clean."""
    print(*a, file=sys.stderr, flush=True)
