"""A fight in a railway carriage: Vale, unarmed and in no hurry, against Kestrel, small, quick and armed.

A study of rhythm: bursts of blows and answers, holds between them, and a camera that cuts on the movement.
Places are (right, up, forward) in studs. The carriage runs along forward."""
from flame_motion import Fight

f = Fight("corridor-fight", title="Corridor", about="two rivals fight their way through a night train, hand to hand, spear and knife", stage="day")

vale = f.fighter("vale", stance="relaxed", colors={"head": "#F0CFA6", "torso": "#2C3242", "arms": "#2C3242", "hands": "#F0CFA6", "legs": "#1B1E28", "feet": "#0F1117"}, eyes="#23324F", wears=[
    dict(joint="Neck", size=(1.3, 0.42, 1.3), offset=(0, 0.5, 0.03), color="#E9E4D6"), dict(joint="Neck", size=(1.32, 0.7, 0.3), offset=(0, 0.2, 0.56), color="#DDD6C4"),
    dict(joint="Neck", size=(0.5, 0.42, 0.24), offset=(-0.34, 0.42, -0.6), rotation=(0, 0, 18), color="#F3EFE4"), dict(joint="Neck", size=(0.42, 0.34, 0.22), offset=(0.2, 0.46, -0.6), rotation=(0, 0, -24), color="#E9E4D6"),
    dict(joint="Waist", size=(2.06, 0.32, 1.08), offset=(0, 0.72, 0), color="#E07A2E"), dict(joint="Waist", size=(0.5, 1.3, 0.06), offset=(0, 0, -0.52), color="#E8E8EC"), dict(joint="Root", size=(2.06, 0.2, 1.06), offset=(0, 0.02, 0), color="#6B4B32")])
kestrel = f.fighter("kestrel", stance="fight", colors={"head": "#E9BE96", "torso": "#8F1F33", "arms": "#E9BE96", "LeftShoulder": "#8F1F33", "RightShoulder": "#8F1F33", "hands": "#241A22", "legs": "#241A22", "feet": "#D9A441"}, eyes="#5A1020", wears=[
    dict(joint="Neck", size=(1.3, 0.4, 1.3), offset=(0, 0.5, 0.02), color="#17141C"), dict(joint="Neck", size=(1.32, 0.95, 0.4), offset=(0, 0.1, 0.5), color="#17141C"), dict(joint="Neck", size=(1.34, 0.16, 1.32), offset=(0, 0.26, 0), color="#D9A441"),
    dict(joint="Neck", size=(0.36, 0.5, 0.2), offset=(-0.45, 0.3, -0.6), rotation=(0, 0, -10), color="#17141C"), dict(joint="Neck", size=(0.36, 0.42, 0.2), offset=(0.45, 0.34, -0.6), rotation=(0, 0, 10), color="#17141C"),
    dict(joint="Waist", size=(0.3, 1.62, 1.04), offset=(0, 0, 0), color="#D9A441"), dict(joint="Root", size=(2.08, 0.3, 1.08), offset=(0, 0.02, 0), color="#D9A441"), dict(joint="LeftElbow", size=(1.04, 0.3, 1.04), offset=(0, -0.3, 0), color="#D9A441"), dict(joint="RightElbow", size=(1.04, 0.3, 1.04), offset=(0, -0.3, 0), color="#D9A441")])

# --- the carriage: along forward from -34 to 78, seven studs to each side ---
f.box((0, -0.5, 22), (14.4, 1, 112), "#3A2A24")
f.box((0, 0.02, 22), (6.4, 0.06, 112), "#6E2430")
for x in (-1, 1):
    f.box((x * 3.3, 0.03, 22), (0.22, 0.07, 112), "#C08A3A")
    side = "left" if x < 0 else "right"
    f.box((x * 7.4, 1.8, 22), (0.8, 3.6, 112), "#5A3524", tag=side)
    f.box((x * 7.4, 9.6, 22), (0.8, 3.0, 112), "#5A3524", tag=side)
    f.box((x * 6.96, 3.7, 22), (0.24, 0.24, 112), "#B98238", tag=side)
    for z in range(-30, 78, 9):
        f.box((x * 7.4, 5.9, z), (0.8, 4.6, 2.6), "#4A2A1D", tag=side)
        f.box((x * 7.7, 5.9, z + 4.5), (0.1, 4.6, 6.6), "#26406B", tag=side, glow=0.5)
        f.box((x * 6.9, 6.1, z + 1.7), (0.24, 4.4, 0.9), "#8C2E3A", tag=side)
        f.box((x * 6.9, 6.1, z + 7.3), (0.24, 4.4, 0.9), "#8C2E3A", tag=side)
