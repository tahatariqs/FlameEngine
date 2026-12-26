"""A fight in a railway carriage: Vale, unarmed and in no hurry, against Kestrel, small, quick and armed.

Made of finished pieces (`flame motion beats` lists them), one after the other: each knows where the last one left the two fighters, what they hold and what
is broken by now. The carriage runs along forward."""
from flame_motion import Fight

f = Fight("corridor-fight", on=24, title="Corridor", about="two rivals fight their way through a night train, hand to hand, with spear, rod and knife", stage="indoors")

vale = f.fighter("vale", stance="loose", skin="#F2CDA4", hair=("swept", "#ECE7DA"), shirt="#2F3850", arms="#2F3850", pants="#A9B0C0", shoes="#14161D", clothes=[
    dict(on="Waist", low=-0.8, high=0.62, start=-13, end=13, grow=0.02, color="#ECECF0"), dict(on="Waist", low=0.6, high=0.8, grow=0.05, color="#E07A2E"),
    dict(on="Root", low=-0.02, high=0.2, grow=0.03, color="#5A3D29"), dict(on="Elbow", low=-0.46, high=-0.28, grow=0.03, color="#E07A2E")])
kestrel = f.fighter("kestrel", stance="fight", skin="#E9BE96", hair=("strips", "#6B4326"), shirt="#A3243B", pants="#2A2230", hands="#2A2230", shoes="#D9A441", clothes=[
    dict(on="Waist", low=-0.8, high=0.78, start=-9, end=9, grow=0.02, color="#D9A441"), dict(on="Root", low=-0.02, high=0.2, grow=0.03, color="#D9A441"),
    dict(on="Shoulder", low=-0.5, high=-0.34, grow=0.03, color="#D9A441"), dict(on="Neck", low=0.24, high=0.36, grow=0.135, color="#D9A441"), dict(on="Knee", low=-0.5, high=-0.2, grow=0.03, color="#D9A441")])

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
f.grapple(kestrel, vale, seconds=1.9)
f.burst(vale, kestrel, "wall")

# the rod
f.snatch(vale, kestrel, "rod")
f.duel(vale, kestrel)
f.pounce(kestrel, vale)

# the tunnel, and the last clash
f.darkness(vale, kestrel)
f.charge_in(vale, kestrel)
f.last_clash(vale, kestrel)

f.save()
