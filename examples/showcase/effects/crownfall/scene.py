from flame.kit import Palette, Scene, pose

sky = Palette(("#000000", "#0A34C0", "#12B4FF", "#8CF4FF", "#FFFFFF"), "#FFA81F", ("#FFFFFF", "#FFD23A", "#8CF4FF", "#FF8A2A"), ("#3A4364", "#4A5478", "#2A304A"))
s = Scene("crownfall", "Crownfall", 6.2, palette=sky, world="night-arena", seed=5150, caster=(-9, 0, -4),
          prompt="A golden thread curls to the ground and marks a stone. High above it a giant winged sword appears, whipped round faster and faster inside a storm of blue and gold strokes while the stones below lose their weight. The storm is swallowed, the sword hangs still for one breath, then it falls and splits the court open.")
Z = -30
SPOT, SKY = (4, 0, Z), (4, 21, Z)
mark, form, swallow, hang, drop, strike = s.mark("mark", 0.36), s.mark("form", 0.52), s.mark("swallow", 2.14), s.mark("hang", 2.36), s.mark("drop", 2.58), s.mark("strike", 2.72)
gold = Palette(("#000000", "#A84A00", "#FFA81F", "#FFE48A", "#FFFFFF"), "#12B4FF", rock=sky.rock)
ember = Palette(("#000000", "#7A1E00", "#FF6A12", "#FFB85A", "#FFF2D8"), "#FFD23A", rock=sky.rock)

# ---- the court -------------------------------------------------------------------------------------------------------
s.world("night-arena", key={"strength": 0.75}, rim={"strength": 1.5})
arch, arch2 = s.asset("ruined-arch"), s.asset("ruined-arch", width=14, height=10, cornice=0.2, seed=4)
for i, (x, z, k, t) in enumerate(((-66, -78, 2.2, 28), (-36, -92, 2.4, 14), (-6, -98, 2.0, 2), (28, -96, 2.5, -8), (62, -84, 2.2, -24), (92, -62, 2.3, -44), (-92, -54, 2.3, 48))):
    s.prop(arch2 if i % 3 == 1 else arch, (x, 0, z), k, (0, t, 0), "#33406E")
s.look_of(all="#10142A", head="#C9D4F4", torso="#141A36", hands="#FFB52E", arms="#10142A", legs="#0C1022")
s.preview["character"]["rotation"] = [0, -26, 0]
s.act([(0, pose((-2, 0, 0), .1, right=(96, 0, 20), right_elbow=10)), (0.10, pose((4, -10, 0), .16, right=(88, 0, 4), right_elbow=0), "back-out"), (0.42, pose((-4, 0, 0), .12, right=(110, 0, 24), right_elbow=12)), (0.62, pose((-8, 0, 0), .20, waist=(-6, 0, 0), neck=(18, -14, 0), right=(172, 0, 20), right_elbow=8, left=(14, 0, -30)), "back-out"),
       (swallow, pose((-10, 0, 0), .30, waist=(-8, 0, 0), neck=(20, -14, 0), right=(176, 0, 26), right_elbow=16, left=(24, 0, -40), left_elbow=40)), (hang + .16, pose((-14, 0, 0), .24, waist=(-12, 0, 0), neck=(22, -14, 0), right=(192, 0, 24), right_elbow=30, left=(150, 0, -30), left_elbow=30), "ease-out"),
       (strike - 0.01, pose((26, 0, 0), .62, waist=(22, 0, 0), neck=(-20, -14, 0), right=(30, 0, 14), right_elbow=6, left=(34, 0, -18), left_elbow=10), "expo-out"), (strike + .16, pose((-14, 0, 0), .44, .3, waist=(-10, 0, 0), neck=(4, -14, 0), right=(66, 0, 60), right_elbow=60, left=(70, 0, -56), left_elbow=70), "ease-out"), (3.6, "brace"), (5.0, "stand-tall"), (6.1, "stand-tall")])

