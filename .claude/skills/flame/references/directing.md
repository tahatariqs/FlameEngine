# Directing: what every beat needs

Times are for a 5 to 8 second move. Write the beats as markers (`hit = s.mark("hit", 2.35)`) and hang everything on them, so you can retime the whole move by changing one number.

## The five beats

**1. Opening, 0.3 to 0.8 s.** One small precise thing in a big dark world: a spark in the hand, a glowing line, a ring on the floor, someone lifted off their feet. Start on something already happening; an empty first half second loses people.
`star`, `pull`, `threads`, `glow`, `floaters`, a hand pose reached with `back-out`.

**2. Build, 1 to 3 s.** It grows in steps, not in one slope. Each step is bigger, brighter and faster than the last, and something new joins: first the shape, then lightning, then stones lifting, then the second colour. The camera creeps closer or circles.
`seal`, `whirl`, `helix`, `bolts`, `black_hole`, `veil`, `crystal`, `creature`, `shake` that rises from 0.1 to 0.5.

**3. The quiet breath, 0.2 to 0.4 s.** Everything is sucked into one point. `dim`, one `star`, almost no movement, the camera holds. This is what makes the hit big. Without it the loudest explosion is only noise.

**4. The hit, within 0.25 s.** In this order, a frame or two apart:
`impact_frame(hit, .08)` → `flash` → `blast` / `feathers` / `fireball` / `cleave` → `rays`, `star` → `debris_storm(..., lens=camera place)`, `upheaval`, `crater_pit` → `ring` ×2 in two colours → `veins` in the second colour. With `shake` 1.2 to 2.2 and `punch`. Cut the camera one frame after the impact frame to a wider, lower shot.
A second, smaller hit 0.3 to 0.5 s later makes it feel twice as heavy.

**5. What is left, 1.5 to 3 s.** Things keep coming down while the light cools: `embers`, `mist` in the second colour, `floaters` that drop, `scar`, `pool`. The camera draws back or rises to show the crater. End on a picture worth pausing on, not on black.

## Movement

- `s.shot(t, eye, look, fov, roll, ease)`: the ease is how that shot is *reached*. Same for the third item of an `act` pose. In raw layer keys the ease belongs to the segment that *leaves* the key.
- A shot every 0.6 to 1.2 s. Never hold a locked camera longer than 0.4 s except in the quiet breath. Roll 3 to 8 degrees in the build, and flip it at the hit.
- Overshoot: grow to 115 %, settle to 100 %. `back-out` for things that snap open, `elastic-out` for things that ring, `expo-out` for things that explode, `ease-in` or `back-in` for things that charge.
- Speed up repeats: turns at 0.5, 0.35, 0.25, 0.17, 0.12 s; never the same gap twice.
- Offset everything by 0.02 to 0.1 s. Nothing starts on the same frame except the hit.
- Bodies: anticipation the other way first, then the strike in 0.08 to 0.12 s, then follow-through with waist and neck late. Raise hips off the ground when power peaks.

## Picture

- Caster small in a lower corner, effect huge, camera low (2.5 to 5 studs) looking slightly up. Wide lens, 55 to 65.
- Three depths: something passing close to the camera, the action, something far (mist, seal, moon, arches).
- Dark world, bright effect. Give people a dark outfit with glowing hands (`look_of`) and a rim light, so they read as silhouettes against the light.
- For a crater the camera must end at least a third of its width up, or its layers stay hidden.
- White is for the hottest 5 to 10 % of the picture. Big flashes last 2 to 4 frames.

## Checking yourself

Look at the strips and ask: Where is the quiet? Which frame would be the thumbnail? What is the biggest thing in it, and does it leave the picture? What moves in *every* row? Which half second would you skip? Fix that half second first.

`flame watch` prints movement, glow, lit and vivid numbers. Strong finished moves here measure movement 9 to 18, glowing 5 to 25 %, lit 30 to 80 %. Numbers find problems; your eyes judge.
