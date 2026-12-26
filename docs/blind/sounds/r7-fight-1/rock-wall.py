"""Rock wall breaking: a crack races through it, it bursts, the slabs come down."""
from flame_audio import Sound

ASK = "make me some cool fight sounds. like ... a rock wall breaking ... make them hit HARD i want ppl to go omg"
s = Sound("rock-wall", 4.0, space="outdoor", phones=0.8, tilt=0.3, loudness=-14, about="A thick rock wall smashed to pieces in an anime fight. " + ASK)
br = s.event("break", 0.3)
s.layer("warning", "fracture", 0.0, 0.26, [[0, -20], [0.26, -8]], material="stone", size=3, rate=[[0, 15], [0.26, 90]], why="a crack races through the wall", bus="destruction")
s.hush(br - 0.04, 0.04)
s.impact(br, size=6, material="stone", power=1.5)
s.level("impact/splits", 7)
s.level("impact/contact", 6)
s.level("impact/real", 5)
s.level("impact/sub", -3)
s.shatter(br, "stone", size=6, gain=1, end=br + 0.8)
s.crumble(br + 0.3, 1.9, size=6, gain=-3)
s.level("crumble/ground", -4)
s.boulders(br + 0.5, 2.3, count=6, size=5, gain=-3)
s.layer("last", "strike", br + 3.0, 0.4, -18, material="stone", hard=0.5, size=1.6, pan=0.4, why="the last stone", bus="destruction")
s.climax(br)
s.save()
