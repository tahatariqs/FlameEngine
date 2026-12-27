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

Other options: `seed`, `intensity`, `colors`, `priority`, `quality`, `limit = { key, seconds }`, `startServerTime`, `ground`.

## Craters and chasms in your own floor

A crater needs a hole, and so does ground that splits along a line. Hand over the floor part, or a list of parts, and Flame opens it for this player only:

```lua
Flame.Play("my-move", { bindings = ..., ground = workspace.Arena.Floor })
```

A copy with the hole cut out is made while the move builds up. At the hit the original is hidden locally and the copy shown; at the end both are put back. The original is never changed and keeps its collision, so nobody falls in. Without `ground`, on Terrain, or when the cut fails, the crater's rings stand above the floor instead. A long tear is cut as a row of seven boxes under the ledge that covers them.

## Quality and comfort

`Flame.Settings.quality` is `"auto"` by default and steps between high, medium, low and emergency with hysteresis, so it doesn't flicker between tiers. The main shape and impact stay in every tier. Reduced motion follows the player's Roblox setting; `reducedMotion` and `reducedFlash` can be forced. `dynamicSurfaces` (EditableMesh ribbons) is off until you have tested it in your place; ribbons use beams otherwise.

## Pictures and meshes

- **Pictures** need upload once (`flame assets upload`, with your yes). Until then plain stand-ins are drawn.
- **Meshes** are built in the game from the packaged vertices when the experience may use the Mesh / Image API (Game Settings, Security). Or import `build/<id>/art/<asset>.glb` with Studio's 3D importer and put the model at `ReplicatedStorage.FlameEffects.<id>.Templates.<asset>`; an imported mesh always wins. Without either, a primitive of the same size stands in.
- **Simulated water** exists only as an import: `<asset>-frames.glb`, a run of up to 24 meshes shown one after another. Without it the painted splashes carry the moment.

How the offline looks become ordinary Roblox objects:

| Look | In the game |
|---|---|
| Glowing edges on stone and crystal | Thin Neon strips cut from the same mesh (`<asset>-edges`) that follow every piece. High and medium only |
| Painted bands, rings, skies and hot skins on meshes | A `Decal` on the mesh with its own light (`EmissiveStrength`) and a sliding `UVOffset` |
| Glass cloth, folds that glow, burning away | The same `Decal` on the live cloth, or beams that fade cell by cell |
| Stone skins, tints, debris | `MeshPart` pictures and colours |
| Crater | Rings of mesh stones in a floor that is really open (see above) |
| Flash, dimming, impact frame | One `ColorCorrectionEffect`. The streaks of a zoom punch become a very short blur |
| Fire and smoke pages | `ParticleEmitter` flipbooks |
| Simulated water growing ragged out of the surface, and tearing open round a face with a rim of foam | Not in the game: the imported frames show the water whole |
| Bending the picture round a black hole (`lens`), film grain, reflections, colour fringes, ink lines on a creature | Not possible with native objects. The layer is accepted and draws nothing |

## Sheets, long bodies and highlights

| Kind | Default | With `dynamicSurfaces` | Only in the offline render |
|---|---|---|---|
| `surface` | Four lengthwise bands of beams. Torn pieces separate along those cells, so their edges are blocky | One live mesh cut along the torn outline | Per-pixel edge glow and wear |
| `spine` | Rigid head mesh, feelers as beams, and a chain of stretched spheres | A live bent body mesh behind the same head | Ink lines, the pulse's soft edge |
| `highlight` | A native `Highlight` | Same | |
| `fracture` halves | Mesh parts | Same | |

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

## A character who is cut in two

A clip may carry `cut` (written by Flame Motion for `act.split`): when, through which parts, on which plane, and which way every loose piece goes. While the scene is still running up to it, `Motion/Cut.luau` divides copies of those parts with `GeometryService:SubtractAsync`, lays flesh on both faces with an `EditableMesh`, and at the moment itself hides the whole parts and shows the pieces, each welded to the half it belongs to. The player's own character is never changed: the copies live on this player's screen, and when the cast ends or is cancelled they go and the body is whole again. If a part cannot be divided the joint at the waist opens instead, and without `EditableMesh` the faces are plain dark red. Checked in a simulated Roblox only.
