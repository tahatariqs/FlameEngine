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
- `crumble/cracks` at hit+0.15, moving level, fracture: what is still up there splitting
- `crumble/rocks` at hit+0.18, moving level, rubble: rocks landing one by one, each with its own bounces
- `crumble/falling` at hit+0.2, moving level, rubble: chips between them
- `crumble/slide` at hit+0.15, moving level, scrape: the mass of it sliding
- `crumble/lead` at hit+0.15, moving level, real: real stone and grit pouring down
- `crumble/big` at hit+0.35, moving level, real: slower: big pieces. As loud as the first it is a stir, not a fall
- `crumble/ground` at hit+0.15, moving level, rumble: the ground moving

## Measured

2.8 s. -17.2 LUFS, moves by 17.8 dB. Balance in dB: sub -3.3, bass -9.2, low mids -9.2, mids -11.4, presence -8.7, air -10.9.
A listening machine takes it for Crackle (0.82), Fire (0.78), Gunshot, gunfire (0.73), Explosion (0.67). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
