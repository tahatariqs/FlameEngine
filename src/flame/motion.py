"""Flame Motion: rigs, pose clips, planted feet and reaching hands on the shared timeline.

Angles are degrees in each joint's own axes (R15 convention: +X swings an arm or leg forward; knees bend with -X).
The Luau twin is runtime/roblox/Flame/Motion/Rig.luau.
"""
from __future__ import annotations

import bisect
import math
from pathlib import Path

import jsonschema
import numpy as np

from . import schema as S
from .core import ID_RE, Diagnostic, FlameError, read_json
from .curves import EASES, compile_curve, ease, sample
from .xform import CF, euler_yxz, slerp_matrix, unit

# joint: (parent joint, C0 position in the parent part, C1 position in this part). Standard block R15 proportions.
R15 = {
    "Root": (None, (0, -1, 0), (0, -0.2, 0)), "Waist": ("Root", (0, 0.2, 0), (0, -0.8, 0)), "Neck": ("Waist", (0, 0.8, 0), (0, -0.5, 0)),
    "LeftShoulder": ("Waist", (-1, 0.563, 0), (0.5, 0.394, 0)), "LeftElbow": ("LeftShoulder", (0, -0.334, 0), (0, 0.259, 0)),
    "LeftWrist": ("LeftElbow", (0, -0.5, 0), (0, 0.125, 0)),
    "RightShoulder": ("Waist", (1, 0.563, 0), (-0.5, 0.394, 0)), "RightElbow": ("RightShoulder", (0, -0.334, 0), (0, 0.259, 0)),
    "RightWrist": ("RightElbow", (0, -0.5, 0), (0, 0.125, 0)),
    "LeftHip": ("Root", (-0.5, -0.2, 0), (0, 0.421, 0)), "LeftKnee": ("LeftHip", (0, -0.401, 0), (0, 0.379, 0)),
    "LeftAnkle": ("LeftKnee", (0, -0.548, 0), (0, 0.102, 0)),
    "RightHip": ("Root", (0.5, -0.2, 0), (0, 0.421, 0)), "RightKnee": ("RightHip", (0, -0.401, 0), (0, 0.379, 0)),
    "RightAnkle": ("RightKnee", (0, -0.548, 0), (0, 0.102, 0)),
}
PART = {"Root": "LowerTorso", "Waist": "UpperTorso", "Neck": "Head", **{f"{s}{j}": f"{s}{p}" for s in ("Left", "Right") for j, p in
        (("Shoulder", "UpperArm"), ("Elbow", "LowerArm"), ("Wrist", "Hand"), ("Hip", "UpperLeg"), ("Knee", "LowerLeg"), ("Ankle", "Foot"))}}
JOINT = {p: j for j, p in PART.items()}
CHAINS = {"left-hand": ("LeftShoulder", "LeftElbow", "LeftWrist", 1), "right-hand": ("RightShoulder", "RightElbow", "RightWrist", 1),
          "left-foot": ("LeftHip", "LeftKnee", "LeftAnkle", -1), "right-foot": ("RightHip", "RightKnee", "RightAnkle", -1)}
POLES = {"left-hand": (-0.35, -0.3, 1), "right-hand": (0.35, -0.3, 1), "left-foot": (0, 0.1, -1), "right-foot": (0, 0.1, -1)}
SIZES = {"Root": (2, 0.4, 1), "Waist": (2, 1.6, 1), "Neck": (1.2, 1.2, 1.2), "LeftShoulder": (1, 1.17, 1), "LeftElbow": (1, 1.05, 1), "LeftWrist": (1, 0.3, 1),
         "RightShoulder": (1, 1.17, 1), "RightElbow": (1, 1.05, 1), "RightWrist": (1, 0.3, 1), "LeftHip": (1, 1.22, 1), "LeftKnee": (1, 1.19, 1), "LeftAnkle": (1, 0.3, 1),
         "RightHip": (1, 1.22, 1), "RightKnee": (1, 1.19, 1), "RightAnkle": (1, 0.3, 1)}  # each part's box, for pictures and floor checks
