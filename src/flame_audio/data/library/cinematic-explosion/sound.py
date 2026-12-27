"""Cinematic explosion: A film explosion: silence, a crack, two bodies of fire, stones coming down."""
from flame_audio import Sound

s = Sound("cinematic-explosion", 4.8, space="outdoor", loudness=-13.5, phones=0.9)
hit = s.event("hit", 0.4)
s.layer("breath", "suck", "hit-0.38", 0.28, -10, size=6, why="the air goes first")
s.hush(hit - 0.1, 0.1)
s.explosion(hit, size=8, debris="concrete")
s.debris(hit + 0.9, 1.9, size=4, gain=-11)
s.climax(hit)
s.save()
