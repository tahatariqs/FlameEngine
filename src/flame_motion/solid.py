"""Nobody goes through anybody: bodies, limbs and weapons are solid. `clips(shot)` finds every overlap on every drawing and on the way
from one drawing to the next; `part(shot)` pushes limbs, blades and bodies out of each other while hands, feet and blows stay where they are.

Everything is a box, as Roblox parts are. How deep two boxes are inside each other is measured along the direction they get apart soonest.
"""
from __future__ import annotations

import math

import numpy as np

from flame.motion import R15, SIZES
from flame.xform import CF, euler_yxz, slerp_matrix

from .kit import WEAPONS

JOINTS = list(R15)
AT = {j: i for i, j in enumerate(JOINTS)}
HALF = np.array([SIZES[j] for j in JOINTS]) / 2 - 0.045  # a part's edges are cut
ARMS = [AT[s + j] for s in ("Left", "Right") for j in ("Shoulder", "Elbow", "Wrist")]
LEGS = [AT[s + j] for s in ("Left", "Right") for j in ("Hip", "Knee", "Ankle")]
CORE = [AT[j] for j in ("Root", "Waist", "Neck")]


def _own() -> dict:
    """Which parts of one body may not meet, and how much of an overlap is only a joint: {(i, k): studs}."""
    near = {frozenset((j, p[0])) for j, p in R15.items() if p[0]}
    out = {}
    for i, a in enumerate(JOINTS):
        for k in range(i + 1, len(JOINTS)):
            b = JOINTS[k]
            if frozenset((a, b)) in near:
                continue
            legs = (i in LEGS) + (k in LEGS)
            if legs == 2:
                same = a[:4] == b[:4]
                slack = 0.5 if same else 0.3 if a[-3:] == b[-3:] == "Hip" else 0.16
            elif legs:
                slack = 0.55 if (a if i in LEGS else b)[-3:] == "Hip" and (i in CORE or k in CORE) else 0.3 if i in CORE or k in CORE else 0.14
            elif {a, b} == {"Root", "Neck"}:
                continue
            elif i in CORE or k in CORE:
                limb = b if i in CORE else a
                slack = 0.42 if limb.endswith("Shoulder") else 0.12
            else:
                slack = 0.5 if a[:4] == b[:4] else 0.12
            out[i, k] = slack
    return out


OWN = _own()


def depth(ca, ra, ha, cb, rb, hb) -> np.ndarray:
    """How deep boxes are in each other, in studs; negative when they are apart. Middles, turns and half sizes, any number at once."""
    R = np.swapaxes(ra, -1, -2) @ rb
    A = np.abs(R) + 1e-9
    d = cb - ca
    t = np.einsum("...ji,...j->...i", ra, d)
    s = np.einsum("...ji,...j->...i", rb, d)
    out = np.minimum((ha + np.einsum("...ij,...j->...i", A, hb) - np.abs(t)).min(-1), (hb + np.einsum("...ij,...i->...j", A, ha) - np.abs(s)).min(-1))
    for i in range(3):
        i1, i2 = (i + 1) % 3, (i + 2) % 3
        for k in range(3):
            k1, k2 = (k + 1) % 3, (k + 2) % 3
            n = np.sqrt(np.maximum(1 - R[..., i, k] ** 2, 0))
            x = ha[..., i1] * A[..., i2, k] + ha[..., i2] * A[..., i1, k] + hb[..., k1] * A[..., i, k2] + hb[..., k2] * A[..., i, k1] - np.abs(t[..., i2] * R[..., i1, k] - t[..., i1] * R[..., i2, k])
            out = np.where(n > 0.05, np.minimum(out, x / np.maximum(n, 0.05)), out)
    return out


