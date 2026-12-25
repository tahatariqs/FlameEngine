"""A small fright: a shadow crossed the corridor. Did you see that?"""
from flame_audio import Sound

s = Sound("stinger", 3.6, space="hall", loudness=-15, phones=0.7,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a small fright, not the big one. Something crosses the end of the corridor and is gone. A low piano-like cluster and one thin scraped string.")
hit = s.event("hit", 0.04)
for i, hz in enumerate([73.4, 77.8, 110, 116.5]):
    s.layer(f"piano-{i}", "modal", hit + i * 0.004, 2.6, gain=-6, modes=[hz, hz * 2.005, hz * 3.02, hz * 4.05, hz * 5.1, hz * 7.2], rings=[2.2, 1.6, 1.1, 0.8, 0.5, 0.3], gains=[1, 0.8, 0.6, 0.45, 0.3, 0.2], bus="impacts", why="a fist on the low keys")
s.layer("string", "osc", hit, 2.4, gain=[[0, -26], [0.08, -14], [0.9, -20], [2.4, -50]], pitch=[[0, 2217], [2.4, 2093]], shape="saw", count=5, rough=0.05, chain=[{"fx": "highpass", "hz": 1500}, {"fx": "lowpass", "hz": 7000}], bus="impacts", why="one bow, too high")
s.whoosh(hit + 0.25, size=1.6, speed=2.2, gain=-7, pan=[[0, -0.8], [0.6, 0.8]], name="passing")
s.save()
