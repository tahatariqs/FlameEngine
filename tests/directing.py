"""Four follow-up notes on the large scenes, written as ordinary edits to a copy. Each has a measured check of what had to
change and what had to stay. `python tests/directing.py <out folder>` also draws before and after frames."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from flame import choreo  # noqa: E402
from flame.compile import compile_tier  # noqa: E402
from flame.curves import sample, value  # noqa: E402
from flame.stage import Stage  # noqa: E402

layer = lambda d, i: next(l for l in d["layers"] if l["id"] == i)


def silk_current(d):
    layer(d, "silk")["flow"] = [[k[0], k[1] * 2, *k[2:]] for k in layer(d, "silk")["flow"]]


def rescript(d, *changes):
    """The same note given to a scene written as a script: change a line of scene.py and let it write the effect again."""
    eid = d["id"]
    src = (ROOT / "examples/showcase/effects" / eid / "scene.py").read_text()
    for a, b in changes:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for f in ("flame.json", "art", "clips"):
            q = ROOT / "examples/showcase" / f
            if q.exists():
                (shutil.copytree if q.is_dir() else shutil.copy)(q, t / f)
        (t / "effects" / eid).mkdir(parents=True)
        (t / "effects" / eid / "scene.py").write_text(src)
        r = subprocess.run([sys.executable, f"effects/{eid}/scene.py"], cwd=t, env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
        new = json.loads((t / "effects" / eid / "effect.json").read_text())
    d.clear()
    d.update(new)


def threads_hold(d):
    rescript(d, ('s.mark("boom", 4.52)', 's.mark("boom", 4.82)'), ('"Painted Threads", 8.4', '"Painted Threads", 8.7'))


def crown_target(d):
    rescript(d, ("SPOT, SKY = (4, 0, Z), (4, 21, Z)", "SPOT, SKY = (8, 0, Z), (8, 21, Z)"))


def slab_resists(d):
    l = layer(d, "slab-path")
    # It strains in place, comes free almost a second later, then has to cover the same ground faster.
    l["keys"] = [["orbit-0.4", [0, 0, 0]], ["orbit+0.5", [-0.2, 0.35, -0.2]], ["orbit+1.1", [-0.4, 0.8, -0.5], "ease-in"], ["forks-0.25", [1.5, 3.6, -6]], ["forks+0.15", [-5, 7.6, -15.5]], ["forks+0.5", [-13.5, 9.0, -13]],
                 ["forks+0.75", [-15.5, 7.4, -4.5]], *[k for k in l["keys"] if k[0].startswith(("collapse", "still"))]]


def plan_of(project, eid, edit=None):
    from flame.assets import Builder
    from flame.build import build_assets
    from flame.project import validate
    e = project.load(eid)
    if edit:
        edit(e.data)
    problems = [x for x in validate(e, project) if x.severity == "error"]
    assert not problems, problems
    art = build_assets(project, e, ["high"], Builder(project, quiet=True))["high"]
    return e.data, compile_tier(e, "high", project, art), art


def check_silk(a, b):
    la, lb = (next(l for l in p["layers"] if l["id"] == "silk") for p in (a[1], b[1]))
    ts = np.linspace(0.2, a[1]["duration"] - 0.1, 58)
    g = np.linspace(0, 1, 9)
    body = max(float(np.abs(choreo.eval_surface(la, t, g, g, m)[0] - choreo.eval_surface(lb, t, g, g, m)[0]).max()) for t in ts for m in (None, 1, 4))
    fork = max(float(np.abs(choreo.eval_surface(la, t, [.665], [.55], 1)[0] - choreo.eval_surface(lb, t, [.665], [.55], 1)[0]).max()) for t in ts)
    flow = [(value(la["tracks"]["flow"], t), value(lb["tracks"]["flow"], t)) for t in ts]
    sa, sb = Stage(a[0], a[1], {}, art=False), Stage(b[0], b[1], {}, art=False)
    cam = max(float(np.abs(sa.camera(t, "cinematic")[0].p - sb.camera(t, "cinematic")[0].p).max()) for t in ts)
    others = [x["id"] for x, y in zip(a[1]["layers"], b[1]["layers"]) if x != y]
    r = {"clothMovedStuds": body, "goldForkMovedStuds": fork, "cameraMovedStuds": cam, "tearFrame": [min(p["release"] for p in l["patches"]) for l in (la, lb)],
         "currentSpeedRatio": round(float(np.mean([y / x for x, y in flow if x > 0.05])), 4), "layersThatDiffer": others}
    return r, body == 0 and fork == 0 and cam == 0 and r["tearFrame"][0] == r["tearFrame"][1] and abs(r["currentSpeedRatio"] - 2) < 1e-6 and others == ["silk"]


def check_threads(a, b):
    ma, mb = ({m["id"]: m["t"] for m in p["markers"]} for p in (a[1], b[1]))
    shift = {k: round(mb[k] - ma[k], 4) for k in ma}
    lb = {l["id"]: l for l in b[1]["layers"]}
    early, late = 0.0, 0.0
    after = [l for l in a[1]["layers"] if l["start"] >= ma["boom"] - 1e-6]
    before = [l for l in a[1]["layers"] if l["finish"] <= ma["black"]]
    for ls, k in ((after, 0.3), (before, 0.0)):
        for l in ls:
            m = lb[l["id"]]
            w = abs(m["start"] - l["start"] - k)
            early, late = (max(early, w), late) if k == 0 else (early, max(late, w))
    r = {"markerShift": shift, "layersAfterTheHit": len(after), "layersBeforeTheDark": len(before), "worstShiftErrorAfter": round(late, 6), "worstShiftBefore": round(early, 6)}
    return r, all(v == (0.3 if k == "boom" else 0) for k, v in shift.items()) and early < 1e-6 and late < 1e-4 and len(after) > 30 and len(before) > 10


def check_crown(a, b):
    ta, tb = ({m["id"]: m["t"] for m in p["markers"]} for p in (a[1], b[1]))
    sa, sb = Stage(a[0], a[1], {}, art=False), Stage(b[0], b[1], {}, art=False)
    t = ta["strike"]
    tip = (sb.binding("tip", t).p - sa.binding("tip", t).p).tolist()
    lb = {l["id"]: l for l in b[1]["layers"]}
    moved = [l["id"] for l in a[1]["layers"] if "offset" in l and l.get("binding") == "root" and l["id"] in lb and abs(lb[l["id"]]["offset"][0] - l["offset"][0] - 4) < 1e-3]
    late = max(abs(lb[l["id"]]["start"] - l["start"]) for l in a[1]["layers"] if l["id"] in lb)
    cam = float(np.abs(sa.camera(t, "cinematic")[0].p - sb.camera(t, "cinematic")[0].p).max())
    r = {"strike": [ta["strike"], tb["strike"]], "swordTipMovedStuds": [round(x, 3) for x in tip], "layersMovedFourStuds": len(moved), "worstTimeChange": round(late, 6), "cameraMovedStuds": round(cam, 6), "layers": [len(p[1]["layers"]) for p in (a, b)]}
    return r, ta == tb and abs(tip[0] - 4) < 1e-3 and max(abs(tip[1]), abs(tip[2])) < 1e-3 and len(moved) > 40 and late < 1e-6 and cam < 1e-6


def check_slab(a, b):
    sa, sb = Stage(a[0], a[1], {}, art=False), Stage(b[0], b[1], {}, art=False)
    m = {x["id"]: x["t"] for x in b[1]["markers"]}
    ts = np.arange(2.0, 6.2, 1 / 60)
    way = lambda s: np.array([s.binding("slab", t).p for t in ts])
    A, B, c = way(sa), way(sb), sa.binding("center", 3).p
    free = lambda W: round(float(ts[np.argmax(np.linalg.norm(W - W[0], axis=1) > 2.5)]), 3)
    dust = next(l for l in b[1]["layers"] if l["id"] == "drawn-dust")
    stones = next(l for l in b[1]["layers"] if l["id"] == "stones")
    # they lie on the floor from the first frame; what counts is when they have clearly left it
    up = next(round(float(t), 3) for t in np.arange(0, 6, 1 / 60) if value(stones["tracks"]["lift"], t) > 0.05)
    same = [x["id"] for x, y in zip(a[1]["layers"], b[1]["layers"]) if x != y]
    r = {"freeOfItsPlace": [free(A), free(B)], "dustStarts": dust["start"], "stonesLift": up, "fastestStepStuds": [round(float(np.linalg.norm(np.diff(W, axis=0), axis=1).max()), 3) for W in (A, B)],
         "distanceToCoreAt6.19": round(float(np.linalg.norm(B[-1] - c)), 3), "release": m["release"], "layersThatDiffer": same}
    return r, r["freeOfItsPlace"][1] > r["freeOfItsPlace"][0] + 0.4 and dust["start"] < up < r["freeOfItsPlace"][0] and r["fastestStepStuds"][1] < 1.5 and m["release"] == 6.5 and same == ["slab-path"]


TESTS = {
    "silk-gold-2x": ("silk-proof", "Let the gold current travel twice as fast. Keep the cloth, camera, fixed paint and tear frame.", silk_current, check_silk, (4.0, 7.0, 9.8, 11.0)),
    "threads-hold": ("painted-threads", "Hold the dark before the blast 0.30 s longer. Everything after it keeps its own timing.", threads_hold, check_threads, (3.6, 4.4, 4.7, 5.4)),
    "crown-target": ("crownfall", "Let the sword come down four studs further right. Keep the camera and every time.", crown_target, check_crown, (0.4, 1.8, 2.72, 2.95)),
    "slab-resists": ("black-hole-dusk", "Let heavy slabs resist longer before accelerating. Keep core, pose, camera and the 6.50 s release.", slab_resists, check_slab, (2.9, 3.6, 4.6, 5.4)),
}


def run(project, name):
    eid, note, edit, check, times = TESTS[name]
    a, b = plan_of(project, eid), plan_of(project, eid, edit)
    r, ok = check(a, b)
    return {"scene": eid, "note": note, "passed": bool(ok), "measured": r}, a, b, times


def landmarks(project, eid):
    """Where the painted gold fork, its dot and each piece's middle sit on the whole cloth and on the torn piece, at the break."""
    d, plan, _ = plan_of(project, eid)
    l = next(x for x in plan["layers"] if x["id"] == "silk")
    k = next(a for a in d["assets"] if a["id"] == l["asset"])["params"]
    fork = k.get("forkU", 0.665), k.get("forkV", 0.55)
    size, aspect = k.get("forkSize", 0.05), k.get("aspect", 2.2)
    dot = (fork[0] + 0.95 * size / aspect, fork[1] - 0.10 * size)
    at = lambda t, uv, i=None: [round(float(x), 5) for x in choreo.eval_surface(l, t, [uv[0]], [uv[1]], i)[0][0, 0]]
    owner = int(np.argmax(np.asarray(choreo.seam_distance(l, np.array([fork[0]]), np.array([fork[1]]))).reshape(len(l["patches"]), -1)[:, 0]))
    rows = []
    for i, p in enumerate(l["patches"]):
        places = {"middle": tuple(p["at"]), **({"goldFork": fork, "goldDot": dot} if i == owner else {})}
        for name, uv in places.items():
            t = p["release"]
            whole, piece = at(t, uv), at(t, uv, i)
            rows.append({"piece": p["id"], "landmark": name, "restUV": [round(float(x), 4) for x in uv], "breaksAt": t, "onTheCloth": whole, "onThePiece": piece,
                         "gapStuds": round(float(np.linalg.norm(np.subtract(whole, piece))), 6), "pieceQuarterSecondLater": at(t + 0.25, uv, i)})
    return rows


if __name__ == "__main__":
    from flame.project import Project
    from flame.render import sheet
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    p = Project(ROOT / "examples/showcase")
    (out / "silk-landmarks.json").write_text(json.dumps({e: landmarks(p, e) for e in ("silk-proof",)}, indent=1) + "\n")
    for name in sys.argv[2:] or TESTS:
        r, a, b, times = run(p, name)
        (out / f"{name}.json").write_text(json.dumps(r, indent=1) + "\n")
        print(name, r["passed"], json.dumps(r["measured"])[:900], flush=True)
        for tag, x in (("before", a), ("after", b)):
            sheet((x[0], x[1], x[2]), times, (480, 270), cols=2, title=f"{name} {tag}").save(out / f"{name}-{tag}.jpg", quality=88)