f.box((0, 11.2, 22), (14.4, 0.5, 112), "#40302A", tag="top")
for z in range(-26, 78, 12):
    f.box((0, 10.8, z), (2.2, 0.3, 1.0), "#FFE2A8", tag="top", glow=1.6)
for z in (-34, 78):
    f.box((0, 5.5, z), (14.4, 11, 0.8), "#4A2A1D")
    f.box((0, 4.4, z - (0.5 if z > 0 else -0.5)), (4.4, 8.6, 0.3), "#7A4A2C")

DOOR = 72.0  # the far end


def three(a, f0, r=0.0):
    """Where the camera stands to look at both from the side."""
    return (10.0 + r, 3.4, f0)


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
A = s.put(vale, (-0.4, 3.0), 0)
B = s.put(kestrel, (2.9, 5.0), (-0.4, 3.0))
s.trade(B, A, 0.25, "straight", "lean", step=0, power=0.9)
A.mood("wide", 0.08)
s.cam((0, (-3.2, 4.6, 6.6), (0.2, 4.2, 3.4), 40, -6), (0.5, (-3.0, 4.7, 6.4), (0.0, 4.3, 3.0), 38, -8))

# 3: the next one lands on crossed arms
s = f.shot(1.0, "crossed arms")
A = s.put(vale, (0, 0), 0, stance="fight")
B = s.put(kestrel, (0.4, 6.8), 180)
s.trade(B, A, 0.42, "hook", "cross", power=1.5, step=0.34)
s.cam((0, (3.4, 5.2, 9.6), (0, 3.6, 1), 46, 6), (0.42, (3.0, 4.8, 7.6), (0, 3.6, 0.5), 46, 6), (1.0, (3.6, 5.0, 10.5), (0, 3.2, -0.4), 48, 5, "out"))

# 4: four blows wiped aside, an answer that misses, one that does not
s = f.shot(2.42, "exchange")
A = s.put(vale, (0, 0), 0, stance="fight")
B = s.put(kestrel, (0, 6.2), 180)
for t, hand, way in ((0.25, "right", "straight"), (0.5, "left", "straight"), (0.75, "right", "gut"), (1.0, "left", "straight")):
    s.trade(B, A, t, way, "slap", hand, power=0.6, step=0.2)
s.trade(A, B, 1.5, "hook", "duck", "right", power=1.2, step=0)
s.trade(B, A, 2.0, "uppercut", "take", "right", power=1.2, step=0.2)
A.mood("focus", 0.1)
A.mood("wide", 2.0)
s.cut_away("right")
s.cam((0, (3.5, 4.2, -9), (0, 3.4, 4), 46, 0), (0.17, (9.4, 3.4, 1.7), (0, 3.2, 1.9), 44, 0, "whip"), (1.4, (9.0, 3.3, 1.9), (0, 3.1, 1.8), 43, 0), (2.42, (8.4, 2.4, 1.9), (0, 3.6, 1.1), 42, -4))

# 5: a big turning kick goes over somebody who is no longer there
s = f.shot(1.04, "over the head")
A = s.put(vale, (0, 0), 0, stance="fight")
B = s.put(kestrel, (0, 3.9), 180)
s.trade(B, A, 0.5, "round", "duck", "right", power=1.5, step=0)
A.stance(0.5, "crouch", 0.2)
s.cam((0, (2.4, 1.2, 8.6), (-0.2, 3.3, 1.0), 46, -13), (1.04, (2.0, 1.0, 8.2), (-0.2, 3.0, 0.8), 44, -15))

# 6: out of the crouch, straight through
s = f.shot(0.96, "spring")
A = s.put(vale, (0, 0), 0, stance="crouch")
B = s.put(kestrel, (0, 4.4), 180, stance="fight")
s.trade(A, B, 0.25, "palm", "take", "right", power=1.6, step=0.2)
B.skid(0.33, back=7.5, seconds=0.55)
B.mood("hurt", 0.25)
s.cam((0, (3.6, 1.3, 3.0), (0, 2.6, 2.6), 58, 6), (0.25, (3.9, 1.2, 3.6), (0, 2.6, 3.4), 60, 6), (0.96, (4.6, 1.4, 4.4), (0, 2.4, 6.6), 62, 5, "out"))

