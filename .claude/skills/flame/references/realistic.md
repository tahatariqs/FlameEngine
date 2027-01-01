# The realistic side: guns, cars, fire, explosions, a robbery

For a game that looks like a film: GTA, police and robbers, war, racing, a city. Here the question is never "is it cool enough" alone, it is **"would a camera have seen this?"**. No ink frames, no stars, no rings of light, no colours of magic, no slow charge before the hit.

`flame make <id> --ask "their words"` writes a first scene for guns, bullet hits, a car that blows up, a car crash, a vault door, a safe that is cut open, a smashed window, a gas station, a cash machine, a burnout, nitro and backfire, police lights, scraping sparks, a broken hydrant, a helicopter, rockets, bombs and grenades, fire. It looks for their models in the project by name and takes stand-ins where there are none. Then change it.

## What there is

| They want | Call | What it does by itself |
|---|---|---|
| muzzle flash, gun smoke, shooting | `s.gunfire(at, gun, kind, shots, rate, target=, made=)` | another flash every shot, gone after two pictures, its light, sparks, smoke that is there at once as one torn cloud, behind the gun and never over it, also seen from over the shoulder, and is lit from inside by the next shot, a thread out of the barrel, the case, tracer, kick, a hole where it lands; a sniper also blows gas out of its sides and lifts dust off the road (`brake=`). **Somebody holds the gun** and takes the kick by himself (`s.shooter(gun, kind, shirt=, pants=, gloves=)` before it for another look, `held=False` for the gun alone; in the game it is the player). On one of their models the hole sits on its sheet metal by itself, goes along with it, and is gone when it is wrecked. `hits=False` = this shot leaves no mark, because a later one is filmed where it lands. `flash=`, `smoke=`, `light=` make each more or less, `lasts=2` lets the smoke hang twice as long; `flash_art=False` leaves the picture of the flash out for one of your own. Gives back the moment of every shot |
| bullet hits, walls, glass | `s.bullet_hit(at, where, normal, made, size)` | concrete, brick, plaster, asphalt, metal, wood, glass, dirt, sand, water. `color=` of their wall gives dust that fits it, `dust=` more or less |
| a car blows up | `s.car_explodes(at, car, power, fuse=)` | **the car itself changes**: lifted, hood, doors and wheels fly and lie there, glass gone, charred, dented, burns on; it must stay the same car, so `dent=` is gentle by itself. It comes down tail first, the nose slams, it jumps once and slides on: leave the camera on it for 0.6 s after `down`. A second `s.real_explosion` near the wreck throws it up again by itself. In `s.street` the dust of the road jumps and the palms whip. Another `seed=` throws the parts another way. Cars that stand near rock, lose their glass and are singed without a word (`near=False` for not). Gives back `"up"` and `"down"` |
| vault, safe, gate blown open | `s.door_blown(at, door, leaf=, charge=)`, `s.lit_charge(at, seconds, end)` | the leaf breaks out, flies, slams flat, stays; the frame is scorched. Gives back `"down"` and `"lies"` |
| explosion | `s.real_explosion(at, where, size, "fuel" / "tnt" / "grenade")` | fuel is a real simulation of burning petrol: it spreads over the ground, rolls up, cools from its skin inward to soot, and hands over to a black cloud with a body; near the ground it lights the road and leaves a black fan of soot, so leave the camera on it for two seconds; tnt is a white flash and thrown grey dust; a grenade is small, sharp, mostly dust |
| fire | `s.burning(at, seconds, where, size)` | flames that never repeat side by side, black smoke in the wind, embers, light that flickers |
| RPG, rocket, missile | `s.rocket(at, frm, to, size, speed=130, kind=)` | the flash and cloud out of the back of the tube, the motor, a line of smoke that hangs in the street, the explosion where it lands. A car is hit: `r = s.rocket(..., kind=None)`, then `s.car_explodes(r["hit"], car)`. `thing=` their own rocket model: `flame make` splits it from the launcher when it is a part of its own |
| hand grenade, molotov, smoke grenade, flashbang | `s.grenade(at, frm, to, "frag" / "molotov" / "smoke" / "flash")` | the throw is in it: arc, jumps, roll, rest. Then dirt and dust; a carpet of burning petrol that dies from the edge; a cloud that hides people (`color=` for a signal, `seconds=`); the white picture that comes back slowly (`blind=0` for whoever looks on). Gives back `"goes"` and `"at"` for the camera |
| sparks | `s.hot_sparks(at, where, count, speed, direction=)`, `s.scrape(at, seconds, where, way)` | hairs of light as a lens sees them, not chips; a rim or a wreck that grinds over asphalt |
| nitro, backfire | `s.nitro(at, seconds, car, color=)`, `s.backfire(at, car, shots)` | blue-white flames with bright knots out of the exhausts; bangs that differ every time. Best at `s.street("night")` |
| police lights | `lights = s.police_lights(at, seconds, car)` | red and blue take turns, sweep over road and houses; give them to `s.fog(lamps=lights)`. `bar=False` when the model has a light bar |
| broken hydrant, burst pipe | `s.hydrant(at, seconds, where, high=17)` | a column of water that tears into drops, mist, splashes, a wet place that grows |
| helicopter, landing jet | `s.rotor_wash(at, seconds, where, size)`, `s.helicopter(file, where, length)`, `s.rotor(where, size)` | the model with blades that turn too fast to see (`s.rotor` also for a propeller, a drone, a fan); dust thrown out on all sides, grit, paper, leaves; twice, weaker while it is still high |
| cash machine, till, money bag | `s.money(at, where, count)` | notes that shoot up, brake and sail down; with `s.real_explosion(..., "grenade", dust=0.5)` and `s.wreck(at, box, heat=0)` |
| burnout, drift | `s.burnout(at, seconds, car, size, lamps=)` | volumetric smoke that lights up in the lamps, rubber, black marks |
| a car crashes | `s.car_crash(at, car, speed, deep=, skew=, into=, fire=)` | **the nose itself folds in**, the tail is thrown up and drops, the bonnet springs open, the bumper falls off, glass, sparks, steam out of the radiator, then an engine fire with `fire=True`. Put the car where its nose touches the wall; it drives there by itself. Two cars: call it for both, `into="car"`, `drives=False` for the one that stands |
| a safe or a door is cut open | `s.cut_open(at, seconds, where, normal, size, way="thermite" \| "torch" \| "laser")` | a white-hot point runs along the line, sparks bounce on the floor, the seam glows yellow, orange, red and goes dark, the piece falls out and lies there. `s.face(model)` gives the place. `path=[(right, up), ...]` cuts another line, `beam=` shows the laser. `s.beam_line(at, seconds, frm, to)` alone is an alarm beam or a laser sight |
| a window is smashed | `s.window_breaks(at, where, size, normal, hit=)` | a clear pane, cracks for a blink, then real see-through splinters fall and small bits glitter on the ground. Glass one sees through is `material="ClearGlass"`; `"Glass"` is the painted stone of the drawn side |
| a gas station goes up | `s.station_explodes(at, station, every=, power=)` | pump after pump, burning petrol runs over the ground to the next, flames stand out of the torn pipes, then the tank under it: a ball as wide as the roof, the roof is thrown up and comes down on its edge, the shop windows burst. `station` = the places of their own pumps, roof and pillars, or `s.stand_in_station()`. Gives back `"tank"` and `"down"` |
| a trail of petrol, a broken gas pipe | `s.fire_run(at, path, seconds)`, `s.fire_jet(at, seconds, where, high)` | one low sheet of flames runs along the ground to whatever is about to blow up (it gives back when they arrive); `wide=` how broad, the path may bend; fire that stands roaring out of a pipe |
| anything else that breaks | `s.wreck(at, what, loose=[...])`, `s.gone(at, what)` | any model of theirs chars, dents and loses parts, or is used up |
| a car at night | `s.headlights(at, seconds, car)`, `s.taillights(at, seconds, car, brake=(1.2,))` | lamps that sit on its metal and light the road and the fog; end them when it is hit |
| anything that must sit ON a model | `s.surface(car, start, end)` | where a line meets its skin: (place, normal) for `bullet_hit`, `glow`, `hot_sparks`; the place goes along when the model moves |
| smoke, fog, light | `s.smoke`, `s.fog`, `s.headlights`, `s.light_beam`, `s.lamp` | volumetric, lit by every lamp you hand it. For their whole game instead of one effect: `flame air` |

