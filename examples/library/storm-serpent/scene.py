"""Storm Serpent. A mage calls the storm; it has teeth. The beast comes out of the clouds, circles over them, and dives with the lightning."""
from flame.kit import Scene

s = Scene("storm-serpent", "Storm Serpent", 9.0, palette="void", world="night-arena", caster=(-8, 0, -5),
          prompt="lightning dragon ability, the dragon dives on the enemy")
gather, grow, quiet, hit = s.mark("gather", 0.25), s.mark("grow", 1.35), s.mark("quiet", 3.65), s.mark("hit", 4.15)
X, Y, Z = C = (6, 6, -30)
bolt = s.element("lightning")

s.look_of(outfit="mage", accent="#39D8FF")
s.act([(0, "ready"), (gather + 0.3, "call", "back-out"), (grow, "both-up", "back-out"), (quiet, "wind-up", "ease-in-out"), (hit, "slam", "expo-out"), (hit + 1.6, "stand-tall", "ease-in-out")])
s.victim("target", (X, 3, Z), pose="brace", outfit="demon", floats=0.2)

bolt.charge(gather, quiet - gather, "caster")
s.aura(grow, quiet - grow, "caster", 8, "void", 0.8)
for i, (t, x, z) in enumerate(((0.55, -44, -86), (1.0, 34, -92), (1.55, -22, -74), (2.2, 40, -70), (2.8, -34, -66), (3.2, 22, -58))):   # the storm walks nearer
    s.strike(t, (x, 0, z), 170, 0.5 + 0.08 * i, "void", 18, 2, crack=False)
s.mist(0, 8.9, (0, 40, -110), 120, 6, (170, 14, 10), "void", 0.9)
s.mist(0, 8.9, (0, 66, -130), 150, 7, (220, 16, 10), "#5A86C8", 0.8)

# The beast. `travel` = studs along the path. It is seen four times: far behind the clouds, close over his head, with open jaws, and once more
# when it breaks out of the ground behind the crater and comes back to the one who called it.
way = [(30, 90, -290), (14, 74, -220), (4, 52, -150), (-1, 36, -94), (-3, 27, -62), (-1, 18.5, -34), (13, 16, -17), (34, 22, -22), (38, 34, -48), (4, 54, -62), (X - 9, 70, -48), (X - 2, 50, Z - 1), (X - 0.5, 28, Z + 4), (X, 5, Z + 4.4), (X, -26, Z + 4), (12, -52, -40), (18, -26, -50),
       (18, 4, -50), (14, 26, -50), (-2, 36, -52), (-20, 34, -48), (-33, 26, -34), (-36, 17, -18), (-26, 14, 6), (-10, 13, 13), (0, 10.5, 4), (3, 9.5, -8), (4, 9, -20)]
a, b, home = s.along(way, (X, 5, Z + 4.4)), s.along(way, (18, 4, -50)), s.along(way, (1.6, 9.8, -3))
gate, near = s.along(way, (-1, 36, -94)), s.along(way, (-1, 18.5, -34))
back = hit + 1.05
s.creature("serpent", 8.6, way, [[0, 0], [1.10, gate - 10, "ease-out"], [1.58, near - 12, "ease-in-out"], [1.88, near, "ease-in-out"], [2.90 - gather, near + 84, "ease-in-out"], [quiet - gather - 0.25, a - 60, "ease-in-out"], [hit - gather - 0.50, a - 22, "ease-in"], [hit - gather - 0.26, a - 6.5, "ease-in"], [hit - gather + 0.03, a - 4.0, "linear"], [hit - gather + 0.12, a + 10, "linear"], [back - gather, b, "linear"], [back - gather + 0.92, b + 70, "linear"], [5.75, home - 17, "ease-out"], [8.6, home - 14.5, "ease-in-out"]],
           jaw=[[0, 6], [1.15, 8], [1.55, 62, "back-out"], [1.95, 50], [2.5, 14], [quiet - gather - 0.3, 24], [quiet - gather + 0.05, 66, "back-out"], [hit - gather - 0.30, 76, "ease-in"], [hit - gather - 0.20, 14, "back-out"], [hit - gather - 0.08, 20], [hit - gather + 0.0, 8], [back - gather, 10], [back - gather + 0.3, 60, "back-out"], [back - gather + 1.0, 12], [5.6, 14], [5.9, 62, "back-out"], [6.6, 26], [7.9, 18]],
           head=[[0, [0, 0, 0]], [1.2, [0, 0, 0]], [1.55, [-20, 8, 6], "back-out"], [2.3, [0, 0, 0], "ease-in-out"], [6.0, [0, 0, 0]], [6.5, [14, 20, -6], "back-out"], [8.6, [8, 26, -4], "ease-in-out"]],
           at=gather, scale=1.6, length=118, colors="void")
