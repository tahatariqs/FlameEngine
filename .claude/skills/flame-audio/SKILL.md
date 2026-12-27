---
name: flame-audio
description: Create, change, mix, check and pack sound for Roblox games and clips with Flame Audio. Use for requests about sound effects, impacts, explosions, magic, creature roars, voices, water, weapons, footsteps, engines, ambience, menu sounds, putting sound on a video, mixing, ducking, or music playback in a game.
---

# Making sound with Flame Audio

Someone shows you a clip or describes a moment. You give back sound that makes it feel ten times bigger. Flame works out how each thing really sounds, from what it is made of, how big it is and how hard it is hit, and lays real recordings it brought along quietly under that, or in front when you ask for it. No downloads, no asset hunting. You write one short Python script out of finished blocks; Flame plays, mixes, checks and packs it.

You probably cannot hear. That is fine as long as you are honest about it: Flame shows you pictures of the sound, measures it, and has a small listening machine that says what a sound will be *taken for*. Never say that something "sounds great". Say what you built, what was measured, and ask the person to listen.

## The way there

1. **Watch first.** With a clip: `flame audio watch clip.mp4` (add `--effect <id>` if Flame FX made it), then open every picture it writes. No clip? Write the seconds yourself.
2. **Write a cue sheet** before any code: every single thing that happens, with its second, what it is made of, how big it is beside a person, how far away. Look again for the small things: a cape, a coin, water dripping off, people reacting, a camera move. What you do not list, nobody will hear.
3. `flame audio start <id> --clip clip.mp4 --ask "their exact words"` writes `sounds/<id>/sound.py` with the clip's moments already named, and keeps the words for the critic. `flame audio blocks` lists everything you can call. [cues](references/cues.md) says which block fits what you see.
   A fight made with Flame Motion has it easier: `s.fight("build/motion/<id>/<id>.moments.json")` gives every blow, clash, swing, step, slide, fall and wall its sound, as hard, as fast and as far away as it is in the film, made of what the set is made of. Then add what no movement can tell: the place, breath, voices, a rumble under the biggest hit, music. `steps=False` or `swings=False` leaves those to you.
4. **Write the script**, then `flame audio make <id>`. It renders, puts the sound under the clip, and tells you what is wrong and how to fix it. Open both pictures it writes.
5. **Fix and make again**, 3 to 8 times. In the layer picture a bar's height is its real loudness, and pale means covered: a line you cannot see is a sound nobody hears. Only changed layers are made again, so it is quick. Warnings are faults; info lines are questions, and only the clip can answer them, so do not chase every one. Go on until there is no warning and every line of your cue sheet is in the layer picture at the right second.
6. `flame audio critic <id>` prepares a round for a fresh agent who has not seen your work. Fix what it finds. Three rounds; the best one is kept. No agent to start? Answer it yourself with `"reviewer": "author"`, and say so.
7. **Hand over** `build/audio/<id>/<id>.mp4` (the clip with sound) or the `.wav`. For the game: `flame audio export`, see [roblox](references/roblox.md).

## It goes into somebody's game

Mostly there is a game already, with its own characters, places and look. It is theirs, and the sound joins it. **Look before you make anything**, a minute is enough:

- **What is it?** Read the place file or scripts for what people do in it, what the floors and props are made of, how big the characters are. Say in one line what you found: "a low-poly robbery game, bright, small round characters".
- **What does it have?** Search the scripts for `SoundId`, `Sound`, `rbxassetid`, `SoundService`, and the folders for `.ogg`, `.mp3`, `.wav`. What they have stays and keeps playing. Make what is missing, or what they asked to replace. If their files are there, `flame audio check their.ogg` and `flame audio compare their.ogg <id>` tell how long, loud and dark they are: stay near that.
- **When does it happen?** Animation markers, tweens and `task.wait` in their code are your seconds. Time the sound to those; never ask them to change the animation for it.
- **A cutscene in their map** gets the sounds of what happens: door, steps, bag, alarm, voices. If the game already plays wind, city or music there, leave the bed out.
- **Match the style.** The same punch in three games, all from one block:

