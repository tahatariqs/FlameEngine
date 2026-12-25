"""Shogun ultimate. Run `flame audio make shogun-ultimate` after every change.

Four blows, each thinner and sharper than the last, one click in the silence, then the floor of the world.
Nothing here is tuned to a chord on purpose: no music. Every tail is cut short on purpose: no mud.
"""
from flame_audio import Sound

s = Sound("shogun-ultimate", 9.0, clip="clips/shogun.mp4", space="outdoor", width=1.3, loudness=-12,
          about="I want it dark and heavy, the sword coming out should give goosebumps, every slash has to sound different and sharper then the last one, when it goes black and white everything stops and you only hear one tiny thing, then the big golden slash is the loudest thing ever and the ground rips open and stones fall for a while. at the end it should feel lonely. no music pls and not muddy")

HP = lambda hz: {"fx": "highpass", "hz": hz}
LP = lambda hz: {"fx": "lowpass", "hz": hz}
SLOW = lambda rate: {"fx": "speed", "rate": rate}     # slower is lower and bigger. It also plays longer: seconds / rate

# ---- moments, read off the single pictures of the clip
crouch = s.event("crouch", 1.02)      # he drops into the stance
seal = s.event("seal", 1.133)         # the pink circle stamps in under him
thumb = s.event("thumb", 1.95)        # the guard is pushed open, first gleam
pull1 = s.event("pull1", 2.233)       # the blade creeps out, gleam grows
pull2 = s.event("pull2", 2.40)
pull3 = s.event("pull3", 2.533)       # biggest gleam, then he holds
cut1 = s.event("cut1", 2.867)         # wide, left to right
cut2 = s.event("cut2", 3.225)         # down from the left, into the floor
cut3 = s.event("cut3", 3.46)          # up right to low left
cut4 = s.event("cut4", 3.625)         # straight down, the last
grey = s.event("grey", 4.11)          # colour drains, everything stops
click = s.event("click", 4.56)        # the sword slides home
gold = s.event("gold", 4.733)         # the golden blade hits
rip = s.event("rip", 5.17)            # the crack starts to run
heave = s.event("heave", 6.08)        # slabs are pushed up along it
last = s.event("last", 8.15)          # one last stone lands beside him

# ---- 1. the place before: heavy night air, something standing in it
s.layer("night/air", "wind", 0, 2.5, [[0, -7], [1.0, -4], [1.4, -15], [2.4, -40]], speed=0.6, gust=0.6, howl=0.35, bright=0.4,
        chain=[HP(140)], bus="ambience", fade=(0.03, 0.1), why="cold air over a black floor")
s.layer("night/dread", "rumble", 0, 1.13, [[0, -10], [1.1, -4]], size=8, rate=1.2, rough=0.5, bus="ambience", fade=(0.03, 0.03),
        why="something heavy is standing here")
s.layer("night/scabbard", "strike", 0.46, 0.2, -17, material="wood", size=0.5, hard=0.4, ring=0.08, pan=-0.3, bus="movement", why="the scabbard shifts at his hip")

# ---- 2. the stance and the seal
s.layer("stance/cloth", "cloth", 0.93, 0.3, -13, size=1.4, speed=2.2, bus="movement", pan=-0.1, why="the coat drops with him")
s.layer("stance/armour", "strike", 1.0, 0.2, -20, material="armor", size=0.5, hard=0.5, ring=0.1, bus="movement", why="plates shift")
s.layer("stamp/snap", "crack", seal, 0.2, -13, size=4, bright=0.2, chain=[LP(2200)], bus="impacts", why="the seal slams in")
s.layer("stamp/body", "boom", seal, 0.75, [[0, -10], [0.3, -11], [0.75, -24]], size=7, hard=0.2, bright=0.1, rough=0.2, bus="impacts", fade=(0, 0.25), why="its weight")
s.layer("stamp/sub", "sub", seal + 0.004, 0.65, -8, size=5, pitch=58, turn=0.7, bus="impacts", fade=(0, 0.2), why="the floor answers")
s.layer("stamp/dark", "release", seal, 0.6, -13, mood="dark", size=4, power=1.0, chain=[HP(200)], bus="abilities", fade=(0, 0.25), why="something cursed wakes in it")
s.layer("circle/turn", "whoosh", seal, 0.7, -9, pan=[[0, -0.8], [0.35, 0.8], [0.7, -0.3]], size=3, speed=1.2, peak=0.3, edge=0.35, chain=[HP(250)], bus="abilities",
        why="the outer ring spins up")

