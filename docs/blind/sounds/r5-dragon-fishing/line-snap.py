"""It got away. Run `flame audio make line-snap` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("line-snap", 1.5, space="outdoor", loudness=-19, title="It got away",
          about="The line snaps, the rod wobbles, three sad little notes.")
f.line_snap(s, 0.03)
s.save()
