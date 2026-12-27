"""Red Loom. A swordsman runs at her. Threads leave her fingers, take him by the arms, hang him in a web she spins while he struggles, wind round him, and close."""
import math

from flame.kit import Scene, pose

s = Scene("red-loom", "Red Loom", 8.2, palette="blood", world="night-arena", caster=(-8, 0, -6),
          prompt="blood web woman catches someone in her threads and crushes them")
wake, catch, spin, tight, hit = s.mark("wake", 0.15), s.mark("catch", 1.05), s.mark("spin", 1.6), s.mark("tight", 3.55), s.mark("hit", 4.55)
fist = s.mark("fist", hit - 0.34)                                                         # she closes her hand
X, Y, Z = C = (5, 9, -23)
blood = s.element("blood")
red = "blood"

# two people: she hardly moves, he runs, is caught, struggles, is folded up
HOLD = pose((-3, 150, 0), 0.03, waist=(-4, 10, 0), neck=(4, 14, 0), left=(8, 0, -14), left_elbow=20, right=(88, 0, 34), right_elbow=52, hips=(10, -10), knees=(-6, -10))   # she has turned away; what is left of him runs into her hand
s.look_of(outfit="weaver")
s.act([(0, "stand-tall"), (wake + 0.35, "call", "back-out"), (catch - 0.12, "reach-up", "ease-in"), (catch, "push"), (spin, "both-up", "back-out"), (spin + 0.9, "spread", "ease-in-out"), (tight - 0.34, "spread"), (tight, "gather", "expo-in"), (hit, "gather"), (hit + 0.05, "spread", "expo-out"), (hit + 0.75, "spread"), (hit + 1.1, HOLD, "ease-in-out", "grin")])
s.victim("prey", C, pose="run", outfit="swordsman", floats=0.7)
s.react("prey", [(0, "run"), (0.35, "ready"), (0.7, "run"), (catch - 0.02, "slam", "ease-out"), (catch + 0.12, "hung", "expo-out"), (spin + 0.3, "struggle", "back-out"), (spin + 0.75, "hung"), (spin + 1.15, "struggle"), (spin + 1.42, "struggle", "ease-in-out", "wide")])
s.move("prey", 0, [(0, (9, -6.5, -26), "linear"), (catch - 0.12, (3, -6.4, 1), "ease-out"), (catch, (2, -5.4, 4), "expo-out"), (catch + 0.16, (3, -4, 1), "ease-in-out"), (spin, (0, 1.2, 0), "back-out"), (spin + 0.4, (0, 0, 0)), (tight, (0, 0.3, 0)), (hit, (0, 0.6, 0))],
       turn=[(0, (-8, 25, 0)), (catch, (-14, 18, 0), "expo-out"), (catch + 0.16, (24, -14, 16), "ease-in-out"), (spin + 0.2, (4, 8, -6)), (tight, (0, -6, 4)), (hit, (0, 0, 0))])

# blood gathers in her hands and runs off her fingers
blood.charge(wake, catch - wake, "caster", 0.7)
s.glow(wake, catch - wake + 0.3, s.hand("right"), 5, "#FF2038", 1.6)
s.glow(wake, catch - wake + 0.3, s.hand("left"), 5, "#FF2038", 1.4)

# the catch: four threads, one after another, each jerks him
for i, (side, limb) in enumerate((("right", (1.4, 1.0, 0)), ("left", (-1.4, 1.0, 0)), ("right", (0.5, -2.2, 0)), ("left", (0, 1.9, 0)))):
    t = catch - 0.03 + 0.09 * i
    s.cord(t, tight + 0.5 - t, s.hand(side), ("prey", limb), 0.95 - 0.1 * i, pluck=[spin + 0.3, spin + 0.9, tight], cut=tight + 0.2, cut_at=0.8, lace=0.6)
    s.flinch("prey", t + 0.05, 1.0, (-1, 0.2, 0.6))
    s.star(t + 0.04, ("prey", limb), 6, 0.16, red)
    s.shake(t + 0.05, 0.35, 0.2)

# the web is spun behind him, then her threads go round and round him
ends = s.spider_web(spin - 0.1, hit - spin + 0.75, (X - 2.2, Y + 0.6, Z - 4.5), 84, 14, 7, red, 1.1, cut=hit, pluck=[spin + 0.8, spin + 1.3])   # its feet stand on the floor, its top is out of the picture
s.web(spin + 0.1, tight - 0.34 - spin, [((-13, 0, -5), (-17, 25, -14))], width=0.6, cross=0, sag=0.8)   # close to the lens
s.wrap("prey", spin + 0.75, hit - spin - 0.72, red, 0.85, crush=tight + 0.24, squash=fist)
for i in range(6):   # it drinks: light runs along the threads into the middle, faster and faster
    t = spin + (0.55, 1.0, 1.32, 1.56, 1.74, 1.88)[i]
    s.star(t, "prey", 5 + 1.2 * i, 0.22, red)
    s.light(t, 0.35, "prey", 5 + i, 44, "#FF2038")
    s.shake(t, 0.14 + 0.07 * i, 0.2)
s.mist(0, 8.1, (4, 2, -48), 34, 6, (90, 6, 20), "#3E68B8", 1.1)
s.light(0, hit, (-3, 9, -14), 3, 34, "#7FB4FF", [[0, 2.6], [hit, 2.6]])    # cold moonlight on both of them, so that only the blood is red
s.light(0, hit, (X - 6, 14, Z + 10), 3, 34, "#7FB4FF", [[0, 3], [hit, 3]])

