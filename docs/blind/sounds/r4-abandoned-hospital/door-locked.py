"""Locked. The handle rattles and the door does not move."""
from flame_audio import Sound

s = Sound("door-locked", 1.0, space="corridor", wet=0.5, loudness=-18,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the player tries a locked door: the handle rattles, the bolt knocks in the frame, it does not open.")
for i, (t, g) in enumerate([(0.02, -2), (0.10, -8), (0.24, 0), (0.31, -9), (0.47, -1), (0.53, -10)]):
    s.layer(f"handle-{i}", "strike", t, 0.16, gain=[[0, g], [0.16, g - 30]], material="metal", size=0.25 * (1 + 0.1 * (i % 3)), hard=0.8, ring=0.08, bus="impacts", why="the handle")
for i, (t, g) in enumerate([(0.03, -4), (0.25, -1), (0.48, -2)]):
    s.layer(f"door-{i}", "punch", t, 0.2, gain=g, power=0.6, size=2.6, bright=0.2, bus="impacts", why="your shoulder against it")
    s.layer(f"frame-{i}", "strike", t, 0.2, gain=g, material="wood", size=4.5, hard=0.5, ring=0.1, bus="impacts", why="the door knocks in its frame")
s.save()
