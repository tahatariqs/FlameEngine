"""Sword swing: A real blade through air: the swing, a thin ring, a clean end."""
from flame_audio import Sound

s = Sound("sword-swing", 0.8, space="outdoor")
s.slash(0.22, size=1.6)
s.layer("sleeve", "cloth", 0.12, 0.3, -18, size=0.6, speed=2, why="the arm behind it", bus="movement")
s.save()
