# The effect file

Most moves are easier to write as a short script with the ready-made blocks: `flame make <id>` starts one and `flame kit` lists the blocks. The script writes the file described here. Read this page when a block does not do what you need and you want a single layer of your own (`s.add(kind, ...)`), or when you edit an effect that has no script.

`effects/<id>/effect.json` is the source of an effect. `flame schema --out effect.schema.json` writes the full schema for your editor; a copy is in [effect.schema.json](effect.schema.json). `flame recipes` lists art recipes, presets and layer kinds with their settings. If an effect has a `scene.py`, change that instead: running it writes `effect.json` again.

## Conventions

- Seconds, studs, degrees. Y is up, forward is −Z. Rotations apply in YXZ order.
- A contact binding's up direction is the surface normal.
- Drag means speed halves every `1/drag` seconds.
- `space: "world"` freezes a layer's pose when it starts; `"local"` follows the binding.
- A bolt's numeric `to` is measured from the layer's own offset and rotation. With an ID it goes to that binding.
- `size` on a `shape` that uses a mesh asset is a **multiplier** of the mesh, not studs.

## Parts

| Field | Meaning |
|---|---|
| `request` | The person's words, what to keep, and what was assumed |
| `scene` | The brief: first shape, anticipation, main impact, quiet, aftermath |
| `rhythm.beatSeconds` | What "half a beat" means in this effect |
| `bindings` | Named places the game supplies at play time |
| `assets` | Art, by recipe or `supplied-image` / `supplied-mesh` with `source`, `origin` and `license` |
| `markers` | Named moments. Either `time`, or `after` another marker |
| `layers` | What plays |
| `quality` | Changes per tier: `high`, `medium`, `low`, `emergency` |
| `loop` | Repeat between two markers until stopped |
| `locks` | Paths that `flame set` and rebuilds must not change |
| `preview` | The offline stage: bindings, props and camera views |

A layer starts at `startMarker` + `offsetSeconds`, and ends with `durationSeconds` or `endMarker`.

## Curves

A value is a constant or a list of keys `[time, value, ease]`. Times are seconds from the layer's start, or marker expressions such as `"release-0.05"`. The ease belongs to the segment **leaving** that key. `monotone` gives a smooth curve that never turns back, which is what you want for angles and collapsing radii.

| Ease | Feels like |
|---|---|
| `linear`, `constant`, `smooth` | A machine; a cut; a drift |
| `ease-in`, `ease-out`, `ease-in-out` | Gathering speed; arriving; both |
| `expo-in`, `expo-out` | A strike; a shot that is suddenly there and settles for long |
| `back-in`, `back-out` | Winds up the wrong way first; overshoots and comes back |
| `elastic-out`, `bounce-out` | Rings like a struck spring; lands, hops and rests |

```json
"angle": [["open", 0, "ease-in"], ["collapse", 470, "linear"], ["still", 760]]
```

Particle fields such as `size`, `color` and `opacity` on `burst` and `stream` run over each particle's life, from 0 to 1.

## Layers

| Kind | For |
|---|---|
| `burst`, `stream` | Native particles, once or continuously |
| `card`, `shape` | A flat picture; a mesh or simple part |
| `orbit`, `debris` | Directed pieces around a centre; thrown pieces |
| `fracture` | Pieces cut ahead of time, with inner faces |
| `bolt` | Lightning, with branches, strands and reveal |
| `ribbon`, `trail`, `chain` | Strip that can tear; streak behind a moving edge; linked chain |
| `surface` | A wide painted sheet. Torn pieces keep their own part of the picture and the speed they had |
| `spine` | One long bending body with a head and jaw, driven along a path |
| `highlight` | Colour and outline over a character or part |
| `liquid` | Liquid with a body, from a `liquid-flow` asset (simulated by Flame) or water from a `body-splash` asset round a creature's true motion or a falling body (Blender). It opens before the creature's face; `tear` (0 to 1) says how far, offline only |
| `volume` | Volumetric smoke, fog and light: up to 400 pieces of simulated cloud that shade each other and light up in `lamps`. `mode`: `trail` (born behind what moves), `flow` (carried along a run of `smoke-flow`), `fog` (a box of drifting banks), `beam` (dust that is seen only where a lamp shines) |
| `lens` | Bends the picture round a hole or along a wave. Offline render only |
| `light`, `post` | A light; brief local colour grading, flash, zoom punch and colour split |
| `camera` | Directed camera or shake. Used only when the game asks for it |
| `pose`, `reach`, `path`, `spring` | Body clip, limb target, object path, follow-through |

