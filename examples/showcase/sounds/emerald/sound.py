"""Emerald: crystal as big as a house, ribbons of light, a small sun in the hand, a jewel in the dark, and a forest of crystal."""
from flame_audio import Sound

s = Sound("emerald", 7.0, title="Emerald", clip="../../videos/flame-fx/05_Emerald.mp4", effect="solar-decree", space="crystal hall", space_size=0.6)
grow, ribbons, hand, sun = s.event("grow", 0.34), s.event("ribbons", 0.82), s.event("hand", 2.12), s.event("sun", 2.62)
jewel, blast, after = s.event("jewel", 3.40), s.event("blast", 3.93), s.event("after", 4.6)

s.ambience("space", 0, gain=-9)
# inside the crystal, then it stands there
s.layer("glint/note", "strike", 0.05, 1.0, -9, material="crystal", size=0.45, hard=0.7, ring=1.3, why="light runs over a facet", bus="abilities")
s.impact(grow, size=5, material="crystal", debris=False, gain=-1)
s.shatter(grow + 0.02, "crystal", size=3, gain=-6)
for i, (t, p) in enumerate(((0.52, -0.5), (0.64, 0.5), (0.8, -0.3), (0.98, 0.4))):
    s.layer(f"spike-{i + 1}/crystal", "strike", t, 0.9, -9 - i, material="crystal", size=2.2 - 0.35 * i, hard=0.8, ring=0.8, pan=p, why="another crystal pushes out of the floor", bus="destruction")
# ribbons of light wind round it
for i, (t, p) in enumerate(((0.95, 0.6), (1.35, -0.6), (1.72, 0.7), (2.05, -0.6))):
    s.whoosh(t, size=3, speed=1.0, edge=0, pan=p, gain=-8, name="ribbon")
s.aura(ribbons, 1.8, mood="nature", size=4, gain=-4)
s.sparkle(ribbons + 0.2, 1.7, turn=0.8, gain=-10)
# a small sun in the hand
s.charge(1.9, sun, mood="fire", size=3, power=1.2, hush=0.04, gain=-2)
s.burst(sun, mood="holy", size=4, gain=2)
s.ignite(sun, 0.9, size=2, gain=-5)
s.aura(sun, 0.75, mood="holy", size=2, gain=-3)
s.whoosh(3.12, size=2, speed=1.8, gain=-3, name="thrown")
# the jewel, alone in the dark
s.hush(jewel - 0.04, 0.05, -40)
s.layer("jewel/note", "strike", jewel, 0.6, -6, material="crystal", size=0.9, hard=0.25, ring=1.5, why="one clear note: everything is inside this jewel", bus="abilities")
s.layer("jewel/strain", "fracture", jewel + 0.12, 0.38, [[0, -26], [0.38, -8]], material="crystal", size=1.5, why="it cannot hold", bus="destruction", rate=[[0, 8], [0.38, 70]])
s.hush(blast - 0.07, 0.07, -50)
# and it lets go
s.explosion(blast, size=8, mood="nature", debris="crystal", fire=False, gain=2)
s.shatter(blast + 0.01, "crystal", size=8, gain=-1)
s.shatter(blast + 0.18, "glass", size=4, gain=-6)
for i, (t, p) in enumerate(((4.06, -0.8), (4.22, 0.8), (4.4, 0.4), (4.72, -0.5))):
    s.layer(f"giant-{i + 1}/crystal", "strike", t, 1.4, -5 - i, material="crystal", size=5 - i, hard=0.7, ring=0.8, pan=p, why="a crystal the size of a house drives out of the ground", bus="destruction")
s.debris(4.5, 2.4, material="crystal", size=1.4, gain=-5)
s.crumble(4.1, 1.6, size=5, gain=-6)
s.fire(5.0, 2.0, size=2, gain=-9)
s.sparkle(5.0, 1.9, turn=-0.2, gain=-9)
s.save()
