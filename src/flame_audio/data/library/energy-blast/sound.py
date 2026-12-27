"""Energy blast: Power gathered in two hands, a breath, and all of it gone at once."""
from flame_audio import Sound

s = Sound("energy-blast", 2.6, space="outdoor")
hit = s.event("hit", 0.78)
s.energy_blast(hit, mood="tech", size=7, charge=0.75)
s.take("energy-blast", 9)
s.hush(hit - 0.09, 0.09)
s.climax(hit)
s.save()
