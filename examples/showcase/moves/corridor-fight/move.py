"""A fight in a railway carriage: Vale, unarmed and in no hurry, against Kestrel, small, quick and armed.

A study of rhythm: bursts of blows and answers, holds between them, and a camera that cuts on the movement.
Places are (right, up, forward) in studs. The carriage runs along forward."""
from flame_motion import Fight

f = Fight("corridor-fight", title="Corridor", about="two rivals fight their way through a night train, hand to hand, spear and knife", stage="day")

vale = f.fighter("vale", stance="loose", skin="#F2CDA4", hair=("swept", "#ECE7DA"), shirt="#2F3850", arms="#2F3850", pants="#A9B0C0", shoes="#14161D", clothes=[
    dict(on="Waist", low=-0.8, high=0.62, start=-13, end=13, grow=0.02, color="#ECECF0"), dict(on="Waist", low=0.6, high=0.8, grow=0.05, color="#E07A2E"),
    dict(on="Root", low=-0.02, high=0.2, grow=0.03, color="#5A3D29"), dict(on="Elbow", low=-0.46, high=-0.28, grow=0.03, color="#E07A2E")])
kestrel = f.fighter("kestrel", stance="fight", skin="#E9BE96", hair=("strips", "#6B4326"), shirt="#A3243B", pants="#2A2230", hands="#2A2230", shoes="#D9A441", clothes=[
    dict(on="Waist", low=-0.8, high=0.78, start=-9, end=9, grow=0.02, color="#D9A441"), dict(on="Root", low=-0.02, high=0.2, grow=0.03, color="#D9A441"),
    dict(on="Shoulder", low=-0.5, high=-0.34, grow=0.03, color="#D9A441"), dict(on="Neck", low=0.24, high=0.36, grow=0.135, color="#D9A441"), dict(on="Knee", low=-0.5, high=-0.2, grow=0.03, color="#D9A441")])

# --- the carriage: along forward from -34 to 78, eight studs to each side. The camera stays in it ---
f.box((0, -0.5, 22), (17, 1, 112), "#3A2A24", made="wood")
f.box((0, 0.02, 22), (6.4, 0.06, 112), "#6E2430", made="carpet")
for x in (-1, 1):
    f.box((x * 3.3, 0.03, 22), (0.22, 0.07, 112), "#C08A3A", made="carpet")
    f.box((x * 8.4, 1.8, 22), (0.8, 3.6, 112), "#5A3524", made="wood")
    f.box((x * 8.4, 9.6, 22), (0.8, 3.0, 112), "#5A3524", made="wood")
    f.box((x * 7.96, 3.7, 22), (0.24, 0.24, 112), "#B98238")
    for z in range(-39, 87, 9):
        f.box((x * 8.4, 5.9, z), (0.8, 4.6, 2.6), "#4A2A1D", made="wood")
        f.box((x * 8.7, 5.9, z + 4.5), (0.1, 4.6, 6.6), "#26406B", glow=0.5, made="glass")
        f.box((x * 7.9, 6.1, z + 1.7), (0.24, 4.4, 0.9), "#8C2E3A")
        f.box((x * 7.9, 6.1, z + 7.3), (0.24, 4.4, 0.9), "#8C2E3A")
f.box((0, 11.2, 22), (17, 0.5, 112), "#40302A")
for z in range(-26, 78, 12):
    f.box((0, 10.8, z), (2.2, 0.3, 1.0), "#FFE2A8", glow=1.6)
for z in (-34, 78):
    f.box((0, 5.5, z), (17, 11, 0.8), "#4A2A1D", made="wood")
    f.box((0, 4.4, z - (0.5 if z > 0 else -0.5)), (4.4, 8.6, 0.3), "#7A4A2C", made="wood")
f.inside((-7.5, 0.3, -33.2), (7.5, 10.4, 77.2))

# 1: a stroll, and a door that flies open
s = f.shot(1.5, "stroll")
A = s.put(vale, (-0.6, -1.5), 0)
A.travel(0.0, (-0.4, 3.2), 1.5, "stroll", ready=False)
B = s.put(kestrel, (6.2, 6.2), 90)
B.hide(0.0, 1.16)
B.close(1.42, A, 3.6, 0.3)
B.punch(1.5, "right", "straight", power=1.0)
s.cam((0, (-3.4, 0.8, 15), (0.2, 3.4, 2), 44, 9), (1.5, (-3.2, 0.9, 14.2), (0.6, 3.5, 3), 42, 9))

