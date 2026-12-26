# Decisions

| Decision | Why | What would change it |
|---|---|---|
| One compiled plan per quality tier, read by both the Python preview and the Luau runtime | The picture you approve and the effect that ships come from the same numbers. Shared formulas are held equal by golden data | |
| Randomness is resolved in Python and shipped as numbers | Same seed, same result, on every client | Plans get too large |
| Curves and choreography are closed-form functions of time | Any moment can be drawn or joined directly; frame rate and long pauses cannot change the outcome | |
| CPU texture recipes first; Blender only for shaders, smoke and meshes; Sculta only for hard-surface props | Works on any machine, builds in seconds | |
| Blender and Sculta run as separate programs, never bundled or imported | Keeps the core small. Sculta is GPL-3 | |
| Finished bakes are kept in `baked/` and always win over the local Blender | Different Blender versions give different smoke. The approved look must not change by itself | Delete the folder to rebake |
| Ribbons use Beams by default, EditableMesh is opt-in | EditableMesh needs permissions and memory that must be checked in the target place | A successful test in your place |
| Black-hole lensing is suggested with bent wisps, stretched detail and occlusion | Roblox gives effects no way to sample and distort the live scene | A documented Roblox feature |
| Destruction uses pieces cut ahead of time | Predictable cost, real inner faces, map pieces untouched | |
| Installs own one folder with a receipt of file hashes | Lets Flame update safely and refuse to overwrite anything it didn't write | |
| Images are uploaded as `Image`, only after approving a code tied to the exact files and owner | No surprise uploads, no wrong owner | |
| Upload answers that get lost are never retried automatically | A second try could create a duplicate asset | |
| Reviews compare revisions only when coverage and evidence match; a pin beats any score | A later or narrower review must not quietly win | |
| A wide cloth, and a long bending body, use live meshes when `dynamicSurfaces` is on, and simpler Beam or rigid stand-ins by default | Only a live mesh can keep paint in place while it folds and tears | A test in your place shows live meshes work there; then turn it on by default |
| Offline movies come from the same compiled plan as the game | A nicer picture made another way would prove nothing | |
| Budgets in `flame audit` are provisional targets | No device has been measured | Real phone profiles |

## Where this is going

Flame Engine is the base. Modules plug into it, are sold on their own, and each one comes with the engine included. The engine itself is not given away: you get it by buying any module. This repository holds the engine and three modules, **Flame FX**, **Flame Motion** and **Flame Audio**, and `scripts/wheels.py` builds one package for each. Not started, on purpose: **Flame 2D** (interfaces, 2D effects, anime frames), a graphical installer beside the command line, licence keys, and **Flame Library** (finished moves with film, stills and a frame-by-frame breakdown, where people can add their own).

What that means for work done today: the person using Flame is an AI agent acting for a developer, often with one short sentence to go on, so good defaults matter more than more options. Installing must fetch every tool by itself. Modules will call each other, so keep blocks independent, name moments with markers other modules can hang on, and keep film, stills and strips next to each effect in a form a library could take in.

## Flame Motion: why it is built this way

- **The timeline moved into the base.** Effect files, compiling, revisions, installing and the Luau for bodies, hands, paths and cameras were packed with Flame FX. Motion needs all of them and none of the drawing, so they now ship with the engine. No file changed its place in the repository; `scripts/wheels.py` decides which package it goes into.
- **Blocks with a moment, not keyframes.** An agent that writes joint angles gives an arm that moves on a body that does not. A block is told when the blow lands and brings the wind-up, the hips, the step and the settling with it.
- **Feet are planned in the world, not on the body.** They stay where they were put and the legs are solved from there. Sliding feet are the first thing that looks cheap.
- **Baked to plain clips.** The game needs no new code, and what the picture shows is what the game is given. A move takes a second or two to bake.
- **The checks find faults, not quality.** They see sliding, floors, flickers, balance and seams. Whether a move is good stays with eyes, and the guide says so.

## Flame Audio: why it is built this way

- **Everything is synthesized.** Recordings bring licences, downloads and other people's games' sounds. A generator brings a seed, a size and a material, so "the same, but bigger and colder" is a number and not a search. Your own files can still be mixed in.
- **Sounds are made ahead and shipped as files.** Roblox plays files well and synthesizes nothing. Variations, footsteps for each floor and engine layers are baked; the game only picks and crossfades.
- **A machine ear, kept in its place.** An agent cannot hear, and without any check it would hand over a "roar" that sounds like a truck. A small open network that names sounds catches exactly that. It judges likeness, never beauty, and every score that nobody listened for says so.
- **Generators were tuned by search against that ear,** in a faint room tone, because in dead silence it takes every short sound for a gunshot. The settings that came out are written into the generators with a reason beside them.
- **Silence and order are built in.** Agents pile things up. The mix holds everything back before the biggest hit, lets one group lead at a time, and makes room where a voice or falling glass sits.
- **`Sound` and `SoundGroup`, not the newer audio graph,** because they work beside whatever audio code a game already has.

## Where installed behaviour and expectations disagreed

- **Ubuntu's Blender 4.0.2 package** can't bake here: its fluid solver crashes, and outside its own Python path it can't find numpy. The official blender.org 5.3.1 build does all of it. `flame doctor` finds out by running a tiny job.
- **The pip `bpy` module** crashed in fluid bakes too, so Flame starts the Blender program instead.
- **Sculta's** `radial()` works on meshes only as an operation after a pipe, not as an `at=` list, and a list of meshes must be wrapped in `union([...])` to export.
- **Rojo** builds happily when a `$path` doesn't exist, so a successful build is not proof that a mapping is right. Flame checks its own paths.
- **Which way a flat Beam faces** isn't documented. One constant, `Native.beamRoll`, corrects it, and the test place has a card that shows the answer.
