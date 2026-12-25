"""Teleport: Here, a tuck in the air, there."""
from flame_audio import Sound

s = Sound("teleport", 1.2, space="outdoor")
s.blink(0.3, mood="arcane", size=2)
s.layer("air", "suck", 0.05, 0.25, -13, size=2, pan=-0.4, why="the air closes where you were", bus="movement")
s.layer("pop", "punch", 0.31, 0.2, -10, size=0.8, power=0.6, pan=0.4, why="and opens where you are", bus="movement")
s.save()