# 2: the forearm goes past the nose
s = f.shot(0.5, "past the nose")
A = s.put(vale, (-0.4, 3.0), 0, stance="relaxed")
B = s.put(kestrel, (2.9, 5.0), (-0.4, 3.0))
s.trade(B, A, 0.25, "straight", "miss", step=0, power=0.9)
B.touch("right", 0.25, (A, "face", (0.1, 0.05, 0.85)), hold=0.05, ease_in=0.1)
back = {"lean": -20, "bend": -20, "nod": -10, "fwd": -0.4, "y": -0.3, "l_raise": -10, "r_raise": -16, "l_out": 30, "r_out": 34, "l_elbow": 20, "r_elbow": 24}
A.keys([(0.17, "stop", {"lean": -4, "bend": -4}), (0.25, "snap", back), (0.5, "stop", {**back, "lean": -23, "bend": -22})], back=None, start=0.08)
A.mood("wide", 0.08)
B.mood("angry")
s.cam((0, (-3.2, 4.6, 6.6), (0.2, 4.2, 3.4), 40, -6), (0.5, (-3.0, 4.7, 6.4), (0.0, 4.3, 3.0), 38, -8))

# 3: the next one lands on crossed arms
s = f.shot(1.0, "crossed arms")
A = s.put(vale, (0, 0), 0, stance="loose")
B = s.put(kestrel, (0.4, 6.8), 180)
s.trade(B, A, 0.42, "hook", "cross", power=1.5, step=0.34)
A.skid(0.5, back=1.6, seconds=0.3)
A.mood("focus")
B.mood("angry")
s.film(0, "full", angle=(-75, -30), high=8, fov=44, roll=6).film(0.42, "waist", high=6, fov=44, fill=0.92).film(1.0, "full", high=8, fov=46, roll=4, how="out")

# 4: four blows wiped aside, an answer that misses, one that does not
s = f.shot(2.42, "exchange")
A = s.put(vale, (0, 0), 0, stance="loose")
B = s.put(kestrel, (0, 6.2), 180)
for t, hand, way in ((0.25, "right", "straight"), (0.5, "left", "straight"), (0.75, "right", "gut"), (1.0, "left", "straight")):
    s.trade(B, A, t, way, "slap", hand, power=0.6, step=0.2)
s.trade(A, B, 1.5, "hook", "duck", "right", power=1.2, step=0)
s.trade(B, A, 2.0, "uppercut", "take", "right", power=1.2, step=0.2)
A.mood("focus", 0.1)
A.mood("wide", 2.0)
s.cam((0, (3.5, 4.2, -9), (0, 3.4, 4), 46, 0), (0.17, (9.4, 3.4, 1.7), (0, 3.2, 1.9), 44, 0, "whip"), (1.4, (9.0, 3.3, 1.9), (0, 3.1, 1.8), 43, 0), (2.42, (8.4, 2.4, 1.9), (0, 3.6, 1.1), 42, -4))

# 5: a big turning kick goes over somebody who is no longer there
s = f.shot(1.04, "over the head")
A = s.put(vale, (0, 0), 0, stance="loose")
B = s.put(kestrel, (0, 3.15), 180)
s.trade(B, A, 0.5, "spin", "duck", "right", power=1.5, step=0)
A.stance(0.5, "crouch", 0.2)
A.mood("wide", 0.36)
A.mood("focus", 0.8)
B.mood("angry")
s.cam((0, (7.3, 1.5, 4.7), (0.0, 3.0, 1.6), 48, -5), (0.42, (7.0, 1.4, 4.5), (0.0, 3.1, 1.6), 47, -8), (1.04, (6.6, 1.3, 4.2), (0, 3.0, 1.5), 45, -11))

# 6: out of the crouch, straight through
s = f.shot(0.96, "spring")
A = s.put(vale, (0, 0), 0, stance="crouch")
B = s.put(kestrel, (0, 4.9), 180, stance="fight")
s.trade(A, B, 0.25, "lunge", "take", "right", power=1.6, step=0)
B.skid(0.33, back=9, seconds=0.5)
B.mood("hurt", 0.25)
A.mood("angry")
s.film(0, "full", angle=(-120, -60), high=-5, fov=56, roll=5).film(0.25, "full", high=-5, fov=58).film(0.96, "full", high=-3, fov=60, how="out")

# 7: a run, a jump, and the whole body behind one foot
s = f.shot(1.0, "flying kick")
A = s.put(vale, (0, 20), 0, stance="loose")
B = s.put(kestrel, (0, 34), 180, stance="fight")
B.fly_kick(0.46, "right", forward=9.8, height=1.7, power=1.6, air=0.42)
B.touch("right-foot", 0.46, (A, "left-forearm"), hold=0.05, ease_in=0.08, ease_out=0.1, gap=0.6, assist=0.4)
A.guard(0.46, power=1.3, hold=0.02)
A.skid(0.58, back=7.0, seconds=0.42)
s.mark("blocked", 0.46, who="kestrel", on="vale", power=1.6, way="kick")
s.cam((0, (5.6, 2.0, 15.6), (-0.4, 3.3, 24), 58, -4), (0.3, (6.6, 2.2, 18.2), (-0.2, 3.6, 23), 60, -4, "in"), (0.46, (7.3, 2.6, 20.6), (0, 3.5, 21.4), 62, 0, "even"), (1.0, (7.3, 2.6, 17.4), (0, 3.2, 18.4), 66, 2, "out"))

