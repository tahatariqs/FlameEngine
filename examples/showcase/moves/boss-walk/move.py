"""A walk that says who comes: slow, wide, heavy. It loops, and the feet hold the floor when the boss really moves at 5 studs a second."""
from flame_motion import Move

m = Move("boss-walk", title="Boss walk", stance="proud", about="walk for my giant boss, scary")
m.walk(speed=5, mood="heavy")
m.save()