s.ring(grow + 0.02, (-2, 32, -78), 80, 0.8, "void", flat=False, power=2)                       # it breaks through the clouds, straight at us
s.star(grow + 0.02, (-2, 33, -80), 44, 0.4, "void")
s.shake(grow + 0.3, 0.9, 0.7)
s.light(grow, 1.0, ("serpent", (0, 8, -14)), 10, 40, "#CFF6FF")
s.star(back + 0.02, (18, 5, -48), 40, 0.3, "void")
s.light(back, 0.9, (12, 6, -38), 14, 50, "#CFF6FF")
s.light(back + 0.2, 1.3, ("serpent", (-8, -8, 6)), 12, 50, "#CFF6FF")                       # its pale belly
s.debris(back, (18, 0, -50), 34, (0.8, 4.5), (40, 85), 0.8, radius=9)
s.upheaval(back, (18, 0, -50), 50, 5, 5)
s.dust(back, (18, 1, -50), 14, 16, (14, 40), 1.6)
s.strike(back + 0.9, (-30, 0, -96), 110, 0.7, "void", 22, 2, crack=False)
s.shake(back, 0.9, 0.7)
s.strike(0.62, (-8, 5.0, -3.4), 90, 1.0, "void", 5, 2, crack=False)                          # it answers: one bolt out of the sky into his hands
s.strike(1.02, (-8, 5.0, -3.4), 90, 0.8, "void", 5, 2, crack=False)
for t, x, z in ((6.55, 34, 78), (6.95, -46, 90), (7.3, 6, 100)):                            # behind them it goes on
    s.strike(t, (x, 0, z), 100, 0.7, "void", 22, 2, crack=False)
s.bolts(grow + 0.4, quiet - grow, ("serpent", (0, 0, 12)), 24, 6, "void")
s.bolts(grow + 0.8, quiet - grow - 0.3, ("serpent", (0, 0, 48)), 13, 4, "void")
s.light(grow, hit - grow + 1.0, ("serpent", (0, -4, 6)), 8, 70, "#39D8FF")
for i, z in enumerate((8, 26, 46, 68, 90)):                                              # lightning lives on the whole body, always
    s.bolts(grow + 0.05 * i, 8.7 - grow - 0.05 * i, ("serpent", (0, 0, z)), 9 - 0.8 * i, 3, "void")
s.glow(quiet - 0.5, hit - quiet + 0.5, ("serpent", (0, 0, 8)), 40, "#2AA8FF", 1.1, behind=6)                    # its head stands dark against its own light
s.bolts(quiet - 0.45, hit - quiet + 0.42, ("serpent", (0, 0, 5)), 30, 7, "void")
s.light(quiet - 0.45, hit - quiet + 0.5, ("serpent", (7, 1, -5)), 14, 60, "#CFF6FF")            # its face must be seen while it falls
s.portrait(0, grow, color="#39D8FF", power=1.3)
s.portrait(6.0, 2.4, color="#39D8FF", power=1.4)
s.light(quiet - 0.3, hit - quiet + 0.45, (X + 7, 12, Z + 12), 12, 34, "#2FA8FF")
s.light(quiet - 0.2, hit - quiet + 0.35, (X + 7, 4, Z - 3), 5, 20, "#FFE2C8")
s.light(quiet - 0.1, hit - quiet + 0.1, (X + 6, 6, Z + 7), 4, 24, "#FFE2C0")
s.react("target", [(0, "ready"), (grow, "brace", "back-out"), (2.95, "brace", "ease-in-out", "wide"), (quiet - 0.15, "lean-back", "expo-out", "shout")])

