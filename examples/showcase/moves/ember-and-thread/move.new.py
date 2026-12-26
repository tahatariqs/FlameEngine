"""A swordsman runs through a forest hung with threads to reach the one who pulls them.

Made of finished pieces for fighters with powers (`flame motion beats` lists them), one after the other. The way through the forest runs along forward."""
from flame_motion import Fight

f = Fight("ember-and-thread", title="Ember and Thread", about="a swordsman fights his way through a forest of threads to the one who weaves them", stage="moon", on=24)

RED = "#C8203A"
ember = f.fighter("ember", stance="sword", weapon="katana", skin="#EDC29A", hair=("spikes", "#2B2226"), shirt="#EDE7DB", sleeves="#EDE7DB", arms="#EDE7DB", pants="#33363F", shoes="#1B1C22", clothes=[
    dict(on="Waist", low=-0.8, high=0.7, start=-12, end=12, grow=0.02, color="#8E2F1E"), dict(on="Waist", low=0.6, high=0.8, grow=0.05, color="#E2702A"),
    dict(on="Root", low=-0.02, high=0.2, grow=0.04, color="#7A2A1C"), dict(on="Root", low=-0.9, high=0.0, start=60, end=300, grow=0.05, flare=0.16, color="#EDE7DB"),
    dict(on="Root", low=-1.0, high=-0.88, start=60, end=300, grow=0.22, color="#E2702A"), dict(on="Elbow", low=-0.5, high=-0.32, grow=0.05, color="#E2702A"), dict(on="Knee", low=-0.56, high=0.2, grow=0.03, color="#EDE7DB")])
weaver = f.fighter("weaver", stance="loose", skin="#D8CEDF", hair=("strips", "#1A1420"), shirt="#54357A", sleeves="#54357A", arms="#54357A", pants="#3A2456", hands="#8E1F33", shoes="#241736", eyes="#6E1022", clothes=[
    dict(on="Waist", low=-0.8, high=0.78, start=-9, end=9, grow=0.02, color="#E6DDEB"), dict(on="Root", low=-0.05, high=0.2, grow=0.05, color="#C9A13F"),
    dict(on="Elbow", low=-0.62, high=0.3, grow=0.04, flare=0.22, color="#54357A"), dict(on="Elbow", low=-0.7, high=-0.6, grow=0.27, color="#C9A13F"),
    dict(on="Root", low=-1.15, high=0.0, start=28, end=332, grow=0.05, flare=0.26, color="#54357A"),
    dict(on="Neck", low=0.2, high=0.5, start=-80, end=80, grow=0.055, color="#EFE6D2", tag="mask"), dict(on="Neck", low=-0.42, high=0.21, start=34, end=82, grow=0.055, color="#EFE6D2", tag="mask"),
    dict(joint="Neck", size=(0.16, 0.62, 0.16), offset=(-0.34, 0.72, -0.5), rotation=(-24, 0, 16), color="#C9A13F", tag="mask"), dict(joint="Neck", size=(0.16, 0.62, 0.16), offset=(0.34, 0.72, -0.5), rotation=(-24, 0, -16), color="#C9A13F", tag="mask")])
f.place("forest", way=(-20, 180), wide=(-24, 20), seed=7)

# he wakes, and the blade with him
f.awaken(ember, weaver)
f.kindle(ember, weaver)

# the wood fills with threads
f.weave(weaver, ember)
f.run_through(ember, weaver)
f.spiral(ember, weaver)

# close
f.assault(ember, weaver, cuts=4)
f.snare(weaver, ember)

# everything burns
f.burst_free(ember, weaver)
f.neck(ember, weaver)
f.last_loop(ember, weaver)

f.save()
