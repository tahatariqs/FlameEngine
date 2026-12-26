import math
from flame.kit import Palette, Scene, pose

silk = Palette(("#000000", "#140E8C", "#4A46F2", "#B0B8FF", "#FFFFFF"), "#FFA01E", ("#FFFFFF", "#FFC23C", "#B0B8FF"), ("#28243A", "#332C4A", "#17132A"))
gold = Palette(("#000000", "#A83A00", "#FF8E12", "#FFDC7A", "#FFFFFF"), "#6A5CFF", ("#FFFFFF", "#FFD23A", "#FF8A1E"), silk.rock)
fire = Palette(("#000000", "#B41400", "#FF6A0A", "#FFD050", "#FFFFFF"), "#6A4CFF", ("#FFFFFF", "#FFC23C", "#FF7A1E"), silk.rock)
s = Scene("painted-threads", "Painted Threads", 8.4, palette=silk, world="black-mirror", seed=8134, caster=(-9, 0, 0),
          prompt="Golden threads snap across the dark. Between them a huge veil of glass-thin cloth unfurls, folds round a lifted enemy and squeezes. The caster pulls: fire eats across the veil and only burning strips are left, whipping round faster and faster until they vanish into one white star. Black. Then an enormous rolling fireball, stone everywhere, violet smoke, and a burning crater.")
X, Z = 7, -26
CORE = (X, 13, Z)
unfurl, wrap, squeeze, pull_, star_, black, boom = s.mark("unfurl", 0.30), s.mark("wrap", 1.10), s.mark("squeeze", 2.30), s.mark("pull", 2.72), s.mark("star", 3.86), s.mark("black", 4.20), s.mark("boom", 4.52)
S = s.sheet

s.world("black-mirror", sky={"top": "#010105", "horizon": "#07061C", "ground": "#010103", "stars": 0.15}, fog={"color": "#0A0824", "density": 0.001}, key={"strength": 0.25}, rim={"color": "#8C7CFF", "strength": 0.9}, floor={"reflect": 0.8, "color": "#05040C"})
s.look_of(all="#1C1626", head="#2A2030", hands="#FFB52E")
s.preview["character"]["rotation"] = [0, -30, 0]
L, R = s.hand("left"), s.hand("right")
s.act([(0, pose((2, 0, 0), .2, right=(70, 0, -20), left=(70, 0, 20), right_elbow=70, left_elbow=70)), (0.16, pose((-6, 0, 0), .22, waist=(-4, 0, 0), right=(96, 0, 40), left=(80, 0, -60), right_elbow=4, left_elbow=10), "back-out"), (0.7, pose((-10, 0, 0), .2, waist=(-8, 0, 0), neck=(12, 0, 0), right=(150, 0, 26), left=(140, 0, -40), right_elbow=10, left_elbow=16), "ease-out"), (1.6, pose((-6, 0, 0), .16, waist=(-4, 8, 0), neck=(10, 0, 0), right=(118, 0, 30), left=(96, 0, -50), right_elbow=16, left_elbow=24), "ease-in-out"),
       (squeeze, pose((-8, 0, 0), .18, waist=(-6, 12, 0), neck=(10, 0, 0), right=(110, 0, 34), left=(100, 0, -40), right_elbow=10, left_elbow=10), "ease-in-out"), (pull_ + .06, pose((14, 0, 0), .5, waist=(12, -20, 0), neck=(-6, 8, 0), right=(60, 0, -14), left=(50, 0, 10), right_elbow=110, left_elbow=110), "expo-out"), (star_ - .1, pose((4, 0, 0), .34, waist=(4, -10, 0), neck=(4, 0, 0), right=(92, 0, 4), left=(30, 0, -30), right_elbow=40, left_elbow=60), "ease-in-out"), (star_ + .06, pose((2, 0, 0), .3, neck=(8, 0, 0), right=(112, 0, 14), right_elbow=0, left=(16, 0, -30), left_elbow=30), "back-out"),
       (boom - .02, pose((6, 0, 0), .4, right=(100, 0, 6), right_elbow=30, left=(30, 0, -30))), (boom + .10, pose((-16, 0, 0), .6, .5, waist=(-10, 0, 0), neck=(8, 0, 0), right=(70, 0, 70), right_elbow=60, left=(80, 0, -60), left_elbow=70), "expo-out"), (boom + .9, "brace", "ease-in-out"), (6.6, "stand-tall", "ease-in-out"), (8.3, "stand-tall")])

