# Handover

Written on 25 December 2026, when the work moved from one long chat into a project; Flame Motion added on 26 December. It is for the Claude who continues. [CLAUDE.md](../CLAUDE.md) has the rules; this page has the rest.

## Where things stand

| Part | State |
|---|---|
| Flame Engine (base) and Flame FX 0.1.0 | Finished offline. Eight showcase moves, delivered as films |
| Flame FX for strangers | Rebuilt on 26 December so that an agent who has never seen it gets far with one sloppy sentence: elements, whole deeds (`powers.py`, `feats.py`, `strands.py`), a first scene out of the sentence (`craft.py`), a library of explained films (`flame library`), dressed avatars (`outfits.py`, `classic.py`). Eight new films made with it, seven rounds of critics, 6.5 to 7.5 out of 10 in the last ([blind/fx.md](blind/fx.md)); the pieces of `flame library` show them with Flame's own characters |
| 3D liquid and volumetric smoke, fog and light | Own simulations (`flow3d.py`, `gas3d.py`), kit blocks (`s.liquid`, `s.smoke`, `s.fog`, `s.light_beam`, `s.god_rays`, `s.burnout`), and their Roblox code (`Flame/VFX`). Python and Luau are held equal in a simulated Roblox, and the Luau is clean against Roblox's real type definitions. Never seen in Studio: how fast it runs there and whether the look holds is the first thing to check once the owner's PC works |
| What strangers get today | Second blind test, 27 December: a fresh Opus made a sword fight (one critic: 5.5 out of 10), a fresh Sonnet a water ball (6). The first scene out of one sentence with nothing edited: water ball 7 then 6.5, fireball 6.5 then 7, car burnout 4.5. One critic each from stills, so half a point means nothing. After those scores the side shot of thrown balls and the drift smoke were changed and no critic has seen that. Then five rounds on the hit itself with four one-sentence scenes: from 6.5 to 7 up to 6.5 to 7.5. The owner still found it a push, not a hit, and was right: contact, body and camera of the blow were rebuilt, and `flame critic` now asks for 90 out of 100 (its first two scores for untouched one-sentence scenes: 66 and 64). Weakest: cars; the throw seen from too far; lumpy liquid balls; endings smaller than in the eight loved films. Details in [blind/fx.md](blind/fx.md) |
| The buyer's own game | `flame game` (`game.py`, in the base, for all modules: `game.known(root)`) reads a place file, a model, a folder or a line printed in Studio, guesses the style and keeps it in `flame.json`. `s.style` and `world="game"` draw everything that way: `brush` on pictures, `cubes` and `facets` on meshes, `facets` on liquid. The reader was tried on places built by Rojo, not on a real published game |
| Dark things with a body | `darkmatter.py` (bodies out of thick strokes, a mesh per picture, 24 a second), `abyss.py` (`s.void`, `s.dark_matter`), `jaws.py` (`bite`, `ram`). In Roblox the black body is smooth plastic with a Highlight as its rim: untested in Studio |
| Beasts on legs, small stories, blocks | `dragon.py` (`s.dragon`: joints as nested places with a `path` each, poses by name, aimed by trying), `heist.py` (thief, treasure, burnt figure), `reveal.py` (eggs that hatch, chests that open, prizes, 3D letters, a crowd that cheers; `craft.py` writes a first scene for level up, heal, teleport, transformation and pickup from them), `disasters.py` (what a crowd does when something hits the whole map), `turned.py` (somebody becomes coins, gems, bricks or the buyer's own model, and many copies of a thing thrown, piled, rained), `theirs.py` (the buyer's own models and map in the preview, kept in `art/theirs.json` by `flame game`), `blocks.py` (loose cubes instead of painted clouds in a voxel game). Fourth blind test, a voxel "steal an egg" game: 63 of 100 from an independent critic, 86 from its maker; what it lacked is built since, not scored yet ([blind/fx.md](blind/fx.md)) |
| Flame Audio 0.1.0 | Finished offline. All eight moves have sound, 37 library sounds, export for Roblox |
| Tests | Before Motion: 760 passed, none skipped, with every optional tool present. With Motion: 831 passed, 3 skipped for want of Blender and Sculta, one fixed afterwards ([progress.md](progress.md#tests)) |
| Roblox Studio, a phone | **Never run.** Only a simulated Roblox |
| Flame Motion 0.1.0 | Works offline: the blocks for one body, and fights. One sentence writes a whole fight out of finished pieces (`flame motion start <id> --ask`, pieces in `beats.py` and `powers.py`, places in `places.py` and `sites.py`, clothes in `wear.py`), a car film or one ability, and `flame motion make <id> --fx --sound` films it. The owner rejected the first two fight films (26 Dec: animation "so mid", effects "terrible"); both were made again from the pieces and looked at by critic agents in rounds ([motion.md](motion.md)) |
| Flame 2D, the control window (GUI), licence keys, a shop page | Not started, on purpose: the owner said to leave them for now |

Everything is in `main`. Nothing lives only in the old chat, except the owner's own reference clips, which stay out of the repository: ask for them if you need them.

## What comes next

The owner's PC was broken on 26 December, so the Studio test waits. They asked for Flame Motion in the meantime, and then sent [the brief for it](briefs/flame-motion.txt) with two anime fights to study. Both are remade with original fighters: `corridor-fight` and `ember-and-thread` in `examples/showcase/moves`. Their films go into `videos/flame-motion` once the owner likes them.

1. **The Studio test (recommended).** It needs the owner's computer with Roblox Studio. The steps are in [studio.md](studio.md): `impact-spray` first, then `black-hole`, then a real phone. The pictures and measurements decide what has to be fixed. Sounds only play after an upload to Roblox; ask before any upload.
2. **A blind test of Flame Motion**: a fresh agent, only the installed product and one sloppy sentence, as was done for the other two. Then the owner's own opinion of the films.

## What the owner likes

Their words, from the chat:

- "we are NOT going for realism we ate going for magestical amazing!"
- "more juice … more shake more bigger black holes more bugger signs more debris"
- The black hole: "amazing 9.5/10". Red Moon: "love it 9.5/10". Crownfall Sword: "OMG … DUDE 10/10". The rest: "all … is a 9-10/10 but the flame dragon".
- The dragon needed the most work: "He shoul go out and eat the people". The version in the videos is the third.
- "the engine itslef needs to be good … so when next I tell jt it will give as good as a result".
- On sound: "make some cool sounds" should "do it perfect", and so should a detailed order: "the water should sound mistycales like crysticals and the person showud say woahhhh and then the draog soud shoud be a crazy roir".
- After listening to the clips with sound: they "sound good" (25 Dec). A day later, after the fight films: "the audio sounds bad … like a cheap phone speaker", and "what's the point of he audio engine if peopelcan do this exact same thign without". That started the rebuild of the generators as physics, with real recordings under them. The bar since then: a fresh agent with Flame Audio has to beat one with ordinary Python audio libraries at the same effort, and single sounds (punch, sword, explosion, rock, energy) come before any fight. First A or B video for their ears (26 Dec): "B mostly", at best two of five for Flame, and "WHY … when the like om guess debris falling sound scome they like feel like" bubbles. After stones, punch and blast were remade: three of five for Flame, sword swing and energy blast lost. Those two were rebuilt ("Sounds are decent"), and in video 4 Flame was picked for all five (27 Dec). A version with real recordings in front followed: "the before ones are better … we can mix and match". So the picked sounds are the standard, exactly as heard, and the others are second versions (`lead=True`, `slash(light=True)`: "a lighter slash"). Don't change the balance of these five without the owner's ears.

- On fights: first the movement alone, without effects, sound or shaking. "If the fight looks terrible when you disable Flame FX, then Flame Motion isn't ready." Low frame rates are fine. Parts should "feel like OHHH power" and parts "feel fluid".
- What they will not accept: a staff that goes through a body, arms that clip, walls that disappear, a kick that "feels weird". `solid.py`, `f.inside` and the notes of `flame motion make` are there because of it.
- On the remade forest fight ("amazing wayy better than before") they still saw: an arm bent where no arm goes, twitching, a sword that jerks back in a run, people who seem to teleport, and a sword that went through somebody who stayed in one piece. So shoulders and wrists have limits (`body.py`), `stage.calm` takes out jumps, and a blade that goes right through splits the body, with dark red cut faces and blood (`split.py`).
- On the third forest fight ("so much greater") they named two things and one rule. A move goes on after a cut in the same movement, somebody who falls is seen getting up, what is broken stays broken, and not every moment needs a cut. A slash that goes through the body cuts everything it crossed, with a real inside and blood that pours. The rule: **what they name is fixed in the engine and in the guide, for a car, one ability and a ten minute fight alike, never only in the film they saw.** That is `cuts.py`, `split.py`, `cars.py` and `hints.py`.
- Why Flame exists, in their words: it "saves you tokens and time", it should "one-shot it so it looks good enough" that only tweaks are left, and an agent who "doesn't know shit about Flame" has to find the right feature alone. Everything is built to be imported into Studio, even while it cannot be tried there.
- Somebody thrown into a wall needs a crater, cracks and dust, "not too much where it covers the screen".
- Films show the blocky R15 rig the owner sent, not a rounded one. It is somebody else's work: `flame.rigs` reads it from Flame's tools folder, and it is never committed or shipped. Without it films use Flame's own block body.
- People in films are real Roblox characters: that rig with real accessories, "regular roblox faces" and "classic roblox clothing" (26 Dec). Anything else was "ai slop". Those pictures are only for drawing our films, never in the repository or a product; what ships draws its own (`flame.classic`).
- **Checks are many, builds are few** (30 December, after one day took three quarters of a week's usage; "5 to 31 times" was about looking, not building). 3 or 4 rounds of building, 6 if the score still climbs, never more than 10. Inside a round look closely and often, stop when looking finds next to nothing, repair everything in one go. After each round a new critic scores it; 90 is the goal. Two rounds that do not move the score: stop and tell the owner why. That holds for blind tests too: not a new pair of agents after every small change to the engine. New films and pictures are shown while the work goes on, marked as unfinished.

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

**People in films**

- The owner wants real Roblox avatars: their R15 rig, real hair and accessories, regular Roblox faces, classic shirts and pants. Bodies made of bare blocks and drawn faces are "ai slop" to them.
- Flame paints its own classic clothes and flat faces (`classic.py`), and those ship. The rig, Roblox's hair and Roblox's faces are other people's work: `flame wear` keeps them in Flame's tools folder on this computer, they are only for drawing our films, and they are never committed or shipped. Without them films fall back to Flame's own.

**Fights**

- Every shot is worked out by itself, from a fresh read of the script: solving several shots in one loaded fight can give another camera, because a place left out in `s.put` goes on from the shot before. Films, pictures and the game file all do it fresh.
- Bodies are drawings that stand still for a twelfth of a second, the camera is not. A drawing is due 1 ms early in the game file, or a frame that falls right on it shows half of two drawings.
- `examples/showcase/effects/<fight>/effect.json` and its clips are written by `flame motion make`. After a change to the blocks or to `solid.py` make both fights again; a test compares one shot of each with its script.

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
- [briefs/flame-motion.txt](briefs/flame-motion.txt): Flame Motion, with the two fights.
- [briefs/flame-audio.txt](briefs/flame-audio.txt): Flame Audio. The owner's own words come first and win over the long part below them.
