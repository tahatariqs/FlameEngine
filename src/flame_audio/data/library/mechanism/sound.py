"""Mechanism: A lever, gears that catch, a heavy lock falling home."""
from flame_audio import Sound

s = Sound("mechanism", 2.6, space="hall")
s.layer("lever", "strike", 0.08, 0.4, -5, material="armor", size=0.8, hard=0.7, ring=0.6, why="somebody pulls it", bus="impacts")
s.clock(0.3, 1.5, rate=7, size=2, gain=-5)
s.layer("motor", "motor", 0.3, 1.5, -15, pitch=[[0, 80], [0.4, 190], [1.5, 150]], size=1.5, why="something heavy turns", bus="impacts")
s.layer("bolt", "scrape", 1.72, 0.16, -8, material="metal", size=1.5, speed=3, why="the bolt runs home", bus="impacts")
s.impact(1.88, size=2.5, material="armor", debris=False, name="lock")
s.save()
