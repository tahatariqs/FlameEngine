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
- raw-punch is its second version
- into="steel" when it lands on armour

## Layers

- `punch/sleeve` at hit-0.2, -15.0 dB, sleeve: cloth snapping along the arm
- `punch/arm` at hit-0.2, -11.0 dB, whoosh: the arm coming in
- `punch/fist` at hit, 0 dB, punch: skin, meat and ribs
- `punch/tok` at hit, -7.0 dB, sub: the hard knock in the middle: the skin of a chest, tight and let go
- `punch/real` at hit, -6.0 dB, real: a real hit under it
- `punch/real-sleeve` at hit-0.22, -15.0 dB, real: a real sleeve
- `punch/snap` at hit+0.001, -12.0 dB, crack: makes it sting; much louder and it is a gun
- `punch/meat` at hit+0.008, -12.0 dB, strike: the body behind the skin gives
- `punch/smack` at hit+0.003, 0.0 dB, strike: skin, right in the middle of the ear: this is what a phone plays
- `punch/knock` at hit, -8.0 dB, drop: the whole body takes it
- `punch/real-bone` at hit+0.01, -14.0 dB, real: a real crack
- `punch/ribs` at hit+0.012, -13.0 dB, gristle: something inside gives way
- `punch/sub` at hit+0.006, -13.0 dB, sub: weight behind it
- `punch/cloth` at hit+0.04, -24.0 dB, sleeve: the clothes of whoever was hit
- `punch/second` at hit+0.07, moving level, boom: a deeper blow inside the first: it goes on through
- `punch/wave` at hit+0.035, -19.0 dB, shockwave: the air pushed out of its way

## Measured

1.5 s. -14.3 LUFS, moves by 44.0 dB. Balance in dB: sub -8.4, bass -6.4, low mids -4.3, mids -7.2, presence -12.8, air -18.5.
A listening machine takes it for Slam (0.71), Door (0.50), Arrow (0.49), Thump, thud (0.49). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
