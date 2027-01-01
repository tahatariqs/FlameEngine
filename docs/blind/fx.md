# Flame FX: what critics and strangers said

What was checked, by whom, and what came of it. Every score is one opinion of one agent who looked at stills of an offline render, eight a second, beside two films the owner calls 9 to 10 (`crownfall`, `event-horizon`). Nobody of them saw it move, nobody heard it, and nothing here ran in Roblox Studio.

## The eight films of 26 December 2026

Made with one sentence each, then changed after every round. A new critic every time, who knew nothing of the earlier rounds.

| Film | Round 4 | Round 5 | Round 6 | Round 7 |
|---|---|---|---|---|
| `black-garden` | 7.5 | 7 |  | 7 |
| `sun-cutter` | 7 | 7 |  | 7.5 |
| `winter-crown` | 7 | 7 | 7 | 7.5 |
| `petal-step` | 7 | 7 | 7 | 7 |
| `storm-serpent` | 7 | 7 | 7.5 | 7 |
| `red-loom` | 6.5 | 7 |  | 7 |
| `tide-breaker` | 6.5 | 6.5 |  | 6.5 |
| `sky-witness` | 6.5 | 7.5 | 7.5 | 7.5 |

The scores hardly move, although every named fault was changed: a new critic finds the next one. What rounds 5 to 7 kept finding was always the same moment, the blow itself.

What round 4 kept finding, in all eight, and where it went:

| Finding | Now in the engine or the guide |
|---|---|
| What the sentence asks for (crush, bite, freeze, drag) is over before it is seen | `wrap(squash=)`, longer last pull in `drag_under`, clear ice in `encase`, "Hold the bite" in `directing.md` |
| Five cuts, one pose | `raise` → `slash-down`, `low` → `slash-up`, `backhand` → `slash-back`; the first scene uses them |
| The end is smoke, rubble or a back | `turn-away` and `s.last_face`; the first scene ends that way |
| The victim is black on black and small | rule in `good.md` |
| Grey flash instead of a bright one | `flash(veil=)`, used by every `finish` and `strike` |
| Somebody who turns into petals is simply gone | `unmake` eats them behind a glowing edge |
| `"caster"` as a place was the middle of the world | fixed |
| A stray picture before every cut, the camera on its way to the next place | the last key before `s.cut` holds (round 6) |
| The hand neither black nor huge, and he stands before it instead of in it | `giant_hand` has two joints in every finger, a palm right behind the back, blacker skin, size 13 (round 7) |
| The cut face of a body is a flat bright board | `cut_body`: the edge burns, the middle is dark (round 7) |
| Nobody sees who is cut, only a back | "The victim's face at the blow" in `directing.md` (round 7) |
| A great splash of blood in smooth lobes, like ketchup | the bigger a liquid, the thinner it is simulated; big ones also finer (round 7) |
| The ice mountain melted just before the blow that should break it | `crystals(end="shatter")`, `crystal(end="shatter")` (round 7) |

## Blind test 1

