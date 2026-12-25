# Teleport

Here, a tuck in the air, there.

**Use it for:** Blink, dash with invulnerability, an enemy that vanishes.

**Direction:** A sound that folds in on itself and pops out again somewhere else.

## Why it is built this way

- The vanish runs backwards into the pop, so the ear follows the player across.
- The pop is small. A teleport is about being quick, not strong.

## Mistakes to avoid

- A long portal sound for a 0.1 s move.

## Try

- mood="dark" for a shadow step
- pan from one side to the other

## Layers

- `blink/snap` at 0.0, -1.0 dB, blink: gone, and here
- `blink/air` at 0.3, -13.0 dB, crack: the air closing
- `air` at 0.05, -13.0 dB, suck: the air closes where you were
- `pop` at 0.31, -10.0 dB, punch: and opens where you are

## Measured

1.2 s. -14.2 LUFS, moves by 18.0 dB. Balance in dB: sub -12.6, bass -11.2, low mids -8.4, mids -2.9, presence -7.7, air -13.6.
A listening machine takes it for Music (0.65), Ding (0.56), Clang (0.18), Sound effect (0.16). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
