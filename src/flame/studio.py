"""Everything an agent needs to test or install in Roblox Studio. This program cannot reach Studio itself, so each command
here writes real files plus exact steps, and answers needs_studio rather than claiming a result."""
from __future__ import annotations

from pathlib import Path

from . import build, delivery, luau, resource
from .core import Diagnostic, FlameError, Result, file_digest, read_json, write_json, write_text
from .project import TIERS, Project

PART_LIMIT = 90_000  # characters per execute_luau call


def _long(s: str) -> str:
    n = 1
    while "]" + "=" * n + "]" in s:
        n += 1
    e = "=" * n
    return f"[{e}[\n{s}]{e}]"


def tree(files: dict[str, bytes]) -> list[dict]:
    """Roblox instances for a file tree, by Rojo's rules: a folder with init.luau is the module itself."""
    mods, folders = {}, set()
    for f, data in files.items():
        parts = f.split("/")
        name = parts[-1].removesuffix(".luau")
        path = "/".join(parts[:-1] if name == "init" else [*parts[:-1], name])
        mods[path] = data.decode()
        for i in range(1, len(path.split("/"))):
            folders.add("/".join(path.split("/")[:i]))
    rows = [{"path": p, "class": "ModuleScript", "source": s} for p, s in mods.items()] + [{"path": p, "class": "Folder", "source": ""} for p in folders - mods.keys()]
    return sorted(rows, key=lambda r: (r["path"].count("/"), r["path"]))


def scripts(package: dict) -> list[str]:
    """The installer as one or more execute_luau payloads. Long packages are handed over in pieces first."""
    body = resource("studio", "install.luau").read_text()
    head = {k: v for k, v in package.items() if k != "modules"}
    rows = [f"{{ path = {luau.string(m['path'])}, class = {luau.string(m['class'])}, source = {_long(m['source'])} }}" for m in package["modules"]]
    pieces, now = [], []
    for m, r in zip(package["modules"], rows):
        # One very long module is cut up and joined again on the other side.
        if len(r) > PART_LIMIT:
            s = m["source"]
            for i in range(0, len(s), PART_LIMIT):
                pieces.append([f"{{ path = {luau.string(m['path'])}, class = {luau.string(m['class'])}, source = {_long(s[i:i + PART_LIMIT])}, more = {'true' if i + PART_LIMIT < len(s) else 'false'} }}"])
            continue
        if now and sum(map(len, now)) + len(r) > PART_LIMIT:
            pieces.append(now)
            now = []
        now.append(r)
    if now:
        pieces.append(now)
    key = luau.string("FlameInstall" + package["stamp"])
    out = [f"local box = shared[{key}] or {{}}\nif {i + 1} == 1 then box = {{}} end\nshared[{key}] = box\nfor _, m in {{\n" + ",\n".join(p) + f"\n}} do\n\tlocal last = box[#box]\n\tif last and last.more and last.path == m.path then\n\t\tlast.source ..= m.source\n\t\tlast.more = m.more\n\telse\n\t\ttable.insert(box, m)\n\tend\nend\nreturn \"part {i + 1} of {len(pieces)} received\"\n"
           for i, p in enumerate(pieces)]
    return out + [f"local PACKAGE: any = {luau.value(head)}\nPACKAGE.modules = shared[{key}] or {{}}\nshared[{key}] = nil\nif #PACKAGE.modules ~= {len(package['modules'])} then\n\treturn '{{\"status\":\"failed\",\"reason\":\"Some parts did not arrive. Run them all again, in order.\"}}'\nend\ntable.sort(PACKAGE.modules, function(a, b)\n\tlocal x, y = select(2, string.gsub(a.path, \"/\", \"\")), select(2, string.gsub(b.path, \"/\", \"\"))\n\treturn if x == y then a.path < b.path else x < y\nend)\n" + body]


