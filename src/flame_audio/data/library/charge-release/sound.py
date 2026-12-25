"""Release: The held power let go in one instant."""
from flame_audio import Sound

s = Sound("charge-release", 1.8, space="outdoor")
s.burst(0.05, mood="electric", size=5, power=1.5)
s.punch(0.05, power=1.8, size=2.2, gain=-3)
s.whoosh(0.2, size=4, speed=2.2, gain=-5)
s.layer("after", "arc", 0.25, 0.9, -15, rate=[[0, 24], [0.9, 2]], size=0.8, why="what is left crawls away")
s.save()
