"""Half a minute of racing. The one-shots are the very files that go into the game, so make those first."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import carkit
from flame_audio import Sound

s = Sound("race-demo", 37.0, space="outdoor", about="A short race: start, pull away, drift, nitro, a scrape, a jump, a rival's crash, the finish.")

lights, launch, slide, earned, nos, wall, ramp, down, pad, wreck, line = (
    s.event(n, t) for n, t in (("lights", 4.2), ("go", 7.2), ("drift", 13.6), ("drift-boost", 16.9), ("nitro", 18.6), ("wall", 22.6), ("jump", 24.4),
                               ("land", 25.5), ("pad", 26.8), ("wreck", 29.2), ("finish", 32.6)))
at = lambda e, d=0.0: round(float(e) + d, 3)


def file(sound, t, gain=0.0, lead=0.02, **more):
    """A sound of the pack, with the moment it is about at t. lead: how far into the file that moment is."""
    more.setdefault("name", f"{sound}@{t:g}")
    s.play(f"build/audio/{sound}/{sound}.wav", round(t - lead, 3), gain=gain, **more)


# The place: people behind the fence.
s.ambience("field", 0, 37, gain=-2, name="place")
for t, side, g in ((2.2, -0.6, -13), (at(launch, 0.25), 0.5, -5), (at(line, 0.35), 0.4, 0), (at(line, 1.7), -0.4, -4)):
    s.say(t, "woahhh", who="crowd", gain=g, pan=side)

# My car: rpm and throttle for the whole race, counted from 2.2 s, where the starter has done its work.
file("engine-start", 0.3, -3, bus="vehicles")
rpm = [[0, 1000], [1.45, 950], [1.7, 5200], [2.05, 1900], [2.3, 5900], [2.75, 1700], [3.3, 1000], [4.4, 1000], [4.75, 4300], [5.0, 4600], [5.15, 5600],
       [5.7, 7600], [6.85, 7900], [6.97, 5000], [8.2, 8000], [8.32, 5300], [9.7, 8000], [9.82, 5700], [10.6, 7300], [10.7, 6900], [11.0, 5000], [11.08, 7100], [11.4, 6000],
       [11.6, 7000], [12.3, 7500], [13.0, 6700], [13.7, 7600], [14.4, 7000], [14.75, 7700], [14.9, 5600], [15.9, 7000], [16.18, 5900], [16.4, 6200],
       [18.4, 8200], [18.52, 6500], [19.9, 7900], [20.15, 6400], [21.0, 6100], [22.1, 7300], [22.25, 8300], [23.2, 8200], [23.35, 6000], [24.5, 7000], [25.6, 8000], [25.72, 6200],
       [27.0, 7000], [30.4, 8100], [30.7, 6500], [32.5, 2400], [33.6, 1300], [34.8, 1000]]
load = [[0, 0.1], [1.42, 0.1], [1.47, 0.9], [1.7, 0.9], [1.76, 0], [2.03, 0], [2.08, 0.9], [2.3, 0.9], [2.36, 0], [4.38, 0.1], [4.45, 0.7], [5.0, 0.7], [5.05, 1], [6.83, 1], [6.86, 0], [6.96, 0],
        [7.0, 1], [8.18, 1], [8.21, 0], [8.31, 0], [8.35, 1], [9.68, 1], [9.71, 0], [9.81, 0], [9.85, 1], [10.58, 1], [10.64, 0], [11.4, 0.05], [11.5, 0.9], [12.9, 0.7], [13.6, 1], [14.72, 1], [14.76, 0], [14.88, 0],
        [14.92, 1], [15.9, 1], [15.95, 0], [16.36, 0], [16.4, 1], [18.38, 1], [18.41, 0], [18.51, 0], [18.55, 1], [19.9, 1], [19.95, 0.1], [20.9, 0.1], [21.0, 1], [23.18, 1], [23.21, 0], [23.33, 0], [23.38, 1],
        [30.4, 1], [30.5, 0], [34.8, 0.08]]
ride = [[0, -5], [4.6, -4], [5.0, -1], [6.5, -3], [9.6, -4], [11.4, -4], [11.7, -7], [14.7, -6], [16.3, -5], [16.5, -5], [18.5, -5], [20.4, -5], [22.1, -4], [22.3, -8], [23.3, -9], [23.6, -4],
        [26, -5], [27, -7], [30.4, -7], [33.6, -14], [34.8, -30]]
carkit.engine(s, 2.2, 34.8, rpm, load, ride=ride, name="car", turbo=0.95)
for t in (9.05, 10.4, 11.9, 16.95, 20.6, 25.4, 27.8):
    file("gear-shift", t, -2, bus="vehicles")
carkit.rush(s, 8, 27, gain=[[0, -45], [3, -20], [5, -15], [9, -20], [10.6, -14], [12.5, -8], [14, -12], [16.3, -7], [17.3, -8], [17.6, -16], [22, -14], [25, -18], [27, -50]])

# Lights out.
for k in range(3):
    file("count-beep", at(lights, k), -2, lead=0.01, bus="interface")
file("count-go", at(launch), 0, lead=0.06, bus="interface")
carkit.screech(s, at(launch, 0.4), 1.3, gain=-1, pitch=1000, name="launch", end=0.4)

# A rival on the right, passed on the straight.
s.layer("rival/by", "engine", 9.8, 2.7, gain=-9, bus="vehicles", rpm=6200, load=1.0, count=4, size=0.8, rough=0.7, fade=(0.8, 0.8),
        chain=[{"fx": "saturate", "drive": 14}, {"fx": "eq", "hz": 1500, "gain": 6, "q": 0.7}, {"fx": "flyby", "speed": 45, "near": 3, "at": 0.5},
               {"fx": "pan", "at": [[0, 0.1], [1.1, 0.3], [1.5, 0.9], [2.7, 0.6]]}])
file("near-miss", 11.15, -3, lead=0.4, pan=0.5, bus="vehicles")

# Off the gas, turn in, slide.
file("backfire", 12.9, -3, bus="vehicles")
file("drift-start", 13.45, -4, bus="vehicles")
carkit.screech(s, slide, 3.2, gain=-1, name="drift", end=0.35)
file("drift-boost", at(earned), 0, lead=0.06, bus="abilities")

# Foot up for half a breath, then nitro.
file("nitro", at(nos), 3, lead=0.26, bus="abilities")
file("nitro-loop", at(nos, 1.45), 0, lead=0, bus="abilities", fade=(0.35, 0.05), seconds=1.95)
file("near-miss", 20.5, -3, lead=0.4, pan=-0.6, bus="vehicles", name="blur")
file("nitro-end", at(nos, 3.4), -1, bus="vehicles")

# Too close to the wall.
file("crash-small", at(wall), 1, pan=-0.4, bus="impacts")
file("rail-loop", at(wall, 0.08), -5, lead=0, pan=-0.5, bus="vehicles", fade=(0.03, 0.25), seconds=1.0)

# Off the ramp: nothing but revs and air, then the ground.
s.layer("air/hang", "whoosh", at(ramp), 1.2, gain=-9, size=4, speed=1.2, peak=0.6)
file("landing", at(down), 2, bus="impacts")
file("boost-pad", at(pad), -1, lead=0.06, bus="abilities")

# The rival loses it. The one big moment.
carkit.screech(s, at(wreck, -0.95), 0.85, gain=-3, pan=0.6, pitch=1050, name="rival", end=0.05)
file("crash-big", at(wreck, -0.25), -4, lead=0.03, pan=0.6, bus="impacts")
file("crash-wreck", at(wreck), 3, lead=0.03, pan=0.2, bus="impacts")
s.climax(at(wreck, 0.59))

# Home.
file("lap", at(line), -3, lead=0.01, bus="interface")
file("win", at(line, 0.8), 3, bus="interface")
file("backfire", at(line, 0.15), -5, bus="vehicles", name="home")
s.save()