`flame kit gunfire car_explodes ...` prints how each is called. Something a block made is not right and it has no word for it? `s.change("smoke-column", glow=0.4)` after the block changes the layer itself; `s.change("smoke-column")` without a value prints what stands there now, so look first (a thin smoke has an opacity of 0.02); `flame set` does too, but the next `flame make` forgets that.

## Real models

The model makes half of the picture. Use theirs: Studio, right click, Export selection, gives a `.glb`. `flame model car.glb` says how large it is and what its parts are called.

- `s.gun("models/ak.glb", (0, 3.95, -10), 4.0)`: 3.95 above the ground is the shoulder of whoever holds it, higher and his arms hide his face; barrel toward -Z, laid level, muzzle found. A file that holds more than the gun: `only="M82"`. `slide="words"` = the parts that fly back at every shot (parts called slide or bolt are found; `flame model` lists the names).
- `s.car("models/sedan.glb", (0, 0, -24), rolls=, spins=, steers=)`: its nose is found and points to -Z, `turn=(0, 90, 0)` counts from there; wheels turn when they are parts of their own.
- `s.model("models/vault.glb", where, height=13, pose=6.5)`: everything else. `pose` = a second of its own animation; `pose="closed"` finds the one at which a door that is modelled open is shut. `s.face(door, "handle")` = the front of a part, where a charge sticks.
- `flame look` once at the bare model before anything else. Backwards? `turn=(0, 180, 0)`. Lying down? `turn=(90, 0, 0)`.
- Nothing there: `s.stand_in_gun(kind)`, `s.stand_in_car()`, `s.stand_in_vault_door()`, `s.stand_in_dynamite()`. Only to judge the effect on; they do not ship, and neither does any model of theirs: the effect holds a named place, the game puts its own model in.
- Never fetch models from the internet without asking, and tell them whose a model is.

