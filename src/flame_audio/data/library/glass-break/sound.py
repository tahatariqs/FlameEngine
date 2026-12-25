"""Glass break: A pane goes, and the pieces keep falling."""
from flame_audio import Sound

s = Sound("glass-break", 2.4, space="room")
s.shatter(0.05, "glass", size=2.6)
s.layer("frame", "strike", 0.05, 0.3, -11, material="wood", size=2.2, hard=0.6, why="the frame takes the hit", bus="destruction")
s.debris(0.5, 1.4, material="glass", size=0.6, gain=-11)
s.save()
