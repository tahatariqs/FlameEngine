# Stone destruction

A wall cracks, holds for a moment, and comes down.

**Use it for:** Destructible walls, ruins, pillars, a tower that falls.

**Direction:** Three acts: a warning, the fall, the last stone.

## Why it is built this way

- A crack runs through it for half a second first. Players look up in time to see it fall.
- The stones come in rushes with gaps. Evenly spread knocks would be rain.
- The burst is over in 0.9 s and the rocks begin 0.3 s after the hit. Two long clouds of small pieces on top of each other are water.
- One last stone, late and alone, says it is over.

## Mistakes to avoid

- Starting with the crash.
- Hundreds of tiny clicks instead of a few big stones.

## Try

- material="wood" for a hut
- bigger=0.6 longer=0.4 for a tower

## Layers

- `warning` at 0.05, moving level, fracture: a crack runs up the wall
- `wall/burst` at fall, 0 dB, drop: the whole face of it gives
- `wall/knock` at fall+0.004, -8.0 dB, strike: its own voice
- `wall/real-break` at fall+0.004, -3.0 dB, real: it really breaks
- `wall/splits` at fall+0.004, -5.0 dB, fracture: split after split, in a tenth of a second
- `wall/breaks` at fall+0.01, 0 dB, shatter: it bursts open
- `wall/push` at fall+0.008, -5.0 dB, boom: dust and air blown out of it
- `wall/sub` at fall+0.004, -8.0 dB, sub: weight
- `wall-slab/landing` at fall+0.4, -5.0 dB, drop: stone on stone
- `wall-slab/real` at fall+0.4, -11.0 dB, real: real stone
- `wall-slab/weight` at fall+0.404, -19.0 dB, sub: weight
- `wall-slab/grit` at fall+0.43, -18.0 dB, rubble: what it knocks loose
- `wall-slab/grind` at fall+0.42, moving level, scrape: it slides the last bit
- `wall-slab-2/landing` at fall+0.591, -10.0 dB, drop: stone on stone
- `wall-slab-2/real` at fall+0.591, -16.0 dB, real: real stone
- `wall-falls/cracks` at fall+0.3, moving level, fracture: what is still up there splitting
- `wall-falls/rocks` at fall+0.33, moving level, rubble: rocks landing one by one, each with its own bounces
- `wall-falls/falling` at fall+0.35, moving level, rubble: chips between them
- `wall-falls/slide` at fall+0.3, moving level, scrape: the mass of it sliding
- `wall-falls/real` at fall+0.35, moving level, real: a real stone, dropped again and again, among them
- `wall-falls/real-rubble` at fall+0.35, -15.0 dB, real: real rubble, crushed
- `wall-falls/ground` at fall+0.3, moving level, rumble: the ground moving
- `wall-rocks/landing` at fall+0.72, -10.5 dB, drop: stone on stone
- `wall-rocks/real` at fall+0.72, -16.5 dB, real: real stone
- `wall-rocks/weight` at fall+0.724, -24.5 dB, sub: weight
- `wall-rocks/grit` at fall+0.75, -23.5 dB, rubble: what it knocks loose
- `wall-rocks-2/landing` at fall+1.328, -16.8 dB, drop: stone on stone
- `wall-rocks-2/real` at fall+1.328, -22.8 dB, real: real stone
- `wall-rocks-2/grit` at fall+1.358, -29.8 dB, rubble: what it knocks loose
- `wall-rocks-3/landing` at fall+1.602, -16.0 dB, drop: stone on stone
- `wall-rocks-3/real` at fall+1.602, -22.0 dB, real: real stone
- `wall-rocks-3/weight` at fall+1.606, -30.0 dB, sub: weight
- `wall-rocks-3/grit` at fall+1.632, -29.0 dB, rubble: what it knocks loose
- `last` at fall+2.9, -17.0 dB, strike: the last stone

## Measured

4.2 s. -16.6 LUFS, moves by 19.5 dB. Balance in dB: sub -3.5, bass -6.5, low mids -11.3, mids -8.8, presence -10.4, air -16.5.
A listening machine takes it for Crack (0.74), Gunshot, gunfire (0.57), Fire (0.52), Explosion (0.52). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