# ---- 3. light is pulled into the hilt, five breaths, shorter and thinner each time
for i, (a, b, g, p) in enumerate([(1.22, 1.46, -5, -0.6), (1.66, 1.94, -5, 0.6), (2.03, 2.225, -7, -0.6), (2.265, 2.395, -7, 0.6), (2.45, 2.53, -7, -0.4)], 1):
    s.layer(f"breath{i}/in", "suck", a, b - a, g, pan=[[0, p], [b - a, 0]], size=3.0 - 0.45 * i, power=1.0, bright=0.45 + 0.09 * i, chain=[HP(150 + 60 * i)], bus="abilities", fade=(0.02, 0.035),
            why="streaks of light sucked into the hilt")

# ---- 4. the sword comes out: a click, three pulls of steel, then only its voice
s.layer("sword/thumb", "strike", thumb, 0.12, -14, material="steel", size=0.22, hard=0.5, ring=0.08, bus="weapons", priority=5, why="the guard breaks free")
s.layer("sword/wood", "click", thumb - 0.004, 0.08, -12, material="wood", size=0.8, hard=0.5, bright=0.3, bus="weapons", why="the scabbard's mouth")
for i, (a, sec, g, sz) in enumerate([(thumb + 0.05, 0.21, -11, 1.8), (pull1, 0.15, -10, 1.4), (pull2, 0.135, -9, 1.1)], 1):
    s.layer(f"sword/pull{i}", "scrape", a, sec, [[0, g - 7], [sec, g]], material="steel", size=sz, speed=1.4 + 0.3 * i, rough=0.25, chain=[HP(1300)], bus="weapons",
            priority=5, fade=(0.06, 0.05), why="steel drawn over the scabbard mouth, closer each time")
# the bare blade sings: noise rubbing through three steel resonances that never stop climbing. It has no note, so it cannot be a tune
for i, (lo, hi, q, g) in enumerate([(1750, 2900, 34, 9), (3130, 5100, 38, 6), (5650, 8800, 40, 1)], 1):
    s.layer(f"sword/song{i}", "hiss", thumb + 0.05, 0.818, [[0, g - 16], [0.2, g - 9], [0.23, g - 15], [0.33, g - 6], [0.36, g - 12], [0.53, g - 3], [0.58, g - 8], [0.7, g + 2], [0.815, g + 13]], slope=-3,
            chain=[{"fx": "bandpass", "hz": [[0, lo], [0.55, (lo * hi) ** 0.5], [0.815, hi, "exp"]], "q": q}, {"fx": "chorus", "depth": 4, "rate": 1.3, "voices": 3, "blend": 0.4}],
            bus="weapons", priority=5, fade=(0.09, 0.006), why="the bare blade sings, the hair stands up")
for i, (a, g, sz) in enumerate([(pull1 + 0.02, -17, 1.5), (pull2 + 0.02, -14, 1.2), (pull3, -8, 0.95)], 1):
    s.layer(f"sword/gleam{i}", "blade", a, 0.3 if i == 3 else 0.14, g, size=sz, hard=0.8, ring=1.2, speed=2, chain=[HP(1200)], bus="weapons", priority=5, fade=(0, 0.03), why="the light on the blade")
s.layer("sword/swell", "blade", pull3, 0.285, [[0, -16], [0.28, 1]], size=1.6, hard=0.9, ring=2, speed=1, chain=[{"fx": "reverse"}, HP(900)], bus="weapons", fade=(0.05, 0.006),
        why="steel played backwards: it leans toward you")
s.layer("sword/weight", "sub", pull3, 0.28, -16, size=3, pitch=46, turn=0.15, rough=0.2, bus="weapons", fade=(0, 0.05), why="one push in the chest while he holds")
s.hush(cut1 - 0.047, 0.045, depth=-70)

# ---- 5. four cuts: a wave, steel on stone, a live edge, a razor
s.layer("cut1/wave", "whoosh", cut1 - 0.03, 0.42, 0, pan=[[0, -0.7], [0.2, 0.7]], size=5, speed=2.2, peak=0.18, edge=0.35, chain=[LP(3200)], bus="weapons", why="a crescent as wide as the sky")
s.layer("cut1/snap", "crack", cut1, 0.12, -3, size=3, hard=0.9, bright=0.3, chain=[LP(3500)], bus="weapons", why="it opens")
s.layer("cut1/low", "sub", cut1, 0.3, -2, size=4, pitch=64, turn=0.8, bus="weapons", fade=(0, 0.1), why="the big one has weight")
s.layer("cut1/steel", "blade", cut1, 0.4, -18, size=5, hard=0.6, ring=0.5, speed=2, bus="weapons", fade=(0, 0.15), why="long heavy steel")

