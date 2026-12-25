"""Everyone on the dock freaks out. Run `flame audio make crowd-freakout` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("crowd-freakout", 4.0, space="outdoor", loudness=-16, title="Everyone on the dock freaks out",
          about="Woah, screams, running on wood, a dropped bucket, a kid going wow.")
f.crowd(s, 0.05)
s.save()
