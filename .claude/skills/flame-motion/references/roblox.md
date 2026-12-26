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
