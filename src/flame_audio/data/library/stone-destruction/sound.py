"""Stone destruction: A wall cracks, holds for a moment, and comes down."""
from flame_audio import Sound

s = Sound("stone-destruction", 4.2, space="outdoor")
s.layer("warning", "fracture", 0.05, 0.6, [[0, -14], [0.6, -5]], material="stone", size=3, rate=[[0, 5], [0.6, 60]], why="a crack runs up the wall", bus="destruction")
fall = s.event("fall", 0.7)
s.impact(fall, size=5, material="stone", debris=False)
s.shatter(fall, "stone", size=5, gain=-5, end=fall + 0.7)
s.crumble(fall + 0.35, 2.2, size=6, gain=-3)
for snap in ("impact/snap", "shatter/snap"):
    s.level(snap, -9)  # a wall is dull; a sharp crack in front of it is a gun
s.climax(fall)
s.layer("last", "strike", fall + 2.9, 0.4, -17, material="stone", size=1.2, hard=0.5, pan=0.5, why="the last stone", bus="destruction")
s.save()