def weapon_boxes(name: str | None, out: float = 1.0) -> list[tuple]:
    """The solid pieces of a held thing in its own frame: (how far along, half size)."""
    if not name:
        return []
    return [(along * out, np.array([max(0.05, size[0] / 2), max(0.05, size[1] / 2), size[2] / 2 * (out if size[2] > 0.8 else 1)])) for size, along, _ in WEAPONS[name][0] if size[2] > 0.45 or size[0] > 0.9]


def walls(shot) -> tuple:
    """Everything of the set that nobody can stand in, without what lies flat on the floor: middles, turns, half sizes. A thin wall counts as
    a thick one on the side where nobody is: whoever is pushed into it must come out where they came from."""
    open_ = shot.without | {tag for _, tag in shot.broken}  # a door that is kicked in during the shot holds nobody back: somebody comes through it
    ps = [p for p in shot.fight.props if p.get("tag") not in open_ and p.get("shape", "box") == "box" and p["position"][1] + p["size"][1] / 2 > 0.2]
    if not ps:
        return np.zeros((0, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3))
    C, R, H = np.array([p["position"] for p in ps], float), np.array([euler_yxz(p["rotation"]) for p in ps]), np.array([p["size"] for p in ps], float) / 2
    if shot.ts and all(getattr(a, "roots", None) for a in shot.acts.values()):
        at = np.array([shot.frames(a, i)["Root"].p for a in shot.acts.values() for i, t in enumerate(shot.ts) if not any(x <= t + 1e-6 < y for x, y in a.gone)]).reshape(-1, 3)
        for w in range(len(C)):
            ax, other = (0, 2) if H[w, 0] < H[w, 2] else (2, 0)
            side = (at - C[w]) @ R[w][:, ax]
            if len(at) and H[w, ax] < 1.5 and H[w, other] > 2 and H[w, 1] > 1.5 and (side.min() > 0 or side.max() < 0):
                C[w] = C[w] - R[w][:, ax] * math.copysign(1.5, side[0])
                H[w, ax] += 1.5
    return C, R, H


def _near(W: tuple, places: np.ndarray, far: float = 3.6) -> tuple:
    """The walls within reach of some places."""
    if not len(W[0]) or not len(places):
        return W[0][:0], W[1][:0], W[2][:0]
    q = np.abs(np.einsum("wji,pwj->pwi", W[1], places[:, None] - W[0][None])) - W[2]
    keep = (np.linalg.norm(np.maximum(q, 0), axis=2) < far).any(0)
    return W[0][keep], W[1][keep], W[2][keep]


class Scene:
    """All boxes of a shot at one drawing, as arrays."""

    def __init__(self, shot, i: int, W: tuple | None = None):
        from .fight import blade
        self.acts, self.C, self.R, self.H, self.who, self.what = [], [], [], [], [], []
        t = shot.ts[i]
        for n, a in enumerate(shot.acts.values()):
            if any(x <= t + 1e-6 < y for x, y in a.gone):
                continue
            P = shot.frames(a, i)
            self.acts.append(n)
            for j in JOINTS:
                self._add(P[j].p, P[j].r, HALF[AT[j]], n, AT[j])
            w, k = a.held(t)
            if w:
                g = blade(a, P)
                for along, h in weapon_boxes(w, k):
                    self._add(g.at((0, 0, -along)), g.r, h, n, 100 + (WEAPONS[w][1] == 2))
        for c, r, h in zip(*_near(W, np.array([shot.frames(a, i)["Root"].p for a in shot.acts.values()]), 4.5)) if W else ():
            self._add(c, r, h, -1, 200)
        self.C, self.R, self.H, self.who, self.what = (np.array(x) for x in (self.C, self.R, self.H, self.who, self.what))

    def _add(self, c, r, h, who, what):
        self.C.append(c), self.R.append(r), self.H.append(h), self.who.append(who), self.what.append(what)