### Sheets that tear

A `surface` is shaped by `rails` and `folds` and painted with `asset`; `accent` is a second picture that can flow over it at its own speed (`flow`, `accentTiles`). `patches` are the torn pieces: each has a `release` time and its own drift and turn. Until its release a piece *is* the sheet, so nothing jumps at the break. Key the drift to a marker before the tear, not to the end of the effect, or lengthening a later hold will slow the tear too.

`glass` lets the world through and makes the cloth shine, `foldGlow` lights its folds, and `burn` from 0 to 2 eats it from `burnFrom` outward with a front in `burnColor`.

### Stone, crystal and craters

`edgeGlow`, `edgeColor` and `edgeWidth` (studs) light the hard edges of a `shape`, `orbit`, `debris` or `fracture`. `variants` gives one `debris` layer several meshes. `keepShape` stops stones from being stretched, `floor` makes them land, hop and lie there, and `hole` lets the ones over a crater fall in. A layer drawn below the ground is marked `sunken`, and the first layer of a crater carries `opensFloor`, its radius (and `opensLength` for a tear along the layer's own +Z), so the runtime can open the game's floor or lift the crater above it.

### Places that ride on something

A binding with `parent` is not supplied by the game. It follows another binding, a `spine` (`offset` is measured from the head, with +Z running back along the body) or a `surface`, so sparks can stay on a blade tip and targets can stay in a mouth. Bindings that follow each other in a circle are refused.

With `part` it rides on a body part of the character it belongs to: `{"id": "grip", "kind": "prop", "parent": "hero", "part": "RightHand"}`.

### Scenes with cuts

A `path` with `"from": "root"` gives a character's places as seen from that binding instead of from where they stood; that is how two people keep their distance. `cutMarker` ends a layer at a marker whatever its own length, faded or not: an effect that must not survive a cut. One `camera` layer with `constant` keys jumps on the same picture as the bodies. Flame Motion writes all of this for a fight; see [motion.md](motion.md#a-fight-between-two).

### Things that split, then shatter

A `fracture` with `open` and `hinge` first separates into two solid halves along its cut, holds, and only breaks into pieces after `holdSeconds`. `skin` and `seamSkin` paint the outside and the cut faces. Its `asset` is a `split-solid` (a planet, a boulder, a person) or a `broken-mesh`, which breaks any other mesh of the effect named in `of` into `cells` fitted pieces. `s.shatter` in the kit does the whole thing.

### Time that stops

`hold: [[at, seconds], ...]` on a layer stops its own clock at `at` (seconds of the layer) for that long and then lets it go on where it was, so everything after it happens later. Debris hangs in the air, a sheet stops mid-wave, sparks stay where they are. Places a layer rides on keep moving; hold those layers as well if they should stop. In Roblox particles stop through `TimeScale`, trails still fade. `s.freeze`, `s.hitstop` and `s.time_stop` in the kit put it on every layer that is running and stop the sea and the sky of the preview too.

## Art

- `flame recipes` lists them all. Textures, `shader-paint` pictures (your own GLSL, see `flame guide painting`) and most meshes need only Python. Simulated smoke and water and a few older meshes need Blender; two hard-surface props use Sculta.
- `radial-glow` is a pinpoint; give it `spread` (about 0.5) for lit air behind a subject.
- `cut-marble` with `rind` keeps a pale edge round a cut face; `seal-relief` with `portion` below 1 makes one section of a ring, for a seal that comes apart.
- Results are cached by content, so a changed colour never re-bakes smoke.
- `flame bake <id>` makes only the art. Anything under `baked/` is used in place of a new bake, so an effect builds the same on a machine without Blender. Delete the folder for that asset to bake it again.
- Pictures you supply are never altered; Flame records where they came from.

## Changing something without losing the rest

1. `flame lock <id> layers.disk-outer layers.shot markers.release` for what must stay.
2. `flame set`, or edit the file.
3. `flame build <id> --reason "..."`, then `flame diff <id> --from r004 --to r005`.
4. `flame preview` at the same times as before. `flame restore <id> --revision r004` goes back; `flame pin` marks the one the person likes, and no review score outranks a pin.
