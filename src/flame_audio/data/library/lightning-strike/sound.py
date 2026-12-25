"""Lightning strike: A near strike: a rip, a crack, the sky rolling away."""
from flame_audio import Sound

s = Sound("lightning-strike", 3.6, space="outdoor")
strike = s.event("strike", 0.2)
s.electricity(strike - 0.14, 0.14, power=1.6, size=1, rate=60, gain=-8)
s.lightning(strike, size=4, height=160)
s.debris(strike + 0.2, 1.0, material="stone", size=0.8, gain=-13)
s.save()
