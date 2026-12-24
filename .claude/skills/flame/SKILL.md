---
name: flame
description: Create, change, preview, review and deliver Roblox VFX and motion with Flame Engine. Use for requests about effects, particles, lightning, trails, smoke, destruction, auras, impacts, cinematic casts, or character and camera motion for a Roblox game.
---

# Directing Flame

You are the director. Flame does the repeatable work. Run it with `--json` when you need to read the answer.

## Start

1. `flame doctor` once per machine. If there is no `flame.json`, `flame init`.
2. Restate the request in `request` and `scene`: first shape, build-up, main impact, the quiet before it, aftermath, who sees it, phone version. Ask only about something that would change the result; write other guesses in `assumptions`.
3. Begin from the nearest effect in `examples/showcase/effects`. Field guide: `docs/authoring.md`.

## Make it

- Get the silhouette and timing right with simple shapes before adding detail. One clear shape at a time.
- Put moments in `markers` and hang layers off them. Leave a real pause before a big hit. Stagger what follows.
- "Thousands" means scale: a few readable pieces near the camera, then streaks and textures.
- Use the person's sword, car or picture as supplied, unchanged. Never copy another game's art.
- Damage, hitboxes, cooldowns and character movement belong to the game.

Loop: `flame validate`, `flame build --reason "..."`, `flame preview --times ...`, **open the picture and look**, `flame audit`. Check `low` with `--view phone`, and `--clip` when the timing is in doubt. For finished frames or a clean movie use `flame render <id>` (`--times 0.5,hit` for a sheet); look at the build, the hit, the held frame after it and the last second.

## Change it

Lock what must stay, change only the layers the note is about, rebuild, and compare the same times before and after. Report the changed values (`flame diff`), what was reused, and show both pictures. Words to values: *stronger* is more contrast between quiet and hit, wider ground response, faster first 0.1 s, rarely just brighter. *Half a beat* is half of `rhythm.beatSeconds`.

## Say what is true

- An offline preview is a schematic. `flame render` is closer but still not Roblox; name such files `_OFFLINE`. Only pictures taken in Studio, with their reported scene time, are Roblox evidence.
- `needs_studio`, `needs_approval`, `unsupported` and `failed` are not success. Report them as they are.
- Your own opinion is an author check. A review is independent only if a fresh session or a person got just the packet folder from `flame review`. Never fill in scores for someone else.

## Ask first

Before uploading, installing into a real game, `--map`, saving or publishing a place, or changing anything the person locked or pinned. Never put an API key in a file, a command or the chat.

## When something goes wrong

| Message | Do |
|---|---|
| `locked` | Ask the person, or change something else |
| `conflict` on install | Show the listed files. Do not delete them |
| `missing-tool`, Blender `broken` | Use a CPU recipe or art in `baked/`, and say so. Official Blender 5.x builds work; Ubuntu's package does not |
| `not-uploaded` | Expected before upload. Stand-ins are used |
| `unknown` upload | It may have arrived. Check the inventory, then `flame assets map`. Do not resend |
| `stale-captures` | Take new Studio pictures of this revision |
| `internal` | Run again with `FLAME_DEBUG=1` and report it |

More: `docs/runtime.md` (Luau API), `docs/studio.md` (Studio, installs, uploads), `docs/evidence.md` (what is proven), `docs/progress.md` (where work stands).
