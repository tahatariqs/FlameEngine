# Cinematic explosion

A film explosion: silence, a crack, two bodies of fire, an echo rolling off the hills.

**Use it for:** The one big moment of a scene. Buildings, rockets, final blasts.

**Direction:** Everything stops for a moment first. Then a hard white front, a darker second blast behind it, and a long quiet aftermath.

## Why it is built this way

- The second, deeper blast comes 0.09 s after the first. Two edges read as size; one edge reads as a drum.
- The hush before it costs nothing and does more than 6 dB.
- Stones land after the blast has stepped back, on different sides, one of them late.

## Mistakes to avoid

- Using it for every explosion in the game. It is a climax; use magical-explosion or heavy-impact for the rest.
- Distortion over the whole thing: it gets smaller, not bigger.

## Try

- farther=0.8 for one behind the hill
- fire=False and a mood for a spell

## Layers

- `breath` at blast-0.45, -13.0 dB, suck: the air goes first
- `explosion/front` at blast, -4.0 dB, crack: the pressure front
- `explosion/body` at blast, moving level, boom: the blast
- `explosion/second` at blast+0.09, moving level, boom: a bigger, darker blast right behind it
- `explosion/sub` at blast+0.004, -4.0 dB, sub: pressure in the chest
- `explosion/wave` at blast+0.05, -8.0 dB, shockwave: the wave passing you
- `explosion/fire` at blast+0.06, -9.0 dB, fire: burning air
- `explosion/debris` at blast+0.28, -11.0 dB, rubble: what was thrown up comes down
- `explosion/roll` at blast+0.2, -17.0 dB, rumble: it rolls away into the distance
- `debris/pieces` at blast+1, -15.0 dB, rubble: landing, bouncing, settling
- `last` at blast+3, -19.0 dB, rubble: one stone that took its time

## Measured

5 s. -17.2 LUFS, moves by 19.9 dB. Balance in dB: sub -3.8, bass -4.9, low mids -8.3, mids -12.8, presence -13.6, air -20.9.
A listening machine takes it for Explosion (0.84), Boom (0.80), Gunshot, gunfire (0.69), Burst, pop (0.51). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
