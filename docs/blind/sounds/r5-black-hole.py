"""Blackhole. Run `flame audio make blackhole` after every change."""
from flame_audio import Sound

s = Sound('blackhole', 9.6, clip='clips/blackhole.mp4', space="void", tilt=0.25, glue=0.35,
          about='My clip is clips/blackhole.mp4. It has no sound. make some cool sounds for it')

glow     = s.event("glow", 0.15)       # a pool of light under the feet
star     = s.event("star", 0.36)       # a star flares over the hand, light cracks run over the floor
opening  = s.event("open", 0.85)       # the hole tears open
slab     = s.event("slab", 2.30)       # a huge slab passes overhead, right to left
closeup  = s.event("closeup", 2.87)    # the camera jumps right up to it
ribbon   = s.event("ribbon", 3.20)     # the white ribbon of light sweeps past the lens
rocks    = s.event("rocks", 4.40)      # two rocks cross in front of the hole
wide     = s.event("wide", 4.83)       # back behind the caster
collapse = s.event("collapse", 5.66)   # it has shrunk to nothing
blast    = s.event("blast", 5.917)     # everything comes back
ring     = s.event("ring", 6.95)       # the ring of light goes past us
pit      = s.event("pit", 8.62)        # one last rock drops into the glowing pit
dive     = s.event("dive", 9.45)       # the camera swoops down behind the caster

HOLE = collapse - opening              # how long it stands there
R, L = 0.8, -0.8
right_to_left = [[0, R], [0.5, L]]
STAR = 1760                            # the star's note (A). It comes back alone, just before the blast

# ---- the place: cold open air, always there
s.wind(0, speed=0.9, howl=0.35, gain=[[0, 14], [0.5, 12], [0.85, 0], [8.2, 0], [9.0, 8]])

# ---- waking up
s.layer("glow/hum", "aura", glow, 0.72, gain=[[0, -26], [0.2, -13], [0.7, -10]], mood="gravity", size=3, pitch=146.8, why="light wakes under the feet")
s.layer("glow/thump", "sub", glow, 0.5, gain=-13, size=3, why="the floor answers")
s.layer("star/note", "bell", star, 1.0, gain=-13, pitch=STAR, ratio=2.76, index=[[0, 3], [0.3, 0.4]], ring=0.5, why="a star appears over the hand")
s.layer("star/snap", "strike", star, 0.5, gain=-13, material="crystal", size=0.7, hard=0.8, ring=0.4, why="its first flash")
s.electricity(star - 0.03, 0.5, power=0.8, size=2, rate=22, gain=-7, name="floor-cracks")
s.charge(star + 0.04, opening, mood="gravity", size=4, hush=0.07, gain=-3, name="gather")

# ---- it opens
s.tear(opening, 0.7, material="space", size=5, gain=[[0, 4], [0.12, 0], [0.7, -20]], name="rip")
s.layer("open/body", "boom", opening, 1.8, gain=[[0, 3], [0.3, -1], [1.2, -16]], size=6, hard=0.8, bright=0.55, why="the hole punches through")
s.layer("open/drop", "sub", opening, 1.0, gain=-8, size=8, turn=1.4, why="the stomach drops")
s.layer("open/disc", "whoosh", opening, 0.75, gain=-4, size=4, speed=2.4, peak=0.25, edge=0.5, pan=[[0, L], [0.45, R]], why="the ring of light whips out sideways")

# ---- it turns, and pulls
s.layer("hole/pulse", "throb", opening + 0.25, HOLE - 0.25, mood="gravity", size=8,
        rate=[[0, 1.5], [2.0, 2.2], [3.7, 3.6], [HOLE - 0.25, 15]], bright=[[0, 0.35], [3.7, 0.5], [HOLE - 0.25, 1]],
        gain=[[0, -14], [0.6, -5], [1.1, -10], [1.5, -10], [1.85, -4], [2.2, -9], [2.8, -8], [3.15, -14], [3.45, -12], [3.75, -7], [HOLE - 0.25, 2]], fade=[0.1, 0.01],
        chain=[{"fx": "highpass", "hz": 55}, {"fx": "saturate", "drive": 9}], why="gravity breathing")
