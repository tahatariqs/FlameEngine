"""Frost nova: Cold is drawn together, lets go in one crack, and ice shoots up in a ring."""
from flame_audio import Sound

s = Sound("frost-nova", 4.0, space="canyon")
blast = s.event("blast", 0.8)
s.charge(0.0, blast, mood="ice", size=3, gain=-7)
s.burst(blast, mood="ice", size=5, power=1.2, gain=-3)
s.impact(blast, size=4, material="ice", debris=False)
s.spikes(blast + 0.14, seconds=0.7, count=5, size=2.6, material="ice", gain=-4)
s.shatter(blast + 0.95, "ice", size=2.4, gain=-9, pan=0.3)
s.layer("settling", "fracture", blast + 1.3, 1.7, -19, material="ice", size=0.7, rate=[[0, 9], [1.6, 2]], why="it goes on ticking as it freezes through", bus="destruction")
s.save()
