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
- `splash/weight` at 0.06, -9.0 dB, boom: how much water moved
- `splash/rain` at 0.66, -18.0 dB, rain: it rains back down
- `pocket` at 0.12, -8.0 dB, sub: the hollow closes
- `lap` at 0.9, moving level, stream: ripples running out

## Measured

3 s. -15.2 LUFS, moves by 10.4 dB. Balance in dB: sub -2.5, bass -12.6, low mids -8.9, mids -8, presence -12.1, air -16.1.
A listening machine takes it for Water (0.82), Stream (0.80), Slosh (0.73), Splash, splatter (0.63). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
