from flame.kit import Scene, POSES, pose

s = Scene("crimson-eclipse", "Crimson eclipse", 6.4, palette="crimson", world="black-mirror", seed=6613,
          prompt="A swordsman of white light swings a blade wrapped in pink lightning. The cut flies through a small figure and on through an enormous red moon behind it. One thin line, a held breath, then the moon opens along the cut and its inside is molten and white hot at the edges. The figure slides apart on the same line. The halves shatter into glowing shards that fly past the camera.")
s.world("black-mirror", sky={"top": "#030002", "horizon": "#0C0104"}, key={"dir": [-0.2, 0.7, 0.8], "color": "#FFC8D0", "strength": 0.5}, fill={"sky": "#3A0A14", "ground": "#1C0408"}, rim={"dir": [0.3, 0.3, -1], "color": "#FF2A40", "strength": 1.6},
        floor={"color": "#0A0104", "reflect": 0.75, "blur": 0.014, "spill": 1.6})
wide, slash, cut, opened, close, back, shatter = s.mark("wide", 0.24), s.mark("slash", 0.30), s.mark("cut", 1.10), s.mark("open", 1.92), s.mark("close", 3.64), s.mark("back", 4.22), s.mark("shatter", 4.52)
CAM, MOON, R = (0, 5, 17), (17, 39.5, -68), 38
DUMMY = (-4.65, 0, -17)  # it stands on the line between the camera and the cut

# ---- figures of light -------------------------------------------------------------------------------------------------
s.look_of(all="#FFF1F3", glow=0.6)
s.caster_at = (-10.4, 0, -6)
s.preview["character"]["rotation"] = [0, -38, 0]
s.act([(0, "wind-up"), (0.10, "wind-up"), (0.24, pose((18, -40, 0), .42, .5, (14, -34, 0), (-4, 52, 0), (12, 0, -54), 40, (58, 0, -60), 8, (52, -36), (-54, -10), 10), "expo-out"),
       (0.55, pose((14, -46, 0), .38, .5, (10, -38, 0), (0, 60, 0), (10, 0, -50), 44, (46, 0, -66), 14, (48, -34), (-50, -12), 10), "back-out"), (close, pose((10, -40, 0), .32, .45, (8, -32, 0), (0, 56, 0), (10, 0, -44), 40, (40, 0, -58), 18, (42, -30), (-44, -14), 9)),
       (shatter + 0.05, pose((14, -34, 0), .42, .4, (12, -26, 0), (-4, 50, 0), (16, 0, -50), 56, (44, 0, -40), 40, (46, -32), (-50, -20), 10), "ease-in"), (5.4, "ready"), (6.3, "stand-tall")])
tip = s.energy_blade(0, 0.95, length=7.4)
s.motes(0, 1.0, (-8, 6, -6), 90, (34, 14, 22), 1, (0.8, 1.4), 0.5, ["#FF2438", "#FF5A70"])
s.add("orbit", 0, 1.3, (-10.4, 5.5, -6), "sparks-around", asset=s.asset("broken-slab", thickness=0.55, length=0.9, cuts=6), material="Neon", count=64, radiusRange=[3.5, 15], heightJitter=7, sizeRange=[0.12, 0.7], angle=[[0, 0, "linear"], [1.3, 26]], tumble=[30, 160], tint=["#FF1428", "#FF3A50", "#B00418"], opacity=[[0, 1], [1.0, 1], [1.3, 0]])

# ---- the moon, one line, and everything after it -----------------------------------------------------------------------------
line, across, toward = s.cleave(MOON, R, 52, CAM, cut, opened, shatter, gap=0.24, through=(DUMMY[0], 3, DUMMY[2]), start=wide)
figure = s.asset("split-solid", solid="figure", radius=4, normalX=round(across[0], 4), normalY=round(across[1], 4), normalZ=round(across[2] * 0.3, 4), upperCells=1, lowerCells=1)
s.add("fracture", 0, None, (DUMMY[0], 3, DUMMY[2]), "figure", asset=figure, material="Neon", color="#FFE6EA", seamColor="#FFFFFF", holdSeconds=5.0, hingeAxis=[round(float(v), 4) for v in line], open=[[0, 0], [opened - .02, 0, "expo-out"], [opened + .14, .24], [2.7, .7], [close, 1.05], [back, 1.4], [5.0, 1.6, "ease-in"], [5.6, 24]], hinge=[[0, 0], [opened, 0, "back-out"], [2.6, -9], [close, -17], [back, -22]], seamGlow=[[0, 0], [opened - 0.02, 0], [opened, 4], [2.6, 1.4], [close, 1.2]], speed=[7, 14], outward=1, gravity=30, drag=.2, spin=[90, 260], lifetimeSeconds=[.8, .9], fadeFraction=.2, importance=9)