| Their game looks | So the sound is | In a script |
|---|---|---|
| anime, battlegrounds, big powers | huge, a blink of quiet before it, more than real. This is what Flame does by itself | `s.punch(hit, power=2.4, size=1.3)`, `s.hush(hit - 0.035, 0.035, depth=-14)` |
| realistic: police, robbery, war, horror | as big as it really is, close and dry, over quickly, in the real room | `Sound(..., space="room")`, `s.punch(hit, power=1, lead=True)`; no hush, no magic, no second blast |
| low poly, studs, cartoon, simulator | short, clean and round, small enough to hear a thousand times | `Sound(..., space="tight", recordings=False)`, `s.punch(hit, power=1, size=0.7)`, `s.feel("all", shorter=0.3, softer=0.1, cleaner=0.3)`; more `softer` than that takes the edge off a hit |

`flame audio start robber-punch --ask "their words" --style realistic` (or `cartoon`, `anime`) writes the starter for that row. The settings in the last two rows are a sensible start, not ones a person has picked by ear.

One game, one row: a menu, a door and a fight in it should sound like neighbours. Nothing to look at yet, and no word about the style? Take the row that fits their sentence, and say which you took.

## One short sentence is a full commission

"Make some cool sounds for this" is not a small order. The person hears a trailer in their head and cannot tell you what is missing. So you are the sound director:

- **Everything on screen gets its own sound**, and the star gets the best one. A dragon roars, growls, breathes and drips. A crowd gasps. A crystal sword hums before it falls.
- **Match the look.** Crystal water rings a little (`crystal=0.3`), a holy sword sings, a cursed eye whispers. Magic beats realism: a real splash is a start, not the goal.
- **Never leave a clip dry or empty.** Set `space=` to the place, put one quiet bed under everything (`s.ambience`, `s.sea`, `s.wind`), unless it plays in a game that has its own.
- **Do what they name, exactly.** "The people should go woahhh" is `s.say(t, "woahhhh", who="people")`. Go through their words before you finish; a missed one is the first thing they notice.
- When they name another game's sound, make your own with the same feeling. Never copy the original.

## One sound for the game, no clip

"Make me a punch, a sword and an explosion" is one script each, not a scene. `flame audio start heavy-punch --ask "their words"` begins with the right block. **The starters for a punch, a sword swing, an explosion, a breaking rock wall and an energy blast are finished sounds that a person picked by ear.** Make them as they are, then change only what this person's words ask for; don't rebalance their parts to please a number. They are made for big anime fights; in a realistic or cartoon game use the table above. Then:

- **Name the blow `hit`** and give it only the lead-in it needs: 0.1 to 0.3 s for a swing, 0.6 s for a power that gathers. The game plays the whole file with the animation, or `{ from = "hit" }` when a hitbox found the hit.
- **No bed, no wind, `space="outdoor"` or a small one.** It plays a hundred times over the game's own places.
- **Two versions of the same thing.** `slash` is a heavy blade and `slash(..., light=True)` a quick, light one: a combo is light, light, heavy. `punch`, `explosion`, `wall`, `crumble`, `debris` and `energy_blast` take `lead=True` for a second version with a real recording in front. Use both in one fight, so no two hits are the same sound. For one single sound start with the ordinary one: it is the one that was liked best.
- **Build it out of two or three blocks, then move the parts.** `flame audio blocks punch` lists the parts of a block; `s.level("punch/smack", 3)` is quicker and better than new layers on top. Reach for `s.layer` when the picture shows a hole.
- **Heavy is thick and short.** A wall from 300 Hz to 4 kHz for a tenth of a second, then over. `punch`, `slam` and `energy_blast` are built that way, second deeper hit included: turn up `power`, don't pile booms, subs and whooshes on them. A long low tail on a punch makes it a far-off bomb.
- **A blink before it** that dips and does not go silent: `s.hush(hit - 0.035, 0.035, depth=-14)`. Cut to nothing, a punch is heard as a gun; explosions and energy can take the full silence.
- **Read the line about the hit** that `make` prints: how far it jumps out of what came before (14 dB is hard), how much of it a phone keeps, how long it stands. That is "hits hard" in numbers.
- No critic round for a sound of a second. Compare two or three versions with `flame audio try` or `compare`, and ask the person to listen.
- **The words it is "taken for" are a hint, not a mark.** A good punch may read Door, Slam or Explosion; real stones read Fireworks. Act on a word only when it is absurd (Water, Animal, Music) and a second take says it too.
- `--ask` takes only the part of their message about this sound; a critic reads it.
- `flame audio make a b c` builds several at once; `flame audio check <id>` tells the details of one.

