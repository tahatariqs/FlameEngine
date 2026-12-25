"""Ice queen. Pirates charge her over a frozen sea; she freezes them, snaps her fingers, and all of it shatters.

Cue sheet (seconds):
 0.00  night, frozen sea, cold wind; pirate runs past the camera on the left, others run in; glint in her hand
 0.90  close-up: a snowflake grows in her hand, until 1.52
 1.56  arms thrown out: burst, the rune lights up on the ice
 1.62  a vortex of ice wind goes round her, faster and faster; pirates charge, yelling; 2.2 it turns purple
 2.62  she is in the air, the vortex dies; 2.68 a star lights in her hand; 2.83 she slams it down
 2.94  FREEZE. Ice shoots up from the middle outward, 3.08 the big ones left and right of the camera
 3.45  it settles, ice dust hanging in the air
 3.98  close-up of a pirate inside the ice
 4.48  camera flies back between the crystals, a frozen pirate slides by on the left at 4.9
 5.00  she lifts her hand; 5.33 a glint at her fingers
 5.62  SNAP of the fingers, purple ring
 5.68  everything goes dark and holds its breath, hairline cracks run
 6.04  EVERYTHING SHATTERS. shockwave, ice flying, pirates thrown
 6.72  her face, calm, slabs of ice tumbling past the camera
 7.35  pieces come down, the giant snowflake glows on the floor; the camera climbs
 8.30  glints; floating crystals, purple sparks crawling along the lines; 9.25 last glint
"""
from flame_audio import Sound

s = Sound("icequeen", 9.6, clip="clips/icequeen.mp4", space="canyon", space_size=0.8, wet=0.8,
          loudness=-15, width=1.35,
          about="An ice queen freezes a charging band of pirates, snaps her fingers, and everything shatters. "
                "The person asked: make some cool sounds for it")

cast = s.event("cast", 1.56)
star = s.event("star", 2.683)
freeze = s.event("freeze", 2.94)
trapped = s.event("trapped", 3.983)
snap = s.event("snap", 5.62)
blast = s.event("blast", 6.04)

# ---- the place
s.wind(0, speed=1.1, howl=0.45, gain=5, name="cold-wind")

# ---- 0.0 the charge over the ice
s.footsteps(0.0, 0.4, material="snow", pace=6, size=1.6, pan=[[0, -0.4], [0.3, -0.9]], gain=-3, name="runner")
s.whoosh(0.24, size=1.6, speed=2, pan=-0.7, gain=-7, name="runner-pass")
s.footsteps(0.1, 1.4, material="snow", pace=5.5, size=1.2, pan=0.5, gain=-8, name="band-right")
s.footsteps(0.2, 1.3, material="snow", pace=5, size=1.2, pan=-0.4, gain=-8, name="band-left")
s.layer("band-shout", "voice", 0.05, 0.9, -16, say="hey", who="crowd", power=1.0, count=14, why="the pirates shout as they run in", bus="creatures")
s.sparkle(0.07, 0.7, ring=0.4, gain=-8, pan=-0.15, name="hand-glint")

# ---- 0.9 the snowflake grows
s.charge(0.45, cast, mood="ice", size=3, hush=0.05, gain=-6, name="gather")
s.layer("flake/grow", "fracture", 0.9, 0.62, -11, material="ice", size=0.4, rate=[[0, 14], [0.6, 60]],
        pan=-0.25, why="the snowflake branches out, tick by tick", bus="abilities")
s.sparkle(0.92, 0.6, turn=0.8, ring=0.5, gain=-5, pan=-0.25, name="flake-shine")

# ---- 1.56 the cast and the vortex
s.burst(cast, mood="ice", size=4, power=1.1, gain=-4, name="cast-burst")
s.seal(cast, mood="ice", size=4, gain=-8, end=2.7, name="rune")
s.spin(1.62, 1.02, size=6, turns=(3, 9), blade=False, mood="ice", gain=[[0, -1], [1.0, 5]], name="vortex")
s.layer("vortex/streaks", "orbiters", 1.62, 1.1, [[0, -14], [0.6, -9], [0.95, -7], [1.1, -30]], mood="ice",
        size=2, rate=[[0, 2], [1, 7]], count=5, bright=0.7, why="streaks of ice going round", bus="abilities")