# 7: a run, a jump, and the whole body behind one foot
s = f.shot(1.0, "flying kick")
s.cut_away("right")
A = s.put(vale, (0, 20), 0, stance="fight")
B = s.put(kestrel, (0, 34), 180, stance="fight")
B.fly_kick(0.46, "right", forward=9.8, height=1.7, power=1.6, air=0.42)
B.touch("right-foot", 0.46, (A, "left-forearm"), hold=0.05, ease_in=0.08, ease_out=0.1, gap=0.6, assist=0.4)
A.guard(0.46, power=1.3, hold=0.02)
A.skid(0.58, back=7.0, seconds=0.42)
s.mark("blocked", 0.46, who="kestrel", on="vale", power=1.6, way="kick")
s.cam((0, (10.4, 3.2, 28), (0, 3.4, 27), 46, 0), (0.42, (9.6, 3.0, 22.5), (0, 3.4, 22), 46, 0, "even"), (1.0, (10.4, 2.8, 17.5), (0, 3.0, 16.8), 48, 0, "out"))

# 8: now it is his turn, and he enjoys it
s = f.shot(0.96, "wind-up")
A = s.put(vale, (0, 0), 0, stance="fight")
A.punch(0.92, "right", "straight", power=2.0, charge=0.42)
A.mood("grin", 0.2)
s.cam((0, (1.7, 4.2, 6.2), (0.3, 4.2, 0), 36, 0), (0.75, (1.4, 4.0, 5.6), (0.4, 4.2, 0), 34, 0), (0.96, (0.6, 3.9, 4.6), (0.2, 4.0, 0), 44, 0, "in"))

# 9: down the corridor
s = f.shot(1.0, "down the corridor")
A = s.put(vale, (0, 0), 0, stance="fight")
B = s.put(kestrel, (0, 4.0), 180, stance="fight")
A.punch(0.08, "right", "straight", power=1.8)
A.touch("right", 0.08, (B, "chest"), hold=0.05, ease_in=0.08, stretch=0.6)
B.launched(0.08, back=20, height=2.4, air=0.62, land="feet", power=1.8)
s.mark("hit", 0.08, who="vale", on="kestrel", spot="chest", power=1.9, way="straight")
s.cam((0, (2.3, 4.6, -5.2), (0.2, 3.4, 5), 50, -4), (0.2, (2.4, 4.4, -6.0), (0.2, 3.2, 8), 52, -4, "out"), (1.0, (2.6, 4.2, -5.0), (0, 3.0, 18), 46, -3))

# 10: a rod in the hand becomes a spear
s = f.shot(1.08, "unfold")
B = s.put(kestrel, (0, 24), 180, stance="fight", weapon="spear")
B.keys([(0.3, "stop", {"w_plane": 0, "w_angle": -20, "w_lag": -70, "w_reach": 0.95, "w_high": 0.0, "lean": 4, "y": -0.3}), (0.5, "snap", {"w_plane": 0, "w_angle": -4, "w_lag": -86, "w_reach": 1.15, "w_high": 0.1, "lean": 6, "y": -0.4}), (1.0, "stop", {"w_plane": 0, "w_angle": -6, "w_lag": -86, "w_reach": 1.12, "w_high": 0.1, "lean": 7, "y": -0.42})], back=None, start=0.0)
B.unfold(0.42, 0.25, 0.16)
s.mark("unfold", 0.42, who="kestrel", power=0.8)
s.cam((0, (0.5, 3.4, 17.2), (0.6, 3.4, 24), 30, 12), (0.42, (0.5, 3.4, 17.6), (0.4, 3.3, 24), 30, 12), (1.08, (0.2, 3.6, 16.2), (0.0, 3.3, 24), 42, 8, "out"))

# 11: it turns in the hands
s = f.shot(0.92, "wheel")
B = s.put(kestrel, (0, 24), 180, stance="fight", weapon="spear")
B.twirl(0.0, 0.7, turns=2, way="front")
B.mood("grin")
s.cam((0, (-1.6, 2.6, 16.4), (0, 3.4, 24), 38, 0), (0.92, (-1.0, 3.0, 17.4), (0, 3.5, 24), 36, 0))

