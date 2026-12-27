from flame.kit import Scene, pose

s = Scene("moonlit-breach", "Moonlit breach", 7.2, palette="sea", world="moonlit-sea", seed=1451,
          prompt="Moonlit sea. A caster calls to the water with a green light. Five people hang in the air on green threads. A huge inked sea dragon bursts out of the sea, rears over them, lunges and eats them, its throat glows green as it swallows, then it arches over the sea and dives; the water leaps up, falls back and ripple waves spread out.")
import os
WET = int(os.environ.get("WET", 64))  # fineness of the simulated water; 0 leaves it out for a quick look
Z = -26
call, breach, rear, lunge, bite, dive, tail, under = s.mark("call", 0.10), s.mark("breach", 0.24), s.mark("rear", 0.62), s.mark("lunge", 0.96), s.mark("bite", 1.62), s.mark("dive", 3.30), s.mark("tail", 4.36), s.mark("under", 5.40)

# ---- the dragon ------------------------------------------------------------------------------------------------------
deep = [[70, -120, Z], [66, -88, Z], [62, -56, Z], [57, -26, Z]]
shapes = {"rear": deep + [[53, -2, Z], [52, 13, Z], [49, 25, Z], [42, 31, Z], [33, 30, Z], [25, 24, Z], [14, 14, Z], [2, 4, Z], [-10, -12, Z], [-22, -30, Z], [-34, -54, Z], [-46, -84, Z], [-58, -120, Z]],
          "main": deep + [[51, 0, Z], [44, 11, Z], [33, 17.5, Z], [18, 24, Z], [3, 32, Z], [-12, 34.5, Z], [-25, 25, Z], [-33, 6, Z], [-38, -18, Z], [-44, -50, Z], [-52, -90, Z], [-58, -120, Z]]}
s0, sr, sx = s.along(shapes["rear"], (53, -2, Z)), s.along(shapes["rear"], (38, 31, Z)), s.along(shapes["main"], (51, 0, Z))  # how far along the path: the surface, reared up, the place the body rises from
sb, sa, sd = (s.along(shapes["main"], q) for q in ((33, 17.5, Z), (-6, 34, Z), (-34, 0, Z)))  # the bite, the top of the arch, the dive
END = 200  # studs from the neck to the tips of the tail
swim = [[2.12, sb + 10], [2.55, sa - 14], [2.92, sa + 5], [3.10, sa + 18], [dive, sd - 2], [3.62, sd + 44], [4.0, sd + 80], [tail, sx + END], [4.80, sd + 146], [under, sd + 184], [5.72, sd + 214], [6.0, sd + 250], [6.5, sd + 330]]  # slow over the top, quicker and quicker into the sea, a breath while the tail lifts, then gone
s.creature("serpent", 7.1, side=(0, 0, -1), shapes=shapes, shape_keys=[[0, "rear", "linear"], [.90, "rear", "back-in"], [1.20, "main", "linear"]], seed=1451,
           travel=[[0, s0 - 66, "ease-in"], [.22, s0 - 30, "linear"], [.34, s0 + 4, "linear"], [rear, sr - 3, "ease-out"], [.90, sr - 8, "smooth"], [1.00, sr - 9, "ease-in"], [1.24, sb + 1, "ease-out"], [1.56, sb + 4, "ease-in"], [1.64, sb + 7, "constant"], [1.72, sb + 7, "ease-in-out"]] + [[t, v, "monotone"] for t, v in swim],
           head=[[0, [20, 0, 0]], [.36, [12, 0, 4]], [.56, [-16, -8, 8]], [.74, [-44, -12, 5]], [.94, [-52, -14, 3], "ease-in"], [1.12, [-24, -8, 0], "ease-out"], [1.26, [-9, -7, 0]], [1.56, [-5, -7, 0], "ease-in"], [1.64, [-26, -7, -4], "constant"], [1.72, [-26, -7, -4], "ease-out"], [1.84, [-18, -26, 14], "ease-in-out"], [1.98, [-8, 12, -14], "ease-in-out"], [2.12, [-4, -12, 5], "ease-out"], [2.34, [12, -6, 0], "ease-in-out"], [2.62, [2, -5, 0]], [2.92, [-8, -2, 0]], [3.3, [-16, 0, 0]]],
           jaw=[[0, 2], [.36, 4], [.60, 30, "ease-out"], [.90, 26, "ease-in"], [1.12, 58, "ease-out"], [1.24, 70], [1.31, 62], [1.38, 70], [1.44, 64], [1.55, 74, "ease-in"], [bite, -5, "linear"], [1.68, 1], [1.76, -3], [2.9, -3]],
           roll=[[0, 0], [1.6, 0], [2.2, 6], [3.0, 0]], mouth=[[0, "#18D8E8"], [1.3, "#22E8D8"], [1.62, "#3CFF7A"]],
           mouthGlow=[[0, 0.4], [.55, 1.4], [1.2, 2.4], [1.60, 3.2], [1.68, 0.0]], markColor=[[0, "#2BF0E0"], [1.6, "#2BF0E0"], [1.68, "#46FF6E"], [3.4, "#46FF6E"], [4.2, "#2BF0E0"]], markGlow=[[0, 1.8], [1.6, 2.2], [1.68, 5.5], [2.2, 2.8]],
           pulse=[[1.62, -10], [1.95, 0], [2.35, 14], [2.9, 44], [3.5, 88], [4.4, 150]], pulseWidth=9, pulseSwell=0.32, pulseColor="#7CFF9A", pulseStrength=[[1.60, 0], [1.72, 3.2], [2.6, 3.0], [3.7, 1.8], [4.5, 0]])
