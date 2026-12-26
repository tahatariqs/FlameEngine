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
- `charge/grains` at 0.0, moving level, rubble: crystal grains humming in the air
- `burst/light` at blast, -1.0 dB, release: energy let go
- `burst/snap` at blast, -11.0 dB, crack: its edge
- `burst/wave` at blast+0.01, -9.0 dB, shockwave: the push of it
- `burst/sub` at blast, -9.0 dB, sub: weight under the light
- `burst/grains` at blast+0.01, moving level, rubble: crystal grains humming in the air
- `burst/dust` at blast+0.08, -15.0 dB, sparkle: glitter left in the air
- `impact/snap` at blast, -13.0 dB, crack: the first instant: cuts through everything
- `impact/contact` at blast, -12.0 dB, strike: what was hit: stone
- `impact/real` at blast, -11.0 dB, real: the same thing, for real
- `impact/mass` at blast+0.002, -7.0 dB, drop: all of its weight arriving, corner first
- `impact/body` at blast+0.012, moving level, boom: the push behind it
- `impact/sub` at blast+0.008, -13.0 dB, sub: pressure in the chest
- `impact/wave` at blast+0.044, -17.0 dB, shockwave: air pushed outward
- `whoosh/air` at blast-0.3988, -12.0 dB, whoosh: air torn aside
- `whoosh/real` at blast-0.3988, -16.0 dB, real: a real swing
- `whoosh/low` at blast-0.446, -17.0 dB, whoosh: the bulk behind it
- `sparkle/bells` at blast+0.35, -17.0 dB, sparkle: light, made audible

## Measured

3.4 s. -15.6 LUFS, moves by 15.7 dB. Balance in dB: sub -5.9, bass -7.7, low mids -7.6, mids -11.7, presence -7.6, air -8.2.
A listening machine takes it for Chime (1.00), Wind chime (1.00), Bell (0.99), Gunshot, gunfire (0.88). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
