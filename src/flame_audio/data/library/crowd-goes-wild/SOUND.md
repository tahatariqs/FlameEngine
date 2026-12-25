# Crowd goes wild

Somebody gasps, half a second of nothing, then the whole server loses it.

**Use it for:** A legendary drop, a win, a boss going down, the end of a round.

**Direction:** The gasp makes the cheer. Without the held breath it is only noise.

## Why it is built this way

- A gasp and a short silence first, so the crowd has something to answer.
- Three layers of people: the whole crowd, a few near ones who say real words, and hands that outlast the voices.
- Nobody holds the same note as anybody else: that is what tells a cheer from a choir.

## Mistakes to avoid

- Fifty people starting on the same instant: that is a choir.
- Full volume to the last moment. Let the hands carry on alone.

## Try

- size=1.5 for a few friends, 9 for an arena
- kids=1 for a younger server
- say(..., "woahhh") instead of the cheer for wonder

## Layers

- `voice/gasp` at 0.25, -6.0 dB, voice: people: gasp
- `cheer/front` at win, -4.0 dB, cheer: people you could point at
- `cheer/behind` at win+0.12, -13.0 dB, cheer: everybody behind them
- `voice-2/yeah` at win+0.05, -5.0 dB, voice: people: yeahhh
- `woo/woo` at win+0.9, -12.0 dB, voice: woman: woohoo
- `applause/hands` at win+0.7, -11.0 dB, claps: hands

## Measured

6 s. -14.0 LUFS, moves by 18.8 dB. Balance in dB: sub -56.6, bass -43.9, low mids -21.7, mids -2.8, presence -5.3, air -9.4.
A listening machine takes it for Applause (0.58), Clapping (0.57), Hands (0.55), Cheering (0.36). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
