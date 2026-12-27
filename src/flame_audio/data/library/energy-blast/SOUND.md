# Energy blast

Power gathered in two hands, a breath, and all of it gone at once.

**Use it for:** An anime energy attack, a mech's cannon, an ultimate.

**Direction:** The ear has to follow something: one torn voice that falls as the blast flies away.

## Why it is built this way

- It gathers for half a second and stops dead a blink before it leaves.
- A voice you can follow falls out of it, over a chopped beam with teeth. Noise alone is wind, and forty voices are fog.
- It moves to one side as it goes, so it has gone somewhere.

## Mistakes to avoid

- A steady hum for the blast: it is heard as a machine.
- No kick at the start. The hands have to take it.

## Try

- mood="fire", "dark" or "holy"
- charge=0 when the game has its own charging sound
- end it with explosion(...) where it lands

## Layers

- `energy-blast-gather/rise` at hit-0.6, moving level, charge: it climbs and quickens
- `energy-blast-gather/ground` at hit-0.6, moving level, rumble: the floor starts to feel it
- `energy-blast-gather/pull` at hit-0.36, -16.0 dB, suck: the air is drawn in
- `energy-blast-gather/coils` at hit-0.6, moving level, motor: coils spinning
- `energy-blast/pull` at hit-0.5, -9.0 dB, suck: one breath in: the air is pulled together and stops dead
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

2.6 s. -14.7 LUFS, moves by 42.4 dB. Balance in dB: sub -13.3, bass -2.5, low mids -8.6, mids -9.8, presence -11.3, air -11.8.
A listening machine takes it for Music (0.41), Scrape (0.32), Roar (0.17), Roaring cats (lions, tigers) (0.17). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
