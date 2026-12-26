"""Energy blast: Power gathered in two hands, a breath, and all of it gone at once."""
from flame_audio import Sound

s = Sound("energy-blast", 2.6, space="outdoor")
hit = s.event("hit", 0.65)
s.energy_blast(hit, mood="tech", size=5, charge=0.6)
s.climax(hit)
s.save()
