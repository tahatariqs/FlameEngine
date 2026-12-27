"""A swordsman runs through a forest hung with threads to reach the one who pulls them.

Made of finished pieces for fighters with powers (`flame motion beats` lists them), one after the other. The way through the forest runs along forward."""
from flame_motion import Fight

f = Fight("ember-and-thread", title="Ember and Thread", about="a swordsman fights his way through a forest of threads to the one who weaves them", stage="moon", on=24)

RED = "#C8203A"
ember = f.fighter("ember", stance="sword", weapon="katana", wear="swordsman", color="#23283A", accent="#E8783A")
weaver = f.fighter("weaver", stance="loose", wear="weaver", color="#7E2440", accent="#F2C9D0")
f.place("forest", way=(-20, 180), wide=(-24, 20), seed=7)

# he wakes, and the blade with him
f.awaken(ember, weaver)
f.kindle(ember, weaver)

# the wood fills with threads
f.weave(weaver, ember)
f.run_through(ember, weaver)
f.spiral(ember, weaver)

# close
f.ward(ember, weaver)
f.snare(weaver, ember)

# everything burns
f.burst_free(ember, weaver)
f.neck(ember, weaver)
f.last_loop(ember, weaver)

f.save()
