"""Closed-form choreography shared by the preview and the game.

`bake_*` samples every random choice once, at compile time. `eval_*` is pure: the same plan and time always give the
same pose, at any frame rate. The Luau twins live in runtime/roblox/Flame/VFX/Choreo.luau and Core/Motion math; tests
compare both sides on shared fixtures.
"""
from __future__ import annotations

import functools
import math

import numpy as np

from .curves import sample, value
from .rng import in_cone, stream
from .xform import axis_angle, unit

LN2 = math.log(2)
R = lambda x, n=5: round(float(x), n)


def pair(v) -> tuple[float, float]:
    return (v[0], v[1]) if isinstance(v, (list, tuple)) else (v, v)


# --- ballistic pieces --------------------------------------------------------------------------
def ballistic(v0, accel, drag: float, t: float):
    """Closed-form position offset under constant acceleration and Roblox-style drag (speed halves every 1/drag s)."""
    v0, accel = np.asarray(v0, float), np.asarray(accel, float)
    k = drag * LN2
    if k < 1e-6:
        return v0 * t + accel * (0.5 * t * t)
    e = (1 - math.exp(-k * t)) / k
    return v0 * e + accel * ((t - e) / k)


def bake_debris(layer: dict, seed: int) -> list[dict]:
    rng = stream(seed, layer["id"], "debris")
    direction = unit(layer.get("direction", (0, 1, 0)))
    side = unit(np.cross(direction, (0, 0, 1) if abs(direction[2]) < 0.9 else (1, 0, 0)))
    basis = np.column_stack([side, direction, np.cross(side, direction)])
    lo, hi = layer["sizeRange"]
    out = []
    for i in range(layer["count"]):
        big = 1 - i / max(1, layer["count"])  # importance order: a tier that trims the list keeps the large pieces
        size = lo + (hi - lo) * (0.35 * rng.random() + 0.65 * big**1.5)
        d = basis @ np.array(in_cone(rng, layer.get("spreadDegrees", 60)))
        d = fling(d, direction, layer)
        s0, s1 = pair(layer["speed"])
        speed = (s0 + (s1 - s0) * rng.random()) * (0.75 + 0.5 * (1 - big))
        l0, l1 = pair(layer["lifetimeSeconds"])
        r0, r1 = pair(layer.get("spin", [90, 420]))
        o = d * layer.get("originRadius", 0) * rng.uniform(0.4, 1)
        st = layer.get("stretch", 1.0)
        out.append({"o": [R(x) for x in o], "v": [R(x) for x in d * speed], "d": R(rng.random() * layer.get("staggerSeconds", 0)),
                    "l": R(l0 + (l1 - l0) * rng.random()), "a": [R(x) for x in unit(rng.normal(size=3))],
                    "w": R(math.radians(rng.uniform(r0, r1))),
                    "s": [R(size * rng.uniform(0.7, 1.1)), R(size * rng.uniform(0.6, 1.0) * st), R(size * rng.uniform(0.7, 1.1))],
                    "c": int(rng.integers(0, max(1, len(layer.get("tint", [1])))))})
    return out


def fling(d, direction, layer: dict):
    """An explosion throws things away from itself. A stone that left almost straight up would stop at the top of its way and drop back onto the spot it came from,
    so each one gets a share of its speed along the ground (`outward`, 0 to 1), and it still flies outward while it falls."""
    if direction[1] < 0.9 or layer.get("gravity", 60) <= 0 or layer.get("spreadDegrees", 60) < 30:
        return d
    along, least = math.hypot(d[0], d[2]), 0.30 + 0.32 * layer.get("outward", 0.5)
    if along >= least or along < 1e-6 or d[1] < 0:
        return d
    k = least / along
    return np.array([d[0] * k, math.sqrt(1 - least * least), d[2] * k])


LONGEST_CLIMB = 0.85  # seconds from the throw to the top of the way


def brisk(climb: float) -> float:
    """How much faster a throw has to play so that nothing seems to hang in the air: speeds times k and gravity times k squared leave every stone
    its way and its height, and only the time it takes gets shorter. `climb` = speed upward / gravity of the fastest one."""
    return max(1.0, climb / LONGEST_CLIMB)


PIT = ((0.78, 0.22), (0.55, 0.48), (0.34, 0.75))  # the ledges of a crater: (from this share of its radius outward, the ground lies this share of its depth lower)


def pit_depth(q: float) -> float:
    """How deep the ground lies in a crater, 0..1, at a share of its radius from the middle."""
    if q >= 1:
        return 0.0
    return next((low for out, low in PIT if q >= out), 1.0)


def settle(p: dict, gravity: float, drag: float, floor: float, hole=None, flat=False) -> list:
    """What a thrown stone does after it meets the ground: a few shorter and shorter hops, then rest. Worked out once at compile time;
    each entry is [time, x, y, z, vx, vy, vz, angle, spin, gravity on or off] and starts a plain arc. `hole` is [x, z, radius, depth, seconds
    until it opens]: a stone that comes down there lands on its steps, and one that already lay there falls in when the ground opens.
    `flat`: something thin (a bank note, a plate, a coin): it turns over sideways and just so fast that it comes down on its flat side, never on its edge.
    `flat="long"`: something long that stands along its own Y (a shell case, a splinter): it comes down lying, never on its end."""
    if gravity >= -1e-3:
        return []
    if flat:
        a, _, c = p["a"]
        n = math.hypot(a, c)
        p["a"] = [R(a / n), 0.0, R(c / n)] if n > 1e-3 else [1.0, 0.0, 0.0]
    lift = 0.32 * min(p.get("s", [0, 0, 0]))
    g = np.array([0.0, gravity, 0.0])
    lively = 0.70 + 0.55 * abs(p["a"][0])
    k = drag * LN2

    opens = p["d"] * -1 + (hole[4] if hole is not None and len(hole) > 4 else 0.0)

    def ground(x, z, when):
        low = hole[3] * pit_depth(math.hypot(x - hole[0], z - hole[1]) / max(hole[2], 1e-6)) if hole is not None and when >= opens else 0.0
        return floor + lift - low

    out, t, life = [], 0.0, p["l"]
    P, V, angle, spin = np.asarray(p["o"], float), np.asarray(p["v"], float), 0.0, p["w"]
    first, was_above = True, False
    for _ in range(5):
        def at(u):
            return P + (ballistic(V, g, drag, u) if first else V * u + g * (0.5 * u * u))
        u, step, hit = 0.0, 1 / 60, None
        while t + u < life:
            q = at(u)
            above = q[1] >= ground(q[0], q[2], t + u)
            if above:
                was_above = True
            elif was_above and u > 0:
                a, b = u - step, u
                for _ in range(14):
                    m = (a + b) / 2
                    q = at(m)
                    a, b = (m, b) if q[1] >= ground(q[0], q[2], t + m) else (a, m)
                hit = a
                break
            u += step
        if hit is None:
            break
        free = spin
        if flat and hit < 0.04:  # it starts on the ground: no time to turn before it touches
            spin = 0.0
            if first:
                p["w"] = 0.0
            else:
                out[-1][8] = 0.0
        elif flat:  # whole and half turns only: an odd number of halves also turns the things this way and that
            half = round(spin * hit / math.pi)
            if flat == "long":
                half = math.floor(spin * hit / math.pi) + 0.5 if first else half
            else:
                half += half % 2 == 0 if first else 0
            spin = math.pi * half / hit
            if first:
                p["w"] = R(spin)
            else:
                out[-1][8] = R(spin)
            free = spin
        q = at(hit)
        if first:
            e = math.exp(-k * hit)
            W = V * e + (g * ((1 - e) / k) if k > 1e-6 else g * hit)
        else:
            W = V + g * hit
        t, angle = t + hit, angle + spin * hit
        up = -W[1] * 0.40 * lively
        P = np.array([q[0], max(q[1], ground(q[0], q[2], t)), q[2]])
        first, was_above = False, True
        if up < -gravity * 0.045 or len(out) == 3:
            out.append([R(t), *(R(x) for x in P), 0, 0, 0, R(angle), 0, 0])
            break
        V, spin = np.array([W[0] * 0.55, up, W[2] * 0.55]), free * 0.62
        out.append([R(t), *(R(x) for x in P), *(R(x) for x in V), R(angle), R(spin), 1])
    if out and not out[-1][9] and hole is not None and out[-1][0] < opens < life:  # it lay there when the ground opened under it
        bottom = ground(P[0], P[2], opens)
        if bottom < P[1] - 1e-3:
            fall, turn = math.sqrt(2 * (P[1] - bottom) / -gravity), p["w"] * 0.4
            out.append([R(opens), *(R(x) for x in P), 0, 0, 0, R(angle), R(turn), 1])
            if opens + fall < life:
                out.append([R(opens + fall), R(P[0]), R(bottom), R(P[2]), 0, 0, 0, R(angle + turn * fall), 0, 0])
    return out


