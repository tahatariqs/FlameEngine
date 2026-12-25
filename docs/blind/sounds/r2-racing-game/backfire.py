"""Three bangs out of the exhaust when you lift."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("backfire", 0.8, space="outdoor")
carkit.backfire(s, 0.02)
s.save()
