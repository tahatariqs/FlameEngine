"""Rock wall break. Run `flame audio make rock-wall-break` after every change."""
from flame_audio import Sound

s = Sound("rock-wall-break", 4.0, space="outdoor", tilt=0.2, loudness=-12.5, phones=0.8,
          about="a rock wall breaking for an anime fighting game that makes people go omg: a crack races through it, one huge blow, it bursts, slabs come down, a last stone")
hit = s.event("hit", 0.3)

s.layer("warning", "fracture", 0, 0.26, [[0, -16], [0.26, -4]], material="stone", size=3, rate=[[0, 20], [0.26, 110]], why="a crack races through it")
s.hush(hit - 0.04, 0.04)
s.impact(hit, size=6, material="stone", power=1.7, debris=False)
s.level("impact/snap", -5)                   # a wall is dull; a sharp crack in front of it is a gun
s.level("impact/contact", 3)
s.level("impact/sub", -4)
s.level("impact/body", -5)                   # less blast, more stone
s.level("impact/wave", -6)
s.layer("splits", "fracture", hit, 0.7, [[0, 0], [0.7, -10]], material="stone", size=6, rate=[[0, 90], [0.7, 25]], rough=0.8, why="it splits from top to bottom")
s.thud(hit + 0.13, size=5, material="stone", bounces=0, gain=5, pan=-0.3, name="slab-one")
s.thud(hit + 0.33, size=6, material="stone", bounces=1, gain=5, pan=0.3, name="slab-two")
s.shatter(hit + 0.03, "concrete", size=5, gain=-4, end=hit + 0.55)
s.level("shatter/snap", -6)
s.crumble(hit + 0.28, 1.9, size=6, gain=1)
s.level("crumble/ground", -5)                # a steady low rumble under small pieces is heard as water
s.boulders(hit + 0.6, 2.0, count=4, size=6, gain=4)
s.layer("last", "drop", hit + 2.85, 0.6, -10, material="stone", floor="stone", size=1.4, pan=0.4, why="the last stone")
s.climax(hit)
s.save()
