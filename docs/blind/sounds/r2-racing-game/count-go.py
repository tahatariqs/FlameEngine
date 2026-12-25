"""GO!"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("count-go", 1.3, space="plate")
carkit.go(s, 0.06)
s.save()
