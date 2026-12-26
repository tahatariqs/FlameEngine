"""Builds the reference library of Flame FX (examples/library) out of finished films: a small clip, a strip of its moments and a PDF that goes through
it frame by frame. The words come from about.json, which a person or an agent writes.

    python scripts/library.py <id> --film FILM [--project FOLDER]     a piece whose scene lies in that project, copied from there with its script
    python scripts/library.py <id> --film FILM                        one of the great moves in examples/showcase, which keeps its script there
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from flame import explain, tools

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "examples" / "library"


def strip(about: dict, film: Path, to: Path) -> None:
    """Its moments on one picture, three in a row, with the second and the name under each: what an agent opens first."""
    F = about["frames"]
    w, h, gap, line = 512, 288, 8, 30
    rows = -(-len(F) // 3)
    im = Image.new("RGB", (3 * w + 4 * gap, rows * (h + line) + gap), (16, 17, 22))
    d = ImageDraw.Draw(im)
    for i, (f, q) in enumerate(zip(F, explain.grab(film, [f["t"] for f in F], (w, h)))):
        x, y = gap + i % 3 * (w + gap), gap + i // 3 * (h + line)
        im.paste(q, (x, y))
        d.text((x + 2, y + h + 3), f"{f['t']:.2f} s  {f['name']}", font=explain._font(19), fill=(232, 234, 240))
    im.save(to, quality=84)


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("id")
    a.add_argument("--film", type=Path, required=True)
    a.add_argument("--project", type=Path)
    a = a.parse_args()
    at, own = LIBRARY / a.id, a.project is not None
    project = a.project or ROOT / "examples" / "showcase"
    at.mkdir(parents=True, exist_ok=True)
    if own:
        for f in ("scene.py", "about.json"):
            shutil.copyfile(project / "effects" / a.id / f, at / f)
    about = json.loads((at / "about.json").read_text("utf-8"))
    strip(about, a.film, at / "strip.jpg")
    subprocess.run([str(tools.need("ffmpeg")), "-v", "error", "-y", "-i", str(a.film), "-vf", "scale=640:-2", "-r", "30", "-an", "-c:v", "libx264", "-crf", "27", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(at / "clip.mp4")], check=True)
    note = project / "effects" / a.id / "about.json"
    lent = not note.exists()
    if lent:
        shutil.copyfile(at / "about.json", note)
    try:
        subprocess.run([sys.executable, "-m", "flame", "explain", a.id, "--project", str(project), "--film", str(a.film.resolve()), "--out", str((at / "frames.pdf").resolve())], check=True)
    finally:
        if lent:
            note.unlink()
    print(a.id, {f.name: f"{f.stat().st_size / 1e6:.1f} MB" for f in sorted(at.iterdir())})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
