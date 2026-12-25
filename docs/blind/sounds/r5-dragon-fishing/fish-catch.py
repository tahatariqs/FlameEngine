"""A normal fish. Run `flame audio make fish-catch` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("fish-catch", 1.4, space="outdoor", loudness=-20, title="A normal fish",
          about="Out of the water, flop flop on the planks, two friendly notes.")
f.fish(s, 0.03)
s.save()
