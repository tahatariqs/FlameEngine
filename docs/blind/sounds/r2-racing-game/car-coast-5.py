"""The engine at 8200 rpm with the foot off."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

# 180 whole engine cycles, see car-pull-5.
RPM, SECONDS = 8200, 180 * 120 / 8200
s = Sound("car-coast-5", SECONDS, space="tight", loop=True, phones=1.0)
carkit.engine(s, 0, SECONDS, RPM, 0.12, live=False, turbo=0.85)
s.save()
