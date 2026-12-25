"""Sea dragon rises: The sea bursts, something enormous comes out of it, it roars, and people lose their nerve."""
from flame_audio import Sound

s = Sound("sea-dragon-breach", 5.2, space="outdoor")
up = s.event("up", 0.5)
s.sea(0, 5.2, size=2, crystal=0.2, gain=-3)
s.breach(up, size=8, crystal=0.3, gain=-2)
s.roar(up + 0.75, 1.9, who="dragon", size=8, scream=0.5, gain=2)
s.say(up + 1.5, "woahhh", who="people", gain=-3)
s.layer("rain", "drops", up + 2.4, 2.0, -15, size=1.4, rate=[[0, 26], [2, 3]], why="the sea falling off it", bus="water")
s.save()
