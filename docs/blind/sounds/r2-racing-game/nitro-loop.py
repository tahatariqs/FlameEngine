"""The jet while nitro is held."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("nitro-loop", 3.0, space="outdoor", loop=True)
carkit.jet(s, 0, 3.0, steady=True, edge=0.005, end=0.005)
s.save()
