"""Painted threads: gold threads, silk made of night, a cocoon, a yank, dark, and fire."""
from flame_audio import Sound

s = Sound("painted-threads", 8.4, title="Painted threads", clip="../../videos/flame-fx/06_Painted_Threads.mp4", effect="painted-threads", space="void", space_size=0.5)
unfurl, wrap, squeeze, pull = s.event("unfurl", 0.32), s.event("wrap", 1.10), s.event("squeeze", 2.30), s.event("pull", 2.72)
star, dark, boom = s.event("star", 3.86), s.event("dark", 4.14), s.event("boom", 4.52)

s.ambience("space", 0, 4.1, gain=-8)
# threads snap across the dark, one after the other
s.threads(0.0, 0.9, count=10, size=2, mood="holy", gain=2)
# silk pours out of them
s.cloth(unfurl + 0.35, 1.3, size=5, magic="ice", gain=2)
s.cloth(wrap + 0.2, 0.9, size=4, magic=None, gain=0)
s.aura(unfurl, 2.4, mood="water", size=4, gain=-6)
# it wraps round him, tighter every time
for i, (t, p) in enumerate(((1.35, -0.6), (1.62, 0.6), (1.86, -0.5), (2.06, 0.5), (2.22, -0.3))):
    s.cloth(t, 0.42, size=2.6 - 0.3 * i, pan=p, gain=-3 + i * 0.5, name="wrap")
s.threads(squeeze - 0.3, 0.72, count=5, size=3, mood="holy", gain=1, name="strain")
s.say(2.36, "grunt", who="man", gain=-3)
s.charge(squeeze - 0.5, pull, mood="fire", size=3, hush=0.05, gain=-5)
# the yank: silk burns to gold
s.impact(pull, size=4, material="stone", debris=False, mood="fire", gain=0)
s.tear(pull + 0.12, 0.6, material="cloth", size=3, gain=0)
s.ignite(pull, 1.1, size=3, gain=-2)
for i, (t, p) in enumerate(((3.05, -0.7), (3.28, 0.7), (3.48, -0.6), (3.64, 0.6), (3.77, -0.4), (3.87, 0.3))):
    s.whoosh(t, size=2.6 - 0.2 * i, speed=1.6 + 0.2 * i, edge=0.3, pan=p, gain=-6 + 0.6 * i, name="gold-ring")
s.charge(2.95, 4.08, mood="holy", size=4, power=1.3, hush=0.0, gain=-2, name="winding")
s.burst(star, mood="holy", size=2, gain=-4)
# nothing at all
s.hush(dark, boom - dark - 0.005, -60)
# and then all of it
s.explosion(boom, size=10, mood="fire", debris=None, gain=3)
s.crumble(boom + 0.1, 2.4, size=9, gain=-3)
s.ignite(boom + 0.12, 2.6, size=8, gain=0)
s.explosion(4.98, size=5, mood=None, debris=None, gain=-6)
s.explosion(5.45, size=6, mood=None, debris=None, gain=-6)
for i, (t, p) in enumerate(((4.72, 0.8), (4.95, -0.8), (5.2, 0.7), (5.42, -0.6), (5.62, 0.6))):
    s.whoosh(t, size=5, speed=1.3, edge=0, pan=p, gain=-1, name="slab-by")
s.fire(5.2, 3.2, size=6, gain=-1)
s.boulders(5.9, 2.2, count=7, size=6, gain=2)
s.save()
