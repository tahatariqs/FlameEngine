"""Finished offline movies: the cinema renderer run over a span of an effect and encoded without duplicating a frame."""
from __future__ import annotations

import functools
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

import numpy as np
from PIL import Image

from . import choreo, tools
from .core import FlameError, digest

_C = None


def _leave_with_parent():
    """A worker must not outlive the command that started it: an interrupted preview would leave gigabytes behind."""
    boss = multiprocessing.parent_process()
    if boss is None:
        return
    import threading

    def watch():
        boss.join()
        os._exit(1)
    threading.Thread(target=watch, daemon=True).start()


def _init(args, threads):
    global _C
    _leave_with_parent()
    os.environ["LP_NUM_THREADS"] = str(threads)
    from .cinema import Cinema
    _C = Cinema(*args)


def _draw(job):
    t, w, h, view = job
    return _C.draw(t, w, h, view)


def frames(stage_args, times, size=(1280, 720), view="cinematic", workers=4):
    """Yield frames in order. Each worker owns a renderer; software OpenGL scales better that way than with threads."""
    jobs = [(t, *size, view) for t in times]
    if workers <= 1 or len(jobs) < 3:
        _init(stage_args, 4)
        yield from map(_draw, jobs)
        return
    done, workers = 0, _room(workers)
    while done < len(jobs):
        try:
            with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"), initializer=_init, initargs=(stage_args, max(1, 4 // workers))) as ex:
                for im in ex.map(_draw, jobs[done:], chunksize=2):
                    done += 1
                    yield im
        except BrokenProcessPool:  # most often the machine ran out of memory: go on from here with fewer
            if workers == 1:
                raise FlameError("Drawing was stopped by the system, most likely because memory ran out.", "out-of-memory", fix="Close other programs, or use a smaller --size, then run it again.") from None
            workers = max(1, workers // 2)


def _room(workers: int) -> int:
    """How many workers fit: each holds about 1 GB."""
    try:
        free = next(int(x.split()[1]) for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable")) / 2**20
    except (OSError, StopIteration, ValueError):
        return workers
    return max(1, min(workers, int(free / 1.1)))


# Everything a picture is made by. A change in any of them makes every remembered second of film void.
_MAKERS = ("cinema", "glsl", "stage", "choreo", "curves", "motion", "raster", "rng", "xform", "liquid", "volume", "render")
_MOVERS = {"camera", "path", "pose", "reach", "spring", "spine", "surface"}  # others hang on these, also before they start and after they end


@functools.cache
def _makers() -> str:
    return digest(*[(Path(__file__).parent / f"{m}.py").read_bytes() for m in _MAKERS])


def second_key(stage_args, t0: float, t1: float, how: list) -> str:
    """What the pictures from t0 to t1 depend on: the code, the stage, the layers on screen then, and their art."""
    data, plan, art = stage_args[:3]
    near = []
    for l in plan["layers"]:
        if l["kind"] in _MOVERS or (choreo.wall(l, l["start"]) - 0.05 < t1 and choreo.wall(l, l["finish"]) + 0.05 > t0):
            near.append(l)
    rest = {k: v for k, v in plan.items() if k not in ("layers", "events", "markers", "id", "tier")}
    used, files = json.dumps([near, data.get("preview", {})]), {}
    for aid, a in (art or {}).items():
        if f'"{aid}"' in used:
            files[aid] = [a.get("status"), a.get("info", {}).get("playback"), {r: [str(f), Path(f).stat().st_size, Path(f).stat().st_mtime_ns] if Path(f).exists() else None for r, f in sorted(a.get("files", {}).items()) if not isinstance(f, (list, tuple, dict))}, str([f for f in a.get("files", {}).values() if isinstance(f, (list, tuple, dict))])]
    return digest(_makers(), how, list(stage_args[3:]), round(t0, 5), round(t1, 5), rest, json.dumps(near, default=str), json.dumps(data.get("preview", {}), default=str), files)


def movie(stage_args, path: Path, fps=60, size=(1280, 720), view="cinematic", span=None, crf=17, say=None, workers=4, memory: Path | None = None) -> dict:
    """Draw a film second by second. With a `memory` folder every finished second is kept: a run that was stopped goes on where it was,
    and after a change only the seconds it touches are drawn again."""
    exe = tools.find("ffmpeg")
    if not exe:
        raise FlameError("ffmpeg is needed to write a movie.", "missing-tool", status="unsupported")
    a, b = span or (0.0, stage_args[1]["duration"])
    n, step, t0 = round((b - a) * fps), max(1, round(fps)), time.time()
    path.parent.mkdir(parents=True, exist_ok=True)
    own = memory is None
    home = path.parent / f".{path.stem}.parts" if own else Path(memory)
    home.mkdir(parents=True, exist_ok=True)
    parts = []
    for i in range(0, n, step):
        m = min(n, i + step)
        key = f"{i:06d}" if own else second_key(stage_args, a + i / fps, a + m / fps, [fps, list(size), str(view), crf, m - i])
        parts.append((i, m, home / f"{key[:40]}.h264"))
    todo = [q for q in parts if own or not q[2].exists()]
    count, done = sum(m - i for i, m, _ in todo), 0
    if say and count < n:
        say(f"  {n - count} of {n} frames are as before, drawing the other {count}")
    draw = frames(stage_args, [a + k / fps for i, m, _ in todo for k in range(i, m)], size, view, workers)
    try:
        for i, m, f in todo:
            tmp = f.with_suffix(f".{os.getpid()}.part")
            p = subprocess.Popen([str(exe), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-bf", "0",
                                  "-crf", str(crf), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709", "-f", "h264", str(tmp)], stdin=subprocess.PIPE)
            try:
                for _ in range(i, m):
                    p.stdin.write(next(draw).tobytes())
                    done += 1
                    if say and (done == 12 or done % 60 == 0):
                        each = (time.time() - t0) / done
                        say(f"  {done}/{count} frames, {each:.2f} s each, about {max(1, round((count - done) * each / 60))} min left")
            except BaseException:
                p.kill()
                tmp.unlink(missing_ok=True)
                raise
            finally:
                p.stdin.close()
                code = p.wait()
            if code:
                raise FlameError("ffmpeg could not write the movie.", "encode-failed", str(path))
            os.replace(tmp, f)
    finally:
        draw.close()
    whole, out = path.with_suffix(".part.h264"), path.with_suffix(".part.mp4")
    with open(whole, "wb") as g:
        for _, _, f in parts:
            g.write(f.read_bytes())
            f.touch()
    code = subprocess.run([str(exe), "-y", "-loglevel", "error", "-framerate", str(fps), "-f", "h264", "-i", str(whole), "-c", "copy", "-movflags", "+faststart", str(out)]).returncode
    whole.unlink()
    if code:
        raise FlameError("ffmpeg could not write the movie.", "encode-failed", str(path))
    os.replace(out, path)
    if own:
        shutil.rmtree(home, ignore_errors=True)
    else:
        _forget(home)
    return {"file": str(path), "frames": n, "fps": fps, "size": list(size), "span": [a, b], "view": view, "backend": "offline-render", "seconds": round(time.time() - t0, 1), **({"reused": n - count} if count < n else {})}


def _forget(home: Path, keep_mb: int = 600) -> None:
    """Keep the film that was used last, up to a size."""
    total = 0
    for f in sorted(home.glob("*.h264"), key=lambda f: -f.stat().st_mtime):
        total += f.stat().st_size
        if total > keep_mb << 20:
            f.unlink(missing_ok=True)
    for f in home.glob("*.part"):  # left by a run that was killed
        if time.time() - f.stat().st_mtime > 86400:
            f.unlink(missing_ok=True)


def sheet(stage_args, times, size=(640, 360), view="cinematic", cols=None, title="") -> Image.Image:
    from .preview import sheet as lay
    im = list(frames(stage_args, times, size, view))
    return lay(im, [f"{t:.2f} s" for t in times], f"{title}   [offline render, not Roblox]", cols or min(3, len(im)))


def check_movie(path: Path, fps: float, count: int) -> dict:
    """Decode the encoded file again and look for the ways a movie can lie: missing, repeated, black or frozen frames."""
    exe = str(tools.need("ffmpeg"))
    about = re.search(r"Video: (\w+).*?, (\w+)[(,].*?, (\d+)x(\d+).*?([\d.]+) fps", subprocess.run([exe, "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace").stderr)
    packets = subprocess.run([exe, "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "framecrc", "-"], capture_output=True, text=True).stdout.splitlines()
    up, down = map(int, next(x for x in packets if x.startswith("#tb 0:")).split(":")[1].split("/"))
    rows = [[int(q) for q in x.split(",")[2:4]] for x in packets if x[:1] == "0"]
    pts, length = sorted(q[0] * up / down for q in rows), sum(q[1] for q in rows) * up / down
    raw = subprocess.run([exe, "-nostdin", "-loglevel", "error", "-i", str(path), "-vf", "scale=160:90", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    f = np.frombuffer(raw.stdout, np.uint8).reshape(-1, 90, 160, 3).astype(np.int16)
    step = np.abs(np.diff(f, axis=0)).mean((1, 2, 3))
    luma = f.mean((1, 2, 3))
    still, best, at = 0, 0, 0
    for i, d in enumerate(step):
        still = still + 1 if d < 0.02 else 0
        if still > best:
            best, at = still, i
    return {"codec": about[1], "pixels": about[2], "size": [int(about[3]), int(about[4])], "rate": f"{float(about[5]):g}/1", "seconds": round(length, 3), "frames": len(f), "expected": count, "evenTimestamps": bool(np.allclose(np.diff(pts), 1 / fps, atol=2e-3)),
            "decodeErrors": raw.stderr.decode()[-200:], "longestStill": {"frames": best, "endsAt": round((at + 1) / fps, 2)}, "brightest": {"t": round(int(luma.argmax()) / fps, 2), "luma": round(float(luma.max()), 1)}, "darkest": {"t": round(int(luma.argmin()) / fps, 2), "luma": round(float(luma.min()), 1)},
            "clippedPeak": round(float((f.min(-1) > 250).mean((1, 2)).max()), 3), "cuts": [round((i + 1) / fps, 2) for i in np.nonzero(step > 28)[0]]}
