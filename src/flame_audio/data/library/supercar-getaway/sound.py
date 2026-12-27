"""Get in and drive off: Door open, door shut, engine on, two stabs at the throttle, then up through the gears."""
from flame_audio import Sound

s = Sound("supercar-getaway", 17.0, space="outdoor")
s.car_door(0.5, kind="open")
s.car_door(2.2, kind="close")
s.start_engine(3.4, seconds=3.6, cylinders=10, turbo=0, idle=1000, lead=True)
s.rev(6.9, 2.6, blips=(0.1, 0.75), cylinders=10, lead=True)
s.drive(9.4, 7.6, speed=[[0, 0.0], [0.3, 0.03], [6.2, 0.85], [7.6, 0.72]], cylinders=10, redline=8300, idle=1000, turbo=0, lead=True)
s.save()
