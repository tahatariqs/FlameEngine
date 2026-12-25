# Car crash

Tyres scream, two tons stop, sheet metal folds, the windows go, and one hubcap takes its time.

**Use it for:** Crashes, wrecks, something heavy made of metal and glass that breaks.

**Direction:** The scream before it is half of the crash. Then everything at once, then small parts, further and further apart.

## Why it is built this way

- The metal folds twice, 0.13 s apart. One bang is a drum, two are an accident.
- Nothing in the sheet metal is allowed to ring; only the frame does, quietly.
- The last part rolls out alone. That is when it gets quiet enough to be shocking.

## Mistakes to avoid

- An explosion in every crash. Keep fire for the total wreck.
- No tyres before it: then it comes from nowhere.

## Try

- size=5 and s.explosion half a second later for a wreck
- glass=False, size=1 for a bump

## Layers

- `skid/squeal` at 0.15, -14.0 dB, hiss: a narrow scream pushed into overload, so it tears like rubber instead of singing
- `skid/left` at 0.15, -17.0 dB, hiss: a narrow scream pushed into overload, so it tears like rubber instead of singing
- `skid/right` at 0.15, -19.0 dB, hiss: a narrow scream pushed into overload, so it tears like rubber instead of singing
- `skid/tear` at 0.15, -15.0 dB, hiss: smoke and grit
- `skid/rubber` at 0.15, -18.0 dB, scrape: tread dragging
- `crash/snap` at crash, -4.0 dB, crack: the first instant
- `crash/body` at crash, -5.0 dB, boom: two tons stop
- `crash/weight` at crash, -7.0 dB, sub: in the chest
- `crash/ring` at crash, -10.0 dB, strike: the frame
- `crash/panel-1` at crash, -3.0 dB, strike: a panel takes the hit
- `crash/crumple-1` at crash, moving level, hiss: and folds in jerks
- `crash/panel-2` at crash+0.13, -6.0 dB, strike: a panel takes the hit
- `crash/crumple-2` at crash+0.13, moving level, hiss: and folds in jerks
- `crash/glass` at crash+0.04, 0 dB, shatter: the windows
- `crash/parts` at crash+0.22, -7.0 dB, rubble: parts on the road
- `grind/metal` at crash+0.35, -15.0 dB, scrape: metal giving way
- `grind/shriek` at crash+0.35, -19.0 dB, hiss: its cry
- `grind/sparks` at crash+0.35, -24.0 dB, arc: sparks
- `grind/rattle` at crash+0.35, -24.0 dB, rubble: everything loose
- `hubcap` at crash+1.5, -17.0 dB, strike: a hubcap lands
- `hubcap/rolls` at crash+1.65, moving level, roll: and rolls away

## Measured

4.2 s. -15.2 LUFS, moves by 42.5 dB. Balance in dB: sub -16.3, bass -7.8, low mids -5.9, mids -4.9, presence -8, air -12.
A listening machine takes it for Explosion (0.85), Burst, pop (0.57), Fireworks (0.55), Firecracker (0.41). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
