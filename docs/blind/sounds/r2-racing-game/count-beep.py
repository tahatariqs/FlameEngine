"""3, 2, 1."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("count-beep", 0.5, space="plate")
carkit.beep(s, 0.01)
s.save()