# ---- a thread of gold finds the spot ----------------------------------------------------------------------------------------
hand = s.hand("right")
s.point("spark", (-7, 4.6, -7), kind="prop"); s.point("spark-edge", (0, 0.6, 0), kind="prop", parent="spark")
import math
curl = [(0.03 + 0.024 * i, (11 * (q := i / 13) + 5.5 * math.sin(q * 7.4) * (1 - q), -4.6 * q ** 0.7 + 3.4 * math.sin(q * 5.0) * (1 - q), (Z + 7) * q + 4 * math.cos(q * 7.4) * (1 - q) - 4 * (1 - q)), "linear") for i in range(14)]
s.move("spark", 0.0, [(0.0, curl[0][1], "linear"), *curl, (0.6, (11, -4.6, Z + 7))], hover={"move": [0, 0, 0], "turn": [0, 0, 0], "seconds": 1})
s.add("trail", 0.0, 0.8, "spark", "thread", to="spark-edge", trailSeconds=0.40, color=[[0, "#FFFFFF"], [.35, "#FFD84A"], [1, "#FF8A1E"]], opacity=[[0, 1], [.7, .9], [1, 0]], widthScale=[[0, 1.1], [1, .1]], brightness=6, importance=8)
s.glow(0, 0.62, "spark", 7, "#FFC23C", 2.2)
s.star(0.0, hand, 7, 0.35, gold)
s.star(mark, (SPOT[0], 0.6, Z), 16, 0.4, gold)
s.ring(mark, SPOT, 30, 0.6, gold, spin=60)
s.seal(mark + 0.02, strike - mark - 0.02, SPOT, 26, palette=gold, power=1.3, spin=34, layers=2, points=6, runes=20, breakup=True)
s.light(mark, strike - mark, (SPOT[0], 3, Z), 4, 40, "#FFB43C", [[0, 5], [0.5, 2.4], [2.2, 4], [strike - mark, 0]])

# ---- the sword is whipped round, faster and faster ------------------------------------------------------------------------------------
K = 1.95
s.star(form - 0.10, SKY, 54, 0.45, power=3)
s.flash(form, 0.35, 0.14, "#9CE4FF")
sword = s.thing("sword", s.asset("winged-sword"), form, s.seconds - form, SKY, size=K, offset=(0, -6 * K, 0), glow=[[0, 1.4], [swallow - form, 1.0], [hang - form, 3.2], [strike - form, 3.6], [strike - form + 0.5, 1.4], [5.2 - form, 0.9], [5.6 - form, 3.0]], out=0.42,
                keys=[(0, (0, -3, 0), "back-out"), (0.4, (0, 0, 0)), (0.9, (1.2, 1, 0)), (1.3, (-1.2, -.6, 0)), (swallow - form, (0, 0.5, 0), "ease-out"), (hang - form, (0, 6.5, 0), "ease-out"), (drop - form, (0, 8.0, 0), "ease-in"), (strike - form, (0, 6 * K - 21 - 2.4, 0)), (s.seconds - form, (0, 6 * K - 21 - 2.4, 0))],
                turn=[(0, (0, 0, 40), "expo-out"), (0.40, (14, 30, -330), "ease-in-out"), (0.74, (-16, 60, -690), "ease-in-out"), (1.02, (18, 120, -1130), "ease-in-out"), (1.26, (-14, 200, -1620), "ease-in-out"), (1.46, (10, 270, -2150), "ease-in-out"), (swallow - form, (0, 330, -2840), "ease-out"), (hang - form, (0, 360, -2880)), (strike - form, (0, 360, -2880), "ease-out"),
                      (strike - form + .07, (0, 360, -2873)), (strike - form + .17, (3, 360, -2885)), (strike - form + .30, (0, 360, -2878)), (strike - form + .46, (0, 360, -2880)), (s.seconds - form, (0, 360, -2880))])
