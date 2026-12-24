from flame.kit import Palette, Scene, pose

jade = Palette(("#000000", "#04582C", "#10F07A", "#A4FFCB", "#FFFFFF"), "#FFB01F", ("#FFFFFF", "#FFC933", "#9CFFC0"), ("#1C3A30", "#24483A", "#10241C"))
gold = Palette(("#000000", "#B24A00", "#FFA414", "#FFE27A", "#FFFFFF"), "#16F0C0", ("#FFFFFF", "#FFD23A", "#FF8A1E"), jade.rock)
s = Scene("gilded-verdict", "Gilded Verdict", 7.0, palette=jade, world="black-mirror", seed=4418, caster=(-10, 0, 2),
          prompt="Someone is trapped inside a giant emerald. It bursts out of the ground with a crown of smaller stones and ropes of molten gold wind round it. The caster closes a fist: the whole tower falls into one point, a tiny golden sun with racing rings. It goes dark. A green heart beats three times and explodes into crystals that fly past the camera, spikes of emerald tear out of the ground in a wave, and molten gold rings ripple away.")
Z = -34
FOOT, HEART = (0, 0, Z), (0, 9, Z)
tower, fist, point, dark, burst = s.mark("tower", 0.34), s.mark("fist", 2.30), s.mark("point", 2.64), s.mark("dark", 3.30), s.mark("burst", 3.92)

s.world("black-mirror", sky={"top": "#010308", "horizon": "#06182A", "ground": "#010204", "stars": 0.35}, fog={"color": "#052030", "density": 0.0014}, key={"strength": 0.6}, rim={"color": "#7CFFC8", "strength": 1.5}, floor={"color": "#04080C", "reflect": 0.85})
s.look_of(all="#E8EFF0", head="#FFFFFF", torso="#D4E0DE", legs="#C4D2D0", hands="#FFC23C")
s.preview["character"]["rotation"] = [0, -16, 0]
fr = s.hand("right")
s.act([(0, "both-up"), (0.34, pose((-10, 0, 0), .2, waist=(-8, 0, 0), neck=(14, 0, 0), right=(150, 0, 30), left=(150, 0, -30)), "back-out"), (1.0, pose((-3, 0, 0), .12, neck=(10, 0, 0), right=(84, 0, 44), right_elbow=14, left=(20, 0, -34), left_elbow=20), "ease-in-out"), (2.0, pose((-7, 0, 0), .16, waist=(-6, 10, 0), neck=(12, -8, 0), right=(96, 0, 60), right_elbow=8, left=(24, 0, -40), left_elbow=30), "ease-in-out"),
       (fist + .06, pose((6, 0, 0), .36, waist=(8, -12, 0), neck=(2, 4, 0), right=(92, 0, 0), right_elbow=70, left=(36, 0, -30), left_elbow=70), "expo-out"), (point + .1, pose((-2, 0, 0), .16, neck=(8, 0, 0), right=(100, 0, 10), right_elbow=24, left=(16, 0, -20))), (dark, pose((2, 0, 0), .24, right=(70, 0, 20), right_elbow=60, left=(30, 0, -30), left_elbow=50), "ease-in-out"),
       (burst - .03, pose((8, 0, 0), .48, waist=(10, 0, 0), neck=(-4, 0, 0), right=(60, 0, -10), right_elbow=100, left=(60, 0, 10), left_elbow=100), "ease-in"), (burst + .12, pose((-16, 0, 0), .5, .34, waist=(-12, 0, 0), neck=(6, 0, 0), right=(66, 0, 84), right_elbow=16, left=(66, 0, -84), left_elbow=16), "expo-out"), (burst + 1.0, "brace", "ease-in-out"), (6.2, "stand-tall"), (6.9, "stand-tall")])

# ---- inside the stone: huge faces, light running along every edge ----------------------------------------------------------------------
IN = (0, 60, Z)
v = s.victim("held", (0, 11, Z + 0.4), point - .05, pose="struggle", color="#08140F", floats=0.7, turn=(0, 180, 0), scale=1.05)
s.add("highlight", 0, point - .05, v, "held-rim", color="#04100A", opacity=0.2, outline="#C8FFE0", outlineOpacity=1.0)
s.move(v, 0, [(0, (0, 0, 0)), (fist, (0, 0.6, 0), "back-in"), (point - .05, (0, -2, 0))], turn=[[0, [0, 0, 0]], [1.2, [10, 60, 8]], [fist, [-6, 140, -10], "ease-in"], [point - .05, [40, 420, 60]]])
for i, (x, y, z, h, rx) in enumerate(((-9, 4, -6, 14, (20, 0, -48)), (9, 13, -7, 15, (-14, 50, 60)), (-6, 19, -5, 12, (160, 20, 24)), (7, 1, -4, 12, (10, 10, 36)), (0, 10, -16, 34, (8, 20, 28)), (-13, 12, -14, 24, (30, 0, -20)), (14, 8, -15, 24, (-20, 40, 16)))):
    s.add("shape", 0, tower + 0.02, (x, y, Z + z), "facet-near", asset=s.asset("gem", height=1.0, radius=0.30, sides=6, seed=3 + i % 3), material="Glass", color=("#08B85C", "#089A4E", "#12D474")[i % 3], rotation=list(rx), size=[[0, h], [tower, h * 1.10]], spin=[[0, 0, "linear"], [tower, 9]], brightness=0.04, edgeGlow=2.0, edgeColor="#D4FFE8", edgeWidth=0.12)
