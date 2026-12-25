"""Golden seals: a pillar of holy light, a tower of seals, a fist closes, one cold star, and the whole floor goes up."""
from flame_audio import Sound

s = Sound("golden-seals", 7.0, title="Golden seals", clip="../../videos/flame-fx/04_Golden_Seals.mp4", effect="gilded-verdict", space="arena", space_size=0.7)
pillar, tower, fist = s.event("pillar", 0.0), s.event("tower", 0.83), s.event("fist", 2.30)
point, star, blast, again = s.event("point", 2.64), s.event("star", 2.95), s.event("blast", 3.46), s.event("again", 3.92)

s.ambience("magic", 0, 3.3, gain=-8)
# we arrive in the middle of it: a pillar of light with a body falling through it, lightning beside it
s.beam(0, 0.82, mood="holy", size=6, gain=-1, name="pillar")
s.lightning(0.06, size=2, height=60, gain=-6)
s.electricity(0.1, 0.7, power=1.1, size=3, rate=20, gain=-5)
# the tower of seals: each ring stamps itself in, higher every time
s.seal(tower, mood="holy", size=6, gain=1)
for i, t in enumerate((1.12, 1.38, 1.62, 1.84, 2.02)):
    s.impact(t, size=2.4 - 0.2 * i, material="metal", debris=False, gain=-7 + 0.8 * i, pan=(-0.5, 0.5, -0.3, 0.4, 0)[i], name="lock")
    s.burst(t, mood="holy", size=2 - 0.15 * i, gain=-7 + i, pan=(-0.5, 0.5, -0.3, 0.4, 0)[i], name="lock-light")
s.aura(tower, 2.5, mood="holy", size=5, gain=-5)
s.rumble(1.1, 2.3, size=7, gain=-9)
# the fist closes on it
s.charge(1.5, fist, mood="holy", size=5, power=1.1, hush=0.05, gain=-3)
s.impact(fist, size=4, material="metal", debris=False, mood="holy", gain=-2)
s.whoosh(point, size=3, speed=2.2, gain=-3)
s.burst(2.86, mood="holy", size=4, gain=-2)
# one cold blue star. The world waits
s.hush(3.12, 0.33, -34)
s.layer("star/note", "strike", star, 0.9, -8, material="crystal", size=0.5, hard=0.5, ring=1.7, why="one cold star against all that gold", bus="abilities")
# and it all goes up, twice
s.explosion(blast, size=9, mood="holy", debris=None, gain=2)
s.crumble(blast + 0.35, 1.3, size=10, gain=-7)
s.explosion(again, size=6, mood="fire", debris=None, gain=-4)
s.shatter(again + 0.3, "metal", size=4, gain=-3)
for i, (t, p) in enumerate(((3.98, -0.8), (4.18, 0.8), (4.45, 0.6), (4.75, -0.6), (5.02, 0.4))):
    s.whoosh(t, size=5, speed=1.2, edge=0, pan=p, gain=-1, name="slab-by")
s.boulders(4.7, 2.1, count=7, size=7, gain=3)
s.fire(5.0, 2.0, size=3, gain=0)
s.sparkle(5.3, 1.6, turn=0.2, gain=-14)
s.save()
