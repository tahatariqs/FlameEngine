"""Asset uploads: a plan first, then exactly the approved plan and nothing else. Off unless the person approves it."""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from .core import Diagnostic, FlameError, digest, file_digest, read_json, write_json

OWNER = re.compile(r"^(user|group):(\d{1,20})$")
LIVE = "https://apis.roblox.com/assets/v1"
KEY = "FLAME_ROBLOX_API_KEY"
MAX_BYTES = 20 << 20
DONE = {"usable"}
# uploading: sent, no answer yet. operation: Roblox is working on it. unknown: the answer was lost.
RESUME = {"operation", "moderation"}


def owner_file(project, owner: str) -> Path:
    if not owner or not OWNER.match(owner):
        raise FlameError(f"'{owner or ''}' is not an owner.", "owner", "--owner", "Use user:<your Roblox user ID> or group:<group ID>.")
    return project.root / "owners" / (owner.replace(":", "-") + ".json")


def load(project, owner: str) -> dict:
    f = owner_file(project, owner)
    return read_json(f) if f.exists() else {"schemaVersion": 1, "owner": owner, "assets": {}}


def plan(project, b: dict, owner: str) -> dict:
    """What would be sent, what is already there, and the exact digest that an approval refers to."""
    have = load(project, owner)["assets"]
    rows = {}
    for r in b["manifest"]["assets"]:
        if r["kind"] not in ("texture", "flipbook") or r["status"] != "ready":
            continue
        f = Path(r["file"])
        h = file_digest(f)
        row = rows.setdefault(h, {"hash": h, "asset": r["asset"], "tiers": [], "type": "Image", "format": "PNG", "pixels": r["resolution"], "bytes": f.stat().st_size, "file": str(f), "state": have.get(h, {}).get("state", "new"), "image": have.get(h, {}).get("image")})
        row["tiers"].append(r["tier"])
    rows = sorted(rows.values(), key=lambda x: (x["asset"], -x["pixels"]))
    send = [r for r in rows if r["state"] in ("new", "failed")]
    big = [r["asset"] for r in rows if r["bytes"] > MAX_BYTES]
    meshes = sorted({r["asset"] for r in b["manifest"]["assets"] if r["kind"] in ("mesh", "fracture") and r["status"] == "ready"})
    kind, oid = OWNER.match(owner).groups()
    return {"effect": b["effect"].id, "revision": b["revision"], "owner": {"type": kind, "id": oid}, "rows": rows, "send": [r["hash"] for r in send], "tooBig": big,
            "approval": digest("upload", owner, sorted(r["hash"] for r in send))[:12] if send else None, "bytes": sum(r["bytes"] for r in send),
            "meshes": meshes, "fees": "Roblox lists no fee for image uploads by this route; check your account before approving.", "publishes": False,
            "afterwards": [f"owners/{kind}-{oid}.json records the new IDs", f"flame build {b['effect'].id} --owner {owner} puts them into the package"]}


