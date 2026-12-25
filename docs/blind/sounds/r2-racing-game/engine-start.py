"""Starter motor, it catches, revs up and settles into its idle."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("engine-start", 2.6, space="outdoor")
carkit.ignition(s, 0.02, idle=0.7)
s.save()
