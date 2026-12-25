"""What a long drift earns: a zip up and a shove."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("drift-boost", 1.2, space="outdoor")
carkit.boost(s, 0.06)
s.save()
