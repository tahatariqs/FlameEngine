# Get in and drive off

Door open, door shut, engine on, two stabs at the throttle, then up through the gears.

**Use it for:** A cutscene or a trailer with a fast car. Take single lines out of it for the game.

**Direction:** Every sound waits for the one before it. The engine gets the last word.

## Why it is built this way

- The first gear climbs for a whole second; every change up after that falls less than the one before. That is what makes it a car and not a siren.
- Nothing plays between the door and the starter: half a second of quiet makes the bark.

## Mistakes to avoid

- Revving all the time. Two stabs are enough.

## Try

- cylinders=8 for a raw one
- speed=[[0, 0], [2, 0.9]] is a panic
- s.skid(9.5, 0.8) if the wheels spin

## Layers

- `car-door/handle` at 0.41, -17.0 dB, click: the handle
- `car-door/latch` at 0.5, -10.0 dB, strike: the latch springs open
- `car-door/panel` at 0.504, -9.0 dB, drop: the door jumps out of its seal
- `car-door/seal` at 0.51, moving level, hiss: rubber letting go
- `car-door/lead` at 0.48, 1.0 dB, real: a real one
- `car-door-2/air` at 1.9, -20.0 dB, whoosh: it swings in
- `car-door-2/panel` at 2.2, -5.0 dB, drop: the door in its seal: heavy, dull, over at once
- `car-door-2/weight` at 2.2, -9.0 dB, sub: what makes it an expensive one
- `car-door-2/latch` at 2.214, -14.0 dB, strike: the latch bites
- `car-door-2/lead` at 2.2, 1.0 dB, real: a real one
- `start/key` at 3.4, -25.0 dB, strike: the key
- `start/starter` at 3.48, -19.0 dB, hiss: the starter motor labours
- `start/turnover` at 3.5, -13.0 dB, engine: it turns over
- `start/lead` at 3.5, 0 dB, real: a real starter turning a big engine over
- `start-engine/body` at 4.16, -12.0 dB, engine: firing order, exhaust and intake
- `start-engine/growl` at 4.16, moving level, osc: the uneven half beat that makes it angry
- `start-engine/lead` at 4.16, moving level, revs: a real engine, driven
- `start-catch/crack-1` at 4.18, -14.0 dB, crack: burning fuel in the pipe
- `start-catch/bang-1` at 4.18, -15.0 dB, boom: burning fuel in the pipe
- `start-catch/pipe-1` at 4.18, -23.0 dB, strike: the pipe rings
- `rev/body` at 6.9, -13.0 dB, engine: firing order, exhaust and intake
- `rev/growl` at 6.9, moving level, osc: the uneven half beat that makes it angry
- `rev/lead` at 6.9, moving level, revs: a real engine, driven
- `car-engine/body` at 9.4, -13.0 dB, engine: firing order, exhaust and intake
- `car-engine/growl` at 9.4, moving level, osc: the uneven half beat that makes it angry
- `car-engine/lead` at 9.4, moving level, revs: a real engine, driven
- `car-gear/lever` at 10.6, -27.0 dB, strike: the lever
- `car-gear/teeth` at 10.635, -23.0 dB, strike: the gears meet
- `car-gear/thump` at 10.63, -22.0 dB, punch: the push in the back
- `car-gear/lead` at 10.6, -4.0 dB, real: a real one, under full power
- `car-gear/crack` at 10.61, -15.0 dB, boom: fuel that burns in the exhaust
- `car-gear-2/lever` at 11.91, -27.0 dB, strike: the lever
- `car-gear-2/teeth` at 11.945, -23.0 dB, strike: the gears meet
- `car-gear-2/thump` at 11.94, -22.0 dB, punch: the push in the back
- `car-gear-2/lead` at 11.91, -4.0 dB, real: a real one, under full power
- `car-gear-2/crack` at 11.92, -15.0 dB, boom: fuel that burns in the exhaust
- `car-gear-3/lever` at 13.42, -27.0 dB, strike: the lever
- `car-gear-3/teeth` at 13.455, -23.0 dB, strike: the gears meet
- `car-gear-3/thump` at 13.45, -22.0 dB, punch: the push in the back
- `car-gear-3/lead` at 13.42, -4.0 dB, real: a real one, under full power
- `car-gear-3/crack` at 13.43, -15.0 dB, boom: fuel that burns in the exhaust
- `car-gear-4/lever` at 15.03, -27.0 dB, strike: the lever
- `car-gear-4/teeth` at 15.065, -23.0 dB, strike: the gears meet
- `car-gear-4/thump` at 15.06, -22.0 dB, punch: the push in the back
- `car-gear-4/lead` at 15.03, -4.0 dB, real: a real one, under full power
- `car-gear-4/crack` at 15.04, -15.0 dB, boom: fuel that burns in the exhaust
- `car-gear-5/lever` at 16.94, -23.0 dB, strike: the lever
- `car-gear-5/teeth` at 16.975, -19.0 dB, strike: the gears meet
- `car-gear-5/thump` at 16.97, -18.0 dB, punch: the push in the back
- `car-air/rush` at 9.4, moving level, wind: air over the body

## Measured

17 s. -14.1 LUFS, moves by 25.6 dB. Balance in dB: sub -13.6, bass -6.8, low mids -3.7, mids -5.9, presence -12, air -22.6.
A listening machine takes it for Vehicle (0.99), Car (0.98), Motor vehicle (road) (0.97), Race car, auto racing (0.82). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
