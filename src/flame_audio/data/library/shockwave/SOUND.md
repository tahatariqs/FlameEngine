# Shockwave

A wall of air running outward over the ground.

**Use it for:** Knockbacks, ground pounds, a parry that throws everyone back.

**Direction:** It passes you. It is not a hit; it is what a hit does to the air.

## Why it is built this way

- Dust and small stones ride along behind the wave, a little later on the outside.
- The pitch drops as it goes: it is leaving.

## Mistakes to avoid

- A second big impact inside it. Put it on top of one instead.

## Try

- bigger=0.6 for a boss
- mood on a burst underneath

## Layers

- `wave` at 0.05, 0 dB, shockwave: the wall of air
- `push` at 0.05, -5.0 dB, punch: where it began
- `whoosh/air` at 0.0, -8.0 dB, whoosh: air torn aside
- `whoosh/low` at 0.0, -13.0 dB, whoosh: the bulk behind it
- `dust` at 0.25, -14.0 dB, rubble: what it carries along

## Measured

2 s. -14.5 LUFS, moves by 9.9 dB. Balance in dB: sub -4.4, bass -6.2, low mids -5.7, mids -10.6, presence -15.2, air -21.4.
A listening machine takes it for Artillery fire (0.80), Explosion (0.71), Vehicle (0.51), Gunshot, gunfire (0.48). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
