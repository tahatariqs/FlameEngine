"""Reference values computed by the Python toolkit, for the Luau runtime to match."""
import numpy as np

from flame import choreo, motion, volume
from flame.curves import sample
from flame.stage import bolt_start, path_pose
from flame.timeline import Clock
from flame.xform import CF, euler_yxz

FRAME = CF((3, 7, -20), euler_yxz((12, 40, -8)))
F = lambda v: [round(float(x), 6) for x in np.asarray(v, float).reshape(-1)]

SUN = np.array([0.36, 0.8, 0.48])
SPOTS = [0.0, 0.13, 0.5, 0.81, 1.0]


def cf(c: CF):
    return F(c.p) + F(c.r)


def layer_rows(l: dict) -> list:
    out = []
    n = 5
    for i in range(n):
        t = l["start"] + (l["finish"] - l["start"]) * (i + 0.37) / n
        row = {"t": t, "tracks": {k: F(sample(c, t)) for k, c in l.get("tracks", {}).items()}}
        k = l["kind"]
        if k in ("debris", "fracture"):
            row["pieces"] = []
            for p in l["pieces"][:12]:
                r = choreo.eval_piece(p, {**l, "gravity": l["gravity"] * p.get("g", 1)}, t - l["start"])
                if "normal" in l:
                    off, H = choreo.half_pose(p, l, t)
                    row.setdefault("halves", []).append(F(off) + F(H))
                row["pieces"].append(None if r is None else F(r[0]) + F(r[1]) + [round(r[2], 6), *F(r[3])])
        elif k == "orbit":
            plan = {**l, "plane": np.array(l["rotation"]).reshape(3, 3)}
            row["pieces"] = [(lambda r: F(r[0]) + F(r[1]) + [round(r[2], 6)])(choreo.eval_orbit(p, plan, t)) for p in l["pieces"][:12]]
        elif k == "bolt":
            a, roll = bolt_start(l, 0, t, FRAME, None)
            b = FRAME.at((2, -9, 4))
            row["from"], row["to"], row["roll"] = F(a), F(b), roll
            reveal = sample(l["tracks"]["reveal"], t)[0]
            row["lines"] = []
            for line in l["variants"][0]:
                pts, w, grow = choreo.eval_bolt(line, choreo.bolt_frame(a, b), roll, reveal)
                row["lines"].append({"p": F(pts), "w": F(w), "grow": round(grow, 6)})
        elif k == "strand":
            a, b = FRAME.p, FRAME.at((2, -9, 4))
            row["to"], row["runs"] = F(b), [{x: F(r[x]) for x in ("p", "u", "w", "o")} for r in choreo.eval_strand(l, t, a, b)]
        elif k == "river":
            row["step"] = round(choreo.river_step(l), 6)
            row["drift"] = [F(choreo.river_drift(l, i, (t - l["start"]) * i / 4)) for i in range(5)]
            row["tip"] = [round(float(choreo.river_tip(l, l["start"] + (l["stop"] - l["start"]) * i / 4)), 6) for i in range(5)]
        elif k == "ribbon":
            P, UV = choreo.eval_ribbon(l, t)
            row["p"], row["u"] = [F(P[0]), F(P[1])], F(UV[0][:, 0, 0])
        elif k == "surface":
            row["sheet"] = []
            for me in [None, *range(len(l["patches"]))]:
                P, strain = choreo.eval_surface(l, t, SPOTS, SPOTS, me)
                row["sheet"].append({"p": F(P), "strain": F(strain), "wear": [round(x, 6) for x in choreo.patch_wear(l["patches"][me], t)] if me is not None else None})
            row["seams"] = F(choreo.seam_distance(l, np.array(SPOTS), np.array(SPOTS[::-1]))) if l["patches"] else []
        elif k == "spine":
            p, r = choreo.eval_spine(l, t, [0, 3.3, 0.5 * l["length"], l["length"] + 5])
            row["spine"] = [cf(CF(a, b)) for a, b in zip(p, r)]
        elif k == "chain":
            row["links"] = [F(p) + F(tan) + [round(roll, 6)] for p, tan, roll, _ in choreo.eval_chain(l, t, (1, 3, 0), (4, 2.5, -14))]
        elif k == "swarm":
            P, seen = choreo.eval_swarm(l, t, FRAME, lambda bid, when: {j: (FRAME * c, np.array(motion.SIZES[j], float)) for j, c in motion.forward({})[1].items() if j in motion.SIZES})
            row["swarm"] = [F(p) + [round(float(q), 6)] for p, q in list(zip(P, seen))[:40]]
        elif k == "volume":
            eye, look = FRAME.at((4, 9, 60)), (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))
            places = [(FRAME.at(q["offset"]), FRAME.vec(q["toward"])) for q in l["lamps"]]
            q = volume.pieces(l, t, lambda b: FRAME, eye, places)
            if q is not None and len(q["P"]) == len(q["op"]):
                e = volume.lit(l, t, q, eye, look, SUN, places)
                slots = q["slot"]
                row["eye"] = F(eye)
                row["volume"] = [[int(slots[i])] + F(q["P"][i]) + F([q["size"][i], q["op"][i], q["heat"][i], q["turn"][i]]) + F(e["axis"][i]) + F([e["ends"][0][0][i], e["ends"][1][0][i]]) + F(e["ends"][0][1][i]) + F(e["ends"][1][1][i]) for i in np.argsort(slots)[:30]]
        elif k == "path":
            row["cf"] = cf(path_pose(l, t))
        elif k == "pose":
            pose = motion.solve_clip(l["clip"], min(t, l["clip"]["duration"]))
            row["clip"] = min(t, l["clip"]["duration"])
            row["joints"] = {j: cf(c) for j, c in motion.forward(pose)[1].items()}
        out.append(row)
    return out