# 12: swing, swing, and the third tears the wall; the point pins it beside him
s = f.shot(2.0, "to the wall")
A = s.put(vale, (0.6, 2.0), 0, stance="fight")
B = s.put(kestrel, (-0.6, 9.0), 180, stance="fight", weapon="spear")
B.close(0.17, A, 5.4, 0.17)
B.slash(0.17, "down", power=0.8, step=False)
A.dodge(0.17, "back", far=0.6)
B.close(0.42, A, 5.2, 0.2)
B.slash(0.42, "back", power=0.8, step=False)
A.dodge(0.42, "back", far=0.5)
B.close(0.75, A, 4.9, 0.25)
B.slash(0.75, "across", power=1.2, step=False)
A.dodge(0.75, "duck")
s.mark("scrape", 0.75, who="kestrel", power=1.2)
A.walk_to(1.2, (5.0, 0.2), 0.34, face=62)
B.close(1.33, A, 4.6, 0.3, side=-0.4)
B.stab(1.33, power=1.4)
A.keys([(1.25, "stop", {"tilt": 10, "side": 14, "lean": -6, "y": -0.45, **{}}), (1.33, "snap", {"tilt": 14, "side": 22, "lean": -8, "bend": -6, "cock": 10, "y": -0.6, "l_raise": 20, "r_raise": 20, "l_out": 66, "r_out": 60, "l_elbow": 30, "r_elbow": 30}), (2.0, "stop", {"tilt": 13, "side": 21, "lean": -7, "bend": -6, "cock": 8, "look": -10, "y": -0.62, "l_raise": 16, "r_raise": 16, "l_out": 62, "r_out": 56, "l_elbow": 30, "r_elbow": 30})], back=None)
s.mark("stuck", 1.33, who="kestrel", power=1.3)
A.mood("wide", 0.7)
A.mood("grin", 1.7)
B.mood("angry", 0.0)
s.cam((0, (-5.6, 5.6, 0.4), (0.4, 3.0, 5.6), 58, -20), (1.0, (-5.8, 4.8, -1.4), (1.6, 2.8, 3.6), 58, -20), (1.33, (-4.4, 3.4, -3.8), (3.4, 3.2, 1.8), 52, -16, "in"), (2.0, (-4.0, 3.3, -3.6), (3.4, 3.2, 1.8), 49, -16))

# 13: a foot leaves, a boot comes down where it was
s = f.shot(0.96, "boot")
A = s.put(vale, (0, 0), 0, stance="fight")
B = s.put(kestrel, (0, 4.6), 180, stance="fight")
A.walk_to(0.5, (0.3, -2.2), 0.3)
B.close(0.5, (0, -0.4), 1.6, 0.34)
B.stomp(0.5, "right", forward=1.6, power=1.4)
s.cam((0, (3.6, 0.5, 2.0), (-0.2, 0.9, 1.0), 48, 4), (0.96, (3.5, 0.45, 1.8), (-0.2, 0.9, 0.9), 46, 4))

# 14: down, across, a turn of the shaft, low, and the thrust he jumps over
s = f.shot(2.0, "over the spear")
A = s.put(vale, (0, 0), 0, stance="fight")
B = s.put(kestrel, (0.4, 5.6), 180, stance="fight", weapon="spear")
B.slash(0.17, "down", power=0.9, step=False)
A.dodge(0.17, "left", far=0.35)
B.slash(0.5, "back", power=0.9, step=False)
A.dodge(0.5, "back", far=0.5)
B.close(0.95, A, 5.0, 0.3)
B.slash(0.95, "across", power=1.1, step=False)
A.dodge(0.95, "duck")
B.close(1.5, A, 4.8, 0.3)
B.stab(1.5, power=1.3)
A.hop(1.5, high=True, air=0.58)
A.mood("focus")
s.cam((0, (-4.6, 1.8, -5.6), (0.1, 3.2, 2.4), 50, 12), (1.2, (-5.0, 1.5, -5.0), (0.0, 3.2, 1.8), 50, 12), (1.5, (-5.0, 1.2, -4.8), (0.0, 3.9, 1.4), 52, 14), (2.0, (-4.8, 1.3, -5.2), (0.0, 3.0, 1.4), 50, 12))

# 15: up the wall and over
s = f.shot(1.0, "up the wall")
B = s.put(kestrel, (0.4, 14), 180, stance="fight", weapon="spear")
B.wall_run(0.12, "right", out=5.2, height=4.6, seconds=0.38, air=0.42, forward=8.0)
s.cam((0, (3.4, 1.2, 4.0), (-1.6, 3.8, 13), 58, 0), (0.5, (3.0, 1.4, 3.4), (-4.4, 6.6, 10), 58, 22), (1.0, (3.2, 1.6, 0.6), (-1.0, 4.0, 6.4), 58, 6))