for i, d in enumerate((-6, 16, 40, 66, 96, 130, 160)):
    a, b = ((.42, 2.4), (.62, 2.9), (1.2, 3.5), (1.9, 4.0), (2.6, 4.5), (3.2, 4.9), (3.7, 5.2))[i]
    s.shed(a, b - a, ("serpent", (0, -5, d)), 130, 0.9)
s.shed(tail - 0.1, 1.0, ("serpent", (0, 0, 180)), 200, 1.0, (3, 22, 8))
s.light(.8, 1.1, ("serpent", (0, -3, -12)), 7, 50, "#46F0C0", [[0, 0], [.3, 6], [.75, 9], [.84, 14], [1.1, 0]])
s.light(1.7, 2.0, ("serpent", (0, -9, 24)), 5, 40, "#5CFF8A", [[0, 0], [.4, 6], [1.4, 5], [2.0, 0]])  # what it swallowed lights the sea under it

# ---- the people: they float, bob and struggle on green threads until the jaws close round them --------------------------------
s.look_of(all="#12193A", head="#DCEBFF", hands="#5CFFA8", torso="#1A2450", arms="#141C40", legs="#0E1430")
gullet = s.spot(("serpent", (0, -4.5, -9)), bite - 0.05)  # it breathes them in: they are gone down its throat before the teeth meet
for i in range(5):
    p = (8.2 + 3.5 * i, 12.6 + 0.6 * i + (0.6 if i % 2 else -0.5), Z + 0.8 * (i % 2))
    v = s.victim(f"person-{i + 1}", p, bite - 0.02, pose=("limp", "struggle")[i % 2], color="#1B3C48", head="#BFEDE0", floats=1.2, scale=0.80, turn=(0, 160 + 23 * i, 8 - 5 * i))
    s.move(v, 0, [(0, (0, 0, 0)), (rear, (0.2, 0.5, 0)), (lunge + 0.16, (-0.3, 0.7, 0), "ease-in"), (bite - 0.24, tuple(0.22 * (b - a) for a, b in zip(p, gullet)), "ease-in"), (bite - 0.02, tuple(0.86 * (b - a) for a, b in zip(p, gullet)))], turn=[[0, [0, 0, 0]], [lunge, [6, 14, -8 + 5 * i]], [bite - 0.24, [30, 60, 40 - 16 * i], "ease-in"], [bite, [70, 150, 110 - 26 * i]]])
    s.add("highlight", 0, bite - 0.02, v, "outline", color="#02060A", opacity=[[0, 0], [1.05, 0], [1.25, 0.8]], outline="#9CFFD0", outlineOpacity=1.0)
    s.glow(0, bite - 0.02, v, 8, "#1FE08C", 0.8, 0.6, [[0, [10, 10]], [bite - 0.02, [9, 9]]], behind=2)
    s.add("bolt", 0.02, bite - 0.05, v, "thread", to=(-(p[0] - 1.6 - i * 0.7), -p[1] - 1.5, 20 - i), width=0.07, color="#5CFFB8", haloColor="#1FD886", haloWidth=5, haloOpacity=0.4, jitter=0.006, restrikeRate=1, opacity=[[0, 0], [0.1, 0.8], [bite - 0.1, 0.7], [bite - 0.05, 0]], importance=4)