def _pairs(who, what) -> tuple:
    """Everything that may not meet: indices and how much is forgiven."""
    I, K, S = [], [], []
    for i in range(len(who)):
        for k in range(i + 1, len(who)):
            a, b, same = what[i], what[k], who[i] == who[k]
            if b == 200:
                if a >= 100:
                    continue
                I.append(i), K.append(k), S.append(0.08)
                continue
            if same:
                if a >= 100 and b >= 100:
                    continue
                if b >= 100:
                    held = {AT["RightWrist"], AT["RightElbow"], *((AT["LeftWrist"], AT["LeftElbow"]) if b > 100 else ())}
                    if a in held:
                        continue
                    s = 0.05
                else:
                    s = OWN.get((a, b))
                    if s is None:
                        continue
            else:
                s = 0.1
            I.append(i), K.append(k), S.append(s)
    return np.array(I), np.array(K), np.array(S)


def meant(shot, t: float) -> dict:
    """Contacts that are wanted at a time: {(who, joint number or 100 for the weapon): share}."""
    out = {}
    acts = list(shot.acts.values())
    for n, a in enumerate(acts):
        for q in a.touches:
            if q["at"] - q["in"] - 0.02 <= t <= q["at"] + q["hold"] + q["out"] + 0.02:
                side = "Left" if q["chain"].startswith("left") else "Right"
                out[n, AT[side + ("Ankle" if "foot" in q["chain"] else "Wrist")]] = 1.0
    return out


def name(shot, who: int, what: int) -> str:
    return "the set" if what == 200 else f"{list(shot.acts.values())[who].who.id} {'weapon' if what >= 100 else JOINTS[what]}"


def clips(shot, least: float = 0.0) -> list[tuple]:
    """Every overlap that shows: (drawing, seconds, what, what, how deep beyond what is forgiven, on the way to the next drawing or not)."""
    W = walls(shot)
    out, scenes = [], [Scene(shot, i, W) for i in range(len(shot.ts))]
    for i, s in enumerate(scenes):
        if not len(s.who):
            continue
        I, K, S = _pairs(s.who, s.what)
        d = depth(s.C[I], s.R[I], s.H[I], s.C[K], s.R[K], s.H[K]) - S
        for n in np.nonzero(d > least)[0]:
            out.append((i, shot.ts[i], name(shot, s.who[I[n]], s.what[I[n]]), name(shot, s.who[K[n]], s.what[K[n]]), round(float(d[n]), 2), False))
        if i + 1 == len(scenes) or (scenes[i + 1].who >= 0).sum() != (s.who >= 0).sum():
            continue
        z = scenes[i + 1]
        far = ((s.what[I] >= 100) != (s.what[K] >= 100)) & (s.what[K] != 200)
        if not far.any():
            continue
        I, K, S = I[far], K[far], S[far]
        ends = np.maximum(d[far], depth(z.C[I], z.R[I], z.H[I], z.C[K], z.R[K], z.H[K]) - S)
        worst = np.full(len(I), -9.0)
        n_ = int((s.who >= 0).sum())
        for x in (0.2, 0.4, 0.6, 0.8):
            C = s.C[:n_] * (1 - x) + z.C[:n_] * x
            R = np.array([slerp_matrix(p, q, x) for p, q in zip(s.R[:n_], z.R[:n_])])
            worst = np.maximum(worst, depth(C[I], R[I], s.H[I], C[K], R[K], s.H[K]) - S)
        for n in np.nonzero((worst > max(least, 0.1)) & (ends <= 0.1))[0]:
            out.append((i, shot.ts[i], name(shot, s.who[I[n]], s.what[I[n]]), name(shot, s.who[K[n]], s.what[K[n]]), round(float(worst[n]), 2), True))
    return out


def deepest(shot, i: int, W) -> float:
    """How deep the worst thing is in another one at one drawing."""
    s = Scene(shot, i, W)
    if not len(s.who):
        return 0.0
    I, K, S = _pairs(s.who, s.what)
    return max(0.0, float(np.max(depth(s.C[I], s.R[I], s.H[I], s.C[K], s.R[K], s.H[K]) - S, initial=0.0)))


