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
- `electricity/real` at strike-0.14, -18.0 dB, real: real sparks
- `lightning/strike` at strike, 0 dB, zap: the bolt
- `lightning/real-sparks` at strike, -9.0 dB, real: real sparks
- `lightning/sub` at strike+0.01, -6.0 dB, sub: the ground takes it
- `lightning/thunder` at strike+0.02, -3.0 dB, thunder: the sky after it
- `lightning/real` at strike+0.03, -5.0 dB, real: a real sky
- `debris/pieces` at strike+0.2, -25.0 dB, rubble: landing, bouncing, settling
- `debris/real` at strike+0.2, moving level, real: real stones coming down

## Measured

3.6 s. -15.7 LUFS, moves by 15.4 dB. Balance in dB: sub -11.6, bass -5.5, low mids -3.5, mids -7.7, presence -17.5, air -20.9.
A listening machine takes it for Explosion (0.89), Gunshot, gunfire (0.87), Thunderstorm (0.69), Thunder (0.60). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
