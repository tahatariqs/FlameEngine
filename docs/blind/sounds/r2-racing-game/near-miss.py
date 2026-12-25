"""Someone just missed you."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("near-miss", 1.1, space="outdoor")
carkit.swish(s, 0.4)
s.save()
