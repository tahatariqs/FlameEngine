"""Sea dragon. Run `flame audio make sea-dragon` after every change."""
from flame_audio import Sound

s = Sound('sea-dragon', 9.8, clip='clips/dragon.mp4', about='the water should sound mistycal like crystals and the people should say woahhhh and then the dragon sound should be a crazy roar similar to the minecraft ender dragon', space="outdoor", tilt=0.3)

# What the pictures show, in order.
eyes = s.event("eyes", 1.17)      # six eyes light up under the wave
up = s.event("up", 1.57)          # white flash, the sea bursts, crystal crown of water
left = s.event("left", 3.44)      # left head opens
right = s.event("right", 4.09)    # right head opens
middle = s.event("middle", 4.74)  # middle head opens
above = s.event("above", 5.65)    # cut: between the heads, down on the pier
face = s.event("face", 6.02)      # cut: the man looks up, silence
all3 = s.event("all3", 6.53)      # black and white flash, all three roar
bolt1 = s.event("bolt1", 6.93)    # lightning behind the necks, right of the middle
bolt2 = s.event("bolt2", 7.42)    # second flash
shut = s.event("shut", 8.1)       # mouths close
bolt3 = s.event("bolt3", 8.83)    # far lightning, left

# 1. The place: a sea that glints.
s.sea(0, size=1.8, crystal=0.6, wind=0.4, gain=6)
s.level("sea/lapping", 6)
s.layer("glints", "drops", 0.1, 1.35, [[0, -12], [1.2, -6]], size=0.7, rate=[[0, 5], [1.3, 16]], crystal=1.0, bus="water", why="drops of glass on the calm sea")
s.layer("glassy", "stream", 0, 9.8, [[0, -8], [1.4, -4], [3.3, -5], [5.7, -3], [6.4, -9], [8.0, -2], [9.8, -9]], size=0.8, crystal=1.0,
        chain=[{"fx": "highpass", "hz": 1200}, {"fx": "chorus"}], bus="water", why="the sea itself is made of little glasses")
s.layer("moonlight", "aura", 0, 1.5, [[0, -34], [0.8, -24], [1.4, -20]], mood="water", size=2, why="light in the wave")

# 2. Something is under the wave.
s.layer("swell", "rumble", 0.5, 1.1, [[0, -34], [1.0, -14], [1.1, -40]], size=7, why="the wave lifts")
s.seal(eyes, mood="water", size=2, gain=-13, name="eyes")
s.land(1.36, material="wood", size=0.8, gain=-8, name="step-back")   # he stumbles back on the planks
s.hush(up - 0.14, 0.14)

# 3. The sea bursts, crystal crown, necks climb out.
s.breach(up, size=8, crystal=0.6, gain=-1)
s.level("breach/sub", -6); s.level("breach/weight", -7); s.level("breach/glass", 6); s.level("breach/pouring", 7)
s.level("breach/burst", 4); s.level("breach/second", 5); s.level("breach/streams", 6)
s.shatter(up + 0.2, material="crystal", size=4, gain=-6, name="crown")
s.sparkle(up + 0.35, 1.9, turn=-0.6, ring=0.25, gain=-1, name="crystal-rain")
s.layer("glass-rain", "drops", up + 0.3, 1.9, [[0, 0], [1.9, -2]], size=1.0, rate=[[0, 45], [1.9, 14]], crystal=1.0, bus="water", why="the crown falls back as glass")
s.layer("glass-dust", "shatter", up + 0.55, 1.6, -3, material="crystal", size=2, count=220, hard=0.2, ring=0.5, chain=[{"fx": "fades", "start": 0.35, "end": 0.6}], bus="water", why="splinters of water")
s.body(up + 0.35, 1.3, size=8, material="stone", gain=-9, name="necks")
s.wings(2.2, 0.8, size=8, gain=-9)

# 4. The people.
s.say(2.3, "woahhhh", who="people", seconds=1.2, power=0.8, gain=2, name="woah")

# 5. One head after another, the throat lights up first.
s.charge(3.12, left, mood="water", size=2, hush=0, gain=-12, pan=-0.4, name="glow-left")
s.roar(left, 0.9, who="void", size=5, gain=-2, pan=-0.55, name="roar-left")
s.take("roar-left", 5)
s.level("roar-left/echo", -6)
s.charge(3.66, right, mood="water", size=2, hush=0, gain=-14, pan=0.4, name="glow-right")
s.roar(right, 0.9, who="void", size=6, gain=-2, pan=0.55, name="roar-right")
s.take("roar-right", 5)
s.level("roar-right/echo", -6); s.level("roar-right/breath", -16)
s.charge(4.28, middle, mood="water", size=3, hush=0, gain=-13, name="glow-middle")
s.roar(middle, 1.0, who="void", size=7, gain=0, name="roar-middle")
s.take("roar-middle", 11)
s.level("roar-middle/breath", -16); s.level("roar-middle/echo", -3)

s.feel("roar-left", brighter=0.2, angrier=0.4); s.feel("roar-right", brighter=0.2, angrier=0.4); s.feel("roar-middle", brighter=0.4)
s.whoosh(3.96, size=5, speed=1.5, gain=-8, name="swing")   # the camera swings from the left head to the right

# 6. From above, then his face: almost nothing.
s.growl(above, 0.4, who="void", size=8, gain=-8, name="growl-above")
s.layer("glints-above", "drops", above, 0.75, -4, size=0.7, rate=22, crystal=1.0, bus="water", why="the sea far below glitters")
s.say(face + 0.06, "gasp", who="man", gain=-4, name="gasp")
s.take("gasp", 2)
s.hush(all3 - 0.14, 0.14)

# 7. All three at once.
s.impact(all3, size=8, material="crystal", mood="water", debris=False, gain=0, name="blast")
s.roar(all3 + 0.04, 1.15, who="void", size=8, scream=1.0, gain=4, name="roar-all")
s.take("roar-all", 9)
s.feel("roar-all", brighter=0.3, angrier=0.4)
s.level("roar-all/echo", -5)
s.roar(bolt1, 0.95, who="void", size=5, scream=1.0, gain=2, pan=-0.5, name="roar-l2")
s.roar(bolt2, 0.8, who="void", size=6, scream=1.0, gain=2, pan=0.5, name="roar-r2")
s.take("roar-l2", 3); s.take("roar-r2", 2)
s.level("roar-l2/breath", -20); s.level("roar-r2/breath", -20)
s.level("roar-l2/echo", -5)
s.feel("roar-l2", brighter=0.4); s.feel("roar-r2", brighter=0.4)
s.splash(all3 + 0.15, size=6, crystal=0.45, gain=-3, name="spouts")
s.lightning(bolt1, size=3, height=300, gain=4, pan=0.25, name="bolt1")
s.lightning(bolt2, size=3, height=300, gain=1, pan=-0.25, name="bolt2")

# 8. After it.
s.layer("falling", "drops", shut - 0.1, 1.6, 0, size=1.2, rate=[[0, 22], [1.6, 3]], crystal=0.8, bus="water", why="water falling off it")
s.sparkle(shut + 0.1, 1.5, turn=-0.4, ring=0.25, gain=-1, name="last-glints")
s.splash(8.78, size=1.5, crystal=0.6, gain=-8, pan=-0.3, name="coil")
s.lightning(bolt3, size=2, height=900, gain=-9, pan=-0.6, name="far-bolt")
s.growl(8.9, 0.8, who="void", size=8, gain=-9, name="growl-end")
s.level("bolt1/thunder", -11); s.level("bolt2/thunder", -9)   # leave the last seconds to the crystal water
s.climax(all3 + 0.06)

s.save()
