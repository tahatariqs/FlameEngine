"""Sea dragon. Run `flame audio make sea-dragon` after every change.

Cue sheet
 0.00 moonlit sea, one person on a dock with a lantern; the wave ahead starts to glow
 1.08 three pairs of eyes light up under the water (left, right, middle); the person steps back
 1.55 white flash, the sea bursts, three necks rise until 2.4, water pours off
 2.40 heads tower over the person: "woahhhh"
 3.05 light climbs the left neck    -> 3.43 left head roars
 3.60 light climbs the right neck   -> 4.08 right head roars
 4.25 light climbs the middle neck  -> 4.73 middle head roars, to 5.5
 5.60 seen from above between the necks: low growl, the person is tiny
 6.00 close-up of the face, mouth open: "woah"
 6.43 all three heads snap up       -> 6.50 all roar at once, until 8.1; water jumps; lightning 6.92, 7.43
 8.10 jaws close, wings settle, water drips, breathing; far lightning 8.80 on the left
"""
from flame_audio import Sound

s = Sound("sea-dragon", 9.8, clip="clips/dragon.mp4", space="outdoor")

eyes = s.event("eyes", 1.08)
up = s.event("up", 1.55)
left = s.event("left", 3.43)
right = s.event("right", 4.08)
mid = s.event("mid", 4.73)
above = s.event("above", 5.6)
face = s.event("face", 6.0)
all3 = s.event("all3", 6.5)


def dragon(name, at, seconds, size=8, young=3.0, pan=0.0, gain=0.0, breath=True):
    """One head: a torn scream that leaps up and sinks, a deep throat under it, a shriek on top, and the hills answering."""
    bend = [[0, 0.85], [min(0.25, seconds * 0.2), 1.25], [seconds, 0.7]]
    far = {"fx": "space", "kind": "canyon", "wet": 0.3, "dry": 1}
    if breath:
        s.layer(name + "/breath", "growl", at - 0.4, 0.42, gain - 13, pan=pan, who="dragon", size=size * 0.7, rough=0.4, breath=2.0, bus="creatures", why="it draws breath")
    s.layer(name + "/scream", "roar", at, seconds, gain, pan=pan, who="lion", size=young, rough=1.0, scream=1.0, breath=1.2, open=1.0,
            bus="creatures", chain=[{"fx": "speed", "rate": bend}, far], why="torn, leaps up, then sinks")
    s.layer(name + "/throat", "roar", at, seconds, gain - 4, pan=pan * 0.5, who="wyrm", size=size, rough=1.0, scream=0.5, bus="creatures",
            chain=[{"fx": "speed", "rate": bend}, far], why="how big it is; it bends with the scream, or it beats like a rotor")
    s.layer(name + "/shriek", "screech", at + 0.04, seconds * 0.95, gain - 6, pan=pan, size=3.0, rough=0.35, pitch=640, turn=-0.9, bus="creatures",
            chain=[{"fx": "chorus", "depth": 6, "rate": 0.7, "voices": 3, "blend": 0.4}, far], why="the unearthly part")


# the place: a moonlit sea that glows and rings a little
s.sea(0, size=1.8, crystal=0.5, gain=4)
s.layer("shore", "waves", 0, 2.0, [[0, -13], [1.2, -14], [1.55, -22], [2.0, -40]], size=1.0, rate=0.7, foam=0.6, crystal=0.6, why="the calm before")
s.layer("crystal-lap", "stream", 0, 1.7, [[0, -22], [1.4, -18], [1.7, -40]], size=0.8, crystal=0.9, pan=-0.3, why="ripples like little glasses", bus="water")
s.layer("glow", "aura", 0, 9.8, [[0, -22], [1.0, -20], [1.5, -19], [2.4, -25], [6, -28], [9.8, -26]], mood="water", size=4,
        why="light in the water")
s.sparkle(0.15, 1.3, turn=0.3, ring=0.3, gain=-5, pan=0.3, name="wave-glint")
s.layer("lantern-a", "scrape", 0.45, 0.35, -24, pan=0.15, material="metal", size=0.4, speed=0.5, why="the lantern swings")

