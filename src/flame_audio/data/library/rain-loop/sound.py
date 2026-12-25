"""Rain: Steady rain close by, more of it farther off, water running somewhere."""
from flame_audio import Sound

s = Sound("rain-loop", 16.0, space="outdoor", loop=True)
s.layer("sheet", "rain", 0, 16, -4, size=1.6, loop=True, why="rain on everything", bus="ambience")
s.layer("near", "drops", 0, 16, -13, size=0.7, rate=7, loop=True, why="drops close to you", bus="ambience")
s.layer("gutter", "stream", 0, 16, -19, size=0.5, loop=True, pan=0.5, why="water finding its way", bus="ambience")
s.save()
