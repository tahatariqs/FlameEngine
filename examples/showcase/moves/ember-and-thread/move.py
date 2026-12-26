"""A swordsman runs through a forest hung with threads to reach the one who pulls them.

A study of drive: one goal, no step back, long travelling shots between faces that hold still.
Places are (right, up, forward) in studs. The way through the forest runs along forward; the weaver waits at 100."""
import random

from flame_motion import Fight

f = Fight("ember-and-thread", title="Ember and Thread", about="a swordsman fights his way through a forest of threads to the one who weaves them", stage="moon")

RED = "#C8203A"
ember = f.fighter("ember", stance="sword", weapon="katana", skin="#EDC29A", hair=("spikes", "#2B2226"), shirt="#EDE7DB", sleeves="#EDE7DB", arms="#EDE7DB", pants="#33363F", shoes="#1B1C22", clothes=[
    dict(on="Waist", low=-0.8, high=0.7, start=-12, end=12, grow=0.02, color="#8E2F1E"), dict(on="Waist", low=0.6, high=0.8, grow=0.05, color="#E2702A"),
    dict(on="Root", low=-0.02, high=0.2, grow=0.04, color="#7A2A1C"), dict(on="Root", low=-0.9, high=0.0, start=60, end=300, grow=0.05, flare=0.16, color="#EDE7DB"),
    dict(on="Root", low=-1.0, high=-0.88, start=60, end=300, grow=0.22, color="#E2702A"), dict(on="Elbow", low=-0.5, high=-0.32, grow=0.05, color="#E2702A"), dict(on="Knee", low=-0.56, high=0.2, grow=0.03, color="#EDE7DB")])
weaver = f.fighter("weaver", stance="loose", skin="#D8CEDF", hair=("strips", "#1A1420"), shirt="#54357A", sleeves="#54357A", arms="#54357A", pants="#3A2456", hands="#8E1F33", shoes="#241736", eyes="#6E1022", clothes=[
    dict(on="Waist", low=-0.8, high=0.78, start=-9, end=9, grow=0.02, color="#E6DDEB"), dict(on="Root", low=-0.05, high=0.2, grow=0.05, color="#C9A13F"),
    dict(on="Elbow", low=-0.62, high=0.3, grow=0.04, flare=0.22, color="#54357A"), dict(on="Elbow", low=-0.7, high=-0.6, grow=0.27, color="#C9A13F"),
    dict(on="Root", low=-1.15, high=0.0, start=28, end=332, grow=0.05, flare=0.26, color="#54357A"),
    dict(on="Neck", low=0.2, high=0.5, start=-80, end=80, grow=0.055, color="#EFE6D2", tag="mask"), dict(on="Neck", low=-0.42, high=0.21, start=34, end=82, grow=0.055, color="#EFE6D2", tag="mask"),
    dict(joint="Neck", size=(0.16, 0.62, 0.16), offset=(-0.34, 0.72, -0.5), rotation=(-24, 0, 16), color="#C9A13F", tag="mask"), dict(joint="Neck", size=(0.16, 0.62, 0.16), offset=(0.34, 0.72, -0.5), rotation=(-24, 0, -16), color="#C9A13F", tag="mask")])
wisp = f.fighter("wisp", stance="loose", skin="#E8C9AE", hair=("bun", "#5A2E2A"), shirt="#7D2436", sleeves="#7D2436", arms="#E8C9AE", pants="#40202B", shoes="#2A1A20", eyes="#A3273F", clothes=[
    dict(on="Neck", low=-0.02, high=0.02, start=179, end=181, grow=0.0, color="#5A2E2A"), dict(on="Waist", low=0.5, high=0.8, grow=0.06, color="#C98B3A"), dict(on="Root", low=-0.02, high=0.2, grow=0.04, color="#C98B3A")])

# --- the forest: a clearing along forward, trunks to both sides, thin on the left, where the camera runs ---
rnd = random.Random(7)
f.box((0, -1, 50), (320, 2, 420), "#3A4A35", made="grass")
for n in range(46):
    x, z, w = rnd.uniform(-60, 80), rnd.uniform(-60, 170), rnd.uniform(7, 24)
    f.ball((x, -0.55, z), (w, rnd.uniform(1.1, 1.5), w * rnd.uniform(0.5, 1.1)), rnd.choice(("#44563A", "#33432F", "#4C5B3C", "#3B4B3B")), made="grass")
trunks = []
while len(trunks) < 118:
    x, z = rnd.uniform(-95, 100), rnd.uniform(-85, 200)
    if -25 < x < 21 and -45 < z < 150 or any((x - a) ** 2 + (z - b) ** 2 < 36 for a, b in trunks):
        continue
    trunks.append((x, z))
trunks += [(11.5, 111), (-13, 117), (3, 127), (22, 50), (23, 88), (-22, -14), (20, -4)]
for n, (x, z) in enumerate(trunks):
    w = rnd.uniform(2.2, 4.4)
    f.post((x, 26, z), (w, 56, w), rnd.choice(("#4A3B30", "#3E332C", "#55453A", "#453A35")), turn=(rnd.uniform(-3, 3), 0, rnd.uniform(-3, 3)), tag=f"t{n}", made="wood")
    f.ball((x, 0.1, z), (w * 1.9, 2.0, w * 1.9), "#3C4B34", tag=f"t{n}", made="grass")
    if n % 3 == 0:
        f.ball((x + rnd.uniform(-6, 6), rnd.uniform(38, 52), z), (rnd.uniform(16, 30), 12, rnd.uniform(16, 30)), "#24352F")
f.ball((13, 118, 150), (34, 34, 34), "#F2E9CF", glow=2.0)  # the moon, for whoever looks up
for x, z, w in ((7, 9, 3.0), (9.5, 31, 4.2), (-9.5, 47, 2.2), (12, 63, 5.0), (8, 96, 3.4), (-8, 104, 2.6)):
    f.ball((x, 0.3, z), (w, w * 0.6, w * 0.8), "#66706C", turn=(0, 40 * w, 8), made="stone")


def web(s, at=0.0, near=(-6, 10), cut=None, n=9, seed=1, **k):
    """Threads across the way between two depths, from trunk to trunk."""
    r = random.Random(seed)
    for i in range(n):
        z = near[0] + (near[1] - near[0]) * (i + r.random()) / n
        s.line((-24, r.uniform(0.5, 15), z + r.uniform(-7, 7)), (23, r.uniform(0.5, 17), z + r.uniform(-7, 7)), at=at, color=RED, **k)


low = {"y": -1.15, "lean": 34, "bend": 16, "nod": 26, "turn": -10, "w_hold": 1, "w_plane": 26, "w_angle": -96, "w_lag": -30, "w_reach": 1.0, "w_high": -0.7, "l_raise": 46, "l_out": 8, "l_roll": 30, "l_elbow": 78}
air = lambda x, y, z, pitch=30: f.spot(x, z, y, pitch=pitch, air=True)

