"""Falling debris: What a blast threw up, coming down again."""
from flame_audio import Sound

s = Sound("debris-fall", 3.0, space="outdoor")
s.debris(0.05, 2.6, material="stone", size=2.4)
s.layer("thud", "strike", 0.35, 0.5, -8, material="stone", size=4, hard=0.4, pan=-0.4, why="the big one", bus="destruction")
s.layer("thud-2", "strike", 0.95, 0.5, -12, material="stone", size=2.6, hard=0.4, pan=0.5, why="another, farther off", bus="destruction")
s.save()
