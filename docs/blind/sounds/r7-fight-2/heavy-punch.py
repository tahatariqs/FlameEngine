"""Heavy punch. Run `flame audio make heavy-punch` after every change."""
from flame_audio import Sound

s = Sound("heavy-punch", 1.4, space="outdoor", tilt=0.05, loudness=-12, phones=0.9,
          about="a heavy punch for an anime fighting game that makes people go omg: arm, a blink of nothing, smack, ribs, a second deeper blow, a ring of air")
# The game can start right on the blow: Audio.play(id, part, { from = "hit" })
hit = s.event("hit", 0.28)

s.punch(hit, power=3, size=1.5)
s.level("punch/arm", 5)                      # the fist has to come from somewhere
s.level("punch/snap", -3)                    # a sharp snap in front of a boom is a gun
s.level("punch/smack", 4)                    # the slap in the middle, which a phone plays
s.level("punch/meat", 3)
s.level("punch/second", 2)
s.hush(hit - 0.035, 0.035, depth=-14)      # a blink, not a hole: cut to nothing it is heard as a gun

s.layer("ring-of-air", "whoosh", hit + 0.03, 0.55, -9, size=4, speed=2.6, peak=0.15, edge=0.15, why="anime: the air is knocked out past them")
s.layer("drop", "sub", hit + 0.075, 0.6, -9, size=2.6, pitch=68, turn=1.1, why="the second blow goes on down")
s.climax(hit)
s.save()
