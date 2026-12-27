# What is proven, and how

Updated 26 December 2026. Four kinds of evidence are kept apart:

- **Offline**: computed or drawn here by Python.
- **Simulated Roblox**: the shipped Luau, unmodified, run by Lune against stand-in instances that reject properties Roblox doesn't have. Not Studio.
- **Studio**: a real run in Roblox Studio. **There is none yet.**
- **Device**: a real phone. **There is none yet.**

| Capability | State | Evidence |
|---|---|---|
| Project files, validation, migration, locks, revisions, restore | Verified offline | `tests/test_project.py`, `tests/test_timeline.py` |
| CPU textures, atlases, supplied images and meshes | Verified offline | `tests/test_assets.py` |
| Blender shader, smoke, mesh and fracture jobs | Verified with Blender 5.3.1 | Finished bakes in `examples/showcase/baked` |
| `flame setup` fetching Blender by itself | Verified on Linux: 387 MB from download.blender.org, checked against the published checksum, unpacked and running in 41 s, with no Blender on the machine and none installed for it. Windows and macOS: open | A clean customer install, then a mesh built with the downloaded copy |
| Sculta props | Verified with 0.5.0 | Benchmark below |
| Rebuilds redo only what changed | Verified offline | `tests/test_incremental.py` |
| Python and Luau compute the same curves and paths | Verified, simulated Roblox | Shared golden data; a deliberate error is caught |
| All effects of the showcase start, run, stop and clean up in all four tiers, 100 casts without a leak | Verified, simulated Roblox | `tests/test_luau.py` |
| Late join, cancel, two players, camera return, loops, long pauses | Verified, simulated Roblox | Same |
| Install, update, conflict, failure half-way, removal | Verified on test games; Rojo builds the packages | `tests/test_delivery.py` |
| Upload approval, retries, lost answers, moderation, owner separation | Verified against a local fake of Open Cloud | `tests/test_uploads.py` |
| Audit and blind review | Verified offline; used twice for real, below | `tests/test_review.py` |
| Four packages, no file in two of them, each module working without the others | Verified offline | `tests/test_packages.py` |
| Motion: every block bakes, loops close, blows land in front at the asked time, planted feet hold still, the six examples have no open notes | Verified offline | `tests/test_motion_kit.py` |
| Motion: the six examples play in all four tiers, and Luau reaches the same joints as Python | Verified, simulated Roblox | Same |
| Fights: who should be hit is hit, bodies stay out of each other within a quarter stud, moments, effects and sounds fit the movement, effects end at their cut | Verified offline | `tests/test_fight.py` |
| Fights in the game: a small one is compared in the tests in two tiers; the two of 44 s were each compared at 160 random times, bodies within 0.14 stud of the films, no warnings, nothing left over (26 December 2026) | Verified, simulated Roblox | Same, and [motion.md](motion.md#what-is-proven) |
| How the motion *looks*, on a real avatar and to a person | **Open.** An agent looked at pictures; nobody has scored it | [motion.md](motion.md#what-is-proven) |
| Sound: same seed same result, levels, peaks, seamless loops, timing against the film, licences | Verified offline | `tests/test_audio.py` |
| Sound: every packed file, engine, zone, track and followed effect plays, stops and leaves nothing | Verified, simulated Roblox | `tests/test_audio_game.py` |
| How the sound *sounds* | The owner of Flame says the clips sound good (25 December 2026): one person, no scores. Otherwise a small network says what a sound resembles, no more | [audio.md](audio.md#what-is-proven) |
| Sound in Roblox | **Waiting for Studio** | |
| Look, brightness and blending in Roblox | **Waiting for Studio** | |
| Which way flat beams face | **Waiting for Studio** | Calibration card, [studio.md](studio.md) |
| Studio installer, Undo, harness, captures | **Waiting for Studio** | Scripts tested in simulated Roblox only |
| EditableMesh ribbons | **Experimental**, off by default | Needs a test in the target place |
| Real uploads and image IDs | **Waiting for a key and approval** | |
| Frame time and memory on phones | **Waiting for a device** | Budgets are targets, not measurements |
| True bending of the background around the black hole | **Unsupported** by Roblox | Suggested with wisps, stretch and occlusion |

## Black hole

![Player view](evidence/black-hole-high-player.png)
![Phone, low quality](evidence/black-hole-low-phone.png)

**The follow-up note.** *Keep the disk, camera, pose and impact time. Bigger core. Debris slower at first, faster at the end. One last violet fork half a beat before release. Readable on a phone.*

![Before and after](evidence/black-hole-note.png)

| Changed | From | To |
|---|---|---|
| `core.size`, `rim.size` at the three held keys | 8.0 to 8.4; 10.3 to 10.8 | 1.2 times larger |
| `stones.angle` at `collapse` | 470° | 310°, then faster to the same 760° |
| `stones.radius` | Four steps | Stays out longer, arrives at the same time |
| `fork-last` | | New, 6.25 to 6.5 s. Half of the 0.5 s beat |

The locked layers and the release time were untouched, and no art was remade. `tests/test_flagship.py` checks all of this. The edit lives in `tests/edits.py`; the shipped example is the version before the note.

**Blind reviews.** Two fresh agent sessions each saw only a folder of neutrally named offline pictures.

1. Revision r006: 69 of 95 points scored, needs work. Main notes: the build doesn't grow, the crease looks like a flat picture unconnected to the hand, the pause looks like an icon.
2. After changing those, r009 against r006 in random order: **73 against 66**, better but still needs work. Its notes (centred crease, visible fold, a ring on phones) went into r011, which nobody has reviewed.

They judge shape and timing from schematics. They say nothing about Roblox lighting, and a person's view outranks both.

## Sword strike

*More energy along the blade and a stronger ground response. Leave the shape and camera alone.* The blade, spiral, dial, camera and impact time were locked.

![Before and after](evidence/spectral-sword-note.png)

## Sculta and Blender

Three props built from equivalent scripts (`python tests/benchmark_geometry.py`), median times on this machine:

| Prop | Tool | Cold | Warm | Peak memory | Script | Triangles |
|---|---|---:|---:|---:|---:|---:|
| Guard | Sculta | 5 ms | 5 ms | 14 MiB | 327 chars | 212 |
| | Blender | 824 ms | 68 ms | 285 MiB | 1066 | 172 |
| Ring with 24 lugs | Sculta | 25 ms | 25 ms | 13 MiB | 148 | 3456 |
| | Blender | 1230 ms | 455 ms | 307 MiB | 583 | 3456 |
| Eight shards | Sculta | 5 ms | 5 ms | 14 MiB | 337 | 256 |
| | Blender | 828 ms | 62 ms | 283 MiB | 656 | 256 |

Everything arrived watertight, the same size, and within 1% in volume. Sculta always starts fresh, so its warm time is its cold time. Its scripts needed two corrections first, Blender's none. Sculta is the better choice for small hard-surface props; Blender stays for smoke, shaders, fracture, rigs and detailed meshes. Script length is only a rough stand-in for effort.

![Sculta above, Blender below](evidence/geometry-benchmark.png)

## Build times here

| | Nothing cached | One colour changed | Nothing changed |
|---|---:|---:|---:|
| `impact-spray` | 0.25 s | | 0.06 s |
| `black-hole` | 8.5 s | 0.8 s | 0.5 s |

The slow job is rendering the `smoke-pulse` smoke in Blender: about three minutes, already done and kept in `baked/`.

## VFX pass 2

First and delivered versions, blind reviews, directing notes and cloth landmarks are in [vfx-pass-2.md](vfx-pass-2.md).
