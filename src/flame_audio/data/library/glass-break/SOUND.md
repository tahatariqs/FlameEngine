# Glass break

A pane goes, and the pieces keep falling.

**Use it for:** Windows, vials, crystals, a broken shield.

**Direction:** Sharp for one instant, pretty for a second.

## Why it is built this way

- There is a dull thump under the crack: the frame. Without it glass has no size.
- The pieces get smaller and rarer toward the end.

## Mistakes to avoid

- Ringing pieces. Broken glass does not sing; that is a wind chime.

## Try

- material="crystal" for a magic shield
- smaller=0.6 for a bottle

## Layers

- `shatter/burst` at 0.05, 0 dB, shatter: glass giving way
- `shatter/real` at 0.05, -4.0 dB, real: real glass
- `shatter/snap` at 0.05, -7.0 dB, crack: the break itself
- `shatter/contact` at 0.051, -8.0 dB, strike: the blow that did it
- `shatter/body` at 0.062, -7.0 dB, boom: how much of it there was
- `shatter/dust` at 0.17, -20.0 dB, sparkle: the last crumbs
- `frame` at 0.05, -11.0 dB, strike: the frame takes the hit
- `debris/pieces` at 0.5, -17.0 dB, rubble: landing, bouncing, settling
- `debris/real` at 0.5, -20.0 dB, real: real ones among them

## Measured

2.4 s. -14.5 LUFS, moves by 10.8 dB. Balance in dB: sub -24.3, bass -16.1, low mids -11.7, mids -13.1, presence -4.5, air -3.4.
A listening machine takes it for Glass (0.98), Chink, clink (0.96), Breaking (0.88), Shatter (0.84). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
