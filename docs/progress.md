# Progress

Updated 26 December 2026. Flame FX 0.1.0, Flame Motion 0.1.0, Flame Audio 0.1.0.

| Milestone in the brief | State |
|---|---|
| 0 Reconnaissance, 1 Offline foundation | Done |
| 2 First Studio round trip | **Open.** Test place, scripts and steps are ready; nobody has run them in Studio |
| 3 Asset workers, 4 Smoke and textures | Done offline. How the art looks in Studio is open |
| 5 VFX depth | Done offline and in simulated Roblox |
| 6 Black hole | Both versions built, reviewed and revised from pictures. Studio and phone are open |
| 7 Review and delivery | Done on test games. A real Studio install and a real upload are open |
| 8 Production VFX | Packaging, docs and samples done. Profiling is open and needs a device |
| 9 Flame Motion | A module of its own since 26 December: [motion.md](motion.md). Works offline and in simulated Roblox. A real character is open |

## VFX pass 2: directed scenes

Eight scenes and one diagnostic, 1280x720 at 60 fps, rendered from Flame data outside Roblox. Notes, scores and evidence: [vfx-pass-2.md](vfx-pass-2.md). Staging and replay: [scenes.md](scenes.md). Studio playback of all nine is open.

## VFX pass 3: the engine itself

An authoring kit, a guide, a critic loop and a renderer that let an AI agent build a move from a short prompt, tested on agents that knew nothing about it. Eight scenes at 1280x720 and 60 fps, rendered outside Roblox. Notes and results: [vfx-pass-3.md](vfx-pass-3.md). Studio playback is open here too.

## Flame Audio

A second module, sold on its own: original sound, synthesized from a short script, checked, mixed and packed for Roblox. What it does and what is proven: [audio.md](audio.md). Eight finished films have a version with sound in [`videos/flame-audio`](../videos/README.md). The owner has listened to the clips and says they sound good; there has been no wider listening test, and nothing has played in Studio.

| From the brief | State |
|---|---|
| Synthesis, processors, layered recipes, seeds and takes, words like *heavier* and *colder* | Done, tested offline |
| Machine-readable checks, pictures, critic rounds, versions, comparison at equal loudness | Done, tested offline |
| Reference library with reasons and mistakes to avoid; saving your own | Done |
| Your own recordings, with licences and credits | Done |
| Materials, engines, zones, mixing groups, music playback | Done offline and in simulated Roblox; Studio is open |
| Events from Flame FX, in films and in the game | Done offline and in simulated Roblox; Studio is open |
| Motion | A sound starts from the moments of a move: `flame audio start <id> --effect <move>` |
| 2D | A meeting point only, on purpose |

## Next step

On a computer with Roblox Studio:

```bash
cd examples/showcase && flame preview impact-spray --studio
```

Open the `harness.rbxl` it names, press Play, press F, and read the calibration card. [studio.md](studio.md) has the rest. After that: `black-hole` the same way, then one real phone.

## Known limits

- Offline pictures don't match Roblox's lighting or blending.
- Budgets in `flame audit` are targets until a device is measured.
- The black hole's latest revision has not been reviewed; the last reviewed one scored 73 of 100, "needs work".
- Blender is needed to change smoke, simulated water and a few older meshes, not to use what is already baked. Flame fetches it when it is missing.

## Tests

With the two fights of Flame Motion, on 26 December 2026, on a machine without Blender and Sculta: the suite was run in parts, not in one clean go. Every test that failed on the way (block lists that lacked the new blocks, an old schema file, a package without `rigs.py`, a wrong assumption in a new test) was corrected and then passed; tests that had passed were not all run again after the last small changes. Three were skipped for the two missing tools.

`pytest tests -n 4 --dist loadfile` on 25 December 2026, with Blender 5.3.1, Sculta 0.5.0, Lune, Rojo and StyLua present: 760 passed, none skipped or failed. The Luau code also passes luau-lsp's type check against real Roblox types.
