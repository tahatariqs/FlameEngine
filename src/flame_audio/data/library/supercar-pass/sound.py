"""A supercar races past: It climbs from far away, screams beside you, drops in pitch and is gone, with one gear change behind it."""
from flame_audio import Sound

s = Sound("supercar-pass", 5.0, space="outdoor")
s.car_pass(2.3, speed=60, near=6, seconds=4.4, cylinders=10)
s.save()
