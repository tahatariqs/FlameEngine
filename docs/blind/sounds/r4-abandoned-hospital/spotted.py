"""Spotted: it has seen you. The chase starts now."""
from flame_audio import Sound

s = Sound("spotted", 2.8, space="corridor", space_size=1.4, loudness=-12, phones=0.8,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the monster at the end of the corridor sees you and shrieks. The chase starts now.")
TORN = {"fx": "distort", "drive": 8, "blend": 0.35}
s.layer("shriek", "voice", 0.06, 1.4, gain=1, say="scream", who="woman", power=1.0, chain=[{"fx": "speed", "rate": 0.86}, TORN], bus="creatures", why="it saw you")
s.layer("others", "voice", 0.06, 1.4, gain=0, say="scream", who="people", power=1.0, chain=[TORN], bus="creatures", why="more than one voice in it")
s.layer("strings", "osc", 0.05, 1.9, gain=[[0, -30], [1.3, 1], [1.45, -6], [1.9, -40]], pitch=[[0, 520], [1.35, 1760, "exp"], [1.9, 1800]], shape="saw", count=8, rough=0.07,
        chain=[{"fx": "highpass", "hz": 700}], bus="impacts", why="your neck hair going up")
s.layer("drop", "sub", 1.42, 1.1, gain=[[0, -3], [0.5, -9], [1.1, -40]], size=4, bus="impacts", why="your stomach drops")
s.save()
