# Rock smash

A rock wall bursts: concrete cracking, then stone and grit pouring down.

**Use it for:** A wall or a boulder broken by one blow, next to stone-destruction when several break.

**Direction:** Sharp and dry. The gritty top is what says rock.

## Why it is built this way

- Real concrete stands in front for the burst, real falling stone for the rest.
- Most of falling rock lies above 2.5 kHz. Without that it is heard as bubbles.

## Mistakes to avoid

- Two streams of stones equally loud: that is a stir, not a fall.

## Try

- size=3 for a boulder
- seconds=4 for a cliff

## Layers

- `wall/warning` at hit-0.24, moving level, fracture: a crack races through it
- `wall/burst` at hit, -7 dB, drop: the whole face of it gives
- `wall/knock` at hit+0.004, -15.0 dB, strike: its own voice
- `wall/real-break` at hit+0.004, -10.0 dB, real: it really breaks
- `wall/splits` at hit+0.004, -16.0 dB, fracture: split after split, in a tenth of a second
- `wall/breaks` at hit+0.01, -7 dB, shatter: it bursts open
- `wall/push` at hit+0.008, -12.0 dB, boom: dust and air blown out of it
- `wall/sub` at hit+0.004, -15.0 dB, sub: weight
- `wall/lead` at hit, 1.0 dB, real: real concrete smashed: the moment it gives
- `wall-slab/landing` at hit+0.4, -14.0 dB, drop: stone on stone
- `wall-slab/real` at hit+0.4, -20.0 dB, real: real stone
- `wall-slab/weight` at hit+0.404, -28.0 dB, sub: weight
- `wall-slab/grit` at hit+0.43, -27.0 dB, rubble: what it knocks loose
- `wall-slab/grind` at hit+0.42, moving level, scrape: it slides the last bit
- `wall-slab-2/landing` at hit+0.604, -19.0 dB, drop: stone on stone
- `wall-slab-2/real` at hit+0.604, -25.0 dB, real: real stone
- `wall-falls/cracks` at hit+0.24, moving level, fracture: what is still up there splitting
- `wall-falls/rocks` at hit+0.27, moving level, rubble: rocks landing one by one, each with its own bounces
- `wall-falls/falling` at hit+0.29, moving level, rubble: chips between them
- `wall-falls/slide` at hit+0.24, moving level, scrape: the mass of it sliding
- `wall-falls/lead` at hit+0.24, moving level, real: real stone and grit pouring down
- `wall-falls/big` at hit+0.44, moving level, real: slower: big pieces. As loud as the first it is a stir, not a fall
- `wall-falls/ground` at hit+0.24, moving level, rumble: the ground moving
- `wall-rocks/landing` at hit+0.673, -23.3 dB, drop: stone on stone
- `wall-rocks/real` at hit+0.673, -29.3 dB, real: real stone
- `wall-rocks/grit` at hit+0.703, -36.3 dB, rubble: what it knocks loose
- `wall-rocks-2/landing` at hit+1.236, -24.7 dB, drop: stone on stone
- `wall-rocks-2/real` at hit+1.236, -30.7 dB, real: real stone
- `wall-rocks-2/grit` at hit+1.266, -37.7 dB, rubble: what it knocks loose
- `wall-rocks-3/landing` at hit+1.752, -24.6 dB, drop: stone on stone
- `wall-rocks-3/real` at hit+1.752, -30.6 dB, real: real stone
- `wall-rocks-3/weight` at hit+1.756, -38.6 dB, sub: weight
- `wall-rocks-3/grit` at hit+1.782, -37.6 dB, rubble: what it knocks loose

## Measured

4 s. -17.1 LUFS, moves by 33.6 dB. Balance in dB: sub -8.6, bass -10.7, low mids -10.8, mids -8.3, presence -4.6, air -7.1.
A listening machine takes it for Crack (0.92), Breaking (0.84), Glass (0.72), Shatter (0.72). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