STAND = 3.0  # root part height above the floor for these proportions

ROT = {"anyOf": [S.VEC3, S.obj({"rot": S.VEC3, "move": S.VEC3})]}
CLIP_SCHEMA = S.obj({
    "id": S.ID, "title": S.TEXT, "rig": {"enum": ["r15"]}, "durationSeconds": S.num(0.05, 120), "loop": S.BOOL,
    "keys": {"type": "array", "minItems": 1, "maxItems": 6000, "items": S.obj({"t": S.num(0, 120), "label": S.TEXT, "ease": {"enum": list(EASES[:-1])},
             "pose": {"type": "object", "propertyNames": {"enum": list(R15)}, "additionalProperties": ROT}}, ["t", "pose"])},
    "markers": {"type": "array", "maxItems": 40, "items": S.obj({"id": S.ID, "time": S.num(0, 120)}, ["id", "time"])},
    "contacts": {"type": "array", "maxItems": 40, "items": S.obj({"limb": {"enum": list(CHAINS)}, "from": S.num(0, 60), "to": S.num(0, 60), "flat": S.BOOL}, ["limb", "from", "to"])},
    "travel": {"type": "array", "maxItems": 64, "items": {"type": "array", "prefixItems": [S.num(0, 60), S.num(-400, 400), S.num(-400, 400), S.num(-3600, 3600)], "minItems": 4, "maxItems": 4}},  # where the whole character walks to: seconds, right, forward, degrees to the left
    "cut": S.obj({"time": S.num(0, 120), "from": S.ID, "hips": S.VEC3, "parts": {"type": "array", "maxItems": 15}, "faces": {"type": "array", "maxItems": 24}, "roads": {"type": "object"}}, ["time", "from", "hips", "parts", "roads"]),  # cut in two: flame_motion.split.for_game
}, ["id", "rig", "durationSeconds", "keys"])


def load_clip(root: Path, cid: str) -> dict:
    if not ID_RE.match(cid):
        raise FlameError(f"'{cid}' is not a valid clip ID.", "invalid-id")
    c = read_json(root / "clips" / f"{cid}.json")
    errs = [Diagnostic("error", "schema", e.message[:240], f"clips/{cid}: " + ".".join(str(x) for x in e.absolute_path))
            for e in jsonschema.Draft202012Validator(CLIP_SCHEMA).iter_errors(c)]
    if not errs:
        ts = [k["t"] for k in c["keys"]]
        if any(b <= a for a, b in zip(ts, ts[1:])) or ts[-1] > c["durationSeconds"] + 1e-9:
            errs.append(Diagnostic("error", "curve-order", "Poses must move forward in time and end inside the clip.", f"clips/{cid}: keys"))
        for k in c.get("contacts", []):
            if not 0 <= k["from"] < k["to"] <= c["durationSeconds"] + 1e-9:
                errs.append(Diagnostic("error", "contact-range", "A contact must start before it ends, inside the clip.", f"clips/{cid}: contacts"))
    if errs:
        raise FlameError(f"Clip '{cid}' has {len(errs)} problem(s).", diagnostics=errs)
    return c


