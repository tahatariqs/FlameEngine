"""Into the wall: body, folding metal, glass, pieces."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("crash-big", 2.4, space="outdoor")
carkit.crash(s, 0.03, 2.0)
s.save()
