"""Export, install, update and remove. Every managed file is named in a receipt, and nobody's edits are overwritten."""
from __future__ import annotations

import difflib
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import RUNTIME_VERSION, __version__, build, luau, resource, tools
from .core import Diagnostic, FlameError, digest, file_digest, read_json, write_bytes, write_json, write_text
from .project import TIERS, Project

PART_OF = {"camera": "Camera", "pose": "Motion", "reach": "Motion", "spring": "Motion", "path": "Motion"}  # every other kind is VFX
RECEIPT = "receipt.json"
HEAD = "Installed by Flame. Edit the effect with the flame tool, not this folder."


def runtime_parts(kinds) -> list[str]:
    return sorted({"Core", "Net", *(PART_OF.get(k, "VFX") for k in kinds)})


def runtime_files(parts, dev=False) -> dict[str, bytes]:
    root = resource("runtime", "roblox", "Flame")
    parts = {*parts, *(["Dev"] if dev else [])}
    return {f"Flame/{f.relative_to(root).as_posix()}": f.read_bytes() for f in sorted(root.rglob("*.luau"))
            if len(f.relative_to(root).parts) == 1 or f.relative_to(root).parts[0] in parts}


def effect_files(b: dict) -> dict[str, bytes]:
    root = b["out"] / "effect"
    return {f"FlameEffects/{b['effect'].id}/{f.relative_to(root).as_posix()}": f.read_bytes() for f in sorted(root.rglob("*.luau"))}


def record(b: dict) -> dict:
    m = b["manifest"]
    return {"revision": b["revision"], "inputs": m["inputs"], "owner": m["owner"], "runtime": m["runtime"], "kinds": sorted({l["kind"] for l in b["effect"].data["layers"]}),
            "assets": {f"{r['asset']}@{r['tier']}": r["roblox"] for r in m["assets"]}}


def waiting(b: dict) -> list[str]:
    return sorted({r["asset"] for r in b["manifest"]["assets"] if r["kind"] in ("texture", "flipbook") and not str(r["roblox"]).startswith("rbxassetid")})


def asset_notice(b: dict) -> list[Diagnostic]:
    w = waiting(b)
    return [Diagnostic("warning", "not-uploaded", f"{len(w)} image(s) have no Roblox ID yet ({', '.join(w)}). In a real game they use their stand-ins until then.", fix=f"flame assets upload {b['effect'].id} --owner user:<id> --dry-run")] if w else []


# --- exporting ----------------------------------------------------------------------------------------------------
USAGE = '''-- Example LocalScript. Put it in StarterPlayerScripts.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Flame = require(ReplicatedStorage:WaitForChild("Flame"))
ReplicatedStorage:WaitForChild("FlameEffects")

Flame.Preload({{ {id} }}, 5)

local handle = Flame.Play({id}, {{
	bindings = {{
{bindings}
	}},
	camera = "gameplay", -- "accent" adds shake, "cinematic" directs the camera for this player
	onMarker = function(marker)
		print("reached", marker) -- cosmetic cues only; keep damage on the server
	end,
}})
if handle.Status == "failed" then
	warn(handle.Error)
end
-- handle:Stop(0.3) ends it gently, handle:Cancel() ends it now.
'''
SAMPLE = {"transform": "CFrame.new(0, 3, -10), -- a CFrame, or a function that returns one", "attachment": "tool.Handle.Attachment, -- an Attachment that moves with the thing", "character": "game.Players.LocalPlayer.Character, -- a character Model",
          "rig": "model, -- a Model with Motor6Ds", "target": "targetPart, -- a part, attachment or model to follow", "camera": "workspace.CurrentCamera,", "prop": "displayModel, -- an anchored display copy; never a physics-driven part"}


def usage(eff) -> str:
    rows = "\n".join(f"\t\t[{luau.string(x['id'])}] = {SAMPLE[x['kind']]}" for x in eff.data.get("bindings", []))
    return USAGE.format(id=luau.string(eff.id), bindings=rows)


