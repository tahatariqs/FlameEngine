"""The thing breathes. It is close."""
from flame_audio import Sound

s = Sound("creature-breath", 3.2, space="room", wet=0.5, loudness=-19, phones=0.8,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the monster breathing, close by, in the dark: a wet rattling breath in, a pause, a hoarse breath out with a low growl under it. Not a snore.")


def air(name, at, seconds, level, mouth, peak, why):
    """Breath without a voice: noise through the three hollows of a throat."""
    for n, (hz, q, g) in enumerate(mouth):
        s.layer(f"{name}-{n}", "hiss", at, seconds, gain=[[0, -45], [seconds * peak, level + g], [seconds * (peak + 0.25), level + g - 4], [seconds, -50]], slope=-2,
                chain=[{"fx": "bandpass", "hz": hz, "q": q}, {"fx": "tremolo", "rate": [[0, 14], [seconds, 27]], "depth": 0.6, "shape": "random"}], bus="creatures", why=why)


air("in", 0.05, 1.05, -2, [([[0, 700], [1.05, 1150]], 3, 0), ([[0, 1700], [1.05, 2500]], 4, -3), (4200, 3, -8)], 0.7, "air dragged in, tighter and tighter")
s.layer("wet", "drops", 0.3, 0.8, gain=-19, size=0.2, rate=[[0, 6], [0.8, 19]], chain=[{"fx": "lowpass", "hz": 3500}], bus="creatures", why="something wet in the throat")
s.layer("rattle", "growl", 0.5, 0.5, gain=[[0, -30], [0.2, -13], [0.5, -40]], who="bear", size=1.0, rough=1.0, breath=1.0, bus="creatures", why="it catches")
air("out", 1.45, 1.5, -3, [([[0, 620], [1.5, 420]], 2.5, 0), ([[0, 1350], [1.5, 950]], 3.5, -2), (3000, 3, -8)], 0.18, "and let go, hoarse")
s.layer("under", "growl", 1.45, 1.2, gain=[[0, -30], [0.25, 0], [0.6, -6], [1.2, -42]], who="bear", size=1.6, rough=0.75, breath=2.0, bus="creatures", why="a growl underneath, almost a word")
s.save()
