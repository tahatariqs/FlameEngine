"""Winter Crown. Ice runs over the ground, three people freeze from the feet up, he opens his hands, and one after another they burst."""
from flame.kit import Scene

s = Scene("winter-crown", "Winter Crown", 9.0, palette="frost", world="night-arena", caster=(-8, 0, -5),
          prompt="ice slam that freezes three enemies and then everything shatters")
raise_, slam, mount, still, hit, end = s.mark("raise", 0.25), s.mark("slam", 1.2), s.mark("mount", 2.84), s.mark("still", 3.60), s.mark("hit", 4.25), s.mark("end", 6.7)
X, Y, Z = C = (6, 6, -32)
ice = s.element("ice")
foes = {"one": (-2.5, 3, -25, 165), "two": (5.5, 3, -20, 190), "three": (14, 3, -24, 210)}
crash = hit + 1.62
burst = {"two": hit, "one": hit + 0.62, "three": hit + 1.12}

s.look_of(outfit="king", color="#1C2C48", accent="#4F7FA8", hair="#E6F4FF")
s.act([(0, "ready"), (raise_ + 0.45, "both-up", "back-out"), (slam - 0.10, "lean-back", "ease-in-out"), (slam, "slam", "expo-out"), (slam + 1.0, "stand-tall", "ease-in-out"), (still - 0.1, "spread", "back-out"), (hit, "push", "expo-out"), (hit + 0.45, "push"), (hit + 0.62, "slash", "expo-out"), (hit + 1.0, "backhand"), (hit + 1.12, "slash-back", "expo-out"), (hit + 1.5, "both-up", "back-out"), (crash, "slam", "expo-out"), (crash + 0.72, "turn-away", "ease-in-out")])
for n, (x, y, z, turn) in foes.items():
    s.victim(n, (x, y, z), pose="ready", outfit={"one": "swordsman", "two": "monk", "three": "demon"}[n], floats=0.0, turn=(0, turn, 0))
    s.react(n, [(0, "ready"), (slam, "ready"), (slam + 0.35, {"one": "brace", "two": "both-up", "three": "call"}[n], "back-out", "wide")])

ice.charge(raise_, slam - raise_, "caster", 0.8)
s.pull(raise_ + 0.4, slam - raise_ - 0.4, (-8, 8, -5), 14, 60)
s.portrait(0, slam, color="#9FE6FF", power=1.3)

# the slam: a wave of ice runs from his hands to them, tooth after tooth
s.impact_frame(slam, 0.07)
s.star(slam, (-8, 1, -8), 16, 0.2, "frost")
s.shake(slam, 1.0, 0.5)
s.frost(slam, hit + 1.64 - slam, (2, 0.05, -24), 74, "frost")
s.upheaval(slam + 0.02, (-7.0, 0, -9.6), 10, 2, 1.0)                                       # the floor jumps up round his fists
s.debris(slam + 0.02, (-7.6, 0.4, -8.6), 26, (0.15, 0.7), (14, 40), 0.8, colors=["#FFFFFF", "#9FE6FF", "#4FA8E0"], kind="gem", glow=0.5, radius=2.4)
for i in range(6):
    q = (i + 1) / 6
    s.crystals(slam + 0.06 * i, (-8 + 8 * q, 0, -9 - 6 * q), 4 + 0.5 * i, 5, hit - slam - 0.06 * i, 1.4 + 0.3 * i, 0.3, "frost", 0.05)
    s.light(slam + 0.06 * i, 0.4, (-8 + 13 * q, 3, -9 - 21 * q), 6, 40, "#9FE6FF")
ice.trail(slam, [(0.07 * i, (-8 + 2.4 * i, 1.6, -8 - 3.4 * i)) for i in range(7)], 1.2, 4.0, 0.7)

# it takes them: first it stands round their feet, then it closes
for n, tint in (("two", "#FFB05A"), ("one", "#FF9A6A"), ("three", "#FF6A7A")):                # their own colours live in the ice until it breaks
    s.light(burst[n] - 0.4, 0.75, (n, (0.5, 1.5, 4.5)), 7, 14, tint)
for i, (n, (x, y, z, _)) in enumerate(foes.items()):
    t = slam + (0.98, 0.62, 1.32)[i]
    s.crystals(t - 0.16, (x, 0, z), 7, 9, 0.6, 2.4, 0.12, "frost", 0.08, 24)
    s.star(t - 0.16, (x, 0.6, z), 10, 0.2, "frost")
    s.encase(n, t + 0.16, burst[n], shards=14, size=(6.8, 9.6, 5.6))
    s.light(t, hit - t, (x - 2, 6, z + 5), 6.0, 16, "#FFE6C8")                       # warm light, so that their colours live in the ice
