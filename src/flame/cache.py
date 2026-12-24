"""Content-addressed results. An entry is only trusted if every file still matches its recorded hash."""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .core import file_digest, write_json


def alive(pid: int) -> bool:
    if pid <= 0:
        return True
    if os.name != "posix":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not h:
            return False
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


class Cache:
    def __init__(self, root: Path):
        self.root = root
        self.log: list[dict] = []  # what this process built or reused, and why

    def dir(self, key: str) -> Path:
        return self.root / key[:2] / key[:32]

    def valid(self, d: Path) -> dict | None:
        try:
            meta = json.loads((d / "entry.json").read_text("utf-8"))
            for name, h in meta["files"].items():
                if file_digest(d / name) != h:
                    return None
            return meta
        except (OSError, ValueError, KeyError):
            return None

    def get(self, key: str, stage: str, label: str, make, extra: Path | None = None) -> tuple[Path, dict]:
        """make(folder) fills a staging folder and returns metadata. It is committed only when complete."""
        d = self.dir(key)
        existed = d.exists()
        meta = self.valid(d)
        if meta is None and extra is not None and (m := self.valid(extra)) is not None:
            d, meta = extra, m
        if meta is not None:
            self.log.append({"stage": stage, "item": label, "result": "reused", "key": key[:12]})
            return d, meta["info"]
        with self._alone(key) as waited:
            if waited and (meta := self.valid(d)) is not None:  # another run was already making exactly this
                self.log.append({"stage": stage, "item": label, "result": "reused", "key": key[:12]})
                return d, meta["info"]
            return self._make(d, existed, key, stage, label, make)

    @contextmanager
    def _alone(self, key: str):
        """Only one process makes a given entry; the rest wait for it. A lock whose owner has died is taken over."""
        f = self.root / "staging" / f"{key[:32]}.lock"
        f.parent.mkdir(parents=True, exist_ok=True)
        waited = False
        while True:
            try:
                with open(f, "x", encoding="ascii") as h:
                    h.write(str(os.getpid()))
                break
            except (FileExistsError, PermissionError):
                waited = True
                try:
                    owner = int(f.read_text("ascii") or 0)
                    if not alive(owner) or (not owner and time.time() - f.stat().st_mtime > 5):
                        f.unlink(missing_ok=True)
                        continue
                except (OSError, ValueError):
                    pass
                time.sleep(0.2)
        try:
            yield waited
        finally:
            f.unlink(missing_ok=True)

    def _make(self, d: Path, existed: bool, key: str, stage: str, label: str, make) -> tuple[Path, dict]:
        stagedir = self.root / "staging" / uuid.uuid4().hex
        stagedir.mkdir(parents=True)
        t = time.time()
        try:
            info = make(stagedir) or {}
            files = {p.relative_to(stagedir).as_posix(): file_digest(p) for p in sorted(stagedir.rglob("*")) if p.is_file()}
            write_json(stagedir / "entry.json", {"stage": stage, "item": label, "key": key, "files": files, "info": info, "seconds": round(time.time() - t, 3)})
            d.parent.mkdir(parents=True, exist_ok=True)
            if self.valid(d) is None:  # otherwise another build finished the same work first; keep theirs
                if d.exists():
                    old = self.root / "staging" / uuid.uuid4().hex
                    try:
                        os.replace(d, old)
                    except FileNotFoundError:
                        pass
                    shutil.rmtree(old, ignore_errors=True)
                try:
                    os.replace(stagedir, d)
                except OSError:
                    if self.valid(d) is None:
                        raise
        finally:
            shutil.rmtree(stagedir, ignore_errors=True)
        self.log.append({"stage": stage, "item": label, "result": "rebuilt after damage" if existed else "built", "key": key[:12], "seconds": round(time.time() - t, 2)})
        return d, info

    def built(self) -> list[dict]:
        return [x for x in self.log if x["result"] != "reused"]

    def entries(self) -> list[dict]:
        out = []
        for e in self.root.glob("??/*/entry.json"):
            m = json.loads(e.read_text("utf-8"))
            out.append({"key": m["key"], "stage": m["stage"], "item": m["item"], "path": str(e.parent),
                        "bytes": sum(p.stat().st_size for p in e.parent.rglob("*") if p.is_file())})
        return sorted(out, key=lambda x: -x["bytes"])
