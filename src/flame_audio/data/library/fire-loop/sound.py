"""Campfire: A fire that crackles close and breathes low. It loops."""
from flame_audio import Sound

s = Sound("fire-loop", 10.0, space="outdoor", loop=True)
s.fire(0, 10, size=1.4)
s.layer("pop", "crack", 3.4, 0.12, -15, size=0.3, bright=0.4, why="a knot in the wood", bus="ambience")
s.layer("pop-2", "crack", 7.9, 0.12, -18, size=0.25, bright=0.5, why="another", bus="ambience")
s.save()
