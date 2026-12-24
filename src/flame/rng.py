"""Stable per-layer random streams.

Every random choice is sampled here and baked into the compiled package, so Luau never has to
agree with Python about a generator. A stream is named by effect seed, layer ID and purpose.
Reordering or adding layers therefore cannot disturb another layer's design.
"""
from __future__ import annotations

import hashlib
import math

import numpy as np


def stream(seed: int, *names: str) -> np.random.Generator:
    key = "\x1f".join([str(int(seed)), *names]).encode()
    words = np.frombuffer(hashlib.sha256(key).digest(), dtype="<u4")
    return np.random.Generator(np.random.PCG64([int(w) for w in words]))


def in_cone(rng: np.random.Generator, spread_deg: float) -> tuple[float, float, float]:
    """Uniform direction inside a cone around +Y."""
    cos_max = math.cos(math.radians(min(180.0, spread_deg)))
    y = rng.uniform(cos_max, 1.0)
    a = rng.uniform(0, 2 * math.pi)
    r = math.sqrt(max(0.0, 1 - y * y))
    return r * math.cos(a), y, r * math.sin(a)