s.layer("cut2/swing", "whoosh", cut2 - 0.09, 0.22, -5, pan=[[0, -0.6], [0.2, 0.3]], size=1.5, speed=3.5, peak=0.5, edge=0.75, chain=[HP(400)], bus="weapons", why="down from the left")
s.layer("cut2/steel", "blade", cut2, 0.22, -6, size=1.1, hard=1, ring=0.1, speed=5, chain=[HP(700), {"fx": "distort", "drive": 10, "blend": 0.5}], bus="weapons", fade=(0, 0.1), why="plain hard steel")
s.layer("cut2/floor", "strike", cut2 + 0.01, 0.12, -13, material="stone", size=1.4, hard=0.6, ring=0.1, bus="weapons", pan=0.25, why="its tip bites the floor")
s.layer("cut2/snap", "crack", cut2, 0.1, -6, size=1, hard=1, bright=0.7, chain=[HP(400)], bus="weapons", why="the bite")

s.layer("cut2/body", "boom", cut2, 0.16, -7, size=1.6, hard=1, bright=0.3, rough=0.4, chain=[HP(110), LP(1200)], bus="weapons", fade=(0, 0.08), why="there is still an arm behind it")

s.layer("cut3/swing", "whoosh", cut3 - 0.06, 0.15, -4, pan=[[0, 0.7], [0.12, -0.6]], size=0.7, speed=5, peak=0.45, edge=0.9, chain=[HP(900)], bus="weapons", why="up right to low left, faster")
s.layer("cut3/arc", "zap", cut3, 0.14, -7, size=0.6, power=1.0, bright=1.0, chain=[HP(1400)], bus="weapons", pan=-0.2, fade=(0, 0.06), why="a dry live edge")
s.layer("cut3/steel", "blade", cut3, 0.16, -10, size=0.7, hard=1.0, ring=0.14, speed=6, chain=[HP(1500)], bus="weapons", fade=(0, 0.06), why="shorter steel")

s.layer("cut3/body", "boom", cut3, 0.09, -11, size=0.8, hard=1, bright=0.4, chain=[HP(250), LP(1800)], bus="weapons", fade=(0, 0.05), why="only a knock of weight is left")

s.layer("cut4/air", "whoosh", cut4 - 0.03, 0.08, -8, size=0.25, speed=8, peak=0.5, edge=1.0, chain=[HP(3000)], bus="weapons", why="nearly no air left in it")
s.layer("cut4/razor", "blade", cut4 - 0.005, 0.42, -6, size=0.33, hard=1.0, ring=0.45, speed=6, chain=[HP(2500)], bus="weapons", fade=(0, 0.2), why="a razor: only an edge")
s.layer("cut4/snap", "crack", cut4, 0.05, -7, size=0.3, hard=1.0, bright=1.0, chain=[HP(2500)], bus="weapons", why="the sharpest instant of all")

# the cuts hang in the air, the pressure grows, and is cut off
s.layer("hang/pieces", "rubble", 3.74, 0.36, -18, material="stone", size=0.4, rate=14, hard=0.8, bus="destruction", why="chips drifting off the cuts")
s.layer("hang/pull", "suck", 3.72, 0.39, -7, size=5, power=1.3, bright=0.5, chain=[HP(60)], bus="abilities", why="the world is pulled tight")

# ---- 6. black and white: nothing. One click.
s.hush(grey, 0.44, depth=-80)
s.layer("home/steel", "strike", click, 0.09, -19, material="steel", size=0.16, hard=0.7, ring=0.06, bus="weapons", priority=5, send=0, why="the guard meets the scabbard")
s.layer("home/wood", "click", click, 0.05, -19, material="wood", size=0.6, hard=0.8, bright=0.4, bus="weapons", priority=5, send=0, why="and is home")
s.hush(click + 0.09, gold - click - 0.095, depth=-80)

