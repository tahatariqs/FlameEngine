"""Petal Step. She comes apart into blossom, the wind carries her past him, she stands behind him, and only then the cut opens and he comes apart as she did."""
import math

from flame import points
from flame.kit import Scene

s = Scene("petal-step", "Petal Step", 8.5, palette="blossom", world="night-arena", caster=None,
          prompt="teleport slash where she turns into cherry petals, appears behind him, and he gets cut after a pause")
draw, gone, there, quiet, hit = s.mark("draw", 0.45), s.mark("gone", 1.1), s.mark("there", 2.72), s.mark("quiet", 3.2), s.mark("hit", 4.0)
A, B, C = (-9, 3, -14), (13, 3, -34), (3, 3.2, -25)
bloom = s.element("blossom")
BLADE = ("katana", "#FF8FC0")

s.victim("dancer", A, gone + 0.9, 0, pose="ready", outfit="weaver", shirt="blossom", pants="petals", accent="#FF6FA8", color="#F3DDE6", floats=0, turn=(0, 28, 0), holds=BLADE)
s.react("dancer", [(0, "ready"), (draw, "wind-up", "back-out"), (gone - 0.12, "wind-up"), (gone + 0.02, "slash", "expo-out")])
s.victim("dancer-again", B, None, there + 0.10, pose="slash", outfit="weaver", shirt="blossom", pants="petals", accent="#FF6FA8", color="#F3DDE6", floats=0, turn=(0, -40, 0), holds=BLADE)
s.react("dancer-again", [(there, "slash"), (quiet - 0.22, "slash"), (quiet + 0.12, "stand-tall", "ease-in-out")])
s.victim("target", C, pose="ready", outfit="demon", accent="#5CA8FF", floats=0, turn=(0, 120, 0))
s.react("target", [(0, "ready"), (gone, "brace", "back-out"), (quiet + 0.2, "ready", "ease-in-out"), (hit, "ready"), (hit + 0.10, "lean-back", "expo-out")])

# petals in the air from the first moment
s.swarm(0, 8.3, (0, 9, -24), [(0, points.ball(26)), (0.1, points.dust(9, -4), {"seconds": 7.4, "stir": 6, "order": "random"})], 260, "blossom", (0.2, 0.5), 0.6)
bloom.bits(0, 8.0, (2, 12, -20), 26, 0.7, 2.4, grain=0.30)
s.portrait(0, gone, "dancer", "#FF6FA8", 1.2)
s.light(0, 8.3, (0, 12, -14), 3, 40, "#9FB8FF", [[0, 2.6], [8.3, 2.6]])                       # a cold moon, so that only the blossom is pink
s.star(draw + 0.12, (-7.6, 6.4, -15.5), 7, 0.3, "blossom")                                # the blade catches the light
bloom.trail(0.15, [(0.11 * i, (-9 + 3.2 * math.cos(1.0 * i), 0.4 + 0.30 * i, -14 + 3.0 * math.sin(1.0 * i))) for i in range(9)], 0.9, 2.2, 0.6)

# she lets go of her shape and is a river of petals that goes right through him
bloom.unmake("dancer", gone, 1.4, 1.3, way=(6, 3, -4), up=True)
way = [(-9, 3, -14), (-6, 6, -13), (-1, 5.5, -19), (3, 4, -25), (8, 4.5, -30), (13, 3, -34)]
for i, (dy, w, late) in enumerate(((0.0, 3.4, 0.0), (1.9, 2.4, 0.07), (-1.6, 2.2, 0.12))):
    bloom.trail(gone + 0.48 + late, [(0.21 * j, (x, y + dy * (1 - j / 5), z)) for j, (x, y, z) in enumerate(way)], 1.2, w, 0.75)
