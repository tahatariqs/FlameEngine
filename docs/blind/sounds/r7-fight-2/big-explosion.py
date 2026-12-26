"""Big explosion. Run `flame audio make big-explosion` after every change."""
from flame_audio import Sound

s = Sound("big-explosion", 6.0, space="outdoor", space_size=1.4, tilt=0.15, loudness=-12.5, phones=0.8,
          about="a big explosion for an anime fighting game that makes people go omg: the air is sucked in, nothing, a hard front, a second bigger body, stones landing, it rolls off the hills")
hit = s.event("hit", 0.4)

s.layer("breath", "suck", hit - 0.4, 0.32, [[0, -34], [0.12, -14], [0.32, -7]], size=6, why="the air goes first")
s.hush(hit - 0.08, 0.08)
s.explosion(hit, size=8, end=5.8)
s.level("explosion/front", -2)               # a blast is wide; the snap alone in front is a gun
s.level("explosion/second", 2)
s.level("explosion/torn", -30)              # its long tail of ticks is heard as rain: a short one of my own below
s.level("explosion/real-debris", -7)         # small pieces in an even stream are heard as water
s.level("explosion/roll", 3)
s.level("explosion/fire", -2)
s.layer("torn", "fracture", hit, 0.42, [[0, -7], [0.42, -16]], material="stone", size=7, rate=[[0, 80], [0.4, 25]], rough=0.8, why="what stood there comes apart, only in the first instant")
s.boulders(hit + 1.1, 2.2, count=5, size=4, gain=1, end=5.6)
s.climax(hit)
s.save()
