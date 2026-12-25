"""Water impact: Something heavy hits deep water: a slap, a hollow boom, a column that falls back."""
from flame_audio import Sound

s = Sound("water-impact", 3.0, space="outdoor")
s.splash(0.06, size=5)
s.layer("pocket", "sub", 0.12, 0.7, -8, size=4, turn=0.5, why="the hollow closes", bus="water")
s.layer("lap", "stream", 0.9, 1.9, [[0, -24], [0.4, -16], [1.9, -34]], size=1.2, why="ripples running out", bus="water")
s.save()
