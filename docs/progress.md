# Progress

Updated 24 December 2026. Runtime and toolkit 0.1.0.

| Milestone in the brief | State |
|---|---|
| 0 Reconnaissance, 1 Offline foundation | Done |
| 2 First Studio round trip | **Open.** Test place, scripts and steps are ready; nobody has run them in Studio |
| 3 Asset workers, 4 Smoke and textures | Done offline. How the art looks in Studio is open |
| 5 VFX depth | Done offline and in simulated Roblox |
| 6 Black hole | Both versions built, reviewed and revised from pictures. Studio and phone are open |
| 7 Review and delivery | Done on test games. A real Studio install and a real upload are open |
| 8 Production VFX | Packaging, docs and samples done. Profiling is open and needs a device |
| 9 Flame Motion | Clips, reaching, paths and camera work in simulated Roblox. A real character is open |

## VFX pass 2: directed scenes

Eight scenes and one diagnostic, 1280x720 at 60 fps, rendered from Flame data outside Roblox. Notes, scores and evidence: [vfx-pass-2.md](vfx-pass-2.md). Staging and replay: [scenes.md](scenes.md). Studio playback of all nine is open.

## VFX pass 3: the engine itself

An authoring kit, a guide, a critic loop and a renderer that let an AI agent build a move from a short prompt, tested on agents that knew nothing about it. Eight scenes at 1280x720 and 60 fps, rendered outside Roblox. Notes and results: [vfx-pass-3.md](vfx-pass-3.md). Studio playback is open here too.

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

`pytest -n 4 --dist loadfile`, with Blender 5.3.1, Sculta 0.5.0, Lune, Rojo and StyLua present: 175 passed, none skipped or failed. The Luau code also passes luau-lsp's type check against real Roblox types.
