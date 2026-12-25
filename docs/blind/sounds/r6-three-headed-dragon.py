"""Hydra. Run `flame audio make hydra` after every change.

A man with a lantern on a jetty at night. Eyes open in the swell, the sea bursts
like crystal, three necks rise, he says woahhhh, each head roars in turn, a held
breath on his face, then all three roar at once under lightning.
"""
from flame_audio import Sound

s = Sound('hydra', 9.8, clip='clips/dragon.mp4', about='It has no sound. make the audio for it. the water should sound mystical like crystals and the person should say woahhhh and then the dragon sound should be a crazy roar similar to the minecraft ender dragon. make it epic', space="outdoor")

eyes = s.event("eyes", 1.10)      # three pairs of eyes light up: left, right, middle
burst = s.event("burst", 1.567)   # white flash, the sea breaks open in spikes
woah = s.event("woah", 2.40)      # he stands under three heads
left = s.event("left", 3.45)      # the left head roars
right = s.event("right", 4.08)    # the right head
middle = s.event("middle", 4.74)  # the middle head, up at the moon
behind = s.event("behind", 5.633) # cut: over its shoulder, he is tiny
face = s.event("face", 6.00)      # cut: his face, teal light climbing on it
all3 = s.event("all3", 6.45)      # all three mouths fly open
bolt1 = s.event("bolt1", 6.917)
bolt2 = s.event("bolt2", 7.417)
bolt3 = s.event("bolt3", 8.80)

GLASS = [587, 740, 880, 1175, 1480, 1760, 2349]


def ender(name, at, seconds, gain, pan=0.0, size=5):
    """The torn, metallic shriek over the chest: what makes it that kind of dragon."""
    s.layer(f"{name}/ender", "roar", at, seconds, gain, who="bird", size=size, scream=1.0, rough=1.0, pan=pan, bus="creatures",
            chain=[{"fx": "ringmod", "hz": [[0, 95], [seconds, 60]], "blend": 0.35},
                   {"fx": "flanger", "depth": 4, "rate": 0.5, "feedback": 0.6, "blend": 0.4},
                   {"fx": "highpass", "hz": 500},
                   {"fx": "echo", "time": 0.16, "feedback": 0.45, "wet": 0.35, "dark": 3500, "bounce": True}],
            why="a shriek with metal in it, thrown back by the dark")


# the place: water with glass in it
s.sea(0, size=1.8, crystal=0.6, wind=0.5, gain=7)
s.layer("glass-stream", "stream", 0.0, 9.8, [[0, -13], [1.4, -9], [1.6, -20], [5.5, -20], [5.7, -10], [6.4, -14], [6.5, -30], [8.1, -20], [8.6, -9], [9.8, -14]], size=0.8, crystal=1.0, rough=0.2, bus="water",
        why="small water that rings like glasses touching")
s.layer("shimmer", "sparkle", 0.0, 9.8, [[0, -9], [1.2, -6], [1.5, -14], [2.4, -10], [3.4, -13], [5.4, -13], [5.7, -6], [6.3, -8], [6.5, -24], [8.0, -14], [8.6, -6], [9.8, -10]],
        rate=8, ring=0.5, notes=GLASS, turn=0.1, bright=0.5, bus="abilities",
        chain=[{"fx": "chorus"}], why="moonlight on crystal water")
s.layer("glow", "aura", 0.0, 1.55, [[0, -22], [1.0, -16], [1.45, -11]], mood="water", size=5, pitch=146.8, bus="water", why="light moving under the swell")
s.creak(0.3, 0.6, size=1.2, material="wood", gain=-13, pan=-0.1, name="jetty")

# eyes
for i, (dt, pan, hz) in enumerate([(0.0, -0.6, 293.7), (0.075, 0.55, 370.0), (0.15, 0.1, 440.0)], 1):
    s.layer(f"eye-{i}", "bell", eyes + dt, 0.9, -11 + i, pitch=hz, ratio=1.41, index=[[0, 5], [0.5, 0.5]], ring=0.5, pan=pan,
            bus="abilities", why="a pair of eyes opens")
s.layer("eyes/sub", "sub", eyes, 0.5, -10, size=5, pitch=48, why="something is looking")
s.hush(burst - 0.11, 0.1, depth=-28)

# the sea breaks
s.breach(burst, size=9, crystal=0.7, gain=3)
s.shatter(burst + 0.02, material="crystal", size=5, gain=-3, name="crystal")
s.shatter(1.78, material="crystal", size=3, gain=-7, pan=0.35, name="crystal-b")
s.layer("crystal-rain", "sparkle", 1.70, 2.0, [[0, -12], [0.4, -7], [1.0, -11], [2.0, -20]], rate=[[0, 46], [2, 10]], ring=0.18, notes=GLASS + [2960, 3520], turn=-1, bright=0.8, bus="abilities",
        chain=[{"fx": "speed", "rate": [[0, 1.15], [2, 0.85]]}], why="the splash comes back down as glass")
