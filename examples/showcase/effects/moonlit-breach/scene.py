from flame.kit import Scene, POSES, pose

s = Scene("moonlit-breach", "Moonlit breach", 6.8, palette="sea", world="moonlit-sea", seed=1451,
          prompt="Moonlit sea. A caster calls to the water with a green light. Five people hang in the air on green threads. A huge inked sea dragon bursts out of the sea, rears over them, lunges and eats them, its throat glows green as it swallows, then it arches over the sea and dives; the water leaps up, falls back and ripple waves spread out.")
import os
WET = int(os.environ.get("WET", 64))  # fineness of the simulated water; 0 leaves it out for a quick look
Z = -26
call, breach, rear, lunge, bite, dive, tail, under = s.mark("call", 0.10), s.mark("breach", 0.24), s.mark("rear", 0.66), s.mark("lunge", 1.06), s.mark("bite", 1.62), s.mark("dive", 3.22), s.mark("tail", 4.45), s.mark("under", 5.42)

# ---- the dragon ------------------------------------------------------------------------------------------------------
deep = [[70, -120, Z], [66, -88, Z], [62, -56, Z], [57, -26, Z]]
shapes = {"rear": deep + [[53, -2, Z], [52, 13, Z], [49, 25, Z], [42, 31, Z], [33, 30, Z], [25, 24, Z], [14, 14, Z], [2, 4, Z], [-10, -12, Z], [-22, -30, Z], [-34, -54, Z], [-46, -84, Z], [-58, -120, Z]],
          "main": deep + [[50, 0, Z], [43, 10, Z], [32, 13.4, Z], [18, 16, Z], [3, 24.5, Z], [-12, 27.5, Z], [-25, 19, Z], [-33, 3, Z], [-39, -18, Z], [-46, -50, Z], [-54, -90, Z], [-60, -120, Z]]}
s0, sr = s.along(shapes["rear"], (53, -2, Z)), s.along(shapes["rear"], (38, 31, Z))  # how far along the path: the surface, and reared up
sb, sa, sd = (s.along(shapes["main"], q) for q in ((32, 13.4, Z), (3, 24.5, Z), (-33, 3, Z)))  # the bite, the top of the arch, the dive
s.creature("serpent", 6.75, shapes=shapes, shape_keys=[[0, "rear", "linear"], [1.02, "rear", "back-in"], [1.36, "main", "linear"]], seed=1451,
           travel=[[0, s0 - 66, "ease-in"], [.22, s0 - 30, "linear"], [.36, s0 + 4, "linear"], [.66, sr - 4, "ease-out"], [1.02, sr - 9, "smooth"], [1.14, sr - 8, "ease-in"], [1.40, sb - 1.5, "ease-out"], [1.58, sb + .5, "ease-in"], [1.70, sb + 7, "ease-out"], [2.05, sb + 10, "smooth"], [2.75, sa + 4, "linear"], [3.30, sd - 4, "linear"], [3.62, sd + 32, "linear"], [4.30, sd + 98, "linear"], [4.95, sd + 158, "linear"], [5.40, sd + 206, "linear"], [6.0, sd + 262, "linear"], [6.75, sd + 318]],
           head=[[0, [20, 0, 0]], [.40, [12, 0, 4]], [.60, [-16, -8, 8]], [.80, [-44, -12, 5]], [1.04, [-52, -14, 3], "ease-in"], [1.24, [-14, -8, 0], "ease-out"], [1.42, [12, -7, 0]], [1.56, [17, -7, 0], "ease-in"], [1.64, [-14, -7, -3], "ease-out"], [1.77, [-12, -26, 15], "ease-in-out"], [1.92, [4, 14, -15], "ease-in-out"], [2.06, [-14, -20, 12], "ease-in-out"], [2.20, [2, 6, -7], "ease-out"], [2.42, [-36, -8, 3], "ease-in"], [2.62, [12, -6, 0], "ease-out"], [2.80, [-2, -4, 0]], [3.0, [-10, -2, 0]], [3.4, [-6, 0, 0]]],
           jaw=[[0, 2], [.40, 4], [.66, 34, "ease-out"], [1.0, 30, "ease-in"], [1.24, 66, "ease-out"], [1.44, 71], [1.56, 74, "ease-in"], [1.62, -5, "linear"], [1.68, 3], [1.74, 0], [1.86, 26, "ease-in"], [1.94, -4], [2.06, 2], [2.20, 18, "ease-in"], [2.28, -4], [2.40, 12, "ease-in"], [2.52, -4], [2.9, -2]],
           roll=[[0, 0], [1.6, 0], [2.2, 6], [3.0, 0]], mouth=[[0, "#18D8E8"], [1.3, "#22E8D8"], [1.62, "#3CFF7A"]],
           mouthGlow=[[0, 0.4], [.6, 1.3], [1.5, 2.2], [1.7, 0.6]], markColor=[[0, "#2BF0E0"], [1.6, "#2BF0E0"], [1.72, "#46FF6E"], [3.4, "#46FF6E"], [4.2, "#2BF0E0"]], markGlow=[[0, 1.8], [1.6, 2.2], [1.7, 4.5], [2.2, 2.6]],
           pulse=[[1.62, -4], [1.95, 5], [2.6, 30], [3.4, 88], [4.6, 150]], pulseWidth=13, pulseColor="#46FF6E", pulseStrength=[[1.60, 0], [1.74, 1.7], [3.9, 1.3], [4.7, 0]])
