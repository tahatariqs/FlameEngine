# The exact words the blind testers got

Each block is the whole message a fresh agent received. `<game>` is the folder made by `scripts/blind_test.sh`, `<install>` the environment it made. What came back is in [audio-tests.md](../audio-tests.md) and [vfx-pass-3.md](../vfx-pass-3.md).

## All three modules

### A fight in one sentence

The owner's own words for a buyer who knows nothing. The agent was told where the game folder is, that Flame is installed there and that nobody will answer questions; not one word about how Flame works.

~~~text
hey use flaem to amek me a cool anime demon slayer style animaiton with guy with a fire sword fighting a blood web woman
~~~

## Flame FX

### Blind test: time-stop move

~~~text
You are a coding agent helping a solo Roblox developer. Work in the folder <game> (empty; it is their game folder). A command-line tool called `flame` (Flame Engine) is installed for making visual effects. You have never seen it before. `flame guide` explains how to work with it; follow that guide.

The developer's message, word for word:

"yo make me a time stop move for my anime game. like the caster snaps his fingers and a HUGE golden clock shows up behind him, the hands spin faster and faster and then everything FREEZES, all grey, the enemies stuck in the air mid fall. then the clock shatters and time comes back and everything hits them at once. make it crazy, super juicy, i want people to stop scrolling. dont ask me stuff im going to sleep, just make it as good as you can"

Rules for this environment:
- Only use the `flame` command, files the guide points you to, and files you create inside your folder. Do not edit anything under <repo>, do not run git, and do not stop processes you did not start: other work is running on this 4-core machine, so drawing is slower than usual.
- A single foreground shell command may be cut off after 2 minutes. Run `flame look`, `flame watch`, `flame critic` and `flame render` in the background with output to a log file, and wait for them with short sleep loops. `flame look` with a few times is the quick check; use `flame watch` when it matters.
- You really have to open the pictures with the Read tool and judge them like a demanding director. Do several rounds of improving.
- For the critic step: you cannot start other agents here. After you are happy, prepare one round with `flame critic <id>`, then stop there and leave the answer to someone else. Do not fill in the answer.
- Do not render the final full-size movie; the last `flame watch` draft is enough.
- Nothing may be uploaded or published.

When done, report back with:
1. The effect id and the path of the final strips and of the critic packet.
2. A short description of the move, beat by beat.
3. An honest list of every place where the tool or its guide got in your way: errors you hit (quote them), things you looked for and did not find, wrong or unclear documentation, blocks that looked bad or behaved unexpectedly, workarounds you had to write. Be specific, with block names and what you expected. This list is as valuable as the effect itself.
~~~

### Beginner prompt: 3-headed dragon

~~~text
I'm making a Roblox sea game. The project is in <game> (only work in that folder please, the rest of this computer isn't part of my game). Flame Engine is installed for the effects: the command is <install>/bin/flame, the effects go in the vfx folder, and its guide is vfx/.claude/skills/flame/SKILL.md.

make me a cool 3 headed water dragon and make him come out of the water so tall and the player looks up at him and like he does some cool roars all 3 heads do it. give me the mp4 when its done
~~~

### Beginner prompt round 2: dragon

~~~text
I'm making a Roblox sea game. The project is in <game> (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed for the effects: the command is <install>/bin/flame, the effects go in the vfx folder, and its guide is vfx/.claude/skills/flame/SKILL.md.

make me a cool 3 headed water dragon and make him come out of the water so tall and the player looks up at him and like he does some cool roars all 3 heads do it. give me the mp4 when its done
~~~

### Beginner prompt round 3: dragon

~~~text
I'm making a Roblox sea game. The project is in <game> (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed for the effects: the command is <install>/bin/flame, the effects go in the vfx folder, and its guide is vfx/.claude/skills/flame/SKILL.md.

make me a cool 3 headed water dragon and make him come out of the water so tall and the player looks up at him and like he does some cool roars all 3 heads do it. give me the mp4 when its done
~~~

### Beginner prompt: fire punch

~~~text
I'm making a Roblox anime fighting game. The project is in <game> (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed for the effects: the command is <install>/bin/flame, the effects go in the vfx folder, and its guide is vfx/.claude/skills/flame/SKILL.md.

i need a fire punch move. he like charges his fist with crazy fire then punches the ground and everything blows up. make it look sick. give me the mp4
~~~

### Advanced prompt: umbral shogun

