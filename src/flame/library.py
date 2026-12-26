"""The reference library: finished pieces of VFX, each with its script, a short clip, a strip of its moments, how it works and why it looks good."""
from __future__ import annotations

import json
import re
from pathlib import Path


def home() -> Path:
    from . import resource
    return resource("examples") / "library"


def pieces() -> dict[str, dict]:
    """Every piece by name: what about.json says, and where it lies."""
    at = home()
    return {f.parent.name: {**json.loads(f.read_text("utf-8")), "at": f.parent} for f in sorted(at.glob("*/about.json"))} if at.is_dir() else {}


def near(ask: str, count: int = 4) -> list[tuple[str, str]]:
    """The pieces whose words are closest to somebody's sentence."""
    from . import craft
    q = craft.heard(ask)
    said = set(re.findall(r"[a-z]{3,}", ask.lower())) | {e["name"] for e in q["elements"]} | {t["block"] for t in q["things"]}
    rows = []
    for n, p in pieces().items():
        words = set(p.get("words", []))
        score = len(words & said)
        if score:
            rows.append((-score, n, p["title"]))
    return [(n, t) for _, n, t in sorted(rows)[:count]]


def script(name: str) -> Path:
    """The scene of a piece. The great moves of the showcase keep theirs where it was."""
    p = pieces()[name]
    from . import resource
    return resource("examples") / "showcase" / "effects" / p["scene"] / "scene.py" if p.get("scene") else p["at"] / "scene.py"


def art(name: str) -> list[Path]:
    """Paintings and meshes of its own that the script asks for."""
    from . import resource
    f = script(name)
    return [x for w in dict.fromkeys(re.findall(r'art/([\w.-]+)"', f.read_text("utf-8"))) if (x := resource("examples") / "showcase" / "art" / w).exists()]
