"""Something touches the bait. Run `flame audio make bobber-nibble` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("bobber-nibble", 0.8, space="outdoor", loudness=-25, title="Something touches the bait",
          about="Two tiny taps on the bobber, a tease before the bite.")
f.nibble(s, 0.03, pan=0)
s.save()
