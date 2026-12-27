from flame.kit import Palette, Scene, pose

silk = Palette(("#030118", "#160C78", "#3A34E0", "#8FA8FF", "#FFFFFF"), "#FFB02E", ("#FFFFFF", "#7FE8FF", "#FFC23C"), ("#1E2050", "#2A2E6E", "#12123A"))
gold = Palette(("#000000", "#A83A00", "#FF9A1E", "#FFE08A", "#FFFFFF"), "#6A5CFF", ("#FFFFFF", "#FFD23A", "#FF8A1E"), silk.rock)
s = Scene("living-silk", "Living Silk", 7.3, palette=silk, world="black-mirror", seed=70231, caster=(-10, 0, 4),
          prompt="Two threads of gold shoot out of the dark and hook into nothing. Between them a line of blue ink opens into an enormous painted silk that rolls and folds round someone hanging in the air, gold leaf glittering on it. The threads pull tight, the whole cloth strains until light runs along one seam, and it tears. Pieces peel away toward us, scraps and gold flutter down over a black mirror, and the last threads wind up into a single star.")
C = (6, 13, -24)
X, Y, Z = C
hook, unfurl, wide, strain, tear, second, gather, last = s.mark("hook", .16), s.mark("unfurl", .40), s.mark("wide", 1.7), s.mark("strain", 3.1), s.mark("tear", 3.72), s.mark("second", 4.14), s.mark("gather", 5.05), s.mark("last", 6.12)
S = s.sheet

s.world("black-mirror", sky={"top": "#010105", "horizon": "#060518", "ground": "#010103", "stars": 0.12}, fog={"color": "#0A0824", "density": 0.0008}, key={"strength": 0.25}, rim={"color": "#7C8CFF", "strength": 0.9}, floor={"reflect": 0.85, "color": "#04040A"})
s.look_of(all="#1C1626", head="#2A2030", hands="#FFB52E")
s.preview["character"]["rotation"] = [0, -28, 0]
L, R = s.hand("left"), s.hand("right")
s.act([(0, pose((4, 0, 0), .3, right=(50, 0, 30), left=(50, 0, -30), right_elbow=80, left_elbow=80)), (hook, pose((-8, 0, 0), .24, waist=(-6, 0, 0), neck=(10, 0, 0), right=(120, 0, 34), left=(112, 0, -44), right_elbow=4, left_elbow=4), "back-out"), (unfurl + .3, pose((-12, 0, 0), .2, waist=(-10, 10, 0), neck=(14, 0, 0), right=(150, 0, 26), left=(140, 0, -44), right_elbow=16, left_elbow=16), "ease-out"),
       (wide, pose((-6, 0, 0), .16, waist=(-4, -8, 0), neck=(10, 0, 0), right=(112, 0, 40), left=(126, 0, -36), right_elbow=20, left_elbow=26), "ease-in-out"), (2.5, pose((-8, 0, 0), .2, waist=(-6, 10, 0), neck=(12, 0, 0), right=(134, 0, 30), left=(108, 0, -48), right_elbow=12, left_elbow=20), "ease-in-out"), (strain, pose((-4, 0, 0), .2, waist=(-4, 6, 0), neck=(8, 0, 0), right=(110, 0, 30), left=(104, 0, -36), right_elbow=10, left_elbow=10), "ease-in-out"),
       (tear - .08, pose((20, 0, 0), .55, waist=(16, -10, 0), neck=(-10, 0, 0), right=(74, 0, -6), left=(70, 0, 6), right_elbow=100, left_elbow=100), "ease-in"), (tear + .10, pose((-14, 0, 0), .34, waist=(-14, 0, 0), neck=(4, 0, 0), right=(60, 0, 96), left=(60, 0, -96), right_elbow=8, left_elbow=8), "expo-out"), (second + .4, pose((-8, 0, 0), .2, waist=(-6, 0, 0), neck=(12, 0, 0), right=(40, 0, 74), left=(40, 0, -74), right_elbow=14, left_elbow=14), "ease-in-out"),
       (gather + .3, pose((-6, 0, 0), .16, neck=(12, 0, 0), waist=(-4, 0, 0), right=(140, 0, 14), left=(30, 0, -30), right_elbow=10, left_elbow=30), "ease-in-out"), (last, pose((0, 0, 0), .2, neck=(6, 0, 0), right=(120, 0, 6), right_elbow=30, left=(14, 0, -20), left_elbow=20), "ease-in-out"), (last + .2, pose((4, 0, 0), .3, neck=(16, 0, 0), right=(60, 0, 0), right_elbow=110, left=(10, 0, -16)), "back-out"), (7.2, "stand-tall", "ease-in-out")])