# 1: eyes open
s = f.shot(1.2, "eyes open")
A = s.put(ember, (0, 0), 0)
A.keys([(0.0, "stop", low), (0.25, "stop", {**low, "nod": 24}), (0.6, "stop", {**low, "nod": -8}), (1.2, "stop", {**low, "nod": -11, "y": -1.1})], back=None)
A.mood("closed")
A.mood("angry", 0.25)
s.light((0, 0), (0.12, 0), (0.5, 1))
s.film(0, "face", angle=-22, high=2, fov=24, roll=-7, fill=1.5, shift=(0, 0.1, 0)).film(1.2, "face", high=0, fov=23, roll=-9, fill=1.7, shift=(0, 0.1, 0), how="out")

# 2: breath. The chest fills, the weight goes down into the legs
s = f.shot(3.4, "breath")
calm = {**low, "l_raise": 2, "l_out": 22, "l_roll": 0, "l_elbow": 34}  # the near arm hangs, so that the face is free
A = s.put(ember, (0, 0), 0)
A.keys([(0.0, "stop", {**calm, "nod": -8}), (0.9, "stop", {**calm, "nod": -12, "bend": 6, "y": -1.0, "l_out": 26}), (1.75, "stop", {**calm, "nod": -8, "bend": 19, "y": -1.2}), (2.6, "stop", {**calm, "nod": -14, "bend": 2, "y": -0.92, "l_out": 28}),
        (3.1, "stop", {**calm, "nod": -16, "lean": 46, "bend": 24, "y": -1.5, "fwd": 0.2}), (3.4, "stop", {**calm, "nod": -17, "lean": 48, "bend": 25, "y": -1.58, "fwd": 0.22})], back=None)
A.mood("angry")
A.tremble(0.4, 2.7, 0.35)
s.film(0, "close", angle=38, high=-5, fov=30, roll=6, fill=1.1).film(2.7, "close", high=-6, fov=28, roll=8, fill=1.15).film(3.4, "close", high=-4, fov=30, roll=9, fill=1.0, how="in")

# 3: off, and the blade comes round
s = f.shot(2.8, "off")
A = s.put(ember, (0, 0), 0)
A.keys([(0.0, "stop", {**low, "nod": -17, "lean": 48, "bend": 25, "y": -1.58, "fwd": 0.2})], back=0.1)
A.travel(0.17, (0, 42), 1.6, "sprint", ready=False)
A.act("blade behind", [(0.0, "stop", {q: low[q] for q in low if q.startswith("w_")}), (1.62, "stop", {**{q: low[q] for q in low if q.startswith("w_")}, "w_angle": -110})], groups=("swing",), back=None, start=0.0)
A.keys([(1.83, "stop", {"y": -1.2, "lean": 26, "turn": -60, "twist": -36, "w_plane": 8, "w_angle": -128, "w_lag": -40, "w_reach": 1.15, "l_raise": 60, "l_elbow": 40})], back=0.1)
A.spin_slash(2.17, turns=2, seconds=0.75)
A.go(1.77, 0.95, 13, ease="even")
A.burn(1.9, power=1.2)
s.cam((0, (3.4, 1.3, 8.0), (0, 2.5, 0.6), 44, -6), (0.3, (A, (3.0, 1.2, 8.6)), (A, (0, 2.6, 0.6)), 48, -8, "glide"), (1.2, (A, (2.2, 1.0, 7.0)), (A, (0, 2.6, 0)), 52, -9, "glide"), (1.7, (A, (-3.6, 1.2, 7.4)), (A, (0, 2.6, 0)), 52, 4, "glide"),
      (2.2, (A, (-8.4, 2.2, 3.4)), (A, (0, 2.4, 0.4)), 52, 9, "glide"), (2.8, (A, (-8.0, 3.0, -2.6)), (A, (0, 2.6, 0.6)), 50, 4, "glide"))

# 4: low, and turned over the head, seen from above
s = f.shot(0.6, "over the head")
A = s.put(ember, (0, 60), 0)
A.burn(power=1.2)
A.slash(0.17, "back", power=1.1, step=False)
A.keys([(0.33, "flow", {"y": 0.9, "turn": 60, "twist": 30, "lean": 10, "w_plane": 60, "w_angle": 120, "w_lag": 60, "w_reach": 1.2, "w_high": 0.5, "nod": -20, "l_raise": 120, "l_out": 10, "l_elbow": 50}), (0.5, "flow", {"y": 2.0, "turn": 150, "twist": 20, "lean": 34, "nod": -44, "w_plane": 86, "w_angle": 130, "w_lag": 40, "w_reach": 1.2, "w_high": 0.7, "l_raise": 160, "l_out": 6, "l_elbow": 40}),
        (0.6, "stop", {"y": 2.2, "turn": 190, "twist": 20, "lean": 40, "nod": -46, "w_plane": 86, "w_angle": 124, "w_lag": 30, "w_reach": 1.2, "w_high": 0.7, "l_raise": 164, "l_out": 6, "l_elbow": 36})], back=None)
for side, x in (("left", -0.4), ("right", 0.4)):
    A.foot(side, 0.25, 0.12, air(x, 0.5, -0.5 if x < 0 else 0.4, 50), 0.0)
A.go(0.17, 0.43, 5, ease="even")
A.mood("angry")
s.cam((0, (2.6, 12.5, 57.5), (0.2, 2.2, 61.5), 44, 0), (0.6, (0.6, 10.5, 60.8), (0.0, 4.4, 65.0), 46, 34, "in"))

# 5: into the eyes
s = f.shot(0.6, "into the eyes")
A = s.put(ember, (0, 66), 0)
A.burn()
A.keys([(0.0, "stop", {"y": -0.6, "lean": 26, "bend": 14, "nod": 10, "w_plane": 70, "w_angle": 110, "w_lag": 50}), (0.25, "snap", {"y": -0.4, "lean": 30, "bend": 16, "nod": -6, "w_plane": 70, "w_angle": 118, "w_lag": 50}), (0.6, "stop", {"y": -0.4, "lean": 31, "bend": 17, "nod": -8, "w_plane": 70, "w_angle": 120, "w_lag": 50})], back=None)
A.mood("angry")
s.film(0, "close", angle=-12, high=3, fov=34, roll=8).film(0.25, "face", high=0, fov=26, roll=5, fill=1.7, how="in").film(0.6, "face", high=0, fov=24, roll=4, fill=1.85)

# 6: the other one looks up
s = f.shot(1.4, "looks up")
B = s.put(weaver, (0, 100), 180)
quiet = {"y": -0.1, "lean": 6, "bend": 12, "l_raise": 12, "r_raise": 14, "l_out": 12, "r_out": 12, "l_elbow": 20, "r_elbow": 24}
B.keys([(0.0, "stop", {**quiet, "nod": 34, "cock": 12, "look": -10}), (0.42, "stop", {**quiet, "nod": 24, "cock": 15, "look": -12}), (0.67, "snap", {**quiet, "nod": 2, "cock": -8, "look": 6, "bend": 4}), (1.4, "stop", {**quiet, "nod": -5, "cock": -11, "look": 8, "bend": 1})], back=None)
B.mood("focus")
B.mood("angry", 0.67)
s.film(0, "close", angle=24, high=-4, fov=30, roll=-6).film(1.4, "close", high=-7, fov=28, roll=-9, fill=1.08)