s.crystal(mount, crash + 0.08 - mount, (X, 0, Z - 34), 66, 12, 26, "frost", grow=0.4, end="shatter")    # the crown behind them
s.crystals(mount + 0.05, (X, 0, Z - 26), 44, 16, hit + 1.64 - mount, 27, 0.3, "frost", 0.25, 26, 1.7, end="shatter")
s.ring(mount, (X, 0.3, Z - 8), 90, 0.9, "frost")
s.shake(mount, 1.1, 0.7)
s.motes(slam + 0.8, 6.3, (4, 9, -26), 60, (50, 18, 30), rise=-1.2, colors=["#FFFFFF", "#9FE6FF"])

# so still that you hear it crack
s.dim(still + 0.1, hit - still - 0.1, 0.55, 0.3, 0.02)
s.portrait(still - 0.4, 0.65, color="#9FE6FF", power=1.4)
for side in ("left", "right"):
    s.glow(still - 0.2, 0.5, s.hand(side), 6, "#9FE6FF", 1.6)
    s.star(still + 0.05, s.hand(side), 10, 0.3, "frost")
for i, (x, y) in enumerate(((-0.9, 1.0), (1.0, -0.6), (0.2, 2.2), (-0.6, -1.8), (0.7, 1.6))):
    s.star(still + 0.34 + 0.055 * i, (5.5 + x, 3 + y, -17.4), 4 + i, 0.12, "frost")
    s.shake(still + 0.34 + 0.055 * i, 0.1 + 0.04 * i, 0.08)

# the first bursts into the lens; then the others, one after another; then the mountain
s.ink_frame(hit, (5.5, 3.4, -20), 0.10, palette="frost", floor=0)
for i, (n, t) in enumerate(burst.items()):
    x, y, z, _ = foes[n]
    s.star(t + 0.06, (x, y, z), 15, 0.20, "frost", power=1.6)
    s.rays(t + 0.06, (x, y, z), 20, 7, (60, 150), (0.12, 0.24), "#8FD8FF", 1.2)
    s.ring(t + 0.06, (x, 0.3, z), 44, 0.5, "frost")
    s.debris(t + 0.06, (x, y, z), 34, (0.15, 0.9), (30, 80), 0.6, colors=["#BFEFFF", "#5FB4EC", "#2C6FB4"], kind="gem", glow=0.35, radius=2)
    s.light(t, 0.6, (x, y + 2, z + 4), 6, 40, "#FFE6C8")
    own = {"two": ["#E8902A", "#FFD9B0", "#B5541C"], "one": ["#17181E", "#FF8A3A", "#F3EDE2"], "three": ["#6B4A78", "#FF5A4A", "#2A1C30"]}[n]      # it is them who breaks: pieces in their own colours, straight at us
    s.debris(t + 0.07, (x, y, z), 26, (0.7, 1.7), (24, 62), 0.7, colors=own, radius=1.6)
    s.shake(t + 0.05, 1.3 - 0.2 * i, 0.5)
s.punch(hit + 0.05, 0.8, 0.3)
s.blast(crash, (X, 18, Z - 24), 96, palette="frost", debris=False, flash=False, ring=False)
for i in range(9):                                                                          # it flies apart: whole towers of ice go past the lens
    s.debris(crash + 0.02, (X + (-14, 12, 0, -7, 18, -20, 6, -2, 10)[i], 8 + 5 * (i % 4), Z - 22), 6, (3.0, 9.0), (60, 170), 0.55, colors=["#DDF6FF", "#7FC8F0", "#3A7FC0"], kind="gem", glow=0.7, radius=6)
s.portrait(0, slam, color="#FFE6D0", power=0.8)
s.portrait(crash + 0.6, 2.0, color="#DFF4FF", power=1.3)
s.light(crash + 0.6, 2.0, (-3.5, 7, -11), 3, 16, "#7FC8FF")                                      # a blue rim on his gloves and his crown
s.debris(crash, (X, 20, Z - 24), 80, (0.4, 4.0), (90, 220), 0.7, colors=["#DDF6FF", "#7FC8F0", "#3A7FC0"], kind="gem", glow=0.6, radius=14)
s.shake(crash, 1.8, 0.9)
s.light(crash, 1.4, (X, 12, Z - 14), 9, 60, "#9FE6FF")
for i in range(5):   # it cracks first: light runs up through it
    s.star(crash - 0.36 + 0.07 * i, (X + (-3, 4, -1, 5, 0)[i], 8 + 11 * i, Z - 24), 16 + 5 * i, 0.16, "frost", power=2.4)
    s.shake(crash - 0.36 + 0.07 * i, 0.2 + 0.1 * i, 0.1)