# 16: point first out of the air
s = f.shot(1.0, "point first")
A = s.put(vale, (0, 0), 0, stance="crouch")
B = s.put(kestrel, (0, 4.2), 180, stance="sword", weapon="spear")
B.slam(0.42, height=4.5, forward=2.0, way="weapon", power=1.3, hang=0.0) if False else B.keys([(0.0, "stop", {"y": 4.4, "lean": 30, "bend": 24, "w_plane": 89, "w_angle": 60, "w_lag": -70, "w_reach": 0.9, "w_high": 0.3}), (0.33, "hit", {"y": -1.0, "lean": 40, "bend": 34, "w_plane": 89, "w_angle": 12, "w_lag": -92, "w_reach": 1.15, "w_high": -0.2, "nod": 20}), (0.42, "stop", {"y": -1.35, "lean": 44, "bend": 38, "w_plane": 89, "w_angle": 6, "w_lag": -92, "w_reach": 1.15, "w_high": -0.3, "nod": 20}), (1.0, "stop", {"y": -1.3, "lean": 42, "bend": 36, "w_plane": 89, "w_angle": 6, "w_lag": -92, "w_reach": 1.15, "w_high": -0.3, "nod": -10})], back=None, start=0.0)
B.go(0.0, 0.33, 1.6, ease="even")
A.roll(0.17, forward=-6.5, seconds=0.5) if False else A.walk_to(0.3, (3.2, -1.2), 0.24, face=-60)
A.roll(0.3, forward=4.0, seconds=0.45)
s.mark("stab", 0.33, who="kestrel", power=1.5)
s.cam((0, (0.6, 13.5, -1.6), (0.4, 0, 1.2), 46, 0), (0.33, (0.5, 12.0, -1.4), (0.4, 0, 1.0), 46, 0), (1.0, (0.6, 11.4, -1.2), (0.6, 0, 0.8), 46, 8))

# 17: quiet. The point stands in the carpet
s = f.shot(1.0, "in the carpet")
s.thing("spear", [(0.0, (0, 3.4, 0.0), (-84, 0, 6)), (1.0, (0, 3.4, 0.0), (-84, 0, 5))], weapon="spear")
s.cam((0, (2.6, 0.7, -2.6), (0, 0.9, 0), 40, 0), (1.0, (2.5, 0.8, -2.5), (0, 1.0, 0), 38, 0))

# 18: he has it with both hands, and takes it away
s = f.shot(1.54, "both hands on it")
s.cut_away("right")
B = s.put(kestrel, (0, 4.4), 180, stance="fight", weapon="spear")
A = s.put(vale, (0, 0), 0, stance="fight", weapon=None)
B.stab(0.33, power=1.0)
s.wrestle(B, A, 0.33, seconds=0.85)
A.keys([(1.29, "stop", {"turn": 40, "twist": 30, "lean": -4, "l_raise": 90, "r_raise": 90, "l_out": 30, "r_out": -20, "l_elbow": 30, "r_elbow": 60, "y": -0.5}), (1.42, "snap", {"turn": -70, "twist": -44, "lean": 6, "l_raise": 100, "r_raise": 90, "l_out": -20, "r_out": 80, "l_elbow": 20, "r_elbow": 10, "y": -0.55})], back=None)
B.wield(None, 1.29)
B.hurt(1.33, "body", 1.2)
s.thing("spear", [(1.25, (0.6, 3.6, 2.2), (0, 0, 0)), (1.38, (1.6, 4.4, 0.6), (10, 60, 0)), (1.54, (3.2, 5.0, -4.0), (30, 200, 0))], weapon="spear")
s.mark("torn away", 1.33, who="vale", power=1.0)
B.mood("angry")
A.mood("angry")
s.cam((0, (7.6, 3.6, 2.2), (0, 3.2, 2.2), 40, 3), (1.2, (6.8, 3.5, 2.2), (0, 3.2, 2.0), 40, 3), (1.54, (7.4, 3.6, 1.6), (0, 3.2, 1.6), 44, 0, "out"))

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
B = s.put(kestrel, (0, 8), 180, stance="sword", weapon="knife")
B.wield(None, -1)
B.wield("knife", 0.33)
s.thing("knife", [(0.0, (1.2, 8.2, 6.6), (0, 0, 0)), (0.33, (-1.2, 5.6, 6.4), (-400, 0, 0))], weapon="knife")
B.keys([(0.25, "flow", {"w_hold": 0, "r_raise": 150, "r_out": 14, "r_elbow": 30, "nod": -20, "bend": -8}), (0.33, "snap", {"w_hold": 0, "r_raise": 160, "r_out": 6, "r_elbow": 14, "nod": -24, "bend": -10}), (0.5, "stop", {"w_plane": 10, "w_angle": 110, "w_lag": 10, "w_reach": 0.9, "turn": -40, "twist": -24, "lean": 12, "y": -0.7})], back=None, start=0.0)
B.travel(0.54, (0.3, 1.4), 0.42, "sprint", ready=False)
B.keys([(0.96, "snap", {"w_plane": 0, "w_angle": 0, "w_lag": 0, "w_reach": 1.6, "w_high": 0.3, "turn": 10, "twist": 20, "lean": 26, "bend": 10, "fwd": 0.8, "y": -0.5})], back=None)
B.mood("shout", 0.5)
s.cam((0, (0.8, 4.0, 0.6), (-0.3, 5.0, 8), 44, 0), (0.5, (0.4, 3.9, 0.0), (0, 4.0, 8), 42, 0), (1.04, (-0.2, 4.0, -2.6), (0, 3.9, 4), 48, 0, "in"))

