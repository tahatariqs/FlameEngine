"""Sword: a holy blade is called up, wound tight, dropped, and left humming in lava.
Run `flame audio make sword` after every change."""
from flame_audio import Sound

s = Sound("sword", 6.2, clip="clips/sword.mp4", space="arena", phones=0.7)

spark = s.event("spark", 0.0)          # gold spark at the hand
floor = s.event("floor", 0.38)         # the thread reaches the floor, a circle lights
star = s.event("star", 0.433)          # blue star above the hand
dial = s.event("dial", 0.533)          # flash: the spiked golden dial opens, the sword is there
push = s.event("push", 1.4)            # camera rushes in on the vortex
back = s.event("back", 2.083)          # camera snaps back, the vortex dies
lock = s.event("lock", 2.40)           # the dial closes into a star at the tip
freeze = s.event("freeze", 2.60)       # black and white frames, the blade drops
land = s.event("land", 2.733)          # it hits
spikes = s.event("spikes", 2.90)       # crystals burst out of the ground
gleam = s.event("gleam", 5.533)        # the hilt flashes gold

# 1. The place.
s.wind(0, speed=0.7, howl=0.35, gain=-5, name="wind")

# 2. Gold thread, floor circle, blue star.
s.ignite(spark + 0.01, 0.35, size=0.7, gain=-12, pan=-0.2, name="spark")
s.threads(spark + 0.03, 0.36, count=5, size=1, mood="holy", gain=-8, pan=0.1, name="thread")
s.seal(floor, mood="fire", size=1.2, gain=-14, pan=0.1, name="circle")
s.blink(star, mood="ice", size=1.6, gain=-9, name="star")

# 3. The dial and the sword arrive.
s.seal(dial, mood="holy", size=3, gain=-7, name="dial")
s.draw(dial + 0.03, size=2.2, ring=1.3, gain=-5, name="draw")

# 4. The vortex winds up.
s.charge(dial + 0.12, back + 0.03, mood="holy", size=5, power=1.4, gain=-5, hush=0, name="charge")  # no hush: the only silence is before the hit
s.layer("vortex/body", "beam", dial + 0.1, 1.65, [[0, -14], [0.35, -5], [0.8, -4], [1.45, -3], [1.65, -22]], mood="holy", size=3,
        chain=[{"fx": "highpass", "hz": [[0, 180], [1.5, 420]]}, {"fx": "phaser", "rate": 0.9, "blend": 0.5}], why="the blue and gold streaks turn into one spinning wall")
s.layer("vortex/streaks", "orbiters", dial + 0.1, 1.55, [[0, -26], [0.8, -19], [1.4, -15], [1.55, -22]],
        size=5, count=2, rate=[[0, 1.0], [1.5, 2.6]], pitch=240, mood="holy", bright=0.3, why="two big streaks circle the blade")
for t, g, p, z in ((0.70, -10, -0.4, 1.8), (0.98, -7, 0.4, 2.0), (1.22, -4, -0.5, 2.3), (1.46, -6, 0.5, 2.6),
                   (1.64, -6, -0.6, 2.9), (1.80, -6, 0.6, 3.2), (1.94, -5, -0.6, 3.5)):
    s.whoosh(t, size=z, speed=2.6, edge=0.35, gain=g - 5, pan=p, name="spin%d" % round(t * 100))
    s.layer("edge%d" % round(t * 100), "blade", t - 0.06, 0.4, g - 3, size=z * 0.7, hard=0.6, ring=0.35, speed=2.5, pan=p, why="the blade sings as it comes round")
s.electricity(0.68, 1.45, power=1.0, size=1.4, rate=[[0, 5], [1.4, 11]], gain=-14, name="arcs")
s.clock(dial + 0.1, 1.45, rate=[[0, 6], [1.45, 22]], size=1.0, gain=-17, name="ticks")
s.layer("float/stones", "rubble", 1.2, 1.4, -20, material="stone", size=0.6, rate=[[0, 3], [1.3, 9]], why="stones lift off the floor")

# 5. Camera snaps back, the dial closes, the blade hangs there.
s.whoosh(back + 0.02, size=4, speed=2.6, gain=-6, name="snapback")
s.layer("lock/ting", "strike", lock, 0.9, -13, material="crystal", size=0.8, hard=0.7, ring=0.8, why="the dial closes into a star")
s.aura(back + 0.1, 0.55, mood="holy", size=2, gain=-6, name="hang")

