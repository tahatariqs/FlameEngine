"""Tide Breaker. A monk draws the sea round him in long drawn curls, holds it in one fist, and lets it go."""
import math

from flame.kit import Scene

s = Scene("tide-breaker", "Tide Breaker", 8.6, palette="sea", world="moonlit-sea", caster=(-8, 0, -5),
          prompt="water breathing style punch, water swirls around him and then a giant wave blast")
draw, swirl, quiet, hit, crash = s.mark("draw", 0.2), s.mark("swirl", 1.0), s.mark("quiet", 2.45), s.mark("hit", 2.95), s.mark("crash", 4.65)
X, Y, Z = C = (4, 4, -24)
water = s.element("water")

s.look_of(outfit="monk", color="#1D3E66", accent="#6FE0FF")
s.act([(0, "ready"), (draw + 0.5, "gather", "ease-in-out"), (swirl, "spread", "back-out"), (swirl + 0.7, "both-up", "ease-in-out"), (quiet - 0.35, "spread", "ease-in-out"), (quiet, "wind-up", "ease-in-out"), (hit - 0.05, "wind-up"), (hit, "thrust", "expo-out"), (hit + 0.45, "thrust"), (hit + 0.85, "both-up", "back-out"), (crash - 0.30, "both-up"), (crash - 0.05, "slam", "expo-in"), (crash + 0.75, "slam"), (crash + 1.0, "stand-tall", "ease-in-out")])
s.victim("target", (X, 3.4, Z), pose="brace", outfit="demon", floats=0.3)
s.portrait(0, 1.2, color="#6FE0FF", power=1.3)

s.ripple(draw, (-8, 0.1, -5), 30, palette="sea")
water.charge(draw, swirl - draw + 0.1, "caster", 0.8, height=5.0)


def curl(t, seconds, turns, r0, r1, high0, high1, width, phase, lasts=0.8, middle=(-8, 0, -5)):
    """One long body of water on a spiral round him: the brush stroke this style is known for."""
    n = 54
    path = []
    for i in range(n + 1):
        q = i / n
        a = 2 * math.pi * (phase + turns * q)
        r = r0 + (r1 - r0) * q
        front = max(0.0, math.sin(a)) ** 0.7                                                # on the camera's side it runs low, so that it never hides him
        path.append((seconds * q, (middle[0] + r * math.cos(a), (high0 + (high1 - high0) * q + 0.5 * math.sin(2 * a)) * (1 - front) + 0.6 * front, middle[2] + r * 0.8 * math.sin(a))))
    water.trail(t, path, 1.2, width, lasts)


for i, (late, T, turns, r0, r1, h0, h1, w, phase) in enumerate(((0.0, 0.80, 1.3, 7.5, 5.0, 0.8, 3.2, 3.0, 0.0), (0.42, 0.75, 1.4, 8.0, 5.0, 1.0, 5.2, 3.4, 0.45), (0.80, 0.70, 1.5, 8.5, 5.0, 1.4, 5.2, 3.6, 0.8), (1.12, 0.62, 1.6, 9.0, 5.0, 5.0, 8.2, 3.2, 0.25))):
    curl(swirl + late * 0.62, T, turns, r0, r1, h0, h1, w, phase, 0.38 if i == 3 else 0.7)
    s.shake(swirl + late * 0.62, 0.25 + 0.08 * i, 0.3)
    s.light(swirl + late * 0.62, 0.8, (-8, 6, -7), 5, 40, "#6FE0FF")
s.splash(swirl, (-8, 0, -8.5), 18, 3.2, 0.9, palette="sea")

# he winds up; the water runs onto his arm, and behind him the sea begins to stand up
s.dim(quiet, hit - quiet, 0.55, 0.12, 0.02)
s.portrait(2.1, hit + 0.4 - 2.1, "target", "#FF6A5A", 1.6)
s.light(crash - 0.6, 0.6, (12, 6, -27), 9, 26, "#FFE2CC")                                  # he must be seen when it closes over him
s.portrait(quiet - 0.35, hit - quiet + 0.45, color="#6FE0FF", power=1.5)
fist = s.hand("right")
for i in range(3):
    n = 11
    head = s.point(f"sleeve-{i}", (0, 0, 0), kind="attachment", parent=fist)
    s.move(head, quiet - 0.30 + 0.08 * i, [(0.0125 * k, (1.35 * (1 - 0.014 * k) * math.cos(0.275 * k + 2.1 * i), 1.5 - 0.056 * k, 1.35 * (1 - 0.014 * k) * math.sin(0.275 * k + 2.1 * i)), "linear") for k in range(4 * n - 3)])
    arts = water.stream_art(seed=3 + i)
    s.add("river", quiet - 0.30 + 0.08 * i, 0.05 * (n - 1), head, "sleeve", asset=arts[0], wear=arts[1:], width=1.7, lifeSeconds=0.45, tile=9, flow=-6, pieces=24, tipSeconds=0.15, blend="alpha", brightness=1.4, widthScale=[[0, 0.6], [0.2, 1], [1, 0.8]], importance=9)
