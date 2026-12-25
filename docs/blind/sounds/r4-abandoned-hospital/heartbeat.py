"""Heartbeat: your own heart. A loop: louder and faster the nearer it is."""
from flame_audio import Sound

s = Sound("heartbeat", 3.4, space="none", loop=True, loudness=-18, phones=1.5,
          about="Roblox horror game in an abandoned hospital. This one: the player's own frightened heart, a loop the game turns up when the monster is near. Dull, close, inside the chest, not a drum.")
SKIN = [{"fx": "lowpass", "hz": 230}]
for i in range(4):
    t = 0.04 + i * 0.85
    s.layer(f"lub-{i}", "sub", t, 0.22, gain=[[0, -30], [0.012, 0], [0.08, -4], [0.22, -50]], size=0.7, pitch=62, turn=0.3, chain=SKIN, bus="impacts", why="the heart closes")
    s.layer(f"dub-{i}", "sub", t + 0.3, 0.2, gain=[[0, -35], [0.012, -5], [0.07, -9], [0.2, -55]], size=0.7, pitch=70, turn=0.3, chain=SKIN, bus="impacts", why="and opens")
    for k, (d, g) in enumerate([(0, -7), (0.3, -12)]):
        s.layer(f"skin-{i}{k}", "hiss", t + d, 0.09, gain=[[0, g - 30], [0.01, g], [0.09, -55]], slope=-3, chain=[{"fx": "bandpass", "hz": 420, "q": 1.2}], bus="impacts", why="heard through ribs, so a phone can play it too")
s.save()
