"""Sound files from outside: where each came from, what its owner allows, and whether it may go into a game."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from . import files
from .core import Diagnostic, FlameError, file_digest, write_json

LICENCES = {  # name: (what it means, may play in a game, may sit in a pack others get as files, needs a credit line)
    "own": ("made by the person themselves", True, True, False), "cc0": ("given to everyone", True, True, False), "cc-by": ("free with a credit line", True, True, True),
    "cc-by-sa": ("free with a credit line; what is built from it must be shared the same way", True, True, True), "cc-by-nc": ("not for anything that earns money", False, False, True),
    "royalty-free": ("bought or free library: fine inside a game, but the file itself may not be passed on", True, False, False), "roblox": ("from Roblox's own library: only inside Roblox", True, False, False),
    "permission": ("the owner said yes, for this use", True, False, True), "unknown": ("nobody knows", False, False, False)}


def bring(s, src: str, licence: str, author: str = "", source: str = "", note: str = "", name: str | None = None) -> tuple[Path, dict]:
    if licence not in LICENCES:
        raise FlameError(f"Flame does not know the licence '{licence}'.", "licence", "--licence", "Choices: " + "; ".join(f"{k} ({v[0]})" for k, v in LICENCES.items()))
    if re.match(r"https?:", src):
        raise FlameError("Flame does not download sounds.", "no-download", src, "Download it yourself, check that you may use it, then import the file.")
    p = s.path(src)
    info = files.about(p)
    if "codec" not in info:
        raise FlameError(f"{p.name} has no sound in it.", "silent-film", str(p))
    if LICENCES[licence][3] and not author:
        raise FlameError(f"The licence {licence} asks for a credit, so Flame needs a name.", "no-author", "--author", 'Add --author "Name".')
    to = s.root / "audio" / ((name or re.sub(r"[^a-z0-9]+", "-", p.stem.lower()).strip("-") or "sound") + p.suffix.lower())
    if to.exists() and file_digest(to) != file_digest(p):
        raise FlameError(f"audio/{to.name} is already there and is another file.", "exists", str(to), "Give this one a name: --name <name>")
    if to.resolve() != p.resolve():
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, to)
    d = {"file": to.name, "digest": file_digest(to), "licence": licence, "author": author, "source": source, "note": note, "seconds": info["seconds"], "rate": info["rate"], "channels": info["channels"]}
    write_json(Path(str(to) + ".licence.json"), d)
    return to, d


def of(p: Path) -> dict:
    f = Path(str(p) + ".licence.json")
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except ValueError:
        return {}


def may_ship(s, recs: list[str]) -> tuple[list[Diagnostic], str]:
    """Problems with the recordings a pack uses, and the text of CREDITS.md."""
    notes, lines = [], []
    for r in recs:
        p = s.path(r)
        d = of(p)
        k = d.get("licence", "unknown")
        meaning, game_ok, _, credit = LICENCES.get(k, LICENCES["unknown"])
        if not d:
            notes.append(Diagnostic("error", "no-licence", f"{r} has no note about where it came from.", r, f"If the person may use it: flame audio import {r} --licence own (or cc0, cc-by, royalty-free, permission)"))
        elif not game_ok:
            notes.append(Diagnostic("error", "licence", f"{r} is '{k}': {meaning}.", r, "Leave it out, or get the right to use it and import it again with that licence."))
        elif d.get("digest") and p.is_file() and file_digest(p) != d["digest"]:
            notes.append(Diagnostic("warning", "changed-file", f"{r} is not the file its licence note was written for.", r, "Import it again so the note is right."))
        if d:
            lines.append(f"- `{r}`: {k}" + (f", by {d['author']}" if d.get("author") else "") + (f", {d['source']}" if d.get("source") else "") + (" **Credit them in your game's description.**" if credit else ""))
    return notes, "# Credits\n\nEvery sound that is not in this list was made by Flame Audio, some of them with CC0 recordings that came with it under them, and is yours to use without a credit.\n" + ("\n## Recordings\n\n" + "\n".join(lines) + "\n" if lines else "")
