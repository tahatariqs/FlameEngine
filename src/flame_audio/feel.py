"""Words an artist would use, turned into changes across every layer of a sound. "Heavier" is not "louder": it slows the attack a
little, drops the resonances, lengthens the body, feeds the low end and lets more pieces fall."""
from __future__ import annotations

import difflib

from .core import FlameError
from .sources import SOURCES, controls

# word: (size x, seconds x, hard +, bright +, rough +, pitch x, send +, processors)
WORDS = {
    "bigger": (2.0, 1.35, 0, -0.08, 0.05, 0.8, 0.12, []), "smaller": (0.5, 0.7, 0, 0.08, 0, 1.25, -0.06, []),
    "heavier": (1.6, 1.25, 0.05, -0.15, 0.1, 0.78, 0.04, [("eq", dict(hz=90, gain=5.0, q=0.7, kind="lowshelf")), ("transient", dict(punch=3.0, body=2.0))]),
    "lighter": (0.65, 0.8, 0, 0.12, -0.05, 1.2, 0, [("eq", dict(hz=140, gain=-7.0, q=0.7, kind="lowshelf"))]),
    "sharper": (0.85, 0.85, 0.3, 0.25, 0, 1.08, -0.05, [("transient", dict(punch=7.0, body=-3.0)), ("eq", dict(hz=4200, gain=4.0, q=0.7, kind="highshelf"))]),
    "softer": (1.0, 1.1, -0.35, -0.2, -0.2, 0.97, 0.05, [("transient", dict(punch=-7.0, body=1.0)), ("eq", dict(hz=3500, gain=-5.0, q=0.7, kind="highshelf"))]),
    "brighter": (0.95, 1, 0.05, 0.3, 0, 1.05, 0, [("tilt", dict(amount=0.45))]), "darker": (1.1, 1.05, 0, -0.3, 0.05, 0.92, 0.04, [("tilt", dict(amount=-0.45))]),
    "rougher": (1, 1, 0.05, 0.05, 0.35, 1, 0, [("saturate", dict(drive=16.0, blend=0.55))]), "cleaner": (1, 1, 0, 0, -0.35, 1, -0.05, []),
    "longer": (1, 1.7, 0, 0, 0, 1, 0.08, []), "shorter": (1, 0.55, 0.05, 0, 0, 1, -0.08, []),
    "closer": (1, 1, 0.05, 0.12, 0, 1, -0.15, [("transient", dict(punch=3.0, body=0.0))]), "farther": (1, 1.05, -0.1, -0.25, 0, 1, 0.45, [("distance", dict(studs=220))]),
    "colder": (1, 1.05, 0.08, 0.2, -0.05, 1.12, 0.08, [("eq", dict(hz=320, gain=-4.0, q=0.7)), ("eq", dict(hz=6500, gain=4.0, q=0.7, kind="highshelf")), ("chorus", dict(depth=3.0, rate=0.3, blend=0.25))]),
    "warmer": (1.05, 1.05, -0.05, -0.12, 0, 0.95, 0.02, [("eq", dict(hz=260, gain=3.5, q=0.7)), ("eq", dict(hz=6000, gain=-3.5, q=0.7, kind="highshelf")), ("saturate", dict(drive=5.0, blend=0.4))]),
    "angrier": (1.1, 0.95, 0.2, 0.12, 0.3, 1.04, -0.04, [("saturate", dict(drive=14.0, blend=0.5)), ("transient", dict(punch=5.0, body=1.0))]),
    "calmer": (1, 1.25, -0.25, -0.12, -0.3, 0.95, 0.12, [("transient", dict(punch=-5.0, body=0.0))]),
    "stranger": (1, 1.15, 0, 0.05, 0.1, 1, 0.2, [("phaser", dict(rate=0.35, low=260, high=3600, blend=0.6)), ("ringmod", dict(hz=61, blend=0.22))]),
    "metallic": (1, 1.1, 0.12, 0.1, 0, 1.05, 0.05, [("flanger", dict(depth=1.2, rate=0.15, feedback=0.7, blend=0.4))]),
}


def _between(a, b, k):
    return a + (b - a) * k


def _scale(v, by):
    return [[p[0], p[1] * by, *p[2:]] for p in v] if isinstance(v, list) else v * by


def apply(layers: list[dict], words: dict) -> list[dict]:
    """Changes the layers in place; each amount runs from 0 (nothing) to 1 (clearly so), up to 2 for a caricature."""
    for w, k in words.items():
        if w not in WORDS:
            near = difflib.get_close_matches(w, WORDS, 2)
            raise FlameError(f"'{w}' is not a word Flame knows for a sound.", "unknown-word", w, ("Did you mean " + " or ".join(near) + "? " if near else "") + "Words: " + ", ".join(WORDS))
        if isinstance(k, bool) or not isinstance(k, (int, float)) or not 0 <= k <= 2:
            raise FlameError(f"{w} must be a number from 0 to 2, not {k!r}.", "bad-amount", w, "0.5 is a clear step, 1 is a big one.")
        size, secs, hard, bright, rough, pitch, send, chain = WORDS[w]
        for l in layers:
            src, p = SOURCES.get(l["source"]), l.setdefault("params", {})
            if src is None or not k:
                continue
            have, limits = controls(l["source"]), src["ranges"]

            def put(name, v):
                r = limits.get(name)
                if isinstance(r, tuple):
                    v = [[q[0], min(max(q[1], r[0]), r[1]), *q[2:]] for q in v] if isinstance(v, list) else min(max(v, r[0]), r[1])
                p[name] = [[q[0], round(q[1], 4), *q[2:]] for q in v] if isinstance(v, list) else round(v, 4)
            if "size" in have and size != 1:
                put("size", (p.get("size", have["size"]) or 1) * size ** k)
            if "seconds" in l and secs != 1:
                l["seconds"] = round(max(0.03, l["seconds"] * secs ** k), 4)
            for name, step in (("hard", hard), ("bright", bright), ("rough", rough)):
                if name in have and step:
                    now = p.get(name, have[name])
                    if isinstance(now, (int, float)):
                        put(name, now + step * k)
            if pitch != 1 and p.get("pitch") is not None:
                put("pitch", _scale(p["pitch"], pitch ** k))
            elif pitch != 1 and "size" not in have and "pitch" in have and have["pitch"]:
                put("pitch", _scale(have["pitch"], pitch ** k))
            if send and l["source"] not in ("sub",):
                from .recipe import BUSES
                l["send"] = round(min(1.5, max(0, l.get("send", BUSES[l.get("bus", "abilities")][0]) + send * k)), 3)
            for name, kw in chain:
                if l["source"] == "sub" and name in ("tilt", "distance", "phaser", "flanger", "chorus", "ringmod"):
                    continue
                kw = {a: (round(_between(0, b, k), 3) if a in ("gain", "punch", "body", "amount", "blend") else b) for a, b in kw.items()}
                if name == "distance":
                    kw["studs"] = round(220 * k + 10)
                for a, v in kw.items():  # never past what the processor allows
                    from .dsp import EFFECTS
                    r = EFFECTS[name][2].get(a)
                    if isinstance(r, tuple) and isinstance(v, (int, float)):
                        kw[a] = min(max(v, r[0]), r[1])
                l.setdefault("chain", []).append({"fx": name, **kw})
            if not p:
                l.pop("params")
    return layers