ROUGH = [{"fx": "distort", "drive": 14, "blend": 0.35}, {"fx": "speed", "rate": [[0, 0.92], [0.3, 1.1], [1.2, 0.95]]}]
s.layer("yell/right", "voice", 1.72, 0.75, -13, say="hiyah", who="crowd", power=1.0, pan=0.45, chain=ROUGH,
        why="the ones on the right jump at her", bus="creatures")
s.layer("yell/all", "voice", 1.95, freeze - 1.95, [[0, -17], [0.6, -8], [0.95, -5]], say="ah", who="crowd", power=1.0, pan=-0.25,
        chain=ROUGH, why="the whole band charges, and is cut off by the ice", bus="creatures")
s.take("yell", 8)
s.fine("yell")

# ---- 2.68 the star, the slam
s.layer("star/ting", "strike", star, 0.5, -9, material="crystal", size=0.5, hard=0.8, ring=0.5, pan=-0.1,
        why="a star lights up in her hand", bus="abilities")
s.layer("star/pull", "suck", star, freeze - star - 0.03, -8, size=5, power=1.5, why="the air goes into her hand")
s.whoosh(2.88, size=2.5, speed=4, gain=-6, name="slam-arm")
s.hush(freeze - 0.07, 0.07)

# ---- 2.94 freeze
s.impact(freeze, size=7, material="ice", mood="ice", debris=False, name="freeze-hit")
s.level("freeze-hit/magic", -6)
s.layer("freeze-hit/lock", "fracture", freeze + 0.03, 0.9, -7, material="ice", size=3, rate=[[0, 60], [0.8, 6]],
        why="the sea freezes solid in one go", bus="destruction")
s.spikes(freeze + 0.06, 0.25, count=3, size=4, material="ice", gain=-3, name="spikes-far")
s.spikes(3.08, 0.12, count=2, size=6, material="ice", gain=0, pan=-0.7, name="spikes-left")
s.spikes(3.15, 0.3, count=3, size=6, material="ice", gain=0, pan=0.7, name="spikes-right")
s.sparkle(3.35, 0.9, turn=-0.3, ring=0.4, gain=0, name="ice-dust")

# ---- 3.98 inside the ice
s.layer("trapped/creak", "fracture", trapped, 0.5, -13, material="ice", size=1.6, rate=9, pan=0.1,
        why="ice tightening round him", bus="destruction")
s.layer("trapped/voice", "voice", trapped + 0.06, 0.45, -8, say="no", who="man", power=1.0,
        chain=[{"fx": "behind", "amount": 0.6}],
        why="he is still shouting in there", bus="creatures")

# ---- 4.48 the camera flies back
s.whoosh(4.56, size=4, speed=2, gain=-8, name="camera-back")
s.whoosh(4.9, size=2.5, speed=2, pan=-0.8, gain=-11, name="pass-left")
s.aura(4.5, 1.2, mood="ice", size=3, gain=-9, end=5.68, name="queen")
s.cloth(5.1, 0.35, size=1.2, gain=-10, pan=-0.2, name="sleeve")

# ---- 5.33 her fingers
s.layer("fingers/glint", "strike", 5.34, 0.4, -12, material="crystal", size=0.3, hard=0.7, ring=0.4, pan=-0.35,
        why="a glint at her fingertips", bus="abilities")
s.charge(4.95, snap - 0.04, mood="dark", size=3, hush=0, gain=-13, name="tension")
s.layer("click/skin", "click", snap, 0.06, 0, material="wood", size=0.4, hard=1.0, bright=1.0, pan=-0.15,
        send=0.6, chain=[{"fx": "trim", "start": 0, "end": 0.05}], why="fingers snap", bus="impacts")
s.layer("click/edge", "crack", snap, 0.1, 3, size=0.2, hard=1, bright=0.4, pan=-0.15, send=0.7,
        chain=[{"fx": "bandpass", "hz": 2200, "q": 1.2}], why="the hollow of the palm", bus="impacts")
s.layer("click/echo", "crack", snap + 0.19, 0.1, -15, size=0.2, hard=1, bright=0.3, pan=0.5, send=1.0,
        chain=[{"fx": "bandpass", "hz": 1700, "q": 1.0}], why="it comes back off the ice, in the silence", bus="impacts")
s.burst(snap + 0.015, mood="arcane", size=2, gain=-9, pan=-0.2, end=5.95, name="purple-ring")

