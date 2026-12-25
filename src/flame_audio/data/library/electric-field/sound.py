"""Electric field: Current crawling over something, uneven and alive. It loops."""
from flame_audio import Sound

s = Sound("electric-field", 6.0, space="tight", loop=True)
s.layer("field/hum", "osc", 0, 6.0, -19, pitch=100, shape="saw", count=3, rough=0.004, chain=[{"fx": "bandpass", "hz": 420, "q": 0.7}], why="it is switched on")
s.electricity(0, 6.0, power=0.9, size=1.0, rate=[[0, 6], [0.9, 22], [1.4, 3], [2.6, 18], [3.1, 2], [4.2, 26], [4.8, 4], [6, 6]], gain=-3)
s.save()
