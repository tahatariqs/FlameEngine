# The directed scenes

Eight finished moves and one diagnostic. Each is a short script, `examples/showcase/effects/<id>/scene.py`, written with the blocks of `flame kit`. Running it writes `effect.json`, and one plan compiled from that drives both the offline movie and the Roblox runtime. They double as worked examples: when a new move needs a creature, a storm, a cleaved planet or a cloth, look at how one of these does it.

**What the movies are.** Rendered from Flame data outside Roblox by `flame render`, at 1280x720 and 60 frames a second, every frame drawn once. Studio verification is pending for all of them. The sky, sea, ruins and hanging people are the offline stage from each effect's `preview`; in a game your map and characters take their place.

## Replay

From `examples/showcase`. Rendering needs `pip install "flame-engine[render]"` and ffmpeg.

```bash
flame make living-silk
```

```bash
flame render living-silk
```

```bash
flame look living-silk --times 1.55,2.6,4.6
```

In a game, after `flame install living-silk`:

```lua
Flame.Play("living-silk", { bindings = bindings, camera = "cinematic", ground = workspace.Arena.Floor })
```

`build/<id>/usage/<id>.client.luau` lists the bindings each scene needs. Leave `camera` out for normal play and `ground` out if nothing should open the floor.

## Index

| Movie | Effect | Length | What happens | Look here for |
|---|---|---|---|---|
| `01_Black_Hole_v2` | `event-horizon` | 9.6 s | A spark becomes a black hole that eats the ground, then lets go of all of it | `s.black_hole`, `s.upheaval`, `s.domain`, debris in many sizes, the layered crater |
| `02_Red_Moon` | `crimson-eclipse` | 6.4 s | One stroke cuts the moon in two; the halves hang open and burst | `s.cleave`, light from a huge body on the floor |
| `03_Crownfall_Sword` | `crownfall` | 6.2 s | A giant sword whirls inside a storm of strokes and drops | `s.whirl`, a sculpted weapon, impact frame, rock teeth |
| `04_Golden_Seals` | `solar-decree` | 7.0 s | Seals stack up round a pillar, squeeze and let go | `s.seal`, `s.shatter_seal`, `s.helix` |
| `05_Emerald` | `gilded-verdict` | 7.0 s | A crystal grows round its victim, is bound in gold and shatters | `s.crystal`, `s.nucleus`, `s.helix` |
| `06_Painted_Threads` | `painted-threads` | 8.4 s | Threads pull a cloth round the target; it burns, then the blast | `s.veil`, `burn`, `s.fireball` |
| `07_Living_Silk` | `living-silk` | 7.3 s | A great painted cloth is torn open around the target | own shader art in `art/`, tearing, `s.scraps` |
| `08_Moonlit_Serpent` | `moonlit-breach` | 7.2 s | A sea dragon bursts out, eats five floating people and dives | `s.creature`, `s.water_body`, `s.splash`, `s.ripple` |
| | `silk-proof` | 15.2 s | Diagnostic: the cloth itself, slowly | |

`black-hole-dusk` is the earlier black hole of pass 2, kept as it was.

## Cloth that keeps its paint

The torn pieces of a `surface` stay at their own place on the picture, and each starts exactly where it was in the whole cloth, at the speed it already had. `tests/test_scenes.py` checks that; `silk-proof` shows it with a moving hand anchor and no camera cut.

## Directing notes, tried on copies

`python tests/directing.py <folder>` applies each note to a copy, measures it and draws both versions. The scenes themselves are untouched. Two notes are a changed line in `scene.py`, two are edits to the data.

| Note | What changed | What stayed |
|---|---|---|
| Silk proof: gold current twice as fast | Current 2.0 times faster | Cloth, fork, camera and tear frame: 0 studs, 0 s |
| Threads: hold the dark before the blast 0.30 s longer | The blast and all 104 layers after it moved 0.30 s | The 40 layers before the dark |
| Crownfall: the sword lands 4 studs further right | Sword tip and 165 layers moved exactly 4 studs | Every start time and the camera |
| Black hole (dusk): slab resists longer | Breaks free at 3.95 s instead of 3.13 s | Core, pose, camera, release at 6.50 s |

Pass 2's first versions of these scenes, their reviews and measurements are in [vfx-pass-2.md](vfx-pass-2.md).
