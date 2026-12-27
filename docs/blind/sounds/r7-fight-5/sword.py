"""Sword. Run `flame audio make sword` after every change."""
from flame_audio import Sound

s = Sound('sword', 1.2, about='a sword swing. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.22)
s.slash(hit, size=2.2)  # into="flesh" or "steel" when it meets something; mood= for a magic blade

s.level("slash/ring", -1)  # a touch less steel: it was turning musical
s.level("slash/snap", 4)  # the instant it is fastest
s.level("slash/real", 3)

# No wind and no bed here: it plays a hundred times, over the game's own places.
# Something must lead it, or be thrown up by it: flame audio blocks lists everything there is.
s.climax(hit)
s.save()
