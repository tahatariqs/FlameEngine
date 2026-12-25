"""A whisper right behind your ear: "I see you". Nobody is there."""
from flame_audio import Sound

s = Sound("whisper", 2.2, space="tight", wet=0.6, loudness=-21, width=1.0,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: somebody whispers 'I see you' right behind your ear, moving from one ear to the other. Nobody is there.")

def whisper(parts, at, pan, level=0.0):
    """Whispered speech: noise through a mouth. parts: seconds, three mouth resonances, loudness of the breath, loudness of the s."""
    f, breath, hiss, t = [[], [], []], [], [], 0.0
    for seconds, a, b, c, loud, ess in parts:
        for curve, hz in zip(f, (a, b, c)):
            curve.append([round(t + 0.03, 3), hz])
            curve.append([round(t + max(seconds - 0.03, 0.04), 3), hz])
        for curve, db in ((breath, loud), (hiss, ess)):
            first, last = db if isinstance(db, tuple) else (db, db)
            curve.append([round(t + 0.015, 3), first])
            curve.append([round(t + max(seconds - 0.02, 0.02), 3), last])
        t += seconds
    for n, (q, g) in enumerate([(5, 0), (8, 1), (8, -3)]):
        s.layer(f"mouth-{n}", "hiss", at, t, gain=[[x, max(-60, db + g + level)] for x, db in breath], slope=-2, pan=pan, chain=[{"fx": "bandpass", "hz": f[n], "q": q}], bus="voices", why="breath through a mouth")
    s.layer("ess", "hiss", at, t, gain=[[x, max(-60, db + level)] for x, db in hiss], slope=0, pan=pan, chain=[{"fx": "highpass", "hz": 4800, "order": 2}, {"fx": "lowpass", "hz": 9500}], bus="voices", why="the s, close to your ear")


OFF = -60
whisper([(0.15, 820, 1250, 2600, (-12, -3), OFF), (0.13, 420, 2150, 2850, (-5, -12), OFF), (0.22, 420, 2100, 2900, -40, (-14, -8)), (0.30, 340, 2450, 3150, (-3, -10), OFF),
         (0.10, 320, 2300, 3000, (-12, -7), OFF), (0.70, 400, 1000, 2400, (-4, -34), OFF), (0.2, 390, 900, 2300, OFF, OFF)], 0.05, [[0, -0.95], [0.6, -0.7], [1.6, 0.9]])
s.layer("lips", "click", 0.03, 0.06, gain=-24, material="rubber", size=0.4, pan=-0.9, bus="voices", why="lips opening")
s.save()
