"""A three hit combo with the big one last. The gaps grow (0.38, then 0.75), so the third blow has room to be waited for."""
from flame_motion import Move

m = Move("moon-blade-combo", weapon="sword", title="Moon blade combo", about="3 hit sword combo, last hit super strong")
m.slash(0.55, "down", power=0.9)
m.slash(0.93, "back", power=0.9, step=False)               # out of where the first cut ended: no wind-up from nowhere
m.spin_slash(1.55, turns=1)
m.slash(2.35, "over", power=1.7, charge=0.16)              # held at the top for a moment
m.feel(bigger=0.55, heavier=0.25, snappier=0.4)
m.save()
