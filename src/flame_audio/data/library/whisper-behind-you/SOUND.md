# Whisper behind you

Something breathes out close to your neck and says three words.

**Use it for:** Ghosts, curses, a sword that talks, the moment before a jump scare.

**Direction:** Quiet, dry and near on one side, while the room stays far away.

## Why it is built this way

- It comes from one side only, and the second voice from the other, a moment later and lower.
- The breath before it is what makes it a person and not an effect.
- Everything else is held down around it: a whisper gets its strength from what is missing.

## Mistakes to avoid

- Reverb all over it. Then it is far away and harmless.
- Whole sentences: three words are enough. Let a person listen whether they are understood.

## Try

- who="kid" for worse dreams
- your own words
- add a hush right after it, then the scare

## Layers

- `breath/in-1` at 0.2, -10.62 dB, breath: in
- `breath/out-1` at 0.753, -8.62 dB, breath: out
- `breath/real-1` at 0.753, -17.62 dB, real: a real throat in it
- `whisper/words` at 1.5, -5.0 dB, whisper: I see you
- `whisper/lips` at 1.2, -28.0 dB, breath: the breath before it
- `other/words` at 1.85, -14.0 dB, whisper: I see you
- `other/lips` at 1.55, -37.0 dB, breath: the breath before it
- `room` at 0.0, moving level, warp: the room holds its breath

## Measured

4 s. -21.0 LUFS, moves by 37.8 dB. Balance in dB: sub -39.5, bass -32, low mids -11.4, mids -4.9, presence -2.6, air -12.6.
A listening machine takes it for Wheeze (0.77), Sneeze (0.72), Babbling (0.49), Breathing (0.45). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