s.swarm(gone + 0.42, there - gone - 0.07, (0, 0, 0), [(0, points.stream(way, 2.4, 16))], 380, "blossom", (0.12, 0.36), 1.0, travel=[[0, 2], [there - gone - 0.36, 46, "ease-in-out"]], appear=0.15)
s.flinch("target", gone + 1.15, 1.1, (1, 0.2, -0.8))
s.victim("dancer-pass", (6.4, 3, -24.0), 0.22, gone + 1.13, pose="slash", outfit="weaver", shirt="blossom", pants="petals", accent="#FF6FA8", color="#F3DDE6", floats=0, turn=(0, -100, 0), holds=BLADE)      # for five pictures she is there: it is her who cuts him
s.portrait(gone + 1.05, 0.4, "dancer-pass", "#FFC4E0", 2.0)
bloom.cut(gone + 1.12, (3, 3.5, -25), 13, 14, 0.42, 1.0)                                      # the blade in the river of petals
s.shake(gone + 1.13, 0.8, 0.3)
s.dust(gone + 1.13, (3, 0.3, -25), 5, 8, (8, 26), 0.8)
s.assemble(there - 0.55, "dancer-again", 0.6, "funnel", "blossom", 700)
bloom.bits(there - 0.1, None, B, 3.0, 1.2, 0.9, burst=60, grain=3.0)

s.portrait(there, hit - there, "dancer-again", "#FF6FA8", 1.2)

# nothing happens. She lowers the blade. A line of light stands in the air
s.dim(quiet, hit - quiet, 0.6, 0.30, 0.02)
s.grey(quiet, hit - quiet, 0.55)
PAUSE = (13.4, 2.6, -44.4)                                                                 # the camera of the pause: her on the left, sharp, him on the right behind her
bloom.sever("target", hit - 0.62, 0.62 + 0.16, 24, eye=(-2.6, 3.4, -14.2), power=0.8, lasts=8.0 - hit, high=0.35)      # the line is in him already; he does not know it yet
s.portrait(quiet, hit + 1.0 - quiet, "target", "#9FC8FF", 2.2)
s.light(hit + 0.1, 1.2, (-2.5, 7, -18), 7, 20, "#DCE8FF")                                      # cold light on him: only what comes out of the wound is pink

# one cut, across the whole picture; then he comes apart, and the ground with him
s.screen_cut(hit - 0.05, (3, 4.8, -25), 0.42, 19, 0.26, "blossom", behind=3)
s.ink_frame(hit + 0.02, (3, 4.6, -25), 0.13, palette="blossom", floor=0)
s.flash(hit + 0.14, 0.4, 0.16, "#FFC4E0", veil=0.1)
s.shake(hit + 0.1, 1.6, 0.8)
s.punch(hit + 0.1, 0.8, 0.3)
bloom_ = hit + 1.36                                                                         # first we see him fall in two. Then all of him is blossom, and the ground opens with it
s.star(bloom_, (3, 3.4, -25), 44, 0.35, "blossom", power=3.2)
s.shake(bloom_, 1.4, 0.8)
s.punch(bloom_, 0.7, 0.3)
bloom.jets(bloom_, (3, 3.0, -25), 32, 13, 0.8)
bloom.bits(bloom_, None, (3, 3.6, -25), 6, 1.4, 1.8, burst=220, grain=1.1)
s.ring(bloom_, (3, 0.3, -25), 90, 0.7, "blossom")
s.light(bloom_, 2.4, (3, 6, -21), 12, 60, "#FF8FC0")
s.chasm(hit + 0.16, (-10, 0, -12), (11.5, 0, -32), 3.4, palette="blossom", open=0.14, crumble=False)
s.debris(hit + 0.2, (0, 0.8, -22), 16, (0.2, 0.8), (12, 30), 0.9, radius=5)            # the way she went is cut into the floor
s.upheaval(bloom_, (3, 0, -25), 27, 4, 3.0)
for i in range(2):                                                                          # two arms of petals wind up into the sky, with the night between them
    q = [(0.10 * k, (3 + (5 + 0.75 * k) * math.cos(0.62 * k + math.pi * i), 1 + 0.17 * k * k, -25 + (4 + 0.6 * k) * math.sin(0.62 * k + math.pi * i))) for k in range(15)]
    bloom.trail(bloom_ + 0.10 + 0.10 * i, q, 1.2, 3.4, 1.0)
