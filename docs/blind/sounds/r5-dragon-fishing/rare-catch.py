"""A rare fish. Run `flame audio make rare-catch` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("rare-catch", 3.0, space="outdoor", loudness=-17, title="A rare fish",
          about="A bigger splash with crystal in it, five climbing bells, a warm glow, glitter.")
f.rare(s, 0.03)
s.save()
