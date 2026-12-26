# Haunted door

A latch, a hinge that sticks, a long wait, and the slam.

**Use it for:** Horror maps, old houses, a room that should have been empty.

**Direction:** The creak is the promise; the slam keeps it when nobody expects it any more.

## Why it is built this way

- The hinge does not run evenly: it sticks, slips and cries at a new pitch each time.
- Nearly a second of nothing lies between the creak and the slam. Without it, both are just a door.
- The slam is wood on a frame, the wall behind it and the air it pushed, with only a little deep bass: a door is not a bomb.

## Mistakes to avoid

- Slamming at once.
- The same creak at every door in the house: export takes, and give each door its own size.

## Try

- material="metal" for a prison
- creak=0 for a door somebody oils
- kind="kick" for the monster's way in

## Layers

- `door/latch0` at 0.3, -12.0 dB, click: the latch
- `door/bolt0` at 0.328, -20.0 dB, strike: the bolt in its plate
- `door/hinge` at 0.52, -6.0 dB, creak: the hinge sticks and slips
- `door/hinge-2` at 1.91, -12.0 dB, creak: it gives a little more
- `door/air` at 0.5, -20.0 dB, whoosh: a big flat thing pushing air
- `door/leaf2` at 2.3, -17.0 dB, drop: the door against its frame
- `door/frame2` at 2.304, -23.0 dB, drop: the wall behind it
- `door/real2` at 2.3, -22.0 dB, real: a real one
- `draught` at 0.6, moving level, wind: cold air comes through the gap
- `door-2/air` at slam-0.24, -9.0 dB, whoosh: it swings
- `door-2/leaf0` at slam, 0 dB, drop: the door against its frame
- `door-2/frame0` at slam+0.004, -6.0 dB, drop: the wall behind it
- `door-2/real0` at slam, -5.0 dB, real: a real one
- `door-2/boom` at slam, -9.0 dB, boom: the whole room jumps
- `door-2/rattle` at slam+0.05, -17.0 dB, rubble: everything on it shakes
- `door-2/latch0.012` at slam+0.012, -12.0 dB, click: the latch
- `door-2/bolt0.012` at slam+0.04, -20.0 dB, strike: the bolt in its plate
- `creak/give` at slam+0.75, -18.0 dB, creak: it sticks and slips

## Measured

5.2 s. -15.8 LUFS, moves by 27.1 dB. Balance in dB: sub -8.1, bass -5.7, low mids -6.8, mids -6, presence -9.7, air -18.7.
A listening machine takes it for Drawer open or close (0.67), Thump, thud (0.64), Cupboard open or close (0.58), Slam (0.54). That says what it resembles, not how good it is.

Seed 1. Licence: Made by Flame Audio. Use it in anything you make. By Flame Audio.
