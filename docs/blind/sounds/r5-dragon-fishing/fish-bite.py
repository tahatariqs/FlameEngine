"""It bites!. Run `flame audio make fish-bite` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("fish-bite", 1.5, space="outdoor", loudness=-17, title="It bites!",
          about="The bobber is yanked under, the rod bends, two bright notes say NOW.")
f.bite(s, 0.03)
s.save()
