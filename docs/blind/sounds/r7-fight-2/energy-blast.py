"""Energy blast. Run `flame audio make energy-blast` after every change."""
from flame_audio import Sound

s = Sound("energy-blast", 2.9, space="outdoor", space_size=1.3, loudness=-12.5, phones=0.8,
          about="an energy blast out of two hands for an anime fighting game that makes people go omg: power gathers and tightens, a breath, all of it leaves at once, tears downward and roars away")
hit = s.event("hit", 0.75)

s.energy_blast(hit, mood="tech", size=6, charge=0.7, seconds=1.4)   # charge=0 if the game has a charging sound of its own
s.level("energy-blast/kick", 2)
s.level("energy-blast/cry", 2)
s.layer("second", "boom", hit + 0.085, 1.2, -5, size=5, hard=0.5, bright=0.4, rough=0.6, why="a second, deeper push: it does not stop")
s.layer("dive", "sub", hit + 0.02, 1.3, -6, size=6, pitch=75, turn=1.6, why="the floor drops away")
s.layer("fly", "whoosh", hit + 0.05, 1.3, -6, size=7, speed=1.6, peak=0.18, edge=0.3, pan=[[0, 0], [1.2, 0.5]], why="it tears away from the hands")
s.layer("sparks", "arc", hit + 0.25, 1.2, [[0, -12], [1.1, -21]], power=1.5, rate=[[0, 30], [1.1, 5]], size=1.5, why="what is left crackles in the air")
s.climax(hit)
s.save()
