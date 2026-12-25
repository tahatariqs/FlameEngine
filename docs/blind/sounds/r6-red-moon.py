"""Red moon: one cut, a silence, and then the moon notices. Run `flame audio make red-moon` after every change."""
from flame_audio import Sound

s = Sound("red-moon", 6.4, clip="clips/redmoon.mp4", space="hall", space_size=1.4, wet=0.65, glue=0.2,
          loudness=-15, width=1.35, tilt=0.15, phones=0.8,
          about="My clip is clips/redmoon.mp4. It has no sound. make some cool sounds for it")

# What the pictures show (seconds read off the single frames)
ignite = s.event("ignite", 0.02)     # the blade lights up, pink lightning crawls on it, a ring runs over the mirror floor
windup = s.event("windup", 0.125)    # the blade goes over the head
cut = s.event("cut", 0.30)           # wide shot, flash, a white crescent as tall as the moon
gone = s.event("gone", 0.95)         # the sword dissolves
line = s.event("line", 1.133)        # the crescent has faded: one hair-thin line across the moon, then nothing moves
split = s.event("split", 1.917)      # the line opens, flash 1.933: moon and dummy are in two pieces
edges = s.event("edges", 2.10)       # the cut edges light up white, the halves drift apart until about 2.7
ripple = s.event("ripple", 2.97)     # a ring runs over the mirror floor from his feet
close = s.event("close", 3.65)       # cut to the two halves of the dummy, floating
back = s.event("back", 4.217)        # cut back to him; the arcs die at 4.37 and the edges burn brighter
burst = s.event("burst", 4.533)      # flash: the moon bursts
settle = s.event("settle", 5.53)     # a last ring round his feet

# 1. The place: black, endless, a mirror for a floor.
s.ambience("space", gain=-6)

# 2. The blade.
s.draw(ignite + 0.06, size=1.3, ring=0.6, gain=-6, pan=-0.2, end=0.27)
s.electricity(ignite, 0.42, power=1.4, size=1.2, rate=26, gain=-6, pan=-0.2, name="blade-arcs")
s.whoosh(windup, size=1.4, speed=2.8, gain=-6, pan=-0.3, end=0.25, name="windup")

# 3. The cut. A crescent the height of the moon.
s.slash(cut, size=6, mood="electric", gain=0, end=1.35, name="cut")
s.level("cut/cut", 3)
s.level("cut/swing", -4)
s.level("cut/tear", -4)
s.draw(cut + 0.03, size=4, ring=1.0, gain=-3, end=1.2, name="cut-shing")
s.layer("cut-weight", "sub", cut, 0.8, gain=-6, size=6, why="the swing has a moon behind it")
s.layer("crescent-burn", "hiss", cut + 0.08, 0.85, gain=[[0, -26], [0.15, -9], [0.5, -11], [0.85, -36]], slope=-3, pan=0.15,
        chain=[{"fx": "bandpass", "hz": [[0, 5000], [0.85, 700]], "q": 1.5}, {"fx": "phaser", "rate": 3}], why="white light burning down to pink")
s.sparkle(cut + 0.12, 0.8, turn=-0.8, ring=0.3, gain=-9, pan=0.2, end=1.15, name="crescent-glint")
s.layer("crescent", "beam", cut + 0.08, 0.85, gain=[[0, -15], [0.45, -17], [0.85, -36]], mood="holy", size=5, rough=0.3,
        chain=[{"fx": "highpass", "hz": 220}, {"fx": "lowpass", "hz": [[0, 9000], [0.8, 1200]]}], pan=0.15,
        why="the crescent stands in the air, then lets go")
s.electricity(cut + 0.15, 0.7, power=0.9, size=1.5, rate=15, gain=-11, pan=0.2, name="crescent-arcs")
s.blink(gone, mood="dark", size=0.9, gain=-13, pan=-0.35, name="sword-gone")

# 4. One thin line. Then nothing.
s.layer("line", "strike", line, 0.9, gain=-9, material="crystal", size=0.35, hard=0.9, ring=0.7, pan=0.1,
        why="the cut shows: one clear ting")
s.layer("line-hiss", "whoosh", line, 0.3, gain=-15, size=0.4, speed=5, edge=1.0, pan=[[0, -0.1], [0.3, 0.4]], why="the line runs up the moon")
s.layer("breath", "suck", split - 0.33, 0.28, gain=-9, size=6, power=1.4, why="air pulled into the cut before it opens")
s.hush(split - 0.055, 0.055)

# 5. The moon opens.
s.impact(split, size=9, material="ice", debris=False, gain=-3, end=3.0, name="split")
s.draw(split, size=5, ring=1.0, gain=-5, name="split-shing")
s.layer("split-crack", "shatter", split + 0.01, 0.7, gain=-9, material="ice", size=6, count=40, hard=0.9, why="one clean break, few splinters")
s.layer("halves", "scrape", split + 0.18, 0.95, gain=[[0, -12], [0.3, -8], [0.95, -26]], material="stone", size=9, speed=0.5, rough=0.8,
        why="two halves of a moon slide apart")
s.layer("moan", "roar", 2.25, 1.5, gain=[[0, -26], [0.4, -13], [1.0, -15], [1.5, -34]], who="void", size=12, scream=0.0, rough=0.4,
        chain=[{"fx": "speed", "rate": 0.5}, {"fx": "lowpass", "hz": 1400}], send=0.8, bus="abilities", why="the moon itself moans, far down")
