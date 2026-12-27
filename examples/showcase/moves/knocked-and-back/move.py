"""The other side of a fight: hit in the body, hit in the head, off the feet, and up again angry."""
from flame_motion import Move

m = Move("knocked-and-back", stance="fight", title="Knocked down and back up", about="enemy gets beaten up then stands back up")
m.hurt(0.2, "body", power=0.9)
m.hurt(0.85, "head", power=1.0, side="right")
m.knock_down(1.6, power=1.2, stay=0.7)
m.get_up(3.3, seconds=1.2)
m.feel(bigger=0.3)
m.save()
