# Raw explosion

A recorded blast in front, the land answering, stones coming down.

**Use it for:** Bombs, mines and rockets in a game that should feel real, or a second explosion next to the cinematic one.

**Direction:** Less fire and drama than cinematic-explosion, more open air.

## Why it is built this way

- Two recordings, one slower and deeper inside the other: that is its size.
- It dies away from the first moment. A blast that stays level is wind.

## Mistakes to avoid

- Three of them in a row from the same take: s.take("explosion", 2).

## Try

- size=3 for a grenade
- farther=0.6 for one behind the houses

## Layers

- `breath` at hit-0.28, -10.0 dB, suck: the air goes first
- `explosion/front` at hit, -9.0 dB, crack: the pressure front
- `explosion/body` at hit+0.002, moving level, boom: the blast
- `explosion/second` at hit+0.084, moving level, boom: a bigger, darker one right behind it: the fuel catches
- `explosion/sub` at hit+0.01, -12.0 dB, sub: pressure in the chest
- `explosion/wave` at hit+0.0667, -14.0 dB, shockwave: the wave passing you
- `explosion/real` at hit, -11.0 dB, real: a real one, further off
- `explosion/real-fire` at hit+0.04, -15.0 dB, real: real flames in it
- `explosion/fire` at hit+0.1, moving level, fire: burning air
- `explosion/real-debris` at hit+0.2, -18.0 dB, real: real pieces among them
- `explosion/torn` at hit+0.004, moving level, fracture: what stood there comes apart
- `explosion/debris` at hit+0.12, -14.0 dB, rubble: what was thrown up comes down
- `explosion/roll` at hit+0.25, -21.0 dB, rumble: it rolls away into the distance
- `explosion/lead` at hit, moving level, real: a real explosion: the blast, the air and the land answering
- `explosion/lead-2` at hit+0.0545, moving level, real: a second one inside it, slower and deeper
- `explosion/smash` at hit+0.01, -5.0 dB, real: what stood there is smashed
- `explosion/real-debris-2` at hit+0.35, moving level, real: real rocks coming down
- `debris/pieces` at hit+0.7, -20.0 dB, rubble: landing, bouncing, settling
- `debris/real` at hit+0.7, moving level, real: real stones coming down

## Measured

5 s. -16.5 LUFS, moves by 30.4 dB. Balance in dB: sub -8, bass -4.8, low mids -5.8, mids -9.5, presence -10.1, air -15.1.
A listening machine takes it for Explosion (0.77), Boom (0.62), Crack (0.60), Biting (0.52). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