s.light(0, 7.2, (-7, 4, 10), 2.4, 17, "#FF9A2E", [[0, 1.5], [.3, 5], [tear - .1, 5], [tear + .1, 2], [6.0, 2], [last, 7], [7.2, 3]]); s.light(0, 7.2, (-15, 8, 0), 2, 20, "#6A7CFF", [[0, 1], [unfurl, 4], [7.2, 2]])
# ---- the one it wraps ---------------------------------------------------------------------------------------------------------
v = s.victim("wrapped", (X, 5, Z), pose="struggle", color="#5A2C10", floats=.9, turn=(0, 195, 0))
s.move(v, 0, [(0, (0, 0, 0)), (unfurl, (0, .6, 0), "ease-in-out"), (wide - .3, (0, 7.6, 1), "ease-in-out"), (strain, (0, 8.2, 1), "ease-in-out"), (tear, (0, 9.2, 1), "ease-in"), (tear + .5, (0, 11.5, 2), "expo-out"), (last, (0, 10, 2), "ease-in-out"), (7.3, (0, 6, 2), "ease-in-out")],
       turn=[(0, (0, 0, 0)), (wide, (-14, 40, 6), "ease-in-out"), (strain, (-26, 96, -8), "ease-in-out"), (tear, (-34, 130, 10), "ease-in"), (tear + .6, (30, 320, -20), "expo-out"), (7.3, (10, 420, 0), "ease-in-out")])
s.glow(unfurl, tear - unfurl + .3, v, 17, "#FF8E12", 1.5, .9, behind=2)
s.star(wide - .5, v, 11, tear - wide + .5, gold, spin=30, power=1.5)

# ---- two threads hook into the dark; ink runs between them -------------------------------------------------------------------------
A, B = (X - 19, Y + 7, Z + 5), (X + 4, Y - 1, Z + 6)
for n, h, to, w in (("hook-l", L, A, .26), ("hook-r", R, B, .30)):
    s.point(n, to, kind="prop"); s.move(n, 0, [(0, (0, 0, 0)), (wide, (1, 1, 0), "ease-in-out"), (2.5, (-1, -1, 1), "ease-in-out"), (strain, (1, 0, 0), "ease-in-out"), (tear - .06, (-4, -4, 6), "ease-in"), (tear + .2, (4, 6, -6), "expo-out")], hover={"move": [0, 0, 0], "turn": [0, 0, 0], "seconds": 1})
    s.add("bolt", .05, tear + .06 - .05, h, "tether", to=n, segments=5, roughness=.005, branches=0, variants=3, restrikeRate=11, width=w, haloWidth=6, haloOpacity=.7, color="#FFF4D0", haloColor="#FF9A1E", opacity=[[0, 0], [.10, 1], [tear - .02, 1], [tear + .01, 0]], importance=8)
    s.star(hook - .02, n, 16, .5, gold, power=2.6); s.star(hook + .4, n, 7, tear - hook - .4, gold, spin=60, power=1.8); s.sparks(hook, n, 26, (8, 34), (.2, .5), .5, ["#FFD23A", "#FFFFFF"], 20)
s.shake(hook, .5, .3)

rips = [{"id": "lip", "at": [.72, .22], "from": [.52, .4], "release": "tear+0.0", "delay": .5, "drift": [3, 2, 15], "axis": [1, .25, .1], "spin": 96, "peel": 1.5, "fade": [1.3, 2.0]}, {"id": "crest", "at": [.34, .82], "from": [.5, .62], "release": "tear+0.05", "delay": .5, "drift": [-6, 7, -6], "axis": [-1, .1, .2], "spin": 100, "peel": 1.5, "fade": [1.2, 1.9]},
        {"id": "left", "at": [.10, .45], "from": [.3, .45], "release": "second+0.0", "delay": .4, "drift": [-11, 3, 5], "axis": [.2, 1, .2], "spin": -90, "peel": 1.1, "fade": [.9, 1.5]}, {"id": "right", "at": [.93, .56], "from": [.75, .5], "release": "second+0.04", "delay": .4, "drift": [12, 3, 2], "axis": [.1, 1, -.3], "spin": 92, "peel": 1.1, "fade": [.9, 1.5]},
        {"id": "low", "at": [.3, .16], "from": [.45, .35], "release": "second+0.08", "delay": .4, "drift": [-5, -4, 9], "axis": [1, .3, 0], "spin": -84, "peel": 1.0, "fade": [.8, 1.4]}, {"id": "high", "at": [.78, .86], "from": [.62, .65], "release": "second+0.12", "delay": .4, "drift": [6, 8, -5], "axis": [.9, .2, .4], "spin": 90, "peel": 1.0, "fade": [.8, 1.4]},
        {"id": "heart", "at": [.52, .5], "release": "second+0.18", "delay": .35, "drift": [0, 9, 4], "axis": [.2, 1, 0], "spin": 120, "peel": .8, "fade": [.7, 1.2]}]