s.layer("hole/streaks", "orbiters", opening + 0.3, HOLE - 0.3, size=3, count=7, bright=0.9,
        rate=[[0, 0.7], [2.0, 1.0], [3.7, 1.4], [HOLE - 0.3, 6]],
        gain=[[0, -12], [0.35, -1], [0.85, -3], [1.05, -12], [1.4, -10], [1.7, -3], [2.05, -8], [2.3, -14], [2.7, -8], [3.05, -14], [3.5, -12], [3.75, -4], [HOLE - 0.3, 3]], fade=[0.1, 0.01], why="light whipping round it, from ear to ear")
s.layer("hole/bend", "warp", opening + 0.2, HOLE - 0.2, size=8, turn=-0.5, rough=0.4,
        gain=[[0, -22], [1.0, -19], [2.0, -17], [3.6, -19], [HOLE - 0.2, -10]], fade=[0.2, 0.01], chain=[{"fx": "highpass", "hz": 60}], why="pitches sliding down for ever")
s.layer("hole/stones", "rubble", 1.6, collapse - 1.6, material="stone", size=2.2, rate=[[0, 5], [2.5, 8], [4, 22]],
        gain=[[0, -20], [0.7, -13], [3.2, -15], [4.0, -8]], chain=[{"fx": "orbit", "rate": [[0, 0.4], [4, 1.8]]}], why="stones lifting off the floor and circling")
s.whoosh(slab, size=7, speed=1.7, edge=0.05, pan=right_to_left, gain=-1, name="slab-by")

# ---- right up to it
s.layer("push/air", "whoosh", closeup - 0.22, 0.4, gain=-3, size=4, speed=3.4, peak=0.6, edge=0.4, why="the camera is thrown at it")
s.layer("push/boom", "boom", closeup, 1.4, gain=[[0, -6], [0.3, -10], [1.0, -22]], size=6, hard=0.6, bright=0.4, why="how big it is, all at once")
s.layer("push/drop", "sub", closeup, 0.8, gain=-12, size=8, why="and how heavy")
s.layer("ribbon/light", "beam", ribbon - 0.1, 0.55, gain=[[0, -18], [0.12, -6], [0.55, -16]], mood="holy", size=3, pitch=293.7, fade=[0.05, 0.2], pan=[[0, 0.5], [0.5, -0.5]], why="the white ribbon sweeps past the lens")
s.whoosh(3.48, size=3.5, speed=2.2, pan=right_to_left, gain=-3, name="rock-a")
for i, (note, g) in enumerate(((73.4, -8), (110, -12), (146.8, -13))):
    s.layer(f"horn/{i + 1}", "osc", closeup, 1.95, gain=[[0, g - 6], [0.12, g], [0.7, g - 3], [1.95, g - 16]], shape="saw", count=7, rough=0.03,
            pitch=[[0, note * 1.03], [0.1, note], [0.9, note * 0.985], [1.95, note * 0.84]],
            chain=[{"fx": "lowpass", "hz": [[0, 300], [0.13, 2600], [0.6, 900], [1.95, 220]], "q": 0.9}, {"fx": "saturate", "drive": 10}],
            pan=(0, -0.4, 0.4)[i], why="the hole itself: one huge low chord, and even that is dragged down")
s.whoosh(rocks - 0.04, size=1.8, speed=3.2, pan=[[0, R], [0.25, L]], gain=-3, name="rock-b")
s.whoosh(rocks + 0.08, size=4.5, speed=2.4, pan=[[0, R], [0.35, L]], gain=0, name="rock-c")

# ---- it closes its fist
s.charge(wide + 0.02, collapse, mood="gravity", size=6, hush=0, gain=-3, name="squeeze")
for i, t in enumerate((5.0, 5.2, 5.4)):
    s.whoosh(t, size=3 - 0.5 * i, speed=3 + 0.6 * i, edge=0.7, pan=(L, R)[i % 2], gain=-3 + i, name="streak")
s.layer("implode/suck", "suck", collapse - 0.42, 0.42, gain=-1, size=5, power=1.8, bright=0.7, why="all of it goes down one hole, and is cut off")

