---
name: flame-motion
description: Create, change, check and pack character animation for Roblox games with Flame Motion. Use for requests about animations, punches, kicks, combos, sword swings, casting poses, walks, runs, idles, emotes, dances, dodges, hit reactions, deaths, entrances, fights between two or more characters, fight choreography, cutscenes, cars that drive, drift, jump or crash, or how a character or a vehicle moves.
---

# Animating with Flame Motion

Someone says "make me a punch animation". You give back a move that makes people press the button again just to see it. You write one short Python script out of finished blocks; Flame works out the wind-up, the weight, the feet and the settling, draws it, films it, measures it and packs it for Roblox (R15).

You see pictures, not motion. Look at every picture Flame draws, and never say a move "feels great": say what it does, what was measured, and send the film.

## First: whose game is it, and what is already there?

You animate for **their** game. Look round the project before you build anything.

- **They have a place** (a store, a street, an arena) **or characters**: use them. Do not build another store because the film needs a background. Put a few plain boxes where their walls, doors and counters are (`f.box`, right sizes, their colours) so that distances are right and nobody walks through a wall; what you hand over is the movement, and it plays in their place on their rigs.
- **They have nothing yet**: build what the scene needs, in the style they told you or that you can see: voxel, studs, low poly, realistic, anime. A finished place (`f.place`) only where it fits that style.
- Does `flame --help` list `game`? Then `game <their place file or folder>` reads the style, and `game --style voxel` sets it when words are all you have. You cannot tell? Say which style you took.
- The three modules belong together: you animate with Motion, and take effects (`--fx`) and sound (`--sound`) along without being asked, as far as they are installed.

**They gave you a clip as an example?** `flame study <clip>` takes it apart (with Flame FX installed); otherwise draw its pictures with ffmpeg, every one of the fast parts. Write down for each shot: who does what, where the camera stands, how long a blow, a hold and a cut last, how far apart they are, what makes it feel strong. Then stage **that rhythm and those ideas** with people, powers and a place of your own. Never copy the characters, names, signs or music: a game with them gets taken down.

## The way there

1. **Write the beats first**, with seconds: what is the one moment this move exists for? What is still before it? What does the body do after? A move without a pause before its hit has no hit.
2. `flame motion start <id> --ask "their exact words"` writes `moves/<id>/move.py` with a first draft. `flame motion blocks` lists everything; [moves](references/moves.md) says which block fits which wish, with recipes.
3. `flame motion make <id>` writes the clip and the effect, a picture, a film, and what is wrong with a fix for each.
4. **Open the picture.** Blue is the character's right side, orange the left, the red dots are the path of the hand or blade. Ask of every pose: could a stranger name it from the outline alone? Is the wind-up clearly the opposite of the hit? Then `flame motion look <id> --at hit-0.1,hit,hit+0.1` for the moment that matters, big.
5. **Change and make again**, 3 to 6 times. Every version is kept: `flame motion back <id> 2`.
6. **Critic rounds, always, without being asked.** `flame motion critic <id>` lays out every single picture of the film and prints one sentence; start a fresh agent with exactly that sentence, then `flame motion critic <id> --answer ...`. It gives a score out of 100, one for every shot, and every mistake with its second. Make the weak shots again, leave the good ones alone, ask a **new** critic: shots that did not change since a critic was content are not laid out again, so later rounds are quick. A first try usually gets a poor score; you are done at **90 with nothing marked `!!!` and no shot under 80**. That takes **3 or 4 rounds, 6 at the most**: every round costs the person usage. **Two rounds that do not move the score: stop**, hand over the best one and tell the person its score, what holds it down and what you would do about it; they decide. Flame counts and says STOP HERE by itself. For a single move of a second or two it is quick; for a fight film the rounds with `--fx --draft`. No agents available? Be the critic yourself and say so.
7. **Hand over** the film that `make` names last (a fight made with `--sound`: `<id>-with-sound.mp4`, the one without that name is silent), with the last score, how many rounds it took and what the critic still found. For the game: `flame build <id>`, then `flame install <id> --into <game>`, see [roblox](references/roblox.md).

