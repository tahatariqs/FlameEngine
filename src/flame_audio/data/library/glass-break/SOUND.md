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
- `shatter/snap` at 0.05, -3.0 dB, crack: the break itself
- `shatter/body` at 0.05, -6.0 dB, boom: how much of it there was
- `shatter/dust` at 0.17, -17.0 dB, sparkle: the last crumbs
- `frame` at 0.05, -11.0 dB, strike: the frame takes the hit
- `debris/pieces` at 0.5, -17.0 dB, rubble: landing, bouncing, settling

## Measured

2.4 s. -16.2 LUFS, moves by 26.8 dB. Balance in dB: sub -15.6, bass -16.9, low mids -19.5, mids -6.3, presence -3.4, air -6.4.
A listening machine takes it for Shatter (0.83), Glass (0.83), Breaking (0.73), Chink, clink (0.51). That says what it resembles, not how good it is.

Seed 1. Licence: Made from nothing by Flame Audio. Use it in anything you make. By Flame Audio.