s.layer("edge-glow", "aura", edges, 2.38, gain=[[0, -24], [0.15, -17], [1.6, -18], [2.38, -9]], mood="holy", size=5, rate=0.8,
        pan=0.15, why="the cut edges burn white")
s.layer("dummy-cut", "strike", 2.26, 0.4, gain=-8, material="plastic", size=1.4, hard=0.8, pan=-0.2, why="the dummy comes apart too")
s.layer("dummy-slide", "scrape", 2.32, 0.4, gain=[[0, -14], [0.15, -10], [0.4, -28]], material="plastic", size=1.0, speed=1.2, pan=-0.2,
        why="its upper half slides off")
s.electricity(2.4, 1.96, power=2.0, size=1.6, rate=[[0, 7], [0.5, 18], [0.9, 6], [1.25, 24], [1.6, 14], [1.9, 34]],
              gain=[[0, -14], [1.2, -13], [1.27, -11], [1.9, -14]], pan=[[0, 0.3], [0.7, -0.1], [1.4, 0.3], [1.9, 0.0]], name="bridge-arcs")
# Single bolts jumping the gap, never evenly; from 3.65 the camera is close, so they are nearer and louder.
for i, (at, size, gain, pan) in enumerate([(2.63, 0.7, -17, 0.35), (2.88, 0.4, -19, -0.15), (3.29, 0.9, -15, 0.3), (3.41, 0.4, -19, 0.0),
                                           (3.74, 1.0, -11, -0.2), (3.93, 0.5, -14, 0.35), (4.11, 0.8, -12, 0.1), (4.29, 1.1, -11, -0.3)]):
    s.layer(f"bolt-{i + 1}", "zap", at, 0.12 + 0.1 * size, gain=gain, size=size, power=0.8, pan=pan, why="pink lightning jumps between the halves")
s.splash(ripple, size=0.4, crystal=0.6, gain=-9, pan=-0.35, end=3.55, name="ripple")
s.level("ripple/water", -8)

def horn(name, at, seconds, gain, dark):
    """A low brass-like swell on D: the size of the thing, in a range a phone can still play."""
    s.layer(name, "osc", at, seconds, gain=[[0, gain - 24], [0.04, gain], [seconds * 0.35, gain - 4], [seconds, gain - 40]],
            pitch=[[0, 73.4], [seconds, 71]], shape="saw", count=8, rough=0.02,
            chain=[{"fx": "saturate", "drive": 14}, {"fx": "lowpass", "hz": [[0, 400], [0.08, dark], [seconds * 0.9, 180]]}],
            why="how big it is, as one low note")

horn("split-horn", split + 0.03, 1.3, -11, 1800)

# 6. Close on the dummy: nearer, heavier.
s.layer("close-boom", "sub", close, 0.8, gain=-8, size=6, pitch=52, why="the picture jumps close")

# 7. It cannot hold.
s.charge(3.7, burst, mood="dark", size=8, power=1.4, hush=0.11, gain=-3)
s.layer("cracking", "fracture", 3.85, 0.57, gain=[[0, -18], [0.57, -9]], material="ice", size=6, rate=[[0, 5], [0.57, 34]],
        why="cracks running through the halves")

# 8. The moon bursts.
s.explosion(burst, size=10, mood="dark", debris="crystal", fire=False, name="moonburst", end=6.3,
            gain=[[0, 0], [0.22, 0], [0.6, -5], [1.6, -7]])
s.impact(burst, size=10, material="ice", debris=False, gain=[[0, -2], [0.2, -3], [0.6, -9]], end=5.7, name="moon-hit")
s.layer("moon-shell", "shatter", burst + 0.11, 1.2, gain=-3, material="ice", size=9, count=90, hard=0.9, why="the shell breaks into slabs")
s.layer("moon-heart", "shatter", burst + 0.34, 1.3, gain=-7, material="crystal", size=8, count=60, hard=0.8, ring=0.4,
        why="the crystal inside comes flying out")

horn("burst-horn", burst + 0.03, 1.7, -6, 2800)
s.level("split/sub", -4)
s.level("cut-weight", -3)
s.level("moonburst/sub", -4)
s.level("moon-hit/sub", -6)

# 9. Pieces go past the camera, one here, one there; each fainter than the last.
s.whoosh(5.10, size=6, speed=1.6, gain=-4, pan=[[0, -0.2], [0.5, -0.9]], name="chunk-left")
s.whoosh(5.37, size=4, speed=2.2, gain=-6, pan=[[0, 0.2], [0.4, 0.9]], name="chunk-right")
s.whoosh(5.86, size=5, speed=1.7, gain=-5, pan=[[0, 0.1], [0.5, 1.0]], name="slab-right")
s.layer("piece-1", "strike", 5.18, 0.5, gain=-10, material="crystal", size=0.9, hard=0.7, ring=0.35, pan=0.5, why="two pieces knock together")
s.layer("piece-2", "strike", 5.41, 0.5, gain=-12, material="ice", size=0.7, hard=0.7, ring=0.3, pan=-0.6, why="another")
s.layer("piece-3", "strike", 5.74, 0.5, gain=-14, material="crystal", size=0.6, hard=0.6, ring=0.35, pan=0.7, why="another, farther off")
s.layer("piece-4", "strike", 6.02, 0.4, gain=-19, material="crystal", size=0.45, hard=0.5, ring=0.35, pan=-0.5, why="the last one")
s.splash(settle, size=0.4, crystal=0.6, gain=-2, end=6.15, pan=-0.3, name="settle")
s.level("settle/water", -12)

s.climax(burst)
s.save()