T = 6.0 - unfurl
def at(t): return round(t - unfurl, 3)
def late(t0, poses): return [(t0 + q[0], *q[1:]) for q in poses]   # the approved film was drawn with its poses this much later
s.veil(unfurl, T, late(unfurl, [(0, S((X - 6, Y, Z + 5), 27, .5, .3, 1, roll=-14), "expo-out"), (.20, S((X - 3, Y + 2, Z + 1), 52, 11, 6, 2, roll=-8, sag=2), "back-out"), (.62, S((X, Y + 5, Z), 60, 24, 7.5, 3, pitch=-26, roll=5, sag=6), "ease-in-out"),
                   (at(wide), S((X + 1, Y + 1, Z), 66, 27, 8, 4, pitch=-12, yaw=10, roll=8, curl=90, sag=2), "ease-in-out"), (at(2.45), S((X + 1, Y, Z), 68, 26, 8.5, 5, pitch=10, yaw=-14, roll=-6, curl=120, sag=-2), "ease-in-out"), (at(strain), S((X, Y + 1, Z), 64, 27, 7.5, 6, pitch=-8, yaw=8, roll=4, curl=90), "ease-in"),
                   (at(tear) - .16, S((X, Y + 1, Z), 74, 21, 2.0, 7, pitch=0, yaw=0, roll=14, curl=20), "back-in"), (at(tear), S((X, Y + 1, Z), 82, 19, 1.0, 7, roll=17), "elastic-out"), (at(tear) + .5, S((X, Y + 3, Z), 70, 30, 9, 8, pitch=-14, roll=-4), "ease-in-out"), (T, S((X, Y + 7, Z), 78, 34, 11, 9, pitch=-20, roll=8))]),
       glass=.62, power=1.35, folds=1.5, fold_glow=2.7, art="silk-wave", speed=1.5, segments=84, across=40, tension=[["unfurl", 0], ["strain", 0], ["tear", 1.4, "expo-out"], ["tear+0.5", .1]], patches=rips, seams={"roughness": .05, "stretch": [1.6, 1.3], "edgeColor": "#FFD79A", "edgeSeconds": .8},
       strain={"from": [.04, .92], "to": [.96, .1], "width": .030, "lift": [0, .8, 1.2]}, accent=s.paint("torn-ribbon", 512, gold, seed=9, cover=.5, hot=.6), accentTiles=[1.6, 1.0], accentColor="#FFD890", accentBrightness=[["unfurl", 1.6], ["wide", .7], ["strain", .8], ["tear", 3.0], ["tear+0.6", 1.0]], flow=[["unfurl", 0, "linear"], [6.0, 5.2]])
s.light(unfurl, tear - unfurl, (X, Y, Z + 8), 3, 58, "#5A68FF", [[0, 0], [.4, 5], [2.4, 4], [tear - unfurl, 7]])
s.glow(unfurl, 6.0 - unfurl, (X, Y, Z), 66, "#2030E0", .8, .7, behind=10)
s.motes(unfurl + .1, tear - unfurl, C, 90, (56, 24, 26), 1.4, (.6, 1.3), .55, ["#FFFFFF", "#FFC23C", "#7FE8FF"], 3.6)
s.threads(wide, tear - wide, [((X - 26, Y + 12, Z - 6), (X + 2, Y - 2, Z + 3)), ((X + 30, Y + 9, Z - 4), (X - 2, Y + 3, Z + 2)), ((X + 24, 1, Z + 8), (X, Y + 5, Z))], gold, .08, 1.0)
s.shake(unfurl, .5, .3)

# ---- strain: the light goes, one seam burns ------------------------------------------------------------------------------------------
s.dim(strain + .16, tear - strain - .16, .55, .22, .02)
s.pull(strain, tear - strain, C, 30, 110, "#8FA8FF", .6)
s.shake(strain + .2, .34, .5)
s.star(tear - .14, C, 26, .2, silk, spin=30, power=3.4)

