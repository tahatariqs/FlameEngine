# Blind tests for sound

Flame Audio is judged by what a stranger gets out of it. Each tester here was a fresh Claude that knew nothing of how Flame was built. It got a small game project, Flame installed the way a customer installs it, one request in a player's words, and nothing else. What it complained about was then fixed in the engine and its guide, and a new stranger tried again.

**Read the numbers for what they are.** They come from meters and from a small network that names what a sound resembles. No tester can hear, and neither could the engine's makers. Whether it sounds good is for a person to say.

## What they were asked, and what came out

| Round | Request | Got | Loudness | Quiet to loud | Heard as |
|---|---|---|---:|---:|---|
| 1 | Sword clip: *"make some cool sounds for it"* | 124 layers | -16.5 LUFS | 12.2 dB | Explosion .64, Boom .58 |
| 1 | Three-headed dragon: *"the water should sound mistycal like crystals ... the person should say woahhhh ... a crazy roar similar to the minecraft ender dragon"* | 100 layers | -14.6 | 15.1 | Roar .88, Speech .85 |
| 2 | Fire punch clip, a lazy prompt | 118 layers | -18.5 | 12.1 | Boom .92, Explosion .85, Rain .41 |
| 2 | Simulator menu sounds | 8 sounds in one key, packed for Roblox | | | |
| 2 | Racing game | 31 sounds, a 37 s demo, a drive script | | | |
| 3 | The sword again, same words, new stranger | 113 layers | -16.7 | 11.3 | Glass .54, Boom .53 |
| 3 | The dragon again, same words, new stranger | 122 layers | -15.7 | 17.1 | Glass .97, Speech .63, Roar .58 |
| 4 | Ice Queen clip, one lazy sentence | 130 layers | -17.1 | 12.2 | Glass .84, Shatter .65 |
| 4 | Shogun clip, a long and exact order | 98 layers | -18.4 | 19.3 | Boom .86, Gunshot .76 |
| 4 | Abandoned hospital: every sound a horror game needs, no clip | 33 sounds, a 41 s demo, packed for Roblox | | | |
| 5 | Black hole clip: *"make some cool sounds"* | 124 layers | -18.4 | 10.9 | Glass .96, Shatter .92 |
| 5 | The Ice Queen again, same words, new stranger | 169 layers | -15.5 | 11.4 | Gunshot .93, Explosion .91, Shatter .85 |
| 5 | Fishing game with a dragon in the lake, no clip | 15 sounds, a 31 s demo of 186 layers, packed for Roblox | -17.8 | 17.2 | Animal .98, Wind chime .98 |
| 6 | Red Moon clip: *"make some cool sounds for it"* | 83 layers | -15.5 | 13.3 | Shatter .97, Glass .92 |
| 6 | The dragon again, nearly the same words, new stranger | 152 layers | -15.5 | 13.8 | Music .93, Groan .80, Speech .77 |
| 7 | Five fight sounds for a game, no clip (message below), five strangers one after another | punch, sword, explosion, rock wall, energy blast each | | | see below |

Round 7 also had a fourth stranger with the same message and only Python and its audio libraries, no Flame. The third Flame stranger needed about 7 minutes. The owner got the pairs as A or B videos without being told which was which: against the first two Flame strangers the answer was *"B mostly"*, and B was Flame for two sounds of the five in either video. **So Flame Audio had not beaten plain Python.** The third Flame stranger worked with what was remade after that. The owner's answer to that video was *"BAAAB"*: **Flame won three of five** (punch, explosion, rock wall) and lost the sword swing and the energy blast. The plain rock wall and explosion were called "bubbles" and "empty plastic".

What the two that won had, and Flame's did not: a swing whose low, middle and edge ride on one curve, with a whole edge of steel tones after it; and a blast with one falling voice that can be followed over a chopped beam, where Flame had forty voices, which is fog. Both were rebuilt (`swipe`, `shing`, `surge`). After hearing them next to the old ones the owner said *"Sounds are decent"*. A fourth stranger then found the blast flat for a second and no block for a breaking wall; that became `wall`. A fifth worked with all of it. The owner's answer to that one, video 4, was *"A, B, B, B, A"*: **Flame for all five**. One listener, and one stranger on each side.

The same answer went on: *"it's not that these sound right … they don't sound like the actual sound effect. Like the rock breaking, especially the rock breaking A"*. The owner later said this was about the ones they had not picked. It was first taken to be about all of them, so the sounds were held against recordings of the real thing. With CLAP, a network that compares sound with words, the plain rock wall is nearest to "bubbles in water" out of six wrong answers, which is what the owner had said by ear. Flame's single stone, copied from one real dropped stone, is nearest to "an empty plastic bottle being hit", the owner's other word. What separates them from real falling rock is the top: the gritty takes that are heard as breaking stone have most of their sound above 2.5 kHz, and takes without that are heard as bubbles or hooves even when they are real.