# --- apart -----------------------------------------------------------------------------------------------------------------------
# One drawing after the other: which small turns of the joints get everything out of everything, with the hands, the feet and the blades as
# close to their places as they can be. Gauss-Newton with all differences worked out at once.
P_SLIDE, P_ROOT, P_WAIST, P_ARM, P_ELBOW, P_BLADE, P_LEG, P_KNEE = (slice(0, 2), slice(2, 5), slice(5, 8), (slice(8, 11), slice(11, 14)), (14, 15), slice(16, 19), (slice(19, 22), slice(22, 25)), (25, 26))
NP = 27
STIFF = np.zeros(NP)  # what a radian or a stud of each costs
for _s, _w in ((P_SLIDE, 0.8), (P_ROOT, 1.3), (P_WAIST, 1.1), (P_ARM[0], 0.3), (P_ARM[1], 0.3), (P_BLADE, 0.42), (P_LEG[0], 0.8), (P_LEG[1], 0.8)):
    STIFF[_s] = _w
STIFF[[*P_ELBOW]], STIFF[[*P_KNEE]] = 0.26, 0.7
C0 = np.array([R15[j][1] for j in JOINTS], float)
C1 = np.array([R15[j][2] for j in JOINTS], float)
UP = [AT[R15[j][0]] if R15[j][0] else -1 for j in JOINTS]


def _turns(w: np.ndarray) -> np.ndarray:
    """Rotation vectors as matrices, any number at once."""
    a = np.linalg.norm(w, axis=-1)[..., None, None]
    x, y, z = w[..., 0], w[..., 1], w[..., 2]
    o = np.zeros_like(x)
    K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2)
    b = np.maximum(a, 1e-9)
    return np.eye(3) + np.sin(b) / b * K + (1 - np.cos(b)) / b**2 * (K @ K)


def _vector(R: np.ndarray) -> np.ndarray:
    """The rotation vector of matrices."""
    c = np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1)
    a = np.arccos(c)
    v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9) * a[..., None]


