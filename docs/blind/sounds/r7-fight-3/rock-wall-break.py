"""Rock wall break. Run `flame audio make rock-wall-break` after every change."""
from flame_audio import Sound

s = Sound('rock-wall-break', 3.0, about='a rock wall breaking, hits HARD', space="outdoor")
hit = s.event("hit", 0.25)
s.layer("warning", "fracture", 0, 0.24, [[0, -20], [0.24, -8]], material="stone", size=3, rate=[[0, 15], [0.24, 90]], why="a crack races through it")
s.hush(hit - 0.03, 0.03, depth=-14)
s.impact(hit, size=6, material="stone", power=2.0, debris=False)
s.level("impact/snap", -9)                                    # a wall is dull; a sharp crack in front is a gun
s.level("impact/contact", 3)
s.level("impact/body", -4)                                    # less bomb, more stone
s.shatter(hit, "stone", size=5, gain=2, end=hit + 0.7)       # the wall itself bursts, and is over before the rocks land
s.level("shatter/snap", -8)                                   # rock is dull, a second snap is a gun
s.level("shatter/splits", -3)                                 # even clicks: a ratchet
s.impact(hit + 0.42, size=5, material="stone", power=1.2, debris=False, gain=-9, pan=-0.2, name="slab")   # the upper half comes down
s.level("slab/snap", -8)
# Broken rock comes down. `debris` leads: boulders and thud are heard as bouncing balls and dripping.
s.debris(hit + 0.5, 1.7, material="stone", size=4, gain=[[0, 3], [0.7, 0], [1.3, -6], [1.7, -20]])
s.crumble(hit + 0.6, 1.0, size=6, gain=[[0, -5], [1.0, -10]])
s.level("crumble/falling", -8)
s.take("debris", 9)
s.feel("debris", heavier=0.4, darker=0.2)
s.climax(hit)
s.save()
