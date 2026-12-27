# Car door

Handle, latch, the seal lets go; then it falls shut, heavy and dull.

**Use it for:** Getting in and out of a car. Two files: take one line each.

**Direction:** An expensive door is dull and over at once. A cheap one rattles.

## Why it is built this way

- `at` is when the latch goes, so put it on the frame where the door starts to move, and for closing on the frame where it meets the car.
- A real door in front, a made thud under it for the weight.

## Mistakes to avoid

- A ringing metal bang. That is a bin, or a car from 1970: size=0.7 if you want that one.

## Try

- size=1.8 for a heavy limousine or an armoured van
- gain=-6 on the closing one for a thief

## Layers

- `car-door/handle` at 0.21, -17.0 dB, click: the handle
- `car-door/latch` at 0.3, -10.0 dB, strike: the latch springs open
- `car-door/panel` at 0.304, -9.0 dB, drop: the door jumps out of its seal
- `car-door/seal` at 0.31, moving level, hiss: rubber letting go
- `car-door/lead` at 0.28, 1.0 dB, real: a real one
- `car-door-2/air` at 1.3, -20.0 dB, whoosh: it swings in
- `car-door-2/panel` at 1.6, -5.0 dB, drop: the door in its seal: heavy, dull, over at once
- `car-door-2/weight` at 1.6, -9.0 dB, sub: what makes it an expensive one
- `car-door-2/latch` at 1.614, -14.0 dB, strike: the latch bites
- `car-door-2/lead` at 1.6, 1.0 dB, real: a real one

## Measured

2.6 s. -16.2 LUFS, moves by 43.1 dB. Balance in dB: sub -12.7, bass -3.4, low mids -5.6, mids -8, presence -13, air -21.7.
A listening machine takes it for Door (0.61), Sliding door (0.53), Cupboard open or close (0.44), Speech (0.42). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
