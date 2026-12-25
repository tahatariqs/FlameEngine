# Stone destruction

A wall cracks, holds for a moment, and comes down.

**Use it for:** Destructible walls, ruins, pillars, a tower that falls.

**Direction:** Three acts: a warning, the fall, the last stone.

## Why it is built this way

- A crack runs through it for half a second first. Players look up in time to see it fall.
- The stones come in rushes with gaps. Evenly spread knocks would be rain.
- One last stone, late and alone, says it is over.

## Mistakes to avoid

- Starting with the crash.
- Hundreds of tiny clicks instead of a few big stones.

## Try

- material="wood" for a hut
- bigger=0.6 longer=0.4 for a tower

## Layers

- `warning` at 0.05, moving level, fracture: a crack runs up the wall
- `shatter/burst` at fall, 0 dB, shatter: stone giving way
- `shatter/snap` at fall, -3.0 dB, crack: the break itself
- `shatter/body` at fall, -6.0 dB, boom: how much of it there was
- `shatter/dust` at fall+0.25, -14.0 dB, rubble: the last crumbs
- `crumble/cracks` at fall+0.05, -15.0 dB, fracture: cracks running ahead of each fall
- `crumble/falling` at fall+0.1, -9.0 dB, rubble: pieces coming loose, a rush at a time
- `crumble/slide` at fall+0.05, moving level, scrape: the mass of it sliding, a lurch at a time
- `crumble/ground` at fall+0.05, -10.0 dB, rumble: the ground moving
- `last` at fall+2.9, -17.0 dB, strike: the last stone

## Measured

4.2 s. -14.9 LUFS, moves by 12.8 dB. Balance in dB: sub -6, bass -8.8, low mids -8, mids -7.1, presence -6.7, air -13.7.
A listening machine takes it for Boat, Water vehicle (0.49), Slosh (0.48), Rain (0.48), Water (0.47). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
