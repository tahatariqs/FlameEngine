"""Sword swing: a big blade ripped through the air, the edge splits it, the cut hangs for a moment and the steel sings."""
from flame_audio import Sound

ASK = "make me some cool fight sounds. like ... a sword swing ... make them hit HARD i want ppl to go omg"
s = Sound("sword-hit", 1.4, space="outdoor", phones=0.8, loudness=-14, about="One big, fast anime sword swing for a fighting game. " + ASK)
cut = s.event("cut", 0.22)
s.slash(cut, size=2.2)
s.level("slash/real", 2)
s.layer("arc", "crescent", cut - 0.03, 1.0, -7, size=2.4, ring=0.6, turn=-0.8, pan=[[0, -0.35], [0.5, 0.4]], why="the cut stays in the air and flies off", bus="weapons")
s.layer("edge", "blade", cut + 0.1, 1.0, -15, size=1.4, hard=0.9, ring=1.2, pan=0.2, why="good steel, still singing", bus="weapons")
s.layer("push", "sub", cut, 0.35, -9, size=2, pitch=85, turn=1.2, why="you feel how fast it was", bus="weapons")
s.layer("split", "crack", cut + 0.005, 0.15, -9, size=1, hard=0.9, bright=0.8, why="the edge splits the air", bus="weapons")
s.climax(cut)
s.save()