# 7: arms crossed, low
s = f.shot(0.6, "arms crossed")
B = s.put(weaver, (0, 100), 180)
cross = {"y": -0.7, "lean": 22, "bend": 22, "nod": -12, "l_raise": 50, "r_raise": 58, "l_out": -34, "r_out": -38, "l_roll": 50, "r_roll": 50, "l_elbow": 46, "r_elbow": 40}
B.keys([(0.08, "stop", {**quiet, "l_out": 40, "r_out": 40, "l_raise": 40, "r_raise": 40, "nod": -4}), (0.25, "snap", cross), (0.6, "stop", {**cross, "y": -0.84, "lean": 26, "bend": 26, "l_out": -40, "r_out": -44})], back=None)
B.mood("angry")
for h, x in (("left-hand", -16), ("right-hand", 14)):
    s.line((B, h), (x, 11, 88), at=0.25, color=RED)
s.film(0, "waist", angle=16, high=-3, fov=36, roll=4).film(0.6, "waist", high=-4, fov=35, roll=6, fill=0.95)

# 8: arms thrown open, and the forest is full of threads
s = f.shot(1.4, "threads")
B = s.put(weaver, (0, 100), 180)
wide = {"y": 0.0, "lean": -8, "bend": -16, "nod": -10, "l_raise": 132, "r_raise": 132, "l_out": 46, "r_out": 46, "l_roll": 0, "r_roll": 0, "l_elbow": 26, "r_elbow": 26}
B.keys([(0.0, "stop", {**cross, "y": -0.9, "lean": 28}), (0.17, "snap", wide), (1.4, "stop", {**wide, "l_raise": 136, "r_raise": 136, "bend": -18})], back=None)
B.mood("shout")
for h, k in (("left-hand", 1), ("right-hand", -1)):
    for x, y, z in ((18, 26, 78), (21, 12, 90), (12, 20, 60)):
        s.line((B, h), (x * k, y, z), at=0.17, drawn=0.12, color=RED)
for i in range(16):
    r = random.Random(40 + i)
    z = 92 - 4.4 * i
    s.line((-23 - r.uniform(0, 3), r.uniform(0, 17), z + r.uniform(-9, 9)), (22 + r.uniform(0, 3), r.uniform(0, 17), z + r.uniform(-9, 9)), at=0.17 + 0.05 * i, drawn=0.1, color=RED, thick=0.1)
s.cam((0, (0.8, 2.6, 92), (0, 3.6, 100), 44, 0), (0.17, (0.8, 2.6, 91), (0, 3.6, 100), 46, 0), (1.05, (-2.0, 4.6, 32), (0, 4.4, 100), 50, 4, "whip"), (1.4, (-2.4, 4.6, 24), (0, 4.6, 100), 50, 5, "out"))

# 9: a shout
s = f.shot(0.3, "a shout")
A = s.put(ember, (0, 0), 0)
A.burn(power=1.3)
s.mark("blast", 0.0, where=(-7, 3, -9), power=2.4)
s.mark("blast", 0.08, where=(6, 4, -11), power=2.8)
back_ = {"w_hold": 1, "w_plane": 26, "w_angle": -96, "w_lag": -30, "w_reach": 1.0, "w_high": -0.7, "l_raise": -20, "l_out": 46, "l_elbow": 30}
A.keys([(0.0, "stop", {**back_, "lean": 24, "bend": 8, "nod": 0, "y": -0.5}), (0.17, "snap", {**back_, "lean": 34, "bend": 18, "nod": -14, "y": -0.6})], back=None)
A.mood("shout")
s.film(0, "close", angle=-34, high=-3, fov=34, roll=5, fill=0.85).film(0.3, "face", high=-4, fov=32, roll=7, fill=1.25, how="in")

# 10: the run: over the threads, through them, under them, in one take
s = f.shot(4.0, "the run")
A = s.put(ember, (4, 0), 0)
A.burn(power=1.2)
trail = {"w_plane": 20, "w_angle": -104, "w_lag": -30, "w_reach": 1.15, "w_high": -0.2}
A.keys([(0.0, "flow", {"y": 2.4, "lean": 34, "bend": 6, "nod": -16, **trail, "l_raise": 70, "l_out": 34, "l_elbow": 20}), (0.25, "flow", {"y": 3.3, "lean": 22, "bend": -4, "nod": -6, **trail, "w_angle": -120, "l_raise": 96, "l_out": 30, "l_elbow": 14}),
        (0.5, "flow", {"y": 2.5, "lean": 8, "bend": -12, "turn": -20, "twist": -24, "w_plane": 72, "w_angle": 128, "w_lag": 60, "w_reach": 1.15, "w_high": 0.5, "l_raise": 110, "l_out": 10, "l_elbow": 40}),
        (0.67, "hit", {"y": 0.3, "lean": 40, "bend": 26, "turn": 14, "twist": 20, "w_plane": 80, "w_angle": 0, "w_lag": 6, "w_reach": 1.5, "w_high": -0.1, "l_raise": 30, "l_out": 60, "l_elbow": 20}), (0.75, "stop", {"y": -1.35, "lean": 48, "bend": 28, "w_plane": 78, "w_angle": -76, "w_lag": -40, "w_reach": 1.1, "l_raise": 20, "l_out": 60})], back=0.12)
for side, q in (("left", air(-0.5, 0.75, 1.1, 10)), ("right", air(0.5, 0.35, -1.1, 70))):
    A.foot(side, 0.0, 0.02, q, 0.0)
    A.foot(side, 0.42, 0.3, None, 0.0)
A.go(0.0, 0.72, 17, right=1, ease="even")
s.mark("cut", 0.67, who="ember", power=1.2, way="down")
A.travel(0.83, (11, 40), 0.88, "sprint", ready=False)
A.travel(1.71, (-5, 55), 0.5, "sprint", ready=False)
A.go(2.21, 0.5, 9, ease="even")
A.keys([(2.25, "hit", {"y": -1.75, "lean": 66, "bend": 26, "nod": -34, "turn": 16, **trail, "w_plane": 60, "w_angle": -150}), (2.42, "flow", {"y": -1.5, "lean": 54, "bend": 22, "nod": -24, "turn": 0, "w_plane": 14, "w_angle": -112, "w_lag": -20, "w_reach": 1.1, "l_raise": 40, "l_out": -10, "l_elbow": 70}),
        (2.67, "flow", {"y": -0.9, "lean": 42, "bend": 16, "nod": -18, "w_plane": 10, "w_angle": -96, "w_lag": -20, "w_reach": 1.15, "l_raise": 50, "l_out": -14, "l_elbow": 74})], back=0.1)
