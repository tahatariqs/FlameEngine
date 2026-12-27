"""Rock. Run `flame audio make rock` after every change."""
from flame_audio import Sound

s = Sound('rock', 3.7, about='a rock wall breaking. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.35)
s.layer("warning", "fracture", 0, 0.3, [[0, -18], [0.3, -6]], material="stone", size=3, rate=[[0, 15], [0.3, 90]], why="a crack races through it")
s.hush(hit - 0.04, 0.04, depth=-14)
s.slam(hit, into="concrete", power=3, size=3, through=True, end=hit + 1.9)  # the wall itself: hit, split, burst open
for body in ("slam/ribs", "slam/clothes", "slam/flight", "slam/real"):
    s.level(body, -40)  # nobody is thrown here, only the wall
s.crumble(hit + 0.4, 1.9, size=6, gain=-3)  # and comes down
s.boulders(hit + 0.8, 1.5, count=3, size=6, gain=-5)
s.level("crumble/rocks", -3)  # no lone stone cracking like a firework
s.level("slam/real-break", 3)  # the break itself, in the middle where a phone plays it
s.level("slam/breaks", 2)
s.climax(hit)
s.save()
