"""Across the line first."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("win", 2.8, space="hall")
carkit.win(s, 0.02)
s.save()
