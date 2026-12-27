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

- `punch/sleeve` at hit-0.2, -22.0 dB, sleeve: cloth snapping along the arm
- `punch/arm` at hit-0.2, -18.1 dB, whoosh: the arm coming in
- `punch/fist` at hit, -7 dB, punch: skin, meat and ribs
- `punch/tok` at hit, -14.1 dB, sub: the hard knock in the middle: the skin of a chest, tight and let go
- `punch/real` at hit, -13.0 dB, real: a real hit under it
- `punch/real-sleeve` at hit-0.22, -22.0 dB, real: a real sleeve
- `punch/snap` at hit+0.001, -19.1 dB, crack: makes it sting; much louder and it is a gun
- `punch/meat` at hit+0.008, -19.1 dB, strike: the body behind the skin gives
- `punch/smack` at hit+0.003, -9.64 dB, strike: skin, right in the middle of the ear: this is what a phone plays
- `punch/knock` at hit, -15.57 dB, drop: the whole body takes it
- `punch/real-bone` at hit+0.01, -21.2 dB, real: a real crack
- `punch/ribs` at hit+0.012, -20.2 dB, gristle: something inside gives way
- `punch/sub` at hit+0.006, -20.1 dB, sub: weight behind it
- `punch/cloth` at hit+0.04, -31.0 dB, sleeve: the clothes of whoever was hit
- `punch/second` at hit+0.07, moving level, boom: a deeper blow inside the first: it goes on through
- `punch/lead` at hit, 5.0 dB, real: a real blow: this is what a punch is
- `punch/lead-2` at hit+0.004, -5.0 dB, real: a second one right on it, lower and wider

## Measured

1.5 s. -17.4 LUFS, moves by 45.2 dB. Balance in dB: sub -6.2, bass -3.4, low mids -7.7, mids -10.2, presence -14.8, air -21.1.
A listening machine takes it for Door (0.39), Slam (0.24), Arrow (0.23), Drum (0.17). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
