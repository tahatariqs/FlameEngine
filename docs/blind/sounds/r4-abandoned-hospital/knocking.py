"""Three slow knocks. From the inside."""
from flame_audio import Sound

s = Sound("knocking", 3.2, space="corridor", space_size=1.4, wet=1.1, loudness=-18, phones=0.8,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: three slow heavy knocks on the inside of a door in a room that is empty. The last one is late and the hardest.")
for i, (t, g) in enumerate([(0.03, -5), (0.78, -4), (1.85, 0)]):
    s.layer(f"knock-{i}", "strike", t, 0.3, gain=g, material="wood", size=1.5, hard=0.75, ring=0.4, bus="impacts", why="knuckles on a door")
    s.layer(f"panel-{i}", "strike", t + 0.002, 0.35, gain=g - 5, material="wood", size=3.4, hard=0.5, ring=0.4, bus="impacts", why="the door panel answers")
    s.layer(f"latch-{i}", "strike", t + 0.03, 0.1, gain=g - 17, material="steel", size=0.5, hard=0.5, ring=0.1, bus="impacts", why="the lock rattles a little")
s.layer("nails", "scrape", 2.3, 0.75, gain=[[0, -36], [0.2, -10], [0.6, -14], [0.75, -45]], material="wood", size=0.6, speed=0.7, rough=0.9, bus="impacts", why="and then it slides its nails down the door")
s.save()
