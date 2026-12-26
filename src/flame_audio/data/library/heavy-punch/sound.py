"""Heavy punch: One blow that ends a fight: the arm, a blink of nothing, skin, ribs, weight."""
from flame_audio import Sound

s = Sound("heavy-punch", 1.5, space="outdoor")
hit = s.event("hit", 0.25)
s.punch(hit, power=1.9, size=1.3)
s.hush(hit - 0.04, 0.04)
s.climax(hit)
s.save()
