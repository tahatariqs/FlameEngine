"""Portal: A rift tears open, turns, and snaps shut."""
from flame_audio import Sound

s = Sound("portal", 5.0, space="hall")
s.tear(0.15, 0.5, material="space", size=3, gain=-3)
s.portal(0.2, 4.2, mood="dark", size=5)
s.wind(0.5, 3.6, speed=0.9, howl=0.5, gain=-9)
s.save()
