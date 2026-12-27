"""An R15 body for pictures: fifteen parts, blocky or rounded, a head with a face, hair, and clothes that lie on the body.

Made by Flame, from numbers; no mesh of anybody else is in here. Somebody's own rig takes its place once they have brought it (rigs.py).
It has the joints and part sizes of the classic R15 scale, so what fits
it fits the usual player. In a game nothing of this is used: there the clips move whoever the player is.
A mesh is (points, normals, triangles) in studs, in the frame of its joint's part: x to the right, y up, the front towards -z.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

N = 20  # points round a part
SIDES = ("Left", "Right")
BODIES = ("round", "block")
BOX = {"Waist": (1.0, 0.8, 0.5), "Root": (1.0, 0.2, 0.5), "Shoulder": (0.5, 0.585, 0.5), "Elbow": (0.5, 0.526, 0.5), "Wrist": (0.5, 0.15, 0.5), "Hip": (0.5, 0.608, 0.5), "Knee": (0.5, 0.597, 0.5), "Ankle": (0.5, 0.15, 0.5)}  # half sizes of the blocky parts


def _ring(y, w, d, e=2.6, x=0.0, z=0.0, n=N) -> np.ndarray:
    """A rounded outline at a height: half width, half depth, how square (2 = oval, 8 = nearly a box)."""
    a = np.arange(n) * 2 * math.pi / n + math.pi / n
    c, s = np.cos(a), np.sin(a)
    return np.stack([x + w * np.sign(c) * np.abs(c) ** (2 / e), np.full(n, float(y)), z + d * np.sign(s) * np.abs(s) ** (2 / e)], 1)


def loft(rings, closed=True) -> tuple:
    """A skin over rings from bottom to top."""
    R = np.array(rings)
    k, n = R.shape[:2]
    V = R.reshape(-1, 3)
    T = []
    for i in range(k - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            T += [(a, c, b), (a, d, c)]
    if closed:
        lo, hi = len(V), len(V) + 1
        V = np.concatenate([V, [R[0].mean(0), R[-1].mean(0)]])
        T += [(lo, j, (j + 1) % n) for j in range(n)] + [(hi, (k - 1) * n + (j + 1) % n, (k - 1) * n + j) for j in range(n)]
    return smooth(V, T)


def smooth(V, T) -> tuple:
    V, T = np.asarray(V, float), np.asarray(T, int)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    M = np.zeros_like(V)
    for c in range(3):
        np.add.at(M, T[:, c], f)
    return V, M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12), T


def join(*meshes) -> tuple:
    V, M, T, n = [], [], [], 0
    for v, m, t in meshes:
        V.append(v), M.append(m), T.append(t + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(M), np.concatenate(T)


def flat(V, T) -> tuple:
    """The same shape with an edge between any two faces, for blocks."""
    V, T = np.asarray(V, float), np.asarray(T, int)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    keep = np.linalg.norm(f, axis=1) > 1e-9
    f, T = f[keep], T[keep]
    return V[T].reshape(-1, 3), np.repeat(f / np.linalg.norm(f, axis=1, keepdims=True), 3, axis=0), np.arange(len(T) * 3).reshape(-1, 3)


def _slab(w, h, d, up=0.0, down=0.0, c=0.06) -> tuple:
    """A block with cut edges. `up` and `down` round so much of that end from front to back, where a joint turns."""
    def side(sign, r):  # (y, z) from the back to the front at the top, or from the front to the back at the bottom
        if r:
            a = np.linspace(0, math.pi, 9)
            return [(sign * (h - r + r * math.sin(q)), sign * d * math.cos(q)) for q in a]
        return [(sign * (h - c), sign * d), (sign * h, sign * (d - c)), (sign * h, -sign * (d - c)), (sign * (h - c), -sign * d)]
    P = np.array(side(1, up) + side(-1, down))
    small = P * ((h - c) / h, (d - c) / d)
    R = [np.column_stack([np.full(len(P), x), q]) for x, q in ((-w, small), (-w + c, P), (w - c, P), (w, small))]
    n = len(P)
    V, T = np.concatenate([*R, [[-w, 0, 0], [w, 0, 0]]]), []
    for i in range(3):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            T += [(a, b + n, b), (a, a + n, b + n)]
    T += [(4 * n, j, (j + 1) % n) for j in range(n)] + [(4 * n + 1, 3 * n + (j + 1) % n, 3 * n + j) for j in range(n)]
    f = np.cross(V[[t[1] for t in T]] - V[[t[0] for t in T]], V[[t[2] for t in T]] - V[[t[0] for t in T]])
    out = (f * V[np.array(T)].mean(axis=1)).sum() > 0
    return flat(V, T if out else np.array(T)[:, ::-1])


def _tube(y0, y1, prof, cap0, cap1, e=2.7, steps=5) -> list:
    """Rings of a limb: prof = [(share of the length, half width, half depth, z)], with a round end of a given height at both sides."""
    P = np.array(prof, float)
    at = lambda u: [float(np.interp(u, P[:, 0], P[:, i])) for i in (1, 2, 3)]
    L, out = y1 - y0, []
    for i in range(steps):  # the lower end
        a = math.pi / 2 * (i + 0.35) / steps
        w, d, z = at(0)
        out.append((y0 + cap0 * (1 - math.cos(a)), w * math.sin(a) ** 0.8, d * math.sin(a) ** 0.8, z))
    for u in np.linspace(cap0 / L, 1 - cap1 / L, 5):
        w, d, z = at(u)
        out.append((y0 + L * u, w, d, z))
    for i in reversed(range(steps)):
        a = math.pi / 2 * (i + 0.35) / steps
        w, d, z = at(1)
        out.append((y1 - cap1 * (1 - math.cos(a)), w * math.sin(a) ** 0.8, d * math.sin(a) ** 0.8, z))
    out.sort(key=lambda r: r[0])
    return [(y, w, d, e, 0.0, z) for y, w, d, z in out]


# the outlines: (height, half width, half depth, squareness, x, z), from the bottom of the part to its top
def _profile(j: str, body: str = "round") -> list:
    if body != "round" and j != "Neck":  # a rig that was brought along fills the same boxes
        w, h, d = BOX[j.replace("Left", "").replace("Right", "")]
        return [(-h, w, d, 24, 0, 0), (h, w, d, 24, 0, 0)]
    if j == "Waist":  # the chest: broad on top, narrower at the belly
        return [(-0.86, 0.5, 0.3, 3, 0, 0), (-0.84, 0.76, 0.42, 3.4, 0, 0), (-0.72, 0.83, 0.455, 3.6, 0, 0), (-0.4, 0.85, 0.46, 3.6, 0, 0), (0.0, 0.92, 0.485, 3.8, 0, 0), (0.35, 0.985, 0.5, 4, 0, 0), (0.55, 0.99, 0.49, 4, 0, 0), (0.7, 0.95, 0.455, 3.6, 0, 0), (0.78, 0.8, 0.38, 3.2, 0, 0), (0.82, 0.42, 0.25, 2.6, 0, 0)]
    if j == "Root":
        return [(-0.36, 0.55, 0.28, 3, 0, 0), (-0.31, 0.78, 0.4, 3.4, 0, 0), (-0.2, 0.86, 0.455, 3.8, 0, 0), (0.0, 0.875, 0.47, 3.8, 0, 0), (0.18, 0.855, 0.46, 3.6, 0, 0), (0.24, 0.6, 0.33, 3, 0, 0)]
    if j == "Neck":  # a cylinder with soft edges, as Roblox heads are
        r, h, b = 0.6, 0.6, 0.24
        low = sorted(((-h + b * (1 - math.cos(a)), r - b + b * math.sin(a)) for a in np.linspace(0.0, math.pi / 2, 6)))
        rows = low + [(0.0, r)] + sorted((-y, q) for y, q in low)
        return [(y, q, q, 2.15, 0, 0) for y, q in rows]
    k = j.replace("Left", "").replace("Right", "")
    if k == "Shoulder":
        return _tube(-0.56, 0.6, [(0, 0.39, 0.39, 0), (0.5, 0.42, 0.43, 0), (1, 0.45, 0.45, 0)], 0.3, 0.36)
    if k == "Elbow":
        return _tube(-0.55, 0.55, [(0, 0.33, 0.33, 0), (0.45, 0.39, 0.4, 0), (1, 0.39, 0.39, 0)], 0.16, 0.3)
    if k == "Wrist":
        return _tube(-0.3, 0.2, [(0, 0.33, 0.36, 0), (0.5, 0.38, 0.41, 0), (1, 0.33, 0.33, 0)], 0.17, 0.1, 3.2)
    if k == "Hip":
        return _tube(-0.6, 0.62, [(0, 0.4, 0.41, 0), (0.5, 0.44, 0.45, 0), (1, 0.45, 0.47, 0)], 0.3, 0.22, 3)
    if k == "Knee":
        return _tube(-0.62, 0.6, [(0, 0.355, 0.36, 0.02), (0.55, 0.4, 0.42, 0.02), (1, 0.4, 0.41, 0)], 0.1, 0.3, 3)
    if k == "Ankle":  # a shoe: longer to the front
        return [(-0.16, 0.36, 0.52, 3.6, 0, -0.1), (-0.13, 0.42, 0.585, 3.6, 0, -0.1), (0.0, 0.42, 0.58, 3.2, 0, -0.1), (0.1, 0.4, 0.5, 2.8, 0, -0.04), (0.2, 0.375, 0.4, 2.6, 0, 0.02), (0.3, 0.33, 0.34, 2.6, 0, 0.03)]
    raise KeyError(j)


def usual(body: str | None = None) -> str:
    """The body to draw: the one asked for, else the rig somebody brought last, else the blocky one."""
    from . import rigs
    mine = rigs.names()
    return body if body in BODIES or body in mine else mine[0] if mine else "block"


@lru_cache(None)
def part(j: str, body: str = "round") -> tuple:
    """The mesh of one joint's part. body = block for the classic one that fills its whole box, round, or the name of a rig of your own."""
    if body not in BODIES:
        from . import rigs
        return rigs.load(body)[j]
    if body == "block" and j != "Neck":
        k = j.replace("Left", "").replace("Right", "")
        return _slab(*BOX[k], up={"Elbow": 0.26, "Hip": 0.4, "Knee": 0.21}.get(k, 0.0), down={"Shoulder": 0.25, "Hip": 0.2}.get(k, 0.0))
    m = loft([_ring(*r) for r in _profile(j)])
    if j.endswith("Wrist"):  # a thumb, towards the front and the body
        s = 1 if j.startswith("Left") else -1
        t = loft([_ring(y, w, w, 2.4) for y, w in ((-0.2, 0.05), (-0.17, 0.1), (-0.05, 0.125), (0.08, 0.12), (0.15, 0.05))])
        V = t[0] @ _turn(z=-22 * s, x=-14).T + np.array([0.3 * s, -0.02, -0.26])
        m = join(m, smooth(V, t[2]))
    return m


