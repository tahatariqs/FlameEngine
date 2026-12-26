# Charge up

Power being pulled together until it can hardly be held.

**Use it for:** Held abilities, a beam warming up, a boss about to do something terrible.

**Direction:** It must never stand still: pitch, speed and brightness all climb, each a little faster than before.

## Why it is built this way

- It ends in silence. What you play at 1.9 s is what this was for.
- Sparks and stones join only in the second half, so there is somewhere to go.

## Mistakes to avoid

- Full strength from the first moment. Then nothing builds.
- Letting it run into the hit without the gap.

## Try

- mood="holy" brighter=0.4
- Play charge-release right at the event called ready

## Layers

- `charge/rise` at 0.0, moving level, charge: it climbs and quickens
- `charge/ground` at 0.0, moving level, rumble: the floor starts to feel it
- `charge/pull` at 0.72, -7.0 dB, suck: the air is drawn in
- `charge/sparks` at 0.0, moving level, arc: it spits as it fills
- `charge/real-sparks` at 0.0, moving level, real: real sparks in it
- `electricity/arcs` at 0.8, -16.0 dB, arc: snaps and buzz
- `electricity/real` at 0.8, -20.0 dB, real: real sparks
- `stones` at 0.9, moving level, rubble: pebbles begin to lift

## Measured

2 s. -14.3 LUFS, moves by 14.0 dB. Balance in dB: sub -6.3, bass -6, low mids -6.3, mids -7.9, presence -12.3, air -12.7.
A listening machine takes it for Speech (0.28), Slosh (0.25), Splash, splatter (0.24), Arrow (0.16). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
