# Electric field

Current crawling over something, uneven and alive. It loops.

**Use it for:** Tesla coils, electric shields, a stunned enemy, a broken machine.

**Direction:** A low hum that says it is on, sparks that say do not touch.

## Why it is built this way

- The sparks come in clusters with pauses. An even rate sounds like a machine gun.
- The hum is quiet; loud it would tire the player in ten seconds.

## Mistakes to avoid

- A steady buzz as the main part.

## Try

- calmer=0.6 for something idle
- angrier=0.7 when it is about to blow

## Layers

- `field/hum` at 0.0, -19.0 dB, osc: it is switched on
- `electricity/arcs` at 0.0, -9.0 dB, arc: snaps and buzz
- `electricity/real` at 0.0, -13.0 dB, real: real sparks

## Measured

6 s, loops. -15.5 LUFS, moves by 6.0 dB. Balance in dB: sub -49.6, bass -12.4, low mids -11.3, mids -10.7, presence -5.6, air -3.1.
A listening machine takes it for Music (0.52), Mains hum (0.31), Insect (0.26), Hum (0.20). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
