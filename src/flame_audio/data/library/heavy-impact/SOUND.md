# Heavy impact

Stone hit so hard that the floor gives.

**Use it for:** Ground slams, a boss landing, the last hit of a combo.

**Direction:** A short breath in, then snap, body and floor in one instant, and stones landing for a second and a half.

## Why it is built this way

- The air is pulled in for 0.18 s before the hit. The ear leans forward, and the hit seems twice as heavy.
- The body steps back after 0.4 s so the stones can be heard. Weight is what falls afterwards, not how loud the first moment is.
- Three pitch ranges with one job each: snap above 2 kHz, body around 300 Hz, floor under 80 Hz.

## Mistakes to avoid

- Turning up the bass for more weight. On a phone nothing changes; lengthen the tail and add pieces instead.
- No silence before it.

## Try

- bigger=0.6 heavier=0.4 for a giant
- colder=0.6 sharper=0.5 with material="ice" for a frozen slam
- material="metal" for a hammer on armour

## Layers

- `breath` at hit-0.2, -14.0 dB, suck: air pulled in before it
- `impact/snap` at hit, -6.0 dB, crack: the first instant: cuts through everything
- `impact/contact` at hit, -5.0 dB, strike: what was hit: stone
- `impact/real` at hit, -4.0 dB, real: the same thing, for real
- `impact/mass` at hit+0.002, 0 dB, drop: all of its weight arriving, corner first
- `impact/body` at hit+0.0133, moving level, boom: the push behind it
- `impact/splits` at hit+0.004, -8.0 dB, fracture: it splits under the blow
- `impact/sub` at hit+0.008, -5.7 dB, sub: pressure in the chest
- `impact/wave` at hit+0.0494, -10.0 dB, shockwave: air pushed outward
- `impact/real-debris` at hit+0.06, -15.0 dB, real: real pieces among them
- `impact/debris` at hit+0.05, -9.0 dB, rubble: pieces thrown up, landing and settling
- `impact/dust` at hit+0.12, -19.0 dB, rumble: the ground still shaking
- `crumble/cracks` at hit+0.12, -13.0 dB, fracture: cracks running
- `crumble/falling` at hit+0.22, -16.0 dB, rubble: pieces coming loose
- `crumble/real` at hit+0.17, -16.0 dB, real: real stones, in the same rushes
- `crumble/real-rubble` at hit+0.22, -23.0 dB, real: real rubble
- `crumble/ground` at hit+0.12, -17.0 dB, rumble: the ground moving

## Measured

2.8 s. -16.2 LUFS, moves by 20.7 dB. Balance in dB: sub -2.7, bass -5.2, low mids -11.1, mids -15.4, presence -13.9, air -18.5.
A listening machine takes it for Glass (0.63), Shatter (0.61), Bicycle (0.42), Breaking (0.22). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