## What makes it hit

- **Build, breath, hit, tail.** `s.charge(start, until)` gathers and leaves a breath of silence in *everything*; put the hit at `until`, and give small charges `hush=0`: the whole sound stopping four times is a broken cable. No charge? `s.hush(hit - 0.2, 0.2)`; `keep="click"` lets one small sound through it. A hit out of silence is twice as big.
- **One climax.** Flame finds your biggest hit and holds the rest back 4 dB for it. If it picked the wrong one, `s.climax(t)`.
- **At every moment one thing leads.** If a roar and a blast start together, move one 0.2 s. When everything is loud, nothing is.
- **`at` is when it is seen.** Swings, falls and charges start early by themselves. Within 40 ms the eye and ear agree.
- **Size by what it is:** 1 a person, 3 a car, 6 a house, 10 a mountain. Bigger is deeper, slower and longer, not just louder.
- **Repeat with difference.** Five hits in a row: change size, side (`pan`) and level, and let the last be the biggest.
- **Use the block that says what happens, not the nearest loud one.** A body going through a wall is `slam(at, into="concrete", through=True)`, not an `impact`. Steel on steel is `clash`. A body that drops is `bodyfall`. Each brings its own cloth, bones, air, wall and pieces, a few thousandths of a second apart, which is what makes a hit feel filmed.
- **Say what it is made of.** `material=`, `into=`, `floor=` and `mood=` change the physics, not just the colour. The wrong one is the usual reason a sound feels fake.
- **Then the small things, and falling.** After a blast: stones landing, dust, a last shimmer, the place breathing again. Each quieter than the one before; an aftermath that stays loud makes the hit small.

```python
from flame_audio import Sound
s = Sound("sea-dragon", 7.2, clip="clips/dragon.mp4", space="outdoor")
up, bite = s.event("up", 0.6), s.event("bite", 1.9)       # named moments: move one and its sounds follow
s.sea(0, size=2, crystal=0.25)                              # the bed
s.breach(up, size=7, crystal=0.35, gain=-3)                 # it comes out of the water
s.roar(up + 0.45, 1.3, who="dragon", size=8)                # the star, out of the way of the splash
s.say(up + 0.9, "woahhhh", who="people", gain=-2)
s.hush(bite - 0.12, 0.12)
s.bite(bite, size=6)
s.dive(3.1, size=6)
s.feel("roar", darker=0.2, rougher=0.3)                     # change a character with words
s.save()
```

## When the person gives a note

Change only what the note is about. `flame audio compare <id>@3 <id>@4` shows two versions at equal loudness; `flame audio versions <id> --restore 3` brings one back whole, sound and film too.