def compile_clip(c: dict) -> dict:
    """One rotation track per joint, holding only the keys that mention it, plus a root offset curve."""
    joints: dict = {}
    move = []
    for k in c["keys"]:
        for j, v in k["pose"].items():
            rot = v if isinstance(v, list) else v.get("rot")
            if rot is not None:
                tr = joints.setdefault(j, {"t": [], "m": [], "e": [], "p": []})
                tr["t"].append(k["t"])
                tr["m"] += [round(float(x), 7) for x in euler_yxz(rot).reshape(-1)]
                tr["e"].append(EASES.index(k.get("ease", "smooth")))
                tr["p"] += [float(x) for x in v["move"]] if j != "Root" and isinstance(v, dict) and "move" in v else [0.0, 0.0, 0.0]  # a limb drawn longer than it is
            elif j != "Root":
                raise FlameError("A joint that moves needs its rotation in the same key.", "clip-move", f"clips/{c['id']}: {j} at {k['t']:g} s", 'Write {"rot": [x, y, z], "move": [x, y, z]}.')
            if j == "Root" and isinstance(v, dict) and "move" in v:
                move.append({"t": k["t"], "v": [float(x) for x in v["move"]], "ease": "constant" if k.get("ease") == "constant" else "monotone"})
    for tr in joints.values():
        if not any(tr["p"]):
            del tr["p"]
    joints = _packed(joints)
    out = {"id": c["id"], "duration": c["durationSeconds"], "loop": c.get("loop", False), "joints": joints,
           "move": compile_curve(move or [{"t": 0, "v": [0, 0, 0], "ease": "linear"}], 3),
           "markers": [{"id": m["id"], "t": m["time"]} for m in c.get("markers", [])], "contacts": [], **({"cut": c["cut"]} if "cut" in c else {})}
    for k in c.get("contacts", []):  # where the limb is when it lands, in the root part's rest frame
        pose = pose_at(out, k["from"])
        end = CHAINS[k["limb"]][2]
        cf = forward(pose)[1][end]
        flat = k.get("flat", "foot" in k["limb"])
        if flat:  # a planted foot stands level, as high as it does at rest; "flat": false keeps the authored tiptoe
            cf = CF((cf.p[0], forward({})[1][end].p[1], cf.p[2]), level(cf.r))
        out["contacts"].append({"limb": k["limb"], "from": k["from"], "to": k["to"], "flat": flat, "p": [round(float(x), 6) for x in cf.p], "m": [round(float(x), 7) for x in cf.r.reshape(-1)]})
    return out


LONG = 120  # from so many poses on a clip is kept as text: a fight of a minute would fill megabytes with numbers


def _digits(xs) -> str:
    """Numbers from -1 to 1 as three characters each, 90 values a character: exact to a hundred-thousandth, and plain text in a script."""
    out = []
    for x in xs:
        n = max(0, min(728999, round((float(x) + 1) * 364499.5)))
        for d in (n // 8100, n // 90 % 90, n % 90):
            out.append(chr(35 + d + (d > 56)))
    return "".join(out)


def _packed(joints: dict) -> dict:
    """Long tracks with every joint in every pose: one list of times for all, the turns as quaternions in text."""
    from .xform import quaternion
    first = next(iter(joints.values()), None)
    if first is None or len(first["t"]) < LONG or any(tr["t"] != first["t"] or tr["e"] != first["e"] for tr in joints.values()):
        return joints
    out = {}
    for j, tr in joints.items():
        q = []
        for i in range(len(tr["t"])):
            w, *v = quaternion(np.array(tr["m"][i * 9:i * 9 + 9]).reshape(3, 3))
            q += [-x for x in v] if w < 0 else v
        out[j] = {"q": _digits(q)}
        if "p" in tr:  # studs, seldom more than one
            out[j]["o"] = _digits(max(-1.0, min(1.0, x / 4)) for x in tr["p"])
    return {"": {"t": first["t"], "e": first["e"]}, **out}


_open: dict = {}


def opened(joints: dict) -> dict:
    """The tracks of a clip with their numbers, however they were kept."""
    if "" not in joints:
        return joints
    k = id(joints)
    if k not in _open or _open[k][0] is not joints:
        def nums(s):
            d = np.frombuffer(s.encode(), np.uint8).astype(int) - 35
            d = (d - (d > 56)).reshape(-1, 3)
            return (d @ (8100, 90, 1)) / 364499.5 - 1
        out = {}
        for j, tr in joints.items():
            if j:
                v = nums(tr["q"]).reshape(-1, 3)
                w = np.sqrt(np.maximum(0, 1 - (v * v).sum(1)))
                x, y, z = v.T
                M = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1)
                out[j] = {**joints[""], "m": M.reshape(-1).tolist(), **({"p": (nums(tr["o"]) * 4).tolist()} if "o" in tr else {})}
        if len(_open) > 8:
            _open.clear()
        _open[k] = joints, out
    return _open[k][1]


