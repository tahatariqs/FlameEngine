"""Recordings as a source, and the record of where each came from and what its owner allows."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .core import Problem
from .sources import source
from .synth import samples

_ROOT: list[Path] = [Path(".")]  # the project being rendered; set by render.py


def at(root: Path) -> None:
    _ROOT[0] = Path(root)


def where(file: str) -> Path:
    p = Path(file)
    return p if p.is_absolute() else _ROOT[0] / p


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
