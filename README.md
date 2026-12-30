# Flame Engine

Effects, animation and sound for Roblox games, made by a coding agent. You describe a moment, maybe with a clip; the agent writes a short script out of ready-made blocks; Flame makes everything from nothing, shows and measures it, lets a critic score it, and packages plain Luau for your game. Players need nothing installed, and Flame makes no AI calls of its own.

| Part | What it does |
|---|---|
| **Flame Engine** | The base: the `flame` command, projects, tool setup. Comes with every module |
| **Flame FX** | Effects, creatures, water, destruction, cameras and finished films |
| **Flame Motion** | Character animation: fights, spells, walks, emotes and entrances from a script, filmed, checked and packed |
| **Flame Audio** | Sound design: every sound worked out from what a thing is made of, with free real recordings under it, or in front if you want, then mixed, checked and packed. No licences to buy |

Each module works without the others. Together, one project holds a move, its effects and its sound, and all of them hang on the same named moments.

![A black hole that eats the arena, offline render](docs/evidence/vfx-pass-3/01_Black_Hole.jpg)

*Every picture in this repository is an offline drawing of the compiled plan, not a Roblox capture. Nothing here has been run in Roblox Studio yet: see [what is proven and what is not](docs/evidence.md).*

## Ask for a move (Flame FX)

Open your project in an agent such as Claude Code, after `flame init` has put the guide there, and say what you want:

> Use Flame Engine. My guy slams a golden clock into the ground and time stops for everyone in the arena, then it all shatters at once. Go crazy. Here is a clip of the feeling I want: clock.mp4

The guide takes it from there: study the clip, write the beats, build, look, watch, fix, 3 or 4 rounds with a fresh critic until one gives 90 out of 100, then the movie and the package. The same steps by hand:

| Command | Does |
|---|---|
| `flame guide` | How to direct a move, start to finish |
| `flame study clip.mp4` | Takes a reference apart into strips and measurements |
| `flame make <id>` | Starts a move as `effects/<id>/scene.py`, or runs it again |
| `flame game <place>` | Reads your place file (or `--style voxel`, `lowpoly`, `realistic`, `anime`), so that everything is drawn to fit your game |
| `flame kit` | Lists the blocks; add a name for how to call one |
| `flame look <id> --times 0.4,hit+0.1` | Stills in seconds |
| `flame watch <id>` | The move in motion, with notes on what is weak |
| `flame critic <id>` | One round with a critic who never sees the code, 3 or 4 rounds are usual; it stops at 90, or when the score stands still. The best version is kept |
| `flame render <id>` | The finished movie |

## Ask for animation (Flame Motion)

> Make my guy do a crazy meteor punch.

| Command | Does |
|---|---|
| `flame guide motion` | How to make a body move, start to finish |
| `flame motion start <id> --ask "..."` | Starts a move as `moves/<id>/move.py`, with a first draft |
| `flame motion blocks` | Lists the blocks; add a name for how to call one |
| `flame motion make <id>` | Clip, picture, film, and what is wrong with it |
| `flame motion look <id> --at hit` | One moment, big |
| `flame motion export <id>` | A file for Roblox's own Animation Editor |
| `flame motion rig <file>` | Pictures and films with an R15 rig of your own |

More in [docs/motion.md](docs/motion.md).

## Ask for sound (Flame Audio)

> Here is a clip of my boss attack. Make some cool sounds for it.

| Command | Does |
|---|---|
| `flame guide audio` | How to turn a moment into sound, start to finish |
| `flame audio watch clip.mp4` | Every cut, flash and hit, with times and pictures |
| `flame audio start <id> --clip clip.mp4` | Starts a sound as `sounds/<id>/sound.py` |
| `flame audio blocks` | Lists the blocks; add a name for how to call one |
| `flame audio make <id>` | Mixes it, puts it under the clip, draws it and says what is weak |
| `flame audio critic <id>` | Three rounds with somebody who did not make it |
| `flame audio library` | Finished sounds that explain themselves |
| `flame audio export` | Files, modules and instructions for your game: takes, footsteps, engines, zones, mixing |

More in [docs/audio.md](docs/audio.md).

## Quick start

Python 3.11 or newer. From this checkout, with every module:

```bash
pip install -e ".[dev]"
```

```bash
flame setup
```

A buyer gets packages instead: `python scripts/wheels.py` builds `flame-engine`, `flame-fx`, `flame-motion` and `flame-audio`, and pip installs the ones they own.

