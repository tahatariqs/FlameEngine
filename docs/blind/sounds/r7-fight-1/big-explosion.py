"""Big explosion: the air is pulled in, nothing, then everything at once, and rocks landing for seconds after."""
from flame_audio import Sound

ASK = "make me some cool fight sounds. like ... a big explosion ... make them hit HARD i want ppl to go omg"
s = Sound("big-explosion", 6.0, space="canyon", phones=0.8, tilt=0.3, loudness=-14, about="One huge explosion for an anime fighting game. " + ASK)
blast = s.event("blast", 0.4)
s.layer("breath", "suck", blast - 0.38, 0.3, -9, size=7, why="the air goes first", bus="movement")
s.hush(blast - 0.09, 0.09)
s.explosion(blast, size=9, debris="concrete", end=blast + 5.3)
s.level("explosion/front", 5)          # the first edge has to stand above the fire behind it
s.level("explosion/torn", 5)
s.level("explosion/real", 3)
s.level("explosion/real-fire", 4)
s.level("explosion/second", -2)
s.level("explosion/real-debris", -12)  # an even stream of small pieces is heard as rain
s.level("explosion/debris", -3)
s.level("explosion/roll", 0)
s.layer("slap", "crack", blast, 0.35, -2, size=5, hard=1.0, bright=0.6, why="the shock hits you in the face", bus="impacts")
s.layer("drop", "sub", blast + 0.01, 2.2, -5, size=9, pitch=70, turn=1.6, why="the floor falls away", bus="impacts")
s.boulders(blast + 0.9, 2.4, count=5, size=6, gain=-2)
s.layer("last", "drop", blast + 3.7, 0.9, -16, material="stone", floor="stone", size=2, pan=-0.5, why="one stone that took its time", bus="destruction")
s.climax(blast)
s.save()
