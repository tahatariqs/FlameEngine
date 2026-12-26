# Heavy punch

One blow that ends a fight: the arm, a blink of nothing, skin, ribs, weight.

**Use it for:** The last hit of a combo, a charged punch, a boss's fist.

**Direction:** A person is hit, not a drum. It has to be soft and hard at once, and over before the echo.

## Why it is built this way

- Two edges, 0.07 s apart: the first is the body, the second goes on through it. That is what reads as huge.
- Four hundredths of a second of silence before it cost nothing.
- Most of it sits between 300 Hz and 2 kHz, so a phone plays it too.

## Mistakes to avoid

- Adding an explosion for more power. Then it is an explosion.
- Playing it for every hit. Use light-impact until the last one.

## Try

- power=1 for a clean ordinary hit
- mood="fire" for a burning fist
- into="steel" when it lands on armour

## Layers

- `punch/sleeve` at hit-0.2, -15.0 dB, sleeve: cloth snapping along the arm
- `punch/arm` at hit-0.2, -11.1 dB, whoosh: the arm coming in
- `punch/fist` at hit, 0 dB, punch: skin, meat and ribs
- `punch/real` at hit, -6.0 dB, real: a real hit under it
- `punch/real-sleeve` at hit-0.22, -15.0 dB, real: a real sleeve
- `punch/snap` at hit+0.001, -8.1 dB, crack: makes it sting
- `punch/meat` at hit+0.008, -12.1 dB, strike: the body behind the skin gives
- `punch/smack` at hit+0.003, -5.57 dB, strike: skin, right in the middle of the ear: this is what a phone plays
- `punch/knock` at hit, -7.64 dB, drop: the whole body takes it
- `punch/real-bone` at hit+0.01, -14.2 dB, real: a real crack
- `punch/ribs` at hit+0.012, -13.2 dB, gristle: something inside gives way
- `punch/sub` at hit+0.006, -10.2 dB, sub: weight behind it
- `punch/cloth` at hit+0.04, -24.0 dB, sleeve: the clothes of whoever was hit
- `punch/second` at hit+0.07, moving level, boom: a deeper blow inside the first: it goes on through

## Measured

1.5 s. -16.5 LUFS, moves by 35.6 dB. Balance in dB: sub -7, bass -3.4, low mids -6.8, mids -10.6, presence -15.5, air -19.5.
A listening machine takes it for Thump, thud (0.30), Arrow (0.30), Door (0.24), Drum (0.23). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