# 8: now it is his turn, and he enjoys it
s = f.shot(0.96, "wind-up")
A = s.put(vale, (0, 0), 0, stance="loose")
wound = {"turn": -34, "twist": -26, "lean": -6, "y": -0.5, "r_raise": 14, "r_out": 64, "r_roll": 0, "r_elbow": 138, "l_raise": 16, "l_out": 24, "l_roll": 0, "l_elbow": 60, "l_wrist": 0, "nod": 5}
A.keys([(0.3, "stop", wound), (0.75, "stop", {**wound, "turn": -44, "twist": -32, "lean": -9, "y": -0.66, "r_raise": 4, "r_elbow": 144}),
        (0.92, "snap", {"turn": 30, "twist": 24, "lean": 16, "bend": 8, "fwd": 0.8, "y": -0.6, "r_raise": 92, "r_out": -10, "r_elbow": 0, "l_raise": 0, "l_out": 40, "l_elbow": 90})], back=None, start=0.0)
A.touch("right", 0.92, (0.35, 3.95, 3.7), hold=0.1, ease_in=0.1, assist=0.8, stretch=0.6)
A.mood("focus")
A.mood("grin", 0.3)
A.mood("shout", 0.85)
s.cam((0, (-0.9, 4.5, 6.6), (0.25, 3.9, 0), 34, 0), (0.75, (-0.8, 4.4, 6.0), (0.3, 3.95, 0), 33, -3), (0.96, (0.4, 3.9, 4.9), (0.1, 3.9, 0), 46, -3, "in"))

# 9: down the corridor
s = f.shot(1.0, "down the corridor")
A = s.put(vale, (0, 0), 0, stance="loose")
B = s.put(kestrel, (0, 4.2), 180, stance="fight")
A.punch(0.08, "right", "straight", power=1.8)
A.touch("right", 0.08, (B, "chest"), hold=0.05, ease_in=0.08, stretch=0.6)
B.launched(0.08, back=20, height=2.4, air=0.62, land="feet", power=1.8)
B.mood("hurt")
s.mark("hit", 0.08, who="vale", on="kestrel", spot="chest", power=1.9, way="straight")
s.cam((0, (5.6, 3.4, -3.4), (0.4, 3.3, 3.0), 48, -6), (0.2, (5.2, 3.2, -4.4), (0.4, 3.2, 6), 52, -6, "out"), (1.0, (4.4, 3.0, -4.8), (0.1, 2.8, 16), 44, -4))

# 10: a rod in the hand becomes a spear
s = f.shot(1.08, "unfold")
B = s.put(kestrel, (0, 24), 180, stance="fight", weapon="spear")
held = {"w_plane": 0, "w_angle": -6, "w_lag": 92, "w_reach": 1.25, "w_high": 0.0, "lean": 4, "bend": 2, "turn": -4, "twist": 0, "nod": 4}
B.keys([(0.0, "stop", {**held, "y": -0.3}), (0.33, "stop", {**held, "y": -0.5, "lean": 8}), (0.5, "snap", {**held, "y": -0.3, "w_reach": 1.34, "w_high": 0.12, "lean": 0}), (1.0, "stop", {**held, "y": -0.34, "w_reach": 1.32, "w_high": 0.1, "lean": 1})], back=None, start=0.0)
B.unfold(0.42, 0.25, 0.16)
B.mood("grin")
s.mark("unfold", 0.42, who="kestrel", power=0.8)
s.film(0, "hands", angle=10, high=2, fov=34, roll=8).film(0.42, "hands", high=2, fov=34).film(0.7, "waist", high=2, fov=50, roll=4, fill=0.5, how="out", shift=(-1.2, 0, 0)).film(1.08, "waist", high=2, fov=50, fill=0.48, shift=(-1.2, 0, 0))

# 11: it turns in the hands
s = f.shot(0.92, "wheel")
B = s.put(kestrel, (0, 24), 180, weapon="spear")
B.twirl(0.0, 0.7, turns=2, way="front")
B.mood("grin")
s.film(0, "full", angle=14, high=-4, fov=42, fill=0.86).film(0.92, "knee", high=-2, fov=40)

