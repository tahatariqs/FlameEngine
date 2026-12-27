# The toolbox: what there is, and when to take which

`flame kit` lists every block in groups, `flame kit <name> ...` shows how to call it. This page helps you choose.

## Ways to make something look alive

| Tool | What it is | Take it for |
|---|---|---|
| `s.element(name)` | a whole power in one word: `.cut .hit .charge .throw .ball .trail .jets .bits .finish` | anything that is fire, water, blood, lightning, ice, shadow, wind, light, poison, petals |
| `s.fluid(kind)` | **a real fluid simulation**, drawn in flat anime tones, as a moving picture. Kinds: `burst`, `flame`, `smoke`, `ink`, `swirl`, `jet` | explosions, fire, blood or ink that blooms, portals, blasts. Play it with `s.film(at, seconds, where, art, size)`, or use the ready ones: `s.fire`, `s.ink_cloud`, `s.whirlpool`, `s.breath` |
| `s.liquid(at, where, kind)`, `power.pour(...)` | **real 3D liquid**, simulated by Flame, no Blender: it bursts, tears into threads, falls, runs out. Kinds: `burst`, `orb` (holds together, bursts at `until=`), `jet` (`toward=`, `who=` it splashes against), `pour`, `pillar`, `crown`, `whirl` (round somebody), `wave`, `slash` | water, blood, lava, slime, poison, milk: every sentence with something wet in it. `s.fluid` is a flat picture, this has a body and stays wet on the floor |
| `power.ball(at, hold, to, hit, size)` | **a big ball of an element that is thrown**: it streams together at `hold`, trembles, flies in an arc and bursts on `to` exactly at `hit`. Water, blood and poison are one body of real 3D liquid; fire, light, ice, shadow a boiling ball. Gives back the moment of the throw. `s.ball` = the liquid alone, in any palette (lava, slime) | water balls, fireballs, energy balls, a ball in one hand (`size=3`) or as big as a house (`size=20`). With `power.finish(hit, to)` as the last blow, give the ball `bursts=False` |
| `d = s.dragon("dragon", nest, face)` | **a dragon on four legs** out of joints, blocks with studs in a voxel game, scales in the others. Each deed is one line and gives back when it is over: `d.asleep(0, 2)`, `d.wake(t)` (an eye, then it rises), `d.roar(t)`, `d.walk(t, "thief")` (until it stands before them), `d.fire(hit, "thief")` (breathes in, the throat lights up, the flame reaches them at `hit`), `d.sniff(t, place)`, `d.carry(egg, a, b)`, `d.lie_down(t)`, `d.pose(t, "proud")`. `d.at("head", off, t)` and `d.mouth(t)` tell where it is, `d.eye_shot(a, b)` films its eye. `height=` 34 studs by default, `color=`, `belly=`, `wings=` | dragons, bosses, pets, whatever guards an egg or a treasure. A serpent is `s.creature`, heads out of the ground `s.hydra` |
| `s.dark_matter(at, seconds, where, shape)` | **living black matter with a body**: stars deep inside, burning edges, drips. `"dragon"`, `"hydra"`, `"snake"`, `"hand"`, `"man"`, `"spikes"`, `"pool"`, or your own `"strokes"`. `come=(place, seconds)` lets it race over the floor as a low shadow before it rears up | shadows, curses, demons, summons, dark magic. Never paint a shadow beast on the floor |
| `s.void(at, seconds, where, size)` | **a hole one can look down into**: ledges, mist and stars at real depths, a torn burning rim. Things fall in or climb out. Film it from above | portals, graves, domains, black magic, "the ground opens" |
| `s.smoke(at, seconds, where, kind, size)` | **volumetric smoke**: thick, shades itself, takes the colour of the lights near it (`lamps=[...]`). Simulated whole: `burst` (explosion cloud), `column`, `ring` (dust of a landing), `gust`, `vortex`. Made live behind whatever moves: `plume`, `tire`, `exhaust`, `dust`, `rocket`, `fire`, `magic` | explosions, landings, cars, rockets, burning things, teleports, charges |
| `s.fog`, `s.light_beam`, `s.god_rays`, `s.headlights`, `s.lamp` | **volumetric light and fog**. Every light gives back a lamp: hand it to `fog(lamps=[...])` and `smoke(lamps=[...])`, and they light up inside the beam | horror, forests, temples, stages, searchlights, cars at night, any place that should feel like it has air |
| `s.burnout(at, seconds, car)` | tyres that spin: a wall of smoke, rubber, black marks. `car = s.stand_in_car()` is a car for the preview (the game puts its own in its place) and tells `burnout` and `headlights` where its wheels and lamps are | burnouts, drifts, chases |
| a stream (`power.trail`, `s.fire_river`) | a body of fire, water, blood or light that runs along a path and is eaten away from behind | blades, fists, dashes, dragons' breath, anything that moves fast |
| `s.swarm` | thousands of flecks that **are** things and turn into other things: `"dragon"`, `"sword"`, `"eye"`, `"wings"`, `"galaxy"`, `"words:GO"`, `"body:target"`, your own model | summoning, souls, transformation, teleport, a word in the sky |
| `s.dissolve`, `s.assemble` | a person comes apart into light, or forms out of it | deaths, teleports, entrances |
| `power.unmake(who, at)` | a person comes apart into the element itself: petals, water, fire, ash, blood | "she turns into petals", teleports, deaths with a colour. It eats them behind a glowing edge, from the head down; `up=True` = from the feet, their face last. Show it close for 0.7 s |
| `power.sever(who, at, open=0.6)` | the cut that is only felt later: a thin line through somebody, a pause, then two halves slide apart with light inside (no gore) and the element pours out. `eye=` your camera's place, so that the line faces it. `s.cut_body` is the same without an element | every sword sentence. Show it close, for a second |
| `s.encase(who, at, until)`, `s.shatter_body` | ice shoots up round them, holds them, and they break into pieces of themselves | freezing, statues, glass |
| `s.spider_web`, `s.wrap`, `s.web`, `s.cord` | living threads: wet, sagging, plucked, cut. `spider_web` spins a whole web behind somebody, `close=(moment, 0.4)` shuts it like a fist, `wrap` winds threads round them up to the neck, closes over them at `crush` and presses them flat at `squash` (0.3 s before the big blow, close shot), `cord` runs from a hand to a wrist | blood webs, strings, chains of light, vines |
| `s.sun` | a boiling sun that grows with every blow and can be cut in two (`split=hit`; then leave 0.5 s in which the halves slide apart before anything explodes) | fire gods, spirit bombs, moons and dead stars in other palettes |
| `s.light_ribbons`, `s.veil` | silk of light, sheets of magical cloth | charging, blessings, ghosts, puppeteers |
| `s.great_wave(at, seconds, a, b)` | a wall of water that swells, rears up, curls over with claws of foam and breaks on `b`; in other palettes lava, blood, sand, shadow | tsunamis, a sea that strikes. Film it from the side, or let it come at the camera |
| `s.giant_hand(who, at, seconds, size, down=True)` | a huge clawed hand breaks out of the ground behind somebody, stands open over them, shuts round them, trembles, and takes them down with it (`solid=True` for blood, water, stone; `let=` opens it again) | shadows, demons, "it grabs him". Film it low from the front, then close, then from the rim |
| `power.send_flying(who, hit)`, `s.flying_shot(who, hit)` | **the one who is hit, seen**: they fold round the blow, fly out of it in front of the burst, side on so that they can be read, with a wake of the element, come down hard, bounce, skid and lie there; on water they go under. The camera sees the touch from the side and then runs after them. Both give back the time they end. `s.send_flying` = without an element | every blow that throws somebody: balls, beams, blasts, punches, kicks, a slam. `far=`, `high=`, `seconds=`, `way=(x, z)`; `press=0.13` when a ball or beam has them for a moment first |
| `power.in_hand(at, seconds)` | a little of the element curls round a fist, throws off bits and lights them (`hand="left"` or any point) | a threat before the blow; the last face of a film (`act` pose "clench") |
| `s.beaten_shot(at, who)` | who won, in one picture: the camera rises over the fallen one, large and whole in front, with the crater and the winner behind them | right after `s.flying_shot`, 0.8 s |
| `s.left_behind(who, at)` | what became of them: their crown, horn, hood or beads falls, rings and lies there, or their blade stands in the ground | the last picture of almost every move, with `s.last_face` |
| `s.ground_portal`, `s.drag_under(who, ...)` | a dark gate in the floor; roots wind round somebody and tear them down in jerks until it snaps shut | curses, graves, shadows. Film it from above |
| `s.shaft(at, seconds, a, b)` | a widening shaft of light, flecks rising in it | a giant eye, a god, a UFO that looks for somebody and takes them |
| `s.rift` | the sky or the air tears open and something looks out; `gaze=1.95` makes the eye so big that the edges of the wound close over it like lids | bosses, portals, curses, domains |
| `s.roots` | glowing roots or tentacles that burst out of the ground and hold somebody | nature, curses, cages |
| moving skins | `skin=` or `asset=` of any `shape` or `thing` may be a `s.flipbook(...)` or a `s.fluid(...)`; still art can `scroll` | lava in cracks, energy in a blade, a barrier that boils |
| `s.water_body`, `s.water_drop` | simulated 3D water round a beast's own shape (needs Blender, minutes; for everything else take `s.liquid`) | a beast that breaks the surface |
| `s.flipbook("art/mine.glsl")` | your own painting, moving through its `T` | whatever has no block yet: [painting](painting.md) |

