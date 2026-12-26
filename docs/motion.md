# Flame Motion

Character animation for Roblox games, made by a coding agent. You say what the character should do; the agent writes a short script out of ready-made blocks; Flame works out the wind-up, the weight, the feet and the settling, draws and films it, measures it and packs it for R15. No motion capture, no animations from anywhere else, and no AI calls of its own.

*What has been checked, and what has not: [below](#what-is-proven).*

## Start

```bash
flame init
```

```bash
flame motion start meteor-fist --ask "make my guy do a crazy meteor punch"
```

The second writes `moves/meteor-fist/move.py` with a first draft. Then say what you want, or write it yourself:

```python
from flame_motion import Move

m = Move("meteor-fist", stance="fight")
m.charge(0.35, 0.75, way="low", power=1.4)
m.slam(2.45, height=9, forward=7, way="fist", power=1.8, hang=0.26)
m.feel(bigger=0.7, heavier=0.5)
m.save()
```

```bash
flame motion make meteor-fist
```

You get `build/motion/meteor-fist/meteor-fist.mp4`, a picture of the poses from two sides, the clip in `clips/`, an effect in `effects/` that plays it, and a list of what is wrong with a fix for each.

## A fight between two

```bash
flame motion start rooftop --ask "two samurai duel with katanas"
```

writes a whole fight: two dressed people, a place, a camera, and every piece from the still start to the last blow. It is one line of the script, `f.whole_fight(hero, rival, ...)`, and can be opened up into its pieces (`flame motion beats`). Hands land on bodies because they are solved there, and nothing passes through anything.

```bash
flame motion make rooftop --fx --sound
```

films it with the effects of Flame FX and the sound of Flame Audio, where they are installed; without the two words you see the movement alone. Out comes one effect that plays all of it in a game. The two in `examples/showcase/moves` are `corridor-fight` and `ember-and-thread`; the guide is [fights.md](../.claude/skills/flame-motion/references/fights.md).

## Commands

| Command | Does |
|---|---|
| `flame motion start <id>` | A starter script; `--ask`, `--weapon`, `--stance` |
| `flame motion blocks [names]` | What a script can call: blocks, `stances`, `weapons`, `channels`, `feel`, `arms`, `Move`; for fights `wear` and `places` |
| `flame motion beats [names]` | The finished pieces a fight is made of |
| `flame motion make <id> ...` | Script, clip, effect, picture, film, notes. `--all`, `--no-film`; for a fight `--fx`, `--sound`, and `--draft` for a small quick film. Shots that did not change are not drawn again |
| `flame motion look <id> --at hit-0.1,hit` | Some moments big, from any side; `--from 0.6 --to 0.8` shows every picture of a stretch; for a fight `--shot 3 --side`, or `--fx` |
| `flame motion back <id> 2` | An older version again; none is lost |
| `flame motion list --examples` | Your moves, or finished ones to read |
| `flame motion export <id>` | An `.rbxmx` for Roblox's Animation Editor. Nothing is uploaded |
| `flame motion rig <file>` | Draws the pictures with an R15 rig of your own, read by Blender; only for pictures, it never goes into a clip or a game |
| `flame build`, `flame install`, `flame history`, `flame restore` | The base's own: pack it, put it in a game, go back in time |

## How it is built

- `body.py`: numbers on curves, feet that stay where they were put, a weapon that swings round the shoulders, and the step from there to a clip with as few keys as the movement allows. It knows no punch from a wave.
- `kit.py`: `Move`, stances, weapons, feelings, aiming, how one block flows into the next.
- `moves.py`: the blocks. A new one is a function with `@block` above it and a few poses in it; it shows up in `flame motion blocks` by itself, and `tests/test_motion_kit.py` asks for a call that tries it.
- `look.py`, `check.py`: pictures, films, measurements.
- `work.py`, `cli.py`: files, versions, commands.

For fights:

- `fight.py`: `Fight`, `Shot`, `Act` (a `Move` that stands in a scene), and the meeting of hands with bodies, solved over the whole arm and body. `pairs.py`: what two do together.
- `solid.py`: nobody goes through anybody. After every shot is posed, boxes of bodies, weapons and walls are pushed apart, with the hands that must touch held in place. A door that breaks during the shot is no wall in it.
- `beats.py`: the finished pieces of a fight, one to three shots each, and `whole_fight`, which puts them in order. `powers.py`: the pieces for people with powers and for weavers of threads. A new piece is a function with `@beat` above it; it shows up in `flame motion beats` by itself. `Lens` gives places as the two of them have them, so a piece works whichever way they stand.
- `ask.py`: reads one sentence and says who fights, with what, in what clothes and where. `flame motion start` writes a whole fight from it.
- `places.py`, `sites.py`: forest, train, corridor, dojo, rooftop. `wear.py`: the clothes by name, taken from the base (`flame.outfits`, `flame.people`, and `flame.worn` for real clothes out of model files).
- `stage.py`: what every shot gets after its poses are solved: a cut continues the movement before it, arms leave faces free, blades turn in the hand so that they cross no head and stand in no body. Last comes `calm`: a part that jumps out of its movement for one drawing and back again is led onto the way.
- `split.py`: `Act.split` cuts somebody in two at the waist, `gash` leaves the wound of a sword hit on the body for the rest of the fight. `f.blood = False` leaves out wounds, blood and halves. In the game the clip moves the Waist joint, so it works on every R15 avatar.
- `camera.py`: frames people by what the picture should show, finds the side that shows the blow, stays inside the room.
- `moments.py`: everything that happens, found in the movement itself: blows, steps, slides, swings with the road of their tip. `flame.impacts` (FX) and `flame_audio.fight` (Audio) answer these; Motion knows neither.
- `room.py`: the finished pictures, on the graphics card or by a software driver. `game.py`: the fight as one effect, the set as a model, and the notes.

The result is an ordinary Flame clip and an ordinary effect file, so everything the base does with effects works on it. The base holds the timeline, the compiler, installing and the Luau that moves bodies, hands, paths and cameras; Flame FX adds what is drawn.

**With the others.** In a Flame FX scene `s.perform("meteor-fist")` puts the move on the caster and names its moments, so `s.blast("hit", ...)` lands with the fist. `flame audio start boom --effect meteor-fist` begins a sound with the same moments in it.

## What is proven

| | State |
|---|---|
| Every block bakes, closes its loop, keeps its feet and stays above the floor within the limits the checks set | Verified offline, `tests/test_motion_kit.py` |
| The base with Flame Motion alone goes from an empty folder to a Rojo game | Verified offline, `tests/test_packages.py` |
| Two fights of 44 s, and a small one in the tests: who should be hit is hit, bodies do not stand in each other beyond a quarter stud, effects end at their cut | Verified offline, `tests/test_fight.py` |
| Fights play from start to end, and at sampled times bodies are where the films have them (within 0.14 stud) and camera and bodies cut together | Verified, simulated Roblox |
| The six finished examples start, run, stop and clean up in all four tiers, and Luau reaches the same joints as the pictures | Verified, simulated Roblox |
| How a move *looks* | An agent looked at pictures of the poses. Nobody has scored it, and no fresh agent has been tested with the guide yet |
| Roblox Studio, a real avatar, the exported `.rbxmx`, a phone | **Never run** |

## Known limits

- R15 with block proportions. On other avatars hands and feet land a little beside the place.
- Fast spinning kicks, rolls and hard staggers still let a foot slide a little; the notes say where.
- Faces are painted for the films only; fingers, swinging cloth and hair, and creatures are not covered.
- In a fight, hair, clothes and faces belong to the film. The game shows whatever the characters you hand over wear.
- Long fights are for scenes, not for play: nobody can step in while they run.
- A player's character is not moved through the world by the effect; the game does that. An anchored NPC is.
- A single move beyond about ten seconds makes a long script; the check asks for two moves instead. Clips of fights are packed smaller and split.
