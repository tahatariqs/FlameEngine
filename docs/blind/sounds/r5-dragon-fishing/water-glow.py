"""The water starts to glow. Run `flame audio make water-glow` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("water-glow", 4.2, space="outdoor", loudness=-17, title="The water starts to glow",
          about="Light sings under the water, something huge growls below, it swells, then silence and one gasp. The dragon jumps at 4.2 s, right where this ends.")
f.glow(s, 0, 4.2)
s.save()
