"""Sword. Run `flame audio make sword` after every change."""
from flame_audio import Sound

s = Sound('sword', 1.4, about='a sword swing. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.3)
s.slash(hit, size=2)  # a big blade
s.level("slash/ring", 3)  # more steel
s.level("slash/snap", 3)  # a harder edge where it is fastest
s.level("slash/edge", 2)
s.climax(hit)
s.save()