A.touch("left", 2.25, (-6.0, 0.15, 58.2), hold=0.12, ease_in=0.12, ease_out=0.12, assist=0.5)
A.travel(2.75, (3, 74), 0.5, "sprint", ready=False)
A.keys([(3.25, "flow", {"y": 1.5, "lean": 10, "turn": -40, "twist": -30, "w_plane": 10, "w_angle": 124, "w_lag": 50, "w_reach": 1.15, "l_raise": 80, "l_out": 20, "l_elbow": 30}), (3.42, "hit", {"y": 1.6, "lean": 14, "turn": 30, "twist": 26, "w_plane": 8, "w_angle": 0, "w_lag": 6, "w_reach": 1.5, "l_raise": 30, "l_out": 70, "l_elbow": 14}),
        (3.5, "flow", {"y": 0.6, "lean": 20, "turn": 60, "twist": 30, "w_plane": 8, "w_angle": -90, "w_lag": -40, "w_reach": 1.15, "l_raise": 10, "l_out": 66}), (3.62, "stop", {"y": -1.2, "lean": 34, "bend": 20, "turn": 40, "w_plane": 8, "w_angle": -110, "w_lag": -40, "l_raise": 10, "l_out": 50})], back=0.12)
for side, q in (("left", air(-0.5, 0.7, 0.8, 10)), ("right", air(0.5, 0.5, -0.7, 60))):
    A.foot(side, 3.2, 0.12, q, 0.0)
    A.foot(side, 3.42, 0.2, None, 0.0)
A.go(3.25, 0.4, 9, right=5, ease="even")
s.mark("cut", 3.42, who="ember", power=1.2, way="across")
A.travel(3.67, (12, 96), 0.42, "sprint", ready=False)
A.mood("shout")
A.mood("angry", 0.5)
for z, y0, y1, c in ((13, 3.4, 5.4, 0.67), (15.5, 6.0, 2.4, 0.67), (17, 1.2, 4.8, 0.67), (77, 5.6, 3.0, 3.42), (79, 2.0, 5.6, 3.42), (81, 4.2, 4.4, 3.42)):
    s.line((-24, y0, z - 6), (23, y1, z + 6), color=RED, cut=c, share=0.62)
for z, y0, y1 in ((28, 11, 2.2), (33, 1.0, 9), (39, 7, 7.4), (47, 9, 3), (52, 5.2, 6.4), (57, 3.4, 5.6), (66, 10, 4.6), (90, 9, 2)):
    s.line((-24, y0, z - 8), (23, y1, z + 7), color=RED)
s.cam((0, (-15.5, 3.4, 6), (3.6, 4.2, 5), 46, -7), (0.67, (-15.5, 3.2, 17), (3, 3.0, 17.6), 46, -7, "glide"), (1.2, (-15.5, 3.2, 29.4), (8, 2.8, 28.4), 40, -8, "glide"), (1.75, (-15, 3.0, 43.5), (7, 2.6, 41.5), 38, -8, "glide"), (2.25, (-15, 2.4, 57.0), (-4, 2.0, 57.4), 46, -6, "glide"),
      (2.5, (-15, 2.5, 60.4), (-4, 2.2, 60.6), 46, -6, "glide"), (2.75, (-15.8, 2.8, 62.2), (-3, 2.7, 62.2), 46, -7, "glide"), (3.0, (-15.8, 2.9, 66.6), (-1, 2.8, 66.6), 46, -7, "glide"), (3.3, (-15.5, 3.2, 75.4), (3, 3.4, 75.2), 46, -8, "glide"), (4.0, (-15.5, 3.4, 92), (9, 2.8, 93.6), 40, -8, "glide"))

# 11: over the camera, along the ground, round, and up
s = f.shot(2.5, "and up")
A = s.put(ember, (0.6, 61), 0)
A.burn(power=1.3)
B = s.put(weaver, (-0.6, 97, 11), 180, stance="hover")
fly = {"nod": -14, **trail, "w_angle": -80, "l_raise": -20, "l_out": 50, "l_elbow": 20}
A.keys([(0.0, "flow", {"y": 2.2, "lean": 30, "bend": 10, **fly}), (0.25, "flow", {"y": 2.6, "lean": 6, "bend": 16, **fly}), (0.5, "flow", {"y": 0.3, "lean": -30, "bend": 30, **fly}), (0.62, "hit", {"y": -2.0, "lean": -62, "bend": 34, "nod": 24, "turn": 24, **trail, "w_angle": -70, "l_raise": -50, "l_out": 34, "l_elbow": 10}),
        (1.17, "stop", {"y": -2.0, "lean": -66, "bend": 38, "nod": 28, "turn": 30, **trail, "w_angle": -64, "l_raise": -52, "l_out": 30, "l_elbow": 14}), (1.42, "flow", {"y": -1.5, "lean": 40, "bend": 34, "nod": 10, "turn": 0, **trail}), (1.67, "stop", {"y": -1.7, "lean": 30, "bend": 26, "nod": -30, "turn": -50, "twist": -30, **trail, "w_angle": -120}),
        (1.92, "flow", {"y": 3.4, "lean": 14, "bend": -6, "nod": -30, "turn": 180, "w_turn": 180, "w_plane": 20, "w_angle": -40, "w_lag": -40, "w_reach": 1.4, "l_raise": 60, "l_out": 60}), (2.21, "flow", {"y": 7.6, "lean": 14, "bend": -4, "nod": -24, "turn": 480, "w_turn": 480, "w_plane": 24, "w_angle": -40, "w_lag": -40, "w_reach": 1.45, "l_raise": 60, "l_out": 70}),
        (2.5, "flow", {"y": 9.6, "lean": 8, "bend": 0, "nod": -20, "turn": 720, "w_turn": 720, "w_plane": 30, "w_angle": -30, "w_lag": -40, "w_reach": 1.45, "l_raise": 60, "l_out": 70})], back=None)
for side, x in (("left", -0.42), ("right", 0.42)):
    A.foot(side, 0.0, 0.02, air(x, 0.5, -0.8 if x < 0 else -0.2, 60), 0.0)
    A.foot(side, 0.2, 0.3, air(x, 0.35 if x < 0 else 0.7, 1.5 if x < 0 else 1.0, -20), 0.0)
    A.foot(side, 0.54, 0.1, f.spot(x * 1.3, 1.9 if x < 0 else 1.3, 0.05 if x < 0 else 0.5, pitch=-20), 0.0)
    A.foot(side, 1.2, 0.2, None, 0.1)
    A.foot(side, 1.75, 0.16, air(x, 0.1 if x < 0 else 0.6, -0.4 if x < 0 else 0.4, 50), 0.0)
A.go(0.0, 0.6, 15, ease="even")
A.go(0.6, 0.62, 9, ease="out")
A.go(1.3, 0.35, 3, ease="smooth")
A.go(1.71, 0.79, 6.5, ease="even")
A.touch("left", 0.67, lambda i, s=s, A=A: (A.at(s.ts[i])[0] - 1.9, 0.15, -(A.at(s.ts[i])[1] - 1.6)), hold=0.45, ease_in=0.1, assist=0.3)
B.keys([(0.0, "stop", {"y": 1.0, "l_raise": 60, "r_raise": 60, "l_out": 60, "r_out": 60}), (1.6, "stop", {"y": 1.3, "l_raise": 120, "r_raise": 120, "l_out": 50, "r_out": 50, "bend": -12}), (2.5, "stop", {"y": 0.4, "l_raise": 140, "r_raise": 140, "l_out": 44, "r_out": 44, "bend": -16, "nod": 26})], back=None)
B.mood("angry")
for h, k in (("left-hand", 1), ("right-hand", -1)):
    s.line((B, h), (17 * k, 34, 106), color=RED)
    s.line((B, h), (20 * k, 30, 84), color=RED)