def _turn(x=0.0, y=0.0, z=0.0) -> np.ndarray:
    a, b, c = (math.radians(v) for v in (x, y, z))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


def _outline(j: str, y: float, body: str = "round") -> list:
    P = np.array(_profile(j, body), float)
    return [float(np.interp(y, P[:, 0], P[:, i])) for i in range(1, 6)]


@lru_cache(None)
def shell(j: str, low: float, high: float, grow: float = 0.03, start: float = 0.0, end: float = 360.0, flare: float = 0.0, body: str = "round") -> tuple:
    """Cloth that lies on a part between two heights: a sleeve, a belt, a collar; start and end in degrees round it (0 = the front, 90 = its
    left side) leave it open. flare makes it wider towards the bottom."""
    k, whole = max(3, int((high - low) / 0.12) + 2), end - start >= 359.9
    turn = np.linspace(start, end, N if whole else max(3, int((end - start) / 18) + 1), endpoint=not whole)
    box = body != "round" and j != "Neck"
    if box:  # cloth on a block folds at the edges
        turn = np.unique(np.concatenate([turn, [q for q in range(-315, 361, 90) if start < q < end]]))
    n, rings = len(turn), []
    a = np.radians(turn)  # counted from the front to the left
    s0, c0 = -np.sin(a), -np.cos(a)
    for y in np.linspace(low, high, k):
        w, d, e, x, z = _outline(j, float(y), body)
        g = grow + flare * (high - y) / max(1e-6, high - low)
        c, s = (np.sign(q) * np.abs(q) ** (2 / (3.8 if box else e)) for q in (s0, c0))
        far = np.maximum(np.abs(c), np.abs(s)) if box else 1.0
        rings.append(np.stack([x + (w + g) * c / far, np.full(n, float(y)), z + (d + g) * s / far], 1))
    R = np.array(rings)
    V, T = R.reshape(-1, 3), []
    for i in range(k - 1):
        for q in range(n if whole else n - 1):
            a, b, c, d = i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q
            T += [(a, b, c), (a, c, d)]
    V, T = np.asarray(V), np.asarray(T)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    mid = V[T].mean(axis=1) * (1, 0, 1)
    if float((f * mid).sum()) < 0:
        T = T[:, ::-1]
    back = T[:, ::-1]  # seen from the inside too
    m = smooth(V, T)
    return join(m, (m[0], -m[1], back)) if flare > 0.02 or grow > 0.08 else m


