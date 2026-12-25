"""Frost sword. Run `flame audio make frost-sword` after every change.

Cue sheet (seconds in the clip)
 0.00        night, ruined arches                         wind, very quiet
 0.03-0.37   gold spark at the wrist throws a light string  flight, small
 0.40        rune circle opens on the floor                small bell seal
 0.53        blue star over the hand, flash                ice burst
 0.57        sword and spiked wheel appear                 draw, wheel locks
 0.65-2.10   sword spins faster, arcs, camera pushes in    spin + charge + arcs + ratchet
 1.25-2.60   stones lift off the floor                     pebbles
 2.10        camera snaps back, the spin lets go           whoosh
 2.27-2.60   wheel shrinks into the tip, arm comes down    pull in, cloth
 2.63-2.73   black and white, nothing moves                silence
 2.73        THE HIT: sword into the stone floor           impact + ice burst
 2.80-3.20   crystals shoot up                             spikes
 3.00-5.30   slabs fly up and land                         boulders, debris
 3.60 3.95 4.10 4.28  stones pass the camera               whooshes, L R L R
 3.70-4.95   ring of fire circles the sword                orbiting streaks
 3.80-end    lava in the cracks and the crater             low fire
 4.20-end    the sword stands and hums                     aura
 5.56        gleam on the hilt                             ring + glitter
 5.85        last pebble drops into the crater             small knock
"""
from flame_audio import Sound

s = Sound("frost-sword", 6.2, clip="clips/sword.mp4", space="canyon", phones=1, width=1.3,
          about="My clip is clips/sword.mp4. It has no sound. make some cool sounds for it")

rune = s.event("rune", 0.39)
star = s.event("star", 0.533)
snap = s.event("snap", 2.10)
black = s.event("black", 2.633)
hit = s.event("hit", 2.733)
gleam = s.event("gleam", 5.56)

# the place
s.wind(0, speed=0.9, howl=0.5, gain=3)

# the cast
s.layer("spark", "release", 0.05, 0.4, -15, mood="holy", size=0.7, power=0.8, chain=[{"fx": "highpass", "hz": 300}], pan=0.1, why="the light catches at the wrist", bus="abilities")
s.layer("spark/snap", "arc", 0.05, 0.14, -17, size=0.6, rate=30, why="it crackles", bus="abilities")
s.flight(0.05, rune, mood="holy", size=0.8, gain=-6, pan=0.2)
s.seal(rune, mood="holy", size=2, gain=-11, pan=0.15)
s.level("seal/bell", -5)
s.burst(star, mood="ice", size=3, gain=-8)
s.feel("burst", shorter=0.8)
s.level("burst/light", -1)
s.level("burst/snap", 7)
s.level("burst/wave", 4)
s.draw(star + 0.04, size=2, ring=0.5, gain=-4)

# the sword spins up
s.spin(0.65, snap - 0.65, size=3, turns=(3, 8), mood=None, gain=4)
for n, db in ((1, -2), (2, -2), (3, -2), (4, -1), (6, 1), (7, 2), (8, 1)):      # it climbs all the way
    s.level(f"spin/pass-{n}", db)
for n in range(1, 8):                                                       # more air, less singing
    s.level(f"spin/edge-{n}", -7 if n < 4 else -3)
s.charge(0.8, snap, mood="electric", size=4, power=1.1, hush=0, gain=-6)
s.electricity(0.7, 1.4, power=0.9, size=1.5, rate=[[0, 5], [1.4, 11]], gain=-10)
s.clock(0.6, 1.1, rate=[[0, 5], [1.1, 9]], size=2.5, material="metal", gain=-12)
s.layer("lift", "rubble", 1.25, 1.35, [[0, -22], [0.85, -12], [1.35, -16]], material="stone", size=0.8,
        rate=[[0, 4], [0.9, 16], [1.35, 9]], why="stones leave the floor", bus="destruction")

# it lets go, the wheel folds into the tip
s.whoosh(snap + 0.02, size=4, speed=1.8, gain=-6, name="snapback")
s.layer("fold", "suck", 2.2, black - 2.2, -11, size=4, power=1.2, bright=0.6, why="the wheel shrinks into the point")
s.cloth(2.56, 0.25, size=1, gain=-8)

# black and white: everything stops
s.hush(black, hit - black)

# the hit
s.impact(hit, size=8, material="stone", mood="ice", power=1.6)
s.climax(hit, lift=6)
s.level("impact/sub", -5)
s.level("impact/contact", 3)
s.explosion(hit, size=6, mood="ice", fire=False, debris=None, gain=-4)
s.level("explosion/sub", -6)
s.level("impact/snap", -4)
s.layer("light", "release", hit + 0.05, 1.3, -8, mood="ice", size=4, power=1.4, chain=[{"fx": "highpass", "hz": 600}, {"fx": "width", "amount": 1.6}],
        why="the fan of light opens", bus="impacts")
s.spikes(hit + 0.15, 0.6, count=5, size=4, material="crystal", gain=1)
for n in ("spikes", "spikes-2", "spikes-3", "spikes-4", "spikes-5"):     # a row of even cracks is heard as gunfire
    s.level(n + "/crack", -14)
    s.level(n + "/ground", -5)
    s.level(n + "/rush", 4)
s.level("spikes-6/splinters", 1)
s.level("spikes-4", -4)
s.layer("blade", "strike", hit + 0.02, 2.6, [[0, -13], [0.6, -6], [2.6, -11]], material="steel", size=4, hard=0.8, ring=2,
        chain=[{"fx": "highpass", "hz": 480}],
        why="the sword keeps ringing in the stone", bus="weapons")

# what it threw up
s.debris(3.45, 1.3, material="stone", size=3, gain=-4)
s.boulders(3.75, 1.55, count=5, size=4, material="stone", gain=-1)
s.level("boulders-5", -4)
for t, size, pan, gain in ((3.60, 2.5, -0.7, -3), (3.95, 2.5, 0.8, -8), (4.10, 3.5, -0.9, -5), (4.30, 3.5, 0.5, -7)):
    s.whoosh(t, size=size, speed=2.4, pan=pan, gain=gain, name=f"pass{round(t * 100)}")
s.layer("firering", "orbiters", 3.65, 1.4, [[0, -26], [0.3, -13], [0.9, -14], [1.4, -34]], mood="fire", size=3, rate=1.6, count=4,
        why="a ring of fire turns round the sword", bus="abilities")

# after it
s.layer("lava", "fire", 3.7, 2.5, [[0, -30], [1.1, -11], [2.5, -9]], size=5, crackle=0.15, rough=0.7, why="the crater glows and breathes", bus="ambience")
s.layer("lava/bubbles", "underwater", 4.3, 1.9, [[0, -30], [0.6, -13], [1.9, -13]], size=4, rate=9, rough=0.6, why="thick bubbles in the crater", bus="ambience")
s.aura(3.9, 2.3, mood="ice", size=2, gain=-6)
s.layer("shine", "blade", gleam, 0.64, -6, size=1.4, hard=0.7, ring=1.4, speed=3, why="light runs along the hilt", bus="weapons")
s.layer("shine/bell", "strike", gleam + 0.01, 0.63, -13, material="bell", size=0.7, hard=0.4, ring=1.5, why="a warm golden note under it", bus="weapons")
s.sparkle(gleam + 0.05, 0.58, turn=0.4, ring=0.8, gain=-10)
s.layer("pebble", "strike", 5.85, 0.3, -20, material="dirt", size=0.5, hard=0.3, pan=-0.05, why="the last pebble sinks in", bus="destruction")
s.save()
