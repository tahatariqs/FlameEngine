"""A door slams shut. By itself."""
from flame_audio import Sound

s = Sound("door-slam", 2.4, space="corridor", space_size=1.6, wet=1.3, loudness=-13, phones=0.9,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a heavy door slams shut by itself and the whole corridor answers.")
s.layer("weight", "punch", 0.03, 0.3, gain=0, power=1.5, size=4, bright=0.4, bus="impacts", why="the air in the frame is pushed out")
s.layer("door", "strike", 0.03, 0.3, gain=0, material="wood", size=6, hard=0.6, ring=0.1, bus="impacts", why="the whole door lands in its frame")
s.layer("latch", "strike", 0.08, 0.2, gain=-8, material="metal", size=0.6, hard=0.9, ring=0.1, bus="impacts", why="the lock falls in")
for i, (t, g) in enumerate([(0.16, -13), (0.215, -16), (0.262, -20)]):
    s.layer(f"rattle-{i}", "strike", t, 0.15, gain=g, material="glass", size=0.8, hard=0.5, ring=0.12, bus="impacts", why="the little window shakes")
s.save()
