"""One step of the thing: a heavy bare foot, then the other leg dragged after it."""
from flame_audio import Sound

s = Sound("creature-step", 1.2, space="corridor", wet=0.9, loudness=-17, phones=0.9,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: one limping step of the monster: a heavy bare foot on tiles, then the other leg dragged behind it.")
s.layer("foot", "punch", 0.02, 0.3, gain=0, power=0.8, size=2.8, bright=0.12, bus="creatures", why="bare, heavy")
s.layer("slap", "strike", 0.022, 0.12, gain=-5, material="flesh", size=1.4, hard=0.6, ring=0.2, bus="creatures", why="skin on tile")
s.layer("weight", "sub", 0.025, 0.35, gain=[[0, -6], [0.1, -10], [0.35, -45]], size=1.4, pitch=66, bus="creatures", why="the floor feels it")
s.layer("nails", "strike", 0.075, 0.1, gain=-15, material="bone", size=0.25, hard=0.8, ring=0.2, bus="creatures", why="nails on tile")
s.layer("drag", "scrape", 0.4, 0.6, gain=[[0, -34], [0.16, -7], [0.36, -10], [0.6, -45]], material="cloth", size=2.5, speed=0.8, rough=0.7, bus="creatures", why="the leg that does not work")
s.layer("drag-bone", "scrape", 0.42, 0.5, gain=[[0, -34], [0.14, -10], [0.5, -45]], material="bone", size=1.2, speed=0.6, rough=0.9, bus="creatures", why="bone along the floor")
s.save()