def on_head(points, lift: float = 0.012) -> np.ndarray:
    """(right, up) in studs on the front of the head, laid onto its round."""
    P = np.asarray(points, float)
    r = np.array([_outline("Neck", float(np.clip(y, -0.59, 0.59)))[0] for y in P[:, 1]]) + lift
    x = np.clip(P[:, 0], -0.58, 0.58)
    return np.stack([x, P[:, 1], -np.sqrt(np.maximum(r**2 - x**2, 0.0004))], 1)


def _blob(pts, colour):
    """A flat shape on the face from its outline."""
    P = np.asarray(pts, float)
    mid = P.mean(0)
    rows = [mid[None], mid + (P - mid) * 0.5, P]
    V = on_head(np.concatenate(rows))
    n = len(P)
    T = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for i in range(n):
        a, b = 1 + i, 1 + (i + 1) % n
        T += [(a, a + n, b + n), (a, b + n, b)]
    V, T = np.asarray(V), np.asarray(T)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if f[:, 2].sum() > 0:
        T = T[:, ::-1]
    return smooth(V, T), colour


def _oval(x, y, w, h, n=12, cut=0.0, tilt=0.0):
    """An oval; cut takes a share off its top along a slanted line: an angry eye."""
    a = np.arange(n) * 2 * math.pi / n
    P = np.stack([np.cos(a) * w / 2, np.sin(a) * h / 2], 1)
    if cut:
        top = h / 2 - cut * h + P[:, 0] * math.tan(math.radians(tilt))
        P[:, 1] = np.minimum(P[:, 1], top)
    return P + (x, y)


