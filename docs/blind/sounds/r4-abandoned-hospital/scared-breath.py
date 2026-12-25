"""Your own breath while you hide. A loop."""
from flame_audio import Sound

s = Sound("scared-breath", 5.2, space="none", loop=True, loudness=-25,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: the player's own fast scared breathing while hiding in a locker, trying to be quiet. A loop, only air, no voice.")


def air(name, at, seconds, level, mouth, shake, peak, why):
    for n, (hz, q, g) in enumerate(mouth):
        s.layer(f"{name}-{n}", "hiss", at, seconds, gain=[[0, -50], [seconds * peak, level + g], [seconds * (peak + 0.2), level + g - 6], [seconds, -55]], slope=-2,
                chain=[{"fx": "bandpass", "hz": hz, "q": q}, {"fx": "tremolo", "rate": 9, "depth": shake, "shape": "random"}], bus="voices", why=why)


for i, (t, up, long) in enumerate([(0.05, 0, 1.0), (1.3, 1, 0.9), (2.45, -1, 1.1), (3.85, 2, 1.0)]):
    air(f"in-{i}", t, 0.5 * long, -4 - up, [([[0, 900], [0.5, 1400]], 4, -2), ([[0, 2100], [0.5, 2700]], 5, 0), (4300, 5, -9)], 0.2, 0.68, "in, through the teeth")
    air(f"out-{i}", t + 0.56 * long, 0.6 * long, -5 - up, [([[0, 700], [0.6, 520]], 4, 0), ([[0, 1500], [0.6, 1150]], 5, -2), (2900, 5, -10)], 0.5, 0.12, "out, shaking")
s.save()
