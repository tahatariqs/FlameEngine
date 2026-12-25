"""Car crash: Tyres scream, two tons stop, sheet metal folds, the windows go, and one hubcap takes its time."""
from flame_audio import Sound

s = Sound("car-crash", 4.2, space="outdoor")
hit = s.event("crash", 1.0)
s.skid(0.15, 0.84, gain=-4)
s.crash(hit, size=3.2)
s.grind(hit + 0.35, 0.6, gain=-10, pan=0.3)
s.layer("hubcap", "strike", hit + 1.5, 0.5, -17, material="steel", size=0.9, hard=0.5, ring=0.35, pan=-0.6, why="a hubcap lands", bus="destruction")
s.layer("hubcap/rolls", "roll", hit + 1.65, 1.3, [[0, -20], [1.3, -34]], material="metal", size=0.8, speed=1.6, pan=[[0, -0.6], [1.3, -0.9]], why="and rolls away", bus="destruction")
s.save()
