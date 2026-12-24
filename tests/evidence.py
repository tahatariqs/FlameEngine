"""Redraws the pictures in docs/evidence from the examples: python tests/evidence.py. Offline schematics, not Roblox."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

from edits import black_hole_note, sword_note
from PIL import Image

from flame import build, preview
from flame.assets import Builder
from flame.project import TIERS, Project

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/evidence"
SHOTS = {
    "impact-spray": [("high", "player", [0, 0.04, 0.12, 0.25, 0.45, 0.98, 1.2])],
    "smoke-pulse": [("high", "player", [0.05, 0.2, 0.4, 0.6, 0.78])],
    "black-hole": [("high", "player", [0.4, 1.2, 2, 3.5, 5, 6.1, 6.35, 6.55, 6.9, 7.6, 8]), ("high", "cinematic", [0.4, 1.2, 2, 3.5, 5, 6.1, 6.35, 6.55, 6.9, 7.6, 8]),
                   ("low", "phone", [2, 3.5, 5, 6.1, 6.35, 6.55, 6.9, 7.6])],
    "spectral-sword": [("high", "cinematic", [0.5, 1.4, 2.4, 3.3, 3.62, 3.8, 4.2, 4.8])],
    "blade-current": [("high", "player", [0.3, 0.8, 1.05, 1.15, 1.27, 1.45, 1.8, 2.6])],
}
NOTES = {"black-hole": (black_hole_note, "player", [2, 3.5, 5, 6.3]), "spectral-sword": (sword_note, "cinematic", [2.4, 3.3, 3.65, 4.0])}


def sheet(p, eid, tier, view, times, title):
    b = build.run(p, eid, TIERS, Builder(p, quiet=True))
    return preview.contact((b["effect"].data, b["plans"][tier], b["art"][tier], True), times, view, (360, 202), title)[0]


def main(only):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "p"
        shutil.copytree(ROOT / "examples/showcase", root, ignore=shutil.ignore_patterns("build", ".flame"))
        p = Project(root)
        for eid in only or SHOTS:
            for tier, view, times in SHOTS[eid]:
                sheet(p, eid, tier, view, times, f"{eid}  {tier}  {view}").save(OUT / f"{eid}-{tier}-{view}.png", optimize=True)
            if eid in NOTES:
                fn, view, times = NOTES[eid]
                a = sheet(p, eid, "high", view, times, "before the note")
                f = root / f"effects/{eid}/effect.json"
                d = json.loads(f.read_text())
                fn(d)
                f.write_text(json.dumps(d))
                b = sheet(p, eid, "high", view, times, "after the note")
                im = Image.new("RGB", (a.width, a.height + b.height))
                im.paste(a, (0, 0))
                im.paste(b, (0, a.height))
                im.save(OUT / f"{eid}-note.png", optimize=True)


if __name__ == "__main__":
    main(sys.argv[1:])
