"""Wind: Open air that breathes, with a howl far behind it. It loops."""
from flame_audio import Sound

s = Sound("wind-loop", 16.0, space="outdoor", loop=True)
s.wind(0, 16, speed=1.4, howl=0.35)
s.save()
