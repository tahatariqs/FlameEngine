"""Keyframed curves. The Luau twin is runtime/roblox/Flame/Core/Curve.luau; shared golden fixtures hold them equal."""
from __future__ import annotations

import bisect
import math

from .core import FlameError

EASES = ("constant", "linear", "smooth", "ease-in", "ease-out", "ease-in-out", "expo-in", "expo-out", "hermite", "back-in", "back-out", "elastic-out", "bounce-out")


def ease(kind: int, x: float) -> float:
    if kind == 0:
        return 0.0
    if kind == 1:
        return x
    if kind == 2:
        return x * x * (3 - 2 * x)
    if kind == 3:
        return x * x
    if kind == 4:
        return 1 - (1 - x) * (1 - x)
    if kind == 5:
        return 4 * x * x * x if x < 0.5 else 1 - (2 - 2 * x) ** 3 / 2
    if kind == 6:
        return 0.0 if x <= 0 else 2 ** (10 * x - 10) if x < 1 else 1.0
    if kind == 7:
        return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
    if kind == 9:  # winds up the wrong way before it goes
        return x * x * (2.70158 * x - 1.70158)
    if kind == 10:  # overshoots, then settles
        y = x - 1
        return 1 + y * y * (2.70158 * y + 1.70158)
    if kind == 11:  # rings like a struck spring
        return 0.0 if x <= 0 else 1.0 if x >= 1 else 2 ** (-9 * x) * math.sin((x * 9 - 0.75) * 2 * math.pi / 3) + 1
    if kind == 12:  # hits, hops and rests
        for a, b in ((0.0, 0.0), (1.5, 0.75), (2.25, 0.9375), (2.625, 0.984375)):
            if x < {0.0: 1, 1.5: 2, 2.25: 2.5, 2.625: 9}[a] / 2.75:
                y = x - a / 2.75
                return 7.5625 * y * y + b
    raise ValueError(kind)


def monotone_tangents(t: list[float], v: list[float]) -> list[float]:
    """Fritsch-Carlson slopes: the curve passes through every key and never overshoots between them."""
    n = len(t)
    if n < 2:
        return [0.0] * n
    d = [(v[i + 1] - v[i]) / (t[i + 1] - t[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            k = 3 / math.sqrt(s)
            m[i], m[i + 1] = k * a * d[i], k * b * d[i]
    return m


def compile_curve(keys: list[dict], width: int) -> dict:
    """keys: [{t, v:[...], ease, out:[...], in:[...]}] with strictly increasing times."""
    for a, b in zip(keys, keys[1:]):
        if not b["t"] > a["t"]:
            raise FlameError(f"Curve keys must move forward in time ({a['t'] - keys[0]['t']:.4g} s then {b['t'] - keys[0]['t']:.4g} s, counted from the first key).", "curve-order", fix="Two keys share a time, or a late one comes before an early one. Often a fade is longer than the layer.")
    kinds = [k["ease"] for k in keys]
    e = [EASES.index("hermite" if k == "monotone" else k) for k in kinds]
    out = {"n": width, "t": [k["t"] for k in keys], "v": [x for k in keys for x in k["v"]], "e": e}
    if EASES.index("hermite") in e:
        T = out["t"]
        zero = [0.0] * width
        o = [list(k.get("out") or zero) for k in keys]
        i_ = [list(k.get("in") or k.get("out") or zero) for k in keys]
        if "monotone" in kinds:
            for c in range(width):
                m = monotone_tangents(T, [k["v"][c] for k in keys])
                for j, kind in enumerate(kinds):
                    if kind == "monotone":
                        o[j][c] = m[j]
                        if j + 1 < len(keys):
                            i_[j + 1][c] = m[j + 1]
        out["o"] = [x for row in o for x in row]
        out["i"] = [x for row in i_ for x in row]
    return out


def sample(c: dict, t: float) -> list[float]:
    T, V, n = c["t"], c["v"], c["n"]
    last = len(T) - 1
    if t <= T[0]:
        return V[:n]
    if t >= T[last]:
        return V[last * n:]
    k = bisect.bisect_right(T, t) - 1
    span = T[k + 1] - T[k]
    x = (t - T[k]) / span
    a, b = V[k * n:k * n + n], V[(k + 1) * n:(k + 2) * n]
    if c["e"][k] == 8:
        x2, x3 = x * x, x * x * x
        h0, h1, h2, h3 = 2 * x3 - 3 * x2 + 1, x3 - 2 * x2 + x, 3 * x2 - 2 * x3, x3 - x2
        o, i = c["o"][k * n:], c["i"][(k + 1) * n:]
        return [h0 * a[j] + h1 * span * o[j] + h2 * b[j] + h3 * span * i[j] for j in range(n)]
    w = ease(c["e"][k], x)
    return [a[j] + (b[j] - a[j]) * w for j in range(n)]


def value(c: dict, t: float) -> float:
    return sample(c, t)[0]


def constant(*v: float) -> dict:
    return {"n": len(v), "t": [0.0], "v": [float(x) for x in v], "e": [1]}
