"""A walk through the hospital: 41 seconds made only of the files in build/audio-pack, at the loudness they have in the game."""
from flame_audio import Sound

PACK = "build/audio-pack/sounds/"
# How loud each sound is in the game: its file, times its volume in FlameSounds.luau (loudest 0.4 s, in dB).
# Flame brings every recording to the same loudness first, so this has to be put back by hand.
GAME = {"jumpscare": -10.2, "death": -14.9, "spotted": -15.2, "chase": -19.9, "heartbeat": -21.9, "creature-step": -16.6, "creature-breath": -19.8, "creature-call": -21.8,
        "whisper": -20.2, "door-open": -24.0, "door-locked": -22.8, "metal-fall": -20.9, "lamp-hum": -31.9, "light-flicker": -25.7, "flashlight": -25.0, "scared-breath": -25.1,
        "ward": -30.8, "step-concrete": -25.1}
LEVELS = {name: db + 14 for name, db in GAME.items()}

s = Sound("demo", 41.5, space="none", loudness=-18, duck=4, glue=0, phones=0.5,
          about="Demo for a Roblox horror game: you walk around in an abandoned hospital at night and something is in there with you. It should be really scary. A short playthrough: walking with a flashlight, noises, a door, a whisper, it comes closer, it sees you, you run, a locked door, it gets you.")
count = {}


def play(sound, at, seconds, gain=0.0, pan=0.0, file=None, studs=0, bus="abilities", start=0.0):
    n = count[sound] = count.get(sound, 0) + 1
    level = LEVELS[sound]
    s.layer(f"{sound}-{n}", "recording", at, seconds, file=PACK + (file or sound) + ".ogg", start=start, pan=pan, bus=bus,
            gain=[[t, g + level] for t, g in gain] if isinstance(gain, list) else gain + level,
            chain=[{"fx": "distance", "studs": studs, "place": "corridor"}] if studs else [], fade=(0.004, 0.05))


play("ward", 0, 41.0, gain=[[0, -40], [1.0, 0], [26.6, 0], [32.4, 0], [32.5, -60], [41, -60]], bus="ambience")
play("flashlight", 1.3, 0.2)
# walking
for i in range(8):
    play("step-concrete", 2.0 + i * 0.6 + (0.03 if i % 3 == 1 else 0), 0.45, gain=-(i % 2), pan=-0.08 if i % 2 else 0.08, file=f"step-concrete-{[1, 3, 2, 5, 4][i % 5]}", bus="footsteps")
play("lamp-hum", 2.2, 6.0, gain=[[0, -26], [2.4, 0], [2.9, 0], [6.0, -26]], pan=[[0, -0.2], [2.4, -0.5], [6, 0.7]], bus="ambience")
play("light-flicker", 4.5, 1.16, pan=-0.45, file="light-flicker-1")
play("metal-fall", 7.0, 2.4, pan=0.75, bus="impacts")
play("creature-call", 9.0, 5.3, pan=-0.6, gain=1, bus="creatures")
for i in range(3):
    play("step-concrete", 13.0 + i * 0.75, 0.45, gain=-1, pan=0.05, file=f"step-concrete-{[2, 4, 1][i]}", bus="footsteps")
play("door-open", 15.0, 2.67, pan=0.1, bus="impacts")
play("whisper", 18.1, 1.85, bus="voices")
# it comes nearer
for k in range(3):
    play("heartbeat", 19.9 + k * 3.4, 3.4 if k < 2 else 0.6, gain=[[0, -14 + 6 * k], [3.4, -8 + 6 * k]] if k < 2 else -2, bus="ambience")
play("scared-breath", 21.2, 4.6, gain=[[0, -6], [3, 0], [4.6, 0]], bus="voices")
for i, (t, g, p) in enumerate([(20.3, -11, 0.7), (21.6, -7, 0.6), (22.9, -3, 0.45), (24.1, 0, 0.3)]):
    play("creature-step", t, 1.2, gain=g, pan=p, file=f"creature-step-{i + 1}", bus="creatures")
play("creature-breath", 24.55, 2.0, gain=1, pan=0.25, file="creature-breath-1", start=0.9, bus="creatures")
# it sees you
play("spotted", 26.7, 2.7, pan=0.1, bus="creatures")
play("chase", 27.9, 4.75, start=6.4, bus="music")
for i in range(9):
    play("step-concrete", 28.0 + i * 0.29, 0.45, gain=3, pan=-0.1 if i % 2 else 0.1, file=f"step-concrete-{[1, 4, 2, 5, 3][i % 5]}", bus="footsteps")
play("door-locked", 30.8, 1.0, gain=2, bus="impacts")
play("door-locked", 31.7, 0.9, gain=4, bus="impacts")
# nothing at all, and then
play("jumpscare", 33.25, 2.9, bus="creatures")
play("death", 35.4, 5.84, bus="impacts")
s.climax(33.28, lift=0, lead=0)
s.save()
