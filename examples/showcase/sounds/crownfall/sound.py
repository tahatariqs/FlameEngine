"""Crownfall: a clock opens, a sword is forged in it, one breath of silence, and it falls."""
from flame_audio import Sound

s = Sound("crownfall", 6.2, title="Crownfall", clip="../../videos/flame-fx/03_Crownfall_Sword.mp4", effect="crownfall", space="arena", space_size=0.8)
mark, form = s.event("mark", 0.36), s.event("form", 0.53)
swallow, hang, drop = s.event("swallow", 2.14), s.event("hang", 2.36), s.event("drop", 2.58)
strike, glint = s.event("strike", 2.72), s.event("glint", 5.58)

s.wind(0, speed=0.5, howl=0.4, gain=-6)
# a golden thread cracks out of the hand and curls to the floor
s.whoosh(0.05, size=0.6, speed=3, edge=0.6, gain=-6)
s.sparkle(0.0, 0.7, turn=1.0, gain=-6)
s.burst(mark, mood="ice", size=1.5, gain=-6)
# the clock stamps itself on the air, and starts to turn
s.seal(form, mood="holy", size=4, gain=-2)
s.clock(form + 0.1, swallow - form - 0.1, rate=[[0, 4], [1.5, 22]], size=2, gain=2)
s.charge(form + 0.25, swallow, mood="electric", size=5, power=1.2, hush=0)
for i, t in enumerate((0.8, 1.05, 1.25, 1.42, 1.56, 1.69, 1.8, 1.9, 1.99, 2.07)):
    s.whoosh(t, size=2.5, speed=1.4 + 0.2 * i, edge=0.4, pan=0.6 if i % 2 else -0.6, gain=-9 + 0.6 * i, name="swirl")
# everything goes in. The sword hangs there, singing, alone
s.layer("swallow/in", "suck", swallow - 0.35, 0.4, 0, size=5, power=1.4, why="the light is swallowed", bus="abilities")
s.hush(swallow + 0.06, 0.16, -30)
s.draw(hang, size=3, ring=2.0, gain=-1)
s.hush(drop - 0.05, 0.05, -40)
s.fall(strike, 0.16, size=4, metal=True, gain=-2)
# it lands
s.explosion(strike, size=9, mood="electric", debris=None, fire=False, gain=1)
s.impact(strike, size=8, material="steel", debris=False, gain=-2)
s.shatter(strike + 0.16, "crystal", size=6, gain=0)
s.crumble(strike + 0.35, 1.6, size=6, gain=-5)
for i, t in enumerate((3.25, 3.55, 3.85, 4.0, 4.25)):
    s.whoosh(t, size=4, speed=1.3, edge=0, pan=(-0.7, 0.5, 0.8, -0.6, 0.6)[i], gain=-1, name="stone-by")
s.boulders(3.5, 2.0, count=7, size=6, gain=4)
# what is left: embers, a pit of light, and the blade
s.fire(3.9, 2.3, size=3, gain=1)
s.aura(4.0, 2.2, mood="holy", size=3, gain=-7)
s.burst(glint, mood="holy", size=1.5, gain=-8)
s.draw(glint, size=2, ring=2.5, gain=-2)
s.save()