for i, d in enumerate((-6, 16, 40, 66, 96, 130)):
    a, b = ((.42, 2.4), (.62, 2.9), (1.2, 3.4), (1.9, 3.9), (2.6, 4.4), (3.2, 4.9))[i]
    s.shed(a, b - a, ("serpent", (0, -5, d)), 100, 1.3)
s.shed(tail - 0.1, 1.0, ("serpent", (0, 0, 180)), 160, 1.3, (3, 22, 8))
for t, k in ((1.94, .5), (2.28, .35), (2.52, .4)):  # it chews: every snap shakes the air and throws water off
    s.shake(t, k, 0.35); s.shed(t - .02, .16, ("serpent", (0, -2, -6)), 400, 1.5)
s.light(1.0, 1.5, ("serpent", (0, -3, -12)), 5, 40, "#46F0C0", [[0, 0], [.3, 5], [.62, 7], [.7, 3], [1.5, 0]])

# ---- the people: they float, bob and struggle on green threads until the jaws close round them --------------------------------
s.look_of(all="#12193A", head="#DCEBFF", hands="#5CFFA8", torso="#1A2450", arms="#141C40", legs="#0E1430")
for i in range(5):
    p = (2.6 + 4.1 * i, 11.0 + 0.7 * i + (1.5 if i % 2 else -0.7), Z + 0.8 * (i % 2))
    v = s.victim(f"person-{i + 1}", p, bite - 0.005, pose=("limp", "struggle")[i % 2], color="#24505E", head="#BFEDE0", floats=1.3, scale=0.95, turn=(0, 160 + 23 * i, 8 - 5 * i))
    s.move(v, 0, [(0, (0, 0, 0)), (rear, (0.2, 0.5, 0)), (lunge + 0.16, (-0.5, 0.9, 0), "ease-in"), (bite, (1.2, 0.2, 0))], turn=[[0, [0, 0, 0]], [lunge, [6, 14, -8 + 5 * i]], [bite, [26, 46, 30 - 16 * i], "ease-in"]])
    s.add("highlight", 0, bite - 0.005, v, "outline", color="#02060A", opacity=0, outline="#9CFFD0", outlineOpacity=1.0)
    s.glow(0, bite, v, 9, "#1FE08C", 0.8, 0.6, [[0, [11, 11]], [bite, [10, 10]]], behind=2)
    s.add("bolt", 0.02, bite - 0.05, v, "thread", to=(-(p[0] - 1.6 - i * 0.7), -p[1] - 1.5, 20 - i), width=0.07, color="#5CFFB8", haloColor="#1FD886", haloWidth=5, haloOpacity=0.4, jitter=0.006, restrikeRate=1, opacity=[[0, 0], [0.1, 0.8], [bite - 0.1, 0.7], [bite - 0.05, 0]], importance=4)

# ---- the call: a green light in the hand throws a thread that curls into the sea -----------------------------------------------
hand = s.hand("right")
s.act([(0, pose((-3, -8, 0), .10, waist=(-4, -8, 0), neck=(6, -14, 0), left=(8, 0, -34), left_elbow=28, right=(100, 0, 52), right_elbow=6)), (0.5, pose((-6, -14, 0), .14, waist=(-6, -12, 0), neck=(10, -16, 0), left=(12, 0, -40), left_elbow=34, right=(124, 0, 44), right_elbow=10), "back-out"),
       (lunge, "lean-back", "ease-in-out"), (bite, pose((8, -14, 0), .3, waist=(8, -10, 0), neck=(-4, -10, 0), left=(20, 0, -30), left_elbow=60, right=(96, 0, 10), right_elbow=80), "ease-in"), (bite + .14, pose((-10, -6, 0), .12, waist=(-10, -4, 0), neck=(14, -8, 0), left=(20, 0, -46), left_elbow=30, right=(60, 0, 52), right_elbow=24), "back-out"),
       (3.0, "stand-tall"), (4.8, "stand-tall"), (6.7, "ready")])