ENDINGS = ("shrink", "melt", "sink")


def lying(p: dict, up=(0, 1, 0)) -> list | None:
    """[which of its own axes points up, how high its middle lies over the ground] for a piece that comes to rest, or None."""
    if not p.get("b") or p["b"][-1][9]:
        return None
    up = np.abs(np.asarray(up, float) @ axis_angle(p["a"], p["b"][-1][7]))
    return [int(np.argmax(up)), R(0.32 * min(p.get("s", [0, 0, 0])))]


def leave(p: dict, ending: str, k: float) -> tuple[np.ndarray, float]:
    """How a piece goes: (its size along its own three axes, how far it sinks) when a share k of its last moment is left. In the air it shrinks away. On the ground
    ice melts: it slumps, runs out wide and is gone. Stone sinks into the ground. Everything else shrinks down onto the ground, never in the air over it."""
    e = p.get("e")
    if k >= 1 or not e:
        return np.full(3, k if k < 1 else 1.0), 0.0
    u = 1 - k
    if ending == "melt":
        size = np.full(3, (1 + 0.45 * u) * min(1.0, k / 0.25))
        size[e[0]] = max(0.02, k**1.7)
        return size, e[1] * (1 - k**1.7)
    if ending == "sink":
        return np.full(3, 1 - 0.25 * u), u * u * (e[1] + 0.7 * max(p["s"]))
    return np.full(3, k), e[1] * u


def own(layer: dict, t: float) -> float:
    """The layer's own clock at scene time t. While a layer is held (`hold`: scene time, seconds) its clock stands still."""
    return t - sum(min(max(t - a, 0.0), d) for a, d in layer.get("hold") or ())


def wall(layer: dict, t: float) -> float:
    """The scene time at which the layer's own clock shows t."""
    for a, d in layer.get("hold") or ():
        if t > a:
            t += d
    return t


def alive(layer: dict, t: float) -> bool:
    return layer["start"] <= t and own(layer, t) < layer["finish"]


def cell(plan: dict, t: float) -> tuple[float, float, float] | None:
    """Which picture of a flipbook a surface shows at time t: (share of the sheet, left, top). None for a picture that does not move."""
    g = plan.get("cells")
    if not g:
        return None
    n, q = g * g, value(plan["tracks"]["play"], t)
    k = max(0, min(n - 1, int(q * n + 1e-6))) if q <= 1 else int(math.floor(q * n + 1e-6)) % n
    return 1 / g, k % g / g, k // g / g


def clear(far: float, size: float) -> float:
    """How large a loose stone may be this close to the lens: one that would hide the picture shrinks away before it does."""
    return min(1.0, max(0.0, (far / max(size, 1e-6) - 0.9) / 2.0))


def eval_piece(p: dict, plan: dict, age: float) -> tuple[np.ndarray, np.ndarray, float, np.ndarray] | None:
    """Local position, rotation, what is left of its time to go (1..0) and its size (three shares) for one ballistic piece. None while waiting or finished."""
    t = age - p["d"]
    if t < 0 or t >= p["l"]:
        return None
    up = np.asarray(plan.get("up", (0, 1, 0)), float)  # which way is up for a piece of a thing that stands turned
    pos = np.asarray(p["o"], float) + ballistic(p["v"], up * plan["gravity"], plan["drag"], t)
    spin = p["w"] * t
    b = p.get("b")
    if b and t >= b[0][0]:
        s = next(s for s in reversed(b) if s[0] <= t)
        u = t - s[0]
        pos = np.array(s[1:4]) + np.array(s[4:7]) * u + up * (0.5 * plan["gravity"] * s[9] * u * u)
        spin = s[7] + s[8] * u
    elif plan.get("floor") is not None and pos[1] < plan["floor"]:
        pos[1] = plan["floor"]  # cheap ground response: rest on the plane, no collision query
    f = plan["fade"] * p["l"]
    k = min(1.0, (p["l"] - t) / f) if f > 0 else 1.0
    size, low = leave(p, plan.get("ending", "shrink"), k)
    return pos - up * low, axis_angle(p["a"], spin), k, size


def half_pose(p: dict, plan: dict, t: float) -> tuple[np.ndarray, np.ndarray]:
    """Where a whole half of a cut solid has moved to. Pieces ride with their half before and after they break off."""
    c, h = plan["tracks"], p.get("h", 1)
    return np.array(plan["normal"]) * h * value(c["open"], t), axis_angle(plan["hingeAxis"], math.radians(h * value(c["hinge"], t)))


