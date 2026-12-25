"""Living silk: two hooks, a sheet of painted night, it is pulled until it cannot hold, it rips, and the threads come home."""
from flame_audio import Sound

s = Sound("living-silk", 7.3, title="Living silk", clip="../../videos/flame-fx/07_Living_Silk.mp4", effect="living-silk", space="void", space_size=0.5)
hook, unfurl, wide = s.event("hook", 0.16), s.event("unfurl", 0.42), s.event("wide", 1.70)
strain, tear, second, gather, last = s.event("strain", 3.10), s.event("tear", 3.72), s.event("second", 4.14), s.event("gather", 5.05), s.event("last", 6.12)

s.ambience("space", 0, gain=0)
# two hooks catch
s.layer("hook-1/ting", "strike", hook, 1.0, -7, material="gold", size=0.7, hard=0.7, ring=1.3, pan=-0.4, why="the first hook catches", bus="weapons")
s.layer("hook-2/ting", "strike", hook + 0.09, 1.0, -8, material="gold", size=0.55, hard=0.7, ring=1.3, pan=0.4, why="the second one answers higher", bus="weapons")
# the sheet pours out and fills the sky
s.cloth(0.8, 1.0, size=4, magic="water", gain=2)
s.cloth(1.15, 1.6, size=6, magic="ice", gain=[[0, 3], [0.4, 0], [1.6, -12]], name="sky")
s.sparkle(0.7, 1.5, turn=0.5, gain=-10)
s.aura(0.6, 3.1, mood="water", size=5, gain=-5)
s.cloth(wide + 0.3, 1.0, size=5, gain=-3, name="ripple")
s.cloth(2.6, 1.0, size=4, gain=-5, pan=0.4, name="ripple")
# pulled tight
s.threads(2.75, 0.97, count=9, size=3, mood="holy", gain=2)
s.charge(2.6, tear, mood="water", size=5, power=1.2, hush=0.07, gain=-2)
s.layer("strain/fibres", "fracture", strain, 0.58, [[0, -24], [0.58, -9]], material="wood", size=0.7, why="single fibres giving way, faster and faster", bus="destruction", rate=[[0, 6], [0.58, 80]])
# it rips
s.burst(tear, mood="water", size=7, power=1.3, gain=2)
s.impact(tear, size=5, debris=False, gain=-7)
s.tear(tear, 0.8, material="cloth", size=5, gain=6)
s.shatter(tear + 0.3, "glass", size=4, gain=0)
s.tear(second, 0.7, material="cloth", size=3, pan=0.4, gain=0)
s.burst(second, mood="ice", size=3, gain=-5)
for i, (t, p) in enumerate(((4.35, -0.7), (4.6, 0.7), (4.85, -0.5))):
    s.cloth(t, 0.7, size=2.5, pan=p, gain=-4, name="rag")
s.sparkle(4.4, 1.4, turn=-0.4, gain=-2)
# the threads come home, each turn faster
for i, (t, p) in enumerate(((5.2, 0.6), (5.45, -0.6), (5.66, 0.5), (5.83, -0.5), (5.96, 0.3))):
    s.whoosh(t, size=2.8 - 0.3 * i, speed=1.5 + 0.25 * i, edge=0.3, pan=p, gain=-5 + 0.7 * i, name="home")
s.charge(gather, last, mood="holy", size=4, hush=0.06, gain=-5, name="gather")
s.burst(last, mood="holy", size=5, gain=1)
s.impact(last, size=3, debris=False, gain=-3)
s.layer("last/ting", "strike", last + 0.02, 1.2, -8, material="gold", size=0.6, hard=0.5, ring=1.7, why="the hook from the first second, one last time", bus="weapons")
s.save()