def export(project: Project, builds: list[dict], out: Path, dev=False) -> dict:
    kinds = {k for b in builds for k in record(b)["kinds"]}
    files = runtime_files([*runtime_parts(kinds), *(["Motion"] if dev else [])], dev)
    for b in builds:
        files |= effect_files(b)
    tree = {"$className": "DataModel", "ReplicatedStorage": {"Flame": {"$path": "Flame"}, "FlameEffects": {"$path": "FlameEffects"}}}
    if dev:
        for b in builds:
            for f in sorted((b["out"] / "localart").glob("*.luau")):
                files[f"FlameLocalArt/{b['effect'].id}/{f.name}"] = f.read_bytes()
        if any(k.startswith("FlameLocalArt/") for k in files):
            tree["ReplicatedStorage"]["FlameLocalArt"] = {"$path": "FlameLocalArt"}
    files["default.project.json"] = (json.dumps({"name": out.name, "tree": tree}, indent=2) + "\n").encode()
    for b in builds:
        files[f"usage/{b['effect'].id}.client.luau"] = usage(b["effect"]).encode()
    files["README.md"] = _readme(builds, dev).encode()
    files["package.json"] = (json.dumps({"schemaVersion": 1, "flame": __version__, "runtime": RUNTIME_VERSION, "development": dev, "effects": {b["effect"].id: record(b) for b in builds}}, indent=2) + "\n").encode()
    stage = project.state / "tmp" / f"export-{digest(sorted(files))[:8]}"
    shutil.rmtree(stage, ignore_errors=True)
    for k, v in files.items():
        write_bytes(stage / k, v)
    check = rojo_build(stage / "default.project.json", stage / f"{out.name}.rbxl")
    if check["state"] == "failed":
        shutil.rmtree(stage, ignore_errors=True)
        raise FlameError("Rojo refused the package: " + check["reason"], "rojo-failed")
    if out.exists() and not (out / "package.json").exists() and any(out.iterdir()):
        shutil.rmtree(stage, ignore_errors=True)
        raise FlameError(f"{out} has files that Flame did not make.", "conflict", str(out), "Choose an empty folder with --out.", status="conflict")
    from .core import replace_tree
    replace_tree(stage, out)
    return {"files": sorted(files), "rojo": check, "bytes": sum(map(len, files.values()))}


def _readme(builds, dev) -> str:
    ids = ", ".join(b["effect"].id for b in builds)
    return f"""# {ids}

Made with Flame {__version__}, runtime {RUNTIME_VERSION}.

- Rojo: copy `Flame` and `FlameEffects` into your project and map both into ReplicatedStorage, as `default.project.json` does. `flame install` does this for you and can undo it.
- Studio: open the `.rbxl` file here and copy the two folders from its ReplicatedStorage into yours.
- Playing it: see `usage/`.

Images without a Roblox ID use stand-ins. `package.json` lists which ones.
{"This is a development package: it holds test tools and local art. Do not ship it." if dev else ""}
"""


def rojo_build(project_file: Path, out: Path) -> dict:
    exe = tools.find("rojo")
    if not exe:
        return {"state": "not checked", "reason": "Rojo is not installed here."}
    p = subprocess.run([str(exe), "build", str(project_file), "-o", str(out)], capture_output=True, text=True, timeout=60)
    return {"state": "built", "file": out.name, "bytes": out.stat().st_size} if p.returncode == 0 else {"state": "failed", "reason": (p.stderr or p.stdout).strip()[-600:]}


# --- installing into a Rojo project ------------------------------------------------------------------------------------
def load_receipt(base: Path) -> dict:
    f = base / RECEIPT
    return read_json(f) if f.exists() else {"flameReceipt": 1, "runtime": None, "effects": {}, "files": {}, "mapping": None}


def _desired(base: Path, receipt: dict, builds: list[dict], drop: str | None) -> tuple[dict, dict]:
    """The whole managed folder after this change. Effects that are not part of it keep exactly what they have."""
    effects = {k: v for k, v in receipt["effects"].items() if k != drop} | {b["effect"].id: record(b) for b in builds}
    want: dict[str, bytes | None] = {}
    touched = {b["effect"].id for b in builds} | {drop}
    for f in receipt["files"]:
        if f.startswith("FlameEffects/") and f.split("/")[1] not in touched:
            want[f] = None  # keep as it is
    for b in builds:
        want |= effect_files(b)
    if effects:
        need = runtime_parts(k for e in effects.values() for k in e["kinds"])
        if builds:
            want |= runtime_files(need)
        else:  # removing one effect leaves the shared runtime alone
            want |= {f: None for f in receipt["files"] if f.startswith("Flame/")}
    return effects, want


