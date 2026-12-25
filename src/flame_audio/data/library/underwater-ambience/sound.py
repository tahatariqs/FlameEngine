"""Under water: Pressure in the ears, bubbles going up, something very large very far away. It loops."""
from flame_audio import Sound

s = Sound("underwater-ambience", 18.0, space="tight", loop=True)
s.underwater(0, 18, size=3)
s.layer("call", "osc", 8.0, 2.8, -24, pitch=[[0, 74], [1.3, 118, "smooth"], [2.8, 46, "smooth"]], count=4, rough=0.006, send=1.3, fade=(0.8, 1.0), pan=0.5, why="something very large, very far", bus="ambience")
s.save()
