# Flame Engine

Direct Roblox VFX and motion from a coding agent. You describe a move, maybe with a reference clip; the agent writes a short script out of ready-made blocks; Flame makes the art, compiles the timing, draws it as a movie, says what is weak, lets a critic score it, and packages plain Luau for your game. Players need nothing installed, and Flame makes no AI calls of its own.

![A black hole that eats the arena, offline render](docs/evidence/vfx-pass-3/01_Black_Hole.jpg)

*Every picture in this repository is an offline drawing of the compiled plan, not a Roblox capture. Nothing here has been run in Roblox Studio yet: see [what is proven and what is not](docs/evidence.md).*

## Ask for a move

Open your project in an agent such as Claude Code, after `flame init` has put the guide there, and say what you want:

> Use Flame Engine. My guy slams a golden clock into the ground and time stops for everyone in the arena, then it all shatters at once. Go crazy. Here is a clip of the feeling I want: clock.mp4

The guide takes it from there: study the clip, write the beats, build, look, watch, fix, three rounds with a critic, then the movie and the package. The same steps by hand:

| Command | Does |
|---|---|
| `flame guide` | How to direct a move, start to finish |
| `flame study clip.mp4` | Takes a reference apart into strips and measurements |
| `flame make <id>` | Starts a move as `effects/<id>/scene.py`, or runs it again |
| `flame kit` | Lists the blocks; add a name for how to call one |
| `flame look <id> --times 0.4,hit+0.1` | Stills in seconds |
| `flame watch <id>` | The move in motion, with notes on what is weak |
| `flame critic <id>` | Three rounds with a critic who never sees the code; the best version wins |
| `flame render <id>` | The finished movie |

## Quick start

Python 3.11 or newer.

```bash
pip install -e ".[dev]"
```

```bash
flame setup
```

That last one finds Blender and ffmpeg. What is missing is downloaded once from its official source, checked, and kept in Flame's own folder; nothing is installed for the whole machine. `FLAME_NO_DOWNLOAD=1` turns downloads off, `FLAME_BLENDER` points at a Blender of your own.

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
| [docs/evidence.md](docs/evidence.md) | What is verified, how, and what is still open |
| [docs/decisions.md](docs/decisions.md), [docs/research.md](docs/research.md) | Why it is built this way, and the sources |
| [docs/progress.md](docs/progress.md) | Current state and the exact next step |
| [docs/BRIEF.md](docs/BRIEF.md) | The original brief |

Code: `src/flame` (toolkit), `runtime/roblox/Flame` (what ships), `workers/blender`, `studio` (installer and test place).

## Tests

```bash
pytest -n 4 --dist loadfile
```

Optional tools add coverage: Blender 5.x, [Sculta](https://github.com/wrong-nebula/sculta), Lune, Rojo, StyLua, ffmpeg. A missing tool skips its tests with the reason shown.