s.cam((0, (1.9, 1.0, 57.5), (0.4, 3.6, 66), 58, 6), (0.3, (1.9, 1.0, 62), (0.2, 3.4, 72), 58, 8, "glide"), (0.7, (2.8, 1.2, 70.5), (0.2, 2.6, 79), 56, 10, "glide"), (1.3, (3.0, 1.3, 78), (0.0, 3.0, 88), 54, 8, "glide"), (1.8, (2.4, 1.1, 82), (0.0, 5.2, 91), 58, 2, "glide"), (2.5, (0.6, 1.0, 88.5), (-0.1, 11.4, 95.5), 60, -14, "glide"))

# 12: round behind the knees
s = f.shot(2.2, "round behind the knees")
A = s.put(ember, (6.5, 87), 0, stance="crouch")
A.burn()
B = s.put(weaver, (0, 99), 160)
swept = {"w_plane": 12, "w_angle": -92, "w_lag": -30, "w_reach": 1.2, "w_high": -0.6, "w_hold": 1}
B.keys([(0.0, "flow", {"y": 2.6, "lean": -4, "bend": 24, "nod": 20, "l_raise": 60, "r_raise": 40, "l_out": 60, "r_out": 60, "l_elbow": 40, "r_elbow": 60}), (0.33, "flow", {"y": 2.4, "lean": 6, "bend": 26, "nod": 26, "l_raise": 20, "r_raise": 96, "l_out": 70, "r_out": 20, "l_elbow": 20, "r_elbow": 70}), (0.67, "hit", {"y": -0.9, "lean": 22, "bend": 20, "nod": 24, "l_raise": 50, "r_raise": 60, "l_out": 50, "r_out": 40, "l_elbow": 30, "r_elbow": 40}),
        (1.0, "snap", {"y": -0.8, "lean": 20, "bend": 24, "twist": 40, "turn": 20, "look": 60, "nod": 30, "l_raise": 20, "r_raise": 84, "l_out": 60, "r_out": -10, "l_elbow": 40, "r_elbow": 30}), (1.5, "flow", {"y": -0.7, "lean": 6, "bend": 8, "twist": -30, "turn": -20, "look": -60, "nod": 20, "l_raise": 70, "r_raise": 10, "l_out": 30, "r_out": 60, "l_elbow": 60, "r_elbow": 40}),
        (1.92, "snap", {"y": -0.5, "lean": -16, "bend": -10, "twist": -46, "turn": -40, "look": -70, "nod": 6, "l_raise": 90, "r_raise": 60, "l_out": 40, "r_out": 70, "l_elbow": 80, "r_elbow": 50})], back=None)
for side, x in (("left", -0.6), ("right", 0.7)):
    B.foot(side, 0.0, 0.02, air(x, 0.5 if x < 0 else 0.9, 0.7 if x < 0 else -0.2, 20), 0.0)
    B.foot(side, 0.42, 0.25 if x < 0 else 0.33, None, 0.0)
B.go(0.0, 0.67, -2.0, ease="even")
A.keys([(0.0, "flow", {"y": 0.8, "lean": 34, "bend": 14, "nod": -16, **swept, "l_raise": 60, "l_out": 40, "l_elbow": 30}), (0.17, "hit", {"y": -1.5, "lean": 54, "bend": 24, "nod": -26, **swept, "l_raise": 40, "l_out": 40, "l_elbow": 50})], back=0.1)
A.walk_to(0.95, (3.2, 96.6), 0.78, face=60, ease="even")
A.walk_to(1.35, (-3.0, 97.4), 0.4, face=40, ease="even")
A.walk_to(1.72, (-4.4, 102.6), 0.37, face=-60, ease="even")
bent = {"y": -1.7, "lean": 56, "bend": 26, "nod": -30, **swept, "l_raise": 50, "l_out": 20, "l_elbow": 60}
A.keys([(0.4, "flow", bent), (0.95, "flow", {**bent, "tilt": -14}), (1.35, "flow", {**bent, "y": -1.9, "tilt": -10}), (1.67, "stop", {**bent, "y": -1.7, "lean": 40, "nod": -24, "turn": -30, "twist": -34, "w_plane": 40, "w_angle": -120, "w_lag": -40})], back=0.06)
A.slash(2.0, "up", power=1.4, step=False)
A.mood("angry")
B.mood("wide", 0.9)
s.mark("dodged", 1.35, who="ember", power=1.0)
s.cam((0, (2.6, 1.7, 107.5), (1.6, 3.2, 96), 54, 8), (0.6, (2.2, 1.0, 106.8), (1.6, 2.5, 96), 54, 8, "glide"), (1.1, (0.4, 0.9, 106.6), (0.6, 2.2, 97), 54, 6, "glide"), (1.6, (-3.0, 1.0, 107.6), (-2.4, 2.4, 99), 54, 2, "glide"), (2.2, (-5.2, 1.2, 108.4), (-2.8, 3.0, 101), 54, -4, "glide"))

# 13: teeth
s = f.shot(1.0, "teeth")
A = s.put(ember, (-3, 104), -60)
A.burn(power=0.8)
hunt = {**bent, "y": -1.2, "lean": 40, "bend": 20}
A.keys([(0.0, "stop", {**hunt, "nod": 22}), (0.33, "snap", {**hunt, "nod": -10, "lean": 44}), (1.0, "stop", {**hunt, "nod": -15, "lean": 47, "cock": 5})], back=None)
A.mood("angry")
s.film(0, "close", angle=-30, high=4, fov=32, roll=7).film(0.33, "close", high=-2, fov=31, roll=4, how="out").film(1.0, "close", high=-4, fov=30, roll=2, fill=1.06)

# 14: everything pulled tight
s = f.shot(1.2, "pulled tight")
B = s.put(weaver, (0, 100), 180)
taut = {"y": -0.5, "lean": -4, "bend": 4, "turn": 24, "twist": 16, "nod": -4, "look": -14, "r_raise": 10, "r_out": 74, "r_roll": 0, "r_elbow": 34, "l_raise": 24, "l_out": 80, "l_roll": 0, "l_elbow": 20}
B.keys([(0.0, "stop", {**taut, "r_raise": 50, "l_raise": 54, "r_out": 6, "l_out": 10, "r_elbow": 60, "l_elbow": 60}), (0.17, "snap", taut), (1.2, "stop", {**taut, "twist": 22, "r_out": 80, "l_out": 86, "lean": -8, "y": -0.62})], back=None)
B.tremble(0.25, 0.95, 1.0)
B.mood("angry")
for p in ((-20, 9, 84), (-23, 3, 92), (-14, 14, 80)):
    s.line((B, "left-hand"), p, color=RED)