s.swarm(bloom_ + 0.1, 2.9, (3, 5, -25), [(0, "burst"), (0.15, points.lotus(17, 9), {"seconds": 0.8, "order": "out"}), (1.5, points.dust(12, -5), {"seconds": 1.3, "order": "random", "stir": 5})], 1100, "blossom", (0.12, 0.4), 0.9)
bloom.bits(bloom_ + 0.6, 2.6, (6, 14, -30), 22, 1.6, 2.4, grain=0.6)
bloom.bits(bloom_ + 0.6, 2.4, (12, 9, -36), 9, 0.8, 2.0, grain=0.8)                         # and single petals come down past her
s.portrait(bloom_ + 0.5, 2.0, "dancer-again", "#FF6FA8", 1.4)

s.shot(0, (-13.4, 4.2, -4.4), (-2.5, 4.2, -23.8), 48, -3)                                  # over her shoulder: him
s.shot(0.53, (-13.0, 4.1, -5.0), (-2.3, 4.2, -23.8), 45, -1, "ease-in-out")
s.cut(0.55, (-14.0, 2.6, -21), (-8.4, 4.0, -13.5), 40, 3)
s.shot(gone, (-13.0, 2.2, -20), (-7.8, 4.4, -14), 44, -2, "ease-in-out")
s.shot(gone + 0.74, (-12.2, 2.4, -20.0), (-7.6, 4.8, -14), 40, 1, "ease-in-out")           # she goes from the feet up, her face last
s.cut(gone + 0.76, (-5, 2.0, 2), (1, 6, -20), 56, -5)
s.shot(gone + 0.96, (-4, 2.0, 0), (2, 5, -22), 54, -2, "ease-in-out")
s.cut(gone + 0.98, (10.6, 2.4, -14.5), (3.0, 3.8, -25), 46, 6)                          # right beside him while she goes through
s.shot(gone + 1.34, (10.8, 2.5, -15.0), (4.0, 3.8, -25.6), 47, 1, "ease-out")
s.cut(gone + 1.36, (17.5, 2.6, -15.5), (8.4, 4.4, -29.6), 52, -4)                         # from the side, both of them: the petals leave him, and behind his back they are her again
s.shot(quiet - 0.02, (16.6, 2.8, -17.0), (8.4, 4.4, -29.8), 48, 0, "ease-in-out")
s.cut(quiet, PAUSE, (8.4, 4.2, -30), 46, 4)
s.shot(hit - 0.05, (12.9, 2.7, -43.2), (8.0, 4.2, -30), 42, 1, "ease-in-out")
s.cut(hit + 0.01, (-5, 2.0, 1), (3, 8, -25), 62, -6)
s.cut(hit + 0.13, (-2.6, 3.4, -14.2), (3.9, 3.6, -25), 48, -5)                             # and now look at him, from before: his face, and far behind him her back
s.shot(hit + 0.75, (-1.9, 2.8, -15.4), (3.8, 3.0, -25), 44, -2, "ease-out")
s.shot(bloom_ - 0.01, (-1.6, 2.5, -15.9), (3.8, 2.2, -25), 44, 0, "ease-in-out")
s.cut(bloom_, (-1.5, 2.4, -5.5), (3, 11, -25), 66, 5)
s.shot(bloom_ + 0.62, (-2.2, 3.0, -3.5), (3, 11, -25), 64, 0, "ease-out")
s.cut(bloom_ + 0.64, (17.4, 1.7, -42.6), (9.0, 5.0, -29), 52, -4)                      # low before her face, and behind her the storm that was a man
s.shot(bloom_ + 1.6, (16.6, 1.9, -41.2), (9.4, 4.8, -29), 46, -1, "ease-out")
s.end_film(bloom_ + 1.45)
s.save()
