# The nine directed scenes

Eight finished scenes and one diagnostic. Each is an ordinary Flame effect: `examples/showcase/effects/<id>/effect.json` is the editable source, and one plan compiled from it drives both the offline movie and the Roblox runtime.

**What the movies are.** Rendered from Flame data outside Roblox by `flame render`, at 1280x720 and 60 frames a second, every frame drawn once. Studio verification is pending for all of them. The sky, sea, ruins and extra figures are the offline stage from each effect's `preview`; in a game your map and characters take their place.

## Replay

From `examples/showcase`. Rendering needs `pip install "flame-engine[render]"` and ffmpeg.

```bash
flame render living-silk
```

```bash
flame render living-silk --times 1.55,2.6,4.6 --size 640x360
```

In a game, after `flame install living-silk`:

```lua
Flame.Play("living-silk", { bindings = bindings, camera = "cinematic" }) -- leave camera out for normal play
```

`build/<id>/usage/<id>.client.luau` lists the bindings each scene needs.

## Index

| Movie | Effect | Length | Reference |
|---|---|---|---|
| `01_Moonlit_Breach` | `moonlit-breach` | 6.00 s | Timed stills |
| `02_Crimson_Eclipse` | `crimson-eclipse` | 6.40 s | Timed stills |
| `03_Solar_Decree` | `solar-decree` | 5.90 s | Timed stills |
| `04_Gilded_Verdict` | `gilded-verdict` | 4.60 s | Timed stills |
| `05_Crownfall` | `crownfall` | 3.90 s | Timed stills |
| `06_Painted_Threads` | `painted-threads` | 8.20 s | Timed stills |
| `07_Living_Silk` | `living-silk` | 6.00 s | One still and a written direction |
| `08_Black_Hole` | `black-hole-dusk` | 8.00 s | Stills of the earlier 1.67 s excerpt |
| `Silk_Proof` | `silk-proof` | 15.20 s | None; shows the cloth itself |

The animated references arrived here as single still frames, so motion was matched to the timed stills and the shot list, not to the moving originals.

## Staging

| Scene | Caster and target | Layers, near to far | Direction | Cuts (s) | Holds | Brightest | First physical consequence | Last thing left |
|---|---|---|---|---|---|---|---|---|
| Moonlit | Lower left; five figures upper centre | Caster and swell; creature and splashes; moon and cloud | Right to left | None, one pull-back at 1.75 | Calm to 0.35 | Bite, 1.70 | Water splits at 0.40 | Ripples round the caster |
| Crimson | Left; dummy centre | Dummy; caster; moon | Low left to high right | 0.25, 3.65, 4.25 | Hairline 1.15 to 1.95 | Stroke, 0.8 | Halves part at 1.95 | Caster against embers |
| Solar | Beside the column | Stones; seals; horizon | Upward, then outward | 0.70, 2.30, 3.15, 5.00 | Cool squeeze 3.15 to 3.55 | Release, 3.8 | Stones thrown at 3.6 | Star glints |
| Gilded | Lower left; gem centre | Flying gems; gem and rings; dark floor | Around, in, then out | 0.15, 2.32 | Gold point 2.1 to 2.6 | Nucleus, 2.9 | Tower falls in at 1.95 | Chips over rings |
| Crownfall | Lower left; mark right of centre | Caster; sword; arches | Down | None | Point-down pause at 2.1 | 2.60 | Floor breaks at 2.45 | Slabs and dust |
| Threads | Lower left; hanging dummy | Caster; cloth; dark | Left to right, then up | None | Near-black 5.05 to 5.25 | 5.45 | Cloth strains at 3.15 | Violet streaks |
| Silk | Lower left; figure in the fold | Near lip; figure; rear crest | Outward from the anchors | None | Pose 1.8 to 3.3 | 3.6 | Fold resists at 3.3 | Warm flecks |
| Black hole | Left; core centre right | Slabs; caster; core; ruins | Inward, then outward | None | Point 6.2 to 6.5 | 6.55 | Stone tips at 0.15 | Cooling cracks |

## Cloth that keeps its paint

The torn pieces of a `surface` stay at their own place on the picture. [silk-landmarks.json](evidence/vfx-pass-2/directing/silk-landmarks.json) lists, for every piece in `living-silk` and `silk-proof`, where its middle sits on the whole cloth and on the torn piece at the instant it breaks, and where it is a quarter second later. The gold fork and the dot beside it are followed too. The gap at the break is 0 studs in every row. `silk-proof` is the second test: a moving hand anchor, no camera cut.

## Directing notes, tried on copies

`python tests/directing.py <folder>` applies each note to a copy, measures it and draws both versions. The nine scenes themselves are untouched.

| Note | What changed | What stayed |
|---|---|---|
| Silk: gold current twice as fast | Current 2.0 times faster | Cloth, fork, camera and tear frame: 0 studs, 0 s |
| Threads: hold the figure 0.30 s longer | Every marker from the blackout on moved 0.30 s; 39 later layers followed | Everything up to the hold |
| Crownfall: target 4 studs right | All 84 placed layers moved exactly 4 studs | Impact at 2.45 s, camera, the tracer's start at the caster |
| Black hole: slab resists longer | Breaks free at 3.95 s instead of 3.13 s | Core, pose, camera, release at 6.50 s; dust still leads; largest step 0.94 studs |

[Pictures and measurements](evidence/vfx-pass-2/directing/).