class _Body:
    """One character at one drawing, ready to be bent in many ways at once."""

    def __init__(self, shot, a, i: int):
        from .look import GRIP
        P, W = a.rows[i], shot.frames(a, i)
        self.act, self.root = a, a.roots[i]
        self.p = np.array([P[j].p if j in P else np.zeros(3) for j in JOINTS])
        self.r = np.array([P[j].r if j in P else np.eye(3) for j in JOINTS])
        self.C, self.R = np.array([W[j].p for j in JOINTS]), np.array([W[j].r for j in JOINTS])
        w, k = a.held(shot.ts[i])
        self.weapon = w
        self.pieces = weapon_boxes(w, k) if w else []
        self.grip = GRIP
        rw = AT["RightWrist"]
        self.blade = (self.C[rw], self.R[rw] @ GRIP)
        self.both = False
        if w:  # the other hand is on the shaft
            u, q = -self.blade[1][:, 2], self.C[AT["LeftWrist"]] - self.blade[0]
            self.along = float(q @ u)
            self.both = float(np.linalg.norm(q - u * self.along)) < 0.42 and -2.6 < self.along < 4
        ang = lambda j: math.atan2(self.r[AT[j]][2, 1], self.r[AT[j]][1, 1])
        self.low, self.high = np.full(NP, -9.0), np.full(NP, 9.0)
        for n, s in enumerate(("Left", "Right")):
            e, kn = ang(s + "Elbow"), ang(s + "Knee")
            self.low[P_ELBOW[n]], self.high[P_ELBOW[n]] = min(0.0, 0.03 - e), max(0.0, 2.6 - e)
            self.low[P_KNEE[n]], self.high[P_KNEE[n]] = min(0.0, -2.6 - kn), max(0.0, -0.03 - kn)
        self.what = np.array([*range(15), *[100 + (self.both or WEAPONS[w][1] == 2) for _ in self.pieces]] if w else [*range(15)])
        self.H = np.array([*HALF, *[h for _, h in self.pieces]])
        self.planted = {s: bool(a.facts[i]["planted"][s]) for s in ("left", "right")} if a.facts else {"left": True, "right": True}

    def bend(self, q: np.ndarray, joints: bool = False):
        """Boxes for many sets of small turns: middles and turns, (sets, boxes, …)."""
        B = len(q)
        C, R, local = np.zeros((B, 15, 3)), np.zeros((B, 15, 3, 3)), {}
        T = {AT["Waist"]: _turns(q[:, P_WAIST])}
        for n, s in enumerate(("Left", "Right")):
            T[AT[s + "Shoulder"]], T[AT[s + "Hip"]] = _turns(q[:, P_ARM[n]]), _turns(q[:, P_LEG[n]])
        x = np.zeros((B, 3))
        base = np.broadcast_to(self.root.r, (B, 3, 3))
        slide = np.stack([q[:, 0], np.zeros(B), q[:, 1]], -1)
        for j in range(15):
            u, name_ = UP[j], JOINTS[j]
            Pc, Pr = (self.root.p + slide, base) if u < 0 else (C[:, u], R[:, u])
            r = np.broadcast_to(self.r[j], (B, 3, 3))
            p = np.broadcast_to(self.p[j], (B, 3))
            if u < 0:
                p = p + q[:, P_ROOT]
            if j in T:
                r = T[j] @ r
            elif name_.endswith("Elbow") or name_.endswith("Knee"):
                x = np.zeros((B, 3))
                x[:, 0] = q[:, (P_ELBOW if name_.endswith("Elbow") else P_KNEE)[name_.startswith("Right")]]
                r = r @ _turns(x)
            at = Pc + np.einsum("bij,j->bi", Pr, C0[j]) + np.einsum("bij,bj->bi", Pr, p)
            turn = Pr @ r
            if name_.endswith("Ankle"):  # a foot stays as it stands
                turn = np.broadcast_to(self.R[j], (B, 3, 3))
            elif name_ == "RightWrist" and self.weapon:  # a blade points where it did, unless it is told otherwise
                turn = _turns(q[:, P_BLADE]) @ self.R[j]
            C[:, j], R[:, j] = at - np.einsum("bij,j->bi", turn, C1[j]), turn
            if joints:
                local[j] = np.swapaxes(Pr, 1, 2) @ turn
        if joints:
            return C, R, local
        if self.pieces:
            rw = AT["RightWrist"]
            G = R[:, rw] @ self.grip
            C = np.concatenate([C, np.stack([C[:, rw] - G[:, :, 2] * along for along, _ in self.pieces], 1)], 1)
            R = np.concatenate([R, np.repeat(G[:, None], len(self.pieces), 1)], 1)
        return C, R

    def write(self, a, i: int, q: np.ndarray) -> None:
        C, R, local = self.bend(q[None], joints=True)
        P = dict(a.rows[i])
        for j, r in local.items():
            u, _, V = np.linalg.svd(r[0])
            P[JOINTS[j]] = CF(self.p[j] + (q[P_ROOT] if j == 0 else 0), u @ V)
        a.rows[i], a.world[i] = P, None
        a.roots[i] = CF(a.roots[i].p + np.array([q[0], 0, q[1]]), a.roots[i].r)