def _bar(x, y, w, h, roll=0.0, bend=0.0, n=5):
    u = np.linspace(-1, 1, n)
    top = np.stack([u * w / 2, h / 2 - bend * u**2], 1)
    P = np.concatenate([top, (top - (0, h))[::-1]])
    a = math.radians(roll)
    return P @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + (x, y)


INK, WHITE, MOUTH, TONGUE = "#1A1418", "#FFFFFF", "#5E1420", "#C4505A"


def _eyes(w=0.15, h=0.27, y=0.1, cut=0.0, tilt=0.0, x=0.215, ink=INK, dot=True):
    for s in (-1, 1):
        yield _blob(_oval(s * x, y, w, h, cut=cut, tilt=tilt * s), ink)
        if dot:
            yield _lift(_blob(_oval(s * x - 0.022, y + h * (0.2 - 0.6 * cut), w * 0.34, h * 0.24, 8), WHITE))


def _lift(q, by=0.008):
    (V, M, T), c = q
    return (V + np.array([0, 0, -by]), M, T), c


def _brows(roll, y=0.3, w=0.24, x=0.22, h=0.055, bend=0.0):
    for s in (-1, 1):
        yield _blob(_bar(s * x, y, w, h, roll * s, bend), INK)


def _lids(h=0.27, y=0.1, tilt=0.0, cut=0.0, x=0.215, **_):
    for s in (-1, 1):
        yield _blob(_bar(s * x, y - 0.05, 0.19, 0.05, tilt * s, -0.03 if tilt < 8 else 0.0), INK)