# 12: swing, swing, and the third tears the wall; the point pins it beside him
s = f.shot(2.0, "to the wall")
A = s.put(vale, (0.6, 2.0), 0, stance="loose")
B = s.put(kestrel, (-0.6, 9.0), 180, weapon="spear")
s.cut(B, A, 0.25, "down", "side", power=0.8, step=0.2)
s.cut(B, A, 0.58, "back", "back", power=0.8, step=0.2)
s.cut(B, A, 0.92, "across", "duck", power=1.2, step=0.24)
s.mark("scrape", 0.92, who="kestrel", power=1.2)
A.walk_to(1.29, (6.0, 0.0), 0.3, face=62)
B.close(1.42, (7.2, 2.4), 4.6, 0.3)
B.stab(1.42, power=1.4, hold=0.6)
flat = {"lean": -8, "bend": -6, "l_raise": 20, "r_raise": 20, "l_out": 66, "r_out": 60, "l_elbow": 30, "r_elbow": 30}
A.keys([(1.33, "stop", {"tilt": 10, "side": 14, "lean": -6, "y": -0.45}), (1.42, "snap", {"tilt": 14, "side": 22, "cock": 10, "y": -0.6, **flat}), (2.0, "stop", {"tilt": 13, "side": 21, "cock": 8, "look": -10, "y": -0.62, **flat})], back=None)
s.mark("stuck", 1.42, who="kestrel", power=1.3)
A.mood("wide", 0.8)
A.mood("grin", 1.75)
B.mood("angry", 0.0)
s.cam((0, (-7.3, 5.0, 4.4), (0.6, 2.9, 4.6), 66, -12), (0.5, (-7.3, 4.6, 1.6), (0.6, 2.9, 2.4), 68, -13), (1.0, (-7.2, 4.0, 0.4), (0.8, 2.8, 1.8), 66, -14), (1.29, (-3.4, 3.8, -0.4), (3.6, 2.9, 2.0), 50, -10), (2.0, (-2.6, 3.6, -1.0), (4.4, 2.9, 1.5), 44, -10))

# 13: a foot leaves, a boot comes down where it was
s = f.shot(0.96, "boot")
A = s.put(vale, (0, 0), 0, stance="loose")
B = s.put(kestrel, (0, 4.6), 180, stance="fight", weapon=None)
A.walk_to(0.5, (0.3, -2.2), 0.3)
B.close(0.5, (0, -0.4), 1.6, 0.34)
B.stomp(0.5, "right", forward=1.6, power=1.4)
s.cam((0, (4.4, 0.6, 2.0), (-0.2, 1.1, 1.0), 48, 4), (0.96, (4.2, 0.5, 1.8), (-0.2, 1.1, 0.9), 46, 4))

# 14: down, across, a turn of the shaft, low, and the thrust he jumps over
s = f.shot(2.0, "over the spear")
A = s.put(vale, (0, 0), 0, stance="loose")
B = s.put(kestrel, (0.4, 5.8), 180, weapon="spear")
s.cut(B, A, 0.25, "down", "side", power=0.9, step=0.2)
s.cut(B, A, 0.58, "back", "back", power=0.9, step=0.2)
s.cut(B, A, 1.0, "across", "duck", power=1.1, step=0.26)
s.cut(B, A, 1.5, "stab", "hop", power=1.3, step=0.26)
A.mood("focus")
B.mood("angry")
s.cam((0, (7.2, 1.6, 0.6), (-0.4, 3.0, 2.6), 64, 6), (0.62, (7.2, 1.4, -0.6), (-0.4, 3.0, 1.6), 66, 7), (1.1, (7.0, 1.2, -1.0), (-0.3, 3.0, 0.8), 62, 8), (1.5, (6.6, 1.0, -1.4), (-0.2, 3.6, 0.4), 62, 11), (2.0, (6.8, 1.2, -1.6), (-0.2, 3.1, 0.2), 60, 8))

# 15: up the wall and over
s = f.shot(1.0, "up the wall")
B = s.put(kestrel, (0.4, 14), 180, weapon="spear")
B.wall_run(0.12, "right", out=6.0, height=4.6, seconds=0.38, air=0.42, forward=8.0)
s.cam((0, (3.4, 1.2, 4.0), (-1.6, 3.8, 13), 58, 0), (0.5, (3.0, 1.4, 3.4), (-4.4, 6.6, 10), 58, 22), (1.0, (3.2, 1.6, 0.6), (-1.0, 4.0, 6.4), 58, 6))

# 16: point first out of the air
s = f.shot(1.0, "point first")
A = s.put(vale, (0, 0), 0, stance="crouch")
B = s.put(kestrel, (0, 4.2), 180, weapon="spear")
down = {"w_plane": 89, "w_reach": 1.0, "w_high": 0.2, "w_lag": -34}
stuck = {**down, "y": -1.1, "lean": 28, "bend": 24, "w_angle": 8, "nod": 20}
B.keys([(0.0, "stop", {**down, "y": 4.6, "lean": 30, "bend": 24, "w_angle": 60, "w_lag": -70, "w_reach": 0.9, "w_high": 0.3}), (0.33, "hit", {**down, "y": -0.8, "lean": 26, "bend": 22, "w_angle": 14, "nod": 20}), (0.42, "stop", stuck), (1.0, "stop", {**stuck, "nod": -10})], back=None, start=0.0)
for side, x in (("left", -0.5), ("right", 0.5)):
    B.foot(side, 0.0, 0.02, f.spot(x, -0.2, 0.7, pitch=40, air=True), 0.0)
    B.foot(side, 0.2, 0.13, None, 0.0)
