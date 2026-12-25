"""Gear change with the turbo blowing off."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("gear-shift", 0.75, space="outdoor")
carkit.shift(s, 0.02)
s.save()
