# The effect file

`effects/<id>/effect.json` is the source of an effect. `flame schema --out effect.schema.json` writes the full schema for your editor; a copy is in [effect.schema.json](effect.schema.json). `flame recipes` lists art recipes, presets and layer kinds with their settings. The quickest way in is to copy one of the examples.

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
| `ribbon`, `trail`, `chain` | Moving surface that can tear; streak behind a moving edge; linked chain |
| `light`, `post` | A light; brief local colour grading |
| `camera` | Directed camera or shake. Used only when the game asks for it |
| `pose`, `reach`, `path`, `spring` | Body clip, limb target, object path, follow-through |

## Art

- Two dozen recipes. Small procedural textures need only Python. Shader bakes, smoke and meshes need Blender; two hard-surface props use Sculta.
- Results are cached by content, so a changed colour never re-bakes smoke.
- `flame bake <id>` makes only the art. Anything under `baked/` is used in place of a new bake, so an effect builds the same on a machine without Blender. Delete the folder for that asset to bake it again.
- Pictures you supply are never altered; Flame records where they came from.

## Changing something without losing the rest

1. `flame lock <id> layers.disk-outer layers.shot markers.release` for what must stay.
2. `flame set`, or edit the file.
3. `flame build <id> --reason "..."`, then `flame diff <id> --from r004 --to r005`.
4. `flame preview` at the same times as before. `flame restore <id> --revision r004` goes back; `flame pin` marks the one the person likes, and no review score outranks a pin.
