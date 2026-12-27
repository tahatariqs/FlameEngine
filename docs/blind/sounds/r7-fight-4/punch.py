"""Punch. Run `flame audio make punch` after every change."""
from flame_audio import Sound

s = Sound('punch', 1.4, about='a heavy punch. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.25)
s.punch(hit, power=2.0, size=1.2)  # the blow that ends the fight
s.level("punch/smack", 2)  # skin in the middle of the ear, what a phone plays
s.level("punch/arm", 5)  # hear the arm come in, then the blink
s.level("punch/snap", -4)  # a fist, not a gun
s.hush(hit - 0.035, 0.035, depth=-14)
s.climax(hit)
s.save()
