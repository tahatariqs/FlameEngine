# What you see, what to call

Look things up here while writing the cue sheet. Everything takes `gain` (dB), `pan` (-1 left to 1 right; both may be curves, `[[seconds, value], ...]`, counted from the block's own `at`), `name` and `end` (the second at which it is over). `flame audio blocks <name>` shows the rest.

| On screen | Call | Notes |
|---|---|---|
| slam, landing, giant fist, sword into the ground | `impact(at, size, material=)` | `mood="holy"` adds the spell in the hit |
| explosion, spell blast | `explosion(at, size, mood=, debris=)` | `fire=False` for magic without smoke |
| punch, kick, combo | `punch(at, power, size)` | a flurry: one each, rising power, the last with `impact` |
| thrown into a wall, crate, pillar | `slam(at, into="concrete", power, through=)` | `through=True` and they go straight on through it |
| a body drops | `bodyfall(at, floor=, armor=)` | hip and shoulder first, then the rest |
| blade on blade | `clash(at, power, slide=)` | 0.5 a parry, 2 throws somebody back; `bind(start, seconds)` when they press against each other |
| a burning blade, a torch swept past, a stream of flame | `blaze(start, seconds, size, swings=)` | `fire` is for a fire that stays where it is |
| sword swing, cut | `slash(at, size, mood=, cuts=, into=)` | the swing peaks at `at`; when it hits somebody say so: `into="flesh"`, `"steel"` or `"stone"` is what it goes through; `cuts=5` is a flurry; add `draw` when the blade appears |
| energy slash that hangs in the air, a flying cut | `slash(at, size=5, mood=, hang=0.8)` | `hang` is how long it stays. A held chord (`aura`, `beam`) this short is taken for a car horn. When it flies past the camera, a `whoosh(at, pan=[[0, -0.9], [0.4, 0.9]])` |
| something huge or fast passes, camera rush | `whoosh(at, size, speed)` | `at` is when it is closest; pan it with the movement |
| something falls from the sky | `fall(at, seconds, size, metal=)` then `impact(at)` | |
| beam, breath of fire | `beam(start, seconds, mood=)`, `ignite(at)` | |
| projectile | `flight(start, hit, mood=)` then a hit | |
| blaster, bolt, energy shot | `shot(at, mood=, size)` | a volley: one each, size and side a little different |
| an energy blast out of the hands, a big ki shot | `energy_blast(at, mood=, size, charge=)` | one breath in (`charge=1` gathers for a second), then all of it at once; `at` is when it leaves. `beam` for one that stays on |
| power gathering | `charge(start, until, mood=, size)` | the release goes at `until` |
| spell goes off without smoke | `burst(at, mood=, size)` | |
| glowing blade, shield, aura, crystal | `aura(start, seconds, mood=)` | very quiet, always there |
| magic circle, seal, rune stamps in | `seal(at, mood=, size)` | |
| portal, rift | `portal(start, seconds, mood=, size)` | |
| teleport, vanish | `blink(at)` | |
| black hole | `black_hole(start, collapse, burst, size)` | brings its own silence and blast |
| time stops | `time_stop(at, seconds)` | |
| glitter, healing, reward | `sparkle(at, seconds)` | |
| glass, crystal, ice bursts | `shatter(at, material=, size)` | |
| one rock, body, crate, trunk lands | `thud(at, size, material, bounces=)` | dull and heavy; `impact` is for blows with force behind them |
| boulders, slabs, crates land | `boulders(at, seconds, count, size)` | each one its own thud, for a few big ones. For a wall or a crater full of broken rock `debris` or `crumble` leads |
| spikes, crystals, pillars shoot up | `spikes(at, seconds, count, size, material=)` | |
| a rock wall, a building front breaks | `wall(at, material=, size=)` | crack, burst, the upper half, then rock by rock; `at` is the burst. Nothing on top of it but a deeper `level` or two |
| a slope, a ceiling, the ground gives way | `crumble(start, seconds, size)` | `debris(at, seconds, material=)` for pieces after a blast |
| a weapon, wheel or vortex spins up | `spin(start, seconds, size, turns=(2, 8), mood=)` | end it on a hit or a hush |
| cloth, silk, cape | `cloth(at, seconds, size, magic=)`, `tear(at)` | |
| strings, wires, threads | `threads(start, seconds, how=)` | tight, pluck, snap |
| the world goes dull: a shock, slow motion | `muffle(at, seconds)`, `slow(at, seconds)` | |
| lightning | `lightning(at, size, height)` | `height=3500` is far thunder |
| electricity crawling | `electricity(start, seconds)` | a lamp or machine left on: `layer("hum", "mains", 0, secs, -28)` |
| fire | `fire(start, seconds, size)` | |
| splash | `splash(at, size, crystal=)` | |
| something comes out of the water | `breach(at, size)` | leave 0.4 s before the roar |
| it goes back under | `dive(at, size)` | |
| sea, shore | `sea(start, seconds, size)` | |
| camera under water | `underwater(start, seconds)` | |
| dragon, monster | `roar(at, seconds, who=, size)`, `growl`, `screech` | who: dragon, wyrm, lion, bear, demon, bird; `void` for a boss from another world (what people mean by "like the ender dragon"): torn, shrieking, echoing |
| big wings | `wings(start, seconds, size)` | |
| jaws close | `bite(at, size)` | |
| huge body moves, scales | `body(start, seconds, size)` | |
| people react | `say(at, "woahhh", who="people")` | wow, ahh, ooh, hey, yeah, woohoo, yay, boo, haha, noooo, gasp, scream, grunt, hiyah. `power` 0 to 1 |
| a crowd goes wild | `cheer(start, seconds, size)` | size 1 some friends, 4 a busy server, 10 a stadium; `kids=` for young voices |
| clapping | `applause(start, seconds, count=)` | `count=1` is one pair of hands, `together=1` one beat |
| fingers snap | `snap(at)` | `power=2` when the snap is the spell |
| somebody speaks under their breath | `whisper(at, "I see you", who=)` | any short line. How well it is understood, a person has to hear |
| breathing: asleep, scared, running, a thing in the dark | `breathe(start, seconds, pace, who=, scared=)` | pace 0.3 asleep, 1.4 running; `who="monster", wet=0.5` |
| a door | `door(at, kind, material=)` | open, close, slam, locked, knock, kick; `creak=0` for a new hinge; `stops=0.5` when the swing on screen ends 0.5 s after it began |
| old floor, rope, ship, hinge | `creak(at, seconds, size)` | one every few seconds is an old house |
| walking, landing | `footsteps(start, seconds, material=, pace=)`, `land(at)` | |
| ground shakes | `rumble(start, seconds, size)` | |
| a car drives | `drive(start, seconds, speed=[[0, 0], [5, 1]])` | revs, gear changes and wind from its speed; `engine(rpm=, load=)` if you want each yourself |
| a supercar, a muscle car, "make it sound expensive" | the same with `cylinders=10, turbo=0, redline=8300, lead=True` | a real engine, driven by your numbers. A named make is a kind of engine: 10 is a high smooth howl, 8 is raw and angry. Without `lead` it is made: any other car, kart or bike. Let each gear take longer than the last, and let `speed` fall somewhere: off the gas is where it crackles. `space="tunnel"` makes any of them bigger |
| it shows off, standing | `rev(start, seconds, blips=(0.4, 1.7), cylinders=10, lead=True)` | the foot goes down at each of `blips`; `pops=0` to 2 is how much the exhaust crackles after it (`drive` has it too) |
| the exhaust crackles, pops, bangs | `crackle(at, seconds, amount)` | recorded. `backfire(at, count)` is the made one: bigger, for a cartoon |
| a car races past | `car_pass(at, speed=60, near=6, cylinders=10)` | `at` is when it is beside you; speed in metres a second |
| getting in and out of a car | `car_door(at, kind)` | open or close; `at` is when the latch goes. The whole scene: `flame audio library show supercar-getaway` |
| tyres scream: drift, braking | `skid(start, seconds, lead=True)` | real tyres in front; without `lead` it is made. The driver is off the gas then: let `speed` fall, add `backfire` |
| nitro, booster, rocket | `nitro(at, seconds)` | |
| crash, wreck | `crash(at, size, glass=)` | `skid` just before it, `grind` along the wall after it |
| engine started | `start_engine(at)` | `cylinders=10, turbo=0, lead=True` for a supercar. It catches 0.76 s after `at` |
| metal dragged along metal or stone | `grind(start, seconds)` | |
| clockwork, gears | `clock(start, seconds, rate)` | |
| menu | `button(at, kind)` | hover, press, confirm, error, reward, coin, level-up, ... |
| a place | `ambience(place)` | forest, night, night-forest, train, ocean, beach, cave, hospital, city, storm, factory, space, dungeon, room, field, underwater, volcano, magic |

**Moods:** fire, ice, water, holy, dark, electric, gravity, nature, arcane, tech (blood is `dark`, wind is `nature`). **Materials:** see `flame audio blocks`.

## Whole scenes

- **Fight:** every step, sleeve and breath, quietly, and never two blows alike. A blow is a `whoosh` that ends where a `punch` starts; the clothes and feet around it are half the realism. Give each blow a `power` from what the picture does: 0.5 a jab, 1 a clean hit, 2 one that moves the body. After the biggest, leave half a second to breathing and falling pieces.
- **Boss or ultimate:** bed, small signs (a hum, sand moving), charge that tightens, 0.15 to 0.3 s of nothing, everything at once, then one clear layer after another: stones, sparks, wind. The aftermath is half the scene.
- **Sword move:** draw (ring), footwork, a rising row of slashes from side to side, hush, the last cut late and thin (`slash` + `tear(material="space")`), then the world falls apart half a second after the blade has stopped.
- **Creature:** the water or ground answers first, then the body, then the voice alone. One big roar beats three. Growl under quiet moments.
- **Horror:** almost nothing. `ambience("hospital")` at -4, one thing that should not be there every 8 to 15 s (a `creak`, a `door(kind="knock")`, a `whisper`), always from the side, `breathe` close by, and one long silence before the fright. No constant drone.
- **Racing:** one `drive` for the whole clip with its `speed` drawn from what you see; it never holds one speed for long. `skid` and `backfire` where the speed falls, `nitro` as the big moment, `whoosh` for everything that is overtaken, `crash` last. `flame audio library show race-car`. With `lead=True` a `drive` already does what the big racing games do to keep an engine from tiring the ear: engine and exhaust are two sounds, it is far quieter off the gas than on it, and it steps back on a long pull and returns with each gear change. So leave the engine's level alone and draw a good `speed`.
- **Menus and simulators:** `space="none"`, under 0.3 s, soft, all from one family and one key (D major). Hover is nearly nothing. Rewards climb in pitch; the rarer, the longer, the brighter, and only the rarest gets a charge, a hush and a hit. In the pack a longer menu sound also plays louder.
- **Calm places:** a bed at -20, details far apart, different sides, some very far away. Leave holes.
