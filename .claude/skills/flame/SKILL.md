---
name: flame
description: Create, change, preview, review and deliver Roblox VFX and motion with Flame Engine. Use for requests about effects, particles, lightning, trails, smoke, fog, volumetric light, water and other liquids, explosions, gun flashes, bullet hits, cars and burnouts, car wrecks, robberies, destruction, auras, impacts, cinematic casts, sword or magic abilities, anime style moves, or character and camera motion for a Roblox game.
---

# Making VFX with Flame

Somebody types one sentence and expects what they see in their head, at the level of the best clips they have ever watched. They cannot tell you what is missing. You have everything needed here, offline: simulated fluids, 3D liquid, volumetric smoke and light, thousands of flecks that take shapes, textures that move, sculpted beasts, breaking ground, a camera, a renderer, and critics. A plain result is never the engine's limit. It means a tool was not used.

## First of all: whose game is it for?

The effect goes into **their** game, so it has to look as if that game had always had it. A realistic dragon in a game made of studs looks as wrong as a dragon of cubes in a realistic one. Before the first scene:

1. Look round their project for a place file (`.rbxl`, `.rbxlx`) or a game folder, and run **`flame game <path>`**. It reads the style, the colours, the ground, the time of day, and which people and models they already have. Is the place only open in Studio and you can run code there? `flame game --snippet` prints a small script that only reads; save the line it prints and pass it with `flame game --facts <file>`.
2. Nothing to read, but a picture, a name or a word tells you ("it is a steal-an-egg game with studs")? **`flame game --style voxel`** (or `lowpoly`, `realistic`, `anime`). It is a guess of the tool when it says so: look at their pictures and correct it the same way.
3. From then on every block draws itself that way: `voxel` builds beasts, stones, water and dark matter out of cubes and paints with square pixels; `lowpoly` gives facets and flat colours; `realistic` soft edges, less glow and no drawn frames; `anime` is Flame's own look. `world="game"` in `Scene(...)` is a stage with their ground and their light.
4. **Use what they have.** Their characters, sword, map and models stay theirs: name the parts and let the effect sit on them. Once `flame game` has read their place, `s.theirs("DragonEgg", place)` puts their own model into the film, `s.treasure("dragon egg", place)` finds the one that fits, and `s.their_map(around, place)` stands their map round the scene. Model only what is missing, in their style and their colours.
5. **A game made of blocks** gets fire, smoke, dust, stones and shock waves made of blocks by itself; for ideas of your own there are `s.cubes` (with `lumps=True` for smoke and fire bigger than two studs: little clouds of cubes instead of large bare boxes) and `s.hoop`.

Nothing at all to go by? Then it is Flame's own look, and say so in one line when you hand over.

**A realistic game (GTA, robbery, police, war, "like real life")?** Then none of the drawn moves below: Flame has a realistic side of its own with simulated fire, volumetric smoke, guns, wrecks and doors that are blown out. Read [realistic](references/realistic.md) instead of [good](references/good.md); `flame brief` and `flame make --ask` choose it by their words.

## Start here, always

```
flame brief "their exact words"
```

It tells you what they ask for (a move or a fight), which elements and blocks already are the things they named, **which of Flame's machines the sentence calls for (use those: they are what nobody could draw by hand)**, which finished pieces are close to it, and the next command. Then:

1. **`flame setup`** once, in the background (finds or fetches Blender and ffmpeg). No `flame.json` yet: `flame init`.
2. **Look at finished work before you write any.** `flame library` lists the reference pieces, `flame library <name>` gives you its strip of pictures, how it works, why it looks good, and its script. Open the pictures of the two nearest ones. That is the level to reach. [What good VFX is](references/good.md) says the same in words. Read it once, it is short.
3. **`flame make <id> --ask "their exact words"`** writes a first scene, made of their words, that already has every beat: gather, grow, a quiet breath, the hit, what is left. It is a floor, not the result. Not everything is an attack: for a level up, a healing, a teleport, a hatching egg or a chest it writes a scene where something good happens to a player and others look on; for a meteor, a tornado, a tsunami, an earthquake or a black hole that comes over a map, everybody looks up, runs and is thrown; for "they turn into coins" (bricks, gems, money, hearts, a model of their own) the body becomes it limb by limb, bursts, and it all becomes one giant one.
4. **Make it theirs.** Go through their sentence word by word and make each thing big and clear. Add the one idea nobody asked for. Choose blocks with `flame kit` and [the toolbox](references/toolbox.md), stage it with [directing](references/directing.md).
5. **`flame look <id> --times 0.4,hit+0.1,...`** and open the picture. Fix composition, size and light first.
6. **`flame watch <id>`** and open every strip. Stiff, small, dark and empty show here. Write down everything you see, fix all of it in one go, look again. Looking is cheap (only the seconds you touched are drawn again), so look closely and as often as it still finds something; when a look finds next to nothing, stop looking and ask the critic.
7. **Critic rounds, always, without being asked, until the score is 90 out of 100.** `flame critic <id>` lays out every picture, the bar beside them, and prints one sentence. Start a fresh agent with exactly that sentence (it must not see your code or this conversation), then `flame critic <id> --answer ...`. Fix everything marked `!!!` and what costs the most points, look at it yourself, ask a **new** critic. A first version gets 30 to 45. You are done at **90 with nothing marked `!!!`**. That takes **3 or 4 rounds, 6 at the most**: every round costs the person usage, so one round is many repairs and never the whole thing again for one small flaw. **Two rounds that do not move the score: stop**, hand over the best one and tell the person the score, what holds it down and what you would do about it; they decide. Flame counts and says STOP HERE by itself. No agents available? Be the critic yourself (`"reviewer": "author"`) and say so; agents judge their own work 15 to 25 points too kindly, so your own 90 does not finish a film. Never write down a score nobody gave.
8. **`flame render <id>`** for the film. Hand it over with the last score, how many rounds it took and what the critic still found. Then [into the game](references/roblox.md). The film is silent: if `flame audio` works here, give it sound (`flame guide audio`).

**Is it a fight between people?** Flame Motion makes the bodies, the shots and the film, Flame FX answers every blow: read [effects in a fight](references/effects-in-a-fight.md) and `flame guide motion-fights`.

**Did they send a clip?** `flame study clip.mp4`, open every strip, and write down second by second what is on screen, how big beside the people, how bright, what speeds up, what stays behind. It sets the bar. None of its pixels, people or marks go into the work.

### How to get from 40 to 90

- **Mistakes and power are two different things, and 90 needs both.** Mistakes: it floats, misses, cuts through, vanishes, stands still, nobody can tell what it is. Power: is this the coolest thing they have seen this week? A film without a mistake can still be a 60.
- **One round, many repairs.** The critic names the pictures, the cause is yours to find: repair it where it comes from, not with one more flash on top.
- **Do not lose what was good.** From the second round on the command draws the best round and this one side by side. Open that first. Whatever was better before goes back.
- **A round that did not move the score:** no more polishing. Replace the weakest part: another block, another shape, another idea for that moment, another place for the camera. A second one: stop and tell them.
- **Film once, at the end.** `flame look` and `flame watch` show the mistakes for a fraction of the time of `flame render`.
- **A new critic every round.** Never tell one the last score, what you changed or what you hope for.
- They want fewer rounds? Stop where they say, and tell them the score. More than 6 only when they ask for it (`--rounds`, never above 10).

## The six things that make the difference

