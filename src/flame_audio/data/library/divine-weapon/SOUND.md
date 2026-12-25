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
- `impact/snap` at land, -5.0 dB, crack: the first instant: cuts through everything
- `impact/body` at land, moving level, boom: the weight in the middle
- `impact/contact` at land, -9.0 dB, strike: what was hit: stone
- `impact/sub` at land+0.004, -3.6 dB, sub: pressure in the chest
- `impact/wave` at land+0.03, -10.0 dB, shockwave: air pushed outward
- `impact/debris` at land+0.1, -12.0 dB, rubble: pieces thrown up, landing and settling
- `impact/dust` at land+0.12, -21.0 dB, rumble: the ground still shaking
- `impact/magic` at land, -9.0 dB, release: the spell in the hit
- `land/bell` at land+0.01, -9.0 dB, strike: the weapon rings with the ground
- `sparkle/bells` at land+0.7, -19.0 dB, sparkle: light, made audible

## Measured

4.6 s. -16.9 LUFS, moves by 14.9 dB. Balance in dB: sub -2.3, bass -5.9, low mids -10.8, mids -13.9, presence -17.2, air -21.3.
A listening machine takes it for Music (0.94), Smash, crash (0.35), Vehicle (0.18), Sound effect (0.16). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
