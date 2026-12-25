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
- `impact/snap` at hit, -5.0 dB, crack: the first instant: cuts through everything
- `impact/body` at hit, moving level, boom: the weight in the middle
- `impact/contact` at hit, -9.0 dB, strike: what was hit: stone
- `impact/sub` at hit+0.004, -3.7 dB, sub: pressure in the chest
- `impact/wave` at hit+0.03, -10.0 dB, shockwave: air pushed outward
- `impact/debris` at hit+0.1, -12.0 dB, rubble: pieces thrown up, landing and settling
- `impact/dust` at hit+0.12, -21.0 dB, rumble: the ground still shaking
- `crumble/cracks` at hit+0.12, -13.0 dB, fracture: cracks running
- `crumble/falling` at hit+0.22, -16.0 dB, rubble: pieces coming loose
- `crumble/ground` at hit+0.12, -17.0 dB, rumble: the ground moving

## Measured

2.8 s. -16.6 LUFS, moves by 13.8 dB. Balance in dB: sub -2.1, bass -6.9, low mids -10.1, mids -13.7, presence -15.1, air -19.9.
A listening machine takes it for Explosion (0.75), Gunshot, gunfire (0.72), Fusillade (0.69), Crack (0.49). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
