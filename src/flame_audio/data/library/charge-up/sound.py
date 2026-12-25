"""Charge up: Power being pulled together until it can hardly be held."""
from flame_audio import Sound

s = Sound("charge-up", 2.0, space="outdoor")
ready = s.event("ready", 1.9)
s.charge(0.0, ready, mood="electric", size=5, power=1.3, hush=0.1)
s.electricity(0.8, 1.0, power=1.2, size=1.2, rate=[[0, 6], [1.0, 34]], gain=-10)
s.layer("stones", "rubble", 0.9, 0.95, [[0, -30], [0.95, -14]], material="stone", size=0.5, rate=[[0, 4], [0.95, 30]], why="pebbles begin to lift", bus="destruction")
s.save()
