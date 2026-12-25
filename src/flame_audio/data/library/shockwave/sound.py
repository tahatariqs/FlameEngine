"""Shockwave: A wall of air running outward over the ground."""
from flame_audio import Sound

s = Sound("shockwave", 2.0, space="outdoor")
s.layer("wave", "shockwave", 0.05, 1.7, 0, size=6, why="the wall of air", bus="impacts")
s.layer("push", "punch", 0.05, 0.4, -5, size=3, power=1.4, why="where it began", bus="impacts")
s.whoosh(0.3, size=6, speed=1.4, gain=-5)
s.layer("dust", "rubble", 0.25, 1.4, -14, material="dirt", size=0.5, rate=[[0, 40], [0.5, 60], [1.4, 3]], why="what it carries along", bus="destruction")
s.save()
