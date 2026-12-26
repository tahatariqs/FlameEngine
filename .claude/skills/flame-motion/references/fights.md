# A fight between two or more

`Move` is one body. A `Fight` is several bodies in one place, cut into shots, with a camera. Hands land where they should, weapons and bodies do not pass through each other, faces stay free, and everything that happens is written down, so that Flame FX and Flame Audio answer it. The result is a film and one effect that plays all of it in the game.

## One sentence in, a whole fight out

```bash
flame motion start corridor --ask "make me a cool corridor fight"   # their exact words
flame motion make corridor --fx --sound                             # the film with effects and sound; takes some minutes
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

## Make it theirs

1. **Read their words again.** Is everybody they named there, with the weapon, the power, the colours, the place? Change `wear`, `weapon`, `element`, `color`, `accent`, `f.place(...)`. `flame motion blocks wear places` lists clothes and places.
2. **Look at stills with everything in them, which is quick:** `flame motion look corridor --fx` is one picture of every shot, `--shot 3,4 --fx` more of some, `--at 12.4,12.6 --fx` of any second. Many pictures come on several sheets, each with its second in the film.
3. **Tell a story of your own** by calling the pieces one after the other instead of `f.whole_fight(...)`. `flame motion beats` lists all of them. Each goes on where the one before left the two, what they hold and what is broken. `f.whole_fight(..., seed=7)` first, then replace what does not fit.
4. `flame motion make corridor --fx --sound`, watch the film's pictures around every blow, change, make again. Three rounds at least.
5. `flame build corridor`, and [into the game](roblox.md#a-whole-fight).

### Pieces: what a piece is for

| Part of the fight | Pieces |
|---|---|
| the start | `standoff`, `ambush` (out of a door that breaks), `awaken` (eyes open in the dark), `rush` |
| pressing on | `flurry(a, b, blows=7)`, `undercut`, `slip` (time stands still, and the answer), `leap`, `chase`, `duel` (both with a blade), `assault` (a long weapon) |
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

A place of your own: `f.box((right, up, forward), size, colour, made="stone")`, `f.ball`, `f.post`, with `stage="day"`, `"dusk"`, `"moon"`, `"night"` or `"indoors"` on the `Fight`. Finished places are richer: take one of those unless the person asked for something else.

Build one idea to a shot, 0.5 to 2 s each: rest, burst, rest. `flame motion make corridor` without `--fx` films the movement alone and says what misses, goes through something, or happens where the camera is not looking. `flame motion look corridor --shot 3 --side` shows every drawing, and below it the same moment from beside, for distances.

## What two bodies can do together

| Wish | Block |
|---|---|
| a blow and its answer | `s.trade(A, B, at, way, answer, hand)`. way: straight, jab, hook, uppercut, hammer, palm, gut, lunge, front, round, low, side, spin. answer: take, slap, cross, duck, lean, slip, hop, miss |
| a weapon's blow | `s.cut(A, B, at, way, answer)`. way: down, over, across, back, up, stab. answer: take, duck, hop, back, left, right, side |
| blades meet, and stay locked | `s.clash(A, B, at, ("down", "up"), seconds=1.5)` |
| a blade that lands and is driven on | `s.press(A, B, at, seconds)` |
| both hold each other's wrists and shake | `s.clinch(A, B, at, seconds)` |
| fight over one weapon | `s.wrestle(A, B, at, seconds)` |
| thrown off the feet, into a wall | `s.blast(A, B, at, land="wall")`, or `B.launched(at, land="wall")`. The nearest wall behind them stops them, and gets its crater |
| tackle and roll, throw over the head, hook a leg | `s.tumble`, `s.flip_over`, `s.hook_leg` |

Everything a `Move` can do (`punch`, `kick`, `dodge`, `keys`, `foot`, `stance`, ...) an actor can do too, and in a fight mostly these: `fly_kick`, `lunge`, `guard`, `hop`, `skid`, `lifted`, `stomp`, `twirl`, `kip_up`, `wall_run`. `A.travel(at, (right, forward), seconds, "sprint")` runs somewhere, `A.close(at, B, gap)` arrives at the right distance at the right moment, `A.touch("right", at, (B, "chest"))` puts a hand on a body.

## Fire, threads, things that fly

| Wish | Write |
|---|---|
| a burning blade, a burning fist | `A.burn(0.2, 1.5)`, `A.burn(0.2, 1.5, "right-hand")`: its swings leave arcs of fire |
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
| cut in two, when a blade goes right through | `B.split(at, opens=0.35, to="right")`: a dark red seam, a pause, then the upper half slips off to that side and lands on its back, the knees of the lower one give way and it falls forward, both cut faces dark flesh, and blood creeps out over the ground. Works on every avatar, because the clip moves the waist joint. Let the camera stand in front of B; `to` = away from the camera shows the cut. `f.finish` with a long blade does it by itself |
| wounds and blood | every `s.mark("hit", ..., way="cut")` and every `s.cut(...)` that lands leaves a dark red gash that stays, and blood. `f.blood = False` leaves out all of it, and nobody is cut in two by the pieces |
| one drawn picture on the cut that decides | `s.mark("sever", at, who="hero", on="rival", where=(B, "throat"), power=2)` |
| something flies out of a hand to a place you choose | `s.thing("sword", [(1.0, place, turn), (1.3, place, turn)], weapon="sword", stays=True, out_of=A)`: it leaves exactly where his hand had it, and lies there for the rest of the fight. Take it out of the hand in the same moment with `A.wield(None, 1.0)` |
| threads that hang in the way | `f.hang(a, b)`, tied to trees or walls; `f.strung.clear()` takes all of them down for the shots after. One that would hang right in front of the camera is left out |
| a weapon held exactly as posed, also where it hides something | `A.firm.append((from, until))`: otherwise it is turned a little in the hand to keep faces free |
| a weapon is lost, drawn, unfolds | `A.drop(at)` lets it fall out of the hand onto the floor, `A.wield(None, at)` (gone at once), `A.wield("sword", at)`, `A.unfold(at)` |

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
- Keep both on the same side of the picture from shot to shot. If red is left in one shot, red is left in the next.
- Indoors, `f.inside(low, high)` with two corners of the room keeps the camera in it, so walls never vanish.
- Cut on movement. The camera moves on every picture, the bodies do not: it is the camera that makes 12 drawings feel smooth.

## Sound and effects that fit by themselves

- `made=` on a box ("wood", "stone", "carpet", "metal", "glass", "grass") tells both what happens there: steel sparks on stone but not on carpet, a step on metal rings.
- `f.colors = {"dust": "#...", "trail": "#...", "hit": "#...", "sparks": "#..."}` for the colours of the effects; `f.styles = {"clash": None}` leaves a kind out, `{"clash": mine}` with `def mine(scene, moment, colors)` replaces it by blocks of Flame FX.
- Sound: `--sound` writes `sounds/<id>/sound.py` once (its length follows the film when that gets longer), with the air of the place and `s.fight("<film>.moments.json")` for everything that happens. Add your own layers there; it is never overwritten.
- An event the engine cannot see: `s.mark("stab", 0.4, who="red", power=1.2)`. It knows hit, slap, blocked, clash, wall, slam, stab, stuck, throw, land, fall, stomp, puff, steam, blast, ignite, wound, sever, split, ashes.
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
| `small-things` | Small remarks about the finished pieces, counted together. Leave them |
| `not-seen` | The place of the contact is covered. Matters for the big ones only |

## Check before you hand it over

Look at the drawings around every contact, big. Is a hand in a chest, a staff in a leg? Does anybody stand with a leg lying flat? Can you say in one word what each drawing shows? Is every face of the shot free, or does an arm or a blade cross it? Does the loser fall, and is it clear why? Then say honestly that the film was drawn on this computer and has not run in Roblox.