# ---- 5.7 the dark breath
s.hush(5.72, blast - 5.72 - 0.005, depth=-30, keep=["click", "hairline"])
s.layer("hairline", "fracture", 5.74, 0.28, -16, material="glass", size=0.4, rate=[[0, 12], [0.28, 70]],
        why="hairline cracks run through everything", bus="destruction")

# ---- 6.04 everything shatters
s.climax(blast)
s.impact(blast, size=9, material="ice", mood="ice", power=1.3, debris=False, gain=-2, end=7.0, name="blast-hit")
s.level("blast-hit/snap", -4)
s.shatter(blast + 0.01, "ice", size=9, gain=[[0, 2], [0.12, 0], [0.4, -9], [1.0, -16]], end=7.1, name="blast-ice")
s.shatter(blast + 0.27, "crystal", size=6, gain=[[0, 0], [0.25, -2], [0.5, -10]], end=7.4, name="blast-glass")
s.level("blast-glass/snap", -10)
s.burst(blast + 0.02, mood="arcane", size=7, power=1.4, gain=-4, end=7.0, name="blast-light")
s.level("blast-light/sub", -40)
s.layer("blast-drop", "sub", blast + 0.1, 1.5, -5, size=9, pitch=[[0, 70], [1.6, 30, "exp"]], why="the floor falls away")
s.whoosh(6.45, size=8, speed=1.2, gain=-3, name="shock-ring")
s.say(6.42, "scream", who="people", power=1.0, gain=[[0, -13], [0.6, -20]], pan=[[0, 0.2], [0.6, 0.8]], end=7.1, name="thrown")
s.take("thrown", 2)

# ---- 6.72 her face, slabs tumbling by
s.whoosh(6.86, size=3, speed=1.6, pan=[[0, 0.1], [0.4, -0.9]], gain=-4, name="slab-left")
s.whoosh(7.18, size=3.5, speed=1.5, pan=[[0, -0.1], [0.4, 0.9]], gain=-5, name="slab-right")
s.shatter(6.63, "glass", size=2.4, pan=-0.5, gain=-2, end=7.5, name="second-break")
s.shatter(7.02, "glass", size=2, pan=0.6, gain=-6, end=7.8, name="third-break")
s.aura(6.7, 2.9, mood="holy", size=4, gain=[[0, -14], [0.8, -7], [1.8, -4], [2.9, -6]], name="majesty")

# ---- 7.35 it all comes down
s.shatter(7.42, "ice", size=4, pan=0.5, gain=-13, end=8.3, name="lands-right")
s.shatter(7.66, "glass", size=3, pan=-0.6, gain=-15, end=8.5, name="lands-left")
for at, side, size, db in [(8.0, -0.4, 1.6, -17), (8.2, 0.5, 1.0, -20), (8.52, -0.1, 0.7, -24)]:
    s.layer("last-pieces/%d" % (at * 100), "strike", at, 0.7, db, material="crystal", size=size, hard=0.7, ring=0.35,
            pan=side, why="one last crystal touches down", bus="destruction")
s.level("lands-right/snap", -8)
s.level("lands-left/snap", -8)
s.layer("shards", "rubble", 7.35, 1.4, [[0, -11], [0.6, -14], [1.3, -20]], material="glass", size=1.8, rate=[[0, 12], [0.7, 8], [1.6, 2]], hard=0.7,
        why="shards land one by one, then none", bus="destruction")
s.thud(7.56, size=1.6, material="flesh", bounces=0, pan=0.7, gain=-14, name="pirate-lands")
s.thud(7.84, size=1.6, material="flesh", bounces=0, pan=-0.7, gain=-16, name="pirate-lands-2")
s.whoosh(8.2, size=7, speed=0.7, gain=-16, name="camera-climb")
s.seal(7.4, mood="ice", size=6, gain=-13, name="great-flake")

# ---- 8.3 the snowflake glows
s.sparkle(8.27, 0.8, ring=0.6, gain=-8, pan=-0.6, name="glint-left")
s.electricity(8.0, 1.5, power=0.5, size=0.8, rate=9, gain=-11, name="purple-sparks")
s.fine("purple-sparks")
s.layer("last-glint", "strike", 9.2, 0.4, -14, material="crystal", size=0.6, hard=0.6, ring=0.6,
        why="the centre lights up once more", bus="abilities")

s.save()
