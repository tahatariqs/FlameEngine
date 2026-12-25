"""You found a key."""
from flame_audio import Sound

s = Sound("item-pickup", 0.7, space="none", loudness=-21,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the player picks up a bunch of keys: small real metal jangling in the hand, not a happy game jingle.")
s.layer("keys", "loot", 0.012, 0.45, gain=[[0, 0], [0.15, -3], [0.45, -24]], count=6, size=0.6, material="steel", chain=[{"fx": "eq", "hz": 5200, "gain": -5, "q": 0.7}], bus="interface", why="keys against each other")
s.layer("grip", "strike", 0.34, 0.1, gain=-6, material="cloth", size=0.8, hard=0.5, bus="interface", why="the hand closes")
s.save()
