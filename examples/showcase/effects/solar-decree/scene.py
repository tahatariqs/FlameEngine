from flame.kit import Palette, Scene, pose

sun = Palette(("#000000", "#B83200", "#FF9C0E", "#FFE470", "#FFFFFF"), "#25D8FF", ("#FFFFFF", "#FFE066", "#5CF0FF"), ("#2C2A44", "#3A3656", "#1C1A30"))
cool = Palette(("#000000", "#0A3CB4", "#25C8FF", "#B4F6FF", "#FFFFFF"), "#FFC23C", rock=sun.rock)
s = Scene("solar-decree", "Solar Decree", 7.0, palette=sun, world="black-mirror", seed=7302, caster=(-7, 0, 6),
          prompt="An enemy hangs in a pillar of golden light. Two enormous seals open above and below them and ropes of burning light wind up between. The caster raises one hand and closes it. Everything is swallowed into a small cool pulse, then the seals flare and the whole sky goes gold; the seals break into their own runes and rain down round a glowing crater.")
Z = -42
FOOT, MID, TOP = (0, 0, Z), (0, 17, Z), (0, 46, Z)
wide, hand_, close, cool_, hit, after = s.mark("wide", 0.82), s.mark("hand", 2.12), s.mark("close", 2.86), s.mark("cool", 2.98), s.mark("hit", 3.46), s.mark("after", 4.6)

s.world("black-mirror", sky={"top": "#02030C", "horizon": "#14286E", "ground": "#020308", "stars": 0.6, "glow": 0.4}, fog={"color": "#0C1A4C", "density": 0.0016}, key={"strength": 0.7}, rim={"strength": 1.4}, floor={"color": "#080B1A", "reflect": 0.75})
s.look_of(all="#DCE4F2", head="#F2F6FF", hands="#FFFFFF", torso="#C4CEE2", legs="#AEB9D2", material="Metal")
s.preview["character"]["rotation"] = [0, -8, 0]
h = s.hand("right")
s.act([(0, "stand-tall"), (0.8, pose((-2, 0, 0), .1, right=(60, 0, 20), left=(10, 0, -16))), (1.5, pose((-6, 0, 0), .14, waist=(-4, 0, 0), neck=(12, 0, 0), right=(140, 0, 16), right_elbow=20, left=(10, 0, -34)), "ease-in-out"), (hand_, pose((-8, 0, 0), .18, waist=(-6, 6, 0), neck=(16, 0, 0), right=(168, 0, 8), right_elbow=6, left=(16, 0, -40), left_elbow=20), "back-out"), (close - .10, pose((-11, 0, 0), .2, waist=(-9, 8, 0), neck=(18, 0, 0), right=(176, 0, 10), right_elbow=4, left=(20, 0, -46), left_elbow=26), "ease-in-out"),
       (close + .10, pose((4, 0, 0), .4, waist=(8, -6, 0), neck=(4, 0, 0), right=(128, 0, 4), right_elbow=92, left=(30, 0, -30), left_elbow=70), "expo-out"), (hit - .02, pose((8, 0, 0), .5, waist=(10, -8, 0), neck=(2, 0, 0), right=(120, 0, 2), right_elbow=100, left=(34, 0, -30), left_elbow=76)), (hit + .14, pose((-12, 0, 0), .5, .3, waist=(-10, 0, 0), neck=(6, 0, 0), right=(60, 0, 70), right_elbow=30, left=(60, 0, -70), left_elbow=30), "expo-out"), (hit + .9, "brace", "ease-in-out"), (5.4, "stand-tall"), (6.9, "stand-tall")])

# ---- the judged one, caught in the light -----------------------------------------------------------------------------------------
v = s.victim("judged", (0, 9, Z), hit + 0.03, pose="struggle", color="#1A0F14", floats=1.0, turn=(0, 180, 0))
s.move(v, 0, [(0, (0, -7, 0), "expo-out"), (0.5, (0, 1, 0)), (0.82, (0, 0, 0)), (2.0, (0, 6, 0)), (close, (0, 7, 0), "expo-out"), (close + .16, (0, 9, 0)), (hit, (0, 9, 0))],
       turn=[(0, (0, 0, 0), "expo-out"), (0.5, (-34, 60, 18)), (1.2, (-50, 200, -14)), (close, (-60, 420, 12)), (hit, (-80, 460, 0))])
