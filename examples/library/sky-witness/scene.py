"""Sky Witness. The night tears open high above them, an eye looks down, finds somebody, and takes them."""
from flame import points
from flame.kit import Scene

s = Scene("sky-witness", "Sky Witness", 8.3, palette="violet", world="night-arena", caster=(-8, 0, -6),
          prompt="the sky opens like a portal and a giant eye looks down and beams someone up")
call, tear, look, quiet, hit = s.mark("call", 0.15), s.mark("tear", 0.95), s.mark("look", 2.65), s.mark("quiet", 4.45), s.mark("hit", 5.25)
X, Y, Z = C = (8, 3, -28)
EYE = (2, 80, -96)
PUPIL = (7.5, 78, -95)
RISE = [q - p for p, q in zip(C, PUPIL)]
up = lambda k: tuple(round(k * q, 2) for q in RISE)   # so far along the line from where they stood into the pupil

s.look_of(outfit="mage")
s.act([(0, "ready"), (call + 0.4, "gather", "back-out"), (tear, "reach-up", "expo-out"), (look, "both-up", "ease-in-out"), (quiet, "lean-back", "ease-in-out"), (hit, "slam", "expo-out"), (hit + 0.4, "slam"), (hit + 1.3, "slam"), (hit + 1.7, "turn-away", "ease-in-out")])
s.victim("lost", C, pose="ready", outfit="king", floats=0.3, turn=(0, 150, 0))
s.react("lost", [(0, "ready"), (tear + 0.3, "brace", "back-out"), (look + 0.1, "lean-back", "expo-out"), (look + 0.9, "hung", "ease-in-out"), (quiet, "struggle", "ease-in-out", "wide"), (hit - 0.55, "spread", "back-out", "shout"), (hit - 0.2, "both-up", "expo-in", "shout")])
s.move("lost", look, [(0, (0, 0, 0)), (0.45, (0, 0.4, 0), "ease-in-out"), (1.2, up(0.09), "ease-in-out"), (quiet - look, up(0.17), "linear"), (hit - look - 0.95, up(0.36), "ease-in"), (hit - look - 0.55, up(0.86), "ease-out"), (hit - look - 0.05, up(0.93), "ease-in")],
       turn=[(0, (0, 0, 0)), (0.6, (-18, 10, 6), "ease-in-out"), (1.5, (-42, 34, 12), "ease-in-out"), (quiet - look, (-50, 60, -8), "ease-in-out"), (hit - look - 0.95, (-60, 40, 0)), (hit - look - 0.60, (-16, 26, 10), "ease-out"), (hit - look - 0.18, (-24, 10, -8), "ease-in-out")])

# he calls: silk of light winds up round him and is drawn into the sky
s.light_ribbons(call, tear - call + 1.4, "caster", 6.5, 5, 13, palette="violet", into=0.8)
s.seal(call, quiet - call, (-8, 0.1, -6), 17, palette="violet", power=1.6)
s.floaters(call + 0.2, look + 0.9 - call, (-6, 0, -30))
s.portrait(0, tear, color="#A27CFF", power=1.2)
s.light(tear, hit - tear, (X - 5, 7, Z + 8), 3.4, 26, "#FFE2C0")                         # warm light on the one it wants

# the wound, high in the sky: clouds are wound up round it, it cracks open with a jerk, the eye looks left, right, and then down at them
for i, (k, spin, o, br) in enumerate(((250, 26, 0.75, 0.55), (330, -15, 0.5, 0.35))):
    ring = s.paint("torn-ring", 1024, ["#000000", "#0C0626", "#2A1470", "#6A3BD8", "#C9A6FF"], seed=9 + i, inner=0.34, outer=0.95, swirl=3.0, cover=0.62)
    s.add("card", tear - 0.35, hit + 1.5 - tear, (2, 82 + 4 * i, -108 - 8 * i), "storm-ring", asset=ring, faceCamera=True, blend="additive", size=[[0, [k * 0.5] * 2, "expo-out"], [0.9, [k] * 2], [hit + 0.2 - tear, [k * 1.05] * 2, "ease-in"], [hit + 1.5 - tear, [k * 0.3] * 2]], spin=[[0, 0, "linear"], [6, spin * 6]], opacity=[[0, 0], [0.5, o], [hit + 0.2 - tear, o], [hit + 1.5 - tear, 0]], brightness=br, importance=6)