throat = ("serpent", (0, -8, -14))
s.glow(1.02, bite - 1.02, throat, 60, "#2CF5D0", 1.5, 0.9, [[0, [16, 12]], [.2, [58, 40]], [.6, [66, 46]]], behind=5)  # breath glowing behind them, so they read as black shapes
s.star(bite - 0.01, ("serpent", (0, -3.4, -19)), 46, 0.26, "emerald")  # light bursts out between the teeth
s.glow(bite - 0.01, 0.42, ("serpent", (0, -3.4, -17)), 60, "#8CFFB0", 2.6, 1.0, [[0, [30, 16]], [.05, [74, 34]], [.42, [92, 22]]])
s.sparks(bite, ("serpent", (0, -3.4, -18)), 90, (30, 95), (0.3, 0.8), 0.7, "emerald", 14)
s.pull(1.22, bite - 1.26, gullet, 26, 90, "#8CFFD0", 0.5, 2.0)  # the breath it draws in
s.flash(bite, 0.55, 0.16, "#D8FFE8")
s.star(bite - 0.01, ("serpent", (0, -3.0, -24)), 74, 0.20, "emerald")
s.rays(bite, ("serpent", (0, -3.4, -18)), 34, 12, (70, 170), (0.12, 0.28), "#B8FFD0", 3)

# ---- the call: a green light in the hand throws a thread that curls into the sea -----------------------------------------------
hand = s.hand("right")
s.act([(0, pose((-3, -8, 0), .10, waist=(-4, -8, 0), neck=(6, -14, 0), left=(8, 0, -34), left_elbow=28, right=(100, 0, 52), right_elbow=6)), (0.5, pose((-6, -14, 0), .14, waist=(-6, -12, 0), neck=(10, -16, 0), left=(12, 0, -40), left_elbow=34, right=(124, 0, 44), right_elbow=10), "back-out"),
       (lunge, "lean-back", "ease-in-out"), (bite, pose((8, -14, 0), .3, waist=(8, -10, 0), neck=(-4, -10, 0), left=(20, 0, -30), left_elbow=60, right=(96, 0, 10), right_elbow=80), "ease-in"), (bite + .14, pose((-10, -6, 0), .12, waist=(-10, -4, 0), neck=(14, -8, 0), left=(20, 0, -46), left_elbow=30, right=(60, 0, 52), right_elbow=24), "back-out"),
       (3.0, "stand-tall"), (4.8, "stand-tall"), (6.9, "ready")])
s.star(0.0, hand, 6, 0.8, "emerald")
s.glow(0, 1.9, hand, 4.6, "#3CFF8A", 1.8)
s.light(0, 1.9, hand, 2.6, 14, "#46FF86", [[0, 2.6], [1.5, 2], [1.9, 0]])
s.point("spark", (2.2, 4.6, -1), kind="prop")
s.point("spark-edge", (0, 0.5, 0), kind="prop", parent="spark")
arc = [(0.02 + 0.026 * i, (26 * (q := i / 11) * 1.0, 13 * q * (1 - q) * 1.6 - 4.2 * q + 1.2 * __import__("math").sin(q * 12) * (1 - q), (Z + 4) * q)) for i in range(12)]
s.add("trail", call - 0.08, 0.95, "spark", "call-thread", to="spark-edge", trailSeconds=0.5, color=[[0, "#FFFFFF"], [.4, "#7CFFAE"], [1, "#25D27C"]], opacity=[[0, 1], [.75, .9], [1, 0]], widthScale=[[0, 1.1], [1, .4]], brightness=3, importance=7)
s.move("spark", call - 0.08, [(a - 0.02, b, "linear") for a, b in arc] + [(0.9, (26, -4.2, Z + 4))], hover={"move": [0, 0, 0], "turn": [0, 0, 0], "seconds": 1})

# ---- the water ---------------------------------------------------------------------------------------------------------------
night = dict(deepColor="#031230", midColor="#0A4C8C", lightColor="#4CC6EE")  # darker than the light in its mouth
s.heave(0.02, (47, 0, Z), 7, 14, 1.2)
s.ripple(0.16, (27, 0, Z + 4), 26, 1.8, 1.0, 2)
if WET:
    s.water_body(0.0, "serpent", (46, 0, Z), 2.1, 0.0, resolution=WET, thickness=0.35, gravity=190, droplets=24, look=night)
    s.water_body(3.0, "serpent", (-34, 0, Z), 2.6, 3.0, resolution=WET, thickness=0.35, gravity=170, droplets=30, look=night)
