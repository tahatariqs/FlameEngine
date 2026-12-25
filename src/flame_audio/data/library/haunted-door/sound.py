"""Haunted door: A latch, a hinge that sticks, a long wait, and the slam."""
from flame_audio import Sound

s = Sound("haunted-door", 5.2, space="corridor")
slam = s.event("slam", 3.6)
s.door(0.3, "open", size=3, creak=1.0, seconds=1.7, gain=-3)
s.layer("draught", "wind", 0.6, 3.0, [[0, -40], [2.0, -20], [2.95, -38]], speed=0.4, howl=0.5, why="cold air comes through the gap", bus="ambience")
s.door(slam, "slam", size=4)
s.creak(slam + 0.75, 0.5, size=2, gain=-14, pan=0.4)
s.save()
