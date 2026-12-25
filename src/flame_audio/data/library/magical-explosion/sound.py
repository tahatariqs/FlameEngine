"""Magical explosion: A blast of light instead of fire: it blooms, rings and falls as glitter."""
from flame_audio import Sound

s = Sound("magical-explosion", 3.4, space="hall")
blast = s.event("blast", 0.5)
s.charge(0.0, blast, mood="arcane", size=4, gain=-8)
s.burst(blast, mood="arcane", size=6, power=1.4)
s.impact(blast, size=4, debris=False, gain=-7)
s.whoosh(blast + 0.12, size=5, speed=1.2, gain=-9)
s.sparkle(blast + 0.35, 2.0, turn=-0.5, ring=0.5, gain=-10)
s.save()
