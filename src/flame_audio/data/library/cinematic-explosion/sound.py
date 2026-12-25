"""Cinematic explosion: A film explosion: silence, a crack, two bodies of fire, an echo rolling off the hills."""
from flame_audio import Sound

s = Sound("cinematic-explosion", 5.0, space="canyon")
blast = s.event("blast", 0.55)
s.layer("breath", "suck", blast - 0.45, 0.42, -13, size=6, why="the air goes first", bus="movement")
s.hush(blast - 0.12, 0.12)
s.explosion(blast, size=8, debris="concrete")
s.debris(blast + 1.0, 2.0, material="metal", size=1.4, gain=-9, pan=0.4)
s.layer("last", "rubble", blast + 3.0, 0.9, -19, material="stone", size=1.2, rate=[[0, 9], [0.8, 1]], pan=-0.5, why="one stone that took its time", bus="destruction")
s.save()