Walls to shoot at: `s.prop(at=, scale=, material="Brick" | "Concrete" | "CorrodedMetal" (a container) | "Wood")` has joints, panels, ribs, rust and grain by itself; `color` is its colour.

**Their city as one file**: `s.town("models/city.glb", 520, "golden", at=(0, 0), turn=0, lamps=[(x, y, z)], without=["Coke"])` instead of `s.street(...)`. In blind tests the street that Flame builds was the weakest thing in the picture, so when a city, a block or a crossing lies in the project, use it. A lane is about 12 studs wide, a door 7.5 high: `flame look` once at it bare from five or six cameras, correct the length, find the middle of a road and give it as `at`. Leave out what carries a real brand.

**Guns modelled with arms and gloves** (first person, "fps") go into `s.gun` like any other: length and muzzle are taken from the gun alone, the hands stay on it and nobody else is put behind it. Camera of a player: a little above and left of the gun, 1.5 to 2 studs behind it, looking along the barrel, `fov` 55 to 60. The same from the side for the flash, close, so that no cut sleeve is in the picture. Several guns in one film: `shown=(0, 3.4)` for each, or the first one hangs in the street behind the second.

A place without a file: `s.street("day" | "golden" | "dusk" | "night", colors=)` and `s.vault()` for the film, `s.their_map()` when `flame game` knows their map. The street has shops, signs and palms (`palms=False` for a cold town). Low sun behind the smoke (`sun=(x, y, z)`) makes smoke look like smoke.

## What makes it look real