s.point("tip", (0, -6 * K, 0), parent="sword"); s.point("wing-a", (-4.4 * K, 4.2 * K, 0), parent="sword"); s.point("wing-b", (4.4 * K, 4.2 * K, 0), parent="sword"); s.point("heart", (0, 1.5 * K, 0), parent="sword")
for a, col, sec in (("tip", "#3CD8FF", .16), ("wing-a", "#FFC23C", .12), ("wing-b", "#7CF0FF", .12)):
    s.add("trail", form + 0.1, swallow - form, a, "wake", to="heart", asset=s.paint("torn-ribbon", 512, sky if a != "wing-a" else gold, seed=12, cover=0.8, hot=0.8), trailSeconds=sec, color=[[0, "#FFFFFF"], [1, col]], opacity=[[0, .9], [1, 0]], widthScale=[[0, 1], [1, .75]], blend="additive", brightness=1.6)
s.add("card", form, hang - form + 0.12, (4, 21, Z - 1.5), "dial", asset=s.paint("dial", 1024, gold), faceCamera=True, size=[[0, [8, 8], "expo-out"], [.16, [58, 58]], [.30, [48, 48]], [swallow - form, [54, 54], "ease-in"], [hang - form + .12, [10, 10]]], spin=[[0, -90, "expo-out"], [.4, 0, "ease-in"], [swallow - form, 150, "ease-in"], [hang - form + .12, 330]], opacity=[[0, 0], [.06, 1], [hang - form, 1], [hang - form + .12, 0]], brightness=2.0, importance=8)
s.whirl(form + 0.10, swallow - form + 0.06, SKY, 40, strokes=17, power=0.95)
s.bolts(form + 0.12, swallow - form - 0.1, SKY, 34, 6)
s.glow(form, hang - form, SKY, 62, "#0A5CFF", 0.9, 0.8, behind=6)
s.light(form, strike - form, SKY, 6, 60, "#46C4FF", [[0, 9], [.3, 5], [1.6, 7], [hang - form, 2], [strike - form, 9]])
s.floaters(form + 0.2, strike - form - 0.2, SPOT, 13, 11, 60, (0.3, 2.4))
s.motes(form, swallow - form, (4, 12, Z), 60, (44, 22, 24), 6, colors=["#8CF4FF", "#FFD23A"])
s.sparks(form, SKY, 70, (20, 70), (.3, .8), 0.8)
for i, t in enumerate((0.96, 1.30, 1.60, 1.84, 2.02)):
    s.shake(t, 0.35 + 0.1 * i, 0.3)
    s.sparks(t, SKY, 24, (30, 90), (.2, .5), 0.7, ["#FFFFFF", "#FFD23A"])

# ---- everything is swallowed, one breath of nothing -------------------------------------------------------------------------------------
s.pull(swallow - 0.2, 0.42, (4, 24, Z), 40, 320, "#FFFFFF", 1.0)
s.dim(swallow, strike - swallow, 0.55, 0.12, 0.02)
s.star(hang - 0.02, (4, 14, Z + 1), 44, 0.34, power=3.4)
s.impact_frame(drop + 0.04, 0.10, dark=0.04)

# ---- the hit ------------------------------------------------------------------------------------------------------------------------------
s.beam(drop + 0.05, 0.55, SPOT, 90, 24, power=2.6)
s.flash(strike, 0.8, 0.22, "#C4F0FF")
s.crater_pit(strike, SPOT, 34, depth=8, layers=3, glow=0.8, palette=gold, colors=["#525C80", "#4A4250", "#2A2A40"])
s.crater(strike + 0.05, SPOT, 40, s.seconds - strike - 0.06, 15, 15, palette=gold)
s.upheaval(strike + 0.04, SPOT, 84, steps=4, height=6, start=0.55, glow=1.1, spare=0)
s.blast(strike, (SPOT[0], 6, Z), 38, flash=False, ring=False, lens=(-13, 6, 22), floor=0)
s.feathers(strike + 0.02, (SPOT[0], 1, Z + 9), 66, 1.15, 13, 168, power=1.7)
s.feathers(strike + 0.16, (SPOT[0], 1, Z - 3), 74, 1.35, 8, 130, palette=ember, power=1.4, second=False)
s.rays(strike, (SPOT[0], 3, Z), 60, 14, (90, 230), (.2, .5), "#FFB43C")
for i, (k, T) in enumerate(((74, .9), (110, 1.2))):
    s.ring(strike + 0.04 + 0.08 * i, SPOT, k, T, art="dash-ring", power=2.6, spin=50 - 90 * i)