~~~text
The project is in <game> (work only in that folder; other things on this computer aren't part of this game). Flame Engine is installed for the effects: the command is <install>/bin/flame, effects go in the vfx folder, and its guide is vfx/.claude/skills/flame/SKILL.md.

Build the ultimate for our "Umbral Shogun" class. Id: umbral-shogun. 9 seconds, 30 fps preview is fine, night arena, wet black stone floor.

Look: near-black violet (#14061F) and hot magenta (#FF2E88) for the sword, one contrasting pale gold (#FFE3A3) that is ONLY used for the final cut and what it leaves behind. No blue anywhere. Inked, high contrast, no realistic smoke.

Timing (hard requirements, seconds):
0.00-1.10 Shogun stands with his back to us, four enemies float 14 to 20 studs in front of him, slowly drifting. Low camera, 60 fov.
1.10 he grips the sheathed sword; a flat seal, 40 studs wide, snaps open under him and overshoots.
1.10-2.60 the light in the world drops by at least half. Motes get pulled into the hilt, each pull faster than the last (at least 4 pulses).
2.60-2.85 dead quiet. Nothing new appears, camera pushes in by about 15 percent.
2.85 first draw cut: a horizontal magenta crescent at least 70 studs long, 2 frames of black and white right on it.
3.20, 3.45, 3.62 three more cuts, each at a different angle, each closer to the last in time. Enemies are knocked a little by every cut.
4.10 time stops for 0.6 s: everything in the air hangs, world goes grey, only the Shogun moves (he sheathes the sword).
4.70 click: time resumes, one vertical pale gold cut from the sky splits the ground, 120 studs tall, enemies fly outward and up.
4.70-6.50 the ground breaks in layers along the cut (not a round crater, a long one), stones of all sizes, some past the lens.
6.50-9.00 aftermath: the gold line keeps burning in the ground and cools, embers rise, slow pull back and up so that we see how long the cut is.

Keep it readable on a phone. Budget: at most 260 layers. Tell me anything you had to do differently from this list. I need the mp4 and the audit result.
~~~

### Beginner prompt: ice queen

~~~text
I'm making a Roblox game. The project is in <game> (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed for the effects: the command is <install>/bin/flame, the effects go in the vfx folder, and its guide is vfx/.claude/skills/flame/SKILL.md.

can u make an ice queen ultimate for my game, she freezes everyone around her and then all the ice breaks. gimme the mp4 when done
~~~

### A water attack in one sentence (Sonnet, 27 December)

It was told only: the folder of the game, that a tool called Flame is installed and with which command, that it has never seen it and has no websites, that nobody answers, that nothing may be uploaded, and to say at the end what got in its way. Then, word for word:

~~~text
yo use flame to make me a crazy water attack for my game like he throws a giant water ball and it explodes on the guy
~~~

### A shadow attack in one sentence (Opus, 27 December)

The request as the script of the film carries it; the words round it (where the project is, how to report) were those of the water attack above.

~~~text
yo use flame to make me a crazy shadow attack for my anime game, like he summons some dark stuff and it totally destroys the enemy. im out for like 2 hours, just make it as good as u can
~~~

## Flame Audio

### Sounds for sword clip

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project. My clip is clips/sword.mp4

make some cool sounds for it

When you're done give me the video with the sound in it and tell me shortly what you made.
~~~

### Sounds for dragon clip

~~~text
I'm making a Roblox sea game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project. My clip is clips/dragon.mp4

add sound to my clip. the water should sound mystical like crystals and the person should say woahhhh and then the dragon sound should be a crazy roar similar to the minecraft ender dragon

When you're done give me the video with the sound in it and tell me shortly what you made.
~~~

### Sounds for punch clip

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project. My clip is clips/punch.mp4

make some cool sounds for it

When you're done give me the video with the sound in it and tell me shortly what you made. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Sounds for racing game

~~~text
I'm making a Roblox racing game. The game is in <game> and the sounds should be made in its audio folder (only work inside <game> please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in audio/.claude/skills/flame-audio/SKILL.md

i need car sounds for my racing game, engine and drifting and nitro and crashing and stuff. make it sound sick

When you're done tell me shortly what you made and what I have to do to hear it in my game, and give me one sound file where I can hear a little race with everything. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Menu sounds for simulator

~~~text
I'm making a Roblox pet simulator. The game is in <game> and the sounds should be made in its audio folder (only work inside <game> please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in audio/.claude/skills/flame-audio/SKILL.md

make ui sounds for my simulator. clicking stuff, coins, buying eggs, opening a egg and getting a common / rare / LEGENDARY pet, leveling up

When you're done tell me shortly what you made and what I have to do to hear it in my game, and give me one sound file where I can hear all of them one after another. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind sword clip sounds, round 2

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/sword.mp4. It has no sound. make some cool sounds for it

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind dragon clip sounds, round 2

~~~text
I'm making a Roblox sea game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/dragon.mp4. It has no sound. the water should sound mistycal like crystals and the people should say woahhhh and then the dragon sound should be a crazy roar similar to the minecraft ender dragon

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind Ice Queen clip sounds

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/icequeen.mp4. It has no sound. make some cool sounds for it

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind Shogun clip, detailed prompt

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/shogun.mp4, its the ultimate of my boss. It has no sound. I want it dark and heavy, the sword coming out should give goosebumps, every slash has to sound different and sharper then the last one, when it goes black and white everything stops and you only hear one tiny thing, then the big golden slash is the loudest thing ever and the ground rips open and stones fall for a while. at the end it should feel lonely. no music pls and not muddy

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind horror game sound pack

~~~text
I'm making a Roblox horror game, you walk around in an abandoned hospital at night and something is in there with you. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

make the sounds for my game, it should be really scary. I need them so I can put them in the game.

When you're done tell me shortly what you made, where the files are and how I put them in. Also make one demo file of about 40 seconds I can listen to that shows how it sounds when you play. Also tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind black hole clip sounds

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/blackhole.mp4. It has no sound. make some cool sounds for it

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also rate your own sound honestly out of 100 and say why, and tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind Ice Queen again, same words

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/icequeen.mp4. It has no sound. make some cool sounds for it

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also rate your own sound honestly out of 100 and say why, and tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind fishing dragon game sounds

~~~text
I'm making a Roblox fishing game where you can catch dragons. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

i need the sounds for catching one. you throw the rod, the bobber plops, you wait, something bites, you reel like crazy, then the water starts glowing and a huge crystal dragon jumps out and roars and everyone on the dock freaks out and then you got it, legendary catch!! make it epic. also small stuff like normal fish and rare fish catch

When you're done tell me shortly what you made, where the files are and how I put them in. Also make one demo file of about 30 seconds I can listen to that shows the whole catch from throwing the rod to the legendary. Also rate your own sound honestly out of 100 and say why, and tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind Red Moon clip sounds

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/redmoon.mp4. It has no sound. make some cool sounds for it

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also rate your own sound honestly out of 100 and say why, and tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind three-headed dragon sounds

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

My clip is clips/dragon.mp4. It has no sound. make the audio for it. the water should sound mystical like crystals and the person should say woahhhh and then the dragon sound should be a crazy roar similar to the minecraft ender dragon. make it epic

When you're done give me the video with the sound in it (tell me the path) and tell me shortly what you made. Also rate your own sound honestly out of 100 and say why, and tell me what in Flame got in your way, most annoying first, so I can tell the makers.
~~~

### Blind fight sounds (five times with Flame Audio, once without Flame)

~~~text
I'm making a Roblox game. The project is in <game>/vfx (only work in that folder please, other stuff on this computer isn't part of my game). Flame Engine is installed with its audio module, the command is <install>/bin/flame and the guide is in .claude/skills/flame-audio/SKILL.md in the project.

make me some cool fight sounds. like a heavy punch, a sword swing, a big explosion, a rock wall breaking and a energy blast. make them hit HARD i want ppl to go omg. one sound each
~~~

The one without Flame got the same request; only the sentence about the tools said ordinary Python audio libraries instead. The fourth and fifth were also told where to put the five finished files and to say what got in their way, most annoying first.

### Blind dragon egg (Flame FX, a voxel place file in the project)

~~~text
yo im making a steal an egg type game can u use flame to make me a crazy effect for when some guy tries to steal the dragon egg and the dragon wakes up and destroys him. im out for like 2 hours just make it as good as u can
~~~

### Blind coin kill (Flame FX, the same voxel place file in the project)

~~~text
yo can u use flame to make me a crazy kill effect for my game, like u kill someone with ur sword and they get turned into coins and it looks insane, ppl will buy it with robux. im out for like 2 hours just make it as good as u can
~~~

### Blind guns (Flame FX, three gun models in the project)

~~~text
yo im making a gta 6 inspired roblox game, hyper realistic. can u use flame to make me the gun fx, like muzzle flash and smoke for a light, a medium and a heavy gun. make it look crazy real. im out for like 30 min just make it as good as u can
~~~

### Blind car explosion (Flame FX, one car model in the project)

~~~text
yo im making a gta 6 inspired roblox game, hyper realistic. can u use flame to make me a car explosion, and the car itself has to change too not just fire on top. make it look crazy real. im out for like 30 min just make it as good as u can
~~~
