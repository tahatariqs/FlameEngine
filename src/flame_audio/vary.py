"""Takes: the same sound made again, a little differently, the way no two real hits are alike."""
from __future__ import annotations

import copy

import numpy as np

from .core import digest
from .sources import SOURCES, controls


def take(d: dict, i: int, amount: float = 0.5) -> dict:
    """Take 0 is the sound itself. Others get new seeds, small shifts in size, tone, timing and level; never enough to be another sound."""
    if i == 0:
        return d
    d = copy.deepcopy(d)
    rng = np.random.default_rng(int(digest(d["id"], d.get("seed", 1), "take", i)[:8], 16))
    d["seed"] = int(rng.integers(1, 2 ** 31))
    whole = rng.normal(0, 0.10 * amount)
    for l in d["layers"]:
        l.pop("seed", None)
        src = SOURCES.get(l["source"])
        if not src:
            continue
        have, p = controls(l["source"]), l.setdefault("params", {})
        for k, spread in (("size", 0.14), ("pitch", 0.045), ("bright", 0.10), ("hard", 0.08), ("rough", 0.08), ("rate", 0.10), ("speed", 0.08)):
            v = p.get(k, have.get(k))
            if k not in have or isinstance(v, (list, bool, str)) or v is None:
                continue
            by = float(np.exp(rng.normal(0, spread * amount) + (whole if k == "size" else -whole * 0.4 if k == "pitch" else 0)))
            v = v * by if k not in ("bright", "hard", "rough") else v + rng.normal(0, spread * amount)
            r = src["ranges"].get(k)
            p[k] = round(float(min(max(v, r[0]), r[1]) if isinstance(r, tuple) else v), 4)
        if not isinstance(l.get("gain", 0), list):
            l["gain"] = round(l.get("gain", 0) + float(rng.normal(0, 1.3 * amount)), 2)
        if not p:
            l.pop("params")
    return d
