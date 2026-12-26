"""Sword swing. Run `flame audio make sword-swing` after every change."""
from flame_audio import Sound

s = Sound("sword-swing", 1.3, space="outdoor", loudness=-12.5, phones=0.8,
          about="a sword swing for an anime fighting game that makes people go omg: a big fast blade splits the air, steel sings, the cut flies off")
hit = s.event("hit", 0.26)

s.slash(hit, size=3, pan=[[-0.2, -0.45], [0.0, 0.0], [0.35, 0.45]])
s.level("slash/ring", 7)
s.level("slash/arm", 3)
s.level("slash/wake", 2)
s.layer("edge", "whoosh", hit - 0.13, 0.26, -8, size=0.9, speed=5, peak=0.5, edge=1.0, why="the thin edge, much faster than the arm")
s.layer("weight", "whoosh", hit - 0.16, 0.42, -2, size=6, speed=4, peak=0.42, edge=0.1, why="a big blade moves a lot of air")
s.draw(hit + 0.02, size=2.2, ring=1.0, gain=-5, pan=0.15, name="sing")   # the steel sings as it stops: shing
s.layer("split", "crack", hit, 0.10, -13, size=1.0, hard=0.8, bright=0.7, why="the air breaks at the fastest point")
s.climax(hit)
s.save()
