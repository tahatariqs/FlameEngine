"""Black hole: a star in the dark, the sky tears open, it feeds, it swallows itself, one white spark, and everything comes back out."""
from flame_audio import Sound

s = Sound("black-hole", 9.6, title="Black hole", clip="../../videos/flame-fx/01_Black_Hole.mp4", effect="black-hole", space="void", space_size=0.55, wet=0.8)
star, opens, orbit = s.event("star", 0.22), s.event("opens", 0.82), s.event("orbit", 2.5)
inside, back = s.event("inside", 2.9), s.event("back", 4.83)
collapse, burst = s.event("collapse", 5.5), s.event("burst", 5.93)

s.ambience("space", 0, gain=3)
# a star lights in the hand and the floor cracks with light
s.burst(star, mood="ice", size=2, gain=-6)
s.electricity(0.28, 0.6, power=0.6, size=2, rate=16, gain=-8)
# the sky opens
s.portal(opens, 2.2, mood="gravity", size=8, gain=-2, name="opening")
s.impact(opens, size=7, debris=False, mood="gravity", gain=-4)
# and feeds: everything is pulled round it, faster and faster
s.black_hole(opens + 0.2, collapse, burst, size=9, gain=[[0, 0], [1.9, 0], [2.7, -6], [3.5, -6], [3.9, 0]])
for i, (t, p) in enumerate(((1.75, 0.5), (2.12, 0.8), (2.45, -0.8), (3.3, -0.5), (3.75, 0.7), (4.2, 0.8), (4.55, -0.7), (4.95, -0.8), (5.2, 0.8), (5.38, -0.6))):
    s.whoosh(t, size=4.5, speed=1.1 + 0.08 * i, edge=0.1, pan=p, gain=-7 + 0.4 * i, name="rock-by")
s.whoosh(inside, size=6, speed=1.2, gain=-3, name="plunge")      # the camera dives in
s.muffle(3.35, 1.3, hz=520, ease=0.7)                          # nothing gets out of it, not even sound
s.whoosh(back, size=6, speed=1.6, gain=-3, name="pull-out")
# the white spark in the black: one thin note, held
s.layer("spark/note", "strike", collapse + 0.06, 0.9, -13, material="crystal", size=0.6, hard=0.4, ring=1.5, why="the only thing left in the world", bus="abilities")
# after: a crater, stones raining down, light humming in the pit
s.shatter(burst + 0.05, "crystal", size=5, gain=-7)
s.crumble(burst + 0.4, 2.2, size=6, gain=-8)
for i, (t, p) in enumerate(((6.35, 0.6), (6.7, -0.7), (7.05, 0.8), (7.5, -0.5))):
    s.whoosh(t, size=4, speed=1.0, edge=0, pan=p, gain=-2, name="rock-out")
s.boulders(6.75, 2.4, count=7, size=6, gain=-2)
s.aura(7.0, 2.6, mood="ice", size=4, gain=-6)
s.save()
