# The realistic side: guns, cars, fire, explosions, a robbery

For a game that looks like a film: GTA, police and robbers, war, racing, a city. Here the question is never "is it cool enough" alone, it is **"would a camera have seen this?"**. No ink frames, no stars, no rings of light, no colours of magic, no slow charge before the hit.

`flame make <id> --ask "their words"` writes a first scene for guns, bullet hits, a car that blows up, a vault door, a burnout, bombs and grenades, fire. It looks for their models in the project by name and takes stand-ins where there are none. Then change it.

## What there is

| They want | Call | What it does by itself |
|---|---|---|
| muzzle flash, gun smoke, shooting | `s.gunfire(at, gun, kind, shots, rate, target=, made=)` | another flash every shot, gone after two pictures, its light, sparks, smoke that is there at once as one torn cloud and is lit from inside by the next shot, a thread out of the barrel, the case, tracer, kick, a hole where it lands; a sniper also blows gas out of its sides and lifts dust off the road (`brake=`). `flash=`, `smoke=`, `light=` make each more or less. Gives back the moment of every shot |
| bullet hits, walls, glass | `s.bullet_hit(at, where, normal, made, size)` | concrete, brick, plaster, asphalt, metal, wood, glass, dirt, sand, water |
| a car blows up | `s.car_explodes(at, car, power, fuse=)` | **the car itself changes**: lifted, hood, doors and wheels fly and lie there, glass gone, charred, dented, burns on. Gives back `"up"` and `"down"` |
| vault, safe, gate blown open | `s.door_blown(at, door, leaf=, charge=)`, `s.lit_charge(at, seconds, end)` | the leaf breaks out, flies, slams flat, stays; the frame is scorched. Gives back `"down"` and `"lies"` |
| explosion | `s.real_explosion(at, where, size, "fuel" / "tnt" / "grenade")` | fuel is a simulated fire of 36 moments that tears, boils and turns into black smoke; tnt is a white flash and thrown grey dust; a grenade is small, sharp, mostly dust |
| fire | `s.burning(at, seconds, where, size)` | flames that never repeat side by side, black smoke in the wind, embers, light that flickers |
| burnout, drift | `s.burnout(at, seconds, car, size, lamps=)` | volumetric smoke that lights up in the lamps, rubber, black marks |
| anything else that breaks | `s.wreck(at, what, loose=[...])`, `s.gone(at, what)` | any model of theirs chars, dents and loses parts, or is used up |
| smoke, fog, light | `s.smoke`, `s.fog`, `s.headlights`, `s.light_beam`, `s.lamp` | volumetric, lit by every lamp you hand it |

`flame kit gunfire car_explodes ...` prints how each is called.

## Real models

The model makes half of the picture. Use theirs: Studio, right click, Export selection, gives a `.glb`. `flame model car.glb` says how large it is and what its parts are called.

- `s.gun("models/ak.glb", (0, 4.4, -10), 4.0)`: barrel toward -Z, laid level, muzzle found. A file that holds more than the gun: `only="M82"`.
- `s.car("models/sedan.glb", (0, 0, -24), rolls=, spins=, steers=)`: nose toward -Z, wheels turn when they are parts of their own.
- `s.model("models/vault.glb", where, height=13, pose=6.5)`: everything else. `pose` = a second of its own animation, so a door that is modelled open stands closed. `s.face(door, "handle")` = the front of a part, where a charge sticks.
- `flame look` once at the bare model before anything else. Backwards? `turn=(0, 180, 0)`. Lying down? `turn=(90, 0, 0)`.
- Nothing there: `s.stand_in_gun(kind)`, `s.stand_in_car()`, `s.stand_in_vault_door()`, `s.stand_in_dynamite()`. Only to judge the effect on; they do not ship, and neither does any model of theirs: the effect holds a named place, the game puts its own model in.
- Never fetch models from the internet without asking, and tell them whose a model is.

A place: `s.street("day" | "dusk" | "night")` and `s.vault()` for the film, `s.their_map()` when `flame game` knows their map. Low sun behind the smoke (`sun=(x, y, z)`) makes smoke look like smoke.

## What makes it look real

1. **Time.** A muzzle flash lasts two pictures, never longer. An explosion is white for one or two, orange for half a second, then smoke for many seconds. Slow fire looks like a toy.
2. **Order.** Flash, then light on everything near, then what flies, then dust along the ground, then smoke that climbs, then what is left. Not all at once and not one after the other in neat steps.
3. **Size by calibre.** A pistol flash is as long as the pistol, a rifle's a little longer than a forearm, a .50 lights the street. If light and heavy look alike the scene has failed.
4. **Something changed for good.** A hole, a burnt ring, a wreck, a door on the floor, cases on the asphalt, skid marks. The last shot shows it.
5. **Smoke has a colour from its light.** White at noon, orange against a low sun, dark when it is burning oil. Never pure white and never pure black.
6. **The light goes with the fire.** What stands near is bright for a moment, then falls dark with it. Lamps of the street and lit windows are weaker than any flash.
7. **The camera is a person or a crane, not a drone in a hurry.** Beside the gun at muzzle height; low by the wheel; far enough for the whole fireball. Cut to where it lands. Hold the last shot for two seconds. `s.handheld(0.35)` is a steady hand.
8. **Everything stands on the ground** and throws a shadow. Nothing hangs in the air, nothing sinks in.

## What critics find first

- A gun that floats is fine for a test of the effect; a car that floats is not.
- The flash is a ball at the muzzle instead of gas that leaves the barrel: look at the kind, and at the place of the muzzle.
- Smoke comes as separate cotton balls: more `count`, less `opacity`, or let it start earlier. Gun smoke is thin: one sees the street through it.
- An automatic gun runs like a clock. Do not shake the times of its shots.
- The wall where the shots land is in shade or out of the picture: put the sun on it, cut to it while the last shots land.
- The explosion hides the thing that explodes until the end: cut closer when the fire has climbed.

## Into the game

Everything here is made of the same layers as every other effect: `flame export` gives one module. Bind your own things to the named places (the gun's `Muzzle` attachment, the car model, the door). A wreck works on a **copy** of your model on each player's screen and hides the real one; damage, who gets hurt and removing the real car stay with your server. Guns fire often: export a single shot and play it once for every shot, and give `tracers=False` if the game draws its own.