def changes(base: Path, receipt: dict, want: dict) -> list[dict]:
    import hashlib
    rows = []
    for f in sorted({*want, *receipt["files"]}):
        path, known = base / f, receipt["files"].get(f)
        now = file_digest(path) if path.is_file() else None
        new = want.get(f)
        if f in want and new is None:
            continue
        if f not in want:
            rows.append({"path": f, "do": "gone" if now is None else "remove" if now == known else "conflict", "why": "you edited it"})
            continue
        h = hashlib.sha256(new).hexdigest()
        if path.exists() and not path.is_file():
            rows.append({"path": f, "do": "conflict", "why": "a folder is in the way"})
        elif now == h:
            rows.append({"path": f, "do": "same"})
        elif now is None:
            rows.append({"path": f, "do": "add"})
        elif known is None:
            rows.append({"path": f, "do": "conflict", "why": "this file was here before Flame"})
        else:
            rows.append({"path": f, "do": "update" if now == known else "conflict", "why": "you edited it"})
    managed = {*want, *receipt["files"]}
    for top in ("Flame", "FlameEffects"):
        for p in sorted((base / top).rglob("*")) if (base / top).is_dir() else []:
            rel = p.relative_to(base).as_posix()
            if p.is_file() and rel not in managed and not (rel.startswith("FlameEffects/") and len(rel.split("/")) == 2):
                rows.append({"path": rel, "do": "conflict", "why": "it is inside Flame's folder but Flame did not make it"})
    return rows


class Transaction:
    """Applies file changes and puts everything back if any of them fails."""

    def __init__(self):
        self.done: list[tuple[Path, bytes | None]] = []

    def write(self, path: Path, data: bytes):
        self.done.append((path, path.read_bytes() if path.is_file() else None))
        write_bytes(path, data)

    def remove(self, path: Path, stop: Path):
        self.done.append((path, path.read_bytes()))
        path.unlink()
        prune(path.parent, stop)

    def rollback(self):
        for path, before in reversed(self.done):
            if before is None:
                path.unlink(missing_ok=True)
            else:
                write_bytes(path, before)


def prune(d: Path, stop: Path):
    while d != stop and d.is_dir() and not any(d.iterdir()):
        d.rmdir()
        d = d.parent


def find_game(into: str | None) -> tuple[Path, Path | None]:
    """The game folder and its Rojo project file."""
    p = Path(into or ".").resolve()
    f = p if p.is_file() else p / "default.project.json"
    root = p.parent if p.is_file() else p
    if not root.is_dir():
        raise FlameError(f"{root} is not a folder.", "missing-file", str(root))
    return root, f if f.exists() else None


def mapping(project_file: Path, base: Path, add: bool, ours: dict | None) -> dict:
    """The new text of the Rojo project file, or why it must not be changed."""
    text = project_file.read_text("utf-8")
    try:
        d = json.loads(text)
    except json.JSONDecodeError as e:
        raise FlameError(f"{project_file.name} could not be read as plain JSON ({e.msg}, line {e.lineno}).", "invalid-json", str(project_file), "Add the mapping by hand; `flame install --dry-run` prints it.") from None
    rel = base.relative_to(project_file.parent).as_posix()
    want = {"Flame": {"$path": f"{rel}/Flame"}, "FlameEffects": {"$path": f"{rel}/FlameEffects"}}
    tree = d.setdefault("tree", {"$className": "DataModel"})
    rs = tree.get("ReplicatedStorage")
    if add:
        rs = tree.setdefault("ReplicatedStorage", {})
        for k, v in want.items():
            if k in rs and rs[k] != v:
                raise FlameError(f"{project_file.name} already maps ReplicatedStorage.{k} to something else.", "conflict", f"tree.ReplicatedStorage.{k}", "Rename or remove that entry first.", status="conflict")
            src = rs.get("$path")
            if src and any((project_file.parent / src / n).exists() for n in (k, f"{k}.luau", f"{k}.lua")):
                raise FlameError(f"{src} already holds something called {k}.", "conflict", f"{src}/{k}", "Rename it first.", status="conflict")
            rs[k] = v
    elif rs:
        for k, v in want.items():
            if rs.get(k) == v:
                del rs[k]
        if not rs and ours and ours.get("madeSection"):
            del tree["ReplicatedStorage"]
    pad = re.search(r"\n([ \t]+)\"", text)
    new = json.dumps(d, indent=pad[1] if pad else 2, ensure_ascii=False) + ("\n" if text.endswith("\n") else "")
    if json.loads(text) == d:
        new = text
    diff = "".join(difflib.unified_diff(text.splitlines(True), new.splitlines(True), project_file.name, project_file.name))
    return {"text": new, "diff": diff, "madeSection": add and "ReplicatedStorage" not in json.loads(text).get("tree", {}), "fragment": {"ReplicatedStorage": want}}


