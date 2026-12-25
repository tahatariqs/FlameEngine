"""LEGENDARY CATCH. Run `flame audio make legendary-catch` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("legendary-catch", 8.0, space="outdoor", loudness=-13.5, title="LEGENDARY CATCH",
          about="The dragon turns to light and is pulled in, a breath of nothing, then drums, horns, choir, gold, cheers. The big hit is at 1.0 s.")
f.taken(s, 1.0)
f.legendary(s, 1.0)
f.cheer(s, 4.4)
s.climax(1.0)
s.save()
