# Magical explosion

A blast of light instead of fire: it blooms, rings and falls as glitter.

**Use it for:** The end of a spell, a mage's ultimate, a star bursting.

**Direction:** Rising and bright where a real explosion is dark and falling.

## Why it is built this way

- No smoke, no fire crackle: the body is a chord that opens.
- The glitter starts late, so the blast itself stays clean.
- A real impact, quiet, sits under it. Magic without any weight sounds like a menu.

## Mistakes to avoid

- Too many bells. Past a point it turns into a music box.
- Leaving out the low end altogether.

## Try

- mood="dark" and darker=0.5 for a curse
- mood="ice" for a frost nova

## Layers

- `charge/rise` at 0.0, moving level, charge: it climbs and quickens
- `charge/ground` at 0.0, moving level, rumble: the floor starts to feel it
- `burst/light` at blast, -1.0 dB, release: energy let go
- `burst/snap` at blast, -11.0 dB, crack: its edge
- `burst/wave` at blast+0.01, -9.0 dB, shockwave: the push of it
- `burst/sub` at blast, -9.0 dB, sub: weight under the light
- `burst/dust` at blast+0.08, -15.0 dB, sparkle: glitter left in the air
- `impact/snap` at blast, -12.0 dB, crack: the first instant: cuts through everything
- `impact/body` at blast, moving level, boom: the weight in the middle
- `impact/contact` at blast, -16.0 dB, strike: what was hit: stone
- `impact/sub` at blast+0.004, -11.0 dB, sub: pressure in the chest
- `impact/wave` at blast+0.03, -17.0 dB, shockwave: air pushed outward
- `whoosh/air` at blast-0.3988, -12.0 dB, whoosh: air torn aside
- `whoosh/low` at blast-0.446, -17.0 dB, whoosh: the bulk behind it
- `sparkle/bells` at blast+0.35, -17.0 dB, sparkle: light, made audible

## Measured

3.4 s. -15.9 LUFS, moves by 19.0 dB. Balance in dB: sub -4.9, bass -7.2, low mids -8.9, mids -6, presence -10.4, air -19.1.
A listening machine takes it for Music (0.63), Whoosh, swoosh, swish (0.34), Arrow (0.29), Glass (0.28). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
