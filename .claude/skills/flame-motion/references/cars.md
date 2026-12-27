# Cars

A car in Flame drives on springs. You say where it is at which second; the wheels roll exactly as far as it goes, the front ones steer, the body squats, dives and leans, the tail steps out, tyres smoke and leave rubber, a crash bends metal. No poses, no keys.

```bash
flame motion start chase --ask "car chase with a crash"     # their exact words: writes every shot, ready to film
flame motion make chase --fx --sound
```

```python
from flame_motion import Fight
f = Fight("chase", about="their words", on=24)
f.place("street")                                           # 420 studs of city street; way=(-90, 700) is longer, day=True is noon
red = f.car("red", kind="sport", at=(-4, -60), color="#C4202E")   # sport, police, van, pickup; (right, forward) in studs, yaw= degrees to the left
van = f.car("van", kind="van", at=(-2, 200), yaw=80)       # stands there until somebody drives it, or into it

s = f.shot(1.8, "sideways", on=0)
s.drive(red, [(0.3, (-4, -60)), (1.1, (4, -10)), (1.8, (-4, 40))], drift=1.0)
s.chase(red, "corner", turn=-70)
f.save()
```

| Wish | Write |
|---|---|
| it sets off with smoking wheels | start the way at its own place and give the first 30 studs less than 1 s |
| a burnout, tyre smoke | `s.drive(red, [(2.3, (-4, -60)), (2.8, (-4, -47))], burnout=(0.2, 2.3))`: it stands, the rear wheels spin, the tail swings and squats, a wall of smoke grows, then it shoots off. 1.5 to 2.5 s. Film it in one take: `s.chase(red, "smoke", until=0.95)` low behind the rear wheel, then `s.chase(red, "corner", at=1.8)`, the nose in front of the smoke |
| donuts | `s.drive(red, [], donut=(0.15, 3.0, 2))`: two rounds, -2 the other way, 1.3 to 1.5 s a round; `s.chase(red, "high", turn=30)`. It must stand first: end the drive before with `stop=True` |
| a drift, a slide into a stop | `drift=1.0` and a way that swings from side to side; `stop=True` ends with the brakes on |
| a jump | `jump=(0.6, 1.3)`: it leaves a ramp at 0.6 s and lands at 1.3 s. The ramp is built by itself |
| a crash | `crash=0.9`: at that second something hard is in the way. Let the way end one car length (about 14 studs) before the other car or the wall. Another car that stands there is shoved and bent too |
| backwards | `back=True` |
| softer, like a big old car | `bounce=1.6` |
| the camera | `s.chase(car, view)`: behind, low, side, front, corner, wheel, tyre (one tyre fills the picture), smoke, high, round, passing. Two calls go from one view into the next: `s.chase(red, "side", until=0.8)`, `s.chase(red, "high", at=1.5)`. `turn=` leads it round the car, `near=0.8` closer |
| people and cars in one scene | `s.put(hero, ...)` as in a [fight](fights.md); a car stands in every shot by itself |
| slow motion over the ramp | `s.slow(0.8, 1.05, 0.35)` |
| lights, exhaust, more smoke of Flame FX | `red.facts()` gives the name of its binding and where its lamps, rear wheels and exhausts are |

Speeds that look right: 60 studs a second in a street, 110 flat out, 25 when parking. A road is 22 studs wide, a car 7 wide and 16 long. A drift needs 40 studs from one side to the other. Every drive goes on from where, how fast and how slanted the last one ended, so let the first place of the next shot be the last place of this one.

Good order for a short film: a wheel close up as it spins, the wide road, sideways past the camera, one big thing (a jump or a crash) seen from the side, and a last picture that stands. 3 to 5 shots of 1.5 to 2.5 s.

In the game the car is made of plain blocks, wedges and cylinders, one binding for the body and one for each wheel (`red-body`, `red-front-left`, ...). It is a filmed drive, for cutscenes and effects, not a car that a player steers.