s.glow(0, tower + .02, (0, 11, Z - 10), 60, "#10F07A", 1.2)
s.star(0.02, (3, 15, Z + 2), 16, 0.34, jade)
s.sparks(0, (0, 11, Z), 40, (8, 30), (.2, .5), .4, ["#FFFFFF", "#FFC933"])

# ---- the tower tears out of the floor --------------------------------------------------------------------------------------------------
s.flash(tower, 0.55, 0.18, "#B8FFD8")
s.crystal(tower, point - tower, FOOT, 36, 8.2, 34, grow=0.5, out=point - fist, edge=1.2)
s.crystals(tower + .02, FOOT, 48, 22, point - tower - 0.12, 13, 0.55, wave=0.24, lean=40)
s.helix(tower + 0.18, point - tower - 0.16, FOOT, 14, 36, 2.3, 1, gold, 2.6, 210, 0.7)
s.helix(tower + 0.36, point - tower - 0.34, (0, 4, Z), 18.5, 14, 0.95, 2, gold, 2.4, -290, 0.6)
s.ring(tower, FOOT, 74, 0.8, gold, art="dash-ring", power=2.4)
s.add("card", tower + .1, point - tower - .06, (0, .12, Z), "gold-floor", asset=s.paint("photon-ring", 1024, gold), size=[[0, [8, 8], "back-out"], [.3, [50, 50]], [fist - tower, [54, 54], "ease-in"], [point - tower - .06, [2, 2]]], spin=[[0, 0, "linear"], [point - tower - .06, 160]], brightness=2.0, opacity=[[0, 0], [.08, 1], [point - tower - .06, 1]])
s.floaters(tower + .2, point - tower - .3, FOOT, 26, 20, 36, (0.3, 1.5), glow=1.4)
s.debris(tower, FOOT, 50, (.4, 2.6), (30, 80), .85, radius=8, glow=.8, life=(1.4, 1.8)); s.dust(tower, FOOT, 14, 16, (20, 50), 1.3, opacity=.4)
s.shake(tower, 1.0, 0.6)
s.motes(tower, fist - tower, (0, 13, Z), 70, (44, 28, 30), 5, size=.5)
for i, t in enumerate((0.9, 1.35, 1.8)):  # the light inside it beats, and each beat runs out over the floor
    s.ring(t, FOOT, 60 + 10 * i, .8, jade, spin=40, power=1.6); s.shake(t, .22, .25)

# ---- the fist: all of it falls into one point -------------------------------------------------------------------------------------------------
s.star(fist, fr, 6, .4, gold); s.pull(fist, .36, HEART, 46, 340, "#FFD86A", 1.1)
s.flash(point, 0.7, 0.16, "#FFF0B0")
s.nucleus(point - .02, dark - point + .02, (0, 10, Z), 10, gold, 4, spin=1100)
s.rays(point, (0, 10, Z), 44, 10, (50, 130), (.18, .4), "#FFD23A")
s.sparks(point, (0, 10, Z), 110, (16, 66), (.3, .8), .7, ["#FFFFFF", "#FFD23A", "#FF8A1E"])
s.pull(point + .15, dark - point - .15, (0, 10, Z), 28, 120, "#FFE27A", .7)
s.shake(point, .6, .3)

# ---- dark: a green heart beats, faster each time ---------------------------------------------------------------------------------------------------
s.dim(dark - .02, burst - dark, .7, .06, .02)
for i, (t, k) in enumerate(((dark + .04, 5.0), (dark + .26, 7.4), (dark + .43, 10.6))):
    d = (.22, .17, burst - dark - .43)[i]
    s.add("shape", t, d, (0, 10, Z), "green-heart", asset=s.asset("gem", height=1.5, radius=.62, sides=8, seed=5), material="Glass", color="#08C060", size=[[0, k * .5, "back-out"], [.07, k * 1.15], [d, k * .92]], spin=[[0, 40 * i, "linear"], [d, 40 * i + 40]], brightness=1.6, edgeGlow=[[0, 9], [d, 3]], edgeColor="#E0FFEE", edgeWidth=.12)
    s.glow(t, d + .05, (0, 10, Z), k * 5, "#10F07A", 1.9, 1.0, [[0, [k * 2] * 2, "expo-out"], [.06, [k * 6] * 2], [d + .05, [k * 4] * 2]]); s.ring(t, FOOT, k * 7, .5, jade, power=1.5); s.shake(t, .25 + .12 * i, .16)
s.impact_frame(burst - .07, .09, dark=.03)

