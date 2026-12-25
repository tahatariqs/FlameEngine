# VFX pass 3: the engine itself

Started from `714377e`, kept as the local tag `vfx-pass-3-baseline`. The goal of this pass was not eight better clips. It was an engine that lets a Claude who has never seen it build a move of that quality from a prompt and a simple reference. The eight scenes were rebuilt to find out what the engine lacked; what they needed went into the engine, not into the scenes.

## What a move is made of now

| New | What it does |
|---|---|
| `flame.kit` | Sixty-odd ready-made blocks: a black hole, a cleaved planet, a whirling weapon, a crystal, cloth, a sea dragon, seals, blasts, craters, debris, splashes, poses, shots, shakes. Each comes with wind-up, overshoot, light, debris and aftermath by default. `flame kit` lists them, `flame kit <block>` explains one |
| Whole powers in the kit | `hydra` (several heads, chest, wings), `roar`, `ray`, `aura`, `strike`, `tornado`, `meteor`, `time_stop`, `freeze`, `hitstop`, `shatter` for any mesh. Added while watching what beginners ask for |
| `flame setup` | Finds Blender and ffmpeg and fetches what is missing into Flame's own folder |
| `flame make <id>` | Starts a move as a script, or runs the script and writes `effect.json` |
| `flame paint`, `src/flame/art/` | Twenty-odd paintings as small shaders, each recoloured by a palette, and a way to write your own. Flipbooks too |
| `flame.sculpt` | Own meshes in Python: blades, feathers, slabs, spikes, tubes, revolved and extruded shapes |
| `flame look`, `flame watch`, `flame study` | Stills in seconds; the move in motion with measured notes (stiff, small, dark, lifeless, no hit); a reference taken apart the same way, and the two compared |
| `flame critic` | Three rounds with a critic who never sees the code. Every round is saved and the best scored one comes back. Flame never scores anything itself |
| Film that is remembered | Every finished second is kept. A render that was cut off goes on, the critic uses the film `flame watch` drew, and a change redraws only the seconds it touches |
| `flame guide` | How to direct, build, paint and ship a move. The same text is the skill an agent finds in a new project |

## What the renderer and the effect format learned

- Eases that wind up, overshoot, ring and bounce; people that float and struggle; cameras that breathe, shake, tilt and punch in.
- Debris in many sizes and kinds from one layer, that lands, hops, rests, or falls into the hole; layered craters in a floor that is really open.
- Ink-shaded creatures with glowing marks, feelers and fins that lag; crystal, hot skins, glowing edges; burning and glass cloth; torn fire.
- A sea with swell, glow and foam, painted splashes, and water simulated in Blender around the true motion of a creature.
- Black-and-white impact frames, zoom punch, colour split, picture bending round a hole, bloom that lights the floor.

## Into Roblox

Every one of those looks was given a native counterpart, listed in [runtime.md](runtime.md): Neon edge strips, decals with their own light on meshes, a floor opened for one player, water as a run of meshes. A few have none, and the table says which. The simulated runtime plays all of it; Studio has not.

## The scenes

Contact sheets of the delivered 720p60 movies, twelve even moments each. What each one shows is in [scenes.md](scenes.md).

![Black hole](evidence/vfx-pass-3/01_Black_Hole.jpg)
![Red moon](evidence/vfx-pass-3/02_Red_Moon.jpg)
![Crownfall](evidence/vfx-pass-3/03_Crownfall_Sword.jpg)
![Golden seals](evidence/vfx-pass-3/04_Golden_Seals.jpg)
![Emerald](evidence/vfx-pass-3/05_Emerald.jpg)
![Painted threads](evidence/vfx-pass-3/06_Painted_Threads.jpg)
![Living silk](evidence/vfx-pass-3/07_Living_Silk.jpg)
![Moonlit serpent](evidence/vfx-pass-3/08_Moonlit_Serpent.jpg)

The person who asked for them scored three so far: black hole 9.5 of 10, red moon 9.5, sword 10.

## Tested on Claudes that had never seen it

The rule for this module is that a small, sloppy prompt has to be enough. So fresh Claudes were given an installed copy of Flame, an empty game folder and one message, nothing else. They could not see this repository's history or the showcase scripts.

| Prompt | What came out | What it changed in the engine |
| --- | --- | --- |
| "Make me a cool 3 headed … water dragon …", round 1 | A finished film, but bare necks and flat water | Ready-made hydra with chest and wings, geysers, water that opens before a face |
| The same words, round 2 | Better heads and wings; water still in the way of the faces | Water keeps off the lens, mouths with depth, sea colours for water creatures |
| The same words, round 3 | [`01_Three_Headed_Dragon.mp4`](../videos/beginner-tests/01_Three_Headed_Dragon.mp4): pier, lantern, three roaring heads, lightning | Peaks near 2,600 particles, too heavy for a live game: that warning now belongs in every report |
| A long brief from an "advanced developer" with exact seconds and colours | [`02_Umbral_Shogun_detailed_prompt.mp4`](../videos/beginner-tests/02_Umbral_Shogun_detailed_prompt.mp4): every beat on its second, one gold cut | It had asked for a long split in the ground and only round craters existed: chasms were added |
| "i need a fire punch move for my anime fighting game. he like charges his fist with crazy fire then punches the ground and everything blows up. make it look sick. give me the mp4" | [`03_Fire_Punch.mp4`](../videos/beginner-tests/03_Fire_Punch.mp4) | A held frame stopped the world but not the one who hit, and crashed next to a moving caster: both work together now. About 1,600 particles and 36 lights at its peak, over the suggested limits |
| "can u make an ice queen ultimate for my game, she freezes everyone around her and then all the ice breaks. gimme the mp4 when done" | [`04_Ice_Queen.mp4`](../videos/beginner-tests/04_Ice_Queen.mp4) | Shattered pieces were hollow shells, 42 of them flagged by the audit; every piece now has a back and a rim, and the same scene audits without errors (25 warnings, mostly about its size). About 680 parts and 940 particles, over the suggested limits, with one very bright flash |

Nobody scored these films; the author of this page looked at every one of them, which is not the same as an independent score.

## Critic rounds

The serpent was the scene its owner liked least, so it went through three rounds of `flame critic`: a fresh Claude sees the movie and stills, not the code, and scores them.

| Round | Score of 100 | What it asked for first |
| --- | --- | --- |
| 1 | 62 | A bite you can see, splashes that fall, a jaw that is not grey blocks |
| 2 | 74 | A flash and a held frame on the bite, water that opens instead of a block |
| 3 | 74 | A wind-up before the lunge, a breath of quiet before the breach, a tail slap that sets off the last column |

Round 3 fixed what round 2 named and gained on impact and light, but lost as much on motion and staging. Its list is still open.

## Limits

- Nothing here has run in Roblox Studio or on a phone. The runtime checks use a simulated client.
- Pictures need one upload before a game can show them; meshes need the Mesh / Image API or an import. Until then stand-ins are drawn.
- The heavy scenes use 700 to 1,100 parts at high quality. `medium` halves the loose stones, `low` and `emergency` go much further. None of it has been timed on a device.
- The offline picture approximates Roblox's lighting. Picture bending, reflections, grain, colour split and ink lines exist only there.
