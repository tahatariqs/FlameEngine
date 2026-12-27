"""Get in and drive off: Door open, door shut, engine on, two stabs at the throttle, up through the gears, off the gas with a crackle, and on again."""
from flame_audio import Sound

s = Sound("supercar-getaway", 21.5, space="outdoor")
s.car_door(0.5, kind="open")
s.car_door(2.2, kind="close")
s.start_engine(3.4, seconds=3.6, cylinders=10, turbo=0, idle=1000, lead=True)
s.rev(6.9, 2.6, blips=(0.1, 0.75), cylinders=10, lead=True)
s.drive(9.4, 11.6, speed=[[0, 0], [0.25, 0.02], [1.2, 0.17], [2.6, 0.36], [4.6, 0.55], [6.6, 0.69], [8.2, 0.42], [8.6, 0.42], [11.6, 0.64]], cylinders=10, redline=8300, idle=1000, turbo=0, lead=True)
s.save()
