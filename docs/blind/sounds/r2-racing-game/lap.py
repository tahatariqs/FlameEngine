"""A lap done."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("lap", 1.0, space="plate")
carkit.lap(s, 0.01)
s.save()