## Hits, cuts, frames

`s.ink_slash` one inked crescent · `s.slash_storm` cut after cut, faster and faster · `s.screen_cut` the whole picture is cut · `s.ink_frame` drawn impact frames, `"burst"` or `"swirl"` · `s.arc_cut` a cut that crosses the world · `s.cleave` something enormous falls in two · `s.feathers` blades of energy · `s.explosion`, `s.fireball` · `s.strike` lightning from the sky · `s.crystals`, `s.crystal(end="shatter")` · `s.geyser`, `s.splash` (`wet=[colours]` for blood or slime) · `s.tornado` · `s.meteor` · `s.black_hole` · `s.hitstop`, `s.time_stop`, `s.freeze`.

## Beasts, things, people

`s.creature` a sculpted dragon that swims a path · `heads = s.hydra(...)` a beast with several heads · **`end, place = s.bite(heads[1], who, at, then="slam")`** a head takes somebody in its jaws, shakes them and slams, throws or swallows them, filmed by `s.bite_shot(heads[1])` · `s.ram(head, who, at)` a head runs somebody down · `s.sky("#C0203A")` a whole sky in a colour the beast does not have, so that it stands out · `s.roar` · `s.thing` and `s.sculpt` anything you model · `s.act` poses of the caster, `s.perform` a clip of Flame Motion · `s.victim`, `s.move` the others · `s.look_of(outfit="swordsman")`, `s.victim(name, where, outfit="demon")` dressed at once: swordsman, weaver, mage, king, monk, demon, with `color`, `accent`, `hair` of your own; `wears=[...]` single pieces. · `s.sword(at, seconds, "fire")` **the sword of an anime swordsman**: real steel in the caster's hand, the element runs up the blade and streams along the very arc of every cut of `s.act`; also `kind="greatsword" | "dagger" | "spear" | "scythe" | "staff"`, any element, or `None` for bare steel. `holds="katana"` in `s.victim` or `s.look_of` puts bare steel in a hand. · `s.energy_blade` a blade made of light, for sci-fi. · `s.react` and `s.flinch` for the other one.
People: `s.look_of(outfit=…)` for the caster, `s.victim(name, where, outfit=…)` for everybody else. They are blocky R15 avatars, dressed the way Roblox does it: a classic shirt and pants painted round the body, a flat classic face, hair and accessories. Outfits: swordsman (uniform with flames, sheath), weaver (long white hair, web kimono, bow), mage (long coat, hood, cape), king (crown, cape, gold armour), monk (gi, beads), demon (horns, claws, scars), ninja (mask, scarf, stars), fighter (jacket, jeans), samurai (laced armour), knight (plate, cape), street (hoodie), gentleman (suit), robot (visor, core). `color`, `accent` and `hair` make them your own, and `shirt=`, `pants=`, `face=` change or replace a part: `s.victim("boss", at, shirt="suit", pants="dress", face="fangs", color="#1A1A22", accent="#FF2A44")`. Shirts: coat, kimono (webs), blossom (kimono with cherry flowers), robe, royal, gi, bare, shozoku, jacket, hoodie, suit, plate, laced, frame, tee. Pants: bound, skirt (webs), petals, hem, greaves, hakama, torn, jeans, cargo, dress, boots, struts. Faces: plain, lady, beard, fangs, scar. Accessories go into `wears`: `dict(mesh="cape", color=…)` with cape, robe, hood, collar, crown, horn, scarf, plate, sash, beads, bow, hair (`style=` wild, long, tail, spikes, swept, short, bun, strips), or cloth on a part: `dict(on="Elbow", low=-0.4, high=0.5, flare=0.3, color=…)`. Their faces change with `s.act` and `s.react`.

