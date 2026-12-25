"""The engine held at 1650 rpm, foot down."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

# 40 whole engine cycles. Flame folds 15 % of a loop over its start, and what is left is whole cycles too, so the seam stays in step.
RPM, SECONDS = 1650, 40 * 120 / 1650
s = Sound("car-pull-2", SECONDS, space="tight", loop=True, phones=1.0)
carkit.engine(s, 0, SECONDS, RPM, 1.0, live=False, turbo=0.85, scream=-2)
s.save()