A fresh agent, only the installed product (all three modules), the exact sentence in [prompts.md](prompts.md#a-fight-in-one-sentence). It worked 85 minutes and delivered a 39 second fight with sound. An independent critic gave **7 out of 10** from stills.

What it lost points for: the kill had no visible cut; death by round balloons; smooth crescents like plastic; close fighting hard to read; the ground never kept a mark; flat blue light; she was small; smoke with a cut edge; two slow stretches. Eleven places where the tool got in the agent's way were written down. One of the worst was time: every full film took 15 to 18 minutes, also after a tiny change.

What came of it: torn slashes instead of smooth ones, blood in gushes, burnt ground that is still there in the next shots, bodies that are really split (Flame Motion), smoke that starts above the floor, and films of fights that draw only the shots that changed. On that same fight a quick film took 3 min 51 s, and 2 min 2 s after a change to one shot, measured on the same 4-core machine without a graphics card.

## Blind test 2, 27 December 2026

Two fresh agents at the same time, on two fresh installs, nobody to answer questions.

| Who, and what they had | The sentence | What came out | One new critic, stills only |
|---|---|---|---|
| Opus, all modules | the fight sentence, word for word | 55 s with sound, a story of its own (he drops a bell on her), 66 minutes | **5.5 of 10** |
| Sonnet, Flame FX alone | "make me a crazy water attack ... he throws a giant water ball and it explodes on the guy" | 8 s, silent, about 30 minutes | **6 of 10** |

Two different films and one critic each: the 5.5 beside the 7 of blind test 1 is not a measured step back, and it is no proof of a step forward either.

| What got in their way, or what the critic said | Now |
|---|---|
| Flame FX alone could not start its 3D liquid: `No module named 'scipy'`, while `setup` and `doctor` said everything was ready | every package asks for what it imports, and a test reads the imports of all of them |
| "use flame to ..." was heard as fire | `core.spoken` takes the tool's name out of the sentence |
| No block for a thrown ball of water; Sonnet painted a flat one | `element.ball`, `s.ball`; "throws a water ball" writes that whole scene |
| The throw cannot be seen, the target is not in the picture at the hit | the first scene shows the throw from the side, then the target with the ball coming down |
| `s.light` gave back nothing although the guide promised a lamp; `s.film` could not grow by keys | both do |
| The fringe hides the eyes | every drawn hair ends above them |
| The last face lies in coloured light | `portrait(turned=True)`: the warm light stood behind whoever had turned round |
| A water column folds into zigzags while it falls | it falls as it is |
| Fight film: the kill is small and wide, bodies hide the blow, burnt threads come back after a cut, an evenly blue night | handed to Flame Motion, not fixed here |

## First scenes with nothing changed, 27 December 2026

What `flame make --ask` or `flame motion start --ask` writes from the sentence alone. One new critic each time, stills only.

| The sentence | Round 1 | Round 2 |
|---|---|---|
| "... he throws a giant water ball and it explodes on the guy" | 7 | 6.5 |
| "anime guy throws a fireball at a demon" | 6.5 | 7 |
| "make a crazy car burnout with tons of tire smoke then he drifts off" | 4.5 | not yet |

The two that went up and down by half a point were both changed for the better in between, so half a point says nothing. Still open for the balls: nobody sees the target inside the burst, thick arms in its first tenth of a second, the horn that stays behind. For the car (Flame Motion): a straight drive without smoke in the middle, front wheels that come through the bonnet, no donut, no real drifting off at the end. Its drift smoke is thicker and whiter since.

## The hit itself, 27 December

Four scenes out of one sentence each, nothing edited by hand: every change went into the engine or into the first scene it writes. A new critic every time, from stills at 8 a second, so a score says nothing about movement, and half a point means nothing.

| The sentence | Round 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| "... he throws a giant water ball and it explodes on the guy" | 6.5 | 6.5 | 6.5 | 7 | 7 |
| "anime guy throws a fireball at a demon" | 7 | 7 | 7 | 7 | 7.5 |
| "make a sick lightning attack" | 6.5 | 6.5 | 6.5 | 7 | 7 |
| "blood magic attack on a knight" | 6.5 | 6.5 | 6.5 | 7 | 6.5 |

| What they found | What Flame does now |
|---|---|
| Nobody sees who is hit | `send_flying`, `flying_shot`: thrown out in front of the burst, side on, and they land in plain sight |
| The ball bursts the moment it touches | `press=0.13` on `ball` and `send_flying`: it holds them for that long, then goes off |
| The blast is over at once, or is the same ball enlarged | a second, larger light, tongues that leave the picture, a column that stays |
| A big ball of liquid is one flat colour | dark in its heart, currents that turn in it, a bright skin |
| The fallen body lies in the floor or beside its crater | lies on top of what it broke; the crater of the blow is the large one |
| Streams cross the face while power gathers | `charge` stays low in front of them |
| The last picture has no power left in it | `in_hand`, the pose "clench", `beaten_shot` before it |

After round 5 three faults were repaired that no critic has seen since: legs in the floor, the body beside its crater, a blast that stayed a whole disc. Still named by most of them: the throw is seen from too far away, liquid balls are lumpy, the face of the one who is hit is hidden while the ball has them, and the end is smaller than in the eight loved films.

## "It feels like I got pushed", 27 December

The owner on the films of round 5: "It doesn't feel like the character got hit. He's getting off the ground before the thing comes to him, and when it comes it is a couple of meters away." Critics had scored those same films 6.5 to 7.5 and never said it: they saw 8 pictures a second. Since then they get every picture of the hit. What the critics of only that second (stills, out of 10) gave, one version each:

| | fire | water | lightning | blood |
|---|---|---|---|---|
| first repair | 6.5 | 7 | 6 | 7.5 |
| contact worked out | 5.5 | 6.5 | 6 | 6.5 |
| body folds, flies across the picture | 6 | 6.5 | 5.5 | 6.5 |

The numbers hardly move and different critics gave them, so they prove nothing; what they named changed every time. The causes, all in the engine: poses blended towards the struck one long before the blow; the ball was aimed at a point over their head and stopped short; the ready-made poses had their lean the wrong way round (a slam leaned back, somebody who was hit fell over like a plank); the camera kept level with the thrown body, so that it hung in the air; the preview mixed up near and far with more than 14 pictures at once.

`flame critic` was rebuilt the same day (goal 90 of 100). Its first two scores, for scenes out of one sentence with nothing edited: fireball 66, blood 64. The faults both critics named (no release in the throw, the ball sinks into the floor, both people stand like statues) were repaired after that; nobody has scored the repair yet.

## Blind test 3, 27 December 2026

A fresh Opus with only the installed product and [one sentence about a shadow attack](prompts.md). It worked 48 minutes and did five rounds as its own critic. It gave itself 88 of 100; an independent critic, from stills, gave 72. So an agent judges itself about 15 points too kindly, and its own score no longer finishes a film.

The owner on that film: the three-headed shadow on the floor "just feels like a purple image on the ground"; wanted is dark matter with a body, or a void one looks down into. And: Flame has to fit the buyer's own game, its style, its people, its assets; a realistic dragon in a game of studs is as wrong as the other way round.

| What was wrong | What Flame does now |
|---|---|
| The shadow beast was a painted picture on the floor | `s.dark_matter`: a mesh that moves, with stars deep in it; seven ready bodies or your own strokes. `s.void`: a hole with real depth |
| Nothing said that it looked like a sticker | `flame make` names every large flat picture of one's own that lies or stands there for long; the critic is asked about it |
| The summoned beast only stood there | `s.bite` (slam, throw, swallow), `s.ram`, `s.bite_shot`; "summons some dark stuff" writes that whole scene |
| A violet beast before a violet night | `s.sky` in the colour the power does not have; every first scene has it |
| Every film looked like Flame's own game | `flame game` reads a place file or is told the style; anime, realistic, low poly and voxel are drawn differently, by every block |
| Small stumbles: sizes only as WIDTHxHEIGHT, `spot` of somebody who had moved, a second `move` that replaced the first | one number is enough, `spot` follows, moves join |

None of the new pictures has been judged by a critic yet, and none has run in Studio.

## Blind test 4, 27 December 2026

A fresh Opus with only the installed product, a game folder with a small voxel "steal an egg" place in it, and [one sentence](prompts.md). 53 minutes, eight rounds as its own critic: 66, 73, 76, 83, 84, 85, 85, 86. An independent critic, from stills: **63 of 100**. It read the style of the game first and built a dragon out of studs, so that part of the guide works. But it built everything else by hand too: 464 lines, because Flame had no dragon that stands on legs, and it had to undo what Flame drew in the wrong style.

| What got in its way | What Flame does now |
|---|---|
| No beast on legs, no sleeping, waking, walking | `s.dragon`, out of 28 joints, aimed at whoever it breathes on |
| The first scene knew nothing of an egg or a thief, and the check said that everything named was there | "steal the egg" writes the whole story: `s.treasure`, `s.steals`, `s.carries`, `s.caught`, `s.flees`, `s.burnt` |
| Their egg and map were in the place file, but not in the film | `s.theirs`, `s.their_map`, `s.treasure` finds the model that fits |
| Glowing stones became lumpy balls; soft rings, smoke and dust in a game of blocks; a crater of grey stone in a green lawn | loose cubes and rings of blocks by themselves; the crater shows layers of their own ground |
| The drawn impact frame was a chess board | finer pixels for pictures that fill the screen |
| Fire by day turned pink, its victim could not be seen in it | by day fire covers the sky; its heart is white and yellow, and it burns behind them |
| A second `flame critic` threw a filled answer away | it asks for the answer to be recorded first |
| One mistake printed five times, once for each quality | once |
| `flame kit unmake` knew nothing of the methods of an element | it shows them |

The same sentence, first scene, nothing edited, then went to a new independent critic, again from stills: **55 of 100**. Repaired after that, and not scored again: the fire is one stream with a white heart and clouds of cubes round it, and no longer a string of large boxes; it touches the thief at the very moment of the hit, and they stagger and beat about instead of freezing; smoke is little clouds of cubes; a sleeping dragon has shut eyes and breath at its nose; its jaws snap behind whoever it runs after; the treasure is lifted and no longer jumps. Still open: `s.ink_frame` tilts when the camera cuts while it stands, `s.dim` dulls glowing blocks too.

## Blind test 5, 27 December 2026

A fresh Opus with only the installed product, the voxel "steal an egg" place, and [one sentence about a kill effect that turns people into coins](prompts.md). 70 minutes, six rounds as its own critic: 72, 79, 80, 82, 79, 82. An independent critic, from stills: **77 of 100**, the best a blind film has had (72 and 63 before). What it praised: the body that becomes stacks of coins with a crossed-out face, the giant coin with that face, and that all of it fits the game. What it faulted: the fountain is the same picture for 1.4 seconds, the wide pale arc of the sword hides the victim and runs ahead of the blade, nobody sees the giant coin fall, large flat blocks before the burst, brown rays by day, coins across the winner's face.

| What got in its way | What Flame does now |
|---|---|
| Nothing turns a person into things: coin, stacks, fountain, funnel, heap, rain and giant coin were built by hand, 220 lines | `turned.py`: `s.turns_into`, `s.bursts`, `s.throws`, `s.fountain`, `s.gathers`, `s.giant`, `s.heap`, `s.rains`, for ten kinds of thing, the buyer's own models and any `Model`; "they turn into ..." writes the whole scene |
| The first scene had no coins and the check said that everything named was there | things that are named and never made are a NO |
| `flame audit` crashed | repaired |
| After `s.hitstop` the caster's body stayed late | what `act` does later moves up |
| The arc of the sword too wide | `s.sword(power=)` under 1 makes it narrower and shorter |
| In a game of blocks: blurred square pictures, a crater of glowing teeth, plates before the lens | a pixel is there or it is not; teeth and plates are low, plain, and never before the camera (the last in every style) |
| Brown, slow rays behind a prize by day | brighter and faster |
| `flame kit Scene` said there is no such block; rendering took 8 minutes and the help said 3 | both say how it is |

The first scene for the same sentence, as Flame writes it now, has not been judged by anybody but its makers.

## Blind tests 6 and 7, 27 December 2026: the realistic side

Two fresh Opus with only the installed product and real models of guns and of a car, and [one sentence each](prompts.md). Independent critics, from stills: **guns 50 of 100** (its maker said 70), **car explosion 62 of 100** (its maker said 72). Offline films, not Roblox.

| What got in its way | What Flame does now |
|---|---|
| The flash of a gun was a soft blob; the agent painted a better one itself | that idea is in the library: `gun-jet` and `gun-star`, another picture every shot, beginning at the muzzle |
| Gun smoke was a row of cotton balls, came late and pink | a burst: every piece is there in the first picture, thin, grey, gone by calibre, lit from inside by the shots that follow |
| An automatic gun stuttered, and cases of slow pistols came half a second late | even to 2.5 %; only a shotgun waits for its pump |
| The model of a gun was filmed inside its case | what is called case, box, stand or loose is left out |
| Fireballs looked like airbrushed balloons with bright popcorn stuck on them | one large fire, simulated anew, 36 moments that each fill their picture; no lumps |
| Black dots with white halos close to small fires | the light can no longer divide by nothing |
| A car with a turn of its own burnt beside itself; paint black in the first pictures; a glowing leopard pattern | the car knows its nose; the paint blisters, chars, and glows only where it is hot |
| Dust hid the car as it landed, trails like strings of balls, flames that hung in the air | thinner, torn, gone |
| `s.street("dusk")` was orange soup | a blue hour with one pink strip |
| A first scene without a map stood on an empty lawn | it keeps the street |
| No hand on the camera, `s.world("dusk")` died without a word, the guide named a function that does not exist | `s.handheld`, an answer, repaired |

## Blind tests 8 and 9, 27 December 2026: guns and the car again

Two new Opus, the same two sentences, the engine as repaired above. Independent critics, from stills: **guns 58 of 100** (its maker said 80), **car explosion 56 of 100** (its maker said 78). Offline films, not Roblox.

| What got in its way | What Flame does now |
|---|---|
| Flashes were stars and stickers | `gun-gas`: a lit cloud of burning gas, another one every shot, with the prongs of the muzzle brake, the jets at the side and the smoke that is pushed out in front |
| The fire of the car looked cut out of paper, the same picture for half a second | `fuel-ball`: a marched volume of petrol that rolls over, painted for 36 moments; the one for dynamite and grenades throws grey dust with a lit side |
| Rocks flew out of a car | bent sheet metal, glass, a wheel that rolls |
| The slide of the pistol stood still, no blur behind the gun | `s.gun` finds the slide and moves it; `s.focus` |
| Rifle bought as a model was see-through | a solid part exported as glass is solid |
| Pink sky, the car small in the picture | `s.street("golden")`, first cameras closer |
| `flame audit` crashed on scenes with models | repaired |

Not done from their lists: a reflection of the flash on the gun, a camera that kicks by calibre, burnt glass and marks that stay on the road, a column that leans with the wind.
New in the engine after these tests, not yet tried by a blind agent: `s.rocket`, `s.grenade` with four kinds, `s.hydrant`, `s.nitro`, `s.backfire`, `s.police_lights`, `s.helicopter` with `s.rotor_wash`, `s.scrape`, `s.money`, `s.car_crash`, `s.station_explodes` with `s.fire_run` and `s.fire_jet`, `s.cut_open`, `s.window_breaks`, and `flame air`, the volumetric fog, light and smoke for a whole place in Studio (it runs in the simulated Roblox, nothing of it has run in the real one).

## Blind tests 10 and 11, 27 December 2026: guns and the car, third time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 58 of 100** (its maker said 76), **car explosion 55 of 100** (its maker said 78). No step forward: what was left were not details but the big things. Offline films, not Roblox.

| What got in its way | What Flame does now |
|---|---|
| The fireball froze in place and only got darker, for twenty pictures | the big lumps of `fuel-ball` had no time in them; now the gas turns over, climbs and every burst goes its own way while it cools (a simulated flow was tried too: better movement, much worse look, thrown away) |
| The wreck was a flatter car with two doors: roof squashed, four doors and two wheels gone, standing in the road | pillars hold, only the sheet between them hangs; two doors stay on, one wheel goes, it stands on its rims; rust, white ash and some paint left |
| A lid floated down like cardboard | sheet metal slams, hardly bounces and lies at once |
| Cars three metres away stayed clean | they rock, lose their glass and are singed by themselves |
| Guns hung in the air | somebody holds them, and his arms and chest go with every kick (`s.shooter`) |
| The second picture of a flash was a torn rag beside the barrel, a pistol's as large as a rifle's | what is left at the muzzle, small; it goes back with the slide; three sizes |
| Chips off a wall were slow pale stones | grit as hairs, small fast chips, more dust |
| Smoke of the barrel like a chimney | a thin thread, only after the last burst |
| `material="Brick"` stopped the film | every material of the game has a look |
| A parked car with `turn=` stood across the road | `turn` counts from the nose that was found |
| A forgotten `s.shot` behind a cut made the camera race through the car | an error that says which one |
| A shot whose hole is filmed later left it too early | `hits=False` |

Not done: a real gunshot in Flame Audio (its `s.shot` is a blaster), how far shots spread past the edge of a thing, budgets of the realistic scenes on weak phones, wheels without motion blur.

## Blind tests 12 and 13, 27 December 2026: guns and the car, fourth time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 61 of 100** (its maker said 64), **car explosion 58 of 100** (its maker said 72). The critics were also asked for the effects alone: guns 66, car 61. The surroundings alone got 38 both times. Offline films, not Roblox.

| What got in its way | What Flame does now |
|---|---|
| The street looked like a toy: plain boxes with windows | shops with signs, glass and blinds, three kinds of windows, ledges, air conditioners, palms, towers in the haze |
| The ball of fire hung as a pattern of patches and just went dark | it burns out within a second and a simulated cloud takes over, black, glowing inside, torn |
| The wreck floated down and landed flat | tail first, then the nose slams, sparks where iron meets the road, a last bounce |
| The fire of the wreck lit nothing | two lights that flicker, out of its doors |
| Burnt metal glittered with bright flakes | rust and ash without an edge of light, the glow sits in the seams |
| Dust off a wall was a row of cotton balls | a jet of many thin pieces that tears; bare steel gives sparks and no dust |
| Sparks like a firework, all equally long | long, short and tiny ones, faster and cooler |
| A flash was one picture held for two | another one in every picture, small and white first, then larger and warmer, and its light reaches the road |
| A film made longer than its scene showed the car whole again | an error that says how to make the scene longer |
| `s.focus(0, car)` and `s.headlights(-0.4, ...)` crashed, look times beyond the end were suggested, `flame:gun-gas` was refused | repaired |
| `flame watch` told a realistic scene to glow more and to hold still before the hit | it measures such a scene as a camera's picture |
| No way to say how long smoke hangs or what colour a wall's dust has | `lasts=`, `color=` |

A simulated petrol fire was tried for the ball itself and thrown away: it looked like popcorn.
Not done: a real gunshot in Flame Audio, realistic pieces in `flame library`, budgets of the realistic scenes on weak phones, wheels without motion blur.

## Blind tests 14 and 15, 27 December 2026: guns and the car, fifth time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 61 of 100** (its maker said 72), **car explosion 62 of 100** (its maker said 77). Effects alone: guns 62, car 64. Surroundings alone: 50 and 52, up from 38. Offline films, not Roblox.

| What got in its way | What Flame does now |
|---|---|
| Rust and ash in patches looked like camouflage, on the tyres too | bare dull steel with fine rust that ran down it, soot between, black rubber |
| The foot of every flame was a glowing plate with a straight edge, and one hung in the air while it grew | a torn foot, and a flame grows out of its place |
| Smoke in the middle of the fire was an ochre cauliflower, the column a flat black slab | it hardly glows and joins the cloud; dark grey-brown with a lit side |
| The ball went from cream to salmon | white-yellow, then orange |
| The street did not answer the blast, nothing lay on the road | shop windows burst onto the pavement, crumbs of glass and scrap stay to the end, the burnt spot is as wide as the fire, not as the road |
| The car was black a tenth of a second after the flash | it chars over a second |
| Smoke of a pistol larger than the man, dust of a hit like cotton | smaller, half as thick, stretched along the shot |
| Five copies of one bullet hole | five paintings, every one another size and shape |
| Arms hid the face and the gun | the first scene holds the gun at the shoulder and films from further in front; a stronger kick through arms and chest |
| `material="Brick"` and `"Concrete"` were flat colours | courses with joints; cast panels with pores, tie holes and stains |
| Shop windows were a pattern of tiles | shelves with things of every size, by day the street mirrored in the glass |
| `bullet_hit(dust=2.0)` stopped `flame make`, though the help allows it | it works |
| What `flame set` changed was gone after the next `flame make`, without a word | it says so, and `s.change("smoke-column", glow=0.4)` does the same in the script and stays |

Not done: a realistic person (the game brings its own characters), slow motion, a gunshot and a car explosion in Flame Audio's first sounds, people in the street.

## Blind tests 16 and 17, 27 December 2026: guns and the car, sixth time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 64 of 100** (its maker said 68), **car explosion 59 of 100** (its maker said 68). Effects alone 62 and 62, surroundings alone 58 and 45. Offline films, not Roblox. The scores have stood near 60 for six rounds: small repairs did not move them, so this time the three pictures that fill the film were made anew.

| What got in its way | What Flame does now |
|---|---|
| The fireball was one even peach colour, "salmon cotton" | painted anew: a blinding core, an orange skin, dark folds from the first moments; no pink edge against a blue sky |
| Gun smoke was flat, mottled fog that faded as a whole | `shot-smoke`: 36 moments of a lit volume that leaves the barrel, stops, rolls over and opens until only strands are left; it stays where it was born while the gun kicks |
| Dust from a wall stood like a cotton ball | the same cloud in the colour of the wall; it sinks |
| The hole in brick was a grey-green flower | facets of broken clay round a dark middle, cracks |
| The hood bent like a flag | panels that fly off are stiff and have one hard crease |
| Glowing squiggles on the wreck, one read as a "B" | small coals; bare steel shines a little, white ash on what faces up, a rest of the paint low on the sides |
| Palm leaves like boards, golden frames in the shop windows, a violet sky | leaflets that let the sky through, dark frames, a neutral golden hour |
| Flashes of a rifle repeat, sparks like tadpoles, light like an even wash | six shapes in a burst and now and then hardly any flash, sparks like hairs, a light that is stronger near and ends sooner |
| `gunfire` moved its shots by milliseconds, so a film at 30 pictures a second missed some | they come exactly at the rate |
| `s.world("game")` after `s.street` threw the street away, `s.world("dusk")` was refused | the street stays, only its light changes |
| `s.change("wreck")` changed every wreck | `only=True` |

Not done: shadows thrown by the flash, windows that break where the buyer sees it, palms that bend in the blast, heat shimmer, a gunshot in Flame Audio's first sounds, budgets on weak phones (the lowest tier of the car film still has about 1960 beams).

## Blind tests 18 and 19, 27 December 2026: guns and the car, seventh time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 61 of 100** (its maker said 70), **car explosion 64 of 100** (its maker said 70). Effects alone 63 and 66, surroundings alone 52 and 57. Offline films, not Roblox.

| What got in its way | What Flame does now |
|---|---|
| Gun smoke shrank and then jumped 40 % larger; a round ball with a smooth egg in it | the four sheets of a cloud live equally long, so their curves are never cut apart; the cloud is a torn cone of uneven lobes that only grows, drifts and opens |
| Dust left the wall as a ball, the hole came one picture early | its own cloud (`hit`) that stays at the hole and sinks; hole and dust come together; holes about a third smaller |
| Flashes of the pistol and the rifle hardly read from afar, pistol smoke too large | larger flash, smaller smoke |
| The wreck was smooth brown clay, body, tyre and rim one colour | black blistered paint, bare steel gone pale, orange rust round its edges, white ash; rubber burns black, rims go dull; harder folds |
| The car hung in the air nose down | one parabola with a hard fall; tail first, the nose slams, one jump, a short slide |
| A second blast beside the wreck did not move it | every `real_explosion` throws up what lies there wrecked |
| The street ignored the blast | the dust of the road jumps, palms whip and swing out, more dust off the fronts |
| Burning petrol was a row of campfires | one low sheet |
| The same smoke picture was stored again for every life time: 378 MB in one gun scene | stored once: 93 MB, still far over what a phone should hold |
| The dusk was a lilac haze without black | clearer air, darker shade, a warmer low sun |

Not done: shadows thrown by the flash, a realistic person, heat shimmer, budgets on weak phones, signs one can read, `flame render` in under five minutes on four cores.

## Blind tests 20 and 21, 28 December 2026: guns and the car, eighth time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 61 of 100**, **car explosion 59 of 100**. Effects alone 62 and 62, surroundings alone 52 and 45. Offline films, not Roblox. Both makers were cut off by a usage limit: the gun film was finished, the car film was rendered from its maker's last scene without a change, and neither report exists. Both critics like the first half second and dislike how fire and smoke age after it. A painted cloud cannot age, so this time the big fires and clouds were made in another way.

| What got in its way | What Flame does now |
|---|---|
| The fireball turned into leopard spots | `src/flame/boil.py`: burning petrol as a real simulation of hot gas. It catches in 23 places, spreads over the ground, rolls up, and cools from its skin inward; fine folds are noise that the same flow carries along |
| Gun smoke froze and faded | the same solver: a jet that the air stops, rolls up and lifts; it drifts with one wind, in neutral grey |
| Brick dust was a disc that did not begin at the hole | the same solver: a jet out of the hole with a skirt along the wall; it sinks |
| Every hole had the same outline, the heavy one was hardly larger | no two beside each other are alike, the pit is dark under its upper edge, the heavy one is three times the pistol's |
| Brass cases and shards stood on end | what is thin or long comes to rest lying, in the film and in the game (`choreo.settle`) |
| The gas of a muzzle brake was a flat feather | two uneven jets, thrown back, gone sooner |
| The hood hung in the air like a kite | parts fall as fast as things of that size do |
| The wreck was melted clay with full tyres and hovered | less bent, brown black steel, the tyres are gone and it stands on its rims |
| Haze ended in a straight line on the road | a glow near the ground no longer reaches into it |
| The second blast lit nothing, the street showed no mark | a light close to the road, a black fan of soot, petrol that burns on the road |

Not done: shadows thrown by the flash, a realistic person, heat shimmer, budgets on weak phones, dynamite as a simulation (still painted), signs one can read, faster `flame render`.

## Blind tests 22 and 23, 28 December 2026: guns and the car, ninth time

Two new Opus, the same two sentences, the first time with the simulated fire and smoke. Independent critics, from stills: **guns 65 of 100** (its maker said 74), **car explosion 56 of 100** (its maker said 72). Effects alone 66 and 58, surroundings alone 58 and 45. Offline films, not Roblox. Both critics call the late smoke real; what they dislike is the first half second of it, a fireball too smooth, and a wreck like camouflage paint.

| What got in its way | What Flame does now |
|---|---|
| Fresh smoke was a closed ball with ghost rims | a cloud begins with the torn moments of the simulation, small, and shoots out long and thin before it opens; the round fist at its start is not shown |
| The fireball was caramel: smooth lobes of one size with an orange outline, two balls side by side | simulated again with finer folds, less cream, a skin that turns to soot sooner; one body of up to six overlapping ones of every size, two of them low on the road; it ends in lobes and no longer at the straight wall of the simulated box |
| The fronts of the houses stayed orange until the end | the light of a blast is over after a good second, however long the fire boils; fires that go on light only what is near |
| The wreck was pink, grey and brown blotches | soot everywhere, darker steel and rust, ash only on what faces up |
| A blotched ball sat where the front wheel had been | what stood inside a wheel that came off is pressed to a flat disc (`model.hubs`) |
| The second picture of a flash was matte beige | small, orange, brighter than what is behind it |
| A hole in brick glowed like a sticker | dark, without the pale orange rim |
| A heavy hit left nothing on the ground, chips like beads | lumps that tumble down in front of the wall and stay |
| Chips of a hit on a **named** wall stayed in the air | the ground is the ground of the world, wherever something is thrown from |
| `s.change` turned thin smoke into a solid plug | without a value it prints what stands there now |
| `flame kit camera debris` only said that there is no camera | it says what was probably meant, also when other names were right |
| Police lights coloured whole houses | their light is less than half as strong |

Not done: shadows thrown by the flash, a realistic person, heat shimmer, budgets on weak phones, dynamite as a simulation, a car that drives in and brakes, a hand that holds the gun in first person, `flame render` in under five minutes.

## Blind tests 24 and 25, 28 December 2026: guns and the car, tenth time

Two new Opus, the same two sentences. Independent critics, from stills: **guns 56 of 100** (its maker said 72), **car explosion 58 of 100** (its maker said 62). Effects alone 61 and 60, surroundings alone 36 and 43. Offline films, not Roblox. Both critics say that the surroundings hold the total below 70 to 75 however good the fire is: an empty street, and nobody who holds the guns.

| What got in its way | What Flame does now |
|---|---|
| The street of Flame looks like a stage | `s.town(file, length, when, at)`: a whole city out of the buyer's own file, its road at height 0, with the light of the day or the night; a first scene names such a file when it lies in the project |
| Nobody holds the guns | `s.gun` takes guns modelled in gloved hands: length and muzzle come from the gun alone, no second person is added |
| A flash and a blast threw no shadows | the strongest lamp that has `shadows` throws real ones in the film; in Roblox its light has `Shadows` on |
| The gun was seen through its own smoke, lit windows too | the gas of a shot is sorted behind the gun and its flash; denser while it is young |
| From behind the shooter the smoke was a line | a second picture of the same simulated cloud, looked at from its end |
| Late smoke broke into crumbs; the pistol smoked like a rifle | old smoke is wide and soft; half as much for the pistol |
| The heavy flame was switched off after one picture | a last dark red flame inside the smoke |
| A fireball was cut along a slanted line | the body that is turned burns in the air (`fuel-5`); what stands on the road is not turned |
| A pale cream fireball with an even orange rim | more soot on its skin after the first tenth of a second |
| The wreck hovered | it comes to rest on what is left under it, its weight between three points (`model.rests`) |
| Spilt petrol was a row of candles | the flames overlap, stand uneven and sink instead of shrinking |
| Glass was hollow white rectangles | crumbs, that stay on the road |

Not done: damage on the car next to it and on the shops, automatic cameras, budgets on weak phones, dynamite as a simulation, a faster `flame render`.

## Two films of our own, 1 January 2027: a fast PvP move, and guns with a car at night

Not blind tests: films made with the engine to find what it lacks. A new independent critic after every round, from stills. Offline films, not Roblox.

| | Round 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Lightning move for a PvP game (4.5 s) | 66 | 67 | 71 | 66 |
| Rifle, sniper, car explosion in a night city (10 s) | 63 | 64 | 63 | |

Both were stopped there: the score moves as much between two critics as between two rounds. What the critics still miss at night: smoke that is one torn, rising column instead of round balls, fire that lights the road and the walls for as long as it burns, a street that does not end in an empty rectangle.

| What got in its way | What Flame does now |
|---|---|
| A fast combo had to be written by hand | `power.blink`, `power.flurry`, `power.launch`, `power.smash`, poses for kicks and for being hit; one sentence ("he teleports behind him, kicks him up and smashes him down") writes the whole move |
| The one who is smashed down drowned in the light of the blast | `power.finish(body=True)`: the burst stands behind them, the hole stays dark enough, flat rings and cracks are over before one looks into it |
| Bolts and broken lightning ended in straight edges | they run out to a point, in the film and in the Roblox code |
| Bullet holes floated beside and behind a car | `s.surface` finds the sheet metal; a shot that would pass beside sits further in; the holes go when the car is wrecked |
| The fireball was a box beside a grey-green bush | other shapes of the simulation, turned and overlapping; most of its size after four pictures; its light follows it |
| The old smoke stood before the blast | the blast takes it away (`s.burning(..., ends=False)`) |
| Fire went out in the air and came on again | the car burns while it flies |
| Lamps popped on in the first picture | `s.start_film(0.3)` |

Not done: a person behind the gun, damage on the shops, a victim who reads in every picture of a fast fall.