1. **Things have a body.** Anything they named is seen from more than one side, so it is a body or a hole, never a picture lying on the floor or standing in the air like a sticker. The owner of this engine about a shadow dragon painted on the ground: "it just feels like a purple image". A shadow, a curse, dark magic: `s.dark_matter` (black, alive, 3D). A portal, a grave, a hole: `s.void` (one looks down into it). Beasts: `s.dragon` (on four legs, with wings: it sleeps, wakes, walks, roars, breathes fire), `s.creature` (a serpent), `s.hydra` (heads out of the ground). If something flat really must be there, let it move and let real things come out of it: liquid, smoke, flecks, light. `flame make` names every sticker it finds.
2. **The element does it, not a glow.** `power = s.element("fire")` (water, blood, lightning, ice, shadow, wind, light, poison, blossom) cuts, hits, charges, throws, streams and finishes in its own moving art. Two fighters, two elements: never the same burst in another colour.
3. **Every surface moves.** Fire, smoke, blood, energy, threads, portals: always a simulated flipbook (`s.fluid`, `s.film`), a stream (`power.trail`, `s.fire_river`, `s.ray`, `s.breath`), a living thread (`s.web`, `s.cord`), a swarm (`s.swarm`), real liquid (`s.liquid`, `power.pour`) or volumetric smoke (`s.smoke`, `s.fog`). Wet things are liquid, thick smoke is volumetric: never a flat picture of them. A plain block, cylinder or still picture that stands in for one of these is the first thing people call cheap. Never build a "beam", a "blood line" or a "web" out of bare parts.
4. **Quiet, then everything.** 0.3 s of dark stillness, one or two drawn impact frames (`s.ink_frame`), then light, shapes, rings, stone, shake on top of each other within 0.2 s, then 2 s in which the world keeps burning, falling and cooling.
5. **Big.** The main shape is 5 to 10 times a person and runs out of the picture. The caster stands small in a corner.
6. **The world answers.** Light falls on the ground and the people, the floor breaks, stones land late, the camera is thrown.

`flame make` prints a check of such parts, first of all which words of their sentence nothing in your scene answers, and says what to try for each missing one. It counts parts; whether it is beautiful, only your eyes decide.

## One short sentence is a full commission

- **Write down every thing they named** and treat each as a must. Before you hand over, point at the picture where each can be seen. A missed word is the first thing they notice.
- **Invent the rest yourself**, without asking: a place, a small moment before, a reason to be amazed, a biggest moment, something left behind. 7 to 12 seconds, more than one shot. At most two questions, and only if the answer changes the whole move.
- **Give the star the time.** What they asked for is on screen, large and clear, for most of the film. Splashes, smoke and light show how strong it is; nothing hides it for longer than 0.3 s.
- **A series they name is a way of drawing**, not a cast: take its craft (inked cuts, held poses, drawn impact frames), and invent your own people, marks and moves.
- A long, detailed prompt works the other way round: every wish, number and order into a checklist, each timed wish its own `s.mark`, build exactly that, and say what you could not do as written.

## When the person gives a note

Change only what the note is about, and show the same moments before and after.

| They say | Try |
|---|---|
| more juice, harder hit | longer quiet before, `ink_frame`, `power.finish`, more `shake` and `punch`, a second wave 0.4 s later |
| stiff, linear, robotic | more keys with overshoot, faster each time, a camera that moves with the action, bodies that follow through |
| bigger | double it, then bring the camera lower and closer |
| it does not fit my game | `flame game <their place>` or `flame game --style ...`, then `flame make` again; their colours, their people |
| like a sticker, like an image | give it a body: `dark_matter`, `void`, a sculpted beast, liquid |
| flat, plain, blocky, like a toy | something there does not move or has no picture: replace it by its element, a `film`, a stream, a sculpted model, or [paint art for it](references/painting.md) |
| all the same | another silhouette for each hit: a crescent, a burst, a pillar, a wall of crystals, a swarm, a tear in the sky |
| messy, can't see | fewer things at once, darker world, one bright shape, everything else 0.1 s later and dimmer |
| boring ending | crater, cracks, fog, embers, a last glint, the camera low behind the winner |

## Say what is true

- Pictures from `look`, `watch` and `render` come from an offline renderer, not from Roblox. Name films `_OFFLINE`. Only Studio captures are Roblox evidence.
- `needs_studio`, `needs_approval`, `unsupported` and `failed` are not success. Report them as they are.
- Ask before uploading anything, installing into a real game, publishing, or changing what the person locked. Never put an API key in a file, a command or the chat.
- Damage, hitboxes, cooldowns and character movement belong to the game. Never copy another game's or series' art.
