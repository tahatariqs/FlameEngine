# A fight between two or more

`Move` is one body. A `Fight` is several bodies in one place, cut into shots, with a camera. Hands land where they should, weapons and bodies do not pass through each other, faces stay free, and everything that happens is written down, so that Flame FX and Flame Audio answer it. The result is a film and one effect that plays all of it in the game.

## One sentence in, a whole fight out

```bash
flame motion start corridor --ask "make me a cool corridor fight"   # their exact words
flame motion make corridor --fx --draft                             # small and rough, a few minutes; again after a change: only the changed shots are drawn
flame motion critic corridor                                        # a fresh agent scores it; fix, draft, again, until 90
flame motion make corridor --fx --sound                             # the finished film with effects and sound; the first time 10 to 20 minutes, it says how far it is
```

`start` reads who fights, with what, in what clothes, with which powers and where, fills in what the sentence leaves out, and writes a script that is a finished fight already:

```python
from flame_motion import Fight
f = Fight("corridor", about="make me a cool corridor fight", on=24)
hero = f.fighter("hero", wear="ninja", color="#23283A", accent="#E8783A", element="lightning")
rival = f.fighter("rival", wear="samurai", weapon="katana", element="fire")
f.place("corridor")
f.whole_fight(hero, rival, seconds=34, seed=22)     # hero wins; another seed is another fight
f.save()
```

Never build a fight from bare boxes and single punches when a sentence like this comes: it costs hours and looks poorer. Start from the finished one and make it theirs.

A film holds at most two minutes. A longer fight is made in reels of 60 to 100 s, each a script of its own (`Fight("boss-1")`, `Fight("boss-2")`) with the same fighters and the same place, each beginning where the last one ended: the same weapons in the hands, the same spots. In the game play the next reel when the last one has finished.

## Make it theirs