s.layer("crystal-bits", "rubble", 1.80, 1.5, [[0, -8], [1.5, -18]], material="crystal", size=0.4, rate=[[0, 40], [1.5, 6]], hard=0.7, bus="abilities", why="real splinters among the chimes")
s.body(1.70, 0.9, size=7, gain=-3, pan=[[0, -0.6], [0.8, -0.3]], name="neck-left")
s.body(1.83, 0.9, size=7, gain=-3, pan=[[0, 0.6], [0.8, 0.4]], name="neck-right")
s.wings(1.95, 0.6, size=8, gain=0, name="fins")

# him
s.say(woah - 0.03, "woahhhh", who="man", power=0.8, seconds=1.0, gain=4, pan=-0.05)
s.take("voice", 2)

# one head after another
s.whoosh(2.95, size=6, speed=1.2, gain=1, pan=-0.3, name="lean")
s.splash(2.86, size=2.5, crystal=0.9, gain=0, pan=-0.45, name="wash")
s.charge(3.12, left, mood="water", size=4, hush=0, gain=-8, pan=-0.4, name="throat-left")
s.roar(left - 0.05, 0.75, who="void", size=6, scream=0.6, gain=1, pan=-0.55, name="roar-left", end=5.0)
ender("roar-left", left - 0.03, 0.65, -15, pan=-0.5, size=4)
s.charge(3.62, right, mood="water", size=4, hush=0, gain=-8, pan=0.4, name="throat-right")
s.roar(right - 0.05, 0.75, who="void", size=8, scream=0.5, gain=1, pan=0.55, name="roar-right", end=5.4)
ender("roar-right", right - 0.03, 0.65, -9, pan=0.5, size=5)
s.charge(4.30, middle, mood="water", size=4, hush=0, gain=-8, name="throat-middle")
s.roar(middle - 0.05, 0.95, who="void", size=7, scream=0.7, gain=2, name="roar-middle", end=5.85)
ender("roar-middle", middle - 0.03, 0.85, -5, size=4.5)

# over its shoulder: low, wet, enormous
s.growl(behind, 0.45, who="dragon", size=9, gain=-11)
s.splash(behind + 0.03, size=2, crystal=0.8, gain=-6, name="lap")

# his face
s.say(face + 0.03, "gasp", who="man", gain=-5, seconds=0.3)
s.creak(face + 0.12, 0.22, size=0.5, material="metal", gain=-10, pan=-0.3, name="lantern")
s.charge(5.85, all3, mood="water", size=7, power=1.4, hush=0.08, gain=-1, name="power")

# all three
s.climax(all3)
# the first roar gives way for an instant whenever another head comes in
HEAVE = [[0, 7], [0.28, 7], [0.42, -4], [0.62, 0], [0.80, -5], [1.45, -6]]
s.explosion(all3 + 0.02, size=9, mood="water", fire=False, debris=None, gain=0, name="blast", end=6.85)
s.shatter(all3 + 0.03, material="crystal", size=5, gain=-13, name="blast-glass", end=7.2)
s.roar(all3, 1.45, who="void", size=7, scream=0.6, gain=HEAVE, name="roar", end=8.8)
ender("roar", all3 + 0.01, 1.4, -1, size=5)
s.roar(bolt1 - 0.02, 1.0, who="void", size=4, scream=0.8, gain=[[0, 6], [0.3, 6], [0.42, -2], [1.0, -4]], pan=-0.75, name="roar-l", end=8.6)
ender("roar-l", bolt1, 0.8, -3, pan=-0.6, size=4)
s.roar(7.33, 0.85, who="dragon", size=8, scream=0.6, gain=5, pan=0.55, name="roar-r", end=8.8)
s.splash(6.57, size=5, crystal=0.8, gain=-2, pan=-0.6, name="geyser-left")
s.splash(7.05, size=5, crystal=0.8, gain=-2, pan=0.5, name="geyser-right")
s.lightning(bolt1, size=4, height=250, gain=-5, pan=0.2, name="bolt-1", end=7.9)
s.lightning(bolt2, size=4, height=350, gain=-5, pan=0.45, name="bolt-2", end=8.4)

# jaws shut, the storm answers, the water settles
s.bite(8.02, size=4, swallow=False, gain=-9, pan=-0.6, name="jaw-left")
s.bite(8.13, size=5, swallow=False, gain=-8, pan=0.4, name="jaw-right")
s.lightning(bolt3, size=3, height=600, gain=-9, pan=-0.55, name="bolt-3")
s.growl(8.9, 0.8, who="dragon", size=9, gain=-7, name="after")
s.layer("drips", "drops", 8.2, 1.6, -6, size=1.2, crystal=0.9, rate=[[0, 22], [1.5, 5]], bus="water", why="crystal drops falling off it")

for name, n in (("roar-left", 1), ("roar-right", 9), ("roar-middle", 10), ("roar", 2)):
    s.take(name, n)
s.save()
