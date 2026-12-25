"""Nitro on: valve, a gulp of air, the blast, and the jet that keeps pushing."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("nitro", 2.4, space="outdoor")
go = s.event("go", 0.26)
carkit.nitro(s, go, 1.9)
s.save()
