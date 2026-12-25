"""Divine weapon impact: A weapon the size of a tower falls out of heaven and the ground rings with it."""
from flame_audio import Sound

s = Sound("divine-weapon", 4.6, space="cathedral")
land = s.event("land", 1.3)
s.fall(land, 1.2, size=6, metal=True, mood="holy", gain=-3)
s.hush(land - 0.1, 0.1)
s.impact(land, size=8, material="stone", mood="holy", power=1.4)
s.layer("land/bell", "strike", land + 0.01, 3.0, -9, material="bell", size=7, hard=0.6, ring=1.6, why="the weapon rings with the ground", bus="weapons")
s.sparkle(land + 0.7, 2.6, turn=-0.4, gain=-12)
s.save()
