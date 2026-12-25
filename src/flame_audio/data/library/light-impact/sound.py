"""Light impact: A quick clean hit that can be heard a hundred times."""
from flame_audio import Sound

s = Sound("light-impact", 0.7, space="tight")
s.punch(0.06, power=0.75, size=1.0)
s.layer("snap", "crack", 0.06, 0.12, -9, size=0.35, bright=0.85, why="the edge of it, so it is heard on a phone", bus="impacts")
s.layer("sleeve", "cloth", 0.0, 0.3, -16, size=0.5, speed=2.5, peak=0.35, why="the arm", bus="movement")
s.layer("grit", "rubble", 0.08, 0.35, -17, material="dirt", size=0.3, rate=[[0, 60], [0.3, 3]], why="a little dust off the sleeve", bus="destruction")
s.save()
