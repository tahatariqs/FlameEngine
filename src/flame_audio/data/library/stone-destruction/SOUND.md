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
- `wall/burst` at fall, -7 dB, drop: the whole face of it gives
- `wall/knock` at fall+0.004, -15.0 dB, strike: its own voice
- `wall/real-break` at fall+0.004, -10.0 dB, real: it really breaks
- `wall/splits` at fall+0.004, -16.0 dB, fracture: split after split, in a tenth of a second
- `wall/breaks` at fall+0.01, -7 dB, shatter: it bursts open
- `wall/push` at fall+0.008, -12.0 dB, boom: dust and air blown out of it
- `wall/sub` at fall+0.004, -15.0 dB, sub: weight
- `wall/lead` at fall, 1.0 dB, real: real concrete smashed: the moment it gives
- `wall-slab/landing` at fall+0.4, -14.0 dB, drop: stone on stone
- `wall-slab/real` at fall+0.4, -20.0 dB, real: real stone
- `wall-slab/weight` at fall+0.404, -28.0 dB, sub: weight
- `wall-slab/grit` at fall+0.43, -27.0 dB, rubble: what it knocks loose
- `wall-slab/grind` at fall+0.42, moving level, scrape: it slides the last bit
- `wall-slab-2/landing` at fall+0.618, -19.0 dB, drop: stone on stone
- `wall-slab-2/real` at fall+0.618, -25.0 dB, real: real stone
- `wall-falls/cracks` at fall+0.24, moving level, fracture: what is still up there splitting
- `wall-falls/rocks` at fall+0.27, moving level, rubble: rocks landing one by one, each with its own bounces
- `wall-falls/falling` at fall+0.29, moving level, rubble: chips between them
- `wall-falls/slide` at fall+0.24, moving level, scrape: the mass of it sliding
- `wall-falls/lead` at fall+0.24, moving level, real: real stone and grit pouring down
- `wall-falls/big` at fall+0.44, moving level, real: slower: big pieces. As loud as the first it is a stir, not a fall
- `wall-falls/ground` at fall+0.24, moving level, rumble: the ground moving
- `wall-rocks/landing` at fall+0.715, -23.4 dB, drop: stone on stone
- `wall-rocks/real` at fall+0.715, -29.4 dB, real: real stone
- `wall-rocks/grit` at fall+0.745, -36.4 dB, rubble: what it knocks loose
- `wall-rocks-2/landing` at fall+1.384, -24.2 dB, drop: stone on stone
- `wall-rocks-2/real` at fall+1.384, -30.2 dB, real: real stone
- `wall-rocks-2/weight` at fall+1.388, -38.2 dB, sub: weight
- `wall-rocks-2/grit` at fall+1.414, -37.2 dB, rubble: what it knocks loose
- `wall-rocks-3/landing` at fall+1.774, -25.7 dB, drop: stone on stone
- `wall-rocks-3/real` at fall+1.774, -31.7 dB, real: real stone
- `wall-rocks-3/weight` at fall+1.778, -39.7 dB, sub: weight
- `wall-rocks-3/grit` at fall+1.804, -38.7 dB, rubble: what it knocks loose
- `last` at fall+2.9, -17.0 dB, strike: the last stone

## Measured

4.2 s. -17.3 LUFS, moves by 26.4 dB. Balance in dB: sub -7.3, bass -10.6, low mids -11.8, mids -8.2, presence -4.8, air -7.8.
A listening machine takes it for Crack (0.72), Breaking (0.68), Explosion (0.64), Frying (food) (0.63). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
