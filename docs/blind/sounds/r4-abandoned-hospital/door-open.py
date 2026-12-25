"""A heavy ward door on dry hinges, pushed open slowly."""
from flame_audio import Sound

s = Sound("door-open", 2.7, space="corridor", wet=0.8, loudness=-20,
          about="Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. This one: a heavy old door on dry hinges opens slowly: the latch, a long uneven creak, it stops against the wall.")
s.layer("latch", "click", 0.03, 0.2, gain=-3, material="metal", size=2.5, hard=0.8, bus="impacts", why="the handle goes down")
s.layer("latch-ring", "strike", 0.05, 0.3, gain=[[0, -12], [0.3, -45]], material="steel", size=0.7, hard=0.6, ring=0.1, bus="impacts", why="the bolt slides out")


def creak(name, at, seconds, gain, rise, why):
    """A hinge sticks and slips: short bursts that never keep time, ringing in the wood of the door, and the wood itself."""
    for n, (low, high, q, g) in enumerate([(600, 1100, 25, 5), (1500, 2500, 30, 2)]):
        s.layer(f"{name}-{n}", "hiss", at, seconds, gain=[[0, gain - 20 + g], [0.12, gain + g], [seconds - 0.25, gain + g], [seconds, -45]], slope=-3,
                chain=[{"fx": "tremolo", "rate": [[0, 40], [rise, 90], [seconds, 50]], "depth": 1.0, "shape": "random"}, {"fx": "bandpass", "hz": [[0, low], [rise * 0.4, low * 1.25], [rise * 0.55, low * 1.1], [rise, high], [seconds, low]], "q": q}, {"fx": "distort", "drive": 10, "blend": 0.5}], bus="impacts", why=why)
    s.layer(f"{name}-wood", "fracture", at, seconds, gain=[[0, gain - 14], [rise, gain - 8], [seconds, -45]], material="wood", size=0.9, rate=[[0, 9], [rise, 34], [seconds, 14]], rough=1.0, bus="impacts", why=why)


creak("creak", 0.32, 1.35, 0, 1.0, "the hinge sticks and slips")
creak("creak-2", 1.75, 0.42, -5, 0.15, "it gives a little more")
s.layer("stop", "strike", 2.2, 0.35, gain=-9, material="wood", size=3, hard=0.3, ring=0.3, bus="impacts", why="it touches the wall")
s.save()
