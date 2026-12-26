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
- `explosion/front` at blast, -3.0 dB, crack: the pressure front
- `explosion/body` at blast+0.002, moving level, boom: the blast
- `explosion/second` at blast+0.0916, moving level, boom: a bigger, darker one right behind it: the fuel catches
- `explosion/sub` at blast+0.01, -6.0 dB, sub: pressure in the chest
- `explosion/wave` at blast+0.0724, -8.0 dB, shockwave: the wave passing you
- `explosion/real` at blast, -5.0 dB, real: a real one, further off
- `explosion/real-fire` at blast+0.04, -9.0 dB, real: real flames in it
- `explosion/fire` at blast+0.1, moving level, fire: burning air
- `explosion/real-debris` at blast+0.2, -12.0 dB, real: real pieces among them
- `explosion/torn` at blast+0.004, moving level, fracture: what stood there comes apart
- `explosion/debris` at blast+0.12, moving level, rubble: what was thrown up comes down
- `explosion/roll` at blast+0.25, -15.0 dB, rumble: it rolls away into the distance
- `debris/pieces` at blast+1, -15.0 dB, rubble: landing, bouncing, settling
- `debris/real` at blast+1, moving level, real: real ones among them
- `last` at blast+3, -19.0 dB, rubble: one stone that took its time

## Measured

5 s. -15.3 LUFS, moves by 22.9 dB. Balance in dB: sub -6, bass -4.3, low mids -6.2, mids -11, presence -14.3, air -20.
A listening machine takes it for Glass (0.93), Chink, clink (0.87), Explosion (0.81), Burst, pop (0.45). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
