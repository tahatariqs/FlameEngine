# Directing: what every beat needs

Times are for a 5 to 8 second move. Write the beats as markers (`hit = s.mark("hit", 2.35)`) and hang everything on them, so you can retime the whole move by changing one number.

## The five beats

**1. Opening, 0.3 to 0.8 s.** One small precise thing in a big dark world: a spark in the hand, a glowing line, a ring on the floor, someone lifted off their feet. Start on something already happening; an empty first half second loses people.
`power.charge`, `star`, `pull`, `threads`, `light_ribbons`, `floaters`, a `rift` that opens, a hand pose reached with `back-out`.

**2. Build, 1 to 3 s.** It grows in steps, not in one slope. Each step is bigger, brighter and faster than the last, and something new joins: first the shape, then lightning, then stones lifting, then the second colour. The camera creeps closer or circles.
`power.cut` (each sooner after the last), `web`, `swarm`, `seal`, `whirl`, `helix`, `bolts`, `black_hole`, `veil`, `crystal`, `creature`, `roots`, `shake` that rises from 0.1 to 0.5.

**3. The quiet breath, 0.2 to 0.4 s.** Everything is sucked into one point. `dim`, one `star`, almost no movement, the camera holds. This is what makes the hit big. Without it the loudest explosion is only noise.

**4. The hit, within 0.25 s.** In this order, a frame or two apart:
`ink_frame(hit, where)` (or `impact_frame(hit, .08)`) → `flash` → `power.finish` / `screen_cut` / `blast` / `feathers` / `explosion` / `cleave` → `rays`, `star` → `debris_storm(..., lens=camera place)`, `upheaval`, `crater_pit` → `ring` ×2 in two colours → `veins` in the second colour. With `shake` 1.2 to 2.2 and `punch`. `power.finish` already brings the frame, the cuts, the burst, the ring, the crater and the shake; add only what is special to this move. Cut the camera one frame after the impact frame to a wider, lower shot.
A second, smaller hit 0.3 to 0.5 s later makes it feel twice as heavy.
**The last blow is the biggest picture of the whole film.** If a build shot fills more of the screen than the hit, the film feels like it ends early. Hold the hit shot at 50 to 60 degrees and stand close enough that the burst leaves the picture on at least two sides; a hit seen small in the middle of a wide night is the most common reason for a middling score.

**The hit is a close shot first, a wide one second.** The most common note of every critic: the blow lands, and the one it lands on is a speck behind a flash. `end = s.hit_shot(hit, "target")` cuts to them from the side, half the picture high, lit, with the blow coming in from the edge; cut to the wide view at `end`, and let the big burst (`power.finish`) come there, 0.2 to 0.9 s after the contact. 

**A blow that throws somebody is one long shot, not a cut.** `power.send_flying("target", hit)` folds them round the blow and tears them away, and `seen = s.flying_shot("target", hit, lead=0.4)` films it: square to the line of the blow, so that everybody sees it touch them, then running after them while they shoot across the picture, crash, bounce and skid. The wide view or `s.last_look` starts at `seen`. The best picture after it: `s.beaten_shot(seen, "target")`, the camera rises over the fallen one, and the crater and the winner stand behind them; half a second is enough. Then 0.7 s of the winner's face and stop: every critic takes points off for a second in which somebody only stands there. Never cut away in the first second after a big hit.

**A hit is felt only if it touches.** The person who owns this engine said of an early film: "It doesn't feel like the character got hit, it feels like he got pushed. He's getting off the ground before the thing comes to him, and when it comes it is a couple of meters away." So, for every blow, fist, blade, ball or beam:

1. **Nobody does anything before it touches them.** Feet on the ground. They may see it and throw up their arms (`"guard"`), nothing more. No light, star or pull at their place before the hit.
2. **It really arrives.** Its edge is on their body in the picture of the hit, not its middle 5 studs away. `power.ball(..., who="target", press=0.13)` works that out; for things of your own, look at that one picture from the side.
3. **Snap, hold, torn away.** In one picture the body is a C round the blow: hips and back driven out, head, arms and feet left behind. Then everything stands still for 0.1 to 0.15 s (`press=0.13`, the same number for the ball and `send_flying`). Then they are gone, faster than the eye can follow.
4. **They stay a sharp, dark shape before the light.** Never lost for more than two pictures, never hanging in the middle of the picture: they cross it.
5. Check it with `flame look <id> --times hit-0.07,hit-0.03,hit,hit+0.03,hit+0.07,hit+0.13,hit+0.17,hit+0.2,hit+0.3`. The critic gets every single picture of it too.

Use it for every ball, beam, blast and punch that does not cut them in two (`power.sever`) or eat them (`power.unmake`).

`flame make` measures how large they are at the hit and says so when it is under a third of the picture.

