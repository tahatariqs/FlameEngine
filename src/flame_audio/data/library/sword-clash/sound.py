"""Sword clash: Two blades meet, grate along each other, and part."""
from flame_audio import Sound

s = Sound("sword-clash", 1.8, space="outdoor")
hit = s.event("hit", 0.3)
s.whoosh(hit - 0.04, size=1.2, speed=2.6, gain=-10, pan=-0.3)
s.clash(hit, power=1.3, slide=0.4)
s.climax(hit)
s.save()
