# Raw punch

A real blow, close up: skin first, weight behind it.

**Use it for:** Another hit in the same combo as heavy-punch, a street fight, anything that should feel less like a film.

**Direction:** A recorded blow stands in front and what Flame makes gives it weight.

## Why it is built this way

- A second recording lies right on the first, lower and wider: one alone is a slap.
- It is heavy-punch with lead=True, so the two belong together in one fight.

## Mistakes to avoid

- Playing only this one. Mix the two and no hit sounds like the last.

## Try

- power=1 for an ordinary hit
- s.level("punch/lead", 3) for even more of the real one

## Layers

- `punch/sleeve` at hit-0.2, -22.0 dB, sleeve: cloth snapping along the arm
- `punch/arm` at hit-0.2, -18.2 dB, whoosh: the arm coming in
- `punch/fist` at hit, -7 dB, punch: skin, meat and ribs
- `punch/tok` at hit, -14.2 dB, sub: the hard knock in the middle: the skin of a chest, tight and let go
- `punch/real` at hit, -13.0 dB, real: a real hit under it
- `punch/real-sleeve` at hit-0.22, -22.0 dB, real: a real sleeve
- `punch/snap` at hit+0.001, -19.2 dB, crack: makes it sting; much louder and it is a gun
- `punch/meat` at hit+0.008, -19.2 dB, strike: the body behind the skin gives
- `punch/smack` at hit+0.003, -10.29 dB, strike: skin, right in the middle of the ear: this is what a phone plays
- `punch/knock` at hit, -16.14 dB, drop: the whole body takes it
- `punch/real-bone` at hit+0.01, -21.4 dB, real: a real crack
- `punch/ribs` at hit+0.012, -20.4 dB, gristle: something inside gives way
- `punch/sub` at hit+0.006, -20.2 dB, sub: weight behind it
- `punch/cloth` at hit+0.04, -31.0 dB, sleeve: the clothes of whoever was hit
- `punch/second` at hit+0.07, moving level, boom: a deeper blow inside the first: it goes on through
- `punch/lead` at hit, 5.0 dB, real: a real blow: this is what a punch is
- `punch/lead-2` at hit+0.004, -5.0 dB, real: a second one right on it, lower and wider

## Measured

1.4 s. -16.5 LUFS, moves by 42.9 dB. Balance in dB: sub -9.2, bass -2.4, low mids -7.9, mids -10.3, presence -13.8, air -19.9.
A listening machine takes it for Door (0.69), Slam (0.57), Knock (0.50), Thump, thud (0.42). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
