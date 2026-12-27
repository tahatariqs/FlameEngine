"""Supercar starts: The starter labours, it catches with a bark, howls once and settles."""
from flame_audio import Sound

s = Sound("supercar-start", 4.0, space="outdoor")
s.start_engine(0.1, seconds=3.9, cylinders=10, turbo=0, idle=1000, size=1.2, lead=True)
s.save()
