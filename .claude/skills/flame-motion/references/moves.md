# Which block for which wish

Times are seconds. Every block also takes a named moment as `at`: `"hit"`, `"land-0.1"`.

## A fight

| Wish | Write |
|---|---|
| a punch | `m.punch(0.6, charge=0.15, power=1.4)`; `way=` straight, jab, hook, uppercut, hammer; `hand="left"` |
| punches in a row | `m.combo([0.4, 0.7, 1.25])` without a weapon, or your own mix: `jab`, `straight`, `hook`, then an `uppercut` |
| a kick | `m.kick(0.7, way="round")`; front, side, low, or `spin` (needs 0.9 s before it) |
| a sword swing | `Move(id, weapon="sword")`, `m.slash(0.6, "down")`; up, across, back, over; `m.stab(0.6)` |
| a heavy weapon | `weapon="greatsword"`, `"hammer"`, `"axe"`, `"scythe"`: slower by itself |
| spinning with the blade | `m.spin_slash(0.9, turns=2)` |
| pulling the weapon | `m.draw(0.5)` as the first block, `place="back"` for big ones |
| jump and smash the ground | `m.slam(1.6, height=7, forward=5, way="fist")`; both, feet, weapon |
| getting hit | `m.hurt(0.2, "head", side="left")`; body, back; `power=1.6` staggers back |
| knocked over, standing up | `m.knock_down(0.3)`, then `m.get_up(1.9)`, `way="kip"` for a show-off |
| dying | `m.die(0.2)`, `way="back"`. It stays down until the effect is stopped |
| dodge, block, roll, dash | `m.dodge(0.45, "left")`, `m.block_hit(0.4)`, `m.roll(0.3)`, `m.dash(0.3, forward=10)` |

## Magic

| Wish | Write |
|---|---|
| shooting something | `m.cast(1.0, "push", charge=0.5)`; `"point"` for one hand |
| something rises out of the ground | `m.cast(1.2, "raise", charge=0.4, hold=0.6)` |
| hands to the floor, a wave through the ground | `m.cast(1.2, "slam", hold=0.5)` |
| an explosion around the caster | `m.charge(0.4, 1.0, "low")`, then `m.cast(1.8, "burst", charge=0)` |
| calling the sky | `m.charge(0.4, 1.2, "sky")`, then `m.cast(2.1, "slam", charge=0)` |
| holding a growing ball | `m.charge(0.4, 1.5, "chest")`, then `m.cast(2.3, "push", charge=0)` |
| a domain, time stops | `m.cast(1.0, "clap", charge=0.5, hold=0.9)` |
| throwing | `m.throw(0.7)`, `way="under"` |

`charge` as a block is for more than 0.6 s of gathering; `charge=` inside a cast for less. Leave 0.25 s between the end of the gathering and the cast.

## Everyday life and shows

`m.wave`, `m.head(0.3, "no")`, `m.bow`, `m.point(0.6, to=(-6, 5, 8))`, `m.cheer(0.5, jumps=3)`, `m.clap`, `m.laugh`, `m.shrug`, `m.salute`, `m.think`, `m.sit(0.8, height=1.6)`, `m.look(0.4, left=40)`, `m.turn(0.3, 90)`, `m.step(0.2, forward=4)`, `m.jump(0.45, way="flip")`.

An entrance: `m.step(0.2, 6)`, `m.look(...)`, `m.stance(2.0, "power")`, `m.charge(2.4, 0.8)`, `m.cast(3.5, "burst", charge=0)`, and a camera: `m.camera([(0, (5, 2, 9), (0, 3, 0), 46), (3.5, (3, 1.5, 11), (0, 4, 5), 38)])`, places as (right, up, forward) from where the character starts.

## Loops

`m.idle()` in any stance, `m.walk(speed=6, mood="proud")`, `m.run(speed=16)`, `m.dance("bounce", bpm=120)`; also `Move(id, stance="hover")` with `m.idle()`. One move holds one loop and nothing else. Moods: normal, proud, tired, angry, happy, sneaky, heavy.

Roblox characters walk at 16 studs a second, which is a run for their short legs: give a normal player `m.run(16)`, and use `m.walk` for speeds under 9.

## How the numbers of a pose feel

| Channel | Small | Clear | Too much |
|---|---|---|---|
| `lean`, `bend` | 6 | 18 each | 45 each, except in a bow or on the floor |
| `turn`, `twist` | 10 | 35 each, against each other in a wind-up | 60 each |
| `y` | -0.2 | -0.6 | -1.4, a squat |
| `fwd` | 0.15 | 0.5 with a step | 0.9 |

The hit is the wind-up turned round: turned right becomes turned left, back becomes forward, up becomes down. If both poses lean the same way, the blow has no travel.

## Finished ones to read

`flame motion list --examples`, then `flame guide <name>`: `meteor-fist` (one blow, built up), `moon-blade-combo` (rhythm), `storm-call` (a spell with a hold), `boss-walk` (a loop with a mood), `knocked-and-back` (the other side of a fight), `victory-dance` (an emote).
