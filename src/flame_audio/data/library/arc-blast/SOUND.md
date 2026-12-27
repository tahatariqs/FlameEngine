# Arc blast

The energy blast with real current jumping in it.

**Use it for:** A second energy attack next to energy-blast, a tesla cannon, an electric hero.

**Direction:** The same falling voice, with recorded arcs over it and a recorded blast under it.

## Why it is built this way

- The arcs are real sparks, and strongest at the start: they say how much was let go.
- It is energy_blast with lead=True, so it sits next to the other one.

## Mistakes to avoid

- Arcs all the way through: they have to die before the voice does.

## Try

- mood="electric" for lightning in the hands

## Layers

- `energy-blast/pull` at hit-0.3, -9.0 dB, suck: one breath in: the air is pulled together and stops dead
- `energy-blast/cry` at hit, 2.0 dB, surge: the power itself: a voice tearing downward over a beam with teeth
- `energy-blast/kick` at hit, moving level, boom: the kick of letting go
- `energy-blast/weight` at hit+0.002, -5.0 dB, sub: you feel it in the chest
- `energy-blast/crack` at hit, -15.0 dB, bolt: the air breaks where it starts: any louder and it is a gun
- `energy-blast/light` at hit+0.004, moving level, release: all that was gathered, let go
- `energy-blast/rush` at hit+0.02, moving level, crescent: the air torn open behind it
- `energy-blast/arcs` at hit, moving level, real: real current jumping
- `energy-blast/blast` at hit, moving level, real: a real blast under the kick
- `energy-blast/coils` at hit+0.02, moving level, motor: coils spinning

## Measured

2.4 s. -14.7 LUFS, moves by 34.5 dB. Balance in dB: sub -13.1, bass -2.3, low mids -8.6, mids -10.2, presence -11.8, air -12.
A listening machine takes it for Explosion (0.47), Fusillade (0.43), Boom (0.36), Rattle (0.34). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
