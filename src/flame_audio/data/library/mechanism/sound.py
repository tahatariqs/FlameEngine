"""Mechanism: A lever, gears that catch, a heavy lock falling home."""
from flame_audio import Sound

s = Sound("mechanism", 2.6, space="hall")
s.layer("lever", "strike", 0.08, 0.4, -7, material="metal", size=0.9, hard=0.6, ring=0.35, why="somebody pulls it", bus="impacts")
s.clock(0.3, 1.5, rate=7, size=2, gain=-5)
s.layer("motor", "motor", 0.3, 1.5, -15, pitch=[[0, 80], [0.4, 190], [1.5, 150]], size=1.5, why="something heavy turns", bus="impacts")
s.impact(1.86, size=2.5, material="metal", debris=False, gain=-2, name="lock")
s.save()
