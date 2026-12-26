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
- `debris/real` at 0.05, -9.0 dB, real: real ones among them
- `thud` at 0.35, -8.0 dB, strike: the big one
- `thud-2` at 0.95, -12.0 dB, strike: another, farther off

## Measured

3 s. -15.2 LUFS, moves by 16.7 dB. Balance in dB: sub -4.7, bass -3.6, low mids -11.2, mids -11.2, presence -13, air -16.6.
A listening machine takes it for Vehicle (0.71), Crushing (0.58), Glass (0.41), Crackle (0.40). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