B.go(0.0, 0.33, 1.6, ease="even")
A.walk_to(0.3, (3.0, -1.2), 0.24, face=-60)
A.roll(0.3, forward=3.4, seconds=0.45)
B.mood("shout")
A.mood("wide")
s.mark("stab", 0.33, who="kestrel", power=1.5)
s.cam((0, (-1.4, 10.2, -6.4), (0.4, 1.6, 1.8), 60, 0), (0.33, (-1.2, 9.8, -5.6), (0.7, 0.6, 0.6), 58, 0), (1.0, (-0.8, 9.4, -5.0), (1.0, 0.4, 0.4), 54, 7))

# 17: quiet. The point stands in the carpet
s = f.shot(1.0, "in the carpet")
B = s.put(kestrel, (0, 2.6), 180, weapon="spear")
tug = {**stuck, "lean": 8, "bend": 34, "fwd": -0.35, "nod": 4, "w_angle": 10}
B.keys([(0.0, "stop", stuck), (0.14, "stop", {**stuck, "y": -1.2, "lean": 31}), (0.25, "snap", tug), (0.4, "stop", {**stuck, "lean": 24}), (0.52, "stop", {**stuck, "y": -1.25, "lean": 32}), (0.62, "hit", {**tug, "lean": 4, "fwd": -0.5}), (0.8, "stop", {**stuck, "nod": -10, "look": 14}), (1.0, "stop", {**stuck, "nod": -16, "look": 26})], back=None)
B.tremble(0.24, 0.12, 0.7)
B.tremble(0.62, 0.14, 1.0)
B.mood("angry")
s.cam((0, (5.4, 0.8, -3.6), (0.0, 1.35, -1.4), 42, 5), (1.0, (5.1, 0.7, -3.4), (0.0, 1.45, -1.3), 40, 5))

# 18: he has it with both hands, and takes it away
s = f.shot(1.54, "both hands on it")
B = s.put(kestrel, (0, 5.4), 180, weapon="spear")
A = s.put(vale, (0, 0), 0, stance="loose", weapon=None)
B.stab(0.33, power=1.0)
s.wrestle(B, A, 0.33, seconds=0.92)
A.keys([(1.29, "stop", {"turn": 40, "twist": 30, "lean": -4, "l_raise": 90, "r_raise": 90, "l_out": 30, "r_out": -20, "l_elbow": 30, "r_elbow": 60, "y": -0.5}), (1.42, "snap", {"turn": -70, "twist": -44, "lean": 6, "l_raise": 100, "r_raise": 90, "l_out": -20, "r_out": 80, "l_elbow": 20, "r_elbow": 10, "y": -0.55})], back=None)
B.wield(None, 1.25)
B.hurt(1.33, "body", 1.2)
A.wield("spear", 1.25)
A.wield(None, 1.42)
s.thing("spear", [(1.42, (2.0, 4.0, 0.4), (10, -70, 0)), (1.54, (4.2, 4.8, -3.0), (30, 60, 0)), (1.8, (7.0, 5.0, -8.0), (30, 200, 0))], weapon="spear")
s.mark("torn away", 1.33, who="vale", power=1.0)
B.mood("angry")
A.mood("angry")
s.film(0, "knee", high=3, fov=40, roll=3).film(1.2, "waist", high=2, fov=38).film(1.54, "knee", high=3, fov=44, roll=0, how="out")

# 19: behind the back there is a knife
s = f.shot(0.92, "a knife behind the back")
B = s.put(kestrel, (0, 0), 180, stance="fight", weapon="knife")
B.wield(None, -1)
B.keys([(0.25, "stop", {"r_raise": -50, "r_out": 8, "r_roll": 74, "r_elbow": 96, "twist": -16, "w_hold": 0, "look": 20, "lean": 6}), (0.42, "stop", {"r_raise": -52, "r_out": 6, "r_roll": 78, "r_elbow": 100, "twist": -18, "w_hold": 0, "look": 22, "lean": 6}), (0.58, "snap", {"r_raise": -30, "r_out": 60, "r_roll": 0, "r_elbow": 10, "twist": -30, "w_hold": 0, "look": 10, "lean": 4}), (0.92, "stop", {"r_raise": 40, "r_out": 50, "r_roll": 0, "r_elbow": 40, "twist": -10, "w_hold": 0, "lean": 6})], back=None, start=0.0)
B.wield("knife", 0.33)
B.wield(None, 0.66)
s.thing("knife", [(0.66, (-2.2, 2.8, 0.3), (0, 90, 0)), (0.92, (-1.6, 6.0, -0.4), (360, 90, 0))], weapon="knife")
s.cam((0, (0.8, 4.2, 5.4), (-0.3, 3.2, 0), 42, 0), (0.92, (0.6, 4.4, 5.8), (-0.6, 3.6, 0), 44, 0))

