# Stone destruction

A wall cracks, holds for a moment, and comes down.

**Use it for:** Destructible walls, ruins, pillars, a tower that falls.

**Direction:** Three acts: a warning, the fall, the last stone.

## Why it is built this way

- A crack runs through it for half a second first. Players look up in time to see it fall.
- The stones come in rushes with gaps. Evenly spread knocks would be rain.
- The shatter is over in 0.7 s and the fall begins 0.35 s after the hit. Two long clouds of small pieces on top of each other are water.
- One last stone, late and alone, says it is over.

## Mistakes to avoid

- Starting with the crash.
- Hundreds of tiny clicks instead of a few big stones.

## Try

- material="wood" for a hut
- bigger=0.6 longer=0.4 for a tower

## Layers

- `warning` at 0.05, moving level, fracture: a crack runs up the wall
- `impact/snap` at fall, -15.0 dB, crack: the first instant: cuts through everything
- `impact/contact` at fall, -5.0 dB, strike: what was hit: stone
- `impact/real` at fall, -4.0 dB, real: the same thing, for real
- `impact/mass` at fall+0.002, 0 dB, drop: all of its weight arriving, corner first
- `impact/body` at fall+0.0127, moving level, boom: the push behind it
- `impact/sub` at fall+0.008, -6.0 dB, sub: pressure in the chest
- `impact/wave` at fall+0.0468, -10.0 dB, shockwave: air pushed outward
- `shatter/burst` at fall, -5.0 dB, shatter: stone giving way
- `shatter/real` at fall, -9.0 dB, real: real stone
- `shatter/real-rubble` at fall+0.08, -17.0 dB, real: real rubble
- `shatter/snap` at fall, -19.0 dB, crack: the break itself
- `shatter/contact` at fall+0.001, -13.0 dB, strike: the blow that did it
- `shatter/splits` at fall+0.006, -9.0 dB, fracture: cracks running through what is left
- `shatter/weight` at fall+0.01, -15.0 dB, sub: the mass of it
- `shatter/body` at fall+0.012, -9.0 dB, boom: how much of it there was
- `shatter/chunks` at fall+0.1, -10.0 dB, rubble: the big pieces come down
- `crumble/cracks` at fall+0.35, moving level, fracture: what is still up there splitting
- `crumble/rocks` at fall+0.38, -8.0 dB, rubble: rocks landing one by one, each with its own bounces
- `crumble/falling` at fall+0.4, moving level, rubble: chips between them
- `crumble/slide` at fall+0.35, moving level, scrape: the mass of it sliding
- `crumble/real` at fall+0.4, -12.0 dB, real: a real stone, dropped again and again, among them
- `crumble/real-rubble` at fall+0.4, -17.0 dB, real: real rubble, crushed
- `crumble/ground` at fall+0.35, moving level, rumble: the ground moving
- `last` at fall+2.9, -17.0 dB, strike: the last stone

## Measured

4.2 s. -18.7 LUFS, moves by 21.0 dB. Balance in dB: sub -3.3, bass -6.6, low mids -10, mids -8.9, presence -11.9, air -18.4.
A listening machine takes it for Crack (0.76), Crackle (0.66), Explosion (0.63), Crushing (0.63). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
