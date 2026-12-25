"""Crowd goes wild: Somebody gasps, half a second of nothing, then the whole server loses it."""
from flame_audio import Sound

s = Sound("crowd-goes-wild", 6.0, space="hall")
s.say(0.25, "gasp", who="people", gain=-3)
win = s.event("win", 1.1)
s.hush(win - 0.22, 0.22)
s.cheer(win, 3.6, size=5, power=0.8)
s.say(win + 0.05, "yeahhh", who="people", power=0.9, gain=-2)
s.say(win + 0.9, "woohoo", who="woman", power=0.8, pan=0.5, gain=-7, name="woo")
s.applause(win + 0.7, 4.0, count=60, gain=-5)
s.save()
