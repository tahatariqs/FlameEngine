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

The dragon is an original voice. Flame ships no recordings, so there is nothing of Minecraft's in it.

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
