"""Abandoned ward: A light that will not die, air in the ducts, something that moves by itself two floors away. It loops."""
from flame_audio import Sound

s = Sound("horror-ambience", 24.0, space="corridor", loop=True)
s.ambience("hospital", 0, 24)
s.save()
