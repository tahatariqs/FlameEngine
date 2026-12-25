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
- `impact/snap` at fall, -14.0 dB, crack: the first instant: cuts through everything
- `impact/body` at fall, moving level, boom: the weight in the middle
- `impact/contact` at fall, -9.0 dB, strike: what was hit: stone
- `impact/sub` at fall+0.004, -4.0 dB, sub: pressure in the chest
- `impact/wave` at fall+0.03, -10.0 dB, shockwave: air pushed outward
- `shatter/burst` at fall, -5.0 dB, shatter: stone giving way
- `shatter/snap` at fall, -17.0 dB, crack: the break itself
- `shatter/body` at fall, -11.0 dB, boom: how much of it there was
- `shatter/dust` at fall+0.25, -19.0 dB, rubble: the last crumbs
- `crumble/cracks` at fall+0.35, -16.0 dB, fracture: cracks running ahead of each fall
- `crumble/falling` at fall+0.4, -10.0 dB, rubble: pieces coming loose, a rush at a time
- `crumble/slide` at fall+0.35, moving level, scrape: the mass of it sliding, a lurch at a time
- `crumble/ground` at fall+0.35, -11.0 dB, rumble: the ground moving
- `last` at fall+2.9, -17.0 dB, strike: the last stone

## Measured

4.2 s. -16.1 LUFS, moves by 10.3 dB. Balance in dB: sub -3.8, bass -6.3, low mids -9.7, mids -10.4, presence -9.2, air -16.2.
A listening machine takes it for Gunshot, gunfire (0.85), Explosion (0.79), Boom (0.63), Machine gun (0.50). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
