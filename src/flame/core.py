"""Shared plumbing: diagnostics, safe paths, hashing and atomic writes."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
# A worker or integration that did not run is never reported as a pass.
NOT_SUCCESS = {"needs_studio", "needs_approval", "unsupported", "failed", "conflict"}


@dataclass
class Diagnostic:
    severity: str  # error | warning | info
    code: str
    message: str
    path: str = ""
    fix: str = ""

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v}

    def __str__(self) -> str:
        where = f" at {self.path}" if self.path else ""
        fix = f"\n      fix: {self.fix}" if self.fix else ""
        return f"{self.severity}: [{self.code}]{where}: {self.message}{fix}"


class FlameError(Exception):
    """A failure the caller can act on. Carries every diagnostic, not just the first."""

    def __init__(self, message: str, code: str = "error", path: str = "", fix: str = "",
                 diagnostics: Iterable[Diagnostic] | None = None, status: str = "failed"):
        super().__init__(message)
        self.status = status
        self.diagnostics = list(diagnostics) if diagnostics else [Diagnostic("error", code, message, path, fix)]


@dataclass
class Result:
    action: str
    status: str = "ok"
    effect: str | None = None
    data: dict = field(default_factory=dict)
    outputs: list[str] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    next_action: str = ""
    elapsed: float = 0.0
    text: list[str] = field(default_factory=list)  # human-readable body

    @property
    def ok(self) -> bool:
        return self.status not in NOT_SUCCESS

    def envelope(self) -> dict:
        d = {"schemaVersion": 1, "action": self.action, "status": self.status, "effectId": self.effect,
             "elapsedSeconds": round(self.elapsed, 3), "outputs": self.outputs,
             "diagnostics": [x.as_dict() for x in self.diagnostics], **self.data}
        if self.next_action:
            d["nextAction"] = self.next_action
        return d


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(*parts: Any) -> str:
    h = hashlib.sha256()
    for p in parts:
        b = p if isinstance(p, bytes) else canonical(p)
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def tree_digest(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): file_digest(p) for p in sorted(root.rglob("*")) if p.is_file()}


def _no_dupes(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise FlameError(f"The key '{k}' appears twice in one object. Only one would take effect.",
                             "duplicate-key", k, "Delete or rename one of them.")
        out[k] = v
    return out


def _reject_constant(name: str):
    raise FlameError(f"{name} is not a finite number.", "non-finite", fix="Use an ordinary decimal number.")


def read_json(path: Path, limit: int = 8 << 20) -> Any:
    try:
        size = path.stat().st_size
    except FileNotFoundError:
        raise FlameError(f"File not found: {path}", "missing-file", str(path)) from None
    if size > limit:
        raise FlameError(f"{path.name} is {size} bytes; the limit is {limit}.", "file-too-large", str(path))
    try:
        return json.loads(path.read_text("utf-8"), object_pairs_hook=_no_dupes, parse_constant=_reject_constant)
    except json.JSONDecodeError as e:
        raise FlameError(f"{path.name} is not valid JSON: {e.msg}.", "invalid-json",
                         f"{path.name}:{e.lineno}:{e.colno}") from None
    except UnicodeDecodeError:
        raise FlameError(f"{path.name} is not UTF-8 text.", "invalid-json", str(path)) from None


def write_bytes(path: Path, data: bytes) -> Path:
    """Write via a sibling temp file so a crash or a full disk never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".flame-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path


def write_text(path: Path, text: str) -> Path:
    return write_bytes(path, text.encode("utf-8"))


def pretty(obj: Any, pad: str = "", width: int = 118) -> str:
    """JSON that people can scan: anything short stays on one line, so a curve reads as a row and not a column."""
    flat = json.dumps(obj, ensure_ascii=False, allow_nan=False)
    if not isinstance(obj, (dict, list)) or not obj or (len(flat) + len(pad) <= width and not (isinstance(obj, dict) and len(pad) < 2)):
        return flat
    inner = pad + "  "
    rows = [f"{json.dumps(k, ensure_ascii=False)}: {pretty(v, inner, width)}" for k, v in obj.items()] if isinstance(obj, dict) else [pretty(v, inner, width) for v in obj]
    a, b = "{}" if isinstance(obj, dict) else "[]"
    return a + "\n" + ",\n".join(inner + r for r in rows) + "\n" + pad + b