# 21: a hand's breadth
s = f.shot(1.92, "a hand's breadth")
s.cut_away("right")
A = s.put(vale, (0, 0), 0, stance="fight", weapon=None)
B = s.put(kestrel, (0, 2.6), 180, stance="fight", weapon="knife")
s.clinch(B, A, 0.0, seconds=1.92, power=1.2)
A.mood("angry")
B.mood("angry")
s.cam((0, (5.6, 4.6, 0.5), (0, 3.9, 1.25), 34, -5), (1.92, (5.0, 4.5, 0.8), (0, 3.9, 1.25), 32, -7))

# 22: a foot behind the heel
s = f.shot(1.0, "behind the heel")
A = s.put(vale, (0, 0), 0, stance="fight", weapon=None)
B = s.put(kestrel, (0, 2.7), 180, stance="fight", weapon="knife")
s.hook_leg(A, B, 0.5, "right")
s.cam((0, (4.0, 0.7, 1.8), (0, 0.9, 1.4), 40, 5), (1.0, (3.8, 0.6, 2.0), (0, 1.0, 1.6), 40, 5))

# 23: both palms
s = f.shot(0.96, "both palms")
A = s.put(vale, (0, 0), 0, stance="fight", weapon=None)
B = s.put(kestrel, (0, 3.2), 180, stance="fight", weapon="knife")
B.keys([(0.0, "stop", {"y": 0.7, "lean": -26, "bend": 20, "nod": 20, "l_raise": 60, "r_raise": 70, "l_out": 50, "r_out": 60, "l_elbow": 40, "r_elbow": 30, "w_hold": 0}), (0.42, "stop", {"y": 1.1, "lean": -34, "bend": 24, "nod": 24, "l_raise": 70, "r_raise": 80, "l_out": 56, "r_out": 66, "l_elbow": 34, "r_elbow": 26, "w_hold": 0})], back=None, start=0.0)
for side, x in (("left", -0.5), ("right", 0.5)):
    B.foot(side, 0.0, 0.05, f.spot(x, 0.6, 0.3, pitch=-20, air=True), 0.0)
s.blast(A, B, 0.5, back=16, height=2.0, air=0.6, land="feet", step=0, power=2.0)
B.wield(None, 0.5)
A.mood("shout", 0.4)
B.mood("hurt", 0.5)
s.cam((0, (2.6, 4.9, -3.6), (0, 3.6, 2.4), 48, 7), (0.5, (2.3, 4.7, -3.0), (0, 3.6, 2.4), 46, 7), (0.96, (2.9, 5.0, -4.8), (0, 3.4, 5.0), 54, 5, "out"))

# 24: and the other way, against the door
s = f.shot(1.96, "against the door")
A = s.put(vale, (0, -20.5), 0, stance="fight", weapon=None)
A.launched(0.0, back=11.6, height=2.4, air=0.55, land="wall", power=1.6)
A.mood("hurt")
s.mark("wall", 0.55, who="vale", power=1.6)
s.cam((0, (3.6, 1.0, -17.5), (0, 3.2, -26), 58, -5), (0.55, (3.4, 0.9, -18.5), (0, 3.4, -32), 54, -5, "even"), (1.96, (2.8, 0.9, -21.0), (0, 2.4, -32), 48, -4, "out"))