def pose_at(clip: dict, t: float) -> dict[str, CF]:
    if clip["loop"]:
        t = t % clip["duration"]
    out = {}
    for j, tr in opened(clip["joints"]).items():
        T, off = tr["t"], tr.get("p")
        M = lambda i: np.array(tr["m"][i * 9:i * 9 + 9]).reshape(3, 3)
        O = lambda i: np.array(off[i * 3:i * 3 + 3]) if off else np.zeros(3)
        k, x = (0, 0.0) if t <= T[0] else (len(T) - 1, 0.0) if t >= T[-1] else (bisect.bisect_right(T, t) - 1, None)
        if x is None:
            x = ease(tr["e"][k], (t - T[k]) / (T[k + 1] - T[k]))
        out[j] = CF(O(k) + (O(k + 1) - O(k)) * x, slerp_matrix(M(k), M(k + 1), x)) if x > 0 else CF(O(k), M(k))
    mv = sample(clip["move"], t)
    if any(mv) or "Root" in out:
        out["Root"] = CF(mv, out["Root"].r if "Root" in out else None)
    return out


def forward(pose: dict[str, CF], rig: dict = R15, root: CF | None = None) -> tuple[dict[str, CF], dict[str, CF]]:
    """(joint frames, part frames keyed by joint name). Part1 = Part0 * C0 * Transform * C1^-1, as in Motor6D."""
    J, P = {}, {}
    for j, (parent, c0, c1) in rig.items():
        base = P[parent] if parent else (root or CF())
        J[j] = base * CF(c0) * pose.get(j, CF())
        P[j] = J[j] * CF(tuple(-x for x in c1))
    return J, P


def _basis(x, y):
    y = unit(y)
    x = np.asarray(x, float)
    x = x - y * float(x @ y)
    x = unit(x) if np.linalg.norm(x) > 1e-6 else unit(np.cross(y, (0, 0, 1)))
    return np.column_stack([x, y, np.cross(x, y)])


