"""Offline evidence: labelled contact sheets, single frames and short clips."""
from __future__ import annotations

import multiprocessing
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import tools
from .core import write_json
from .stage import Stage

LABEL = "offline schematic, not Roblox"
_S = None


def _init(args):
    global _S
    from .render import _leave_with_parent
    _leave_with_parent()
    _S = Stage(*args)


def _draw(job):
    t, w, h, view = job
    return _S.draw(t, w, h, view)


def frames(stage_args, jobs, parallel=True) -> list[np.ndarray]:
    if parallel and len(jobs) > 5 and (os.cpu_count() or 1) > 1:
        with ProcessPoolExecutor(min(4, os.cpu_count()), mp_context=multiprocessing.get_context("spawn"), initializer=_init, initargs=(stage_args,)) as ex:
            return list(ex.map(_draw, jobs, chunksize=max(1, len(jobs) // 32)))
    s = Stage(*stage_args)
    return [s.draw(*j) for j in jobs]


def sheet(images, labels, title, cols=None, pad=10, head=34, cap=22) -> Image.Image:
    """Labels sit outside the artwork so they never affect how it reads."""
    h, w = images[0].shape[:2]
    cols = cols or min(4, len(images))
    rows = -(-len(images) // cols)
    out = Image.new("RGB", (cols * (w + pad) + pad, head + rows * (h + cap + pad)), (22, 24, 29))
    d = ImageDraw.Draw(out)
    d.text((pad, 10), title, fill=(230, 233, 240), font_size=14)
    for i, (im, lb) in enumerate(zip(images, labels)):
        x, y = pad + i % cols * (w + pad), head + i // cols * (h + cap + pad)
        out.paste(Image.fromarray(im), (x, y))
        d.text((x, y + h + 4), lb, fill=(176, 183, 196), font_size=13)
    return out


def contact(stage_args, times, view, size, title) -> tuple[Image.Image, list[np.ndarray], list[dict]]:
    w, h = size
    im = frames(stage_args, [(t, w, h, view) for t in times])
    meta = [{"requestedTime": t, "sceneTime": t, "view": view, "viewport": [w, h], "backend": "offline-schematic", "activeLayers": [l["id"] for l in stage_args[1]["layers"] if l["start"] <= t < l["finish"]],
             "meanLuma": round(float(f.mean() / 255), 4), "blown": round(float((f.min(-1) > 250).mean()), 4)} for t, f in zip(times, im)]
    return sheet(im, [f"{t:.2f} s" for t in times], f"{title}   [{LABEL}]"), im, meta


def clip(stage_args, view, path: Path, fps=24, size=(640, 360), span=None) -> dict | None:
    if not tools.find("ffmpeg"):
        return None
    dur = stage_args[1]["duration"]
    a, b = span or (0, dur)
    n = max(2, int((b - a) * fps))
    w, h = size
    im = frames(stage_args, [(a + i / fps, w, h, view) for i in range(n)])
    path.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([str(tools.find("ffmpeg")), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(path)], input=b"".join(f.tobytes() for f in im), capture_output=True)
    if p.returncode:
        return {"error": p.stderr.decode()[-300:]}
    return {"file": str(path), "frames": n, "fps": fps, "view": view, "backend": "offline-schematic"}


def default_times(plan: dict, count=8, impact: str | None = None) -> list[float]:
    """Moments that matter: just after every marker, right before the main impact, and an even spread in the gaps.
    When there are too many, the even spread goes first, then the closest markers. The impact and its lead-in always stay."""
    dur = plan["duration"]
    after = {m["id"]: round(min(dur, m["t"] + 0.04), 3) for m in plan["markers"]}
    keep = {0.0, round(dur, 3)}
    if impact in after:
        keep |= {after[impact], round(max(0, after[impact] - 0.14), 3)}
    marks = set(after.values()) | keep
    ts = sorted(marks | {round(dur * i / count, 3) for i in range(1, count)})
    while len(ts) > max(count, 4):
        gaps = [(t in marks, ts[i + 1] - ts[i - 1], i) for i, t in enumerate(ts) if t not in keep]
        if not gaps:
            break
        ts.pop(min(gaps)[2])
    return ts


def write_evidence(folder: Path, rows: list[dict], extra: dict) -> Path:
    return write_json(folder / "evidence.json", {"schemaVersion": 1, "label": LABEL, **extra, "shots": rows})
