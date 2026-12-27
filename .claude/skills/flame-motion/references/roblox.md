# Into the game

1. `flame build <id>` packs the clip and its moments. `flame install <id> --into <game folder> --map` puts Flame and the move into a Rojo project; `--dry-run` first shows what would happen. No Rojo: `flame install <id> --studio`. Ask before touching a real game.
2. A client script plays it on a character:

```lua
local Flame = require(game.ReplicatedStorage.Flame)
local cast = Flame.Play("meteor-fist", {
	bindings = { character = player.Character },
	onMarker = function(marker)
		if marker == "hit" then
			-- your own damage request, sound or effect
		end
	end,
})
```

Nothing is uploaded and no asset ID is needed: Flame moves the R15 joints itself, on this player's screen. So every player who should see it has to play it. `Flame.Net` does that: on the server `local net = Flame.Net.Serve({ allowed = { ["meteor-fist"] = true }, radius = 300 })` and `net.Play({ id = "meteor-fist", bindings = { character = character } }, nil, player)`; on every client once `Flame.Net.Listen(Flame)`. While it plays it wins over the character's normal animations, and it blends in and out by itself.

| Kind of move | Play it with |
|---|---|
| a blow, a cast, an emote | `Flame.Play` |
| a loop: idle, dance, walk | `local cast = Flame.Attach(id, { bindings = ... })`, and `cast:Release()` to end it |
| one that stays: a death, sitting | `Flame.Play`, and `cast:Release()` when the character should get up |

**Moves that travel** (`slam`, `dash`, `roll`, `jump` with `forward`, `step`, `knock_down`) carry a road. The effect moves an NPC whose root part is anchored, and puts it back where it was when it ends: set its new place yourself. A player's character is never moved like that. For players take `forward=0` and let the game's own code push them, or give them the distance the report prints over the same seconds.

**Walks and runs** are made for one speed. If the character moves at another speed, the feet slide. Make the loop for the real speed.

**Upper body only:** `m.only_upper()`, and the legs keep the game's own walk.

## A whole fight

`flame motion make <id>` wrote one effect for all of it: a clip for each fighter, the ways they go, the camera with its cuts and, with Flame FX, weapons, threads, light and the effects of every blow. `flame build <id>`, `flame install <id> --into <game>`, then in a client script:

```lua
local stage = workspace.Rooftop            -- build/motion/<id>/set.rbxmx, inserted in Studio; its Root is the middle of the fight
local cast = Flame.Play("rooftop", {
	camera = "cinematic",                  -- without it the effect plays and the player's camera stays theirs
	bindings = { root = stage.Root.CFrame, red = redModel, blue = blueModel },
})
```

- `red` and `blue` are the names from `f.fighter`. Each is an R15 character **of block proportions** with its HumanoidRootPart anchored: a copy made for the scene, never a player's own character. Other proportions still play, but hands land beside the place.
- Clothes, hair and faces of the film are drawings for the film. In the game they are whatever your characters wear.
- The set is a model of plain parts. Use your own map instead and give its middle as `root`; walls that are hit must stand where the script has them.
- Start the sound in the same line: `Audio.follow(cast, "rooftop")` with Flame Audio.
- It plays on this player's screen. For everybody use `Flame.Net`, as above.

**What comes with it by itself**

| In the film | In the game |
|---|---|
| somebody cut in two (`act.split`, `f.finish` with a sword) | The character's own parts are divided along the blade's plane on this player's screen, with its shirt and trousers, flesh on both faces, and its arms where the blade crossed them. When the scene ends it is whole again. If Roblox refuses to divide a part, `cast.Warnings` says so and the body comes apart at the waist |
| `f.blood = False` | No blood, no wounds, nobody is cut in two. Roblox allows heavy realistic blood only in experiences with the 18+ label, and very graphic gore in none: say this one line to the person when their fight has a cut like that |
| a car (`f.car`) | Its body and its four wheels, made of plain parts that Flame moves. A car of the person's own cannot take their place yet |
| holes, cracks, dust and blood | Stay through every later shot |
| slow motion, shakes, light that goes out | Play as in the film |

To look at first in Studio, because it could not be tried yet: the clothing on the two halves, and whether the hidden body flickers for a frame at the cut.

## Playing it by asset ID instead

`flame motion export <id>` writes an `.rbxmx` with a KeyframeSequence: loop, priority and moments included, 30 poses a second. Open it in Studio, publish it from the Animation Editor under the right owner, and use the ID Roblox gives. An uploaded animation reaches all players by itself and can be mixed by speed with `AnimationTrack:AdjustSpeed`. That is the better way for the character's basic walk, run and idle. `track:GetMarkerReachedSignal("hit")` gives the moments; `Flame.Motion.Follow(track, cast, { "hit" })` ties them to an effect.

## When something goes wrong

| Message | Do |
|---|---|
| `no-weapon` | Say what is held: `Move("id", weapon="sword")` |
| `cut-off` | Two blocks want the body at the same time. Later `at` for the second one |
| `cycle-and-blocks` | A loop fills its move. Make a second move |
| `foot-slide` | The body moves without a step: `m.step`, or less `fwd` |
| `needs-module` | The effect uses drawing that only Flame FX has |
| nothing moves in the game | R15 only. `cast.Status`, `cast.Error` and `cast.Warnings` say why; an R6 character has no such joints |

None of this has been run in Roblox Studio by Flame's makers yet; the shipped Luau was checked in a simulated Roblox. Say so when you hand it over.