Real clothes: the person has model files (.fbx, .blend, .glb, .obj) of Roblox hair, jackets, trousers or hats? `flame wear jacket.fbx --name jacket` stretches them onto the body the way Roblox does, then `wears=[dict(worn="jacket", color="#8E1B22")]`, or `flame wear jacket.fbx --for swordsman --instead Waist,Shoulder,Elbow` for every film. Roblox gives away sample characters with such clothes; `flame wear` alone says where. A picture of a classic face, shirt, pants or t-shirt goes the same way: `flame wear face.png --as face --for swordsman` (`--mood shout` for one mood only), `flame wear shirt.png --as shirt --name mine`, then `shirt="mine"`. Only for films: in the game people wear their own avatar.

## Ground, air, light, camera

`s.crater_pit(filled="blood")` a crater with a moving lake in it, `power.finish(..., wound="trench")` a burning rift for cuts and beams, `power.aftermath(where, size, age=2)` what an element leaves for the shots after (burnt ground that glows, frost, a pool), `s.lake` that liquid on any floor, `s.chasm`, `s.upheaval`, `s.debris_storm(lens=camera place)`, `s.veins`, `s.scar`, `s.frost` · `s.mist`, `s.embers`, `s.motes`, `s.floaters`, `s.pull` · `s.light`, `s.glow`, `s.beam`, `s.dim`, `s.flash`, `s.grey` · `s.shot`, `s.cut`, `s.last_look` (the crater from above, once the hit is over), `s.end_film`, `s.shake`, `s.punch` · `s.world`, `s.domain` a place of the move's own.

