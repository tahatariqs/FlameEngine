"""Something metal falls over, somewhere. You are alone here, right?"""
from flame_audio import Sound

s = Sound("metal-fall", 3.0, space="corridor", space_size=1.8, wet=1.3, loudness=-19,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: somewhere else in the building a steel tray with instruments falls on tiles and settles. Nobody should be there.")
FAR = [{"fx": "highpass", "hz": 260}, {"fx": "distance", "studs": 35, "place": "corridor"}]
s.layer("tools", "loot", 0.03, 1.1, gain=0, count=22, size=0.8, material="steel", chain=FAR, bus="impacts", why="scissors and clamps all over the floor")
for i, (t, g) in enumerate([(0.03, 2), (0.33, -4), (0.53, -7), (0.66, -10), (0.74, -13)]):
    s.layer(f"tray-{i}", "strike", t, 0.4, gain=g, material="armor", size=1.3 + i * 0.2, hard=1.0, ring=0.25, chain=FAR, bus="impacts", why="the tray, dancing until it lies still")
s.layer("one-rolls", "roll", 1.05, 1.0, gain=[[0, -12], [1.0, -40]], material="steel", size=0.4, speed=1.4, chain=FAR, bus="impacts", why="one of them rolls away")
s.save()
