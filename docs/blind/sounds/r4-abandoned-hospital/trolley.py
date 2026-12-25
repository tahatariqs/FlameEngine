"""A hospital bed rolls down the corridor. Nobody pushes it."""
from flame_audio import Sound

s = Sound("trolley", 5.0, space="corridor", space_size=1.6, wet=1.0, loudness=-20,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a hospital bed on wheels rolls slowly along the corridor by itself: rattling frame, one squeaking wheel, it bumps into a wall and stops.")
s.layer("wheels", "roll", 0.05, 3.8, chain=[{"fx": "highpass", "hz": 130}], gain=[[0, -30], [0.7, -9], [3.0, -10], [3.8, -20]], material="rubber", size=1.4, speed=[[0, 0.5], [1, 1.3], [3.8, 0.6]], bus="impacts", why="rubber wheels on tiles")
s.layer("frame", "rubble", 0.2, 3.5, gain=[[0, -26], [0.8, -11], [3.5, -17]], material="steel", size=0.5, rate=[[0, 4], [1, 9], [3.5, 3]], hard=0.4, bus="impacts", why="the rails rattle")
t, gap = 0.45, 0.6
for i, gap in enumerate([0.55, 0.47, 0.43, 0.42, 0.45, 0.5, 0.6]):
    s.layer(f"squeak-{i}", "scrape", t, 0.28, gain=[[0, -40], [0.06, 2], [0.18, 0], [0.28, -40]], material="metal", size=0.3, speed=0.8, rough=0.4,
            chain=[{"fx": "bandpass", "hz": [[0, 1900], [0.14, 2700 + (i % 3) * 120], [0.28, 2200]], "q": 7}], bus="impacts", why="one wheel needs oil")
    t += gap
s.layer("bump", "strike", 3.88, 0.7, gain=[[0, -4], [0.7, -45]], material="armor", size=3.2, hard=0.7, ring=0.25, bus="impacts", why="it hits the wall")
s.layer("bump-low", "strike", 3.88, 0.4, gain=-5, material="concrete", size=3, hard=0.3, bus="impacts", why="the wall")
s.save()
