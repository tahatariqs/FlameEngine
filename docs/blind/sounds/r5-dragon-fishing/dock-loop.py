"""The dock while you wait. Run `flame audio make dock-loop` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("dock-loop", 24.0, space="outdoor", loudness=-28, loop=True, title="The dock while you wait",
          about="Small water under a wooden dock on a quiet evening. It loops.")
f.dock(s, 0, 24.0)
s.creak(6.5, 0.9, size=1.5, material="wood", squeak=0.3, gain=-21, pan=-0.5, name="dock-creak")
s.feel("dock-creak", softer=0.5, darker=0.4)
s.save()
