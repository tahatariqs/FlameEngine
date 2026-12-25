"""An old sheet of paper."""
from flame_audio import Sound

s = Sound("note-pickup", 0.9, space="none", loudness=-23,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the player picks up and unfolds an old patient note: dry paper crackling.")
SOFT = [{"fx": "eq", "hz": 3600, "gain": -5, "q": 0.7}, {"fx": "lowpass", "hz": 7000}]
s.layer("lift", "tear", 0.02, 0.3, gain=[[0, -20], [0.06, -3], [0.3, -30]], material="paper", size=0.3, speed=0.5, rough=1.0, chain=[{"fx": "tremolo", "rate": 17, "depth": 0.9, "shape": "random"}] + SOFT, bus="interface", why="lifted, it crackles")
s.layer("unfold", "tear", 0.4, 0.42, gain=[[0, -20], [0.05, 0], [0.2, -7], [0.28, -2], [0.42, -34]], material="paper", size=0.45, speed=0.6, rough=1.0, chain=[{"fx": "tremolo", "rate": 21, "depth": 0.9, "shape": "random"}] + SOFT, bus="interface", why="it unfolds, dry and stiff")
s.layer("sheet", "cloth", 0.42, 0.35, gain=-9, size=0.35, speed=3, bright=1.0, chain=[{"fx": "highpass", "hz": 700}], bus="interface", why="the sheet moves the air")
s.save()