## Kinds of move

| The person asks for | Start with | Look at |
|---|---|---|
| sword, slash, anime cut | `power.cut` ×3 to 5, `slash_storm`, `screen_cut`, `power.finish`, then `power.sever` seen close; `s.sword(at, seconds, "fire")` puts real steel in the hand that burns | `crownfall`, `crimson-eclipse`, `sun-cutter` |
| blood, web, curse | `element("blood")`, `cord` from the hand, `spider_web`, `wrap(crush=...)`, `roots` | `red-loom`, `painted-threads` |
| black hole, portal, domain, eye in the sky | `rift`, `black_hole`, `domain`, `pull`, `floaters` | `event-horizon` |
| dragon, serpent, hydra, beast | `creature` or `hydra`, `sky`, `roar`, `bite` + `bite_shot`, `ram`; `swarm` with `"dragon"` for one of light | `storm-serpent`, `moonlit-breach` |
| beam, blast from the hands, breath | `power.throw`, `ray(charge=...)`, `breath`, then `power.finish` where it lands | `event-horizon` |
| lightning, storm, thunder god | `element("lightning")`, `strike`, `tornado`, `aura`, `bolts` | `solar-decree` |
| ice, freeze people | `element("ice")`, `frost`, `encase(until=...)` one after another, `crystals` | `winter-crown`, `gilded-verdict` |
| water, waves, slime, lava, anything wet | `element("water")`, `power.pour` / `s.liquid`, `great_wave`, `geyser`, `splash`, `ripple`, `heave` | `tide-breaker`, `moonlit-breach` |
| somebody steals the egg, a keeper wakes, a boss that destroys you | `nest = s.treasure("dragon egg", place)` (their own model if they have one), `s.steals`, `s.carries`, `s.caught`, `s.flees`, `s.burnt` for the one who had it coming, `s.dragon` for the keeper. `flame make --ask` writes the whole story | |
| level up, rank up, rebirth, a win, a birthday | the player lifted by `light_ribbons`, then `s.pillar` behind them, `s.halo`, `s.confetti`, and `s.letters(at, seconds, place, "LEVEL UP")`: solid 3D words with a dark edge | |
| heal, buff, revive | green, soft, no shake: `god_rays`, `helix`, `whirlpool`, `embers`, from `"kneel"` to `"stand-tall"` | |
| teleport, spawn, join | `s.dissolve("gone")` there, `s.assemble("player")` here, `s.pillar`, `s.ring` | |
| transformation, power up, awakening | `aura`, `floaters`, `veins`, a hush, then `s.pillar`, `crater_pit`, the aura again and much bigger | |
| somebody is turned into coins, gems, bricks, money, blocks, hearts, stars, candy, bones, or a model of the buyer's own map | `s.turns_into("target", "coins", hit + 0.15)`: limb by limb from the wound outward, the face last; then `s.bursts("target", boom)`, `s.fountain`, `s.gathers("coins", t, born, frm, to)` into one point, `s.giant("coins", born, place, slam)` with their knocked-out face on it, `s.heap`, `s.rains`. A quick kill: only `s.bursts("target", hit, "coins", count=60)` | |
| many of one thing: coins that spill, a rain of gems, a pile of gold | `s.throws(what, at, where, count, size, speed, way)`, `s.rains`, `s.heap`, `s.fountain`. `what` may be a name in their map or a `Model` of your own; each piece is one part in the game with its colours in a small picture (`s.small`, `s.small_look` for layers of your own) | |
| egg hatches, pet unboxing | `egg = s.treasure("egg", place)`, `s.rattles(egg, [t, t, t])`, `s.hatches(egg, t)`, `s.dragon(..., baby=True)` with `d.born(t)`, `s.shell_cap` | |
| chest, crate, loot, pickup, a rare catch | `s.opens(chest, t)`, `s.rises(prize, t)`; prizes `s.treasure` can build: gem, gold, sword, coin, trophy, crown, fish. Their own thing comes first: `s.theirs("TheirSword", place)` | |
| a disaster or an event for the whole server: meteor, tornado, tsunami, earthquake, black hole | `fans = s.crowd(place, 8, 9, arc=320)`, `s.looks_up(fans, t)`, `s.runs(fans, t, away)`, then `s.scattered(fans, hit, centre)` throws them all, or `s.sucked_in(fans, t, to)`; `s.gets_up(name, t)` for one who lives. With `s.meteor`, `s.tornado`, `s.great_wave`, `s.chasm` + `s.upheaval`, `s.black_hole`. Their map stands round it: `s.their_map()` | |
| a giant boss spawns, a titan, a golem | `s.victim("boss", (0, 3 * 7, -50), scale=7, floats=0, outfit="king")`, `s.climbs_out("boss", t)`, a roar with `s.react`, `C = s.pounds("boss", hit)`, `s.scattered(fans, hit, C)`, his name with `s.letters`. A boss of their own: `s.theirs("TheirBoss", place)` | |
| people who watch | `fans = s.crowd(place, 6)`, then `s.leans_in(fans, t)`, `s.gasp(fans, t)`, `s.cheers(fans, t)` | |
| shadow, dark magic, curse, grave | `dark_matter` out of a `void`, `element("shadow")`; to grab: `ground_portal` + `giant_hand(down=True)`, `roots`, `drag_under` | `black-garden` |
| an eye, a god or a ship that takes somebody | `rift(inside="eye")`, `shaft`, `s.move` upward faster and faster, `floaters` | `sky-witness` |
| magic circle, holy, summon | `seal`, `shatter_seal`, `beam`, `light_ribbons`, `assemble` | `solar-decree` |
| charge, aura, transformation | `power.charge`, `aura`, `light_ribbons`, `whirlpool`, `floaters`, then `swarm` or `assemble` | `crownfall` |
| car, drift, burnout, chase | `stand_in_car`, `s.move` it, `headlights`, `burnout`, `smoke("exhaust")`, a camera low at the wheels | |
| fog, god rays, horror, forest, temple, atmosphere | `god_rays`, `light_beam`, `fog(lamps=...)`, `motes`; the light comes first, the fog shows it | |
| two powers that push against each other: blade against shield, beam against beam | `standoff(at, seconds, where, way, a="ember", b="#3AA0FF")`: each side burns behind its owner in its own colour, wilder the longer it lasts | `ember-and-thread` |
| meteor, explosion, punch, slam | `meteor`, `explosion` (on the ground it leaves a simulated cloud; `behind=12` keeps it behind somebody who leaps out of it), `smoke("ring")` for a landing, `power.finish`, `upheaval` | `painted-threads` |
| teleport, death, ghost, turning into something | `power.unmake`, `power.sever`, `dissolve`, `assemble`, `ink_cloud`, `light_ribbons` | `petal-step` |
| time stop, break the world | `time_stop`, `shatter`, `cleave`, `chasm`, `grey` | `gilded-verdict` |
| cloth, threads, puppets | `veil`, `sheet`, `web`, `threads`, `scraps` | `living-silk` |

