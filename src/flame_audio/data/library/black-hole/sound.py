"""Black hole: Space bends, everything is swallowed, nothing at all for a moment, and then it all comes back."""
from flame_audio import Sound

s = Sound("black-hole", 6.4, space="void")
hole, collapse, burst = s.event("hole", 0.1), s.event("collapse", 3.6), s.event("burst", 4.05)
s.black_hole(hole, collapse, burst, size=9)
for i, t in enumerate((1.2, 1.9, 2.45, 2.85, 3.15, 3.35)):
    s.whoosh(t, size=2.2 - 0.2 * i, speed=1.4 + 0.3 * i, pan=(-0.7, 0.7)[i % 2], gain=-9 + i, name="rock-by")
s.climax(burst)
s.save()
