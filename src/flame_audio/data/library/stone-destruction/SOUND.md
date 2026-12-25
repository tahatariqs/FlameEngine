# Stone destruction

A wall cracks, holds for a moment, and comes down.

**Use it for:** Destructible walls, ruins, pillars, a tower that falls.

**Direction:** Three acts: a warning, the fall, the dust.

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
- `crumble/cracks` at fall+0.05, -6.0 dB, fracture: cracks running
- `crumble/falling` at fall+0.15, -9.0 dB, rubble: pieces coming loose
- `crumble/ground` at fall+0.05, -10.0 dB, rumble: the ground moving
- `dust` at fall+0.3, moving level, hiss: dust rolling out
- `last` at fall+2.9, -17.0 dB, strike: the last stone

## Measured

4.2 s. -15.1 LUFS, moves by 15.5 dB. Balance in dB: sub -4.2, bass -7.3, low mids -10.6, mids -6.9, presence -9.8, air -14.9.
A listening machine takes it for Gunshot, gunfire (0.94), Explosion (0.93), Crack (0.84), Machine gun (0.82). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
