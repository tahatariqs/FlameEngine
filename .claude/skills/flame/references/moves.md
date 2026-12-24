# Which blocks make which move

`flame kit <name>` prints how to call each one. Scripts of finished moves to read and learn from are in `examples/showcase/effects/<name>/scene.py` of the Flame package (`flame guide` prints the path). Learn the structure; do not hand back a copy of one of them in another colour.

| The person asks for | Blocks | Read |
|---|---|---|
| black hole, portal, domain, void | `black_hole`, `domain`, `pull`, `floaters`, `crater_pit` | `event-horizon` |
| sword, slash, cut, dash | `energy_blade`, `slash`, `arc_cut`, `cleave`, `whirl`, `thing`, `feathers` | `crownfall`, `crimson-eclipse` |
| something huge is cut in half (moon, mountain, gate) | `cleave`, `arc_cut`, `molten-face` painting | `crimson-eclipse` |
| magic circle, judgement, holy, summon | `seal(metal=True)`, `shatter_seal`, `beam`, `helix`, `bolts` | `solar-decree` |
| ice, gems, crystal, earth | `crystal`, `crystals`, `nucleus`, `debris(kind="gem")`, `upheaval` | `gilded-verdict` |
| water, sea monster, dragon | `creature`, `water_body`, `water_drop`, `splash`, `ripple`, `heave`, `shed` | `moonlit-breach` |
| cloth, threads, puppets, wind | `veil` + `sheet`, `threads`, `scraps` | `living-silk`, `painted-threads` |
| fire, explosion, meteor | `fireball`, `blast`, `embers`, `crater_pit`, `debris_storm` | `painted-threads` |
| punch, slam, landing | `blast`, `feathers`, `upheaval`, `crater`, `shake`, `punch` | `crownfall` |
| charge, aura, transformation | `whirl`, `helix`, `floaters`, `bolts`, `motes`, `veins`, `glow` | `crownfall` |

Missing something? `s.add(kind, at, seconds, where, name, **fields)` places any raw layer (`flame recipes` lists kinds, `docs/authoring.md` explains them), `s.point` and `s.move` make places that travel, and a raw `trail` between two moving points paints anything that swings. New looks usually need new art, not new code: see [painting](painting.md).

## Notes that save time

- Places are studs from the caster's feet: X right, Y up, and the scene lies toward −Z. `where` is a point `(x, y, z)`, a named place, or `(name, (offset))`.
- `s.victim` returns a place. Move people with `s.move(v, at, [(seconds, (x, y, z), ease)], turn=[...])`; they keep floating by themselves.
- `s.shake` strengths add up. `s.dim` darkens the world, not the effect's own glow.
- `debris_storm(lens=(x, y, z))` with your camera's place makes stones fly past the lens. The strongest cheap trick there is.
- `water_body` and `water_drop` run a real fluid simulation in Blender: minutes the first time, then cached. Settle the creature's `travel` and `head` keys before you render the water; every change near the splash simulates again.
- A scene may have 400 layers and 200 pictures or meshes. Finished moves use 100 to 220 layers.
- Build order that works: camera and people → the main shape → the hit → aftermath → everything small. Look after each one.
