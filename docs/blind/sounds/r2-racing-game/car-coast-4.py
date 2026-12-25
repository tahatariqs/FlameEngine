"""The engine at 4900 rpm with the foot off."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

# 100 whole engine cycles, see car-pull-4.
RPM, SECONDS = 4900, 100 * 120 / 4900
s = Sound("car-coast-4", SECONDS, space="tight", loop=True, phones=1.0)
carkit.engine(s, 0, SECONDS, RPM, 0.12, live=False, turbo=0.85)
s.save()
