# Handover

Written on 25 December 2026, when the work moved from one long chat into a project. It is for the Claude who continues. [CLAUDE.md](../CLAUDE.md) has the rules; this page has the rest.

## Where things stand

| Part | State |
|---|---|
| Flame Engine (base) and Flame FX 0.1.0 | Finished offline. Eight showcase moves, delivered as films |
| Flame Audio 0.1.0 | Finished offline. All eight moves have sound, 37 library sounds, export for Roblox |
| Tests | 760 passed, none skipped, with every optional tool present ([progress.md](progress.md#tests)) |
| Roblox Studio, a phone | **Never run.** Only a simulated Roblox |
| Flame Motion | Clips, reaching, paths and cameras exist inside Flame FX, from the first brief. The module for sale is not started |
| Flame 2D, the control window (GUI), licence keys, a shop page | Not started, on purpose: the owner said to leave them for now |

Everything is in `main`. Nothing lives only in the old chat, except the owner's own reference clips, which stay out of the repository: ask for them if you need them.

## What comes next

The owner was offered two things and has not chosen yet:

1. **The Studio test (recommended).** It needs the owner's computer with Roblox Studio. The steps are in [studio.md](studio.md): `impact-spray` first, then `black-hole`, then a real phone. The pictures and measurements decide what has to be fixed. Sounds only play after an upload to Roblox; ask before any upload.
2. **Flame Motion**, the next module. Recipes, events and the library already have a place for it ([audio.md](audio.md#how-it-is-built)).

## What the owner likes

Their words, from the chat:

- "we are NOT going for realism we ate going for magestical amazing!"
- "more juice … more shake more bigger black holes more bugger signs more debris"
- The black hole: "amazing 9.5/10". Red Moon: "love it 9.5/10". Crownfall Sword: "OMG … DUDE 10/10". The rest: "all … is a 9-10/10 but the flame dragon".
- The dragon needed the most work: "He shoul go out and eat the people". The version in the videos is the third.
- "the engine itslef needs to be good … so when next I tell jt it will give as good as a result".
- On sound: "make some cool sounds" should "do it perfect", and so should a detailed order: "the water should sound mistycales like crysticals and the person showud say woahhhh and then the draog soud shoud be a crazy roir".
- After listening to the clips with sound: they "sound good" (25 Dec). A day later, after the fight films: "the audio sounds bad … like a cheap phone speaker", and "what's the point of he audio engine if peopelcan do this exact same thign without". That started the rebuild of the generators as physics, with real recordings under them. The bar since then: a fresh agent with Flame Audio has to beat one with ordinary Python audio libraries at the same effort, and single sounds (punch, sword, explosion, rock, energy) come before any fight. First A or B video for their ears (26 Dec): "B mostly", at best two of five for Flame, and "WHY … when the like om guess debris falling sound scome they like feel like" bubbles. After stones, punch and blast were remade: three of five for Flame, sword swing and energy blast lost. Those two were rebuilt ("Sounds are decent"), and in video 4 Flame was picked for all five (27 Dec). A version with real recordings in front followed: "the before ones are better … we can mix and match". So the picked sounds are the standard, exactly as heard, and the others are second versions (`lead=True`, `slash(light=True)`: "a lighter slash"). Don't change the balance of these five without the owner's ears.

In short: exaggerated, dense, cinematic, with contrast and silence before the big hit. Big, medium and small debris. Craters with layers. Never one bass-heavy explosion for everything, and menu sounds that please and don't nag. The product they measure Flame against is Flare; learn from what it achieves, never from its code or its name.

How they work: short messages, often from a phone, often away for hours. They want finished things and films to watch, not plans. They leave work running overnight without a time limit. They have asked every time for finished work to be merged into `main`.

## How quality was reached, and how to keep it

1. Build with the kit, look at stills, watch the film, read the notes.
2. A critic who never saw the script or the talk scores pictures; the best version wins. The dragon went 62, 74, 74.
3. **Blind test.** A fresh agent gets only the installed product and one sloppy message. What it complains about is fixed in the engine and the guide, then a new stranger tries. This found more than anything else.

```bash
scripts/blind_test.sh ../blind-1
```

That makes the folder. The exact messages used so far are in [blind/prompts.md](blind/prompts.md), what went wrong and what changed in [audio-tests.md](audio-tests.md) and [vfx-pass-3.md](vfx-pass-3.md), the sound scripts testers wrote in [blind/sounds](blind/sounds), their films in [the videos folder](../videos/README.md).

Testers scored their own sound 68, 65, 65 and then 72, 70 of 100. That is their opinion from pictures and meters, not a listening test.

## Traps

**Pictures**

- `src/flame/forms.py` and the files in `examples/showcase/art` are part of the key of finished art. Changing them makes the bakes in `examples/showcase/baked` stale, and new ones may look different from what the owner approved.
- `workers/blender/fluids.py` has an unused `math` import. It was left alone for the same reason.
- Baselines before each big pass are commits `b8cd0e4` (before pass 2) and `714377e` (before pass 3). The tags named in the notes existed only on the old machine.

**Sound**

- The machine ear (YAMNet) says what a sound resembles. It has no word for magic or electricity, takes any short sound in dead silence for a gunshot, and changes its mind with the dice: average several seeds, and ignore differences under 0.1.
- Known confusions: low soft noise under a deep drone is traffic. A chord held for less than a second is a car horn. Small bells between 1 and 3 kHz are a telephone. Pieces falling evenly are rain. An even long rumble is a truck. Metal on a monster's voice makes it an engine.
- A sound that is one even wash is a cheap sound, whatever its colour. Compare the picture with a real take: real things come in separate bursts at uneven times, and lose their top first.
- A stone with one clean short tone, or with a soft low note under it, is a bubble. Lay a single one next to a real dropped stone (`real(of="stone")`) and look: one hard knock through all pitches, over in 10 ms. The machine ear cannot judge this; it calls real dropped stones fireworks.
- A punch is a wall for a tenth of a second, then nothing. A spike with a long rumble behind it loses against twenty lines of plain Python.
- Changes to the generators (`synth`, `dsp`, `bodies`, `air`, `flesh`, `breakage`, `discharge`, `acoustics`, `sources`, `nature`, `made`, `mouth`, `recordings`) make every cached layer stale. Changes to `kit`, `render` or `check` don't.

**Remaking the films and the library after a change to the sound**

```bash
cd examples/showcase && for i in black-hole red-moon crownfall golden-seals emerald painted-threads living-silk moonlit-serpent; do flame audio make $i; done
```

```bash
python scripts/sound_library.py && python scripts/sound_reel.py library built
```

Run them one after the other, not together: the tour reads the library while it is drawn. The films land in `examples/showcase/build/audio/<id>/` and are copied by hand to `videos/flame-audio`. The first line takes a few minutes, the second about fifteen.

## Weak spots that are known

- Laughter is heard as somebody saying "ha ha"; small groups cheering are heard as talk.
- Falling rubble, and a wall coming down, can be taken for gunshots.
- Ready-made crystal drops can be taken for a telephone.
- `creak` refuses `rough=`. `--stems` and `--layers` name nearly the same thing in different commands.
- `flame audio takes` needs about 7 seconds per take in a big scene.
- Water that opens around a creature (`tear`) and a few screen effects exist only in the offline renderer; [runtime.md](runtime.md) says which.
- `flame setup` fetching Blender was tried on Linux only.
- What anything costs on a phone has not been measured.

## A new machine

In the project's settings pick the cloud environment called **FlameEngine**, not Default: it allows Blender's download site and installs Flame when a session starts. The same steps worked in a fresh copy from GitHub, but had not been seen in a brand-new session when this was written; if `flame` is missing, run the first command in [CLAUDE.md](../CLAUDE.md).

`flame setup` brings Blender and ffmpeg. The other tools only add test coverage, and take a while to compile:

```bash
for c in lune rojo selene; do cargo install --locked $c; done; cargo install --locked stylua --features luau
```

Sculta is built from [its source](https://github.com/wrong-nebula/sculta) (`cargo build --locked --release -p sculta-cli`, commit `1c43ab1e`) and found through `FLAME_SCULTA`; `luau-analyze` from [Luau](https://github.com/luau-lang/luau) (`make config=release luau-analyze`), found through `FLAME_LUAU_ANALYZE`. Their versions are in [research.md](research.md).

The owner allowed free-licence recordings on 26 Dec 2026: "free licence recordings only but also just becuse it find a fire sound effect dose NOT mean its good and matches our audio". They came from the CC0 part of FSD50K on Hugging Face, whose hosts the owner opened for that. `scripts/shelf.py <folder>` cuts the chosen ones into `src/flame_audio/data/shelf`; the choice itself is the `PICKS` table in it. The families that lead (smash, scree, boom, fist, swing, steel, arc) came on 27 Dec from the CC0 clips in `benjamin-paine/freesound-laion-640k` on Hugging Face, which has half a million Freesound sounds with licence and maker; its audio sits in parquet row groups of about 140 MB that can be fetched one by one.

## Where the owner's briefs are

- [BRIEF.md](BRIEF.md): the master prompt for the whole engine.
- [briefs/vfx-improvement.txt](briefs/vfx-improvement.txt): the second one, about making the effects much better.
- [briefs/flame-audio.txt](briefs/flame-audio.txt): Flame Audio. The owner's own words come first and win over the long part below them.