# ---- black and white. One star, nothing else
s.layer("white-star", "bell", collapse + 0.03, 0.22, gain=-11, pitch=STAR, ratio=2.76, index=0.6, ring=0.6, fade=[0.002, 0.04], send=0, why="the only thing left")
s.hush(collapse + 0.005, 0.245, depth=-60, keep="white-star")

# ---- everything comes back
s.explosion(blast, size=9, mood="gravity", fire=False, debris="stone", name="blast", end=8.5)
s.level("blast/sub", -5)
s.level("blast/second", -3)
s.level("blast/front", 3)
s.level("blast/roll", -4)
s.level("blast/debris", -4)
for i, (note, g) in enumerate(((73.4, -7), (146.8, -10), (220, -12), (293.7, -14))):
    s.layer(f"chord/{i + 1}", "osc", blast, 2.6, gain=[[0, g], [0.5, g - 3], [2.6, g - 24]], shape="saw", count=7, rough=0.03, pitch=[[0, note], [2.6, note * 0.97]],
            chain=[{"fx": "lowpass", "hz": [[0, 6000], [0.4, 2500], [2.6, 300]]}, {"fx": "saturate", "drive": 8}, {"fx": "chorus"}],
            pan=(0, -0.5, 0.5, 0)[i], why="the light in it: the same chord, let go")
s.shatter(blast + 0.07, material="crystal", size=6, gain=[[0, 0], [0.5, -6], [1.3, -20]], end=7.3, name="floor")
s.shatter(blast + 0.1, material="stone", size=8, gain=[[0, 2], [0.4, -3], [1.1, -18]], end=7.25, name="slabs")
for side in (-1, 1):
    s.layer(f"ring/{'left' if side < 0 else 'right'}", "whoosh", ring - 0.62, 0.95, gain=2, size=2.6 + 0.3 * side, speed=1.8, peak=0.65, edge=0.8, pan=[[0, 0], [0.6, 0.9 * side]], why="the ring of light goes past us on both sides")
s.whoosh(6.50, size=3.5, speed=2.6, pan=R, gain=0, name="fly-by")
s.whoosh(6.76, size=4, speed=2.4, pan=L, gain=1, name="fly-by")
s.electricity(7.02, 0.42, power=1, size=2, rate=26, gain=-4, name="floor-veins")

# ---- what is left
for t, z, p, g in ((7.38, 4, -0.5, -7), (7.62, 3, 0.75, -9), (7.93, 5, 0.1, -8), (8.31, 3.5, 0.7, -10)):
    s.thud(t, size=z, pan=p, gain=g, bounces=1, name="landing")
for i, (t, z, p, g) in enumerate(((7.24, 1.1, 0.8, -11), (7.51, 0.6, -0.7, -12), (7.78, 0.9, 0.4, -12), (8.10, 0.5, -0.3, -14), (8.19, 0.35, -0.4, -17), (8.47, 0.7, 0.75, -16), (8.88, 0.4, -0.8, -19))):
    s.layer(f"chips/{i + 1}", "strike", t, 0.6, gain=g - 3, material="crystal", size=z, hard=0.75, ring=0.13, pan=p, why="splinters with light in them come down one by one, farther and farther apart")
s.thud(pit, size=2, material="stone", bounces=0, gain=-9, name="into-the-pit")
s.layer("pit/note", "bell", pit + 0.02, 0.9, gain=-17, pitch=587.3, ratio=2.76, index=[[0, 1.5], [0.3, 0.2]], ring=0.7, why="the light answers, an octave and a half under the star")
s.layer("pit/glow", "aura", 7.4, 2.2, gain=[[0, -26], [1.0, -13], [2.2, -13]], mood="gravity", size=3, pitch=146.8, fade=[0.4, 0.15], why="the crater still glows")
s.whoosh(dive, size=1.8, speed=3, edge=0.5, gain=-5, name="camera-dive")

# ---- levels: the middle holds back, so that the blast has somewhere to go
s.level("hole", -4)
s.level("horn", -2)
s.level("slab-by", 1)
s.level("rock-a", 2)
s.level("squeeze", -2)
s.level("blast/body", 2)
s.level("chord", 6)
s.climax(blast, lift=5)
s.save()
