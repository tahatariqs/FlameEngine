"""LEGENDARY pet: light gathers, the world holds its breath, then a golden hit, a fanfare and gold dust. The hit is at 1.0 s."""
from flame_audio import Sound

s = Sound("pet-legendary", 4.7, about="ui sounds for a pet simulator: getting a LEGENDARY pet", space="hall")

hit = s.event("hit", 1.0)
land = s.event("land", 1.84)

s.charge(0.0, hit, mood="holy", size=1.3, power=1.2, gain=-7)
for i, pitch in enumerate([440.0, 587.33, 739.99, 880.0, 1174.66, 1479.98]):
    s.layer(f"run/{i + 1}", "blip", 0.26 + 0.1 * i, 0.35, gain=-13 + i, tune="one", pitch=pitch, bright=0.4, ring=0.2,
            material="glass", pan=-0.5 + 0.2 * i, why="the hello of the small pets, running upstairs")

s.burst(hit, mood="holy", size=3.5, power=1.3, gain=-3)
s.feel("burst", shorter=0.6)
s.layer("hit/floor", "osc", hit, 1.0, gain=[[0, -60], [0.006, -3], [0.3, -10], [1.0, -60]], pitch=[[0, 150], [0.12, 73.42, "exp"]],
        shape="triangle", why="you feel this one, and a phone still hears the start of it")
s.layer("hit/bell", "modal", hit, 3.2, gain=-9, modes=[146.83, 293.66, 440.0, 587.33, 1174.66, 1760.0, 2349.32],
        rings=[2.6, 2.4, 1.6, 1.5, 1.0, 0.7, 0.4], gains=[0.5, 1, 0.5, 0.8, 0.5, 0.3, 0.2], why="a golden bell, tuned to the chord")


def fanfare(name, at, seconds, pitches, gain):
    """Bright plucked chord: opens at once, closes softly."""
    n = len(pitches)
    for i, pitch in enumerate(pitches):
        s.layer(f"{name}/{i + 1}", "osc", at, seconds, pitch=pitch, shape="saw", count=5, rough=0.005, pan=-0.5 + i / (n - 1),
                gain=[[0, -60], [0.006, gain], [seconds * 0.35, gain - 5], [seconds, -60]],
                chain=[{"fx": "lowpass", "hz": [[0, 5200], [seconds * 0.4, 2200, "exp"], [seconds, 900, "exp"]]}], why="the fanfare")


fanfare("chord-a", hit, 0.42, [293.66, 440.0, 587.33, 739.99], -7)            # D
fanfare("chord-b", hit + 0.36, 0.2, [392.0, 493.88, 587.33, 783.99], -12)     # G
fanfare("chord-c", hit + 0.58, 0.18, [440.0, 554.37, 659.26, 880.0], -11)       # A
fanfare("chord-d", land, 2.6, [293.66, 587.33, 739.99, 880.0, 1174.66], -4)   # D, high, and it stays
s.layer("land/floor", "osc", land, 1.4, gain=[[0, -60], [0.006, -3], [0.5, -10], [1.4, -60]], pitch=[[0, 150], [0.1, 73.42, "exp"]],
        shape="triangle", why="the last chord stands on something")
s.layer("land/ding", "blip", land, 1.2, gain=-9, tune="one", pitch=1479.98, bright=0.5, ring=0.9, material="glass", why="the crown on top")
s.sparkle(land + 0.05, 2.6, turn=0.3, ring=0.8, gain=-6)

s.climax(hit)
s.save()
