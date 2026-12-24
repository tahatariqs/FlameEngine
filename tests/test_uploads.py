"""Uploads, against a local stand-in for Roblox. Nothing here leaves this machine."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from flame import uploads
from flame.core import FlameError

SECRET = "test-key-that-must-never-appear"


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body=None, **headers):
        b = json.dumps(body or {}).encode()
        self.send_response(code)
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        s = self.server
        body = self.rfile.read(int(self.headers["Content-Length"]))
        s.posts.append((self.headers["x-api-key"], json.loads(re.search(rb"\r\n\r\n(\{.*?\})\r\n--", body, re.S)[1]), b"\x89PNG" in body))
        step = s.script.pop(0) if s.script else "ok"
        if step == "denied":
            return self.reply(403, {"message": f"no scope for {SECRET}"})
        if step == "busy":
            return self.reply(429, {}, Retry_After="0")
        if step == "lost":
            return self.reply(502)
        if step == "bad":
            return self.reply(400, {"message": "unsupported"})
        self.reply(200, {"path": f"operations/op{len(s.posts)}"})

    def do_GET(self):
        s = self.server
        s.gets += 1
        n = re.search(r"(\d+)$", self.path)[1]
        if s.pending > 0:
            s.pending -= 1
            return self.reply(200, {"done": False})
        state = s.moderation
        self.reply(200, {"done": True, "response": {"assetId": f"90000{n}", "moderationResult": {"moderationState": state}}} if "operations" in self.path else {"assetId": n, "moderationResult": {"moderationState": state}})


@pytest.fixture
def roblox(monkeypatch):
    s = HTTPServer(("127.0.0.1", 0), Fake)
    s.posts, s.script, s.gets, s.pending, s.moderation = [], [], 0, 0, "Approved"
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("FLAME_OPEN_CLOUD_URL", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setenv(uploads.KEY, SECRET)
    monkeypatch.setattr(uploads.time, "sleep", lambda s: None)
    yield s
    s.shutdown()


@pytest.fixture
def hit(demo):
    demo("new", "hit", "--template", "impact")
    return demo


def up(f, *more, ok=True):
    return f("assets", "upload", "hit", "--owner", "user:77", *more, "--wait", 5, ok=ok)


def test_plan_sends_nothing(hit, roblox):
    r = up(hit, ok=None)
    assert r["status"] == "needs_approval" and r["exit"] == 3 and roblox.posts == []
    p = r["plan"]
    assert p["owner"] == {"type": "user", "id": "77"} and p["publishes"] is False and all(x["type"] == "Image" and x["bytes"] for x in p["rows"])
    assert up(hit, "--approve", "wrong", ok=False)["status"] == "needs_approval" and roblox.posts == []
    assert up(hit, "--dry-run", "--approve", p["approval"], ok=None)["status"] == "needs_approval" and roblox.posts == []


def test_approved_upload_then_build(hit, roblox):
    code = up(hit, ok=None)["plan"]["approval"]
    roblox.pending = 2
    r = up(hit, "--approve", code)
    assert r["ready"] and r["sent"] == len(roblox.posts) == 2
    key, meta, png = roblox.posts[0]
    assert key == SECRET and png and meta["assetType"] == "Image" and meta["creationContext"]["creator"] == {"userId": "77"}
    hit("build", "hit", "--owner", "user:77")
    text = (hit.root / "build/hit/effect/Assets.luau").read_text()
    assert text.count("rbxassetid://90000") >= 2
    assert up(hit)["sent"] == 0 and len(roblox.posts) == 2, "a second run must not upload again"
    hit("build", "hit", "--owner", "group:5")
    assert "rbxassetid://" not in (hit.root / "build/hit/effect/Assets.luau").read_text(), "another owner's IDs must not be used"
    for p in hit.root.rglob("*"):
        assert not p.is_file() or SECRET.encode() not in p.read_bytes(), p


def test_refused_key(hit, roblox):
    roblox.script = ["denied"]
    r = up(hit, "--approve", up(hit, ok=None)["plan"]["approval"], ok=False)
    assert len(roblox.posts) == 1 and "denied" in {d["code"] for d in r["diagnostics"]} and SECRET not in json.dumps(r)


def test_busy_then_fine(hit, roblox):
    roblox.script = ["busy", "busy", "ok"]
    assert up(hit, "--approve", up(hit, ok=None)["plan"]["approval"])["ready"]


def test_partial_failure_resumes(hit, roblox):
    roblox.script = ["ok", "bad"]
    r = up(hit, "--approve", up(hit, ok=None)["plan"]["approval"], ok=False)
    assert sorted(r["states"].values()) == ["failed", "usable"]
    r = up(hit, ok=None)
    assert len(r["plan"]["send"]) == 1
    assert up(hit, "--approve", r["plan"]["approval"])["ready"] and len(roblox.posts) == 3


def test_a_lost_answer_is_not_sent_twice(hit, roblox):
    roblox.script = ["lost"]
    r = up(hit, "--approve", up(hit, ok=None)["plan"]["approval"], ok=False)
    assert "unknown" in r["states"].values()
    n = len(roblox.posts)
    r = up(hit)
    assert len(roblox.posts) == n and r["plan"]["send"] == []
    row = next(x for x in r["plan"]["rows"] if x["state"] == "unknown")
    hit("assets", "map", "hit", row["asset"], "123456789", "--owner", "user:77")
    assert {x["state"] for x in up(hit)["plan"]["rows"]} == {"usable"}


def test_moderation_is_not_success(hit, roblox):
    roblox.moderation = "Reviewing"
    r = up(hit, "--approve", up(hit, ok=None)["plan"]["approval"], "--wait", 0)
    assert not r["ready"] and set(r["states"].values()) == {"moderation"}
    hit("build", "hit", "--owner", "user:77")
    assert "rbxassetid://" not in (hit.root / "build/hit/effect/Assets.luau").read_text()
    roblox.moderation = "Rejected"
    r = up(hit, ok=False)
    assert set(r["states"].values()) == {"rejected"}


def test_owner_and_host_are_checked(hit, monkeypatch):
    for bad in ("me", "user:", "user:1/../2", "group:abc"):
        assert hit("assets", "upload", "hit", "--owner", bad, ok=False)["diagnostics"][0]["code"] == "owner"
    monkeypatch.setenv("FLAME_OPEN_CLOUD_URL", "https://example.com")
    with pytest.raises(FlameError):
        uploads.Client(key="x")
    monkeypatch.delenv("FLAME_OPEN_CLOUD_URL")
    monkeypatch.delenv(uploads.KEY, raising=False)
    with pytest.raises(FlameError) as e:
        uploads.Client()
    assert e.value.status == "needs_approval"
