"""Stone destruction: A wall cracks, holds for a moment, and comes down."""
from flame_audio import Sound

s = Sound("stone-destruction", 4.2, space="outdoor")
s.layer("warning", "fracture", 0.05, 0.6, [[0, -14], [0.6, -5]], material="stone", size=3, rate=[[0, 5], [0.6, 60]], why="a crack runs up the wall", bus="destruction")
fall = s.event("fall", 0.7)
s.shatter(fall, "stone", size=6)
s.crumble(fall + 0.05, 2.4, size=6, gain=-2)
s.layer("dust", "hiss", fall + 0.3, 2.4, [[0, -26], [0.5, -20], [2.4, -40]], slope=-4, why="dust rolling out", bus="destruction")
s.layer("last", "strike", fall + 2.9, 0.4, -17, material="stone", size=1.2, hard=0.5, pan=0.5, why="the last stone", bus="destruction")
s.save()
