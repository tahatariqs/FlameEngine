"""Sun Cutter. Five burning cuts draw a wheel of fire round somebody, each sooner than the last; then the wheel is cut through."""
import math

from flame.kit import Scene

s = Scene("sun-cutter", "Sun Cutter", 7.9, palette="ember", world="night-arena", caster=(-7.5, 0, -5),
          prompt="fire sword ability, five slashes that make a burning sun and then one huge cut")
draw, first, quiet, hit = s.mark("draw", 0.2), s.mark("first", 1.25), s.mark("quiet", 3.3), s.mark("hit", 3.75)
boom = hit + 1.05
X, Y, Z = C = (6, 9, -30)
fire = s.element("fire")

# people: he draws, swings with every cut, stands still, and ends it
s.look_of(outfit="swordsman")
beats = [first, first + 0.50, first + 0.90, first + 1.20, first + 1.40]
s.act([(0, "lean-back"), (draw + 0.4, "gather", "back-out"), (first - 0.12, "wind-up"), (beats[0], "slash"), (beats[1] - 0.16, "backhand"), (beats[1], "slash-back"), (beats[2] - 0.14, "raise"), (beats[2], "slash-down"), (beats[3] - 0.12, "low"), (beats[3], "slash-up"),
       (beats[4] - 0.08, "wind-up"), (beats[4], "slash"), (quiet + 0.15, "raise", "ease-in-out"), (hit - 0.20, "raise"), (hit - 0.06, "slash-down", "ease-in"), (boom, "slash-down"), (boom + 0.66, "turn-away", "ease-in-out")])   # five cuts, five ways of the blade
s.sword(draw, 6.8, "fire", power=1.25)
s.victim("target", (X, 3.2, Z), pose="struggle", outfit="demon")

# the blade catches fire, and the ground under him answers
s.star(draw + 0.35, s.hand("right"), 9, 0.3, "ember", power=2.4)
s.embers(draw + 0.2, first - draw, (-7.5, 0, -5), 40, (6, 1, 6), 0.3, ["#FFE066", "#FF7A1E"])
s.light(draw, first - draw + 0.3, s.hand("right"), 3.5, 24, "#FF8A2A")
s.shake(draw + 0.35, 0.5, 0.3)

# the wheel: the same cut five times, a fifth of a turn further each time, on a circle round the target. The gaps shrink: 0.5, 0.4, 0.3, 0.2 s
t = first
for i, gap in enumerate((0.50, 0.40, 0.30, 0.20, 0.0)):
    a = math.radians(90 - 72 * i)
    where = (X + 9.5 * math.cos(a), Y + 9.5 * math.sin(a), Z)
    fire.cut(t, where, 28 + 1.5 * i, 72 * -i, 0.6, 1.0 + 0.1 * i)
    rim = [(X + 12.5 * math.cos(q), Y + 12.5 * math.sin(q), Z - 0.5) for q in (a + math.radians(40 - 16 * k) for k in range(6))]
    fire.trail(t + 0.04, [(0.05 * k, q) for k, q in enumerate(rim)], 1.0, 3.4, quiet - t + 0.15, 0.6)   # that piece of the rim goes on burning
    s.light(t, 0.6, where, 7, 55, "#FF8A2A")
    s.shake(t, 0.35 + 0.08 * i, 0.25)
    t += gap
s.ring(t + 0.1, C, 52, 0.5, "ember", flat=False)
for i, b in enumerate(beats):
    s.flinch("target", b + 0.04, 1.0 + 0.1 * i, ((1, 0.3, -0.6), (-1, 0.3, -0.6), (0, -0.4, -1), (0.2, 1, -0.6), (1, 0.5, -0.4))[i])
s.portrait(first, hit - first, "target", "#FFC08A", 1.8)
s.portrait(0, first, color="#FF9A4A", power=1.5)
for i, b in enumerate(beats):                                                              # what the blade throws off flies up and becomes the sun
    fire.trail(b, [(0.05 * k, (-6 + (X + 6) * k / 7, 5 + (Y - 2) * k / 7 + 3.5 * math.sin(math.pi * k / 7) * (1 if i % 2 else 0.4), -8 + (Z - 1) * k / 7)) for k in range(8)], 1.1, 2.6, 0.45)
s.sun(first + 0.06, 7.5 - first - 0.06, (X, Y + 3, Z - 9), [(0, 4, "back-out"), (0.42, 12, "back-out"), (0.86, 21, "back-out"), (1.18, 31, "back-out"), (1.40, 42, "back-out"), (quiet - first, 47), (hit - first - 0.1, 45)], split=hit + 0.03, angle=74, falls=0)   # every cut feeds it
s.react("target", [(0, "brace"), (first + 0.9, "struggle"), (quiet + 0.1, "hung", "back-out"), (hit - 0.25, "hung"), (hit - 0.02, "ready", "ease-out")])

