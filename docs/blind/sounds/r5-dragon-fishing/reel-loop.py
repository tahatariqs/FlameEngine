"""Reeling like crazy. Run `flame audio make reel-loop` after every change. The moment itself is in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("reel-loop", 4.0, space="outdoor", loudness=-23, loop=True, title="Reeling like crazy",
          about="The reel cranked as fast as the hand goes. It loops.")
f.reel(s, 0, 4.0, calm=0.8, wild=0.8)
s.save()
