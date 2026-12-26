"""Explosion. Run `flame audio make explosion` after every change."""
from flame_audio import Sound

s = Sound('explosion', 5.0, about='a big explosion. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.4)
s.layer("breath", "suck", "hit-0.38", 0.28, -10, size=6, why="the air goes first")
s.hush(hit - 0.09, 0.09)
s.explosion(hit, size=7, debris="stone")
s.level("explosion/real-debris", -7)  # no single stone louder than the fire
s.level("explosion/front", -1)
s.debris(hit + 0.9, 1.9, size=5, gain=-10)
s.climax(hit)
s.save()