s.rift(call + 0.22, tear - call - 0.1, (-8, 5.7, -7.9), 3.6, 0.5, angle=97, turn=(8, 0, 0), inside="void", palette="violet", power=1.2, open=0.34, close=0.16)     # first it is only a crack between his fists
s.rift(tear, hit + 0.03 - tear, EYE, 190, 0.46, angle=97, turn=(34, 0, 0), inside="eye", palette="violet", power=1.35, open=0.95, close=0.52, look=((0.08, 0.14, 0.03), (0.17, -0.15, 0.02), (0.27, 0.03, -0.10), (0.90, 0.02, -0.11)), gaze=1.95)
s.shake(tear, 0.9, 1.0)
s.bolts(tear + 0.05, 0.6, (2, 70, -84), 60, 5, "violet")
for i in range(6):
    s.strike(tear + 0.55 + (0, 0.4, 0.75, 1.5, 2.3, 3.1)[i], ((-44, 36, -30, 48, -52, 30)[i], 0, (-90, -82, -104, -94, -86, -110)[i]), 80, 0.6, "violet", 16, 2, crack=False)

# it has found somebody: light falls out of the eye onto them, and they lose the ground
s.shaft(look, hit - look, PUPIL, (X, 0, Z), 15, "holy", 1.3)
s.shaft(look + 1.1, hit - look - 1.1, PUPIL, "lost", 6, "holy", 1.2, lift=False)      # it holds them tighter
s.light(hit - 0.95, 0.93, ("lost", (2.5, -2.5, 6)), 14, 18, "#FFD98A")
s.light(look + 0.2, hit - look - 0.75, ("lost", (1, 2, 5)), 6, 22, "#FFE2A0")             # they stay gold and to be seen, however small they get
s.portrait(look - 0.1, hit - look + 0.06, "lost", "#FFE8C0", 2.4)
s.portrait(hit + 0.8, 2.0, color="#A27CFF", power=0.7)
s.star(look, PUPIL, 40, 0.6, "holy", power=3)
s.shake(look, 0.8, 0.5)
s.ring(look + 0.05, (X, 0.3, Z), 40, 0.7, "holy")
s.dust(look, (X, 0.3, Z), 6, 12, (8, 24), 1.0)
for i, t in enumerate((0.6, 1.1, 1.5, 1.8)):
    s.star(look + t, "lost", 7 + 2 * i, 0.22, "holy")
    s.shake(look + t, 0.15 + 0.08 * i, 0.2)

# everything holds its breath; then they are gone into it, and it shuts
s.dim(quiet, hit - quiet, 0.55, 0.08, 0.02)
s.pull(quiet, hit - quiet - 0.4, "lost", 26, 120, "#FFF0C0")
s.dissolve(hit - 0.06, "lost", 0.3, "burst", "holy", 500)
s.ink_frame(hit, (2, 60, -86), 0.13, palette="violet", floor=0)
s.star(hit + 0.10, (2, 78, -92), 200, 0.7, "violet", power=3.4)
s.ring(hit + 0.12, (2, 78, -92), 340, 1.1, "violet", flat=False, power=3)
s.ring(hit + 0.30, (2, 78, -92), 250, 0.9, "holy", flat=False, power=2)
s.rays(hit + 0.10, (2, 78, -92), 60, 60, (180, 420), (0.25, 0.6), "#E9D6FF", 3.0)
s.flash(hit + 0.10, 0.6, 0.2, "#E9D6FF")
s.shake(hit + 0.08, 2.0, 1.1)
s.punch(hit + 0.08, 0.9, 0.35)
s.light(hit + 0.1, 0.9, (0, 30, -40), 16, 60, "#D9C2FF")
s.dust(hit + 0.18, (X, 1, Z), 14, 16, (20, 60), 1.8)
s.shake(hit + 0.55, 0.5, 0.4)

