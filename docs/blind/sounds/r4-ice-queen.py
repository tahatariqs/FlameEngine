"""Ice queen. Run `flame audio make ice-queen` after every change."""
from flame_audio import Sound

s = Sound('ice-queen', 9.6, clip='clips/icequeen.mp4', about='It has no sound. make some cool sounds for it', space="outdoor", phones=0.8, tilt=0.15, loudness=-12)

# CUE SHEET (what the pictures show)
# 0.00-0.30  a pirate with a raised sword runs past the camera, close, on the left. Night, still sea, two ships.
# 0.05       a star of cold light in the queen's hand; 0.35-1.50 a snowflake grows out of it (0.90 cut: close-up)
# 1.55       she throws her arms open: flash, light grid races over the ground
# 1.63-2.60  swirls of ice wind circle her: 1.70 1.97 2.10 2.22 2.45 2.60. Pirates charge from every side, yelling
# 2.63       low angle, she hangs in the air; 2.70 star in the raised hand; 2.83 she drops
# 2.933      SLAM. ice bursts from the ground, ring runs outward, every pirate frozen in the middle of a yell
# 3.10-3.50  second wave of spikes, right beside the camera, then the tall ones in the middle
# 3.50-3.95  chips of ice drift down. silence
# 3.98       close-up: a pirate inside the ice
# 4.48       the queen between the frozen men, 5.00 close-up, 5.33 star in the hand, purple veins crawl over the ice
# 5.617      she flicks her hand: purple flash and ring
# 5.70-6.00  far away, the light goes out, black
# 6.033      CLIMAX. everything shatters, purple blast, pirates thrown
# 6.45-6.60  big pieces fly past the camera
# 6.63-7.35  slow motion: she stands with open arms, ice hangs behind her
# 7.35       real speed again: pieces and pirates come down, 7.35-8.2
# 8.00-9.00  camera rises: the ground is one huge glowing snowflake. 8.30 a star lower left, 8.95 she glows
# 9.10-9.60  calm

flake = s.event("flake", 0.90)
cast = s.event("cast", 1.55)
slam = s.event("slam", 2.933)
frozen = s.event("frozen", 3.983)
snap = s.event("snap", 5.617)
blast = s.event("blast", 6.033)
slowmo = s.event("slowmo", 6.633)
back = s.event("back", 7.35)
crest = s.event("crest", 8.95)

# 1. The place
s.wind(0, speed=0.9, howl=0.35, gain=3)
s.sea(0, size=1, crystal=0.2, wind=0.3, gain=-5)

# 2. The pirates charge
s.whoosh(0.17, size=2.5, speed=2.5, pan=-0.7, gain=-4, name="runner")
s.footsteps(0.0, 0.9, material="water", pace=5.5, size=1.3, gain=-6, pan=-0.5, name="steps-near")
s.say(0.08, "hiyah", who="man", power=0.9, pan=-0.5, gain=-6, name="yell-near")
s.footsteps(1.6, 1.25, material="water", pace=8, size=1.3, gain=-6, name="steps-all")
s.say(1.68, "hiyah", who="people", power=1, gain=-8, pan=0.35, name="yell-right")
s.say(1.92, "heyyyy", who="crowd", power=1, seconds=0.95, gain=-8, name="yell-all")
s.say(2.18, "ahhhh", who="man", power=1, seconds=0.7, gain=-9, pan=-0.5, name="yell-left")

# 3. The snowflake grows
s.sparkle(0.06, 0.8, turn=0.5, ring=0.6, gain=-5, pan=-0.15, name="star-hand")
s.aura(0.2, 1.35, mood="ice", size=2, gain=-6, name="flake-hum")
s.shatter(flake, material="crystal", size=0.4, gain=-15, pan=-0.25, name="flake-crackle")
s.sparkle(flake, 0.6, turn=0.8, ring=0.35, gain=-8, pan=-0.25, name="flake-grow")

# 4. She opens her arms, the wind of ice
s.burst(cast, mood="ice", size=4, power=1.1, gain=-8, name="cast")
s.charge(1.62, slam, mood="ice", size=5, power=1.2, hush=0.13, gain=-2, name="storm")
for i, (t, size, pan) in enumerate([(1.72, 3, -0.6), (1.97, 3.5, 0.6), (2.12, 3, -0.4), (2.24, 4, 0.5), (2.45, 4, -0.7), (2.58, 5, 0.7)]):
    s.whoosh(t, size=size, speed=2.2, pan=pan, gain=-9 + i * 1.2, name=f"swirl-{i + 1}")

# 5. Slam, ice everywhere
s.sparkle(2.66, 0.25, turn=0.6, ring=0.4, gain=2, name="star-raised")
s.impact(slam, size=7, material="stone", power=1.3, debris=False, gain=1, name="slam")
s.shatter(slam + 0.01, material="ice", size=3.5, gain=0, name="slam-ice")
s.burst(slam, mood="ice", size=6, power=1.3, gain=-6, name="frost")
# spikes by hand: near ones left and right, the last one tall in the middle
for i, (t, size, pan, db) in enumerate([(3.10, 3, 0.7, 0), (3.17, 3.5, -0.7, 0), (3.30, 4, 0.4, 0), (3.45, 6, 0.05, 1)]):
    s.layer(f"spike-{i + 1}/burst", "shatter", t, 0.9, gain=db - 4, pan=pan, material="crystal" if i % 2 else "ice", size=size * 0.5, count=22 + 6 * i, hard=0.8, ring=0.5, why="ice shoots up")