s.star(0.0, hand, 6, 0.8, "emerald")
s.glow(0, 1.9, hand, 4.6, "#3CFF8A", 1.8)
s.light(0, 1.9, hand, 2.6, 14, "#46FF86", [[0, 2.6], [1.5, 2], [1.9, 0]])
s.point("spark", (2.2, 4.6, -1), kind="prop")
s.point("spark-edge", (0, 0.5, 0), kind="prop", parent="spark")
arc = [(0.02 + 0.026 * i, (26 * (q := i / 11) * 1.0, 13 * q * (1 - q) * 1.6 - 4.2 * q + 1.2 * __import__("math").sin(q * 12) * (1 - q), (Z + 4) * q)) for i in range(12)]
s.add("trail", call - 0.08, 0.95, "spark", "call-thread", to="spark-edge", trailSeconds=0.5, color=[[0, "#FFFFFF"], [.4, "#7CFFAE"], [1, "#25D27C"]], opacity=[[0, 1], [.75, .9], [1, 0]], widthScale=[[0, 1.1], [1, .4]], brightness=3, importance=7)
s.move("spark", call - 0.08, [(a - 0.02, b, "linear") for a, b in arc] + [(0.9, (26, -4.2, Z + 4))], hover={"move": [0, 0, 0], "turn": [0, 0, 0], "seconds": 1})

# ---- the water ---------------------------------------------------------------------------------------------------------------
s.heave(0.02, (47, 0, Z), 7, 14, 1.2)
s.ripple(0.16, (27, 0, Z + 4), 26, 1.8, 1.0, 2)
if WET:
    s.water_body(0.0, "serpent", (45, 0, Z), 2.1, 0.0, resolution=WET, thickness=0.35)
    s.water_body(2.92, "serpent", (-33, 0, Z), 2.5, 2.92, resolution=WET, thickness=0.35)
s.splash(breach, (50, 0, Z), 46, 17, 1.3, lean=0.4)
s.splash(rear - 0.02, (52, 0, Z + 3), 40, 11, 1.2, sheets=1, drops=50)
s.splash(lunge + 0.16, (40, 0, Z + 4), 44, 12, 1.2, lean=0.5)
s.splash(bite + 0.05, (46, 0, Z + 3), 38, 10, 1.1, sheets=1, drops=40)
s.splash(2.4, (48, 0, Z + 2), 30, 7, 1.0, sheets=1, drops=30)
s.splash(dive - 0.05, (-33, 0, Z), 62, 33, 1.55, lean=-0.6, drops=160)
s.splash(dive + 0.42, (-34, 0, Z + 4), 54, 22, 1.3, sheets=1, drops=90)
s.splash(dive + 0.95, (-34, 0, Z + 4), 38, 9, 1.1, sheets=1, drops=40)
s.splash(tail - 0.15, (49, 0, Z), 34, 14, 1.1, drops=60)
s.splash(under - 0.16, (-35, 0, Z), 60, 25, 1.36, drops=170)
for t, x, w, h in ((breach, 50, 70, 1.0), (lunge + .2, 40, 80, 0.9), (dive, -33, 100, 1.3), (dive + .9, -34, 90, 0.9), (under, -35, 130, 1.2)):
    s.ripple(t, (x, 0, Z), w, 2.6, h, 3)
s.ripple(3.6, (0, 0, 0), 14, 2.4, 0.3, 3); s.ripple(under + 0.1, (0, 0, 0), 18, 1.3, 0.3, 3)
for t, p, d in ((breach, 0.9, .7), (rear, 0.6, .5), (bite, 1.5, .55), (dive, 1.2, .9), (under, 0.9, .6)):
    s.shake(t, p, d)
s.punch(bite, 0.8, 0.30)
s.motes(0, 6.4, (6, 9, -14), 26, (90, 18, 40), 0.6, (1.4, 2.6), 0.22)

# ---- camera: low beside the caster, whips up with the breach, dollies back as the body sails over, ends looking down at the rings -----
s.shot(0, (9.5, 5.4, 26), (13.5, 8.6, -20), 47)
s.shot(breach + 0.05, (9.2, 5.0, 25.4), (17, 8.4, -20), 46)
s.shot(rear + 0.10, (8.0, 4.0, 27.5), (21, 15.5, -24), 52, -4, "expo-out")
s.shot(lunge, (7.6, 3.8, 27), (20, 15.5, -24), 50, -5)
s.shot(lunge + 0.24, (9.0, 5.2, 17), (17, 13.5, -24), 52, -3, "expo-out")
s.shot(bite - 0.10, (9.4, 5.8, 12.5), (15.5, 12, -24), 50, 3, "ease-in")
s.shot(bite + 0.14, (8.4, 5.8, 15), (15, 13, -24), 53, 6, "ease-out")
s.shot(bite + 0.62, (7.0, 6.0, 26), (13, 13.8, -24), 50, 2, "ease-in-out")
s.shot(2.6, (3, 6.6, 50), (6, 15.5, -26), 47, 0)
s.shot(dive + 0.05, (0, 7.6, 60), (0, 14, -26), 47, -1.5)
s.shot(tail, (3, 7.6, 58), (3, 13.5, -26), 47, 0)
s.shot(5.05, (4, 9, 54), (0, 11, -26), 47, 1)
s.shot(under + 0.45, (5, 25, 38), (-3, 0, -4), 46, 0)
s.shot(6.8, (4, 28, 33), (-2, 0, -4), 44, 0)
s.save()
