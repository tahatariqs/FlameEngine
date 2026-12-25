"""Level up: a rush of air, four quick steps, then ta-DAA."""
from flame_audio import Sound

s = Sound("level-up", 1.9, about="ui sounds for a pet simulator: leveling up", space="plate")

top = s.event("top", 0.62)


def chord(name, at, seconds, pitches, gain):
    for i, pitch in enumerate(pitches):
        s.layer(f"{name}/{i + 1}", "osc", at, seconds, pitch=[[0, pitch * 0.94], [0.04, pitch, "exp"]], shape="saw", count=5, rough=0.006,
                pan=-0.4 + 0.8 * i / (len(pitches) - 1), gain=[[0, -60], [0.008, gain], [seconds * 0.35, gain - 6], [seconds, -60]],
                chain=[{"fx": "lowpass", "hz": [[0, 5000], [seconds * 0.4, 2200, "exp"], [seconds, 800, "exp"]]}], why="it slides up into the note")


for i, pitch in enumerate([293.66, 369.99, 440.0, 587.33]):
    s.layer(f"steps/{i + 1}", "osc", 0.02 + 0.09 * i, 0.12, gain=[[0, -60], [0.006, -10 + i], [0.07, -15 + i], [0.12, -60]],
            pitch=pitch, shape="square", chain=[{"fx": "lowpass", "hz": 3000}], why="D F# A D: stairs")
chord("ta", 0.42, 0.16, [440.0, 554.37, 659.26], -11)                       # A
chord("daa", top, 1.0, [293.66, 440.0, 587.33, 739.99, 1174.66], -8)        # D
s.whoosh(top, size=0.9, speed=1.4, gain=-9)
s.burst(top, mood="holy", size=1.4, gain=-9)
s.feel("burst", shorter=0.5)
s.layer("floor", "osc", top, 0.6, gain=[[0, -60], [0.006, -6], [0.6, -55]], pitch=[[0, 260], [0.08, 146.83, "exp"]], shape="triangle",
        why="a step that counts")
s.sparkle(top + 0.1, 0.8, turn=0.6, ring=0.25, gain=-14)

s.save()
