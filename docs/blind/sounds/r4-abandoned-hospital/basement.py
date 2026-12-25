"""The basement and the morgue. A loop: wet, deep, close."""
from flame_audio import Sound

s = Sound("basement", 44.0, space="tunnel", loop=True, loudness=-28, width=1.3,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the basement and the morgue under the hospital, a loop. Water drips at uneven times, a cooling machine breathes in the wall, deep pressure.")
s.layer("pressure", "rumble", 0, 44, gain=[[0, -19], [12, -15], [23, -21], [35, -16], [44, -19]], size=6, rough=0.02, rate=0.2, bus="ambience", why="weight above your head")
s.layer("air", "hiss", 0, 44, gain=[[0, -12], [15, -8], [30, -13], [44, -12]], slope=-6, chain=[{"fx": "highpass", "hz": 50}, {"fx": "lowpass", "hz": [[0, 420], [15, 600], [30, 380], [44, 420]]}], bus="ambience", why="thick air that does not move")
s.layer("draught", "wind", 0, 44, gain=[[0, -30], [7, -20], [13, -32], [26, -32], [33, -19], [40, -30], [44, -30]], speed=0.3, gust=0.1, howl=1.0, bright=0.1, chain=[{"fx": "highpass", "hz": 180}], pan=-0.3, bus="ambience", why="a draught under a door")
s.layer("cooler", "mains", 0, 44, gain=[[0, -21], [16, -21], [16.3, -60], [30.8, -60], [31.2, -21], [44, -21]], pitch=100, rough=0.25, bright=0.15, pan=0.5, chain=[{"fx": "lowpass", "hz": 700}], bus="ambience", why="the cooling of the morgue switches off, and on again")
s.layer("cooler-off", "strike", 16.2, 0.8, gain=-22, material="metal", size=4, hard=0.3, ring=0.2, pan=0.5, send=1.0, bus="ambience", why="it shudders and stops")
s.layer("cooler-on", "strike", 31.0, 0.8, gain=-21, material="metal", size=4.4, hard=0.35, ring=0.2, pan=0.5, send=1.0, bus="ambience", why="and starts again")
for i, (t, p, g) in enumerate([(1.8, -0.6, -11), (4.1, -0.6, -13), (5.2, -0.6, -12), (9.7, 0.8, -15), (13.3, -0.6, -11), (16.9, -0.6, -12), (20.4, 0.8, -14), (24.0, -0.6, -10), (25.1, -0.6, -14), (31.6, 0.8, -15), (34.8, -0.6, -11), (38.9, -0.6, -12), (41.3, 0.8, -16)]):
    s.layer(f"drip-{i}", "drops", t, 0.6, gain=g, size=0.3 + (i % 3) * 0.08, rate=0, pan=p, send=1.5, bus="ambience", why="water comes through the ceiling")
s.layer("chain", "strike", 27.4, 1.2, gain=-24, material="steel", size=0.8, hard=0.3, ring=0.7, pan=-0.9, send=1.5, bus="ambience", why="a hook that still swings")
s.save()
