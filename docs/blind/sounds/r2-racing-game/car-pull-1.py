"""The engine held at 950 rpm, foot down."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

# 20 whole engine cycles. Flame folds 15 % of a loop over its start, and what is left is whole cycles too, so the seam stays in step.
RPM, SECONDS = 950, 20 * 120 / 950
s = Sound("car-pull-1", SECONDS, space="tight", loop=True, phones=1.0)
carkit.engine(s, 0, SECONDS, RPM, 1.0, live=False, turbo=0.85, scream=-5)
s.save()
