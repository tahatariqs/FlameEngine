"""Raw punch: A real blow, close up: skin first, weight behind it."""
from flame_audio import Sound

s = Sound("raw-punch", 1.4, space="outdoor")
hit = s.event("hit", 0.25)
s.punch(hit, power=1.8, lead=True)
s.hush(hit - 0.035, 0.035, depth=-14)
s.climax(hit)
s.save()
