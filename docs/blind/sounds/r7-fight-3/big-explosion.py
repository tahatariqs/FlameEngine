"""Big explosion. Run `flame audio make big-explosion` after every change."""
from flame_audio import Sound

s = Sound('big-explosion', 5.0, about='a big explosion, hits HARD, omg', space="outdoor")
hit = s.event("hit", 0.45)
s.layer("breath", "suck", "hit-0.42", 0.34, -9, size=6, why="the air goes first")
s.hush(hit - 0.08, 0.08, depth=-20)
s.explosion(hit, size=8, debris="stone")
s.level("explosion/front", -4)  # a hard one is a gunshot
s.level("explosion/second", 2)
s.level("explosion/fire", 1)
s.level("explosion/torn", 2)
s.level("explosion/debris", -5)  # small even pieces are read as pouring water
s.level("explosion/real-debris", -8)
s.debris(hit + 0.8, 2.2, material="stone", size=4, gain=[[0, -3], [2.2, -11]])  # rock coming back down
s.climax(hit)
s.save()