def write_json(path: Path, obj: Any) -> Path:
    return write_text(path, pretty(obj) + "\n")


def inside(root: Path, rel: str, field_path: str = "") -> Path:
    """Resolve a project-relative path and refuse anything that leaves the project."""
    if not isinstance(rel, str) or not rel or "\0" in rel:
        raise FlameError("A file path must be a non-empty string.", "invalid-path", field_path)
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", rel) or rel.startswith(("/", "\\")):
        raise FlameError(f"'{rel}' is absolute or remote. Projects only read files they contain.",
                         "unsafe-path", field_path, "Copy the file into the project and use a relative path.")
    p = (root / rel.replace("\\", "/")).resolve()
    if not p.is_relative_to(root.resolve()):
        raise FlameError(f"'{rel}' points outside the project folder.", "unsafe-path", field_path,
                         "Copy the file into the project and use a relative path.")
    return p


@contextmanager
def lock(path: Path, wait: float = 60, stale: float = 300):
    """One writer at a time, on any system. A lock left by a crash expires."""
    path.parent.mkdir(parents=True, exist_ok=True)
    end = time.monotonic() + wait
    while True:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - path.stat().st_mtime > stale:
                    path.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > end:
                raise FlameError("Another Flame command is writing the same files.", "busy", str(path), "Wait for it to finish, then try again.") from None
            time.sleep(0.05)
    try:
        yield
    finally:
        path.unlink(missing_ok=True)


def replace_tree(staged: Path, target: Path) -> None:
    """Swap a fully staged folder into place. The old folder survives until the swap succeeds."""
    target.parent.mkdir(parents=True, exist_ok=True)
    old = target.with_name(f".{target.name}.flame-old")
    if old.exists():
        shutil.rmtree(old)
    if target.exists():
        os.replace(target, old)
    try:
        os.replace(staged, target)
    except BaseException:
        if old.exists():
            os.replace(old, target)
        raise
    shutil.rmtree(old, ignore_errors=True)


def find_root(start: Path) -> Path:
    """The Flame project `start` is in: the nearest folder above it with a flame.json."""
    start = Path(start).resolve()
    for p in (start, *start.parents):
        if (p / "flame.json").is_file():
            if read_json(p / "flame.json").get("flameProject", 1) > 1:
                raise FlameError("This project was made by a newer Flame.", "future-schema", "flame.json", "Update Flame.")
            return p
    below = next((p.parent.name for p in sorted(start.glob("*/flame.json"))), None)  # the game's own folder, with Flame's inside it
    raise FlameError(f"No Flame project at {start} or above it.", "no-project", fix=f"There is one in {below}/. Add: --project {below}" if below else "Run: flame init --project ./demo")


def make_root(root: Path, folders: Iterable[str]) -> bool:
    """Makes `root` a Flame project. False if it already was one; then only missing folders are added."""
    new = not (root / "flame.json").exists()
    if new:
        root.mkdir(parents=True, exist_ok=True)
        write_json(root / "flame.json", {"flameProject": 1, "name": root.resolve().name, "target": "roblox"})
        if not (root / ".gitignore").exists():
            write_text(root / ".gitignore", ".flame/cache/\n.flame/tmp/\n.flame/jobs/\nbuild/\ndist/\n")
    for d in folders:
        (root / d).mkdir(exist_ok=True)
    return new


_TOOL = "|".join((r"flame\s+(?:engine|fx|motion|audio)\b", r"(?<=\buse )flame(?=\s+(?:to|for|and|on|please|pls|2|make)\b|\s*[,.!?]|\s*$)", r"(?<=\busing )flame(?=\s+(?:to|for|and|on|please|pls|make|create)\b|\s*[,.!?]|\s*$)",
                   r"(?<=\bwith )flame(?=\s+(?:to|make|create)\b)", r"(?<=\bin )flame(?=\s+(?:to|make|create|please|pls)\b|\s*[,.!?]|\s*$)", r"^\s*(?:hey|yo|ok|okay|hi)?[\s,]*flame(?=[\s,]+(?:make|create|can|could|please|pls|give|show|i|build)\b)"))


def spoken(text: str) -> str:
    """Somebody's sentence without the name of this tool: in "use flame to make me a water ball" nobody asked for fire. The length stays, so that places in the sentence still fit."""
    return re.sub(_TOOL, lambda m: " " * len(m.group(0)), text, flags=re.I)
