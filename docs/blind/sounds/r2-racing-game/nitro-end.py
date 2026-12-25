"""The jet shuts: a gasp and two pops from the pipe."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("nitro-end", 1.0, space="outdoor")
s.layer("close", "hiss", 0.02, 0.6, gain=[[0, -3], [0.6, -28]], slope=-2, fade=(0.005, 0.1),
        chain=[{"fx": "bandpass", "hz": [[0, 3200], [0.6, 500, "exp"]], "q": 0.9}, {"fx": "flanger", "depth": 3, "rate": 0.8, "feedback": 0.5}])
s.layer("fall", "osc", 0.02, 0.55, gain=[[0, -12], [0.55, -34]], shape="saw", count=4, rough=0.012, pitch=[[0, 460], [0.55, 110, "exp"]],
        chain=[{"fx": "lowpass", "hz": [[0, 3500], [0.55, 500]]}])
carkit.backfire(s, 0.16, pops=(0.0, 0.17), gain=-1)
s.save()
