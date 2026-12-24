"""Finished offline movies: the cinema renderer run over a span of an effect and encoded without duplicating a frame."""
from __future__ import annotations

import multiprocessing
import os
import re
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

import numpy as np
from PIL import Image

from . import tools
from .core import FlameError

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


def movie(stage_args, path: Path, fps=60, size=(1280, 720), view="cinematic", span=None, crf=17, say=None, workers=4) -> dict:
    exe = tools.find("ffmpeg")
    if not exe:
        raise FlameError("ffmpeg is needed to write a movie.", "missing-tool", status="unsupported")
    a, b = span or (0.0, stage_args[1]["duration"])
    n = round((b - a) * fps)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part.mp4")
    p = subprocess.Popen([str(exe), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p",
                          "-crf", str(crf), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    t0 = time.time()
    try:
        for i, f in enumerate(frames(stage_args, [a + i / fps for i in range(n)], size, view, workers)):
            p.stdin.write(f.tobytes())
            if say and i % 60 == 59:
                say(f"  {i + 1}/{n} frames, {(time.time() - t0) / (i + 1):.2f} s each")
    finally:
        p.stdin.close()
        code = p.wait()
    if code:
        raise FlameError("ffmpeg could not write the movie.", "encode-failed", str(path))
    os.replace(tmp, path)
    return {"file": str(path), "frames": n, "fps": fps, "size": list(size), "span": [a, b], "view": view, "backend": "offline-render", "seconds": round(time.time() - t0, 1)}


def sheet(stage_args, times, size=(640, 360), view="cinematic", cols=None, title="") -> Image.Image:
    from .preview import sheet as lay
    im = list(frames(stage_args, times, size, view))
    return lay(im, [f"{t:.2f} s" for t in times], f"{title}   [offline render, not Roblox]", cols or min(3, len(im)))


def check_movie(path: Path, fps: float, count: int) -> dict:
    """Decode the encoded file again and look for the ways a movie can lie: missing, repeated, black or frozen frames."""
    exe = str(tools.need("ffmpeg"))
    about = re.search(r"Video: (\w+).*?, (\w+)[(,].*?, (\d+)x(\d+).*?([\d.]+) fps", subprocess.run([exe, "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace").stderr)
    packets = subprocess.run([exe, "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "framecrc", "-"], capture_output=True, text=True).stdout.splitlines()
    up, down = map(int, next(x for x in packets if x.startswith("#tb 0:")).split(":")[1].split("/"))
    rows = [[int(q) for q in x.split(",")[2:4]] for x in packets if x[:1] == "0"]
    pts, length = sorted(q[0] * up / down for q in rows), sum(q[1] for q in rows) * up / down
    raw = subprocess.run([exe, "-loglevel", "error", "-i", str(path), "-vf", "scale=160:90", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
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
