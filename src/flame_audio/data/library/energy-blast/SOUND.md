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

- `energy-blast-gather/rise` at hit-0.75, moving level, charge: it climbs and quickens
- `energy-blast-gather/ground` at hit-0.75, moving level, rumble: the floor starts to feel it
- `energy-blast-gather/pull` at hit-0.45, -16.0 dB, suck: the air is drawn in
- `energy-blast-gather/coils` at hit-0.75, moving level, motor: coils spinning
- `energy-blast/pull` at hit-0.5, -11.0 dB, suck: one breath in: the air is pulled together and stops dead
- `energy-blast/cry` at hit, 4.0 dB, surge: the power itself: a voice tearing downward over a beam with teeth
- `energy-blast/kick` at hit, moving level, boom: the kick of letting go
- `energy-blast/weight` at hit+0.002, -8.0 dB, sub: you feel it in the chest
- `energy-blast/crack` at hit, -19.0 dB, bolt: the air breaks where it starts: any louder and it is a gun
- `energy-blast/light` at hit+0.004, moving level, release: all that was gathered, let go
- `energy-blast/rush` at hit+0.02, moving level, crescent: the air torn open behind it
- `energy-blast/coils` at hit+0.02, moving level, motor: coils spinning

## Measured

2.6 s. -14.8 LUFS, moves by 31.4 dB. Balance in dB: sub -11.2, bass -3, low mids -7, mids -8.9, presence -11.7, air -17.7.
A listening machine takes it for Whoosh, swoosh, swish (0.70), Arrow (0.48), Burst, pop (0.27), Explosion (0.26). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