**A fight, a duel, two or more people in one scene:** this is a `Fight`, not a `Move`. Do not build it from single punches. `flame motion start <id> --ask "their exact words"` writes a whole choreographed fight with dressed people, a place, a camera, powers and an ending; `flame motion make <id> --fx --sound` films it with effects and sound. Then read [fights](references/fights.md) and make it theirs.

**One big move of a battlegrounds game, an ultimate, an ability:** it needs somebody to land on, so it is a small `Fight` too. The same `start --ask` writes it.

**Somebody walks, runs, jumps, does parkour, in one flow:** the same `start --ask` writes that scene too. Only a loop is a `Move`: `m.walk()`, `m.run()`.

**A car, a chase, a drift, a crash:** the same `start --ask`; then read [cars](references/cars.md).

**After `start` and after every `make`, read the lines under "Fits what was asked for and is not used yet".** Flame has far more in the box than you can guess: living threads, bodies that are cut exactly where the blade went, simulated blood and fire, whole places, cars on springs, slow motion, long camera takes. Those lines name what fits these words, with the call. Use it, or have a reason not to.

### How to get from 40 to 90

- **`!!!` first**, then the area with the most lost points. One round, many repairs: do not film again for one mistake.
- **Do not lose what was good.** From the second round on the command draws `round-N-changed.jpg`, every shot that changed, before above after. Open it before the critic does. Whatever was better before goes back.
- **Look at your own repair** with `flame motion look <id> --at ...` before you film.
- **Look before you film.** `flame motion look` is cheap: look closely and as often as it still finds something, and film once when it does not.
- **A round that did not move the score**: stop tuning that shot. Stage the moment another way: another piece, the other side, fewer things at once. A second one: stop and tell them.
- **No way to start another agent?** Then be the critic yourself, and do three rounds, also when you like the first: a film its maker gave 77 got 60 from a stranger. Open every sheet each time and look for what a buyer would send back.
- **A new critic every round.** One who has seen the film before forgives it. Never tell a critic the last score, what you changed or what you hope for.
- The person wants fewer rounds? Then stop where they say, and tell them the score.

## One short sentence is a full commission

"Make a cool punch" is not one arm going forward. The person sees an anime fight in their head and cannot tell you what is missing. So:

- **Go bigger than feels right.** Start at `m.feel(bigger=0.5)`. Roblox characters are small on a phone; a careful pose is invisible.
- **Give it a before and an after.** Gather, hold, hit, hold, come back. `charge=` on a blow holds the wind-up; `m.charge()` gathers for longer.
- **Do what they name, exactly.** "He spins and then smashes the ground" is `m.spin_slash` and then `m.slam`. Go through their words before you finish.
- **Emotes have a joke or a feeling.** A wave with a small hop before it, a bow that goes too deep, a cheer with three jumps.
- When they name another game's move, make your own with the same feeling. Never copy the original.

## What makes it hit

- **`at` is the moment that matters**: the fist lands, the feet leave, the spell goes off. The wind-up starts earlier by itself, so leave 0.4 to 0.8 s before the first one.
- **Slow, still, fast, still.** The fast part of a blow is under 0.15 s. Do not make it longer to be "smooth"; make the wind-up longer: `heavier=`, `charge=`.
- **One climax.** In a combo the last blow is the biggest (`power=1.5`) and has the longest gap before it. Even gaps are a machine.
- **The whole body hits.** Hips go first, then the chest, then the arm; blocks do this. In your own poses always give `turn`, `twist` and `fwd`, not only an arm.
- **Never the same twice.** Change hand, height and direction between blows: `"down"`, then `"back"`, then `"over"`.
- **Stay in character.** `stance=` is how they stand before and after, `mood=` how they walk, `feel` how they are built: a giant is `heavier=0.8`, a ninja `snappier=0.8, looser=0.2`.

