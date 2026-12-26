"""Sword swing. Run `flame audio make sword-swing` after every change."""
from flame_audio import Sound

s = Sound('sword-swing', 1.2, about='a sword swing, hits HARD', space="outdoor")
hit = s.event("hit", 0.3)
s.slash(hit, size=2.0, pan=[[-0.25, -0.45], [0.0, 0.0], [0.3, 0.45]])
s.level("slash/wake", 1)        # the air it throws off: that is the weight
s.level("slash/ring", 7)        # steel, not a stick
s.level("slash/arm", 4)
s.climax(hit)
s.save()
