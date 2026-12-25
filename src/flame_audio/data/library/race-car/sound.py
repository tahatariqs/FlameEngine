"""Race car: Off the line, up through the gears, a drift, a bang from the exhaust, then the nitro lights."""
from flame_audio import Sound

s = Sound("race-car", 8.0, space="outdoor")
drift, nitro = s.event("drift", 3.9), s.event("nitro", 5.6)
s.drive(0, 8, speed=[[0, 0.02], [1.3, 0.34], [2.6, 0.62], [3.8, 0.84], [4.9, 0.5], [5.55, 0.62], [7.2, 0.97], [8, 1]], turbo=0.9, gain=[[0, -9], [1.2, -5], [3.8, -3], [5.5, -5], [5.8, 0], [8, 0]])
s.climax(nitro, lead=3)
s.skid(drift, 1.2, gain=-3, pan=[[0, -0.5], [1.2, 0.5]])
s.backfire(drift + 0.05, 3, gain=-5)
s.nitro(nitro, 2.3, gain=3)
s.whoosh(7.2, size=4, speed=2.4, gain=-3, pan=0.7)
s.save()
