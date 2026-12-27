# Get in and drive off

Door open, door shut, engine on, two stabs at the throttle, up through the gears, off the gas with a crackle, and on again.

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
- s.skid(9.5, 0.8, lead=True) for a longer wheelspin
- pops=0 if it must stay polite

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
- `start-engine/body` at 4.16, -14.0 dB, engine: firing order, exhaust and intake
- `start-engine/lead` at 4.16, moving level, revs: a real engine, driven
- `start-engine/pipe` at 4.16, moving level, revs: the exhaust, from right behind it: chest and growl
- `start-catch/crack-1` at 4.18, -14.0 dB, crack: burning fuel in the pipe
- `start-catch/bang-1` at 4.18, -15.0 dB, boom: burning fuel in the pipe
- `start-catch/pipe-1` at 4.18, -23.0 dB, strike: the pipe rings
- `rev/body` at 6.9, -15.0 dB, engine: firing order, exhaust and intake
- `rev/lead` at 6.9, moving level, revs: a real engine, driven
- `rev/pipe` at 6.9, moving level, revs: the exhaust, from right behind it: chest and growl
- `rev-crackle/pops` at 7.325, moving level, real: fuel going off in the pipe
- `rev-crackle/bang` at 7.375, -11.0 dB, real: one of them is a real bang
- `rev-crackle-2/pops` at 8.15, moving level, real: fuel going off in the pipe
- `rev-crackle-2/bang` at 8.2, -11.0 dB, real: one of them is a real bang
- `car-engine/body` at 9.4, moving level, engine: firing order, exhaust and intake
- `car-engine/lead` at 9.4, moving level, revs: a real engine, driven
- `car-engine/pipe` at 9.4, moving level, revs: the exhaust, from right behind it: chest and growl
- `car-gear/lever` at 10.5, -27.0 dB, strike: the lever
- `car-gear/teeth` at 10.535, -23.0 dB, strike: the gears meet
- `car-gear/thump` at 10.53, -22.0 dB, punch: the push in the back
- `car-gear/lead` at 10.5, -4.0 dB, real: a real one, under full power
- `car-gear/bang` at 10.512, -8.0 dB, real: the next gear goes in with a bang
- `car-gear/crack` at 10.51, -17.0 dB, boom: fuel that burns in the exhaust
- `car-gear-2/lever` at 11.81, -27.0 dB, strike: the lever
- `car-gear-2/teeth` at 11.845, -23.0 dB, strike: the gears meet
- `car-gear-2/thump` at 11.84, -22.0 dB, punch: the push in the back
- `car-gear-2/lead` at 11.81, -4.0 dB, real: a real one, under full power
- `car-gear-2/bang` at 11.822, -8.0 dB, real: the next gear goes in with a bang
- `car-gear-2/crack` at 11.82, -17.0 dB, boom: fuel that burns in the exhaust
- `car-gear-3/lever` at 13.92, -27.0 dB, strike: the lever
- `car-gear-3/teeth` at 13.955, -23.0 dB, strike: the gears meet
- `car-gear-3/thump` at 13.95, -22.0 dB, punch: the push in the back
- `car-gear-3/lead` at 13.92, -4.0 dB, real: a real one, under full power
- `car-gear-3/bang` at 13.932, -8.0 dB, real: the next gear goes in with a bang
- `car-gear-3/crack` at 13.93, -17.0 dB, boom: fuel that burns in the exhaust
- `car-gear-4/lever` at 17.23, -23.0 dB, strike: the lever
- `car-gear-4/teeth` at 17.265, -19.0 dB, strike: the gears meet
- `car-gear-4/thump` at 17.26, -18.0 dB, punch: the push in the back
- `car-gear-5/lever` at 19.64, -27.0 dB, strike: the lever
- `car-gear-5/teeth` at 19.675, -23.0 dB, strike: the gears meet
- `car-gear-5/thump` at 19.67, -22.0 dB, punch: the push in the back
- `car-gear-5/lead` at 19.64, -4.0 dB, real: a real one, under full power
- `car-gear-5/bang` at 19.652, -8.0 dB, real: the next gear goes in with a bang
- `car-gear-5/crack` at 19.65, -17.0 dB, boom: fuel that burns in the exhaust
- `car-running/gears` at 9.4, moving level, osc: the gearbox whines with the wheels, not with the engine
- `car-running/tyres` at 9.4, moving level, rumble: tyres on the road, more with every step of speed
- `car-running/spin` at 9.75, moving level, real: the back tyres let go for a moment
- `car-air/rush` at 9.4, moving level, wind: air over the body

## Measured

21.5 s. -14.1 LUFS, moves by 14.6 dB. Balance in dB: sub -11, bass -6.1, low mids -4.1, mids -6.5, presence -12.7, air -23.1.
A listening machine takes it for Vehicle (0.98), Car (0.95), Motor vehicle (road) (0.94), Race car, auto racing (0.76). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
