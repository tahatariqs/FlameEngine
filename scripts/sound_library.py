"""Builds the sounds that come with Flame Audio: python scripts/sound_library.py [names]. Each entry is a script a person could have
written with the same blocks they have, with the reasons behind it; the previews, pictures and numbers come out of the engine."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# name: (title, category, tags, what it is, use it for, direction, decisions, mistakes, try, seconds, space, script)
E = {}


def entry(name, title, category, tags, about, use, direction, why, mistakes, change, seconds, space, script, **more):
    E[name] = dict(name=name, title=title, category=category, tags=tags.split(), about=about, use=use, direction=direction, why=why, mistakes=mistakes, change=change, seconds=seconds, space=space, script=script.strip("\n"), more=more)


entry("light-impact", "Light impact", "impacts", "hit small melee combat quick jab", "A quick clean hit that can be heard a hundred times.", "Basic attacks, light melee, small objects hitting something.",
      "Tight and dry. The snap does the talking; the body is over before the next swing.", ["All of it is over in half a second, so a combo stays readable.", "No sub: small hits without deep bass leave room for the heavy one that ends the combo."],
      ["Making every light hit as big as the finisher. Then the finisher is nothing.", "One single take. Export four."], ["heavier=0.4 for the third hit of a combo", "mood on the punch for an element"], 0.7, "tight", '''
s.punch(0.06, power=0.75, size=1.0)
s.layer("snap", "crack", 0.06, 0.12, -9, size=0.35, bright=0.85, why="the edge of it, so it is heard on a phone", bus="impacts")
s.layer("sleeve", "cloth", 0.0, 0.3, -16, size=0.5, speed=2.5, peak=0.35, why="the arm", bus="movement")
s.layer("grit", "rubble", 0.08, 0.35, -17, material="dirt", size=0.3, rate=[[0, 60], [0.3, 3]], why="a little dust off the sleeve", bus="destruction")
''')
entry("heavy-punch", "Heavy punch", "impacts", "punch fist kick uppercut finisher melee anime fight hit hard combo", "One blow that ends a fight: the arm, a blink of nothing, skin, ribs, weight.", "The last hit of a combo, a charged punch, a boss's fist.",
      "A person is hit, not a drum. It has to be soft and hard at once, and over before the echo.", ["Two edges, 0.07 s apart: the first is the body, the second goes on through it. That is what reads as huge.", "Four hundredths of a second of silence before it cost nothing.", "Most of it sits between 300 Hz and 2 kHz, so a phone plays it too."],
      ["Adding an explosion for more power. Then it is an explosion.", "Playing it for every hit. Use light-impact until the last one."], ["power=1 for a clean ordinary hit", "mood=\"fire\" for a burning fist", "raw-punch is its second version", "into=\"steel\" when it lands on armour"], 1.5, "outdoor", '''
hit = s.event("hit", 0.25)
s.punch(hit, power=2.4, size=1.3)
s.hush(hit - 0.035, 0.035, depth=-14)
s.climax(hit)
''')
entry("raw-punch", "Raw punch", "impacts", "punch fist hit fight flesh body real close melee", "A real blow, close up: skin first, weight behind it.", "Another hit in the same combo as heavy-punch, a street fight, anything that should feel less like a film.",
      "A recorded blow stands in front and what Flame makes gives it weight.", ["A second recording lies right on the first, lower and wider: one alone is a slap.", "It is heavy-punch with lead=True, so the two belong together in one fight."],
      ["Playing only this one. Mix the two and no hit sounds like the last."], ["power=1 for an ordinary hit", "s.level(\"punch/lead\", 3) for even more of the real one"], 1.4, "outdoor", '''
hit = s.event("hit", 0.25)
s.punch(hit, power=1.8, lead=True)
s.hush(hit - 0.035, 0.035, depth=-14)
s.climax(hit)
''')
entry("through-the-wall", "Through the wall", "impacts", "slam thrown body wall crash concrete fight smash", "Somebody is hit so hard that they leave through the wall.", "Knockback into a building, a boss throwing a player.",
      "The blow is short. The wall is the star, and it takes three seconds to finish.", ["The punch is held 5 dB back: the wall has to win.", "Pieces go on landing long after, each its own, never an even stream.", "The body comes down on the far side, small and late."],
      ["An explosion where the wall is. A wall cracks, lets go and falls.", "Leaving out the body at the end."], ["into=\"wood\" for a crate or a door", "through=False when they stop there"], 4.2, "corridor", '''
hit = s.event("hit", 0.25)
wall = s.event("wall", 0.75)
s.punch(hit, power=1.4, gain=-5)
s.whoosh(wall - 0.12, size=2, speed=2.2, gain=-9)
s.slam(wall, into="concrete", power=1.8, through=True)
s.bodyfall(wall + 1.15, floor="concrete", gain=-9)
s.climax(wall)
''')
entry("sword-clash", "Sword clash", "weapons", "clash parry block swords steel duel katana metal", "Two blades meet, grate along each other, and part.", "Parries, blocks, two fighters who are equally strong.",
      "Steel, not bells: a hard bite, two pitches that disagree, and grit.", ["The two blades ring in different pitches and beat against each other. One pitch is a triangle.", "The arms behind it are quiet and low, and make it a fight instead of cutlery."],
      ["A long clean ring on every parry.", "Three the same in a row: change power, side and slide."], ["power=0.5 for a light parry", "slide=0.9 when they grate all the way down", "add bind(...) when neither gives way"], 1.8, "outdoor", '''
hit = s.event("hit", 0.3)
s.whoosh(hit - 0.04, size=1.2, speed=2.6, gain=-10, pan=-0.3)
s.clash(hit, power=1.3, slide=0.4)
s.climax(hit)
''')
entry("energy-blast", "Energy blast", "abilities", "energy blast ki beam cannon shot anime ultimate laser power release hands", "Power gathered in two hands, a breath, and all of it gone at once.", "An anime energy attack, a mech's cannon, an ultimate.",
      "The ear has to follow something: one torn voice that falls as the blast flies away.", ["It gathers for half a second and stops dead a blink before it leaves.", "A voice you can follow falls out of it, over a chopped beam with teeth. Noise alone is wind, and forty voices are fog.", "It moves to one side as it goes, so it has gone somewhere."],
      ["A steady hum for the blast: it is heard as a machine.", "No kick at the start. The hands have to take it."], ["mood=\"fire\", \"dark\" or \"holy\"", "charge=0 when the game has its own charging sound", "end it with explosion(...) where it lands"], 2.6, "outdoor", '''
hit = s.event("hit", 0.78)
s.energy_blast(hit, mood="tech", size=7, charge=0.75)
s.take("energy-blast", 9)
s.hush(hit - 0.09, 0.09)
s.climax(hit)
''')
entry("arc-blast", "Arc blast", "abilities", "energy blast electric arcs current sparks shot anime laser", "The energy blast with real current jumping in it.", "A second energy attack next to energy-blast, a tesla cannon, an electric hero.",
      "The same falling voice, with recorded arcs over it and a recorded blast under it.", ["The arcs are real sparks, and strongest at the start: they say how much was let go.", "It is energy_blast with lead=True, so it sits next to the other one."],
      ["Arcs all the way through: they have to die before the voice does."], ["mood=\"electric\" for lightning in the hands"], 2.4, "outdoor", '''
hit = s.event("hit", 0.6)
s.energy_blast(hit, mood="tech", size=6, lead=True)
s.climax(hit)
''')
entry("heavy-impact", "Heavy impact", "impacts", "hit slam stone ground boss landing weight", "Stone hit so hard that the floor gives.", "Ground slams, a boss landing, the last hit of a combo.",
      "A short breath in, then snap, body and floor in one instant, and stones landing for a second and a half.",
      ["The air is pulled in for 0.18 s before the hit. The ear leans forward, and the hit seems twice as heavy.", "The body steps back after 0.4 s so the stones can be heard. Weight is what falls afterwards, not how loud the first moment is.", "Three pitch ranges with one job each: snap above 2 kHz, body around 300 Hz, floor under 80 Hz."],
      ["Turning up the bass for more weight. On a phone nothing changes; lengthen the tail and add pieces instead.", "No silence before it."], ["bigger=0.6 heavier=0.4 for a giant", "colder=0.6 sharper=0.5 with material=\"ice\" for a frozen slam", "material=\"metal\" for a hammer on armour"], 2.8, "outdoor", '''
hit = s.event("hit", 0.35)
s.layer("breath", "suck", hit - 0.2, 0.2, -14, size=4, why="air pulled in before it", bus="movement")
s.hush(hit - 0.05, 0.05)
s.impact(hit, size=6, material="stone", power=1.3)
s.crumble(hit + 0.15, 1.7, size=5, gain=-7)
''')
entry("cinematic-explosion", "Cinematic explosion", "explosions", "blast fire boom big trailer destruction", "A film explosion: silence, a crack, two bodies of fire, stones coming down.", "The one big moment of a scene. Buildings, rockets, final blasts.",
      "Everything stops for a moment first. Then a hard white front, a darker second blast behind it, and a long quiet aftermath.",
      ["The second, deeper blast comes 0.09 s after the first. Two edges read as size; one edge reads as a drum.", "The hush before it costs nothing and does more than 6 dB.", "Stones land after the blast has stepped back."],
      ["Using it for every explosion in the game. It is a climax; use magical-explosion or heavy-impact for the rest.", "Distortion over the whole thing: it gets smaller, not bigger."], ["farther=0.8 for one behind the hill", "fire=False and a mood for a spell"], 4.8, "outdoor", '''
hit = s.event("hit", 0.4)
s.layer("breath", "suck", "hit-0.38", 0.28, -10, size=6, why="the air goes first")
s.hush(hit - 0.1, 0.1)
s.explosion(hit, size=8, debris="concrete")
s.debris(hit + 0.9, 1.9, size=4, gain=-11)
s.climax(hit)
''', loudness=-13.5, phones=0.9)
entry("raw-explosion", "Raw explosion", "explosions", "blast bomb grenade mine real war dynamite", "A recorded blast in front, the land answering, stones coming down.", "Bombs, mines and rockets in a game that should feel real, or a second explosion next to the cinematic one.",
      "Less fire and drama than cinematic-explosion, more open air.", ["Two recordings, one slower and deeper inside the other: that is its size.", "It dies away from the first moment. A blast that stays level is wind."],
      ["Three of them in a row from the same take: s.take(\"explosion\", 2)."], ["size=3 for a grenade", "farther=0.6 for one behind the houses"], 5.0, "outdoor", '''
hit = s.event("hit", 0.3)
s.layer("breath", "suck", "hit-0.28", 0.24, -10, size=6, why="the air goes first")
s.explosion(hit, size=6, lead=True)
s.debris(hit + 0.7, 2.4, size=4, gain=-8, lead=True)
s.climax(hit)
''')
entry("magical-explosion", "Magical explosion", "explosions", "spell burst holy arcane mage ultimate", "A blast of light instead of fire: it blooms, rings and falls as glitter.", "The end of a spell, a mage's ultimate, a star bursting.",
      "Rising and bright where a real explosion is dark and falling.", ["No smoke, no fire crackle: the body is a chord that opens.", "The glitter starts late, so the blast itself stays clean.", "A real impact, quiet, sits under it. Magic without any weight sounds like a menu."],
      ["Too many bells. Past a point it turns into a music box.", "Leaving out the low end altogether."], ["mood=\"dark\" and darker=0.5 for a curse", "mood=\"ice\" for a frost nova"], 3.4, "hall", '''
blast = s.event("blast", 0.5)
s.charge(0.0, blast, mood="arcane", size=4, gain=-8)
s.burst(blast, mood="arcane", size=6, power=1.4)
s.impact(blast, size=4, debris=False, gain=-7)
s.whoosh(blast + 0.12, size=5, speed=1.2, gain=-9)
s.sparkle(blast + 0.35, 2.0, turn=-0.5, ring=0.5, gain=-10)
''')
entry("charge-up", "Charge up", "abilities", "charging windup gather power build tension", "Power being pulled together until it can hardly be held.", "Held abilities, a beam warming up, a boss about to do something terrible.",
      "It must never stand still: pitch, speed and brightness all climb, each a little faster than before.", ["It ends in silence. What you play at 1.9 s is what this was for.", "Sparks and stones join only in the second half, so there is somewhere to go."],
      ["Full strength from the first moment. Then nothing builds.", "Letting it run into the hit without the gap."], ["mood=\"holy\" brighter=0.4", "Play charge-release right at the event called ready"], 2.0, "outdoor", '''
ready = s.event("ready", 1.9)
s.charge(0.0, ready, mood="electric", size=5, power=1.3, hush=0.1)
s.electricity(0.8, 1.0, power=1.2, size=1.2, rate=[[0, 6], [1.0, 34]], gain=-10)
s.layer("stones", "rubble", 0.9, 0.95, [[0, -30], [0.95, -14]], material="stone", size=0.5, rate=[[0, 4], [0.95, 30]], why="pebbles begin to lift", bus="destruction")
''')
entry("charge-release", "Release", "abilities", "release fire shoot let go", "The held power let go in one instant.", "The moment after charge-up: a beam fires, a bow lets go, a fist opens.",
      "All edge at the front, all air behind.", ["It starts at full strength in under two milliseconds; the charge has already done the building.", "The tail is wide and airy, so whatever it hits still has room."], ["A swell at the front. The charge was the swell."], ["mood to match the charge", "longer=0.6 for a beam"], 1.8, "outdoor", '''
s.burst(0.05, mood="electric", size=5, power=1.5)
s.punch(0.05, power=1.8, size=2.2, gain=-3)
s.whoosh(0.2, size=4, speed=2.2, gain=-5)
s.layer("after", "arc", 0.25, 0.9, -15, rate=[[0, 24], [0.9, 2]], size=0.8, why="what is left crawls away")
''')
entry("sword-swing", "Sword swing", "weapons", "blade slash cut katana swoosh", "A heavy blade through air: low shove, torn middle and thin edge rise and fall as one, and the steel sings after it.", "Sword attacks that miss, or the first half of ones that land.",
      "Everything rides on one curve, the speed of the blade: pitch and level climb together, are full for an instant, and fall.", ["The steel is a whole edge of close tones that light up from low to high, never one or two clean notes: those are a bell."], ["Air alone, however real: without the low shove it is a stick, without steel it is a rope."], ["size=3 for a greatsword", "cuts=4 for a flurry", "light-slash is the quick one: light, light, heavy makes a combo"], 1.2, "outdoor", '''
hit = s.event("hit", 0.22)
s.slash(hit, size=2.2)
s.climax(hit)
''')
entry("light-slash", "Light slash", "weapons", "blade sword quick fast dagger knife katana cut swoosh combo", "A quick, light blade: more air and edge, less weight.", "The first cuts of a combo, daggers, a fast fighter. sword-swing is the heavy one that ends it.",
      "A recorded swing stands in front and Flame's own blade lies under it.", ["The low shove steps back 5 dB. That is what makes it light.", "Real steel answers quietly behind it."],
      ["A whole combo of the same one: vary size a little, and end on the heavy swing."], ["size=1.2 for a dagger", "into=\"flesh\" when it lands"], 1.4, "outdoor", '''
hit = s.event("hit", 0.3)
s.slash(hit, size=2, light=True)
s.climax(hit)
''')
entry("divine-weapon", "Divine weapon impact", "weapons", "holy sword spear judgement crownfall gold heaven bell", "A weapon the size of a tower falls out of heaven and the ground rings with it.", "A summoned blade landing, a judgement skill, a boss's opening strike.",
      "Holy is a chord, heavy is a floor. Both land in the same instant, then the chord stays and the floor falls away.", ["It is heard falling for a second. Fear needs time.", "The bell is tuned to the chord of the blast, so the ring sounds like part of the hit.", "Gold needs highs: glitter falls long after the stones have stopped."],
      ["A church bell alone. Without the crack and the floor it is a clock.", "Choir pads: they turn a hit into music."], ["mood=\"dark\" for a cursed blade", "bigger=0.5 longer=0.4"], 4.6, "cathedral", '''
land = s.event("land", 1.3)
s.fall(land, 1.2, size=6, metal=True, mood="holy", gain=-3)
s.hush(land - 0.1, 0.1)
s.impact(land, size=8, material="stone", mood="holy", power=1.4)
s.layer("land/bell", "strike", land + 0.01, 3.0, -9, material="bell", size=7, hard=0.6, ring=1.6, why="the weapon rings with the ground", bus="weapons")
s.sparkle(land + 0.7, 2.6, turn=-0.4, gain=-12)
''')
entry("lightning-strike", "Lightning strike", "electric", "thunder bolt storm shock zap", "A near strike: a rip, a crack, the sky rolling away.", "Storm spells, weather, a god losing patience.",
      "The rip before the crack is what makes it near.", ["The leader sizzles for 60 ms before the crack. It reads as the bolt finding its way down.", "The thunder comes from other sides than the crack; the sky is wide."], ["Only a crack: it becomes a whip.", "Only a rumble: it becomes a truck."], ["height=2500 for a far one", "size=5 mood on top for a divine bolt"], 3.6, "outdoor", '''
strike = s.event("strike", 0.2)
s.electricity(strike - 0.14, 0.14, power=1.6, size=1, rate=60, gain=-8)
s.lightning(strike, size=4, height=160)
s.debris(strike + 0.2, 1.0, material="stone", size=0.8, gain=-13)
''')
entry("electric-field", "Electric field", "electric", "electricity crackle loop shield tesla", "Current crawling over something, uneven and alive. It loops.", "Tesla coils, electric shields, a stunned enemy, a broken machine.",
      "A low hum that says it is on, sparks that say do not touch.", ["The sparks come in clusters with pauses. An even rate sounds like a machine gun.", "The hum is quiet; loud it would tire the player in ten seconds."], ["A steady buzz as the main part."], ["calmer=0.6 for something idle", "angrier=0.7 when it is about to blow"], 6.0, "tight", '''
s.layer("field/hum", "osc", 0, 6.0, -19, pitch=100, shape="saw", count=3, rough=0.004, chain=[{"fx": "bandpass", "hz": 420, "q": 0.7}], why="it is switched on")
s.electricity(0, 6.0, power=0.9, size=1.0, rate=[[0, 6], [0.9, 22], [1.4, 3], [2.6, 18], [3.1, 2], [4.2, 26], [4.8, 4], [6, 6]], gain=-3)
''', loop=True)
entry("teleport", "Teleport", "abilities", "blink vanish dash warp disappear", "Here, a tuck in the air, there.", "Blink, dash with invulnerability, an enemy that vanishes.",
      "A sound that folds in on itself and pops out again somewhere else.", ["The vanish runs backwards into the pop, so the ear follows the player across.", "The pop is small. A teleport is about being quick, not strong."], ["A long portal sound for a 0.1 s move."], ["mood=\"dark\" for a shadow step", "pan from one side to the other"], 1.2, "outdoor", '''
s.blink(0.3, mood="arcane", size=2)
s.layer("air", "suck", 0.05, 0.25, -13, size=2, pan=-0.4, why="the air closes where you were", bus="movement")
s.layer("pop", "punch", 0.31, 0.2, -10, size=0.8, power=0.6, pan=0.4, why="and opens where you are", bus="movement")
''')
entry("portal", "Portal", "abilities", "gate rift dimension open loop gateway", "A rift tears open, turns, and snaps shut.", "Portals, summoning gates, a rift that lets something in.",
      "Opening is an event, staying is a presence, closing is a relief.", ["While it is open it turns slowly, and never quite repeats.", "The snap at the end is dry and short: the world is whole again."], ["Making the middle as loud as the opening. Players stand next to it."], ["mood=\"holy\" warmer=0.4 for a friendly one", "stranger=0.7"], 5.0, "hall", '''
s.tear(0.15, 0.5, material="space", size=3, gain=-3)
s.portal(0.2, 4.2, mood="dark", size=5)
s.wind(0.5, 3.6, speed=0.9, howl=0.5, gain=-9)
''')
entry("black-hole", "Black hole", "cosmic", "gravity singularity space collapse event horizon ultimate", "Space bends, everything is swallowed, nothing at all for a moment, and then it all comes back.", "A gravity ultimate, a singularity, the end of a world.",
      "The loudest thing in it is the silence.", ["It pulls downward in pitch the whole time. Falling in sounds like falling.", "Stones pass on both sides, faster each time, and are cut off: they went in.", "The silence lasts 0.4 s. It feels like a mistake, and then the blast answers."],
      ["A constant deep hum. That is a car engine.", "Filling the silence with an echo."], ["No burst: leave it out and it stays closed", "bigger=0.5"], 6.4, "void", '''
hole, collapse, burst = s.event("hole", 0.1), s.event("collapse", 3.6), s.event("burst", 4.05)
s.black_hole(hole, collapse, burst, size=9)
for i, t in enumerate((1.2, 1.9, 2.45, 2.85, 3.15, 3.35)):
    s.whoosh(t, size=2.2 - 0.2 * i, speed=1.4 + 0.3 * i, pan=(-0.7, 0.7)[i % 2], gain=-9 + i, name="rock-by")
s.climax(burst)
''')
entry("shockwave", "Shockwave", "impacts", "ring wave pushback air force ground pound", "A wall of air running outward over the ground.", "Knockbacks, ground pounds, a parry that throws everyone back.",
      "It passes you. It is not a hit; it is what a hit does to the air.", ["Dust and small stones ride along behind the wave, a little later on the outside.", "The pitch drops as it goes: it is leaving."], ["A second big impact inside it. Put it on top of one instead."], ["bigger=0.6 for a boss", "mood on a burst underneath"], 2.0, "outdoor", '''
s.layer("wave", "boom", 0.05, 1.7, 0, size=6, why="the wall of air", bus="impacts")
s.layer("push", "punch", 0.05, 0.4, -5, size=3, power=1.4, why="where it began", bus="impacts")
s.whoosh(0.3, size=7, speed=1.3)
s.layer("dust", "rubble", 0.25, 1.4, -20, material="sand", size=0.4, rate=[[0, 40], [0.5, 60], [1.4, 3]], why="what it carries along", bus="destruction")
''')
entry("stone-destruction", "Stone destruction", "breaking", "wall collapse rubble building ruin debris", "A wall cracks, holds for a moment, and comes down.", "Destructible walls, ruins, pillars, a tower that falls.",
      "Three acts: a warning, the fall, the last stone.", ["A crack runs through it for half a second first. Players look up in time to see it fall.", "The stones come in rushes with gaps. Evenly spread knocks would be rain.", "The burst is over in 0.9 s and the rocks begin 0.3 s after the hit. Two long clouds of small pieces on top of each other are water.", "One last stone, late and alone, says it is over."],
      ["Starting with the crash.", "Hundreds of tiny clicks instead of a few big stones."], ["material=\"wood\" for a hut", "bigger=0.6 longer=0.4 for a tower"], 4.2, "outdoor", '''
s.layer("warning", "fracture", 0.05, 0.6, [[0, -14], [0.6, -5]], material="stone", size=3, rate=[[0, 5], [0.6, 60]], why="a crack runs up the wall", bus="destruction")
fall = s.event("fall", 0.7)
s.wall(fall, "stone", size=6, warning=0)
s.climax(fall)
s.layer("last", "strike", fall + 2.9, 0.4, -17, material="stone", size=1.2, hard=0.5, pan=0.5, why="the last stone", bus="destruction")
''')
entry("rock-smash", "Rock smash", "breaking", "rock wall stone concrete break crack smash rubble boulder", "A rock wall bursts: concrete cracking, then stone and grit pouring down.", "A wall or a boulder broken by one blow, next to stone-destruction when several break.",
      "Sharp and dry. The gritty top is what says rock.", ["Real concrete stands in front for the burst, real falling stone for the rest.", "Most of falling rock lies above 2.5 kHz. Without that it is heard as bubbles."],
      ["Two streams of stones equally loud: that is a stir, not a fall."], ["size=3 for a boulder", "seconds=4 for a cliff"], 4.0, "outdoor", '''
hit = s.event("hit", 0.25)
s.wall(hit, material="stone", size=5, lead=True)
s.climax(hit)
''')
entry("glass-break", "Glass break", "breaking", "window shatter crystal bottle fragile", "A pane goes, and the pieces keep falling.", "Windows, vials, crystals, a broken shield.",
      "Sharp for one instant, pretty for a second.", ["There is a dull thump under the crack: the frame. Without it glass has no size.", "The pieces get smaller and rarer toward the end."], ["Ringing pieces. Broken glass does not sing; that is a wind chime."], ["material=\"crystal\" for a magic shield", "smaller=0.6 for a bottle"], 2.4, "room", '''
s.shatter(0.05, "glass", size=2.6)
s.layer("frame", "strike", 0.05, 0.3, -11, material="wood", size=2.2, hard=0.6, why="the frame takes the hit", bus="destruction")
s.debris(0.5, 1.4, material="glass", size=0.6, gain=-11)
''')
entry("frost-nova", "Frost nova", "abilities", "ice frost freeze frozen cold spikes blast queen mage", "Cold is drawn together, lets go in one crack, and ice shoots up in a ring.", "Ice spells, a freeze, an ice boss striking the ground.",
      "Hard and dry like stone splitting, with glass only at the edges. It should feel brittle, not pretty.",
      ["The hit is a crack, not a chime: ice is stone that breaks like glass.", "The spikes come after the blast, one by one, so you hear it spread.", "The ice still ticks two seconds later. That is what makes it cold."],
      ["Nothing but high bells. That is glitter, not ice.", "A long echo on every spike: they run into one another."], ["bigger=0.6 heavier=0.4 for a boss", "Leave the charge out for a quick cast"], 4.0, "canyon", '''
blast = s.event("blast", 0.8)
s.charge(0.0, blast, mood="ice", size=3, gain=-7)
s.burst(blast, mood="ice", size=5, power=1.2, gain=-3)
s.impact(blast, size=4, material="ice", debris=False)
s.spikes(blast + 0.14, seconds=0.7, count=5, size=2.6, material="ice", gain=-4)
s.shatter(blast + 0.95, "ice", size=2.4, gain=-9, pan=0.3)
s.layer("settling", "fracture", blast + 1.3, 1.7, -19, material="ice", size=0.7, rate=[[0, 9], [1.6, 2]], why="it goes on ticking as it freezes through", bus="destruction")
''')
entry("debris-fall", "Falling debris", "breaking", "rubble rocks stones aftermath pieces", "What a blast threw up, coming down again.", "A second after any explosion, crater or slam.",
      "Big ones first, small ones long after, never in step.", ["It is a separate sound so the game can place it where the pieces land, and when."], ["Playing it together with the blast: nobody hears it."], ["material=\"metal\" for a car", "farther=0.5"], 3.0, "outdoor", '''
s.debris(0.05, 2.6, material="stone", size=2.4)
s.layer("thud", "strike", 0.35, 0.5, -8, material="stone", size=4, hard=0.4, pan=-0.4, why="the big one", bus="destruction")
s.layer("thud-2", "strike", 0.95, 0.5, -12, material="stone", size=2.6, hard=0.4, pan=0.5, why="another, farther off", bus="destruction")
''')
entry("wind-loop", "Wind", "nature", "air breeze ambience loop mountain", "Open air that breathes, with a howl far behind it. It loops.", "Cliffs, sky islands, deserts, the quiet before a boss.", "Slow, uneven, never in front.", ["Gusts are made of two uneven rhythms so the loop is hard to notice."], ["Loud wind. Players mute it."], ["speed=3 angrier=0.3 for a storm", "colder=0.6 for snow"], 16.0, "outdoor", '''
s.wind(0, 16, speed=1.4, howl=0.35)
''', loop=True)
entry("rain-loop", "Rain", "nature", "weather storm water ambience loop", "Steady rain close by, more of it farther off, water running somewhere.", "Rainy maps, sad endings, a city at night.", "Three distances: drops near you, a sheet behind them, a gutter.", ["Single near drops keep it from being noise."], ["One flat hiss for everything."], ["heavier=0.4 for a downpour", "Add far lightning from the storm block"], 16.0, "outdoor", '''
s.layer("sheet", "rain", 0, 16, -4, size=1.6, loop=True, why="rain on everything", bus="ambience")
s.layer("near", "drops", 0, 16, -13, size=0.7, rate=7, loop=True, why="drops close to you", bus="ambience")
s.layer("gutter", "stream", 0, 16, -19, size=0.5, loop=True, pan=0.5, why="water finding its way", bus="ambience")
''', loop=True)
entry("fire-loop", "Campfire", "nature", "flame burning torch crackle loop warm", "A fire that crackles close and breathes low. It loops.", "Torches, campfires, burning buildings when bigger.", "Warm, close, uneven.", ["Crackles come in groups, with a pop now and then."], ["Only hiss: that is a gas leak."], ["bigger=0.8 for a house on fire", "mood through an aura for magic fire"], 10.0, "outdoor", '''
s.fire(0, 10, size=1.4)
s.layer("pop", "crack", 3.4, 0.12, -15, size=0.3, bright=0.4, why="a knot in the wood", bus="ambience")
s.layer("pop-2", "crack", 7.9, 0.12, -18, size=0.25, bright=0.5, why="another", bus="ambience")
''', loop=True)
entry("water-impact", "Water impact", "water", "splash dive jump sea wave", "Something heavy hits deep water: a slap, a hollow boom, a column that falls back.", "Jumping in, cannonballs, a boss leaving the sea.", "Water is two events: it opens, and it closes.", ["The column lands half a second later. That gap is how big it was.", "The hollow boom is the air pocket closing. Small splashes do not have it."], ["A single burst of hiss."], ["crystal=0.3 for magic water", "smaller=0.7 for a person"], 3.0, "outdoor", '''
s.splash(0.06, size=5)
s.layer("pocket", "sub", 0.12, 0.7, -8, size=4, turn=0.5, why="the hollow closes", bus="water")
s.layer("lap", "stream", 0.9, 1.9, [[0, -24], [0.4, -16], [1.9, -34]], size=1.2, why="ripples running out", bus="water")
''')
entry("crystal-water", "Crystal water", "water", "magic water splash mystical glass shimmer enchanted", "A splash whose drops ring like glass before they land.", "Water magic, enchanted lakes, a sea dragon that is not quite of this world.", "Water first, crystal second. If you hear chimes, it is too much.",
      ["The crystal is under a third: the drops glint, the body stays wet.", "Glints are cut short. Left ringing, they become a melody."], ["crystal=1. It is a music box in a bathtub."], ["colder=0.4 for frozen spray", "Use s.breach(crystal=0.3) for something rising"], 2.6, "outdoor", '''
s.splash(0.06, size=4, crystal=0.32)
s.sparkle(0.35, 1.5, turn=-0.5, ring=0.25, gain=-15)
s.layer("glow", "aura", 0.1, 2.2, [[0, -30], [0.3, -20], [2.2, -40]], mood="water", size=3, why="light in the water")
''')
entry("underwater-ambience", "Under water", "water", "deep sea ocean submerged loop pressure bubbles", "Pressure in the ears, bubbles going up, something very large very far away. It loops.", "Swimming, sunken temples, the moment the camera goes under.", "Dull and close, with one thing far away.",
      ["Almost nothing above 900 Hz: that is what makes it wet.", "The call comes once. Twice would be an animal; once is a question."], ["Splashes. There are none down there."], ["darker=0.5 for the deep"], 18.0, "tight", '''
s.underwater(0, 18, size=3)
s.layer("call", "osc", 8.0, 2.8, -24, pitch=[[0, 74], [1.3, 118, "smooth"], [2.8, 46, "smooth"]], count=4, rough=0.006, send=1.3, fade=(0.8, 1.0), pan=0.5, why="something very large, very far", bus="ambience")
''', loop=True)
entry("mechanism", "Mechanism", "mechanical", "machine gears door lever clockwork lock", "A lever, gears that catch, a heavy lock falling home.", "Doors, elevators, traps, a vault, a puzzle solved.", "Cause, movement, result.", ["It ends on the heaviest sound. A machine is only satisfying when it arrives."], ["Endless whirring with no end."], ["bigger=0.7 for a gate", "material wood for a mill"], 2.6, "hall", '''
s.layer("lever", "strike", 0.08, 0.4, -5, material="armor", size=0.8, hard=0.7, ring=0.6, why="somebody pulls it", bus="impacts")
s.clock(0.3, 1.5, rate=7, size=2, gain=-5)
s.layer("motor", "motor", 0.3, 1.5, -15, pitch=[[0, 80], [0.4, 190], [1.5, 150]], size=1.5, why="something heavy turns", bus="impacts")
s.layer("bolt", "scrape", 1.72, 0.16, -8, material="metal", size=1.5, speed=3, why="the bolt runs home", bus="impacts")
s.impact(1.88, size=2.5, material="armor", debris=False, name="lock")
''')
entry("race-car", "Race car", "vehicles", "racing engine kart drive drift skid nitro speed turbo exhaust", "Off the line, up through the gears, a drift, a bang from the exhaust, then the nitro lights.", "Racing games and car clips; take single lines out of it for single sounds.", "The engine tells the story and never stands still. Everything else happens in the gaps it leaves.",
      ["Each gear change is a hole of a tenth of a second. Without it the car is a siren.", "The tyres scream only while the driver is off the gas, so both can be heard.", "The nitro is the one big moment. The exhaust bangs before it are small on purpose."],
      ["Holding one speed for seconds. Anything steady turns into a lorry, or a boat.", "Tyres all the time."], ["cylinders=8, size=1.8 for a muscle car", "redline=12000, size=0.4, turbo=0 for a motorbike", "In a game use an engine in sounds/game.json instead: it follows the real car"], 8.0, "outdoor", '''
drift, nitro = s.event("drift", 3.9), s.event("nitro", 5.6)
s.drive(0, 8, speed=[[0, 0.02], [1.3, 0.34], [2.6, 0.62], [3.8, 0.84], [4.9, 0.5], [5.55, 0.62], [7.2, 0.97], [8, 1]], turbo=0.9, gain=[[0, -9], [1.2, -5], [3.8, -3], [5.5, -5], [5.8, 0], [8, 0]])
s.climax(nitro, lead=3)
s.skid(drift, 1.2, gain=-3, pan=[[0, -0.5], [1.2, 0.5]])
s.backfire(drift + 0.05, 3, gain=-5)
s.nitro(nitro, 2.3, gain=3)
s.whoosh(7.2, size=4, speed=2.4, gain=-3, pan=0.7)
''')
entry("car-door", "Car door", "vehicles", "car door open close supercar sports thud latch getting in enter exit seat", "Handle, latch, the seal lets go; then it falls shut, heavy and dull.", "Getting in and out of a car. Two files: take one line each.", "An expensive door is dull and over at once. A cheap one rattles.",
      ["`at` is when the latch goes, so put it on the frame where the door starts to move, and for closing on the frame where it meets the car.", "A real door in front, a made thud under it for the weight."],
      ["A ringing metal bang. That is a bin, or a car from 1970: size=0.7 if you want that one."], ["size=1.8 for a heavy limousine or an armoured van", "gain=-6 on the closing one for a thief"], 2.6, "outdoor", '''
s.car_door(0.3, kind="open")
s.car_door(1.6, kind="close")
''')
entry("supercar-start", "Supercar starts", "vehicles", "car engine start ignition supercar sports v10 v8 idle starter key garage", "The starter labours, it catches with a bark, howls once and settles.", "Turning on a fast car: a garage, a getaway, choosing a car in a menu.", "The bark is the moment. The idle after it is a promise.",
      ["The starter turns for 0.7 s before it catches. Without the wait it is a switch, not an engine.", "The engine is a real one, driven by numbers: Flame plays its recording at whatever speed the script asks for."],
      ["Going straight into the drive. Let it idle for a second."], ["cylinders=8 for a raw one", "cylinders=4, lead=False for an ordinary car", "In a game give the engine \"lead\": true in sounds/game.json; it brings this start with it"], 4.0, "outdoor", '''
s.start_engine(0.1, seconds=3.9, cylinders=10, turbo=0, idle=1000, size=1.2, lead=True)
''')
entry("supercar-pass", "A supercar races past", "vehicles", "car supercar sports pass passing flyby by past race chase street doppler v8 v10 traffic", "It climbs from far away, screams beside you, drops in pitch and is gone, with one gear change behind it.", "A car that goes past the camera or the player: a race, a chase, the first shot of a trailer.", "The drop is the whole sound. Everything before it only promises it.",
      ["Far away only the low part arrives. The top opens in the last third of a second, and that is what makes it close.", "The next gear goes in just after it has gone by, so the ear follows it down the road."],
      ["A steady engine that only gets louder and quieter. That is a fly."], ["speed=30 for a street, 90 for a race track", "near=2 at the kerb, near=15 from a balcony", "cylinders=8 for a raw one"], 5.0, "outdoor", '''
s.car_pass(2.3, speed=60, near=6, seconds=4.4, cylinders=10)
''')
entry("supercar-getaway", "Get in and drive off", "vehicles", "car supercar sports drive engine rev gears door start getaway chase robbery v10 v8 racing", "Door open, door shut, engine on, two stabs at the throttle, up through the gears, off the gas with a crackle, and on again.", "A cutscene or a trailer with a fast car. Take single lines out of it for the game.", "Every sound waits for the one before it. The engine gets the last word.",
      ["The first gear climbs for a whole second; every change up after that falls less than the one before. That is what makes it a car and not a siren.", "Nothing plays between the door and the starter: half a second of quiet makes the bark."],
      ["Revving all the time. Two stabs are enough."], ["cylinders=8 for a raw one", "speed=[[0, 0], [2, 0.9]] is a panic", "s.skid(9.5, 0.8, lead=True) for a longer wheelspin", "pops=0 if it must stay polite"], 21.5, "outdoor", '''
s.car_door(0.5, kind="open")
s.car_door(2.2, kind="close")
s.start_engine(3.4, seconds=3.6, cylinders=10, turbo=0, idle=1000, lead=True)
s.rev(6.9, 2.6, blips=(0.1, 0.75), cylinders=10, lead=True)
s.drive(9.4, 11.6, speed=[[0, 0], [0.25, 0.02], [1.2, 0.17], [2.6, 0.36], [4.6, 0.55], [6.6, 0.69], [8.2, 0.42], [8.6, 0.42], [11.6, 0.64]], cylinders=10, redline=8300, idle=1000, turbo=0, lead=True)
''')
entry("car-crash", "Car crash", "vehicles", "racing smash wreck metal glass accident collision tyres", "Tyres scream, two tons stop, sheet metal folds, the windows go, and one hubcap takes its time.", "Crashes, wrecks, something heavy made of metal and glass that breaks.", "The scream before it is half of the crash. Then everything at once, then small parts, further and further apart.",
      ["The metal folds twice, 0.13 s apart. One bang is a drum, two are an accident.", "Nothing in the sheet metal is allowed to ring; only the frame does, quietly.", "The last part rolls out alone. That is when it gets quiet enough to be shocking."],
      ["An explosion in every crash. Keep fire for the total wreck.", "No tyres before it: then it comes from nowhere."], ["size=5 and s.explosion half a second later for a wreck", "glass=False, size=1 for a bump"], 4.2, "outdoor", '''
hit = s.event("crash", 1.0)
s.skid(0.15, 0.84, gain=-4)
s.crash(hit, size=3.2)
s.grind(hit + 0.35, 0.6, gain=-10, pan=0.3)
s.layer("hubcap", "strike", hit + 1.5, 0.5, -17, material="steel", size=0.9, hard=0.5, ring=0.35, pan=-0.6, why="a hubcap lands", bus="destruction")
s.layer("hubcap/rolls", "roll", hit + 1.65, 1.3, [[0, -20], [1.3, -34]], material="metal", size=0.8, speed=1.6, pan=[[0, -0.6], [1.3, -0.9]], why="and rolls away", bus="destruction")
''')
entry("menu-press", "Menu press", "interface", "ui button click tap interface", "A soft press that answers.", "Every button.", "Under a fifth of a second. Felt, not noticed.", ["A tick for the finger and a note for the machine. The note is what makes it feel nice."], ["High, loud, long. It will be heard ten thousand times."], ["pitch=1.2 for a smaller button"], 0.3, "none", '''
s.button(0.02, "press")
''')
entry("reward", "Reward", "interface", "win coins level loot prize simulator success", "A climb, a shine, glitter coming down.", "Rewards, chests, rare drops, a goal reached.", "Up, bright, and generous at the end.", ["The notes climb a chord, each brighter than the last. The ear knows it is good before it knows why.", "A soft low note under the last one gives it a floor."], ["Making the common reward this big. Keep this for the rare one."], ["shorter=0.5 for a common one", "Several pitches for several rarities"], 2.6, "plate", '''
s.button(0.05, "reward")
s.sparkle(0.45, 1.8, turn=0.5, ring=0.7, gain=-10)
s.button(0.5, "coin", gain=-7)
''')
entry("haunted-door", "Haunted door", "destruction", "door creak open slam horror hinge house wood", "A latch, a hinge that sticks, a long wait, and the slam.", "Horror maps, old houses, a room that should have been empty.",
      "The creak is the promise; the slam keeps it when nobody expects it any more.", ["The hinge does not run evenly: it sticks, slips and cries at a new pitch each time.", "Nearly a second of nothing lies between the creak and the slam. Without it, both are just a door.", "The slam is wood on a frame, the wall behind it and the air it pushed, with only a little deep bass: a door is not a bomb."],
      ["Slamming at once.", "The same creak at every door in the house: export takes, and give each door its own size."], ["material=\"metal\" for a prison", "creak=0 for a door somebody oils", "kind=\"kick\" for the monster's way in"], 5.2, "corridor", '''
slam = s.event("slam", 3.6)
s.door(0.3, "open", size=3, creak=1.0, seconds=1.7, gain=-3)
s.layer("draught", "wind", 0.6, 3.0, [[0, -40], [2.0, -20], [2.95, -38]], speed=0.4, howl=0.5, why="cold air comes through the gap", bus="ambience")
s.door(slam, "slam", size=4)
s.creak(slam + 0.75, 0.5, size=2, gain=-14, pan=0.4)
''')
entry("whisper-behind-you", "Whisper behind you", "voices", "whisper ghost horror voice creepy breath", "Something breathes out close to your neck and says three words.", "Ghosts, curses, a sword that talks, the moment before a jump scare.",
      "Quiet, dry and near on one side, while the room stays far away.", ["It comes from one side only, and the second voice from the other, a moment later and lower.", "The breath before it is what makes it a person and not an effect.", "Everything else is held down around it: a whisper gets its strength from what is missing."],
      ["Reverb all over it. Then it is far away and harmless.", "Whole sentences: three words are enough. Let a person listen whether they are understood."], ["who=\"kid\" for worse dreams", "your own words", "add a hush right after it, then the scare"], 4.0, "corridor", '''
s.breathe(0.2, 1.3, pace=0.75, who="woman", pan=-0.6, gain=-4)
s.whisper(1.5, "I see you", who="woman", pan=-0.7)
s.whisper(1.85, "I see you", who="man", pan=0.75, gain=-9, name="other")
s.layer("room", "warp", 0.0, 4.0, [[0, -40], [1.4, -27], [3.9, -44]], size=5, why="the room holds its breath", bus="ambience")
''', loudness=-21)
entry("crowd-goes-wild", "Crowd goes wild", "voices", "cheer applause win victory legendary stadium yeah scream people", "Somebody gasps, half a second of nothing, then the whole server loses it.", "A legendary drop, a win, a boss going down, the end of a round.",
      "The gasp makes the cheer. Without the held breath it is only noise.", ["A gasp and a short silence first, so the crowd has something to answer.", "Three layers of people: the whole crowd, a few near ones who say real words, and hands that outlast the voices.", "Nobody holds the same note as anybody else: that is what tells a cheer from a choir."],
      ["Fifty people starting on the same instant: that is a choir.", "Full volume to the last moment. Let the hands carry on alone."], ["size=1.5 for a few friends, 9 for an arena", "kids=1 for a younger server", "say(..., \"woahhh\") instead of the cheer for wonder"], 6.0, "hall", '''
s.say(0.25, "gasp", who="people", gain=-3)
win = s.event("win", 1.1)
s.hush(win - 0.22, 0.22)
s.cheer(win, 3.6, size=5, power=0.8)
s.say(win + 0.05, "yeahhh", who="people", power=0.9, gain=-2)
s.say(win + 0.9, "woohoo", who="woman", power=0.8, pan=0.5, gain=-7, name="woo")
s.applause(win + 0.7, 4.0, count=60, gain=-5)
''')
entry("finger-snap", "Finger snap", "magic", "snap fingers click magic trigger vanish", "One dry snap, a breath of nothing, and the world answers.", "A character who does the impossible without trying: teleports, freezes, wipes a map.",
      "The smaller the gesture, the bigger what follows. Keep the snap dry and near.", ["The snap is bone dry and close, everything after it is wide and far.", "A third of a second of silence between the two. That gap is the whole joke."],
      ["A boom on the snap itself: then nothing is left for the answer.", "Reverb on the fingers."], ["power=1 for an ordinary snap", "put your own effect after the hush"], 3.6, "canyon", '''
s.snap(0.5, power=1.6)
s.hush(0.62, 0.3)
s.burst(0.95, mood="arcane", size=6)
s.sparkle(1.1, 2.0, gain=-8)
s.climax(0.95)
''')
entry("horror-ambience", "Abandoned ward", "ambience", "horror hospital scary dark loop tension", "A light that will not die, air in the ducts, something that moves by itself two floors away. It loops.", "Horror maps, abandoned places, the walk before the fright.", "Mostly nothing. Fear lives in the gaps.",
      ["It is very quiet on purpose. The fright needs somewhere to come from.", "The far things come from one side and never at even times."], ["A loud drone all the way. After a minute it is a fridge.", "A scream in the loop: the third time, it is funny."], ["darker=0.6", "Use it as a zone, so the far things never repeat"], 24.0, "corridor", '''
s.ambience("hospital", 0, 24)
''', loop=True)
entry("dragon-roar", "Dragon roar", "creatures", "monster beast boss creature growl", "It draws breath. You have half a second to be afraid.", "A dragon's entrance, a boss changing phase.", "Breath, chest, throat, shriek, and the hills answering.",
      ["The breath before it is the best part.", "Throat and shriek are two voices that do not quite agree. One voice would be a lion.", "It falls at the end. A roar that stays up is a siren."], ["Playing it at every attack. One roar is an event; use growl for the rest."], ["who=\"wyrm\" darker=0.4 for an older one", "smaller=0.7 for a young one"], 3.8, "canyon", '''
s.roar(0.55, 2.4, who="dragon", size=8, scream=0.6)
s.wind(0, 3.8, speed=0.4, gain=-16)
''')
entry("ghost-presence", "Something is here", "supernatural", "ghost spirit curse whisper haunted", "A cold breath, a voice with no words, and it is gone.", "Ghosts, curses, a cursed item picked up, the first sign of a boss.", "Close, thin, wrong.", ["It comes from one side and leaves by the other, through you.", "The voice breathes in, not out. People notice without knowing what."], ["A loud wail."], ["farther=0.7 as a warning", "angrier=0.6 when it attacks"], 4.0, "cathedral", '''
s.layer("cold", "wind", 0.1, 3.6, [[0, -30], [1.6, -14], [3.6, -40]], speed=0.6, howl=0.9, bright=0.6, pan=[[0, -0.8], [3.4, 0.8]], why="cold air that should not move", bus="ambience")
s.layer("voice", "voice", 1.1, 1.6, -11, say="ahh", who="woman", power=0.15, pan=[[0, -0.5], [1.6, 0.5]], send=1.2, chain=[{"fx": "reverse"}, {"fx": "chorus"}], why="a breath drawn in, not let out", bus="voices")
s.layer("under", "warp", 0.4, 3.2, -17, size=6, turn=-0.05, rough=0.15, why="something wrong underneath")
s.layer("tick", "strike", 2.9, 0.7, -21, material="glass", size=0.4, hard=0.4, pan=0.7, send=1.0, why="a glass moves by itself", bus="ambience")
''')
entry("sea-dragon-breach", "Sea dragon rises", "creatures", "water dragon serpent leviathan breach boss roar crowd scene", "The sea bursts, something enormous comes out of it, it roars, and people lose their nerve.", "A whole moment to take apart: a boss arriving out of water.", "One thing leads at a time: water, then voice, then people.",
      ["The roar waits until the splash has stepped back. Both at once would be noise.", "The people come last. They tell the player how big it is.", "Crystal 0.3 in the water makes it a creature of legend and not a whale."], ["Everything in the first half second."], ["who=\"wyrm\"", "Take the breach out for a dragon of the sky"], 5.2, "outdoor", '''
up = s.event("up", 0.5)
s.sea(0, 5.2, size=2, crystal=0.2, gain=-3)
s.breach(up, size=8, crystal=0.3, gain=-3)
s.roar(up + 0.85, 1.9, who="dragon", size=8, scream=0.7, gain=5)
s.say(up + 1.5, "woahhh", who="people", gain=-3)
s.layer("rain", "drops", up + 2.4, 2.0, -15, size=1.4, rate=[[0, 26], [2, 3]], why="the sea falling off it", bus="water")
''')


def main(only):
    import json
    import shutil
    import tempfile

    from flame_audio import dsp, files, library, meters, picture
    from flame_audio.work import Studio
    home = ROOT / "src" / "flame_audio" / "data" / "library"
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "flame.json").write_text("{}")
        s = Studio(t)
        for n, e in E.items():
            if only and n not in only:
                continue
            f = s.home(n) / "sound.py"
            f.parent.mkdir(parents=True, exist_ok=True)
            more = "".join(f", {k}={v!r}" for k, v in e["more"].items())
            f.write_text(f'"""{e["title"]}: {e["about"]}"""\nfrom flame_audio import Sound\n\ns = Sound("{n}", {e["seconds"]}, space="{e["space"]}"{more})\n{e["script"]}\ns.save()\n')
            d = s.make(n, film=False)
            out = home / n
            if out.exists():
                shutil.rmtree(out)
            notes = {k: e[k] for k in ("title", "category", "tags", "about", "use", "direction", "why", "mistakes", "change")}
            library.write(s, n, out, d, notes, author="Flame Audio", licence="Made by Flame Audio. Use it in anything you make.")
            print(f"{n:22} {d['report']['loudness']:6} LUFS  range {d['report']['range']:5}  heard as {', '.join(f'{a} {b:.2f}' for a, b, *_ in d['takenFor'][:4])}  notes: {'; '.join(q['code'] + (':' + q['message'][:80] if q['severity'] != 'info' else '') for q in d['notes'])}", flush=True)
    _ = (json, dsp, files, meters, picture)


if __name__ == "__main__":
    main(sys.argv[1:])
