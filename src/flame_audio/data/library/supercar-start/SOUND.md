# Supercar starts

The starter labours, it catches with a bark, howls once and settles.

**Use it for:** Turning on a fast car: a garage, a getaway, choosing a car in a menu.

**Direction:** The bark is the moment. The idle after it is a promise.

## Why it is built this way

- The starter turns for 0.7 s before it catches. Without the wait it is a switch, not an engine.
- The engine is a real one, driven by numbers: Flame plays its recording at whatever speed the script asks for.

## Mistakes to avoid

- Going straight into the drive. Let it idle for a second.

## Try

- cylinders=8 for a raw one
- cylinders=4, lead=False for an ordinary car
- In a game give the engine "lead": true in sounds/game.json; it brings this start with it

## Layers

- `start/key` at 0.1, -25.0 dB, strike: the key
- `start/starter` at 0.18, -19.0 dB, hiss: the starter motor labours
- `start/turnover` at 0.2, -13.0 dB, engine: it turns over
- `start/lead` at 0.2, 0 dB, real: a real starter turning a big engine over
- `start-engine/body` at 0.86, -14.0 dB, engine: firing order, exhaust and intake
- `start-engine/lead` at 0.86, moving level, revs: a real engine, driven
- `start-engine/pipe` at 0.86, moving level, revs: the exhaust, from right behind it: chest and growl
- `start-catch/crack-1` at 0.88, -14.0 dB, crack: burning fuel in the pipe
- `start-catch/bang-1` at 0.88, -15.0 dB, boom: burning fuel in the pipe
- `start-catch/pipe-1` at 0.88, -23.0 dB, strike: the pipe rings

## Measured

4 s. -14.3 LUFS, moves by 9.4 dB. Balance in dB: sub -9.9, bass -4.3, low mids -3.8, mids -11.2, presence -16, air -27.8.
A listening machine takes it for Vehicle (0.93), Car (0.64), Motor vehicle (road) (0.56), Race car, auto racing (0.30). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
