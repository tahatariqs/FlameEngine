# Sea dragon rises

The sea bursts, something enormous comes out of it, it roars, and people lose their nerve.

**Use it for:** A whole moment to take apart: a boss arriving out of water.

**Direction:** One thing leads at a time: water, then voice, then people.

## Why it is built this way

- The roar waits until the splash has stepped back. Both at once would be noise.
- The people come last. They tell the player how big it is.
- Crystal 0.3 in the water makes it a creature of legend and not a whale.

## Mistakes to avoid

- Everything in the first half second.

## Try

- who="wyrm"
- Take the breach out for a dragon of the sky

## Layers

- `sea/waves` at 0.0, -14.0 dB, waves: swells building and breaking
- `sea/wind` at 0.0, -20.6 dB, wind: air over the water
- `sea/lapping` at 0.0, -26.0 dB, stream: small water close by
- `breach/below` at 0.0, moving level, underwater: something is coming
- `breach/push` at 0.0, moving level, rumble: the sea bed shakes
- `breach/burst` at up, -1.0 dB, splash: the surface breaks
- `breach/second` at up+0.16, -6.0 dB, splash: the rest of it follows
- `breach/weight` at up, -7.0 dB, boom: tons of water thrown aside
- `breach/sub` at up+0.01, -9.0 dB, sub: you feel it in the boat
- `breach/body` at up-0.05, -10.0 dB, whoosh: its body rising past you
- `breach/pouring` at up+0.3, -16.0 dB, rain: water streaming off it
- `breach/streams` at up+0.4, -20.0 dB, stream: gushing back into the sea
- `breach/glass` at up+0.05, -19.9 dB, sparkle: every drop rings
- `roar/breath` at up+0.33, -13.0 dB, growl: it draws breath
- `roar/voice` at up+0.75, 3.0 dB, roar: the roar
- `roar/under` at up+0.8, -9.0 dB, roar: a second, deeper throat makes it huge
- `roar/force` at up+0.85, -16.0 dB, shockwave: the push of its breath
- `roar/floor` at up+0.83, -22.0 dB, rumble: the ground answers
- `voice/woah` at up+1.5, -6.0 dB, voice: people: woahhh
- `rain` at up+2.4, -15.0 dB, drops: the sea falling off it

## Measured

5.2 s. -14.8 LUFS, moves by 22.3 dB. Balance in dB: sub -2.9, bass -8.5, low mids -7.3, mids -8.1, presence -19.9, air -31.
A listening machine takes it for Gunshot, gunfire (0.66), Explosion (0.64), Vehicle (0.51), Fusillade (0.44). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