for p in ((19, 12, 88), (16, 3.4, 82), (22, 7, 96)):
    s.line((B, "right-hand"), p, color=RED)
s.film(0, "waist", angle=6, high=2, fov=36, roll=-3, fill=0.95).film(1.2, "waist", high=1, fov=34, roll=-6, fill=1.2)

# 15: an eye
s = f.shot(2.2, "an eye")
A = s.put(ember, (-3, 104), 0)
A.keys([(0.0, "stop", {**hunt, "nod": 12}), (0.25, "stop", {**hunt, "nod": 8}), (0.42, "stop", {**hunt, "nod": -4}), (2.2, "stop", {**hunt, "nod": -6, "bend": 17})], back=None)
A.mood("closed")
A.mood("angry", 0.25)
s.film(0, "face", angle=14, high=1, fov=20, roll=-5, fill=2.3, shift=(-0.18, 0.1, 0)).film(2.2, "face", high=1, fov=19, roll=-7, fill=2.6, shift=(-0.18, 0.1, 0))

# 16: somebody hangs in the threads, head down
s = f.shot(1.4, "head down")
C = s.put(wisp, (0, 60, 4.2), 0, stance="hover")
hang = {"y": 1.0, "lean": 180, "bend": 6, "turn": 0, "nod": -8, "l_raise": 150, "r_raise": 146, "l_out": 34, "r_out": 30, "l_elbow": 26, "r_elbow": 34, "l_roll": 0, "r_roll": 0}
C.keys([(0.0, "stop", {**hang, "nod": 18}), (0.33, "stop", {**hang, "nod": 14}), (0.5, "snap", hang), (1.4, "stop", {**hang, "nod": -12, "bend": 2})], back=None)
for side, x in (("left", -0.45), ("right", 0.45)):
    C.foot(side, 0.0, 0.02, air(x, -1.9 if x < 0 else -1.5, 0.0, 10), 0.0)
C.mood("closed")
C.mood("wide", 0.33)


def hung(s, C, fire=None):
    for i, (spot, p) in enumerate((("left-foot", (8, 30, 66)), ("right-foot", (-9, 30, 58)), ("left-foot", (-14, 24, 70)), ("hips", (20, 22, 62)), ("left-forearm", (22, 6, 54)), ("right-shoulder", (-22, 12, 52)))):
        s.line((C, spot), p, color=RED, fire=None if fire is None else fire + 0.05 * i, burns=0.5)


hung(s, C)
s.film(0, "face", angle=180, high=0, fov=24, fill=1.7).film(0.42, "face", high=0, fov=24, fill=1.6).film(1.4, "waist", high=2, fov=40, roll=7, fill=0.9, how="in")

# 17: a hand reaches out
s = f.shot(1.2, "a hand")
C = s.put(wisp, (0, 60, 4.2), 0, stance="hover")
reach = {**hang, "nod": -14, "bend": 10, "twist": 20}
C.keys([(0.0, "stop", reach), (0.25, "snap", {**reach, "twist": -22, "look": 24, "bend": 14}), (1.2, "stop", {**reach, "twist": -26, "look": 28, "bend": 16})], back=None)
for side, x in (("left", -0.45), ("right", 0.45)):
    C.foot(side, 0.0, 0.02, air(x, -1.9 if x < 0 else -1.5, 0.0, 10), 0.0)
C.touch("right", 0.25, (1.5, 4.3, 56.1), hold=1.0, ease_in=0.2, assist=0.6)
C.tremble(0.4, 0.8, 0.7)
hung(s, C)
s.cam((0, (0.7, 4.3, 52.2), (0.1, 5.1, 60), 50, 5), (0.25, (0.6, 4.3, 52.6), (0.1, 5.0, 60), 50, 5), (1.2, (0.5, 4.3, 52.9), (0.1, 4.9, 60), 48, 8))

# 18: and closes
s = f.shot(1.4, "a fist")
C = s.put(wisp, (0, 60, 4.2), 0, stance="hover")
C.keys([(0.0, "stop", {**reach, "twist": -26, "look": 28, "bend": 16}), (0.17, "stop", {**reach, "twist": -28, "look": 28, "bend": 16}), (0.33, "snap", {**reach, "twist": -8, "bend": 10}), (1.4, "stop", {**reach, "twist": -4, "bend": 8})], back=None)
for side, x in (("left", -0.45), ("right", 0.45)):
    C.foot(side, 0.0, 0.02, air(x, -1.9 if x < 0 else -1.5, 0.0, 10), 0.0)
C.touch("right", 0.0, (1.5, 4.3, 56.1), hold=0.17, ease_in=0, ease_out=0.1, assist=0.6)
C.touch("right", 0.33, (0.8, 4.0, 57.6), hold=1.1, ease_in=0.12, assist=0.2, aim=(0.4, 8, 57))
C.tremble(0.42, 0.95, 1.0)
C.mood("angry", 0.3)
hung(s, C, 0.42)
s.mark("blood burns", 0.33, who="wisp", power=2.0)
s.film(0, "close", angle=190, high=-2, fov=36, roll=10, fill=0.95).film(1.4, "close", high=-2, fov=34, roll=13, fill=1.02)

# 19: the weaver turns
s = f.shot(0.8, "turns")
B = s.put(weaver, (0, 100), 100)
for h, p in (("left-hand", (-20, 12, 88)), ("left-hand", (-16, 4, 82)), ("right-hand", (10, 14, 80)), ("right-hand", (18, 6, 86))):
    s.line(p, (B, h), color=RED, fire=0.17, burns=0.5)
B.keys([(0.0, "stop", {"y": -0.4, "lean": 8, "bend": 6, "nod": 6, "look": -20}), (0.25, "snap", {"y": -0.2, "lean": -8, "bend": -6, "turn": 50, "twist": 36, "look": 80, "nod": 2, "l_raise": 70, "r_raise": 50, "l_out": 56, "r_out": 40, "l_elbow": 50, "r_elbow": 70}), (0.8, "stop", {"y": -0.2, "lean": -13, "bend": -9, "turn": 56, "twist": 38, "look": 86, "nod": 0, "l_raise": 78, "r_raise": 60, "l_out": 60, "r_out": 44, "l_elbow": 40, "r_elbow": 66})], back=None)
B.mood("angry")
B.mood("wide", 0.17)
s.film(0, "waist", angle=70, high=2, fov=38, roll=-6, fill=0.9).film(0.8, "close", high=0, fov=34, roll=-10, fill=0.95, how="in")

# 20: from behind, off the ground
s = f.shot(1.2, "off the ground")
B = s.put(weaver, (0, 100), 180)
for h, p in (("left-hand", (-22, 12, 78)), ("left-hand", (-15, 3, 70)), ("right-hand", (20, 14, 76)), ("right-hand", (16, 4, 72))):
    s.line(p, (B, h), color=RED, fire=0.0, burns=0.35)
