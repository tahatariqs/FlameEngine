"""Tyres sliding, for as long as the drift lasts."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("drift-loop", 4.0, space="outdoor", loop=True)
n = 4.0
wander = [[0, 900], [0.5, 850, "smooth"], [1.3, 960, "smooth"], [2.0, 880, "smooth"], [2.9, 985, "smooth"], [3.5, 860, "smooth"], [n, 900, "smooth"]]
carkit.screech(s, 0, n, pitch=wander, edge=0.005, end=0.005, steady=True)
s.save()
