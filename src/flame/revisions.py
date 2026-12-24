"""Immutable revisions, semantic diffs, locks, pins and staged restore."""
from __future__ import annotations

import copy
import fnmatch
import json
import re
import shutil
import time

from .core import Diagnostic, FlameError, digest, read_json, replace_tree, write_json
from .project import Effect, Project, migrate, validate

REV = re.compile(r"^r\d{3,}$")


def _dir(project: Project, eid: str):
    return project.state / "revisions" / eid


def index(project: Project, eid: str) -> dict:
    p = _dir(project, eid) / "index.json"
    return read_json(p) if p.exists() else {"revisions": [], "pins": {}, "notes": [], "rejected": {}}


def _save(project, eid, ix):
    write_json(_dir(project, eid) / "index.json", ix)


def commit(project: Project, eff: Effect, manifest: dict, reason: str = "") -> tuple[str, bool]:
    ix = index(project, eff.id)
    presets = {n: project.presets()[n] for n in sorted({l["preset"] for l in eff.data["layers"] if "preset" in l})}
    clips = {l["clip"]: read_json(project.root / "clips" / f"{l['clip']}.json") for l in eff.data["layers"] if l["kind"] == "pose"}
    key = digest(eff.data, presets, clips, manifest["compileKeys"])
    if ix["revisions"] and ix["revisions"][-1]["key"] == key:
        return ix["revisions"][-1]["id"], False
    rid = f"r{len(ix['revisions']) + 1:03d}"
    d = _dir(project, eff.id) / rid
    staged = project.state / "tmp" / f"{eff.id}-{rid}"
    shutil.rmtree(staged, ignore_errors=True)
    write_json(staged / "effect.json", eff.data)
    write_json(staged / "inputs.json", {"presets": presets, "clips": clips})
    slim = {k: v for k, v in manifest.items() if k != "assets"} | {"assets": [{k: v for k, v in a.items() if k != "file"} for a in manifest["assets"]]}
    write_json(staged / "manifest.json", slim)
    replace_tree(staged, d)
    ix["revisions"].append({"id": rid, "parent": ix["revisions"][-1]["id"] if ix["revisions"] else None, "key": key, "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "reason": reason or ("first build" if rid == "r001" else "inputs changed"), "technical": "built"})
    _save(project, eff.id, ix)
    return rid, True


def load(project: Project, eid: str, rid: str) -> dict:
    if not REV.match(rid):
        raise FlameError(f"'{rid}' is not a revision name.", "unknown-revision", fix="Revisions look like r001.")
    p = _dir(project, eid) / rid / "effect.json"
    if not p.exists():
        known = [r["id"] for r in index(project, eid)["revisions"]]
        raise FlameError(f"'{eid}' has no revision {rid}.", "unknown-revision", fix="Known: " + (", ".join(known) or "none"))
    return read_json(p)


def flatten(x, path="") -> dict:
    """Lists of things with IDs are addressed by ID, so reordering is not reported as a change."""
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            out |= flatten(v, f"{path}.{k}" if path else k)
        return out or {path: {}}
    if isinstance(x, list) and x and all(isinstance(i, dict) and "id" in i for i in x):
        out = {}
        for i in x:
            out |= flatten({k: v for k, v in i.items() if k != "id"}, f"{path}.{i['id']}")
        return out
    return {path: x}


def diff(a: dict, b: dict) -> list[dict]:
    fa, fb = flatten(a), flatten(b)
    out = []
    for k in sorted(set(fa) | set(fb)):
        if fa.get(k, ...) != fb.get(k, ...):
            row = {"path": k}
            if k in fa:
                row["from"] = fa[k]
            if k in fb:
                row["to"] = fb[k]
            out.append(row)
    return out


def locked(locks: list[str], path: str) -> str | None:
    return next((l for l in locks if path == l or path.startswith(l + ".") or fnmatch.fnmatchcase(path, l)), None)


def check_locks(before: dict, after: dict) -> list[Diagnostic]:
    locks = before.get("locks", [])
    return [Diagnostic("error", "locked", f"'{c['path']}' is locked by '{l}'.", c["path"], "Ask first, or run flame unlock.")
            for c in diff(before, after) if (l := locked(locks, c["path"]))]


def set_values(project: Project, eid: str, changes: dict[str, object], dry_run=False) -> dict:
    """Validated, lock-aware edits addressed by stable IDs, e.g. layers.sparks.count."""
    eff = project.load(eid)
    before = copy.deepcopy(eff.data)
    for path, val in changes.items():
        node, parts = eff.data, path.split(".")
        for i, k in enumerate(parts):
            last = i == len(parts) - 1
            if isinstance(node, list):
                hit = next((n for n in node if isinstance(n, dict) and n.get("id") == k), None)
                if hit is None or last:
                    raise FlameError(f"There is nothing at '{path}'.", "unknown-path", path, "IDs here: " + ", ".join(str(n.get("id")) for n in node if isinstance(n, dict)))
                node = hit
            elif last:
                if k == "id":
                    raise FlameError("IDs are stable; make a new layer instead.", "locked-field", path)
                if val is None:
                    node.pop(k, None)
                else:
                    node[k] = val
            else:
                node = node.setdefault(k, {})
                if not isinstance(node, (dict, list)):
                    raise FlameError(f"'{'.'.join(parts[:i + 1])}' is a value, not a group.", "unknown-path", path)
    bad = check_locks(before, eff.data) or [d for d in validate(eff, project) if d.severity == "error"]
    if bad:
        raise FlameError(f"The change was refused; '{eid}' is untouched.", diagnostics=bad)
    changed = diff(before, eff.data)
    if changed and not dry_run:
        write_json(eff.path, eff.data)
    return {"changes": changed, "dryRun": dry_run}


def restore(project: Project, eid: str, rid: str, dry_run: bool) -> dict:
    old = load(project, eid, rid)
    cur = read_json(project.effect_path(eid)) if project.effect_path(eid).exists() else {}
    cur = migrate(cur)[0] if cur else {}
    saved = read_json(_dir(project, eid) / rid / "inputs.json")
    presets = project.presets()
    drift = [n for n, v in saved["presets"].items() if presets.get(n) != v]
    clip_drift = []
    for n, v in saved["clips"].items():
        p = project.root / "clips" / f"{n}.json"
        if not p.exists() or read_json(p) != v:
            clip_drift.append(n)
    if not dry_run:
        for n in drift:
            write_json(project.root / "presets" / f"{n}.json", saved["presets"][n])
        for n in clip_drift:
            write_json(project.root / "clips" / f"{n}.json", saved["clips"][n])
        write_json(project.effect_path(eid), old)
    return {"changes": diff(cur, old), "presetsRestored": drift, "clipsRestored": clip_drift, "dryRun": dry_run}


def pin(project: Project, eid: str, rid: str, name: str = "user") -> dict:
    load(project, eid, rid)
    ix = index(project, eid)
    ix["pins"][name] = rid
    _save(project, eid, ix)
    return ix["pins"]


def note(project: Project, eid: str, text: str, rid: str | None = None) -> dict:
    ix = index(project, eid)
    row = {"text": text[:4000], "revision": rid or (ix["revisions"][-1]["id"] if ix["revisions"] else None), "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    ix["notes"].append(row)
    _save(project, eid, ix)
    return row


def record_review(project, eid, rid, summary: dict) -> None:
    ix = index(project, eid)
    for r in ix["revisions"]:
        if r["id"] == rid:
            r.setdefault("reviews", []).append(summary)
    _save(project, eid, ix)


def standing(project: Project, eid: str) -> dict:
    """Latest valid, best comparable review and user pin are separate answers. A pin always wins."""
    ix = index(project, eid)
    revs = ix["revisions"]
    seen = [(n, r["id"], r["reviews"][-1]) for n, r in enumerate(revs) if r.get("reviews")]
    best = unranked = None
    if seen:
        # Totals only compare when the same things were scored from the same kind of evidence.
        same = lambda x: (x["coverage"], x["evidence"])
        ref = same(seen[-1][2])
        group = [x for x in seen if same(x[2]) == ref and x[2]["verdict"] != "reject"]
        best = max(group, key=lambda x: (x[2]["points"], x[0]))[1] if group else None
        unranked = [r for _, r, x in seen if same(x) != ref]
    user, latest = ix["pins"].get("user"), revs[-1]["id"] if revs else None
    why = "You pinned it." if user else "It has the highest comparable review." if best else "It is the newest build that passed technical checks."
    if not user and best and best != latest:
        why += f" {latest} is newer but {'scored lower' if any(r == latest for _, r, _ in seen) else 'has no review yet'}."
    return {"latestValid": latest, "bestReviewed": best, "userPin": user, "recommended": user or best or latest, "why": why, "notComparable": unranked or []}
