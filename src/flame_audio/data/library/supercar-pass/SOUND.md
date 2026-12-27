# A supercar races past

It climbs from far away, screams beside you, drops in pitch and is gone, with one gear change behind it.

**Use it for:** A car that goes past the camera or the player: a race, a chase, the first shot of a trailer.

**Direction:** The drop is the whole sound. Everything before it only promises it.

## Why it is built this way

- Far away only the low part arrives. The top opens in the last third of a second, and that is what makes it close.
- The next gear goes in just after it has gone by, so the ear follows it down the road.

## Mistakes to avoid

- A steady engine that only gets louder and quieter. That is a fly.

## Try

- speed=30 for a street, 90 for a race track
- near=2 at the kerb, near=15 from a balcony
- cylinders=8 for a raw one

## Layers

- `car-pass-engine/body` at 0.1, -13.0 dB, engine: firing order, exhaust and intake
- `car-pass-engine/lead` at 0.1, moving level, revs: a real engine, driven
- `car-pass-engine/pipe` at 0.1, moving level, revs: the exhaust, from right behind it: chest and growl
- `car-pass-gear/lever` at 3.05, -42.58 dB, strike: the lever
- `car-pass-gear/teeth` at 3.085, -38.97 dB, strike: the gears meet
- `car-pass-gear/thump` at 3.08, -37.91 dB, punch: the push in the back
- `car-pass-gear/lead` at 3.05, -19.58 dB, real: a real one, under full power
- `car-pass-gear/bang` at 3.062, -23.71 dB, real: the next gear goes in with a bang
- `car-pass-gear/crack` at 3.06, -32.69 dB, boom: fuel that burns in the exhaust
- `car-pass-road/tyres` at 0.1, -10.0 dB, rumble: tyres on the road
- `car-pass-road-2/hiss` at 0.1, -15.0 dB, hiss: air and tyres, close
- `car-pass-air/air` at 1.9416, -11.0 dB, whoosh: air torn aside
- `car-pass-air/real` at 1.9416, -15.0 dB, real: a real swing
- `car-pass-air/low` at 1.909, -16.0 dB, whoosh: the bulk behind it

## Measured

5 s. -15.5 LUFS, moves by 23.5 dB. Balance in dB: sub -15.7, bass -13, low mids -3.6, mids -3.2, presence -20.9, air -30.6.
A listening machine takes it for Vehicle (0.89), Car (0.84), Motor vehicle (road) (0.80), Race car, auto racing (0.52). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