def install(b: dict | None, eid: str, place: int | None, out: Path, fail_after: int | None = None) -> dict:
    """b is None to remove. The script itself sees which other effects are in the place, and keeps the runtime for them."""
    files, sweep = {}, [f"FlameEffects/{eid}"]
    if b:
        files = delivery.effect_files(b) | delivery.runtime_files(["Core", "Net", "VFX", "Camera", "Motion"])
        sweep = ["Flame", *sweep]
    pkg = {"title": (f"install {eid} {b['revision']}" if b else f"remove {eid}"), "stamp": (b["manifest"]["inputs"][:10] if b else "remove"), "placeId": place, "failAfter": fail_after, "sweep": sweep, "removing": None if b else eid,
           "modules": tree(files), "receipt": {"Effect_" + eid.replace("-", "_"): b["revision"] if b else ""}}
    parts = scripts(pkg)
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.luau"):
        f.unlink()
    paths = [write_text(out / f"{i + 1:02d}.luau", s) for i, s in enumerate(parts)]
    return {"scripts": [str(p) for p in paths], "sweep": sweep}


INSTALL_STEPS = ["Ask Studio which places are open (list_roblox_studios) and pick the one the person named. Stop and ask if it is unclear.",
                 "Confirm it is in Edit mode, not a playtest (get_studio_state).",
                 "Run each numbered file, in order, with execute_luau in the Edit data model. The last one answers with JSON.",
                 "status ok: installed as one undo step. conflict: nothing changed; show the person the list. failed: everything was put back.",
                 "Do not save or publish the place. That is the person's choice."]


def _config(project: Project, builds: list[dict], quality: str) -> dict:
    return {"effect": builds[0]["effect"].id, "quality": quality, "seed": builds[0]["effect"].data["seed"],
            "effects": {b["effect"].id: {**b["effect"].data.get("preview", {}), "revision": b["revision"]} for b in builds}}


def harness(project: Project, builds: list[dict], out: Path, quality="high") -> dict:
    delivery.export(project, builds, out, dev=True)
    src = resource("studio", "harness")
    home = out / "Harness"
    write_text(home / "Stage.luau", (src / "Stage.luau").read_text())
    write_text(home / "Config.luau", "--!nocheck\n" + luau.module(_config(project, builds, quality), "Test settings for this place.").removeprefix("--!strict\n"))
    write_text(out / "Client.client.luau", (src / "Client.client.luau").read_text())
    write_text(out / "Server.server.luau", (src / "Server.server.luau").read_text())
    p = read_json(out / "default.project.json")
    p["name"] = "FlameHarness"
    t = p["tree"]
    t["ReplicatedStorage"]["FlameHarnessFiles"] = {"$path": "Harness"}
    t["ServerScriptService"] = {"FlameHarnessServer": {"$path": "Server.server.luau"}}
    t["StarterPlayer"] = {"StarterPlayerScripts": {"FlameHarnessClient": {"$path": "Client.client.luau"}}}
    t["Workspace"] = {"$properties": {"FilteringEnabled": True}, "Spawn": {"$className": "SpawnLocation", "$properties": {"Anchored": True, "Size": [6, 1, 6], "Position": [-20, 0, 24], "Transparency": 0.6}}}
    write_json(out / "default.project.json", p)
    for f in out.glob("*.rbxl"):
        f.unlink()
    return delivery.rojo_build(out / "default.project.json", out / "harness.rbxl")


