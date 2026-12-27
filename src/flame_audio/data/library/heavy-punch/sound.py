"""Heavy punch: One blow that ends a fight: the arm, a blink of nothing, skin, ribs, weight."""
from flame_audio import Sound

s = Sound("heavy-punch", 1.5, space="outdoor")
hit = s.event("hit", 0.25)
s.punch(hit, power=2.4, size=1.3)
s.hush(hit - 0.035, 0.035, depth=-14)
s.climax(hit)
s.save()