```python
from flame_motion import Move
m = Move("star-breaker", weapon="greatsword", about="their words")
m.slash(0.7, "across", power=1.0)                      # a first cut, level
m.slash(1.25, "back", power=0.9, step=False)           # it comes back the other way
m.slam(2.9, height=8, forward=6, way="weapon", power=1.7, hang=0.25)   # up, still, down
m.feel(bigger=0.6, heavier=0.4)
m.mark("shockwave", "hit-3+0.02")                      # names for sound and effects to hang on
m.save()
```

## Your own poses

When no block fits, `m.keys` takes poses; `flame motion blocks channels` lists what a pose can say. Three to five poses are enough:

```python
from flame_motion.kit import arm
m.keys([(0.40, "stop", {"y": -0.7, "lean": 24, "turn": -40, "twist": -30, **arm("cocked", "right")}),        # the wind-up
        (0.55, "snap", {"y": -0.2, "lean": -6, "turn": 20, "twist": 30, "aim_r": (0, 7, 3), "r_elbow": 4}),  # the moment: the hand points at a place
        (0.95, "stop", {"y": -0.25, "lean": -4, "turn": 18, "twist": 26, "aim_r": (0, 7, 3), "r_elbow": 6})], back=0.4)
```

Feet stay planted by themselves and never slide. To move one: `m.foot("left", 0.4, 0.2, Spot(-0.6, 1.4))` (leaves at 0.4, arrives 0.2 s later, 1.4 studs ahead). To move the whole body: `m.step`, `m.dash`, `m.go`.

## When the person gives a note

| They say | Try |
|---|---|
| more punch, harder | `charge=0.2`, `power=+0.4`, `snappier=0.5`, a longer `m.pause("hit", 0.08)`; less movement before it |
| bigger, crazier | `bigger=0.8`, a leap or a turn before the blow, a lower wind-up |
| too slow | shorten the wind-up (`heavier` down, `charge` 0), never the pause on the hit |
| too fast, I can't see it | hold the pose after the hit; a longer wind-up. The hit stays fast |
| stiff, robotic | `looser=0.5`; give the other arm and the head something to do; `turn` and `twist` in every pose |
| floaty, no weight | `heavier=0.6`, a deeper crouch before and after (`y`), a step into the blow |
| boring | is there a still moment? A change of height? Of direction? |
| looks weird at 0.8 seconds | `flame motion look <id> --from 0.7 --to 0.9`: every picture of that part |
| the arm goes through him | another `out` or `roll` for that arm, or `aim_r` at a place further away |
| my character should keep walking | `m.only_upper()`: chest, head and arms only |
| a note complains about something you meant | `m.call_fine("off-balance")`, with the note's own name |

## With the other modules

- **Flame Audio:** every named moment is already there. `flame audio start <id> --clip build/motion/<id>/<id>.mp4 --effect <id>`.
- **A fight** brings both along by itself: `flame motion make <id> --fx --sound`.
- **Flame FX:** in a scene, `s.perform("<id>", at=0)` puts the move on the caster and names its moments, so `s.blast("hit")` lands on the fist. The scene then owns `effects/<id>`; `flame motion make` changes only the clip.

## Say what is true

- The pictures and the film are drawings of the finished clip on Roblox's block body, made on this computer. They are not Roblox. Say so until it has run in Studio.
- The person sent a rig of their own (.blend, .fbx, .glb, .obj)? `flame motion rig <file>` and every picture shows it. It is only for the pictures: nothing of it goes into a clip or a game. Clothes, hair and hats out of model files the same way: `flame wear <file>`.
- Flame checks sliding feet, the floor, snaps, balance and loops. It does not know whether a move is cool.
- Flame plays clips itself, without uploading anything. Uploading an exported animation is the person's step; never invent an asset ID.
- Damage, hitboxes, cooldowns and a player's own movement belong to the game.