s.veins(strike + 0.05, 2.2, SPOT, 92, palette=ember, power=2.2, grow=0.14, accent=False)
s.scar(strike + 0.1, 3.3, SPOT, 78, ember)
s.shake(strike, 1.9, 1.1); s.punch(strike, 1.2, 0.36, (SPOT[0], 6, Z))
s.bolts(strike + 0.05, 0.9, (SPOT[0], 7, Z), 40, 5, rate=13)

# ---- what is left ----------------------------------------------------------------------------------------------------------------------------
for i, (w, a0, tl, T) in enumerate(((46, 20, 74, 1.9), (58, 200, 66, 2.3), (38, 110, 82, 1.6))):  # orange strokes hang round the blade and cool
    s.add("card", strike + 0.24 + 0.05 * i, T, (SPOT[0], 13 + 5 * i, Z), "cooling", asset=s.paint("whip", 1024, ember, seed=8 + i, sweep=0.8, thick=0.10, torn=0.95), rotation=[90 - tl, 14 - 14 * i, 0], size=[[0, [w * .5] * 2, "expo-out"], [.2, [w] * 2], [T, [w * 1.25] * 2]], spin=[[0, a0, "expo-out"], [.5, a0 + 170, "ease-out"], [T, a0 + 230]], opacity=[[0, 1], [T * .5, .8], [T, 0]], color=[[0, "#FFFFFF"], [T, "#FF7A2A"]], brightness=[[0, 2.6], [T, .7]], importance=5)
s.dust(strike + 0.1, SPOT, 16, 22, (26, 70), 2.6, opacity=0.55)
s.mist(strike + 0.3, 3.0, (SPOT[0], 3, Z), 30, 8, (60, 4, 24), power=0.5, opacity=0.4)
s.embers(strike + 0.4, 3.0, SPOT, 110, (60, 2, 40), .5, ["#FFB43C", "#FF7A2A"], 7)
s.glow(strike + 0.3, 3.0, (SPOT[0], 12, Z - 2), 40, "#1C8CFF", 0.7, 0.7)
s.star(5.55, (SPOT[0], 16, Z + 2), 40, 0.6, gold)
s.sparks(5.62, (SPOT[0], 12, Z), 130, (4, 26), (.3, .55), .7, ["#FFD23A", "#FFFFFF", "#FFB43C"], -10)

# ---- camera ----------------------------------------------------------------------------------------------------------------------------------------
s.shot(0, (-6.2, 4.6, 5.4), (-4.2, 3.7, -14), 56, 4)
s.shot(0.42, (-6.6, 3.4, 6.4), (0, 3.6, Z), 58, 0, "ease-out")
s.shot(0.66, (-11.0, 2.4, 9.0), (1.0, 15.5, Z), 64, -3, "back-out")
s.shot(1.36, (-8.5, 2.6, 5.0), (2.4, 17, Z), 60, -5)
s.cut(1.40, (17, 9, Z + 27), (4, 22, Z), 62, 14)
s.shot(2.08, (-6, 13, Z + 24), (4, 22, Z), 56, -10)
s.cut(2.12, (-14.0, 2.4, 11.0), (1.5, 16.5, Z), 62, 0)
s.shot(drop, (-13.0, 2.2, 9.0), (2, 19, Z), 56, 2, "ease-out")
s.shot(strike, (-13.4, 2.6, 10.0), (2, 9, Z), 60, 0, "ease-in")
s.shot(strike + .42, (-15.5, 7, 24), (1, 10, Z), 64, -2, "expo-out")
s.shot(3.7, (-13, 8, 20), (2, 9, Z), 60, 0)
s.shot(6.2, (15, 24, -2), (4, 5, Z), 54, 4, "ease-in-out")
s.preview["give_back"] = False
s.save()
