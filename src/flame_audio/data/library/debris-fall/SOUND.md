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
- `debris/real` at 0.05, moving level, real: real ones among them
- `thud` at 0.35, -8.0 dB, strike: the big one
- `thud-2` at 0.95, -12.0 dB, strike: another, farther off

## Measured

3 s. -17.0 LUFS, moves by 18.1 dB. Balance in dB: sub -8.9, bass -5.5, low mids -8, mids -7.1, presence -7.7, air -11.9.
A listening machine takes it for Fireworks (1.00), Explosion (0.99), Firecracker (0.78), Crackle (0.68). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
