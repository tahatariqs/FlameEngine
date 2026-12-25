"""Somewhere in the building it calls."""
from flame_audio import Sound

s = Sound("creature-call", 5.5, space="corridor", space_size=1.6, wet=0.9, loudness=-20, phones=0.6,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: far away in the building a child seems to be crying, and then it turns into a growl. It echoes down empty corridors.")
FAR = [{"fx": "distance", "studs": 45, "place": "corridor"}]
s.layer("crying", "voice", 0.1, 2.3, gain=[[0, 0], [1.5, -2], [2.3, -30]], say="noooo", who="kid", power=0.5, breath=0.4, chain=[{"fx": "speed", "rate": [[0, 0.92], [1.5, 0.86], [2.6, 0.8]]}] + FAR, pan=-0.4, bus="creatures", why="somebody small is crying, two floors away")
s.layer("not-a-person", "roar", 2.6, 1.3, gain=[[0, -30], [0.3, -4], [0.8, -7], [1.3, -45]], who="demon", size=2.0, scream=0.4, rough=1.0, breath=0.3, chain=FAR, pan=-0.4, bus="creatures", why="and then it is not somebody")
s.save()
