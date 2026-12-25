"""Finger snap: One dry snap, a breath of nothing, and the world answers."""
from flame_audio import Sound

s = Sound("finger-snap", 3.6, space="canyon")
s.snap(0.5, power=1.6)
s.hush(0.62, 0.3)
s.burst(0.95, mood="arcane", size=6)
s.sparkle(1.1, 2.0, gain=-8)
s.climax(0.95)
s.save()
