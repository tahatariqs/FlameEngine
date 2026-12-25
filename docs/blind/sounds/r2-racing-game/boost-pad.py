"""Over a boost pad."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("boost-pad", 1.2, space="outdoor")
carkit.boost(s, 0.06, mood="electric", size=1.5)
s.layer("chime", "osc", 0.06, 0.4, gain=[[0, -14], [0.4, -36]], shape="square", count=3, rough=0.004, pitch=[[0, 660], [0.08, 990, "hold"], [0.16, 1320, "hold"], [0.4, 1320, "hold"]],
        chain=[{"fx": "lowpass", "hz": 5000}])
s.save()
