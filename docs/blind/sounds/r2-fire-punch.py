"""Punch: a burning fist, a leap, one blow that breaks the arena. Run `flame audio make punch` after every change."""
from flame_audio import Sound

s = Sound("punch", 9.1, clip="clips/punch.mp4", about="make some cool sounds for it", space="arena")

# Moments, read from single frames of the clip.
glint = s.event("glint", 0.067)        # a spark on the clenched fist
light1 = s.event("light1", 0.233)      # the fist catches fire
light2 = s.event("light2", 0.683)      # it flares up
stomp = s.event("stomp", 1.117)        # third flare, dust and a ring on the floor
pillar = s.event("pillar", 1.817)      # the fire wheel bursts into a pillar, stones lift
close = s.event("close", 2.367)        # cut: his face, lightning beside him, people behind
leap = s.event("leap", 2.92)           # he jumps
blue = s.event("blue", 3.1)            # blue flash, he hangs in the air
dive = s.event("dive", 3.6)            # he comes down
hit = s.event("hit", 3.64)             # black and white frame: fist on the ground
blast = s.event("blast", 3.985)        # the ground goes up
ring = s.event("ring", 4.45)           # wide shot, the shock ring flashes
rock = s.event("rock", 5.24)           # a stone flies past the camera
thrown = s.event("thrown", 6.17)       # someone who stood too close lands in the fire
slab = s.event("slab", 6.4)            # a slab lands on the rim, right
last_rock = s.event("last_rock", 7.2)  # a boulder lands in front, left
raise_ = s.event("raise", 7.6)         # he lifts the fist
light3 = s.event("light3", 7.767)      # it lights once more

# 1. The place.
s.wind(0, speed=0.8, howl=0.3, gain=9, name="night")

# 2. The fist lights up in three steps, each one bigger.
s.sparkle(glint, 0.3, gain=-8, name="glint")
s.ignite(light1, 0.7, size=1.5, gain=-5, name="light1")
s.punch(light1, power=0.6, size=1.2, mood="fire", gain=-11, name="light1-thump")
s.fire(0.3, 1.6, size=1.5, gain=4, name="fist-fire")
s.ignite(light2, 0.8, size=2.2, gain=-3, name="light2")
s.punch(light2, power=0.8, size=1.6, mood="fire", gain=-6, name="light2-thump")
s.whoosh(1.09, size=1.5, speed=2.0, pan=0.3, gain=-6, name="camera")
s.impact(stomp, size=2, material="stone", mood="fire", gain=-7, name="stomp")

# 3. The wheel of fire winds up and bursts.
s.spin(stomp + 0.08, pillar - stomp - 0.14, size=3, turns=(3, 11), blade=False, mood="fire", gain=4, name="wheel")
s.burst(pillar, mood="fire", size=5, gain=0, name="pillar-burst")
s.ignite(pillar + 0.02, 1.2, size=5, gain=0, name="pillar")
s.rumble(pillar, 1.1, size=5, gain=-6, name="ground")
s.electricity(pillar + 0.1, 0.95, power=1.2, size=2, gain=-3, pan=-0.4, name="arcs")
s.lightning(close, size=2, height=120, gain=-8, pan=-0.5, name="bolt")
s.say(close + 0.12, "gasp", who="people", gain=-8, pan=-0.3, name="people")

# 4. Up, and for a moment nothing.
s.whoosh(leap + 0.03, size=3, speed=1.6, gain=1, name="leap")
s.burst(blue, mood="electric", size=1.5, gain=-1, name="blue-flash")
s.lightning(blue, size=1, height=40, gain=-16, name="blue-edge")
s.charge(blue + 0.05, dive + 0.02, mood="fire", size=3, gain=-4, hush=0.05, name="hang")

# 5. The blow, a breath, and the ground goes.
s.punch(hit, power=1.6, size=3, gain=-2, name="fist")
s.impact(hit, size=3, material="stone", debris=False, gain=-6, name="blow")
s.feel("blow", shorter=0.8, sharper=0.4)
s.hush(blast - 0.15, 0.15)
s.explosion(blast, size=8, debris="stone", gain=2, name="blast")
s.climax(blast, lift=6)
s.crumble(blast + 0.35, 1.0, size=8, gain=-8, name="cracks")
s.feel("cracks", darker=0.4, softer=0.4)
s.layer("shock-ring", "shockwave", ring, 1.4, gain=-5, size=7, why="the ring runs out over the floor")

# 6. What went up comes down.
s.whoosh(rock, size=2, speed=2.5, pan=-0.3, gain=0, name="flyby")
s.say(thrown - 0.38, "ahhh", who="man", seconds=0.42, gain=-13, pan=-0.3, name="scream")
s.land(thrown, material="stone", size=2, gain=-4, pan=-0.2, name="body")
s.impact(slab, size=2.5, material="stone", gain=-12, pan=0.45, name="slab")
s.boulders(6.62, 0.5, count=2, size=2, gain=-8, name="stones")
s.impact(last_rock, size=2.5, material="stone", gain=-12, pan=-0.35, name="last-stone")
s.fire(4.5, 4.6, size=4, gain=5, name="crater-fire")
s.ignite(7.15, 0.6, size=3, gain=-9, name="flare")

# 7. He stands, and the fist lights once more.
s.cloth(raise_, 0.4, size=1.2, gain=-5, name="raise")
s.ignite(light3, 1.3, size=2.5, gain=-3, name="light3")
s.punch(light3, power=0.9, size=1.5, mood="fire", gain=-9, name="light3-thump")
s.aura(light3 + 0.1, 1.2, mood="fire", size=2, gain=-3, name="glow")

s.save()