for t, p, k in ((0.0, (-9, 4, 84), 2.6), (0.12, (10, 5, 80), 3.0), (0.33, (0, 3, 76), 3.6)):
    s.mark("blast", t, where=p, power=k)
B.keys([(0.0, "flow", {"y": 1.4, "lean": 10, "bend": 12, "l_raise": 30, "r_raise": 60, "l_out": 60, "r_out": 50, "l_elbow": 60, "r_elbow": 70}), (0.25, "stop", {"y": 2.6, "lean": -10, "bend": -8, "nod": -4, "l_raise": 40, "r_raise": 70, "l_out": 70, "r_out": 60, "l_elbow": 70, "r_elbow": 80}), (1.2, "stop", {"y": 3.0, "lean": -16, "bend": -12, "nod": -6, "l_raise": 50, "r_raise": 82, "l_out": 74, "r_out": 62, "l_elbow": 64, "r_elbow": 76})], back=None)
B.foot("left", 0.0, 0.02, air(-0.45, 0.1, 0.1, 40), 0.0)
B.foot("right", 0.0, 0.02, air(0.45, 0.9, -0.5, 70), 0.0)
B.go(0.0, 1.2, -2.0, ease="out")
s.light((0, 1.0), (0.12, 1.6), (0.3, 1.2), (1.2, 1.35))
s.cam((0, (3.4, 1.0, 110), (0.4, 4.6, 99), 46, 7), (1.2, (3.2, 0.9, 110.6), (0.4, 4.8, 99), 44, 8))

# 21: through it
s = f.shot(0.4, "through it")
A = s.put(ember, (0, 84), 0, stance="crouch")
A.burn(power=1.5)
s.impact(0.0)
s.mark("blast", 0.0, where=(-3, 2.5, 80), power=2.4)
s.mark("blast", 0.08, where=(5, 3, 77), power=2.6)
A.keys([(0.0, "stop", {"y": -1.7, "lean": 56, "bend": 30, "nod": -10, "l_raise": 70, "l_out": -30, "l_elbow": 80, **swept}), (0.17, "snap", {"y": 0.4, "lean": 48, "bend": 6, "nod": -30, "l_raise": 100, "l_out": -20, "l_elbow": 60, **swept, "w_angle": -120}), (0.4, "flow", {"y": 0.9, "lean": 40, "bend": 4, "nod": -26, "l_raise": 104, "l_out": -30, "l_elbow": 70, **swept, "w_angle": -126})], back=None)
A.go(0.08, 0.32, 8, ease="even")
A.foot("left", 0.1, 0.12, air(-0.4, 0.8, 0.7, 10), 0.0)
A.foot("right", 0.14, 0.12, air(0.4, 0.2, -0.9, 70), 0.0)
A.mood("angry")
s.mark("launch", 0.08, who="ember", power=2.0)
s.light((0, 1.8), (0.4, 1.1))
s.cam((0, (0.6, 1.2, 96), (0, 2.2, 85), 50, 0), (0.4, (0.3, 1.0, 97), (0, 3.6, 92), 54, 6, "in"))

# 22: an arm across the face, eyes over it
s = f.shot(1.2, "eyes over the arm")
A = s.put(ember, (0, 84), 0)
A.burn(power=1.3)
shield = {"y": -0.5, "lean": 26, "bend": 12, "turn": -34, "twist": -20, "nod": -4, "look": 4, "l_raise": 60, "l_out": -46, "l_roll": 70, "l_elbow": 52, "w_hold": 1, "w_plane": 14, "w_angle": 104, "w_lag": 30, "w_reach": 1.25, "w_high": 0.0}
A.keys([(0.0, "stop", {**shield, "nod": 14, "l_out": -30, "l_raise": 62, "l_elbow": 84}), (0.33, "snap", shield), (1.0, "stop", {**shield, "turn": -44, "twist": -30, "y": -0.7, "l_raise": 58}), (1.2, "stop", {**shield, "turn": -50, "twist": -36, "y": -0.85, "l_raise": 56})], back=None)
A.go(0.0, 1.2, 9, ease="even")
A.steps(0.0, 1.2, run=True)
A.mood("angry")
s.cam((0, (A, (-1.2, 4.7, 6.0), 0.1), (A, (0, 3.9, 0), 0.1), 40, 6), (1.2, (A, (-0.6, 4.6, 4.8), 0.1), (A, (0, 3.95, 0), 0.1), 38, 2, "even"))

# 23: the swing
s = f.shot(0.3, "the swing")
A = s.put(ember, (0, 93), 0)
A.burn(power=1.5)
A.keys([(0.0, "stop", {**shield, "turn": -50, "twist": -36, "y": -0.8})], back=0.02)
A.slash(0.21, "across", power=1.6)
A.go(0.0, 0.3, 2.4, ease="in")
A.mood("shout")
s.cam((0, (-1.4, 3.4, 98.4), (0.2, 3.4, 93.4), 48, 8), (0.3, (-0.4, 3.2, 99.0), (0.1, 3.4, 95.6), 54, -4, "in"))

# 24: it lands, and it stays there
s = f.shot(1.2, "it lands")
A = s.put(ember, (0.4, 94), 0)
A.burn(power=1.3)
s.impact(0.17)
B = s.put(weaver, (0, 100), 180)
s.press(A, B, 0.17, seconds=1.03, power=1.3)
B.keys([(0.0, "stop", {"r_raise": 80, "r_out": 20, "r_elbow": 30, "l_raise": 30, "l_out": 60, "l_elbow": 30}), (0.17, "stop", {"r_raise": 86, "r_out": 14, "r_elbow": 14, "l_raise": -30, "l_out": 50, "l_elbow": 20}), (1.2, "stop", {"r_raise": 88, "r_out": 10, "r_elbow": 6, "l_raise": -34, "l_out": 54, "l_elbow": 24})], back=None, upper=False)
A.mood("angry")
B.mood("angry")
B.mood("wide", 0.17)
s.cam((0, (4.4, 4.0, 94.2), (-0.2, 3.9, 99.4), 42, -5), (0.17, (4.2, 4.0, 94.4), (-0.2, 3.9, 99.0), 42, -5), (1.2, (3.6, 3.9, 94.6), (-0.1, 3.9, 99.6), 39, -8))

# 25: seen from high above, pushed back
s = f.shot(1.4, "pushed back")
A = s.put(ember, (0.4, 95.9), 0)
A.burn(power=1.4)
B = s.put(weaver, (0, 100), 180)
s.press(A, B, 0.0, seconds=1.4, power=1.4, slide=7, step=0, landed=True)
A.steps(0.0, 1.3)
B.steps(0.0, 1.3)
s.cam((0, (3.2, 20, 95), (0, 1.5, 98.6), 38, 20), (1.4, (3.0, 18, 100.4), (0, 1.5, 104.0), 38, 9))