class Client:
    """The Open Cloud assets API. The key is read from the environment, sent only to Roblox and never printed or saved."""

    def __init__(self, key: str | None = None, base: str | None = None, sleep=time.sleep):
        self.base = (base or os.environ.get("FLAME_OPEN_CLOUD_URL") or LIVE).rstrip("/")
        host = urllib.parse.urlparse(self.base).hostname
        if self.base != LIVE and host not in ("127.0.0.1", "localhost"):
            raise FlameError("Uploads only go to Roblox itself or a local test server.", "unsafe-host", "FLAME_OPEN_CLOUD_URL")
        self.key, self.sleep = key or os.environ.get(KEY), sleep
        if not self.key:
            raise FlameError("There is no Open Cloud key here.", "missing-key", fix=f"Set {KEY} in your own terminal, or let your agent upload through Studio and save each ID with: flame assets map", status="needs_approval")

    def call(self, method: str, path: str, body: bytes | None = None, ctype: str | None = None, tries=5) -> dict:
        for i in range(tries):
            req = urllib.request.Request(self.base + path, data=body, method=method, headers={"x-api-key": self.key, **({"Content-Type": ctype} if ctype else {})})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as e:
                text = e.read(2000).decode("utf-8", "replace").replace(self.key, "[key]")
                if e.code == 429 or (e.code >= 500 and method == "GET"):
                    if i + 1 < tries:
                        self.sleep(min(30, float(e.headers.get("Retry-After") or 2 ** i)))
                        continue
                    raise FlameError("Roblox is busy. Nothing was lost; run the same command later.", "throttled") from None
                if e.code in (401, 403):
                    raise FlameError(f"Roblox refused the upload ({e.code}).", "denied", fix="Check that the key allows assets write for this owner, and that you may create assets for the group. " + _message(text)) from None
                if e.code >= 500:
                    raise Lost(f"Roblox answered {e.code} after receiving the file.")
                raise FlameError(f"Roblox rejected the file ({e.code}). {_message(text)}", "rejected") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                if method == "GET" and i + 1 < tries:
                    self.sleep(2 ** i)
                    continue
                raise Lost(f"The connection failed: {str(getattr(e, 'reason', e)).replace(self.key, '[key]')}") from None
        raise FlameError("Gave up after several tries.", "throttled")

    def send(self, file: Path, name: str, owner: str) -> str:
        kind, oid = OWNER.match(owner).groups()
        meta = {"assetType": "Image", "displayName": name[:50], "description": "Made with Flame", "creationContext": {"creator": {"userId" if kind == "user" else "groupId": oid}}}
        edge = uuid.uuid4().hex
        body = (f'--{edge}\r\nContent-Disposition: form-data; name="request"\r\nContent-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'
                f'--{edge}\r\nContent-Disposition: form-data; name="fileContent"; filename="image.png"\r\nContent-Type: image/png\r\n\r\n').encode() + file.read_bytes() + f"\r\n--{edge}--\r\n".encode()
        r = self.call("POST", "/assets", body, f"multipart/form-data; boundary={edge}")
        op = r.get("operationId") or str(r.get("path", "")).rpartition("/")[2]
        if not re.fullmatch(r"[\w-]{1,100}", op):
            raise Lost("Roblox accepted the file but gave no operation to follow.")
        return op


class Lost(Exception):
    """The request may or may not have worked, so it must not simply be sent again."""


def _message(text: str) -> str:
    try:
        return str(json.loads(text).get("message", ""))[:200]
    except (json.JSONDecodeError, AttributeError):
        return ""


