# Energy blast

Power gathered in two hands, a breath, and all of it gone at once.

**Use it for:** An anime energy attack, a mech's cannon, an ultimate.

**Direction:** The ear has to follow something: one torn voice that falls as the blast flies away.

## Why it is built this way

- It gathers for half a second and stops dead a tenth before it leaves.
- One falling voice carries it. Noise alone is wind, and a tone alone is a toy.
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
- `energy-blast-gather/coils` at hit-0.6, moving level, motor: coils spinning
- `energy-blast/kick` at hit, moving level, boom: the kick of letting go
- `energy-blast/weight` at hit+0.005, -8.0 dB, sub: you feel it in the chest
- `energy-blast/cry` at hit, 2.0 dB, surge: the power itself, tearing downward as it leaves
- `energy-blast/crack` at hit, -5.0 dB, bolt: the air breaks where it starts
- `energy-blast/light` at hit+0.004, -8.0 dB, release: all that was gathered, let go
- `energy-blast/stream` at hit+0.03, moving level, beam: it pours away from the hands
- `energy-blast/rush` at hit+0.02, -11.0 dB, crescent: the air torn open behind it
- `energy-blast/coils` at hit+0.02, moving level, motor: coils spinning

## Measured

2.6 s. -15.1 LUFS, moves by 32.9 dB. Balance in dB: sub -8.2, bass -5.9, low mids -7.1, mids -4.9, presence -12.3, air -18.4.
A listening machine takes it for Whoosh, swoosh, swish (0.60), Whack, thwack (0.58), Explosion (0.51), Gunshot, gunfire (0.47). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