s.star(quiet + 0.1, fist, 6, hit - quiet - 0.1, "sea")
s.pull(quiet, hit - quiet, (-6, 5, -7), 16, 90, "#BFF4FF")

# the punch: it lands in the air before him, and all of it goes
F0 = (-6.6, 4.4, -9.5)
s.ink_frame(hit, F0, 0.12, palette="sea", floor=0)
s.star(hit + 0.10, F0, 30, 0.25, "sea", power=3)
s.ring(hit + 0.10, F0, 26, 0.20, "sea", flat=False)
s.ring(hit + 0.13, F0, 44, 0.17, "sea", flat=False)
water.bits(hit + 0.10, None, F0, 5, 1.4, 0.9, burst=70)
for i in range(4):   # four streams wind round each other from his fist into the target
    water.trail(hit + 0.08 + 0.02 * i, [(0.035 * k, (F0[0] + (X - F0[0]) * k / 8 + (0.4 + 0.26 * k) * math.cos(k * 1.1 + 1.57 * i), F0[1] + (0.4 + 0.26 * k) * math.sin(k * 1.1 + 1.57 * i), F0[2] + (Z - F0[2]) * k / 8)) for k in range(9)], 1.4, 2.4, 0.42)
s.shake(hit + 0.08, 1.4, 0.6)
s.punch(hit + 0.08, 0.7, 0.3)
s.splash(hit + 0.40, (X + 2, 0, Z - 9), 20, 10, 0.8, 1.0, palette="sea")
water.bits(hit + 0.36, None, (X, 4, Z), 5, 1.4, 0.9, burst=90)
s.portrait(hit - 0.02, 0.9, color="#BFF4FF", power=1.8)
s.star(hit + 0.36, (X - 0.4, 4, Z + 1.4), 12, 0.18, "sea", power=3)
s.shake(hit + 0.36, 1.3, 0.6)
s.react("target", [(0, "ready"), (swirl, "brace", "back-out"), (hit + 0.36, "brace"), (hit + 0.44, "lean-back", "expo-out"), (hit + 0.9, "limp", "ease-in-out"), (crash - 0.85, "limp"), (crash - 0.6, "brace", "back-out", "wide"), (crash - 0.16, "brace", "ease-out", "shout"), (crash + 0.1, "hung", "expo-out"), (crash + 0.6, "limp")])
s.move("target", hit + 0.36, [(0, (0, 0, 0)), (0.08, (0.3, 0.5, -1.0), "expo-out"), (0.40, (0.9, 1.2, -2.6), "ease-in"), (0.75, (4, 5.0, -11), "ease-out"), (crash - hit - 0.90, (5, 0.2, -12), "ease-in"), (crash - hit - 0.54, (5, 0.2, -12), "ease-in"), (crash - hit - 0.10, (5.6, 0.6, -12), "ease-in"), (crash - hit + 0.06, (9, -3, -10), "ease-in"), (crash - hit + 0.10, (-8.0, -9.0, 4), "ease-out"), (crash - hit + 0.42, (-9.5, -3.3, 10), "ease-in-out"), (crash - hit + 0.95, (-9.2, -3.0, 10.4), "ease-in-out"), (8.5 - hit - 0.36, (-8.6, -3.2, 11), "ease-in-out")], turn=[(0, (0, 0, 0)), (0.40, (-16, 6, 4), "ease-in"), (0.75, (-150, 40, 40), "ease-out"), (crash - hit - 0.90, (-360, 0, 0)), (crash - hit - 0.54, (-360, 0, 0), "ease-in"), (crash - hit - 0.06, (-360, 0, 0)), (crash - hit + 0.06, (-300, 30, 20)), (crash - hit + 0.40, (-272, 40, 6)), (8.5 - hit - 0.36, (-268, 55, -4))])