def apply(game: Path, project_file: Path | None, folder: str, builds: list[dict], drop: str | None = None, map_it=False, dry_run=False, hook=None) -> dict:
    """Install, update or remove. Plans everything, then changes everything or nothing."""
    base = (game / folder).resolve()
    if not base.is_relative_to(game) or base == game:
        raise FlameError(f"--folder must be inside {game}.", "unsafe-path", "--folder")
    receipt = load_receipt(base)
    if drop and drop not in receipt["effects"]:
        raise FlameError(f"'{drop}' is not installed in {base}.", "not-installed", fix="Installed: " + (", ".join(receipt["effects"]) or "nothing"))
    major = RUNTIME_VERSION.split(".")[0]
    old = [k for k, v in receipt["effects"].items() if v["runtime"].split(".")[0] != major and k not in {b["effect"].id for b in builds} and k != drop]
    if builds and old:
        raise FlameError(f"The runtime would move to {RUNTIME_VERSION}, but {', '.join(old)} needs an older one.", "runtime-version", fix="Update them together: flame update --all", status="conflict")
    effects, want = _desired(base, receipt, builds, drop)
    rows = changes(base, receipt, want)
    bad = [r for r in rows if r["do"] == "conflict"]
    m = None
    if project_file and (map_it or (receipt["mapping"] and not effects) or builds):
        m = mapping(project_file, base, bool(effects), receipt["mapping"])
    out = {"game": str(game), "folder": folder, "changes": [r for r in rows if r["do"] != "same"], "unchanged": sum(r["do"] == "same" for r in rows), "mappingDiff": m["diff"] if m else "",
           "mapping": "none" if not m else "already mapped" if not m["diff"] else "applied" if (map_it or not effects) else "not applied", "effects": sorted(effects), "dryRun": dry_run}
    if bad:
        raise FlameError(f"{len(bad)} file(s) are not as Flame left them. Nothing was changed.", status="conflict",
                         diagnostics=[Diagnostic("error", "conflict", f"{r['path']}: {r['why']}.", str(base / r["path"]), "Move your change somewhere else, or delete the file, then run it again.") for r in bad])
    files = {f: receipt["files"][f] for f, d in want.items() if d is None} | {f: digest_bytes(d) for f, d in want.items() if d is not None}
    new = {"flameReceipt": 1, "note": HEAD, "flame": __version__, "runtime": RUNTIME_VERSION if builds else receipt["runtime"], "source": "rojo", "effects": effects, "files": dict(sorted(files.items())),
           "mapping": receipt["mapping"]}
    write_map = bool(m and m["diff"] and (map_it or not effects))
    if write_map:
        new["mapping"] = {"file": project_file.name, "madeSection": m["madeSection"]} if effects else None
    out["changed"] = sum(r["do"] in ("add", "update", "remove") for r in rows) + write_map
    same_receipt = {k: v for k, v in receipt.items() if k != "note"} == {k: v for k, v in new.items() if k != "note"}
    if dry_run or (not out["changed"] and same_receipt):
        return out
    t = Transaction()
    try:
        for i, r in enumerate(x for x in rows if x["do"] in ("add", "update", "remove")):
            if hook:
                hook(i, r)
            if r["do"] == "remove":
                t.remove(base / r["path"], base)
            else:
                t.write(base / r["path"], want[r["path"]])
        if write_map:
            t.write(project_file, m["text"].encode())
        if effects:
            t.write(base / RECEIPT, (json.dumps(new, indent=2) + "\n").encode())
        elif (base / RECEIPT).exists():
            t.remove(base / RECEIPT, game)
        if project_file and (write_map or receipt["mapping"]):
            with tempfile.TemporaryDirectory() as tmp:
                out["rojo"] = rojo_build(project_file, Path(tmp) / "check.rbxl")
            if out["rojo"]["state"] == "failed":
                raise FlameError("Rojo could not build the game with this change, so it was undone: " + out["rojo"]["reason"], "rojo-failed")
    except BaseException:
        t.rollback()
        if not receipt["files"]:
            for top in ("Flame", "FlameEffects"):
                for d in sorted((base / top).rglob("*"), reverse=True) if (base / top).is_dir() else []:
                    if d.is_dir():
                        prune(d, game)
            prune(base, game)
        raise
    return out


def digest_bytes(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()
