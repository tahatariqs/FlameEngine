# Sword clash

Two blades meet, grate along each other, and part.

**Use it for:** Parries, blocks, two fighters who are equally strong.

**Direction:** Steel, not bells: a hard bite, two pitches that disagree, and grit.

## Why it is built this way

- The two blades ring in different pitches and beat against each other. One pitch is a triangle.
- The arms behind it are quiet and low, and make it a fight instead of cutlery.

## Mistakes to avoid

- A long clean ring on every parry.
- Three the same in a row: change power, side and slide.

## Try

- power=0.5 for a light parry
- slide=0.9 when they grate all the way down
- add bind(...) when neither gives way

## Layers

- `whoosh/air` at hit-0.2735, -13.0 dB, whoosh: air torn aside
- `whoosh/real` at hit-0.2735, -17.0 dB, real: a real swing
- `clash/blades` at hit, 0 dB, clash: edge on edge, two blades in two pitches
- `clash/real` at hit, -3.0 dB, real: real steel on steel
- `clash/real-edge` at hit, -9.0 dB, real: a real edge
- `clash/bite` at hit, -11.7 dB, crack: the instant they meet
- `clash/arms` at hit+0.003, -13.4 dB, punch: grips, wrists and shoulders taking it
- `clash/weight` at hit+0.002, -13.4 dB, drop: the blow behind the steel
- `clash/sparks` at hit+0.01, moving level, fire: hot steel spitting

## Measured

1.8 s. -16.0 LUFS, moves by 49.0 dB. Balance in dB: sub -16.8, bass -11, low mids -10.6, mids -13.1, presence -7.4, air -2.4.
A listening machine takes it for Shatter (0.40), Glass (0.29), Door (0.22), Keys jangling (0.21). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
