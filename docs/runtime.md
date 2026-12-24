# Runtime

Plain Luau under `ReplicatedStorage.Flame`; effects sit beside it in `ReplicatedStorage.FlameEffects` and register themselves. It draws. It never deals damage, moves characters or touches your data.

```lua
local Flame = require(game.ReplicatedStorage.Flame)
Flame.Preload({ "black-hole" }, 5) -- returns after at most five seconds

local cast = Flame.Play("black-hole", {
	bindings = { center = CFrame.new(0, 12, -30) },
	camera = "gameplay", -- "accent" adds shake; "cinematic" directs this player's camera
	onMarker = function(marker) end,
	onFinished = function(reason) end,
})
```

`flame plan <id>` lists what an effect needs; the generated `usage/<id>.client.luau` shows its bindings. A binding may be a CFrame, Vector3, Attachment, Bone, part, Tool, Model, Player, or a function that returns one. `Flame.Play` never throws: look at `cast.Status` and `cast.Error`.

| Call | Does |
|---|---|
| `Flame.Play(id, options)` | Starts now |
| `Flame.Prepare(id, options)` then `cast:Start()` | Lets you connect listeners first |
| `Flame.Attach(id, options)` | For looping effects such as an aura |
| `Flame.StopAll(fade?)`, `Flame.Stats()`, `Flame.Reset()` | End everything; live counts; free the pool |
| `cast:Stop(fade?)` | End it; particles already in the air finish |
| `cast:Cancel()` | End it now and remove everything |
| `cast:Release()` | Let a loop finish |
| `cast:ReleaseCamera(blend?)` | Give the camera back early |
| `cast:Cue(marker)` | Fire a marker from your own event, once |
| `cast:Wait()`, `cast:IsActive()` | |

Other options: `seed`, `intensity`, `colors`, `priority`, `quality`, `limit = { key, seconds }`, `startServerTime`.

## Quality and comfort

`Flame.Settings.quality` is `"auto"` by default and steps between high, medium, low and emergency with hysteresis, so it doesn't flicker between tiers. The main shape and impact stay in every tier. Reduced motion follows the player's Roblox setting; `reducedMotion` and `reducedFlash` can be forced. `dynamicSurfaces` (EditableMesh ribbons) is off until you have tested it in your place; ribbons use beams otherwise.

## Sheets, long bodies and highlights

| Kind | Default | With `dynamicSurfaces` | Only in the offline render |
|---|---|---|---|
| `surface` | Four lengthwise bands of beams. Torn pieces separate along those cells, so their edges are blocky | One live mesh cut along the torn outline | Per-pixel edge glow and wear |
| `spine` | Rigid head mesh and a chain of stretched spheres | A live bent body mesh behind the same head | Scrolling skins, the pulse's soft edge |
| `highlight` | A native `Highlight` | Same | |
| `fracture` halves | Mesh parts | Same | Skins brighter than 1 |

If a live mesh can't be made, the cast uses the default and says so in `cast.Warnings`. A live mesh needs EditableMesh permission in your place. None of this has been run in Studio yet.

The sky, sea, arches and extra figures in an effect's `preview` are a stage for offline pictures. They are not installed. Your map and characters take their place.

## Multiplayer

Your server decides, clients draw. `Flame.Net` is optional.

```lua
-- Server
local server = Flame.Net.Serve({ allowed = { ["black-hole"] = true }, radius = 300 })
server.Play({ id = "black-hole", bindings = { center = where }, seed = 7 }, nil, castingPlayer)
-- Client
Flame.Net.Listen(Flame)
```

Clients can't trigger effects for others unless you pass `authorize`. Messages are checked, bounded and rate limited; repeats are ignored and late joiners enter partway through.

## Animations you already have

`Flame.Motion.Follow(track, cast, { "contact" })` lets an AnimationTrack's marker fire the Flame marker of the same name. Whichever arrives first wins, once.