def clock_rows(plan: dict) -> list:
    """The same awkward frame times on both sides, including a long stall."""
    loop = (plan["loop"]["from"], plan["loop"]["to"]) if plan.get("loop") else None
    out = []
    for begin in (0.0, plan["duration"] * 0.31):
        c = Clock(plan["events"], plan["duration"], loop)
        got = [[e[0]["k"], e[0]["id"], e[1], e[2]] for e in c.begin(begin)]
        for dt in (1 / 60, 0.0, 0.013, 1.7, 1 / 30, 0.4, plan["duration"]):
            got += [[e[0]["k"], e[0]["id"], e[1], e[2]] for e in c.advance(dt)]
        out.append({"begin": begin, "events": got})
    return out


def reach_rows() -> list:
    """Two-bone reaching on two rigs: in range, out of range, at the shoulder, and straight behind."""
    out = []
    big = {j: (p, tuple(1.4 * x for x in a), tuple(1.4 * x for x in b)) for j, (p, a, b) in motion.R15.items()}
    for scale, rig in ((1, motion.R15), (1.4, big)):
        for chain in motion.CHAINS:
            for target in ((1.2, 0.8, -1.4), (0.4, 9, -30), (1.5, 0.96, 0), (-0.8, -2.2, 1.7)):
                pose = motion.solve_limb({}, chain, CF(np.array(target) * scale), 1.0, rig)
                out.append({"scale": scale, "chain": chain, "target": [x * scale for x in target], "parts": {j: cf(c) for j, c in motion.forward(pose, rig)[1].items()}})
    return out


def golden(plans: dict) -> dict:
    held = {"hold": [[1.0, 0.4], [2.2, 0.05]]}
    return {"frame": cf(FRAME), "own": [[t, round(choreo.own(held, t), 9)] for t in (0.3, 1.0, 1.21, 1.4, 1.7, 2.22, 3.1)], "clear": [[a, b, round(choreo.clear(a, b), 9)] for a, b in ((0.4, 1), (0.8, 1), (9, 12), (30, 4))], "shake": [[t, *choreo.shake_offset(t, 0.7)] for t in (0, 0.1, 0.77, 3.21)], "halo": [[k, n, round(choreo.halo_end(k, n), 9)] for k, n in ((0, 12), (1, 12), (6, 12), (11, 12), (2, 5))], "reach": reach_rows(),
            "effects": {k: {"layers": {l["id"]: layer_rows(l) for l in p["layers"]}, "clock": clock_rows(p)} for k, p in plans.items()}}



def scene(effect: dict, plan: dict) -> dict:
    """Where everything a scene hangs on is, over time: supplied places, and the ones carried by a creature, cloth or weapon."""
    from flame.stage import Stage
    s = Stage(effect, plan, {}, art=False)
    carried = {b["id"] for b in plan["bindings"] if b.get("parent")}
    ts = [round((i + 0.4) * plan["duration"] / 9, 4) for i in range(9)]
    return {"times": ts, "given": {b["id"]: [cf(s.binding(b["id"], t)) for t in ts] for b in plan["bindings"] if b["id"] not in carried},
            "carried": {b: [cf(s.binding(b, t)) for t in ts] for b in sorted(carried)}}