# ---- the one it happens to -------------------------------------------------------------------------------------------------------
v = s.victim("caught", (X, 3, Z), boom - .02, pose="struggle", color="#140A08", floats=.8, turn=(0, 200, 0))
s.move(v, 0, [(0, (0, 0, 0)), (wrap - .3, (0, .4, 0), "ease-in-out"), (wrap + .5, (0, 9.6, 0), "ease-in-out"), (squeeze, (0, 10.4, 0), "back-in"), (pull_, (0, 9.2, 0)), (star_, (0, 9.6, 0))], turn=[(0, (0, 0, 0)), (wrap, (-6, 20, 0), "ease-in-out"), (squeeze, (-22, 80, 10), "ease-in"), (pull_, (-40, 130, -14)), (star_, (-20, 520, 10), "ease-out"), (boom, (-60, 540, 0))])
s.glow(0, boom - .3, v, 16, "#FF8E12", 1.5, .9, behind=2)
s.star(wrap + .1, CORE, 15, pull_ - wrap, silk, spin=40, power=2.0)

# ---- threads, then the veil ---------------------------------------------------------------------------------------------------------
s.light(0, black, (-6, 4, 5), 2.2, 16, "#FF9A2E", [[0, 1.5], [.4, 3], [2.6, 2], [star_, 4], [black, 0]]); s.light(0, black, (-13, 7, -5), 2, 18, "#6A5CFF", [[0, 0], [.6, 3], [pull_, 2], [black, 0]])
s.threads(0, 1.5, [((-26, 9, -20), (30, 19, -26)), ((-20, 20, -28), (28, 5, -22)), ((-22, 4, -14), (26, 9, -24)), ((-24, 13, -30), (24, 13.5, -18)), ((-14, 1, -12), (22, 24, -34)), ((-20, 24, -32), (12, 0.5, -16)), ((-24, 1.5, -20), (30, 2.5, -28)), ((2, 26, -30), (24, 0, -20))], gold, 0.10, 1.2)
s.sparks(0.05, CORE, 60, (6, 40), (.2, .6), .5, ["#FFD23A", "#FFFFFF"], 6)
for n, h, to in (("hook-l", L, (X - 15, 15, Z + 3)), ("hook-r", R, (X - 4, 11, Z + 6))):
    s.point(n, to, kind="prop"); s.move(n, 0, [(0, (0, 4, 0)), (.5, (0, 0, 0), "ease-in-out"), (1.6, (3, 2, 0), "ease-in-out"), (pull_, (6, 0, 0), "expo-out"), (pull_ + .3, (-2, -5, 10))], hover={"move": [0, 0, 0], "turn": [0, 0, 0], "seconds": 1})
    s.add("bolt", 0.1, pull_ + .3, h, "tether", to=n, segments=5, roughness=.006, branches=0, variants=3, restrikeRate=11, width=.11, haloWidth=7, haloOpacity=.6, color="#FFF4D0", haloColor="#FF9A1E", opacity=[[0, 0], [.08, 1], [pull_ + .1, 1], [pull_ + .3, 0]], importance=6)
s.motes(unfurl, pull_ - unfurl, CORE, 60, (40, 22, 16), 1, (.5, 1.1), .5, ["#FFFFFF", "#FFC23C", "#B0B8FF"], 3.4)
burn = [[0, 0], [pull_ - unfurl - .12, 0, "ease-in"], [pull_ - unfurl + .30, .62], [pull_ - unfurl + .66, 1.25, "ease-out"], [pull_ - unfurl + .95, 1.9]]
P = pull_ - unfurl
def late(t0, poses): return [(t0 + q[0], *q[1:]) for q in poses]   # the approved film was drawn with its poses this much later
s.veil(unfurl, P + .95, late(unfurl, [(0, S((X - 8, 9, Z + 4), 46, .8, .5, 1, roll=16), "expo-out"), (.30, S((X - 5, 16, Z), 58, 11, 6, 2, roll=10, sag=3), "ease-in-out"), (.62, S((X - 1, 21, Z - 2), 56, 24, 7, 3, yaw=10, pitch=-24, sag=8), "ease-in-out"), (1.05, S((X, 14, Z), 58, 25, 6, 4, yaw=20, curl=190), "ease-in"),
                          (1.42, S((X, 13, Z), 60, 25, 5, 5, yaw=80, curl=330), "back-out"), (P - .5, S((X, 13, Z), 60, 24, 6, 6, yaw=170, curl=345, waist=.25), "ease-in-out"), (P - .22, S((X, 13, Z), 62, 27, 7, 7, yaw=205, curl=345, waist=-.05), "back-in"), (P, S((X, 13, Z), 48, 25, 5, 8, yaw=300, curl=350, waist=.72), "elastic-out"),
                          (P + .5, S((X, 13, Z), 60, 25, 9, 9, yaw=380, curl=330, waist=.1), "ease-in"), (P + .95, S((X, 13, Z), 24, 12, 5, 10, yaw=560, curl=330))]),
       power=1.6, folds=1.25, fold_glow=2.8, burn=burn, burn_color="#FF7A0A", burn_from=(.5, .5), speed=1.6)
