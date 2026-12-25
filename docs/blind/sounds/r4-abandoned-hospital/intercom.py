"""The hospital speakers switch on. Somebody breathes into the microphone."""
from flame_audio import Sound

s = Sound("intercom", 6.4, space="hall", space_size=1.8, wet=1.0, loudness=-18,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the old loudspeakers of the hospital switch on by themselves: a click, crackle, the ding-dong of an announcement but out of tune and sagging, someone breathes into the microphone, it cuts off.")
PA = [{"fx": "highpass", "hz": 480, "order": 2}, {"fx": "lowpass", "hz": 3100, "order": 2}, {"fx": "distort", "drive": 9, "blend": 0.45}]
s.layer("on", "click", 0.03, 0.15, gain=-4, material="metal", size=3, hard=0.9, chain=PA, bus="abilities", why="somebody pressed the button")
s.layer("static", "hiss", 0.05, 5.6, gain=[[0, -22], [0.4, -27], [3.2, -25], [5.6, -23]], slope=-3, chain=PA, bus="ambience", why="an open line")
s.layer("crackle", "arc", 0.05, 5.6, gain=-20, power=0.8, rate=6, size=0.5, chain=PA, bus="ambience", why="bad cable")
SAG = [{"fx": "speed", "rate": [[0, 1.0], [2.0, 0.97]]}]
s.layer("ding", "modal", 0.55, 2.0, gain=-3, modes=[740, 1482, 2230, 2975], rings=[1.3, 0.8, 0.5, 0.3], gains=[1, 0.5, 0.25, 0.12], chain=SAG + PA, bus="abilities", why="ding")
s.layer("dong", "modal", 1.35, 2.4, gain=-3, modes=[554, 1111, 1669, 2230], rings=[1.6, 0.9, 0.5, 0.3], gains=[1, 0.5, 0.25, 0.12], chain=[{"fx": "speed", "rate": [[0, 0.98], [1.0, 0.95], [2.4, 0.74]]}] + PA, bus="abilities", why="dong, and the tape sags")
for n, (hz, q, g) in enumerate([([[0, 800], [0.9, 1300]], 2.5, -1), ([[0, 1800], [0.9, 2600]], 3, 0)]):
    s.layer(f"breath-in-{n}", "hiss", 3.2, 0.95, gain=[[0, -50], [0.4, g + 4], [0.8, g + 1], [0.95, -50]], slope=-2, chain=[{"fx": "bandpass", "hz": hz, "q": q}, {"fx": "tremolo", "rate": 15, "depth": 0.4, "shape": "random"}] + PA, bus="voices", why="somebody is there")
for n, (hz, q, g) in enumerate([([[0, 680], [1.2, 480]], 2.5, 0), ([[0, 1500], [1.2, 1000]], 3, -1)]):
    s.layer(f"breath-out-{n}", "hiss", 4.3, 1.25, gain=[[0, -50], [0.3, g + 5], [0.8, g + 2], [1.25, -50]], slope=-2, chain=[{"fx": "bandpass", "hz": hz, "q": q}, {"fx": "tremolo", "rate": 22, "depth": 0.6, "shape": "random"}] + PA, bus="voices", why="and breathes out")
s.layer("off", "click", 5.66, 0.2, gain=-2, material="metal", size=3, hard=0.9, chain=PA, bus="abilities", why="click")
s.save()
