"""Arc blast: The energy blast with real current jumping in it."""
from flame_audio import Sound

s = Sound("arc-blast", 2.4, space="outdoor")
hit = s.event("hit", 0.6)
s.energy_blast(hit, mood="tech", size=6, lead=True)
s.climax(hit)
s.save()
