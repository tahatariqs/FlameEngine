"""Red moon: one swing, a long silence with a thin line in it, and the moon comes apart."""
from flame_audio import Sound

s = Sound("red-moon", 6.4, title="Red moon", clip="../../videos/flame-fx/02_Red_Moon.mp4", effect="crimson-eclipse", space="void", space_size=0.5, wet=0.8)
slash, cut, opens = s.event("slash", 0.30), s.event("line", 1.10), s.event("open", 1.92)
near, shatter = s.event("near", 3.68), s.event("shatter", 4.52)

s.ambience("space", 0, gain=-7)
# lightning crawls on the blade
s.electricity(0, 0.34, power=1.2, size=2, rate=30, gain=-2)
s.aura(0, 1.1, mood="electric", size=2, gain=-6)
# the swing
s.slash(slash, size=5, mood="dark", gain=2)
s.impact(slash + 0.02, size=5, debris=False, gain=-6)
s.beam(slash + 0.12, 0.72, mood="electric", size=4, gain=-8, name="crescent")
# nothing. A thin line across the moon, and one high note
s.hush(cut, 0.1, -40)
s.layer("line/note", "blade", cut + 0.02, 0.9, -11, size=0.5, ring=2.2, hard=0.2, why="the cut is there before anyone can see it", bus="weapons")
s.layer("line/strain", "fracture", cut + 0.35, 0.45, [[0, -30], [0.45, -14]], material="stone", size=4, why="stone deciding", bus="destruction", rate=[[0, 6], [0.45, 60]])
s.hush(opens - 0.09, 0.09, -50)
# the halves part
s.explosion(opens, size=8, mood="dark", debris="stone", fire=False)
s.crumble(opens + 0.05, 1.6, size=8, gain=-3, name="parting")
s.rumble(opens + 0.2, 2.3, size=9, gain=-6)
s.electricity(opens + 0.3, 2.2, power=1.0, size=4, rate=9, gain=-5, name="threads")
# up close: the dummy slides apart too
s.slash(near, size=1.2, gain=-6, name="slice")
s.layer("slide/stone", "scrape", near + 0.08, 0.5, -12, material="stone", size=2, speed=0.8, bus="movement")
s.charge(4.05, shatter, mood="dark", size=6, power=1.3, hush=0.13, gain=-3)
# and the moon goes
s.explosion(shatter, size=10, mood="dark", debris=None, fire=False, gain=2)
s.shatter(shatter + 0.02, "crystal", size=8, gain=-2)
s.shatter(shatter + 0.3, "glass", size=5, gain=-2)
for i, (t, p) in enumerate(((4.8, 0.7), (5.0, -0.8), (5.2, 0.8), (5.42, -0.6), (5.65, 0.7), (5.9, -0.8))):
    s.whoosh(t, size=4, speed=1.3, edge=0.1, pan=p, gain=-1, name="shard-by")
s.boulders(5.0, 1.3, count=5, size=5, material="crystal", gain=1)
s.save()