s.add("highlight", 0, hit, v, "judged-rim", color="#FFFFFF", opacity=[[0, 0.0], [close, 0.1], [hit, 1]], outline="#FFF2C0", outlineOpacity=1.0)

# ---- the pillar and the seals --------------------------------------------------------------------------------------------------------
s.flash(0.0, 0.7, 0.2, "#FFE9A8")
s.beam(0, close + 0.1, (0, 0, Z - 5), 100, 30, power=1.9)
s.beam(0, wide + 0.1, (0, 0, Z - 6), 100, 46, power=1.2)
s.seal(0, hit + 0.12 , FOOT, 74, power=2.2, spin=26, layers=3, points=9, runes=36, metal=True)
s.seal(wide - 0.05, hit + 0.17 - wide, TOP, 92, power=2.0, spin=-22, layers=3, points=8, runes=40, seed=4, metal=True)
s.seal(wide + 0.10, hit - wide, (0, 7, Z), 44, palette=cool, power=1.4, spin=80, layers=1, points=12, runes=0, seed=9)
s.seal(wide + 0.22, hit - wide - 0.12, (0, 26, Z), 34, power=1.6, spin=-90, layers=1, points=6, runes=18, seed=12)
s.helix(wide - 0.1, close + 0.16 - wide, FOOT, 8, 44, 3.4, power=1.7, turn=330)
s.bolts(0.05, close - 0.1, MID, 40, 5, rate=12)
s.veins(0.0, hit, FOOT, 70, power=1.3, grow=0.3)
s.light(0, close + 0.1, (0, 8, Z), 5, 60, "#FFB02E", [[0, 8], [0.3, 5], [close, 5], [close + .1, 0.5]])
s.light(0, close, (0, 14, Z + 26), 3, 60, "#FF9A1E", [[0, 2], [wide, 3], [close, 3]])
s.sparks(0, FOOT, 120, (14, 60), (.4, 1.1), 0.9, gravity=-6)
s.motes(0, close, (0, 14, Z), 110, (50, 30, 50), 9, size=0.6)
s.floaters(0.1, hit - 0.12, FOOT, 34, 26, 70, (0.4, 3.0), glow=1.2)
s.shake(0, 0.5, 0.5); s.shake(wide, 0.6, 0.4)

# ---- the hand closes ---------------------------------------------------------------------------------------------------------------------
s.star(hand_, h, 7, close - hand_ + 0.05, sun, spin=160, power=2.6)
s.seal(hand_ + 0.05, close - hand_, h, 4.2, upright=True, power=2.0, spin=220, layers=2, points=5, runes=10, breakup=False, out=0.12)
s.pull(hand_, close - hand_, h, 7, 90, "#FFE066", 0.25)
s.sparks(close, h, 60, (8, 30), (.15, .4), 0.25)
s.flash(close, 0.4, 0.12, "#E4F8FF")

# ---- everything goes into one cool pulse; one breath ----------------------------------------------------------------------------------------
s.pull(close, 0.42, MID, 60, 340, "#8CEBFF", 1.3)
s.glow(cool_, hit - cool_, MID, 40, "#3CC8FF", 2.4, 1.0, [[0, [70, 70], "expo-out"], [.12, [44, 44], "ease-in"], [hit - cool_, [7, 7]]])
s.star(cool_, MID, 66, hit - cool_ + 0.04, cool, spin=70, power=3.2)
s.dim(cool_, hit - cool_, 0.62, 0.10, 0.02)
s.impact_frame(hit - 0.09, 0.10, dark=0.03)

# ---- the sky goes gold -------------------------------------------------------------------------------------------------------------------------
s.flash(hit, 1.0, 0.30, "#FFF0B4")
s.crater_pit(hit, FOOT, 50, depth=15, layers=4, glow=1.1, colors=["#5A5672", "#54424A", "#30283E", "#3A1604"])
s.blast(hit, (0, 12, Z), 76, flash=False, lens=(-6, 8, 30), floor=0, power=1.1)
s.feathers(hit + 0.03, (0, 2, Z + 4), 92, 1.2, 13, 170, power=2.0, second=False)
s.feathers(hit + 0.12, (0, 2, Z - 4), 112, 1.4, 8, 140, palette=Palette(("#000000", "#8E2A00", "#FF7A0A", "#FFC44A", "#FFF4D0"), "#25D8FF"), power=1.5, second=False)
for i, (c, k, o) in enumerate((("#FFF2B0", 120, .9), ("#FFB81E", 200, .85), ("#FF7A0A", 280, .6))):
    s.add("card", hit + 0.02 * i, 1.15 + 0.2 * i, (0, 16, Z - 6 - 6 * i), "gold-sky", asset=s.glow_art, faceCamera=True, size=[[0, [k * .3] * 2, "expo-out"], [.16, [k] * 2], [1.1, [k * 1.15] * 2]], opacity=[[0, 0], [.05, o], [.42, o * .8], [1.1, 0]], color=c, brightness=[[0, 2.4], [.5, 1.1], [1.1, .5]], importance=8)
