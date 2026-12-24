"""Closed-form choreography shared by the preview and the game.

`bake_*` samples every random choice once, at compile time. `eval_*` is pure: the same plan and time always give the
same pose, at any frame rate. The Luau twins live in runtime/roblox/Flame/VFX/Choreo.luau and Core/Motion math; tests
compare both sides on shared fixtures.
"""
from __future__ import annotations

import math

import numpy as np

from .curves import sample, value
from .rng import in_cone, stream
from .xform import CF, axis_angle, unit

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


def eval_piece(p: dict, plan: dict, age: float) -> tuple[np.ndarray, np.ndarray, float] | None:
    """Local position, rotation and fade 0..1 of one ballistic piece. None while waiting or finished."""
    t = age - p["d"]
    if t < 0 or t >= p["l"]:
        return None
    pos = np.asarray(p["o"], float) + ballistic(p["v"], (0, plan["gravity"], 0), plan["drag"], t)
    spin = p["w"] * t
    if plan.get("floor") is not None and pos[1] < plan["floor"]:
        pos[1] = plan["floor"]  # cheap ground response: rest on the plane, no collision query
    f = plan["fade"] * p["l"]
    return pos, axis_angle(p["a"], spin), min(1.0, (p["l"] - t) / f) if f > 0 else 1.0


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
                    "s": [R(size * rng.uniform(0.75, 1.15)), R(size * rng.uniform(0.6, 1.0)), R(size * rng.uniform(0.75, 1.15))],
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


def shake_offset(t: float, amp: float) -> tuple[float, float, float]:
    """Deterministic, continuous and zero-mean. x/y are studs, z is roll in degrees."""
    s = lambda k: sum(w * math.sin(f * t * 2 * math.pi / 3 + p + k * 2.4) for f, p, w in SHAKE)
    return amp * s(0), amp * s(1), amp * 0.8 * s(2)
