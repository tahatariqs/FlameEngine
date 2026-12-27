# Into the game

Everything expensive happens here, on the developer's machine. The game only plays small files.

1. `flame audio game` writes `sounds/game.json`: which sounds go in, how many takes, footsteps by material, menu sounds, engines, zones, music. Fill in what the game needs and delete the rest. It explains itself.
2. `flame audio export` renders all of it into `build/audio-pack/`: OGG files, the runtime `FlameAudio`, a list `FlameSounds`, an empty list of asset IDs `FlameSoundIds`, and `INSTALL.md` for the person.
3. The person imports the OGG files in Studio (Asset Manager, bulk import) and gets one ID per file. **Only they can do this; it uses their account.** Put the IDs in with `flame audio ids boom-1=123456 ...` or `flame audio ids --from list.txt`, then export again. Until then the sounds are silent and the game says which are missing. Never write a made-up ID.
4. Put the three modules in ReplicatedStorage, with Rojo or by hand.

```lua
local Audio = require(game.ReplicatedStorage.FlameAudio)
Audio.play("explosion", part)                       -- LocalScript: here. Server Script: for everyone
Audio.play("explosion", position, { size = 1.5 })   -- deeper, louder, farther
Audio.play("punch", part, { from = "hit" })          -- starts on the blow, without the swing before it: for a hit found by a hitbox
Audio.hit("sword", raycastResult, position)         -- picks sword-metal, sword-wood, ... if packed
local hum = Audio.loop("shield", part); hum:stop(0.5)
Audio.footsteps(character)                          -- matches the floor, replaces Roblox's own
Audio.buttons(playerGui)                            -- every button, also later ones; { press = "click" } to use a sound of your own
Audio.play("coin")                                  -- no place given: in both ears, for menus
Audio.zone("cave", workspace.CaveZone, 1)           -- walk in, the air changes
local e = Audio.engine("kart", chassis); e:start(); e:drive(speed, throttle, topSpeed, slip)   -- drive: every frame; start: turns the key
e:nitro(true); e:nitro(false)                       -- with "nitro": true for that engine in game.json
Audio.music("calm"); Audio.music("fight", { onBeat = true }); Audio.intensity(0.8)
Audio.volume("Music", 0.4)                          -- for an options menu
Audio.follow(Flame.Play("sea-dragon", { bindings = { origin = cf } }), "sea-dragon", cf)  -- a Flame FX cast with its sound
```

**Engines** in `game.json` make themselves: `{"kart": {"idle": 900, "redline": 7500, "cylinders": 4, "turbo": 0.8, "nitro": true}}` gives loops for every speed, wind, road, tyres, gear changes, a start and backfires. Any part can be a sound of your own instead: `"skid": "my-skid"`. **A supercar:** `{"cylinders": 10, "idle": 1000, "redline": 8300, "lead": true}` puts a real V10 in front (8 is a raw V8), with a real exhaust under it, its start, gear changes, tyres and a crackle when the driver lifts off. The doors are two sounds of their own: `s.car_door(0.3, kind="open")`.

**Their code already plays sounds by name**, like `Sounds.play("punch")` when the animation starts? Then the file has to begin where the animation begins: put `hit` at the second the blow lands in their animation, and leave the call alone. If it is called when the hitbox finds somebody, put `hit` at 0.02.

It keeps itself in order: limits per sound and group, nothing played that is too far to hear, far blasts arrive late and dull, big sounds push small ones down, the same take never twice in a row. Existing sounds in the game are not touched. `Audio.start({ occlusion = true })` also muffles what is behind walls.

It uses `Sound` and `SoundGroup`, so it works beside any existing audio code. It has been tested against a simulated client, not in Studio: ask the person to try it and tell you what they hear.

**How loud?** Each group has its level: fights lead, places stay under them. A `loudness=` in a sound's script counts too, so a slam made at -13 stands 13 dB over a hum made at -26, whatever group they are in. `"level": 3` in `game.json` moves one sound, `Audio.volume` a whole group.

**Limits of Roblox:** files up to 7 minutes and 20 MB, mono or stereo, 48 kHz at most. Flame checks these. New accounts can import fewer files a month than ID-verified ones, so pack only what the game uses.
