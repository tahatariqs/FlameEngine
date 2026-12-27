"""A fight in a railway carriage: Vale, unarmed and in no hurry, against Kestrel, small, quick and armed.

Made of finished pieces (`flame motion beats` lists them), one after the other: each knows where the last one left the two fighters, what they hold and what
is broken by now. The carriage runs along forward."""
from flame_motion import Fight

f = Fight("corridor-fight", on=24, title="Corridor", about="two rivals fight their way through a night train, hand to hand, with spear, rod and knife", stage="indoors")

vale = f.fighter("vale", stance="loose", wear="gentleman", color="#2F3850", accent="#E07A2E")
kestrel = f.fighter("kestrel", stance="fight", wear="fighter", color="#B3263A", accent="#E8B84A")

f.place("train")

# out of nowhere, hand to hand
f.ambush(kestrel, vale)
f.flurry(kestrel, vale, blows=6)
f.undercut(kestrel, vale)
f.leap(kestrel, vale)
f.launch(vale, kestrel, "feet")

# the spear
f.arms(kestrel, vale, "spear")
f.assault(kestrel, vale, cuts=4)
f.pin(kestrel, vale)
f.dive(kestrel, vale)
f.disarm(kestrel, vale)

# the knife
f.arms(kestrel, vale, "knife")
f.grapple(kestrel, vale, seconds=1.5)
f.burst(vale, kestrel, "wall")

# the rod
f.snatch(vale, kestrel, "rod")
f.duel(vale, kestrel)
f.pounce(kestrel, vale)

# the tunnel, and the last clash
f.darkness(vale, kestrel)
f.charge_in(vale, kestrel)
f.last_clash(vale, kestrel, seconds=2.2)
f.finish(vale, kestrel)

f.save()
