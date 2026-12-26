# Which blocks make which move

`flame kit <name>` prints how to call each one. Scripts of finished moves to read and learn from are in `examples/showcase/effects/<name>/scene.py` of the Flame package (`flame guide` prints the path). Learn the structure; do not hand back a copy of one of them in another colour.

| The person asks for | Blocks | Read |
|---|---|---|
| black hole, portal, domain, void | `black_hole`, `domain`, `pull`, `floaters`, `crater_pit` | `event-horizon` |
| sword, slash, cut, dash | `energy_blade`, `slash`, `arc_cut`, `cleave`, `whirl`, `thing`, `feathers` | `crownfall`, `crimson-eclipse` |
| something huge is cut in half (moon, mountain, gate) | `cleave`, `arc_cut`, `molten-face` painting | `crimson-eclipse` |
| magic circle, judgement, holy, summon | `seal(metal=True)`, `shatter_seal`, `beam`, `helix`, `bolts` | `solar-decree` |
| freeze people, ice, snow | `frost` on the ground, `encase` round each person (all break at the same `until`), `crystals`, palette `"frost"` | `gilded-verdict` |
| gems, crystal, earth | `crystal`, `crystals`, `nucleus`, `debris(kind="gem")`, `upheaval` | `gilded-verdict` |
| dragon or serpent that swims, hunts, dives | `creature`, `roar`, `water_body`, `water_drop`, `splash`, `ripple`, `heave`, `shed` | `moonlit-breach` |
| hydra, several heads, a beast that towers over someone | `hydra` (try `wings=True`), `roar`, `ray` from a head, `s.shot(look=["caster", *heads])` | `moonlit-breach` |
| water pillar, geyser, waterspout, tidal wall | `geyser` (several in a row, 0.1 s apart), `heave`, `splash`, `ripple` | `moonlit-breach` |
| energy beam, laser, breath, blast from the hands | `ray(charge=...)`, then `blast` where it lands | `event-horizon` for the camera |
| lightning, storm, thunder god | `strike`, `tornado`, `bolts`, `aura` | `solar-decree` |
| time stop, slow the world, freeze enemies | `time_stop`, or `freeze` + `grey` by hand; `hitstop` on a blow | `crownfall` for the hit |
| something breaks: mask, clock, shield, statue, gate | `shatter` for any mesh of yours, `shatter_seal`, `cleave` for a huge clean cut | `crimson-eclipse` |
| meteor, sky falling | `meteor`, `crater_pit`, `floaters` | `painted-threads` |
| the ground splits, a cut that reaches the floor, earthquake, rift | `chasm` (a long tear with walls, slabs and light in it), `arc_cut` or `beam` above it, `debris_storm` | `crownfall` |
| cloth, threads, puppets, wind | `veil` + `sheet`, `threads`, `scraps` | `living-silk`, `painted-threads` |
| fire, explosion, meteor | `fireball`, `blast`, `embers`, `crater_pit`, `debris_storm` | `painted-threads` |
| a fight with real bodies: hits, blocks, steel on steel, falls | `hit`, `clang`, `thud`, `scuff`, `grind`, `swing`, `dent`. Made with Flame Motion they place themselves: `flame motion make <id> --fx` | |
| burning sword, fire that follows a swing, burning rope | `ablaze`, `fire_arc`, `fuse`, `snap` | |
| punch, slam, landing | `blast`, `feathers`, `upheaval`, `crater`, `shake`, `punch` | `crownfall` |
| charge, aura, transformation, power up | `aura`, `whirl`, `helix`, `floaters`, `bolts`, `motes`, `veins` | `crownfall` |

Missing something? `s.add(kind, at, seconds, where, name, **fields)` places any raw layer (`flame recipes` lists kinds, `docs/authoring.md` explains them), `s.point` and `s.move` make places that travel, and a raw `trail` between two moving points paints anything that swings. New looks usually need new art, not new code: see [painting](painting.md).

## Notes that save time

- Places are studs from the ground where the caster stands when the move begins (`Scene(caster=(x, y, z))` only shifts the stand-in body in the preview): X right, Y up, and the scene lies toward −Z. `where` is a point `(x, y, z)`, a named place, or `(name, (offset))`.
- `s.victim` returns a place. Move people with `s.move(v, at, [(seconds, (x, y, z), ease)], turn=[...])`; they keep floating by themselves.
- `s.shot(t, eye, look=["caster", *heads])` aims and opens the lens so that all of it is in the picture. `s.spot(heads[1], t)` tells you where something will be at a moment: put victims, splashes and lights exactly there.
- `palette` may be a name (`"ember"`), one colour of the person's own (`"#FF2E88"`), or a list of 3 to 8 from nothing to white hot.
- Creatures take `colors="ember"` (any palette). Give the head keys that overshoot, or let `roar` do it.
- Splashes: many short, low ones (0.6 to 1 s, a third of the body's height) beat one tall curtain. They must fall again and end in ripples, and never stand between the camera and the head.
- A body that really moves: `s.perform("meteor-fist", at=0.4)` plays a clip made with Flame Motion (`flame guide motion`, if it is installed) on the caster and turns its moments into marks, so `s.blast("hit", ...)` lands with the fist. Without that module, `s.act` strings named poses together.
- Dress people: `s.look_of(torso="#241040", wears=[...])` gives the caster hair, armour, a cape or a mask on their joints, `s.victim(..., wears=[...])` does it for the others. Someone in a real costume lifts a scene more than another effect does.
- A sweep that takes less than 0.15 s needs `arc_cut` or `slash`: they draw the whole curve. A raw `trail` that fast turns into a few straight bits.
- A block that throws up rock near the caster stays clear of them (`upheaval(spare=...)`, 0 lets it come right up to the feet).
- `s.shake` strengths add up. `s.dim` darkens the world, not the effect's own glow.
- `debris_storm(lens=(x, y, z))` with your camera's place makes stones fly past the lens. The strongest cheap trick there is.
- `water_body` and `water_drop` run a real fluid simulation in Blender: minutes the first time, then cached. Settle the creature's `travel` and `head` keys before you render the water; every change near the splash simulates again.
- A scene may have 400 layers and 200 pictures or meshes. Finished moves use 100 to 220 layers; `flame make` prints how many you have and what uses them.
- Run `flame audit <id>` once when the picture is right and again before you hand over: it says what is too heavy for a real game while there is still time to thin it out.
- Build order that works: camera and people → the main shape → the hit → aftermath → everything small. Look after each one.
