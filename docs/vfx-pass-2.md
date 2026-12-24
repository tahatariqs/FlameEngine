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
| Cut stones no longer flicker while turning | Gilded, Crownfall |

## Only staging

Cameras, cuts, poses, lights, stage sets, colours and timing in the nine `effect.json` files and their clips. The sky, sea, arches and extra figures belong to the offline stage and don't ship with an effect.

## Reviews

An independent reviewer judged anonymous footage against the timed stills, without seeing code, test results, effort or earlier scores. Every reviewer worked from extracted frames, not live playback. Scores are out of 100 and are a review aid, nothing more.

SCORES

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

## Limits

- The animated references arrived as single still frames. Motion was matched to the timed stills and the written shot list.
- Nothing here has run in Roblox Studio or on a phone. The runtime checks use a simulated client.
- The offline picture approximates Roblox's lighting and blending.
