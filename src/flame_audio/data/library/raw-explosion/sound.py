"""Raw explosion: A recorded blast in front, the land answering, stones coming down."""
from flame_audio import Sound

s = Sound("raw-explosion", 5.0, space="outdoor")
hit = s.event("hit", 0.3)
s.layer("breath", "suck", "hit-0.28", 0.24, -10, size=6, why="the air goes first")
s.explosion(hit, size=6, lead=True)
s.debris(hit + 0.7, 2.4, size=4, gain=-8, lead=True)
s.climax(hit)
s.save()
