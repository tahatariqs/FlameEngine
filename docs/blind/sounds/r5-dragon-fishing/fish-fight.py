"""It fights back. Run `flame audio make fish-fight` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("fish-fight", 2.0, space="outdoor", loudness=-19, title="It fights back",
          about="It thrashes at the surface and tears line off the reel, the rod creaks.")
f.thrash(s, 0.03, 2.2, pan=0)
f.drag(s, 0.14, 0.7)
s.creak(0.1, 0.7, size=1.3, material="wood", squeak=0.5, gain=-10, name="rod-bends")
s.save()
