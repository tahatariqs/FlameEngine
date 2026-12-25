"""Crystal water: A splash whose drops ring like glass before they land."""
from flame_audio import Sound

s = Sound("crystal-water", 2.6, space="outdoor")
s.splash(0.06, size=4, crystal=0.32)
s.sparkle(0.35, 1.5, turn=-0.5, ring=0.25, gain=-15)
s.layer("glow", "aura", 0.1, 2.2, [[0, -30], [0.3, -20], [2.2, -40]], mood="water", size=3, why="light in the water")
s.save()