# ---- it tears ---------------------------------------------------------------------------------------------------------------------------
s.impact_frame(tear, .08, dark=.03)
s.flash(tear + .06, .8, .22, "#C8D4FF")
s.feathers(tear + .05, C, 36, .6, 9, 170, silk, 1.9)
s.rays(tear + .05, C, 46, 16, (90, 260), (.14, .36), "#BFD0FF")
s.star(tear + .05, C, 60, .4, silk, power=3.6)
s.ring(tear + .06, (X, 0, Z), 110, 1.2, silk, art="photon-ring", power=2.4); s.ring(tear + .16, (X, 0, Z), 150, 1.7, gold, art="dash-ring", power=1.6)
s.scraps(tear + .06, C, 80, (.8, 4.6), (22, 74), (1.8, 3.2), 9, silk, 8, floor=0, art="silk-wave")
s.scraps(tear + .08, C, 40, (1.0, 4.0), (40, 90), (1.0, 1.8), 4, silk, 4, direction=(-.45, -.10, 1), spread=26, art="silk-wave")
s.scraps(second, C, 90, (.6, 3.6), (18, 60), (1.8, 3.1), 12, silk, 7, floor=0, art="silk-wave")
s.scraps(tear + .10, C, 50, (.3, 1.3), (24, 80), (1.6, 3.0), 9, gold, 9, floor=0, art=None)
s.sparks(tear + .05, C, 150, (30, 130), (.5, 1.4), .9, ["#FFD23A", "#FFFFFF", "#7FE8FF"], 24)
s.sparks(second, C, 90, (20, 90), (.5, 1.2), .7, ["#FFD23A", "#FFFFFF"], 24)
s.shake(tear + .05, 1.8, .9); s.punch(tear + .05, 1.1, .35, C); s.shake(second, 1.0, .5); s.flash(second, .10, .10, "#8FA8FF")
s.light(tear, 1.4, (X, Y, Z + 6), 5, 60, "#8FA8FF", [[0, 10], [.3, 5], [1.4, 0]])
s.pool(tear + .1, 3.6, (X, 0, Z), 90, silk, 1.1)
s.mist(tear + .3, 3.4, (X, 5, Z - 6), 40, 8, (80, 8, 20), silk, .7, .5)

# ---- what is left winds up into one star -----------------------------------------------------------------------------------------------------
s.helix(gather - .1, last - gather + .06, (X, 1, Z), 14, 22, 1.0, 4, silk, .8, 760, grow=.45)
s.motes(tear + .5, 7.3 - tear - .5, (X, 12, Z + 4), 190, (74, 26, 46), 3, (1.0, 2.0), .8, ["#FFC23C", "#FFE08A", "#7FE8FF"], 3.4)
s.embers(second, 7.3 - second, (X, 0, Z), 170, (74, 3, 44), .55, ["#FFC23C", "#7FE8FF"], 6)
s.pull(gather, last - gather, (X, 14, Z), 40, 150, "#FFC23C", .8)
s.star(gather + .2, (X, 14, Z), 18, last - gather - .2, gold, spin=50, power=2.2); s.star(last, (X, 14, Z), 58, .55, gold, spin=20, power=3.8); s.star(last + .5, (X, 14, Z), 14, .65, gold, spin=60, power=2.0); s.flash(last, .35, .12, "#FFE0A0"); s.feathers(last, (X, 14, Z), 22, .6, 7, 160, gold, 1.8)
s.glow(last, 1.15, (X, 14, Z), 50, "#FF9A1E", .9, .7, behind=6); s.pool(last, 1.15, (X, 0, Z), 70, gold, 1.5); s.light(last, 1.15, (X, 10, Z + 4), 5, 60, "#FFB43C", [[0, 12], [.3, 6], [1.1, 2]]); s.ring(last + .04, (X, 0, Z), 90, 1.0, gold, art="dash-ring", power=1.8)
s.scraps(last, (X, 14, Z), 50, (.4, 1.6), (18, 60), (1.0, 1.1), 3, gold, 12, art=None)
s.ring(last, (X, 14, Z), 40, .6, gold, art="photon-ring", power=2.0); s.sparks(last, (X, 14, Z), 120, (14, 60), (.4, 1.0), .5, ["#FFD23A", "#FFFFFF"], 26); s.shake(last, .7, .4)

# ---- camera ----------------------------------------------------------------------------------------------------------------------------------------
s.shot(0, (-14, 3.2, 14), (-2, 9, Z), 50, -4)
s.shot(unfurl + .3, (-17, 3.0, 17), (1, 12, Z), 56, 3, "back-out")
s.shot(wide, (-12, 3.4, 14), (3, 13, Z), 58, -2, "ease-in-out")
s.shot(2.5, (-5, 3.2, 10), (4, 13, Z), 60, 4, "ease-in-out")
s.shot(strain, (0, 4.2, 9), (5, 13.5, Z), 58, 7, "ease-in-out")
s.shot(tear - .04, (-1, 5, 3), (6, 14, Z), 50, 11, "ease-in")
s.cut(tear + .05, (-10, 3.6, 13), (4, 13, Z), 60, -5)
s.shot(second + .5, (-15, 5, 19), (4, 13, Z), 64, 2, "expo-out")
s.shot(gather + .3, (-14, 5, 16), (4, 12, Z), 60, 0, "ease-in-out")
s.shot(last - .05, (-12, 4.2, 11), (3, 12.5, Z), 50, -4, "ease-in-out")
s.shot(last + .35, (-15, 5, 19), (3, 11, Z), 62, 2, "expo-out")
s.shot(7.3, (-16, 7, 22), (3, 10, Z), 60, 0, "ease-in-out")
s.preview["give_back"] = False
s.save()