# --- orbit -----------------------------------------------------------------------------------------
def bake_orbit(layer: dict, seed: int) -> list[dict]:
    rng = stream(seed, layer["id"], "orbit")
    n = layer["count"]
    r0, r1 = layer["radiusRange"]
    s0, s1 = layer["sizeRange"]
    d0, d1 = layer.get("delayRange", [0, 0.6])
    w0, w1 = layer.get("angularSpread", [0.85, 1.2])
    t0, t1 = pair(layer.get("tumble", [40, 200]))
    drop, spread = layer.get("groundDrop", -7), layer.get("groundSpread", 0.0)
    out = []
    for i in range(n):
        big = 1 - i / n
        size = s0 + (s1 - s0) * (0.25 * rng.random() + 0.75 * big**2)
        q = (size - s0) / max(1e-6, s1 - s0)
        r = r0 + (r1 - r0) * math.sqrt(rng.random())
        a = (i * 0.381966 + rng.uniform(-0.06, 0.06)) % 1 * 2 * math.pi  # golden-angle spacing avoids clumps
        ga = a + rng.uniform(-0.5, 0.5)
        gr = r + rng.uniform(0, spread)
        out.append({"r": R(r), "a": R(a), "h": R(rng.normal(0, 0.5) * layer.get("heightJitter", 0.6)),
                    "d": R(d0 + (d1 - d0) * (0.65 * q + 0.35 * rng.random())),  # heavier pieces answer later
                    "w": R(w1 - (w1 - w0) * (0.7 * q + 0.3 * rng.random())),
                    "g": [R(gr * math.cos(ga)), R(drop + size * 0.4), R(gr * math.sin(ga))],
                    "x": [R(v) for v in unit(rng.normal(size=3))], "t": R(math.radians(rng.uniform(t0, t1))),
                    "s": [R(size * rng.uniform(0.75, 1.15)), R(size * rng.uniform(0.6, 1.0) * layer.get("stretch", 1.0)), R(size * rng.uniform(0.75, 1.15))],
                    "c": int(rng.integers(0, max(1, len(layer.get("tint", [1])))))})
    return out


def eval_orbit(p: dict, plan: dict, t: float, roll: float = 0.0):
    """Lift from the ground, orbit in the tilted plane, fall inward. Returns (position, rotation, scale)."""
    c = plan["tracks"]
    te = t - p["d"] * value(c["lag"], t)
    lift, rad, ang = value(c["lift"], te), value(c["radius"], te), math.radians(value(c["angle"], te))
    r = p["r"] * rad
    th = p["a"] + roll + ang * p["w"]
    h = p["h"] * min(1.0, rad)
    orbit = plan["plane"] @ np.array([r * math.cos(th), h, r * math.sin(th)])
    g = p["g"]
    cr, sr = math.cos(roll), math.sin(roll)
    ground = np.array([g[0] * cr - g[2] * sr, g[1], g[0] * sr + g[2] * cr])
    pos = ground + (orbit - ground) * lift
    v = plan["vanish"]
    d = float(np.linalg.norm(pos))
    scale = 1.0 if v <= 0 else max(0.0, min(1.0, (d - v * 0.6) / (v * 0.6)))
    return pos, axis_angle(p["x"], p["t"] * (te - plan["start"]) * min(1.0, lift * 2)), scale


