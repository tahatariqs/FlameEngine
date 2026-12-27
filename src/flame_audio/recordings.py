"""Recordings as a source: Flame's own shelf of real sounds, and files from the person's project."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .core import Problem
from .sources import source
from .synth import RATE, cut, place, samples, scatter

SHELF = Path(__file__).parent / "data" / "shelf"

_ROOT: list[Path] = [Path(".")]  # the project being rendered; set by render.py


def at(root: Path) -> None:
    _ROOT[0] = Path(root)


def where(file: str) -> Path:
    p = Path(file)
    return p if p.is_absolute() else _ROOT[0] / p


@lru_cache(1)
def shelf() -> dict:
    f = SHELF / "shelf.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


@lru_cache(40)
def _takes(kind: str) -> tuple:
    from .files import read
    x = read(SHELF / f"{kind}.flac", mono=True)[0].astype(np.float32)
    out = []
    for t in shelf()[kind]["takes"]:
        y = x[t["at"]:t["at"] + t["n"]]
        if shelf()[kind]["kind"] == "hit" and kind not in SWEEPS:  # it has to land on the instant it is asked for
            y = y[max(0, int(np.argmax(np.abs(y) > 0.3 * np.abs(y).max())) - 72):]
            y = y * np.minimum(1, np.arange(len(y)) / 24)
        out.append(y)
    return tuple(out)


SWEEPS = ("cloth", "whoosh", "breath", "swing", "steel")  # they swell and pass; what counts is when they are loudest
SHELVES = ["cloth", "tear", "flesh", "gore", "bone", "stone", "rubble", "wood", "splinter", "glass", "metal", "blade", "ice", "flame", "ignite", "spark", "thunder", "blast", "splash", "whoosh", "gravel",
           "step", "breath", "slam", "chain", "night", "train", "smash", "scree", "boom", "fist", "swing", "steel", "arc", "doorpull", "doorshut", "starter", "shift", "pop", "bang", "squeal"]


def _bent(x: np.ndarray, by: float) -> np.ndarray:
    """Played slower or faster, like a tape."""
    if abs(by - 1) < 1e-3:
        return x
    x = cut(x, "low", 0.46 * RATE / by) if by > 1.05 else x
    return np.interp(np.arange(0, len(x) - 1, by), np.arange(len(x)), x)


@source("recordings", "real things, recorded: Flame's own shelf, free of any licence. smash, scree, boom, fist, swing, steel, arc, doorpull, doorshut (a car's), starter, shift, pop, bang (an exhaust) and squeal (tyres) are whole events and can stand in front; the others bring dirt and accidents and belong under what Flame makes", (), 1.0, True,
        of=SHELVES, size=(0.1, 12), bright=(0, 1), count=(1, 12), rate=(0, 200), peak=(0, 1), take=(0, 40))
def real(n, rng, of="stone", size=1.0, bright=0.5, count=1, rate=None, peak=None, take=None):
    """`size`: bigger is slower and deeper. `count`: that many different takes struck together, never quite on top of each other, so no
    two hits are the same hit. `rate`: takes scattered at that many a second. `peak`: where a swing is loudest."""
    if of not in shelf() or shelf()[of]["kind"] == "engine":
        raise Problem(f"There is no '{of}' on the shelf.", "no-file", fix="It has: " + ", ".join(k for k, v in shelf().items() if v["kind"] != "engine") or "nothing; install Flame Audio again.")
    takes, by, out = _takes(of), float(np.clip(size ** -0.3, 0.35, 2.2)), np.zeros((n, 2))
    order = [int(k) for k in rng.permutation(len(takes))]
    if take is not None:
        order = [int(take) % len(takes)] + [k for k in order if k != int(take) % len(takes)]

    def one(k, much=0.05):
        return _bent(takes[k], by * 2 ** rng.normal(0, much))
    if shelf()[of]["kind"] == "bed":  # goes round for as long as it is needed; left and right hear different moments of it
        for c in (0, 1):
            x = one(order[0], 0.0)
            i = int(rng.integers(len(x))) if c else 0
            out[:, c] = 0.35 * np.tile(np.roll(x, i), n // len(x) + 1)[:n]
        mid = np.tile(one(order[0], 0.0), n // max(1, int(len(takes[order[0]]) / by * 0.99)) + 2)[:n]
        out = out + 0.85 * mid[:, None]
    elif rate is not None:
        at = scatter(rng, n / RATE, rate)
        for j, t in enumerate(at):
            x = one(order[(j + int(rng.integers(2))) % len(order)], 0.22)
            place(out, x, t, rng.lognormal(-0.5, 0.6), rng.uniform(-0.8, 0.8))
    else:
        for j in range(int(count)):
            x = one(order[j % len(order)])
            t = 0.0 if j == 0 else abs(rng.normal(0, 0.012)) * size ** 0.3
            if peak is not None or of in SWEEPS:
                swell = np.convolve(np.abs(x), np.ones(480) / 480, "same")
                t += max(0.0, (0.4 if peak is None else peak) * n / RATE - int(np.argmax(swell)) / RATE)
            place(out, x, t, 1.0 if j == 0 else rng.uniform(0.35, 0.75), 0.0 if j == 0 else rng.uniform(-0.6, 0.6))
    if bright != 0.5:
        top = np.stack([cut(out[:, c], "high", 2500) for c in (0, 1)], 1)
        out = out + top * ((1 + 2.2 * (bright - 0.5)) if bright > 0.5 else (2 * bright) ** 1.5) - top
    return out


@source("recordings", "a sound file from your project: put it in with flame audio import, which notes its licence", (), 1.0, file=None, start=(0, 36000), stereo=[True, False], even=[True, False])
def recording(n, rng, file="", start=0.0, stereo=True, even=True):
    from .files import read
    if not file:
        raise Problem("A recording layer needs a file.", "no-file", fix='Give file="audio/roar.wav".')
    x, _ = read(where(file), mono=not stereo)
    i = samples(start) if start else 0
    if i >= len(x):
        raise Problem(f"{file} is only {len(x) / 48000:.2f} s long; start={start} is past its end.", "too-short", file, "Start earlier.")
    return x[i:i + n]


def take(rng, takes: int) -> int:
    return int(rng.integers(takes)) if takes > 1 else 0


def peak(x: np.ndarray) -> float:
    return float(np.abs(x).max()) if len(x) else 0.0
