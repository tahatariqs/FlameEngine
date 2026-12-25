"""Back on the ground after a jump."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("landing", 0.9, space="outdoor")
carkit.landing(s, 0.02)
s.save()