s.ring(crash + 0.05, (X, 0.3, Z - 14), 130, 0.9, "frost", power=2)
s.crater_pit(crash + 0.02, (X, 0, Z + 6), 34, palette="frost", glow=0.9)
s.crystals(crash + 0.25, (X, -3.0, Z + 6), 20, 9, 3.0, 11, 0.2, "frost", 0.3, 40, 1.7)          # what is left of the mountain sticks in the hole
s.upheaval(crash + 0.04, (X, 0, Z + 2), 64, 6, 3.1)
s.mist(crash, 3.0, (X, 3, Z - 14), 34, 6, (60, 4, 20), "frost", 0.9)

# nothing stands any more; it rains splinters
s.motes(end - 0.4, 2.2, (0, 12, -20), 90, (44, 20, 34), rise=-9, colors=["#FFFFFF", "#BFEFFF"])

s.shot(0, (-4.4, 3.4, 7.5), (0.5, 4.4, -20), 50, -3)                                       # one against three
s.shot(0.46, (-4.2, 3.2, 6.6), (0.8, 4.4, -20), 48, -1, "ease-in-out")
s.cut(0.48, (-12, 2.0, -13), (-8, 5, -4), 46, 4)
s.shot(slam - 0.14, (-11.5, 1.6, -13), (-8, 5, -5.5), 50, -4, "ease-in-out")
s.cut(slam - 0.12, (-17.0, 1.3, -5.0), (-8.2, 2.6, -7.4), 46, 6)                           # low, close: both fists meet the floor
s.portrait(slam - 0.14, 0.5, color="#9FE6FF", power=2.0)
s.shot(slam + 0.28, (-17.6, 1.5, -4.6), (-7.4, 2.8, -8.2), 50, 3, "expo-out")
s.cut(slam + 0.30, (-4, 2.0, 7), (1, 4, -20), 60, -5)
s.shot(slam + 0.50, (-3.6, 2.2, 5), (2, 4, -20), 58, -2, "ease-in-out")
s.cut(slam + 0.52, (3.2, 2.3, -11.4), (5.6, 3.3, -20), 46, 5)                           # it climbs up him
s.shot(slam + 0.90, (4.6, 2.6, -11.8), (5.5, 3.6, -20), 40, 2, "ease-in-out")
s.cut(slam + 0.92, (-5.6, 2.2, -16.2), (-2.4, 3.3, -25), 46, -5)                         # and him
s.shot(slam + 1.26, (-4.6, 2.4, -17.0), (-2.4, 3.6, -25), 41, -2, "ease-in-out")
s.cut(slam + 1.28, (17.6, 2.2, -15.4), (14, 3.3, -24), 46, 5)                            # and him
s.shot(mount - 0.02, (16.4, 2.4, -16.0), (14, 3.6, -24), 41, 2, "ease-in-out")
s.cut(mount, (-3, 2.4, 9), (3, 14, -36), 64, 3)                                         # and what it has become
s.shot(still - 0.42, (-1.2, 1.8, -2.4), (2.4, 12, -36), 64, -4, "ease-out")
s.cut(still - 0.28, (-11.6, 2.4, -14.5), (-7.4, 5.0, -4), 42, 5)                       # he opens his hands
s.shot(still + 0.18, (-10.9, 2.6, -12.6), (-7.6, 5.0, -4), 36, 0, "ease-in")
s.cut(still + 0.20, (4.4, 2.6, -11.2), (5.5, 3.6, -20), 44, -4)                         # one of them, cracking
s.shot(hit + 0.34, (4.0, 2.4, -9.0), (5.6, 4.4, -20), 56, 2, "ease-out")
s.cut(hit + 0.36, (-5.6, 2.6, -11.8), (-2.2, 3.8, -25), 50, 5)                          # the second
s.shot(hit + 0.60, (-5.4, 2.6, -11.2), (-2.2, 3.6, -25), 47, 3, "ease-out")
s.shot(hit + 0.90, (-5.4, 2.6, -10.0), (-1.8, 4.2, -25), 56, 3, "expo-out")
s.cut(hit + 0.92, (20.4, 2.8, -13.6), (14.0, 3.8, -24), 50, -5)                         # the third
s.shot(hit + 1.10, (20.0, 2.8, -14.0), (14.0, 3.7, -24), 46, -4, "ease-out")
s.shot(hit + 1.38, (21.2, 2.6, -12.0), (13.6, 4.2, -24), 56, -3, "expo-out")
s.cut(hit + 1.40, (-3, 2.4, 6), (5, 17, -40), 66, -6)                                   # and all of it
s.shot(crash + 0.80, (-2.4, 2.8, 8.5), (4, 14, -38), 64, 0, "ease-out")
s.cut(crash + 0.82, (-10.9, 1.5, 4.8), (-6.6, 5.4, -7), 54, -4)                         # he has turned his back to it: his face, and behind him nothing stands any more
s.shot(crash + 1.95, (-10.3, 1.7, 3.2), (-6.8, 5.2, -7), 47, 0, "ease-out")
s.end_film(crash + 1.9)
s.save()