# ---- 7. gold: the loudest thing there is
s.layer("gold/snap", "crack", gold, 0.3, 1, size=5, hard=1, bright=0.8, bus="impacts", priority=5, why="the first instant")
s.layer("gold/snapL", "crack", gold + 0.021, 0.25, -5, size=3, hard=1, bright=0.9, pan=-0.9, bus="impacts", why="it splits to the left")
s.layer("gold/snapR", "crack", gold + 0.043, 0.25, -5, size=3.6, hard=1, bright=0.8, pan=0.9, bus="impacts", why="and to the right")
s.layer("gold/sky", "zap", gold, 0.3, [[0, -3], [0.1, -5], [0.3, -20]], size=7, power=2.5, bright=0.8, bus="impacts", fade=(0, 0.15), why="the sky splits")
s.layer("gold/shear", "hiss", gold, 0.42, [[0, 1], [0.15, -2], [0.42, -16]], slope=0, chain=[{"fx": "bandpass", "hz": [[0, 9500], [0.34, 900, "exp"]], "q": 2.2}, {"fx": "distort", "drive": 12}], bus="impacts", priority=5, fade=(0.001, 0.15), why="the edge itself, from the sky to the floor")
s.layer("gold/shards", "shatter", gold + 0.05, 0.55, -11, material="crystal", size=7, count=260, hard=1, ring=0.25, chain=[HP(3500), {"fx": "width", "amount": 1.8}], bus="abilities", fade=(0, 0.25), why="the pink cuts burst")
s.layer("gold/body", "boom", gold, 1.2, [[0, 2], [0.24, 1], [0.42, -9], [1.2, -28]], size=10, hard=1, bright=0.55, rough=0.6, chain=[{"fx": "saturate", "drive": 8}], bus="impacts", priority=5, fade=(0, 0.4), why="the weight of it")
s.layer("gold/drop", "sub", gold + 0.01, 1.0, [[0, 0], [0.3, -2], [0.45, -9], [1.0, -20]], size=9, pitch=72, turn=1.3, rough=0.7, bus="impacts", fade=(0, 0.3), why="the floor of the world")
s.layer("gold/wave", "shockwave", gold + 0.04, 0.7, -9, size=9, bright=0.4, bus="impacts", fade=(0, 0.4), why="air pushed out over the water")
s.layer("gold/blast", "hiss", gold + 0.005, 0.6, [[0, -6], [0.12, -7], [0.42, -18], [0.6, -30]], slope=-3, chain=[{"fx": "lowpass", "hz": [[0, 12000], [0.7, 700, "exp"]]}, HP(180), {"fx": "width", "amount": 1.8}], bus="impacts", fade=(0.001, 0.2), why="all the air in the place, thrown at you")
s.layer("pillar/light", "beam", gold + 0.15, 1.05, [[0, -2], [0.6, -4], [1.05, -12]], mood="fire", size=5, rough=0.8, chain=[HP(5000)], bus="abilities", fade=(0.05, 0.1), why="the blade of light burns where it stands")
s.layer("pillar/out", "blink", 5.92, 0.16, -13, mood="fire", size=1.5, turn=-2, chain=[HP(2500)], bus="abilities", why="and goes out")
s.climax(gold, lift=7)

# ---- 8. the ground rips open
s.layer("rip/snap", "crack", rip, 0.16, -9, pan=-0.6, size=4, hard=1, bright=0.4, chain=[LP(4500)], bus="destruction", priority=5, fade=(0, 0.08), why="the floor lets go")
# five breaks, uneven, left to right. Crushing stone, not snaps in a row: those are heard as gunfire
for i, (t, p, g, sec, z) in enumerate([(rip + 0.01, -0.6, 0, 0.17, 8), (5.42, -0.3, -4, 0.15, 7), (5.63, 0.05, -2, 0.13, 8), (5.80, 0.4, -5, 0.18, 6), (5.99, 0.6, -6, 0.07, 6)], 1):
    s.layer(f"rip/break{i}", "fracture", t, sec, [[0, g - 3], [0.04, g], [sec * 1.5, g - 14]], pan=p, material="ice", size=z, rate=[[0, 110], [sec, 45]], rough=1.0, chain=[SLOW(0.65), LP(3600)], bus="destruction", priority=5, fade=(0.012, 0.05),
            why="the crack tears on, one stretch after another")
    if g > -5:
        s.layer(f"rip/slab{i}", "boom", t, 0.24, g - 3, pan=p * 0.6, size=3.5, hard=0.5, bright=0.15, rough=0.7, chain=[HP(60)], bus="destruction", fade=(0.004, 0.14), why="a slab drops")
