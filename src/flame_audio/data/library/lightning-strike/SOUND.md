# Lightning strike

A near strike: a rip, a crack, the sky rolling away.

**Use it for:** Storm spells, weather, a god losing patience.

**Direction:** The rip before the crack is what makes it near.

## Why it is built this way

- The leader sizzles for 60 ms before the crack. It reads as the bolt finding its way down.
- The thunder comes from other sides than the crack; the sky is wide.

## Mistakes to avoid

- Only a crack: it becomes a whip.
- Only a rumble: it becomes a truck.

## Try

- height=2500 for a far one
- size=5 mood on top for a divine bolt

## Layers

- `electricity/arcs` at strike-0.14, -14.0 dB, arc: snaps and buzz
- `lightning/strike` at strike, 0 dB, zap: the bolt
- `lightning/sub` at strike+0.01, -6.0 dB, sub: the ground takes it
- `lightning/thunder` at strike+0.02, -3.0 dB, thunder: the sky after it
- `debris/pieces` at strike+0.2, -19.0 dB, rubble: landing, bouncing, settling

## Measured

3.6 s. -14.6 LUFS, moves by 16.1 dB. Balance in dB: sub -7.1, bass -3.8, low mids -5.1, mids -12.4, presence -19.4, air -22.7.
A listening machine takes it for Explosion (0.92), Boom (0.83), Eruption (0.73), Gunshot, gunfire (0.56). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