@lru_cache(None)
def face(mood: str = "calm", ink: str = INK) -> tuple:
    """((mesh, colour), …) of a face. calm, focus, angry, grin, shout, hurt, pain, closed, wide, weary. "angry-blink" = the same face for the moment its eyes are
    shut: brows and mouth stay, so that nobody looks happy in the middle of a blow."""
    mood, _, blink = mood.partition("-")
    out, eyes = [], _lids if blink else _eyes
    if mood == "calm":
        out += [*eyes(ink=ink), _blob(_bar(0, -0.2, 0.3, 0.045, 0, 0.05 * -1), INK)]
    elif mood == "focus":
        out += [*eyes(h=0.24, cut=0.3, tilt=14, ink=ink), *_brows(13, 0.235), _blob(_bar(0, -0.22, 0.2, 0.042), INK)]
    elif mood == "angry":
        out += [*eyes(h=0.25, cut=0.38, tilt=24, ink=ink), *_brows(24, 0.24, h=0.075), _blob(_bar(0, -0.24, 0.32, 0.14, 0, 0.02), INK), _lift(_blob(_bar(0, -0.24, 0.27, 0.085, 0, 0.01), WHITE))]
    elif mood == "grin":
        out += [*eyes(h=0.22, cut=0.28, tilt=10, ink=ink), *_brows(9, 0.25), _blob(np.array([(-0.24, -0.13), (0, -0.17), (0.24, -0.13), (0.2, -0.24), (0.1, -0.31), (0, -0.33), (-0.1, -0.31), (-0.2, -0.24)]), INK), _lift(_blob(np.array([(-0.2, -0.155), (0, -0.19), (0.2, -0.155), (0.165, -0.235), (0.08, -0.28), (0, -0.295), (-0.08, -0.28), (-0.165, -0.235)]), WHITE))]
    elif mood == "shout":
        # a yell, not a laugh: narrow slanted eyes under heavy brows, the mouth torn open wider below than above, teeth on both sides
        yell = lambda w, v, h, y: np.array([(-w, y + h), (-w * 0.5, y + h * 1.1), (0, y + h * 1.12), (w * 0.5, y + h * 1.1), (w, y + h), (v, y - h * 0.8), (v * 0.55, y - h), (-v * 0.55, y - h), (-v, y - h * 0.8)])
        out += [*eyes(h=0.23, cut=0.42, tilt=28, y=0.085, ink=ink), *_brows(27, 0.225, h=0.085), _blob(yell(0.15, 0.2, 0.165, -0.29), INK), _lift(_blob(yell(0.115, 0.16, 0.125, -0.29), MOUTH)), _lift(_blob(_bar(0, -0.19, 0.23, 0.05, 0, 0.0), WHITE), 0.014), _lift(_blob(_bar(0, -0.405, 0.24, 0.04, 0, 0.0), WHITE), 0.014), _lift(_blob(_oval(0, -0.345, 0.17, 0.07), TONGUE), 0.014)]
    elif mood == "hurt":
        for s in (-1, 1):
            out += [_blob(_bar(s * 0.21, 0.13, 0.2, 0.05, -24 * s), INK), _blob(_bar(s * 0.21, 0.05, 0.2, 0.05, 24 * s), INK)]
        out += [_blob(_oval(0, -0.25, 0.26, 0.2), INK), _lift(_blob(_oval(0, -0.255, 0.19, 0.13), MOUTH))]
    elif mood == "pain":  # eyes pressed shut, teeth clenched, the corners of the mouth down: somebody who holds out
        for k in (-1, 1):
            out += [_blob(_bar(k * 0.21, 0.12, 0.2, 0.05, -24 * k), INK), _blob(_bar(k * 0.21, 0.04, 0.2, 0.05, 24 * k), INK)]
        out += [*_brows(20, 0.25, h=0.07), _blob(_bar(0, -0.25, 0.32, 0.15, 0, 0.09), INK), _lift(_blob(_bar(0, -0.25, 0.265, 0.095, 0, 0.07), WHITE)), _lift(_blob(_bar(0, -0.245, 0.27, 0.014, 0, 0.07), INK), 0.014)]
    elif mood == "weary":  # after the fight: the lids half down, the brows let go, the mouth a little open
        out += [*eyes(h=0.2, cut=0.55, tilt=-6, ink=ink), *_brows(-9, 0.25, h=0.055), _blob(_oval(0, -0.24, 0.13, 0.08), INK)]
    elif mood == "closed":
        out += [_blob(_bar(s * 0.21, 0.06, 0.19, 0.045, 0, -0.045), INK) for s in (-1, 1)] + [_blob(_bar(0, -0.22, 0.2, 0.04), INK)]
    elif mood == "wide":
        for s in (-1, 1):
            out += [_blob(_oval(s * 0.21, 0.1, 0.24, 0.32), INK), _lift(_blob(_oval(s * 0.21, 0.1, 0.19, 0.265), WHITE)), _lift(_blob(_oval(s * 0.21, 0.09, 0.08, 0.12, 8), ink), 0.014)]
        out += [*_brows(-10, 0.35, w=0.2), _blob(_oval(0, -0.27, 0.15, 0.17), INK)]
    else:
        raise KeyError(mood)
    return tuple(out)