**The verb gets its own shot.** Between the breath and the end, the thing they asked for (caught, dragged under, frozen, swallowed, cut in two) is seen happening for 0.5 to 2 s, close, from the side or from above, with nothing in front of it. Blocks that are a whole verb: `wrap(crush=)`, `giant_hand`, `drag_under`, `encase(until=)`, `power.unmake`, `shaft` with a rising `move`, `great_wave(breaks=)`, `cleave`, a `creature` whose jaws close on the hit.

**5. What is left, 1.5 to 3 s.** Things keep coming down while the light cools: `embers`, `mist` in the second colour, `floaters` that drop, `scar`, `pool`. A new view is worth more than the same view longer: `s.last_face(hit + 1.0, where)` (with the pose `"turn-away"` in `act` just before it) stands low before the face of the one who did it, and all of it burns behind them; `s.last_look(hit + 1.5, where, size)` cuts high and looks down into the crater (molten for fire, a moving lake for blood, water and shadow, a crown of crystals for ice); or sink low behind the caster when something still stands in the sky. The film stops at `s.end_film(t)`, before things fade out for the game. End on a picture worth pausing on, not on black.

**How things leave.** Nothing just gets see-through. Ice melts and shrinks, stone sinks or shrinks, liquid runs out and is drawn up, smoke thins and drifts; only threads and light may fade. Flying pieces go outward in one arc and never stop in the air. No flat crack, glow or scorch lies over an open crater. The blocks do all of this by themselves: do not write a fade over them.

## Where the camera stands

Learned from critics who looked at finished films frame by frame. Numbers are studs from the victim, who stands at `(X, 0, Z)`.

- **Huge is only huge beside somebody small.** Put the camera at `(X + 5, 2, Z + 12)`, look up past the victim, and let the sun, the eye or the wave behind them leave the picture at the top. 0.4 to 0.6 s of this right before the hit is worth more than doubling its size.
- **What falls or dives is seen from the side**, low, 20 to 27 studs away, victim at the bottom, so that the way down crosses the picture. From the front its own body hides its face.
- **What bites:** `s.bite` and `s.bite_shot` do all of it. By hand: it is seen from the side of the open mouth. Move the end of a creature's path until its victim stands between the jaws (try 4 studs either way and look), let the head wait above them for a quarter of a second with the mouth open, then shut it in two frames.
- **A thing that wraps somebody must differ from what holds it.** A red bundle in a red web is a knot; the pale silk of `cocoon` in a red web is a cocoon. Threads in front of it: as few as you can.
- **What goes down into the ground is seen from above** (`(X - 4, 13, Z + 8)`), after one shot at the rim with their face in it.
- **A cut through something big: show the cut, then wait 0.5 s**, sun or body sliding apart in the dark, and only then let it explode. If both come at once, nobody has seen a cut.
- **Show who does it.** Just before the crush, the snap or the slam, 0.3 s of their hands and face; at the slam a low shot in which the fists meet the floor.
- **Several victims: one shot each**, 0.25 s, the blows running from one to the next, then the wide one with everything.
- **The aftermath from high up** keeps the caster whole in the picture. Nothing new grows after the end.
- **Show what became of them.** The one who was hit is seen once more: falling in two, landing, gone into petals, two hands on the rim. A victim who is simply not there any more reads as a mistake. `power.send_flying` lets them land in plain sight. `s.left_behind("target", hit + 0.5)` drops their crown, horn or blade before the winner's feet: with `s.last_face` that is an ending.
- **End on a face or on a place that has changed, within 2 to 2.5 s of the hit.** Every film whose last second was only smoke, a wide view of rubble or a back lost a point for it. Hero turned away, face lit, the wreck large behind them, 1.1 s, stop.
- **Hold the bite.** When jaws, a fist, ice, a web or a gate closes on somebody, stay close for 0.3 to 0.5 s with the victim lit and in the gap, *then* the impact frame. A cut away on the same frame hides the only thing they asked for.
  Numbers that worked: a dragon's jaws are wide open at `hit - 0.30`, shut round them at `hit - 0.20`, the head then nearly still (4 studs in 0.25 s) with an arm sticking out between the teeth, and only at `hit` does it dive and the ground burst. An eye or a gate that swallows somebody: `rift(..., close=0.5)`, the camera 20 studs from them and drifting back, so that the lids come together over them; they vanish 0.05 s before it is shut.