s.layer("rip/grind", "fracture", rip, 0.45, [[0, -10], [0.5, -9], [0.9, -5]], material="stone", size=8, rate=[[0, 30], [0.45, 90]], rough=1.0, chain=[SLOW(0.5), HP(200), LP(2400)], bus="destruction", fade=(0.03, 0.05), why="stone grinding, more and more, until the slabs give")
s.layer("rip/ground", "rumble", rip, 0.95, -13, size=8, rough=0.8, rate=9, chain=[HP(45), LP(130)], bus="destruction", fade=(0.05, 0.25), why="the ground under everything")
s.layer("heave/thud", "boom", heave, 0.5, [[0, -3], [0.12, -6], [0.5, -26]], size=6, hard=0.4, bright=0.15, rough=0.6, bus="destruction", priority=5, fade=(0, 0.3), why="the slabs are pushed up")
s.layer("heave/crush", "fracture", heave, 0.22, [[0, -6], [0.03, -4], [0.4, -18]], material="ice", size=8, rate=90, rough=1, chain=[SLOW(0.5), LP(3600)], bus="destruction", fade=(0, 0.2), why="stone against stone")
s.layer("heave/sub", "sub", heave, 0.3, -12, size=4, pitch=62, turn=0.7, bus="destruction", fade=(0, 0.2), why="its weight")

s.whoosh(5.77, size=3.5, speed=2, gain=-5, pan=0.8, name="pass1")     # the black boulder, right past the camera
s.whoosh(5.95, size=1.2, speed=2.6, gain=1, pan=-0.95, name="pass2")   # a slab, out at the lower left

# ---- 9. stones come down, fewer and fewer, never evenly: an even row is a drum
def stone(n, t, pan, size, gain):
    k = dict(pan=pan, bus="destruction")
    s.layer(f"stone{n}/knock", "strike", t, 0.2, gain, material="stone", size=size, hard=0.35, ring=0.16, chain=[{"fx": "transient", "punch": -8, "body": 3}, {"fx": "limit", "ceiling": -9, "release": 0.03}], priority=4, why="a stone lands", **k)
    s.layer(f"stone{n}/crunch", "rubble", t + 0.06, 0.2 + 0.08 * size, [[0, gain - 9], [0.06, gain - 4], [0.2 + 0.1 * size, gain - 14]], material="stone", size=size * 0.7, rate=[[0, 26], [0.2 + 0.08 * size, 5]], hard=0.6, chain=[SLOW(0.8), LP(5000)], fade=(0, 0.08), why="breaks and tumbles", **k)
    if size > 1.6:
        s.layer(f"stone{n}/weight", "boom", t, 0.22, gain, size=0.8 + size * 0.5, hard=0.8, bright=0.2, rough=0.9, chain=[HP(60)], fade=(0, 0.12), why="and is heavy", **k)

stone(1, 6.38, -0.65, 2.0, -5)
stone(2, 6.68, 0.55, 1.2, -8)
stone(4, 6.97, 0.15, 4.0, 0)        # the big slab that fell through the picture
stone(5, 7.13, -0.5, 1.2, -9)
stone(6, 7.40, 0.6, 1.8, -6)
stone(7, 7.64, -0.75, 0.9, -10)
stone(8, 7.88, 0.35, 0.7, -12)

# ---- 10. alone
s.layer("alone/wind", "wind", 6.4, 2.6, [[0, -30], [0.9, -14], [1.5, -5], [2.0, -4], [2.6, -8]], speed=0.8, gust=0.35, howl=0.5, bright=0.3,
        chain=[{"fx": "highpass", "hz": [[0, 200], [1.6, 220], [2.6, 420]]}, {"fx": "width", "amount": 1.8}], bus="ambience", fade=(0.4, 0.22), why="only wind is left")
s.layer("last/stone", "strike", last, 0.15, -15, pan=0.6, material="stone", size=0.5, hard=0.6, ring=0.12, bus="destruction", why="one last stone, right beside him")
s.layer("last/echo", "strike", last + 0.27, 0.15, -23, pan=-0.7, material="stone", size=0.5, hard=0.4, ring=0.12, bus="destruction", chain=[LP(2200), {"fx": "echo", "time": 0.21, "feedback": 0.4, "wet": 0.6, "dark": 1500}], why="it comes back from far away; nobody else answers")
s.layer("last/coat", "flap", 8.42, 0.4, -24, pan=0.5, size=2.0, rate=3, bus="movement", fade=(0.08, 0.22), why="his coat moves in the wind")

s.save()