# nothing is left of them but the light on the floor where they stood; the stones remember that they are heavy, and a hair of light shows where the sky was open
s.pool(hit + 0.1, 3.0, (X, 0.05, Z), 20, "holy", 1.6)
s.scar(hit + 0.2, 2.8, (X, 0.08, Z), 34, "holy")
s.ring(hit + 0.34, (X, 0.2, Z), 60, 0.8, "holy")
s.chasm(hit + 0.55, (X - 15, 0, Z + 1), (X + 13, 0, Z - 3), 8.5, palette="violet", open=0.2, crumble=False)          # it has left its own shape in the ground: a slit, and an iris of light round it
s.arc_cut(hit + 0.6, (X - 19, 0.3, Z + 1), (X + 17, 0.3, Z - 3), 0.42, 2.6, (X, 40, Z), "violet", 1.3, width=0.5, torn=0.6)
s.arc_cut(hit + 0.6, (X - 19, 0.3, Z + 1), (X + 17, 0.3, Z - 3), -0.42, 2.6, (X, 40, Z), "violet", 1.3, width=0.5, torn=0.6)
s.shake(hit + 0.55, 1.2, 0.5)
s.light(hit + 0.2, 2.8, (X, 3, Z), 6, 34, "#FFE2A0")
s.debris(hit + 0.45, (X, 24, Z), 26, (0.3, 1.9), (2, 9), 1.0, radius=13, colors=["#3A3450", "#544A70", "#241F36"])
s.swarm(hit + 0.25, 2.8, (X, 9, Z), [(0, points.ball(9)), (0.2, points.dust(8, 16), {"seconds": 2.3, "stir": 5, "order": "random"})], 170, "holy", (0.12, 0.4), 1.2, vanish=1.0)
s.left_behind("lost", hit + 0.70, (-6.4, 0, -4.2), "crown", size=1.3)                    # and what is left of a king falls down at his feet
s.mist(hit + 0.3, 2.9, (X, 2, Z - 14), 34, 6, (70, 4, 24), "violet", 0.8)

s.shot(0, (-4, 1.6, -13), (-8, 4.4, -5), 44, -4)
s.shot(tear - 0.1, (-3.2, 1.4, -12), (-7.4, 5.4, -6), 48, 3, "ease-in-out")
s.cut(tear + 0.02, (-3.5, 1.5, 9), (0, 34, -60), 74, -4)                             # small people, whole sky
s.shot(look - 0.44, (-2.4, 1.8, 7), (1, 34, -60), 70, 2, "ease-in-out")
s.cut(look - 0.42, (0.5, 8, -14), (2.6, 80, -94), 36, 8)                               # the eye alone: it has seen something
s.shot(look - 0.05, (0.5, 8, -14), (2.6, 78, -94), 29, 5, "expo-out")
s.cut(look, (12.2, 1.5, -18), (6.4, 10, -36), 64, 5)                                 # beside the one it has found, looking up along the light
s.shot(look + 1.1, (12.2, 2.0, -16.5), (6.8, 15, -38), 64, 1, "ease-in-out")
s.cut(look + 1.12, (10.6, 1.4, -17.5), (7.4, 25, -47), 50, -4)                        # right under them: they get smaller and smaller on the way into the pupil
s.shot(hit - 0.95, (10.6, 17.0, -40.0), (7.6, 36, -58), 52, 0, "ease-in")
s.shot(hit - 0.74, (11.2, 24.0, -45.0), (7.2, 56, -76), 52, 0, "linear")                 # one flight behind them, right into the black of it, without a cut
s.shot(hit - 0.55, (10.0, 49.0, -69.0), (7.2, 70.0, -88), 50, -2, "ease-out")                          # their small shape stands against the black, for one breath
s.shot(hit - 0.01, (9.8, 51.5, -71.0), (6.8, 72.0, -90), 52, 2, "ease-in-out")                   # and the lids come together over them
s.cut(hit + 0.02, (-4, 2.2, 7), (0, 42, -66), 66, -6)
s.shot(hit + 0.92, (-3.4, 3.0, 9), (2, 26, -58), 64, 0, "ease-out")
s.last_look(hit + 0.94, (X, 0, Z), 40, until=hit + 1.75)
s.cut(hit + 1.77, (-11.0, 1.5, 3.6), (-6.2, 5.0, -9), 54, 4)                         # his face; behind him the light on the floor is all that is left
s.shot(hit + 2.6, (-10.2, 1.7, 2.2), (-6.4, 4.9, -9), 48, -1, "ease-out")
s.end_film(hit + 2.55)
s.save()
