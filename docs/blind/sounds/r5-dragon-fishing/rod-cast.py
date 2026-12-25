"""You throw the rod. Run `flame audio make rod-cast` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("rod-cast", 1.6, space="outdoor", loudness=-20, title="You throw the rod",
          about="Rod swing, whip of the tip, line flying off the reel.")
f.cast(s, 0.28)
s.save()
