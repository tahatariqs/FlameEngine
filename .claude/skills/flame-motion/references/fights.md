# A fight between two or more

`Move` is one body. A `Fight` is several bodies in one place, cut into shots, with a camera. Hands land where they should, weapons and bodies do not pass through each other, and everything that happens is written down, so that Flame FX and Flame Audio can answer it. The result is a film and one effect that plays all of it in the game.

`flame motion start <id> --ask "two samurai duel with katanas"` writes a draft with two fighters, a set and five shots. It is a skeleton to build on, not the answer: change the people, the place, the beats and the ending to what the person asked for.

```python
from flame_motion import Fight
f = Fight("rooftop", about="their words", stage="dusk")     # stage: day, dusk, moon, night
red = f.fighter("red", stance="fight", shirt="#A3243B", pants="#2A2230", hair=("strips", "#6B4326"))
blue = f.fighter("blue", stance="loose", weapon="spear", shirt="#2F3850")
f.box((0, -0.5, 0), (60, 1, 60), "#4A4E58", made="stone")   # places are (right, up, forward) in studs
f.box((0, 6, 14), (30, 12, 1), "#5A3524", made="wood")

s = f.shot(1.2, "first blow")
A, B = s.put(red, (0, 0), 0), s.put(blue, (0, 5), 180)      # where, and which way they face in degrees
s.trade(A, B, 0.5, "hook", "take", "right", power=1.6)      # 0.5 s into this shot the fist lands
B.mood("hurt", 0.5)
s.film(0, "full", angle=-80, high=4, fov=46).film(1.2, "waist", angle=-70, fov=40)
f.save()
```

## The order of work

1. **Write the beats as a list with seconds.** One idea to a shot, 0.5 to 2 s each. A fight is rest, burst, rest: after three quick shots comes one that stands still.
2. `flame motion make rooftop` works out every shot, writes a picture of each, films **the movement alone**, and says what misses, goes through something, or happens where the camera is not looking. If it does not work like this, no effect will save it.
3. **Look at every drawing of the shots that matter:** `flame motion look rooftop --shot 3 --side`. The lower row shows the same moment from beside, for distances.
4. `flame motion make rooftop --fx` films it with Flame FX: stars, dust, sparks, trails and craters land on what happens. You write none of them.
5. **Then the sound:** `rooftop.moments.json` lies next to the film. In `sound.py`: `s.fight("build/motion/rooftop/rooftop.moments.json")`, then your own layers on top.
6. `flame build rooftop`, and [into the game](roblox.md#a-whole-fight).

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
| a weapon is lost, drawn, unfolds | `A.wield(None, at)`, `A.wield("sword", at)`, `A.unfold(at)` |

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
- Keep both on the same side of the picture from shot to shot. If red is left in one shot, red is left in the next.
- Indoors, `f.inside(low, high)` with two corners of the room keeps the camera in it, so walls never vanish.
- Cut on movement. The camera moves on every picture, the bodies do not: it is the camera that makes 12 drawings feel smooth.

## Sound and effects that fit by themselves

- `made=` on a box ("wood", "stone", "carpet", "metal", "glass", "grass") tells both what happens there: steel sparks on stone but not on carpet, a step on metal rings.
- `f.colors = {"dust": "#...", "trail": "#...", "hit": "#...", "sparks": "#..."}` for the colours of the effects; `f.styles = {"clash": None}` leaves a kind out, `{"clash": mine}` with `def mine(scene, moment, colors)` replaces it by blocks of Flame FX.
- An event the engine cannot see: `s.mark("stab", 0.4, who="red", power=1.2)`. It knows hit, slap, blocked, clash, wall, stab, stuck, throw, land, fall, stomp.

## What the notes mean

| Note | Do |
|---|---|
| `too-far` | A hand or foot does not arrive. Stand closer, or a dodge before it took the other one away: `"duck"` instead of `"back"` |
| `goes-through` | One is inside the other on that drawing. Look at it with `--side`; another block, hand or gap |
| `out-of-picture` | It happens where the camera does not look: `s.follow`, or a shot of its own |
| `no-wall` | They fly at a wall that is not there |
| `cut-off` | Two blocks want the body at once. Often harmless when a kick is meant to be broken off: look |
| `not-seen` | The place of the contact is covered. Matters for the big ones only |

## Check before you hand it over

Look at the drawings around every contact, big. Is a hand in a chest, a staff in a leg? Does anybody stand with a leg lying flat? Can you say in one word what each drawing shows? Then say honestly that the film was drawn on this computer and has not run in Roblox.