# 25: something to hold on to
s = f.shot(0.96, "something on the floor")
A = s.put(vale, (0, -31.6), 0, stance="slumped", weapon=None)
A.keys([(0.4, "stop", {"r_raise": 30, "r_out": 58, "r_elbow": 10, "side": -10, "look": -26, "nod": 26}), (0.9, "stop", {"r_raise": 30, "r_out": 64, "r_elbow": 4, "side": -14, "look": -30, "nod": 26})], back=None, start=0.0)
A.touch("right", 0.5, (2.6, 0.3, -30.4), hold=0.6, ease_in=0.4, assist=0.3)
s.thing("rod", [(0.0, (3.2, 0.14, -29.6), (0, 30, 0)), (1.0, (3.2, 0.14, -29.6), (0, 30, 0))], weapon="rod")
s.cam((0, (4.6, 0.7, -27.4), (2.6, 0.5, -30.2), 40, 0), (0.96, (4.4, 0.65, -27.6), (2.4, 0.5, -30.4), 38, 0))

# 26: up it goes
s = f.shot(1.12, "up it goes")
A = s.put(vale, (0, -29), 0, stance="fight", weapon="rod")
A.wield(None, -1)
A.wield("rod", 0.5)
A.keys([(0.17, "stop", {"w_hold": 0, "lean": -4, "nod": 26, "r_raise": 20, "r_elbow": 30}), (0.33, "flow", {"w_hold": 0, "lean": -10, "nod": 0, "r_raise": 50, "r_elbow": 40, "r_out": 20}), (0.5, "snap", {"w_hold": 0, "r_raise": 88, "r_out": 30, "r_elbow": 24, "nod": -6})], back=0.2, start=0.0)
A.foot("right", 0.05, 0.2, f.spot(0.5, 1.7, 1.0, pitch=-30), 0.2)
A.foot("right", 0.33, 0.25, None, 0.05)
s.thing("rod", [(0.0, (0.6, 0.2, -27.2), (0, 80, 0)), (0.17, (0.6, 0.6, -27.2), (10, 80, 0)), (0.5, (1.7, 4.4, -27.4), (330, 80, 0))], weapon="rod")
A.block_hit(1.0, hold=0.2, push=0.4)
B = s.put(kestrel, (0.4, -14), 180, stance="sword", weapon="knife")
B.hide(0, 0.42)
B.travel(0.42, (0.2, -23.6), 0.5, "sprint", ready=False)
B.slash(1.0, "over", power=1.2)
A.mood("grin", 0.5)
s.mark("clash", 1.0, who="kestrel", on="vale", power=1.2)
s.cam((0, (-3.4, 1.8, -21.6), (0.4, 2.4, -28), 48, 6), (0.6, (-3.6, 2.4, -21.2), (0.3, 3.4, -28), 48, 6), (1.12, (-4.2, 2.8, -21.0), (0.2, 3.4, -26.4), 52, 4))

# 27: knife on rod
s = f.shot(1.96, "knife on rod")
s.cut_away("right")
A = s.put(vale, (0, 0), 0, stance="sword", weapon="rod")
B = s.put(kestrel, (0, 5.4), 180, stance="sword", weapon="knife")
s.clash(A, B, 0.25, ("down", "back"), gap=4.4, step=0.2, power=0.8)
s.clash(B, A, 0.58, ("down", "back"), gap=4.2, step=0.2, power=0.8)
A.slash(1.0, "up", power=1.2, step=False)
B.hop(1.0, high=False)
s.mark("whoosh", 1.0, who="vale", power=1.2)
A.close(1.5, B, 5.0, 0.26)
A.stab(1.5, power=1.4)
B.hurt(1.5, "body", 1.0)
B.skid(1.6, back=5.0, seconds=0.36)
s.mark("hit", 1.5, who="vale", on="kestrel", spot="belly", power=1.4, way="thrust")
s.cam((0, (9.4, 3.2, 2.0), (0, 3.2, 2.2), 44, 0), (1.3, (9.0, 3.0, 2.4), (0, 3.0, 2.6), 43, 0), (1.96, (9.6, 2.8, 5.2), (0, 2.8, 5.0), 46, 0, "out"))

# 28: down, over, and over
s = f.shot(0.96, "over and over")
B = s.put(kestrel, (0, 5.5), 180, stance="fight", weapon="knife")
A = s.put(vale, (0, 0), 0, stance="fight", weapon=None)
s.tumble(B, A, 0.2, seconds=0.7, turns=1.0, far=5.0)
s.cam((0, (3.0, 11.5, 0.6), (0, 0.6, 0.4), 50, 0), (0.96, (2.6, 9.5, -4.2), (0, 0.6, -4.2), 48, 8, "even"))

