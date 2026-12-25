"""Jumpscare: its face in yours. The hit is at 0.03 s, so play it the moment you show the monster."""
from flame_audio import Sound

s = Sound("jumpscare", 3.0, space="corridor", wet=0.6, loudness=-9, phones=1.0,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the fright itself. A torn scream right in your face, a metal blow and scraped strings, all at once and out of nothing. No build-up: the game plays it the instant the monster appears.")
hit = s.event("hit", 0.03)
TORN = {"fx": "distort", "drive": 9, "blend": 0.4}
s.impact(hit, size=4, material="metal", debris=False, gain=1, name="slam")
s.layer("strings", "osc", hit, 1.4, gain=[[0, 1], [0.3, -2], [0.9, -8], [1.4, -40]], pitch=[[0, 1850], [0.12, 2090], [1.4, 1900]], shape="saw", count=9, rough=0.09,
        chain=[{"fx": "highpass", "hz": 900}, {"fx": "distort", "drive": 10, "blend": 0.35}], bus="impacts", why="notes that hurt together, like violins scraped behind the bridge")
s.layer("strings-low", "osc", hit, 1.2, gain=[[0, -4], [0.4, -8], [1.2, -40]], pitch=[[0, 466], [1.2, 440]], shape="saw", count=7, rough=0.08, bus="impacts", why="the same clash lower down")
s.layer("scream", "voice", hit + 0.02, 1.35, gain=3, say="scream", who="woman", power=1.0, chain=[{"fx": "speed", "rate": 0.86}, TORN], bus="creatures", why="a person, once, a little too low and too long")
s.layer("others", "voice", hit + 0.02, 1.35, gain=3, say="scream", who="people", power=1.0, chain=[TORN], bus="creatures", why="and everyone else it took, out of the same mouth")
s.layer("tail", "warp", hit + 1.0, 1.9, gain=[[0, -30], [0.4, -15], [1.9, -45]], size=6, turn=-0.4, rough=0.3, why="it sinks back into the dark")
s.save()
