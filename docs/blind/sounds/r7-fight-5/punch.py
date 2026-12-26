"""Punch. Run `flame audio make punch` after every change."""
from flame_audio import Sound

s = Sound('punch', 1.4, about='make me some cool fight sounds. like a heavy punch. make them hit HARD i want ppl to go omg', space="outdoor")

# One sound for the game. The blow has a name, so the game can start right on it: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.25)
s.punch(hit, power=2.4, size=1.3)  # 0.5 a jab, 1 a clean hit, 2 one that moves the body, 3 the most
s.level("punch/smack", 2)  # the slap in the middle of the ear
s.level("punch/second", 3)  # it goes on through
s.hush(hit - 0.035, 0.035, depth=-14)  # a blink before it, not a hole: cut to nothing, a punch is heard as a gun

# No wind and no bed here: it plays a hundred times, over the game's own places.
# Something must lead it, or be thrown up by it: flame audio blocks lists everything there is.
s.climax(hit)
s.save()