# and the sea answers: it swells on the left, stands over all of them, and comes down
s.great_wave(quiet - 0.4, crash + 0.30 - quiet + 0.4, (-52, 0, -52), (12, 0, -44), 52, 96, breaks=crash, palette="sea", power=1.1)   # three times as high as anything before
s.flash(crash + 0.02, 0.35, 0.16, "#BFF4FF")
s.punch(crash, 0.8, 0.35)
water.jets(crash + 0.04, (9, 3, -36), 50, 15, 0.8, floor=0)
s.liquid(crash - 0.02, (9.5, 0.6, -37), "crown", 17, 1.1, "sea", who="target", power=1.3)          # the lip lands on him: real water, thrown up round him
water.bits(crash - 0.10, 0.45, (10.5, 9, -38), 6, 2.0, 0.7, burst=120)
s.star(crash - 0.06, (9, 4, -36), 22, 0.18, "sea", power=2.2)
s.splash(crash + 0.05, (9, 0, -36), 46, 17, 0.75, 1.2, palette="sea")
s.splash(crash + 0.12, (12, 0, -44), 30, 27, 0.9, 1.2, palette="sea")
s.star(crash + 0.05, (9, 5, -34), 34, 0.25, "sea", power=2.6)
s.ring(crash + 0.06, (9, 0.6, -36), 110, 0.8, "sea")
s.ripple(crash + 0.1, (12, 0.1, -40), 110, 3.0, palette="sea")
s.geyser(crash + 0.12, (16, 0, -62), 44, 13, 0.85, palette="sea")
for i in range(3):                                                                        # and where he was the water still turns
    s.ripple(crash + 0.7 + 0.25 * i, (12, 0.1, -40), 60 - 12 * i, 1.6, palette="sea")
s.light(crash, 1.6, (8, 12, -34), 12, 60, "#8CF4FF")

# what is left: it rains, the sea goes flat, he breathes out
for i in range(3):
    water.bits(crash + 0.5 + 0.4 * i, 1.6, ((-14, 4, 16)[i], 22, (-34, -40, -46)[i]), 16, 1.6, 1.6, grain=0.35)
s.light(crash + 0.75, 1.9, (-6, 5, -18), 5, 20, "#BFE8FF")
s.portrait(crash + 0.8, 2.4, color="#6FE0FF", power=1.4)
s.mist(crash + 0.4, 3.0, (4, 2, -40), 34, 6, (80, 4, 20), "sea", 0.8)

s.shot(0, (-12.5, 1.9, -13), (-8, 4.4, -4.5), 44, 4)
s.shot(swirl - 0.05, (-13, 1.9, -11), (-7.6, 4.8, -5), 48, -3, "ease-in-out")
s.cut(swirl + 0.02, (-4.6, 2.8, 5.6), (-7.0, 5.0, -8), 56, 4)
s.shot(2.12, (-3.4, 4.2, 5.4), (-6.8, 5.2, -8), 55, -2, "ease-in-out")
s.cut(2.14, (X - 4.6, 2.6, Z + 8.0), (X, 4.6, Z), 44, -5)                                 # the one it is for
s.shot(quiet - 0.14, (X - 4.0, 2.7, Z + 7.0), (X, 4.8, Z), 40, -2, "ease-in")
s.cut(quiet - 0.12, (-13.4, 3.2, -13.4), (-7.6, 4.9, -5), 44, 5)                       # from the side: his face, the fist drawn back, the water winding on to it
s.shot(hit - 0.02, (-12.6, 3.6, -12.4), (-7.6, 4.9, -5.4), 38, 2, "ease-in")
s.cut(hit + 0.02, (-16.5, 3.4, -3.5), (-3.0, 4.6, -15), 54, 5)                              # across the blow: his fist, the water, the one it hits
s.shot(hit + 0.26, (-16.8, 3.2, -3.0), (-2.4, 4.8, -16), 54, 2, "expo-out")
end = s.hit_shot(hit + 0.36, "target", 0.40, side=-1, tall=0.50, lead=0.08)          # it lands: his chest, his face, the water going round him
s.cut(end, (-12.0, 2.4, 13), (-4, 16, -36), 68, -4)                                  # it stands up behind the whole picture
s.shot(crash - 0.62, (-11.0, 2.2, 11.5), (-1, 17, -36), 68, 0, "ease-in-out")
s.cut(crash - 0.60, (17.6, 2.0, -26.0), (7.6, 8.4, -38), 60, 6)                                   # the one it is for looks up at it, and it shuts over him
s.shot(crash - 0.06, (15.8, 2.1, -27.2), (8.0, 6.6, -37), 56, 2, "ease-in")
s.shot(crash + 0.24, (17.4, 2.6, -24.6), (8.6, 5.0, -37), 60, 4, "expo-out")               # the hit itself: it lands on him, and this picture stays
s.cut(crash + 0.26, (-1.5, 3.2, -8.6), (7, 11, -38), 66, -4)
s.shot(crash + 0.78, (-2.2, 3.6, -7.0), (7, 9.5, -38), 64, 0, "ease-out")
s.cut(crash + 0.80, (-4.6, 1.9, -22.5), (-6.6, 1.9, -8), 58, 4)                              # the sea is flat; what is left of him drifts past, and behind him the one who did it breathes out
s.shot(crash + 2.15, (-5.4, 2.1, -20.4), (-7.0, 2.7, -7), 52, 0, "ease-out")
s.end_film(crash + 2.1)
s.save()