MOODS = ("calm", "focus", "angry", "grin", "shout", "hurt", "pain", "closed", "wide", "weary")


def lock(points, width, thick=0.09, tip=0.25) -> tuple:
    """A strip of hair along points on the head, flat to it, narrow at the end."""
    P = np.asarray(points, float)
    n = 9
    u = np.linspace(0, len(P) - 1, n)
    C = np.stack([np.interp(u, np.arange(len(P)), P[:, i]) for i in range(3)], 1)
    for _ in range(2):  # round the corners
        C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
    D = np.gradient(C, axis=0)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    O = C * (1, 0.55, 1)
    O = O - D * (O * D).sum(1, keepdims=True)
    O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-6)
    S = np.cross(D, O)
    rings = []
    for i in range(n):
        k = i / (n - 1)
        w = width / 2 * min(1.0, 0.55 + 2.4 * k, 1 - (1 - tip) * max(0.0, (k - 0.55) / 0.45) ** 1.5)
        a = np.arange(8) * math.pi / 4 + math.pi / 8
        c, s = np.cos(a), np.sin(a)
        c, s = np.sign(c) * np.abs(c) ** 0.6, np.sign(s) * np.abs(s) ** 0.8
        rings.append(C[i] + S[i] * w * c[:, None] + O[i] * thick / 2 * s[:, None])
    V, M, T = loft(rings)
    if float((M[:-2] * (V[:-2] - np.repeat(C, 8, 0))).sum()) < 0:
        T = T[:, ::-1]
        V, M, T = smooth(V, T)
    return V, M, T


def _round(yaw, y, out=0.0):
    """A place on the head: degrees from the front to its left, height."""
    r = _outline("Neck", max(-0.59, min(0.59, y)))[0] + out
    a = math.radians(yaw)
    return (-math.sin(a) * r, y, -math.cos(a) * r)


def _cap(low_front=0.36, low_back=-0.35, grow=0.05) -> tuple:
    """Hair close to the skull: over the top, down the back, open at the face."""
    rows, n = [], 28
    for k in range(9):
        u = k / 8
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            f = 0.5 + 0.5 * math.cos(a)  # 1 in front
            low = low_back + (low_front - low_back) * min(1.0, f * 1.25) ** 1.6
            if u < 0.7:
                y = low + (0.42 - low) * u / 0.7
                r = 0.6 + grow
            else:
                q = (u - 0.7) / 0.3 * math.pi / 2
                y, r = 0.42 + (0.2 + grow) * math.sin(q), (0.6 + grow) - 0.24 * (1 - math.cos(q))
            ring.append((-math.sin(a) * r, y, -math.cos(a) * r))
        rows.append(ring)
    V, M, T = loft(rows)
    f = V[T].mean(axis=1) - (0, 0.1, 0)
    if float((np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * f).sum()) < 0:
        V, M, T = smooth(V, T[:, ::-1])
    return V, M, T


