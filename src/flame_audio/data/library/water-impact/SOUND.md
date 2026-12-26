# Water impact

Something heavy hits deep water: a slap, a hollow boom, a column that falls back.

**Use it for:** Jumping in, cannonballs, a boss leaving the sea.

**Direction:** Water is two events: it opens, and it closes.

## Why it is built this way

- The column lands half a second later. That gap is how big it was.
- The hollow boom is the air pocket closing. Small splashes do not have it.

## Mistakes to avoid

- A single burst of hiss.

## Try

- crystal=0.3 for magic water
- smaller=0.7 for a person

## Layers

- `splash/water` at 0.06, 0 dB, splash: slap, gulp, spray and falling drops
- `splash/real` at 0.06, -5.0 dB, real: real water
- `splash/weight` at 0.06, -9.0 dB, boom: how much water moved
- `splash/rain` at 0.66, -18.0 dB, rain: it rains back down
- `pocket` at 0.12, -8.0 dB, sub: the hollow closes
- `lap` at 0.9, moving level, stream: ripples running out

## Measured

3 s. -14.1 LUFS, moves by 9.8 dB. Balance in dB: sub -5.4, bass -15.1, low mids -8.4, mids -4.7, presence -7.7, air -16.8.
A listening machine takes it for Water (0.94), Ocean (0.73), Stream (0.70), Waves, surf (0.59). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
