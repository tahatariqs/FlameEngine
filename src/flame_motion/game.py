"""A fight as a game plays it: one clip for each fighter, one effect file that holds the ways they go, the camera with its cuts, what they
hold, the threads and thrown things, and, where Flame FX is installed, the effects of every blow. The set comes as a model file.

    pieces(fight)       every shot worked out, on all cores, as plain data
    assemble(fight, …)  the clips and the effect out of them
"""
from __future__ import annotations

import importlib.util
import math
import os
import re
import sys
import time
from xml.sax.saxutils import escape

import numpy as np

from flame.core import Diagnostic, FlameError
from flame.motion import PART, R15
from flame.xform import CF, euler_of, euler_yxz, look_at

from . import cuts, kept, solid, split
from .camera import blind, buried
from .fight import SPOTS, Act, Fight, Shot
from .kit import WEAPONS, hook_blocks
from .look import GRIP, thing_shapes
from .moments import TIMES, clears

STEP = 5e-4  # seconds between the last picture of one drawing and the first of the next
EARLY = 1e-3  # a drawing is due this much sooner, or a frame that falls right on it would show it or not by chance
AWAY = [0.0, -120.0, 0.0]  # where somebody waits who is not in this shot
r3 = lambda v: [round(float(x), 3) for x in v]
r2 = lambda v: [round(float(x), 2) + 0.0 for x in v]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"


# --- one shot ------------------------------------------------------------------------------------------------------------------
def piece(f: Fight, s: Shot) -> dict:
    """What a game needs of a solved shot. Seconds count from the cut."""
    out: dict = {"who": {}, "camera": _camera(f, s), "shakes": list(s.shakes), "lines": [], "things": [], "lights": sorted(s.lights), "problems": [], "short": [], "through": _through(s), "buried": buried(s), "blind": [(round(t, 2), what) for t, what, _ in blind(s)]}
    for id, a in s.acts.items():
        poses, road = [], []
        for i, t in enumerate(s.ts):
            P, r = a.rows[i], a.roots[i]
            poses.append((round(t, 5), {j: (r2(euler_of(P[j].r)), r3(P[j].p)) if j in P else ([0, 0, 0], [0, 0, 0]) for j in R15}))
            gone = any(x <= t + 1e-6 < y for x, y in a.gone)
            at, turn = AWAY if gone else r3(r.p), r2(euler_of(r.r))
            end = s.ts[i + 1] if i + 1 < len(s.ts) else s.seconds
            go = None if gone else s.glide(a, i, end - 1e-5)
            road.append((round(t, 5), at, turn, "linear" if go is not None else "constant"))
            if go is not None:
                road.append((round(end - STEP, 5), r3(r.p + go), turn, "constant"))
        held = [a.held(t) if not any(x <= t + 1e-6 < y for x, y in a.gone) else (None, 1.0) for t in s.ts]
        out["who"][id] = {"poses": poses, "road": road, "held": [(round(t, 5), w, round(k, 3)) for t, (w, k) in zip(s.ts, held)]}
        out["problems"] += [(id, tuple(p)) for p in a.problems]
        out["short"] += [(id, q["chain"], round(q["at"], 3), round(q["miss"], 2)) for q in a.touches if q.get("miss", 0) > 0.45 and q["weight"] > 0.9]
    n = f.shots.index(s)
    out["cuts"] = {id: {**split.for_game(a.who.cut), "time": round(a.who.cut["at"], 5)} for id, a in s.acts.items() if f.blood and a.halves and a.who.cut and a.who.cut["shot"] == n}
    out["lines"] = [_line(s, q) for q in s.lines]
    out["things"] = [_thing(q) for q in s.things if not any(q is w for _, w in f.wreck)]  # what broke in an earlier shot is laid down once for the whole fight, see `_wreck`
    out["days"] = [(round(t, 4), round(s.sun(t), 3)) for t in sorted({0.0, s.seconds, *(min(max(k[0], 0.0), s.seconds) for k in s.days)})] if s.days or s.sun(0.0) != 1 else []
    return out


def _set(cut: dict, to) -> dict:
    """How somebody was cut in two, on another clock: the roads count from the moment itself until here, and from the start of the film once `to` has put them there."""
    t = cut["time"]
    roads = {S: [(to(k[0] if "clock" in cut else t + k[0]), *k[1:]) for k in rows] for S, rows in cut["roads"].items()}
    return {**cut, "time": to(t), "roads": roads, "clock": "shot"}


