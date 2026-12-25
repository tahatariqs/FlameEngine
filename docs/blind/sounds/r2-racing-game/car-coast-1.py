"""The engine at 950 rpm with the foot off."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

# 20 whole engine cycles, see car-pull-1.
RPM, SECONDS = 950, 20 * 120 / 950
s = Sound("car-coast-1", SECONDS, space="tight", loop=True, phones=1.0)
carkit.engine(s, 0, SECONDS, RPM, 0.12, live=False, turbo=0.85)
s.save()
