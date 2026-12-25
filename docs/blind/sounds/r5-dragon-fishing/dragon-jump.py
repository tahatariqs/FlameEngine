"""The crystal dragon jumps out. Run `flame audio make dragon-jump` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("dragon-jump", 5.0, space="outdoor", loudness=-12, title="The crystal dragon jumps out",
          about="The lake bursts, tons of water and crystal, a body as big as a house.")
f.dragon_jump(s, 0.05)
s.save()
