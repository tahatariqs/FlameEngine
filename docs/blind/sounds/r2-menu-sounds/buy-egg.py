"""Buy egg: the coins go, the egg plops into your hands, and it was a good idea."""
from flame_audio import Sound

s = Sound("buy-egg", 1.1, about="ui sounds for a pet simulator: buying eggs", space="none")

s.layer("pay", "strike", 0.008, 0.2, gain=-13, material="metal", size=0.14, hard=0.7, ring=0.25, why="answers the finger at once")
s.layer("coins", "loot", 0.01, 0.3, gain=-11, count=6, size=0.8, material="metal", why="coins on the counter")
plop = s.event("plop", 0.34)
s.layer("egg/plop", "osc", plop, 0.16, gain=[[0, -60], [0.006, -4], [0.06, -7], [0.16, -50]],
        pitch=[[0, 220], [0.09, 587.33, "exp"]], shape="sine", why="round and hollow: the egg lands")
s.layer("egg/shell", "strike", plop, 0.2, gain=-13, material="wood", size=0.6, hard=0.35, ring=0.2, why="it has a shell")
s.layer("yes/1", "blip", 0.46, 0.3, gain=-9, tune="one", pitch=880, bright=0.35, ring=0.2, material="glass")
s.layer("yes/2", "blip", 0.56, 0.5, gain=-7, tune="one", pitch=1174.66, bright=0.4, ring=0.35, material="glass", why="up: bought")

s.save()
