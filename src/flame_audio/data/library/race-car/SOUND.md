# Race car

Off the line, up through the gears, a drift, a bang from the exhaust, then the nitro lights.

**Use it for:** Racing games and car clips; take single lines out of it for single sounds.

**Direction:** The engine tells the story and never stands still. Everything else happens in the gaps it leaves.

## Why it is built this way

- Each gear change is a hole of a tenth of a second. Without it the car is a siren.
- The tyres scream only while the driver is off the gas, so both can be heard.
- The nitro is the one big moment. The exhaust bangs before it are small on purpose.

## Mistakes to avoid

- Holding one speed for seconds. Anything steady turns into a lorry, or a boat.
- Tyres all the time.

## Try

- cylinders=8, size=1.8 for a muscle car
- redline=12000, size=0.4, turbo=0 for a motorbike
- In a game use an engine in sounds/game.json instead: it follows the real car

## Layers

- `car-engine/body` at 0.0, moving level, engine: firing order, exhaust and intake
- `car-engine/note` at 0.0, moving level, osc: the note of the exhaust, clear on a phone
- `car-engine/growl` at 0.0, moving level, osc: the uneven half beat that makes it angry
- `car-engine/turbo` at 0.0, moving level, osc: the turbo whistles under load
- `car-gear/lever` at 0.6, moving level, strike: the lever
- `car-gear/teeth` at 0.635, moving level, strike: the gears meet
- `car-gear/thump` at 0.63, moving level, punch: the push in the back
- `car-gear/breath` at 0.65, moving level, hiss: the turbo lets its pressure go: psshh-tu-tu-tu
- `car-gear-2/lever` at 1.26, moving level, strike: the lever
- `car-gear-2/teeth` at 1.295, moving level, strike: the gears meet
- `car-gear-2/thump` at 1.29, moving level, punch: the push in the back
- `car-gear-2/breath` at 1.31, moving level, hiss: the turbo lets its pressure go: psshh-tu-tu-tu
- `car-gear-3/lever` at 2.32, moving level, strike: the lever
- `car-gear-3/teeth` at 2.355, moving level, strike: the gears meet
- `car-gear-3/thump` at 2.35, moving level, punch: the push in the back
- `car-gear-3/breath` at 2.37, moving level, hiss: the turbo lets its pressure go: psshh-tu-tu-tu
- `car-gear-4/lever` at 3.48, moving level, strike: the lever
- `car-gear-4/teeth` at 3.515, moving level, strike: the gears meet
- `car-gear-4/thump` at 3.51, moving level, punch: the push in the back
- `car-gear-4/breath` at 3.53, moving level, hiss: the turbo lets its pressure go: psshh-tu-tu-tu
- `car-gear-5/lever` at 4.24, moving level, strike: the lever
- `car-gear-5/teeth` at 4.275, moving level, strike: the gears meet
- `car-gear-5/thump` at 4.27, moving level, punch: the push in the back
- `car-gear-6/lever` at 6.3, moving level, strike: the lever
- `car-gear-6/teeth` at 6.335, moving level, strike: the gears meet
- `car-gear-6/thump` at 6.33, moving level, punch: the push in the back
- `car-gear-6/breath` at 6.35, moving level, hiss: the turbo lets its pressure go: psshh-tu-tu-tu
- `car-air/rush` at 0.0, moving level, wind: air over the body
- `skid/squeal` at drift, -13.0 dB, hiss: a narrow scream pushed into overload, so it tears like rubber instead of singing
- `skid/left` at drift, -16.0 dB, hiss: a narrow scream pushed into overload, so it tears like rubber instead of singing
- `skid/right` at drift, -18.0 dB, hiss: a narrow scream pushed into overload, so it tears like rubber instead of singing
- `skid/tear` at drift, -14.0 dB, hiss: smoke and grit
- `skid/rubber` at drift, -17.0 dB, scrape: tread dragging
- `backfire/crack-1` at drift+0.05, -10.0 dB, crack: burning fuel in the pipe
- `backfire/bang-1` at drift+0.05, -11.0 dB, boom: burning fuel in the pipe
- `backfire/pipe-1` at drift+0.05, -19.0 dB, strike: the pipe rings
- `backfire/crack-2` at drift+0.14, -13.0 dB, crack: burning fuel in the pipe
- `backfire/bang-2` at drift+0.14, -14.0 dB, boom: burning fuel in the pipe
- `backfire/pipe-2` at drift+0.14, -22.0 dB, strike: the pipe rings
- `backfire/crack-3` at drift+0.28, -16.0 dB, crack: burning fuel in the pipe
- `backfire/bang-3` at drift+0.28, -17.0 dB, boom: burning fuel in the pipe
- `backfire/pipe-3` at drift+0.28, -25.0 dB, strike: the pipe rings
- `nitro/gulp` at nitro-0.22, -6.0 dB, suck: the pipe draws in
- `nitro/kick` at nitro, 1.0 dB, boom: it lights
- `nitro/snap` at nitro, -4.0 dB, crack: the first spark
- `nitro/weight` at nitro, -3.0 dB, sub: pushed into the seat
- `nitro/flame` at nitro, -10.0 dB, fire: the flame
- `nitro/rush` at nitro, -3.0 dB, hiss: gas rushing out
- `nitro/howl` at nitro, -7.0 dB, osc: the climb you feel in the stomach
- `whoosh/air` at 6.8737, -6.0 dB, whoosh: air torn aside
- `whoosh/real` at 6.8737, -10.0 dB, real: a real swing
- `whoosh/low` at 6.844, -11.0 dB, whoosh: the bulk behind it

## Measured

8 s. -15.4 LUFS, moves by 11.6 dB. Balance in dB: sub -9.8, bass -7.6, low mids -3.7, mids -6.3, presence -13.2, air -20.6.
A listening machine takes it for Vehicle (0.93), Car (0.80), Motor vehicle (road) (0.76), Tire squeal (0.35). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