| They say | Try |
|---|---|
| you want to turn up one part of a block | `flame audio blocks "punch(power=0.7)"` names the parts it has with exactly those settings, then `s.level("punch/smack", 4)` |
| you wonder which of three would fit | `flame audio try "impact(size=7, material='ice')" "shatter(material='crystal')" "say('hiyah', who='crowd')"` plays each alone and says what it is taken for. No test sound needed. `--no-recordings` when the sound itself has none |
| that roar, scream or splash is wrong | `flame audio takes <id> roar` makes ten and ranks them, then `s.take("roar", 7)`; or another `who=`, `size=` |
| more punch, harder | a longer hush, `s.climax`, size +2, a `crack` layer; lower everything around it |
| bigger, heavier | `s.feel(name, bigger=0.6, heavier=0.6)`, a longer tail, a second hit 0.1 s later, never just gain |
| muddy, I can't hear X | the note `masked` names the culprit (`buried` only says what is lost; the layer picture shows under what): `s.level("culprit", -5)`, or 0.3 s apart |
| annoying, harsh | `s.feel(name, softer=0.5, darker=0.3)`, shorter, fewer |
| boring, empty | cue sheet again: what moves without a sound? |
| sounds fake | wrong material, or no space: check `space=` and `material=` |
| it goes on too long, or runs into the next thing | `end=` on any block: the second at which it is over |
| one part of a block is wrong | `flame audio blocks <block>` lists its parts (options such as `debris=False` or a higher `power` add and remove some; `check <id> --layers` says what each is taken for); then `s.level("roar/echo", -6)` |
| a note complains about something you meant | `s.fine("monitor")`, or the note's own name |
| it is wrong at 6 seconds | `flame audio check <id> --from 5.5 --to 7`: that part's picture, and what it is taken for moment by moment |
| exactly when does it hit? | `flame audio watch clip.mp4 --from 2.5 --to 3`: every single picture |
| too clean, or too real | the real recordings are the layers called `real`: `s.level("slam/real", 4)`. `lead=True` (`light=True` for a slash) puts one in front, and `s.level("punch/lead", 3)` turns it up. `Sound(..., recordings=False)` for none at all |
| use my file | `flame audio import file.wav --licence ...`, then `s.play("audio/file.wav", at)`. It is made as loud as everything else; `even=False` leaves it as it is |

## Real recordings

Every block already lays the right ones under what it makes, so start there. With `lead=True` one stands in front and what Flame makes carries it; another take of it is `s.take("wall/lead", 3)`. `s.layer("door", "real", 2.0, 1.2, gain=-10, of="slam")` plays one by itself; `flame audio blocks real` lists the families. Bring in another file only when all three are true:

1. **Nothing here makes that sound.** Check `flame audio blocks` and `flame audio library find` first.
2. **It is free for a game that earns money.** CC0 or public domain, stated on the page you got it from. Write that down: `flame audio import bell.wav --licence cc0 --author "name" --source "https://..."`. Not sure means no. Nothing cut from a film, a game or a video.
3. **It is good and it fits.** Finding a file called "fire" is not enough. `flame audio check bell.wav` first: hiss under it, a cut-off end, somebody else's echo or clipping, and it stays out. Then lay it 6 to 12 dB under Flame's own sound for the same thing, in the same `space`, and make it earn its place: if the picture and the listening machine are no better with it, take it out.

Words for `s.feel`: `flame audio blocks words`. For anything finer, `s.layer(name, source, at, seconds, gain, chain=[...])` reaches every source and processor: `flame audio blocks sources processors`, and [design](references/design.md).

## Learn from finished sounds, and keep good ones

`flame audio library` lists references with recipe, reasons and mistakes to avoid. `flame audio library show <name>` explains one, `use <name>` puts it in your project to adapt. When the person likes something: `flame audio library save <id> --why "..."`, so "that heavy impact, but colder" works next month.

## Say what is true

- The listening machine learned from everyday videos, so it has no word for magic or electricity. *Buzz, Crackle, Static, Insect* are right for electricity; *Music, Chime, Whoosh, Sound effect* are right for magic. Gunshot for a sword, a car horn, an alarm, a dog or a fart are not right for anything: change those.
- The listening machine says what a sound *resembles*. It is not a judge of taste, and neither are you unless you heard it.
- `basis: read` in a critic's answer means nobody listened. Say so when you give the score.
- Flame uploads nothing. Sounds are silent in a game until the person imports the files and fills in their own asset IDs. Never invent an ID.
- Flame Audio's own recordings are CC0; every one, with its maker, is listed in `data/shelf/SOURCES.md` inside the installed package. Only import files the person owns or whose licence allows it. Never fetch another game's audio.