def _slowed(s: Shot, p: dict) -> dict:
    """A piece whose seconds are those of the film: slow motion is nothing but keys further apart."""
    if not s.slows:
        return p
    o = lambda t: round(s.to_film(t), 5) if abs(t) < 1e8 else t
    first = lambda rows: [(o(r[0]), *r[1:]) for r in rows]
    for w in p["who"].values():
        w |= {k: first(w[k]) for k in ("poses", "road", "held")}
    p |= {"camera": first(p["camera"]), "lights": first(p["lights"]), "days": first(p["days"]), "shakes": [(o(t), k, n) for t, k, n in p["shakes"]], "things": [{**q, "keys": first(q["keys"])} for q in p["things"]],
          "lines": [{**q, **{k: o(q[k]) for k in ("from", "until", "since", "cut", "fire") if q[k] is not None}} for q in p["lines"]]}
    p["cuts"] = {id: _set(c, o) for id, c in p["cuts"].items()}
    p["moments"] = [{**m, **{k: o(m[k]) for k in TIMES if m.get(k) is not None}, **({"path": first(m["path"])} if "path" in m else {})} for m in p["moments"]]
    return p


def _through(s: Shot) -> list:
    """What stands in what: (what, what, how deep, when), the worst drawing of each pair."""
    worst: dict = {}
    for _, t, a, b, deep, between in solid.clips(s, 0.22):
        if not between and deep > worst.get((a, b), (0,))[0]:
            worst[a, b] = (deep, round(t, 2))
    return sorted(((a, b, d, t) for (a, b), (d, t) in worst.items()), key=lambda q: -q[2])[:4]


def _outside(f: Fight, s: Shot, found: list[dict]) -> list:
    """What happens where the camera is not looking: (seconds, what, whose)."""
    out = []
    for m in found:
        if m["kind"] in ("hit", "wall", "land", "fall", "stuck", "clash", "stab") and m["power"] >= 0.9 and m["t"] < s.seconds:
            c, fov = f.camera(s, m["t"])
            who = s.acts.get({a.who.id: k for k, a in s.acts.items()}.get(m.get("on") or m.get("who")))
            x, y, z = c.inverse().at(s.frames(who, s.drawing(m["t"]))["Waist"].p if who else np.array(m["at"], float))  # is the one it happens to in the picture
            k = math.tan(math.radians(fov) / 2) * max(0.01, -z)
            if -z < 0.2 or abs(x) > k * 16 / 9 or abs(y) > k:
                out.append((round(m["t"], 2), m["kind"], m.get("on") or m.get("who") or ""))
    return out


