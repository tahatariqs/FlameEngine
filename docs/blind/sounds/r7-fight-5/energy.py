"""Energy. Run `flame audio make energy` after every change."""
from flame_audio import Sound

s = Sound('energy', 2.6, about='a energy blast. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.78)
s.energy_blast(hit, mood="tech", size=7, charge=0.75)  # charge=1 gathers for a second first, charge=0 if the game has a charging sound of its own

s.take("energy-blast", 9)
s.hush(hit - 0.09, 0.09)
s.level("energy-blast/pull", -2)
s.level("energy-blast/crack", -8)  # a snap in front makes it a gun
s.level("energy-blast/kick", 1)
s.level("energy-blast/weight", -3)
s.level("energy-blast/cry", 2)  # the voice leads
s.level("energy-blast/light", 6)
s.level("energy-blast/rush", 5)

# No wind and no bed here: it plays a hundred times, over the game's own places.
# Something must lead it, or be thrown up by it: flame audio blocks lists everything there is.
s.climax(hit)
s.save()
