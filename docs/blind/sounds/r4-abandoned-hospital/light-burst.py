"""A lamp bursts above you."""
from flame_audio import Sound

s = Sound("light-burst", 2.0, space="corridor", wet=0.7, loudness=-14,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a lamp bursts above the player: an electric snap, the glass goes, pieces fall on the tiles, the buzz dies.")
s.layer("zap", "zap", 0.02, 0.3, gain=-3, size=1.0, power=1.4, bright=0.8, bus="impacts", why="the current jumps")
s.layer("pop", "boom", 0.03, 0.3, gain=-5, size=0.7, hard=0.95, bright=0.6, bus="impacts", why="the tube implodes")
s.shatter(0.04, material="glass", size=1.0, gain=-3)
s.layer("dying", "mains", 0.1, 0.9, gain=[[0, -14], [0.9, -45]], pitch=[[0, 120], [0.9, 48]], rough=0.8, bright=0.6, bus="abilities", why="the buzz runs out")
s.save()