So a version was made in which whole recorded events lead in `punch`, `slash`, `explosion`, `wall`, `crumble` and stone `debris`. How well the five fit their descriptions (mean over three takes, minus half of the nearest wrong answer; the plain ones and video 4's are one file each):

| | plain Python | Flame, video 4 | recordings in front |
|---|---|---|---|
| Punch | .19 | .15 | .24 |
| Sword swing | .20 | .16 | .24 |
| Explosion | .17 | .23 | .29 |
| Rock wall | .02 | .22 | .24 |
| Energy blast | .13 | .23 | .22 |

This number is a hint. It put plain Python's punch and sword above Flame's, and the owner chose Flame's. It was wrong again here: the owner heard video 4's sounds and the new ones side by side and said *"The before ones are better … The new ones are like also good"*, and of the sword *"the before one sounds like a heavier sword slash, while … the new one sounds like a lighter slash … we can use both of them"*. So video 4's sounds are the standard, bit for bit: the balance that stranger had set by hand is now inside the blocks and the starters. The version with recordings in front is `lead=True`, and `light=True` for a slash.

A second listener, [earshot](https://github.com/Leonxlnx/earshot), was tried beside YAMNet during this round, as a tool on the workbench and not a part of Flame. It caught one part of the new blast that made the whole sound read as code. It cannot choose for a person: it put Flame's old energy blast above the plain one the owner had picked.

Asked to score their own work, the three of round 5 gave 68, 65 and 65 of 100, the two of round 6 gave 72 and 70. That is their judgement from pictures and numbers.

The dragon is an original voice. Flame's own recordings are listed one by one and none is from a game, so there is nothing of Minecraft's in it.

## What they complained about, and what changed

| They said | Now |
|---|---|
| Notes never end; following one makes the next appear | The three that matter most are shown. Warnings are faults, info lines are questions |
| "Taken for Glass" names three blocks, none of them guilty | Each suspect is taken out once and listened to again; the one that is missed is named |
| A smaller moment ended up as loud as the climax, without a word | Flame rides the level so the climax leads by 4.5 dB, and says `rival` if it cannot |
| A lightning strike exactly on its flash was called 192 ms late | Timing is also read in the deep and in the bright part of the mix, where a strike shows under a roar |
| `takes` ranks a roar alone; the winner drowned in the scene | Each take is judged alone and in the mix |
| A sparkle is taken for a telephone | It was right: small bells between 1 and 3 kHz, one after another, are what phones do. Glitter now lives where wind chimes do, rewards are a hand over a harp, coins have a table under them. `tests/test_audio.py` holds the line |
| Spikes shooting up sound like gunfire | One tear through the ground with uneven bursts in it |
| Crystal water is silent at half strength | Water below, glass above, in step with the number |
| The ready-made engine is weak and far too loud in the game; my own sounds are ignored | A new engine, `drive`, `skid`, `nitro`, `crash`, `backfire`; any part can be a sound of your own; the volume you set is respected |
| Two hundred layers: 13 GB and no sign of life | A third of the memory, half the time, and a line that says how far it is |
| Loops are 15 % shorter than asked | Exactly as long, folded round their own end |
| Pictures of the clip only every 0.1 s | `watch --from 2.5 --to 3` shows every frame |
| "No faults" while a landing stone was a gunshot and a torn sky a rude noise | Every block is also listened to alone, and `mistaken` names it. Stones drag and settle, the sky tears without a tone, and `thud` is one thing landing |
| Four cuts in a busy film and a passage in black and white were not seen | `watch` finds cuts inside movement and says when a clip loses its colour. Of the four blows in that clip it still misses one |
| `speed` made a sound longer; a loudness that was missed was not mentioned | A layer lasts what it says. The loudness asked for is met, or the note says how close it got and why |
| Nothing ends when I want it to; my click dies in my own silence | `end=` on every block, `keep=` in a hush |
| No door, no creak, no whisper, no breath in a tool for horror | `door`, `creak`, `whisper` (any short line), `breathe`. How well the words are understood, a person has to hear |
| In the pack a slammed door was quieter than a lamp | A loudness asked for in the script keeps its distance from the others in the pack too |
| It keeps warning about a monitor that is meant to beep | `s.fine("monitor")` |
| Thirty sounds made, and the first mistake is told at the end | All scripts are checked first, and each sound is told as soon as it is ready |
| My finished recording came back at another level | `play(..., even=False)` leaves it as it is |
| Screams are a crow, a siren, a dog; `power` does nothing to them | A new scream: a thousand cycles a second, trembling seventy times, as a real one does. Heard as Screaming .83 to .91, before .35 to .50; crow is gone. `power` is heard |
| No "yeah", no cheering, no clapping, no finger snap | `yeah`, `woohoo`, `yay`, `boo`, `haha`, and `cheer`, `applause`, `snap`. A laugh is still heard as somebody saying "ha ha" |
| "Version 7 is back", but the film and the sound were still version 10 | An older version comes back whole: script, sound, film and pictures |
| "No faults" while the build-up was nearly as loud as the blast | `no-room` says so, and by how much |
| One candidate with a mistake threw away a whole `try`, with a Python error | The bad one is skipped with its reason, the rest are played. A curve where a block wants a number is told in words |
| `click` clicks twice | Once. `back=1` gives the key coming up again |
| It says a block is mistaken for something, .67 against .65 | Closer than .1 says nothing, so nothing is said |
| Footsteps outside echo like shots | Nobody hears their own steps come back across a field: they are nearly dry there |
| `end=` works on blocks but not on my own layers; `watch --step` is ignored for a part of a clip | Both do what they say |
| I said how far the dragon carries, and it played in both ears everywhere | A sound with `near` or `far` stands somewhere in the world |
| A 31 second dragon catch started as a menu button, because the request said "legendary" | Only short sounds, or ones named after a button, start as a menu |
| It is slow | The filter that moves was 40 % of a build. It gives the same samples (to 14 decimal places) about five times faster; a 57 layer sound on one core went from 23.7 s to 13.9 s |
| Falling rubble is taken for rain | `crumble` let go in rushes with a held breath between them, on a mass that slides (changed again in round 7). Water was .47 by itself and is no longer among its first six guesses. It can still be taken for shots (.59 at size 4, .44 at size 6) |
| My sword cut was a gunshot in the mix (.83) and nothing warned me | `stray` also listens for gunfire where nothing that bangs is starting |
| No ready-made energy slash that hangs in the air; held magic tones are a car horn | `slash(..., hang=0.8)`: air and breathy metal, no chord. Heard as Whoosh .60, Arrow .53; the horn is gone |
| A dark glow is a car | It was: low noise under a deep drone is a road. Dark, gravity and arcane glows stand higher, with glass far above: Vehicle .86 before, Music .96 now |
| Electricity never sounds like electricity to the checker | It has no word for it. The guide says which of its words are right for electricity and magic, and which are wrong for anything |
| A camera cut to a brighter picture was called a flash | Brightness is compared within one shot |
| The void roar is dull and drives off like a car | Its scream is brighter, and the deep second throat stops before the voice does. Short ones: Roar .69 before, .81 now |
| Crystal spikes are a car horn | They break something on their way up: Shatter .93, before Music .92 |
| The crystal water vanished under the roars | `s.keep_up("sea")` lets a block stay where it is while others step back |
| It told me to turn up the very roar that covered the new one | It names the block whose loudest part starts there, not one whose echo happens to |
| Results of an earlier `try` lie among the new ones; `blocks roar` does not show the void one's parts | Cleared each time; `flame audio blocks "roar(who='void')"` |
| It said my mix was almost mono | It measured the deep end too, which is in the middle on purpose. Width is now read above 250 Hz |
| **The owner:** the rock wall sounds good at first, then the falling pieces are bubbles | Each big stone landed as three or four soft low taps, rang with one tone and had a soft low note under it; and among the recordings filed under stone were fists on a wall and a dragged block. Now one hard knock, over in a hundredth of a second, compared with a real stone dropped nine times. `test_stones_knock_and_never_bubble` holds the line. The plain Python rock wall has the same fault, more of it: .28 of each knock in one tone, Flame .13, a real stone .11 |
| **The owner:** "B mostly" | Beside the plain sounds, Flame's punch was a spike with a long rumble and its energy blast was hiss. The punch is now a dense wall for a tenth of a second and short; the blast has a growl under its cry and pieces that dive out of it |
| **The owner:** "BAAAB" | The sword was three airs peaking one after another with two clean notes; the blast was forty voices. `slash` now rides on one curve with a whole edge of steel, `energy_blast` has one voice over a beam. `test_a_swing_rides_on_one_curve` |
| No block for a wall that breaks: the starter gave one knock and scattered clicks | `wall(at, material=, size=)`: crack, burst, the upper half, then rock by rock |
| Late stones as loud as the blast | `crumble`, `debris` and `explosion` thin out and also die away. `test_a_wall_breaks_and_dies_away` |
| The energy blast stays loud for a second | It leaves sooner: 0.8 s after its loudest moment the fifth stranger's blast was 12 dB down, the fourth's 8 |
| `charge=0.7` and `0.75` do different things and nothing says so | Up to 0.5 is one breath in, more gathers. The block says it |
| `blocks sword` is an error | It shows `slash`, and says so |
| Turning many parts up changes nothing | The guide says why, and names `loudness` and `phones` |
| **The owner:** they do not sound like the actual thing | Said about the plain ones, as it turned out. A second version with a recorded event in front came out of it (`lead=True`). YAMNet on the rock wall's first second: Crack .95, Breaking .82, Crushing .64 |
| Falling glass drowns in an explosion led by a recording | The mixer knows which recordings are tails and which are details. `test_glass_stays_clear_of_the_blast` |
| Five quick cuts are one long roar | Each cut of a flurry is shorter and faster, with air between them |
| Swords, energy and hits have no starting point of their own; a sound for a game starts like a clip | `flame audio start heavy-punch` begins with the right block, with the blow named `hit`, and a game can start right on it |
| A blink of full silence turns a punch into a gun | The starter and the guide use one that dips 14 dB |
| Big rocks sound like a basketball | A rock tips over, meets the ground with a smaller edge and grinds to a stop |
| Is it hard enough? | `make` says how far the hit jumps out, how much of it a phone keeps and how long it stands |
| Several sounds at once are told twice; `check` takes only one | Once, at the end; `check a b c` |
| `s.level` cannot reach "the weight of every boulder" | `s.level("boulders*/weight", -3)` |

## Round 8: somebody's own game, and cars (27 December 2026)

A fresh Opus agent got the installed product and a small low-poly robbery game with its own scripts and city ambience, and was asked for the sounds that were missing. It read the style, left the ambience alone and timed its sounds to the markers in the game's code. Nobody has listened to the result yet. What it stumbled over, and what became of it:

| What happened | Now |
|---|---|
| "the robber smashes the glass case" started as a stone wall | Words that say how ("smash") count only when no other word says what. `test_a_starter_hears_what_and_for_which_game` |
| No starter for doors, none for cars | Doors, car doors, engine start, revving, driving |
| Every starter is made for big anime fights | `--style realistic` or `cartoon`, also understood from the person's words |
| An opening door comes to rest 0.3 s later than the script says | `door(..., stops=0.5)` |
| The cartoon settings of the guide dulled the punch | The agent's own, better ones are in the guide and the starter |
| `try` cannot leave the recordings out; a sound taken for a pig got no warning; run beside the project, Flame did not say where it is | `--no-recordings`; farm animals are on the list; it names the folder |

**The owner:** car sounds, "Ferrari type or a Lamborghini type". Flame's made engine beside a real one is read as a synthesizer and its exhaust note as a siren, so `lead=True` plays recorded engines at the speed the script asks for. The listening machine on the made V8 layers alone: Siren 1.00 for the note, Music .83 for the growl. On the whole V10 drive: Vehicle .99, Car .95, Race car .80. The owner has the video; no answer yet.

**The owner:** study how the big car games build their sounds, copy nothing, make ours as good. What their developers and manuals say, and what Flame did about it:

| What they do | Where it is said | In Flame |
|---|---|---|
| Pieces of real recordings at every engine speed, not one loop pitched up | [Forza Horizon 5](https://www.asoundeffect.com/forza-5-game-audio/), [Burnout](https://designingsound.org/2017/08/31/burnout-a-sound-design-retrospective-with-ben-minto/) | `revs` did that already |
| Engine and exhaust are separate sounds, each with its own level and muffling on and off the gas | [BeamNG's manual](https://documentation.beamng.com/modding/vehicle/sections/sounds/engine_audio/), [Gran Turismo 7](https://www.gtplanet.net/?p=146400) | a third recorded engine, `pipe`, under the first two |
| Bangs and crackles recorded for themselves and played when the driver lifts off or shifts | Forza Horizon 5, BeamNG | recorded `pop` and `bang`; `crackle`; `drive`, `rev` and `gear_change` bring them with `lead=True` |
| The engine steps back on a long pull and returns with each shift | [Mad Max](https://www.asoundeffect.com/game-audio-vehicle-sounds-mad-max), [Need for Speed Unbound](https://80.lv/articles/a-deep-dive-into-need-for-speed-unbound-s-sound-design) | `drive` does it by up to 3 dB |
| Cars going past, tunnels, tyres | Need for Speed Unbound, Gran Turismo 7 | `car_pass`, `space="tunnel"`, recorded `squeal` in `skid(lead=True)` |

Beside real recordings the first version was too even: the same loudness with the foot down and off. Idle and coasting now lie about 20 dB under full gas. The listening machine on the new V10 drive: Vehicle .98, Car .93, Race car .67; on the one before, Car .95 and Race car .80, so it does not say that the new one is better. On revs alone it is unsure, before and now. The owner has both versions side by side; no answer yet.
