"""Sword swing: A heavy blade through air: low shove, torn middle and thin edge rise and fall as one, and the steel sings after it."""
from flame_audio import Sound

s = Sound("sword-swing", 1.2, space="outdoor")
hit = s.event("hit", 0.22)
s.slash(hit, size=2.2)
s.climax(hit)
s.save()