s.layer("freeze/breath", "suck", back + 0.15, freeze - back - 0.15, -10, size=4, power=1.2, why="the air is pulled out before the black and white frames")

# 6. A breath, then everything.
s.hush(freeze, land - freeze)
s.impact(land, size=9, material="stone", mood="holy", power=1.6, debris=False, name="hit")
s.explosion(land, size=5, mood="holy", debris=None, fire=False, gain=-7, name="blast")
s.layer("hit/blade", "strike", land + 0.01, 2.6, -10, material="steel", size=5, hard=0.8, ring=1.4, why="the sword itself rings", bus="weapons")

# 7. Crystals, stones, boulders past the camera.
s.shatter(spikes, material="crystal", size=3, gain=-3, name="crystals")
for t, z, p in ((2.93, 4.0, -0.5), (3.02, 3.2, 0.45), (3.13, 2.4, -0.2)):
    s.layer("spike%d" % round(t * 100), "strike", t, 0.7, -9, material="crystal", size=z, hard=0.8, ring=0.5, pan=p, why="a crystal spike shoots up")
s.layer("ground/crack", "fracture", 2.98, 0.9, -8, material="stone", size=4, rate=[[0, 26], [0.9, 5]], rough=0.7, why="the floor splits outward from the blade")
s.layer("ground/shake", "rumble", 2.95, 1.6, [[0, -12], [1.6, -26]], size=5, rough=0.4, why="the ground still moving")
s.whoosh(3.62, size=3, speed=1.8, gain=-5, pan=0.6, name="boulder1")
s.whoosh(4.06, size=4.5, speed=1.8, gain=1, pan=-0.7, name="boulder2")
s.whoosh(4.27, size=4, speed=1.8, gain=0, pan=0.5, name="boulder3")
# Stones land one by one, by hand: an even stream of pieces would sound like water.
for i, (t, z, g, p) in enumerate(((3.46, 2.4, -9, 0.4), (3.80, 3.2, -8, -0.4), (4.17, 5.0, -5, -0.7), (4.38, 6.0, -4, 0.5),
                                  (4.66, 2.6, -8, -0.4), (4.97, 3.4, -7, 0.6), (5.33, 2.0, -12, -0.5))):
    n = "stone%d" % (i + 1)
    s.layer(n + "/thud", "boom", t, 0.7, g - 1, size=z * 0.45, hard=0.35, bright=0.25, pan=p, why="a stone lands, with its weight")
    s.layer(n + "/knock", "strike", t, 0.5, g - 6, material="concrete", size=z * 1.6, hard=0.3, ring=0.5, pan=p, why="stone on stone")
    s.layer(n + "/roll", "rubble", t + 0.05, 0.35, g - 9, material="stone", size=z * 0.7, rate=[[0, 22], [0.3, 4]], hard=0.35, pan=p, why="it breaks and settles")

# 8. The red ring sweeps round, the floor turns to lava, the blade hums.
s.layer("ring/sweep", "orbiters", 3.5, 1.5, [[0, -24], [0.4, -14], [1.0, -16], [1.5, -32]], size=3, count=2,
        rate=[[0, 2.2], [1.5, 0.9]], mood="fire", bright=0.35, why="the red ring goes round the sword")
s.fire(3.7, 2.5, size=2.5, gain=-12, name="lava")
s.layer("lava/bed", "rumble", 3.6, 2.6, [[0, -30], [1.0, -18], [2.6, -20]], size=4, rough=0.3, why="molten ground turning over")
s.aura(3.9, 2.3, mood="holy", size=3, gain=-8, name="hum")

# 9. The gleam.
s.draw(gleam, size=1.8, ring=1.2, gain=-3, name="gleam")
s.burst(gleam, mood="holy", size=1.6, gain=-9, name="shine")
s.sparkle(gleam + 0.05, 0.6, turn=0.4, ring=0.5, gain=-8, name="glitter")
s.layer("pebble", "strike", 5.77, 0.3, -20, material="stone", size=0.5, hard=0.5, why="a last stone drops into the lava")

s.climax(land)  # last: blocks added after it would fail
s.save()
