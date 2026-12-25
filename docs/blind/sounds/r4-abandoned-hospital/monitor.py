"""A heart monitor in an empty room. It finds a pulse, and loses it."""
from flame_audio import Sound

s = Sound("monitor", 7.0, space="room", wet=0.7, loudness=-22,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a heart monitor that is not plugged in starts to beep in an empty room, faster and faster, and then the long flat tone.")
CH = [{"fx": "bandpass", "hz": 1300, "q": 0.6}]
for i, t in enumerate([0.05, 0.95, 1.8, 2.5, 3.05, 3.45, 3.75, 3.98]):
    s.layer(f"beep-{i}", "osc", t, 0.12, gain=[[0, -40], [0.006, -5], [0.1, -6], [0.12, -40]], pitch=988, shape="square", chain=CH, bus="abilities", why="a pulse")
s.layer("flat", "osc", 4.25, 2.6, gain=[[0, -40], [0.006, -6], [1.7, -7], [2.55, -30], [2.6, -50]], pitch=988, shape="square", chain=CH, bus="abilities", why="gone")
s.save()
