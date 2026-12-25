"""The engine held at 4900 rpm, foot down."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

# 100 whole engine cycles. Flame folds 15 % of a loop over its start, and what is left is whole cycles too, so the seam stays in step.
RPM, SECONDS = 4900, 100 * 120 / 4900
s = Sound("car-pull-4", SECONDS, space="tight", loop=True, phones=1.0)
carkit.engine(s, 0, SECONDS, RPM, 1.0, live=False, turbo=0.85, scream=0)
s.save()
