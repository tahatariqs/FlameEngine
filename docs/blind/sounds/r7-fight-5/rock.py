"""Rock. Run `flame audio make rock` after every change."""
from flame_audio import Sound

s = Sound('rock', 3.6, about='a rock wall breaking. make them hit HARD i want ppl to go omg', space="outdoor", loudness=-14, phones=0.9)

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.35)
s.wall(hit, material="stone", size=6, warning=0.32)  # cracks, burst, the upper half, then rock by rock

s.hush(hit - 0.03, 0.03, depth=-18)
s.level("wall/real-break", 3)
s.level("wall/knock", 5)
s.level("wall/splits", 3)
s.level("wall/sub", -4)
s.level("wall-falls/ground", -4)
s.level("wall/breaks", 4)
s.level("wall-slab/landing", 3)  # the upper half comes down
s.level("wall/burst", 2)
s.level("wall/push", 3)
s.level("wall-falls/cracks", -7)  # small clicks: fire, not stone
s.level("wall-falls/falling", -5)
s.level("wall-falls/real-rubble", -4)
s.level("wall-rocks/landing", 3)
s.level("wall-rocks-2/landing", 0)
s.level("wall-rocks-3/landing", 3)

# No wind and no bed here: it plays a hundred times, over the game's own places.
# Something must lead it, or be thrown up by it: flame audio blocks lists everything there is.
s.climax(hit)
s.save()
