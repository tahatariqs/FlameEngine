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

- `debris/pieces` at 0.05, -6.0 dB, rubble: landing, bouncing, settling
- `thud` at 0.35, -8.0 dB, strike: the big one
- `thud-2` at 0.95, -12.0 dB, strike: another, farther off

## Measured

3 s. -14.4 LUFS, moves by 10.3 dB. Balance in dB: sub -8, bass -11.5, low mids -6.9, mids -6.2, presence -5.5, air -14.1.
A listening machine takes it for Shuffle (0.46), Crackle (0.32), Fire (0.31), Spray (0.30). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
