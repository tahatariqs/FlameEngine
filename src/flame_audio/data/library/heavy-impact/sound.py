"""Heavy impact: Stone hit so hard that the floor gives."""
from flame_audio import Sound

s = Sound("heavy-impact", 2.8, space="outdoor")
hit = s.event("hit", 0.35)
s.layer("breath", "suck", hit - 0.2, 0.2, -14, size=4, why="air pulled in before it", bus="movement")
s.hush(hit - 0.05, 0.05)
s.impact(hit, size=6, material="stone", power=1.3)
s.crumble(hit + 0.12, 1.4, size=2.5, gain=-9)
s.save()
