# Release

The held power let go in one instant.

**Use it for:** The moment after charge-up: a beam fires, a bow lets go, a fist opens.

**Direction:** All edge at the front, all air behind.

## Why it is built this way

- It starts at full strength in under two milliseconds; the charge has already done the building.
- The tail is wide and airy, so whatever it hits still has room.

## Mistakes to avoid

- A swell at the front. The charge was the swell.

## Try

- mood to match the charge
- longer=0.6 for a beam

## Layers

- `burst/light` at 0.05, -1.0 dB, release: energy let go
- `burst/snap` at 0.05, -11.0 dB, crack: its edge
- `burst/wave` at 0.06, -9.0 dB, shockwave: the push of it
- `burst/sub` at 0.05, -9.0 dB, sub: weight under the light
- `punch/fist` at 0.05, -3.0 dB, punch: skin, bone and cloth
- `punch/snap` at 0.05, -12.0 dB, crack: makes it sting
- `punch/sub` at 0.052, -11.0 dB, sub: weight behind it
- `punch/body` at 0.05, -10.0 dB, boom: more than a person could do
- `punch/arm` at 0.0, -16.0 dB, whoosh: the arm coming in
- `whoosh/air` at 0.0, -8.0 dB, whoosh: air torn aside
- `whoosh/low` at 0.0, -13.0 dB, whoosh: the bulk behind it
- `after` at 0.25, -15.0 dB, arc: what is left crawls away

## Measured

1.8 s. -15.9 LUFS, moves by 9.0 dB. Balance in dB: sub -9.8, bass -2, low mids -9.2, mids -10.3, presence -14.5, air -18.9.
A listening machine takes it for Fusillade (0.44), Explosion (0.42), Gunshot, gunfire (0.34), Sound effect (0.14). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