def _anchors(shot, bodies, i: int) -> list[tuple]:
    """Hands and feet that belong somewhere: (body, joint, on which body, on which joint or box, place there, weight)."""
    t, out, acts = shot.ts[i], [], [b.act for b in bodies]
    from .fight import SPOTS, Act
    for n, b in enumerate(bodies):
        taken = set()
        for q in b.act.touches:
            w = 1.0 if q["at"] - 1e-6 <= t <= q["at"] + q["hold"] + 1e-6 else max(0.0, 1 - (q["at"] - t) / max(1e-6, q["in"])) if t < q["at"] else max(0.0, 1 - (t - q["at"] - q["hold"]) / max(1e-6, q["out"]))
            w *= q["weight"]
            if w < 0.2:
                continue
            side = "Left" if q["chain"].startswith("left") else "Right"
            j = AT[side + ("Ankle" if "foot" in q["chain"] else "Wrist")]
            to = q["to"]
            if not callable(to) and isinstance(to[0], Act) and to[0] in acts:
                m = acts.index(to[0])
                k = AT["RightWrist"] if to[1] == "blade" else AT[SPOTS[to[1]][0]]
                o = bodies[m]
                out.append((n, j, m, k, o.R[k].T @ (b.C[j] - o.C[k]), 3.5 * w))
            else:
                out.append((n, j, -1, 0, b.C[j].copy(), 3.0 * w))
            taken.add(j)
        for s in ("Left", "Right"):
            j = AT[s + "Ankle"]
            if j not in taken:
                out.append((n, j, -1, 0, b.C[j].copy(), 5.0 if b.planted[s.lower()] else 0.8))
            j = AT[s + "Wrist"]
            if j not in taken and s == "Left" and b.both:
                k = AT["RightWrist"]
                out.append((n, j, n, k, b.R[k].T @ (b.C[j] - b.C[k]), 4.0))
            elif j not in taken:
                out.append((n, j, -1, 0, b.C[j].copy(), 0.55))
    return out


BETWEEN = (0.3, 0.6, 0.85)