def _camera(f: Fight, s: Shot) -> list:
    """(seconds, eye, looks at, roll, field of view), only as many as straight lines between them need."""
    n = max(2, round(s.seconds * 48))
    ts = sorted({*(round(s.seconds * i / n, 5) for i in range(n + 1)), *(round(k["t"], 5) for k in s.keys if 0 <= k["t"] <= s.seconds)})
    rows = []
    for t in ts:
        c, fov = f.camera(s, min(t, s.seconds - 1e-4))
        ahead = -c.r[:, 2]
        up = look_at((0, 0, 0), ahead).r
        roll = math.degrees(math.atan2(-float(c.r[:, 1] @ up[:, 0]), float(c.r[:, 1] @ up[:, 1])))
        rows.append([*c.p, *(c.p + ahead * 12), roll, fov])
    Y = np.array(rows)
    Y[:, 6] = np.degrees(np.unwrap(np.radians(Y[:, 6])))
    fine = np.array([0.012] * 3 + [0.02] * 3 + [0.12, 0.08])
    keep, todo = {0, len(ts) - 1}, [(0, len(ts) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        x = np.array([(ts[i] - ts[a]) / (ts[b] - ts[a]) for i in range(a + 1, b)])[:, None]
        off = (np.abs(Y[a + 1:b] - (Y[a] + (Y[b] - Y[a]) * x)) / fine).max(1)
        k = int(off.argmax())
        if off[k] > 1:
            keep.add(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return [(ts[i], r3(Y[i, :3]), r3(Y[i, 3:6]), round(float(Y[i, 6]), 2), round(float(Y[i, 7]), 2)) for i in sorted(keep)]


def _end(s: Shot, to, i: int):
    """An end of a line: a hand, a head, a point of a blade that carries it along, or a plain place."""
    if isinstance(to, tuple) and to and isinstance(to[0], Act) and (to[1] == "blade" or to[1] in SPOTS):
        a = to[0]
        if to[1] == "blade":
            return {"who": a.who.id, "part": "RightHand", "offset": r3(GRIP @ np.array([0, 0, -float(to[2])]))}
        j, o = SPOTS[to[1]]
        more = np.array([to[2][0], to[2][1], -to[2][2]], float) if len(to) > 2 else 0
        return {"who": a.who.id, "part": PART[j], "offset": r3(np.add(o, more))}
    return {"at": r3(s.where(to, i))}


def _line(s: Shot, q: dict) -> dict:
    a, z = max(0.0, q["at"]), min(s.seconds, q["until"])
    gone = [x for x in (q["cut"], q["fire"]) if x is not None]
    i = s.drawing(min([*gone, s.seconds]) - 1e-3)
    return {"from": a, "until": z, "a": _end(s, q["a"], i), "b": _end(s, q["b"], i), "thick": q["thick"], "color": q["color"], "glow": q["glow"], "drawn": q["drawn"], "since": q["at"], "cut": q["cut"], "share": q["share"], "fire": q["fire"], "burns": q["burns"],
            "last": [r3(s.where(q["a"], i)), r3(s.where(q["b"], i))]}


def _thing(q: dict) -> dict:
    """What flies by itself, as blocks round its own middle."""
    K, boxes = q["keys"], []
    p, r = K[0][1], K[0][2]
    f = CF((p[0], p[1], -p[2]), euler_yxz(r))
    for shape, size, at, color, turn, made, glow in q.get("parts", []):
        boxes.append({"size": r3(size), "at": [round(at[0], 3), round(at[1], 3), round(-at[2], 3)], "turn": r2(turn), "color": color, "glow": glow, "shape": shape, "made": made})
    for c, (v, *_), col, glow, *_ in thing_shapes({**q, "parts": None, "in_blocks": True}, K[0][0]):
        lo, hi = np.min(v, 0), np.max(v, 0)
        at = f.inverse() * c
        size = np.linalg.norm(at.r, axis=0) * (hi - lo)
        turn = at.r / np.linalg.norm(at.r, axis=0)
        boxes.append({"size": r3(np.maximum(size, 0.03)), "at": r3(at.at((lo + hi) / 2)), "turn": r2(euler_of(turn)), "color": "#%02X%02X%02X" % tuple(int(round(255 * max(0, min(1, x)))) for x in col), "glow": glow})
    return {"id": slug(q["id"]), "keys": [(round(t, 4), [a[0], a[1], -a[2]], [float(x) for x in e]) for t, a, e in K], "boxes": boxes, "stays": bool(q.get("stays")), "stuck": q.get("stuck"), "car": q.get("car")}


def _stuff(x: dict) -> str:
    return "Neon" if x.get("glow", 0) > 1 else {"metal": "Metal", "glass": "Glass"}.get(x.get("made"), "SmoothPlastic")


def _work(script: str, k: int) -> dict:
    os.environ["LP_NUM_THREADS"] = "1"
    from .moments import moments
    f = kept.load(script)
    s = f.shots[k]
    s.solve()
    found = moments(s)
    return _slowed(s, {**piece(f, s), "jerks": cuts.jerks(s), "found": found, "moments": found, "outside": _outside(f, s, found)})


def pieces(f: Fight, script: str) -> list[dict]:
    """Every shot, each worked out by itself on its own core."""
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor, as_completed
    order = sorted(range(len(f.shots)), key=lambda k: -f.shots[k].length)
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):  # one core each: many small matrices are slower on several
        os.environ.setdefault(v, "1")
    with ProcessPoolExecutor(max(1, min(8, os.cpu_count() or 2)), mp_context=multiprocessing.get_context("spawn"), initializer=kept.go_with_it) as pool:
        kept.ready(pool, script, f, order)
        jobs, n, told = {k: pool.submit(_work, script, k) for k in order}, len(order), time.monotonic()
        for i, _ in enumerate(as_completed(jobs.values()), 1):  # a long fight takes minutes here, and silence looks like a program that hangs
            if n > 3 and (i in (1, n) or time.monotonic() - told > 12):
                told = time.monotonic()
                print(f"  finding every blow, step and fall: {i} of {n} shots", file=sys.stderr, flush=True)
        return [jobs[k].result() for k in range(n)]


# --- the whole fight -----------------------------------------------------------------------------------------------------------
def _late(ks: list) -> list:
    """Keys that move forward in time, the later one of two at the same moment."""
    out = []
    for k in ks:
        while out and out[-1][0] >= k[0] - 1e-5:
            out.pop()
        out.append(k)
    return out


def _due(t: float) -> float:
    return round(max(0.0, t - EARLY), 5)


def clip_of(f: Fight, who: str, P: list[dict]) -> dict:
    keys = []
    for s, p in zip(f.shots, P):
        w = p["who"].get(who)
        for t, pose in w["poses"] if w else [(0.0, {j: ([0, 0, 0], [0, 0, 0]) for j in R15})]:
            keys.append((_due(s.start + t), pose))
    cut = next((_set(p["cuts"][who], lambda t, s=s: round(s.start + t - EARLY, 4)) for s, p in zip(f.shots, P) if who in p.get("cuts", ())), None)
    return {**({"cut": {k: v for k, v in cut.items() if k != "clock"}} if cut else {}), "id": f"{f.id}-{who}", "title": f"{f.title}: {who}", "rig": "r15", "durationSeconds": round(f.seconds, 4),
            "keys": [{"t": t, "ease": "constant", "pose": {j: {"rot": e, "move": m} if any(m) else e for j, (e, m) in pose.items()}} for t, pose in _late(keys)]}


def roads(f: Fight, who: str, P: list[dict]) -> tuple[list, list]:
    keys = []
    for s, p in zip(f.shots, P):
        w = p["who"].get(who)
        keys += [(_due(s.start + t), at, turn, how) for t, at, turn, how in (w["road"] if w else [(0.0, AWAY, [0, 0, 0], "constant")])]
    keys = _late(keys)
    go = [[t, at, how] for t, at, _, how in keys]
    turn = [[t, e, "constant"] for t, _, e, _ in keys]
    slim = lambda K: [k for i, k in enumerate(K) if i in (0, len(K) - 1) or k[1] != K[i - 1][1] or k[2] != K[i - 1][2] or K[i - 1][2] != "constant"]
    return slim(go), slim(turn)


def assemble(f: Fight, P: list[dict], root=None) -> tuple[list[dict], dict]:
    """(the clips, the effect file)."""
    from . import work
    fx = importlib.util.find_spec("flame.impacts") is not None
    clips = [clip_of(f, id, P) for id in f.fighters]
    ends = [s.start + s.length for s in f.shots]
    if fx:
        from flame.impacts import whole
        def shifted(s, m):
            go = lambda k: round(m[k] + s.start, 4)
            return {**m, **{k: go(k) for k in TIMES if m.get(k) is not None}, **({"path": [(round(q[0] + s.start, 4), *q[1:]) for q in m["path"]]} if "path" in m else {})}
        def view(t):
            shot = next((q for q, e in zip(f.shots, ends) if t < e), f.shots[-1])
            return f.view(shot, max(0.0, t - shot.start))
        bled = {m["who"]: i for i, p in reversed(list(enumerate(P))) for m in p["moments"] if m["kind"] == "split"}
        s = whole(f.id, [(s.start, e, [{**shifted(s, m), **({"clears": True} if i + 1 < len(f.shots) and clears(f.shots[i + 1], m) else {})} for m in p["moments"] if not (m["kind"] == "pool" and bled.get(m["who"], 1e9) < i)], i + 1 < len(f.shots) and f.shots[i + 1].fresh) for i, (s, e, p) in enumerate(zip(f.shots, ends, P))], root=root, view=view, title=f.title, prompt=f.about or f.title, colors=f.colors, styles=f.styles, elements=f.elements)
        d = s.data()
        d["preview"] = {"stage": "dusk", "bindings": {"root": {"position": [0, 0, 0]}}}
    else:
        d = {"schemaVersion": 2, "id": f.id, "title": f.title, "seed": 1, "durationSeconds": round(f.seconds, 4), "anchor": "root", "request": {"prompt": f.about or f.title}, "bindings": [{"id": "root", "kind": "transform", "required": True}],
             "markers": [{"id": "start", "time": 0.0}, *({"id": f"shot-{i + 1}", "time": s.start} for i, s in enumerate(f.shots))], "layers": [], "preview": {"stage": "dusk", "bindings": {"root": {"position": [0, 0, 0]}}}}
    d["request"]["assumptions"] = [f"{work.MADE_BY}{f.id}/move.py. Change that script, not this file."]
    d["bindings"][0]["label"] = "The middle of the floor the fight stands on. Its front (-Z) is `forward` in the script."
    d["bindings"] += [{"id": id, "kind": "character", "required": True, "allowDrive": True, "label": f"The R15 character who plays {id}, with its HumanoidRootPart anchored"} for id in f.fighters]
    T, own, n = round(f.seconds - 1e-4, 4), [], [0]
    taken = {l["id"] for l in d["layers"]}

    def add(kind, id, a, b, **k):
        while id in taken:  # an effect may have the name already
            id += "-of-fight"
        taken.add(id)
        if b - a > 0.004:
            own.append({"id": id, "kind": kind, "startMarker": "start", "offsetSeconds": round(a, 5), "durationSeconds": round(min(b, T) - a, 5), "importance": 10, **k})

    for id in f.fighters:
        go, turn = roads(f, id, P)
        add("path", f"{id}-way", 0, T, binding=id, **{"from": "root"}, face=False, keys=go if len(go) > 1 else [*go, [T, go[0][1], "constant"]], turn=turn)
        add("pose", f"{id}-body", 0, T, binding=id, clip=f"{f.id}-{id}")
    cam: list = [[], [], [], []]  # one camera for all of it: its cuts are jumps in its own way, so that they fall on the same frame as those of the bodies
    shake = []
    for s, p in zip(f.shots, P):
        for k, out in enumerate(cam):
            rows = [[_due(s.start + (s.length - STEP if j == len(p["camera"]) - 1 else t)), row[k], "linear"] for j, (t, *row) in enumerate(p["camera"])]
            rows[-1][2] = "constant"
            rows = _late(rows)
            out += [r for j, r in enumerate(rows) if j in (0, len(rows) - 1) or not rows[j - 1][1] == r[1] == rows[j + 1][1]]
        if p["shakes"]:
            shake += [[round(s.start + t, 4), v, "linear"] for t, v, _ in work._shakes(p["shakes"], s.length - 0.002, lambda t, C=p["camera"]: float(np.interp(t, [k[0] for k in C], [k[1][1] for k in C])))] + [[round(s.start + s.length - 0.001, 4), 0, "constant"]]
    add("camera", "camera", 0, T, binding="root", modes=["cinematic"], collide=False, position=cam[0], lookAt=cam[1], roll=cam[2], fov=cam[3], **({"shake": _late(shake)} if shake else {}))
    if fx:
        _props(f, P, d, add, n)
    d["layers"] = own + d["layers"]
    d["layers"] = [{k: v for k, v in l.items() if v is not None} for l in d["layers"]]
    return clips, d


def _props(f: Fight, P: list[dict], d: dict, add, n: list) -> None:
    """What is not a body: weapons, threads, things that fly, light. Flame FX draws them."""
    names: dict = {}

    def point(e: dict) -> str:
        key = repr(sorted(e.items()))
        if key not in names:
            names[key] = f"end-{len(names) + 1}"
            d["bindings"].append({"id": names[key], "kind": "prop", "parent": e.get("who", "root"), "offset": e.get("offset") or e["at"], **({"part": e["part"]} if "part" in e else {})})
        return names[key]

    _wreck(f, add)
    spun = importlib.util.find_spec("flame.impacts") is not None and f.styles.get("thread", True) is not None  # Flame FX draws every thread itself, as a living one
    grips = set()
    for i, (s, p) in enumerate(zip(f.shots, P)):
        for id, w in p["who"].items():  # what is in the hand, as long as it is the same
            rows, at = w["held"], 0
            while at < len(rows):
                z = at
                while z < len(rows) and rows[z][1] == rows[at][1]:
                    z += 1
                a, b = rows[at][0], rows[z][0] if z < len(rows) else s.length
                if rows[at][1]:
                    if id not in grips:
                        grips.add(id)
                        d["bindings"].append({"id": f"{id}-grip", "kind": "prop", "parent": id, "part": "RightHand", "offset": [0, 0, 0], "rotation": r2(euler_of(GRIP))})
                    ks = rows[at:z]
                    grows = any(k != ks[0][2] for _, _, k in ks)
                    for j, (size, along, color) in enumerate(WEAPONS[rows[at][1]][0]):
                        k0 = ks[0][2]
                        more = {"size": [[round(t - a, 5), r3((size[0], size[1], size[2] * k)), "constant"] for t, _, k in ks], "move": [[round(t - a, 5), r3((0, 0, -along * k)), "constant"] for t, _, k in ks]} if grows else {"size": r3((size[0], size[1], size[2] * k0)), "offset": r3((0, 0, -along * k0))}
                        add("shape", f"{id}-weapon-{i + 1}-{at + 1}-{j + 1}", s.start + a, s.start + b, binding=f"{id}-grip", shape="Block", material="Metal" if j == 0 else "SmoothPlastic", color=color, castShadow=True, **more)
                    for j, (size, off, turn, color) in enumerate(hook_blocks(rows[at][1])):
                        k = ks[-1][2]
                        add("shape", f"{id}-weapon-{i + 1}-{at + 1}-hook-{j + 1}", s.start + a, s.start + b, binding=f"{id}-grip", shape="Block", material="Metal", color=color, castShadow=j % 2 == 0, size=r3(size), offset=r3((off[0], off[1], off[2] * k)), rotation=r3(turn))
                at = z
        for q in p["lines"] if not spun else ():
            _thread(s, q, point, add, n)
        for q in p["things"]:
            n[0] += 1
            name, K = f"{q['id']}-{n[0]}", q["keys"]
            a, b = max(0.0, K[0][0]), s.length if q["stays"] else min(s.length, K[-1][0])
            if q["stuck"]:  # it sits on a part of somebody and goes where that goes
                who, joint, at = q["stuck"]
                d["bindings"].append({"id": name, "kind": "prop", "parent": who, "part": PART[joint], "offset": r3(at)})
            else:
                K = [(min(t, a + 599.0), x, e) for t, x, e in K]  # "for ever" in a shot is a thousand seconds, more than an effect file may hold
                if q["car"]:  # one name through all shots, so that smoke, lights and a model of your own can go along with it
                    name = q["id"].removesuffix("-bent")
                if not any(b["id"] == name for b in d["bindings"]):
                    d["bindings"].append({"id": name, "kind": "prop", "parent": "root", "offset": [0, 0, 0], "allowDrive": True})
                add("path", f"{name}-way-{n[0]}" if q["car"] else f"{name}-way", s.start + a, s.start + b, binding=name, face=False, keys=[[round(t - a, 4), x, "linear"] for t, x, _ in K], turn=[[round(t - a, 4), e, "linear"] for t, _, e in K])
            for j, x in enumerate(q["boxes"]):
                add("shape", f"{name}-{n[0]}-{j + 1}" if q["car"] else f"{name}-{j + 1}", s.start + a, s.start + b, binding=name, shape=x.get("shape", "Block"), material=_stuff(x), color=x["color"], size=x["size"], offset=x["at"], rotation=x["turn"], castShadow=min(x["size"]) > 0.15)
        if p["lights"] or p["days"]:
            L, D = p["lights"] or [(0.0, 1.0)], p["days"] or [(0.0, 1.0)]
            look = lambda K, t: float(np.interp(t, [k[0] for k in K], [k[1] for k in K]))
            ks = [[round(t, 4), round(look(L, t) * (0.38 + 0.62 * look(D, t)), 3), "linear"] for t in sorted({min(max(k[0], 0.0), s.length) for k in [*L, *D]} | {0.0})]  # a game cannot switch off the sun of somebody's place, but the picture can go dark
            ks = [k for j, k in enumerate(ks) if not j or k[0] > ks[j - 1][0]]
            add("post", f"light-{i + 1}", s.start, s.start + s.length, exposure=ks)


def _broken(f: Fight) -> dict:
    """Parts of the set that break one day: {tag: seconds from the start of the fight}."""
    return {g: s.start + s.to_film(t) for s in f.shots for t, g in s.broken}


def _wreck(f: Fight, add) -> None:
    """What can break is not part of the set model, which stays as it is: it stands there until it breaks, and what is left of it lies there from the end
    of that shot to the end of the fight, or until somebody picks it up."""
    when = _broken(f)
    for i, p in enumerate(q for q in f.props if q.get("tag") in when):
        add("shape", f"{slug(p['tag'])}-{i + 1}", 0.0, when[p["tag"]], binding="root", shape={"ball": "Ball", "post": "Cylinder"}.get(p.get("shape"), "Block"), material="Neon" if p.get("glow") else {"wood": "WoodPlanks", "metal": "Metal", "stone": "Slate", "glass": "Glass"}.get(p.get("made"), "SmoothPlastic"), color=p["color"], size=r3(p["size"]), offset=r3(p["position"]), rotation=r2(p["rotation"]), castShadow=True)
    for i, (k, q) in enumerate(f.wreck):
        x = _thing(q)
        _, at, turn = x["keys"][0]
        a = CF(tuple(at), euler_yxz(turn))
        until = f.shots[q["taken"] - 1].start if q.get("taken") else f.seconds
        for j, b in enumerate(x["boxes"]):
            c = a * CF(tuple(b["at"]), euler_yxz(b["turn"]))
            add("shape", f"left-{i + 1}-{j + 1}", f.shots[k - 1].start + f.shots[k - 1].length, until, binding="root", shape=b.get("shape", "Block"), material="Wood" if q.get("made") == "wood" else _stuff(b), color=b["color"], size=b["size"], offset=r3(c.p), rotation=r2(euler_of(c.r)), castShadow=True)


def _thread(s: Shot, q: dict, point, add, n: list) -> None:
    n[0] += 1
    name = f"thread-{n[0]}"
    gone = min([x for x in (q["cut"], q["fire"]) if x is not None] or [1e9])
    look = {"segments": 2, "roughness": 0, "scales": 1, "branches": 0, "variants": 1, "restrikeRate": 0, "jitter": 0, "bow": 0, "haloWidth": 3, "haloOpacity": round(min(0.5, 0.5 * q["glow"]), 2), "width": round(q["thick"], 3), "color": q["color"]}
    ends = lambda a, b: {"binding": "root", "offset": a["at"], "to": r3(np.subtract(b["at"], a["at"]))} if "at" in a and "at" in b else {"binding": point(a), "to": point(b)}
    a, z = q["from"], min(q["until"], gone, s.length)
    if z > a:
        k = max(0.0, min(1.0, (a - q["since"]) / q["drawn"])) if q["drawn"] else 1.0
        full = q["drawn"] - (a - q["since"]) if q["drawn"] else 0
        add("bolt", name, s.start + a, s.start + z, **ends(q["a"], q["b"]), **look, **({"reveal": [[0, round(max(0.02, k), 3), "linear"], [round(full, 4), 1]]} if k < 1 and full > 0.01 else {}))
    A, B = ({"at": x} for x in q["last"])
    if q["fire"] is not None and gone == q["fire"] and gone < s.length:  # what the fire has not reached yet
        L = min(q["burns"], s.length - gone)
        add("bolt", f"{name}-burning", s.start + gone, s.start + gone + L, **ends(B, A), **look, reveal=[[0, 1, "linear"], [round(L, 4), round(1 - L / q["burns"], 3)]])
    elif q["cut"] is not None and gone < s.length:  # both halves spring back
        M = {"at": r3(np.add(A["at"], np.subtract(B["at"], A["at"]) * q["share"]))}
        L = min(0.3, s.length - gone)
        for side, e in (("left", A), ("right", B)):
            add("bolt", f"{name}-{side}", s.start + gone, s.start + gone + L, **ends(e, M), **look, reveal=[[0, 1, "ease-out"], [round(L, 4), 0]])


def set_model(f: Fight) -> str:
    """The set as an .rbxmx model of plain parts, its middle where the fight's `root` belongs."""
    breaks = _broken(f) if importlib.util.find_spec("flame.impacts") is not None else {}  # Flame FX shows those until they break
    items = [(0, {"position": [0, 0, 0], "size": [0.2, 0.2, 0.2], "color": "#FFFFFF", "rotation": [0, 0, 0], "name": "Root", "clear": 1})] + [(i + 1, p) for i, p in enumerate(q for q in f.props if q.get("tag") not in breaks)]
    made = {"wood": 512, "stone": 816, "concrete": 816, "metal": 1088, "steel": 1088, "grass": 1280, "carpet": 1312, "cloth": 1312, "glass": 1568, "ice": 1536, "sand": 1296, "tiles": 272, "gravel": 1392, "dirt": 1360, "mud": 1344}
    out = []
    for i, p in items:
        R = euler_yxz(p["rotation"])
        size, kind = np.array(p["size"], float), p.get("shape", "box")
        if kind == "post":  # a cylinder of Roblox lies along X
            R, size = R @ euler_yxz((0, 0, 90)), np.array([size[1], size[0], size[2]])
        c = p["color"].lstrip("#")
        cf = "".join(f"<{k}>{float(v):.5g}</{k}>" for k, v in zip(("X", "Y", "Z", "R00", "R01", "R02", "R10", "R11", "R12", "R20", "R21", "R22"), [*p["position"], *R.reshape(-1)]))
        mesh = f'<Item class="SpecialMesh" referent="M{i}"><Properties><token name="MeshType">3</token></Properties></Item>' if kind == "ball" else ""
        out.append(f'<Item class="Part" referent="P{i}"><Properties><string name="Name">{escape(str(p.get("name") or p.get("tag") or kind))}</string><bool name="Anchored">true</bool><bool name="CanCollide">{"false" if p.get("clear") else "true"}</bool><float name="Transparency">{p.get("clear", 0)}</float>'
                   f'<CoordinateFrame name="CFrame">{cf}</CoordinateFrame><Vector3 name="size"><X>{size[0]:.4g}</X><Y>{size[1]:.4g}</Y><Z>{size[2]:.4g}</Z></Vector3><Color3uint8 name="Color3uint8">{0xFF000000 | int(c, 16)}</Color3uint8>'
                   f'<token name="Material">{288 if p.get("glow") else made.get(p.get("made"), 272)}</token><token name="shape">{2 if kind == "post" else 1}</token><token name="TopSurface">0</token><token name="BottomSurface">0</token></Properties>{mesh}</Item>')
    return f'<roblox version="4"><Item class="Model" referent="S"><Properties><string name="Name">{escape(f.title)}</string><Ref name="PrimaryPart">P0</Ref></Properties>{"".join(out)}</Item></roblox>\n'


IDLE = {"swing", "burn", "step", "slide", "land", "stroke", "string", "thread", "puff", "steam", "fly", "strain", "charge", "engine", "scrape", "whoosh"}  # what is no answer to a blade


def check(f: Fight, P: list[dict]) -> list[Diagnostic]:
    """What does not fit together, shot by shot. In a shot out of a finished piece only what is big enough to be seen is said: its hands reach half
    way on purpose and its blades graze, and a dozen such remarks would hide the one that matters."""
    out, small = [], 0
    for n, code, what, fix in cuts.notes(f):
        out.append(Diagnostic("info" if f.shots[n].piece else "warning", code, what, f"the cut before shot {n + 1}, {f.shots[n].name}", fix))
    for i, (s, p) in enumerate(zip(f.shots, P)):
        def say(code, what, fix, severity="warning", big=False):
            nonlocal small
            if s.piece and not big and code in ("too-far", "goes-through", "not-seen", "cut-off"):
                small += 1
            else:
                out.append(Diagnostic(severity, code, what, f"shot {i + 1}, {s.name}", fix))
        for who, (code, what, fix) in p["problems"]:
            say(code, f"{who}: {what}", fix)
        for who, limb, at, miss in p["short"]:
            say("too-far", f"At {at:g} s the {limb} of {who} stays {miss:g} studs short of what it reaches for.", "Stand them closer, or let one of them step in first.")
        for a, b, deep, at in p["through"]:
            say("goes-through", f"At {at:g} s {_limb(a)} is {deep:g} studs deep in {_limb(b)}.", "Give it another way (another block, hand or side), or more room between them.", big=deep > 0.6)
        for at, who, code, what in p.get("jerks", ()):
            if code == "frozen":
                say(code, f"From {at:g} s on nobody moves for {what} s: that looks like a photograph.", "Give the hold something to do: a slow step, a head that turns, a hand that closes, act.steps(...), act.tremble(...), or make the shot shorter.", big=True)
            elif code == "whips":
                say(code, f"{who}: from {at:g} s on hips and chest whip far round and back again, blow after blow, like a puppet.", 'Let every blow begin where the last one ended (down, back, across, back; left fist, right fist), or give them 0.45 s and more.', big=True)
            elif code == "twitch":
                say(code, f"{who}: the {_limb(what).strip()} flickers there and back from {at:g} s on.", "Two blocks pull at it: end one before the other begins, or give s.on = 24 to a fast stretch.", big=True)
            else:
                say(code, f"{who}: the whole body jumps at {at:g} s, {what}.", "Give the way there more time, or a leap (act.go with a height) that is seen.", big=True)
        if p["outside"]:
            say("out-of-picture", "The camera is not looking when it happens: " + ", ".join(" ".join(x for x in (who, kind) if x) + f" at {at:g} s" for at, kind, who in p["outside"]) + ".",
                f"Take them along: s.follow({max(0.0, p['outside'][0][0] - 0.5):g}, {p['outside'][-1][0] + 0.2:g}, who=...), or a second s.film where it happens, or a new shot that shows it.")
        if p["buried"]:
            say("camera-inside", f"From {p['buried'][0][0]:g} to {p['buried'][-1][0]:g} s the camera is inside a part of the set: {p['buried'][0][1]}. The picture is dark there.",
                'Give that part a tag, f.box(..., tag="rock"), and it is left out when it is in the way, or move the camera: s.film(..., high=...) or another angle.', "error")
        for m in p.get("found", ()):
            if s.piece or m["kind"] != "swing" or m.get("with") != "blade" or not m.get("burning") or m["power"] < 1.0:
                continue
            if m["t"] < 0.15:  # the way out of what the shot before showed
                continue
            near = lambda t: m["t"] - 0.12 <= t <= m["until"] + 0.6  # half a second on: this one was the wind-up
            if not any(near(q["t"]) and q["kind"] not in IDLE or isinstance(q.get("cut"), float) and near(q["cut"]) for q in p["found"]):
                say("cuts-nothing", f"{m['who']} swings a burning blade at {m['t']:.2f} s and it meets nothing.", "Let it hit, be blocked or dodged (s.cut), or hang something in its way: s.strung(A, at). A swing for show is fine once, not in a fight.", big=True)
        if p["blind"]:
            say("not-seen", "The camera does not see " + ", ".join(f"{_limb(what)} at {at:g} s" for at, what in p["blind"]) + ", where something is touched.", "Another angle= or high= in s.film, or another side, if it matters.", "info")
    if small:
        out.append(Diagnostic("info", "small-things", f"{small} small remarks about the finished pieces are left out: a hand that is half a stud short, a sleeve that is touched.", "", ""))
    return out


def _limb(what: str) -> str:
    """"red RightWrist" as people say it."""
    for a, b in (("Wrist", " hand"), ("Ankle", " foot"), ("Elbow", " forearm"), ("Knee", " shin"), ("Shoulder", " upper arm"), ("Hip", " thigh")):
        what = what.replace("Left" + a, "left" + b).replace("Right" + a, "right" + b)
    return re.sub(r"\bWaist\b", "chest", re.sub(r"\bNeck\b", "head", re.sub(r"\bRoot\b", "hips", what)))


def ready(f: Fight) -> None:
    if not f.shots:
        raise FlameError(f"{f.id} has no shots.", "no-shots", fix='s = f.shot(1.5, "what happens")')


__all__ = ["pieces", "piece", "assemble", "set_model", "check", "ready"]
