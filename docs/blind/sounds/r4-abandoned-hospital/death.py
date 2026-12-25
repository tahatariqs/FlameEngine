"""It got you. For the black screen: teeth, a fall, and a heart monitor that stops."""
from flame_audio import Sound

s = Sound("death", 6.0, space="corridor", wet=0.6, loudness=-15, phones=0.9,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the player dies, screen black. Teeth and bone, the body drops, two last heartbeats, then the long tone of a heart monitor that fades away.")
s.bite(0.12, size=3, material="bone", swallow=False, name="teeth")
s.tear(0.42, 0.5, material="cloth", size=1.2, gain=-7, name="cloth")
s.layer("crunch", "fracture", 0.5, 0.5, gain=-6, material="bone", size=1.2, rate=26, rough=0.7, bus="impacts", why="ribs")
s.layer("body-floor", "strike", 1.25, 0.5, gain=-6, material="flesh", size=5, hard=0.3, bus="impacts", why="limp")
s.layer("body", "punch", 1.25, 0.5, gain=-2, power=1.2, size=3.5, bright=0.1, bus="impacts", why="you hit the floor")
for i, (t, g) in enumerate([(2.0, 0), (2.3, -5), (3.05, -3), (3.38, -9)]):
    s.layer(f"heart-{i}", "sub", t, 0.22, gain=[[0, g - 30], [0.012, g], [0.08, g - 4], [0.22, -50]], size=0.7, pitch=62, turn=0.3, chain=[{"fx": "lowpass", "hz": 230}], bus="impacts", why="your heart, slower")
s.layer("flatline", "osc", 3.7, 2.2, gain=[[0, -40], [0.02, -17], [1.2, -20], [2.2, -55]], pitch=988, shape="square", chain=[{"fx": "bandpass", "hz": 1300, "q": 0.6}], bus="abilities", why="a heart monitor nobody plugged in, dying with you")
s.level("teeth/sub", -8)
s.save()