s.veil(unfurl + .14, P + .72, late(unfurl + .14, [(0, S((X - 10, 8, Z + 4), 40, .6, .4, 11, roll=-14), "expo-out"), (.35, S((X - 8, 9, Z + 6), 48, 6, 4, 12, roll=-12), "ease-in-out"), (.9, S((X, 10, Z), 84, 6, 3, 13, yaw=-40, curl=300, rise=8), "ease-in-out"), (1.4, S((X, 12, Z), 150, 5.5, 3, 14, yaw=-150, curl=620, rise=22), "ease-in-out"),
                               (P - .36, S((X, 12.5, Z), 156, 6, 3, 14, yaw=-300, curl=660, rise=26), "back-in"), (P - .14, S((X, 13, Z), 104, 5, 2, 15, yaw=-400, curl=700, rise=20), "elastic-out"), (P + .72, S((X, 13, Z), 80, 4, 4, 16, yaw=-760, curl=720, rise=12))]),
       power=1.5, fold_glow=2.6, folds=.7, burn=[[q[0] - .14 if q[0] else 0, *q[1:]] for q in burn], burn_color="#FF9A1E", burn_from=(.8, .4), speed=1.6, segments=90, across=12)
s.light(unfurl, pull_ - unfurl, CORE, 3, 55, "#5A50FF", [[0, 0], [.4, 4], [1.6, 3], [pull_ - unfurl, 0]])
s.glow(unfurl, pull_ - unfurl + .3, CORE, 60, "#2A20D0", .8, .7, behind=8)
s.shake(unfurl, .35, .3); s.shake(pull_, .9, .5)

