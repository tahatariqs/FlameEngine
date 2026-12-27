"""A spell with a story: reach into the sky, hold it there until it hurts, then throw it into the ground."""
from flame_motion import Move

m = Move("storm-call", stance="mage", title="Storm call", about="wizard calls lightning from the sky and slams it down")
m.charge(0.5, 1.0, way="sky", power=1.5)
m.cast(2.05, way="slam", charge=0.0, hold=0.55, power=1.6)
m.feel(bigger=0.6, heavier=0.4)
m.mark("strike", "cast")                                   # where Flame FX hangs its lightning and Flame Audio its thunder
m.save()