# every splash is over quickly and stays below the head: the water shows how heavy it is, it never hides it
s.splash(breach, (52, 0, Z), 42, 11, 0.75, lean=0.4, drops=60)
s.splash(rear - 0.06, (53, 0, Z + 3), 36, 6, 0.75, sheets=1, drops=30)
s.splash(lunge + 0.14, (50, 0, Z + 3), 38, 6, 0.8, lean=0.5, drops=40)
s.splash(1.30, (11, -0.4, Z + 2), 18, 2.8, 0.6, sheets=1, drops=20)  # the lower jaw ploughs through the swell
s.splash(bite + 0.04, (49, 0, Z + 3), 32, 5, 0.8, sheets=1, drops=30)
s.splash(bite + 0.03, (12, -0.6, Z + 1), 40, 4.5, 0.7, sheets=1, drops=90)  # the snap knocks a low ring of spray off the sea
s.ripple(bite + 0.03, (12, 0, Z + 1), 60, 1.8, 0.9, 2)
for i, t in enumerate((2.2, 2.7, 3.2, 3.7)):  # the sea keeps churning where the body rises out of it
    s.splash(t, (52 - i, 0, Z + 2), 28, 4 + (i % 2) * 1.5, 0.8, sheets=1, drops=24)
s.splash(dive - 0.04, (-34, 0, Z), 50, 21, 1.0, lean=-0.5, drops=170)
s.splash(dive + 0.30, (-35, 0, Z + 4), 42, 10, 0.8, sheets=1, drops=60)
for i, t in enumerate((4.0, 4.45, 4.9)):
    s.splash(t, (-36, 0, Z + 3), 30, 5.5, 0.75, sheets=1, drops=24)
s.splash(tail - 0.20, (47, 0, Z), 28, 9, 0.8, drops=70)
s.splash(5.62, (-38, 0, Z), 24, 27, 1.15, lean=-0.35, drops=150)  # the last flick of the tail throws one tall, torn column
s.splash(5.72, (-33, 0, Z + 3), 38, 9, 0.9, sheets=1, drops=60)
for t, x, w, h in ((breach, 50, 70, 1.0), (lunge + .2, 40, 80, 0.9), (dive, -34, 110, 1.5), (dive + 1.1, -34, 130, 1.7), (5.66, -36, 120, 1.4), (6.25, -36, 115, 1.4)):
    s.ripple(t, (x, 0, Z), w, 2.8, h, 3)
s.ripple(3.6, (0, 0, 0), 14, 2.4, 0.3, 3); s.ripple(5.8, (0, 0, 0), 18, 1.4, 0.3, 3)
for t, p, d in ((breach, 0.9, .7), (rear, 0.5, .4), (bite + .08, 1.6, .6), (dive, 1.2, .9), (dive + 1.1, .5, .6), (5.62, 0.8, .6)):
    s.shake(t, p, d)
s.punch(bite, 0.55, 0.14)
s.motes(0, 6.8, (6, 9, -14), 26, (90, 18, 40), 0.6, (1.4, 2.6), 0.22)

# ---- camera: low beside the caster, whips up with the breach, dollies back as the body sails over, ends looking down at the rings -----
s.shot(0, (9.5, 5.4, 26), (13.5, 8.6, -20), 47)
s.shot(breach + 0.05, (9.2, 5.0, 25.4), (17, 8.4, -20), 46)
s.shot(rear + 0.06, (8.0, 4.0, 29), (22, 16.0, -24), 54, -4, "expo-out")
s.shot(lunge - 0.04, (7.6, 3.8, 28), (22, 16.0, -24), 52, -5)
s.shot(lunge + 0.26, (8.0, 4.6, 21), (17, 13.6, -24), 53, -3, "expo-out")
s.shot(bite - 0.06, (8.4, 5.0, 17), (16.5, 13.6, -24), 51, 2, "ease-in")
s.shot(bite + 0.12, (7.6, 5.0, 21), (16, 14.4, -24), 53, 5, "ease-out")
s.shot(bite + 0.70, (6.4, 5.8, 30), (14, 16.5, -24), 51, 2, "ease-in-out")
s.shot(2.75, (3, 6.4, 52), (6, 18, -26), 48, 0)
s.shot(dive + 0.05, (0, 7.4, 62), (0, 15, -26), 48, -1.5)
s.shot(tail, (3, 7.4, 60), (3, 14, -26), 47, 0)
s.shot(5.10, (4, 9, 57), (0, 11, -26), 47, 1)
s.shot(under + 0.42, (5, 18, 50), (-4, 4.5, -14), 47, 0)
s.shot(6.75, (3, 9.5, 52), (1, 12.5, -26), 46, 0, "ease-in-out")
s.shot(7.2, (3, 9.2, 51.4), (1, 12.5, -26), 46, 0)
s.save()
