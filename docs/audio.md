# Flame Audio

Sound design for Roblox games and clips, made by a coding agent. Every sound is worked out here, on your computer, from a short script: what the thing is made of, how big it is, how hard it is hit, what room it is in. Under that lie a few real recordings that come with it, all CC0, [each with its maker](../src/flame_audio/data/shelf/SOURCES.md). Nothing is downloaded, and it makes no AI calls of its own.

*What has been checked, and what has not: [below](#what-is-proven).*

## Start

```bash
flame init
```

```bash
flame audio start boss --clip clips/boss.mp4
```

The first puts the guide where your agent finds it. The second watches the clip and writes `sounds/boss/sound.py` with the clip's moments already named. Then say what you want, or write it yourself:

```python
from flame_audio import Sound

s = Sound("boss", 6.0, clip="clips/boss.mp4", space="canyon")
land = s.event("land", 1.8)
s.wind(0, 6, speed=0.6)
s.fall(land, 1.2, size=6)
s.hush(land - 0.12, 0.12)
s.impact(land, size=8, material="stone")
s.roar(land + 0.9, 2.0, who="dragon", size=8)
s.save()
```

```bash
flame audio make boss
```

You get `build/audio/boss/boss.mp4` (your clip with sound, its pictures copied untouched), the `.wav`, a picture of the mix, a picture of every layer, and a list of what is weak with a fix for each.

## Commands

Every command takes `--json` for agents and `--help` for its options.

| Command | Does |
|---|---|
| `flame audio watch <clip>` | Pictures with times, and every cut, flash and hit in it; `--from 2.5 --to 3` shows every single frame |
| `flame audio start <id>` | A starter script; `--clip`, `--effect` (a move of Flame FX or Flame Motion), `--seconds` |
| `flame audio blocks [names]` | What a script can call: blocks, `sources`, `processors`, `places`, `words` |
| `flame audio make <id> ...` | Script, mix, film, pictures, notes. Only what changed is made again. Several IDs or `--all` in one go |
| `flame audio validate` | Finds mistakes without rendering |
| `flame audio feel <id> heavier=0.6` | Changes the character with words |
| `flame audio check <id or file>` | What a careful ear would complain about, in any sound or film; `--from 5 --to 7` looks at one part, moment by moment |
| `flame audio try "impact(size=7, material='ice')" "..."` | Candidates by themselves, one under the other: what each is taken for, how long it lasts, where it sits. Touches nothing |
| `flame audio takes <id> <block>` | The same roar or splash ten times with other dice, ranked by how surely it is heard as what it should be, alone and in the mix |
| `flame audio critic <id>` | A round with somebody who did not make it; the best version is kept |
| `flame audio compare a b`, `versions <id>` | Two sounds at equal loudness; every version; `--restore 3` brings one back whole, film included |
| `flame audio render <id>` | wav, ogg, mp3, flac or m4a; `--takes 4`; `--stems` for every layer |
| `flame audio film <clip> <sound> --out <film>` | Any sound under any film |
| `flame audio library` | Finished sounds that explain themselves: `find`, `show`, `use`, `save` |
| `flame audio import <file> --licence own` | Brings in a file of yours, with a note about who owns it |
| `flame audio music <file>` | Tempo, bars, and where a track loops without a seam |
| `flame audio game`, `export`, `ids` | Everything your game plays, packed for Roblox |

## The recipe

The script writes `sounds/<id>/sound.json`. Everything after that reads only this file, so an agent can also write or edit it directly.

| Field | Meaning |
|---|---|
| `seconds`, `seed`, `loop` | Length; the same seed always gives the same sound; `loop` makes it go round without a seam, exactly as long as you asked |
| `fine` | Names of sounds or notes that are meant to be so (`s.fine("monitor")`): Flame stops asking about them |
| `events` | Named moments: `{"hit": 1.2}`. Any time can be `"hit-0.1"` |
| `space` | `kind` (room, hall, cathedral, cave, arena, outdoor, canyon, corridor, tunnel, underwater, forest, plate, void, tight, none), `size`, `wet` |
| `master` | `loudness`, `peak`, `glue`, `width`, `phones`, `tilt`, `duck` |
| `moments` | `climax`, `hush`, `duck`, `muffle`, `slow`, each `at` a time; a `hush` may `keep` named layers |
| `layers` | The sounds themselves |

A layer:

| Field | Meaning |
|---|---|
| `name`, `why` | A name of its own, `group/part`; what it is there for |
| `source`, `params` | One of the generators (`flame audio blocks sources`) and its settings, or `recording` for a file |
| `at`, `seconds`, `fade` | When, how long, fades in and out |
| `gain`, `pan`, `distance` | dB, side, studs. Each may be a curve, like any number in `params`: `[[seconds, value], ...]`. In a script a whole block takes `gain` and `pan` curves too |
| `chain` | Processors in order: `[{"fx": "lowpass", "hz": 900}]` |
| `bus`, `send`, `priority` | The group it is mixed in, how much of the space it hears, who gives way |
| `seed`, `mute`, `loop` | Another roll of the dice; silent; an endless bed |

A mistake is answered with the field, the reason and the fix; nothing is guessed.

## Workflows

**Put sound on a film.** `start --clip`, then `make` until no warning is left (info lines are questions; the clip answers them), then `critic`. The guide's [cue tables](../.claude/skills/flame-audio/references/cues.md) say which block fits what you see.

**Follow a Flame FX move.** `flame audio start dragon --effect dragon --clip build/dragon.mp4`. The move's markers become the sound's events. In the game, `Audio.follow(handle, "dragon", origin)` starts the sound with the cast and stops it if the cast is cancelled. Neither module needs the other.

**A fight made with Flame Motion.** `flame motion make rooftop --fx` puts `rooftop.moments.json` next to the film: every blow, clash, step, slide, swing and fall with its second, force, speed, place in the picture and what the set is made of. `s.fight("build/motion/rooftop/rooftop.moments.json")` in the script turns that into sound; moments written by hand work the same.

**A sound for one action.** No clip: `flame audio library find heavy impact`, `library use heavy-impact slam colder=0.6`, `make slam`.

**The recordings that come with it.** 216 clips, cut into 333 single sounds in 41 families (`flame audio blocks real`), and three whole engines. They lie 4 to 17 dB under what Flame makes, as layers called `real`: the dirt and accidents no formula has. With `lead=True` on `punch`, `explosion`, `wall`, `crumble`, `debris` and `energy_blast`, or `light=True` on `slash`, a whole recorded event is in it as well, in most of them in front, and what Flame makes steps back 5 to 9 dB behind it. That is a second version for variety: the owner heard both next to each other and prefers the ordinary one. `Sound(..., recordings=False)` leaves them all out. They were chosen by measuring and by listening machines out of 4,682 CC0 clips for the quiet ones and a list of 253,497 for the leading ones; a take stayed only where the block came out better with it. Real is not enough: boulders recorded on a slope were thrown out because they are heard as hooves.

**A real engine at any speed.** `revs` (in `revs.py`) holds a V8, a V10 and the exhaust of a twelve recorded from close behind (`pipe`), and how fast each was turning at every moment. For the speed a script asks for it takes pieces of about 0.15 s from where the engine really turned that fast, bends them the last few percent and joins each where it fits the one before. `drive`, `rev`, `engine`, `gear_change` and `start_engine` use it with `lead=True`, and so does an engine in `sounds/game.json` with `"lead": true`. The V10 was never recorded idling: below about 2,000 turns a minute the V8 plays, sped up so that it has as many strokes a second. The exhaust lies under either engine at as many strokes a second, and stops at the top of its range, where the engine screams alone. Every engine wavers by about half a percent, as real ones do. Checked by pictures and by listening machines, not yet in Studio.

**Use your own recordings.** `import` them, then `s.play("audio/door.wav", 1.2)` and build on top. Every sound is brought to the same loudness first, so `gain` means the same everywhere; `even=False` plays a finished file exactly as it is. Flame refuses to export a file whose licence is unknown or forbids it, and lists the credits you owe.

**A whole game.** `flame audio game --add materials interface engines zones`, fill in `sounds/game.json`, then `flame audio export`. You get footsteps, landings, slides and breaks for each material, menu sounds, engines in crossfading layers, places with far-off sounds that never repeat, music with bars and loops, and the runtime that plays them. [How it plays](../.claude/skills/flame-audio/references/roblox.md).

**Keep what already works.** Flame writes only into `sounds/`, `build/` and, on export, its own pack. It never edits your game's own sounds.

## When something is wrong

| You see or hear | Do |
|---|---|
| `flame audio` says the module is not here | It is sold separately from Flame FX. `flame doctor` lists what is installed |
| "ffmpeg is missing" | `flame setup` |
| The note `masked` | Two sounds want the same place at the same time. It names both: move one 0.3 s or lower it |
| `no-room` | The seconds before the biggest hit are nearly as loud as the hit. Hold them back: `gain=[[0, -14], [2, -6]]`, and a tenth of a second of silence before it |
| `no-settling` | After the biggest hit everything stays loud, so the hit was not that big. Let the rest fall: `gain=[[0, -2], [2, -10]]` |
| The note `buried` | A layer nobody can hear. Raise it, move it, or take it out |
| `flat` | Too loud all the way. Lower what plays between hits, and put a hush before the biggest |
| `phone` | All of it is bass. Give it a body between 300 Hz and 2 kHz |
| `check --layers` takes a layer for something else | Often fine inside a scene; if not, another material or a shorter, less even one |
| `mistaken` | One block by itself is taken for something it was never meant to be. The picture may excuse it; a sound in a game has no picture |
| `quieter-than-asked` | The loudness you asked for would crush the peaks. It says how close it got |
| `in-a-silence` | A whole sound sits inside a hush, so nobody hears it. Move it, or let it through with `keep=` |
| `no-licence` on export | Say who owns the file: `flame audio import <file> --licence ...` |
| Silence in Roblox | The Output window names every sound without an asset ID. A new upload is also silent while Roblox checks it |
| The first `make` is slow | Every layer is made once. After that only what changed is |
| `rival` | Something is as loud as the climax. Lower it, or give the climax more: `s.climax(hit, lift=6, lead=6)` |
| `faint` | It shows for a blink and is covered the rest of the time: raise it, or take it out |
| `many-breaths` | Every charge brings its own silence for the whole mix. Keep the one before the biggest hit: `hush=0` for the others |
| IDs typed into `FlameSoundIds.luau` | Fine: the next export keeps them in `sounds/ids.json` |

## How it is built

`src/flame_audio`, one direction, no step skipped:

1. `kit.py`: the blocks a script calls. They write `sound.json` and nothing else.
2. `recipe.py`: the file format, its checks and moments.
3. The physics: `bodies.py` (solids and plates solved for how they ring, and contacts that press), `flesh.py` (skin, ribs, cloth), `breakage.py` (cracks that run and pieces that fall), `air.py` (turbulence, blades, shock waves), `discharge.py` (blasts, sparks, thunder), `synth.py` (the tools). On top, the generators a layer can name: `sources.py`, `nature.py`, `made.py`, `mouth.py`, and `recordings.py` for real ones. Every generator takes a seed and a size.
4. `dsp.py`: processors and limiter; `acoustics.py`: what a place does to a sound, from its size and its walls.
5. `render.py`: each layer in its own process, cached by what it depends on; then the mix: groups that give way, room made around voices and glass, spaces, master.
6. `meters.py`, `check.py`, `ear.py`, `picture.py`: loudness, spectrum, faults, contrast, masking, what a sound is taken for, pictures.
7. `study.py`, `review.py`, `library.py`, `work.py`: clips, critic rounds, references, versions.
8. `game.py`, `places.py`, `pack.py`, `rights.py`, `music.py` and `runtime/roblox/FlameAudio`: the game.

A generator of your own is one function with the `@source` line above it; it appears in `blocks` and in the checks by itself.

**Room for later modules.** A recipe's `events` are plain names and seconds, so Flame Motion hands over its moments the way Flame FX does, and Flame 2D can too. A library entry is a folder with a script, a recipe, a picture, a preview and its reasons, so Flame Library can take it in as it is.

## How long it takes

Measured on 4 x86-64 cores without a graphics card, Python 3.13, middle of three runs, with starting Python, reading the machine ear, checks and pictures. Most memory any one process used: 423 MB. Measure your own with `python scripts/audio_bench.py`.

| Sound | Layers | From nothing | Nothing changed | One block changed |
|---|---|---|---|---|
| One impact, 1.5 s | 7 | 5.2 s | 3.8 s | 5.6 s |
| A roar over a sea, 5 s | 19 | 7.8 s | 5.3 s | 7.2 s |
| A blast with everything, 8 s | 24 | 9.9 s | 7.3 s | 7.6 s |

These are times on a computer that makes sounds. What the sounds cost inside Roblox has not been measured; that needs Studio and a phone.

## What is proven

- **Measured offline:** levels, peaks, loops without a seam, timing against the clip, licences, file limits, the same result from the same seed. `tests/test_audio.py`, `tests/test_audio_game.py`.
- **Simulated Roblox:** the shipped Luau plays every packed sound, engine, zone and track against stand-in instances. Not Studio.
- **Listening:** the "ear" is a small network, [YAMNet](../src/flame_audio/data/NOTICE.md), that says what a sound resembles. It has no taste, and Flame never claims to have listened. One person has: the owner of Flame first called the clips good (25 December 2026), then found the sounds cheap, "like a phone speaker" (26 December). The physics and the recordings are the answer to that. In a first A or B test against plain Python (26 December) the answer was "B mostly", where B was Flame for two sounds of five, and falling rocks sounded "like bubbles". After a rebuild of stones, punch and blast the answer to the next video was three of five for Flame, with the sword swing and the energy blast lost. Those two were rebuilt again, and in the next video **Flame was chosen for all five** (27 December). That is one listener and one stranger on each side. The same answer said that the losing ones do not sound like the real thing. A version with real recordings in front was made next; the owner's word on it was "good, but not better than the before ones", so what was picked is the standard again, down to the sample, and the other is the second version.
- **Roblox Studio, a phone: open.**

## Limits

- People gasp, shout, laugh and say "woah", and `whisper` breathes any short English line. Spoken dialogue is not made. Nobody has checked how well a whispered line is understood. A laugh is heard as somebody saying "ha ha"; for a real one, import a recording. `cheer` is heard as a crowd cheering, but less surely (about .4) than screams (.85) or applause (.85).
- Music is played, looped and mixed, not composed. Bring your own.
- The machine ear is unsure about very short sounds, and has no name for magic. Trust it on water, fire, animals, crowds, glass and explosions.
- Reverb of a place is baked into the file. Zones can also switch on Roblox's own.
