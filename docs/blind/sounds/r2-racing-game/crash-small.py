"""A knock: bumper and door."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("crash-small", 0.9, space="outdoor")
carkit.crunch(s, 0.02, 0.9)
s.layer("thud", "punch", 0.02, 0.3, gain=-4, power=1.5, size=2.5)
s.save()
