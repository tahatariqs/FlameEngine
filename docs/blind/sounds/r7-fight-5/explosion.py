"""Explosion. Run `flame audio make explosion` after every change."""
from flame_audio import Sound

s = Sound('explosion', 4.8, about='a big explosion. make them hit HARD i want ppl to go omg', space="outdoor", loudness=-13.5, phones=0.9)

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.4)
s.layer("breath", "suck", "hit-0.38", 0.28, -10, size=6, why="the air goes first")
s.hush(hit - 0.1, 0.1)
s.explosion(hit, size=8, debris="concrete")
s.level("explosion/second", 2)  # the fuel catches: two edges read as huge
s.level("explosion/torn", 3)
s.level("explosion/front", -2)  # louder and it is a gun
s.level("explosion/debris", -3)
s.level("explosion/roll", -5)
s.level("explosion/real-debris", -8)  # late stones as loud as the blast make the blast small
s.level("explosion/real", 2)
s.debris(hit + 0.9, 1.9, size=4, gain=-11)

# No wind and no bed here: it plays a hundred times, over the game's own places.
# Something must lead it, or be thrown up by it: flame audio blocks lists everything there is.
s.climax(hit)
s.save()
