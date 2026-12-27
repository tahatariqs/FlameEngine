"""Ember and Thread: a burning blade against a web of threads, in a wood at night. Every step, cut, thread and blast gets its sound from the
movement itself (moments.json, written with the film by Flame Motion). By hand comes only what the pictures cannot tell: the wood, the breath
before it starts, the world going dull while the threads are pulled tight, and the quiet before the last cut."""
from flame_audio import Sound

s = Sound("ember-and-thread", 44.46, title="Ember and Thread", space="forest", space_size=0.9)
s.ambience("night", gain=-3)
s.breathe(1.4, 3.0, pace=0.36, who="man", gain=-9)
s.fight("moments.json", ground="grass")
s.threads(22.05, 1.1, count=7, size=1.8, mood="dark", gain=-5)   # the web is pulled tight
s.muffle(23.15, 2.2, hz=520, ease=0.12)                          # one eye: he knows it is too late
s.threads(26.9, 1.3, count=5, size=1.4, mood="fire", gain=-8)    # the hand that hangs in them closes
s.save()
