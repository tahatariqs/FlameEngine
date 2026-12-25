"""Moonlit serpent: a line in the water, the sea bursts, he roars over five people, eats them, goes over the moon and is gone."""
from flame_audio import Sound

s = Sound("moonlit-serpent", 7.2, title="Moonlit serpent", clip="../../videos/flame-fx/08_Moonlit_Serpent.mp4", effect="moonlit-breach", space="outdoor", space_size=0.7, loudness=-16.5)
call, breach, rear, lunge = s.event("call", 0.1), s.event("breach", 0.24), s.event("rear", 0.56), s.event("lunge", 1.16)
bite, dive, tail, under, spout = s.event("bite", 1.62), s.event("dive", 3.08), s.event("tail", 4.36), s.event("under", 5.35), s.event("spout", 5.62)

s.sea(0, 7.2, size=2.2, crystal=0.25, wind=0.5, gain=3)
s.ambience("night", 0, gain=11)
s.threads(0, 0.3, count=2, size=2, mood="water", gain=-4)
# the sea bursts and he is there
s.breach(breach, size=8, crystal=0.35, seconds=2.2, gain=0)
s.roar(rear, 0.8, who="dragon", size=7, scream=0.7, gain=3.5)
s.say(0.7, "scream", who="people", gain=-5, end=bite - 0.22)  # cut off by the jaw
s.say(0.95, "noooo", who="man", gain=-9, pan=-0.4, end=bite - 0.22)
# the lunge and the bite
s.whoosh(lunge + 0.2, size=6, speed=2.0, gain=0, name="lunge")
s.hush(bite - 0.24, 0.24, -40)
s.bite(bite, size=7, gain=9)
s.layer("bite/sea", "splash", bite + 0.08, 1.2, -9, size=3, why="water thrown up by the jaw", bus="environment")
s.growl(1.95, 1.0, who="dragon", size=7, gain=-2)
# up over the moon, scales sliding, water pouring off him
s.body(2.1, 2.6, size=8, gain=-1)
s.say(2.35, "woahhh", who="man", seconds=1.1, gain=1, pan=-0.15)
s.dive(dive, size=7, crystal=0.4, gain=1)
s.splash(3.75, size=3, crystal=0.4, gain=-4, pan=0.6)
# the tail whips free and slips under
s.whoosh(tail + 0.2, size=5, speed=1.8, gain=-1, name="tail")
s.splash(tail, size=3.5, crystal=0.4, gain=-2, pan=0.6)
s.dive(under, size=4, crystal=0.4, gain=0)
# one last breath out of the deep, and glass drops raining back
s.splash(spout, size=6, crystal=0.5, gain=0, pan=-0.3)
s.sparkle(spout + 0.3, 1.3, turn=-0.5, gain=-14)
s.roar(6.15, 1.0, who="dragon", size=9, scream=0.2, gain=-8, name="far-roar")
s.save()
