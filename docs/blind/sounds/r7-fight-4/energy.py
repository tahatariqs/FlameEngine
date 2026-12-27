"""Energy. Run `flame audio make energy` after every change."""
from flame_audio import Sound

s = Sound('energy', 2.4, about='a energy blast. make them hit HARD i want ppl to go omg', space="outdoor", tilt=0.35)

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.6)
s.energy_blast(hit, mood="electric", size=6, charge=0.55, gain=[[-0.6, -7], [-0.01, -7, "hold"], [0, 0], [0.35, 0], [1.5, -8]])
s.hush(hit - 0.08, 0.08)  # a breath of nothing, then all of it
s.level("energy-blast/crack", -2)  # not a gun
s.level("energy-blast/rush", 6)  # air on top, it was all bass
s.level("energy-blast/light", 4)
s.level("energy-blast/weight", -3)
s.level("energy-blast/kick", 2)
s.climax(hit)
s.save()
