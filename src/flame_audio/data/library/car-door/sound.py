"""Car door: Handle, latch, the seal lets go; then it falls shut, heavy and dull."""
from flame_audio import Sound

s = Sound("car-door", 2.6, space="outdoor")
s.car_door(0.3, kind="open")
s.car_door(1.6, kind="close")
s.save()
