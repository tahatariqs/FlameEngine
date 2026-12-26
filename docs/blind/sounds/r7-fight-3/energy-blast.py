"""Energy blast. Run `flame audio make energy-blast` after every change."""
from flame_audio import Sound

s = Sound('energy-blast', 2.4, about='a energy blast, hits HARD', space="outdoor")
hit = s.event("hit", 0.65)
s.energy_blast(hit, mood="tech", size=7, charge=0.6, seconds=1.3)
s.level("energy-blast/crack", -2)
s.level("energy-blast/kick", 2)
s.level("energy-blast/light", 4)
s.level("energy-blast/stream", 3)
s.electricity(hit + 0.35, 0.9, size=2, gain=[[0, -12], [0.9, -26]])               # what is left of it crawls away
s.climax(hit)
s.save()