# ---- the stroke: it grows out of the figure and hangs across the whole moon ------------------------------------------------------
foot = [DUMMY[0], 3.0, DUMMY[2]]
head = [m + 41 * float(l) + 16 * float(t) for m, l, t in zip(MOON, line, toward)]
s.arc_cut(slash, foot, head, -0.21, 0.80, eye=CAM, power=3.4)
s.punch(slash, 1.0, 0.3); s.shake(slash - 0.04, 1.2, 0.6); s.flash(slash - 0.02, 0.5, 0.16, "#FF6A88")
s.sparks(slash + 0.02, (DUMMY[0], 3, DUMMY[2]), 90, (12, 60), (.25, .8), .5, None, 20)

# ---- floor: burning ribbons that race outward from every beat, all of it mirrored --------------------------------------------------
for t, size, T, pw in ((0.0, 26, 1.0, 1.6), (slash, 90, 1.5, 2.0), (opened, 120, 1.9, 2.4), (2.9, 90, 1.6, 1.2), (shatter, 150, 1.7, 2.6)):
    s.ring(t, (-5, 0, -10), size, T, art="torn-ring", power=pw, spin=40, cover=0.4, inner=0.62)
    s.ring(t + 0.08, (-5, 0, -10), size * 1.25, T, art="photon-ring", power=pw * 0.7, spin=-20)
s.star(opened, (DUMMY[0], 3.4, DUMMY[2] + 1), 15, .5, palette=("#000000", "#8E0516", "#FF2BA6", "#FFC4DC", "#FFFFFF"))
s.sparks(opened, (DUMMY[0], 3, DUMMY[2]), 110, (8, 44), (.4, 1.2), .5, None, 24)
s.punch(opened, 0.9, 0.35); s.flash(opened, 0.45, 0.2, "#FF6A8A")
s.flash(shatter, 0.6, 0.2, "#FF7A98"); s.punch(shatter, 1.1, 0.4)
s.debris(shatter + 0.35, (-8, 20, -14), 60, (0.15, 1.1), (4, 16), gravity=16, life=(1.2, 1.5), floor=0.0, radius=26, colors=["#FF2438", "#FF6A7A", "#B00418"], spread=180, material="Neon", kind="plate", spin=(60, 400))
s.ring(5.5, (-10, 0, -8), 60, 0.85, art="torn-ring", power=1.8, spin=30, cover=0.4, inner=0.62)
s.motes(1.0, 5.2, (-2, 9, -8), 70, (60, 22, 30), 1.5, (1.0, 2.2), 0.3, ["#FF2438", "#FF8AA0"])
s.embers(shatter + .3, 1.55, (-6, 2, -8), 90, (50, 18, 24), .6, ["#FF2438", "#FF9A8A"], -4)

# ---- camera -----------------------------------------------------------------------------------------------------------------------------
D = DUMMY
s.shot(0, (-9.0, 3.2, 7.2), (-10.6, 4.2, -6), 56, 6)
s.shot(wide - .004, (-9.3, 3.0, 6.4), (-10.4, 4.0, -6), 54, 9)
s.cut(wide, CAM, (2.0, 11.2, -10), 60)
s.shot(cut, (0.2, 4.7, 16), (2.2, 11.6, -10), 59, -1)
s.shot(opened - .02, (0.4, 4.5, 15), (2.4, 12, -10), 57, -1.5)
s.shot(opened + .25, (0.0, 4.8, 17.5), (2.3, 11.8, -10), 62, 0, "expo-out")
s.cut(close, (D[0] - 2.8, 2.2, D[2] + 8.6), (D[0] + .4, 4.1, D[2]), 58, -8)
s.shot(back - .004, (D[0] - 1.4, 2.0, D[2] + 7.8), (D[0] + .7, 4.3, D[2]), 56, -5)
s.cut(back, (-6.4, 3.4, 8.5), (0, 10.5, -14), 62, 3)
s.shot(shatter, (-6.8, 3.2, 7.4), (0, 10.5, -14), 60, 4)
s.shot(5.2, (-8.6, 3.6, 8.6), (-4, 8.0, -12), 62, 0, "expo-out")
s.shot(6.4, (-10.2, 4.2, 6.4), (-10.4, 4.6, -10), 54, 0)
s.preview["give_back"] = False
s.save()