def solve_limb(pose: dict, chain: str, target: CF, weight: float, rig: dict = R15, root: CF | None = None, pole=None, keep_end_rotation=False) -> dict:
    """Two-bone IK. Out-of-reach targets clamp to a nearly straight limb instead of snapping or producing NaN."""
    if weight <= 0:
        return pose
    a, b, e, sign = CHAINS[chain]
    J, P = forward(pose, rig, root)
    parent = P[rig[a][0]]
    S0 = J[a].p
    b1 = np.subtract(rig[b][1], rig[a][2])
    foot = "foot" in chain
    b2 = np.subtract(rig[e][1], rig[b][2]) if foot else np.subtract(np.subtract(rig[e][1], rig[b][2]), rig[e][2])
    l1, l2 = np.linalg.norm(b1), np.linalg.norm(b2)
    goal = target.at(rig[e][2]) if foot else target.p  # feet aim the ankle joint so the sole keeps its plane
    d = goal - S0
    dist = float(np.linalg.norm(d))
    d = d / dist if dist > 1e-6 else np.array([0.0, -1, 0])
    dist = min(l1 + l2 - 1e-3, max(abs(l1 - l2) + 1e-3, dist))
    frame = (root or CF()).r
    pv = frame @ np.asarray(pole if pole is not None else POLES[chain], float)
    pp = pv - d * float(pv @ d)
    pp = unit(pp) if np.linalg.norm(pp) > 1e-4 else unit(np.cross(d, frame @ np.array([1.0, 0, 0])))
    ca = max(-1.0, min(1.0, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
    mid = S0 + d * (ca * l1) + pp * (math.sqrt(1 - ca * ca) * l1)
    end = S0 + d * dist
    x = sign * np.cross(pp, d)
    up = _basis(x, -(mid - S0)) @ _basis((1, 0, 0), -b1).T
    lo = _basis(x, -(end - mid)) @ _basis((1, 0, 0), -b2).T
    out = dict(pose)
    ident = CF()
    out[a] = CF((0, 0, 0), slerp_matrix(pose.get(a, ident).r, parent.r.T @ up, weight))
    out[b] = CF((0, 0, 0), slerp_matrix(pose.get(b, ident).r, up.T @ lo, weight))
    if foot or keep_end_rotation:
        out[e] = CF((0, 0, 0), slerp_matrix(pose.get(e, ident).r, lo.T @ target.r, weight))
    return out


BLEND = 0.12


def level(r):
    """Keep only the turn about the vertical axis."""
    f = np.array([r[0, 2], 0, r[2, 2]])
    n = np.linalg.norm(f)
    if n < 1e-4:
        return np.eye(3)
    f = f / n
    return np.column_stack([np.cross((0, 1, 0), f), (0, 1, 0), f])


def contact_weight(k: dict, t: float) -> float:
    """Full while planted, easing in just before landing and out after lift-off so the limb never pops."""
    if k["from"] <= t <= k["to"]:
        return 1.0
    x = 1 - (k["from"] - t if t < k["from"] else t - k["to"]) / BLEND
    return max(0.0, x * x * (3 - 2 * x)) if x > 0 else 0.0


def solve_clip(clip: dict, t: float, rig: dict = R15) -> dict[str, CF]:
    pose = pose_at(clip, t)
    for k in clip["contacts"]:
        w = contact_weight(k, t)
        if w > 0:
            pose = solve_limb(pose, k["limb"], CF(k["p"], np.array(k["m"]).reshape(3, 3)), w, rig)
    return pose


def clip_report(clip: dict, fps: int = 60) -> list[Diagnostic]:
    """Motion problems a picture can hide: sliding contacts, floor penetration, snaps and poor balance."""
    out, n = [], max(2, int(clip["duration"] * fps))
    prev, worst = None, {"snap": (0.0, 0.0, ""), "under": (0.0, 0.0)}
    slide: dict[int, float] = {}
    off_balance = []
    for i in range(n + 1):
        t = clip["duration"] * i / n
        pose = solve_clip(clip, t)
        J, P = forward(pose)
        for idx, k in enumerate(clip["contacts"]):
            if k["from"] <= t <= k["to"]:
                slide[idx] = max(slide.get(idx, 0), float(np.linalg.norm(P[CHAINS[k["limb"]][2]].p - np.array(k["p"]))))
        for f in ("LeftAnkle", "RightAnkle"):
            low = min(P[f].at((x, -0.15, z))[1] for x in (-0.4, 0.4) for z in (-0.5, 0.5)) + STAND
            if low < worst["under"][0]:
                worst["under"] = (low, t)
        com = sum(P[j].p * w for j, w in (("Root", 0.15), ("Waist", 0.35), ("Neck", 0.08), ("LeftHip", 0.1), ("RightHip", 0.1), ("LeftKnee", 0.05), ("RightKnee", 0.05),
                                         ("LeftShoulder", 0.03), ("RightShoulder", 0.03), ("LeftElbow", 0.03), ("RightElbow", 0.03)))
        feet = [P[CHAINS[k["limb"]][2]].p for k in clip["contacts"] if "foot" in k["limb"] and k["from"] <= t <= k["to"]]
        if feet:
            xs, zs = [f[0] for f in feet], [f[2] for f in feet]
            dx = max(min(xs) - 0.6 - com[0], com[0] - max(xs) - 0.6, 0)
            dz = max(min(zs) - 0.8 - com[2], com[2] - max(zs) - 0.8, 0)
            if math.hypot(dx, dz) > 0.35:
                off_balance.append(t)
        if prev:
            for j in pose:
                a = prev.get(j, CF()).r.T @ pose[j].r
                w = math.degrees(math.acos(max(-1, min(1, (np.trace(a) - 1) / 2)))) * fps
                if w > worst["snap"][0]:
                    worst["snap"] = (w, t, j)
        prev = pose
    for idx, s in slide.items():
        k = clip["contacts"][idx]
        if s > 0.05:
            out.append(Diagnostic("warning", "foot-slide", f"{k['limb']} drifts {s:.2f} studs while planted from {k['from']:g} to {k['to']:g} s; the pose asks for more reach than the limb has.",
                                  f"contacts[{idx}]", "Lower or shift the root during that contact."))
    if worst["under"][0] < -0.12:
        out.append(Diagnostic("warning", "floor-clip", f"A foot goes {-worst['under'][0]:.2f} studs below the floor at {worst['under'][1]:.2f} s.", fix="Raise the root or add a contact."))
    if worst["snap"][0] > 1500:
        out.append(Diagnostic("warning", "joint-snap", f"{worst['snap'][2]} turns at {worst['snap'][0]:.0f} deg/s near {worst['snap'][1]:.2f} s.", fix="Add a breakdown pose or more time."))
    if off_balance:
        out.append(Diagnostic("info", "off-balance", f"The body's mass leaves the planted feet between {off_balance[0]:.2f} and {off_balance[-1]:.2f} s. Fine for a lunge, odd for a slow lift."))
    return out


def keyframe_sequence(clip: dict, fps: int = 30, priority: int = 2, mask: list | None = None) -> str:
    """An .rbxmx KeyframeSequence with IK baked in, for the Animation Editor's normal import and ownership route.
    priority is the number of an Enum.AnimationPriority; joints outside the mask get weight 0, so other animations keep them."""
    from xml.sax.saxutils import escape
    ref = iter(range(1, 10**9))
    kids: dict = {}
    for j, (p, *_r) in R15.items():
        kids.setdefault(p, []).append(j)

    def cf(c: CF) -> str:
        names = ("X", "Y", "Z", "R00", "R01", "R02", "R10", "R11", "R12", "R20", "R21", "R22")
        return "".join(f"<{n}>{v:.6g}</{n}>" for n, v in zip(names, c.row()))

    def item(cls, name, props, body=""):
        return f'<Item class="{cls}" referent="R{next(ref)}"><Properties><string name="Name">{escape(name)}</string>{props}</Properties>{body}</Item>'

    def pose_xml(j, pose):
        body = "".join(pose_xml(k, pose) for k in kids.get(j, []))
        return item("Pose", PART[j], f'<CoordinateFrame name="CFrame">{cf(pose.get(j, CF()))}</CoordinateFrame><float name="Weight">{1 if mask is None or j in mask else 0}</float>', body)

    n = max(1, round(clip["duration"] * fps))
    times = sorted({round(i / n * clip["duration"], 6) for i in range(n + 1)} | {m["t"] for m in clip["markers"]})
    frames = []
    for t in times:
        pose = solve_clip(clip, t)
        body = item("Pose", "HumanoidRootPart", '<CoordinateFrame name="CFrame">' + cf(CF()) + '</CoordinateFrame><float name="Weight">1</float>', pose_xml("Root", pose))
        for m in clip["markers"]:
            if abs(m["t"] - t) < 1e-6:
                body += item("KeyframeMarker", m["id"], '<string name="Value"></string>')
        frames.append(item("Keyframe", "Keyframe", f'<float name="Time">{t:.6g}</float>', body))
    seq = item("KeyframeSequence", clip["id"], f'<bool name="Loop">{str(clip["loop"]).lower()}</bool><token name="Priority">{priority}</token>', "".join(frames))
    return f'<roblox version="4">{seq}</roblox>\n'