# --- lightning ----------------------------------------------------------------------------------------
def bake_bolt(layer: dict, seed: int) -> list[dict]:
    """Bolt shapes in a unit frame: u runs 0..1 from source to target, x/y are sideways offsets as a fraction of length.

    Several related variants let a restrike change shape without rebuilding random bolts every frame.
    """
    n = layer.get("segments", 14)
    rough, scales = layer.get("roughness", 0.35), layer.get("scales", 4)
    out = []
    for variant in range(layer.get("variants", 3)):
        rng = stream(seed, layer["id"], "bolt", str(variant))
        base = stream(seed, layer["id"], "bolt-base")

        def path(count, amp, r, shared):
            u = np.linspace(0, 1, count + 1)
            off = np.zeros((count + 1, 2))
            for o in range(scales):
                k = 2 ** (o + 1)
                knots = (shared if o < 1 else r).normal(size=(k + 1, 2))
                knots[0] = knots[-1] = 0
                pos = u * k
                i = np.minimum(k - 1, pos.astype(int))
                f = (pos - i)[:, None]
                off += (knots[i] * (1 - f) + knots[i + 1] * f) * amp * 0.62**o
            off *= (np.minimum(1, np.minimum(u, 1 - u) * 6))[:, None]  # exact endpoints, coherent middle
            return u, off

        u, off = path(n, rough * 0.16, rng, base)
        off[:, 0] += layer.get("bow", 0.0) * np.sin(np.pi * u) * 0.5
        lines = [{"u": u, "o": off, "w0": 1.0, "w1": 0.45, "f": 0.0, "depth": 0}]
        budget = layer.get("branches", 3)
        frontier = [(lines[0], 1.0)]
        for depth in range(1, layer.get("branchDepth", 1) + 1):
            nxt = []
            for parent, plen in frontier:
                want = budget if depth == 1 else int(rng.integers(0, 2))
                for _ in range(want):
                    pn = len(parent["u"]) - 1
                    at = int(rng.integers(max(1, pn // 6), max(2, int(pn * 0.8))))
                    length = plen * layer.get("branchLength", 0.35) * rng.uniform(0.6, 1.15)
                    seg = max(2, int(n * length))
                    ang = math.radians(layer.get("branchAngleDegrees", 38)) * rng.uniform(0.5, 1.1)
                    az = rng.uniform(0, 2 * math.pi)
                    bu, bo = path(seg, rough * 0.16 * length, rng, rng)
                    s = bu * length
                    pull = layer.get("attraction", 0.4) * bu * 0.5
                    side = np.sin(ang) * s * (1 - pull)
                    b = {"u": np.minimum(0.99, parent["u"][at] + np.cos(ang) * s),
                         "o": parent["o"][at] + np.stack([math.cos(az) * side, math.sin(az) * side], 1) + bo * 0.8,
                         "w0": 0.55 * parent["w0"], "w1": 0.06, "f": float(parent["f"] + (1 - parent["f"]) * parent["u"][at]), "depth": depth}
                    lines.append(b)
                    nxt.append((b, length))
            frontier = nxt
        out.append([{"p": [R(x) for a, (x, y) in zip(l["u"], l["o"]) for x in (a, x, y)], "w0": R(l["w0"]), "w1": R(l["w1"]),
                     "f": R(l["f"])} for l in lines])
    return out


def halo_end(k: int, n: int) -> float:
    """The glow round a bolt runs out to nothing at both ends, or it stops in the air like a cut-off strip. `k` from 0."""
    return 1.0 if n < 3 else min(1.0, 6.0 * min(k, n - 1 - k) / (n - 1))


def bolt_frame(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return None
    d = d / L
    ref = np.array([0.0, 1, 0]) if abs(d[1]) < 0.95 else np.array([1.0, 0, 0])
    x = unit(np.cross(d, ref))
    return a, d, x, np.cross(d, x), L


def eval_bolt(line: dict, frame, roll: float, reveal: float):
    """World points and widths for one line, trimmed to how far the strike has travelled."""
    a, d, x, y, L = frame
    c, s = math.cos(roll), math.sin(roll)
    P = np.asarray(line["p"]).reshape(-1, 3)
    n = len(P)
    grow = 1.0 if reveal >= 1 else max(0.0, min(1.0, (reveal - line["f"]) / max(0.05, 1 - line["f"])))
    pts, w = [], []
    last = grow * (n - 1)
    for i in range(n):
        q = min(i, last)
        j = min(n - 2, int(q))
        f = q - j
        u, ox, oy = P[j] + (P[j + 1] - P[j]) * f
        rx, ry = ox * c - oy * s, ox * s + oy * c
        pts.append(a + d * (u * L) + (x * rx + y * ry) * L)
        w.append(line["w0"] + (line["w1"] - line["w0"]) * (q / (n - 1)))
    return np.array(pts), w, grow


# --- strands and rivers: textures that run along a thread or lie where something went ------------------------
def eval_strand(plan: dict, t: float, a, b, n: int | None = None) -> list[dict]:
    """A living thread between two places: [{p (n+1,3) nodes, u 0..1 along the thread, w its width there, o its opacity}]. One run while it is
    whole, two once it is cut (`loose` > 0): each half whips back to its own end."""
    fr = bolt_frame(a, b)
    if fr is None:
        return []
    A, d, x, y, L = fr
    c, n = plan["tracks"], n or plan["pieces"]
    grown, loose, wide = value(c["reveal"], t), value(c["loose"], t), value(c["width"], t)
    if grown <= 0 or loose >= 1:
        return []
    sag, pluck, away, age = value(c["sag"], t), value(c["pluck"], t), plan["phase"] * 2 * math.pi, t - plan["start"]
    (r, turns, speed), (w0, w1), (p0, p1) = plan["spiral"], plan["taper"], plan["point"]
    beat, up = age * plan["swayRate"] * 2 * math.pi + away, np.array([0, 1.0, 0])

    def at(u):
        s = np.sin(np.pi * u)
        e, g = np.minimum(1, np.minimum(6 * u, 6 * (1 - u))) * r, 2 * math.pi * (turns * u + speed * age) + away
        ox = plan["sway"] * s * np.sin(beat + 3.1 * u) + plan["bow"] * s + pluck * np.sin(2 * np.pi * u) * math.sin(age * 138) + e * np.cos(g)
        oy = plan["sway"] * 0.7 * s * np.sin(1.37 * beat + 2 + 4.3 * u) + pluck * 0.6 * np.sin(3 * np.pi * u) * math.sin(age * 171 + 1) + e * np.sin(g)
        return A + d * (u * L)[:, None] + x * ox[:, None] + y * oy[:, None] - up * (sag * 4 * u * (1 - u))[:, None]

    def thick(u):
        tip = np.sqrt(np.clip(u / max(p0, 1e-6), 0, 1) * np.clip((1 - u) / max(p1, 1e-6), 0, 1)) if p0 or p1 else 1.0
        return tip * wide * (w0 + (w1 - w0) * u) * (1 + plan["flare"] * (np.exp(-9 * u) + np.exp(-9 * (1 - u))))
    q = np.linspace(0, 1, n + 1)
    if loose <= 0:
        u = q * min(1.0, grown)
        return [{"p": at(u), "u": u, "w": thick(u), "o": np.ones(n + 1)}]
    out, cut = [], plan["cutAt"]
    for k, (end, home, long) in enumerate(((0.0, A, cut * L), (1.0, A + d * L, (1 - cut) * L))):
        u = end + (cut - end) * q
        whip, g = 1.0 * long * loose * (1 - loose) * q ** 1.5, 5 * q - 9 * loose + away + 2 * k
        P = home + (at(u) - home) * (1 - 0.82 * loose) + x * (whip * np.sin(g))[:, None] + y * (whip * np.cos(g))[:, None] - up * (0.5 * long * loose * loose * q ** 1.5)[:, None]
        out.append({"p": P, "u": u, "w": thick(u) * (1 - 0.6 * loose * q), "o": np.full(n + 1, 1 - loose ** 3)})
    return out


def river_step(plan: dict) -> float:
    """Seconds between two places a river is laid at. What is painted quickly and burns long gets its places close together, or its bends would be a few straight slabs."""
    return max(0.006, min(plan["life"], plan["stop"] - plan["start"]) / plan["pieces"])


def river_drift(plan: dict, k: float, age: float) -> np.ndarray:
    """How far place number k of a river has wandered from where it was laid, `age` seconds after."""
    s, (dx, dy, dz) = plan["sway"] * min(1.0, max(0.0, age / plan["life"])), plan["drift"]
    return np.array([dx * age + s * math.sin(1.7 * k + 7 * age), dy * age + 0.6 * s * math.sin(2.3 * k + 1 + 6 * age), dz * age + s * math.cos(1.9 * k + 8 * age)])


def river_tip(plan: dict, born):
    """How wide a river is at a place laid at moment `born`: with a `tip` it runs out to a point where it stopped, instead of ending like cut tape."""
    if not plan.get("tip"):
        return 1.0
    x = np.clip((plan["stop"] - np.asarray(born, float)) / plan["tip"], 0, 1)
    return 0.03 + 0.97 * x * (2 - x)


def tangents(p: np.ndarray) -> np.ndarray:
    """Which way a curve through nodes leaves each of them, never longer than the shorter neighbour, so that it cannot loop."""
    d = np.diff(p, axis=0)
    m = np.concatenate([d[:1], (d[:-1] + d[1:]) / 2, d[-1:]])
    l = np.linalg.norm(d, axis=1)
    most = np.concatenate([l[:1], np.minimum(l[:-1], l[1:]), l[-1:]])
    return m * np.minimum(1, most / np.maximum(np.linalg.norm(m, axis=1), 1e-9))[:, None]


def through(p, *rows, steps: int = 5):
    """A smooth curve through nodes, the same cubics a beam draws between them, and whatever else the nodes carry (n, or n x k) in between."""
    p = np.asarray(p, float)
    m, f = tangents(p), np.linspace(0, 1, steps, endpoint=False)[None, :, None]
    a, b, ma, mb = p[:-1, None], p[1:, None], m[:-1, None], m[1:, None]
    P = (2 * f ** 3 - 3 * f ** 2 + 1) * a + (f ** 3 - 2 * f ** 2 + f) * ma + (3 * f ** 2 - 2 * f ** 3) * b + (f ** 3 - f ** 2) * mb
    out = [np.concatenate([P.reshape(-1, 3), p[-1:]])]
    for v in rows:
        v = np.asarray(v, float)
        w = v.reshape(len(v), 1, -1)
        out.append(np.concatenate([(w[:-1] + (w[1:] - w[:-1]) * f).reshape(-1, w.shape[2]), w[-1]]).reshape(-1, *v.shape[1:]))
    return out


# --- ribbon -----------------------------------------------------------------------------------------------
def eval_ribbon(plan: dict, t: float):
    """Two half-strips sharing their split edge. Returns positions[strip][i][j], and matching UVs, in local space.

    The centreline is integrated from bend angles, so it is arc-length parametrized and its frame can never flip.
    Before the tear both halves meet exactly at v = 0.5, so the first separated frame matches the last whole one.
    """
    c, n, m = plan["tracks"], plan["segments"], plan["across"]
    g = lambda k: value(c[k], t)
    ph, L = g("shapePhase"), plan["length"] * max(1e-3, g("reveal"))
    ds = L / n
    curl, roll, twist = math.radians(g("curl")), math.radians(g("roll")), math.radians(g("twist"))
    width, flow, tear = g("width"), g("flow"), g("tear")
    drift = np.array(sample(c["drift"], t))
    wave, sway = math.radians(plan["wave"]), math.radians(plan["sway"])
    k = 2 * math.pi * plan["waves"]
    T0 = unit(plan["heading"])
    side0 = np.cross(T0, (0, 1, 0))
    side0 = unit(side0) if np.linalg.norm(side0) > 1e-3 else np.array([1.0, 0, 0])
    F0 = axis_angle(T0, roll) @ np.column_stack([side0, np.cross(side0, T0), T0])  # columns: side, normal, tangent
    pos = np.zeros(3)
    prev_p = prev_y = 0.0
    P, UV = [[], []], [[], []]
    rot = F0
    for i in range(n + 1):
        u = i / n
        env = min(1.0, u * 3.0)
        pitch = curl * u ** (1 + plan["curlBias"]) + wave * env * math.sin(k * u - ph) + 0.35 * wave * env * math.sin(1.7 * k * u - 1.4 * ph + 1.1)
        yaw = sway * env * math.sin(0.6 * k * u - 0.7 * ph + 0.6)
        if i > 0:
            rot = rot @ axis_angle((1, 0, 0), pitch - prev_p) @ axis_angle((0, 1, 0), yaw - prev_y)
            pos = pos + rot[:, 2] * ds
        prev_p, prev_y = pitch, yaw
        fr = rot @ axis_angle((0, 0, 1), twist * u)
        w = width * (1 - plan["taper"] * u**2) * min(1.0, 0.35 + 3.2 * u)
        # The tear opens at the tip and runs back toward the anchor.
        open_ = max(0.0, min(1.0, (u - (1 - tear)) / 0.35)) if tear < 1 else min(1.0, 0.25 + u) * min(1.0, tear)
        open_ = open_ * open_ * (3 - 2 * open_) if open_ < 1 else 1.0
        if tear > 1:
            open_ *= 1 + (tear - 1)
        for s in (0, 1):
            sg = -1 if s == 0 else 1
            tw = axis_angle((0, 0, 1), sg * math.radians(plan["tearTwist"]) * open_ * u)
            pivot = np.array([sg * 0.25 * w, 0, 0])
            off = np.array([sg * plan["tearGap"] * open_ * (0.4 + u), sg * plan["tearGap"] * 0.45 * open_ * u, 0])
            row, uvr = [], []
            for j in range(m + 1):
                v = (j / m) * 0.5 + 0.5 * s
                rip = plan["ripple"] * env * math.sin(2 * math.pi * (plan["ripples"] * u + 1.5 * v) - 2.3 * ph) * abs(2 * v - 1)
                q = np.array([(v - 0.5) * w, rip, 0.0])
                q = pivot + tw @ (q - pivot) + off
                row.append(pos + drift * u + fr @ q)
                uvr.append((u * plan["tiles"] + flow, v))
            P[s].append(row)
            UV[s].append(uvr)
    return np.array(P), np.array(UV)


# --- chain -------------------------------------------------------------------------------------------------
def eval_chain(plan: dict, t: float, a, b):
    """Links from source to a ring around the target. Returns [(position, tangent, roll, visible)]."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    c, n = plan["tracks"], plan["links"]
    reveal, slack, tight, scat = (value(c[k], t) for k in ("reveal", "slack", "tighten", "scatter"))
    R0 = plan["ringRadius"] * tight
    flat = np.array([a[0] - b[0], 0, a[2] - b[2]])
    back = unit(flat) if np.linalg.norm(flat) > 1e-3 else np.array([0.0, 0, 1])
    side = np.cross((0, 1, 0), back)
    entry = b + back * R0
    share = plan["ringShare"]
    L = float(np.linalg.norm(entry - a))

    def at(s):
        if s <= 1 - share:
            q = s / (1 - share)
            p = a + (entry - a) * q
            bow = math.sin(math.pi * q)
            return p + side * plan["arc"] * bow * min(1.0, slack) + np.array([0, -0.12 * L * slack * bow, 0])
        q = (s - 1 + share) / share
        th = 2 * math.pi * plan["ringTurns"] * q
        return b + (back * math.cos(th) + side * math.sin(th)) * R0 + np.array([0, 0.25 * R0 * (q - 0.5), 0])

    out = []
    for i in range(n):
        s = (i + 0.5) / n
        head = min(1.0, reveal)
        x = s * head
        p, q = at(x), at(min(1.0, x + 0.4 / n))
        tan = unit(q - p) if np.linalg.norm(q - p) > 1e-6 else back
        k = plan["scatterDirs"][i]
        p = p + np.array(k[:3]) * scat * k[3] + np.array([0, -9.0 * scat * scat * k[3], 0])
        out.append((p, tan, (i % 2) * math.pi / 2 + k[3] * scat * 4, reveal > 1e-3))
    return out


def bake_scatter(layer: dict, seed: int) -> list[list[float]]:
    rng = stream(seed, layer["id"], "scatter")
    return [[*(R(x) for x in unit(rng.normal(size=3) + np.array([0, 0.6, 0]))), R(rng.uniform(0.6, 2.4))] for _ in range(layer["links"])]


# --- camera ---------------------------------------------------------------------------------------------------
SHAKE = ((13.1, 0.0, 0.55), (21.7, 1.9, 0.30), (34.3, 4.1, 0.15))


def shake_turn(t: float, amp: float) -> tuple[float, float]:
    """Pitch and yaw in degrees: a hit that turns the lens is felt at any distance, a hit that moves it is not."""
    s = lambda k: sum(w * math.sin(1.35 * f * t * 2 * math.pi / 3 + 1.7 * p + k * 2.4) for f, p, w in SHAKE)
    return amp * s(3), amp * s(4)


def handheld(t: float, amp: float) -> tuple[float, float, float]:
    """Slow drift in degrees (pitch, yaw, roll): the camera is held by someone, so no shot is ever dead still."""
    w = 2 * math.pi
    return (amp * (0.55 * math.sin(w * 0.31 * t + 0.4) + 0.30 * math.sin(w * 0.83 * t + 1.7)), amp * (0.60 * math.sin(w * 0.23 * t + 2.1) + 0.28 * math.sin(w * 0.71 * t + 0.3)),
            amp * (0.50 * math.sin(w * 0.19 * t + 4.0) + 0.20 * math.sin(w * 0.57 * t + 1.1)))


def shake_offset(t: float, amp: float) -> tuple[float, float, float]:
    """Deterministic, continuous and zero-mean. x/y are studs, z is roll in degrees."""
    s = lambda k: sum(w * math.sin(f * t * 2 * math.pi / 3 + p + k * 2.4) for f, p, w in SHAKE)
    return amp * s(0), amp * s(1), amp * 0.8 * s(2)


# --- surface ---------------------------------------------------------------------------------------------------
# A sheet with real width and length. Three controls never touch each other: SHAPE (pose, folds, tension), PAINT (the
# picture is pinned to rest coordinates; only the accent image travels) and SEPARATION (prepared patches).
SEAM = ((23.0, 7.0, 1.0), (41.0, -19.0, 0.6), (5.0, 67.0, 0.45), (97.0, 31.0, 0.28), (-61.0, 113.0, 0.2))


def rail_weights(x, n: int) -> np.ndarray:
    """Catmull-Rom weights of n evenly spaced control points at x in 0..1. Ends continue in a straight line."""
    x = np.asarray(x, float)
    q = np.clip(x, 0, 1) * (n - 1)
    i = np.minimum(n - 2, q.astype(int))
    f = q - i
    w = np.zeros((len(x), n + 2))
    r = np.arange(len(x))
    for k, c in enumerate(((-f + 2 * f**2 - f**3) / 2, (2 - 5 * f**2 + 3 * f**3) / 2, (f + 4 * f**2 - 3 * f**3) / 2, (-f**2 + f**3) / 2)):
        w[r, i + k] += c
    out = w[:, 1:-1].copy()  # the phantom ends are 2*p0 - p1
    out[:, 0] += 2 * w[:, 0]
    out[:, 1] -= w[:, 0]
    out[:, -1] += 2 * w[:, -1]
    out[:, -2] -= w[:, -1]
    return out


def seam_noise(u, v, phases) -> np.ndarray:
    return sum(a * np.sin(p * u + q * v + s) for (p, q, a), s in zip(SEAM, phases)) / 2.5


def seam_distance(plan: dict, u, v) -> np.ndarray:
    """Per patch: how far inside its own torn outline a rest coordinate lies. Exactly one patch is positive anywhere."""
    s = plan["seams"]
    k = s["roughness"]
    uu, vv = u + k * seam_noise(u, v, s["phases"][:5]), v + k * seam_noise(v, u, s["phases"][5:])
    d = np.array([np.hypot((uu - p["at"][0]) * s["stretch"][0], (vv - p["at"][1]) * s["stretch"][1]) for p in plan["patches"]])
    out = np.empty_like(d)
    for i in range(len(d)):
        out[i] = (np.delete(d, i, 0).min(0) - d[i]) / 2 if len(d) > 1 else 1.0
    return out


def ease_in_time(tau, soft=0.22):
    """Seconds of motion after a release. Starts with zero speed, then approaches real time."""
    return tau * tau / (tau + soft)


def surface_parent(plan: dict, t: float, u, v) -> tuple[np.ndarray, np.ndarray]:
    """Points of the uncut sheet on a u by v grid, and the 0..1 strain at each."""
    c, s = plan["tracks"], plan
    rows, cols = plan["rails"]
    L = np.array(sample(c["pose"], t)).reshape(rows, cols, 3)
    A, B = rail_weights(u, cols), rail_weights(v, rows)
    P = np.einsum("ic,jr,rcx->ijx", A, B, L)
    spread, ph, tension = value(c["spread"], t), value(c["shapePhase"], t), value(c["tension"], t)
    U, V = np.meshgrid(u, v, indexing="ij")
    if spread < 1:
        mid = np.einsum("ic,r,rcx->ix", A, rail_weights([0.5], rows)[0], L)[:, None]
        w = spread ** (1 + 0.9 * np.sin(np.pi * (1.3 * U + 0.2)) ** 2)
        P = mid + (P - mid) * w[..., None]
    env = np.full(U.shape, 0.15 + 0.85 * min(1.0, spread))
    for pu, pv, r in s["pins"]:
        env = env * (1 - np.exp(-((U - pu) ** 2 + (V - pv) ** 2) / (r * r)))
    env = env * (1 - 0.55 * min(1.0, tension))
    for f in s["folds"]:
        x = 2 * math.pi * (f["along"] * U + f["across"] * V + f["skew"] * U * V - f["speed"] * ph + f["phase"])
        P = P + (f["amount"] * env * np.sin(x + f["sharp"] * np.sin(x)))[..., None] * np.array(f["direction"])
    strain = np.zeros(U.shape)
    if "strain" in s and tension > 0:
        q = s["strain"]
        a, b = np.array(q["from"], float), np.array(q["to"], float)
        d = b - a
        x = ((U - a[0]) * d[0] + (V - a[1]) * d[1]) / float(d @ d)
        kink = 0.035 * np.sin(17 * x + 1.3) + 0.02 * np.sin(43 * x)
        y = ((U - a[0]) * d[1] - (V - a[1]) * d[0]) / math.sqrt(float(d @ d)) + kink
        g = np.clip(tension * 1.35 - np.clip(x, 0, 1), 0, 0.35) / 0.35
        strain = np.exp(-((y / q["width"]) ** 2)) * g * g * (3 - 2 * g)
        P = P + strain[..., None] * np.array(q["lift"])
    return P, strain


def eval_surface(plan: dict, t: float, u, v, patch: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """The whole sheet, or one torn patch. A patch is the same moving sheet plus an offset that starts at zero with zero
    speed, so position, direction and velocity all match across the break."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    P, strain = surface_parent(plan, t, u, v)
    if patch is None:
        return P, strain
    p = plan["patches"][patch]
    U, V = np.meshgrid(u, v, indexing="ij")
    tau = np.maximum(0.0, t - p["release"] - p["delay"] * np.hypot(U - p["from"][0], V - p["from"][1]))
    if p.get("settle"):  # drifts to a stop instead of on forever
        tau = p["settle"] * (1 - np.exp(-tau / p["settle"]))
    s = ease_in_time(tau)
    centre = surface_parent(plan, t, [p["at"][0]], [p["at"][1]])[0][0, 0]
    a = np.radians(p["spin"]) * s * (1 + p["peel"] * np.hypot(U - p["at"][0], V - p["at"][1]))
    k = np.array(p["axis"])
    q = P - centre
    ca, sa = np.cos(a)[..., None], np.sin(a)[..., None]
    q = q * ca + np.cross(k, q) * sa + k * (q @ k)[..., None] * (1 - ca)
    P = centre + q + s[..., None] * np.array(p["drift"])
    if "pull" in p:
        w = np.clip((tau - p["pull"]["after"]) / p["pull"]["seconds"], 0, 1)
        w = (w * w * (3 - 2 * w))[..., None]
        P = P + (np.array(p["pull"]["to"]) - P) * w * 0.985
    return P, strain


def patch_wear(p: dict, t: float) -> tuple[float, float]:
    """(erosion of the torn outline 0..1, opacity) of one patch."""
    a, b = p["fade"]
    x = max(0.0, min(1.0, (t - p["release"] - a) / max(1e-3, b - a)))
    return x, 1 - max(0.0, (x - 0.7) / 0.3)


def patch_bounds(plan: dict) -> None:
    """Store the rest rectangle each patch occupies, so a patch only carries its own part of the grid."""
    g = np.linspace(0, 1, 161)
    U, V = np.meshgrid(g, g, indexing="ij")
    d = seam_distance(plan, U, V)
    for p, own in zip(plan["patches"], d):
        i, j = np.nonzero(own > -0.02)
        p["bounds"] = [R(g[i.min()]), R(g[i.max()]), R(g[j.min()]), R(g[j.max()])] if len(i) else [0, 1, 0, 1]


# --- swarms: thousands of flecks that hold a shape, fly apart, wind into ropes and become the next shape ---------------
PACK = "".join(chr(c) for c in range(35, 127) if c != 92)  # 91 signs that need no escaping in JSON or Luau; two of them hold 0..8280
UNPACK = np.full(128, -1)
UNPACK[[ord(c) for c in PACK]] = np.arange(91)
BODY = ("Neck", "Waist", "Root", "LeftShoulder", "LeftElbow", "LeftWrist", "RightShoulder", "RightElbow", "RightWrist", "LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle")
SWARM_BITS = 7  # what each fleck was dealt: its turn, two phases, its size, and the way it is thrown


def pack(v) -> str:
    """Numbers from 0 to 1 as text, two signs each: ten thousand of them fit where JSON would need a hundred kilobytes."""
    q = np.clip(np.round(np.asarray(v, float).reshape(-1) * 8280), 0, 8280).astype(int)
    a = np.frombuffer(PACK.encode(), np.uint8)
    return np.stack([a[q // 91], a[q % 91]], 1).tobytes().decode()


@functools.lru_cache(256)
def unpack(text: str, width: int = 1) -> np.ndarray:
    q = UNPACK[np.frombuffer(text.encode(), np.uint8)].reshape(-1, 2)
    return ((q[:, 0] * 91 + q[:, 1]) / 8280).reshape(-1, width)


def _held(plan: dict, k: int, t: float, frame, figure) -> tuple[np.ndarray, np.ndarray]:
    """Where every fleck sits once it has arrived at stop k, at time t, and the middle of that shape."""
    at, bits = plan["keys"][k], unpack(plan["bits"], SWARM_BITS)
    f = plan["forms"][at["form"]]
    kind, age = f["kind"], t - at["t"]
    if kind == "scatter":
        P, mid = _held(plan, k - 1, t, frame, figure) if k else (np.tile(frame.p, (len(bits), 1)), frame.p)
        away = P - mid
        far = np.linalg.norm(away, axis=1, keepdims=True)
        d = 2 * bits[:, 4:7] - 1 + f["out"] * away / np.maximum(far, 1e-6)
        d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * (f["reach"] * (0.15 + 0.85 * bits[:, 3:4]))
        d[:, 1] += f["lift"] - 0.5 * f["fall"] * max(0.0, age) ** 2
        return P + d, mid
    own = np.array(f["low"]) + unpack(f["pts"], 3) * np.array(f["span"])
    if kind == "body":
        rig, J = figure(f["binding"], t), UNPACK[np.frombuffer(f["part"].encode(), np.uint8)]
        P = np.empty_like(own)
        for j in range(len(BODY)):
            m = J == j
            if m.any():
                cf, size = rig[BODY[j]]
                P[m] = own[m] * np.asarray(size, float) @ cf.r.T + cf.p
        return P, rig["Waist"][0].p
    if kind == "along":
        q, L = own, f["table"]["step"] * (f["table"]["count"] - 1)
        s = value(plan["tracks"]["travel"], t) - q[:, 0]
        if f["wrap"]:
            s = np.mod(s, L)
        p, F = path_frames(f["table"], s)
        wag = f["sway"] * np.clip(q[:, 0] / max(f["length"], 1e-6), 0, 1) * np.sin(2 * math.pi * (f["waves"] * q[:, 0] / max(f["length"], 1e-6) - f["speed"] * age))
        P = p + F[:, :, 0] * (q[:, 1] + wag)[:, None] + F[:, :, 1] * q[:, 2:3]
        m = path_frames(f["table"], [value(plan["tracks"]["travel"], t) - f["length"] / 2 if not f["wrap"] else L / 2])[0][0]
        return P @ frame.r.T + frame.p, frame.at(m)
    P, mid = own, np.array(f["mid"], float)
    if f["spin"]:
        P = (P - mid) @ axis_angle(unit(f["axis"]), math.radians(f["spin"] * age)).T + mid
    return P @ frame.r.T + frame.p, frame.at(mid)


def swarm_stir(P: np.ndarray, t: float, k: float) -> np.ndarray:
    """A smooth field that neighbours share, so that a stirred swarm draws threads and curls instead of a cloud."""
    x, y, z = P[:, 0] * k, P[:, 1] * k, P[:, 2] * k
    return np.stack([np.sin(y + 1.7 * t) + 0.5 * np.sin(2.3 * z - 2.1 * t + 1), np.sin(z + 1.3 * t + 2) + 0.5 * np.sin(2.3 * x - 1.9 * t), np.sin(x + 1.5 * t + 4) + 0.5 * np.sin(2.3 * y - 2.3 * t + 3)], 1)


def eval_swarm(plan: dict, t: float, frame, figure=None) -> tuple[np.ndarray, np.ndarray]:
    """World places of every fleck at time t, and how big each one is there (0..1): (n, 3), (n,). `frame` is where the layer sits,
    `figure(binding, t)` answers {joint: (CF, size)} for shapes that are bodies."""
    keys, b = plan["keys"], unpack(plan["bits"], SWARM_BITS)
    k = max(0, sum(q["t"] <= t for q in keys) - 1)
    at, age = keys[k], max(0.0, t - keys[k]["t"])
    B, mb = _held(plan, k, t, frame, figure)
    turn = unpack(at["turn"])[:, 0] if "turn" in at else b[:, 0]
    q = np.clip((age / max(at["seconds"], 1e-6) - turn * at["stagger"]) / max(1e-6, 1 - at["stagger"]), 0, 1)
    P, h = B, np.zeros(len(b))
    if k:
        A, ma = _held(plan, k - 1, t, frame, figure)
        e = _eased(at["ease"], q)[:, None]
        h = np.sin(np.pi * np.clip(e[:, 0], 0, 1))
        P = A + (B - A) * e
        axis = mb - ma
        far = float(np.linalg.norm(axis))
        d = axis / far if far > 0.5 else np.array([0, 1.0, 0])
        x = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
        y = np.cross(x, d)
        if at["bundle"] or at["coil"]:
            rope = np.floor(b[:, 1] * at["ropes"] * 0.9999) / at["ropes"]
            g = 2 * math.pi * (rope + at["turns"] * e[:, 0])
            line = ma + (mb - ma) * e + (x * np.cos(g)[:, None] + y * np.sin(g)[:, None]) * (at["coil"] * h)[:, None]
            P = P + (line - P) * (at["bundle"] * h ** 0.6)[:, None] if at["bundle"] else P + (line - ma - (mb - ma) * e)
        P = P + np.array([0, 1.0, 0]) * (at["bow"] * h)[:, None]
    wild = plan["alive"] + at["stir"] * h
    P = P + swarm_stir(P, t, plan["grain"]) * wild[:, None] * 0.6
    a = 2 * math.pi * b[:, 1]
    P = P + plan["alive"] * 0.4 * np.stack([np.sin(2.1 * t + a), np.sin(1.7 * t + 2 * a), np.cos(2.4 * t + a)], 1)
    seen = np.clip((t - plan["start"] - plan["appear"] * (turn if k == 0 else 0)) / 0.12, 0, 1) if plan["appear"] or k == 0 else np.ones(len(b))
    if plan["vanish"]:
        seen = seen * np.clip((plan["finish"] - plan["vanish"] * b[:, 2] - t) / 0.16, 0, 1)
    return P, seen


def _eased(kind: int, q: np.ndarray) -> np.ndarray:
    if kind == 2:
        return q * q * (3 - 2 * q)
    if kind in (3, 4):
        return q * q if kind == 3 else 1 - (1 - q) ** 2
    from .curves import ease
    return np.array([ease(kind, float(x)) for x in q])


def swarm_turn(form: dict, order: str) -> str | None:
    """Who goes first: "random", or one end of the shape first: "rise", "fall" (from the feet up, from the top down), "out", "in" (from the
    middle outward or back), "head" and "tail" along a path, "left", "right"."""
    if order == "random" or "pts" not in form:
        return None
    P = np.array(form["low"]) + unpack(form["pts"], 3) * np.array(form["span"])
    if form["kind"] == "body":
        from . import motion
        rig = motion.forward({})[1]
        J = UNPACK[np.frombuffer(form["part"].encode(), np.uint8)]
        P = np.array([rig[BODY[j]].at(q * np.array(motion.SIZES[BODY[j]])) for j, q in zip(J, P)])
    if form["kind"] == "along":
        v = P[:, 0] if order in ("head", "out", "rise") else -P[:, 0]
    else:
        v = {"rise": P[:, 1], "fall": -P[:, 1], "head": -P[:, 2], "tail": P[:, 2], "left": P[:, 0], "right": -P[:, 0]}.get(order)
        if v is None:
            far = np.linalg.norm(P - P.mean(0), axis=1)
            v = far if order == "out" else -far
    return pack(np.argsort(np.argsort(v)) / max(1, len(v) - 1))


# --- spine -----------------------------------------------------------------------------------------------------
def bake_path(points, side, step=1.0) -> dict:
    """Arc-length samples of a smooth curve, with a frame that keeps the body's right side facing `side` (without one, its back stays up)."""
    P = np.asarray(points, float)
    fine = rail_weights(np.linspace(0, 1, 80 * (len(P) - 1) + 1), len(P)) @ P
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    n = max(2, int(math.ceil(s[-1] / step)) + 1)
    at = np.linspace(0, s[-1], n)
    Q = np.stack([np.interp(at, s, fine[:, k]) for k in range(3)], 1)
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    if side is None:  # back up, belly down, all the way along; where it climbs straight up the last side is kept
        X = np.cross(T, (0, 1.0, 0))
        for i in range(1, n):
            if np.linalg.norm(X[i]) < 0.35 or X[i] @ X[i - 1] < 0 and np.linalg.norm(X[i]) < 0.7:
                X[i] = X[i - 1]
            X[i] = X[i - 1] / max(np.linalg.norm(X[i - 1]), 1e-9) * 0.8 + X[i] / max(np.linalg.norm(X[i]), 1e-9) * 0.2
        X = X - T * np.sum(X * T, 1, keepdims=True)
    else:
        X = np.asarray(side, float) - T * (T @ np.asarray(side, float))[:, None]
    X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
    return {"step": R(at[1]), "count": n, "p": [R(x) for x in Q.reshape(-1)], "f": [R(x) for x in T.reshape(-1)], "x": [R(x) for x in X.reshape(-1)]}


def path_frames(table: dict, s) -> tuple[np.ndarray, np.ndarray]:
    """Positions and frames (columns right, up, back) at arc lengths s. Outside the curve the ends continue straight."""
    s = np.atleast_1d(np.asarray(s, float))
    n = table["count"]
    q = s / table["step"]
    i = np.clip(np.floor(q).astype(int), 0, n - 2)
    f = np.clip(q - i, 0, 1)[:, None]
    A = {k: np.asarray(table[k]).reshape(-1, 3) for k in "pfx"}
    p, T, X = (A[k][i] * (1 - f) + A[k][i + 1] * f for k in "pfx")
    T = T / np.linalg.norm(T, axis=1, keepdims=True)
    X = X - T * np.sum(X * T, 1, keepdims=True)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    over = np.where(q < 0, s, np.where(q > n - 1, s - (n - 1) * table["step"], 0))[:, None]
    return p + T * over, np.stack([X, np.cross(X, T), -T], 2)


def whisker(q: dict, t: float, s) -> np.ndarray:
    """Points of a long feeler in the head's own space at fractions s of its length, curling slowly."""
    s = np.asarray(s, float)
    d = unit(q["dir"])
    x = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)))
    y = np.cross(x, d)
    a = 2 * math.pi * (q["waves"] * s - q["speed"] * t) + q["phase"]
    k = q["length"] * q["curl"] * s
    return np.asarray(q["at"], float) + np.outer(s * q["length"], d) + np.outer(k * np.sin(a), x) + np.outer(k * np.cos(0.8 * a), y) + np.outer(s * s * q["length"], q["bend"])


def hover(q: dict, t: float) -> tuple[list, list]:
    """A weightless drift: three slow waves that never line up. Returns an offset in studs and a turn in degrees."""
    w = lambda k, j: math.sin(2 * math.pi * t / q["seconds"] * (1, 0.73, 1.31)[k] + q["phase"] * (j + 1) + 2.1 * k) * 0.75 + 0.25 * math.sin(2 * math.pi * t / q["seconds"] * (2.3, 2.9, 1.9)[k] + q["phase"] + k)
    return [q["move"][k] * w(k, 0) for k in range(3)], [q["turn"][k] * w(k, 1) for k in range(3)]


def eval_spine(plan: dict, t: float, d) -> tuple[np.ndarray, np.ndarray]:
    """Frames at distances d behind the head. The body follows its own path, so it never stretches."""
    c = plan["tracks"]
    d = np.atleast_1d(np.asarray(d, float))
    s = value(c["travel"], t) - d
    p, F = path_frames(plan["table"], s)
    if plan.get("tables"):  # the route itself changes shape: blend the same place on each prepared curve
        k = sample(c["shape"], t)
        got = [(w, *path_frames(q, s)) for w, q in zip(k, plan["tables"]) if abs(w) > 1e-6]
        p = sum(w * a for w, a, _ in got)
        T, X = -sum(w * b[:, :, 2] for w, _, b in got), sum(w * b[:, :, 0] for w, _, b in got)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        X = X - T * np.sum(X * T, 1, keepdims=True)
        X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
        F = np.stack([X, np.cross(X, T), -T], 2)
    w = np.clip(d / plan["length"], 0, 1)
    ph = value(c["sway"], t)
    if plan.get("heaveAmount"):  # a second wave, up and down, that dies away at the head
        p = p + F[:, :, 1] * (plan["heaveAmount"] * np.minimum(1, 5 * w) * np.sin(2 * math.pi * (plan["heaveWaves"] * w - 1.3 * ph) + 0.8))[:, None]
    p = p + F[:, :, 0] * (plan["swayAmount"] * w * np.sin(2 * math.pi * (plan["swayWaves"] * w - ph)))[:, None]
    roll = np.radians(value(c["roll"], t) * np.exp(-d / (0.5 * plan["length"])))
    ca, sa = np.cos(roll), np.sin(roll)
    X, Y = F[:, :, 0].copy(), F[:, :, 1].copy()
    F = np.stack([X * ca[:, None] + Y * sa[:, None], Y * ca[:, None] - X * sa[:, None], F[:, :, 2]], 2)
    return p, F
