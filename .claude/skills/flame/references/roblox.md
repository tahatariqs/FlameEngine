# Into the game

1. `flame build <id>` compiles four quality tiers and saves a revision. `flame audit <id>` lists technical problems and cost. Look at the cheap version too: `flame render <id> --quality low --times hit,hit+0.4`.
2. `flame render <id>` writes the finished movie (`_OFFLINE.mp4`).
3. `flame assets upload <id> --owner user:123` prints a plan and sends nothing; it needs the person's yes and `--approve`. Until then stand-ins are used.
4. `flame install <id> --into <game folder>` adds runtime and effect to a Rojo project. Ask first if it is a real game.
5. In the game, a client script plays it: the README inside the installed package shows the lines. Damage, hitboxes, cooldowns and movement belong to the game. If the move leaves a crater, pass the floor part as `ground = workspace.Arena.Floor` and Flame opens a real hole for that player; otherwise the crater rises above the floor.
6. Studio proof: `flame preview <id> --studio`, `flame capture`, `flame doctor` says what it needs. Until that has run, say that Roblox is not verified yet.

Meshes: either the experience may use the Mesh / Image API (Game Settings, Security) and Flame builds them itself, or the person imports `build/<id>/art/<asset>.glb` with Studio's 3D importer to `ReplicatedStorage.FlameEffects.<id>.Templates.<asset>`. Simulated 3D water (`<asset>-frames.glb`) only works imported. The engine's own documents list how every look is rebuilt from ordinary parts, decals, beams and particles, and the few that cannot be (picture bending, reflections, grain, ink lines).

A preview stage (`s.world`, `s.prop`, the preview people) never ships. In a game the move plays on the real map with real characters; `s.domain` brings a sky and floor along if the move needs its own place.

## Fog, light and smoke for the whole place

They want volumetric lighting or fog **in their game**, not in one effect: `flame air` (`--dev` shows it in Studio before any upload). It writes `dist/FlameAir`: a place file to open and a folder to copy. In Studio they put a tag on a part or a lamp, no code: `FlameFog` on a part (fog fills it), `FlameLight` on a SpotLight (its beam stands in the air and lights fog and smoke), `FlameShafts` on a window (sun falls through), `FlameSmoke` with `Kind` and `On` (tyres, vents, chimneys). The README inside has every attribute. What it looks like: film it first with `s.fog`, `s.light_beam`, `s.god_rays`, `s.smoke`, which are the same clouds.

## Changing something later

`flame history`, `flame diff`, `flame restore` go back in time; `flame critic <id> --restore round-2` brings back a critic round. `flame lock <id> layers.moon` protects what must stay. If the effect has a `scene.py`, change the script, not `effect.json`: the script writes that file.

## When something goes wrong

| Message | Do |
|---|---|
| `scene-script` | The line it names in `scene.py` is wrong. `flame kit <block>` shows the right call |
| `locked` | Ask the person, or change something else |
| `conflict` on install | Show the listed files. Do not delete them |
| `missing-tool`, `download-failed`, Blender `broken` | Run `flame setup` again; it says what is wrong. Only 3D water, simulated smoke and a few old recipes need Blender, so carry on with painted water (`splash`, `ripple`, `shed`) meanwhile, and say so. Ubuntu's own Blender package does not work; the one Flame fetches does |
| `not-uploaded` | Expected before upload. Stand-ins are used |
| `unknown` upload | It may have arrived. Check the inventory, then `flame assets map`. Do not resend |
| `stale-captures` | Take new Studio pictures of this revision |
| `internal` | Run again with `FLAME_DEBUG=1` and report it |
