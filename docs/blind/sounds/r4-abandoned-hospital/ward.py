"""The corridors at night. A loop: nearly nothing, but the nothing is not quite empty."""
from flame_audio import Sound

s = Sound("ward", 48.0, space="corridor", loop=True, loudness=-30, width=1.3,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the air of the empty hospital corridors, a loop that is always there. Nearly nothing: ducts, a far lamp, the building settling. No scares in it, because those come from other sounds and must not repeat.")
s.layer("air", "hiss", 0, 48, gain=[[0, -13], [20, -14], [34, -12], [48, -13]], slope=-4, chain=[{"fx": "highpass", "hz": 130}, {"fx": "lowpass", "hz": 400}], bus="ambience", why="air in empty ducts")
s.layer("whistle", "wind", 0, 48, gain=[[0, -30], [8, -14], [14, -30], [25, -30], [32, -13], [40, -30], [48, -30]], speed=0.3, gust=0.1, howl=0.9, bright=0.2, chain=[{"fx": "highpass", "hz": 220}, {"fx": "lowpass", "hz": 1600}], pan=0.4, bus="ambience", why="a draught under some door")
s.layer("deep", "rumble", 0, 48, gain=[[0, -27], [14, -22], [24, -30], [38, -23], [48, -27]], size=4, rough=0.02, rate=0.2, bus="ambience", why="the building, underneath")
s.layer("lamp", "mains", 0, 48, gain=[[0, -20], [11.0, -20], [11.1, -60], [11.5, -19], [30.2, -21], [30.3, -60], [33.0, -60], [33.1, -19], [48, -20]], pitch=120, rough=0.15, bright=0.2, chain=[{"fx": "highpass", "hz": 80}, {"fx": "lowpass", "hz": 1100}], pan=-0.5, bus="ambience", why="a lamp far away that goes out and comes back")
for i, (t, p, g) in enumerate([(6.2, 0.7, -17), (19.4, -0.8, -14), (28.9, 0.4, -18), (41.7, -0.3, -16)]):
    s.layer(f"pipe-{i}", "strike", t, 1.6, gain=g, material="metal", size=2.6 + i * 0.4, hard=0.2, ring=0.6, pan=p, send=1.4, bus="ambience", why="a pipe cools down")
s.save()
