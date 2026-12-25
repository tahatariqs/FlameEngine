"""The tyres let go."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("drift-start", 0.7, space="outdoor")
carkit.screech(s, 0.02, 0.5, pitch=1120, edge=0.004, end=0.25)
s.layer("grab", "strike", 0.02, 0.2, gain=-8, material="rubber", size=3, hard=0.9)
s.save()
