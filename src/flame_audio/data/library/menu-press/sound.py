"""Menu press: A soft press that answers."""
from flame_audio import Sound

s = Sound("menu-press", 0.3, space="none")
s.button(0.02, "press")
s.save()
