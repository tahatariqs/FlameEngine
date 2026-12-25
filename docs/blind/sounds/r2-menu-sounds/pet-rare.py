"""Rare pet: the same hello, but it keeps climbing, turns to glass and glitters."""
from flame_audio import Sound

s = Sound("pet-rare", 2.2, about="ui sounds for a pet simulator: getting a rare pet", space="plate")

for i, pitch in enumerate([587.33, 739.99, 880.0, 1174.66, 1479.98]):
    s.layer(f"climb/{i + 1}", "blip", 0.02 + 0.085 * i, 0.6, gain=-11 + i, tune="one", pitch=pitch, bright=0.3 + 0.05 * i,
            ring=0.3, material="glass", pan=-0.3 + 0.15 * i, why="starts like the common one, then goes on")
top = s.event("top", 0.46)
for name, pitch, gain in [("low", 293.66, -13), ("mid", 440.0, -14), ("third", 739.99, -16), ("high", 1174.66, -17)]:
    s.layer(f"chord/{name}", "osc", top, 1.3, gain=[[0, -60], [0.015, gain], [0.4, gain - 6], [1.3, -60]], pitch=pitch,
            shape="triangle", count=3, rough=0.004, why="a warm D chord to land on")
s.layer("floor", "osc", top, 0.5, gain=[[0, -60], [0.008, -13], [0.5, -55]], pitch=146.83, shape="triangle", why="worth something")
s.burst(top, mood="holy", size=1.2, gain=-10)
s.feel("burst", shorter=0.4)
s.sparkle(top + 0.05, 1.2, turn=0.4, ring=0.35, gain=-11)

s.save()
