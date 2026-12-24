# VFX pass 2: revision notes

Started from `b8cd0e4`, kept as the local tag `vfx-pass-2-baseline`. What each scene is and how to replay it is in [scenes.md](scenes.md).

## Added or fixed in Flame

Each of these is shared, not written for one shot.

| Change | Used by |
|---|---|
| `surface`: one wide sheet with folds, a moving accent, and torn pieces that keep their paint, position and speed | Threads, Silk, Silk proof |
| `spine`: one bending body with a jaw, scales and fins along a path | Moonlit |
| Places that ride on something: a blade tip, a mouth, a sheet | Crownfall, Moonlit, Silk |
| `fracture` that opens in two halves, holds, then shatters, with painted outside and cut faces | Crimson |
| `highlight` on a figure, and turning and moving fields on `card` and `shape` | Threads, Black hole |
| New art: painted silk, cut marble, craters, scales, water, gem facets, seals, brush strokes, winged sword, long smoke | All |
| Seal metalwork can break into its own sections (`portion`) | Solar |
| `flame render`: a movie from the same plan the runtime plays, with a check of every encoded file | All |
| Fallback warnings when Roblox can't make a live mesh | Moonlit, Threads, Silk |
| The head joint of a `spine` stays closed when the head turns | Moonlit |
| A surface facing the camera exactly no longer makes a bright bad pixel in offline renders | All |
| Cut stones no longer flicker while turning | Gilded, Crownfall |
| `flame preview --offline` draws cloth and serpents in plain facets, and `flame audit` checks them | Moonlit, Threads, Silk |
| Splash and brush-stroke art draws three to four times faster, with identical pictures | Moonlit, Crownfall, Solar, Gilded, Black hole |

## Only staging

Cameras, cuts, poses, lights, stage sets, colours and timing in the nine `effect.json` files and their clips. The sky, sea, arches and extra figures belong to the offline stage and don't ship with an effect.

## Reviews

An independent reviewer judged anonymous footage against the timed stills, without seeing code, test results, effort or earlier scores. Every reviewer worked from extracted frames, not live playback. Scores are out of 100 and are a review aid, nothing more.

| Scene | Round 1 | Round 2 | Round 3 | Changed after its last review |
|---|---:|---:|---:|---|
| Moonlit Breach | | 68 | 65 | Yes: neck no longer opens at the bite, water breaks before the teeth show |
| Crimson Eclipse | 65 | 66 | 74 | No |
| Solar Decree | 62 | 63 | 62 | Yes: wider beam, silver body, deeper gold, stray frame at 3.13 s removed |
| Gilded Verdict | 61 | 61 | 73 | No |
| Crownfall | 64 | 68 | 71 | No |
| Painted Threads | | 62 | 66 | No |
| Living Silk | 69 | | 74 | No |
| Black Hole | 68 | | 72 | Yes: a stone tips and dust slides in from the first moments, bad pixels at 4.67 and 7.00 s removed |

Different reviewers scored different rounds, so a few points either way mean little. The changes in the last column were checked by the author only, on frames. No scene reached 80, the mark for standing beside its reference.

Full reviews: [reviews](evidence/vfx-pass-2/reviews/). First candidate above, delivered version below:

![Moonlit Breach](evidence/vfx-pass-2/01_Moonlit_Breach.jpg)
![Crimson Eclipse](evidence/vfx-pass-2/02_Crimson_Eclipse.jpg)
![Solar Decree](evidence/vfx-pass-2/03_Solar_Decree.jpg)
![Gilded Verdict](evidence/vfx-pass-2/04_Gilded_Verdict.jpg)
![Crownfall](evidence/vfx-pass-2/05_Crownfall.jpg)
![Painted Threads](evidence/vfx-pass-2/06_Painted_Threads.jpg)
![Living Silk](evidence/vfx-pass-2/07_Living_Silk.jpg)
![Black Hole](evidence/vfx-pass-2/08_Black_Hole.jpg)

## Black hole against the earlier excerpt

Compared at ten matching times with the release aligned (1.00 s then, 6.50 s now). The contraction, the hanging point, the first star of light, the two rings and the cooling cracks land at the same distance from the release. The new take adds loose stones that lie on the floor from the first frame, a caster who braces and recoils, and dust that leaves with the wave. Its camera and setting differ on purpose, so this compares timing and shape, not one controlled variable.

## What is still weakest

| Scene | Weakness |
|---|---|
| Moonlit | Splashes look like upright ice spikes, not torn sheets of water |
| Crimson | The opening swing barely moves before the cut; big moon pieces are too smooth |
| Solar | The hand shot shows more back than arm, and the seal pieces look chunky |
| Gilded | The crystal is a neat post, not a wide jagged crown |
| Crownfall | The spiral is too tidy and the hit goes nearly white |
| Threads | Too much gold, too little violet fibre; the cooling fire splits into separate plumes |
| Silk | The cloth is one rounded shape, without the dark openings and sharp pleats of the still |
| Black hole | The release rings are smooth hoops, and stones are still falling at the end |

## Limits

- The animated references arrived as single still frames. Motion was matched to the timed stills and the written shot list.
- Nothing here has run in Roblox Studio or on a phone. The runtime checks use a simulated client.
- The movies show the cloth and the serpent as live meshes. In Roblox that needs `dynamicSurfaces`, which is off until tested; without it they use simpler stand-ins. [runtime.md](runtime.md) lists every difference.
- The offline picture approximates Roblox's lighting and blending.