Missing something? Paint or sculpt it ([painting](painting.md)), play it with `s.film` or put it on a `thing`. `s.add(kind, at, seconds, where, name, **fields)` places any raw layer (`flame schema` prints its fields).

## How it is drawn: their game's style

`flame game <their place>` sets it for the project (first section of the guide). What each style does by itself: **voxel** = beasts, stones, water and dark matter built of cubes, studs on the floor, square pixels in every picture. **lowpoly** = facets, flat colours, smooth plastic. **realistic** = soft edges, less glow, true colours, no drawn impact frames. **anime** = painted, hard tones. `s.style("voxel")` changes one scene. In voxel, fire, smoke, dust, stones and shock rings are loose blocks by themselves; `s.cubes(at, where, colors, ...)` and `s.hoop(at, where, size)` make your own. By day a flame covers the sky instead of adding light to it, or it would turn pink.

Their own things in the film: `egg = s.theirs("DragonEgg", place)` and `s.their_map(egg, place)`, once `flame game` has read their place. Only the preview draws them; the game puts its own model at that place.

 In voxel and low poly keep things large and few: what is smaller than a cube is lost.

## Notes that save time

- `s.hitstop`, `s.freeze` and `press=` hold what is in the air at that moment, so it ends that much later; the camera and whatever starts afterwards are not held. Hang the next beat on what the blocks give back (`end`, `seen`), not on your own sums.
- A victim's `where` is the middle of the body: standing on the ground is `(x, 3, z)` with `floats=0`.

