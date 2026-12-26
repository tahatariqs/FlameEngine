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
- `breach/burst` at up, -2.0 dB, splash: the surface breaks
- `breach/real` at up, -7.0 dB, real: real water
- `breach/second` at up+0.16, -7.0 dB, splash: the rest of it follows
- `breach/weight` at up, -8.0 dB, boom: tons of water thrown aside
- `breach/sub` at up+0.01, -10.0 dB, sub: you feel it in the boat
- `breach/body` at up-0.05, -11.0 dB, whoosh: its body rising past you
- `breach/pouring` at up+0.3, -15.0 dB, rain: water streaming off it
- `breach/streams` at up+0.4, -18.0 dB, stream: gushing back into the sea
- `breach/glass` at up+0.05, -18.5 dB, sparkle: every drop rings
- `roar/breath` at up+0.43, -10.0 dB, growl: it draws breath
- `roar/voice` at up+0.85, 6.0 dB, roar: the roar
- `roar/shriek` at up+1.002, -8.0 dB, screech: a second voice, torn and high, that does not agree with the first
- `roar/under` at up+0.9, -9.0 dB, roar: a second, deeper throat makes it huge; gone before the voice is, or it drives off like a car
- `roar/force` at up+0.95, -19.0 dB, shockwave: the push of its breath
- `roar/floor` at up+0.93, -29.0 dB, rumble: the ground answers
- `voice/woah` at up+1.5, -6.0 dB, voice: people: woahhh
- `rain` at up+2.4, -15.0 dB, drops: the sea falling off it

## Measured

5.2 s. -14.2 LUFS, moves by 25.7 dB. Balance in dB: sub -16.8, bass -8.5, low mids -3.3, mids -4.6, presence -16.7, air -23.2.
A listening machine takes it for Roaring cats (lions, tigers) (0.71), Rowboat, canoe, kayak (0.66), Animal (0.57), Stream (0.56). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
