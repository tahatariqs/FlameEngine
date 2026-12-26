"""Sword swing: A real blade through air: low shove, torn middle and thin edge rise and fall as one, and the steel sings after it."""
from flame_audio import Sound

s = Sound("sword-swing", 1.4, space="outdoor")
hit = s.event("hit", 0.3)
s.slash(hit, size=2)
s.climax(hit)
s.save()