@lru_cache(None)
def hair(style: str = "strips") -> tuple:
    """strips = long flat locks from a parting, as so many players wear it; spikes, swept, short, bun."""
    R = _round
    if style == "strips":
        L = [_cap(0.4, -0.3)]
        for s in (-1, 1):  # front locks fall to both sides of the face, the rest over ears and back
            L += [lock([(0.03 * s, 0.66, -0.16), R(12 * s, 0.5, 0.09), R(34 * s, 0.3, 0.11), R(50 * s, 0.02, 0.1), R(54 * s, -0.24, 0.1)], 0.3, 0.12),
                  lock([(0.12 * s, 0.68, -0.05), R(46 * s, 0.52, 0.1), R(66 * s, 0.24, 0.13), R(74 * s, -0.12, 0.12), R(72 * s, -0.42, 0.12)], 0.34, 0.12),
                  lock([(0.16 * s, 0.68, 0.06), R(82 * s, 0.5, 0.1), R(94 * s, 0.16, 0.13), R(100 * s, -0.2, 0.13), R(96 * s, -0.5, 0.13)], 0.36, 0.12),
                  lock([(0.14 * s, 0.68, 0.14), R(116 * s, 0.48, 0.1), R(126 * s, 0.1, 0.12), R(130 * s, -0.28, 0.13), R(134 * s, -0.6, 0.12)], 0.38, 0.12),
                  lock([(0.06 * s, 0.68, 0.2), R(152 * s, 0.46, 0.1), R(158 * s, 0.06, 0.12), R(160 * s, -0.34, 0.13), R(166 * s, -0.68, 0.11)], 0.38, 0.12)]
        L += [lock([(-0.02, 0.69, -0.05), (0.02, 0.72, -0.34), R(-6, 0.46, 0.11), R(-16, 0.31, 0.1)], 0.22, 0.1)]
    elif style == "spikes":
        L = [_cap(0.38, -0.25)]
        for yaw, y, up, out, w in ((0, 0.42, 0.5, 0.18, 0.34), (28, 0.4, 0.42, 0.3, 0.34), (-28, 0.4, 0.46, 0.28, 0.34), (64, 0.36, 0.4, 0.38, 0.38), (-64, 0.36, 0.4, 0.38, 0.38), (104, 0.3, 0.3, 0.46, 0.4), (-104, 0.3, 0.3, 0.46, 0.4), (142, 0.2, 0.2, 0.5, 0.42), (-142, 0.2, 0.2, 0.5, 0.42), (180, 0.3, 0.35, 0.5, 0.42), (160, -0.1, -0.05, 0.4, 0.38), (-160, -0.1, -0.05, 0.4, 0.38)):
            a = R(yaw, y, 0.0)
            L.append(lock([(a[0] * 0.55, y + 0.12, a[2] * 0.55), R(yaw, y + up * 0.3, out * 0.35), R(yaw, y + up * 0.7, out * 0.75), R(yaw + 6, y + up, out)], w, 0.2, 0.06))
        for yaw, w in ((-34, 0.2), (-12, 0.24), (12, 0.22), (34, 0.2)):
            L.append(lock([R(yaw * 0.6, 0.62, -0.06), R(yaw, 0.48, 0.09), R(yaw * 1.1, 0.31, 0.08)], w, 0.1, 0.05))
    elif style == "swept":
        L = [_cap(0.4, -0.38)]
        for k in range(9):
            y0 = -72 + 18 * k
            L.append(lock([R(y0 * 0.5, 0.6, -0.05), R(y0, 0.52, 0.12), R(y0 * 1.35 + 14, 0.5, 0.18), R(y0 * 1.9 + 24, 0.33, 0.2)], 0.3, 0.13, 0.1))
        for k in range(6):
            L.append(lock([R(110 + 28 * k, 0.4, 0.06), R(112 + 28 * k, 0.0, 0.12), R(116 + 28 * k, -0.36, 0.13), R(122 + 26 * k, -0.62, 0.18)], 0.34, 0.12, 0.1))
        L.append(lock([R(-8, 0.6, 0.02), R(14, 0.5, 0.13), R(34, 0.28, 0.12), R(44, 0.06, 0.1)], 0.24, 0.1, 0.08))
    elif style in ("short", "bun"):
        L = [_cap(0.36, -0.42, 0.07)]
        for yaw in (-36, -18, 0, 18, 36):
            L.append(lock([R(yaw, 0.6, 0.0), R(yaw + 6, 0.48, 0.11), R(yaw + 12, 0.32, 0.09)], 0.26, 0.1, 0.1))
        if style == "bun":  # a big knot high on the head, seen from the front too, and a thin lock down each side of the face
            for y0, k in ((0.86, 1.0), (1.12, 0.62)):
                b = loft([_ring(0.34 * k * math.sin(a), 0.36 * k * math.cos(a), 0.36 * k * math.cos(a), 2) for a in np.linspace(-1.5, 1.5, 9)])
                L.append((b[0] + (0, y0, 0.16), b[1], b[2]))
            for q in (-1, 1):
                L.append(lock([R(44 * q, 0.56, 0.02), R(60 * q, 0.30, 0.12), R(66 * q, -0.14, 0.13), R(64 * q, -0.62, 0.12), (-0.58 * q, -1.0, -0.40)], 0.24, 0.10, 0.05))
    else:
        raise KeyError(style)
    return join(*L)


