# Roblox Studio and uploads

None of this has been run against a real Studio or a real Roblox account yet. The installer, harness scripts and upload client are tested against simulated versions of both.

## First run (about ten minutes)

```bash
cd examples/showcase && flame preview impact-spray --studio
```

1. Open `examples/showcase/build/studio/impact-spray/harness.rbxl` in Studio and press Play. It is a separate test place, with its art included, so nothing is uploaded and your game is not touched.
2. **F** plays, **C** cancels, **G** plays the directed camera, **V** changes view, **T** changes quality, **N** shows it to everyone through the server.
3. Look at the arrow on the calibration card by the spawn. Roblox does not document which way a flat Beam faces. If the arrow is edge-on or dark, put the angle printed on its sign into `Native.beamRoll` in `runtime/roblox/Flame/Core/Native.luau`. That one value corrects every flat beam.
4. Cancel, play again, and check that nothing is left behind and the Output window has no red lines.

An agent connected to Studio's MCP server can do the same from `steps.json` in that folder: it pauses the scene at exact times and takes the pictures. Then:

```bash
flame capture impact-spray --import <folder with the pictures and JSON answers>
```

A picture counts only with the scene time that Studio reported.

## Installing

`flame install <id> --into <game>` manages one folder, `flame/`, and nothing else. It shows the Rojo mapping it needs, and edits your project file only with `--map`. If a managed file was edited by hand, or something else is already called Flame, it stops, changes nothing and names the files. A failure part-way puts everything back. `flame remove` takes away one effect; the shared runtime goes with the last one.

`flame install <id> --studio` writes scripts for an open place, following the same rules, as one undo step. Add `--place <id>` to refuse any other place.

## Sound

Roblox plays a sound only once it is an asset on somebody's account, so this step is yours. Flame never uploads audio.

1. `flame audio export`, then import the OGG files from `build/audio-pack/sounds` in Studio's Asset Manager. Every import costs one of your account's monthly audio imports, so start with three or four files.
2. Give Flame the numbers Studio shows: `flame audio ids boom-1=<id> ...`, then `flame audio export` again and add the three modules as its `INSTALL.md` says.
3. Press Play and listen for: a sound at a part that gets quieter as you walk away; `Audio.hit` on two materials; an engine from standstill to full speed without a jump between its layers; `Audio.zone` when you walk in and out; the music stepping back when something big goes off.
4. The Output window names every sound that has no number yet. A new upload stays silent while Roblox checks it.

What to tell your agent: which of these you heard, and what was too loud or too quiet beside the rest of your game. `"level"` in `sounds/game.json` changes one sound without making it again.

## Uploading images

Uploading is the only step that sends anything to Roblox.

```bash
flame assets upload impact-spray --owner user:<your id>
```

This sends nothing. It lists the images, sizes and owner and gives a code. To go ahead, set `FLAME_ROBLOX_API_KEY` in your shell (an Open Cloud key with asset read and write; never in a file here) and repeat the command with `--approve <code>`. The code covers exactly those files and that owner. If Roblox's answer is lost, Flame says so and will not send again; check your inventory and record the ID with `flame assets map`. Then build with `--owner` to use the IDs.

Until images have IDs, a shipped effect uses built-in stand-ins.
