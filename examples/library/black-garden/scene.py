"""Black Garden. The floor turns into a gate, black roots come out of it, a hand as big as a house shuts round a king and takes him down, it snaps shut, and only his crown comes back."""
import math

from flame.kit import Scene, pose
from flame import people
from flame.sculpt import Model

s = Scene("black-garden", "Black Garden", 8.35, palette="violet", world="night-arena", caster=(-8, 0, -6),
          prompt="shadow roots grab a king and drag him into a dark portal in the ground")
drop, open_, grab, hit, home = s.mark("drop", 0.35), s.mark("open", 0.95), s.mark("grab", 1.72), s.mark("hit", 4.70), s.mark("home", 5.80)
hand = s.mark("hand", 2.35)
shut = s.mark("shut", hand + 0.50)
X, Y, Z = C = (6, 3, -26)
dark = s.element("shadow")

s.look_of(outfit="demon", accent="#A24BFF")
s.act([(0, "stand-tall"), (drop, "point", "back-out"), (open_ + 0.1, "call", "ease-in-out"), (grab, "both-up", "expo-out"), (grab + 0.5, "spread", "ease-in-out"), (shut, "gather", "expo-out"), (hit - 0.75, "gather"), (hit, "slam", "expo-out"), (home - 0.1, "stand-tall", "ease-in-out"), (home + 0.45, pose((2, -8, 0), 0.04, waist=(4, -6, 0), neck=(14, 10, 0), left=(10, 0, -16), left_elbow=24, right=(74, 0, 26), right_elbow=44, hips=(12, -10), knees=(-12, -8)), "back-out", "grin")])   # he looks down at it and opens his hand
s.victim("king", C, pose="stand-tall", outfit="king", floats=0.1, turn=(0, 150, 0))
s.react("king", [(0, "stand-tall"), (open_ + 0.25, "brace", "back-out", "wide"), (grab, "struggle", "back-out", "wide")])

# one drop falls from his finger, runs over the floor, and the floor is no longer a floor
s.glow(0.05, open_, s.hand("right"), 5, "#A24BFF", 1.5)
s.star(drop, s.hand("right"), 9, 0.4, "violet")
dark.trail(drop, [(0, (-4.6, 4.4, -9)), (0.30, (-2.6, 1.0, -14)), (0.45, (-0.5, 0.5, -18)), (open_ - drop, (X, 0.4, Z))], 0.9, 1.8, 0.5)
s.portrait(0, open_, color="#A24BFF")
s.light(open_, hit - open_, (X - 5, 9, Z + 9), 3.4, 30, "#C9D6FF")                # cold light on the king, so that his gold stays gold
s.ring(open_, (X, 0.3, Z), 50, 0.7, "violet")
s.shake(open_, 0.7, 0.4)
for i, dx in enumerate((-15, 0, 15)):                                                        # light behind the garden, so that every root has a bright rim
    s.light(open_ + 0.3, hit - open_ - 0.2, (X + dx, 9, Z - 29), 5, 20, "#C07BFF")
s.portrait(open_, hit - open_ - 0.5, "king", "#FFE6C0", 1.5)

# the garden grows up behind him, taller and taller
s.roots(open_ + 0.15, hit - open_ - 0.1, (X, 0, Z - 23), 13, 20, 13, "violet", 1.7, 1.1, curl=0.7, seed=2)
s.roots(open_ + 0.45, grab - open_ + 0.2, (X, 0, Z), 9, 7, 9, "violet", 1.5, 0.6, curl=0.5, seed=1)
s.mist(open_, 6.9, (X, 1.4, Z - 16), 26, 6, (70, 2, 20), "violet", 0.8)

# the gate opens under him, and out of it comes the hand. It stands open over him, shuts, and takes him down
s.ground_portal(grab, hit - grab, (X, 0, Z - 1.5), 26, "violet", 1.1, close=0.30)
s.giant_hand("king", hand, hit - hand, 14, grab=shut - hand, palette="violet", power=1.2, face=(-0.35, 1), down=True)
s.shake(hit - 0.75, 0.9, 0.4)

# it snaps shut
s.dim(hit - 0.30, 0.30, 0.7, 0.10, 0.02)
s.ink_frame(hit, (X, 2, Z), 0.13, palette="violet", floor=0)
s.feathers(hit + 0.10, (X, 3, Z), 46, 0.8, 9, 190, "violet", 1.5, second=False)
dark.jets(hit + 0.10, (X, 2, Z), 24, 11, 0.45, floor=0)
s.star(hit + 0.10, (X, 3, Z), 26, 0.22, "violet", power=2.4)
s.light(hit + 0.10, 0.6, (X, 6, Z + 5), 12, 55, "#C07BFF")
s.ring(hit + 0.10, (X, 0.3, Z), 80, 0.6, "violet")
s.upheaval(hit + 0.12, (X, 0, Z), 44, 5, 3.6)
s.debris(hit + 0.10, (X, 0.5, Z), 40, (0.3, 1.6), (26, 70), 0.85, radius=7)
s.shake(hit + 0.08, 1.7, 0.8)
s.punch(hit + 0.08, 0.7, 0.3)
s.scar(hit + 0.2, 3.1, (X, 0.06, Z), 26, "violet")
s.embers(hit + 0.4, 2.9, (X, 0, Z), 40, (30, 1, 30), 0.3, ["#D9A6FF", "#8E3BFF"])

