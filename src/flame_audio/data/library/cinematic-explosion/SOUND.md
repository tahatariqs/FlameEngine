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
- `explosion/front` at blast, -9.0 dB, crack: the pressure front
- `explosion/body` at blast+0.002, moving level, boom: the blast
- `explosion/second` at blast+0.0916, moving level, boom: a bigger, darker one right behind it: the fuel catches
- `explosion/sub` at blast+0.01, -12.0 dB, sub: pressure in the chest
- `explosion/wave` at blast+0.0724, -14.0 dB, shockwave: the wave passing you
- `explosion/real` at blast, -11.0 dB, real: a real one, further off
- `explosion/real-fire` at blast+0.04, -15.0 dB, real: real flames in it
- `explosion/fire` at blast+0.1, moving level, fire: burning air
- `explosion/real-debris` at blast+0.2, -18.0 dB, real: real pieces among them
- `explosion/torn` at blast+0.004, moving level, fracture: what stood there comes apart
- `explosion/debris` at blast+0.12, moving level, rubble: what was thrown up comes down
- `explosion/roll` at blast+0.25, -21.0 dB, rumble: it rolls away into the distance
- `explosion/lead` at blast, moving level, real: a real explosion: the blast, the air and the land answering
- `explosion/lead-2` at blast+0.0583, moving level, real: a second one inside it, slower and deeper
- `explosion/smash` at blast+0.01, -5.0 dB, real: what stood there is smashed
- `explosion/real-debris-2` at blast+0.35, moving level, real: real rocks coming down
- `debris/pieces` at blast+1, -15.0 dB, rubble: landing, bouncing, settling
- `debris/real` at blast+1, moving level, real: real ones among them
- `last` at blast+3, -19.0 dB, rubble: one stone that took its time

## Measured

5 s. -15.4 LUFS, moves by 26.7 dB. Balance in dB: sub -7.4, bass -4.1, low mids -5.6, mids -11.2, presence -12.3, air -17.8.
A listening machine takes it for Chink, clink (0.85), Explosion (0.85), Glass (0.84), Burst, pop (0.54). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
