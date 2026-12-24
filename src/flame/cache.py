"""Content-addressed results. An entry is only trusted if every file still matches its recorded hash."""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from pathlib import Path

from .core import file_digest, write_json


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
