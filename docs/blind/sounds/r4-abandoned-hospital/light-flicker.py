"""A tube light fails for a second and comes back."""
from flame_audio import Sound

s = Sound("light-flicker", 1.2, space="corridor", wet=0.4, loudness=-23,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: an old tube light flickers: uneven thin electric crackles and the small tick of the tube each time.")
THIN = [{"fx": "highpass", "hz": 1100, "order": 2}, {"fx": "lowpass", "hz": 7500}]
for i, (t, d, g) in enumerate([(0.02, 0.05, -5), (0.13, 0.035, -9), (0.36, 0.09, -3), (0.6, 0.03, -8), (0.69, 0.13, -5)]):
    s.layer(f"buzz-{i}", "mains", t, d, gain=[[0, g], [d, g - 14]], pitch=240, rough=0.5, bright=0.9, chain=THIN, bus="abilities", why="the light is on")
    s.layer(f"spark-{i}", "arc", t, d + 0.03, gain=g - 1, power=1.2, rate=60, size=0.4, rough=0.8, chain=THIN, bus="abilities", why="it catches")
    s.layer(f"tick-{i}", "strike", t, 0.1, gain=g, material="glass", size=0.3, hard=0.7, ring=0.1, bus="abilities", why="the tube ticks")
s.save()
