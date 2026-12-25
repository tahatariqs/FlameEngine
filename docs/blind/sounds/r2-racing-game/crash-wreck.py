"""Total loss: into the wall, then the tank goes."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("crash-wreck", 4.2, space="outdoor")
hit, blast = s.event("hit", 0.03), s.event("blast", 0.62)
carkit.crash(s, hit, 2.2, gain=-7)
s.hush(blast - 0.14, 0.14)
s.explosion(blast, size=5, debris="metal", fire=True)
s.climax(blast)
s.save()