# eyes open under the water, the person steps back
for i, (dt, pan, pitch) in enumerate([(0.0, -0.6, 330), (0.09, 0.6, 290), (0.17, 0.1, 247)]):
    s.layer(f"eyes-{i}", "release", eyes + dt, 1.0, -13, pan=pan, mood="ice", size=2, pitch=pitch, why="a pair of eyes lights up")
s.footsteps(1.18, 0.7, material="wood", pace=4, gain=-5)
s.charge(0.75, up, mood="water", size=5, hush=0.1, gain=-7, name="rise")

# the sea bursts
s.breach(up, size=8, crystal=0.45, gain=2)
s.layer("spires", "shatter", up + 0.05, 1.3, -6, material="crystal", size=3.5, count=70, hard=0.5, ring=0.35, why="spires of water, like crystal")
s.sparkle(up + 0.25, 1.9, turn=-0.5, ring=0.35, gain=-2, name="crystal-rain")
s.whoosh(2.0, size=8, speed=0.9, gain=-7, name="necks")

# "woahhhh"
s.say(2.38, "woahhhh", who="man", power=0.75, seconds=0.98, gain=4, name="woah")
s.splash(2.86, size=2, crystal=0.6, pan=-0.35, gain=-11, name="tail")

# three heads, one after another; light climbs each throat first.
# The names are takes: another name is another take. These six were the most roar-like of five or ten each.
s.charge(3.05, left, mood="water", size=3, hush=0, gain=-14, pan=-0.4, name="throat-l")
dragon("le", left - 0.03, 0.72, size=6, young=2.6, pan=-0.45, gain=1.5)
s.charge(3.62, right, mood="water", size=3, hush=0, gain=-14, pan=0.4, name="throat-r")
dragon("rb", right - 0.03, 0.75, size=7, young=2.0, pan=0.45, gain=1.5)
s.charge(4.27, mid, mood="water", size=4, hush=0, gain=-14, name="throat-m")
dragon("mb", mid - 0.03, 0.88, size=7, young=2.0, gain=2)

# from above
s.growl(above + 0.02, 0.45, who="dragon", size=9, gain=-3, name="over")
s.whoosh(5.96, size=5, speed=1.6, gain=-6, name="head-by")

# the face, the light growing on it
s.say(face + 0.01, "woah", who="man", power=0.6, seconds=0.42, gain=3, name="woah-2")
s.charge(6.12, all3, mood="water", size=6, hush=0.07, gain=-9, name="throats")

# all three at once, the voice rolling from head to head
s.burst(all3, mood="water", size=8, gain=0, name="blast")
s.impact(all3, size=8, material="crystal", debris=False, gain=0, name="blow")
dragon("xa", all3 - 0.02, 0.75, size=6, young=2.0, gain=5)
dragon("ya", 7.0, 0.7, size=5, young=1.8, pan=-0.6, gain=3, breath=False)
dragon("wa", 7.45, 0.8, size=7, young=2.2, pan=0.4, gain=5, breath=False)
s.layer("jets", "shatter", 6.6, 1.2, -9, material="crystal", size=2.5, count=60, hard=0.5, ring=0.3, why="crystal spray thrown up by the roar", bus="water")
s.splash(6.62, size=4, crystal=0.7, pan=-0.5, gain=-9, name="jet-l")
s.splash(6.72, size=4, crystal=0.7, pan=0.5, gain=-10, name="jet-r")
s.lightning(6.92, size=3, height=300, pan=0.15, gain=-13, name="bolt-1")
s.lightning(7.43, size=2.5, height=500, pan=0.3, gain=-14, name="bolt-2")

# afterwards
s.wings(8.05, 0.9, size=6, gain=-6, name="settle")
s.layer("dripping", "drops", 7.9, 1.8, -8, size=1.2, rate=[[0, 22], [1.8, 5]], crystal=0.7, why="water runs off it", bus="water")
s.growl(8.4, 0.95, who="dragon", size=9, gain=-6, name="breath")
s.lightning(8.8, size=2, height=2200, pan=-0.6, gain=-13, name="bolt-far")
s.splash(8.82, size=1.5, crystal=0.6, pan=-0.4, gain=-9, name="lap")
s.sparkle(8.5, 1.2, turn=-0.4, ring=0.4, gain=-10, name="last-glint")

# the water steps back once the heads start to roar
s.level("breach/pouring", -5)
s.level("breach/streams", -5)
s.climax(all3)      # after every hit has been added
s.save()