# ---- the burst -----------------------------------------------------------------------------------------------------------------------------------------
EYE = (-8, 8, 26)
s.flash(burst, 1.0, 0.26, "#D8FFE8")
s.crater_pit(burst, FOOT, 40, depth=11, layers=4, glow=1.2, palette=gold, colors=["#3E5A54", "#4A4636", "#123A28", "#3A1A04"])
s.blast(burst, (0, 9, Z), 60, flash=False, debris=False, floor=0)
s.feathers(burst + .02, (0, 2, Z + 3), 74, 1.1, 13, 172, power=1.9)
s.crystals(burst + .03, FOOT, 124, 40, s.seconds - burst - .08, 19, 0.36, wave=0.42, lean=36, edge=1.1)
for k_, n, a, b, v0, v1 in (("stone", 46, .8, 3.0, 40, 100), ("plate", 40, 1.2, 4.2, 36, 90), ("gravel", 80, .3, .9, 50, 150)):
    s.debris(burst + .02, FOOT, n, (a, b), (v0, v1), .8, 52, (2.7, 3.0), radius=8, glow=.8, kind=k_, spin=(80, 500))
for n, a, b, v0, v1, q in ((20, 4.5, 11, 26, 66, .9), (60, 1.5, 4.5, 30, 105, .8), (80, .4, 1.6, 40, 130, .7)):
    s.debris(burst + .01, (0, 7, Z), n, (a, b), (v0, v1), q, 46, (2.6, 3.0), radius=6, glow=1.2, kind="gem", spin=(30, 260) if a > 4 else (90, 520))
s.add("debris", burst + .02, None, (0, 8, Z), "lens-gems", asset=s.asset("gem", height=1.5, radius=.42, seed=3), variants=[s.asset("gem", height=1.9, radius=.36, sides=7, seed=12)], material="Glass", tint=["#0CC866", "#30F090", "#089A4E"], count=26, sizeRange=[1.0, 5.0], originRadius=6, speed=[46, 120], spreadDegrees=20, direction=[-.13, .10, 1], gravity=20, drag=.1, spin=[40, 300], staggerSeconds=.25, lifetimeSeconds=[1.3, 2.0], fadeFraction=.05, edgeGlow=1.5, edgeColor="#D4FFE8", edgeWidth=.06, importance=7)
s.sparks(burst, (0, 6, Z), 200, (30, 130), (.5, 1.6), .9, ["#FF9A1E", "#FFD23A", "#FFFFFF"], 40)
s.shake(burst, 2.0, 1.2); s.punch(burst, 1.2, .38, HEART)

# ---- after: molten gold ripples run out, green light stays in the ground -------------------------------------------------------------------------------------
for i in range(6):
    s.ring(burst + .05 + .30 * i, FOOT, 150 - 8 * i, 2.0, gold if i % 3 != 2 else Palette(jade.ramp, "#25D8FF"), art=("dash-ring", "photon-ring")[i % 2], power=2.4 - .22 * i, spin=30 * (-1) ** i)
s.veins(burst + .08, 2.8, FOOT, 116, palette=gold, power=1.8, grow=.18)
s.mist(burst + .4, 2.6, (0, 5, Z), 40, 8, (90, 6, 30), power=.7, opacity=.45)
s.embers(burst + .5, 2.5, FOOT, 140, (80, 2, 56), .5, ["#FFC23C", "#3CFFA0"], 7)
s.motes(burst + .8, 2.2, (0, 9, Z + 18), 36, (54, 20, 40), 1.4, (.7, 1.4), .5, ["#9CFFC0", "#FFFFFF", "#FFC933"], 3.4)
s.glow(burst + .3, 2.7, (0, 3, Z), 60, "#FFA414", 1.0, .8)
s.beam(burst + .02, .8, FOOT, 110, 26, power=2.2)

# ---- camera ------------------------------------------------------------------------------------------------------------------------------------------------------
s.shot(0, (-1.5, 9.5, Z + 10), (.4, 11.4, Z), 66, 10)
s.shot(tower - .01, (-.8, 9.8, Z + 7.6), (.2, 11.4, Z), 58, 3, "ease-in")
s.cut(tower, (0, 3.0, 11), (-3, 13, Z), 58, 2)
s.shot(tower + .5, (-1, 2.6, 15), (-3, 17.5, Z), 63, -3, "back-out")
s.shot(fist, (4, 2.2, 10.5), (-4, 17.5, Z), 62, 4, "ease-in-out")
s.shot(point, (2, 3.2, 9), (-3, 12, Z), 50, 0, "ease-in")
s.cut(point + .02, (-15, 5.4, 9), (-2.4, 8.6, Z), 46, 8)
s.shot(dark - .02, (-6, 4.0, 11), (-1.8, 9.0, Z), 42, -6, "ease-in-out")
s.cut(dark, (0, 3.2, 12), (-3, 9.4, Z), 48, 0)
s.shot(burst, (-1, 3.0, 5), (-1.5, 9.6, Z), 42, 0, "ease-in")
s.shot(burst + .45, (-13, 9, 27), (0, 10, Z), 68, -3, "expo-out")
s.shot(5.2, (-10, 9.5, 24), (0, 8, Z), 62, 0)
s.shot(7.0, (20, 26, 6), (0, 2, Z), 56, 4, "ease-in-out")
s.preview["give_back"] = False
s.save()
