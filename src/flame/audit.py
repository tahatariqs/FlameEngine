"""The technical auditor. It finds what is broken or costly; it never says whether something looks good."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from . import choreo, preview
from .core import read_json
from .curves import sample, value
from .project import TIERS, validate

# Provisional planning limits, to be replaced by measurements on real devices.
LIMITS = {"high": {"peakParticlesEstimate": 300, "swarmFlecks": 2400, "parts": 140, "beams": 220, "lights": 6, "textureBytesEstimate": 12 << 20, "peakTransparentStuds2": 9000},
          "medium": {"peakParticlesEstimate": 160, "swarmFlecks": 1300, "parts": 80, "beams": 130, "lights": 4, "textureBytesEstimate": 8 << 20, "peakTransparentStuds2": 7500},
          "low": {"peakParticlesEstimate": 70, "swarmFlecks": 420, "parts": 40, "beams": 50, "lights": 2, "textureBytesEstimate": 4 << 20, "peakTransparentStuds2": 5000},
          "emergency": {"peakParticlesEstimate": 20, "swarmFlecks": 80, "parts": 20, "beams": 24, "lights": 1, "textureBytesEstimate": 3 << 20, "peakTransparentStuds2": 4000}}
NAMES = {"peakParticlesEstimate": "live particles", "swarmFlecks": "flecks in swarms", "parts": "parts", "beams": "beams", "lights": "lights", "textureBytesEstimate": "bytes of texture", "peakTransparentStuds2": "square studs of see-through area"}


def finding(severity, code, where, seen, expected, fix, evidence="") -> dict:
    return {k: v for k, v in dict(severity=severity, code=code, where=where, observed=seen, expected=expected, suggestion=fix, evidence=evidence).items() if v}


def _numbers(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _numbers(v, f"{path}.{k}" if path else str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _numbers(v, f"{path}[{i}]")
    elif isinstance(x, float):
        yield path, x


def plan_checks(plan: dict) -> list[dict]:
    out, tier, dur = [], plan.get("tier", ""), plan["duration"]
    for path, x in _numbers(plan["layers"]):
        if not math.isfinite(x):
            out.append(finding("error", "nonfinite", f"{tier} {path}", str(x), "a finite number", "Look for a zero-length axis or an empty curve."))
            break
    for l in plan["layers"]:
        w = f"{tier} {l['id']}"
        end = choreo.wall(l, l["finish"])
        if end > dur + 1e-6:
            out.append(finding("error", "outlives-scene", w, f"ends at {end:.2f} s", f"at most {dur:g} s", "Shorten it or raise durationSeconds."))
        if l["kind"] == "stream" and not l["stop"] < math.inf:
            out.append(finding("error", "endless", w, "never stops emitting", "an end marker", "Add endMarker."))
        for name in ("size", "width", "scale", "radius"):
            c = l["tracks"].get(name) if "tracks" in l else None
            if c:
                low = min(np.min(value(c, t)) if not isinstance(value(c, t), (int, float)) else value(c, t) for t in np.linspace(l["start"], l["finish"], 9)) if len(c.get("v", [[0]])[0] if isinstance(c.get("v", [0])[0], list) else [0]) == 1 else 0
                if low < 0:
                    out.append(finding("error", "negative-size", w, f"{name} reaches {low:.2f}", "zero or more", "Raise the lowest key."))
    return out


def art_checks(art: dict) -> list[dict]:
    out, seen = [], set()
    for tier, assets in art.items():
        for aid, r in assets.items():
            if r["status"] == "pending":
                if aid not in seen:
                    out.append(finding("warning", "not-made", f"asset {aid}", r.get("reason", "not built"), "finished art", r.get("fix", "")))
                seen.add(aid)
                continue
            f = r["files"].get("image")
            if f and f not in seen:
                seen.add(f)
                a = np.asarray(Image.open(f).convert("RGBA"))[..., 3]
                if a.max() < 8:
                    out.append(finding("error", "blank-image", f"asset {aid}", "completely transparent", "visible art", "Change the recipe parameters.", str(f)))
                elif r["kind"] == "texture" and not r["info"].get("tiles") and "-" not in aid and max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) > 24:
                    out.append(finding("warning", "touches-edge", f"asset {aid}", "opaque pixels at the border", "a clear margin", "Shrink the shape so it does not show a hard edge.", str(f)))
            m = r["files"].get("mesh") or r["files"].get("fracture")
            if m and m not in seen:
                seen.add(m)
                d = read_json(m, 128 << 20)
                for name, p in (d["parts"].items() if "parts" in d else ((p["id"], p) for p in d["pieces"])):
                    V, T = np.asarray(p["vertices"], float), np.asarray([[q[0] for q in t] for t in p["triangles"]])
                    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
                    bad = int((area < 1e-9).sum())
                    if bad:
                        out.append(finding("warning", "flat-triangles", f"asset {aid}/{name}", f"{bad} triangles with no area", "none", "Clean the mesh.", str(m)))
                    if len(T) > 20000:
                        out.append(finding("error", "too-many-triangles", f"asset {aid}/{name}", str(len(T)), "20000, Roblox's limit for one mesh", "Split or simplify it.", str(m)))
                    if "pieces" in d:
                        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
                        _, n = np.unique(e, axis=0, return_counts=True)
                        if (n != 2).any():
                            out.append(finding("error", "open-cut", f"asset {aid}/{name}", f"{int((n != 2).sum())} open edges", "a closed solid", "Cut it again with another seed.", str(m)))
    return out


def swings(v, size) -> list[int]:
    """Where a signal turns after moving at least `size`: each flash is one rise and one fall."""
    out, ref, way = [], v[0], 0
    for i, x in enumerate(v):
        if way >= 0 and x > ref or way <= 0 and x < ref:
            if abs(x - ref) >= size and way == 0:
                way = 1 if x > ref else -1
            if way:
                ref = x
        elif abs(x - ref) >= size:
            out.append(i)
            way, ref = (-1 if x < ref else 1), x
    return out


def strobe(eff: dict, plan: dict, built: dict):
    """(time, flashes) when more than three large flashes fall in one second. The plan is searched first because it is
    quick; real frames at 20 a second are drawn only where it looks suspicious."""
    fps, dur = 30, plan["duration"]
    ts = np.arange(0, dur, 1 / fps)
    level = np.zeros(len(ts))
    for l in plan["layers"]:
        if l["kind"] not in ("card", "shape", "light", "post", "bolt"):
            continue
        tr = l["tracks"]
        for i, t in enumerate(ts):
            if choreo.alive(l, t):
                if l["kind"] in ("card", "shape"):
                    level[i] += min(1, max(sample(tr["size"], t)) / 12) * value(tr["opacity"], t)
                elif l["kind"] == "bolt":
                    level[i] += 0.3 * value(tr["opacity"], t)
                elif "brightness" in tr:
                    level[i] += abs(value(tr["brightness"], t)) * (0.1 if l["kind"] == "light" else 1)
    turns = swings(level, 0.15)
    busy = [ts[a] for a, b in zip(turns, turns[6:]) if ts[b] - ts[a] <= 1]
    for t0 in busy[:1]:
        look = [t0 - 0.1 + i / 20 for i in range(24) if 0 <= t0 - 0.1 + i / 20 <= dur]
        luma = np.array(preview.frames((eff, plan, built, True), [(t, 160, 90, "player") for t in look])).mean((1, 2, 3)) / 255
        n = len(swings(luma, 0.08)) / 2
        if n >= 3:
            return t0, math.ceil(n)
    return None


def frame_checks(eff: dict, plan: dict, built: dict, folder=None) -> tuple[list[dict], dict]:
    """Small frames across the scene, compared with the same stage while nothing is playing."""
    dur, out = plan["duration"], []
    n = 24
    ts = [dur * (i + 0.5) / n for i in range(n)] + [dur]
    W, H = 160, 90
    fr = np.array(preview.frames((eff, plan, built, True), [(t, W, H, "player") for t in ts])).astype(float) / 255
    # The stage alone at the same instants, so moving stand-ins do not count as the effect.
    empty = {**plan, "layers": [l for l in plan["layers"] if l["kind"] in ("path", "pose", "reach", "camera")]}
    base = np.array(preview.frames((eff, empty, built, True), [(t, W, H, "player") for t in ts])).astype(float) / 255
    change = np.abs(fr - base).max(-1)
    cover = (change > 0.06).mean((1, 2))
    luma = fr.mean((1, 2, 3))
    blown = (fr.min(-1) > 0.98).mean((1, 2))
    visual = [l for l in plan["layers"] if l["kind"] not in ("path", "pose", "reach", "spring", "camera", "light", "post")]
    if visual:
        if cover.max() < 0.0005:
            out.append(finding("error", "blank", f"{plan['tier']} player view", "nothing is visible at any time", "a visible effect", "Check the bindings, sizes and opacity."))
        gap = None
        for i, t in enumerate(ts[:-1]):
            on = any(choreo.alive(l, t) for l in visual)
            if on and cover[i] < 0.0002 and any(cover[:i] > 0.002) and any(cover[i + 1:-1] > 0.002):
                gap = t
        if gap is not None:
            out.append(finding("warning", "gap", f"{plan['tier']} at {gap:.2f} s", "the effect disappears and comes back", "a continuous read, or a pause you meant", "Hold something on screen, or list 'gap' in auditExceptions."))
        if cover[-1] > 0.001:
            out.append(finding("error", "leftover", f"{plan['tier']} at the end", f"{cover[-1]:.1%} of the view still differs", "a clean scene", "Fade the last layer before the scene ends."))
    if blown.max() > 0.25:
        i = int(blown.argmax())
        out.append(finding("warning", "washed-out", f"{plan['tier']} at {ts[i]:.2f} s", f"{blown[i]:.0%} of the view is white", "under 25%", "Lower the flash or make its bright centre smaller."))
    hit = strobe(eff, plan, built)
    if hit:
        out.append(finding("error", "flashing", f"{plan['tier']} at {hit[0]:.2f} s", f"{hit[1]} large flashes within one second", "three or fewer", "Slow or soften them; fast flashing can harm people."))
    return out, {"times": [round(t, 3) for t in ts], "coverage": [round(float(x), 4) for x in cover], "luma": [round(float(x), 4) for x in luma], "peakWhite": round(float(blown.max()), 4), "backend": "offline-schematic"}


def run(project, b: dict, look=True, say=lambda text: None) -> dict:
    say("  checking the data and the cost of every tier")
    eff, plans, out = b["effect"], b["plans"], []
    out += [finding(d.severity, d.code, d.path, d.message, "", d.fix) for d in validate(eff, project) if d.severity != "info"]
    used = {l.get("asset") for l in eff.data["layers"]} | {o.get("asset") for q in eff.data.get("quality", {}).values() for o in q.values()} | {p.get("asset") for p in eff.data.get("preview", {}).get("props", [])}
    out += [finding("info", "unused-asset", f"asset {a['id']}", "no layer uses it", "", "Remove it to save time and memory.") for a in eff.data.get("assets", []) if a["id"] not in used]
    out += art_checks(b["art"])
    for t in TIERS:
        out += plan_checks(plans[t])
        cost = b["manifest"]["budgets"][t]
        for k, top in LIMITS[t].items():
            if cost.get(k, 0) > top:
                out.append(finding("warning", "over-budget", t, f"{cost[k]} {NAMES[k]}", f"about {top}, a provisional target", "Cut background layers in this tier first."))
        if not [l for l in plans[t]["layers"] if l["kind"] not in ("light", "post", "camera")]:
            out.append(finding("error", "empty-tier", t, "nothing left to see", "the main shape", "Keep at least the focal layer in every tier."))
    frames = {}
    if look:
        for t in ("high", "low"):
            say(f"  drawing tier {t} and measuring it")
            f, frames[t] = frame_checks(eff.data, plans[t], b["art"][t])
            out += f
    allowed = eff.data.get("auditExceptions", {})
    for f in out:
        if f["code"] in allowed and f["severity"] != "error":
            f["severity"], f["accepted"] = "info", str(allowed[f["code"]])
    order = {"error": 0, "warning": 1, "info": 2}
    out.sort(key=lambda f: order[f["severity"]])
    return {"schemaVersion": 1, "effect": eff.id, "revision": b["revision"], "passed": not any(f["severity"] == "error" for f in out), "findings": out, "frames": frames, "limits": LIMITS, "basis": "Static plan, real art files and offline frames. Roblox was not involved."}
