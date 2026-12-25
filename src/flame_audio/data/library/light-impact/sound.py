"""Light impact: A quick clean hit that can be heard a hundred times."""
from flame_audio import Sound

s = Sound("light-impact", 0.7, space="tight")
s.punch(0.06, power=0.9, size=1.0)
s.layer("grit", "rubble", 0.08, 0.35, -17, material="dirt", size=0.3, rate=[[0, 60], [0.3, 3]], why="a little dust off the sleeve", bus="destruction")
s.save()