s.shatter_seal(hit + 0.04, TOP, 92, 40, lens=(-6, 8, 30))
s.shatter_seal(hit + 0.10, (0, 2, Z), 70, 26)
s.upheaval(hit + 0.03, FOOT, 110, steps=4, height=8, start=0.5, glow=1.2, spare=0)
for i, (k, T) in enumerate(((100, 1.0), (150, 1.3), (200, 1.7))):
    s.ring(hit + 0.03 + 0.09 * i, FOOT, k, T, art=("dash-ring", "photon-ring", "dash-ring")[i], power=2.6, spin=60 - 60 * i, palette=(sun, cool, sun)[i])
s.rays(hit, MID, 80, 18, (120, 320), (.2, .5), "#FFE066")
s.shake(hit, 2.2, 1.3); s.punch(hit, 1.3, 0.4, MID)

# ---- after -----------------------------------------------------------------------------------------------------------------------------------------
s.veins(hit + 0.08, 2.6, FOOT, 120, power=2.0, grow=0.16)
s.scar(hit + 0.12, 3.3, FOOT, 110)
s.mist(hit + 0.4, 3.0, (0, 5, Z), 44, 9, (100, 6, 30), power=0.6, opacity=0.45)
s.mist(hit + 0.6, 2.8, (0, 6, Z - 20), 54, 7, (130, 8, 10), palette=cool, power=0.5, opacity=0.4)
s.dust(hit + 0.1, FOOT, 26, 26, (30, 90), 2.8, opacity=0.5)
s.embers(hit + 0.5, 3.0, FOOT, 130, (90, 2, 60), .6, ["#FFC23C", "#FF7A1E"], 8)
s.motes(hit + 0.7, 2.7, (-4, 9, -8), 34, (44, 18, 34), 1.0, (0.7, 1.5), 0.5, ["#FFE066", "#FFFFFF", "#5CF0FF"], 3.4)
for i, (x, y, z) in enumerate(((-16, 8, -10), (9, 12, -16), (-2, 5, -22), (17, 7, -8), (-24, 15, -30), (24, 18, -34), (4, 16, -4))):
    s.star(4.5 + 0.21 * i, (x, y, z), 4.2 + (i % 3) * 1.6, 0.6, (sun, cool)[i % 3 == 1], spin=40)

# ---- camera ------------------------------------------------------------------------------------------------------------------------------------------
s.shot(0, (7, 3.2, Z + 15), (0, 6.5, Z), 62, 9)
s.shot(0.80, (2.5, 2.4, Z + 19), (0, 10.5, Z), 58, -3, "ease-out")
s.cut(0.82, (-10.5, 4.0, 25), (-1, 15, Z), 60, -2)
s.shot(2.10, (-5.5, 3.0, 20), (-1, 17, Z), 55, 3)
s.cut(2.12, (-2.6, 3.6, 11.6), (-5.4, 7.4, 0), 54, -9)
s.shot(close - 0.02, (-3.3, 4.0, 10.2), (-5.5, 7.0, 0), 48, -5, "ease-in-out")
s.cut(close + 0.10, (-11, 3.4, 24), (-1, 15, Z), 58, -3)
s.shot(hit, (-9.5, 3.0, 18), (0, 15, Z), 50, 0, "ease-in")
s.shot(hit + .45, (-11.0, 9, 37), (0, 16, Z), 70, -3, "expo-out")
s.shot(4.7, (-11.5, 9, 32), (-2, 10, Z), 64, 0)
s.shot(5.6, (-20, 24, 12), (-1, 3, Z), 60, -5, "ease-in-out")
s.shot(7.0, (-26, 33, 2), (0, 0, Z), 56, -3, "ease-out")
s.preview["give_back"] = False
s.save()