1. **Time.** A muzzle flash lasts two pictures, never longer. An explosion is white for one or two, orange for half a second, then smoke for many seconds. Slow fire looks like a toy.
2. **Order.** Flash, then light on everything near, then what flies, then dust along the ground, then smoke that climbs, then what is left. Not all at once and not one after the other in neat steps.
3. **Size by calibre.** A pistol flash is as long as the pistol, a rifle's a little longer than a forearm, a .50 lights the street. If light and heavy look alike the scene has failed.
4. **Something changed for good.** A hole, a burnt ring, a wreck, a door on the floor, cases on the asphalt, skid marks. The last shot shows it.
5. **Smoke has a colour from its light.** White at noon, orange against a low sun, dark when it is burning oil. Never pure white and never pure black.
6. **The light goes with the fire, and it throws shadows.** Flash, blast and fire do by themselves; for a light of your own `s.light(..., shadows=True)`. The film shows the shadows of the strongest one at a time. What stands near is bright for a moment, then falls dark with it. Lamps of the street and lit windows are weaker than any flash.
7. **The camera is a person or a crane, not a drone in a hurry.** Beside the gun at muzzle height; low by the wheel; far enough for the whole fireball. Cut to where it lands. Hold the last shot for two seconds. `s.handheld(0.35)` is a steady hand. **A close shot has a soft background**: `s.focus(at, what)` right after every `s.cut`; `what` = the gun, the hand, the car. A sharp street behind a gun is what makes it look like a cheap game.
8. **Everything stands on the ground** and throws a shadow. Nothing hangs in the air, nothing sinks in.

## Find the camera cheaply

Which camera is best is seen, not guessed. In a copy of the scene put eight `s.cut` 0.3 s apart over the same moment's aftermath (a gun held still, the wreck), `flame look` with the times between them, and take the best two or three. It costs one picture instead of eight.

A copy has other numbers: colours of the street and shapes of the flames come from the name of the scene. `Scene(..., seed=7)` in both keeps them the same.

The film cannot be longer than the scene: afterwards the effect is over and the car is whole again. Want a longer look at the wreck? `Scene(..., seconds=12)`.

## What critics find first

- The surroundings take more points than the effect: their own map (`flame game`) comes before any street of Flame's.
- A blast that does not light the street, or whose fire is one bright patch: cut so that a wall, a road and a car stand near it.
- At 30 pictures a second a flash is in one picture or two: put shots on whole pictures (0.40, 0.4333, ...) and every one is caught.
- A line of fire on the road (`s.fire_run`) between the camera and the car hides everything behind it: let it come from the side or from behind.
- A shot over the shoulder shows the flash small and behind a head. From the side, at the height of the muzzle, one sees all of it.

- A gun that floats is fine for a test of the effect; a car that floats is not.
- The flash is a ball at the muzzle instead of gas that leaves the barrel: look at the kind, and at the place of the muzzle.
- Smoke comes as separate cotton balls: more `count`, less `opacity`, or let it start earlier. Gun smoke is thin: one sees the street through it. What a gun and a hit in a wall throw out (layers `gas`) is a filmed cloud that rolls over and tears open by itself: do not add `s.smoke` on top of it. Too much or too little? `smoke=` of the gun, `dust=` of the hit.
- Gun smoke cannot be seen, or looks flat and grey: it needs something dark behind it and light from the side or from behind. For a film about guns: `s.street("night", lamps=False)` or a dark wall, the gun large in the picture, and one cold `s.lamp` behind the smoke.
- The barrel smokes like a chimney. After the last shot there is one thin thread, gone after a second or two.
- What flies off a car looks like boulders: `s.debris(..., kind="scrap", gravity=105)` is torn sheet metal; `kind="plate", material="Glass"` is window glass. Nothing small is still in the air after a second and a half.
- An automatic gun runs like a clock. Do not shake the times of its shots.
- The wall where the shots land is in shade or out of the picture: put the sun on it, cut to it while the last shots land.
- The explosion hides the thing that explodes until the end: cut closer when the fire has climbed.

## Into the game

Everything here is made of the same layers as every other effect: `flame export` gives one module. Bind your own things to the named places: the scene calls them in small letters (`muzzle`), in the game each holds whatever you hand it (the gun's `Muzzle` attachment, the car model, the door). A wreck works on a **copy** of your model on each player's screen and hides the real one; damage, who gets hurt and removing the real car stay with your server. Guns fire often: export a single shot and play it once for every shot, and give `tracers=False` if the game draws its own.
