"""Legendary catch, the whole thing: rod, plop, wait, bite, fight, glow, dragon, crowd, legendary.
Run `flame audio make dragon-catch-demo` after every change. The moments themselves live in sounds/_parts/fishing.py."""
import sys
from pathlib import Path

from flame_audio import Sound

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_parts"))
import fishing as f

s = Sound("dragon-catch-demo", 31.0, space="outdoor", loudness=-17, glue=0.15,
          title="Legendary catch, the whole thing",
          about="i need the sounds for catching one. you throw the rod, the bobber plops, you wait, something bites, you reel like crazy, "
                "then the water starts glowing and a huge crystal dragon jumps out and roars and everyone on the dock freaks out and then "
                "you got it, legendary catch!! make it epic. One demo of about 30 seconds from throwing the rod to the legendary")

throw = s.event("throw", 0.9)
water = s.event("water", 2.1)
bite = s.event("bite", 5.7)
fight = s.event("fight", 6.2)
light = s.event("light", 11.0)
jump = s.event("jump", 15.2)
roar = s.event("roar", 16.4)
panic = s.event("panic", 19.2)
got = s.event("got", 22.9)

f.dock(s, 0, 31.0, fade=(0.6, 3.0))
f.cast(s, throw)
f.plop(s, water)

# waiting: nearly nothing, so the bite is a fright
s.creak(water + 1.0, 0.9, size=2, material="wood", squeak=0.3, gain=-15, pan=-0.5, name="dock-creak")
f.nibble(s, water + 1.75)
f.nibble(s, water + 2.55, gain=2, name="nibble-2")
s.breathe(water + 2.7, 0.8, pace=1.1, who="man", gain=-13, name="holds-breath")

f.bite(s, bite, gain=-1)
s.say(bite + 0.32, "hey", who="kid", power=0.8, gain=-10, pan=-0.45, name="kid-hey")

# the fight: reel, it runs, reel, it runs harder, reel like crazy
F = -2
f.reel(s, fight, 1.25, gain=F - 5, calm=0.2, wild=0.5, name="reel-1")
f.thrash(s, fight + 1.2, 1.7, gain=F, pan=0.3)
f.drag(s, fight + 1.3, 0.55, gain=F)
s.say(fight + 1.8, "grunt", who="man", power=0.7, gain=-14, name="pull-1")
f.reel(s, fight + 1.95, 1.2, gain=F - 5, calm=0.5, wild=0.75, name="reel-2")
f.thrash(s, fight + 3.1, 2.4, gain=F + 1, pan=-0.2, name="thrash-2")
s.creak(fight + 3.15, 0.7, size=1.3, material="wood", squeak=0.5, gain=-14, name="rod-bends")
f.drag(s, fight + 3.2, 0.7, gain=F + 1, name="drag-2")
s.say(fight + 3.9, "grunt", who="man", power=0.95, gain=-13, name="pull-2")
f.reel(s, fight + 4.0, 1.75, gain=F - 5, calm=0.8, wild=1.0, name="reel-3")

f.glow(s, light, jump, gain=-3)
s.say(light + 1.4, "ooh", who="people", power=0.45, gain=-14, pan=-0.2, name="ooh")

f.dragon_jump(s, jump, gain=3, end=roar + 0.6)
f.dragon_roar(s, roar, gain=3)
f.crowd(s, panic)
f.dragon_shake(s, roar + 2.8, gain=1)

f.taken(s, got)
f.legendary(s, got, gain=2)
f.cheer(s, got + 3.4)

s.climax(jump)
s.save()