- Places are studs from the ground where the caster stands when the move begins: X right, Y up, and the scene lies toward −Z. `where` is a point `(x, y, z)`, a named place (`"caster"`, a victim, a creature), or `(name, (offset))`.
- **Faces need light.** Dark clothes before a dark sky are a black hole in the picture: `s.portrait(at, seconds, who, color=...)` for every shot where somebody fills the frame.
- The camera must not stand in one line with the caster and the target, or the caster's back hides everything. Step to the side until they are at the left and the right third.
- `s.shot(t, eye, look=["caster", *heads])` aims and opens the lens so that all of it is in the picture. `s.spot(heads[1], t)` tells where something will be at a moment.
- `palette` may be a name (`"ember"`), one colour of the person's own (`"#FF2E88"`), or a list of 3 to 8 from nothing to white hot. `s.element("fire", "sea")` is blue fire.
- Move people with `s.move(v, at, [(seconds, (x, y, z), ease)], turn=[...])`; they keep floating by themselves. Dress them: `s.look_of(torso="#241040", wears=[...])`.
- A fire that belongs to a person burns behind them: `s.fire(t, seconds, "caster", behind=2.4)`; it never covers a face.
- Liquids: `s.fluid("burst", look="liquid")` has glossy folds (blood, slime, shadow); `look="fire"` flat hot steps.
- Smoke needs a light to look thick: give it `lamps=[...]` or a bright sky behind it, and film it from the side or against the light. White smoke in the dark is only grey.
- Loose things end by themselves the way they would: ice melts, stones sink away, nothing flat stays lying over an open crater, debris keeps flying in one arc. Don't fade them by hand.
- Things that end near the end of the scene are cut short by themselves. A scene needs 1.5 to 3 s after its hit.
- `s.dim` darkens the world, not the effect's own glow. `s.shake` strengths add up.
- `debris_storm(lens=(x, y, z))` with your camera's place makes stones fly past the lens. The strongest cheap trick there is.
- A scene may have 400 layers and 200 pictures or meshes. Finished moves use 100 to 220 layers. The first run simulates and paints (seconds to a minute); after that everything is kept.
- Run `flame audit <id>` when the picture is right and again before you hand over: it says what is too heavy for a real game.
- Build order that works: camera and people → the main shape → the hit → aftermath → everything small. Look after each one.