# 29: beside the face
s = f.shot(1.96, "beside the face")
A = s.put(vale, (0, 0), 0, stance="lying", weapon=None)
B = s.put(kestrel, (0.1, 0.35), 180, stance="kneel", weapon="knife")
B.keys([(0.08, "stop", {"y": -1.2, "lean": 50, "bend": 30, "nod": 10, "fwd": 0.5, "w_hold": 0, "r_raise": 150, "r_elbow": 40, "l_raise": 70, "l_elbow": 20}), (0.25, "hit", {"y": -1.45, "lean": 58, "bend": 34, "nod": 6, "fwd": 0.6, "w_hold": 0, "r_raise": 66, "r_elbow": 14, "l_raise": 70, "l_elbow": 20}), (1.96, "stop", {"y": -1.42, "lean": 57, "bend": 32, "nod": 2, "fwd": 0.6, "w_hold": 0, "r_raise": 66, "r_elbow": 14, "l_raise": 70, "l_elbow": 20})], back=None, start=0.0)
B.touch("right", 0.25, (A, "head", (1.15, 0.5, -0.2)), hold=2.0, ease_in=0.12, assist=0.4)
B.touch("left", 0.1, (A, "collar", (-0.3, 0, 0)), hold=2.0, ease_in=0.1, assist=0.3)
B.tremble(0.4, 1.5, 0.8)
A.mood("closed")
A.mood("wide", 0.25)
A.mood("grin", 1.0)
B.mood("angry")
s.mark("stab", 0.25, who="kestrel", power=1.2)
s.cam((0, (3.4, 2.8, -4.2), (0.1, 1.0, -1.2), 38, 14), (1.96, (3.0, 2.6, -3.9), (0.1, 1.0, -1.2), 34, 16))

# 30: over the head
s = f.shot(1.04, "over the head he goes")
s.cut_away("right")
A = s.put(vale, (0, 0), 0, stance="lying", weapon=None)
B = s.put(kestrel, (0, 1.9), 180, stance="crouch", weapon=None)
s.flip_over(A, B, 0.3, far=9.0, height=3.6, air=0.58)
A.stance(0.62, "fight", 0.3)
A.kip_up(0.96, seconds=0.42)
s.cam((0, (6.8, 1.0, 1.6), (0, 2.0, 0.4), 52, 8), (0.3, (6.6, 0.9, 1.4), (0, 2.4, 0.0), 54, 8), (1.04, (6.9, 1.1, -0.6), (0, 2.8, -2.6), 58, 6))

# 31: a tunnel goes by; both stand up, both wait
s = f.shot(1.92, "tunnel")
s.cut_away("right")
A = s.put(vale, (0, 0), 0, stance="fight", weapon="rod")
B = s.put(kestrel, (0, 11), 180, stance="crouch", weapon="knife")
A.twirl(0.5, 0.75, turns=2, way="side")
B.stance(0.5, "sword", 0.6)
A.mood("grin")
B.mood("angry")
s.cam((0, (13.5, 3.4, 5.2), (0, 3.1, 5.4), 50, 0), (1.92, (12.6, 3.3, 5.3), (0, 3.1, 5.4), 49, 0))

# 32: he starts slowly
s = f.shot(1.96, "and runs")
A = s.put(vale, (0, 0), 0, stance="fight", weapon="rod")
B = s.put(kestrel, (0, 46), 180, stance="sword", weapon="knife")
A.travel(0.1, (0, 3.0), 0.7, "walk", ready=False)
A.travel(0.85, (0, 24), 1.1, "sprint", ready=False)
s.cam((0, (1.3, 1.5, -3.4), (0, 2.8, 10), 46, 0), (1.96, (1.2, 1.4, -3.0), (0, 2.7, 14), 44, 0))

# 33: in the dark, only sparks
s = f.shot(2.92, "in the dark")
s.cut_away("right")
A = s.put(vale, (0, -2.0), 0, stance="sword", weapon="rod")
B = s.put(kestrel, (0, 5.6), 180, stance="sword", weapon="knife")
s.clash(A, B, 0.33, ("down", "down"), seconds=2.4, gap=3.6, step=0.33, power=1.6)
A.mood("angry")
B.mood("angry")
s.cam((0, (7.6, 4.0, 1.0), (0, 3.6, 1.8), 42, -5), (0.33, (6.6, 3.8, 1.6), (0, 3.6, 1.8), 40, -5, "in"), (2.92, (5.6, 3.7, 1.8), (0, 3.6, 1.8), 38, -8))
