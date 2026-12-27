# Falling debris

What a blast threw up, coming down again.

**Use it for:** A second after any explosion, crater or slam.

**Direction:** Big ones first, small ones long after, never in step.

## Why it is built this way

- It is a separate sound so the game can place it where the pieces land, and when.

## Mistakes to avoid

- Playing it together with the blast: nobody hears it.

## Try

- material="metal" for a car
- farther=0.5

## Layers

- `debris/pieces` at 0.05, -12.0 dB, rubble: landing, bouncing, settling
- `debris/real` at 0.05, moving level, real: real stones coming down
- `thud` at 0.35, -8.0 dB, strike: the big one
- `thud-2` at 0.95, -12.0 dB, strike: another, farther off

## Measured

3 s. -16.9 LUFS, moves by 14.0 dB. Balance in dB: sub -11.6, bass -8.4, low mids -9.8, mids -8.5, presence -4.8, air -6.8.
A listening machine takes it for Crack (0.87), Breaking (0.85), Coin (dropping) (0.83), Shatter (0.78). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