# one held beat, folded up, in the dark; then it bursts
s.dim(tight + 0.24, fist - tight - 0.24, 0.5, 0.14, 0.05)
s.portrait(0.75, tight - 0.75, "prey", "#FFE2D0", 2.0)                                       # he is to be seen, always
s.light(0.6, tight - 0.6, ("prey", (3, 3, -6)), 7, 18, "#9FC4FF")
s.light(fist - 0.2, 0.55, ("prey", (3, 2, 7)), 8, 22, "#FFD8C8")
s.light(tight, hit - tight, (X - 5, 13, Z - 6), 14, 26, "#9FC4FF")                                # a cold rim: the bundle stands clear of the web behind it
s.light(tight, hit - tight, (X + 6, 7, Z + 8), 5, 22, "#FFE2D8")
s.pull(tight + 0.12, hit - tight - 0.12, C, 26, 110)
blood.finish(hit, C, 40, 1.3)
s.dissolve(hit + 0.10, "prey", 1.6, "burst", "blood", 1200)
for i in range(9):   # the torn ends whip out of the burst, far past the edge of the picture
    a = 0.35 + 0.70 * i
    s.cord(hit + 0.10 + 0.015 * i, 0.75, C, (X + 44 * math.cos(a), max(2, Y + 30 * math.sin(a)), Z + 10 - 3 * (i % 4)), 1.3, red, 1.3, grow=0.09, cut=hit + 0.34 + 0.02 * i, cut_at=0.12)
for i, q in enumerate(((X - 6, 0.5, Z + 6), (X - 1, 0.5, Z + 3), (X + 4, 0.5, Z + 7), (X + 9, 0.5, Z - 1))):   # what is left of him runs back up the threads into her hand
    s.cord(hit + 0.95 + 0.05 * i, 8.1 - hit - 1.15, s.hand("right"), q, 0.62, red, 1.2, sag=0.5 + 0.25 * i, lace=0.8, grow=0.18)
s.glow(hit + 1.5, 8.0 - hit - 1.5, s.hand("right"), 4, "#FF2038", 1.3)
s.portrait(0, tight, color="#FFE0E4", power=0.8)                                       # her hair stays white
s.portrait(hit + 0.9, 2.4, color="#FFD8DC", power=0.7)

s.shot(0, (-11.6, 2.6, -14.5), (-7.4, 4.2, -5), 40, -4)                         # her face, and the hands it runs out of
s.shot(catch - 0.36, (-11.0, 2.8, -13.2), (-7.2, 4.6, -5), 42, 2, "ease-in-out")
s.cut(catch - 0.34, (-3.4, 2.8, 4.5), (-1.0, 4.4, -20), 48, 5)                     # she stands on the left, he comes from the right
s.shot(catch + 0.45, (-2.6, 2.8, 3.0), (0.2, 5.2, -21), 46, -3, "expo-out")
s.cut(spin - 0.02, (-4.6, 3.0, 4.5), (2.4, 9.4, -23), 58, 4)                              # the web
s.shot(spin + 0.78, (-3.8, 3.2, 2.8), (2.6, 9.8, -23), 55, 0, "ease-in-out")
s.cut(spin + 0.80, (X + 6.0, 5.6, Z + 10.5), (X - 0.2, 9.4, Z - 0.5), 48, -7)                 # beside him while they go round
s.shot(tight - 0.72, (X + 4.8, 6.6, Z + 10.0), (X - 0.1, 9.6, Z), 44, -3, "ease-in-out")
s.cut(tight - 0.70, (X - 2.6, 9.0, Z + 6.4), (X, 10.5, Z), 40, 5)                          # his face: now he knows
s.shot(tight - 0.30, (X - 2.2, 9.2, Z + 5.4), (X, 10.7, Z), 36, 2, "ease-in")
s.cut(tight - 0.28, (-15.8, 6.0, -12.0), (-7.4, 4.6, -6.6), 38, -5)                  # her hands, before they close
s.shot(tight + 0.06, (-15.0, 5.9, -11.4), (-7.6, 4.7, -6.4), 34, -3, "ease-in")
s.cut(tight + 0.08, (X + 4.6, 6.6, Z + 12.4), (X - 0.2, 9.3, Z), 50, 5)                    # and the whole web shuts on him
s.shot(fist - 0.02, (X + 3.6, 7.0, Z + 10.4), (X, 9.2, Z), 46, 0, "ease-out")                       # held
s.shot(hit - 0.03, (X + 3.0, 7.4, Z + 9.0), (X, 9.1, Z), 42, -4, "ease-in")                # and she closes her fist
s.cut(hit + 0.02, (-2.5, 2.4, 8), (3.5, 10, -23), 58, -5)
s.left_behind("prey", hit + 0.25, (-8.4, 0, 0.6), "katana", size=1.2)
s.shot(hit + 0.98, (-3.0, 3.2, 9.5), (3, 9.4, -23), 56, 0, "ease-out")
s.cut(hit + 1.00, (-11.4, 2.0, 4.6), (-6.2, 4.7, -8), 54, 4)                          # low before her face: the threads still drink
s.shot(hit + 2.15, (-10.4, 2.2, 3.0), (-6.4, 4.7, -8), 47, 0, "ease-out")
s.end_film(hit + 2.1)
s.save()