s.dim(quiet, hit - quiet, 0.25, 0.12, 0.02)
s.light(quiet, hit - quiet + 0.03, (X - 9, 13, Z - 8), 16, 34, "#39D8FF")                    # a cyan rim on its head
s.portrait(2.7, hit - 2.7, "target", "#FFE2C8", 2.0)
s.pull(quiet, hit - quiet, C, 30, 160)
s.shake(hit - 0.20, 1.3, 0.3)
s.star(hit - 0.20, (X, 5, Z + 3), 12, 0.16, "void", power=2)
bolt.finish(hit + 0.10, C, 56, 1.35)
s.left_behind("target", hit + 0.2, (-4.9, 0.1, -7.8), "horn")
s.debris(hit + 0.15, (X, 1, Z), 26, (0.4, 1.6), (40, 90), 0.85, radius=9)
s.upheaval(hit + 0.14, (X, 0, Z), 84, 9, 6)
s.dissolve(hit + 0.06, "target", 0.9, "burst", "void", 700)                                   # and of him there is nothing left

s.shot(0, (-3, 1.8, -13), (-8.4, 4.8, -4), 46, -5)
s.shot(grow - 0.1, (-1.5, 1.4, -12), (-8, 6.0, -5), 52, 4, "ease-in-out")
s.cut(grow, (-3.0, 1.8, 9), (-1.5, 21, -45), 62, -4)                                       # over his shoulder: it comes straight at us, roaring
s.shot(2.12, (-1.4, 2.0, 6.5), (-1.6, 16.5, -36), 50, 2, "ease-in-out")
s.cut(2.14, (-15.0, 3.0, -12.5), "serpent", 50, 6)                                              # its head, wherever it goes
s.shot(2.86, (-16.5, 2.6, -11.5), "serpent", 48, -2, "ease-in-out")
s.cut(2.88, (X + 3.4, 1.5, Z + 8.2), (X - 0.2, 4.7, Z), 46, 4)                            # the one it wants: he sees it
s.shot(quiet - 0.42, (X + 2.8, 1.6, Z + 7.2), (X - 0.2, 4.9, Z), 42, 1, "ease-in")
s.cut(quiet - 0.40, (X + 21, 1.4, Z + 6.0), (X - 0.5, 14, Z), 66, 5)                  # low before him: he looks up, open jaws come down on him
s.shot(hit - 0.30, (X + 19.5, 1.7, Z + 6.0), (X - 0.4, 9.5, Z), 58, 1, "ease-in")          # and he is between the teeth, whole, seen from the side
s.shot(hit + 0.10, (X + 18.0, 2.4, Z + 6.0), (X, 6.2, Z), 48, -3, "ease-in-out")             # one shot from the threat to the swallow
s.cut(hit + 0.12, (-2.5, 2.4, 9), (3, 13, -30), 62, -6)
s.shot(back - 0.08, (-2, 3.0, 10), (4, 12, -34), 60, 0, "ease-out")
s.cut(back - 0.05, (-3.2, 2.0, 5.5), (8, 13, -46), 58, 5)                                # it breaks out of the ground again and rears up over what it did
s.shot(back + 0.73, (-3.0, 2.2, 6.5), (2, 23, -48), 62, 0, "ease-in-out")
s.cut(back + 0.76, (-5.0, 3.1, -13.8), (-6.0, 5.2, -1), 64, 4)                                   # it comes to rest over the one who called it
s.shot(7.6, (-5.6, 3.0, -12.9), (-6.4, 4.9, -2), 60, -2, "ease-in-out")
s.end_film(7.2)
s.save()