`flame setup` finds Blender and ffmpeg. What is missing is downloaded once from its official source, checked, and kept in Flame's own folder; nothing is installed for the whole machine. `FLAME_NO_DOWNLOAD=1` turns downloads off, `FLAME_BLENDER` points at a Blender of your own.

Make a project and play with one effect:

```bash
mkdir my-effects && cd my-effects && flame init
```

```bash
flame new hit --template impact-spray
```

```bash
flame build hit
```

```bash
flame preview hit
```

That writes `build/previews/hit/high-player.png`. Change one thing and rebuild; only what changed is made again:

```bash
flame set hit layers.sparks.count=40
```

```bash
flame build hit --reason "fewer sparks"
```

```bash
flame diff hit --from r001 --to r002
```

Put it in a Rojo game. The first command only shows what would happen:

```bash
flame install hit --into ../my-game --dry-run
```

```bash
flame install hit --into ../my-game --map
```

No Rojo? `flame install hit --studio` writes scripts your agent runs through Roblox Studio's own MCP connection, as one undo step.

Then, in a LocalScript:

```lua
local Flame = require(game.ReplicatedStorage.Flame)
Flame.Play("hit", { bindings = { contact = CFrame.new(0, 3, -10) } })
```

## Examples

`examples/showcase` holds twenty-five effects. Build any of them from that folder, for example `flame preview black-hole --mode cinematic`.

| Effect | Shows |
|---|---|
| `black-hole` | The flagship: eight seconds, gameplay and cinematic versions |
| `impact-spray`, `smoke-pulse` | The two reference fixtures: particles, and a baked smoke flipbook |
| `spectral-sword`, `blade-current` | A summoned sword; arcs and a gold sweep on a sword you already own |
| `basalt-cut` | Prepared fracture with glowing seams |
| `painted-ribbon` | A moving surface that tears into strips |
| `frost-chain`, `ember-aura` | A chain that wraps a target; a looping weapon aura |
| `leviathan-breach`, `downhill-crash` | A breaching creature; a vehicle crash |
| `event-horizon`, `crimson-eclipse`, `crownfall`, `solar-decree`, `gilded-verdict`, `painted-threads`, `living-silk`, `moonlit-breach` | Eight finished moves, each a short `scene.py` written with the blocks. Start here; see [docs/scenes.md](docs/scenes.md) |
| `silk-proof`, `black-hole-dusk` | The cloth by itself, slowly; the earlier black hole |
| `heavy-lift`, `tool-reach`, `ramp-landing`, `npc-entrance` | Motion: body clips, reaching, vehicle and camera paths |

## Where things are

| | |
|---|---|
| [.claude/skills/flame](.claude/skills/flame/SKILL.md) | The guide for agents: directing, blocks, painting, Roblox |
| [docs/scenes.md](docs/scenes.md) | The eight finished moves, and what each is worth reading for |
| [docs/authoring.md](docs/authoring.md) | The effect file underneath |
| [docs/runtime.md](docs/runtime.md) | The Luau API, multiplayer and quality |
| [docs/studio.md](docs/studio.md) | First Studio run, captures, installs and uploads |
| [docs/motion.md](docs/motion.md), [.claude/skills/flame-motion](.claude/skills/flame-motion/SKILL.md) | Flame Motion: commands, how it is built, what is proven; the guide for agents that animate |
| [docs/audio.md](docs/audio.md) | Flame Audio: getting started, recipes, commands, Roblox, trouble |
| [.claude/skills/flame-audio](.claude/skills/flame-audio/SKILL.md) | The guide for agents that make sound |
| [videos](videos/README.md) | Every film, silent and with sound |
| [docs/evidence.md](docs/evidence.md) | What is verified, how, and what is still open |
| [docs/decisions.md](docs/decisions.md), [docs/research.md](docs/research.md) | Why it is built this way, and the sources |
| [docs/progress.md](docs/progress.md) | Current state and the exact next step |
| [docs/handover.md](docs/handover.md) | For whoever continues: state, taste, traps, what comes next |
| [docs/BRIEF.md](docs/BRIEF.md), [docs/briefs](docs/briefs) | The original briefs, word for word |
| [docs/blind](docs/blind/prompts.md) | What the blind testers were told, and the sound scripts they wrote |

Code: `src/flame` (the base and Flame FX), `src/flame_motion`, `src/flame_audio`, `runtime/roblox` (what ships), `workers/blender`, `studio` (installer and test place).

## Tests

```bash
pytest -n 4 --dist loadfile
```

Optional tools add coverage: Blender 5.x, [Sculta](https://github.com/wrong-nebula/sculta), Lune, Rojo, StyLua, ffmpeg. A missing tool skips its tests with the reason shown.
