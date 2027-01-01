# What good VFX is

Read this once before your first scene. It is what separates a clip people send to their friends from "a particle effect".

## What the eye checks in the first second

1. **One clear shape.** Squint: what is left? A crescent, an eye, a pillar, a dragon's head, a black hole. If the answer is "some glow", there is no idea yet. Name the shape before you choose blocks.
2. **Three tones, hard edges.** White-hot heart (5 to 10 % of the picture), one strong colour, near-black. Smooth, even glow looks cheap; a hard bright core with a torn coloured rim looks drawn. That is why the elements and paintings here work in flat steps.
3. **Depth.** Something very close and blurred or dark (a stone past the lens, a shoulder), the action, something far and huge behind it (a moon, a rift, mist). Flat pictures have only the middle one.
4. **One colour owns the picture, and the world is its opposite.** Red blood and orange fire in a cold, deep blue night, ice on near-black. A bright, warm sky (`dusk-arena`) washes fire out: its white heart has nothing to stand against. A red effect in a red world with red light is mud: nobody can find the person in it. Put a pale cold or warm light on the people that is *not* the colour of the effect.
5. **Contrast in size.** A person 1, the effect 8, the sky 30. Shards from grit to boulders. Equal sizes look like wallpaper.

## What it checks over time

1. **Shape changes, not only place.** Real fire, blood and ink tear, curl, thin out and break into pieces while they fade. They do not get transparent as a whole. Anything on screen longer than 0.15 s needs a picture that changes: a simulated flipbook, a stream whose art is eaten away, a swarm.
2. **Fast in, slow out.** An effect is at 90 % of its size after two or three frames, creeps to 100 %, and dies slowly from behind. A thing that grows evenly has no force.
3. **Contrast in time.** Long, long, quiet, BANG BANG, long. Cuts of a storm come after 0.35, 0.25, 0.17, 0.11 s. The breath before the hit is as important as the hit.
4. **Overlap.** Ten things that start within 0.2 s but end one after another, over 2 s: light first, then the shape, then sparks, stones, smoke, and embers last.
5. **Secondary action.** The hit moves everything near it: dust along the floor, cloth, the people's bodies, the light, the camera.

## The parts of one hit, in order

| When | What | Block |
|---|---|---|
| −0.35 to 0 s | dark, still, one star, everything pulled in | `s.dim`, `s.star`, `s.pull` |
| 0 | 2 to 5 frames of ink: black and white, bodies as cut-outs | `s.ink_frame` |
| +0.05 | the contact shape: a cut through the picture, crossed cuts | `power.cut`, `s.screen_cut`, `s.slash_storm` |
| +0.1 | the great shape, one of its own for each element | `power.finish` puts all of these together |
| +0.1 | the lens is hit: shake, punch, a colour flash | `s.shake`, `s.punch`, `s.flash` |
| +0.15 | the ground: crater, ring, plates, cracks that glow | `s.crater_pit`, `s.ring`, `s.upheaval`, `s.veins` |
| +0.15 to 2 s | what was thrown: huge slow rocks, middle ones, grit, sparks | `s.debris_storm`, `s.sparks` |
| +0.4 | a second, smaller wave | another `power.hit`, `s.explosion` |
| +0.5 to 3 s | it burns, drips, crackles, blooms, cools | `s.fire`, `s.ink_cloud`, `s.bolts`, `s.scar`, `s.embers`, `s.mist` |

## The mistakes beginners' agents make

- **Many small glows instead of one big shape.** More layers is not better. Remove what the eye does not find.
- **Stickers.** A dragon, a hand or a curse painted on one flat picture that lies on the floor or stands in the air. From the side it is paper. `dark_matter`, `void`, a sculpted beast, liquid.
- **A guest from another game.** Realistic scales among studs, cubes in a realistic city. `flame game` first.
- **Bare parts as effects.** Red cylinders for blood, blue bars for lightning. See the six things in the first page.
- **The same burst for everything**, only recoloured.
- **Everything at once and equally bright**, so nothing leads. Or everything at eye level in the middle of the picture.
- **The camera stands and watches.** It should duck, race along, get knocked back, and cut to a lower, wider place at the hit.
- **No aftermath.** The film ends when the light goes out. The best picture often comes one second after the hit. Give it a view of its own: `s.last_look(hit + 1.5, where)` cuts to a high place and looks down into the crater, with the caster small at its edge; or the camera sinks low behind them, with a beast, a tower of ice or a torn sky still standing.
- **The victim is black on black.** Give whoever is hit a light of their own from the moment they are seen to the moment they are gone: `s.portrait(at, seconds, "target", "#FFE2D0", 1.8)`, a neutral or warm colour, not the effect's. And bring them close: 18 to 22 studs from the camera, not 40.
- **White over everything.** Two or three bursts, a flash and a star on the same frame give a pale grey picture, not a bright one. One of them leads; halve the others. `s.flash(..., veil=0.2)` leaves the black black.
- **The end drags, or goes out like a lamp.** 2 to 3 s after the hit are enough. Stop the film while the picture is still at its best (`s.end_film(t)`, and `s.start_film(0.3)` when lamps, fog or fire must already be there in the first picture; `last_look` does it by itself).
- **Whoever lies in the crater drowns in its light.** `power.finish(..., body=True)` keeps the hole dark enough to see them, and the burst behind them (`power.smash` does it by itself). Then one shot straight down into it, and one low of the winner with the moon or the smoke behind them.
- **The star is hidden by their own effect.** Water, fire or threads that circle somebody run high behind them and low in front of them.
- **The person is a doll.** Wind up, follow through, brace against the wind of it. The other one too: `s.react("target", [(t, "run"), (t2, "hung", "back-out"), (t3, "crushed", "expo-in")])`. Cuts and hits near a victim jerk them by themselves; `s.flinch` does it for everything else.
- **The one who is hit is a speck.** They stand 30 studs away, a flash covers them, and then they are gone. `s.hit_shot(hit, "target")` first, the wide burst after it, and `s.left_behind` so that everybody knows what became of them. If the blow throws them: `power.send_flying` and `s.flying_shot`, one shot from the contact to the landing.
- **The verb is missing.** "Catches", "crushes", "cuts in two", "freezes": the thing they asked for must be *seen happening* (`power.sever`, `s.wrap`, `s.encase`, `s.giant_hand`, `s.drag_under`), in its own shot, close, for half a second or more. An explosion that replaces it is not it.
- **Stopping at the first version that runs.** Look at every strip, find the weakest half second, fix that one, look again.
- **Judging from the code.** Only the pictures count. Open them, large.
