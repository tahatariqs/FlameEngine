# Research notes

Read on 24 December 2026. The brief's own reading list is in section 21 of [BRIEF.md](BRIEF.md); this page lists only what was opened while building.

| Source | Used for |
|---|---|
| [Roblox creator-docs](https://github.com/Roblox/creator-docs) (`ParticleEmitter`, `Beam`, `EditableMesh`, `AssetService`, `ChangeHistoryService`, particles, beams, camera, inverse kinematics, importer and mesh specifications) | Property names, flipbook layouts and modes, EditableMesh limits (60,000 vertices, 20,000 triangles) and permissions, undo recording |
| The same docs: Studio MCP, Open Cloud through MCP, asset usage guide | Tool names in the Studio steps; upload, operation and moderation flow |
| [Roblox API dump](https://github.com/MaximumADHD/Roblox-Client-Tracker) | Checking every property and enum the runtime uses |
| [Sculta](https://github.com/wrong-nebula/sculta), commit `1c43ab1e`, version 0.5.0 | Command line, language, strict mode |
| [Blender downloads](https://download.blender.org/release/) and [bpy on PyPI](https://pypi.org/project/bpy/) | Finding a build whose fluid solver works headless |
| [Rojo](https://github.com/rojo-rbx/rojo), [Luau](https://github.com/luau-lang/luau), [luau-lsp](https://github.com/JohnnyMorganz/luau-lsp) | Package checks, analysis against real Roblox types |

`create.roblox.com` was not reachable from the build machine, so the documentation was read from its public source repository.

Tools used: Python 3.13.18, Blender 5.3.1, Sculta 0.5.0, Lune 0.11.2, Rojo 7.8.1, StyLua 2.7.0, ffmpeg 6.1.1.