- **Cut in two: both halves land before anything else happens.** `power.sever(who, hit - 0.6, 0.6, eye=<your camera>)`, camera square to them at 10 studs, 1.2 s without petals, smoke or flash in front. The great burst comes after that, and behind them.
- **The victim's face at the blow, and the doer behind them.** Stand on the side the victim looks to, 10 to 13 studs away, so that the picture holds their face, the wound and, small behind them, the one who did it. Eight critics in a row marked down kills seen from behind.
- **Cause and effect in one shot.** The wave, the jaws or the fist arrives, lands and throws them in the same shot; cut 0.25 s after the hit, never on it. A `s.liquid(hit - 0.02, feet, "crown", 17)` on the spot shows that water landed.
- **What a blow breaks must stand until the blow.** Ice melts by itself at the end of its time. For a last great shatter: `s.crystal(..., end="shatter")` and `s.crystals(..., end="shatter")`, their time ending exactly at the hit.
- **The swing before the cut.** 0.15 s of the blade coming down with a small `power.cut` leaving it, then the picture of the one who is hit.
- **People who break, break in their own colours.** Ice, stone and glass shards alone say that a rock broke: add `s.debris(t, place, 26, colors=[their shirt, their skin, their hair])`.
- **Fear is half the picture.** One close shot of the victim's face just before the blow (`s.react(..., (t, "struggle", "ease-in-out", "wide"))`: the fourth item of a pose is another face), 0.3 s, nothing in front of it.
- **The first half second holds both sides**: one small precise thing, or the wide shot of one against three. Never a sleeve or a fist against the lens.
- **A place that has changed**: the caster small in front of a huge crater, a cut sun, a frozen crown. Two seconds of that is enough; four seconds of embers is where people stop watching.

## Movement

- `s.shot(t, eye, look, fov, roll, ease)`: the ease is how that shot is *reached*. Same for the third item of an `act` pose. In raw layer keys the ease belongs to the segment that *leaves* the key.
- A shot every 0.6 to 1.2 s. Never hold a locked camera longer than 0.4 s except in the quiet breath. Roll 3 to 8 degrees in the build, and flip it at the hit.
- Overshoot: grow to 115 %, settle to 100 %. `back-out` for things that snap open, `elastic-out` for things that ring, `expo-out` for things that explode, `ease-in` or `back-in` for things that charge.
- Speed up repeats: turns at 0.5, 0.35, 0.25, 0.17, 0.12 s; never the same gap twice.
- Offset everything by 0.02 to 0.1 s. Nothing starts on the same frame except the hit.
- Bodies: anticipation the other way first, then the strike in 0.08 to 0.12 s, then follow-through with waist and neck late. Raise hips off the ground when power peaks. In `s.act` the poses `slash`, `slam`, `thrust` and `push` land exactly on the time you give them: put the pose and its effect on the same number, and the wind-up pose 0.1 to 0.4 s before it. Kicks: `chamber` (the knee comes up), then `kick` or `kick-up`; film them from the side of the left leg, or the other arm hides the foot. Whoever is hit: `reel-left`, `reel-right`, `reel-back`, `doubled`, another one each blow.
- **No two cuts of a run alike.** Each way of the sword has its own pose to come from: `wind-up` → `slash`, `backhand` → `slash-back`, `raise` → `slash-down`, `low` → `slash-up`. Chain them in that order and one blow flows into the next. The blade of `s.sword` throws its fire along every one of them.

## Picture

- Never put the camera in one line with the caster and the target: their back would hide the hit. One at the left third, the other at the right.
- Caster small in a lower corner, effect huge, camera low (2.5 to 5 studs) looking slightly up. Wide lens, 55 to 65.
- **The beast and its sky need two colours.** A violet beast before a violet night cannot be seen: `s.sky` in a colour the power does not have.
- Three depths: something passing close to the camera, the action, something far (mist, seal, moon, arches).
- Dark world, bright effect. Dress everybody who is seen: `s.look_of(outfit="swordsman", color=…, accent=…, hair=…)` and `s.victim(…, outfit="demon")` give a real blocky avatar with a classic shirt and pants, a flat face that follows what they do, hair and accessories. A body without an outfit looks unfinished and spoils the best effect, and so does one you build out of bare blocks. If the person has Roblox hair as a model file or classic face and clothing pictures, `flame wear` puts the real ones on. Then a rim light (`s.portrait`), so they stand out from the dark.
- For a crater the camera must end at least a third of its width up, or its layers stay hidden.
- Light the face in every close shot: `s.portrait(at, seconds, who, color=...)`.
- White is for the hottest 5 to 10 % of the picture. Big flashes last 2 to 4 frames.

## Checking yourself

Look at the strips and ask: Where is the quiet? Which frame would be the thumbnail? What is the biggest thing in it, and does it leave the picture? What moves in *every* row? Which half second would you skip? Fix that half second first.

`flame watch` prints movement, glow, lit and vivid numbers. Strong finished moves here measure movement 9 to 18, glowing 5 to 25 %, lit 30 to 80 %. Numbers find problems; your eyes judge.
