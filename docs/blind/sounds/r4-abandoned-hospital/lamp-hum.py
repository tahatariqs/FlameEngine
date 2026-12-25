"""The buzz of a lamp that will not die. A loop: put it on lamps."""
from flame_audio import Sound

s = Sound("lamp-hum", 8.0, space="none", loop=True, loudness=-28, phones=0.8,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: an old tube light buzzing, a loop that sits on a lamp. Unsteady, thin, slightly sick.")
s.layer("hum", "mains", 0, 8, gain=[[0, -6], [2.1, -6], [2.2, -15], [2.3, -4], [2.36, -12], [2.45, -6], [5.4, -7], [5.5, -18], [5.62, -6], [8, -6]], pitch=120, rough=0.5, bright=0.45, chain=[{"fx": "highpass", "hz": 90}, {"fx": "lowpass", "hz": 5000}], bus="ambience", why="the tube")
s.layer("beat", "osc", 0, 8, gain=[[0, -20], [3, -15], [5.5, -22], [8, -20]], pitch=241.5, shape="saw", rough=0.01, chain=[{"fx": "highpass", "hz": 700}, {"fx": "lowpass", "hz": 3000}], bus="ambience", why="a second tone that does not fit, so it swims")
s.layer("crackle", "arc", 0, 8, gain=-17, power=0.5, rate=1.6, size=0.4, bus="ambience", why="bad contact")
s.save()