def capture_steps(b: dict, quality: str, view: str, mode: str, times: list[float]) -> list[dict]:
    call = lambda s: f'return game:GetService("HttpService"):JSONEncode(game:GetService("ReplicatedStorage").FlameHarness:Invoke({s}))'
    rows = [{"tool": "start_stop_play", "why": "start a playtest"}, {"tool": "get_console_output", "why": "wait for a line starting FLAME READY"},
            {"tool": "execute_luau", "datamodel": "Client", "code": call(f'"quality", {luau.string(quality)}')}, {"tool": "execute_luau", "datamodel": "Client", "code": call(f'"view", {luau.string(view)}')}]
    for t in times:
        rows += [{"tool": "execute_luau", "datamodel": "Client", "code": call(f'"until", {t:g}, {luau.string(mode)}'), "why": "save the JSON answer beside the picture; its sceneTime is the real capture time", "saveAs": f"{t:06.3f}.json"},
                 {"tool": "screen_capture", "saveAs": f"{t:06.3f}.png"}]
    return rows + [{"tool": "user_keyboard_input", "keys": "F", "why": "prove the key binding plays it too"}, {"tool": "execute_luau", "datamodel": "Client", "code": call('"cancel"'), "why": "status must be cancelled and stats must show 0 casts, 0 resources, 0 instances"},
                   {"tool": "get_console_output", "why": "keep the log; any red line is a failure"}, {"tool": "start_stop_play", "why": "end the playtest you started"}]


def plan(project: Project, eid: str, mode="gameplay", quality="high", times: list[float] | None = None, view="player", b: dict | None = None) -> Result:
    from .assets import Builder
    from .preview import default_times
    b = b or build.run(project, eid, TIERS, Builder(project, quiet=True))
    if quality not in TIERS:
        raise FlameError(f"'{quality}' is not a quality tier.", "unknown-tier")
    out = project.root / "build" / "studio" / eid
    made = harness(project, [b], out, quality)
    times = times or b["effect"].data.get("preview", {}).get("times") or default_times(b["plans"][quality])
    steps = capture_steps(b, quality, view, mode, times)
    write_json(out / "steps.json", {"schemaVersion": 1, "effect": eid, "revision": b["revision"], "quality": quality, "mode": mode, "view": view, "times": times, "steps": steps})
    r = Result("preview", "needs_studio", eid, data={"backend": "studio", "revision": b["revision"], "harness": made, "times": times, "steps": steps}, outputs=[str(out / "harness.rbxl")] * (made["state"] == "built") + [str(out / "steps.json")])
    if made["state"] != "built":
        r.diagnostics.append(Diagnostic("warning", "no-place-file", f"harness.rbxl was not made: {made['reason']}", fix="Install Rojo, or run rojo serve on the folder's default.project.json."))
    r.text = [f"Nothing has run in Roblox yet. Open {out / 'harness.rbxl'} in Studio and press Play.",
              "Keys: F play, G directed camera, C cancel, V view, T quality, N show to everyone.", f"Agent steps: {out / 'steps.json'}"]
    r.next_action = f"flame capture {eid} --import <folder with the pictures and JSON answers>"
    return r


def ingest(project: Project, eid: str, folder: Path) -> dict:
    """Accept Studio pictures as evidence, each with the scene time the harness reported for it."""
    from PIL import Image
    rows, bad = [], []
    for png in sorted(folder.glob("*.png")):
        j = png.with_suffix(".json")
        if not j.exists():
            bad.append(Diagnostic("warning", "no-scene-time", f"{png.name} has no {j.name}, so its scene time is unknown. It was left out.", str(png)))
            continue
        s = read_json(j)
        missing = [k for k in ("effect", "revision", "sceneTime", "quality", "view") if s.get(k) is None]
        if missing or s["effect"] != eid:
            bad.append(Diagnostic("warning", "wrong-capture", f"{j.name} is " + (f"missing {', '.join(missing)}" if missing else f"for '{s['effect']}'") + ". It was left out.", str(j)))
            continue
        with Image.open(png) as im:
            size = list(im.size)
        want = float(png.stem) if png.stem.replace(".", "", 1).isdigit() else None
        rows.append({"requestedTime": want, "sceneTime": s["sceneTime"], "quality": s["quality"], "view": s["view"], "viewport": size, "backend": "roblox-studio", "revision": s["revision"], "file": png.name, "hash": file_digest(png)[:16],
                     "approximateParticles": bool(s.get("approximateParticles")), "status": s.get("status"), "stats": s.get("stats")})
    return {"shots": rows, "problems": bad}