HAIR = ("strips", "spikes", "swept", "short", "bun")


@lru_cache(None)
def blade(size: tuple, curve: float = 0.0, point: float = 0.16, single: bool = False) -> tuple:
    """A blade that fills a box, its point towards -Z: ground to an edge (`single` = one edge and a back, as a katana has), bent by `curve` studs."""
    w, d, L = size
    across = np.array([1.0, 0, 0]) if w >= d else np.array([0, 1.0, 0])
    flat_, W, D = np.array([0, 1.0, 0]) if w >= d else np.array([1.0, 0, 0]), max(w, d) / 2, min(w, d) / 2
    shape = [(1, 0), (0.45, 1), (-0.82, 1), (-1, 0.55), (-1, -0.55), (-0.82, -1), (0.45, -1)] if single else [(1, 0), (0.5, 0.8), (0, 1), (-0.5, 0.8), (-1, 0), (-0.5, -0.8), (0, -1), (0.5, -0.8)]
    rings = []
    for u in (0.0, 0.25, 0.5, 0.75, 1 - point, 1 - point * 0.55, 1 - point * 0.2, 1.0):
        k = min(1.0, max(0.0, (1 - u) / point))
        wide = W * (0.02 + 0.98 * math.sqrt(k)) * (1 - 0.12 * u)
        mid = curve * (u * u - 0.35) - (0 if not single else (W * (1 - 0.12 * u) - wide))  # a katana's point lies on its back
        rings.append([across * (a * wide + mid) + flat_ * (b * D * (0.05 + 0.95 * k ** 0.6)) + np.array([0, 0, L / 2 - u * L]) for a, b in shape])
    R = np.array(rings)
    n, V, T = len(shape), R.reshape(-1, 3), []
    for i in range(len(R) - 1):
        for q in range(n):
            a, b, c, e = i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q
            T += [(a, b, c), (a, c, e)]
    T += [(0, q + 1, q) for q in range(1, n - 1)]
    T = np.array(T)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if float((f * (V[T].mean(1) - V.mean(0)) * (1, 1, 0.05)).sum()) < 0:
        T = T[:, ::-1]
    return flat(V, T)


def rod(size: tuple, sides: int = 12, swell: float = 0.0) -> tuple:
    """A round bar that fills a box, lying along Z; `swell` makes its middle thicker."""
    w, d, L = size
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    us, rings = (0.0, 0.03, 0.25, 0.5, 0.75, 0.97, 1.0), []
    for u in us:
        k = (1 + swell * math.sin(math.pi * u)) * (0.82 if u in (0.0, 1.0) else 1.0)
        rings.append(np.stack([np.cos(a) * w / 2 * k, np.sin(a) * d / 2 * k, np.full(sides, L / 2 - u * L)], 1))
    V = np.concatenate([*rings, [[0, 0, L / 2], [0, 0, -L / 2]]])
    n, T = sides, []
    for i in range(len(us) - 1):
        for q in range(n):
            a_, b, c, e = i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q
            T += [(a_, c, b), (a_, e, c)]
    z = len(V) - 2
    T += [(z, q, (q + 1) % n) for q in range(n)] + [(z + 1, (len(us) - 1) * n + (q + 1) % n, (len(us) - 1) * n + q) for q in range(n)]
    return smooth(V, np.array(T))


def block(size: tuple, bevel: float = 0.0) -> tuple:
    """A box, flat on every side."""
    V, M, T = [], [], []
    for ax in range(3):
        for s in (-1, 1):
            u, v = np.eye(3)[(ax + 1) % 3], np.eye(3)[(ax + 2) % 3]
            c = np.eye(3)[ax] * s
            k = len(V)
            V += [(c + a * u + b * v) * np.array(size) / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            M += [c] * 4
            T += [(k, k + 1, k + 2), (k, k + 2, k + 3)] if s > 0 else [(k, k + 2, k + 1), (k, k + 3, k + 2)]
    return np.array(V), np.array(M, float), np.array(T)
