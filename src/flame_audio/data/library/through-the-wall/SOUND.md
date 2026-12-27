# Through the wall

Somebody is hit so hard that they leave through the wall.

**Use it for:** Knockback into a building, a boss throwing a player.

**Direction:** The blow is short. The wall is the star, and it takes three seconds to finish.

## Why it is built this way

- The punch is held 5 dB back: the wall has to win.
- Pieces go on landing long after, each its own, never an even stream.
- The body comes down on the far side, small and late.

## Mistakes to avoid

- An explosion where the wall is. A wall cracks, lets go and falls.
- Leaving out the body at the end.

## Try

- into="wood" for a crate or a door
- through=False when they stop there

## Layers

- `punch/sleeve` at hit-0.2, -27.0 dB, sleeve: cloth snapping along the arm
- `punch/arm` at hit-0.2, -23.6 dB, whoosh: the arm coming in
- `punch/fist` at hit, -12.0 dB, punch: skin, meat and ribs
- `punch/tok` at hit, -19.6 dB, sub: the hard knock in the middle: the skin of a chest, tight and let go
- `punch/real` at hit, -18.0 dB, real: a real hit under it
- `punch/real-sleeve` at hit-0.22, -27.0 dB, real: a real sleeve
- `punch/snap` at hit+0.001, -24.6 dB, crack: makes it sting; much louder and it is a gun
- `punch/meat` at hit+0.008, -24.6 dB, strike: the body behind the skin gives
- `punch/smack` at hit+0.003, -17.86 dB, strike: skin, right in the middle of the ear: this is what a phone plays
- `punch/knock` at hit, -23.43 dB, drop: the whole body takes it
- `punch/real-bone` at hit+0.01, -27.2 dB, real: a real crack
- `punch/ribs` at hit+0.012, -26.2 dB, gristle: something inside gives way
- `punch/sub` at hit+0.006, -25.6 dB, sub: weight behind it
- `punch/cloth` at hit+0.04, -36.0 dB, sleeve: the clothes of whoever was hit
- `punch/second` at hit+0.07, moving level, boom: a deeper blow inside the first: it goes on through
- `punch/lead` at hit, 0 dB, real: a real blow: this is what a punch is
- `punch/lead-2` at hit+0.004, -10.0 dB, real: a second one right on it, lower and wider
- `whoosh/air` at wall-0.388, -12.0 dB, whoosh: air torn aside
- `whoosh/real` at wall-0.388, -16.0 dB, real: a real swing
- `slam/flight` at wall-0.2, -12.0 dB, whoosh: the body coming through the air
- `slam/body` at wall, -2.0 dB, punch: back and shoulders meet it flat
- `slam/real` at wall, -8.0 dB, real: a real body
- `slam/real-wall` at wall+0.002, -6.0 dB, real: real concrete
- `slam/wall` at wall+0.002, 0 dB, drop: the whole wall answers: concrete
- `slam/knock` at wall+0.004, -8.0 dB, strike: its own voice
- `slam/ribs` at wall+0.012, -12.4 dB, gristle: it knocks the air out of them
- `slam/clothes` at wall+0.02, -17.0 dB, sleeve: clothes catching up
- `slam/sub` at wall+0.006, -7.2 dB, sub: weight
- `slam/splits` at wall+0.004, -3.0 dB, fracture: it gives
- `slam/real-break` at wall+0.006, -3.0 dB, real: it really breaks
- `slam/breaks` at wall+0.01, 0 dB, shatter: it bursts open around the body
- `slam/push` at wall+0.012, -6.0 dB, boom: dust and air blown through the hole
- `slam/pieces` at wall+0.3, -8.0 dB, rubble: what is left of it comes down
- `bodyfall/clothes` at wall+1.03, -24.0 dB, sleeve: clothes and air on the way down
- `bodyfall/hip` at wall+1.15, -9.0 dB, drop: hip and back
- `bodyfall/shoulder` at wall+1.2682, -14.5 dB, drop: shoulder
- `bodyfall/arm` at wall+1.3411, -17.6 dB, drop: an arm
- `bodyfall/legs` at wall+1.4514, -22.6 dB, drop: the legs
- `bodyfall/skin` at wall+1.152, -18.0 dB, punch: meat on the floor
- `bodyfall/real` at wall+1.15, -15.0 dB, real: a real body
- `bodyfall/real-cloth` at wall+1.2, -24.0 dB, real: real clothes
- `bodyfall/weight` at wall+1.154, -18.0 dB, sub: weight
- `bodyfall/settles` at wall+1.33, -29.0 dB, cloth: and lies still

## Measured

4.2 s. -16.6 LUFS, moves by 34.4 dB. Balance in dB: sub -5.2, bass -3.8, low mids -9.3, mids -12.2, presence -11, air -17.1.
A listening machine takes it for Crack (0.86), Crushing (0.85), Shatter (0.60), Breaking (0.59). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