def _solve(shot, i: int, start, before, after, tries: int = 9, beside=(), W=None):
    """The turns for one drawing. `start` = where to begin, before and after = the turns of the drawings next to it, beside = the boxes of
    those drawings, so that a blade goes round a body on its way too."""
    t = shot.ts[i]
    bodies = [_Body(shot, a, i) for a in shot.acts.values() if not any(x <= t + 1e-6 < y for x, y in a.gone)]
    if not bodies:
        return bodies, None, 0.0
    N = len(bodies)
    q = np.concatenate([start.get(b.act.who.id, np.zeros(NP)) for b in bodies])
    lo, hi = np.concatenate([b.low for b in bodies]), np.concatenate([b.high for b in bodies])
    who = np.concatenate([[n] * len(b.what) for n, b in enumerate(bodies)])
    what, H = np.concatenate([b.what for b in bodies]), np.concatenate([b.H for b in bodies])
    first = np.cumsum([0, *[len(b.what) for b in bodies]])
    n_all = len(who)
    Wc, Wr, Wh = _near(W, np.array([b.C[0] for b in bodies])) if W else (np.zeros((0, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3)))
    who, what, H = np.append(who, [-1] * len(Wc)), np.append(what, [200] * len(Wc)), np.concatenate([H, Wh])
    I, K, S = _pairs(who, what)
    hold = _anchors(shot, bodies, i)
    stiff = np.tile(STIFF, N)
    # what a body does to stay out of another is the same in two drawings that are close to each other, the more so the slower the film runs there
    ties = [(np.concatenate([x.get(b.act.who.id, np.zeros(NP)) for b in bodies]), 0.45 * min(1.7, max(1.0, 0.042 / max(1e-3, abs(shot.ts[k] - t))))) for x, k in ((before, i - 1), (after, i + 1)) if x is not None and 0 <= k < len(shot.ts)]

    def boxes(Q):
        X = [b.bend(Q[:, n * NP:(n + 1) * NP]) for n, b in enumerate(bodies)]
        still = lambda a: np.broadcast_to(a, (len(Q), *a.shape))
        return np.concatenate([*[x[0] for x in X], still(Wc)], 1), np.concatenate([*[x[1] for x in X], still(Wr)], 1)

    # the way of every blade from the drawing before and to the one after
    ways = []
    for old in beside:
        if old is None or len(old[0]) != n_all:
            continue
        for n, b in enumerate(bodies):
            ps = np.arange(first[n] + 15, first[n + 1])
            for p in ps:
                foe = np.array([k for k in range(len(who)) if what[k] < 100 and not (who[k] == n and (what[k] in (AT["RightWrist"], AT["RightElbow"]) or what[p] > 100 and what[k] in (AT["LeftWrist"], AT["LeftElbow"])))])
                ways.append((old, p, first[n] + AT["RightWrist"], b.pieces[p - first[n] - 15][0], foe))

    def sweep(C, R, close=None):
        """How deep blades are in somebody on their way. close = for every way and every place on it, whom to look at: whoever is far off costs time and changes nothing."""
        m = -1
        for (C_, R_), p, rw, along, foes in ways:
            if close is not None and not any(len(close[m + 1 + n]) for n in range(len(BETWEEN))):
                m += len(BETWEEN)
                continue
            rel = _vector(R_[p].T @ R[:, p])
            for x in BETWEEN:
                m += 1
                foe = foes if close is None else close[m]
                if not len(foe):
                    continue
                G = R_[p] @ _turns(rel * x)
                c = C_[rw] * (1 - x) + C[:, rw] * x - G[:, :, 2] * along
                cb, rb = C_[foe] * (1 - x) + C[:, foe] * x, (np.broadcast_to(R_[foe], (len(C), len(foe), 3, 3)) if x < 0.5 else R[:, foe])
                yield depth(c[:, None], G[:, None], H[p], cb, rb, H[foe]) - 0.05

    def off(Q, use, close):
        C, R = boxes(Q)
        i_, k_, s_ = I[use], K[use], S[use]
        D = depth(C[:, i_], R[:, i_], H[i_], C[:, k_], R[:, k_], H[k_]) - s_ + 0.015
        rows = [np.maximum(0, D) * 9.0] + [np.maximum(0, d) * 5.0 for d in sweep(C, R, close)]
        for n, j, m, k, place, w in hold:
            P = C[:, first[n] + j]
            goal = place if m < 0 else C[:, first[m] + k] + np.einsum("bij,j->bi", R[:, first[m] + k], place)
            rows.append((P - goal) * w)
        rows.append(Q * stiff)
        for x, w in ties:
            rows.append((Q - x) * stiff * w)
        return np.concatenate(rows, 1), D

    C, R = boxes(q[None])
    d0 = depth(C[:, I], R[:, I], H[I], C[:, K], R[:, K], H[K])[0] - S
    d1 = list(sweep(C, R))
    if d0.max(initial=-1) <= 0.0 and not any((d > 0).any() for d in d1) and not np.abs(q).any() and not any(np.abs(x).any() for x, _ in ties):
        return bodies, q, 0.0
    lam = 1e-3
    eye = np.eye(N * NP) * 1e-4
    use = d0 > -0.9
    cost = None
    for n_ in range(tries):
        if n_:
            C, R = boxes(q[None])
            d1 = list(sweep(C, R))
        close = [ways[m // len(BETWEEN)][4][d[0] > -1.5] for m, d in enumerate(d1)]
        rr, _ = off(np.concatenate([q[None], q + eye]), use, close)
        cost = float((rr[0] ** 2).sum())
        J = (rr[1:] - rr[0]).T / 1e-4
        A, g = J.T @ J, J.T @ rr[0]
        for _ in range(4):
            step = -np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-3), g)
            step = np.clip(step, -0.5, 0.5)
            z = np.clip(q + step, lo, hi)
            r2, _ = off(z[None], use, close)
            c2 = float((r2**2).sum())
            if c2 < cost:
                break
            lam *= 6
        else:
            break
        gain, q, cost, lam = cost - c2, z, c2, max(1e-5, lam / 4)
        if gain < 0.01 * max(0.3, cost):
            break
    C, R = boxes(q[None])
    left = float((depth(C[:, I], R[:, I], H[I], C[:, K], R[:, K], H[K])[0] - S).max(initial=-1))
    return bodies, q, left