# one breath: the wheel is pulled together into a point
s.portrait(quiet - 0.1, hit - quiet + 0.1, color="#FFB060", power=2.6)
s.portrait(boom + 0.6, 2.2, color="#FF9A4A", power=0.5)
s.dim(quiet, hit - quiet, 0.55, 0.10, 0.02)
s.star(quiet + 0.16, s.hand("right"), 13, hit - quiet - 0.16, "ember")                  # the light is on the blade: that is where it will come from
s.pull(quiet, hit - quiet, C, 34, 170)

# the one cut that goes through everything: a line across the whole picture, two halves of a sun that slide apart, and only then the fire
s.screen_cut(hit - 0.04, C, 0.52, 74, 0.15, "ember", behind=4)
s.ink_frame(hit + 0.03, C, 0.10, palette="ember", floor=0)
s.shake(hit, 0.9, 0.3)
s.dim(hit + 0.16, boom - hit - 0.16, 0.45, 0.08, 0.02)
fire.cut(hit - 0.17, (-4.6, 5.8, -6.0), 17, 74, 0.22, 1.2)                                       # the blade comes down: a crescent of fire leaves it
fire.sever("target", hit, 0.12, 32, eye=(X - 2.6, 3.0, Z + 11.0), power=0.6, lasts=2.2)
s.sparks(hit + 0.10, C, 60, (20, 90), (0.3, 0.9), 0.4, ["#FFFFFF", "#FFE066", "#FF9A12"], 20)
fire.finish(boom, C, 46, 1.4, cuts=False, wound="trench")

s.shot(0, (-11.4, 2.6, -14.2), (-7.4, 5.0, -4.6), 46, 5)                          # his face and the whole blade
s.shot(first - 0.12, (-12.0, 2.4, -13.6), (-7.0, 5.2, -5), 46, 1, "ease-in-out")
s.cut(first - 0.1, (-3.5, 2.2, 8.5), (1, 9.5, -24), 60, -4)
s.shot(beats[2] - 0.04, (-2.9, 2.3, 7), (1.6, 9.8, -25), 57, -1, "ease-in-out")
s.cut(beats[2] - 0.02, (X - 5.0, 2.2, Z + 8.5), (X + 0.3, 4.4, Z), 46, 6)                  # the one inside the wheel: every cut throws him
s.shot(beats[3] - 0.04, (X - 4.4, 2.2, Z + 7.6), (X + 0.3, 4.6, Z), 44, 3, "ease-out")
s.cut(beats[3] - 0.02, (-2.5, 2.4, 7), (2, 10, -26), 60, 3)
s.shot(beats[4] + 0.10, (-2.0, 2.4, 6), (2, 10, -26), 57, 1, "ease-in-out")
s.cut(beats[4] + 0.12, (X + 5.5, 1.6, Z + 13), (X - 0.8, 9.0, Z - 6), 64, 5)          # beside the target: the sun fills the sky
s.shot(quiet + 0.10, (X + 4.0, 1.8, Z + 11.5), (X - 0.6, 9.5, Z - 6), 58, 2, "ease-in-out")
s.cut(quiet + 0.12, (-12.5, 1.5, -14.5), (-6.8, 7.4, -5), 58, 6)                      # his face, the blade over his head
s.shot(hit - 0.03, (-11.4, 1.8, -14.4), (-7.0, 6.0, -5), 56, 2, "ease-in")               # he is seen swinging it
s.light(hit - 0.1, 1.1, (X - 4, 5, Z + 7), 7, 22, "#FFE6C8")
s.cut(hit - 0.02, (X - 2.6, 3.0, Z + 11.0), (X - 0.2, 4.2, Z), 44, -6)                    # him, before the whole sun: the line goes through both
s.shot(boom - 0.30, (X - 2.4, 2.8, Z + 10.4), (X - 0.4, 3.6, Z), 42, -3, "ease-out")
s.cut(boom - 0.28, (-3.8, 2.2, 6), (3.6, 9.5, -29), 54, -5)                                # and the sun with him
s.shot(boom - 0.02, (-3.0, 2.4, 4.5), (4.0, 9.5, -30), 48, -3, "ease-out")
s.cut(boom + 0.02, (-3.2, 2.4, 8), (4, 10.5, -30), 60, 5)
s.shot(boom + 0.78, (-4, 3.4, 9.5), (4, 9, -30), 58, 0, "ease-out")
s.cut(boom + 0.80, (-10.6, 1.5, 5.6), (-6.4, 5.2, -7), 54, -4)                      # he has turned his back to it: his face, the blade still burning, behind him what the cut left
s.shot(boom + 2.0, (-10.0, 1.7, 4.0), (-6.6, 5.0, -7), 48, -1, "ease-out")
s.left_behind("target", boom + 0.1, (-6.9, 0, -1.2), "horn", size=1.35)
s.end_film(boom + 1.95)
s.save()
