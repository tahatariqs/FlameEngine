"""The person said: "make my guy do a crazy meteor punch". One leap, one long hang, one blow. Everything before the hit is slow so that the hit is not."""
from flame_motion import Move

m = Move("meteor-fist", title="Meteor fist", stance="fight", about="make my guy do a crazy meteor punch")
m.charge(0.35, 0.75, way="low", power=1.4)                 # he gathers, trembling more and more
m.slam(2.45, height=9, forward=7, way="fist", power=1.8, hang=0.26)   # up fast, still in the air, then straight down
m.feel(bigger=0.7, heavier=0.5)
m.look(3.2, up=6, seconds=0.35)                            # after the blow the head comes up first
m.camera([(0, (6, 3.4, 9), (0, 3, 0), 46), (1.5, (6.5, 2.2, 10), (0, 3.2, 0), 50), (2.1, (7.5, 1.2, 14), (0, 8.5, 4), 58), (2.45, (5.5, 1.6, 13), (0, 1.6, 7), 44), (3.6, (4.6, 2.6, 12.5), (0, 2.4, 7), 40)])
m.save()