# 20: caught, and straight at us
s = f.shot(1.04, "catch and rush")
B = s.put(kestrel, (0, 8), 180, weapon="knife")
B.wield(None, -1)
B.wield("knife", 0.33)
s.thing("knife", [(0.0, (1.2, 8.2, 6.6), (0, 0, 0)), (0.33, (-1.2, 5.6, 6.4), (-400, 0, 0))], weapon="knife")
low = {"l_raise": 20, "l_out": 30, "l_roll": 0, "l_elbow": 60}
B.keys([(0.02, "stop", {"w_hold": 0, "r_raise": 60, "r_out": 30, "r_elbow": 60, "nod": -14, **low}), (0.25, "flow", {**low, "w_hold": 0, "r_raise": 150, "r_out": 14, "r_elbow": 30, "nod": -20, "bend": -8}), (0.33, "snap", {**low, "w_hold": 0, "r_raise": 160, "r_out": 6, "r_elbow": 14, "nod": -24, "bend": -10}), (0.5, "stop", {"w_plane": 10, "w_angle": 110, "w_lag": 10, "w_reach": 0.9, "turn": -40, "twist": -24, "lean": 12, "y": -0.7, **low})], back=None, start=0.0)
B.travel(0.54, (0.3, 1.4), 0.42, "sprint", ready=False)
B.keys([(0.96, "snap", {"w_plane": 0, "w_angle": 0, "w_lag": 0, "w_reach": 1.6, "w_high": 0.3, "turn": 10, "twist": 20, "lean": 26, "bend": 10, "fwd": 0.8, "y": -0.5})], back=None)
B.mood("shout", 0.5)
s.cam((0, (0.8, 4.0, 0.6), (-0.3, 5.0, 8), 44, 0), (0.5, (0.4, 3.9, 0.0), (0, 4.0, 8), 42, 0), (1.04, (-0.2, 4.0, -2.6), (0, 3.9, 4), 48, 0, "in"))

# 21: a hand's breadth
s = f.shot(1.92, "a hand's breadth")
A = s.put(vale, (0, 0), 0, stance="loose", weapon=None)
B = s.put(kestrel, (0, 4.0), 180, weapon="knife")
s.clinch(B, A, 0.0, seconds=1.92, power=1.2)
A.mood("angry")
B.mood("angry")
s.film(0, "waist", angle=(-100, -60), high=4, fov=36, roll=-4).film(1.92, "waist", high=4, fov=33, roll=-7)

# 22: a foot behind the heel
s = f.shot(1.0, "behind the heel")
A = s.put(vale, (0, 0), 0, stance="loose", weapon=None)
B = s.put(kestrel, (0, 3.0), 180, weapon="knife")
s.hook_leg(A, B, 0.5, "right")
s.film(0, "feet", angle=(-120, -50), high=3, fov=40, roll=5, fill=0.8).film(1.0, "feet", high=2, fov=40, fill=0.8)

# 23: both palms
s = f.shot(0.96, "both palms")
A = s.put(vale, (0, 0), 0, stance="loose", weapon=None)
B = s.put(kestrel, (0, 3.4), 180, stance="fight", weapon="knife")
B.keys([(0.0, "stop", {"y": 0.7, "lean": -26, "bend": 20, "nod": 20, "l_raise": 60, "r_raise": 70, "l_out": 50, "r_out": 60, "l_elbow": 40, "r_elbow": 30, "w_hold": 0}), (0.42, "stop", {"y": 1.1, "lean": -34, "bend": 24, "nod": 24, "l_raise": 70, "r_raise": 80, "l_out": 56, "r_out": 66, "l_elbow": 34, "r_elbow": 26, "w_hold": 0})], back=None, start=0.0)
for side, x in (("left", -0.5), ("right", 0.5)):
    B.foot(side, 0.0, 0.05, f.spot(x, 0.6, 0.3, pitch=-20, air=True), 0.0)
s.blast(A, B, 0.5, back=16, height=2.0, air=0.6, land="feet", step=0, power=2.0)
for side, x in (("left", -0.45), ("right", 0.45)):  # and both boots push off his chest: two blows at once, two people in the air
    B.foot(side, 0.40, 0.1, f.spot(x, 2.9, 1.2, pitch=70, air=True), 0.08)
