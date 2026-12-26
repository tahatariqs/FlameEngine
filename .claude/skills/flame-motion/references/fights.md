# A fight between two or more

`Move` is one body. A `Fight` is several bodies in one place, cut into shots, with a camera. Hands really land where they should, weapons and bodies do not pass through each other, and everything that happens is written down so that Flame FX and Flame Audio can answer it.

```python
from flame_motion import Fight
f = Fight("rooftop", about="their words")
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

Film it: `python -m flame_motion.room moves/rooftop/move.py film.mp4 --plain`, then without `--plain`.

## The order of work

1. **Write the beats as a list with seconds.** One idea to a shot, 0.5 to 2 s each. A fight is rest, burst, rest: after three quick shots comes one that stands still.
2. **Build the movement and film it with `--plain`.** No effects, no sound. If it does not work like this, no effect will save it. Look at every drawing of the shots that matter.
3. **Then the same film without `--plain`:** Flame FX puts stars, dust, sparks, trails and wall craters on what happens. You write none of them.
4. **Then the sound:** `film.moments.json` lies next to the film. In `sound.py`: `s.fight("film.moments.json")`.

## What two bodies can do together

| Wish | Block |
|---|---|
| a blow and its answer | `s.trade(A, B, at, way, answer, hand)`. way: straight, jab, hook, uppercut, hammer, palm, gut, lunge, front, round, low, side, spin. answer: take, slap, cross, duck, lean, slip, hop, miss |
| a weapon's blow | `s.cut(A, B, at, way, answer)`. way: down, over, across, back, up, stab. answer: take, duck, hop, back, left, right, side |
| blades meet, and stay locked | `s.clash(A, B, at, ("down", "up"), seconds=1.5)` |
| a blade that lands and is driven on | `s.press(A, B, at, seconds)` |
| both hold each other's wrists and shake | `s.clinch(A, B, at, seconds)` |
| fight over one weapon | `s.wrestle(A, B, at, seconds)` |
| thrown off the feet, into a wall | `s.blast(A, B, at, back=12, land="wall")`, or `B.launched(at, back, land="wall")` and `s.mark("wall", at + air, who="blue", power=1.6)` |
| tackle and roll, throw over the head, hook a leg | `s.tumble`, `s.flip_over`, `s.hook_leg` |

Everything a `Move` can do (`punch`, `kick`, `dodge`, `keys`, `foot`, `stance`, ...) an actor can do too. `A.travel(at, (right, forward), seconds, "sprint")` runs somewhere, `A.close(at, B, gap)` arrives at the right distance at the right moment, `A.touch("right", at, (B, "chest"))` puts a hand on a body.

## Where the power comes from, and where the flow

- **Flow** is many drawings: `s.rate(0.2, 0.9, 24)` draws a turn, a run-up or a spinning weapon on every picture. **Power** is few: the default is 12 drawings a second, and the last one before the hit is far from the hit. Go from flow into a hard stop; the change is what is felt.
- The pose of the hit is held longer than any other. `power=` sets how long everybody freezes on it.
- After the hold something must still move on: a follow-through, a slide, a step back. A stop without it looks broken off.
- A blow that misses goes on past. `trade` does this for kicks that are ducked.
- **A kick needs room and a view.** Legs are short: 3 to 3.4 studs apart for a kick at the head. Look at it from the side the leg comes from, low, never along the leg.
- Whoever flies must have been hit where the viewer could see it. Never cut straight from one person's blow to the other person flying.
- Somebody who holds still for a second still does something: pulls at a stuck spear, breathes, trembles (`A.tremble(at, seconds)`).

## The camera

- `s.film(at, size, who, angle, high, fov, roll)` frames people: full, knee, waist, chest, face, eyes. `s.cam((t, where from, what at, fov, roll), ...)` when you need an exact place.
- Keep both on the same side of the picture from shot to shot. If red is left in one shot, red is left in the next.
- Indoors, `f.inside(low, high)` with two corners of the room keeps the camera in it, so walls never vanish.
- Cut on movement. The camera moves on every picture, the bodies do not: it is the camera that makes 12 drawings feel smooth.

## Sound and effects that fit by themselves

- `made=` on a box ("wood", "stone", "carpet", "metal", "glass", "grass") tells both what happens there: steel sparks on stone but not on carpet, a step on metal rings.
- `f.colors = {"dust": "#...", "trail": "#...", "hit": "#...", "sparks": "#..."}` for the colours of the effects; `f.styles = {"clash": None}` leaves a kind out, `{"clash": my_function}` replaces it.
- An event the engine cannot see: `s.mark("stab", 0.4, who="red", power=1.2)`. It knows hit, slap, blocked, clash, wall, stab, stuck, throw, land, fall, stomp.

## Check before you hand it over

Look at the drawings around every contact, big. Is a hand in a chest, a staff in a leg? Does anybody stand with a leg lying flat? Can you say in one word what each drawing shows? Then say honestly that the film was drawn on this computer and has not run in Roblox.