# only his crown comes back: it is spat out, falls, rings on the stone and lies still
V, _, T = people.shape(people._key("mesh", "crown")[1])                                    # the very crown he wore
V = V - (V.min(axis=0) + V.max(axis=0)) / 2
m = Model(3).part("band", "#D9932A")
for q in T:
    m._sink.poly(V[q], [(0.5, 0.5)] * 3)
m.part("gems", "#FF3A4E")
for i in range(3):
    a = math.radians(-90 + 45 * (i - 1))
    m.gem(0.16, 0.08, 6, at=(0.76 * math.cos(a), -0.12, 0.76 * math.sin(a)))
crown = s.sculpt("king-crown", m)
P, T0 = (-4.4, 0.42, -12.4), hit + 0.12
L = 8.25 - T0
s.add("shape", T0, L, P, "crown", asset=crown, material="Metal", color="#FFB52E", size=[1.25, 1.25, 1.25], spinAxis=[0.45, 0.9, 0.1], edgeColor="#FFE9A8", edgeGlow=0.10, edgeWidth=0.010, importance=10,
      move=[[0, [X - P[0], 1.0, Z - P[2]], "ease-out"], [0.55, [3.2, 15, -5], "ease-in"], [1.10, [0.6, 0.1, -0.8], "ease-out"], [1.32, [0.9, 0.9, -0.4], "ease-in"], [1.54, [0.1, 0.05, -0.1], "ease-out"], [1.66, [0, 0.35, 0], "ease-in"], [1.78, [0, 0, 0]], [L, [0, 0, 0]]],
      spin=[[0, 0, "linear"], [1.10, 700, "ease-out"], [1.9, 1060, "ease-out"], [L, 1080]])
for t, k in ((1.10, 1.0), (1.54, 0.6), (1.78, 0.35)):
    s.clang(T0 + t, P, power=0.55 * k)
    s.dust(T0 + t, P, 2.2 * k, 6, (4, 12), 0.5)
s.light(home, 2.0, (-1.5, 3.0, -13.5), 5, 14, "#FFE2A8")
s.portrait(hit, 1.1, color="#A24BFF", power=2.0)
s.portrait(home - 0.1, 2.1, color="#A24BFF", power=1.3)

s.shot(0, (-4, 2.0, -13), (-8, 4.6, -5), 42, 4)
s.shot(open_ - 0.12, (-5.0, 1.8, -13), (-7.4, 4.6, -7), 42, 2, "ease-in-out")
s.cut(open_ - 0.10, (-4.4, 4.4, 5.2), (0.6, 4.2, -19), 48, -3)                            # over his shoulder: how far the king is, and what runs toward him
s.shot(grab - 0.02, (-3.6, 4.0, 3.0), (1.4, 4.6, -21), 46, 2, "ease-in-out")
s.cut(grab, (X - 9, 12.0, Z + 13), (X, 1.6, Z), 48, -4)                                  # it opens under him
s.shot(hand - 0.02, (X - 7.4, 10.4, Z + 11), (X, 1.8, Z), 45, 0, "ease-in-out")
s.cut(hand, (X - 6.0, 1.5, Z + 18.0), (X + 0.2, 7.4, Z - 2), 60, 6)                       # low before him: it stands up behind his back
s.shot(shut - 0.05, (X - 5.4, 1.6, Z + 17.0), (X + 0.2, 7.0, Z - 2), 58, 3, "ease-out")
s.shot(shut + 0.12, (X - 3.0, 2.4, Z + 16.0), (X + 0.2, 4.4, Z), 50, -3, "expo-out")          # and shuts: his face between the claws
s.shot(shut + 0.58, (X - 1.6, 2.8, Z + 13.6), (X + 0.2, 4.2, Z), 44, 2, "ease-in-out")
s.cut(shut + 0.60, (X - 5.0, 13.0, Z + 17.0), (X + 0.2, 2.6, Z - 1), 50, -5)                 # down it goes with him: chest, crown, claws, nothing
s.shot(hit - 0.02, (X - 3.4, 13.6, Z + 12.6), (X + 0.2, -1.2, Z - 0.5), 46, 0, "ease-in")
s.cut(hit + 0.02, (0.6, 2.8, 5), (2.2, 8.0, -26), 62, -5)
s.shot(home - 0.02, (0.2, 3.4, 6), (2.6, 6.5, -26), 57, 0, "ease-out")
s.cut(home, (-2.6, 0.7, -17.4), (-5.6, 2.9, -8), 50, 3)                               # the crown before the lens, he stands behind it
s.shot(8.35, (-3.0, 0.8, -16.4), (-6.0, 3.0, -8), 46, 0, "ease-in-out")
s.end_film(home + 1.05)
s.save()
