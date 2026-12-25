"""The crystal dragon roars. Run `flame audio make dragon-roar` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("dragon-roar", 4.6, space="outdoor", loudness=-12.5, title="The crystal dragon roars",
          about="A breath in, then two huge roars with ringing crystal scales, then water and crystals raining on the dock.")
f.dragon_roar(s, 0.45)
f.dragon_shake(s, 0.45 + 2.8)
s.save()