s.mark("hit", 0.56, who="kestrel", on="vale", spot="chest", power=1.5, way="kick")
A.launched(0.6, back=9, height=1.6, air=0.7, land="feet", power=1.6)
A.mood("hurt", 0.58)
B.wield(None, 0.5)
A.mood("shout", 0.4)
B.mood("wide")
B.mood("hurt", 0.5)
s.film(0, "full", angle=-112, high=5, fov=48, roll=6).film(0.5, "knee", high=5, fov=46).film(0.96, "full", high=8, fov=54, roll=4, how="out")

# 24: and the other way, against the door
s = f.shot(1.96, "against the door")
A = s.put(vale, (0, -20.5), 0, stance="loose", weapon=None)
A.launched(0.0, back=12.3, height=2.4, air=0.55, land="wall", power=1.6)
A.mood("hurt")
s.mark("wall", 0.55, who="vale", power=1.6)
s.cam((0, (4.4, 1.0, -14.0), (0, 3.2, -26), 58, -5), (0.55, (3.2, 0.9, -20.8), (0, 3.6, -32), 54, -5, "even"), (1.96, (2.6, 0.9, -22.6), (0, 2.9, -32), 50, -4, "out"))

# 25: something to hold on to
s = f.shot(0.96, "something on the floor")
A = s.put(vale, (0, -31.6), 0, stance="slumped", weapon=None)
A.keys([(0.4, "stop", {"r_raise": 30, "r_out": 58, "r_elbow": 10, "side": -10, "look": -26, "nod": 26}), (0.9, "stop", {"r_raise": 30, "r_out": 64, "r_elbow": 4, "side": -14, "look": -30, "nod": 26})], back=None, start=0.0)
A.touch("right", 0.5, (2.6, 0.3, -30.4), hold=0.6, ease_in=0.4, assist=0.3)
s.thing("rod", [(0.0, (3.2, 0.14, -29.6), (0, 30, 0)), (1.0, (3.2, 0.14, -29.6), (0, 30, 0))], weapon="rod")
s.cam((0, (4.6, 0.7, -27.4), (2.6, 0.5, -30.2), 40, 0), (0.96, (4.4, 0.65, -27.6), (2.4, 0.5, -30.4), 38, 0))

# 26: up it goes
s = f.shot(1.12, "up it goes")
A = s.put(vale, (0, -29), 0, stance="loose", weapon="rod")
A.wield(None, -1)
A.wield("rod", 0.5)
A.keys([(0.17, "stop", {"w_hold": 0, "lean": -4, "nod": 26, "r_raise": 20, "r_elbow": 30}), (0.33, "flow", {"w_hold": 0, "lean": -10, "nod": 0, "r_raise": 50, "r_elbow": 40, "r_out": 20}), (0.5, "snap", {"w_hold": 0, "r_raise": 88, "r_out": 30, "r_elbow": 24, "nod": -6})], back=0.2, start=0.0)
A.foot("right", 0.05, 0.2, f.spot(0.5, 1.7, 1.0, pitch=-30), 0.2)
A.foot("right", 0.33, 0.25, None, 0.05)
s.thing("rod", [(0.0, (0.6, 0.2, -27.2), (0, 80, 0)), (0.17, (0.6, 0.6, -27.2), (10, 80, 0)), (0.5, (1.7, 4.4, -27.4), (330, 80, 0))], weapon="rod")
B = s.put(kestrel, (0.4, -14), 180, weapon="knife")
B.hide(0, 0.42)
B.travel(0.42, (0.2, -23.4), 0.46, "sprint", ready=False)
s.clash(B, A, 1.0, ("down", "down"), step=0.16, power=1.2)
A.mood("grin", 0.5)
s.cam((0, (-3.4, 1.8, -21.6), (0.4, 2.4, -28), 48, 6), (0.6, (-3.6, 2.4, -21.2), (0.3, 3.4, -28), 48, 6), (0.84, (-3.8, 2.4, -21.2), (0.3, 3.4, -28), 48, 6), (1.0, (-7.6, 2.8, -26.4), (0.2, 3.1, -26.6), 52, 4, "whip"), (1.12, (-7.4, 2.8, -26.4), (0.2, 3.1, -26.6), 50, 4))

# 27: knife on rod
s = f.shot(1.96, "knife on rod")
A = s.put(vale, (0, 0), 0, weapon="rod")
B = s.put(kestrel, (0, 6.8), 180, weapon="knife")
s.clash(A, B, 0.25, ("down", "down"), step=0.2, power=0.8)
s.clash(B, A, 0.62, ("back", "back"), step=0.2, power=0.8)
s.cut(A, B, 1.0, "up", "hop", power=1.2, step=0)
s.cut(A, B, 1.5, "stab", power=1.4, step=0.26)
B.skid(1.6, back=5.0, seconds=0.36)
s.cam((0, (9.4, 3.2, 2.0), (0, 3.2, 2.2), 44, 0), (1.3, (9.0, 3.0, 2.4), (0, 3.0, 2.6), 43, 0), (1.96, (9.6, 2.8, 5.2), (0, 2.8, 5.0), 46, 0, "out"))

