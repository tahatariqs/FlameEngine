"""Air tearing past at speed."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("speed-wind", 5.0, space="outdoor", loop=True)
carkit.rush(s, 0, 5.0)
s.save()