# ---- the pull: burning strips whip round it, each turn quicker, and go into one point --------------------------------------------------------
s.flash(pull_, .35, .12, "#FFE0A0"); s.pull(pull_, star_ - pull_, CORE, 34, 150, "#FFB43C", .9)
for i in range(6):
    a0, R0, n = i * 61, (19, 24, 16, 22, 13, 18)[i], f"strip-{i + 1}"
    T = star_ - pull_ + .10 - .04 * i
    keys = []
    for j in range(61):
        q = j / 60
        a = math.radians(a0) + (-1) ** (i // 3) * 6.283 * 2.1 * q ** 1.7
        r_ = R0 * (1 - q ** 2.4) + .2
        keys.append((round(T * q, 4), (math.cos(a) * r_, math.sin(a * .8 + i) * r_ * .42 + (1 - q) * 2, math.sin(a) * r_ * .6), "linear"))
    s.point(n, CORE, kind="prop"); s.point(n + "-e", (0, 3.2 - .3 * i, 1.0), kind="prop", parent=n)
    s.move(n, pull_ + .04 * i, keys, hover={"move": [0, 0, 0], "turn": [0, 0, 0], "seconds": 1})
    s.add("trail", pull_ + .04 * i, T + .1, n, "whip", to=n + "-e", asset=s.paint("torn-ribbon", 512, gold, seed=5 + i % 3, cover=.7, hot=.75), trailSeconds=.42, color=[[0, "#FFFFFF"], [.5, "#FFD08A"], [1, "#FF6A0A"]], opacity=[[0, 1], [.7, .9], [1, 0]], widthScale=[[0, .5], [.25, 1.1], [1, .2]], blend="additive", brightness=2.6, importance=8)
s.sparks(pull_ + .2, CORE, 120, (10, 50), (.4, 1.1), .6, ["#FFD23A", "#FF8A1E", "#FFFFFF"], 12)
s.light(pull_, star_ - pull_ + .3, CORE, 4, 55, "#FF9A1E", [[0, 6], [star_ - pull_, 4], [star_ - pull_ + .3, 0]])
s.point("core", CORE, kind="prop")
s.star(star_ - .06, CORE, 34, black - star_ + .06, gold, spin=26, power=3.6)
s.add("bolt", star_ - .04, black - star_ + .03, R, "last-thread", to="core", segments=4, roughness=.003, branches=0, variants=2, restrikeRate=10, width=.22, haloWidth=7, haloOpacity=.8, color="#FFFFFF", haloColor="#FFB43C", opacity=[[0, 0], [.04, 1], [black - star_, 1], [black - star_ + .03, 0]], importance=8)

# ---- black, one breath, then all of it comes back as fire -----------------------------------------------------------------------------------------
s.dim(black - .02, boom - black + .02, .96, .02, .02, "#FFFFFF")
s.star(boom - .10, CORE, 12, .12, gold, power=3); s.impact_frame(boom, .085, dark=.03)
F = (X, 8, Z)
s.flash(boom + .07, .9, .24, "#FFE4B0")
s.fireball(boom + .04, F, 74, 2.7, fire, floor=0, rise=9, power=1.15, smoulder=False)
s.fireball(boom + .42, (X + 17, 5, Z - 4), 46, 2.3, fire, rise=8, power=.9, rays=False, smoulder=False)
s.fireball(boom + .60, (X - 16, 4, Z - 6), 42, 2.2, fire, rise=8, power=.9, rays=False, smoulder=False)
s.crater_pit(boom + .05, (X, 0, Z), 44, depth=13, layers=4, palette=fire, glow=1.2, colors=["#4A4258", "#4A3436", "#2A1E30", "#381204"])
s.debris_storm(boom + .10, (X, 2, Z), 72, .62, lens=(-10, 7, 26), glow=1.0)
s.upheaval(boom + .06, (X, 0, Z), 96, steps=4, height=7, start=.5, colors=silk.rock, glow=1.0, spare=0)
for i, (y, w) in enumerate(((13, 1.0), (1.2, 1.6))):  # long flat blades of light through the whole picture
    s.add("card", boom + .04, .8 + .3 * i, (X, y, Z + 8), "lens-streak", asset=s.streak_art, faceCamera=True, size=[[0, [20, w * 3], "expo-out"], [.1, [170, w * 1.6]], [.8, [210, w * .3]]], opacity=[[0, 1], [.4, .9], [.8 + .3 * i, 0]], color=[[0, "#FFFFFF"], [.8, "#8C7CFF" if i else "#FFB43C"]], brightness=3.2, importance=6)
s.ring(boom + .06, (X, 0, Z), 120, 1.1, fire, art="dash-ring", power=2.6); s.ring(boom + .16, (X, 0, Z), 160, 1.5, silk, art="photon-ring", power=2.0)
s.veins(boom + .1, 3.2, (X, 0, Z), 104, fire, 2.0, grow=.18); s.scar(boom + .1, 3.5, (X, 0, Z), 90, fire)
s.shake(boom + .05, 2.2, 1.4); s.punch(boom + .05, 1.3, .4, F)
s.mist(boom + .5, 3.2, (X, 9, Z - 10), 50, 9, (80, 16, 16), Palette(("#000000", "#170A52", "#3E20C0", "#8C7CFF", "#E0DCFF"), "#FF8E12"), .8, .55)
s.embers(boom + .3, 3.4, (X, 0, Z), 190, (70, 4, 44), .55, ["#FFB43C", "#FF6A1E"], 9)
s.motes(boom + .8, 2.8, (0, 9, -8), 40, (56, 20, 40), 3, (.7, 1.5), .5, ["#FFB43C", "#FF6A1E", "#B0B8FF"], 3.4)
s.helix(boom + .8, 2.1, (X, 0, Z), 12, 34, 1.15, 3, fire, 1.0, 620, grow=.4)
s.floaters(boom + 1.3, 2.4, (X, 3, Z), 30, 22, 26, (.8, 3.4), glow=1.2)
s.light(boom + .4, 3.3, (X, 4, Z), 3, 60, "#FF6A1E", [[0, 5], [1.4, 3.4], [3.3, .6]])

# ---- camera --------------------------------------------------------------------------------------------------------------------------------------------
s.shot(0, (-16, 3.4, 11), (-1, 8, Z), 52, 4)
s.shot(unfurl + .4, (-17, 3.0, 15), (0, 11.5, Z), 58, -3, "back-out")
s.shot(wrap + .6, (-10, 3.0, 9), (3, 13, Z), 60, 4, "ease-in-out")
s.shot(squeeze + .2, (-1, 3.4, 4), (5, 13, Z), 60, 9, "ease-in-out")
s.shot(pull_ + .14, (-7, 4.2, 9), (4, 12.6, Z), 62, -6, "expo-out")
s.shot(star_ - .05, (-13.5, 5, 9), (1, 10, Z), 50, 4, "ease-in-out")
s.shot(black, (-14, 5, 8), (1, 10, Z), 46, 3)
s.cut(boom - .02, (-14, 3.4, 15), (1, 9, Z), 50, 0)
s.shot(boom + .5, (-17, 6, 33), (2, 12, Z), 66, -3, "expo-out")
s.shot(6.1, (-15, 6, 30), (3, 13, Z), 64, 1, "ease-out")
s.shot(7.7, (-19, 31, 10), (X, 2, Z), 56, -5, "ease-in-out")
s.shot(8.4, (-22, 34, 6), (X, 0, Z), 52, -8, "ease-out")
s.preview["give_back"] = False
s.save()