1. **Read their words again.** Is everybody they named there, with the weapon, the power, the colours, the place? Change `wear`, `weapon`, `element`, `color`, `accent`, `f.place(...)`. `flame motion blocks wear places` lists clothes and places.
2. **Look at stills with everything in them, which is quick:** `flame motion look corridor --fx` is one picture of every shot, `--shot 3,4 --fx` more of some, `--at 12.4,12.6 --fx` of any second. Many pictures come on several sheets, each with its second in the film.
3. **Tell a story of your own** by calling the pieces one after the other instead of `f.whole_fight(...)`. `flame motion beats` lists all of them. Each goes on where the one before left the two, what they hold and what is broken. `f.whole_fight(..., seed=7)` first, then replace what does not fit.
4. `flame motion make corridor --fx --draft`, watch the film's pictures around every blow, change, make again. Then **`flame motion critic corridor`**, fix everything it named at once, film the draft again, a new critic: 3 or 4 rounds, until one gives 90 and marks nothing `!!!`, or the score stands still ([how](../SKILL.md#how-to-get-from-40-to-90)). Then once `--fx --sound` for the finished film.
5. `flame build corridor`, and [into the game](roblox.md#a-whole-fight).

### Pieces: what a piece is for

| Part of the fight | Pieces |
|---|---|
| the start | `standoff`, `ambush` (out of a door that breaks), `awaken` (eyes open in the dark), `rush` |
| pressing on | `flurry(a, b, blows=7)`, `storm(a, b, blows=8)` (bare fists, faster and faster, then the big one), `undercut`, `slip` (time stands still, and the answer), `leap`, `chase`, `duel` (both with a blade), `dance` (both with a blade: six seconds in one take from the side, a leap over the head, every cut met; the piece for a swordfight that should flow), `assault` (a long weapon) |
| something breaks | `launch(a, b, "wall")`, `burst(a, b, "wall")`: into = wall, floor, feet |
| close | `grapple`, `lock`, `pounce`, `pin`, `disarm` |
| weapons | `arms(a, b, "spear")` draws one, `snatch(a, b, "rod")` finds one on the floor, `dive` |
| powers | `kindle` (the blade catches fire, or whatever their element is), `spiral` (up in a column of it), `weave`, `run_through`, `ward`, `snare`, `burst_free`, `neck` (against somebody dressed as `weaver`, who fights with threads) |
| rest | `breath`, `darkness`. After three loud pieces one of these |
| the end | `charge_in`, then `last_clash` or `lock`, then `finish`, or `last_loop` for somebody with powers |

The best blows are the ones that are seen to land: strike with the hand on the camera's side, and nobody's arm in front of it. The pieces do that by themselves, and `s.trade(..., "take")` turns whoever is hit to the camera; in shots of your own pick the hand.

A good order: a still start, two or three pieces of pressing on, the first thing that breaks, a rest, weapons or powers come out, faster and harder, a second thing that breaks, `darkness`, `charge_in`, the end. The one who wins is on the ropes at least once. Never the same piece twice in a row.

### Powers

`element=` on a fighter: fire, water, lightning, ice, shadow, light, wind, blood, poison, blossom. Every blow, trail, blast and burning blade of theirs is made of it; you write no effects. Two elements that are far apart in colour read best (fire and ice, shadow and light). Give both one, or only one to somebody who fights a weaver. No powers wanted: leave `element` out, and stars, dust, sparks and craters still come.

## Shots of your own between the pieces

A shot is `f.shot(seconds, name)`; everybody in it is put somewhere, does something, and the camera looks.

```python
s = f.shot(1.2, "first blow")
A, B = s.put(hero, (0, 0), 0), s.put(rival, (0, 5), 180)     # (right, forward) in studs, and which way they face in degrees
s.trade(A, B, 0.5, "hook", "take", "right", power=1.6)       # 0.5 s into this shot the fist lands
B.mood("hurt", 0.5)                                          # calm focus angry shout grin wide hurt pain weary closed
s.slow(0.5, 0.56, 0.2)                                       # a fifth of the speed for a moment
s.film(0, "full", angle=-80, high=4, fov=46).film(1.2, "waist", angle=-70, fov=40)
```

**What can I call?** `flame motion blocks Fight` lists everything `f.` can do, `Shot` everything `s.` can, `Act` everything `A.` can, `camera` and `light` how a shot is seen; `flame motion blocks Shot.slow` explains one of them. Ask it before you guess a name.

What a script trips over: `s.where(...)` gives (right, up, BACK), while `put`, `thing` and `mark` take forward, so turn the last sign round. A `s.thing(...)` is gone after its shot unless you say `stays=True`. The script is run again by every worker that draws, so keep slow extras out of it. A mark with a name of your own is silent with `sound=False`. `frozen` in the remarks means a second in which nobody moves; give them something to do. Somebody who waits shifts their weight by themselves; `A.restless = 0` makes a statue of them.

A place of your own: `f.box((right, up, forward), size, colour, made="stone")`, `f.ball`, `f.post`, with `stage="day"`, `"dusk"`, `"moon"`, `"night"` or `"indoors"` on the `Fight`. Finished places are richer: take one of those unless the person asked for something else.

**Bigger, other colours:** `f.weapon_size("scythe", 1.4)` before the first shot makes a weapon bigger, and reach and distances follow. `element=("fire", "crimson")` is fire in another colour, `("fire", "#FF2E88")` in any. `f.box(..., color=...)` and `hands="#FFFFFF"` on a fighter colour whatever you like. The pose somebody has in the very first picture is a key at 0: `A.keys([(0.0, "stop", {...}), ...])`.

**Up in the air:** the height in `s.put(A, (right, forward, up), yaw)` is the floor they stand on in that shot. Somebody who falls starts with a leap or `B.launched(...)`, not with a height.

Build one idea to a shot, 0.5 to 2 s each: rest, burst, rest. `flame motion make corridor` without `--fx` films the movement alone and says what misses, goes through something, or happens where the camera is not looking. `flame motion look corridor --shot 3 --side` shows every drawing, and below it the same moment from beside, for distances.

## From shot to shot: nobody jumps, nothing vanishes

A film falls apart when somebody goes up in one picture and comes down in the next one from somewhere else. The engine looks after it, and you help:

- **Leave the place out:** `s.put(hero)` goes on where they stood, in the pose they had. Give a place only when they should really be somewhere else.
- **Getting there is shown by itself.** When somebody has to be somewhere else after a cut, up from the floor, or a heavy blow would be cut away before anybody saw what it did, Flame puts a short shot between ("on to ..."): they get up, run, leap or turn there while the camera goes along. It counts as a shot, so look at the numbers `make` prints. A real jump in time or place: `f.shot(2, "later", fresh=True)`. This one hard cut and no other: `plain=True`. None at all: `f.flowing = False`.
- **What breaks stays broken.** Craters, dents, blood, threads, dropped weapons and planks lie there in every later shot, dust and sparks go on over the cut.
- **One move, one shot.** A spin that turns into a slash is one take: put both into one shot and let the camera travel (`s.follow`, or two `s.film` with another `angle` and `how="glide"`). Never cut between the wind-up and the blow.
- **After the big one, wait.** 0.8 s or more in the same shot: they lie, they push themselves up, the dust falls.
- **Not a cut every second.** Between fast cuts put a long take of 2.5 to 5 s in which the camera goes round them: `s.film(0, "full", angle=20).film(1.6, "waist", angle=120, how="glide").film(3.2, "full", angle=200, how="glide")`.

## What two bodies can do together

| Wish | Block |
|---|---|
| a blow and its answer | `s.trade(A, B, at, way, answer, hand)`. way: straight, jab, hook, uppercut, hammer, palm, gut, lunge, front, round, low, side, spin. answer: take, slap, cross, duck, lean, slip, hop, miss |
| a weapon's blow | `s.cut(A, B, at, way, answer)`. way: down, over, across, back, up, stab. answer: take, duck, hop, back, left, right, side |
| blades meet, and stay locked | `s.clash(A, B, at, ("down", "up"), seconds=1.5)` |
| two powers against each other | a burning blade (`A.burn(at, seconds, "blade")`) that stands against threads or a shield while `A.tremble(at, seconds)` runs: both powers flare up behind their owners by themselves. Ready made: `f.neck(a, b)` |
| a blade that lands and is driven on | `s.press(A, B, at, seconds)` |
| both hold each other's wrists and shake | `s.clinch(A, B, at, seconds)` |
| fight over one weapon | `s.wrestle(A, B, at, seconds)` |
| thrown off the feet, into a wall | `s.blast(A, B, at, land="wall")`, or `B.launched(at, land="wall")`. The nearest wall behind them stops them, and gets its crater. If the shot begins while they are already flying, because the blow was in the shot before: `begun=True` |
| a hit that is felt | `power=` from 1.4 on bursts out behind the body in simulated fire, below that it is a star and sparks. Keep that for the three or four that matter. Whoever takes such a blow in the air lands on the back, not on the feet |
| tackle and roll, throw over the head, hook a leg | `s.tumble`, `s.flip_over`, `s.hook_leg` |

Everything a `Move` can do (`punch`, `kick`, `dodge`, `keys`, `foot`, `stance`, ...) an actor can do too, and in a fight mostly these: `fly_kick`, `lunge`, `guard`, `hop`, `skid`, `lifted`, `stomp`, `twirl`, `kip_up`, `wall_run`. `A.travel(at, (right, forward), seconds, "sprint")` runs somewhere, `A.close(at, B, gap)` arrives at the right distance at the right moment, `A.touch("right", at, (B, "chest"))` puts a hand on a body.

## Fire, threads, things that fly

| Wish | Write |
|---|---|
| threads or ropes right in the way of a blade | `s.strung(A, at, 8)` after the slash is written: wherever it goes, it cuts through all of them. A big swing always has something to cut; one through empty air looks like a mistake |
| a burning blade, a burning fist | `A.burn(0.2, 1.5)`, `A.burn(0.2, 1.5, "right-hand")`, both fists `"hands"`: its swings leave arcs of fire; with `element="lightning"` real bolts strike out of them |
| a sweep that hangs in the air | `s.stroke(at, [(right, up, forward), ...], seconds=1.2)` |
| threads, ropes, chains | `s.line((A, "right-hand"), (0, 6, 30), drawn=0.2)`; `cut=0.5` parts it, `fire=0.5` burns it away |
| something thrown | `s.thing("knife", [(0.2, place, turn), (0.7, place, turn)], weapon="knife")` |
| one black and white picture on the biggest hit | `s.impact(at)`. Once or twice in a whole fight |
| light that goes down or flares | `s.light((0, 1), (0.5, 0.4), (1.0, 1))` |
| an explosion or a mark anywhere | `s.mark("blast", 0.4, where=(0, 3, 90), power=2)` |
| fire, light or ice breaks out of somebody | `s.mark("ignite", at, who="hero", power=1.5)`; from then on `f.arms` and every piece keep the blade burning |
| the light of day goes and comes back | `s.day((0.4, 1), (1.0, 0))`: a tunnel, a cloud before the moon |
| a door breaks | `s.breach(at)`, in a place that has doors |
| the loser burns away, whole or in two halves, for a fight with fire or magic | `B.ashes(at, seconds=1.1)`: they turn black, holes with glowing rims eat through them, flakes fly off, then nobody is there |
| cut in two, when a blade goes right through | `B.split(cut, opens=1.0, by=A)`: the cut lies exactly where A's blade is at that second, through the clothes, the chest and both arms if they are in its way. A red line, a pause, then the upper half slides off along the cut, the hands drop, the knees give way. Inside is flesh, gut and a backbone; Flame FX pours simulated blood that runs together into a pool. Let the camera stand in front of B and stay on them until both halves lie. `f.finish` and `f.last_loop` do it by themselves |
| wounds and blood | every `s.mark("hit", ..., way="cut")` and every `s.cut(...)` that lands leaves a dark red gash that stays, and blood that runs out of it and goes along with the body. `f.blood = False` leaves out all of it, and nobody is cut in two by the pieces |
| one drawn picture on the cut that decides | `s.mark("sever", at, who="hero", on="rival", where=(B, "throat"), power=2)` |
| something flies out of a hand to a place you choose | `s.thing("sword", [(1.0, place, turn), (1.3, place, turn)], weapon="sword", stays=True, out_of=A)`: it leaves exactly where his hand had it, and lies there for the rest of the fight. Take it out of the hand in the same moment with `A.wield(None, 1.0)` |
| threads that hang in the way | `f.hang(a, b)`, tied to trees or walls; `f.strung.clear()` takes all of them down for the shots after. One that would hang right in front of the camera is left out |
| a weapon held exactly as posed, also where it hides something | `A.firm.append((from, until))`: otherwise it is turned a little in the hand to keep faces free |
| a weapon is lost, drawn, unfolds | `A.drop(at)` lets it fall out of the hand onto the floor, `A.wield(None, at)` (gone at once), `A.wield("sword", at)`, `A.unfold(at)` |

## One person who goes somewhere

`f.free_run(a)` is a stroll, a run, a sprint and a great leap with a camera (`pace="ninja"`: the arms trail behind). In a shot of your own `A.course(at, [(2, "walk"), (1.5, "run"), (1, "sprint")])` goes at any speed that changes on the way, without a foot that slides, `A.bound(at, forward=26, height=8)` is the leap right after it, and `begins=q["speed"]` carries the speed over a cut. For a loop on the spot, as a game's own walk and run need: `m.walk()`, `m.run()` of a `Move`.

## Bodies, not puppets

What a stranger calls "weird" is nearly always one of these:

- **There and back.** A cut from the right needs the hips on the right. Two of them in a row and the whole body whips 150 degrees there and back. Let each blow begin where the last one ended: `down`, `back`, `across`, `back`; left fist, right fist. `m.combo` and `f.assault` do that; a whole turn (`spin_slash`) goes on in the same direction.
- **Too quick to see.** Under 0.35 s from blow to blow nobody can tell what happens, unless it is one gesture on purpose (`f.storm`). 0.4 to 0.55 s is a fast swordfight.
- **Too close.** Two block bodies nose to nose are one lump. Keep the air between them that the arm or the blade needs, and look from the side with both whole in the picture.
- **The same pose again.** Three dodges the same way are one dodge on repeat: duck, hop, step aside, meet it with the blade.
- **Only the arm moves.** Turn the hips, bend a knee, take a step with every blow.

## Where the power comes from, and where the flow

- **Flow** is many drawings: `s.rate(0.2, 0.9, 24)` draws a turn, a run-up or a spinning weapon on every picture. **Power** is few: the default is 12 drawings a second, and the last one before the hit is far from the hit. Go from flow into a hard stop; the change is what is felt.
- The pose of the hit is held longer than any other. `power=` sets how long everybody freezes on it.
- After the hold something must still move on: a follow-through, a slide, a step back. A stop without it looks broken off.
- A blow that misses goes on past. `trade` does this for kicks that are ducked.
- **A kick needs room and a view.** Legs are short: 3 to 3.4 studs apart for a kick at the head. Look at it from the side the leg comes from, low, never along the leg.
- Whoever flies must have been hit where the viewer could see it. Never cut straight from one person's blow to the other person flying.
- Somebody who holds still for a second still does something: pulls at a stuck spear, breathes, trembles (`A.tremble(at, seconds)`).
- One hit in the whole fight is the biggest. Give it a wall, a crater, the longest hold, and a quiet shot after it.

## The camera

- `s.film(at, size, who, angle, high, fov, roll)` frames people: far, wide, full, knee, waist, close, face, hands, feet. Without `angle` it looks for the side that shows the blow. `s.cam((t, where from, what at, fov, roll), ...)` when you need an exact place.
- One `s.film` stands where it was put. Whoever runs or flies needs `s.follow(0, 1.2, "full", fill=0.8)`; `fill` under 1 leaves room for what they fly into.
- `s.film(...)` and the pieces look for a side where faces are free by themselves. `s.tune(0, 0)` keeps a `s.cam` exactly where you put it.
- One passes the other with a blade: look along the road, a little to the side, so that both stand beside each other and the edge is seen going through. From straight beside them the one hides the other.
- Keep both on the same side of the picture from shot to shot. If red is left in one shot, red is left in the next.
- Every hand and foot that lands is checked: if a back, a sleeve or a table hides it, the camera goes further round by itself, up to 75 degrees. So does the head of whoever is hit; for any other moment that lives from a face, such as a blow that only just misses, write `s.faces.append((seconds, b.id))`. `s.tune(0, 0)` holds it exactly where you put it.
- Close calls want a close picture: the thing that misses beside the eye, a few studs away, for half a second, then back out. A miss goes past on the far cheek, never across the face.
- What two fight over has to change hands where it is seen: `A.wield(None, t)` and `B.wield("spear", t)` in the same moment, held for a breath, then thrown away.
- Smoke of an explosion stays behind whoever is nearer to the camera, and is gone after a cut if it would hide them.
- A place of your own instead of `f.place(...)`: `f.box((0, -0.5, 0), (120, 1, 120), "#5A6B4A", made="grass")` is a floor (middle, size, colour), more boxes are walls and things, `f.middle = (0, 0)` where they fight, `f.way = (0, 1)` along which line (right, forward), `f.length = 40` how many studs there are, `s.light((0, 0.6))` how bright a shot is.
- Indoors, `f.inside(low, high)` with two corners of the room keeps the camera in it, so walls never vanish.
- A cut is good on the end of a movement, to something new: a face, the wide picture, the other one. It is bad in the middle of a move that goes on as another one. The camera moves on every picture, the bodies do not: it is the camera that makes 12 drawings feel smooth.

## Sound and effects that fit by themselves

- `made=` on a box ("wood", "stone", "carpet", "metal", "glass", "grass") tells both what happens there: steel sparks on stone but not on carpet, a step on metal rings.
- `f.colors = {"dust": "#...", "trail": "#...", "hit": "#...", "sparks": "#..."}` for the colours of the effects; `f.styles = {"clash": None}` leaves a kind out, `{"clash": mine}` with `def mine(scene, moment, colors)` replaces it by blocks of Flame FX.
- Sound: `--sound` writes `sounds/<id>/sound.py` once (its length follows the film when that gets longer), with the air of the place and `s.fight("<film>.moments.json")` for everything that happens. Add your own layers there; it is never overwritten.
- An event the engine cannot see: `s.mark("stab", 0.4, who="red", power=1.2)`. It knows hit, slap, blocked, clash (from power 1.8 with a swarm of sparks), wall, slam, stab, stuck, throw, land, fall, stomp, puff, steam, glint (a flash in an eye or on an edge in the dark), blast, ignite, wound, sever, split, ashes.
- Blood and cutting people apart raise the age label of a game on Roblox. Tell the buyer once, in one line, and name `f.blood = False`; the rule itself is in Roblox's own page on content maturity (create.roblox.com/docs/production/promotion/content-maturity).

## What the notes mean

| Note | Do |
|---|---|
| `too-far` | A hand or foot does not arrive. Stand closer, or a dodge before it took the other one away: `"duck"` instead of `"back"` |
| `goes-through` | One is inside the other on that drawing. Look at it with `--side`; another block, hand or gap |
| `out-of-picture` | It happens where the camera does not look: `s.follow`, or a shot of its own |
| `no-wall` | They fly at a wall that is not there |
| `cut-off` | Two blocks want the body at once. Often harmless when a kick is meant to be broken off: look |
| `camera-inside` | The camera stands in a wall, a trunk or a rock at that second: move it, or `s.cut_away(tag)` for a thing with a tag |
| `cut-jump` | Somebody, or a thing, is somewhere else after the cut. Leave the place out of `s.put`, or `fresh=True` when time has passed |
| `cut-in-move` | A spin or a swing is cut off and goes on as another move. Put both into one shot |
| `cut-early` | A heavy blow is cut away before anybody saw what it did: give that shot more seconds |
| `teleport`, `twitch` | Somebody is suddenly elsewhere inside a shot, or a hand flicks there and back. Look at these drawings; usually two blocks want the same limb at once |
| `small-things` | Small remarks about the finished pieces, counted together. Leave them |
| `not-seen` | The place of the contact is covered. Matters for the big ones only |

## Check before you hand it over

Look at the drawings around every contact, big. Is a hand in a chest, a staff in a leg? Does anybody stand with a leg lying flat? Can you say in one word what each drawing shows? Is every face of the shot free, or does an arm or a blade cross it? Does the loser fall, and is it clear why? Then say honestly that the film was drawn on this computer and has not run in Roblox.
