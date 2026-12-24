# Flame Engine

Direct Roblox VFX and motion from a coding agent. You describe a scene; the agent writes one readable effect file; Flame makes the art, compiles the timing, draws timed previews, checks the result, keeps revisions and packages plain Luau for your game. Players need nothing installed, and Flame makes no AI calls of its own.

![The black hole, offline schematic](docs/evidence/black-hole-high-cinematic.png)

*Every picture in this repository is an offline drawing of the compiled plan, not a Roblox capture. Nothing here has been run in Roblox Studio yet: see [what is proven and what is not](docs/evidence.md).*

## Quick start

Python 3.11 or newer.

```bash
pip install -e ".[dev]"
```

```bash
flame doctor
```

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

`examples/showcase` holds twenty-four effects. Build any of them from that folder, for example `flame preview black-hole --mode cinematic`.

| Effect | Shows |
|---|---|
| `black-hole` | The flagship: eight seconds, gameplay and cinematic versions |
| `impact-spray`, `smoke-pulse` | The two reference fixtures: particles, and a baked smoke flipbook |
| `spectral-sword`, `blade-current` | A summoned sword; arcs and a gold sweep on a sword you already own |
| `basalt-cut` | Prepared fracture with glowing seams |
| `painted-ribbon` | A moving surface that tears into strips |
| `frost-chain`, `ember-aura` | A chain that wraps a target; a looping weapon aura |
| `leviathan-breach`, `downhill-crash` | A breaching creature; a vehicle crash |
| `moonlit-breach`, `crimson-eclipse`, `solar-decree`, `gilded-verdict`, `crownfall`, `painted-threads`, `living-silk`, `black-hole-dusk` | Eight directed scenes, with `silk-proof` for the cloth itself. `flame render living-silk` draws one as a finished movie; see [docs/scenes.md](docs/scenes.md) |
| `heavy-lift`, `tool-reach`, `ramp-landing`, `npc-entrance` | Motion: body clips, reaching, vehicle and camera paths |

## Where things are

| | |
|---|---|
| [docs/authoring.md](docs/authoring.md) | The effect file |
| [docs/runtime.md](docs/runtime.md) | The Luau API, multiplayer and quality |
| [docs/studio.md](docs/studio.md) | First Studio run, captures, installs and uploads |
| [docs/evidence.md](docs/evidence.md) | What is verified, how, and what is still open |
| [docs/decisions.md](docs/decisions.md), [docs/research.md](docs/research.md) | Why it is built this way, and the sources |
| [docs/progress.md](docs/progress.md) | Current state and the exact next step |
| [docs/BRIEF.md](docs/BRIEF.md) | The original brief |

Agents start at `.claude/skills/flame/SKILL.md`. Code: `src/flame` (toolkit), `runtime/roblox/Flame` (what ships), `workers/blender`, `studio` (installer and test place).

## Tests

```bash
pytest -n 4 --dist loadfile
```

Optional tools add coverage: Blender 5.x, [Sculta](https://github.com/wrong-nebula/sculta), Lune, Rojo, StyLua, ffmpeg. A missing tool skips its tests with the reason shown.