# 26: the edge, close
s = f.shot(0.8, "the edge")
A = s.put(ember, (0.2, 96.1), 0)
A.burn(power=0.6)
B = s.put(weaver, (0, 100), 180)
s.press(A, B, 0.0, seconds=0.8, power=0.9, step=0, landed=True)
B.mood("angry")
s.cam((0, (4.2, 3.7, 97.3), (0.7, 3.5, 100.3), 40, 12), (0.8, (4.0, 3.6, 97.6), (0.7, 3.5, 100.3), 36, 15))

# 27: and through
s = f.shot(1.4, "and through")
A = s.put(ember, (0.4, 95.9), 0)
A.burn(power=1.6)
s.impact(1.08)
B = s.put(weaver, (0, 100), 180)
s.press(A, B, 0.0, seconds=0.62, power=2.0, step=0, landed=True)
A.keys([(0.83, "stop", {"y": -1.1, "lean": 14, "bend": 4, "turn": -56, "twist": -40, "w_plane": 6, "w_angle": 140, "w_lag": 60, "w_reach": 1.1, "l_raise": 50, "l_out": 10, "l_elbow": 50})], back=0.05)
A.slash(1.08, "across", power=2.0, step=False)
A.go(0.92, 0.3, 3.2, right=1.4, ease="in")
B.mood("wide")
A.mood("shout", 0.7)
s.mark("cut", 1.08, who="ember", on="weaver", power=2.4, way="across")
s.cam((0, (3.8, 3.6, 94.0), (0.2, 3.9, 97.6), 40, -10), (0.62, (3.6, 3.5, 94.2), (0.2, 3.9, 97.4), 38, -12), (1.4, (4.8, 3.4, 93.2), (0.4, 3.7, 98.0), 48, -4, "out"))

# 28: far away it is quiet
s = f.shot(0.8, "quiet")
A = s.put(ember, (0.4, 95.9), 0)
A.burn(power=1.2)
B = s.put(weaver, (0, 100), 180)
s.press(A, B, 0.0, seconds=0.3, power=0.6, step=0, landed=True)
A.slash(0.58, "over", power=1.6, step=False)
s.cam((0, (-24, 3.2, 90), (0.8, 5.4, 98.6), 36, -4), (0.8, (-23.8, 3.2, 90.2), (0.8, 5.4, 98.6), 36, -4))

# 29: the mask comes off
s = f.shot(0.5, "the mask")
B = s.put(weaver, (0, 100), 180)
s.stroke(0.0, [(7, 1.0, 101.4), (3, 3.2, 101.8), (-2, 5.0, 102.2), (-8, 6.0, 102.0)], seconds=0.5, drawn=0.12, wide=2.2, power=1.4)
B.keys([(0.0, "stop", {"nod": -4, "lean": -8, "bend": -4}), (0.17, "snap", {"nod": -40, "cock": 20, "look": 30, "lean": -22, "bend": -18, "l_raise": 40, "r_raise": 50, "l_out": 60, "r_out": 66}), (0.5, "stop", {"nod": -52, "cock": 24, "look": 34, "lean": -28, "bend": -22, "l_raise": 50, "r_raise": 60, "l_out": 66, "r_out": 72})], back=None)
B.mood("wide")
B.lose("mask", 0.17)
mask = [x for x in weaver.look["clothes"] if x.get("tag") == "mask"]
s.thing("mask", [(0.17, (0.0, 5.1, 100.3), (20, 180, 10)), (0.3, (1.2, 6.6, 101.2), (120, 150, 50)), (0.6, (2.6, 9.8, 103), (380, 100, 160))], clothes=mask)
s.mark("mask off", 0.17, who="weaver", power=2.0)
s.film(0, "close", angle=-24, high=-6, fov=36, roll=6, fill=0.8).film(0.5, "close", high=-8, fov=38, roll=10, fill=0.62, how="out")

# 30: one stands, one has passed
s = f.shot(1.8, "one has passed")
A = s.put(ember, (1.6, 104.5), 0, stance="crouch")
A.burn(power=0.7)
B = s.put(weaver, (0, 100), 180)
B.lose("mask")
s.stroke(0.0, [(-16, 1.2, 103), (-9, 7.5, 102), (0, 11.5, 101), (8, 8.5, 101), (8.5, 3.0, 102), (2.5, 1.2, 103), (-3, 4.5, 104), (0, 8.0, 104), (7, 6.0, 105), (15, 1.5, 105)], seconds=1.75, drawn=0.36, wide=2.4, power=1.6, who=A)
done = {"y": -1.35, "lean": 38, "bend": 18, "nod": -10, "turn": 40, "twist": 34, "w_hold": 1, "w_plane": 8, "w_angle": -96, "w_lag": -8, "w_reach": 1.45, "w_high": -0.1, "l_raise": -30, "l_out": 50, "l_elbow": 20}
A.keys([(0.0, "stop", done), (1.0, "stop", {**done, "y": -1.5, "lean": 41}), (1.8, "stop", {**done, "y": -1.45, "lean": 40})], back=None)
B.keys([(0.0, "stop", {"nod": -40, "lean": -20, "bend": -20, "l_raise": 50, "r_raise": 60, "l_out": 60, "r_out": 70}), (0.75, "stop", {"nod": -10, "lean": -4, "bend": 4, "y": -0.3, "l_raise": 10, "r_raise": 10, "l_out": 16, "r_out": 16})], back=0.2)
B.die(1.25, "knees", seconds=1.3)
s.mark("blade stops", 0.05, who="ember", power=1.0)
s.cam((0, (-24, 3.2, 92), (0.8, 5.2, 101), 36, -4), (1.8, (-22, 3.0, 93), (0.8, 4.4, 101.6), 35, -4))

# 31: the mask against the sky
s = f.shot(1.8, "against the sky")
s.thing("mask", [(0.0, (0.0, 16, 103.0), (20, 200, 0)), (0.2, (0.3, 21, 104), (150, 215, 40)), (1.0, (0.9, 25.5, 105.4), (330, 240, 90)), (1.9, (1.6, 27, 106.4), (440, 260, 130))], clothes=mask)
s.cam((0, (0.2, 9.0, 98), (0.1, 17, 103.4), 34, 0), (0.25, (0.2, 9.0, 98), (1.0, 23, 105), 30, 4, "out"), (1.8, (0.2, 9.0, 98), (1.8, 26.2, 106.3), 25, 9))

# 32: he looks after it
s = f.shot(1.5, "looks after it")
A = s.put(ember, (1.6, 104.5), 0, stance="crouch")
A.burn(0.0, 0.9, power=0.3)
A.keys([(0.0, "stop", {**done, "nod": -14, "look": 40, "l_raise": 34, "l_out": 0}), (0.6, "stop", {**done, "nod": -26, "look": 52, "y": -1.2, "l_raise": 40, "l_out": -4}), (1.5, "stop", {**done, "nod": -30, "look": 56, "y": -1.15, "l_raise": 44, "l_out": -4})], back=None)
A.mood("angry")
A.mood("focus", 0.75)
s.light((0, 1), (0.95, 1), (1.45, 0))
s.film(0, "close", angle=74, high=2, fov=32, roll=-3).film(1.5, "close", high=0, fov=31, roll=-5, fill=1.05)

f.save()