s.sparkle(3.62, 0.5, turn=-0.4, ring=0.4, gain=-8, name="chips")

s.whoosh(3.42, size=6, speed=4, gain=-3, name="spike-rush")
s.feel("slam", shorter=0.4)

# 6. Frozen
s.crumble(frozen, 0.9, size=1.5, material="ice", gain=-7, name="creak")
s.layer("frozen/tone", "strike", frozen, 1.2, gain=-13, material="crystal", size=5, hard=0.4, ring=0.9, why="a cold ring on the cut")
s.aura(4.45, 1.15, mood="ice", size=3, gain=-6, name="queen-hum")

# 7. The flick of a hand
s.sparkle(5.33, 0.22, turn=0.6, ring=0.25, gain=-7, pan=-0.2, name="star-flick")
s.take("star-flick", 6)
s.electricity(5.0, 0.62, power=0.7, size=1.5, rate=16, gain=-10, name="veins")
s.layer("snap/click", "crack", snap, 0.15, gain=-5, size=0.5, hard=1, bright=0.8, why="the flick")
s.burst(snap, mood="arcane", size=3, power=0.8, gain=-7, pan=-0.2, name="snap-burst")
s.layer("snap/pull", "suck", 5.70, 0.26, gain=-8, size=5, power=1.5, why="the light goes out of the world")
s.hush(5.87, 0.16)

# 8. Everything breaks
s.climax(blast)
s.explosion(blast, size=9, mood="arcane", debris=None, fire=False, name="blast")
s.feel("blast", shorter=1.0)
s.level("blast/roll", -14)
s.shatter(blast + 0.02, material="ice", size=4, gain=1, name="break")
s.shatter(blast + 0.10, material="glass", size=3, gain=-6, name="break-bright")
s.say(blast + 0.22, "noooo", who="people", power=0.9, seconds=0.8, gain=-3, name="thrown")
s.whoosh(6.52, size=4, speed=3, pan=0.6, gain=5, name="shard")
s.take("thrown", 8)

# 9. Slow motion
s.muffle(slowmo, back - slowmo, hz=1800)
s.layer("slowmo/drone", "warp", slowmo, 0.75, gain=-9, size=6, turn=-0.5, why="time drags")
s.aura(slowmo, 0.75, mood="ice", size=5, gain=-4, name="slow-ice")
s.say(slowmo + 0.08, "oooohh", who="woman", power=0.35, seconds=0.75, gain=-9, name="slow-voice")
s.take("slow-voice", 3)

# 10. It all comes down
for i, (t, size, pan, db) in enumerate([(7.42, 1.7, 0.5, -4), (7.60, 1.4, -0.6, -6), (7.80, 2.2, 0.75, -3), (8.12, 1.2, -0.3, -8)]):
    s.layer(f"landing-{i + 1}/ice", "shatter", t, 0.75, gain=db, pan=pan, material="crystal", size=size, count=26, hard=0.8, ring=0.45, why="a big piece lands and breaks")
    s.layer(f"landing-{i + 1}/thud", "boom", t, 0.6, gain=db - 5, pan=pan, size=size, hard=0.3, bright=0.2, why="its weight")
s.debris(back + 0.1, 0.9, material="crystal", size=0.7, gain=-9, name="pieces")
s.layer("pirate-1/fall", "punch", 7.92, 0.5, gain=-6, pan=0.6, power=1.4, bright=0.1, size=2.5, why="a pirate hits the ice")
s.layer("pirate-1/armor", "strike", 7.94, 0.4, gain=-17, pan=0.6, material="armor", size=0.8, hard=0.5, ring=0.3, why="his sword and buckles")
s.layer("pirate-2/fall", "punch", 8.24, 0.5, gain=-6, pan=-0.6, power=1.4, bright=0.1, size=2.5, why="a pirate hits the ice")
s.layer("pirate-2/armor", "strike", 8.26, 0.4, gain=-17, pan=-0.6, material="armor", size=0.8, hard=0.5, ring=0.3, why="his sword and buckles")

# 11. The snowflake on the ground
s.charge(7.95, crest, mood="ice", size=3, power=0.6, hush=0, gain=-12, name="crest-rise")
s.burst(crest, mood="ice", size=4, power=0.6, gain=-10, name="crest")
s.sparkle(8.27, 0.3, turn=0.6, ring=0.4, gain=-8, pan=-0.6, name="star-left")
s.sparkle(crest, 0.6, turn=0.3, ring=0.8, gain=-9, name="last-star")
s.aura(8.0, 1.6, mood="ice", size=4, gain=-8, name="ground-hum")

s.save()
