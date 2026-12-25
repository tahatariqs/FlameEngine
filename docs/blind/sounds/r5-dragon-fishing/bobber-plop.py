"""The bobber lands. Run `flame audio make bobber-plop` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("bobber-plop", 1.5, space="outdoor", loudness=-22, title="The bobber lands",
          about="A small round plop and its ripples.")
f.plop(s, 0.03, pan=0)
s.save()
