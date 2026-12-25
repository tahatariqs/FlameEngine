"""Somebody whispers "help me" from the other side of a wall."""
from flame_audio import Sound

s = Sound("whisper-help", 2.6, space="room", wet=1.3, loudness=-22,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: somebody whispers 'help me' out of an empty room or a locker. Thin, tired, begging.")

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
whisper([(0.10, 600, 1900, 2700, (-24, -10), OFF), (0.16, 640, 1950, 2700, (-3, -5), OFF), (0.13, 450, 1050, 2700, -7, OFF), (0.09, 450, 1000, 2500, OFF, OFF), (0.04, 700, 1100, 2400, -8, OFF),
         (0.13, 320, 1300, 2400, -20, OFF), (0.95, 340, 2450, 3150, (-3, -34), OFF), (0.2, 340, 2300, 3100, OFF, OFF)], 0.05, 0)
s.save()
