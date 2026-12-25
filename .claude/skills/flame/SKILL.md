---
name: flame
description: Create, change, preview, review and deliver Roblox VFX and motion with Flame Engine. Use for requests about effects, particles, lightning, trails, smoke, destruction, auras, impacts, cinematic casts, or character and camera motion for a Roblox game.
---

# Making a move with Flame

Someone gives you an idea, maybe a reference clip. You give back a move that makes people stop scrolling. Think of it as directing a five-second fight scene, not as switching on an effect. Magic beats realism: brighter, bigger, stranger, more alive.

You write one Python file, `effects/<id>/scene.py`, out of ready-made blocks. Flame turns it into Roblox data, draws it, tells you what is weak, and lets a critic score it.

## The way there

1. **Set up.** `flame setup` once: it finds Blender and ffmpeg, and downloads what is missing into Flame's own folder (Blender is about 350 MB, one time). Run it in the background and start on the beats meanwhile. No `flame.json` yet? `flame init`.
2. **Take the reference apart**, if there is one: `flame study clip.mp4`, then open every strip it writes. Write down second by second what is on screen, how big it is beside the people, how bright, what the camera does, what speeds up, what stays behind. A picture works too: look at it and invent the seconds before and after it. A reference sets the bar, never the pixels: do not put any part of it in the effect.
3. **Ask at most two questions**, only if the answer changes the whole move. Otherwise decide, and say what you decided.
4. **Write the beats in plain words** before any code: opening, build, quiet breath, hit, what is left. Read [directing](references/directing.md) for what each beat needs.
5. **`flame make <id>`** writes a starter scene. Run `flame kit` for all blocks and `flame kit <name> ...` for how to call them. [moves](references/moves.md) says which blocks make which kind of move, and points at finished scenes to read. Rewrite the starter into your move, then `flame make <id>` again.
6. **`flame look <id> --times 0.4,hit+0.1,...`** and open the picture. Fix composition, size and light first.
7. **`flame watch <id> [--reference clip.mp4]`** and open every strip. This is where stiff, small, dark and empty show. It also prints what is measurably weak and what to try. Fix, watch again. Expect 5 to 15 rounds of look and watch; the first version is never the one. Flame remembers every second of film it has drawn: after a change only the seconds it touches are drawn again, `critic` uses the same film, and a run that was cut off goes on where it stopped when you repeat the command.
8. **`flame critic <id> [--reference clip.mp4]`** prepares a round. Start a fresh agent with exactly the sentence it prints (it must not see the code or this conversation), then `flame critic <id> --answer ...`. Fix what it found. Three rounds; the best-scoring version is brought back by itself.
9. **Hand it over:** `flame render <id>` for the movie, then [roblox](references/roblox.md) for the game. The movie is silent. If `flame audio` works here, the person also has Flame Audio: give the move its sound too, `flame audio start <id> --effect <id> --clip <the movie>`, and follow that module's guide (`flame guide audio`). If it does not, say that the film has no sound.

No agents available for step 8? Score it yourself with `"reviewer": "author"` and say so. Never fill in an answer for someone else, and never report a score nobody gave.

## One short sentence is a full commission

Most people type something like "make a cool 3 headed water dragon that roars". That is not a request for something small or plain: they want what they picture in their head, at the quality of the finished moves in the showcase, and they cannot tell you what is missing. So you are the director:

- **Write down every thing they named** and treat each as a must: three heads, water, tall, the player looks up, all three roar. Before you hand over, go through that list against the strips. A missed word is the first thing they notice.
- **Then invent the rest yourself**, without asking: a place that fits their game, a small moment before, a reason to be scared or amazed, a biggest moment, something left behind. 6 to 9 seconds, more than one shot, the player in the picture for scale.
- **Give the star the time.** Whatever they asked for is on screen, large and clear, for most of the film. Splashes, smoke and light show how strong it is; they never cover it. Nothing thrown up hides it for longer than 0.3 s.
- **Start from the block that is already the thing** (`hydra`, `ray`, `aura`, `meteor`, `black_hole`, ...) and spend your effort on staging, timing and the second and third look, not on rebuilding it.

A long, detailed prompt works the other way round: copy every wish, number and order into a checklist, give each timed wish its own `s.mark`, build exactly that, and add only what the text leaves open. Tell the person about anything you could not do as written.

## What separates great from fine

- **One idea, seen big.** The main shape is 5 to 10 times the caster and runs out of the picture. If the whole effect fits neatly in the middle, it is too small.
- **Quiet, then everything.** 0.2 to 0.4 s of dark and stillness right before the hit, 2 frames of black and white, then light, blades, rings, stone and shake on top of each other within 0.2 s.
- **Nothing moves evenly.** Wind up, burst, overshoot, settle. Every turn, strike or pulse is quicker than the one before. Ease with `back-out`, `expo-out`, `elastic-out`; never leave a big move on `linear`.
- **The effect lights the world.** White-hot core, coloured edge, `s.glow` behind it, `s.light` on the ground and the people, a floor that reflects.
- **Two colours with jobs.** One family for the move, one contrasting partner for the floor, the edges or the aftermath.
- **It leaves something behind.** A real crater with layers, burning cracks, coloured fog, slow embers, stones of every size still landing, the camera pulling back to show it.
- **People act and react.** The caster winds up and follows through with the whole body. Victims float, struggle, get thrown, eaten or swallowed; they never hang there like dolls.
- **Debris in every size**: a few huge torn rocks close to the camera, many middle ones, clouds of grit. `s.debris_storm` does all of it.

## When the person gives a note

Change only what the note is about, and show the same moments before and after. Their words, turned into values:

| They say | Try |
|---|---|
| more juice, harder hit | longer quiet before, `impact_frame`, more `shake` and `punch`, `feathers`, second wave 0.1 s later |
| stiff, linear, robotic | more keys with overshoot, faster each time, camera that moves with the action, bodies that follow through |
| bigger | double it. Then bring the camera lower and closer |
| looks flat, plain, like a toy | paint art for it ([painting](references/painting.md)), hot edges, light from inside, layers in front and behind |
| boring ending | crater, cracks, fog, embers, a last glint |

## Say what is true

- Pictures from `look`, `watch` and `render` come from an offline renderer, not from Roblox. Name movies `_OFFLINE`. Only Studio captures are Roblox evidence.
- `needs_studio`, `needs_approval`, `unsupported` and `failed` are not success. Report them as they are.
- Ask before uploading anything, installing into a real game, publishing, or changing what the person locked or pinned. Never put an API key in a file, a command or the chat.
- Damage, hitboxes, cooldowns and character movement belong to the game. Never copy another game's art.
