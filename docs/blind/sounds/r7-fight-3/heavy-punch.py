"""Heavy punch. Run `flame audio make heavy-punch` after every change."""
from flame_audio import Sound

s = Sound('heavy-punch', 1.0, about='a heavy punch, hits HARD', space="outdoor")
hit = s.event("hit", 0.25)
s.punch(hit, power=3, size=1.0)
s.level("punch/snap", -8)       # less crack, or it is a gun
s.level("punch/smack", 1)
s.level("punch/knock", 4)
s.level("punch/meat", 2)
s.level("punch/second", 3)      # the deeper blow that goes on through
s.level("punch/arm", 3)         # you hear it coming
s.hush(hit - 0.035, 0.035, depth=-14)
s.climax(hit)
s.save()
