# Divine weapon impact

A weapon the size of a tower falls out of heaven and the ground rings with it.

**Use it for:** A summoned blade landing, a judgement skill, a boss's opening strike.

**Direction:** Holy is a chord, heavy is a floor. Both land in the same instant, then the chord stays and the floor falls away.

## Why it is built this way

- It is heard falling for a second. Fear needs time.
- The bell is tuned to the chord of the blast, so the ring sounds like part of the hit.
- Gold needs highs: glitter falls long after the stones have stopped.

## Mistakes to avoid

- A church bell alone. Without the crack and the floor it is a clock.
- Choir pads: they turn a hit into music.

## Try

- mood="dark" for a cursed blade
- bigger=0.5 longer=0.4

## Layers

- `fall/air` at land-1.2, -8.0 dB, whoosh: air screaming past it
- `fall/weight` at land-0.96, -11.0 dB, suck: pressure closing in
- `fall/whistle` at land-1.2, moving level, osc: the falling whistle
- `fall/steel` at land-1.2, moving level, blade: the blade humming as it drops
- `fall/magic` at land-1.2, -14.0 dB, charge: light gathering on it
- `impact/snap` at land, -6.0 dB, crack: the first instant: cuts through everything
- `impact/contact` at land, -5.0 dB, strike: what was hit: stone
- `impact/real` at land, -4.0 dB, real: the same thing, for real
- `impact/mass` at land+0.002, 0 dB, drop: all of its weight arriving, corner first
- `impact/body` at land+0.0145, moving level, boom: the push behind it
- `impact/splits` at land+0.004, -8.0 dB, fracture: it splits under the blow
- `impact/sub` at land+0.008, -5.6 dB, sub: pressure in the chest
- `impact/wave` at land+0.0539, -10.0 dB, shockwave: air pushed outward
- `impact/real-debris` at land+0.06, -15.0 dB, real: real pieces among them
- `impact/debris` at land+0.05, -9.0 dB, rubble: pieces thrown up, landing and settling
- `impact/dust` at land+0.12, -19.0 dB, rumble: the ground still shaking
- `impact/magic` at land+0.008, -8.0 dB, release: the spell in the hit
- `land/bell` at land+0.01, -9.0 dB, strike: the weapon rings with the ground
- `sparkle/bells` at land+0.7, -19.0 dB, sparkle: light, made audible

## Measured

4.6 s. -18.7 LUFS, moves by 18.9 dB. Balance in dB: sub -2.9, bass -6.5, low mids -8.3, mids -12.3, presence -14.1, air -18.7.
A listening machine takes it for Explosion (0.63), Gunshot, gunfire (0.55), Fusillade (0.51), Glass (0.47). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
