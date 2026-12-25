# Crystal water

A splash whose drops ring like glass before they land.

**Use it for:** Water magic, enchanted lakes, a sea dragon that is not quite of this world.

**Direction:** Water first, crystal second. If you hear chimes, it is too much.

## Why it is built this way

- The crystal is under a third: the drops glint, the body stays wet.
- Glints are cut short. Left ringing, they become a melody.

## Mistakes to avoid

- crystal=1. It is a music box in a bathtub.

## Try

- colder=0.4 for frozen spray
- Use s.breach(crystal=0.3) for something rising

## Layers

- `splash/water` at 0.06, 0 dB, splash: slap, gulp, spray and falling drops
- `splash/weight` at 0.06, -9.0 dB, boom: how much water moved
- `splash/rain` at 0.61, -18.0 dB, rain: it rains back down
- `splash/glass` at 0.11, -18.08 dB, sparkle: drops like little glasses
- `sparkle/bells` at 0.35, -22.0 dB, sparkle: light, made audible
- `glow` at 0.1, moving level, aura: light in the water

## Measured

2.6 s. -14.5 LUFS, moves by 8.0 dB. Balance in dB: sub -4.3, bass -9.5, low mids -7.2, mids -7.3, presence -10.5, air -13.1.
A listening machine takes it for Explosion (0.50), Rodents, rats, mice (0.47), Animal (0.42), Burst, pop (0.39). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