# 28: down, over, and over
s = f.shot(0.96, "over and over")
B = s.put(kestrel, (0, 5.5), 180, stance="fight", weapon="knife")
A = s.put(vale, (0, 0), 0, stance="loose", weapon=None)
s.tumble(B, A, 0.2, seconds=0.7, turns=1.0, far=5.0)
s.cam((0, (3.0, 11.5, 0.6), (0, 0.6, 0.4), 50, 0), (0.96, (2.6, 9.5, -4.2), (0, 0.6, -4.2), 48, 8, "even"))

# 29: beside the face
s = f.shot(1.96, "beside the face")
A = s.put(vale, (0, 0), 0, stance="lying", weapon=None)
B = s.put(kestrel, (0.1, 0.35), 180, stance="kneel", weapon="knife")
over = {"y": -1.3, "lean": 22, "bend": 24, "fwd": 0.0, "w_hold": 0, "l_raise": 30, "l_out": 24, "l_roll": 20, "l_elbow": 70}
B.keys([(0.0, "stop", {**over, "y": -1.1, "lean": 34, "nod": 10, "r_raise": 150, "r_elbow": 40}), (0.25, "hit", {**over, "nod": 16, "r_raise": 66, "r_elbow": 14}), (1.96, "stop", {**over, "nod": 12, "r_raise": 66, "r_elbow": 14})], back=None, start=0.0)
B.touch("right", 0.25, (A, "head", (-0.9, 0.7, 1.0)), hold=2.0, ease_in=0.12, assist=0.4, gap=0, aim=(A, "head", (-0.8, 0.95, -0.7)))
A.keys([(0.17, "stop", {"look": 0}), (0.29, "snap", {"look": -84, "cock": 0}), (1.96, "stop", {"look": -78, "cock": 0})], back=None)
B.tremble(0.4, 1.5, 0.8)
A.mood("closed")
A.mood("wide", 0.25)
A.mood("grin", 1.0)
B.mood("angry")
s.mark("stab", 0.25, who="kestrel", power=1.2)
s.cam((0, (3.5, 1.7, -5.8), (0.0, 1.75, -1.8), 47, 6), (1.96, (3.1, 1.5, -5.4), (0.0, 1.6, -1.8), 43, 9))

# 30: over the head
s = f.shot(1.04, "over the head he goes")
A = s.put(vale, (0, 0), 0, stance="lying", weapon=None)
B = s.put(kestrel, (0, 1.9), 180, stance="crouch", weapon=None)
s.flip_over(A, B, 0.3, far=9.0, height=3.6, air=0.58)
A.stance(0.62, "fight", 0.3)
A.kip_up(0.96, seconds=0.42)
s.cam((0, (6.8, 1.0, 1.6), (0, 2.0, 0.4), 52, 8), (0.3, (6.6, 0.9, 1.4), (0, 2.4, 0.0), 54, 8), (1.04, (7.2, 1.3, -1.8), (0, 2.9, -2.8), 70, 6))

# 31: a tunnel goes by; both stand up, both wait
s = f.shot(1.92, "tunnel")
A = s.put(vale, (0, 0), 0, stance="loose", weapon="rod")
B = s.put(kestrel, (0, 11), 180, stance="crouch", weapon="knife")
A.twirl(0.5, 0.75, turns=2, way="side")
B.stance(0.5, "sword", 0.6)
A.mood("grin")
B.mood("angry")
s.cam((0, (7.3, 2.0, -3.4), (-0.8, 3.3, 5.0), 62, 3), (1.92, (6.9, 1.9, -2.6), (-0.6, 3.3, 5.4), 60, 3))

# 32: he starts slowly
s = f.shot(1.96, "and runs")
A = s.put(vale, (0, 0), 0, stance="loose", weapon="rod")
B = s.put(kestrel, (0, 46), 180, weapon="knife")
A.travel(0.1, (0, 3.0), 0.7, "walk", ready=False)
A.travel(0.85, (0, 24), 1.1, "sprint", ready=False)
s.cam((0, (1.6, 1.3, -4.6), (0, 2.6, 10), 50, 0), (1.96, (1.5, 1.2, -4.2), (0, 2.6, 14), 47, 0))

# 33: in the dark, only sparks
s = f.shot(2.92, "in the dark")
A = s.put(vale, (0, -2.0), 0, weapon="rod")
B = s.put(kestrel, (0, 5.6), 180, weapon="knife")
s.clash(A, B, 0.33, ("down", "down"), seconds=2.7, step=0.33, power=1.6)
A.mood("angry")
B.mood("angry")
s.film(0, "knee", angle=-84, high=3, fov=42, roll=-4).film(0.33, "waist", high=2, fov=40, roll=-5, how="in").film(2.92, "waist", high=2, fov=36, roll=-8)

f.save()