def _on_the_floor(shot, a, i: int) -> None:
    """Whoever is pushed out of somebody who sits on them does not go down through the floor for it."""
    P = shot.frames(a, i)
    low = min(float(P[j].p[1] - np.abs(P[j].r[1]) @ HALF[AT[j]]) for j in ("Neck", "Waist", "Root"))
    if low < -0.05:
        a.roots[i] = CF((0.0, -low, 0.0)) * a.roots[i]
        a.world[i] = None


def part(shot, rounds: int = 2) -> None:
    """Gets everybody in a shot out of everybody, and everybody's arms and blade out of themselves."""
    n = len(shot.ts)
    if not shot.acts:
        return
    W = walls(shot)
    turns: list[dict] = [{} for _ in range(n)]
    seen: list = [None] * n
    deep = np.zeros(n)

    def keep(i, bodies, q, left):
        X = [b.bend(q[None, m * NP:(m + 1) * NP]) for m, b in enumerate(bodies)]
        seen[i] = np.concatenate([x[0][0] for x in X]), np.concatenate([x[1][0] for x in X])
        turns[i], deep[i] = {b.act.who.id: q[m * NP:(m + 1) * NP] for m, b in enumerate(bodies)}, left

    for k in range(rounds):
        order = range(n) if k % 2 == 0 else range(n - 1, -1, -1)
        for i in order:
            before = turns[i - 1] if i and (k or turns[i - 1]) else None
            after = turns[i + 1] if k and i + 1 < n else None
            beside = (seen[i - 1] if i else None, seen[i + 1] if k and i + 1 < n else None)
            bodies, q, left = _solve(shot, i, turns[i] or (before or {}), before, after, 9 if k == 0 else 5, beside, W)
            if q is not None:
                keep(i, bodies, q, left)
    hopeless = 0
    for i in np.nonzero(deep > 0.1)[0]:  # stuck on the wrong side of something: begin again with the arms somewhere else
        found = None
        if hopeless >= 3 and hopeless % 6 and deep[i - 1] > 0.1:  # nothing helped in the drawings before this one either
            hopeless += 1
            continue
        around = [turns[j] for j in (i - 1, i + 1) if 0 <= j < n and turns[j]]
        near = {w: np.mean([x[w] for x in around if w in x], axis=0) for w in turns[i] if any(w in x for x in around)}
        for raise_, out in ((0, 0), (0.9, 0), (-0.9, 0), (0, 0.8), (0, -0.8), (0.8, 0.7)):
            start = {}
            for w, q in turns[i].items():
                start[w] = near.get(w, q).copy()
                for m, side in ((0, -1), (1, 1)):
                    start[w][P_ARM[m]] += (raise_, 0, out * side)
            bodies, q, left = _solve(shot, i, start, *(turns[j] if 0 <= j < n and turns[j] else None for j in (i - 1, i + 1)), 9, tuple(seen[j] if 0 <= j < n else None for j in (i - 1, i + 1)), W)
            if q is None:
                continue
            far = sum(float(np.linalg.norm(q[m * NP:(m + 1) * NP] - near[b.act.who.id])) for m, b in enumerate(bodies) if b.act.who.id in near)
            if left < deep[i] - 0.02 and (found is None or max(left, 0.04) + 0.03 * far < found[0]):
                found = max(left, 0.04) + 0.03 * far, bodies, q, left
            if found and found[3] < 0.03:
                break
        hopeless = 0 if found else hopeless + 1
        if found:
            keep(i, *found[1:])
    for i in range(n):
        for a in shot.acts.values():
            q = turns[i].get(a.who.id)
            if q is not None and np.abs(q).max() > 1e-4:
                _Body(shot, a, i).write(a, i, q)
                _on_the_floor(shot, a, i)
    shot.apart = turns