def run(project, p: dict, owner: str, approval: str, client: Client | None = None, wait: float = 60) -> dict:
    """Sends only what the approved plan listed. Safe to run again: finished work is kept and waiting work is resumed."""
    if p["send"] and approval != p["approval"]:
        raise FlameError("That approval is for a different set of files. Nothing was sent.", "approval", "--approve", f"Look at the plan again, then approve {p['approval']}.", status="needs_approval")
    if p["tooBig"]:
        raise FlameError(f"{', '.join(p['tooBig'])} is over 20 MB.", "file-too-large")
    client = client or Client()
    doc = load(project, owner)
    path, have, problems, sent = owner_file(project, owner), doc["assets"], [], 0

    def save(h, **kw):
        have[h] = {**have.get(h, {}), **kw, "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        write_json(path, doc)
    for r in p["rows"]:
        h = r["hash"]
        if r["state"] in ("unknown", "uploading"):
            problems.append(Diagnostic("warning", "unknown-upload", f"An earlier upload of '{r['asset']}' lost its answer, so it may already exist.", fix=f"Look in your Roblox creations. If it is there: flame assets map {p['effect']} {r['asset']} <image ID> --owner {owner}. If not, delete its entry in {path.name} and upload again."))
            continue
        if h not in p["send"]:
            continue
        save(h, state="uploading", asset=r["asset"], type="Image")  # written first, so a crash cannot cause a double upload
        try:
            op = client.send(Path(r["file"]), f"{p['effect']} {r['asset']}", owner)
            save(h, state="operation", operation=op)
            sent += 1
        except Lost as e:
            save(h, state="unknown", reason=str(e))
            problems.append(Diagnostic("error", "unknown-upload", f"'{r['asset']}': {e} It may or may not exist.", fix="Check your Roblox creations before sending it again."))
        except FlameError as e:
            save(h, state="failed", reason=str(e))
            problems += e.diagnostics
            if e.diagnostics[0].code in ("denied", "throttled"):
                break  # the rest would fail the same way
    end, delay = time.monotonic() + wait, 1.0
    todo = [r["hash"] for r in p["rows"] if have.get(r["hash"], {}).get("state") in RESUME]
    while todo:
        for h in list(todo):
            row = have[h]
            try:
                if row["state"] == "operation":
                    o = client.call("GET", f"/operations/{row['operation']}")
                    if not o.get("done"):
                        continue
                    if o.get("error"):
                        save(h, state="failed", reason=str(o["error"].get("message", "refused"))[:200])
                        problems.append(Diagnostic("error", "upload-failed", f"'{row['asset']}': {have[h]['reason']}"))
                        todo.remove(h)
                        continue
                    a = o.get("response", {})
                else:
                    a = client.call("GET", f"/assets/{row['assetId']}")
            except (Lost, FlameError) as e:
                problems += e.diagnostics if isinstance(e, FlameError) else [Diagnostic("warning", "offline", str(e), fix="Run the same command again to resume.")]
                todo.clear()
                break
            mod = str(a.get("moderationResult", {}).get("moderationState", "")).upper().removeprefix("MODERATION_STATE_")
            aid = str(a.get("assetId") or row.get("assetId") or "")
            if mod == "REJECTED":
                save(h, state="rejected", assetId=aid)
                problems.append(Diagnostic("error", "moderation", f"Roblox moderation refused '{row['asset']}'. The package keeps its stand-in."))
                todo.remove(h)
            elif aid.isdigit() and mod == "APPROVED":
                save(h, state="usable", assetId=aid, image=f"rbxassetid://{aid}", loadChecked=False)
                todo.remove(h)
            elif aid.isdigit():
                save(h, state="moderation", assetId=aid)
        if not todo or time.monotonic() >= end:
            break
        client.sleep(delay)
        delay = min(10, delay * 1.6)
    states = {r["asset"]: have.get(r["hash"], {}).get("state", "new") for r in p["rows"]}
    return {"sent": sent, "states": states, "waiting": len(todo), "problems": problems, "file": str(path), "ready": all(s in DONE for s in states.values())}


def record(project, p: dict, owner: str, asset: str, image: str) -> dict:
    """Save an ID that was made some other way, such as a Studio upload."""
    m = re.fullmatch(r"(?:rbxassetid://)?(\d{4,20})", image)
    if not m:
        raise FlameError(f"'{image}' is not an image ID.", "asset-id", fix="Use the number of the Image, not the Decal that wraps it.")
    rows = [r for r in p["rows"] if r["asset"] == asset]
    if not rows:
        raise FlameError(f"There is no image called '{asset}'.", "unknown-asset", fix="Images: " + ", ".join(sorted({r["asset"] for r in p["rows"]})))
    if len(rows) > 1:
        rows = [max(rows, key=lambda r: r["pixels"])]  # lower tiers may have their own file; the largest is the main one
    doc = load(project, owner)
    doc["assets"][rows[0]["hash"]] = {"state": "usable", "asset": asset, "type": "Image", "assetId": m[1], "image": f"rbxassetid://{m[1]}", "loadChecked": False, "source": "entered by hand", "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    write_json(owner_file(project, owner), doc)
    return {"asset": asset, "tiers": rows[0]["tiers"], "image": f"rbxassetid://{m[1]}"}
