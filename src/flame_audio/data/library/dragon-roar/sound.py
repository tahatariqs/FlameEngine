"""Dragon roar: It draws breath. You have half a second to be afraid."""
from flame_audio import Sound

s = Sound("dragon-roar", 3.8, space="canyon")
s.roar(0.55, 2.4, who="dragon", size=8, scream=0.6)
s.layer("wind", "whoosh", 0.75, 1.6, -13, size=8, speed=0.7, why="its breath reaches you", bus="creatures")
s.save()
